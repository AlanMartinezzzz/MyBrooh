"""Brooh IA — Fase 1.

La IA de Brooh vive en este archivo (main.py solo la abre). Partes:
  1. Ajustes y memoria       (~/.brooh/ia/)
  2. Los dos cerebros        Ollama en tu PC · la nube (Gemini) con tu clave
  3. El enrutador            decide qué cerebro responde
  4. Hilos                   hablar con los cerebros sin congelar a Brooh
  5. La barra                la ventana flotante donde escribes
  6. El atajo global         Ctrl + Shift + Espacio (Windows)
"""
import json
import logging
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QTimer, QRectF, QAbstractNativeEventFilter, QProcess, QUrl
from PySide6.QtGui import QColor, QPainter, QPainterPath, QGuiApplication, QDesktopServices, QLinearGradient, QCursor
from PySide6.QtWidgets import (QApplication, QWidget, QLineEdit, QTextBrowser, QPushButton, QLabel,
                               QVBoxLayout, QHBoxLayout, QComboBox, QProgressBar)

registro = logging.getLogger("brooh")

# ------------------------------------------------------------------
#  1. AJUSTES Y MEMORIA (todo se guarda en tu PC: ~/.brooh/ia/)
# ------------------------------------------------------------------
CARPETA_IA = Path.home() / ".brooh" / "ia"
ARCHIVO_AJUSTES = CARPETA_IA / "ajustes.json"
ARCHIVO_CONVERSACION = CARPETA_IA / "conversacion.json"
ARCHIVO_RECUERDOS = CARPETA_IA / "recuerdos.json"

AJUSTES_POR_DEFECTO = {
    "modo": "auto",            # "auto" (el enrutador decide), "local" (solo tu PC) o "nube" (solo la nube)
    "modelo_local": None,      # None = Brooh escoge según tu PC
    "clave_nube": "",          # tu clave gratis de Google AI Studio (Gemini). Se queda en tu PC.
    "modelo_nube": None,       # None = el "flash" más nuevo que tenga tu clave
}
MENSAJES_EN_MEMORIA = 30       # cuántos mensajes de la conversación se guardan
MENSAJES_AL_CEREBRO = 12       # cuántos se le mandan en cada pregunta (lo más reciente)
LETRAS_PARA_NUBE = 12_000      # en "auto": textos más largos que esto van a la nube (si hay clave)

OLLAMA = "http://127.0.0.1:11434"
NUBE = "https://generativelanguage.googleapis.com/v1beta"
MODELO_NUBE_RESPALDO = "gemini-2.5-flash"


def leer_json(ruta, por_defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return por_defecto
    except Exception:
        registro.exception("IA: no pude leer %s", ruta.name)
        return por_defecto


def guardar_json(ruta, datos):
    try:
        CARPETA_IA.mkdir(parents=True, exist_ok=True)
        temporal = ruta.with_suffix(".tmp")            # primero a un temporal: así nunca queda a medias
        temporal.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
        temporal.replace(ruta)
    except Exception:
        registro.exception("IA: no pude guardar %s", ruta.name)


def cargar_ajustes():
    ajustes = dict(AJUSTES_POR_DEFECTO)
    guardados = leer_json(ARCHIVO_AJUSTES, {})
    ajustes.update({k: v for k, v in guardados.items() if k in AJUSTES_POR_DEFECTO})
    return ajustes


class Memoria:
    """La conversación (para seguir donde te quedaste) y los recuerdos («recuerda que…»)."""

    def __init__(self):
        self.mensajes = leer_json(ARCHIVO_CONVERSACION, [])[-MENSAJES_EN_MEMORIA:]
        self.recuerdos = leer_json(ARCHIVO_RECUERDOS, [])

    def agregar(self, rol, texto):
        self.mensajes.append({"rol": rol, "texto": texto})
        self.mensajes = self.mensajes[-MENSAJES_EN_MEMORIA:]
        guardar_json(ARCHIVO_CONVERSACION, self.mensajes)

    def nueva_conversacion(self):
        self.mensajes = []
        guardar_json(ARCHIVO_CONVERSACION, [])

    def recordar(self, texto):
        texto = texto.strip().rstrip(".")
        if texto and texto not in self.recuerdos:
            self.recuerdos.append(texto)
            guardar_json(ARCHIVO_RECUERDOS, self.recuerdos)

    def olvidar_todo(self):
        self.recuerdos = []
        guardar_json(ARCHIVO_RECUERDOS, [])


PATRON_RECORDAR = re.compile(r"^\s*(recuerda|acuérdate de|acuerdate de|no olvides)\s+que\s+(.+)$", re.IGNORECASE | re.DOTALL)


def instrucciones(memoria):
    """Lo que la IA sabe antes de cada pregunta: quién es, la fecha y tus recuerdos."""
    hoy = time.strftime("%Y-%m-%d")
    texto = ("Eres Brooh, el asistente que vive arriba en la pantalla de la persona. Eres amable, claro y breve. "
             "Responde en el idioma en que te escriben (español si no sabes). Usa Markdown sencillo: listas y "
             "negritas, sin tablas enormes. Si no sabes algo, dilo; no inventes. "
             f"Hoy es {hoy}.")
    if memoria.recuerdos:
        texto += "\nLo que la persona te pidió recordar:\n" + "\n".join(f"- {r}" for r in memoria.recuerdos)
    return texto


# ------------------------------------------------------------------
#  2. LOS DOS CEREBROS
# ------------------------------------------------------------------
def pedir(url, datos=None, cabeceras=None, tiempo=10):
    """Una petición HTTP (GET si no hay datos, POST con JSON si hay). Devuelve la respuesta abierta."""
    cuerpo = json.dumps(datos).encode("utf-8") if datos is not None else None
    solicitud = urllib.request.Request(url, data=cuerpo, headers={"Content-Type": "application/json",
                                                                  "User-Agent": "Brooh", **(cabeceras or {})})
    return urllib.request.urlopen(solicitud, timeout=tiempo)


def modelos_ollama():
    """Los modelos que tienes en Ollama, o None si Ollama no está abierto."""
    try:
        with pedir(OLLAMA + "/api/tags", tiempo=1.5) as respuesta:
            return [m["name"] for m in json.loads(respuesta.read()).get("models", [])]
    except Exception:
        return None


def ollama_instalado():
    """¿Está el programa de Ollama en esta PC (aunque esté cerrado)?"""
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe").exists()
    if sys.platform == "darwin":
        return Path("/Applications/Ollama.app").exists()
    return any(Path(p, "ollama").exists() for p in os.environ.get("PATH", "").split(os.pathsep))


def abrir_ollama():
    """Si Ollama está instalado pero cerrado, lo abre (él se queda en la bandeja)."""
    if sys.platform == "win32":
        app = Path(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama app.exe")
        if app.exists():
            return QProcess.startDetached(str(app), [])[0]
    elif sys.platform == "darwin":
        return QProcess.startDetached("open", ["-a", "Ollama"])[0]
    return QProcess.startDetached("ollama", ["serve"])[0]


def memoria_de_la_pc_gb():
    try:
        if sys.platform == "win32":
            import ctypes

            class Estado(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            estado = Estado()
            estado.dwLength = ctypes.sizeof(Estado)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(estado))
            return estado.ullTotalPhys / 2 ** 30
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30
    except Exception:
        return 8.0


def modelo_recomendado():
    """El modelo que Brooh descarga si no tienes ninguno: más grande si tu PC aguanta."""
    return "qwen2.5:7b" if memoria_de_la_pc_gb() >= 12 else "qwen2.5:3b"


def modelo_local(ajustes, instalados):
    """El modelo que se usa: el que elegiste, el recomendado si ya está, o el primero que tengas."""
    if not instalados:
        return None
    for preferido in (ajustes.get("modelo_local"), modelo_recomendado()):
        if preferido and preferido in instalados:
            return preferido
    texto = [m for m in instalados if "embed" not in m]          # los "embed" no sirven para platicar
    return texto[0] if texto else None


def modelo_nube(clave, elegido=None):
    """El modelo «flash» más nuevo que acepta tu clave (así no se queda viejo)."""
    if elegido:
        return elegido
    try:
        with pedir(NUBE + "/models?pageSize=200", cabeceras={"x-goog-api-key": clave}, tiempo=8) as respuesta:
            modelos = json.loads(respuesta.read()).get("models", [])
        nombres = [m["name"].split("/")[-1] for m in modelos
                   if "generateContent" in m.get("supportedGenerationMethods", [])]
        flash = [n for n in nombres if re.fullmatch(r"gemini-[\d.]+-flash", n)]
        if flash:
            return max(flash, key=lambda n: [float(x) for x in re.findall(r"[\d.]+", n)[0].split(".") if x])
    except Exception as error:
        registro.info("IA: no pude ver los modelos de la nube (%s)", error)
    return MODELO_NUBE_RESPALDO


# ------------------------------------------------------------------
#  3. EL ENRUTADOR: ¿quién responde?
# ------------------------------------------------------------------
def elegir_cerebro(ajustes, local_listo, texto):
    """Devuelve ("local" | "nube", por qué) o (None, qué falta)."""
    hay_clave = bool(ajustes.get("clave_nube"))
    modo = ajustes.get("modo", "auto")
    if modo == "local":
        return ("local", "elegiste solo tu PC") if local_listo else (None, "falta_local")
    if modo == "nube":
        return ("nube", "elegiste solo la nube") if hay_clave else (None, "falta_clave")
    if hay_clave and len(texto) > LETRAS_PARA_NUBE:
        return "nube", "texto muy largo para tu PC"
    if local_listo:
        return "local", "rápido y privado"
    if hay_clave:
        return "nube", "tu PC aún no tiene cerebro"
    return None, "falta_todo"


# ------------------------------------------------------------------
#  4. HILOS (para que Brooh no se congele mientras la IA piensa)
# ------------------------------------------------------------------
class HiloEstado(QThread):
    """Revisa en segundo plano si Ollama está abierto y qué modelos tiene."""
    listo = Signal(object)

    def run(self):
        self.listo.emit(modelos_ollama())


class HiloPrecarga(QThread):
    """Sube el modelo a la memoria de la tarjeta antes de que preguntes (así la 1.ª respuesta no tarda)."""

    def __init__(self, modelo):
        super().__init__()
        self.modelo = modelo

    def run(self):
        try:
            with pedir(OLLAMA + "/api/generate", {"model": self.modelo, "keep_alive": "15m"}, tiempo=180) as respuesta:
                respuesta.read()
        except Exception as error:
            registro.info("IA: no pude precargar %s (%s)", self.modelo, error)


class HiloRespuesta(QThread):
    """Le pregunta a un cerebro y va mandando la respuesta en trocitos (como si escribiera)."""
    trozo = Signal(str)
    terminado = Signal(str)
    fallo = Signal(str)

    def __init__(self, cerebro, modelo, clave, sistema, mensajes):
        super().__init__()
        self.cerebro, self.modelo, self.clave = cerebro, modelo, clave
        self.sistema, self.mensajes = sistema, mensajes
        self.parar = False

    def run(self):
        texto = ""
        try:
            trozos = self.desde_ollama() if self.cerebro == "local" else self.desde_nube()
            for trozo in trozos:
                if self.parar:
                    break
                texto += trozo
                self.trozo.emit(trozo)
            self.terminado.emit(texto)
        except urllib.error.HTTPError as error:
            detalle = error.read().decode("utf-8", "replace")[:300]
            registro.warning("IA: la %s respondió %s: %s", self.cerebro, error.code, detalle)
            if self.cerebro == "nube" and error.code in (400, 401, 403):
                self.fallo.emit("Tu clave de la nube no funciona. Revísala en ⚙.")
            elif error.code == 429:
                self.fallo.emit("La nube dice que usaste mucho por hoy (límite gratis). Prueba más tarde o usa tu PC.")
            else:
                self.fallo.emit(f"La {'PC' if self.cerebro == 'local' else 'nube'} respondió con un error ({error.code}).")
        except Exception as error:
            registro.warning("IA: falló la %s (%s)", self.cerebro, error)
            self.fallo.emit("No pude hablar con " + ("Ollama: ¿sigue abierto?" if self.cerebro == "local"
                                                      else "la nube: ¿tienes internet?"))

    def desde_ollama(self):
        conversacion = [{"role": "system", "content": self.sistema}] + [
            {"role": "user" if m["rol"] == "tu" else "assistant", "content": m["texto"]} for m in self.mensajes]
        # (sin "num_ctx": Ollama elige el tamaño de memoria que cabe en tu tarjeta; pedir más lo hace lento)
        datos = {"model": self.modelo, "messages": conversacion, "stream": True, "keep_alive": "15m"}
        with pedir(OLLAMA + "/api/chat", datos, tiempo=180) as respuesta:
            for linea in respuesta:
                if self.parar:
                    return
                if linea.strip():
                    parte = json.loads(linea)
                    if parte.get("error"):
                        raise RuntimeError(parte["error"])
                    yield parte.get("message", {}).get("content", "")
                    if parte.get("done"):
                        return

    def desde_nube(self):
        contenidos = [{"role": "user" if m["rol"] == "tu" else "model", "parts": [{"text": m["texto"]}]}
                      for m in self.mensajes]
        datos = {"contents": contenidos, "systemInstruction": {"parts": [{"text": self.sistema}]}}
        url = f"{NUBE}/models/{self.modelo}:streamGenerateContent?alt=sse"
        with pedir(url, datos, cabeceras={"x-goog-api-key": self.clave}, tiempo=120) as respuesta:
            for linea in respuesta:
                if self.parar:
                    return
                linea = linea.decode("utf-8").strip()
                if linea.startswith("data:"):
                    parte = json.loads(linea[5:])
                    for candidato in parte.get("candidates", [])[:1]:
                        for pieza in candidato.get("content", {}).get("parts", []):
                            yield pieza.get("text", "")


ESTADOS_OLLAMA = {"pulling manifest": "Preparando la descarga…", "verifying sha256 digest": "Revisando que llegó completo…",
                  "writing manifest": "Guardando…", "success": "¡Listo!"}


class HiloDescarga(QThread):
    """Descarga un modelo en Ollama y avisa cuánto lleva."""
    avance = Signal(str, float, float)   # (qué está haciendo, bytes descargados, bytes en total; 0 = sin total)
    terminado = Signal(bool, str)

    def __init__(self, modelo):
        super().__init__()
        self.modelo = modelo

    def run(self):
        try:
            with pedir(OLLAMA + "/api/pull", {"model": self.modelo, "stream": True}, tiempo=3600) as respuesta:
                for linea in respuesta:
                    if not linea.strip():
                        continue
                    parte = json.loads(linea)
                    if parte.get("error"):
                        raise RuntimeError(parte["error"])
                    estado = parte.get("status", "")
                    self.avance.emit(ESTADOS_OLLAMA.get(estado, estado), float(parte.get("completed") or 0),
                                     float(parte.get("total") or 0))
            self.terminado.emit(True, "")
        except Exception as error:
            registro.warning("IA: no pude descargar %s (%s)", self.modelo, error)
            self.terminado.emit(False, str(error))


# ------------------------------------------------------------------
#  5. LA BARRA (la ventanita flotante)
# ------------------------------------------------------------------
ACCIONES_RAPIDAS = [
    ("resumir", "Resumir", "Resume esto en 5 puntos clave, claros y cortos:"),
    ("traducir", "Traducir", "Traduce esto al español (si ya está en español, tradúcelo al inglés). Solo la traducción:"),
    ("redactar", "Redactar", "Redacta esto de forma clara, correcta y natural, sin cambiar lo que quiero decir:"),
]
ANCHO_BARRA = 660
ALTO_RESPUESTA_MAX = 420


class BarraIA(QWidget):
    """La barra de Brooh IA: escribes arriba y la respuesta crece debajo."""

    def __init__(self, colores, fuente="Segoe UI"):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Brooh IA")
        self.ajustes = cargar_ajustes()
        self.memoria = Memoria()
        self.instalados = None             # None = Ollama cerrado; [] = abierto sin modelos
        self.hilo = self.hilo_estado = self.hilo_descarga = None
        self.respuesta_actual = ""
        self.fuente = fuente
        self.colores = {}

        caja = QVBoxLayout(self)
        caja.setContentsMargins(22, 18, 22, 16)
        caja.setSpacing(10)
        fila = QHBoxLayout()
        fila.setSpacing(10)
        self.ojos = QLabel("◕ ◕")
        self.ojos.setObjectName("ojos")
        self.campo = QLineEdit()
        self.campo.setPlaceholderText("Pregúntale a Brooh…  (Enter para enviar · Esc para cerrar)")
        self.campo.returnPressed.connect(self.enviar)
        self.boton_ajustes = self.boton("⚙", self.alternar_ajustes, "Ajustes de Brooh IA")
        fila.addWidget(self.ojos)
        fila.addWidget(self.campo, 1)
        fila.addWidget(self.boton_ajustes)
        caja.addLayout(fila)

        self.fila_acciones = QHBoxLayout()
        self.fila_acciones.setSpacing(6)
        for clave, nombre, _ in ACCIONES_RAPIDAS:
            self.fila_acciones.addWidget(self.boton(nombre, lambda _=False, c=clave: self.accion_rapida(c),
                                                    "Usa lo que escribiste o, si no hay nada, lo que copiaste",
                                                    chip=True))
        self.fila_acciones.addStretch(1)
        self.boton_nueva = self.boton("Nueva conversación", self.nueva_conversacion, "Empezar de cero", chip=True)
        self.fila_acciones.addWidget(self.boton_nueva)
        caja.addLayout(self.fila_acciones)

        self.respuesta = QTextBrowser()
        self.respuesta.setOpenExternalLinks(True)
        self.respuesta.hide()
        caja.addWidget(self.respuesta, 1)

        self.panel_ajustes = self.crear_panel_ajustes()
        self.panel_ajustes.hide()
        caja.addWidget(self.panel_ajustes)

        pie = QHBoxLayout()
        self.estado = QLabel("")
        self.estado.setObjectName("estado")
        self.boton_recuerdos = self.boton("", self.ver_recuerdos, "Lo que le pediste recordar", chip=True)
        pie.addWidget(self.estado, 1)
        pie.addWidget(self.boton_recuerdos)
        caja.addLayout(pie)

        self.aplicar_colores(colores)
        self.actualizar_pie()
        self.ajustar_alto()

    # ---------- piezas ----------
    def boton(self, texto, accion, ayuda="", chip=False):
        boton = QPushButton(texto)
        boton.setCursor(Qt.PointingHandCursor)
        boton.setToolTip(ayuda)
        boton.setObjectName("chip" if chip else "icono")
        boton.clicked.connect(accion)
        return boton

    def crear_panel_ajustes(self):
        panel = QWidget()
        caja = QVBoxLayout(panel)
        caja.setContentsMargins(0, 4, 0, 0)
        caja.setSpacing(8)
        fila = QHBoxLayout()
        fila.addWidget(QLabel("Quién responde:"))
        self.selector_modo = QComboBox()
        for clave, nombre in (("auto", "Automático (tu PC; lo muy largo a la nube)"), ("local", "Solo mi PC (privado)"),
                              ("nube", "Solo la nube")):
            self.selector_modo.addItem(nombre, clave)
        self.selector_modo.setCurrentIndex(max(0, self.selector_modo.findData(self.ajustes["modo"])))
        self.selector_modo.currentIndexChanged.connect(self.cambiar_modo)
        fila.addWidget(self.selector_modo, 1)
        caja.addLayout(fila)

        self.texto_local = QLabel("")
        self.texto_local.setWordWrap(True)
        caja.addWidget(self.texto_local)
        fila = QHBoxLayout()
        self.boton_local = self.boton("", self.accion_local, chip=True)
        self.barra_descarga = QProgressBar()
        self.barra_descarga.setTextVisible(False)
        self.barra_descarga.setFixedHeight(6)
        self.barra_descarga.hide()
        fila.addWidget(self.boton_local)
        fila.addWidget(self.barra_descarga, 1)
        caja.addLayout(fila)

        nube = QLabel("Nube (opcional): pega tu clave gratis de Google AI Studio. Se guarda solo en tu PC. "
                      "Ojo: lo que mandes a la nube lo recibe Google.")
        nube.setWordWrap(True)
        caja.addWidget(nube)
        fila = QHBoxLayout()
        self.campo_clave = QLineEdit(self.ajustes["clave_nube"])
        self.campo_clave.setEchoMode(QLineEdit.Password)
        self.campo_clave.setPlaceholderText("Tu clave (empieza con AIza…)")
        fila.addWidget(self.campo_clave, 1)
        fila.addWidget(self.boton("Guardar", self.guardar_clave, chip=True))
        fila.addWidget(self.boton("Conseguir clave", lambda: QDesktopServices.openUrl(
            QUrl("https://aistudio.google.com/apikey")), "Se abre en tu navegador", chip=True))
        caja.addLayout(fila)
        return panel

    def aplicar_colores(self, colores):
        """colores: {"claro": bool, "acento": QColor, "fondo": (rgb arriba, rgb abajo)} — vienen del estilo de Brooh."""
        self.colores = colores
        claro = colores.get("claro", False)
        acento = colores.get("acento", QColor(79, 179, 230))
        texto = "#16161c" if claro else "#eceef4"
        suave = "#5c5c68" if claro else "#aab0bc"
        vidrio = "rgba(0,0,0,0.05)" if claro else "rgba(255,255,255,0.07)"
        vidrio_encima = "rgba(0,0,0,0.10)" if claro else "rgba(255,255,255,0.14)"
        self.setStyleSheet(f"""
            QWidget {{ color: {texto}; font-family: '{self.fuente}'; font-size: 10pt; }}
            QLabel#ojos {{ color: {acento.name()}; font-size: 15pt; font-weight: bold; }}
            QLabel#estado {{ color: {suave}; font-size: 8.5pt; }}
            QLineEdit {{ background: {vidrio}; border: 1px solid {vidrio_encima}; border-radius: 12px;
                         padding: 9px 12px; font-size: 11pt; selection-background-color: {acento.name()}; }}
            QLineEdit:focus {{ border: 1px solid {acento.name()}; }}
            QPushButton#chip {{ background: {vidrio}; border: none; border-radius: 11px; padding: 5px 12px; font-size: 9pt; }}
            QPushButton#chip:hover {{ background: {vidrio_encima}; }}
            QPushButton#icono {{ background: transparent; border: none; font-size: 14pt; padding: 2px 6px; color: {suave}; }}
            QPushButton#icono:hover {{ color: {acento.name()}; }}
            QTextBrowser {{ background: transparent; border: none; font-size: 10.5pt; }}
            QComboBox {{ background: {vidrio}; border: none; border-radius: 8px; padding: 4px 8px; }}
            QProgressBar {{ background: {vidrio}; border: none; border-radius: 3px; }}
            QProgressBar::chunk {{ background: {acento.name()}; border-radius: 3px; }}
            QScrollBar:vertical {{ width: 6px; background: transparent; }}
            QScrollBar::handle:vertical {{ background: {vidrio_encima}; border-radius: 3px; }}
            QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
        """)
        self.update()

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        caja = QRectF(self.rect()).adjusted(6, 6, -6, -6)
        for i in range(6, 0, -1):                                  # sombrita suave
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(0, 0, 0, 7))
            pintor.drawRoundedRect(caja.adjusted(-i, -i + 2, i, i + 2), 22 + i, 22 + i)
        arriba, abajo = self.colores.get("fondo", ((36, 38, 48), (20, 21, 27)))
        degradado = QLinearGradient(caja.topLeft(), caja.bottomLeft())
        degradado.setColorAt(0, QColor(*arriba))
        degradado.setColorAt(1, QColor(*abajo))
        ruta = QPainterPath()
        ruta.addRoundedRect(caja, 22, 22)
        pintor.fillPath(ruta, degradado)
        acento = QColor(self.colores.get("acento", QColor(79, 179, 230)))
        acento.setAlpha(90 if self.hilo is not None else 40)        # el borde brilla mientras piensa
        pintor.setPen(acento)
        pintor.setBrush(Qt.NoBrush)
        pintor.drawRoundedRect(caja, 22, 22)
        pintor.end()

    # ---------- mostrar y esconder ----------
    def mostrar(self, texto=None):
        pantalla = (QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()).availableGeometry()
        self.ajustar_alto()
        self.move(pantalla.center().x() - self.width() // 2, pantalla.top() + int(pantalla.height() * 0.18))
        self.show()
        self.raise_()
        self.activateWindow()
        self.campo.setFocus()
        if texto:
            self.campo.setText(texto)
        self.revisar_estado()

    def alternar(self):
        if self.isVisible() and self.isActiveWindow():
            self.hide()
        else:
            self.mostrar()

    def keyPressEvent(self, evento):
        if evento.key() == Qt.Key_Escape:
            if self.hilo is not None:
                self.hilo.parar = True                 # Esc también corta una respuesta larga
            else:
                self.hide()
            return
        super().keyPressEvent(evento)

    def ajustar_alto(self):
        alto = 132
        if self.respuesta.isVisible():
            documento = self.respuesta.document()
            documento.setTextWidth(ANCHO_BARRA - 60)
            alto += min(ALTO_RESPUESTA_MAX, int(documento.size().height()) + 16) + 10
        if self.panel_ajustes.isVisible():
            alto += self.panel_ajustes.sizeHint().height() + 10
        self.setFixedSize(ANCHO_BARRA, alto)

    # ---------- estado de los cerebros ----------
    def revisar_estado(self):
        if self.hilo_estado is not None:
            return
        self.hilo_estado = HiloEstado()
        self.hilo_estado.listo.connect(self.al_saber_estado)
        self.hilo_estado.finished.connect(lambda: setattr(self, "hilo_estado", None))
        self.hilo_estado.start()

    def al_saber_estado(self, instalados):
        self.instalados = instalados
        self.actualizar_pie()
        self.precargar()

    def precargar(self):
        """Si responde tu PC, el modelo se carga ya (y se queda 15 min); no se repite si se cargó hace poco."""
        modelo = self.modelo()
        cerebro, _ = elegir_cerebro(self.ajustes, modelo is not None, "")
        if cerebro != "local" or time.monotonic() - getattr(self, "precargado", -999) < 600:
            return
        self.precargado = time.monotonic()
        self.hilo_precarga = HiloPrecarga(modelo)
        self.hilo_precarga.start()

    def modelo(self):
        return modelo_local(self.ajustes, self.instalados or [])

    def actualizar_pie(self):
        modelo = self.modelo()
        if self.instalados is None:
            local = ("Ollama está cerrado: ábrelo para que piense en tu PC." if ollama_instalado() else
                     "Para pensar en tu PC (gratis y privado) instala Ollama; luego Brooh descarga su cerebro.")
            boton = "Abrir Ollama" if ollama_instalado() else "Instalar Ollama"
        elif modelo is None:
            local = f"Ollama está listo. Falta descargar el cerebro ({modelo_recomendado()}, unos 2–5 GB, una sola vez)."
            boton = "Descargar cerebro"
        else:
            local = f"Tu PC piensa con {modelo}."
            boton = "Revisar otra vez"
        if self.hilo_descarga is None:                       # (durante una descarga, ese texto es el del avance)
            self.texto_local.setText("🖥 " + local)
            self.boton_local.setText(boton)
        nube = "con nube" if self.ajustes.get("clave_nube") else "sin nube"
        self.estado.setText(f"🖥 {modelo or 'tu PC sin cerebro'} · ☁ {nube}  —  ⚙ para cambiarlo")
        n = len(self.memoria.recuerdos)
        self.boton_recuerdos.setText(f"🧠 {n} recuerdo{'s' if n != 1 else ''}")
        self.boton_recuerdos.setVisible(n > 0)

    def accion_local(self):
        if self.instalados is None:
            if ollama_instalado():
                abrir_ollama()
                QTimer.singleShot(4000, self.revisar_estado)
                self.texto_local.setText("🖥 Abriendo Ollama…")
            else:
                QDesktopServices.openUrl(QUrl("https://ollama.com/download"))
                self.texto_local.setText("🖥 Instálalo desde la página que abrí y luego toca «Revisar otra vez».")
                self.boton_local.setText("Revisar otra vez")
        elif self.modelo() is None:
            self.descargar_modelo(modelo_recomendado())
        else:
            self.revisar_estado()

    def descargar_modelo(self, modelo):
        if self.hilo_descarga is not None:
            return
        self.hilo_descarga = HiloDescarga(modelo)
        self.hilo_descarga.avance.connect(self.al_avanzar_descarga)
        self.hilo_descarga.terminado.connect(self.al_terminar_descarga)
        self.boton_local.setText("Descargando…")
        self.boton_local.setEnabled(False)
        self.barra_descarga.show()
        self.descarga = {"hecho": 0.0, "cuando": time.monotonic(), "velocidad": 0.0, "texto": ""}
        self.reloj_descarga = QTimer(self)                     # cada 2 s: ¿sigue avanzando?
        self.reloj_descarga.timeout.connect(self.revisar_descarga)
        self.reloj_descarga.start(2000)
        self.hilo_descarga.start()

    def al_avanzar_descarga(self, estado, hecho, total):
        d = self.descarga
        if total > 0:
            ahora = time.monotonic()
            if total != d.get("total"):                         # otro pedazo del modelo (cada uno trae su total)
                d.update(total=total, hecho=0.0, velocidad=0.0, cuando=ahora)
            if hecho > d["hecho"]:                              # llegaron datos nuevos: calcular la velocidad
                segundos = max(0.5, ahora - d["cuando"])
                d["velocidad"] = 0.7 * d["velocidad"] + 0.3 * (hecho - d["hecho"]) / segundos if d["hecho"] else 0.0
                d["hecho"], d["cuando"] = hecho, ahora
            self.barra_descarga.setRange(0, 1000)
            self.barra_descarga.setValue(int(hecho / total * 1000))
            d["texto"] = (f"🖥 Descargando el cerebro: {hecho / total * 100:.0f} % "
                          f"({hecho / 2 ** 30:.2f} de {total / 2 ** 30:.2f} GB)")
            velocidad = f" · {d['velocidad'] / 2 ** 20:.1f} MB/s" if d["velocidad"] > 0 else ""
            if time.monotonic() - d["cuando"] < 4:              # trabada: mejor no mostrar una velocidad vieja
                self.texto_local.setText(d["texto"] + velocidad)
        else:
            self.barra_descarga.setRange(0, 0)                    # "pensando" sin porcentaje
            d["texto"] = "🖥 " + (estado or "Preparando…")
            d["cuando"] = time.monotonic()
            self.texto_local.setText(d["texto"])

    def revisar_descarga(self):
        """Si pasan 15 s sin llegar nada, avisa que va lenta (Ollama reintenta solo los pedazos trabados)."""
        quieto = time.monotonic() - self.descarga["cuando"]
        if quieto > 15:
            self.texto_local.setText(self.descarga["texto"] + f"\n⏳ Va lenta ({int(quieto)} s sin avanzar), pero sigue: "
                                     "Ollama reintenta solo los últimos pedazos. Puedes cerrar esta barra.")

    def al_terminar_descarga(self, bien, error):
        self.hilo_descarga = None
        self.reloj_descarga.stop()
        self.boton_local.setEnabled(True)
        self.barra_descarga.hide()
        if not bien:
            self.texto_local.setText("🖥 No se pudo descargar: " + error[:120])
        self.revisar_estado()

    # ---------- ajustes ----------
    def alternar_ajustes(self):
        self.panel_ajustes.setVisible(not self.panel_ajustes.isVisible())
        if self.panel_ajustes.isVisible():
            self.revisar_estado()
        self.ajustar_alto()

    def cambiar_modo(self):
        self.ajustes["modo"] = self.selector_modo.currentData()
        guardar_json(ARCHIVO_AJUSTES, self.ajustes)
        self.actualizar_pie()

    def guardar_clave(self):
        self.ajustes["clave_nube"] = self.campo_clave.text().strip()
        self.ajustes["modelo_nube"] = None
        guardar_json(ARCHIVO_AJUSTES, self.ajustes)
        self.actualizar_pie()
        self.mostrar_texto("Listo: guardé tu clave. " if self.ajustes["clave_nube"] else "Quité la clave de la nube.")

    # ---------- preguntar ----------
    def accion_rapida(self, clave):
        pedido = next(p for c, _, p in ACCIONES_RAPIDAS if c == clave)
        texto = self.campo.text().strip() or QGuiApplication.clipboard().text().strip()
        if not texto:
            self.mostrar_texto("Escribe o copia (Ctrl + C) el texto primero, y vuelve a tocar el botón.")
            return
        self.campo.clear()
        self.preguntar(f"{pedido}\n\n{texto}", mostrar=f"**{dict((c, n) for c, n, _ in ACCIONES_RAPIDAS)[clave]}:** "
                                                       f"{texto[:160]}{'…' if len(texto) > 160 else ''}")

    def enviar(self):
        texto = self.campo.text().strip()
        if not texto or self.hilo is not None:
            return
        self.campo.clear()
        if texto.lower().rstrip(".!") in ("olvida todo", "olvídalo todo", "olvidalo todo"):   # sin preguntarle a nadie
            self.memoria.olvidar_todo()
            self.actualizar_pie()
            self.mostrar_texto("Listo, olvidé todo lo que me pediste recordar.")
            return
        recordar = PATRON_RECORDAR.match(texto)
        if recordar:
            self.memoria.recordar(recordar.group(2))
            self.actualizar_pie()
        self.preguntar(texto)

    def preguntar(self, texto, mostrar=None):
        if self.hilo is not None:                      # todavía está respondiendo lo anterior
            return
        cerebro, motivo = elegir_cerebro(self.ajustes, self.modelo() is not None, texto)
        if cerebro is None:
            self.mostrar_texto({
                "falta_local": "Elegiste «Solo mi PC», pero tu PC aún no tiene cerebro. Toca ⚙ para prepararlo.",
                "falta_clave": "Elegiste «Solo la nube», pero falta tu clave. Toca ⚙ para pegarla.",
                "falta_todo": "Todavía no tengo cerebro 🙂 Toca ⚙: instala Ollama (gratis, en tu PC) "
                              "o pega una clave gratis de la nube.",
            }[motivo])
            if not self.panel_ajustes.isVisible():
                self.alternar_ajustes()
            return
        self.memoria.agregar("tu", texto)
        modelo = self.modelo() if cerebro == "local" else self.ajustes.get("modelo_nube")
        if cerebro == "nube" and not modelo:
            modelo = self.ajustes["modelo_nube"] = modelo_nube(self.ajustes["clave_nube"])
            guardar_json(ARCHIVO_AJUSTES, self.ajustes)
        registro.info("IA: responde %s (%s) porque %s", cerebro, modelo, motivo)
        self.pregunta_visible = mostrar or texto
        self.respuesta_actual = ""
        self.quien = ("🖥 Tu PC · " if cerebro == "local" else "☁ Nube · ") + modelo
        self.hilo = HiloRespuesta(cerebro, modelo, self.ajustes.get("clave_nube", ""), instrucciones(self.memoria),
                                  self.memoria.mensajes[-MENSAJES_AL_CEREBRO:])
        self.hilo.trozo.connect(self.al_llegar_trozo)
        self.hilo.terminado.connect(self.al_terminar)
        self.hilo.fallo.connect(self.al_fallar)
        self.hilo.finished.connect(self.al_soltar_hilo)
        self.estado.setText(self.quien + " · pensando…  (Esc para parar)")
        self.pintar_respuesta()
        self.hilo.start()
        self.update()

    def al_llegar_trozo(self, trozo):
        self.respuesta_actual += trozo
        self.pintar_respuesta()

    def al_terminar(self, texto):
        if texto.strip():
            self.memoria.agregar("brooh", texto)
        self.pintar_respuesta()
        self.estado.setText(self.quien)

    def al_fallar(self, mensaje):
        self.respuesta_actual = f"😕 {mensaje}"
        self.pintar_respuesta()
        self.estado.setText(self.quien + " · falló")

    def al_soltar_hilo(self):
        self.hilo = None
        self.update()

    def pintar_respuesta(self):
        pregunta = getattr(self, "pregunta_visible", "")
        texto = f"> {pregunta}\n\n{self.respuesta_actual or '…'}" if pregunta else self.respuesta_actual
        barra = self.respuesta.verticalScrollBar()
        abajo = barra.value() >= barra.maximum() - 4
        self.respuesta.setMarkdown(texto)
        self.respuesta.show()
        self.ajustar_alto()
        if abajo:
            barra.setValue(barra.maximum())

    def mostrar_texto(self, texto):
        self.pregunta_visible = ""
        self.respuesta_actual = texto
        self.pintar_respuesta()

    def nueva_conversacion(self):
        if self.hilo is not None:
            self.hilo.parar = True
        self.memoria.nueva_conversacion()
        self.pregunta_visible, self.respuesta_actual = "", ""
        self.respuesta.hide()
        self.ajustar_alto()
        self.campo.setFocus()

    def ver_recuerdos(self):
        if not self.memoria.recuerdos:
            return
        lista = "\n".join(f"- {r}" for r in self.memoria.recuerdos)
        self.mostrar_texto(f"**Lo que me pediste recordar:**\n\n{lista}\n\n"
                           "Para enseñarme algo nuevo escribe «recuerda que …». "
                           "Para borrar todo escribe **olvida todo**.")

    def closeEvent(self, evento):
        evento.ignore()
        self.hide()



# ------------------------------------------------------------------
#  6. EL ATAJO GLOBAL (Ctrl + Shift + Espacio, desde cualquier app)
# ------------------------------------------------------------------
class AtajoGlobal(QAbstractNativeEventFilter):
    """Windows avisa con un mensaje WM_HOTKEY cuando presionas el atajo, aunque Brooh no esté adelante.
    En Mac todavía no (se abre desde la barra de Brooh)."""
    WM_HOTKEY = 0x0312
    ID = 0xB100

    def __init__(self, al_presionar):
        super().__init__()
        self.al_presionar = al_presionar
        self.activo = False
        if sys.platform != "win32":
            return
        import ctypes
        MOD_CONTROL, MOD_SHIFT, MOD_NOREPEAT, VK_SPACE = 0x2, 0x4, 0x4000, 0x20
        self.activo = bool(ctypes.windll.user32.RegisterHotKey(None, self.ID, MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT, VK_SPACE))
        if self.activo:
            QApplication.instance().installNativeEventFilter(self)
            registro.info("IA: atajo Ctrl + Shift + Espacio listo")
        else:
            registro.info("IA: otro programa ya usa Ctrl + Shift + Espacio")

    def nativeEventFilter(self, tipo, mensaje):
        if self.activo and bytes(tipo) in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
            from ctypes import wintypes
            msg = wintypes.MSG.from_address(int(mensaje))
            if msg.message == self.WM_HOTKEY and msg.wParam == self.ID:
                QTimer.singleShot(0, self.al_presionar)
                return True, 0
        return False, 0

    def quitar(self):
        if self.activo:
            import ctypes
            ctypes.windll.user32.UnregisterHotKey(None, self.ID)
            QApplication.instance().removeNativeEventFilter(self)
            self.activo = False
