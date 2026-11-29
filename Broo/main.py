import os # interactuar con el sistema operativo 
import sys # libreria de python, da acceso a variables y funciones del sistema
import json # carga el modulo estandar de python, formato JSON (codificacion y decodificacion)
import tempfile # crea archivos y directorios temporales de forma segura
import traceback # extraer, formatear e imprimir, depuracion y manejor de errores
from datetime import datetime #fecha actual
import math # funciones y constantes matematicas
import random # aleatoriedad
import shutil # operaciones de alto nivl con archivos y directorios 
import subprocess # comandos del sistema y programas externos
from pathlib import Path # trabaja con rutas del sistema de archivos orientada a objetos



# ---------- winreg solamente existe en windows ----------#
try:
    import winreg   
except ImportError:
    winreg = None # aplica solamente a windws nada mas
# -------------------------------------------------------------------#



# ------------------------ PySide6 3 modulos (QtCore, QtGui, QtWidgets) -----------------------------#
# QtCore - el motor: lo que no se ve; tiempos, hilos, opciones
# QtGui - la pintura: colores, fuentes imagenes y como dibujar
#QtWidgets - las ventandas: elementos del interfaz
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, QRect, QThread, Signal, QUrl
from PySide6.QtGui import (
    QPixmap, QPainter, QColor, QFont, QPainterPath, QPen, QCursor,
    QGuiApplication, QDesktopServices, QRegion, QIcon, QRadialGradient, QPolygonF, QImage, QBitmap
)
from PySide6.QtWidgets import QApplication, QWidget, QFileDialog, QSystemTrayIcon, QMenu

# Cuando es .exe, PyInstaller guarda las imágenes en sys._MEIPASS
CARPETA = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
# ---------------------------------------------------------------------------------------------------#



# ------------------------------------------------------------------
#  AJUSTES (Cambiar si queremos )
# ------------------------------------------------------------------
COLAPSADO = (100, 46)       # tamaño de la isla cuando Brooh descansa (ancho, alto)
EXPANDIDO = (360, 156)      # tamaño de la pantalla cuando Brooh despierta (ancho, alto)
MARGEN_SUPERIOR = 0         # separación con el borde de arriba (modo fijo)
TRAPECIO_ARRIBA, TRAPECIO_ABAJO, TRAPECIO_ALTO = 100, 76, 38   # forma de Brooh dormido (ancho arriba, ancho abajo, alto)
ESPERA_PARPADEO = (3000, 6000)
EXTENSIONES = {".doc", ".docx"}

# La ventana real es un poco más grande que la isla (para el rebote) y NO cambia de tamaño:
# solo se anima lo que se dibuja adentro. Eso es lo que lo hace fluido.
WIN_W, WIN_H = 400, 180
# La pantalla de Brooh despierto (debe coincidir con diseño/generar_despierto.py)
PANT_X = (WIN_W - EXPANDIDO[0]) / 2     # dónde empieza la pantalla dentro de la ventana

NEGRO = QColor("#000000")
BLANCO = QColor("#ffffff")
GRIS = QColor("#9a9a9a")
GRIS_OSC = QColor("#4a4a4a")
BORDE = QColor("#2a2a2a")
LUZ_AZUL = QColor(110, 170, 255)      # luz de los botones presionados
OJO = QColor(220, 235, 255)
TEXTO = QColor(226, 232, 242)
TEXTO_GRIS = QColor(120, 126, 140)
ROJO = QColor(240, 120, 120)

# Zonas clicables (coordenadas dentro de la isla abierta)

CONFIG_RUTA = Path.home() / ".brooh" / "config.json"
CONFIG_VIEJA = Path.home() / ".broo" / "config.json"   # de cuando se llamaba Broo
NOMBRE_INICIO = "Brooh"          # nombre en el registro de Windows (inicio automático)
NOMBRE_VIEJO = "Broo"
CONFIG_BASE = {"abrir_al_pasar": True, "libre": False, "pos": None}
RUN_CLAVE = r"Software\Microsoft\Windows\CurrentVersion\Run"


# ------------------------------------------------------------------
#  INVENTARIO nuevas herrmamientas a implementar
#  "listo": True  -> se puede usar
#  sin "listo"    -> aparece bloqueado como "Próximamente"
# ------------------------------------------------------------------
INVENTARIO = [
    {"id": "word", "icono": "doc", "nombre": "Word a PDF", "desc": "Convierte .docx", "listo": True},
    {"id": "recordatorios", "icono": "bell", "nombre": "Recordatorios", "desc": "Próximamente"},
    {"id": "tareas", "icono": "check", "nombre": "Tareas del día", "desc": "Próximamente"},
    {"id": "chat", "icono": "chat", "nombre": "Pregúntale a Brooh", "desc": "Próximamente"},
    {"id": "unir_pdf", "nombre": "Unir PDFs", "desc": "Próximamente"},
]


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


def R(x0, y0, x1, y1):
    """Rectángulo dentro de la pantalla (x = 0 es el borde izquierdo de la pantalla)."""
    return QRectF(PANT_X + x0, y0, x1 - x0, y1 - y0)


# Dónde va cada cosa dentro de la pantalla (en píxeles)
ARRIBA = 14                          # dónde empieza el contenido
BARRA_Y = EXPANDIDO[1] - 26          # centro de la barra de botones de abajo
RADIO_BOTON = 13
BARRA = [                            # (zona, ícono, x del centro)
    ("word", "doc", 60), ("recordatorios", "bell", 94), ("tareas", "check", 128), ("chat", "chat", 162),
    ("opciones", "gear", 246), ("salir", "power", 280),
]
SEPARADOR_X = 210
VISTA = [("tema", "◐", "Tema"), ("centrar", "◎", "Centrar"), ("ocultar", "–", "Ocultar")]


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

        # Brooh dormido (neumórfico). Las sombras ya vienen dibujadas en la imagen.
        self.dormido_base = QPixmap(str(CARPETA / "frames" / "dormido_base.png"))
        self.dormido_ojos = QPixmap(str(CARPETA / "frames" / "dormido_ojos.png"))

        # Brooh despierto (la pantalla). La silueta sirve para que los clics fuera de ella pasen de largo.
        self.despierto_base = QPixmap(str(CARPETA / "frames" / "despierto_base.png"))
        silueta = QImage(str(CARPETA / "frames" / "despierto_silueta.png"))
        if not silueta.isNull():
            silueta = silueta.scaled(WIN_W, WIN_H)
            self.region_despierto = QRegion(QBitmap.fromImage(silueta.createAlphaMask()))
        else:
            self.region_despierto = QRegion(0, 0, WIN_W, WIN_H)
        self.f_pant = QFont("Segoe UI", 8)
        self.f_pant_b = QFont("Segoe UI", 9, QFont.Bold)
        self.f_simbolo = QFont("Segoe UI Symbol", 9)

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
        self.vista = "inicio"          # inicio, word_pdf, config, pronto, aviso
        self.estado = "reposo"         # reposo, convirtiendo, listo, error
        self.mensaje = ""
        self.cola = []                 # archivos esperando a que presiones "Convertir"
        self.carpeta_salida = None
        self.arrastrando = False
        self.dialogo = False
        self.trabajo = None
        self.zona_hover = None

        # Animación de los botones del mando
        self.aviso = ("", "")                      # mensaje corto en la pantalla (título, detalle)
        self.aviso_ms = 0
        self.pronto = None                         # herramienta "próximamente" que se está mostrando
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
    def escala_despierto(self):
        """Qué tan grande se dibuja la pantalla: chiquita al empezar a despertar, completa al final."""
        return lerp(0.28, 1.0, max(0.0, min(1.05, self.p)))

    def geom_isla(self):
        k = self.escala_despierto()
        iw = int(EXPANDIDO[0] * k)
        ih = int(EXPANDIDO[1] * k)
        ix = (WIN_W - iw) // 2
        return ix, iw, ih

    def actualizar_mascara(self):
        # La máscara hace que lo transparente deje pasar los clics a lo que hay debajo
        if self.p < 0.02:
            clave = "dormido"
        elif self.p > 0.97 and abs(self.pv) < 0.01:
            clave = "despierto"
        else:
            clave = "animando"
        if clave != self._mascara:
            if clave == "dormido":
                self.setMask(QRegion(int(WIN_W / 2 - COLAPSADO[0] / 2), 0, COLAPSADO[0], COLAPSADO[1]))
            elif clave == "despierto":
                self.setMask(self.region_despierto)
            else:
                self.setMask(QRegion(0, 0, WIN_W, WIN_H))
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
            sobre = zona.contains(QCursor.pos())
        else:
            sobre = self.sobre_trapecio(QCursor.pos())   # dormido: solo si el mouse toca el trapecio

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

        # Botones: brillo al pasar el mouse y sacudidas
        for i, item in enumerate(INVENTARIO):
            meta = 1.0 if self.zona_hover == item["id"] else 0.0
            self.brillo[i] += (meta - self.brillo[i]) * 0.22
            self.sacudir[i] = max(0.0, self.sacudir[i] - 0.03)

        # Los avisos cortos de la pantalla desaparecen solos
        if self.aviso_ms > 0:
            self.aviso_ms -= 12
            if self.aviso_ms <= 0 and self.vista == "aviso":
                self.vista = "inicio"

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

        # sueño: 1 = dormido en su trapecio, 0 = despierto. Cambia rápido al empezar a despertar.
        sueño = 1 - max(0.0, min(1.0, self.p * 3))

        if sueño < 0.99:
            p.save()
            # La pantalla crece desde arriba al centro (donde está el trapecio)
            k = self.escala_despierto()
            p.translate(WIN_W / 2, 0)
            p.scale(k, k)
            p.translate(-WIN_W / 2, 0)
            p.setOpacity(1 - sueño)
            if not self.despierto_base.isNull():
                p.drawPixmap(QRectF(0, 0, WIN_W, WIN_H), self.despierto_base, QRectF(self.despierto_base.rect()))
            a = max(0.0, min(1.0, (self.p - 0.55) / 0.35))   # los detalles aparecen al final
            if a > 0.01:
                p.setOpacity(a)
                self.pintar_despierto(p)
            p.restore()

        if sueño > 0.01:
            self.pintar_dormido(p, sueño)
        p.end()

    def sobre_trapecio(self, punto):
        """¿El mouse está encima del trapecio donde duerme Brooh? Usa la forma real, no un rectángulo."""
        cx = self.x() + WIN_W / 2
        arriba = self.y() - 2            # 2 px de tolerancia en el borde de la pantalla
        abajo = self.y() + TRAPECIO_ALTO
        forma = QPolygonF([
            QPointF(cx - TRAPECIO_ARRIBA / 2, arriba), QPointF(cx + TRAPECIO_ARRIBA / 2, arriba),
            QPointF(cx + TRAPECIO_ABAJO / 2, abajo), QPointF(cx - TRAPECIO_ABAJO / 2, abajo),
        ])
        return forma.containsPoint(QPointF(punto), Qt.OddEvenFill)

    def pintar_dormido(self, p, sueño):
        """Brooh dormido en su trapecio: imagen fija + ojos que 'respiran' + sus z."""
        if self.dormido_base.isNull():
            return
        destino = QRectF(WIN_W / 2 - 60, 0, 120, 54)     # 120 x 54 = tamaño de la imagen en pantalla
        p.setOpacity(sueño)
        p.drawPixmap(destino, self.dormido_base, QRectF(self.dormido_base.rect()))

        respira = 0.5 + 0.5 * math.sin(self.t * 1.8)      # va de 0 a 1 y de regreso, despacito
        p.setOpacity(sueño * (0.55 + 0.45 * respira))
        p.drawPixmap(destino, self.dormido_ojos, QRectF(self.dormido_ojos.rect()))

        p.setOpacity(sueño)
        cx = WIN_W / 2
        for i, (dx, dy) in enumerate([(27, 16), (34, 9)]):
            alfa = int(255 * (0.35 + 0.45 * (0.5 + 0.5 * math.sin(self.t * 2 + i))))
            p.setPen(QColor(220, 230, 245, alfa))
            p.setFont(self.f_z[i])
            p.drawText(QPointF(cx + dx, dy + 4), "z")
        p.setOpacity(1)

    # ----- Brooh despierto: la pantalla -----
    def pintar_despierto(self, p):
        """Encima de la imagen de la pantalla: la barra de botones y el contenido."""
        a = p.opacity()
        for zona, icono, x in BARRA:
            self.boton_barra(p, zona, icono, QPointF(PANT_X + x, BARRA_Y), a)
        p.setOpacity(a)
        p.setPen(QPen(QColor(50, 54, 64), 1))
        p.drawLine(QPointF(PANT_X + SEPARADOR_X, BARRA_Y - 10), QPointF(PANT_X + SEPARADOR_X, BARRA_Y + 10))
        self.pintar_pantalla(p)

    def boton_barra(self, p, zona, icono, c, a):
        herramienta = next((it for it in INVENTARIO if it["id"] == zona), None)
        sacude = 0.0
        if herramienta is not None:
            i = INVENTARIO.index(herramienta)
            sacude = math.sin(self.sacudir[i] * 45) * 4 * self.sacudir[i]
        c = QPointF(c.x() + sacude, c.y())
        activo = ((zona == "word" and self.vista == "word_pdf")
                  or (zona == "opciones" and self.vista == "config")
                  or (self.vista == "pronto" and self.pronto is herramienta and herramienta is not None))
        hover = self.zona_hover == zona
        p.setOpacity(a)
        p.setPen(Qt.NoPen)
        if activo:      # presionado: hundido con aro de luz azul
            g = QRadialGradient(c, RADIO_BOTON * 1.6)
            g.setColorAt(0.55, QColor(110, 170, 255, 110))
            g.setColorAt(1.0, QColor(110, 170, 255, 0))
            p.setBrush(g)
            p.drawEllipse(c, RADIO_BOTON * 1.6, RADIO_BOTON * 1.6)
            p.setBrush(QColor(20, 22, 28))
            p.setPen(QPen(LUZ_AZUL, 1.3))
        else:
            p.setBrush(QColor(36, 39, 47) if hover else QColor(26, 28, 34))
        p.drawEllipse(c, RADIO_BOTON, RADIO_BOTON)
        listo = herramienta is None or herramienta.get("listo")
        p.setOpacity(a * (1.0 if listo else 0.4))
        color = LUZ_AZUL if activo else (ROJO if zona == "salir" else TEXTO)
        self.dibujar_icono(p, icono, c, 0.9, color)
        p.setOpacity(a)

    def dibujar_icono(self, p, tipo, c, s, color):
        """Íconos de línea simples."""
        pen = QPen(color, 1.6)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        X = lambda x, y: QPointF(c.x() + x * s, c.y() + y * s)
        if tipo == "doc":
            p.drawRoundedRect(QRectF(X(-5.5, -7.5), X(5.5, 7.5)), 1.5, 1.5)
            for y in (-3, 0.5, 4):
                p.drawLine(X(-2.8, y), X(2.8, y))
        elif tipo == "bell":
            ruta = QPainterPath(X(-6, 3.5))
            ruta.lineTo(X(-6, -0.5))
            ruta.arcTo(QRectF(X(-6, -6.5), X(6, 5.5)), 180, -180)
            ruta.lineTo(X(6, 3.5))
            p.drawPath(ruta)
            p.drawLine(X(-7.5, 3.5), X(7.5, 3.5))
            p.setPen(Qt.NoPen)
            p.setBrush(color)
            p.drawEllipse(X(0, 6.3), 1.4 * s, 1.4 * s)
        elif tipo == "check":
            ruta = QPainterPath(X(-5.5, 0))
            ruta.lineTo(X(-2, 4))
            ruta.lineTo(X(6, -5))
            p.drawPath(ruta)
        elif tipo == "chat":
            p.drawRoundedRect(QRectF(X(-7, -5.5), X(7, 4)), 3 * s, 3 * s)
            ruta = QPainterPath(X(-3, 4))
            ruta.lineTo(X(-4.5, 7.5))
            ruta.lineTo(X(1, 4))
            p.drawPath(ruta)
        elif tipo == "gear":
            p.drawEllipse(c, 5 * s, 5 * s)
            for k in range(8):
                ang = k * math.pi / 4
                p.drawLine(X(5 * math.cos(ang), 5 * math.sin(ang)), X(7.5 * math.cos(ang), 7.5 * math.sin(ang)))
            p.setPen(Qt.NoPen)
            p.setBrush(color)
            p.drawEllipse(c, 1.6 * s, 1.6 * s)
        elif tipo == "power":
            p.drawArc(QRectF(X(-6, -6), X(6, 6)), 120 * 16, 300 * 16)   # círculo abierto arriba
            p.drawLine(X(0, -8), X(0, -1))

    def dibujar_ojos(self, p, c, ancho, alto, apertura=1.0, mirar=(0.0, 0.0)):
        """Ojos de Brooh: píldoras con brillo. Separados 1.35 veces su ancho."""
        espacio = ancho * 1.35
        for lado in (-1, 1):
            x = c.x() + lado * (espacio / 2 + ancho / 2) + mirar[0]
            y = c.y() + mirar[1]
            h = max(2.0, alto * apertura)
            r = QRectF(x - ancho / 2, y - h / 2, ancho, h)
            p.setPen(Qt.NoPen)
            for crece, alfa in ((ancho * 0.28, 16), (ancho * 0.16, 32), (ancho * 0.07, 55)):   # brillo
                rr = r.adjusted(-crece, -crece, crece, crece)
                p.setBrush(QColor(110, 170, 255, alfa))
                p.drawRoundedRect(rr, min(rr.width(), rr.height()) / 2, min(rr.width(), rr.height()) / 2)
            p.setBrush(OJO)
            p.drawRoundedRect(r, min(ancho, h) / 2, min(ancho, h) / 2)

    def apertura_ojos(self):
        """Usa el parpadeo que ya existía (4 cuadros) para abrir y cerrar los ojos."""
        if self.parpadeo_idx is None:
            return 1.0
        return [1.0, 0.55, 0.12, 0.55][min(self.parpadeo_idx, 3)]

    def mirada(self, centro, fuerza):
        """Hacia dónde miran los ojos: hacia el mouse, un poquito."""
        m = self.mapFromGlobal(QCursor.pos())
        dx = max(-1.0, min(1.0, (m.x() - centro.x()) / 180))
        dy = max(-1.0, min(1.0, (m.y() - centro.y()) / 140))
        return dx * 3 * fuerza, dy * 2 * fuerza

    def pintar_pantalla(self, p):
        abre = self.apertura_ojos()
        if self.vista == "inicio":
            c = QPointF(PANT_X + EXPANDIDO[0] / 2, (ARRIBA + BARRA_Y - 20) / 2 + 2)
            self.dibujar_ojos(p, c, 26, 34, abre, self.mirada(c, 1.0))
            return

        # Encabezado: ojitos chiquitos + título + ✕ para regresar
        c = QPointF(PANT_X + 26, ARRIBA + 10)
        self.dibujar_ojos(p, c, 7, 9, abre, self.mirada(c, 0.3))
        titulos = {"word_pdf": "Word a PDF", "config": "Opciones",
                   "pronto": (self.pronto or {}).get("nombre", ""), "aviso": ""}
        p.setFont(self.f_pant_b)
        p.setPen(TEXTO)
        p.drawText(QPointF(PANT_X + 42, ARRIBA + 14), titulos.get(self.vista, ""))
        p.setPen(TEXTO if self.zona_hover == "volver" else TEXTO_GRIS)
        p.drawText(self.zonas()["volver"], Qt.AlignCenter, "✕")

        if self.vista == "word_pdf":
            self.pantalla_word(p)
        elif self.vista == "config":
            self.pantalla_opciones(p)
        elif self.vista == "pronto":
            self.dibujar_icono(p, self.pronto.get("icono", "doc"), QPointF(PANT_X + EXPANDIDO[0] / 2, ARRIBA + 46), 1.5, TEXTO_GRIS)
            p.setFont(self.f_pant)
            p.setPen(TEXTO_GRIS)
            p.drawText(R(0, ARRIBA + 62, EXPANDIDO[0], ARRIBA + 78), Qt.AlignCenter, "Próximamente")
        elif self.vista == "aviso":
            p.setFont(self.f_pant_b)
            p.setPen(TEXTO)
            p.drawText(R(0, ARRIBA + 30, EXPANDIDO[0], ARRIBA + 48), Qt.AlignCenter, self.aviso[0])
            p.setFont(self.f_pant)
            p.setPen(TEXTO_GRIS)
            p.drawText(R(0, ARRIBA + 50, EXPANDIDO[0], ARRIBA + 66), Qt.AlignCenter, self.aviso[1])

    def zona_drop(self):
        return R(16, ARRIBA + 24, EXPANDIDO[0] - 16, ARRIBA + 72)

    def botones_word(self):
        """Los botones de la pantalla de Word, según el estado de la conversión."""
        izq = R(16, ARRIBA + 78, 96, ARRIBA + 96)
        der = R(EXPANDIDO[0] - 100, ARRIBA + 78, EXPANDIDO[0] - 16, ARRIBA + 96)
        if self.estado == "listo":
            return {"nuevo": (izq, "Otro archivo", False), "abrir": (der, "Abrir carpeta", True)}
        if self.estado == "error":
            b = {"quitar": (izq, "Quitar", False)}
            if self.cola:
                b["reintentar"] = (der, "Reintentar", True)
            return b
        if self.estado == "reposo" and self.cola:
            return {"quitar": (izq, "Quitar", False), "convertir": (der, "Convertir", True)}
        return {}

    def pantalla_word(self, p):
        z = self.zona_drop()
        color = LUZ_AZUL if self.arrastrando else (TEXTO_GRIS if self.zona_hover == "drop" else QColor(80, 86, 100))
        pen = QPen(color, 1.2)
        pen.setStyle(Qt.DashLine)
        p.setPen(pen)
        p.setBrush(QColor(110, 170, 255, 25) if self.arrastrando else QColor(255, 255, 255, 6))
        p.drawRoundedRect(z, 10, 10)

        p.setFont(self.f_pant)
        fm = p.fontMetrics()
        ancho = int(z.width() - 16)
        if self.arrastrando:
            texto = "Suéltalo aquí ✦"
        elif self.estado == "convirtiendo":
            puntos = "." * (int(self.t * 3) % 4)
            texto = f"Convirtiendo{puntos}\n{fm.elidedText(self.mensaje, Qt.ElideMiddle, ancho)}"
        elif self.estado == "listo":
            texto = f"✓ {fm.elidedText(self.mensaje, Qt.ElideMiddle, ancho - 12)}"
        elif self.estado == "error":
            texto = f"✗ {fm.elidedText(self.mensaje, Qt.ElideRight, ancho * 2)}"
        elif self.cola:
            n = len(self.cola)
            texto = f"{n} archivo{'s' if n > 1 else ''} para convertir\n" + fm.elidedText(self.cola[0].name, Qt.ElideMiddle, ancho)
        else:
            texto = "Arrastra tus .docx aquí\no haz clic para elegirlos"
        p.setPen(TEXTO)
        p.drawText(z.adjusted(8, 2, -8, -2), Qt.AlignCenter | Qt.TextWordWrap, texto)

        for nombre, (rb, etiqueta, primario) in self.botones_word().items():
            hover = self.zona_hover == nombre
            p.setFont(self.f_pant)
            if primario:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(140, 190, 255) if hover else LUZ_AZUL)
                p.drawRoundedRect(rb, 9, 9)
                p.setPen(QColor(10, 14, 24))
                p.drawText(rb, Qt.AlignCenter, etiqueta)
            else:
                p.setPen(TEXTO if hover else TEXTO_GRIS)
                p.drawText(rb.adjusted(6, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, etiqueta)

    def filas_opciones(self):
        return [("t_hover", "Abrir al pasar el mouse", self.cfg["abrir_al_pasar"]),
                ("t_inicio", "Iniciar con Windows", self.cfg["inicio"]),
                ("t_libre", "Moverlo libremente", self.cfg["libre"])]

    def fila_rect(self, i):
        return R(14, ARRIBA + 21 + i * 19, 206, ARRIBA + 39 + i * 19)

    def vista_rect(self, i):
        return R(226, ARRIBA + 36.5 + i * 17, EXPANDIDO[0] - 16, ARRIBA + 51.5 + i * 17)

    def pantalla_opciones(self, p):
        # Izquierda: interruptores
        for i, (nombre, texto, activo) in enumerate(self.filas_opciones()):
            fila = self.fila_rect(i)
            if self.zona_hover == nombre:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, 14))
                p.drawRoundedRect(fila, 7, 7)
            p.setFont(self.f_pant)
            p.setPen(TEXTO)
            p.drawText(fila.adjusted(6, 0, -34, 0), Qt.AlignVCenter | Qt.AlignLeft, texto)
            pista = QRectF(fila.right() - 30, fila.center().y() - 6.5, 24, 13)
            p.setPen(Qt.NoPen)
            p.setBrush(LUZ_AZUL if activo else QColor(44, 47, 56))
            p.drawRoundedRect(pista, 6.5, 6.5)
            p.setBrush(QColor(245, 247, 250))
            bx = pista.right() - 6.5 if activo else pista.left() + 6.5
            p.drawEllipse(QPointF(bx, pista.center().y()), 5, 5)

        # Derecha: Vista
        p.setPen(QPen(QColor(44, 47, 56), 1))
        p.drawLine(QPointF(PANT_X + 214, ARRIBA + 24), QPointF(PANT_X + 214, ARRIBA + 84))
        p.setFont(self.f_pant_b)
        p.setPen(TEXTO_GRIS)
        p.drawText(QPointF(PANT_X + 228, ARRIBA + 30), "Vista")
        for i, (nombre, simbolo, texto) in enumerate(VISTA):
            r = self.vista_rect(i)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(36, 39, 47) if self.zona_hover == nombre else QColor(26, 28, 34))
            p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
            p.setFont(self.f_simbolo)
            p.setPen(TEXTO)
            p.drawText(QRectF(r.x() + 4, r.y(), 14, r.height()), Qt.AlignCenter, simbolo)
            p.setFont(self.f_pant)
            p.drawText(r.adjusted(22, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, texto)

    # ---------- zonas clicables ----------
    def zonas(self):
        """Dónde se puede hacer clic, en coordenadas de la ventana."""
        z = {}
        for zona, _, x in BARRA:
            c = QPointF(PANT_X + x, BARRA_Y)
            z[zona] = QRectF(c.x() - RADIO_BOTON - 2, c.y() - RADIO_BOTON - 2, (RADIO_BOTON + 2) * 2, (RADIO_BOTON + 2) * 2)
        if self.vista != "inicio":
            z["volver"] = R(EXPANDIDO[0] - 31, ARRIBA + 1, EXPANDIDO[0] - 13, ARRIBA + 19)
        if self.vista == "word_pdf":
            z["drop"] = self.zona_drop()
            for nombre, (rb, _, _) in self.botones_word().items():
                z[nombre] = rb
        if self.vista == "config":
            for i, (nombre, _, _) in enumerate(self.filas_opciones()):
                z[nombre] = self.fila_rect(i)
            for i, (nombre, _, _) in enumerate(VISTA):
                z[nombre] = self.vista_rect(i)
        return z

    def zona_en(self, pos):
        if self.p < 0.9:
            return None
        punto = QPointF(pos)
        for nombre, r in self.zonas().items():
            if r.contains(punto):
                return nombre
        return None

    def avisar(self, titulo, detalle, ms=1600):
        """Muestra un mensaje corto en la pantalla y luego regresa a los ojos."""
        self.aviso = (titulo, detalle)
        self.vista = "aviso"
        self.aviso_ms = ms
        self.mantener_ms = max(self.mantener_ms, ms)

    def accion(self, nombre):
        herramienta = next((it for it in INVENTARIO if it["id"] == nombre), None)
        if nombre == "opciones":
            self.vista = "inicio" if self.vista == "config" else "config"
        elif herramienta is not None:
            if herramienta.get("listo"):
                self.vista = "inicio" if self.vista == "word_pdf" else "word_pdf"
            else:
                # Herramienta bloqueada: se sacude y la pantalla dice "Próximamente"
                self.sacudir[INVENTARIO.index(herramienta)] = 1.0
                self.pronto = herramienta
                self.vista = "pronto"
        elif nombre == "volver":
            self.vista = "inicio"
        elif nombre == "tema":
            self.avisar("Tema claro", "Próximamente")
        elif nombre == "centrar":
            self.cfg["pos"] = None
            guardar_config(self.cfg)
            pantalla = QGuiApplication.primaryScreen().geometry()
            self.mover_dentro_de_pantalla(pantalla.center().x() - WIN_W // 2,
                                          pantalla.top() + MARGEN_SUPERIOR)
            self.avisar("Centrado", "Regresé a mi lugar")
        elif nombre == "ocultar":
            self.ocultar_en_bandeja()
        elif nombre == "salir":
            QApplication.quit()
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