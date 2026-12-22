"""Brooh IA — la voz (hablar y escuchar). Todo pasa en tu computadora: ni tu voz ni lo que dice Brooh sale de aquí.

Partes:
   1. Archivos      ~/.brooh/voz/ (la voz natural y el oído se descargan solo si tú quieres)
   2. Hablar        voz natural (Piper, en Windows) o la voz del sistema (Windows y Mac)
   3. Escuchar      el micrófono (Qt) y Whisper, que convierte tu voz en texto
   4. Descargas     con barra de avance; si se corta, no queda nada a medias
"""
import array
import importlib.util
import logging
import math
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
import zipfile
from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal, QTimer, QUrl, QLocale

registro = logging.getLogger("brooh")
ES_WINDOWS, ES_MAC = sys.platform == "win32", sys.platform == "darwin"
SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


# ======================================================================
#  1. ARCHIVOS
# ======================================================================
CARPETA_VOZ = Path.home() / ".brooh" / "voz"
CARPETA_PIPER = CARPETA_VOZ / "piper"
CARPETA_AUDIOS = CARPETA_VOZ / "audios"
OIDOS = {"oido": CARPETA_VOZ / "whisper-base", "oido_preciso": CARPETA_VOZ / "whisper-small"}

# Piper: voz neuronal en español de México (licencia MIT el programa; la voz viene de rhasspy/piper-voices).
PIPER_PROGRAMA = "https://github.com/rhasspy/piper/releases/download/2023.11.14-2/piper_windows_amd64.zip"
PIPER_VOZ = "https://huggingface.co/rhasspy/piper-voices/resolve/7e394cbe8861b97c4b4bccbae60f2ce57dcd916f/es/es_MX/claude/high/es_MX-claude-high.onnx"
ARCHIVO_VOZ = CARPETA_VOZ / "es_MX-claude-high.onnx"
# Whisper «base» y «small» convertidos para faster-whisper (MIT). El preciso entiende más, pero tarda el triple.
WHISPER_ARCHIVOS = ["config.json", "model.bin", "tokenizer.json", "vocabulary.txt"]
WHISPER_URL = {"oido": "https://huggingface.co/Systran/faster-whisper-base/resolve/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66/",
               "oido_preciso": "https://huggingface.co/Systran/faster-whisper-small/resolve/536b0662742c02347bc0e980a01041f333bce120/"}
# Huellas SHA-256 de los archivos grandes: si lo descargado no coincide, Brooh lo tira y no lo usa.
HUELLAS = {
    "piper.zip": "f3c58906402b24f3a96d92145f58acba6d86c9b5db896d207f78dc80811efcea",     # si cambias PIPER_PROGRAMA, cambia esta
    "es_MX-claude-high.onnx": "3ef40a71ea63852cd8ab7e6fa7d2ecdcfa67a0b47c9c48e3f10e02ee02083ea0",
    "whisper-base/model.bin": "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9",
    "whisper-small/model.bin": "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671",
}
TOPE_PIPER_ZIP = 400 * 1048576           # el programa de voz no debería pesar más que esto

DESCARGAS = {   # qué se descarga, cuánto pesa (aprox.) y para qué
    "voz": {"nombre": "Voz natural", "peso": "≈ 85 MB", "para": "Una voz humana, en español de México."},
    "oido": {"nombre": "Oído Whisper", "peso": "≈ 145 MB", "para": "Brooh entiende lo que le dices al micrófono."},
    "oido_preciso": {"nombre": "Oído preciso", "peso": "≈ 486 MB", "para": "Entiende mejor nombres y frases, y tarda un poco más en contestar."},
}


from brooh_acciones import PISTA_OIDO, apps_instaladas, corregir_oido
from seguridad import coincide_sha256


def programa_piper():
    ruta = CARPETA_PIPER / ("piper.exe" if ES_WINDOWS else "piper")
    return ruta if ruta.exists() else None


def voz_natural_lista():
    """La voz natural solo se ofrece en Windows: el programa de Piper para Mac todavía falla en varios modelos.
    En Mac se usan las voces del sistema, que ya son muy buenas (Ajustes → Accesibilidad → Contenido leído)."""
    return ES_WINDOWS and programa_piper() is not None and ARCHIVO_VOZ.exists() and \
        ARCHIVO_VOZ.with_suffix(".onnx.json").exists()


def voz_natural_disponible():
    return ES_WINDOWS


def oido_disponible():
    """¿Esta versión de Brooh trae la librería de Whisper? (va dentro del instalador)"""
    return importlib.util.find_spec("faster_whisper") is not None


def oido_completo(que):
    return oido_disponible() and all((OIDOS[que] / a).exists() for a in WHISPER_ARCHIVOS)


def carpeta_oido():
    """El oído que se usa: el preciso si lo descargaste; si no, el normal; None si no hay ninguno."""
    return next((OIDOS[que] for que in ("oido_preciso", "oido") if oido_completo(que)), None)


def oido_listo():
    return carpeta_oido() is not None


def limpiar_para_voz(texto, tope=700):
    """Lo que se lee en voz alta: sin código, sin enlaces ni símbolos de Markdown, y no demasiado largo."""
    texto = re.sub(r"```.*?```", " Te dejé el código en la pantalla. ", texto, flags=re.S)
    texto = re.sub(r"`([^`]*)`", r"\1", texto)
    texto = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", texto)
    texto = re.sub(r"https?://\S+", "el enlace", texto)
    texto = re.sub(r"^\s*[#>*\-+]+\s*", "", texto, flags=re.M)
    texto = re.sub(r"[*_#|]+", "", texto)
    texto = re.sub(r"^\s*\d+\.\s*", "", texto, flags=re.M)
    texto = " ".join(texto.split())
    if len(texto) > tope:
        corte = texto.rfind(". ", 0, tope)
        texto = texto[:corte + 1 if corte > 200 else tope] + " El resto está en la pantalla."
    return texto


FIN_DE_FRASE = re.compile(r"[.!?:](?=\s)|\n")


def frases_listas(texto, desde=0, minimo=40):
    """Para hablar mientras el cerebro escribe: las frases completas que llegaron desde «desde».
    No corta dentro de un bloque de código ni de una orden [[…]] que aún no se cierran.
    Devuelve (las frases, hasta dónde se leyó); ("", desde) si todavía no hay suficiente."""
    if texto.count("```") % 2:
        texto = texto[:texto.rfind("```")]
    if texto.rfind("[[") > texto.rfind("]]"):
        texto = texto[:texto.rfind("[[")]
    finales = [m.end() for m in FIN_DE_FRASE.finditer(texto, desde)]
    if not finales or finales[-1] - desde < minimo:
        return "", desde
    return texto[desde:finales[-1]], finales[-1]


# ======================================================================
#  2. HABLAR
# ======================================================================
class HiloPiper(QThread):
    """Piper convierte el texto en un archivo .wav (tarda menos de un segundo por frase)."""
    listo = Signal(str)          # ruta del .wav ("" si falló)

    def __init__(self, texto, velocidad=1.0):
        super().__init__()
        self.texto, self.velocidad = texto, velocidad
        self.parar = False             # al cerrar Brooh: se corta Piper y el hilo termina solo (nunca a la fuerza)

    def run(self):
        try:
            CARPETA_AUDIOS.mkdir(parents=True, exist_ok=True)
            for viejo in sorted(CARPETA_AUDIOS.glob("*.wav"))[:-5]:      # se guardan solo los últimos 5
                viejo.unlink(missing_ok=True)
            salida = CARPETA_AUDIOS / f"{int(time.time() * 1000)}.wav"
            proceso = subprocess.Popen([str(programa_piper()), "--model", str(ARCHIVO_VOZ), "--output_file", str(salida),
                                        "--length_scale", f"{1 / max(0.5, self.velocidad):.2f}"],
                                       stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                       cwd=str(CARPETA_PIPER), creationflags=SIN_VENTANA)
            proceso.stdin.write(self.texto.encode("utf-8"))
            proceso.stdin.close()
            limite = time.monotonic() + 60
            while proceso.poll() is None:            # se revisa cada 50 ms si hay que parar
                if self.parar or time.monotonic() > limite:
                    proceso.kill()
                    proceso.wait()
                    self.listo.emit("")
                    return
                time.sleep(0.05)
            self.listo.emit(str(salida) if proceso.returncode == 0 and salida.exists() else "")
        except Exception:
            registro.exception("Voz: Piper falló")
            self.listo.emit("")


def envolvente(ruta, cada_ms=40):
    """Qué tan fuerte suena cada pedacito del audio (0 a 1): con eso Brooh mueve los ojos al hablar."""
    try:
        with wave.open(ruta, "rb") as audio:
            frecuencia, ancho = audio.getframerate(), audio.getsampwidth()
            muestras = array.array("h", audio.readframes(audio.getnframes())) if ancho == 2 else array.array("h")
    except Exception:
        return []
    paso = max(1, int(frecuencia * cada_ms / 1000))
    niveles = []
    for i in range(0, len(muestras), paso):
        trozo = muestras[i:i + paso]
        niveles.append(math.sqrt(sum(m * m for m in trozo[::4]) / max(1, len(trozo[::4]))) / 9000)
    tope = max(niveles or [1]) or 1
    return [min(1.0, n / tope) for n in niveles]


class Voz(QObject):
    """Brooh habla. Usa la voz natural si la descargaste; si no, la del sistema (siempre disponible)."""
    empezo = Signal()
    termino = Signal()

    def __init__(self, ajustes):
        super().__init__()
        self.ajustes = ajustes
        self.sistema = None            # QTextToSpeech (se crea la primera vez)
        self.reproductor = None        # QMediaPlayer para los .wav de Piper
        self.salida = None
        self.hilo = None               # el hilo de Piper de la frase actual
        self.fila = []                 # frases que esperan a Piper (la respuesta mientras se escribe)
        self.audios = []               # .wav listos que esperan a que termine el que suena
        self.hilos = set()             # TODOS los que siguen vivos: si Python suelta un QThread que corre, Brooh se cae
        self.niveles = []
        self.hablando = False
        self.inicio = 0.0

    # ---------- elegir voz ----------
    def _motor_sistema(self):
        if self.sistema is None:
            from PySide6.QtTextToSpeech import QTextToSpeech
            motores = QTextToSpeech.availableEngines()
            motor = "winrt" if "winrt" in motores else ("darwin" if "darwin" in motores else "")
            self.sistema = QTextToSpeech(motor) if motor else QTextToSpeech()
            self.sistema.stateChanged.connect(self._al_cambiar_sistema)
            self._poner_idioma()
        return self.sistema

    def _poner_idioma(self):
        tts = self.sistema
        espanol = [l for l in tts.availableLocales() if l.language() == QLocale.Spanish]
        preferido = next((l for l in espanol if l.territory() == QLocale.Mexico), espanol[0] if espanol else None)
        if preferido is not None:
            tts.setLocale(preferido)
        elegida = self.ajustes.get("voz_sistema", "")
        voces = tts.availableVoices()
        for voz in voces:
            if voz.name() == elegida:
                tts.setVoice(voz)
                break

    def voces_del_sistema(self):
        try:
            return [v.name() for v in self._motor_sistema().availableVoices()]
        except Exception:
            return []

    def usa_voz_natural(self):
        return self.ajustes.get("voz_tipo", "natural") == "natural" and voz_natural_lista()

    # ---------- hablar ----------
    def decir(self, texto):
        """Calla lo de antes y dice esto."""
        self.callar()
        self.seguir(texto)

    def seguir(self, texto):
        """Dice esto cuando termine lo que está diciendo: así habla la respuesta frase por frase mientras llega."""
        texto = limpiar_para_voz(texto)
        if not texto:
            return
        velocidad = float(self.ajustes.get("voz_velocidad", 1.0))
        if self.usa_voz_natural():
            self.fila.append(texto)
            if not self.hablando:
                self._empezar()
            self._preparar()
            return
        try:
            tts = self._motor_sistema()
            if not self.hablando:
                self._poner_idioma()
                tts.setRate(max(-1.0, min(1.0, (velocidad - 1.0) * 1.5)))
            tts.enqueue(texto)
            if not self.hablando:
                self._empezar()
        except Exception:
            registro.exception("Voz: no pude usar la voz del sistema")

    def _preparar(self):
        """Piper convierte la siguiente frase de la fila (una a la vez) mientras suena la anterior."""
        if self.hilo is not None or not self.fila:
            return
        hilo = HiloPiper(self.fila.pop(0), float(self.ajustes.get("voz_velocidad", 1.0)))
        self.hilos.add(hilo)         # el anterior (si sigue trabajando) queda guardado hasta que termine
        hilo.listo.connect(self._al_tener_audio)
        hilo.finished.connect(self._soltar_hilo)
        self.hilo = hilo
        hilo.start()

    def _empezar(self):
        self.hablando, self.inicio, self.niveles = True, time.monotonic(), []
        self.empezo.emit()

    def _soltar_hilo(self):
        hilo = self.sender()
        if hilo is not None:
            hilo.wait()
            self.hilos.discard(hilo)
        if hilo is self.hilo:
            self.hilo = None
            if self.hablando:
                self._preparar()
                self._sonar_siguiente()          # si esa frase falló y no queda nada más, termina

    def _al_tener_audio(self, ruta):
        if self.sender() is not self.hilo:          # el audio de una frase vieja (ya la callaste): no suena
            return
        if not self.hablando:
            return
        if ruta:
            self.audios.append(ruta)
        self._sonar_siguiente()

    def _sonar_siguiente(self):
        """Pone el siguiente .wav si no suena nada; si ya no queda nada por decir, termina."""
        from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
        if self.reproductor is not None and self.reproductor.playbackState() == QMediaPlayer.PlayingState:
            return
        if not self.audios:
            if self.hilo is None and not self.fila:
                self._terminar()
            return
        ruta = self.audios.pop(0)
        if self.reproductor is None:
            self.reproductor = QMediaPlayer(self)
            self.salida = QAudioOutput(self)
            self.reproductor.setAudioOutput(self.salida)
            self.reproductor.mediaStatusChanged.connect(self._al_cambiar_audio)
        self.niveles = envolvente(ruta)
        self.reproductor.setSource(QUrl.fromLocalFile(ruta))
        self.reproductor.play()
        self.inicio = time.monotonic()

    def _al_cambiar_audio(self, estado):
        from PySide6.QtMultimedia import QMediaPlayer
        if estado in (QMediaPlayer.EndOfMedia, QMediaPlayer.InvalidMedia) and self.hablando:
            self.reproductor.stop()
            self._sonar_siguiente()

    def _al_cambiar_sistema(self, estado):
        from PySide6.QtTextToSpeech import QTextToSpeech
        if estado in (QTextToSpeech.Ready, QTextToSpeech.Error) and self.hablando and not self.usa_voz_natural():
            self._terminar()

    def _terminar(self):
        if self.hablando:
            self.hablando = False
            self.termino.emit()

    def callar(self):
        self.fila.clear()
        self.audios.clear()
        if self.hilo is not None:
            try:
                self.hilo.listo.disconnect(self._al_tener_audio)
            except Exception:
                pass
        if self.reproductor is not None:
            self.reproductor.stop()
        if self.sistema is not None:
            self.sistema.stop()
        self._terminar()

    def nivel(self):
        """Qué tan fuerte habla ahora (0 a 1), para la animación de los ojos."""
        if not self.hablando:
            return 0.0
        if self.niveles and self.reproductor is not None:
            i = int(self.reproductor.position() / 40)
            return self.niveles[i] if i < len(self.niveles) else 0.0
        t = time.monotonic() - self.inicio            # voz del sistema: no da el volumen, se imita
        return 0.35 + 0.3 * abs(math.sin(t * 9.0)) * (0.6 + 0.4 * math.sin(t * 2.3))


# ======================================================================
#  3. ESCUCHAR
# ======================================================================
_MODELO_WHISPER = {}


def preparar_audio(datos, frecuencia=16000):
    """Lo que Whisper necesita para entenderte: solo tu voz (sin los silencios de los lados) y a buen volumen."""
    import numpy
    datos = datos - datos.mean() if len(datos) else datos
    paso = frecuencia // 50                                                    # pedacitos de 20 ms
    trozos = datos[:len(datos) // paso * paso].reshape(-1, paso)
    if len(trozos):
        fuerza = numpy.sqrt((trozos ** 2).mean(axis=1))
        voz = numpy.flatnonzero(fuerza > max(fuerza.max() * 0.08, numpy.percentile(fuerza, 20) * 1.6))
        if len(voz):
            datos = datos[max(0, (voz[0] - 15) * paso):(voz[-1] + 20) * paso]   # deja 0.3 s antes y 0.4 s después
    tope = numpy.abs(datos).max() if len(datos) else 0
    return (datos * min(40.0, 0.9 / tope)).astype(numpy.float32) if tope else datos


class HiloWhisper(QThread):
    """Whisper convierte tu voz en texto, en tu PC (la primera vez tarda un poco más: carga el modelo)."""
    listo = Signal(str)
    fallo = Signal(str)

    def __init__(self, audio, idioma="es"):
        super().__init__()
        self.audio, self.idioma = audio, idioma

    def run(self):
        try:
            import numpy
            from faster_whisper import WhisperModel
            carpeta = str(carpeta_oido())
            if carpeta not in _MODELO_WHISPER:
                _MODELO_WHISPER.clear()                   # uno a la vez en la memoria
                _MODELO_WHISPER[carpeta] = WhisperModel(carpeta, device="cpu", compute_type="int8")
            datos = numpy.frombuffer(self.audio, dtype=numpy.int16).astype(numpy.float32) / 32768.0
            en_espanol = self.idioma == "es"              # la pista son las palabras que más se le dicen a Brooh
            partes, _ = _MODELO_WHISPER[carpeta].transcribe(preparar_audio(datos), language=self.idioma, beam_size=5,
                                                           initial_prompt=PISTA_OIDO if en_espanol else None,
                                                           condition_on_previous_text=False)
            texto = " ".join(p.text.strip() for p in partes).strip()
            if en_espanol:
                texto = corregir_oido(texto, apps_instaladas())
            self.listo.emit(texto)
        except Exception:
            registro.exception("Voz: Whisper falló")
            self.fallo.emit("whisper")


class Oido(QObject):
    """Escucha el micrófono hasta que dejas de hablar y luego pasa tu voz a texto.
    estado: 'escuchando' → 'entendiendo' → (escuchado | fallo)."""
    estado = Signal(str)
    escuchado = Signal(str)
    fallo = Signal(str)          # sin_micro, sin_permiso, no_te_oi, sin_oido, whisper

    FRECUENCIA = 16000
    SILENCIO_FINAL = 1.3         # segundos de silencio después de hablar = terminaste
    ESPERA_MAXIMA = 7.0          # si no dices nada en 7 s, se detiene
    DURACION_MAXIMA = 25.0

    def __init__(self):
        super().__init__()
        self.fuente = None
        self.dispositivo = None
        self.datos = bytearray()
        self.nivel_actual = 0.0
        self.oyendo = False
        self.hablo = False
        self.inicio = self.ultimo_sonido = 0.0
        self.piso = None         # el ruido del cuarto: lo más callado que se ha oído
        self.hilo = None
        self.hilos = set()
        self.idioma = "es"
        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self._revisar)

    @property
    def ocupado(self):
        return self.oyendo or self.hilo is not None

    def empezar(self, idioma="es"):
        if self.ocupado:
            return
        self.idioma = idioma
        if not oido_listo():
            self.fallo.emit("sin_oido")
            return
        if ES_MAC and not self._permiso_mac():
            return
        from PySide6.QtMultimedia import QAudioFormat, QAudioSource, QMediaDevices
        entrada = QMediaDevices.defaultAudioInput()
        if entrada.isNull():
            self.fallo.emit("sin_micro")
            return
        formato = QAudioFormat()
        formato.setSampleRate(self.FRECUENCIA)
        formato.setChannelCount(1)
        formato.setSampleFormat(QAudioFormat.Int16)
        if not entrada.isFormatSupported(formato):
            self.fallo.emit("sin_micro")
            return
        self.datos = bytearray()
        self.fuente = QAudioSource(entrada, formato, self)
        self.dispositivo = self.fuente.start()
        if self.dispositivo is None:
            self.fallo.emit("sin_micro")
            return
        self.dispositivo.readyRead.connect(self._leer)
        self.oyendo, self.hablo = True, False
        self.inicio = self.ultimo_sonido = time.monotonic()
        self.piso = None
        self.reloj.start(100)
        self.estado.emit("escuchando")

    def _permiso_mac(self):
        """macOS pregunta una vez si Brooh puede usar el micrófono (el texto sale del Info.plist)."""
        from PySide6.QtCore import QMicrophonePermission, Qt
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        permiso = QMicrophonePermission()
        estado = app.checkPermission(permiso)
        if estado == Qt.PermissionStatus.Granted:
            return True
        if estado == Qt.PermissionStatus.Denied:
            self.fallo.emit("sin_permiso")
            return False
        app.requestPermission(permiso, self, self._al_responder_permiso)
        return False

    def _al_responder_permiso(self, permiso):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication
        if QApplication.instance().checkPermission(permiso) == Qt.PermissionStatus.Granted:
            self.empezar(self.idioma)
        else:
            self.fallo.emit("sin_permiso")

    def _leer(self):
        if self.dispositivo is None:
            return
        trozo = bytes(self.dispositivo.readAll().data())
        if not trozo:
            return
        self.datos.extend(trozo)
        muestras = array.array("h", trozo[:len(trozo) // 2 * 2])
        if not muestras:
            return
        rms = math.sqrt(sum(m * m for m in muestras[::2]) / max(1, len(muestras[::2])))
        if self.hay_voz(rms):
            self.hablo = True
            self.ultimo_sonido = time.monotonic()
        self.nivel_actual = min(1.0, rms / 4000)

    def hay_voz(self, rms):
        """¿Este pedacito es voz? Se compara con lo más callado que se ha oído, así puedes hablar desde el primer instante:
        entre palabra y palabra siempre hay un hueco que dice cómo suena tu cuarto."""
        self.piso = min(400.0, rms) if self.piso is None else min(rms, self.piso * 1.01 + 0.5)     # sube despacio si llega más ruido
        return rms > max(120.0, min(2500.0, self.piso * 2.5))

    def _revisar(self):
        ahora = time.monotonic()
        if self.hablo and ahora - self.ultimo_sonido > self.SILENCIO_FINAL:
            self.parar()
        elif not self.hablo and ahora - self.inicio > self.ESPERA_MAXIMA:
            self.cancelar()
            self.fallo.emit("no_te_oi")
        elif ahora - self.inicio > self.DURACION_MAXIMA:
            self.parar()

    def _cerrar_micro(self):
        self.reloj.stop()
        self.oyendo = False
        self.nivel_actual = 0.0
        if self.fuente is not None:
            self.fuente.stop()
            self.fuente.deleteLater()
        self.fuente = self.dispositivo = None

    def cancelar(self):
        self._cerrar_micro()
        self.datos = bytearray()
        self.estado.emit("")

    def parar(self):
        """Terminaste de hablar: ahora a entender."""
        if not self.oyendo:
            return
        self._cerrar_micro()
        if not self.hablo or len(self.datos) < self.FRECUENCIA:     # menos de medio segundo
            self.estado.emit("")
            self.fallo.emit("no_te_oi")
            return
        self.estado.emit("entendiendo")
        hilo = HiloWhisper(bytes(self.datos), self.idioma)
        self.hilos.add(hilo)             # (igual que en Voz: guardarlo hasta que termine)
        hilo.listo.connect(self._al_entender)
        hilo.fallo.connect(self._al_fallar_whisper)
        hilo.finished.connect(self._soltar_hilo)
        self.hilo = hilo
        hilo.start()

    def _al_entender(self, texto):
        self.estado.emit("")
        if texto.strip(" .,!¿?"):
            self.escuchado.emit(texto)
        else:
            self.fallo.emit("no_te_oi")

    def _al_fallar_whisper(self, tipo):
        self.estado.emit("")
        self.fallo.emit(tipo)

    def _soltar_hilo(self):
        hilo = self.sender()
        if hilo is not None:
            hilo.wait()
            self.hilos.discard(hilo)
        if hilo is self.hilo:
            self.hilo = None

    def nivel(self):
        return self.nivel_actual if self.oyendo else 0.0


ERRORES_VOZ = {
    "sin_micro": "No encontré un micrófono. Conecta uno e inténtalo otra vez.",
    "sin_permiso": ("Falta el permiso del micrófono. Activa Brooh en Ajustes del Sistema → Privacidad y seguridad → "
                    "Micrófono. ¿No aparece en la lista? Descarga la versión más nueva." if ES_MAC else
                    "Falta el permiso del micrófono. En Configuración → Privacidad y seguridad → Micrófono, activa "
                    "«Acceso al micrófono» y el de las aplicaciones de escritorio."),
    "no_te_oi": "No te escuché. Acércate un poco e inténtalo otra vez.",
    "sin_oido": "Para entenderte necesito descargar el oído: 145 MB. Funciona sin internet.",
    "whisper": "No te entendí. Inténtalo otra vez.",
}


# ======================================================================
#  4. DESCARGAS
# ======================================================================
def _dentro(carpeta, ruta):
    """Un archivo comprimido no debe poder escribir fuera de su carpeta (ataque «zip slip»)."""
    return Path(carpeta).resolve() in (Path(carpeta) / ruta).resolve().parents


class HiloDescargaVoz(QThread):
    avance = Signal(str, float)          # texto, fracción 0..1
    terminado = Signal(bool, str)        # salió bien, mensaje

    def __init__(self, que):
        super().__init__()
        self.que = que                   # "voz", "oido" u "oido_preciso"
        self.parar = False

    def _bajar(self, url, destino, texto, desde=0.0, hasta=1.0, tope=None):
        temporal = destino.with_name(destino.name + ".parcial")
        pedido = urllib.request.Request(url, headers={"User-Agent": "Brooh"})
        with urllib.request.urlopen(pedido, timeout=30) as respuesta, open(temporal, "wb") as archivo:
            total = int(respuesta.headers.get("Content-Length") or 0)
            bajado = 0
            while True:
                if self.parar:
                    raise InterruptedError
                trozo = respuesta.read(256 * 1024)
                if not trozo:
                    break
                archivo.write(trozo)
                bajado += len(trozo)
                if tope and bajado > tope:
                    raise ValueError("descarga demasiado grande")
                if total:
                    # los archivos chiquitos (menos de 1 MB) no dicen «0 de 0 MB»: solo «Terminando…»
                    medida = f"{bajado / 1048576:.0f} de {total / 1048576:.0f} MB" if total >= 1048576 else "terminando"
                    self.avance.emit(f"{texto} {medida}", desde + (hasta - desde) * bajado / total)
        esperada = HUELLAS.get(destino.name) or HUELLAS.get(f"{destino.parent.name}/{destino.name}")
        if esperada and not coincide_sha256(temporal, esperada):
            temporal.unlink(missing_ok=True)
            raise ValueError(f"huella SHA-256 distinta en {destino.name}")
        temporal.replace(destino)

    def run(self):
        CARPETA_VOZ.mkdir(parents=True, exist_ok=True)
        try:
            if self.que == "voz":
                comprimido = CARPETA_VOZ / "piper.zip"
                self._bajar(PIPER_PROGRAMA, comprimido, "Programa de voz:", 0.0, 0.25, tope=TOPE_PIPER_ZIP)
                shutil.rmtree(CARPETA_PIPER, ignore_errors=True)
                with zipfile.ZipFile(comprimido) as archivo:
                    for nombre in archivo.namelist():
                        if not _dentro(CARPETA_VOZ, nombre):
                            raise ValueError("archivo comprimido inseguro")
                    if sum(i.file_size for i in archivo.infolist()) > 2 * 1024 ** 3:
                        raise ValueError("archivo comprimido sospechoso")
                    archivo.extractall(CARPETA_VOZ)           # trae su carpeta «piper/»
                comprimido.unlink(missing_ok=True)
                self._bajar(PIPER_VOZ + ".json", ARCHIVO_VOZ.with_suffix(".onnx.json"), "Voz:", 0.25, 0.27)
                self._bajar(PIPER_VOZ, ARCHIVO_VOZ, "Voz:", 0.27, 1.0)
                listo = voz_natural_lista()
            else:
                carpeta = OIDOS[self.que]
                carpeta.mkdir(parents=True, exist_ok=True)
                pesos = {"model.bin": 0.95}
                hecho = 0.0
                for nombre in WHISPER_ARCHIVOS:
                    parte = pesos.get(nombre, 0.0167)
                    self._bajar(WHISPER_URL[self.que] + nombre, carpeta / nombre, "Oído:", hecho, hecho + parte)
                    hecho += parte
                listo = oido_completo(self.que)
            self.terminado.emit(listo, "Listo." if listo else "Algo no quedó bien. Inténtalo otra vez.")
        except InterruptedError:
            self.terminado.emit(False, "Descarga cancelada.")
        except Exception as error:
            registro.exception("Voz: descarga de %s", self.que)
            sin_red = isinstance(error, (urllib.error.URLError, TimeoutError, ConnectionError))
            self.terminado.emit(False, "No hay internet. Inténtalo más tarde." if sin_red
                                else "No pude terminar la descarga. Inténtalo otra vez.")


def borrar_descarga(que):
    if que == "voz":
        shutil.rmtree(CARPETA_PIPER, ignore_errors=True)
        for archivo in (ARCHIVO_VOZ, ARCHIVO_VOZ.with_suffix(".onnx.json")):
            archivo.unlink(missing_ok=True)
    else:
        _MODELO_WHISPER.clear()
        shutil.rmtree(OIDOS[que], ignore_errors=True)


def tamano_descarga(que):
    carpetas = [CARPETA_PIPER, ARCHIVO_VOZ] if que == "voz" else [OIDOS[que]]
    total = 0
    for ruta in carpetas:
        if ruta.is_file():
            total += ruta.stat().st_size
        elif ruta.is_dir():
            total += sum(r.stat().st_size for r in ruta.rglob("*") if r.is_file())
    return total
