import os
import sys
import json
import tempfile
import traceback
from datetime import datetime
import math
import random
import shutil
import subprocess
from pathlib import Path

try:
    import winreg   # solo existe en Windows
except ImportError:
    winreg = None

from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, QRect, QThread, Signal, QUrl
from PySide6.QtGui import (
    QPixmap, QPainter, QColor, QFont, QPainterPath, QPen, QCursor,
    QGuiApplication, QDesktopServices, QRegion, QIcon, QRadialGradient
)
from PySide6.QtWidgets import QApplication, QWidget, QFileDialog, QSystemTrayIcon, QMenu

# Cuando es .exe, PyInstaller guarda las imágenes en sys._MEIPASS
CARPETA = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))

# ------------------------------------------------------------------
#  AJUSTES (puedes cambiarlos)
# ------------------------------------------------------------------
COLAPSADO = (156, 40)       # tamaño de la isla cuando Brooh descansa (ancho, alto)
EXPANDIDO = (460, 184)      # tamaño cuando se abre
MARGEN_SUPERIOR = 6         # separación con el borde de arriba (modo fijo)
ESPERA_PARPADEO = (3000, 6000)
EXTENSIONES = {".doc", ".docx"}

# La ventana real es un poco más grande que la isla (para el rebote) y NO cambia de tamaño:
# solo se anima lo que se dibuja adentro. Eso es lo que lo hace fluido.
WIN_W, WIN_H = 490, 200
OX = (WIN_W - EXPANDIDO[0]) // 2     # dónde empieza el contenido dentro de la ventana

NEGRO = QColor("#000000")
BLANCO = QColor("#ffffff")
GRIS = QColor("#9a9a9a")
GRIS_OSC = QColor("#4a4a4a")
BORDE = QColor("#2a2a2a")

# Zonas clicables (coordenadas dentro de la isla abierta)
R_VOLVER = QRectF(150, 10, 92, 28)
ZONA_DROP = QRectF(150, 48, 290, 84)

CONFIG_RUTA = Path.home() / ".brooh" / "config.json"
CONFIG_VIEJA = Path.home() / ".broo" / "config.json"   # de cuando se llamaba Broo
NOMBRE_INICIO = "Brooh"          # nombre en el registro de Windows (inicio automático)
NOMBRE_VIEJO = "Broo"
CONFIG_BASE = {"abrir_al_pasar": True, "libre": False, "pos": None}
RUN_CLAVE = r"Software\Microsoft\Windows\CurrentVersion\Run"


# ------------------------------------------------------------------
#  INVENTARIO (agrega aquí nuevas herramientas)
#  "listo": True  -> se puede usar
#  sin "listo"    -> aparece bloqueado como "Próximamente"
# ------------------------------------------------------------------
INVENTARIO = [
    {"id": "word", "icono": "W", "nombre": "Word a PDF", "desc": "Convierte .docx", "listo": True},
    {"id": "recordatorios", "nombre": "Recordatorios", "desc": "Próximamente"},
    {"id": "tareas", "nombre": "Tareas del día", "desc": "Próximamente"},
    {"id": "chat", "nombre": "Pregúntale a Brooh", "desc": "Próximamente"},
    {"id": "unir_pdf", "nombre": "Unir PDFs", "desc": "Próximamente"},
]
# La rueda: centro abajo al medio, radio y ángulos (grados) de cada casilla
RUEDA_CENTRO = QPointF(295, 184)
RUEDA_RADIO = 104
RUEDA_ANGULOS = [150, 120, 90, 60, 30]
CASILLA_R = 24


def lerp(a, b, t):
    return a + (b - a) * t


def limitar(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def suave(x):
    """Empieza rápido y frena al final (ease-out)."""
    x = limitar(x)
    return 1 - (1 - x) ** 3


def rebote(x):
    """Se pasa un poquito y regresa: da la sensación de 'pop' (ease-out-back)."""
    x = limitar(x)
    c1 = 1.9
    return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2


def pos_casilla(i, avance=1.0):
    """Dónde va la casilla i en la rueda. avance 0 = en el centro, 1 = en su lugar."""
    ang = math.radians(lerp(90, RUEDA_ANGULOS[i], suave(avance)))
    r = RUEDA_RADIO * rebote(avance)
    return QPointF(RUEDA_CENTRO.x() + math.cos(ang) * r,
                   RUEDA_CENTRO.y() - math.sin(ang) * r)


def cargar_config():
    cfg = dict(CONFIG_BASE)
    try:
        # Si aún no existe la config nueva, usamos la de cuando se llamaba Broo
        ruta = CONFIG_RUTA if CONFIG_RUTA.exists() else CONFIG_VIEJA
        cfg.update(json.loads(ruta.read_text(encoding="utf-8")))
    except Exception:
        pass
    return cfg


def guardar_config(cfg):
    try:
        CONFIG_RUTA.parent.mkdir(exist_ok=True)
        datos = {k: v for k, v in cfg.items() if k != "inicio"}
        CONFIG_RUTA.write_text(json.dumps(datos), encoding="utf-8")
    except Exception as e:
        print("No pude guardar la configuración:", e)


# ------------------------------------------------------------------
#  INICIAR CON WINDOWS
# ------------------------------------------------------------------
def comando_inicio():
    if getattr(sys, "frozen", False):          # si algún día lo empaquetas como .exe
        return f'"{sys.executable}"'
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")     # pythonw = sin ventana negra de consola
    if pythonw.exists():
        exe = pythonw
    return f'"{exe}" "{Path(__file__).resolve()}"'


def inicio_automatico_activo():
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_CLAVE) as k:
            winreg.QueryValueEx(k, NOMBRE_INICIO)
        return True
    except OSError:
        pass
    # ¿Estaba activado con el nombre viejo? Lo pasamos al nombre nuevo.
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_CLAVE) as k:
            winreg.QueryValueEx(k, NOMBRE_VIEJO)
        return poner_inicio_automatico(True)
    except OSError:
        return False


def poner_inicio_automatico(activar):
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_CLAVE, 0, winreg.KEY_SET_VALUE) as k:
            try:
                winreg.DeleteValue(k, NOMBRE_VIEJO)    # limpiar el nombre viejo
            except FileNotFoundError:
                pass
            if activar:
                winreg.SetValueEx(k, NOMBRE_INICIO, 0, winreg.REG_SZ, comando_inicio())
            else:
                try:
                    winreg.DeleteValue(k, NOMBRE_INICIO)
                except FileNotFoundError:
                    pass
        return True
    except OSError as e:
        print("No pude cambiar el inicio automático:", e)
        return False


# ------------------------------------------------------------------
#  CONVERSIÓN WORD -> PDF
# ------------------------------------------------------------------
def buscar_libreoffice():
    for nombre in ("soffice", "libreoffice"):
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    candidatos = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    ]
    for c in candidatos:
        if Path(c).exists():
            return c
    return None


LOG_RUTA = Path.home() / ".brooh" / "errores.log"
TIEMPO_MAX = 120   # segundos máximos por documento antes de rendirse

# Script de PowerShell que maneja Word "a control remoto".
# Abre el documento en SOLO LECTURA y sin ventanas de aviso, así Word nunca se queda
# esperando una respuesta invisible. Las rutas llegan por variables de entorno
# para no tener problemas con espacios, acentos o comillas en los nombres.
SCRIPT_WORD = r"""
$ErrorActionPreference = 'Stop'
$w = New-Object -ComObject Word.Application
$w.Visible = $false
$w.DisplayAlerts = 0
try {
    $d = $w.Documents.Open($env:BROOH_ORIGEN, $false, $true, $false)
    $d.ExportAsFixedFormat($env:BROOH_DESTINO, 17)
    $d.Close(0)
} finally {
    $w.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($w)
}
"""


def registrar_error(texto):
    """Guarda el error completo en un archivo para poder investigarlo después."""
    try:
        LOG_RUTA.parent.mkdir(exist_ok=True)
        with LOG_RUTA.open("a", encoding="utf-8") as f:
            f.write(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}]\n{texto}\n")
    except Exception:
        pass


def correr(comando, env=None):
    """Ejecuta un programa externo con límite de tiempo. Nunca se queda colgado."""
    try:
        r = subprocess.run(comando, timeout=TIEMPO_MAX, capture_output=True, text=True,
                           env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"tardó más de {TIEMPO_MAX} s. Cierra Word/LibreOffice y reintenta")
    if r.returncode != 0:
        detalle = (r.stderr or r.stdout or "").strip()
        registrar_error(f"Comando: {comando[0]}\n{detalle}")
        raise RuntimeError(detalle.splitlines()[-1] if detalle else f"código {r.returncode}")


def convertir_a_pdf(origen: Path) -> Path:
    """Convierte un Word a PDF y lo guarda junto al original."""
    destino = origen.with_suffix(".pdf")

    # Opción 1: LibreOffice (gratis). Usa su propio perfil temporal para no chocar
    # con un LibreOffice que tengas abierto (si no, se queda trabado).
    soffice = buscar_libreoffice()
    if soffice:
        perfil = (Path(tempfile.gettempdir()) / "brooh_libreoffice").as_uri()
        correr([soffice, f"-env:UserInstallation={perfil}", "--headless",
                "--convert-to", "pdf", "--outdir", str(origen.parent), str(origen)])
        if destino.exists():
            return destino

    # Opción 2: Microsoft Word (con PowerShell, siempre con límite de tiempo)
    if sys.platform == "win32":
        env = dict(os.environ, BROOH_ORIGEN=str(origen), BROOH_DESTINO=str(destino))
        correr(["powershell", "-NoProfile", "-NonInteractive", "-Command", SCRIPT_WORD], env=env)
        if destino.exists():
            return destino
        raise RuntimeError("Word terminó pero no creó el PDF")

    raise RuntimeError("Necesitas LibreOffice (gratis) o Microsoft Word")


class Trabajo(QThread):
    """Convierte en segundo plano para que la isla no se congele."""
    avance = Signal(str)
    termino = Signal(list, list)

    def __init__(self, archivos):
        super().__init__()
        self.archivos = archivos

    def run(self):
        listos, errores = [], []
        for archivo in self.archivos:
            self.avance.emit(archivo.name)
            try:
                listos.append(convertir_a_pdf(archivo))
            except Exception as e:
                errores.append(f"{archivo.name}: {e}")
                registrar_error(f"{archivo}\n{traceback.format_exc()}")
        self.termino.emit(listos, errores)


# ------------------------------------------------------------------
#  LA ISLA DE BROOH
# ------------------------------------------------------------------
class Isla(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setFixedSize(WIN_W, WIN_H)

        self.cfg = cargar_config()
        self.cfg["inicio"] = inicio_automatico_activo()

        # Fuentes (se crean una sola vez para no gastar tiempo al dibujar)
        self.f_titulo = QFont("Segoe UI", 15, QFont.Bold)
        self.f_normal = QFont("Segoe UI", 10)
        self.f_chico = QFont("Segoe UI", 9)
        self.f_mini = QFont("Segoe UI", 8)
        self.f_boton = QFont("Segoe UI", 10, QFont.Bold)
        self.f_badge = QFont("Segoe UI", 17, QFont.Bold)
        self.f_engrane = QFont("Segoe UI Symbol", 16)
        self.f_z = [QFont("Segoe UI", 9, QFont.Bold), QFont("Segoe UI", 12, QFont.Bold)]

        self.cuadros = [QPixmap(str(r)) for r in sorted((CARPETA / "frames").glob("mando_*.png"))]
        if not self.cuadros:
            print("⚠ No encontré las imágenes en:", CARPETA / "frames")

        # Animación
        self.t = 0.0
        self.n = 0
        self.p = 0.0
        self.pv = 0.0
        self.abierto = False
        self.espera_cierre = 0
        self.mantener_ms = 0
        self.click_abierto = False
        self.parpadeo_idx = None
        self.ms_cuadro = 0
        self.espera_ms = random.randint(*ESPERA_PARPADEO)
        self._mascara = None

        # Pantallas y estado
        self.vista = "inicio"          # inicio, word_pdf, config
        self.estado = "reposo"         # reposo, convirtiendo, listo, error
        self.mensaje = ""
        self.cola = []                 # archivos esperando a que presiones "Convertir"
        self.carpeta_salida = None
        self.arrastrando = False
        self.dialogo = False
        self.trabajo = None
        self.zona_hover = None

        # Animación del inventario
        self.inv_ms = 0                            # ms desde que se abrió el inventario
        self.brillo = [0.0] * len(INVENTARIO)      # 0..1 qué tan "encendida" está cada casilla
        self.sacudir = [0.0] * len(INVENTARIO)     # 1 = sacudida fuerte, baja hasta 0

        # Mouse
        self.pulsado = False
        self.press_zona = None
        self.press_global = QPointF().toPoint()
        self.pos_ini = self.pos()
        self.arrastro = False

        self.aplicar_posicion()
        self.actualizar_mascara()
        self.crear_bandeja()

        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self.tick)
        self.reloj.start(12)

    # ---------- bandeja del sistema ----------
    def crear_bandeja(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        icono = QIcon(str(CARPETA / "frames" / "mando_01.png"))
        self.tray = QSystemTrayIcon(icono, self)
        self.tray.setToolTip("Brooh")
        self.menu_tray = QMenu()
        self.menu_tray.addAction("Mostrar / ocultar Brooh", self.alternar_visible)
        self.menu_tray.addAction("Salir", QApplication.quit)
        self.tray.setContextMenu(self.menu_tray)
        self.tray.activated.connect(self.al_clic_bandeja)
        self.tray.show()

    def al_clic_bandeja(self, motivo):
        if motivo == QSystemTrayIcon.Trigger:
            self.alternar_visible()

    def alternar_visible(self):
        if self.isVisible():
            self.ocultar_en_bandeja()
        else:
            self.aplicar_posicion()
            self.show()
            self.reloj.start(12)

    def ocultar_en_bandeja(self):
        if self.tray is None:
            return   # sin bandeja no se puede ocultar (así nunca lo pierdes)
        self.hide()
        self.reloj.stop()
        self.tray.showMessage("Brooh", "Sigo aquí en la bandeja. Dale clic a mi ícono para mostrarme.",
                              QSystemTrayIcon.Information, 3000)

    # ---------- posición ----------
    def aplicar_posicion(self):
        pantalla = QGuiApplication.primaryScreen().geometry()
        if self.cfg["libre"] and self.cfg["pos"]:
            x = int(self.cfg["pos"][0] - WIN_W // 2)
            y = int(self.cfg["pos"][1])
        else:
            x = pantalla.center().x() - WIN_W // 2
            y = pantalla.top() + MARGEN_SUPERIOR
        self.mover_dentro_de_pantalla(x, y)

    def mover_dentro_de_pantalla(self, x, y):
        vg = QGuiApplication.primaryScreen().virtualGeometry()
        x = min(max(x, vg.left()), vg.right() - WIN_W + 1)
        y = min(max(y, vg.top()), vg.bottom() - WIN_H + 1)
        self.move(x, y)

    # ---------- geometría de la isla dentro de la ventana ----------
    def geom_isla(self):
        pr = max(0.0, min(1.04, self.p))
        iw = int(lerp(COLAPSADO[0], EXPANDIDO[0], pr))
        ih = int(lerp(COLAPSADO[1], EXPANDIDO[1], pr))
        ix = (WIN_W - iw) // 2
        return ix, iw, ih

    def actualizar_mascara(self):
        # La máscara hace que lo transparente deje pasar los clics a lo que hay debajo
        ix, iw, ih = self.geom_isla()
        clave = (ix, iw, ih)
        if clave != self._mascara:
            self.setMask(QRegion(ix, 0, iw, ih))
            self._mascara = clave

    # ---------- reloj de animación ----------
    def tick(self):
        self.t += 0.012
        self.n += 1

        ix, iw, ih = self.geom_isla()
        rect = QRect(self.x() + ix, self.y(), iw, ih)
        pad_arriba = 6 if self.cfg["libre"] else 14
        if self.p > 0.5:
            zona = rect.adjusted(-16, -pad_arriba, 16, 20)
        else:
            zona = rect.adjusted(-30, -pad_arriba, 30, 16)
        sobre = zona.contains(QCursor.pos())

        ocupado = (self.arrastrando or self.dialogo
                   or (self.trabajo is not None and self.trabajo.isRunning()))
        quiere = sobre if self.cfg["abrir_al_pasar"] else (sobre and self.click_abierto)

        if quiere or ocupado:
            self.espera_cierre = 300
        else:
            self.espera_cierre -= 12
            if self.mantener_ms > 0:
                self.mantener_ms -= 12
        self.abierto = quiere or ocupado or self.espera_cierre > 0 or self.mantener_ms > 0
        if not self.abierto:
            self.click_abierto = False

        # Resorte rápido: despierta en una fracción de segundo
        objetivo = 1.0 if self.abierto else 0.0
        self.pv += (objetivo - self.p) * 0.32
        self.pv *= 0.68
        self.p += self.pv
        animando = abs(self.pv) > 0.002 or abs(objetivo - self.p) > 0.002
        self.actualizar_mascara()

        # Inventario: reloj de apertura, brillo al pasar el mouse y sacudidas
        if self.p < 0.5:
            self.inv_ms = 0
        elif self.vista == "inicio":
            self.inv_ms += 12
        for i, item in enumerate(INVENTARIO):
            meta = 1.0 if self.zona_hover == item["id"] else 0.0
            self.brillo[i] += (meta - self.brillo[i]) * 0.22
            self.sacudir[i] = max(0.0, self.sacudir[i] - 0.03)

        # Cuando se cierra del todo, vuelve al inventario
        if not self.abierto and self.p < 0.02:
            self.vista = "inicio"
            if self.estado in ("listo", "error"):
                self.estado = "reposo"

        # Parpadeo (solo despierto)
        if self.p > 0.5 and self.cuadros:
            if self.parpadeo_idx is None:
                self.espera_ms -= 12
                if self.espera_ms <= 0:
                    self.parpadeo_idx = 0
                    self.ms_cuadro = 0
            else:
                self.ms_cuadro += 12
                if self.ms_cuadro >= 70:
                    self.ms_cuadro = 0
                    self.parpadeo_idx += 1
                    if self.parpadeo_idx >= len(self.cuadros):
                        self.parpadeo_idx = None
                        self.espera_ms = random.randint(*ESPERA_PARPADEO)
        else:
            self.parpadeo_idx = None

        # Dormido y quieto: se redibuja poco para no gastar batería
        if animando or self.abierto or self.n % 3 == 0:
            self.update()

    # ---------- dibujo ----------
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform
                         | QPainter.TextAntialiasing)
        ix, iw, ih = self.geom_isla()
        pr = max(0.0, min(1.0, self.p))

        ruta = QPainterPath()
        radio = min(ih / 2, lerp(20, 30, pr))
        ruta.addRoundedRect(QRectF(ix + 0.5, 0.5, iw - 1, ih - 1), radio, radio)
        p.setPen(QPen(BORDE, 1))
        p.setBrush(NEGRO)
        p.drawPath(ruta)

        # El mando de Brooh
        cx = lerp(WIN_W / 2, OX + 76, pr)
        cy = ih / 2
        durmiendo = (not self.abierto) and pr < 0.35
        if self.cuadros:
            idx = (2 if len(self.cuadros) > 2 else 0) if durmiendo else (self.parpadeo_idx or 0)
            pix = self.cuadros[idx]
            w = lerp(42, 100, pr)
            h = w * pix.height() / pix.width()
            flotar = math.sin(self.t * 2) * (1.0 if durmiendo else 2.0)
            p.drawPixmap(QRectF(cx - w / 2, cy - h / 2 + flotar, w, h), pix, QRectF(pix.rect()))

        if durmiendo:
            for i, (dx, dy) in enumerate([(30, -2), (41, -12)]):
                brillo = 0.45 + 0.4 * math.sin(self.t * 2 + i)
                alfa = int(255 * max(0.0, min(1.0, brillo * (1 - pr * 3))))
                p.setPen(QColor(255, 255, 255, alfa))
                p.setFont(self.f_z[i])
                p.drawText(QPointF(cx + dx, cy + dy), "z")

        # Contenido (recortado a la forma de la isla mientras crece)
        a = max(0.0, min(1.0, (self.p - 0.5) / 0.4))
        if a > 0.01:
            p.save()
            p.setClipPath(ruta)
            p.translate(OX, 0)
            p.setOpacity(a)
            if self.vista == "inicio":
                self.pintar_inicio(p)
            elif self.vista == "config":
                self.pintar_config(p)
            else:
                self.pintar_word(p)
            p.restore()
        p.end()

    # ----- piezas de dibujo -----
    def boton(self, p, nombre, r, texto, primario=False):
        hover = self.zona_hover == nombre
        p.setFont(self.f_boton)
        if primario:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#d9d9d9") if hover else BLANCO)
            p.drawRoundedRect(r, 14, 14)
            p.setPen(NEGRO)
        else:
            p.setPen(QPen(QColor("#8a8a8a") if hover else GRIS_OSC, 1.2))
            p.setBrush(QColor(255, 255, 255, 22) if hover else QColor(0, 0, 0, 0))
            p.drawRoundedRect(r, 14, 14)
            p.setPen(BLANCO)
        p.drawText(r, Qt.AlignCenter, texto)

    def interruptor(self, p, fila, texto, activo, nombre):
        hover = self.zona_hover == nombre
        if hover:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 14))
            p.drawRoundedRect(fila, 12, 12)
        p.setFont(self.f_normal)
        p.setPen(BLANCO)
        p.drawText(QRectF(fila.x() + 10, fila.y(), fila.width() - 70, fila.height()),
                   Qt.AlignVCenter | Qt.AlignLeft, texto)
        pista = QRectF(fila.right() - 50, fila.y() + (fila.height() - 20) / 2, 40, 20)
        p.setPen(Qt.NoPen)
        p.setBrush(BLANCO if activo else QColor("#3a3a3a"))
        p.drawRoundedRect(pista, 10, 10)
        x = pista.right() - 18 if activo else pista.x() + 2
        p.setBrush(NEGRO if activo else GRIS)
        p.drawEllipse(QRectF(x, pista.y() + 2, 16, 16))

    def volver(self, p, titulo):
        hover = self.zona_hover == "volver"
        p.setFont(self.f_boton)
        p.setPen(BLANCO if hover else GRIS)
        p.drawText(R_VOLVER, Qt.AlignVCenter | Qt.AlignLeft, "‹  Inventario")
        p.setPen(BLANCO)
        p.setFont(self.f_boton)
        p.drawText(QRectF(255, 10, 185, 28), Qt.AlignVCenter | Qt.AlignRight, titulo)

    # ----- pantalla: inventario (rueda en semicírculo) -----
    def pintar_inicio(self, p):
        p.setPen(BLANCO)
        p.setFont(self.f_titulo)
        p.drawText(QPointF(150, 36), "Brooh")
        ancho = p.fontMetrics().horizontalAdvance("Brooh")
        p.setPen(GRIS)
        p.setFont(self.f_chico)
        p.drawText(QPointF(150 + ancho + 10, 36), "Inventario")

        # Engranaje de configuración
        z = self.zonas()["config"]
        p.setFont(self.f_engrane)
        p.setPen(BLANCO if self.zona_hover == "config" else GRIS)
        p.drawText(z, Qt.AlignCenter, "⚙")

        c = RUEDA_CENTRO
        abre = suave(self.inv_ms / 380)        # 0 -> 1 mientras se despliega el semicírculo

        # Semicírculo de fondo que se despliega desde abajo
        r_fondo = (RUEDA_RADIO + 36) * abre
        if r_fondo > 1:
            fondo = QRadialGradient(c, r_fondo)
            fondo.setColorAt(0.0, QColor(255, 255, 255, 30))
            fondo.setColorAt(0.7, QColor(255, 255, 255, 8))
            fondo.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(fondo)
            p.drawPie(QRectF(c.x() - r_fondo, c.y() - r_fondo, r_fondo * 2, r_fondo * 2), 0, 180 * 16)

            # Anillo punteado que gira despacio (toque de videojuego)
            r = RUEDA_RADIO * abre
            pen = QPen(QColor(255, 255, 255, 40), 1.2)
            pen.setDashPattern([2, 5])
            pen.setDashOffset(-self.t * 12)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(c.x() - r, c.y() - r, r * 2, r * 2), 0, 180 * 16)

        # Casillas: salen del centro una por una con un pequeño rebote
        for i, item in enumerate(INVENTARIO):
            av = limitar((self.inv_ms - 120 - i * 70) / 420)
            if av <= 0:
                continue
            pos = pos_casilla(i, av)
            if av >= 1:   # ya en su lugar: flota un poquito
                pos += QPointF(0, math.sin(self.t * 2.2 + i * 1.3) * 1.5)
            if self.sacudir[i] > 0:
                pos += QPointF(math.sin(self.sacudir[i] * 45) * 5 * self.sacudir[i], 0)
            escala = rebote(av) * (1 + 0.16 * self.brillo[i])
            self.pintar_casilla(p, item, pos, CASILLA_R * escala, limitar(av * 3), self.brillo[i])

        # Letrero central: qué herramienta estás señalando
        sel = next((it for it in INVENTARIO if it["id"] == self.zona_hover), None)
        caja = QRectF(c.x() - 75, c.y() - 38, 150, 20)
        p.setOpacity(p.opacity() * abre)
        if sel:
            p.setPen(BLANCO)
            p.setFont(self.f_boton)
            p.drawText(caja, Qt.AlignCenter, sel["nombre"])
            p.setPen(GRIS)
            p.setFont(self.f_mini)
            p.drawText(caja.translated(0, 17), Qt.AlignCenter,
                       sel["desc"] if sel.get("listo") else "🔒 " + sel["desc"])
        else:
            p.setPen(GRIS_OSC)
            p.setFont(self.f_mini)
            p.drawText(caja.translated(0, 9), Qt.AlignCenter, "Elige una herramienta")

    def pintar_casilla(self, p, item, pos, r, alfa, brillo):
        p.save()
        p.setOpacity(p.opacity() * alfa)
        circ = QRectF(pos.x() - r, pos.y() - r, r * 2, r * 2)

        # Aura cuando pasas el mouse
        if brillo > 0.02:
            aura = QRadialGradient(pos, r * 1.9)
            aura.setColorAt(0.5, QColor(255, 255, 255, int(70 * brillo)))
            aura.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(aura)
            p.drawEllipse(pos, r * 1.9, r * 1.9)

        if item.get("listo"):
            p.setPen(Qt.NoPen)
            p.setBrush(BLANCO)
            p.drawEllipse(circ)
            p.setPen(NEGRO)
            f = QFont(self.f_badge)
            f.setPointSizeF(max(1.0, 17 * r / CASILLA_R))
            p.setFont(f)
            p.drawText(circ, Qt.AlignCenter, item["icono"])
            if item["id"] == "word" and self.cola:   # globito con archivos en espera
                g = QRectF(pos.x() + r * 0.45, pos.y() - r * 1.15, 20, 20)
                p.setPen(QPen(NEGRO, 2))
                p.setBrush(BLANCO)
                p.drawEllipse(g)
                p.setPen(NEGRO)
                p.setFont(self.f_mini)
                p.drawText(g, Qt.AlignCenter, str(len(self.cola)))
        else:
            pen = QPen(QColor(255, 255, 255, int(70 + 120 * brillo)), 1.4)
            pen.setStyle(Qt.DashLine)
            p.setPen(pen)
            p.setBrush(QColor(20, 20, 20))
            p.drawEllipse(circ)
            p.setPen(QColor(255, 255, 255, int(90 + 140 * brillo)))
            f = QFont(self.f_titulo)
            f.setPointSizeF(max(1.0, 14 * r / CASILLA_R))
            p.setFont(f)
            p.drawText(circ, Qt.AlignCenter, "?")
        p.restore()

    # ----- pantalla: Word a PDF -----
    def pintar_word(self, p):
        self.volver(p, "Word  →  PDF")

        z = ZONA_DROP
        if self.arrastrando:
            pen = QPen(BLANCO, 2)
            relleno = QColor(255, 255, 255, 30)
        elif self.cola and self.estado == "reposo":
            pen = QPen(QColor("#8a8a8a"), 1.5)
            relleno = QColor(255, 255, 255, 14)
        else:
            pen = QPen(QColor("#5a5a5a"), 1.5)
            pen.setStyle(Qt.DashLine)
            relleno = QColor(255, 255, 255, 8)
        p.setPen(pen)
        p.setBrush(relleno)
        p.drawRoundedRect(z, 16, 16)

        area = z.adjusted(12, 4, -12, -4)
        ancho = int(area.width())
        p.setPen(BLANCO)
        p.setFont(self.f_normal)
        fm = p.fontMetrics()
        if self.arrastrando:
            texto = "Suéltalo aquí ✦"
        elif self.estado == "convirtiendo":
            puntos = "." * (int(self.t * 3) % 4)
            texto = f"Convirtiendo{puntos}\n{fm.elidedText(self.mensaje, Qt.ElideMiddle, ancho)}"
        elif self.estado == "listo":
            texto = f"✓ {fm.elidedText(self.mensaje, Qt.ElideMiddle, ancho - 20)}"
        elif self.estado == "error":
            texto = f"✗ {fm.elidedText(self.mensaje, Qt.ElideRight, ancho * 2)}"
        elif self.cola:
            p.setFont(self.f_chico)
            fm = p.fontMetrics()
            n = len(self.cola)
            lineas = [f"{n} archivo{'s' if n > 1 else ''} para convertir"]
            for r in self.cola[:2]:
                lineas.append("•  " + fm.elidedText(r.name, Qt.ElideMiddle, ancho - 16))
            if n > 2:
                lineas.append(f"+{n - 2} más")
            texto = "\n".join(lineas)
        else:
            texto = "Arrastra aquí tus archivos .docx\no haz clic para elegirlos"
        p.drawText(area, Qt.AlignCenter | Qt.TextWordWrap, texto)

        zonas = self.zonas()
        if "convertir" in zonas:
            self.boton(p, "convertir", zonas["convertir"], "Convertir a PDF", True)
        if "reintentar" in zonas:
            self.boton(p, "reintentar", zonas["reintentar"], "Reintentar", True)
        if "abrir" in zonas:
            self.boton(p, "abrir", zonas["abrir"], "Abrir carpeta", True)
        if "quitar" in zonas:
            self.boton(p, "quitar", zonas["quitar"], "Quitar")
        if "nuevo" in zonas:
            self.boton(p, "nuevo", zonas["nuevo"], "Otro archivo")

    # ----- pantalla: configuración -----
    def pintar_config(self, p):
        self.volver(p, "Configuración")
        zonas = self.zonas()
        self.interruptor(p, zonas["t_hover"], "Abrir al pasar el cursor", self.cfg["abrir_al_pasar"], "t_hover")
        self.interruptor(p, zonas["t_libre"], "Moverlo libremente", self.cfg["libre"], "t_libre")
        self.interruptor(p, zonas["t_inicio"], "Iniciar con Windows", self.cfg["inicio"], "t_inicio")
        self.boton(p, "ocultar", zonas["ocultar"], "Ocultar")
        self.boton(p, "centrar", zonas["centrar"], "Centrar")
        self.boton(p, "salir", zonas["salir"], "Salir")

    # ---------- zonas clicables ----------
    def zonas(self):
        if self.vista == "inicio":
            z = {"config": QRectF(410, 8, 36, 36)}
            for i, item in enumerate(INVENTARIO):
                c = pos_casilla(i)
                m = CASILLA_R + 4
                z[item["id"]] = QRectF(c.x() - m, c.y() - m, m * 2, m * 2)
            return z
        if self.vista == "config":
            return {
                "volver": R_VOLVER,
                "t_hover": QRectF(150, 44, 290, 32),
                "t_libre": QRectF(150, 78, 290, 32),
                "t_inicio": QRectF(150, 112, 290, 32),
                "ocultar": QRectF(150, 150, 92, 28),
                "centrar": QRectF(248, 150, 92, 28),
                "salir": QRectF(346, 150, 94, 28),
            }
        z = {"volver": R_VOLVER, "drop": ZONA_DROP}
        izq, der = QRectF(150, 142, 170, 30), QRectF(330, 142, 110, 30)
        if self.estado == "listo":
            z["abrir"], z["nuevo"] = izq, der
        elif self.estado == "error":
            if self.cola:
                z["reintentar"] = izq
            z["quitar"] = der
        elif self.estado == "reposo" and self.cola:
            z["convertir"], z["quitar"] = izq, der
        return z

    def zona_en(self, pos):
        if self.p < 0.8:
            return None
        local = QPointF(pos.x() - OX, pos.y())
        for nombre, r in self.zonas().items():
            if r.contains(local):
                return nombre
        return None

    def accion(self, nombre):
        if nombre == "config":
            self.vista = "config"
        elif nombre == "word":
            self.vista = "word_pdf"
        elif nombre == "volver":
            self.vista = "inicio"
            self.inv_ms = 0        # vuelve a reproducir la animación de la rueda
        elif any(it["id"] == nombre for it in INVENTARIO):
            # Herramienta bloqueada: se sacude como diciendo "todavía no"
            i = next(i for i, it in enumerate(INVENTARIO) if it["id"] == nombre)
            self.sacudir[i] = 1.0
        elif nombre == "drop":
            if self.estado in ("reposo", "error"):
                QTimer.singleShot(0, self.elegir_archivos)
        elif nombre in ("convertir", "reintentar"):
            self.iniciar(list(self.cola))
        elif nombre in ("quitar", "nuevo"):
            self.cola = []
            self.estado = "reposo"
        elif nombre == "abrir" and self.carpeta_salida:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.carpeta_salida)))
        elif nombre == "t_hover":
            self.cfg["abrir_al_pasar"] = not self.cfg["abrir_al_pasar"]
            guardar_config(self.cfg)
        elif nombre == "t_libre":
            self.cfg["libre"] = not self.cfg["libre"]
            guardar_config(self.cfg)
            self.aplicar_posicion()
        elif nombre == "t_inicio":
            if poner_inicio_automatico(not self.cfg["inicio"]):
                self.cfg["inicio"] = not self.cfg["inicio"]
        elif nombre == "centrar":
            self.cfg["pos"] = None
            guardar_config(self.cfg)
            pantalla = QGuiApplication.primaryScreen().geometry()
            self.mover_dentro_de_pantalla(pantalla.center().x() - WIN_W // 2,
                                          pantalla.top() + MARGEN_SUPERIOR)
        elif nombre == "ocultar":
            self.ocultar_en_bandeja()
        elif nombre == "salir":
            QApplication.quit()

    # ---------- mouse ----------
    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        self.pulsado = True
        self.arrastro = False
        self.press_global = event.globalPosition().toPoint()
        self.pos_ini = self.pos()
        self.press_zona = self.zona_en(event.position())

    def mouseMoveEvent(self, event):
        if self.pulsado and (event.buttons() & Qt.LeftButton):
            g = event.globalPosition().toPoint()
            d = g - self.press_global
            if (not self.arrastro and self.cfg["libre"] and self.press_zona is None
                    and d.manhattanLength() > 5):
                self.arrastro = True
                self.setCursor(Qt.ClosedHandCursor)
            if self.arrastro:
                self.mover_dentro_de_pantalla(self.pos_ini.x() + d.x(), self.pos_ini.y() + d.y())
            return
        zona = self.zona_en(event.position())
        self.zona_hover = zona
        if zona:
            self.setCursor(Qt.PointingHandCursor)
        elif self.cfg["libre"]:
            self.setCursor(Qt.OpenHandCursor)    # la manito de "agárrame"
        else:
            self.setCursor(Qt.ArrowCursor)

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.LeftButton or not self.pulsado:
            return
        self.pulsado = False
        if self.arrastro:
            self.arrastro = False
            self.cfg["pos"] = [self.x() + WIN_W // 2, self.y()]
            guardar_config(self.cfg)
            self.setCursor(Qt.OpenHandCursor)
            return
        zona = self.zona_en(event.position())
        if self.press_zona and zona == self.press_zona:
            self.accion(self.press_zona)
        elif self.press_zona is None and self.p < 0.5:
            self.click_abierto = True      # modo "abrir con clic"

    def leaveEvent(self, event):
        self.zona_hover = None

    # ---------- arrastrar y soltar archivos ----------
    def archivos_validos(self, mime):
        rutas = []
        for url in mime.urls():
            r = Path(url.toLocalFile())
            if r.suffix.lower() in EXTENSIONES and not r.name.startswith("~$"):
                rutas.append(r)
        return rutas

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.arrastrando = True
            if self.estado != "convirtiendo":
                self.vista = "word_pdf"

    def dragMoveEvent(self, event):
        event.acceptProposedAction()

    def dragLeaveEvent(self, event):
        self.arrastrando = False

    def dropEvent(self, event):
        self.arrastrando = False
        event.acceptProposedAction()
        archivos = self.archivos_validos(event.mimeData())
        if archivos:
            self.agregar(archivos)
        else:
            self.estado = "error"
            self.mensaje = "Solo acepto archivos .doc o .docx"
            self.mantener_ms = 3000

    def elegir_archivos(self):
        self.dialogo = True
        rutas, _ = QFileDialog.getOpenFileNames(
            None, "Elige tus documentos de Word", str(Path.home()), "Word (*.doc *.docx)"
        )
        self.dialogo = False
        archivos = [Path(r) for r in rutas if not Path(r).name.startswith("~$")]
        if archivos:
            self.agregar(archivos)

    # ---------- cola y conversión ----------
    def agregar(self, archivos):
        """Solo los deja en espera: no convierte hasta que presiones 'Convertir a PDF'."""
        if self.trabajo is not None and self.trabajo.isRunning():
            return
        if self.estado in ("listo", "error"):
            self.cola = []
            self.estado = "reposo"
        for a in archivos:
            if a not in self.cola:
                self.cola.append(a)
        self.vista = "word_pdf"
        self.mantener_ms = 6000

    def iniciar(self, archivos):
        if not archivos or (self.trabajo is not None and self.trabajo.isRunning()):
            return
        self.estado = "convirtiendo"
        self.mensaje = archivos[0].name
        self.trabajo = Trabajo(archivos)
        self.trabajo.avance.connect(self.al_avanzar)
        self.trabajo.termino.connect(self.al_terminar)
        self.trabajo.start()

    def al_avanzar(self, nombre):
        self.mensaje = nombre

    def al_terminar(self, listos, errores):
        if listos:
            self.estado = "listo"
            extra = f"  (+{len(listos) - 1} más)" if len(listos) > 1 else ""
            self.mensaje = listos[0].name + extra
            self.carpeta_salida = listos[0].parent
            self.cola = []
        else:
            self.estado = "error"
            self.mensaje = errores[0] if errores else "No se pudo convertir"
        self.mantener_ms = 6000


print("Iniciando Brooh...")
app = QApplication(sys.argv)
app.setQuitOnLastWindowClosed(False)   # sigue vivo aunque cierres el selector de archivos
isla = Isla()
isla.show()
sys.exit(app.exec())