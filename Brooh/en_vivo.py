"""Plática en vivo: Brooh te oye y te contesta al momento con la voz de Gemini, de Google.

Solo existe si la activas en Ajustes → Voz, con tu clave y tus 18 años confirmados. Tu voz viaja a Google por una conexión
cifrada mientras platican, y nada más entonces: al terminar se cierran el micrófono y la conexión. No guarda audio.
EnVivo solo conecta, oye y suena. Qué se hace con lo que se dijo lo decide ChatIA (brooh_ia.py)."""
import array
import base64
import json
import logging
import math
import re
import time

from PySide6.QtCore import QObject, QThread, QTimer, QUrl, QUrlQuery, Qt, Signal
from PySide6.QtMultimedia import QAudioFormat, QAudioSink, QAudioSource, QMediaDevices
from PySide6.QtWebSockets import QWebSocket

import brooh_voz

registro = logging.getLogger("brooh")

DIRECCION = "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
MODELO = "gemini-4-live"
VOCES = ("Puck", "Charon", "Kore", "Aoede")
OYE, HABLA = 16000, 24000          # muestras por segundo: lo que Google recibe y lo que devuelve
PACIENCIA = 8                      # segundos para conectar; si no, sigue el Brooh de tu PC
SIN_HABLAR, CON_MUSICA = 60, 12     # segundos callados y se cuelga: el micrófono no se queda mandando nada (ni tu música)
PARA_DESPEDIRSE = 8      # segundos: aunque Google no conteste o se alargue, tu adiós cuelga
MINUTOS_MAXIMO = 10
MOTIVOS = {1007: "Gemini no aceptó la conexión.", 1008: "Google no aceptó tu clave.", 1011: "Google llegó a su límite por ahora."}


def formato(frecuencia):
    f = QAudioFormat()
    f.setSampleRate(frecuencia)
    f.setChannelCount(1)
    f.setSampleFormat(QAudioFormat.Int16)
    return f


def fuerza(datos):
    muestras = array.array("h", datos[:len(datos) // 2 * 2])[::2]
    return math.sqrt(sum(m * m for m in muestras) / len(muestras)) if muestras else 0.0


def para_google(herramientas):
    """Las herramientas de Brooh, escritas como las pide Google. Espera la respuesta antes de seguir: así no dice «ya» sin saberlo."""
    def tipo(datos):
        return {k: tipo(v) if isinstance(v, dict) else v.upper() if k == "type" else v for k, v in datos.items()}
    salida = []
    for h in (h["function"] for h in herramientas):
        una = {"name": h["name"], "description": h["description"], "behavior": "BLOCKING"}
        if h["parameters"]["properties"]:
            una["parameters"] = tipo(h["parameters"])
        salida.append(una)
    return salida


class HiloSuVoz(QThread):
    """Aprende cómo suena la voz de Google, para no confundir su eco contigo."""

    def __init__(self, audio, cual):
        super().__init__()
        self.audio, self.cual = audio, cual

    def run(self):
        brooh_voz.aprender_su_voz(self.audio, HABLA, self.cual)


class EnVivo(QObject):
    oyo = Signal(str)                # lo que llevas dicho, conforme lo entiende
    dijo = Signal(str, str)          # terminó un turno: ("tu" o "brooh", todo lo que dijo)
    pidio = Signal(str, str, object) # quiere usar una herramienta: (número, nombre, datos). Se contesta con responder()
    acabo = Signal()                 # terminó de contestar y ya no suena
    termino = Signal(str, bool)      # se acabó: (por qué, o «»; ¿falló?)

    def __init__(self, padre=None, otra_voz=lambda: False, direccion=DIRECCION):
        super().__init__(padre)
        self.otra_voz, self.direccion = otra_voz, direccion      # otra_voz: si suena la voz de tu PC, no se la manda a Google
        self.activa = self.lista = False                         # lista: Google ya aceptó y está oyendo
        self.no_antes = 0.0                                      # si falló, hasta esta hora ni lo intenta
        self.con_musica = False
        self.clave = self.voz = self.microfono = ""              # el micrófono que elegiste («» = el de tu PC)
        self.fuente = self.micro = self.salida = self.flujo = self.hilo_quien = None
        self.hilos = set()
        self._limpiar()
        self.red = QWebSocket(parent=self)
        self.red.connected.connect(self._saludar)
        self.red.textMessageReceived.connect(self._al_llegar)
        self.red.binaryMessageReceived.connect(lambda datos: self._al_llegar(bytes(datos).decode("utf-8")))
        self.red.disconnected.connect(self._al_cortarse)
        self.red.errorOccurred.connect(lambda _: QTimer.singleShot(0, self._al_cortarse))      # deja que llegue antes el código de cierre
        self.reloj = QTimer(self, interval=20, timerType=Qt.PreciseTimer)
        self.reloj.timeout.connect(self._paso)

    def _limpiar(self):
        self.cola, self.encima, self.previo, self.muestra = bytearray(), bytearray(), bytearray(), bytearray()
        self.turno = self.descartar = self.se_va = self.quiza = self.falta_acabar = False      # turno: Google sigue mandando su respuesta
        self.adios, self.ya_no_oye = 0.0, False                  # cuándo te despediste, y si ya es seguro que terminaste de hablar
        self.tuyo = self.suyo = ""
        self.textos, self.recibido, self.sonado = [], 0, 0       # sus palabras y en qué momento del sonido va cada una
        self.por_responder = {}
        self.nivel_mio = self.nivel_suyo = self.ultima_voz = self.averiguado = 0.0

    # ---------- empezar y terminar ----------
    def empezar(self, clave, voz, instrucciones, herramientas, antes=b""):
        """antes: lo que ya alcanzaste a decir al llamarlo («Oye Brooh, pon música»), para que no lo repitas."""
        if self.activa:
            return
        self._limpiar()
        self.clave, self.voz = clave, voz if voz in VOCES else VOCES[0]
        self.saludo = {"setup": {"model": f"models/{MODELO}", "generationConfig": {
            "responseModalities": ["AUDIO"], "thinkingConfig": {"thinkingLevel": "MINIMAL"},
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": self.voz}}}},
            "systemInstruction": {"parts": [{"text": instrucciones}]}, "tools": [{"functionDeclarations": para_google(herramientas)}],
            "inputAudioTranscription": {}, "outputAudioTranscription": {}}}
        self.activa, self.lista, self.conecto = True, False, False
        self.inicio = self.ultima = time.monotonic()
        self.previo += antes
        brooh_voz.olvidar_su_voz(f"vivo {self.voz}")
        self.reloj.start()
        if not self._abrir_micro():
            return self.colgar("No encontré tu micrófono.", True)
        url, pregunta = QUrl(self.direccion), QUrlQuery()
        pregunta.addQueryItem("key", clave)              # Google la pide en la dirección: nunca se muestra ni se anota
        url.setQuery(pregunta)
        registro.info("Plática en vivo: conectando")
        self.red.open(url)

    def colgar(self, motivo="", fallo=False, pausa=120):
        if not self.activa:
            return
        self._cerrar_turno()
        self.activa = self.lista = False
        self.no_antes = time.monotonic() + pausa if fallo else 0.0
        self.reloj.stop()
        self._cerrar_micro()
        self._callar()
        self.red.abort()
        self.clave = ""
        self.cola, self.encima, self.previo, self.muestra = bytearray(), bytearray(), bytearray(), bytearray()
        registro.info("Plática en vivo: terminó%s", ", falló" if fallo else "")
        self.termino.emit(motivo, fallo)

    def despedirse(self, seguro=False):
        """Dijiste adiós: deja de oírte, se despide él también y cuelga."""
        self.se_va, self.adios, self.ya_no_oye = True, time.monotonic(), self.ya_no_oye or seguro

    def _al_cortarse(self):
        if not self.activa:
            return
        codigo = self.red.closeCode() if self.conecto else 0      # si no conectó, trae el código de la vez pasada
        codigo = getattr(codigo, "value", codigo)
        registro.warning("Plática en vivo: se cortó, código %s. %s", codigo, self.red.closeReason().replace(self.clave, "(clave)")[:200])
        if self.lista and codigo == 1008:                # ya la había aceptado: no es la clave
            codigo = 0
        self.colgar(MOTIVOS.get(codigo, "Se cortó la conexión con Google." if self.lista else "No pude conectar con Google."), True,
                    600 if codigo in MOTIVOS else 120)

    def _paso(self):
        """Cada 20 ms: le da sonido a la bocina y revisa si ya toca terminar."""
        ahora = time.monotonic()
        self._surtir()
        if not self.lista:
            if ahora - self.inicio > PACIENCIA:
                self.colgar("Google no contestó.", True)
            return
        if self.adios:
            self.ya_no_oye = self.ya_no_oye or bool(self.suyo) or ahora - self.adios > 1      # «ya me voy… a bañar» todavía no era un adiós
            if ahora - self.adios > PARA_DESPEDIRSE:
                return self.colgar()
        if self.sonando():
            self.ultima = ahora
            return
        if self.falta_acabar and not self.turno:
            self.falta_acabar = False
            self.acabo.emit()
        if self.se_va and not self.turno and not self.por_responder and ahora - self.ultima > (0.3 if not self.tuyo else 3):      # 3 s para que se despida
            self.colgar()
        elif ahora - self.ultima > (CON_MUSICA if self.con_musica else SIN_HABLAR):
            self.colgar()
        elif ahora - self.inicio > MINUTOS_MAXIMO * 60:
            self.colgar(f"Llevamos {MINUTOS_MAXIMO} minutos. Si quieres seguir, llámame otra vez.")

    # ---------- lo que se manda ----------
    def _mandar(self, datos):
        self.red.sendTextMessage(json.dumps(datos))

    def _saludar(self):
        self.conecto = True
        self._mandar(self.saludo)

    def _mandar_voz(self, datos):
        for i in range(0, len(datos), OYE * 2):
            trozo = base64.b64encode(bytes(datos[i:i + OYE * 2])).decode()
            self._mandar({"realtimeInput": {"audio": {"data": trozo, "mimeType": f"audio/pcm;rate={OYE}"}}})

    def responder(self, numero, texto):
        """Cómo le fue a la herramienta que pidió. Solo cuenta la primera respuesta."""
        nombre, self.ultima = self.por_responder.pop(numero, None), time.monotonic()
        if nombre is not None and self.lista:
            self._mandar({"toolResponse": {"functionResponses": [{"id": numero, "name": nombre, "response": {"output": texto}}]}})

    # ---------- tu micrófono ----------
    def _abrir_micro(self):
        entrada = brooh_voz.microfono(self.microfono)
        if entrada.isNull() or not entrada.isFormatSupported(formato(OYE)):
            return False
        self.fuente = QAudioSource(entrada, formato(OYE), self)
        self.micro = self.fuente.start()
        if self.micro is None:
            return False
        self.micro.readyRead.connect(lambda: self._al_oir(bytes(self.micro.readAll().data())) if self.micro is not None else None)
        return True

    def _cerrar_micro(self):
        self.micro = None
        if self.fuente is not None:
            self.fuente.stop()
            self.fuente.deleteLater()
            self.fuente = None

    def _al_oir(self, datos):
        if not self.activa or not datos:
            return
        if self.ya_no_oye:                               # te despediste: a Google solo le va silencio
            datos = bytes(len(datos))
        self.nivel_mio = min(1.0, fuerza(datos) / 4000)
        if not self.lista:                               # mientras conecta, guarda lo que vas diciendo
            self.previo += datos
            del self.previo[:-OYE * 2 * 15]
            return
        if not self.ya_no_oye and (self.sonando() or self.otra_voz()):      # se oiría a sí mismo: a Google le va silencio
            self.encima += datos
            del self.encima[:-OYE * 3]                   # 1.5 s
            self._averiguar()
            datos = bytes(len(datos))
        elif self.encima:
            self.encima.clear()
            self.quiza = False
        self._mandar_voz(datos)

    def _averiguar(self):
        """¿Le hablas encima? Lo averigua tu PC comparando voces, sin mandar nada."""
        ahora = time.monotonic()
        if (self.hilo_quien is not None or ahora - self.averiguado < 0.35 or len(self.encima) < OYE * 1.4 or not self.sonando()
                or fuerza(self.encima[-OYE:]) < 250 or not brooh_voz.descarga_lista("mi_voz")):
            return
        self.averiguado = ahora
        self.hilo_quien = brooh_voz.HiloInterrumpe(bytes(self.encima[-int(OYE * 2.4):]), 0)
        self.hilo_quien.listo.connect(self._al_averiguar)
        self._lanzar(self.hilo_quien)

    def _al_averiguar(self, _, eres_tu):
        self.hilo_quien = None
        if eres_tu == "quizá":                           # su eco a veces se te parece un momento: tiene que repetirse
            eres_tu, self.quiza = self.quiza, True
        elif not eres_tu:
            self.quiza = False
        if eres_tu and self.lista and self.sonando():
            self.interrumpir()

    def interrumpir(self):
        """Se calla en el momento y le manda a Google lo que le dijiste encima."""
        self.descartar = self.turno                      # lo que faltaba de esa respuesta ya no se oye
        self._callar()
        self.ultima_voz, dicho = 0.0, bytes(self.encima)
        self.encima.clear()
        self.quiza = False
        self._mandar_voz(dicho)

    def _lanzar(self, hilo):
        self.hilos.add(hilo)
        hilo.finished.connect(lambda: self.hilos.discard(hilo))
        hilo.start()

    # ---------- lo que llega ----------
    def _al_llegar(self, mensaje):
        if not self.activa:
            return
        mensaje = json.loads(mensaje)
        if "setupComplete" in mensaje and not self.lista:
            registro.info("Plática en vivo: lista en %.1f s", time.monotonic() - self.inicio)
            self.lista, self.ultima = True, time.monotonic()
            self._mandar_voz(self.previo)
            self.previo.clear()
        for llamada in (mensaje.get("toolCall") or {}).get("functionCalls") or []:
            self.ultima = time.monotonic()
            self.por_responder[llamada.get("id", "")] = llamada.get("name", "")
            self.pidio.emit(llamada.get("id", ""), llamada.get("name", ""), llamada.get("args") or {})
        contenido = mensaje.get("serverContent") or {}
        if contenido.get("interrupted"):
            self._callar()
            self._fin_de_turno()
        if not self.ya_no_oye and (dicho := (contenido.get("inputTranscription") or {}).get("text")):
            if self.suyo:                                # ya te había contestado: esto es otra cosa
                self._cerrar_turno()
            self.tuyo += dicho
            self.ultima, self.se_va, self.adios = time.monotonic(), False, 0.0
            self.oyo.emit(self.tuyo.strip())
        if not self.activa or self.descartar and not contenido.get("turnComplete"):
            return
        if dicho := (contenido.get("outputTranscription") or {}).get("text"):
            self._empieza_turno()
            self.suyo += dicho
            self.textos.append((self.recibido, dicho))
        for parte in (contenido.get("modelTurn") or {}).get("parts") or []:
            if sonido := (parte.get("inlineData") or {}).get("data"):
                self._empieza_turno()
                self._sonar(base64.b64decode(sonido))
        if contenido.get("turnComplete"):
            self._fin_de_turno()

    def _empieza_turno(self):
        if not self.turno and not self.cola:
            self.textos, self.recibido, self.sonado = [], 0, 0
        self.turno = self.falta_acabar = True

    def _fin_de_turno(self):
        self.turno = self.descartar = False
        self.ultima = time.monotonic()
        self._cerrar_turno()

    def _cerrar_turno(self):
        tuyo, suyo, self.tuyo, self.suyo = self.tuyo.strip(), self.suyo.strip(), "", ""
        for quien, dicho in (("tu", tuyo), ("brooh", suyo)):
            if dicho:
                self.dijo.emit(quien, dicho)

    # ---------- su voz ----------
    def _sonar(self, datos):
        if self.salida is None:
            self.salida = QAudioSink(QMediaDevices.defaultAudioOutput(), formato(HABLA), self)
            self.salida.setBufferSize(HABLA // 5 * 2)    # 0.2 s
            self.flujo = self.salida.start()
        if self.flujo is None:                           # no hay bocinas: se lee, pero no suena
            return
        self.recibido += len(datos)
        self.cola += datos
        if self.muestra is not None and brooh_voz.descarga_lista("mi_voz"):
            self.muestra += datos
            if len(self.muestra) > HABLA * 2 * 4:        # con 4 segundos ya sabe cómo suena
                self._lanzar(HiloSuVoz(bytes(self.muestra), f"vivo {self.voz}"))
                self.muestra = None
        self._surtir()

    def _surtir(self):
        if self.flujo is None:
            return
        if self.cola and (libre := self.salida.bytesFree() // 2 * 2) > 0:
            trozo = bytes(self.cola[:libre])
            hecho = max(0, self.flujo.write(trozo))
            del self.cola[:hecho]
            self.sonado += hecho
            self.nivel_suyo = min(1.0, fuerza(trozo) / 6000)
        if self.cola or self.salida.bytesFree() < self.salida.bufferSize():
            self.ultima_voz = time.monotonic()

    def sonando(self):
        return bool(self.cola) or time.monotonic() - self.ultima_voz < 0.4      # 0.4 s: el eco del cuarto

    def _callar(self):
        self.cola.clear()
        if self.salida is not None:
            self.salida.reset()
            self.salida.deleteLater()
            self.salida = self.flujo = None

    # ---------- para dibujarlo ----------
    def estado(self):
        """(qué hace, qué tan fuerte), como ChatIA.estado_brooh()."""
        if self.sonando():
            return "hablando", self.nivel_suyo
        return ("pensando", 0.0) if self.por_responder else ("escuchando", self.nivel_mio)

    def frase(self):
        """La frase que va diciendo, al ritmo de su voz."""
        dicho = "".join(texto for donde, texto in self.textos if donde <= self.sonado).strip() if self.sonando() else ""
        return re.split(r"(?<=[.!?])\s+", dicho)[-1][-100:]
