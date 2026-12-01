"""
BROOH - tu compañero de escritorio.

ÍNDICE (busca el título con Ctrl+F Para que no me pierda como programador):
    1. AJUSTES ............. tamaños, colores, formatos (lo que puedes cambiar)
    2. UTILIDADES .......... funciones pequeñas de matemáticas y posiciones
    3. CONFIGURACIÓN ....... guardar y cargar las preferencias del usuario
    4. INICIAR CON WINDOWS . registro de Windows
    5. REGISTRO Y DEPURACIÓN  archivo brooh.log y modo depuración
    6. HERRAMIENTAS PDF .... convertir, unir, dividir, rotar, imágenes y contraseña
    7. LA VENTANA DE BROOH . clase Brooh: animación, dibujo, botones, mouse
    8. LA VENTANILLA ....... 3er modo de Brooh: opciones a la izquierda, resultado a la derecha
    9. ISLA DE ESTUDIO ..... Pomodoro + música (Spotify) pegado arriba; se enrolla como persiana

MODO DEPURACIÓN: abre Brooh con probar.bat (o con la variable BROOH_DEPURAR=1).
    - Muestra en la consola (la ventana negra) todo lo que pasa. Brooh se ve normal.
    - Para ver además las zonas clicables marcadas en rojo: BROOH_ZONAS=1 (ver probar.bat).
    - Todo queda guardado en C:\\Users\\<tú>\\.brooh\\brooh.log
"""
import os # interactuar con el sistema operativo 
import sys # libreria de python, da acceso a variables y funciones del sistema
import json # carga el modulo estandar de python, formato JSON (codificacion y decodificacion)
import tempfile # crea archivos y directorios temporales de forma segura
import traceback # extraer, formatear e imprimir, depuracion y manejor de errores
from datetime import datetime #fecha actual
import math # funciones y constantes matematicas
import time  # medir cuánto tardamos dibujando (para no trabar la vista)
import random # aleatoriedad
import shutil # operaciones de alto nivl con archivos y directorios 
import subprocess # comandos del sistema y programas externos
import queue  # una fila de órdenes para el lector de música (⏮ ⏯ ⏭)
import threading  # un reloj aparte para no quedarnos esperando a Office para siempre
from pathlib import Path # trabaja con rutas del sistema de archivos orientada a objetos
import logging # registro de lo que pasa (para depurar)
from logging.handlers import RotatingFileHandler # el registro no crece sin límite
from PySide6.QtCore import QSettings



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
from PySide6.QtCore import Qt, QEvent, QTimer, QRectF, QPointF, QRect, QThread, Signal, QUrl, QMarginsF, QSize, QSizeF, QSettings
from PySide6.QtGui import (
    QPixmap, QPainter, QColor, QFont, QPainterPath, QPen, QCursor,
    QGuiApplication, QDesktopServices, QRegion, QIcon, QRadialGradient, QLinearGradient, QPolygonF, QImage, QBitmap,
    QPdfWriter, QPageSize, QPageLayout, QFontMetricsF
)
from PySide6.QtWidgets import QApplication, QWidget, QFileDialog, QSystemTrayIcon, QMenu, QLineEdit

# Cuando es .exe, PyInstaller guarda las imágenes en sys._MEIPASS
CARPETA = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
# ---------------------------------------------------------------------------------------------------#



# ------------------------------------------------------------------
#  1. AJUSTES (Cambiar si queremos )
# ------------------------------------------------------------------
# --- Tamaños (en píxeles) ---
VENTANA_ANCHO, VENTANA_ALTO = 400, 180          # la ventana real; NO cambia de tamaño, solo se anima lo de adentro
TAMANO_DORMIDO = (100, 46)                      # zona de Brooh dormido (ancho, alto), incluye la sombra
TAMANO_DESPIERTO = (360, 156)                   # la pantalla cuando Brooh despierta (ancho, alto)
MARGEN_SUPERIOR = 0                             # separación con el borde de arriba (modo fijo)
TRAPECIO_ARRIBA, TRAPECIO_ABAJO, TRAPECIO_ALTO = 100, 76, 38   # forma de Brooh dormido (ancho arriba, ancho abajo, alto)
# (Si cambias estos tamaños, cambia también los scripts de la carpeta diseño/ y vuelve a ejecutarlos)

# --- Tiempos ---
MS_POR_PASO = 12                                # cada cuántos milisegundos se mueve la animación (~80 veces por segundo)
MS_ANTES_DE_DORMIR = 300                        # cuánto espera Brooh antes de dormirse al quitar el mouse
MS_ENTRE_PARPADEOS = (3000, 6000)               # parpadea cada 3 a 6 segundos (al azar)
MS_POR_CUADRO_PARPADEO = 70
APERTURA_OJOS_AL_PARPADEAR = [1.0, 0.55, 0.12, 0.55]   # abierto -> medio -> cerrado -> medio
MS_AVISO = 1600                                 # cuánto se ve un aviso corto en la pantalla

# --- Colores: dos temas ---
# Cada color tiene un nombre que dice PARA QUÉ sirve. (r, g, b) o (r, g, b, transparencia 0-255).
TEMAS = {
    "oscuro": {
        "luz": (110, 170, 255),            # azul: botón presionado, botón principal
        "luz_encima": (140, 190, 255),     # azul con el mouse encima
        "sobre_luz": (10, 14, 24),         # texto encima del azul
        "ojo": (220, 235, 255),
        "brillo_ojos": (110, 170, 255),    # None = sin brillo
        "texto": (226, 232, 242),
        "texto_suave": (150, 156, 170),
        "texto_gris": (110, 116, 130),
        "rojo": (240, 120, 120),
        "boton": (28, 30, 37),
        "boton_encima": (40, 44, 54),
        "activo_fondo": (26, 32, 46),
        "linea": (52, 56, 66),
        "barra_fondo": (19, 20, 25),
        "barra_borde": (255, 255, 255, 14),
        "etiqueta_fondo": (34, 37, 46),
        "etiqueta_borde": (255, 255, 255, 22),
        "resalte": (255, 255, 255, 12),    # fondo de una fila con el mouse encima
        "soltar_fondo": (255, 255, 255, 6),
        "interruptor_apagado": (44, 47, 56),
        "perilla": (245, 247, 250),
        "z": (220, 230, 245),              # las "z" de Brooh dormido
        "verde": (120, 220, 160),          # éxito (¡Listo!)
        "ventanilla_fondo": (16, 17, 22),      # fondo de la ventanilla
        "ventanilla_panel": (26, 28, 35),      # la vista previa dentro de la ventanilla
    },
    "claro": {
        "luz": (40, 110, 230),
        "luz_encima": (70, 135, 245),
        "sobre_luz": (255, 255, 255),
        "ojo": (32, 35, 44),
        "brillo_ojos": None,
        "texto": (30, 33, 42),
        "texto_suave": (90, 96, 110),
        "texto_gris": (140, 146, 160),
        "rojo": (210, 70, 70),
        "boton": (226, 228, 234),
        "boton_encima": (212, 215, 224),
        "activo_fondo": (220, 232, 255),
        "linea": (205, 208, 216),
        "barra_fondo": (228, 230, 236),
        "barra_borde": (0, 0, 0, 14),
        "etiqueta_fondo": (255, 255, 255),
        "etiqueta_borde": (0, 0, 0, 22),
        "resalte": (0, 0, 0, 10),
        "soltar_fondo": (0, 0, 0, 6),
        "interruptor_apagado": (200, 204, 214),
        "perilla": (255, 255, 255),
        "z": (60, 64, 76),
        "verde": (40, 160, 90),
        "ventanilla_fondo": (244, 245, 248),
        "ventanilla_panel": (230, 232, 238),
    },
}


# Los colores del tema actual (aplicar_tema() los llena; aquí solo se declaran para que el editor los conozca)
COLOR_LUZ = COLOR_LUZ_ENCIMA = COLOR_SOBRE_LUZ = COLOR_OJO = COLOR_BRILLO_OJOS = COLOR_TEXTO =\
COLOR_TEXTO_SUAVE = COLOR_TEXTO_GRIS = COLOR_ROJO = COLOR_BOTON = COLOR_BOTON_ENCIMA =\
COLOR_ACTIVO_FONDO = COLOR_LINEA = COLOR_BARRA_FONDO = COLOR_BARRA_BORDE = COLOR_ETIQUETA_FONDO =\
COLOR_ETIQUETA_BORDE = COLOR_RESALTE = COLOR_SOLTAR_FONDO = COLOR_INTERRUPTOR_APAGADO =\
COLOR_PERILLA = COLOR_Z = COLOR_VERDE = COLOR_VENTANILLA_FONDO = COLOR_VENTANILLA_PANEL = None


def aplicar_tema(nombre):
    """Crea las variables COLOR_LUZ, COLOR_TEXTO... con los colores del tema elegido.
    Ejemplo: "luz" -> COLOR_LUZ. Todo el dibujo usa estas variables, por eso cambia de golpe."""
    for clave, valor in TEMAS[nombre].items():
        globals()["COLOR_" + clave.upper()] = QColor(*valor) if valor else None


aplicar_tema("oscuro")


def con_transparencia(color, alfa):
    """El mismo color, pero transparente (alfa 0 = invisible, 255 = sólido)."""
    nuevo = QColor(color)
    nuevo.setAlpha(alfa)
    return nuevo


# --- Archivos de Brooh ---
CARPETA_DATOS = Path.home() / ".brooh"
ARCHIVO_CONFIG = CARPETA_DATOS / "config.json"
ARCHIVO_CONFIG_VIEJO = Path.home() / ".broo" / "config.json"   # de cuando se llamaba Broo
ARCHIVO_REGISTRO = CARPETA_DATOS / "brooh.log"

# --- Formatos que Brooh puede convertir a PDF ---
FORMATOS = {
    "word":       {".doc", ".docx", ".odt", ".rtf", ".txt"},
    "powerpoint": {".ppt", ".pptx", ".odp"},
    "excel":      {".xls", ".xlsx", ".ods", ".csv"},
    "imagen":     {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"},
    "pdf":        {".pdf"},                     # solo sirve para UNIR varios PDF en uno
}
FORMATOS_ACEPTADOS = set().union(*FORMATOS.values())
SEGUNDOS_MAXIMOS = 120                          # por documento, antes de rendirse


# ------------------------------------------------------------------
#  INVENTARIO nuevas herrmamientas a implementar
#  "listo": True  -> se puede usar
#  sin "listo"    -> aparece bloqueado como "Próximamente"
# ------------------------------------------------------------------
INVENTARIO = [
    {"id": "pdf", "icono": "doc", "nombre": "Herramientas PDF", "listo": True,
    "descripcion": "Convierte, une, divide, rota y protege PDF"},
    {"id": "pomodoro", "icono": "reloj", "nombre": "Pomodoro (estudiar)", "listo": True,
    "descripcion": "Cronómetro para estudiar con tu música al lado"},
    {"id": "recordatorios", "icono": "bell", "nombre": "Recordatorios",
    "descripcion": "Brooh te avisará a la hora que le digas"},
    {"id": "tareas", "icono": "check", "nombre": "Tareas del día",
    "descripcion": "Tu lista de pendientes de hoy"},
    {"id": "chat", "icono": "chat", "nombre": "Pregúntale a Brooh",
    "descripcion": "Hazle preguntas con inteligencia artificial"},
]


# ------------------------------------------------------------------
#  2. UTILIDADES
# ------------------------------------------------------------------
def mezclar(desde, hasta, cuanto):
    """Un valor entre 'desde' y 'hasta'. cuanto=0 -> desde, cuanto=1 -> hasta, 0.5 -> a la mitad."""
    return desde + (hasta - desde) * cuanto


def limitar(valor, minimo=0.0, maximo=1.0):
    """Evita que un número se salga de un rango."""
    return max(minimo, min(maximo, valor))


def suave(x):
    """Empieza rápido y frena al final (ease-out). Recibe y devuelve de 0 a 1."""
    x = limitar(x)
    return 1 - (1 - x) ** 3


# --- Posiciones dentro de la pantalla despierta ---
PANTALLA_X = (VENTANA_ANCHO - TAMANO_DESPIERTO[0]) / 2   # dónde empieza la pantalla dentro de la ventana
PANTALLA_ANCHO, PANTALLA_ALTO = TAMANO_DESPIERTO
MARGEN = 14                                     # espacio entre el borde de la pantalla y el contenido
CONTENIDO_Y = 14                                # dónde empieza el contenido (arriba)
BARRA_Y = PANTALLA_ALTO - 26                    # centro de la barra de botones (abajo)
RADIO_BOTON = 13

# La barra de botones: (zona, ícono, x del centro, nombre que aparece al pasar el mouse)
BARRA = [
    ("pdf", "doc", 81, "Herramientas PDF"),
    ("pomodoro", "reloj", 117, "Pomodoro (estudiar)"),
    ("tareas", "check", 153, "Tareas del día"),
    ("chat", "chat", 189, "Pregúntale a Brooh"),
    ("opciones", "gear", 243, "Opciones"),
    ("salir", "power", 279, "Salir"),
]
BARRA_SEPARADOR_X = 216
BARRA_FONDO = (60, 300)                         # dónde empieza y termina el fondo de la barra (x)

# Botones de "Vista" en la pantalla de Opciones: (zona, símbolo, texto)
OPCIONES_VISTA = [("tema", "◐", "Tema"), ("centrar", "◎", "Centrar"), ("ocultar", "-", "Ocultar")]


def rect_en_pantalla(x0, y0, x1, y1):
    """Rectángulo dentro de la pantalla despierta (x = 0 es su borde izquierdo)."""
    return QRectF(PANTALLA_X + x0, y0, x1 - x0, y1 - y0)


def punto_en_pantalla(x, y):
    return QPointF(PANTALLA_X + x, y)


# ------------------------------------------------------------------
#  3. CONFIGURACIÓN (se guarda en C:\Users\<tú>\.brooh\config.json)
# ------------------------------------------------------------------
CONFIG_POR_DEFECTO = {
    "abrir_al_pasar": True,      # despertar al pasar el mouse (si no, con clic)
    "mover_libre": False,        # se puede arrastrar a cualquier lugar
    "posicion": None,            # dónde lo dejaste (si se mueve libre)
    "carpeta_pdf": None,         # dónde guardar los PDF (None = junto al original)
    "unir_pdf": False,           # unir varios archivos en un solo PDF
    "tema": "oscuro",            # "oscuro" o "claro"
}
NOMBRES_VIEJOS_CONFIG = {"libre": "mover_libre", "pos": "posicion"}   # versiones anteriores de Brooh


def cargar_config():
    config = dict(CONFIG_POR_DEFECTO)
    try:
        # Si aún no existe la config nueva, usamos la de cuando se llamaba Broo
        ruta = ARCHIVO_CONFIG if ARCHIVO_CONFIG.exists() else ARCHIVO_CONFIG_VIEJO
        guardada = json.loads(ruta.read_text(encoding="utf-8"))
        for viejo, nuevo in NOMBRES_VIEJOS_CONFIG.items():
            if viejo in guardada and nuevo not in guardada:
                guardada[nuevo] = guardada.pop(viejo)
        config.update({k: v for k, v in guardada.items() if k in CONFIG_POR_DEFECTO})
    except FileNotFoundError:
        pass                                     # primera vez: usamos los valores por defecto
    except Exception:
        registro.exception("No pude leer la configuración; uso la de por defecto")
    return config


def guardar_config(config):
    try:
        CARPETA_DATOS.mkdir(exist_ok=True)
        datos = {k: v for k, v in config.items() if k in CONFIG_POR_DEFECTO}
        ARCHIVO_CONFIG.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
        registro.debug("Configuración guardada: %s", datos)
    except Exception:
        registro.exception("No pude guardar la configuración")


# ------------------------------------------------------------------
#  4. INICIAR CON WINDOWS
# ------------------------------------------------------------------
CLAVE_REGISTRO_INICIO = r"Software\Microsoft\Windows\CurrentVersion\Run"
NOMBRE_INICIO = "Brooh"          # nombre en el registro de Windows (inicio automático)
NOMBRE_INICIO_VIEJO = "Broo"


ARGUMENTO_INICIO_WINDOWS = "--al-iniciar-windows"   # así Brooh sabe que lo abrió Windows al encender


def comando_para_iniciar():
    """El comando que Windows ejecutará al encender la computadora."""
    if getattr(sys, "frozen", False):          # si es el .exe
        return f'"{sys.executable}" {ARGUMENTO_INICIO_WINDOWS}'
    python = Path(sys.executable)
    pythonw = python.with_name("pythonw.exe")  # pythonw = sin ventana negra de consola
    if pythonw.exists():
        python = pythonw
    return f'"{python}" "{Path(__file__).resolve()}" {ARGUMENTO_INICIO_WINDOWS}'


def esperar_escritorio(segundos_maximos=90):
    """Al encender la computadora, Brooh arranca antes de que el escritorio esté listo. Si crea sus ventanas
    transparentes en ese momento, lo transparente sale NEGRO. Por eso espera a que existan la barra de tareas
    y el 'pintor de transparencias' de Windows (DWM), y unos segundos más por si acaso."""
    if sys.platform != "win32":
        return
    import ctypes
    inicio = time.time()
    while time.time() - inicio < segundos_maximos:
        barra_lista = bool(ctypes.windll.user32.FindWindowW("Shell_TrayWnd", None))
        transparencias = ctypes.c_int(0)
        try:
            ctypes.windll.dwmapi.DwmIsCompositionEnabled(ctypes.byref(transparencias))
        except (OSError, AttributeError):
            transparencias.value = 1
        if barra_lista and transparencias.value:
            break
        time.sleep(1)
    time.sleep(4)
    registro.info("Escritorio listo después de %.0f s", time.time() - inicio)


def inicio_automatico_activo():
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_REGISTRO_INICIO) as clave:
            winreg.QueryValueEx(clave, NOMBRE_INICIO)
        return True
    except OSError:
        pass
    # ¿Estaba activado con el nombre viejo? Lo pasamos al nombre nuevo.
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_REGISTRO_INICIO) as clave:
            winreg.QueryValueEx(clave, NOMBRE_INICIO_VIEJO)
        return poner_inicio_automatico(True)
    except OSError:
        return False


def poner_inicio_automatico(activar):
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_REGISTRO_INICIO, 0, winreg.KEY_SET_VALUE) as clave:
            try:
                winreg.DeleteValue(clave, NOMBRE_INICIO_VIEJO)    # limpiar el nombre viejo
            except FileNotFoundError:
                pass
            if activar:
                winreg.SetValueEx(clave, NOMBRE_INICIO, 0, winreg.REG_SZ, comando_para_iniciar())
            else:
                try:
                    winreg.DeleteValue(clave, NOMBRE_INICIO)
                except FileNotFoundError:
                    pass
        registro.info("Iniciar con Windows: %s", "activado" if activar else "desactivado")
        return True
    except OSError:
        registro.exception("No pude cambiar el inicio automático")
        return False


# ------------------------------------------------------------------
#  5. REGISTRO Y DEPURACIÓN
# ------------------------------------------------------------------
# Modo depuración: se activa con la variable de entorno BROOH_DEPURAR=1 (probar.bat ya lo hace)
MODO_DEPURACION = os.environ.get("BROOH_DEPURAR") == "1"
# Dibujar las zonas clicables en rojo (solo para buscar bugs de clics): BROOH_ZONAS=1
MOSTRAR_ZONAS = os.environ.get("BROOH_ZONAS") == "1"
registro = logging.getLogger("brooh")


def preparar_registro():
    """Todo lo que pasa se guarda en brooh.log; en modo depuración también se ve en la consola."""
    registro.setLevel(logging.DEBUG if MODO_DEPURACION else logging.INFO)
    formato = logging.Formatter("%(asctime)s  %(levelname)-7s  %(message)s", "%Y-%m-%d %H:%M:%S")
    try:
        CARPETA_DATOS.mkdir(exist_ok=True)
        archivo = RotatingFileHandler(ARCHIVO_REGISTRO, maxBytes=500_000, backupCount=2, encoding="utf-8")
        archivo.setFormatter(formato)
        registro.addHandler(archivo)
    except Exception:
        pass
    if MODO_DEPURACION and sys.stderr is not None:     # el .exe no tiene consola
        consola = logging.StreamHandler(sys.stderr)
        consola.setFormatter(formato)
        registro.addHandler(consola)

    def al_fallar(tipo, error, rastro):
        """Si algo explota y nadie lo atrapó, queda escrito en el registro."""
        registro.critical("Error inesperado", exc_info=(tipo, error, rastro))
    sys.excepthook = al_fallar


# ------------------------------------------------------------------
#  6. HERRAMIENTAS PDF
# ------------------------------------------------------------------
# Hay 3 formas de convertir, en este orden:
#   1) Imágenes  -> las dibuja el propio Qt en un PDF (no necesita nada instalado)
#   2) LibreOffice (gratis) si está instalado
#   3) Microsoft Office (Word, PowerPoint o Excel) manejado "a control remoto" con PowerShell
#
# Los scripts de PowerShell abren el archivo en SOLO LECTURA y sin ventanas de aviso, así Office nunca
# se queda esperando una respuesta invisible. Las rutas llegan por variables de entorno
# para no tener problemas con espacios, acentos o comillas en los nombres.
def tipo_de_archivo(ruta):
    """'word', 'powerpoint', 'excel', 'imagen', 'pdf' o None si Brooh no lo acepta."""
    extension = Path(ruta).suffix.lower()
    for tipo, extensiones in FORMATOS.items():
        if extension in extensiones:
            return tipo
    return None


def buscar_libreoffice():
    for nombre in ("soffice", "libreoffice"):
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    lugares_comunes = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    ]
    for lugar in lugares_comunes:
        if Path(lugar).exists():
            return lugar
    return None


def imagen_a_pdf(origen: Path, destino: Path):
    """Pone una imagen en una hoja tamaño carta/A4, centrada y sin deformarla."""
    imagen = QImage(str(origen))
    if imagen.isNull():
        raise RuntimeError("no pude abrir la imagen")
    pdf = QPdfWriter(str(destino))
    pdf.setPageSize(QPageSize(QPageSize.A4))
    horizontal = imagen.width() > imagen.height()
    pdf.setPageOrientation(QPageLayout.Landscape if horizontal else QPageLayout.Portrait)
    pdf.setPageMargins(QMarginsF(10, 10, 10, 10), QPageLayout.Millimeter)
    pintor = QPainter(pdf)
    area = pintor.viewport()
    escala = min(area.width() / imagen.width(), area.height() / imagen.height())
    ancho, alto = imagen.width() * escala, imagen.height() * escala
    destino_rect = QRectF((area.width() - ancho) / 2, (area.height() - alto) / 2, ancho, alto)
    pintor.drawImage(destino_rect, imagen)
    pintor.end()


def unir_pdfs(pdfs, destino: Path):
    """Junta varios PDF en uno solo, en el orden de la lista."""
    try:
        from pypdf import PdfWriter
    except ImportError:
        raise RuntimeError("para unir PDF falta instalar pypdf (pip install pypdf)")
    unido = PdfWriter()
    for pdf in pdfs:
        unido.append(str(pdf))
    with open(destino, "wb") as archivo:
        unido.write(archivo)
    registro.info("PDF unido: %s (%d archivos)", destino, len(pdfs))


def nombre_libre(ruta: Path) -> Path:
    """Si ya existe un archivo con ese nombre, agrega (2), (3)... para no borrar nada."""
    if not ruta.exists():
        return ruta
    numero = 2
    while True:
        nueva = ruta.with_name(f"{ruta.stem} ({numero}){ruta.suffix}")
        if not nueva.exists():
            return nueva
        numero += 1


# ---------- Herramientas para un PDF que ya existe (con pypdf y QtPdf) ----------
def leer_pdf(ruta, contrasena=""):
    """Abre un PDF con pypdf. Si tiene contraseña, intenta abrirlo con la que le des."""
    try:
        from pypdf import PdfReader
    except ImportError:
        raise RuntimeError("falta instalar pypdf (pip install pypdf)")
    lector = PdfReader(str(ruta))
    if lector.is_encrypted and not lector.decrypt(contrasena):
        raise RuntimeError("la contraseña no es correcta" if contrasena else "este PDF tiene contraseña")
    return lector


def info_pdf(ruta):
    """(número de páginas, ¿tiene contraseña?). Si no se puede leer: (0, False)."""
    try:
        from pypdf import PdfReader
        lector = PdfReader(str(ruta))
        if lector.is_encrypted:
            if not lector.decrypt(""):
                return 0, True
            return len(lector.pages), True
        return len(lector.pages), False
    except Exception:
        registro.exception("No pude leer %s", ruta)
        return 0, False


def leer_rangos(texto, total):
    """'1-3, 5' -> [0, 1, 2, 4] (las páginas empiezan en 0 para Python)."""
    paginas = []
    for parte in texto.replace(" ", "").split(","):
        if not parte:
            continue
        try:
            if "-" in parte:
                desde, hasta = (int(x) for x in parte.split("-", 1))
            else:
                desde = hasta = int(parte)
        except ValueError:
            raise RuntimeError(f"no entiendo '{parte}'. Escribe algo como 1-3, 5")
        if not (1 <= desde <= hasta <= total):
            raise RuntimeError(f"'{parte}' no existe: el PDF tiene {total} páginas")
        paginas.extend(range(desde - 1, hasta))
    if not paginas:
        raise RuntimeError("no escribiste ninguna página")
    return paginas


def dividir_pdf(ruta, rangos, carpeta, avanzar):
    """Sin rangos: cada página en un PDF aparte. Con rangos ('2-5'): un PDF solo con esas páginas."""
    from pypdf import PdfWriter
    lector = leer_pdf(ruta)
    total = len(lector.pages)
    if not rangos.strip():
        carpeta_paginas = nombre_libre(carpeta / f"{ruta.stem} (páginas)")
        carpeta_paginas.mkdir()
        creados = []
        for numero, pagina in enumerate(lector.pages, start=1):
            avanzar(f"Página {numero}", numero, total)
            nuevo = PdfWriter()
            nuevo.add_page(pagina)
            destino = carpeta_paginas / f"{ruta.stem} - página {numero}.pdf"
            with open(destino, "wb") as archivo:
                nuevo.write(archivo)
            creados.append(destino)
        return creados, []
    paginas = leer_rangos(rangos, total)
    avanzar(ruta.name, 1, 1)
    nuevo = PdfWriter()
    for indice in paginas:
        nuevo.add_page(lector.pages[indice])
    destino = nombre_libre(carpeta / f"{ruta.stem} (páginas {rangos.strip()}).pdf")
    with open(destino, "wb") as archivo:
        nuevo.write(archivo)
    return [destino], []


def rotar_pdf(ruta, grados, carpeta, avanzar):
    """Gira páginas (90 = a la derecha, -90 = a la izquierda, 180 = de cabeza).
    grados puede ser un número (todas las páginas) o {página: grados} (solo esas, empiezan en 0)."""
    from pypdf import PdfWriter
    lector = leer_pdf(ruta)
    nuevo = PdfWriter()
    for numero, pagina in enumerate(lector.pages, start=1):
        avanzar(f"Página {numero}", numero, len(lector.pages))
        angulo = grados.get(numero - 1, 0) if isinstance(grados, dict) else grados
        agregada = nuevo.add_page(pagina)
        if angulo % 360:
            agregada.rotate(angulo % 360)
    destino = nombre_libre(carpeta / f"{ruta.stem} (rotado).pdf")
    with open(destino, "wb") as archivo:
        nuevo.write(archivo)
    return [destino], []


def pdf_a_imagenes(ruta, carpeta, avanzar, puntos_por_pulgada=150):
    """Cada página se guarda como PNG (con fondo blanco) en una carpeta nueva."""
    try:
        from PySide6.QtPdf import QPdfDocument
    except ImportError:
        raise RuntimeError("falta el módulo QtPdf de PySide6")
    documento = QPdfDocument()
    documento.load(str(ruta))
    if documento.status() != QPdfDocument.Status.Ready or documento.pageCount() == 0:
        raise RuntimeError("no pude abrir el PDF (¿tiene contraseña?)")
    carpeta_imagenes = nombre_libre(carpeta / f"{ruta.stem} (imágenes)")
    carpeta_imagenes.mkdir()
    creados = []
    escala = puntos_por_pulgada / 72                  # el tamaño de un PDF viene en "puntos" (72 por pulgada)
    for indice in range(documento.pageCount()):
        avanzar(f"Página {indice + 1}", indice + 1, documento.pageCount())
        tamano = documento.pagePointSize(indice)
        pixeles = QSize(int(tamano.width() * escala), int(tamano.height() * escala))
        pagina = documento.render(indice, pixeles)
        con_fondo = QImage(pixeles, QImage.Format_RGB32)
        con_fondo.fill(QColor("white"))
        pintor = QPainter(con_fondo)
        pintor.drawImage(0, 0, pagina)
        pintor.end()
        destino = carpeta_imagenes / f"{ruta.stem} - {indice + 1}.png"
        con_fondo.save(str(destino))
        creados.append(destino)
    documento.close()
    return creados, []


def cambiar_contrasena(ruta, contrasena, carpeta, avanzar):
    """Si el PDF no tiene contraseña, se la pone. Si la tiene, se la quita (con la contraseña correcta)."""
    from pypdf import PdfWriter
    avanzar(ruta.name, 1, 1)
    _, protegido = info_pdf(ruta)
    lector = leer_pdf(ruta, contrasena if protegido else "")
    nuevo = PdfWriter(clone_from=lector)
    if protegido:
        destino = nombre_libre(carpeta / f"{ruta.stem} (sin contraseña).pdf")
    else:
        try:
            nuevo.encrypt(user_password=contrasena, algorithm="AES-256")
        except Exception:                             # si falta la librería 'cryptography', usa uno más simple
            nuevo.encrypt(user_password=contrasena, algorithm="RC4-128")
        destino = nombre_libre(carpeta / f"{ruta.stem} (protegido).pdf")
    with open(destino, "wb") as archivo:
        nuevo.write(archivo)
    return [destino], []


PROGRAMAS_OFFICE = {"word": "Word.Application", "powerpoint": "PowerPoint.Application", "excel": "Excel.Application"}
_office_revisado = {}

# Convertir MUCHOS archivos con UNA sola apertura de Word/PowerPoint/Excel (abrir Office tarda;
# antes se abría y cerraba por cada archivo). Recibe la lista en BROOH_LISTA: "origen|destino" por renglón,
# y escribe "OK<tab>n" o "ERROR<tab>n<tab>mensaje" al terminar cada archivo (así Brooh avisa el progreso).
PLANTILLA_LOTE_OFFICE = r"""
$ErrorActionPreference = 'Stop'
$lista = $env:BROOH_LISTA -split "`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ }
$app = New-Object -ComObject __PROGRAMA__
__PREPARAR__
try {
    $n = 0
    foreach ($linea in $lista) {
        $partes = $linea -split '\|'
        $origen = $partes[0]
        $destino = $partes[1]
        try {
__CONVERTIR__
            [Console]::Out.WriteLine("OK`t$n")
        } catch {
            [Console]::Out.WriteLine("ERROR`t$n`t" + $_.Exception.Message)
        }
        [Console]::Out.Flush()
        $n++
    }
} finally {
    $app.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
"""
PASOS_OFFICE = {     # (cómo preparar el programa, cómo convertir un archivo)
    "word": ("$app.Visible = $false\n$app.DisplayAlerts = 0",
            "            $doc = $app.Documents.Open($origen, $false, $true, $false)\n"
            "            $doc.ExportAsFixedFormat($destino, 17)\n"
            "            $doc.Close(0)"),
    "powerpoint": ("$app.DisplayAlerts = 1",
                "            $pres = $app.Presentations.Open($origen, -1, 0, 0)\n"
                "            $pres.SaveAs($destino, 32)\n"
                "            $pres.Close()"),
    "excel": ("$app.Visible = $false\n$app.DisplayAlerts = $false",
            "            $libro = $app.Workbooks.Open($origen, 0, $true)\n"
            "            $libro.ExportAsFixedFormat(0, $destino)\n"
            "            $libro.Close($false)"),
}


def office_instalado(tipo):
    """¿Está instalado Word / PowerPoint / Excel? Se revisa una vez en el registro de Windows y se recuerda."""
    if sys.platform != "win32" or tipo not in PROGRAMAS_OFFICE:
        return False
    if tipo not in _office_revisado:
        try:
            import winreg
            winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, PROGRAMAS_OFFICE[tipo] + "\\CLSID"))
            _office_revisado[tipo] = True
        except OSError:
            _office_revisado[tipo] = False
        registro.info("¿%s instalado? %s", PROGRAMAS_OFFICE[tipo], _office_revisado[tipo])
    return _office_revisado[tipo]


def ejecutar_leyendo(comando, al_leer, segundos, variables=None):
    """Ejecuta un programa externo y va leyendo lo que el programa escribe renglón por renglón (para el progreso).
    Si tarda más de 'segundos', lo detiene: Brooh nunca se queda colgado."""
    registro.debug("Ejecutando (leyendo): %s", comando[0])
    errores = tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace")
    proceso = subprocess.Popen(comando, stdout=subprocess.PIPE, stderr=errores, text=True, encoding="utf-8",
                               errors="replace", env=variables, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    se_paso_del_tiempo = threading.Event()

    def detener():
        se_paso_del_tiempo.set()
        proceso.kill()
    reloj = threading.Timer(segundos, detener)
    reloj.start()
    try:
        for linea in proceso.stdout:
            al_leer(linea.rstrip("\r\n"))
        proceso.wait()
    finally:
        reloj.cancel()
    if se_paso_del_tiempo.is_set():
        raise RuntimeError(f"tardó más de {segundos} s. Cierra Office/LibreOffice y reintenta")
    if proceso.returncode != 0:
        errores.seek(0)
        detalle = errores.read().strip()
        registro.error("Falló %s:\n%s", comando[0], detalle)
        raise RuntimeError(detalle.splitlines()[-1] if detalle else f"código {proceso.returncode}")


def convertir_con_office(tipo, grupo, carpeta_para, al_convertir, errores):
    """Todos los archivos de un tipo con UNA sola apertura de Office. Devuelve los que salieron bien."""
    destinos = [nombre_libre(carpeta_para(a) / f"{a.stem}.pdf") for a in grupo]
    preparar, convertir = PASOS_OFFICE[tipo]
    script = (PLANTILLA_LOTE_OFFICE.replace("__PROGRAMA__", PROGRAMAS_OFFICE[tipo])
              .replace("__PREPARAR__", preparar).replace("__CONVERTIR__", convertir))
    lista = "\n".join(f"{a}|{d}" for a, d in zip(grupo, destinos))
    listos = set()

    def al_leer(linea):
        partes = linea.split("\t")
        if len(partes) >= 2 and partes[1].isdigit() and int(partes[1]) < len(grupo):
            archivo, destino = grupo[int(partes[1])], destinos[int(partes[1])]
            if partes[0] == "OK" and destino.exists():
                listos.add(archivo)
                al_convertir(archivo, destino)
            else:
                errores[archivo] = partes[2] if len(partes) > 2 else "Office no pudo"
    try:
        ejecutar_leyendo(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], al_leer,
                         30 + SEGUNDOS_MAXIMOS * len(grupo), dict(os.environ, BROOH_LISTA=lista))
    except RuntimeError as error:
        for archivo in grupo:
            errores.setdefault(archivo, str(error))
    return listos


def convertir_con_libreoffice(libreoffice, grupo, carpeta_para, al_convertir, errores):
    """Todos los documentos con UNA sola apertura de LibreOffice. Devuelve los que salieron bien."""
    listos = set()
    lotes = []                                  # dos archivos con el mismo nombre no pueden ir en el mismo lote
    for archivo in grupo:
        for lote in lotes:
            if all(a.stem.lower() != archivo.stem.lower() for a in lote):
                lote.append(archivo)
                break
        else:
            lotes.append([archivo])
    perfil = (Path(tempfile.gettempdir()) / "brooh_libreoffice").as_uri()
    for lote in lotes:
        temporal = Path(tempfile.mkdtemp(prefix="brooh_lo_"))

        def recoger(archivo):
            hecho = temporal / f"{archivo.stem}.pdf"
            if archivo not in listos and hecho.exists():
                destino = nombre_libre(carpeta_para(archivo) / f"{archivo.stem}.pdf")
                shutil.move(str(hecho), str(destino))
                listos.add(archivo)
                al_convertir(archivo, destino)

        def al_leer(linea):                     # LibreOffice escribe "convert a.docx -> a.pdf using filter..."
            if linea.startswith("convert "):
                for archivo in lote:
                    if archivo.name in linea:
                        recoger(archivo)
        try:
            ejecutar_leyendo([libreoffice, f"-env:UserInstallation={perfil}", "--headless", "--convert-to", "pdf",
                              "--outdir", str(temporal)] + [str(a) for a in lote], al_leer, 30 + SEGUNDOS_MAXIMOS * len(lote))
        except RuntimeError as error:
            for archivo in lote:
                errores.setdefault(archivo, str(error))
        for archivo in lote:                    # por si algún renglón no se leyó bien
            recoger(archivo)
            if archivo not in listos:
                errores.setdefault(archivo, "LibreOffice no pudo convertirlo")
        shutil.rmtree(temporal, ignore_errors=True)
    return listos


def convertir_varios(archivos, carpeta_destino, unir, ya_convertidos=None, mapa=None, avanzar=lambda *datos: None):
    """Convierte varios archivos a PDF (y si unir=True, los junta en uno, en ese orden). Devuelve (creados, errores).
    Rápido: abre Office (o LibreOffice) UNA sola vez para todos los documentos, no una vez por archivo.
    Si tienes Microsoft Office lo usa primero (el PDF queda igual a como lo ves en Word); si no, LibreOffice.
    ya_convertidos = {archivo: pdf} que ya se hicieron (la vista previa): esos solo se copian, al instante.
    mapa = un diccionario que se llena con {archivo: pdf creado} (para saber qué salió de qué)."""
    total = len(archivos)
    temporal = Path(tempfile.mkdtemp(prefix="brooh_")) if unir else None
    resultado, problemas, hechos = {}, {}, [0]

    def carpeta_para(archivo):
        return temporal if unir else (carpeta_destino or archivo.parent)

    def al_convertir(archivo, pdf):
        resultado[archivo] = pdf
        hechos[0] += 1
        siguiente = archivos[min(hechos[0], total - 1)].name
        avanzar(siguiente, hechos[0] + 1, total)          # numero - 1 = cuántos van listos
        registro.info("Convertido: %s", archivo.name)

    avanzar(archivos[0].name, 1, total)
    documentos = []
    for archivo in archivos:
        tipo = tipo_de_archivo(archivo)
        if tipo == "pdf":
            if unir:
                al_convertir(archivo, archivo)
            else:
                problemas[archivo] = "ya es PDF"
        elif tipo == "imagen":
            try:
                destino = nombre_libre(carpeta_para(archivo) / f"{archivo.stem}.pdf")
                imagen_a_pdf(archivo, destino)
                al_convertir(archivo, destino)
            except Exception as error:
                problemas[archivo] = str(error)
                registro.exception("No pude convertir la imagen %s", archivo)
        elif tipo is None:
            problemas[archivo] = "formato no soportado"
        elif ya_convertidos and archivo in ya_convertidos and Path(ya_convertidos[archivo]).exists():
            hecho = Path(ya_convertidos[archivo])            # ya lo tenemos de la vista previa: solo copiarlo
            if unir:
                al_convertir(archivo, hecho)
            else:
                destino = nombre_libre(carpeta_para(archivo) / f"{archivo.stem}.pdf")
                shutil.copy2(hecho, destino)
                al_convertir(archivo, destino)
        else:
            documentos.append(archivo)

    pendientes = list(documentos)
    if pendientes and sys.platform == "win32":
        for tipo in ("word", "excel", "powerpoint"):
            grupo = [a for a in pendientes if tipo_de_archivo(a) == tipo]
            if grupo and office_instalado(tipo):
                listos = convertir_con_office(tipo, grupo, carpeta_para, al_convertir, problemas)
                pendientes = [a for a in pendientes if a not in listos]
    if pendientes:
        libreoffice = buscar_libreoffice()
        if libreoffice:
            for archivo in pendientes:
                problemas.pop(archivo, None)              # le damos otra oportunidad con LibreOffice
            listos = convertir_con_libreoffice(libreoffice, pendientes, carpeta_para, al_convertir, problemas)
            pendientes = [a for a in pendientes if a not in listos]
        for archivo in pendientes:
            problemas.setdefault(archivo, "necesitas LibreOffice (gratis) o Microsoft Office")

    if mapa is not None:
        mapa.update(resultado)
    errores = [f"{a.name}: {problemas[a]}" for a in archivos if a in problemas and a not in resultado]
    for texto in errores:
        registro.warning("No pude convertir %s", texto)
    creados = []
    if unir:
        en_orden = [resultado[a] for a in archivos if a in resultado]
        if en_orden:
            destino = nombre_libre((carpeta_destino or archivos[0].parent) / f"{archivos[0].stem} (unido).pdf")
            try:
                unir_pdfs(en_orden, destino)
                creados.append(destino)
            except Exception as error:
                errores.append(f"Unir: {error}")
                registro.exception("No pude unir los PDF")
        shutil.rmtree(temporal, ignore_errors=True)
    else:
        creados = [resultado[a] for a in archivos if a in resultado]
    return creados, errores


CARPETA_VISTAS = Path(tempfile.gettempdir()) / "brooh_vistas"   # PDF temporales para la vista previa
TIPOS_CON_VISTA = ("word", "excel", "powerpoint")                  # los que hay que convertir para poder verlos
_VISTAS_PREVIAS = {}       # (ruta, fecha de cambio) -> PDF temporal, o None si no se pudo
_HILOS_VIVOS = []          # hilos de vista previa que siguen trabajando aunque cierres la ventanilla


def clave_vista(ruta):
    """Si cambias el archivo, cambia su fecha y se vuelve a preparar la vista previa."""
    try:
        return str(ruta), ruta.stat().st_mtime_ns
    except OSError:
        return str(ruta), 0


def preparar_vistas(archivos, claves, avanzar):
    """Convierte los documentos 'en secreto' a una carpeta temporal para enseñar cómo se ven de verdad.
    Al darle Convertir, esos PDF ya hechos solo se copian (por eso después es instantáneo)."""
    if not getattr(preparar_vistas, "carpeta_limpia", False):      # lo de sesiones pasadas ya no sirve
        shutil.rmtree(CARPETA_VISTAS, ignore_errors=True)
        preparar_vistas.carpeta_limpia = True
    CARPETA_VISTAS.mkdir(parents=True, exist_ok=True)
    mapa = {}
    try:
        creados, errores = convertir_varios(archivos, CARPETA_VISTAS, False, mapa=mapa, avanzar=avanzar)
    finally:
        for archivo in archivos:
            _VISTAS_PREVIAS[claves[archivo]] = mapa.get(archivo)
    return creados, errores


def texto_de_paginas(indices):
    """{0, 1, 2, 4} -> '1-3, 5'  (por dentro las páginas empiezan en 0; para la gente, en 1)"""
    numeros, partes, inicio = sorted(n + 1 for n in indices), [], None
    for k, n in enumerate(numeros):
        if inicio is None:
            inicio = n
        if k == len(numeros) - 1 or numeros[k + 1] != n + 1:
            partes.append(str(inicio) if inicio == n else f"{inicio}-{n}")
            inicio = None
    return ", ".join(partes)


def tamano_legible(bytes_):
    """2_400_000 -> '2.3 MB'"""
    for unidad in ("bytes", "KB", "MB", "GB"):
        if bytes_ < 1024 or unidad == "GB":
            return f"{bytes_:.0f} {unidad}" if unidad == "bytes" else f"{bytes_:.1f} {unidad}"
        bytes_ /= 1024


def quitar_paginas(ruta, quitar, carpeta, avanzar):
    """Un PDF nuevo SIN las páginas de 'quitar' (empiezan en 0)."""
    from pypdf import PdfWriter
    lector = leer_pdf(ruta)
    nuevo = PdfWriter()
    for numero, pagina in enumerate(lector.pages, start=1):
        avanzar(f"Página {numero}", numero, len(lector.pages))
        if numero - 1 not in quitar:
            nuevo.add_page(pagina)
    destino = nombre_libre(carpeta / f"{ruta.stem} (sin páginas {texto_de_paginas(quitar)}).pdf")
    with open(destino, "wb") as archivo:
        nuevo.write(archivo)
    return [destino], []


def ordenar_paginas(ruta, orden, carpeta, avanzar):
    """Un PDF nuevo con las páginas en otro orden. orden = [2, 0, 1] -> la 3ª primero, luego la 1ª y la 2ª."""
    from pypdf import PdfWriter
    lector = leer_pdf(ruta)
    nuevo = PdfWriter()
    for numero, indice in enumerate(orden, start=1):
        avanzar(f"Página {indice + 1}", numero, len(orden))
        nuevo.add_page(lector.pages[indice])
    destino = nombre_libre(carpeta / f"{ruta.stem} (ordenado).pdf")
    with open(destino, "wb") as archivo:
        nuevo.write(archivo)
    return [destino], []


def firmar_pdf(ruta, imagen_firma, pagina, lugar, carpeta, avanzar):
    """Pone la firma (una imagen PNG con fondo transparente) en una página.
    lugar = (x, y, ancho, alto) de 0 a 1, medido desde la esquina de arriba a la izquierda de la página."""
    from pypdf import PdfReader, PdfWriter, Transformation
    avanzar(f"Página {pagina + 1}", 1, 1)
    nuevo = PdfWriter(clone_from=leer_pdf(ruta))
    hoja = nuevo.pages[pagina]
    if hoja.rotation:                                 # página girada: primero se "endereza" por dentro
        hoja.transfer_rotation_to_content()
    caja = hoja.cropbox
    ancho, alto = float(caja.width), float(caja.height)
    temporal = Path(tempfile.mkdtemp(prefix="brooh_firma_"))
    try:
        capa = temporal / "firma.pdf"                 # una hoja transparente del mismo tamaño, solo con la firma
        escritor = QPdfWriter(str(capa))
        escritor.setResolution(72)                    # 1 unidad = 1 punto del PDF
        escritor.setPageSize(QPageSize(QSizeF(ancho, alto), QPageSize.Unit.Point))
        escritor.setPageMargins(QMarginsF(0, 0, 0, 0))
        pintor = QPainter(escritor)
        pintor.setRenderHint(QPainter.SmoothPixmapTransform)
        x, y, w, h = lugar
        pintor.drawImage(QRectF(x * ancho, y * alto, w * ancho, h * alto), QImage(str(imagen_firma)))
        pintor.end()
        hoja.merge_transformed_page(PdfReader(str(capa)).pages[0],
                                    Transformation().translate(float(caja.left), float(caja.bottom)))
        destino = nombre_libre(carpeta / f"{ruta.stem} (firmado).pdf")
        with open(destino, "wb") as archivo:
            nuevo.write(archivo)
    finally:
        shutil.rmtree(temporal, ignore_errors=True)
    return [destino], []


def quitar_fondo_blanco(imagen, lado_maximo=900):
    """Para firmas pegadas o escaneadas: lo blanco se vuelve transparente y se recorta lo que sobra."""
    if max(imagen.width(), imagen.height()) > lado_maximo:
        imagen = imagen.scaled(lado_maximo, lado_maximo, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    imagen = imagen.convertToFormat(QImage.Format_ARGB32)
    ancho, alto = imagen.width(), imagen.height()
    datos = imagen.bits()                              # bytes: azul, verde, rojo, alfa por cada punto
    izquierda, arriba, derecha, abajo = ancho, alto, -1, -1
    for y in range(alto):
        fila = y * imagen.bytesPerLine()
        for x in range(ancho):
            i = fila + x * 4
            claro = min(datos[i], datos[i + 1], datos[i + 2])
            if claro > 215 or datos[i + 3] < 20:
                datos[i] = datos[i + 1] = datos[i + 2] = datos[i + 3] = 0
            else:
                if claro > 170:                       # orillas suaves
                    datos[i + 3] = datos[i + 3] * (215 - claro) // 45
                izquierda, arriba = min(izquierda, x), min(arriba, y)
                derecha, abajo = max(derecha, x), max(abajo, y)
    if derecha < 0:
        return None                                    # era todo blanco
    return imagen.copy(izquierda, arriba, derecha - izquierda + 1, abajo - arriba + 1)


NIVELES_LIGERO = {          # nivel: (calidad de las fotos 1-100, lado máximo de las fotos en px) - None = no tocar fotos
    "poco": (None, None),
    "equilibrado": (70, 2000),
    "maximo": (45, 1300),
}


def aligerar_pdf(ruta, nivel, carpeta, avanzar):
    """Hace el PDF más ligero (para mandarlo por correo o WhatsApp): comprime el texto, quita lo repetido
    y, según el nivel, baja un poco la calidad de las fotos. Si no se pudo reducir, no deja archivo nuevo."""
    from pypdf import PdfWriter
    nuevo = PdfWriter(clone_from=leer_pdf(ruta))
    calidad, lado_maximo = NIVELES_LIGERO[nivel]
    total = len(nuevo.pages)
    for numero, pagina in enumerate(nuevo.pages, start=1):
        avanzar(f"Página {numero}", numero, total)
        if calidad:
            for imagen in pagina.images:
                try:
                    foto = imagen.image                   # necesita Pillow
                    if foto is None or foto.mode not in ("RGB", "L") or min(foto.size) < 120:
                        continue
                    if max(foto.size) > lado_maximo:
                        foto = foto.copy()
                        foto.thumbnail((lado_maximo, lado_maximo))
                    imagen.replace(foto, quality=calidad)
                except Exception as error:
                    registro.debug("No pude aligerar una imagen de la página %d: %s", numero, error)
        try:
            pagina.compress_content_streams(level=9)
        except Exception as error:
            registro.debug("No pude comprimir la página %d: %s", numero, error)
    try:
        nuevo.compress_identical_objects(remove_identicals=True, remove_orphans=True)
    except Exception as error:
        registro.debug("compress_identical_objects: %s", error)
    destino = nombre_libre(carpeta / f"{ruta.stem} (ligero).pdf")
    with open(destino, "wb") as archivo:
        nuevo.write(archivo)
    antes, despues = ruta.stat().st_size, destino.stat().st_size
    registro.info("Más ligero: %s -> %s", tamano_legible(antes), tamano_legible(despues))
    if despues >= antes * 0.97:
        destino.unlink()                              # es nuestro archivo nuevo, no el tuyo
        return [], [f"ya estaba ligero ({tamano_legible(antes)}); no se pudo reducir más"]
    return [destino], []


class HiloTrabajo(QThread):
    """Hace un trabajo largo en segundo plano para que Brooh no se congele.
    'funcion' recibe sus argumentos + avanzar=..., y devuelve (archivos creados, errores)."""
    avanzo = Signal(str, int, int)       # qué está haciendo, número actual, total
    termino = Signal(list, list)         # archivos creados, errores

    def __init__(self, funcion, *argumentos):
        super().__init__()
        self.funcion = funcion
        self.argumentos = argumentos

    def run(self):
        nombre = self.funcion.__name__
        registro.info("Empieza: %s", nombre)
        try:
            creados, errores = self.funcion(*self.argumentos, avanzar=self.avanzo.emit)
        except RuntimeError as error:
            creados, errores = [], [str(error)]
            registro.warning("%s: %s", nombre, error)
        except Exception as error:
            creados, errores = [], [f"error inesperado: {error}"]
            registro.exception("Falló %s", nombre)
        self.termino.emit(creados, errores)


# ------------------------------------------------------------------
#  6b. DIBUJOS COMPARTIDOS (los usan Brooh y la ventanilla)
# ------------------------------------------------------------------
def pintar_icono(pintor, tipo, centro, tamano, color):
    """Íconos de línea simples. 'tamano' = 1 es el tamaño normal de la barra."""
    lapiz = QPen(color, 1.6)
    lapiz.setCapStyle(Qt.RoundCap)
    lapiz.setJoinStyle(Qt.RoundJoin)
    pintor.setPen(lapiz)
    pintor.setBrush(Qt.NoBrush)
    P = lambda x, y: QPointF(centro.x() + x * tamano, centro.y() + y * tamano)
    if tipo == "doc":
        hoja = QPainterPath(P(-5.5, -7.5))
        hoja.lineTo(P(2, -7.5))
        hoja.lineTo(P(5.5, -4))
        hoja.lineTo(P(5.5, 7.5))
        hoja.lineTo(P(-5.5, 7.5))
        hoja.closeSubpath()
        pintor.drawPath(hoja)
        pintor.drawLine(P(2, -7.5), P(2, -4))
        pintor.drawLine(P(2, -4), P(5.5, -4))
        for y in (0, 3.5):
            pintor.drawLine(P(-2.8, y), P(2.8, y))
    elif tipo == "bell":
        ruta = QPainterPath(P(-6, 3.5))
        ruta.lineTo(P(-6, -0.5))
        ruta.arcTo(QRectF(P(-6, -6.5), P(6, 5.5)), 180, -180)
        ruta.lineTo(P(6, 3.5))
        pintor.drawPath(ruta)
        pintor.drawLine(P(-7.5, 3.5), P(7.5, 3.5))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color)
        pintor.drawEllipse(P(0, 6.3), 1.4 * tamano, 1.4 * tamano)
    elif tipo == "check":
        pintor.drawEllipse(centro, 7 * tamano, 7 * tamano)
        ruta = QPainterPath(P(-3.2, 0.2))
        ruta.lineTo(P(-1, 2.6))
        ruta.lineTo(P(3.4, -2.4))
        pintor.drawPath(ruta)
    elif tipo == "chat":
        pintor.drawRoundedRect(QRectF(P(-7, -5.5), P(7, 4)), 3.5 * tamano, 3.5 * tamano)
        ruta = QPainterPath(P(-3, 4))
        ruta.lineTo(P(-4.5, 7.5))
        ruta.lineTo(P(1, 4))
        pintor.drawPath(ruta)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color)
        for dx in (-3, 0, 3):
            pintor.drawEllipse(P(dx, -0.8), 1.0 * tamano, 1.0 * tamano)
    elif tipo == "gear":
        pintor.drawEllipse(centro, 5 * tamano, 5 * tamano)
        for k in range(8):
            angulo = k * math.pi / 4
            pintor.drawLine(P(5 * math.cos(angulo), 5 * math.sin(angulo)),
                            P(7.5 * math.cos(angulo), 7.5 * math.sin(angulo)))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color)
        pintor.drawEllipse(centro, 1.6 * tamano, 1.6 * tamano)
    elif tipo == "power":
        pintor.drawArc(QRectF(P(-6, -6), P(6, 6)), 120 * 16, 300 * 16)   # círculo abierto arriba
        pintor.drawLine(P(0, -8), P(0, -1))
    elif tipo == "folder":
        ruta = QPainterPath(P(-6, -4.5))
        ruta.lineTo(P(-2, -4.5))
        ruta.lineTo(P(-0.5, -3))
        ruta.lineTo(P(6, -3))
        ruta.lineTo(P(6, 4.5))
        ruta.lineTo(P(-6, 4.5))
        ruta.closeSubpath()
        pintor.drawPath(ruta)
    elif tipo == "dividir":
        pintor.drawRoundedRect(QRectF(P(-6.5, -5.5), P(-1, 5.5)), 1, 1)
        pintor.drawRoundedRect(QRectF(P(1, -5.5), P(6.5, 5.5)), 1, 1)
    elif tipo == "imagen":
        pintor.drawRoundedRect(QRectF(P(-6.5, -5), P(6.5, 5)), 1.5, 1.5)
        montana = QPainterPath(P(-5, 3.5))
        montana.lineTo(P(-1.5, -0.5))
        montana.lineTo(P(1, 2))
        montana.lineTo(P(2.5, 0.5))
        montana.lineTo(P(5, 3.5))
        pintor.drawPath(montana)
    elif tipo == "candado":
        pintor.drawRoundedRect(QRectF(P(-5, -1), P(5, 6)), 1.5, 1.5)
        pintor.drawArc(QRectF(P(-3.2, -6.5), P(3.2, 3)), 0, 180 * 16)
    elif tipo == "basura":
        pintor.drawLine(P(-6.5, -4.5), P(6.5, -4.5))
        pintor.drawPolyline([P(-2, -4.5), P(-2, -7), P(2, -7), P(2, -4.5)])
        pintor.drawPolyline([P(-4.8, -4.5), P(-4, 7), P(4, 7), P(4.8, -4.5)])
        pintor.drawLine(P(-1.5, -1.5), P(-1.3, 4))
        pintor.drawLine(P(1.5, -1.5), P(1.3, 4))
    elif tipo == "ordenar":
        pintor.drawLine(P(-3.5, 7), P(-3.5, -7))
        pintor.drawPolyline([P(-6.5, -4), P(-3.5, -7), P(-0.5, -4)])
        pintor.drawLine(P(3.5, -7), P(3.5, 7))
        pintor.drawPolyline([P(0.5, 4), P(3.5, 7), P(6.5, 4)])
    elif tipo == "ligero":
        pintor.drawLine(P(0, -8), P(0, -2.5))
        pintor.drawPolyline([P(-3, -5.5), P(0, -2.5), P(3, -5.5)])
        pintor.drawLine(P(0, 8), P(0, 2.5))
        pintor.drawPolyline([P(-3, 5.5), P(0, 2.5), P(3, 5.5)])
        pintor.drawLine(P(-7, 0), P(7, 0))
    elif tipo in ("ojo", "ojo_no"):
        forma = QPainterPath(P(-7.5, 0))
        forma.quadTo(P(0, -7), P(7.5, 0))
        forma.quadTo(P(0, 7), P(-7.5, 0))
        pintor.drawPath(forma)
        pintor.drawEllipse(P(0, 0), 2.4 * tamano, 2.4 * tamano)
        if tipo == "ojo_no":
            pintor.drawLine(P(-6, 6), P(6, -6))
    elif tipo == "reloj":
        pintor.drawEllipse(P(0, 1), 6.5 * tamano, 6.5 * tamano)
        pintor.drawLine(P(0, 1), P(0, -2.5))
        pintor.drawLine(P(0, 1), P(2.8, 2.6))
        pintor.drawLine(P(-2, -7.5), P(2, -7.5))
    elif tipo == "firma":
        trazo = QPainterPath(P(-7.5, 3))
        trazo.cubicTo(P(-5, -7), P(-2.5, 6), P(0, 0))
        trazo.cubicTo(P(2, -5), P(4, 5), P(7.5, -2.5))
        pintor.drawPath(trazo)
        pintor.drawLine(P(-7.5, 7), P(7.5, 7))
    elif tipo in ("arriba", "abajo"):
        lado = -1 if tipo == "arriba" else 1
        pintor.drawPolyline([P(-4.5, -2.2 * lado), P(0, 2.2 * lado), P(4.5, -2.2 * lado)])
    elif tipo == "close":
        pintor.drawLine(P(-3, -3), P(3, 3))
        pintor.drawLine(P(-3, 3), P(3, -3))
    elif tipo == "reset":
        pintor.drawArc(QRectF(P(-4.5, -4.5), P(4.5, 4.5)), 90 * 16, 270 * 16)
        pintor.drawLine(P(0, -4.5), P(2.2, -6.5))
        pintor.drawLine(P(0, -4.5), P(2.2, -2.5))


def color_entre(a, b, t):
    """Un color entre a y b (t = 0 -> a, t = 1 -> b)."""
    return QColor(int(a.red() + (b.red() - a.red()) * t), int(a.green() + (b.green() - a.green()) * t),
                  int(a.blue() + (b.blue() - a.blue()) * t), int(a.alpha() + (b.alpha() - a.alpha()) * t))


EXPRESIONES = {   # cómo cambia cada ojo: (alto del izquierdo, alto del derecho, apertura, mirada extra x, y)
    "normal": (1.0, 1.0, 1.0, 0, 0),
    "curioso": (1.12, 0.88, 1.0, 2, -1),     # llegó un archivo: un ojo más grande, mira hacia arriba
    "concentrado": (1.0, 1.0, 0.55, 0, 2),   # trabajando: ojos entrecerrados
    "sorprendido": (1.2, 1.2, 1.0, 0, -1),   # algo salió mal
    "sueno": (1.0, 1.0, 0.3, 0, 3),          # a punto de dormirse
}


def pintar_ojos(pintor, centro, ancho, alto, apertura=1.0, mirar=(0.0, 0.0), feliz=False, expresion="normal"):
    """Ojos de Brooh: píldoras de vidrio con volumen (degradado, sombra abajo y un brillo que se mueve
    un poquito al revés de la mirada, como un reflejo de verdad). feliz=True -> ojos ^ ^ con cachetes.
    expresion: normal, curioso, concentrado, sorprendido o sueno (ver EXPRESIONES)."""
    espacio = ancho * 1.35
    alto_izquierdo, alto_derecho, apertura_extra, extra_x, extra_y = EXPRESIONES.get(expresion, EXPRESIONES["normal"])
    escala_mirada = ancho / 26                            # la mirada extra es proporcional al tamaño
    for lado in (-1, 1):
        x = centro.x() + lado * (espacio / 2 + ancho / 2) + mirar[0] + extra_x * escala_mirada
        y = centro.y() + mirar[1] + extra_y * escala_mirada
        if feliz:
            lapiz = QPen(COLOR_OJO, ancho * 0.42)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.setBrush(Qt.NoBrush)
            arco = QPainterPath(QPointF(x - ancho * 0.6, y + alto * 0.15))
            arco.quadTo(QPointF(x, y - alto * 0.55), QPointF(x + ancho * 0.6, y + alto * 0.15))
            pintor.drawPath(arco)
            if ancho >= 9:                                # cachetes
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(QColor(255, 120, 150, 60))
                pintor.drawEllipse(QPointF(x, y + alto * 0.62), ancho * 0.5, ancho * 0.26)
            continue
        alto_ahora = max(2.0, alto * apertura * apertura_extra * (alto_izquierdo if lado < 0 else alto_derecho))
        ojo = QRectF(x - ancho / 2, y - alto_ahora / 2, ancho, alto_ahora)
        radio = min(ancho, alto_ahora) / 2
        pintor.setPen(Qt.NoPen)
        if COLOR_BRILLO_OJOS is not None:                  # el tema claro no lleva resplandor
            for crece, alfa in ((ancho * 0.42, 9), (ancho * 0.28, 14), (ancho * 0.16, 26), (ancho * 0.07, 48)):
                aura = ojo.adjusted(-crece, -crece, crece, crece)
                pintor.setBrush(con_transparencia(COLOR_BRILLO_OJOS, alfa))
                pintor.drawRoundedRect(aura, min(aura.width(), aura.height()) / 2, min(aura.width(), aura.height()) / 2)
        # Cuerpo con volumen: más claro arriba, un poco más oscuro abajo
        blanco, profundo = QColor(255, 255, 255), color_entre(COLOR_OJO, QColor(60, 100, 220), 0.35)
        degradado = QLinearGradient(ojo.topLeft(), ojo.bottomLeft())
        degradado.setColorAt(0, color_entre(COLOR_OJO, blanco, 0.45))
        degradado.setColorAt(0.55, COLOR_OJO)
        degradado.setColorAt(1, color_entre(COLOR_OJO, profundo, 0.6))
        pintor.setBrush(degradado)
        pintor.drawRoundedRect(ojo, radio, radio)
        if ancho < 8 or alto_ahora < ancho * 0.6:          # muy chiquito o cerrado: sin detalles
            continue
        # Sombra interna abajo
        pintor.setBrush(con_transparencia(profundo, 45))
        pintor.drawRoundedRect(QRectF(ojo.left() + ancho * 0.14, ojo.bottom() - alto_ahora * 0.22, ancho * 0.72, alto_ahora * 0.15),
                               ancho * 0.3, alto_ahora * 0.07)
        # Brillo: se mueve un poquito al revés de la mirada (parece vidrio)
        brillo = QPointF(ojo.left() + ancho * 0.33 - mirar[0] * 0.25, ojo.top() + alto_ahora * 0.25 - mirar[1] * 0.25)
        pintor.setBrush(QColor(255, 255, 255, 225))
        pintor.drawEllipse(brillo, ancho * 0.13, alto_ahora * 0.085)
        pintor.setBrush(QColor(255, 255, 255, 110))
        pintor.drawEllipse(QPointF(ojo.left() + ancho * 0.64, ojo.top() + alto_ahora * 0.37), ancho * 0.06, alto_ahora * 0.04)


_GRANO = {}


def textura_grano(tamano=128):
    """Un cuadrito de 'grano' de vidrio (puntitos claros y oscuros casi invisibles). Se hace una vez y se repite."""
    if tamano not in _GRANO:
        imagen = QImage(tamano, tamano, QImage.Format_ARGB32)
        imagen.fill(QColor(0, 0, 0, 0))
        azar = random.Random(7)
        for _ in range(tamano * tamano // 3):
            claro = azar.random() < 0.5
            alfa = azar.randint(4, 11) if claro else azar.randint(8, 18)
            imagen.setPixelColor(azar.randrange(tamano), azar.randrange(tamano),
                                 QColor(255, 255, 255, alfa) if claro else QColor(0, 0, 0, alfa))
        _GRANO[tamano] = imagen
    return _GRANO[tamano]


def pintar_vidrio(pintor, forma, rect, tiempo, centro_luz=None):
    """La 'textura' de Brooh encima de su pantalla: grano fino, reflejo en diagonal, orillas más oscuras
    y una luz azul que respira detrás de los ojos. forma = el QPainterPath de la pantalla."""
    pintor.save()
    pintor.setClipPath(forma, Qt.IntersectClip)
    pintor.setPen(Qt.NoPen)
    pintor.drawTiledPixmap(rect, QPixmap.fromImage(textura_grano()))
    viñeta = QRadialGradient(rect.center(), max(rect.width(), rect.height()) * 0.62)
    viñeta.setColorAt(0.55, QColor(0, 0, 0, 0))
    viñeta.setColorAt(1, QColor(0, 0, 0, 55 if COLOR_BRILLO_OJOS is not None else 18))
    pintor.setBrush(viñeta)
    pintor.drawRect(rect)
    reflejo = QPainterPath()
    reflejo.moveTo(rect.left() + rect.width() * 0.06, rect.top())
    reflejo.lineTo(rect.left() + rect.width() * 0.30, rect.top())
    reflejo.lineTo(rect.left() + rect.width() * 0.14, rect.bottom())
    reflejo.lineTo(rect.left() - rect.width() * 0.10, rect.bottom())
    reflejo.closeSubpath()
    brillo = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    brillo.setColorAt(0, QColor(255, 255, 255, 16))
    brillo.setColorAt(1, QColor(255, 255, 255, 0))
    pintor.setBrush(brillo)
    pintor.drawPath(reflejo)
    if centro_luz is not None and COLOR_BRILLO_OJOS is not None:      # luz que respira (más fuerte, más suave...)
        respira = 0.75 + 0.25 * math.sin(tiempo * 1.6)
        luz = QRadialGradient(centro_luz, min(rect.width(), rect.height()) * 0.75)
        luz.setColorAt(0, con_transparencia(COLOR_BRILLO_OJOS, int(30 * respira)))
        luz.setColorAt(1, con_transparencia(COLOR_BRILLO_OJOS, 0))
        pintor.setBrush(luz)
        pintor.drawRect(rect)
    pintor.restore()


# ------------------------------------------------------------------
#  7. LA VENTANA DE BROOH
# ------------------------------------------------------------------
class Brooh(QWidget):
    """
    La ventana de Brooh. Tiene tres modos:
    - DORMIDO:    un trapecio pequeño pegado arriba de la pantalla.
    - DESPIERTO:  una pantalla con sus ojos y una barra de botones.
    - VENTANILLA: al darle archivos se transforma en una ventana para trabajar (clase Ventanilla, sección 8).
    La variable que manda es self.apertura: 0 = dormido, 1 = despierto (y todo lo de en medio es la animación).
    """

    # ======================================================
    #  7.1 Arranque
    # ======================================================
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setFixedSize(VENTANA_ANCHO, VENTANA_ALTO)

        self.config = cargar_config()
        self.inicio_con_windows = inicio_automatico_activo()

        # Fuentes (se crean una sola vez para no gastar tiempo al dibujar)
        self.fuente_texto = QFont("Segoe UI", 8)
        self.fuente_negrita = QFont("Segoe UI", 8, QFont.DemiBold)
        self.fuente_titulo = QFont("Segoe UI", 9, QFont.Bold)
        self.fuente_simbolo = QFont("Segoe UI Symbol", 9)
        self.fuente_z = [QFont("Segoe UI", 9, QFont.Bold), QFont("Segoe UI", 12, QFont.Bold)]

        # Imágenes de cada tema (las sombras ya vienen dibujadas: se generan con los scripts de diseño/)
        carpeta_img = CARPETA / "frames"
        self.imagenes = {}
        for tema, sufijo in (("oscuro", ""), ("claro", "_claro")):
            self.imagenes[tema] = {
                "dormido": QPixmap(str(carpeta_img / f"dormido_base{sufijo}.png")),
                "dormido_ojos": QPixmap(str(carpeta_img / f"dormido_ojos{sufijo}.png")),
                "despierto": QPixmap(str(carpeta_img / f"despierto_base{sufijo}.png")),
            }
            for nombre, img in self.imagenes[tema].items():
                if img.isNull():
                    registro.warning("No encontré la imagen '%s' del tema %s en %s", nombre, tema, carpeta_img)
        if self.config["tema"] not in TEMAS:
            self.config["tema"] = "oscuro"
        self.cambiar_tema_pendiente = False    # el tema cambia justo cuando Brooh cierra los ojos
        self.usar_tema(self.config["tema"])
        # La silueta sirve para que los clics fuera de la pantalla pasen a las ventanas de abajo
        silueta = QImage(str(carpeta_img / "despierto_silueta.png"))
        if not silueta.isNull():
            silueta = silueta.scaled(VENTANA_ANCHO, VENTANA_ALTO)
            self.region_despierto = QRegion(QBitmap.fromImage(silueta.createAlphaMask()))
        else:
            self.region_despierto = QRegion(0, 0, VENTANA_ANCHO, VENTANA_ALTO)

        # --- Animación ---
        self.tiempo = 0.0                  # segundos desde que abrió Brooh (para respirar, flotar, etc.)
        self.pasos = 0                     # cuántas veces ha corrido paso_de_animacion()
        self.apertura = 0.0                # 0 = dormido ... 1 = despierto
        self.velocidad_apertura = 0.0      # qué tan rápido cambia la apertura (para el efecto resorte)
        self.abierto = False               # ¿debería estar despierto ahora?
        self.ms_para_dormir = 0            # cuenta regresiva antes de dormirse
        self.ms_mantener_abierto = 0       # tiempo extra despierto (por ejemplo, tras terminar un PDF)
        self.abierto_por_clic = False      # para el modo "despertar con clic"
        self.cuadro_parpadeo = None        # None = ojos abiertos; 0..3 = parpadeando
        self.ms_en_cuadro = 0
        self.ms_para_parpadear = random.randint(*MS_ENTRE_PARPADEOS)
        self._mascara_actual = None

        # --- Qué se ve en la pantalla ---
        self.pantalla = "inicio"           # inicio, pdf, opciones, pronto, aviso
        self.aviso = ("", "")              # mensaje corto: (título, detalle)
        self.ms_aviso = 0
        self.herramienta_pronto = None     # la herramienta "próximamente" que se está mostrando
        self.zona_bajo_mouse = None        # qué botón/zona tiene el mouse encima
        self.brillo = {}                   # zona -> 0..1, qué tan iluminado está un botón (animado)
        self.sacudida = {}                 # zona -> 0..1, botones que se sacuden ("todavía no")

        # --- Herramientas PDF (el trabajo de verdad se hace en la ventanilla, sección 8) ---
        self.carpeta_ultimo_pdf = None     # la carpeta del último archivo creado
        self.ventanilla = None                 # Brooh en modo ventanilla (si está abierta)
        self.isla = None                       # Brooh en modo isla de estudio (Pomodoro + música)
        self.arrastrando_archivos = False
        self.dialogo_abierto = False

        # --- Mouse ---
        self.mouse_presionado = False
        self.zona_presionada = None
        self.punto_presionado = QPointF().toPoint()
        self.posicion_al_presionar = self.pos()
        self.moviendo_ventana = False

        self.aplicar_posicion()
        self.actualizar_mascara()
        self.crear_bandeja()

        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self.paso_de_animacion)
        self.reloj.start(MS_POR_PASO)
        registro.info("Brooh listo%s", " (modo depuración)" if MODO_DEPURACION else "")

    # ======================================================
    #  7.2 Bandeja del sistema (el ícono junto al reloj)
    # ======================================================
    def crear_bandeja(self):
        self.bandeja = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        icono = QIcon(str(CARPETA / "frames" / "icono.png"))   # logo nuevo (diseño/generar_icono.py)
        self.bandeja = QSystemTrayIcon(icono, self)
        self.bandeja.setToolTip("Brooh")
        self.menu_bandeja = QMenu()
        self.menu_bandeja.addAction("Mostrar / ocultar Brooh", self.alternar_visible)
        self.menu_bandeja.addAction("Salir", QApplication.quit)
        self.bandeja.setContextMenu(self.menu_bandeja)
        self.bandeja.activated.connect(self.al_clic_bandeja)
        self.bandeja.show()

    def al_clic_bandeja(self, motivo):
        if motivo == QSystemTrayIcon.Trigger:
            self.alternar_visible()

    def alternar_visible(self):
        if self.isla is not None:              # estudiando: muestra la isla (y la desenrolla)
            self.isla.mostrar()
            return
        if self.ventanilla is not None:        # si Brooh está en modo ventanilla, la muestra
            self.ventanilla.mostrar()
            return
        if self.isVisible():
            self.ocultar_en_bandeja()
        else:
            self.aplicar_posicion()
            self.show()
            self.reloj.start(MS_POR_PASO)

    def ocultar_en_bandeja(self):
        if self.bandeja is None:
            return   # sin bandeja no se puede ocultar (así nunca lo pierdes)
        self.hide()
        self.reloj.stop()
        self.bandeja.showMessage("Brooh", "Sigo aquí en la bandeja. Dale clic a mi ícono para mostrarme.",
                                 QSystemTrayIcon.Information, 3000)

    # ======================================================
    #  7.3 Posición en la pantalla
    # ======================================================
    def aplicar_posicion(self):
        monitor = QGuiApplication.primaryScreen().geometry()
        if self.config["mover_libre"] and self.config["posicion"]:
            x = int(self.config["posicion"][0] - VENTANA_ANCHO // 2)
            y = int(self.config["posicion"][1])
        else:
            x = monitor.center().x() - VENTANA_ANCHO // 2
            y = monitor.top() + MARGEN_SUPERIOR
        self.mover_dentro_de_pantalla(x, y)

    def mover_dentro_de_pantalla(self, x, y):
        todo = QGuiApplication.primaryScreen().virtualGeometry()
        x = min(max(x, todo.left()), todo.right() - VENTANA_ANCHO + 1)
        y = min(max(y, todo.top()), todo.bottom() - VENTANA_ALTO + 1)
        self.move(x, y)

    def centrar(self):
        self.config["posicion"] = None
        guardar_config(self.config)
        monitor = QGuiApplication.primaryScreen().geometry()
        self.mover_dentro_de_pantalla(monitor.center().x() - VENTANA_ANCHO // 2, monitor.top() + MARGEN_SUPERIOR)

    # ======================================================
    #  7.3b Tema claro / oscuro
    # ======================================================
    def usar_tema(self, nombre):
        """Cambia colores e imágenes al tema elegido."""
        aplicar_tema(nombre)
        self.img_dormido = self.imagenes[nombre]["dormido"]
        self.img_dormido_ojos = self.imagenes[nombre]["dormido_ojos"]
        self.img_despierto = self.imagenes[nombre]["despierto"]
        self.update()

    def alternar_tema(self):
        """Brooh parpadea y, con los ojos cerrados, cambia de tema (ver paso_de_animacion)."""
        self.config["tema"] = "claro" if self.config["tema"] == "oscuro" else "oscuro"
        guardar_config(self.config)
        registro.info("Tema: %s", self.config["tema"])
        self.cambiar_tema_pendiente = True
        self.cuadro_parpadeo, self.ms_en_cuadro = 0, 0
        self.avisar("Tema " + self.config["tema"], "Así me veo ahora")

    # ======================================================
    #  7.4 Tamaño visible y máscara
    # ======================================================
    def escala_despierto(self):
        """Qué tan grande se dibuja la pantalla: chiquita al empezar a despertar, completa al final."""
        return mezclar(0.28, 1.0, limitar(self.apertura, 0.0, 1.05))

    def rect_visible(self):
        """El rectángulo (en la pantalla del monitor) que ocupa Brooh ahora mismo."""
        escala = self.escala_despierto()
        ancho, alto = int(PANTALLA_ANCHO * escala), int(PANTALLA_ALTO * escala)
        return QRect(self.x() + (VENTANA_ANCHO - ancho) // 2, self.y(), ancho, alto)

    def actualizar_mascara(self):
        """La máscara decide dónde la ventana recibe clics; lo de afuera pasa a las ventanas de abajo."""
        if self.apertura < 0.02:
            forma = "dormido"
        elif self.apertura > 0.97 and abs(self.velocidad_apertura) < 0.01:
            forma = "despierto"
        else:
            forma = "animando"
        if forma == self._mascara_actual:
            return
        if forma == "dormido":
            self.setMask(QRegion(int(VENTANA_ANCHO / 2 - TAMANO_DORMIDO[0] / 2), 0, TAMANO_DORMIDO[0], TAMANO_DORMIDO[1]))
        elif forma == "despierto":
            self.setMask(self.region_despierto)
        else:
            self.setMask(QRegion(0, 0, VENTANA_ANCHO, VENTANA_ALTO))
        self._mascara_actual = forma

    def mouse_sobre_trapecio(self, punto):
        """¿El mouse está encima del trapecio donde duerme Brooh? Usa la forma real, no un rectángulo."""
        centro_x = self.x() + VENTANA_ANCHO / 2
        arriba = self.y() - 2            # 2 px de tolerancia en el borde de la pantalla
        abajo = self.y() + TRAPECIO_ALTO
        forma = QPolygonF([
            QPointF(centro_x - TRAPECIO_ARRIBA / 2, arriba), QPointF(centro_x + TRAPECIO_ARRIBA / 2, arriba),
            QPointF(centro_x + TRAPECIO_ABAJO / 2, abajo), QPointF(centro_x - TRAPECIO_ABAJO / 2, abajo),
        ])
        return forma.containsPoint(QPointF(punto), Qt.OddEvenFill)

    # ======================================================
    #  7.5 El reloj: se ejecuta cada MS_POR_PASO milisegundos
    # ======================================================
    def paso_de_animacion(self):
        self.tiempo += MS_POR_PASO / 1000
        self.pasos += 1

        # 1) ¿El mouse está encima?
        mouse = QCursor.pos()
        if self.apertura > 0.5:
            margen_arriba = 6 if self.config["mover_libre"] else 14
            mouse_encima = self.rect_visible().adjusted(-16, -margen_arriba, 16, 20).contains(mouse)
        else:
            mouse_encima = self.mouse_sobre_trapecio(mouse)   # dormido: solo si el mouse toca el trapecio

        # 2) ¿Debe estar despierto?
        ocupado = self.arrastrando_archivos or self.dialogo_abierto
        quiere_abrir = mouse_encima if self.config["abrir_al_pasar"] else (mouse_encima and self.abierto_por_clic)
        if quiere_abrir or ocupado:
            self.ms_para_dormir = MS_ANTES_DE_DORMIR
        else:
            self.ms_para_dormir -= MS_POR_PASO
            if self.ms_mantener_abierto > 0:
                self.ms_mantener_abierto -= MS_POR_PASO
        estaba_abierto = self.abierto
        self.abierto = quiere_abrir or ocupado or self.ms_para_dormir > 0 or self.ms_mantener_abierto > 0
        if self.abierto != estaba_abierto:
            registro.debug("Brooh %s", "despierta" if self.abierto else "se duerme")
        if not self.abierto:
            self.abierto_por_clic = False

        # 3) Efecto resorte: la apertura persigue su objetivo y rebota un poquito
        objetivo = 1.0 if self.abierto else 0.0
        self.velocidad_apertura += (objetivo - self.apertura) * 0.32   # qué tan fuerte jala el resorte
        self.velocidad_apertura *= 0.68                                  # freno (si es muy alto, rebota más)
        self.apertura += self.velocidad_apertura
        animando = abs(self.velocidad_apertura) > 0.002 or abs(objetivo - self.apertura) > 0.002
        self.actualizar_mascara()

        # 4) Botones: se iluminan suave al pasar el mouse, y las sacudidas se calman
        for zona, *_ in BARRA:
            meta = 1.0 if self.zona_bajo_mouse == zona else 0.0
            self.brillo[zona] = self.brillo.get(zona, 0.0) + (meta - self.brillo.get(zona, 0.0)) * 0.25
        for zona in list(self.sacudida):
            self.sacudida[zona] = max(0.0, self.sacudida[zona] - 0.03)

        # 5) Los avisos cortos desaparecen solos
        if self.ms_aviso > 0:
            self.ms_aviso -= MS_POR_PASO
            if self.ms_aviso <= 0 and self.pantalla == "aviso":
                self.pantalla = "inicio"

        # 6) Al dormirse del todo, regresa a los ojos
        if not self.abierto and self.apertura < 0.02:
            self.pantalla = "inicio"

        # 7) Parpadeo (solo despierto)
        if self.apertura > 0.5:
            if self.cuadro_parpadeo is None:
                self.ms_para_parpadear -= MS_POR_PASO
                if self.ms_para_parpadear <= 0:
                    self.cuadro_parpadeo, self.ms_en_cuadro = 0, 0
            else:
                if self.cambiar_tema_pendiente and APERTURA_OJOS_AL_PARPADEAR[self.cuadro_parpadeo] < 0.2:
                    self.usar_tema(self.config["tema"])          # ojos cerrados: ¡ahora!
                    self.cambiar_tema_pendiente = False
                self.ms_en_cuadro += MS_POR_PASO
                if self.ms_en_cuadro >= MS_POR_CUADRO_PARPADEO:
                    self.ms_en_cuadro = 0
                    self.cuadro_parpadeo += 1
                    if self.cuadro_parpadeo >= len(APERTURA_OJOS_AL_PARPADEAR):
                        self.cuadro_parpadeo = None
                        self.ms_para_parpadear = random.randint(*MS_ENTRE_PARPADEOS)
        else:
            self.cuadro_parpadeo = None
            if self.cambiar_tema_pendiente:                      # dormido: cambia sin parpadear
                self.usar_tema(self.config["tema"])
                self.cambiar_tema_pendiente = False

        # 8) Dormido y quieto: se redibuja poco para no gastar batería
        if animando or self.abierto or self.pasos % 3 == 0:
            self.update()

    # ======================================================
    #  7.6 Dibujo general
    # ======================================================
    def paintEvent(self, event):
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)

        # sueño: 1 = dormido en su trapecio, 0 = despierto. Cambia rápido al empezar a despertar.
        sueño = 1 - limitar(self.apertura * 3)

        if sueño < 0.99:
            pintor.save()
            # La pantalla crece desde arriba al centro (donde está el trapecio)
            escala = self.escala_despierto()
            pintor.translate(VENTANA_ANCHO / 2, 0)
            pintor.scale(escala, escala)
            pintor.translate(-VENTANA_ANCHO / 2, 0)
            pintor.setOpacity(1 - sueño)
            if not self.img_despierto.isNull():
                pintor.drawPixmap(QRectF(0, 0, VENTANA_ANCHO, VENTANA_ALTO), self.img_despierto,
                                  QRectF(self.img_despierto.rect()))
            # Textura de vidrio encima (grano, reflejo, orillas y la luz que respira detrás de los ojos)
            forma = QPainterPath()
            forma.addRoundedRect(QRectF(PANTALLA_X, -30, PANTALLA_ANCHO, PANTALLA_ALTO + 30), 30, 30)   # arriba recto
            luz = punto_en_pantalla(PANTALLA_ANCHO / 2, (CONTENIDO_Y + BARRA_Y - 18) / 2 + 2) if self.pantalla == "inicio" else None
            pintar_vidrio(pintor, forma, QRectF(PANTALLA_X, 0, PANTALLA_ANCHO, PANTALLA_ALTO), self.tiempo, luz)
            detalles = limitar((self.apertura - 0.55) / 0.35)   # los detalles aparecen al final
            if detalles > 0.01:
                pintor.setOpacity(detalles)
                self.pintar_barra(pintor, detalles)
                pintor.setOpacity(detalles)
                self.pintar_pantalla(pintor)
            pintor.restore()

        if sueño > 0.01:
            self.pintar_dormido(pintor, sueño)
        if MOSTRAR_ZONAS:
            self.pintar_depuracion(pintor)
        pintor.end()

    def pintar_dormido(self, pintor, sueño):
        """Brooh dormido en su trapecio: imagen fija + ojos que 'respiran' + sus z."""
        if self.img_dormido.isNull():
            return
        destino = QRectF(VENTANA_ANCHO / 2 - 60, 0, 120, 54)     # 120 x 54 = tamaño de la imagen en pantalla
        pintor.setOpacity(sueño)
        pintor.drawPixmap(destino, self.img_dormido, QRectF(self.img_dormido.rect()))

        respira = 0.5 + 0.5 * math.sin(self.tiempo * 1.8)      # va de 0 a 1 y de regreso, despacito
        pintor.setOpacity(sueño * (0.55 + 0.45 * respira))
        pintor.drawPixmap(destino, self.img_dormido_ojos, QRectF(self.img_dormido_ojos.rect()))

        pintor.setOpacity(sueño)
        centro_x = VENTANA_ANCHO / 2
        for i, (dx, dy) in enumerate([(27, 16), (34, 9)]):
            alfa = int(255 * (0.35 + 0.45 * (0.5 + 0.5 * math.sin(self.tiempo * 2 + i))))
            pintor.setPen(con_transparencia(COLOR_Z, alfa))
            pintor.setFont(self.fuente_z[i])
            pintor.drawText(QPointF(centro_x + dx, dy + 4), "z")
        pintor.setOpacity(1)

    # ======================================================
    #  7.7 La barra de botones
    # ======================================================
    def pintar_barra(self, pintor, opacidad):
        # Fondo de la barra: una cápsula un poco más clara
        fondo = rect_en_pantalla(BARRA_FONDO[0], BARRA_Y - 17, BARRA_FONDO[1], BARRA_Y + 17)
        pintor.setPen(QPen(COLOR_BARRA_BORDE, 1))
        pintor.setBrush(COLOR_BARRA_FONDO)
        pintor.drawRoundedRect(fondo, 17, 17)
        pintor.setPen(QPen(COLOR_LINEA, 1))
        pintor.drawLine(punto_en_pantalla(BARRA_SEPARADOR_X, BARRA_Y - 9), punto_en_pantalla(BARRA_SEPARADOR_X, BARRA_Y + 9))

        for zona, icono, x, _ in BARRA:
            self.pintar_boton_barra(pintor, zona, icono, x, opacidad)
        # El nombre del botón aparece arriba al pasar el mouse (solo si no tapa el contenido)
        if self.pantalla not in ("inicio", "aviso"):
            return
        for zona, _, x, nombre in BARRA:
            brillo = self.brillo.get(zona, 0.0)
            if brillo > 0.05 and self.zona_bajo_mouse == zona:
                self.pintar_etiqueta(pintor, nombre, punto_en_pantalla(x, BARRA_Y - 28), opacidad * brillo)

    def herramienta(self, zona):
        return next((h for h in INVENTARIO if h["id"] == zona), None)

    def boton_activo(self, zona):
        """¿Este botón corresponde a lo que se ve ahora en la pantalla?"""
        return ((zona == "pdf" and self.pantalla == "pdf")
                or (zona == "opciones" and self.pantalla == "opciones")
                or (self.pantalla == "pronto" and self.herramienta_pronto is not None
                    and self.herramienta_pronto["id"] == zona))

    def pintar_boton_barra(self, pintor, zona, icono, x, opacidad):
        brillo = self.brillo.get(zona, 0.0)
        sacude = math.sin(self.sacudida.get(zona, 0.0) * 45) * 4 * self.sacudida.get(zona, 0.0)
        centro = punto_en_pantalla(x + sacude, BARRA_Y)
        radio = RADIO_BOTON * (1 + 0.07 * brillo)          # crece un poquito con el mouse encima
        activo = self.boton_activo(zona)
        herramienta = self.herramienta(zona)
        disponible = herramienta is None or herramienta.get("listo", False)

        pintor.setOpacity(opacidad)
        pintor.setPen(Qt.NoPen)
        if activo:                                           # presionado: aro de luz azul
            luz = QRadialGradient(centro, radio * 1.7)
            luz.setColorAt(0.5, con_transparencia(COLOR_LUZ, 90))
            luz.setColorAt(1.0, con_transparencia(COLOR_LUZ, 0))
            pintor.setBrush(luz)
            pintor.drawEllipse(centro, radio * 1.7, radio * 1.7)
            pintor.setBrush(COLOR_ACTIVO_FONDO)
            pintor.setPen(QPen(COLOR_LUZ, 1.3))
        else:
            pintor.setBrush(self.mezclar_color(COLOR_BOTON, COLOR_BOTON_ENCIMA, brillo))
        pintor.drawEllipse(centro, radio, radio)

        if activo:
            color = COLOR_LUZ
        elif zona == "salir":
            color = COLOR_ROJO
        else:
            color = self.mezclar_color(COLOR_TEXTO_SUAVE, COLOR_TEXTO, brillo)
        pintor.setOpacity(opacidad * (1.0 if disponible else 0.4))
        self.dibujar_icono(pintor, icono, centro, 0.9, color)
        pintor.setOpacity(opacidad)

    def pintar_etiqueta(self, pintor, texto, centro, opacidad):
        """Cápsula con texto (el nombre que aparece al pasar el mouse)."""
        pintor.setOpacity(opacidad)
        pintor.setFont(self.fuente_negrita)
        ancho = pintor.fontMetrics().horizontalAdvance(texto) + 16
        caja = QRectF(centro.x() - ancho / 2, centro.y() - 8, ancho, 16)
        pintor.setPen(QPen(COLOR_ETIQUETA_BORDE, 1))
        pintor.setBrush(COLOR_ETIQUETA_FONDO)
        pintor.drawRoundedRect(caja, 8, 8)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(caja, Qt.AlignCenter, texto)

    @staticmethod
    def mezclar_color(desde, hasta, cuanto):
        return QColor(int(mezclar(desde.red(), hasta.red(), cuanto)),
                      int(mezclar(desde.green(), hasta.green(), cuanto)),
                      int(mezclar(desde.blue(), hasta.blue(), cuanto)))

    def dibujar_icono(self, pintor, tipo, centro, tamano, color):
        pintar_icono(pintor, tipo, centro, tamano, color)     # (está en la sección 6b, la usan Brooh y la ventanilla)

    def dibujar_ojos(self, pintor, centro, ancho, alto, apertura=1.0, mirar=(0.0, 0.0)):
        expresion = "curioso" if self.arrastrando_archivos else ("sorprendido" if self.pantalla == "aviso" else "normal")
        pintar_ojos(pintor, centro, ancho, alto, apertura, mirar, expresion=expresion)

    def apertura_ojos(self):
        """1 = abiertos; cuando parpadea usa APERTURA_OJOS_AL_PARPADEAR."""
        if self.cuadro_parpadeo is None:
            return 1.0
        return APERTURA_OJOS_AL_PARPADEAR[min(self.cuadro_parpadeo, len(APERTURA_OJOS_AL_PARPADEAR) - 1)]

    def mirada(self, centro, fuerza):
        """Hacia dónde miran los ojos: hacia el mouse, un poquito."""
        mouse = self.mapFromGlobal(QCursor.pos())
        dx = limitar((mouse.x() - centro.x()) / 180, -1.0, 1.0)
        dy = limitar((mouse.y() - centro.y()) / 140, -1.0, 1.0)
        return dx * 3 * fuerza, dy * 2 * fuerza

    # ======================================================
    #  7.8 Lo que se ve dentro de la pantalla
    # ======================================================
    def pintar_pantalla(self, pintor):
        opacidad = pintor.opacity()
        ojos_abiertos = self.apertura_ojos()

        if self.pantalla == "inicio":
            centro = punto_en_pantalla(PANTALLA_ANCHO / 2, (CONTENIDO_Y + BARRA_Y - 18) / 2 + 2)
            self.dibujar_ojos(pintor, centro, 26, 34, ojos_abiertos, self.mirada(centro, 1.0))
            return

        # Encabezado: ojitos chiquitos + título + botón ✕ para regresar
        centro_ojos = punto_en_pantalla(MARGEN + 12, CONTENIDO_Y + 9)
        self.dibujar_ojos(pintor, centro_ojos, 7, 9, ojos_abiertos, self.mirada(centro_ojos, 0.3))
        titulos = {"pdf": "Herramientas PDF", "opciones": "Opciones",
                   "pronto": (self.herramienta_pronto or {}).get("nombre", ""), "aviso": ""}
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(rect_en_pantalla(MARGEN + 30, CONTENIDO_Y, PANTALLA_ANCHO - 40, CONTENIDO_Y + 18),
                        Qt.AlignVCenter | Qt.AlignLeft, titulos.get(self.pantalla, ""))
        cerrar = self.zonas()["volver"]
        if self.zona_bajo_mouse == "volver":
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_BOTON_ENCIMA)
            pintor.drawEllipse(cerrar.center(), 9, 9)
        self.dibujar_icono(pintor, "close", cerrar.center(), 1.0,
                           COLOR_TEXTO if self.zona_bajo_mouse == "volver" else COLOR_TEXTO_GRIS)

        if self.pantalla == "pdf":
            self.pintar_pantalla_pdf(pintor)
        elif self.pantalla == "opciones":
            self.pintar_pantalla_opciones(pintor)
        elif self.pantalla == "pronto":
            self.pintar_pantalla_pronto(pintor)
        elif self.pantalla == "aviso":
            pintor.setFont(self.fuente_titulo)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(rect_en_pantalla(0, 44, PANTALLA_ANCHO, 62), Qt.AlignCenter, self.aviso[0])
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(rect_en_pantalla(0, 62, PANTALLA_ANCHO, 78), Qt.AlignCenter, self.aviso[1])
        pintor.setOpacity(opacidad)

    # ---------- Pantalla: Convertir a PDF ----------
    def rect_soltar(self):
        return rect_en_pantalla(MARGEN, 36, PANTALLA_ANCHO - MARGEN, BARRA_Y - 24)

    def pintar_pantalla_pdf(self, pintor):
        """La pantalla chica de PDF solo recibe archivos: el trabajo se hace en la ventanilla."""
        zona = self.rect_soltar()
        encima = self.zona_bajo_mouse == "soltar"
        lapiz = QPen(COLOR_LUZ if (self.arrastrando_archivos or encima) else COLOR_LINEA, 1.3)
        lapiz.setStyle(Qt.DashLine)
        pintor.setPen(lapiz)
        pintor.setBrush(con_transparencia(COLOR_LUZ, 25) if self.arrastrando_archivos else COLOR_SOLTAR_FONDO)
        pintor.drawRoundedRect(zona, 12, 12)
        if self.arrastrando_archivos:
            primera, segunda = "Suéltalos aquí ✦", "y te muestro qué puedo hacer"
        elif self.ventanilla is not None:
            primera, segunda = "Tu ventanilla sigue abierta", "Haz clic para volver a ella"
        else:
            primera, segunda = "Arrastra tus archivos aquí", "o haz clic para elegirlos · Word, Excel, fotos o PDF"
        self.dibujar_icono(pintor, "doc", QPointF(zona.center().x(), zona.top() + 18), 1.1,
                           COLOR_LUZ if (self.arrastrando_archivos or encima) else COLOR_TEXTO_GRIS)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(zona.left(), zona.top() + 30, zona.width(), 16), Qt.AlignCenter, primera)
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(zona.left(), zona.top() + 46, zona.width(), 14), Qt.AlignCenter, segunda)

    def filas_opciones(self):
        return [("t_abrir_al_pasar", "Abrir al pasar el mouse", self.config["abrir_al_pasar"]),
                ("t_iniciar_windows", "Iniciar con Windows", self.inicio_con_windows),
                ("t_mover_libre", "Moverlo libremente", self.config["mover_libre"])]

    def rect_fila(self, i):
        return rect_en_pantalla(MARGEN - 4, 46 + i * 20, 206, 64 + i * 20)

    def rect_vista(self, i):
        return rect_en_pantalla(230, 46 + i * 20, PANTALLA_ANCHO - MARGEN, 63 + i * 20)

    def pintar_pantalla_opciones(self, pintor):
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(rect_en_pantalla(MARGEN + 2, 32, 200, 44), Qt.AlignVCenter | Qt.AlignLeft, "GENERAL")
        pintor.drawText(rect_en_pantalla(232, 32, PANTALLA_ANCHO, 44), Qt.AlignVCenter | Qt.AlignLeft, "VISTA")
        pintor.setPen(QPen(COLOR_LINEA, 1))
        pintor.drawLine(punto_en_pantalla(218, 36), punto_en_pantalla(218, 104))

        for i, (zona, texto, activo) in enumerate(self.filas_opciones()):
            fila = self.rect_fila(i)
            if self.zona_bajo_mouse == zona:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_RESALTE)
                pintor.drawRoundedRect(fila, 7, 7)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(fila.adjusted(6, 0, -34, 0), Qt.AlignVCenter | Qt.AlignLeft, texto)
            pista = QRectF(fila.right() - 30, fila.center().y() - 6.5, 24, 13)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_LUZ if activo else COLOR_INTERRUPTOR_APAGADO)
            pintor.drawRoundedRect(pista, 6.5, 6.5)
            pintor.setBrush(COLOR_PERILLA)
            perilla_x = pista.right() - 6.5 if activo else pista.left() + 6.5
            pintor.drawEllipse(QPointF(perilla_x, pista.center().y()), 5, 5)

        for i, (zona, simbolo, texto) in enumerate(OPCIONES_VISTA):
            caja = self.rect_vista(i)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_BOTON_ENCIMA if self.zona_bajo_mouse == zona else COLOR_BOTON)
            pintor.drawRoundedRect(caja, caja.height() / 2, caja.height() / 2)
            pintor.setFont(self.fuente_simbolo)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(caja.x() + 5, caja.y(), 14, caja.height()), Qt.AlignCenter, simbolo)
            if zona == "tema":
                texto = "Tema: " + ("Oscuro" if self.config["tema"] == "oscuro" else "Claro")
            pintor.setFont(self.fuente_texto)
            pintor.drawText(caja.adjusted(24, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, texto)

    # ---------- Pantalla: Próximamente ----------
    def pintar_pantalla_pronto(self, pintor):
        herramienta = self.herramienta_pronto or {}
        centro = punto_en_pantalla(PANTALLA_ANCHO / 2, 52)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_BOTON)
        pintor.drawEllipse(centro, 15, 15)
        self.dibujar_icono(pintor, herramienta.get("icono", "doc"), centro, 1.1, COLOR_TEXTO_SUAVE)
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(rect_en_pantalla(0, 69, PANTALLA_ANCHO, 82), Qt.AlignCenter, herramienta.get("descripcion", ""))
        etiqueta = rect_en_pantalla(PANTALLA_ANCHO / 2 - 40, 86, PANTALLA_ANCHO / 2 + 40, 100)
        pintor.setBrush(con_transparencia(COLOR_LUZ, 34))
        pintor.drawRoundedRect(etiqueta, 7, 7)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_LUZ)
        pintor.drawText(etiqueta, Qt.AlignCenter, "Próximamente")

    # ======================================================
    #  7.9 Ver zonas (BROOH_ZONAS=1): dibuja las zonas clicables y el estado
    # ======================================================
    def pintar_depuracion(self, pintor):
        pintor.setOpacity(1)
        pintor.setFont(QFont("Consolas", 7))
        if self.apertura > 0.9:
            for zona, caja in self.zonas().items():
                pintor.setPen(QPen(QColor(255, 80, 80, 170), 1, Qt.DotLine))
                pintor.setBrush(Qt.NoBrush)
                pintor.drawRect(caja)
                pintor.setPen(QColor(255, 120, 120))
                pintor.drawText(caja.topLeft() + QPointF(1, 8), zona)
            estado = (f"apertura={self.apertura:.2f}  pantalla={self.pantalla}  "
                      f"mouse={self.zona_bajo_mouse}  ventanilla={'sí' if self.ventanilla else 'no'}")
            pintor.setPen(QColor(255, 220, 90))
            pintor.drawText(punto_en_pantalla(MARGEN, PANTALLA_ALTO - 4), estado)
        else:
            centro_x = VENTANA_ANCHO / 2
            pintor.setPen(QPen(QColor(255, 80, 80, 200), 1, Qt.DotLine))
            pintor.setBrush(Qt.NoBrush)
            pintor.drawPolygon(QPolygonF([
                QPointF(centro_x - TRAPECIO_ARRIBA / 2, 0), QPointF(centro_x + TRAPECIO_ARRIBA / 2, 0),
                QPointF(centro_x + TRAPECIO_ABAJO / 2, TRAPECIO_ALTO), QPointF(centro_x - TRAPECIO_ABAJO / 2, TRAPECIO_ALTO)]))

    # ======================================================
    #  7.10 Zonas donde se puede hacer clic
    # ======================================================
    def zonas(self):
        """Todas las zonas clicables que se ven ahora: {nombre: rectángulo en la ventana}."""
        resultado = {}
        for zona, _, x, _ in BARRA:
            r = RADIO_BOTON + 3
            resultado[zona] = rect_en_pantalla(x - r, BARRA_Y - r, x + r, BARRA_Y + r)
        if self.pantalla != "inicio":
            resultado["volver"] = rect_en_pantalla(PANTALLA_ANCHO - MARGEN - 18, CONTENIDO_Y, PANTALLA_ANCHO - MARGEN, CONTENIDO_Y + 18)
        if self.pantalla == "pdf":
            resultado["soltar"] = self.rect_soltar()
        elif self.pantalla == "opciones":
            for i, (zona, _, _) in enumerate(self.filas_opciones()):
                resultado[zona] = self.rect_fila(i)
            for i, (zona, _, _) in enumerate(OPCIONES_VISTA):
                resultado[zona] = self.rect_vista(i)
        return resultado

    def zona_en(self, punto):
        """¿Qué zona hay en este punto de la ventana? None si ninguna."""
        if self.apertura < 0.9:
            return None
        for zona, caja in self.zonas().items():
            if caja.contains(QPointF(punto)):
                return zona
        return None

    # ======================================================
    #  7.11 Qué hace cada botón
    # ======================================================
    def avisar(self, titulo, detalle, ms=MS_AVISO):
        """Muestra un mensaje corto en la pantalla y luego regresa a los ojos."""
        self.aviso = (titulo, detalle)
        self.pantalla = "aviso"
        self.ms_aviso = ms
        self.ms_mantener_abierto = max(self.ms_mantener_abierto, ms)

    def accion(self, zona):
        registro.debug("Clic en: %s", zona)
        herramienta = self.herramienta(zona)
        if herramienta is not None:
            if herramienta["id"] == "pdf" and self.ventanilla is not None:
                self.ventanilla.mostrar()               # ya hay una ventanilla: volver a ella
            elif herramienta["id"] == "pomodoro":
                self.abrir_isla()
            elif herramienta.get("listo"):
                self.pantalla = "inicio" if self.pantalla == herramienta["id"] else herramienta["id"]
            else:                                   # bloqueada: se sacude y la pantalla dice "Próximamente"
                self.sacudida[zona] = 1.0
                self.herramienta_pronto = herramienta
                self.pantalla = "pronto"
        elif zona == "opciones":
            self.pantalla = "inicio" if self.pantalla == "opciones" else "opciones"
        elif zona == "volver":
            self.pantalla = "inicio"
        elif zona == "salir":
            registro.info("Salir")
            QApplication.quit()

        # --- Herramientas PDF: recibir archivos (o volver a la ventanilla) ---
        elif zona == "soltar":
            if self.ventanilla is not None:
                self.ventanilla.mostrar()
            else:
                QTimer.singleShot(0, self.elegir_archivos)

        # --- Opciones ---
        elif zona == "t_abrir_al_pasar":
            self.config["abrir_al_pasar"] = not self.config["abrir_al_pasar"]
            guardar_config(self.config)
        elif zona == "t_mover_libre":
            self.config["mover_libre"] = not self.config["mover_libre"]
            guardar_config(self.config)
            self.aplicar_posicion()
        elif zona == "t_iniciar_windows":
            if poner_inicio_automatico(not self.inicio_con_windows):
                self.inicio_con_windows = not self.inicio_con_windows
        elif zona == "tema":
            self.alternar_tema()
        elif zona == "centrar":
            self.centrar()
            self.avisar("Centrado", "Regresé a mi lugar")
        elif zona == "ocultar":
            self.ocultar_en_bandeja()

    # ======================================================
    #  7.12 Mouse
    # ======================================================
    def mousePressEvent(self, evento):
        if evento.button() != Qt.LeftButton:
            return
        self.mouse_presionado = True
        self.moviendo_ventana = False
        self.punto_presionado = evento.globalPosition().toPoint()
        self.posicion_al_presionar = self.pos()
        self.zona_presionada = self.zona_en(evento.position())

    def mouseMoveEvent(self, evento):
        if self.mouse_presionado and (evento.buttons() & Qt.LeftButton):
            distancia = evento.globalPosition().toPoint() - self.punto_presionado
            if (not self.moviendo_ventana and self.config["mover_libre"] and self.zona_presionada is None
                    and distancia.manhattanLength() > 5):
                self.moviendo_ventana = True
                self.setCursor(Qt.ClosedHandCursor)
            if self.moviendo_ventana:
                self.mover_dentro_de_pantalla(self.posicion_al_presionar.x() + distancia.x(),
                                              self.posicion_al_presionar.y() + distancia.y())
            return
        zona = self.zona_en(evento.position())
        self.zona_bajo_mouse = zona
        if zona:
            self.setCursor(Qt.PointingHandCursor)
        elif self.config["mover_libre"]:
            self.setCursor(Qt.OpenHandCursor)    # la manito de "agárrame"
        else:
            self.setCursor(Qt.ArrowCursor)

    def mouseReleaseEvent(self, evento):
        if evento.button() != Qt.LeftButton or not self.mouse_presionado:
            return
        self.mouse_presionado = False
        if self.moviendo_ventana:
            self.moviendo_ventana = False
            self.config["posicion"] = [self.x() + VENTANA_ANCHO // 2, self.y()]
            guardar_config(self.config)
            self.setCursor(Qt.OpenHandCursor)
            return
        zona = self.zona_en(evento.position())
        if self.zona_presionada and zona == self.zona_presionada:
            self.accion(self.zona_presionada)
        elif self.zona_presionada is None and self.apertura < 0.5:
            self.abierto_por_clic = True      # modo "despertar con clic"

    def leaveEvent(self, evento):
        self.zona_bajo_mouse = None

    # ======================================================
    #  7.13 Arrastrar y soltar archivos encima de Brooh
    # ======================================================
    def archivos_validos(self, datos):
        rutas = []
        for url in datos.urls():
            ruta = Path(url.toLocalFile())
            if tipo_de_archivo(ruta) and not ruta.name.startswith("~$"):   # ~$ = archivos temporales de Office
                rutas.append(ruta)
        return rutas

    def dragEnterEvent(self, evento):
        if evento.mimeData().hasUrls():
            evento.acceptProposedAction()
            self.arrastrando_archivos = True
            self.pantalla = "pdf"

    def dragMoveEvent(self, evento):
        evento.acceptProposedAction()

    def dragLeaveEvent(self, evento):
        self.arrastrando_archivos = False

    def dropEvent(self, evento):
        self.arrastrando_archivos = False
        evento.acceptProposedAction()
        archivos = self.archivos_validos(evento.mimeData())
        if archivos:
            self.agregar_archivos(archivos)
        else:
            self.avisar("No lo puedo usar", "Dame Word, PowerPoint, Excel, fotos o PDF")

    # ======================================================
    #  7.14 Convertir a PDF: elegir, convertir, terminar
    # ======================================================
    def elegir_archivos(self):
        self.dialogo_abierto = True
        filtro = "Documentos, imágenes y PDF (" + " ".join("*" + e for e in sorted(FORMATOS_ACEPTADOS)) + ")"
        rutas, _ = QFileDialog.getOpenFileNames(None, "Elige tus archivos", str(Path.home()), filtro)
        self.dialogo_abierto = False
        archivos = [Path(r) for r in rutas if not Path(r).name.startswith("~$")]
        if archivos:
            self.agregar_archivos(archivos)

    def elegir_carpeta(self):
        self.dialogo_abierto = True
        inicio = self.config["carpeta_pdf"] or str(Path.home())
        carpeta = QFileDialog.getExistingDirectory(None, "¿Dónde guardo los PDF?", inicio)
        self.dialogo_abierto = False
        if carpeta:
            self.config["carpeta_pdf"] = carpeta
            guardar_config(self.config)
            registro.info("Carpeta para los PDF: %s", carpeta)

    def agregar_archivos(self, archivos):
        """Con archivos, Brooh se transforma en ventanilla (o se los pasa a la que ya está abierta)."""
        registro.info("Archivos: %s", [a.name for a in archivos])
        if self.ventanilla is not None:
            self.ventanilla.agregar(archivos)
            self.ventanilla.mostrar()
            return
        self.ventanilla = Ventanilla(self, archivos, self.rect_visible())
        self.ventanilla.show()
        self.ventanilla.activateWindow()
        self.esconderse()                      # la pantallita se va: ahora Brooh es la ventanilla

    def esconderse(self):
        self.pantalla = "inicio"
        self.hide()
        self.reloj.stop()

    def reaparecer(self):
        """Vuelve arriba (al cerrar o minimizar la ventanilla)."""
        if self.isla is not None:              # arriba está la isla de estudio: Brooh sigue escondido
            return
        self.pantalla = "inicio"
        self.aplicar_posicion()
        self.show()
        self.reloj.start(MS_POR_PASO)

    def al_cerrar_ventanilla(self):
        """La ventanilla se encogió de regreso: Brooh vuelve a su lugar."""
        self.ventanilla = None
        self.reaparecer()

    def abrir_isla(self):
        """Brooh se estira a los lados y se vuelve la isla de estudio (Pomodoro + música)."""
        if self.isla is not None:
            self.isla.mostrar()
            return
        self.isla = IslaPomodoro(self, self.rect_visible())
        self.isla.show()
        self.esconderse()

    def al_cerrar_isla(self):
        self.isla = None
        if self.ventanilla is None:
            self.reaparecer()

    def carpeta_de_salida(self, archivo):
        """La carpeta elegida por el usuario, o la del archivo original."""
        carpeta = Path(self.config["carpeta_pdf"]) if self.config["carpeta_pdf"] else None
        if carpeta is not None and not carpeta.exists():
            registro.warning("La carpeta %s ya no existe; guardo junto al original", carpeta)
            carpeta = None
        return carpeta or archivo.parent


# ------------------------------------------------------------------
#  8. LA VENTANILLA (el 3er modo de Brooh: dormido -> despierto -> ventanilla)
# ------------------------------------------------------------------
VENTANILLA_TAMANO = (980, 700)                  # tamaño al abrirse (sin la sombra)
VENTANILLA_MINIMO = (800, 660)                  # lo más chiquita que se puede hacer
VENTANILLA_SOMBRA = 18                          # margen transparente alrededor para la sombra
VENTANILLA_RADIO = 22
IZQUIERDA_ANCHO = 270                           # columna de opciones
ENCABEZADO_ALTO = 66
BORDE_PARA_ESTIRAR = 7                          # px del borde donde el mouse estira la ventanilla
SEGUNDOS_POR_PAGINA = 0.2                       # al trabajar, la vista marca las páginas una por una
SEGUNDOS_MAXIMOS_VISTA = 2.4                    # ...pero sin tardar más que esto en total
MS_PARA_NOMBRE = 450                            # cuánto esperar con el mouse encima para mostrar el nombre
ZOOM_PASOS = (0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0)   # pasos claros (Ctrl + rueda, - / + y el menú)
ZOOM_TODA = 0                                   # "Hoja completa" (modo lectura): cada hoja cabe entera en la vista
ANCHO_HOJA_100 = 190                            # modo hojas: a 100% cada hoja mide esto de ancho
HUECO_HOJAS, HUECO_LECTURA = 16, 18             # espacio entre hojas
PAGINAS_PARA_LECTURA = 6                        # con más páginas se abre en modo lectura: una hoja a la vez
COLORES_FIRMA = {"negro": (20, 22, 30), "azul": (25, 60, 165)}
MODOS_FIRMA = [("dibujar", "Dibujar"), ("escribir", "Escribir"), ("imagen", "Pegar")]
MS_DIBUJO_POR_PASO = 12                         # tiempo máximo dibujando páginas nuevas en cada cuadro
OPCIONES_ZOOM = [("toda", "Hoja completa"), ("ancho", "Ajustar al ancho")] + [(str(p), f"{round(p * 100)}%") for p in ZOOM_PASOS]
CALIDAD_MAXIMA = 2400                           # px del lado más largo de una página dibujada con mucho zoom
MAXIMO_MINIATURAS_GRANDES = 16                  # páginas en alta calidad guardadas en memoria (las viejas se olvidan)
SEGUNDOS_PARA_SUENO = 25                        # sin mover el mouse, a Brooh le da sueño
ACCIONES_VENTANILLA = [                         # (zona, ícono, nombre, qué hace) - nombres que todos entiendan
    ("firma", "firma", "Firmar", "Dibuja, escribe o pega tu firma"),
    ("dividir", "dividir", "Separar páginas", "Saca las que quieras a otro PDF"),
    ("quitar", "basura", "Quitar páginas", "Deja fuera las que no necesitas"),
    ("ordenar", "ordenar", "Ordenar páginas", "Arrástralas para cambiar el orden"),
    ("rotar", "reset", "Girar páginas", "Endereza las que están de lado"),
    ("ligero", "ligero", "Hacer más ligero", "Para mandarlo por correo o WhatsApp"),
    ("imagenes", "imagen", "Convertir en imágenes", "Cada página como foto (PNG)"),
    ("contrasena", "candado", "Contraseña", "Para que nadie más lo abra"),
]
SE_ELIGEN_PAGINAS = ("dividir", "quitar", "rotar")       # en estas acciones se tocan páginas para elegirlas
NIVELES_TEXTO = {
    "poco": ("Un poco", "Se ve igual · reduce un poco"),
    "equilibrado": ("Equilibrado", "Fotos más ligeras · se ve bien"),
    "maximo": ("Al máximo", "Lo más ligero · fotos con menos detalle"),
}
INSIGNIAS = {                                   # etiqueta de color para cada tipo de archivo
    "word": ("W", (60, 120, 220)),
    "powerpoint": ("P", (210, 90, 50)),
    "excel": ("X", (40, 150, 80)),
    "imagen": ("IMG", (220, 140, 50)),
    "pdf": ("PDF", (215, 65, 65)),
}


def modo_de_archivos(archivos):
    """Brooh adivina qué quieres hacer: 'vacio', 'un_pdf', 'unir_pdfs' o 'convertir'."""
    if not archivos:
        return "vacio"
    tipos = {tipo_de_archivo(a) for a in archivos}
    if tipos == {"pdf"}:
        return "un_pdf" if len(archivos) == 1 else "unir_pdfs"
    return "convertir"


class Ventanilla(QWidget):
    """
    Brooh convertido en ventanilla para trabajar con archivos.
    Izquierda: las opciones (se despliegan al elegirlas). Derecha: cómo va quedando el resultado.
    Es una ventana de verdad: se minimiza, maximiza, mueve y estira, y aparece en la barra de tareas.
    Pasos (self.paso): 'editar' -> 'trabajando' -> 'listo' o 'error'.
    """

    def __init__(self, brooh, archivos, desde):
        super().__init__()
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint | Qt.WindowMinMaxButtonsHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.setWindowTitle("Brooh")
        self.setWindowIcon(QIcon(str(CARPETA / "frames" / "icono.png")))
        self.setMinimumSize(VENTANILLA_MINIMO[0] + 2 * VENTANILLA_SOMBRA, VENTANILLA_MINIMO[1] + 2 * VENTANILLA_SOMBRA)

        self.brooh = brooh
        self.desde = QRectF(desde)            # de dónde sale (la pantalla de Brooh, en el monitor)
        monitor = QGuiApplication.primaryScreen().availableGeometry()
        ancho = min(VENTANILLA_TAMANO[0], monitor.width() - 40) + 2 * VENTANILLA_SOMBRA
        alto = min(VENTANILLA_TAMANO[1], monitor.height() - 40) + 2 * VENTANILLA_SOMBRA
        self.setGeometry(monitor.center().x() - ancho // 2, monitor.top() + max(0, (monitor.height() - alto) // 4),ancho, alto)
        self.maximizada = False
        self.geometria_normal = self.geometry()

        # Archivos y lo que se quiere hacer
        self.archivos = []
        self.modo = "vacio"
        self.paginas, self.protegido, self.peso = 0, False, 0
        self.accion = None
        self.marcadas = {accion: set() for accion in SE_ELIGEN_PAGINAS}   # páginas tocadas en cada acción
        self.ultima_tocada = None             # para Shift+clic (elegir varias seguidas)
        self.con_shift = False
        self.cada_una = False                 # separar: cada página en su propio PDF
        self.angulos = {}                     # girar: {página: grados elegidos}
        self.angulos_mostrados, self.velocidades = {}, {}
        self.orden = []                       # ordenar: el nuevo orden de las páginas
        self.arrastre = None                  # ordenar: la página que vas arrastrando
        self.posiciones = {}                  # ordenar: dónde se ve cada página (se mueven suave)
        self.nivel = "equilibrado"            # más ligero: poco, equilibrado o maximo
        self.firma_modo = "dibujar"           # firmar: dibujar, escribir o imagen (pegada / elegida)
        self.firma_trazos = []                # dibujar: listas de puntos (de 0 a 1 dentro del cuadro)
        self.firma_pegada = None              # imagen: la firma pegada o elegida (ya sin fondo blanco)
        self.firma_color = "azul"
        self.firma_lugar = None               # (página, QRectF de 0 a 1 dentro de la página)
        self.firma_arrastre = None            # moviendo o estirando la firma sobre la página
        self.dibujando = False
        self.ultimo_clic = QPointF()
        self.cache_firma = (None, None)
        self.campo_firma = QLineEdit(self)    # escribir: tu nombre (se ve con letra de firma)
        self.campo_firma.setPlaceholderText("Escribe tu nombre")
        self.campo_firma.textChanged.connect(self.update)
        self.campo_firma.hide()
        self.rueda_paginas = 0                # modo lectura: la rueda pasa de hoja en hoja
        self.ver_clave = False

        # Trabajo
        self.paso = "editar"
        self.hilo = None
        self.texto_trabajo, self.progreso, self.nombre_actual = "", (0, 1), ""
        self.creados, self.mensaje = [], ""
        self.hilo_vista = None                # convierte en secreto para la vista previa de Word, Excel...
        self.vista_pendiente = False          # llegaron más archivos mientras preparaba: preparar otra vez
        self.empezar_al_terminar_vista = False   # le diste Convertir antes de que terminara la vista previa
        self.documentos_vista = {}            # ruta -> QPdfDocument de su vista previa
        self.en_trabajo = []                  # qué páginas (o archivos) se están trabajando, en orden
        self.avance_visual = 0.0              # cuántas ya se marcaron como listas en la vista
        self.resultado_pendiente = None       # el hilo ya terminó; esperamos a que la vista llegue al final

        # Animación y mouse
        self.tiempo = 0.0
        self.crece = 0.0                      # 0 = todavía es la pantallita de Brooh, 1 = ventanilla completa
        self.cerrando = False
        self.cerrada = False
        self.ms_vista = 0                     # cuánto lleva la vista actual (para que las páginas aparezcan)
        self.ms_listo = 0
        self.ms_curioso = 1200                # al llegar archivos, Brooh pone cara de curioso
        self.ms_quieto = 0                    # sin mover el mouse (para el sueño)
        self.desplazamiento, self.desplazamiento_mostrado = 0.0, 0.0
        self.alto_contenido = 0.0
        # Vista: "hojas" (cuadrícula) o "lectura" (una debajo de otra), cada una con su zoom (se recuerdan)
        self.ajustes = QSettings("Brooh", "Ventanilla")
        self.vista = self.ajustes.value("vista", "hojas")
        if self.vista not in ("hojas", "lectura"):
            self.vista = "hojas"
        self.zooms = {}
        for modo in ("hojas", "lectura"):
            try:
                valor = float(self.ajustes.value(f"zoom_{modo}", 1.0))
            except (TypeError, ValueError):
                valor = 1.0
            self.zooms[modo] = valor if valor == ZOOM_TODA or ZOOM_PASOS[0] <= valor <= ZOOM_PASOS[-1] else 1.0
        self.zoom_visto = self.zooms[self.vista] or 1.0   # el que se ve: se acerca suave al elegido
        self.ancla_zoom = None                    # al hacer zoom, lo que está bajo el mouse se queda quieto
        self.menu_zoom = False                    # el menú del % abierto
        self.desplazamiento_x, self.desplazamiento_x_mostrado = 0.0, 0.0
        self.ancho_contenido = 0.0
        self.rueda_acumulada = 0                  # trackpads mandan pasitos chicos: se juntan hasta 1 paso
        self.proporciones = {}                    # alto / ancho de cada hoja (se pregunta una sola vez)
        self.inicio_dibujo = 0.0                  # para no pasar MS_DIBUJO_POR_PASO dibujando páginas
        self.zona_bajo_mouse, self.zona_presionada = None, None
        self.ms_encima = 0                    # cuánto lleva el mouse sobre la misma zona (para mostrar su nombre)
        self.arrastrando_archivos = False
        self.aviso, self.ms_aviso = "", 0
        
        # zoom para las paginas
        self.config = QSettings("Brooh", "Ventanilla")
        self.zoom = float(self.config.value("zoom", 1.2)) # que sea el 1.2 el predeterminado 
        self.zoom = max(0.6, min(2.5, self.zoom))
        self.zoom_mostrado = self.zoom

        # Miniaturas (se dibujan solo cuando se ven, y se guardan)
        self.documento = None                 # el PDF que se está viendo
        self.documento_resultado = None       # el PDF que salió (para verlo al terminar)
        self.miniaturas = {}
        self.dibujadas_en_este_paso = 0

        self.campos = []
        for _ in range(2):
            campo = QLineEdit(self)
            campo.setEchoMode(QLineEdit.Password)
            campo.textChanged.connect(self.update)
            campo.returnPressed.connect(lambda: self.accion_zona("principal"))
            campo.hide()
            self.campos.append(campo)
        self.tema_de_campos = None

        self.fuente = QFont("Segoe UI", 9)
        self.fuente_chica = QFont("Segoe UI", 8)
        self.fuente_negrita = QFont("Segoe UI", 9, QFont.DemiBold)
        self.fuente_etiqueta = QFont("Segoe UI", 7, QFont.Bold)
        self.fuente_titulo = QFont("Segoe UI", 12, QFont.Bold)
        self.fuente_grande = QFont("Segoe UI", 11)

        self.agregar(archivos)
        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self.paso_de_animacion)
        self.reloj.start(MS_POR_PASO)
        registro.info("Ventanilla abierta (%s)", self.modo)
        


    # ==================================================
    #  8.1 Archivos
    # ==================================================
    def agregar(self, nuevos):
        if self.trabajando():
            return
        if self.paso in ("listo", "error"):          # empezar de nuevo con los archivos nuevos
            self.archivos = []
            self.paso = "editar"
        for archivo in nuevos:
            if archivo not in self.archivos:
                self.archivos.append(archivo)
        self.ms_curioso = 1200
        self.al_cambiar_archivos()

    def al_cambiar_archivos(self):
        self.modo = modo_de_archivos(self.archivos)
        self.accion = None
        self.limpiar_cambios()
        self.desplazamiento = 0
        self.documento = None
        self.miniaturas = {}
        self.ms_vista = 0
        if self.modo == "un_pdf":
            self.paginas, self.protegido = info_pdf(self.archivos[0])
            self.peso = self.archivos[0].stat().st_size
            if self.protegido:
                self.accion = "contrasena"            # con contraseña solo se puede quitársela
            else:
                self.documento = self.abrir_pdf(self.archivos[0])
            self.orden = list(range(self.paginas))
        self.pedir_vistas_previas()
        self.elegir_vista_inicial()
        registro.info("Ventanilla: %s (%s)", [a.name for a in self.archivos], self.modo)

    def elegir_vista_inicial(self):
        """Muchas páginas: modo lectura con la hoja completa (una a la vez, bajando con la rueda).
        Pocas: modo hojas (se ven todas)."""
        que, fuente, cantidad = self.lo_que_se_ve()
        cantidad = cantidad if que == "paginas" else len(fuente)
        if cantidad > PAGINAS_PARA_LECTURA:
            self.vista, self.zooms["lectura"] = "lectura", ZOOM_TODA
        elif self.accion != "firma":
            self.vista = "hojas"
        self.zoom_visto = self.zoom_real()
        self.desplazamiento = self.desplazamiento_mostrado = 0.0
        self.desplazamiento_x = self.desplazamiento_x_mostrado = 0.0

    def limpiar_cambios(self):
        """Olvida lo que elegiste (páginas, giros, orden, contraseña). Se usa al cambiar de archivo o al terminar."""
        self.marcadas = {accion: set() for accion in SE_ELIGEN_PAGINAS}
        self.ultima_tocada = None
        self.cada_una = False
        self.angulos = {}
        self.orden = list(range(self.paginas))
        self.arrastre = None
        self.firma_lugar = None
        for campo in self.campos:
            campo.clear()

    def abrir_pdf(self, ruta):
        try:
            from PySide6.QtPdf import QPdfDocument
            documento = QPdfDocument(self)
            documento.load(str(ruta))
            return documento if documento.pageCount() > 0 else None
        except Exception:
            registro.exception("No pude abrir %s para verlo", ruta)
            return None

    def trabajando(self):
        return (self.hilo is not None and self.hilo.isRunning()) or self.empezar_al_terminar_vista

    # ---------- vista previa real de Word, Excel y PowerPoint ----------
    def pedir_vistas_previas(self):
        """Los documentos que todavía no tienen vista previa se convierten en segundo plano."""
        faltan = [a for a in self.archivos if tipo_de_archivo(a) in TIPOS_CON_VISTA and clave_vista(a) not in _VISTAS_PREVIAS]
        if not faltan:
            return
        if self.hilo_vista is not None and self.hilo_vista.isRunning():
            self.vista_pendiente = True                # al terminar el que va, se piden los que falten
            return
        hilo = HiloTrabajo(preparar_vistas, faltan, {a: clave_vista(a) for a in faltan})
        _HILOS_VIVOS.append(hilo)                      # vive aunque cierres la ventanilla (no truena)
        hilo.finished.connect(lambda: _HILOS_VIVOS.remove(hilo) if hilo in _HILOS_VIVOS else None)
        hilo.termino.connect(self.al_terminar_vistas)
        self.hilo_vista = hilo
        hilo.start()
        registro.info("Preparando vista previa de %s", [a.name for a in faltan])

    def al_terminar_vistas(self, creados, errores):
        self.miniaturas = {c: v for c, v in self.miniaturas.items() if v is not None}
        self.ms_vista = 0
        if self.vista_pendiente:
            self.vista_pendiente = False
            self.pedir_vistas_previas()
        elif self.modo == "convertir" and len(self.archivos) == 1 and self.paso == "editar":
            self.elegir_vista_inicial()                # ya se sabe cuántas páginas tiene el documento
        if self.empezar_al_terminar_vista:             # ya habías dado Convertir: ahora sí
            self.empezar_al_terminar_vista = False
            self.paso = "editar"
            self.empezar()

    def estado_vista(self, ruta):
        """'lista', 'preparando', 'sin' (no se pudo) o None (no le hace falta: imagen o PDF)."""
        if tipo_de_archivo(ruta) not in TIPOS_CON_VISTA:
            return None
        clave = clave_vista(ruta)
        if clave not in _VISTAS_PREVIAS:
            return "preparando"
        return "lista" if _VISTAS_PREVIAS[clave] else "sin"

    def documento_vista(self, ruta):
        """El PDF de la vista previa de un documento (o None si todavía no está)."""
        if self.estado_vista(ruta) != "lista":
            return None
        clave = str(ruta)
        if clave not in self.documentos_vista:
            self.documentos_vista[clave] = self.abrir_pdf(_VISTAS_PREVIAS[clave_vista(ruta)])
        return self.documentos_vista[clave]

    def ya_convertidos(self):
        return {a: _VISTAS_PREVIAS[clave_vista(a)] for a in self.archivos if self.estado_vista(a) == "lista"}

    def unir(self):
        if self.modo == "unir_pdfs":
            return True
        forzado = any(tipo_de_archivo(a) == "pdf" for a in self.archivos)
        return self.modo == "convertir" and len(self.archivos) >= 2 and (self.brooh.config["unir_pdf"] or forzado)

    def carpeta_destino(self):
        """La carpeta que elegiste, o None = la misma carpeta que el archivo."""
        carpeta = self.brooh.config["carpeta_pdf"]
        return Path(carpeta) if carpeta and Path(carpeta).exists() else None

    def nombre_carpeta(self):
        carpeta = self.carpeta_destino() or (self.archivos[0].parent if self.archivos else None)
        return (carpeta.name or str(carpeta)) if carpeta else ""

    def elegidas(self):
        """Las páginas tocadas en la acción actual."""
        return self.marcadas.get(self.accion, set())

    def paginas_giradas(self):
        return {i: a % 360 for i, a in self.angulos.items() if a % 360}

    def orden_cambio(self):
        return self.orden != list(range(self.paginas))
        
    def cambiar_zoom(self, delta):  # delta es cuánto sube o baja
            nuevo = round(max(0.6, min(2.5, self.zoom + delta)), 2)
            if nuevo != self.zoom:
                self.zoom = nuevo
                self.config.setValue("zoom", self.zoom)
                self.update()
        

    # ==================================================
    #  8.2 Miniaturas
    # ==================================================
    def puede_dibujar(self):
        """Dibujar páginas es lento: en cada cuadro dibujamos las que quepan en MS_DIBUJO_POR_PASO (mínimo 1)."""
        self.dibujadas_en_este_paso += 1
        return self.dibujadas_en_este_paso <= 1 or (time.perf_counter() - self.inicio_dibujo) * 1000 < MS_DIBUJO_POR_PASO

    def miniatura_pagina(self, documento, i, lado=0):
        """La página i dibujada con la nitidez que pide su tamaño en pantalla (también con mucho zoom)."""
        necesario = lado * 0.68 * self.devicePixelRatioF()
        calidad = 300
        while calidad < necesario and calidad < CALIDAD_MAXIMA:
            calidad = min(CALIDAD_MAXIMA, calidad * 2)
        clave = (id(documento), i, calidad)
        if clave in self.miniaturas:
            return self.miniaturas[clave]
        if documento is None or i >= documento.pageCount() or not self.puede_dibujar():
            otras = sorted((c[2] for c in self.miniaturas if isinstance(c, tuple) and c[:2] == (id(documento), i)),
                        key=lambda q: abs(q - calidad))
            return self.miniaturas[(id(documento), i, otras[0])] if otras else None   # mientras tanto, la más parecida
        tamano = documento.pagePointSize(i)
        escala = calidad / max(tamano.width(), tamano.height(), 1)
        pagina = documento.render(i, QSize(max(1, int(tamano.width() * escala)), max(1, int(tamano.height() * escala))))
        imagen = QImage(pagina.size(), QImage.Format_RGB32)
        imagen.fill(QColor("white"))
        pintor = QPainter(imagen)
        pintor.drawImage(0, 0, pagina)
        pintor.end()
        if calidad > 900:                              # las grandes pesan: solo guardamos las últimas
            grandes = [c for c in self.miniaturas if isinstance(c, tuple) and c[2] > 900]
            for vieja in grandes[:max(0, len(grandes) - MAXIMO_MINIATURAS_GRANDES + 1)]:
                del self.miniaturas[vieja]
        self.miniaturas[clave] = imagen
        return imagen

    def miniatura_archivo(self, ruta, lado=0):
        """Imagen -> la foto; PDF -> su primera página; Word, Excel, PowerPoint -> la primera página de su vista previa."""
        tipo = "imagen" if ruta.suffix.lower() == ".png" else tipo_de_archivo(ruta)
        if tipo in TIPOS_CON_VISTA:                    # documentos: de su vista previa (si ya está)
            documento = self.documento_vista(ruta)
            return self.miniatura_pagina(documento, 0, lado) if documento is not None else None
        clave = str(ruta)
        if clave in self.miniaturas:
            return self.miniaturas[clave]
        if not self.puede_dibujar():
            return None
        imagen = None
        if tipo == "imagen":
            foto = QImage(str(ruta))
            if not foto.isNull():
                imagen = foto.scaled(300, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        elif tipo == "pdf":
            documento = self.abrir_pdf(ruta)
            if documento is not None:
                imagen = self.miniatura_pagina(documento, 0)
                self.miniaturas.pop((id(documento), 0, 300), None)
        self.miniaturas[clave] = imagen
        return imagen

    # ==================================================
    #  8.3 Medidas (todo depende del tamaño: se puede estirar)
    # ==================================================
    def tarjeta(self):
        margen = 0 if self.maximizada else VENTANILLA_SOMBRA
        return QRectF(self.rect()).adjusted(margen, margen, -margen, -margen)

    def forma_tarjeta(self, rect=None, radio=None):
        rect = rect or self.tarjeta()
        radio = (0 if self.maximizada else VENTANILLA_RADIO) if radio is None else radio
        forma = QPainterPath()
        forma.addRoundedRect(rect, radio, radio)
        return forma

    def rect_izquierda(self):
        c = self.tarjeta()
        return QRectF(c.left() + 18, c.top() + ENCABEZADO_ALTO + 12, IZQUIERDA_ANCHO, c.height() - ENCABEZADO_ALTO - 30)

    def rect_vista(self):
        c, izquierda = self.tarjeta(), self.rect_izquierda()
        return QRectF(izquierda.right() + 18, izquierda.top(), c.right() - 18 - izquierda.right() - 18, izquierda.height())

    def botones_ventana(self):
        c = self.tarjeta()
        y = c.top() + 30
        return {"min": QPointF(c.right() - 104, y), "max": QPointF(c.right() - 68, y), "cerrar": QPointF(c.right() - 32, y)}

    def con_resultado_abajo(self):
        """Separar (eligiendo páginas): abajo de la vista se ve el PDF que va a salir."""
        return self.modo == "un_pdf" and self.accion == "dividir" and not self.cada_una and self.paso != "listo"

    def area_paginas(self):
        area = self.rect_vista().adjusted(16, 40, -22, -60)
        if self.con_resultado_abajo():
            area.setBottom(area.bottom() - min(130, area.height() * 0.3))
        return area

    def proporcion(self, fuente, i):
        """Alto / ancho de la hoja i. fuente = un QPdfDocument (páginas) o una lista de rutas (archivos)."""
        if isinstance(fuente, list):
            imagen = self.miniatura_archivo(fuente[i]) if i < len(fuente) else None
            return imagen.height() / max(1, imagen.width()) if imagen is not None else 1.414
        if fuente is None:
            return 1.414
        clave = (id(fuente), i)
        if clave not in self.proporciones:
            tamano = fuente.pagePointSize(i)
            self.proporciones[clave] = tamano.height() / max(1.0, tamano.width()) if tamano.width() > 0 else 1.414
        return self.proporciones[clave]

    def zoom_real(self):
        """El zoom elegido como número ('Hoja completa' = el tamaño en que la primera hoja cabe entera)."""
        zoom = self.zooms[self.vista]
        if zoom != ZOOM_TODA:
            return zoom
        area = self.area_paginas()
        _, fuente, _ = self.lo_que_se_ve()
        alto_hoja = self.proporcion(fuente, 0) * (area.width() - 16)
        return limitar((area.height() - 16) / max(1.0, alto_hoja), 0.1, 1.0)

    def lugares(self, area, cantidad, fuente=None, desplazado=True):
        """[(posición, rectángulo de la hoja)] con la forma real de cada hoja.
        Hojas: cuadrícula; el zoom cambia el tamaño (a 100% miden ANCHO_HOJA_100) y caben las columnas que entren.
        Lectura: una debajo de otra; 100% = del ancho de la vista. Si no cabe, se recorre con la rueda."""
        if cantidad <= 0:
            self.alto_contenido = self.ancho_contenido = 0.0
            return []
        dx = self.desplazamiento_x_mostrado if desplazado else 0.0
        dy = self.desplazamiento_mostrado if desplazado else 0.0
        medidas = []                                    # (ancho, alto, y dentro del contenido)
        if self.vista == "lectura":
            margen = 8
            ancho_util = max(50.0, area.width() - 2 * margen)
            toda = self.zooms["lectura"] == ZOOM_TODA
            meta = self.zoom_real()
            y = margen
            for i in range(cantidad):
                proporcion = self.proporcion(fuente, i)
                ancho = ancho_util * self.zoom_visto
                if toda:                                # cada hoja cabe entera (aunque sean de distinto tamaño)
                    cabe = min(ancho_util, (area.height() - 2 * margen) / proporcion)
                    ancho = cabe * self.zoom_visto / max(meta, 0.01)
                medidas.append((ancho, ancho * proporcion, y))
                y += ancho * proporcion + HUECO_LECTURA
            alto_total = y - HUECO_LECTURA + margen
            ancho_total = max(m[0] for m in medidas) + 2 * margen
            centro_x = area.center().x() if ancho_total <= area.width() else area.left() + ancho_total / 2 - dx
            y0 = area.top() + max(0.0, (area.height() - alto_total) / 2) - dy
            resultado = [(i, QRectF(centro_x - a / 2, y0 + yy, a, h)) for i, (a, h, yy) in enumerate(medidas)]
        else:
            etiqueta = 22
            ancho = ANCHO_HOJA_100 * self.zoom_visto
            columnas = max(1, min(cantidad, int((area.width() + HUECO_HOJAS) // (ancho + HUECO_HOJAS))))
            ancho_total = columnas * ancho + (columnas - 1) * HUECO_HOJAS
            x0 = area.center().x() - ancho_total / 2 if ancho_total <= area.width() else area.left() - dx
            resultado, y = [], 0.0
            for inicio in range(0, cantidad, columnas):
                fila = range(inicio, min(cantidad, inicio + columnas))
                altos = {i: ancho * self.proporcion(fuente, i) for i in fila}
                alto_fila = max(altos.values())
                for columna, i in enumerate(fila):
                    x = x0 + columna * (ancho + HUECO_HOJAS)
                    medidas.append((i, QRectF(x, y + (alto_fila - altos[i]) / 2, ancho, altos[i])))
                y += alto_fila + etiqueta + HUECO_HOJAS
            alto_total = y - HUECO_HOJAS
            y0 = area.top() + max(0.0, (area.height() - alto_total) / 2) - dy
            resultado = [(i, rect.translated(0, y0)) for i, rect in medidas]
        self.alto_contenido, self.ancho_contenido = alto_total, ancho_total
        return resultado

    def muestra_zoom(self):
        """La barrita de zoom sale cuando la vista enseña páginas o archivos."""
        return (self.crece >= 1 and not self.cerrando and self.modo != "vacio"
                and not (self.modo == "un_pdf" and self.accion == "contrasena" and self.paso != "listo"))

    def rect_barra_zoom(self):
        vista = self.rect_vista()
        return QRectF(vista.right() - 12 - 240, vista.top() + 8, 240, 28)

    def zonas_zoom(self):
        barra = self.rect_barra_zoom()
        x, y, h = barra.left(), barra.top(), barra.height()
        return {"vista_hojas": QRectF(x + 6, y, 28, h), "vista_lectura": QRectF(x + 36, y, 28, h),
                "zoom_menos": QRectF(x + 72, y, 28, h), "zoom_menu": QRectF(x + 102, y, 104, h),
                "zoom_mas": QRectF(barra.right() - 32, y, 28, h)}

    def rect_menu_zoom(self):
        boton = self.zonas_zoom()["zoom_menu"]
        return QRectF(boton.left() - 20, boton.bottom() + 6, 150, len(OPCIONES_ZOOM) * 27 + 10)

    def zonas_menu_zoom(self):
        menu = self.rect_menu_zoom()
        return {f"zoom_op_{clave}": QRectF(menu.left() + 5, menu.top() + 5 + k * 27, menu.width() - 10, 26)
                for k, (clave, _) in enumerate(OPCIONES_ZOOM)}

    def texto_zoom(self):
        zoom = self.zooms[self.vista]
        if zoom == ZOOM_TODA:
            return "Completa"
        return f"{round(self.zoom_visto * 100)}%"

    def opcion_zoom_actual(self):
        zoom = self.zooms[self.vista]
        if zoom == ZOOM_TODA:
            return "toda"
        return "ancho" if self.vista == "lectura" and zoom == 1.0 else str(zoom)

    def zoom_siguiente(self, direccion, desde=None):
        """El paso de ZOOM_PASOS que sigue (direccion = 1 acercar, -1 alejar)."""
        actual = self.zoom_real() if desde is None else desde
        if direccion > 0:
            return next((p for p in ZOOM_PASOS if p > actual + 0.01), ZOOM_PASOS[-1])
        return next((p for p in reversed(ZOOM_PASOS) if p < actual - 0.01), ZOOM_PASOS[0])

    def cambiar_zoom(self, nuevo, ancla=None, vista=None):
        """Cambia el zoom (y la vista, si se pide) y lo recuerda. Lo que está bajo 'ancla' (el mouse) se queda quieto."""
        vista = vista or self.vista
        if nuevo == self.zooms[vista] and vista == self.vista:
            return
        area = self.area_paginas()
        punto = ancla if ancla is not None and area.contains(ancla) else QPointF(area.center().x(), area.top() + 40)
        que, fuente, cantidad = self.lo_que_se_ve()
        cantidad = cantidad if que == "paginas" else len(fuente)
        lugares = self.lugares(area, cantidad, fuente)
        if lugares:                                    # la hoja que está bajo el punto (o la más cercana)
            i, rect = min(lugares, key=lambda lugar: 0 if lugar[1].contains(punto) else (lugar[1].center() - punto).manhattanLength())
            fx = limitar((punto.x() - rect.left()) / max(1.0, rect.width()), 0, 1)
            fy = limitar((punto.y() - rect.top()) / max(1.0, rect.height()), 0, 1)
            if vista != self.vista:                    # cambio de vista: esa hoja queda arriba, completa
                fx, fy, punto = 0.5, 0.0, QPointF(area.center().x(), area.top() + 10)
            self.ancla_zoom = (i, fx, fy, punto)
        if vista != self.vista:
            self.vista = vista
            self.ajustes.setValue("vista", vista)
            self.zoom_visto = nuevo or self.zoom_visto
            self.ms_vista = 0
        self.zooms[vista] = nuevo
        self.ajustes.setValue(f"zoom_{vista}", nuevo)

    def seguir_ancla(self):
        """Mientras el zoom se anima, mueve la vista para que la hoja bajo el mouse no se escape."""
        i, fx, fy, punto = self.ancla_zoom
        que, fuente, cantidad = self.lo_que_se_ve()
        cantidad = cantidad if que == "paginas" else len(fuente)
        area = self.area_paginas()
        lugares = self.lugares(area, cantidad, fuente, desplazado=False)
        if i >= len(lugares):
            self.ancla_zoom = None
            return
        rect = lugares[i][1]
        self.desplazamiento = self.desplazamiento_mostrado = rect.top() + fy * rect.height() - punto.y()
        if self.ancho_contenido > area.width():
            self.desplazamiento_x = self.desplazamiento_x_mostrado = rect.left() + fx * rect.width() - punto.x()
        self.limitar_desplazamiento()
        self.desplazamiento_mostrado, self.desplazamiento_x_mostrado = self.desplazamiento, self.desplazamiento_x

    def limitar_desplazamiento(self):
        area = self.area_paginas()
        self.desplazamiento = limitar(self.desplazamiento, 0, max(0.0, self.alto_contenido - area.height()))
        self.desplazamiento_x = limitar(self.desplazamiento_x, 0, max(0.0, self.ancho_contenido - area.width()))

    def pintar_barra_zoom(self, pintor):
        """Barrita flotante: ▦ hojas · ▯ lectura | − · 100% ▾ · +   (el % abre el menú de tamaños)."""
        if not self.muestra_zoom():
            return
        barra = self.rect_barra_zoom()
        pintor.save()
        pintor.setPen(QPen(COLOR_LINEA, 1))
        pintor.setBrush(con_transparencia(COLOR_VENTANILLA_FONDO, 230))
        pintor.drawRoundedRect(barra, barra.height() / 2, barra.height() / 2)
        pintor.drawLine(QPointF(barra.left() + 68, barra.top() + 7), QPointF(barra.left() + 68, barra.bottom() - 7))
        zonas = self.zonas_zoom()
        for zona, rect in zonas.items():
            encima = self.zona_bajo_mouse == zona or (zona == "zoom_menu" and self.menu_zoom)
            activa = zona == f"vista_{self.vista}"
            limite = (zona == "zoom_menos" and self.zoom_real() <= ZOOM_PASOS[0] + 0.01) or \
                     (zona == "zoom_mas" and self.zoom_real() >= ZOOM_PASOS[-1] - 0.01)
            if (encima or activa) and not limite:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(con_transparencia(COLOR_LUZ, 60) if activa else COLOR_BOTON_ENCIMA)
                pintor.drawRoundedRect(rect.adjusted(2, 3, -2, -3), 9, 9)
            color = COLOR_TEXTO_GRIS if limite else (COLOR_LUZ if activa else (COLOR_TEXTO if encima else COLOR_TEXTO_SUAVE))
            lapiz = QPen(color, 1.5)
            lapiz.setCapStyle(Qt.RoundCap)
            lapiz.setJoinStyle(Qt.RoundJoin)
            pintor.setPen(lapiz)
            pintor.setBrush(Qt.NoBrush)
            c = rect.center()
            if zona == "vista_hojas":                   # cuadrícula de 4
                for dx in (-3.2, 3.2):
                    for dy in (-3.2, 3.2):
                        pintor.drawRoundedRect(QRectF(c.x() + dx - 2.4, c.y() + dy - 2.4, 4.8, 4.8), 1, 1)
            elif zona == "vista_lectura":               # una hoja con renglones
                pintor.drawRoundedRect(QRectF(c.x() - 4.5, c.y() - 6, 9, 12), 1.5, 1.5)
                for dy in (-2.5, 0.5, 3.5):
                    pintor.drawLine(QPointF(c.x() - 2.2, c.y() + dy), QPointF(c.x() + 2.2, c.y() + dy))
            elif zona == "zoom_menu":
                pintor.setFont(self.fuente_negrita)
                pintor.setPen(COLOR_LUZ if encima else COLOR_TEXTO)
                pintor.drawText(rect.adjusted(0, 0, -14, 0), Qt.AlignCenter, self.texto_zoom())
                pintor.setPen(lapiz)
                flecha = QPointF(rect.right() - 14, c.y())
                pintor.drawPolyline([flecha + QPointF(-3, -1.5), flecha + QPointF(0, 1.5), flecha + QPointF(3, -1.5)])
            else:
                pintor.drawLine(c + QPointF(-4.5, 0), c + QPointF(4.5, 0))
                if zona == "zoom_mas":
                    pintor.drawLine(c + QPointF(0, -4.5), c + QPointF(0, 4.5))
        pintor.restore()

    def pintar_menu_zoom(self, pintor):
        """El menú del % (se dibuja encima de todo)."""
        if not (self.menu_zoom and self.muestra_zoom()):
            return
        menu = self.rect_menu_zoom()
        pintor.save()
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 70))
        pintor.drawRoundedRect(menu.translated(0, 4), 12, 12)
        pintor.setPen(QPen(COLOR_LINEA, 1))
        pintor.setBrush(COLOR_VENTANILLA_FONDO)
        pintor.drawRoundedRect(menu, 12, 12)
        actual = self.opcion_zoom_actual()
        for (clave, texto), (zona, rect) in zip(OPCIONES_ZOOM, self.zonas_menu_zoom().items()):
            elegida, encima = clave == actual, self.zona_bajo_mouse == zona
            if elegida or encima:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(con_transparencia(COLOR_LUZ, 60) if elegida else COLOR_BOTON_ENCIMA)
                pintor.drawRoundedRect(rect, 8, 8)
            pintor.setFont(self.fuente_negrita if elegida else self.fuente)
            pintor.setPen(COLOR_LUZ if elegida else COLOR_TEXTO)
            pintor.drawText(rect.adjusted(12, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, texto)
            if clave == "ancho":                        # separador después de las dos opciones de "ajustar"
                pintor.setPen(QPen(COLOR_LINEA, 1))
                pintor.drawLine(QPointF(rect.left() + 6, rect.bottom() + 0.5), QPointF(rect.right() - 6, rect.bottom() + 0.5))
        pintor.restore()

    def lo_que_se_ve(self):
        """Qué muestra la vista: ('paginas', documento, cantidad) o ('archivos', [rutas], None)."""
        if self.paso == "listo" and self.creados:
            if len(self.creados) == 1 and self.documento_resultado is not None:
                return "paginas", self.documento_resultado, self.documento_resultado.pageCount()
            return "archivos", self.creados, None
        if self.modo == "un_pdf":
            return "paginas", self.documento, max(1, self.paginas)
        if self.modo == "convertir" and len(self.archivos) == 1:     # un solo documento: todas sus páginas de verdad
            documento = self.documento_vista(self.archivos[0])
            if documento is not None:
                return "paginas", documento, documento.pageCount()
        return "archivos", self.archivos, None

    def orden_en_vista(self):
        """Ordenar: el orden que se ve ahora (si vas arrastrando una página, ya se ve en su nuevo lugar)."""
        orden = list(self.orden)
        if self.arrastre and self.arrastre["empezo"]:
            orden.remove(self.arrastre["pagina"])
            orden.insert(self.arrastre["hacia"], self.arrastre["pagina"])
        return orden

    def paginas_en_vista(self):
        """[(página, rectángulo)] de lo que se ve, ya en el orden correcto."""
        que, fuente, cantidad = self.lo_que_se_ve()
        if que != "paginas":
            return []
        lugares = self.lugares(self.area_paginas(), cantidad, fuente)
        if self.modo == "un_pdf" and self.accion == "ordenar" and self.paso != "listo":
            orden = self.orden_en_vista()
            return [(orden[i], rect) for i, rect in lugares if i < len(orden)]
        return lugares

    # ==================================================
    #  8.4 La columna izquierda (opciones)
    # ==================================================
    def elementos(self):
        """Todo lo de la izquierda como lista (tipo, zona, rect, datos): sirve para dibujar Y para los clics."""
        izquierda = self.rect_izquierda()
        x, w, y = izquierda.left(), izquierda.width(), izquierda.top()
        editar = self.paso != "trabajando"
        lista = []

        def poner(tipo, zona, rect, **datos):
            lista.append((tipo, zona if editar else None, rect, datos))

        if self.modo == "vacio":
            poner("grande", None, QRectF(x, y + 30, w, 80), texto="Suelta aquí tus archivos\no elígelos con el botón")
            poner("pista", None, QRectF(x, y + 112, w, 40), texto="Word, PowerPoint, Excel, imágenes o PDF")
        elif self.modo == "un_pdf":
            poner("etiqueta", None, QRectF(x + 4, y, w, 14), texto="¿QUÉ QUIERES HACER?")
            y += 20
            for clave, icono, nombre, descripcion in ACCIONES_VENTANILLA:
                bloqueada = self.protegido and clave != "contrasena"
                activa = clave == self.accion
                if clave == "contrasena":
                    nombre = "Quitar contraseña" if self.protegido else "Poner contraseña"
                alto = 50 if activa else 34
                poner("accion", None if bloqueada else f"acc_{clave}", QRectF(x, y, w, alto),
                      icono=icono, nombre=nombre, descripcion=descripcion, activa=activa, bloqueada=bloqueada)
                y += alto + 2
                if activa and self.paso != "listo":     # al terminar se esconden (tocar la acción los vuelve a abrir)
                    y = self.controles(poner, x, y + 6, w) + 4
            if self.protegido:
                poner("pista", None, QRectF(x + 4, y + 4, w, 34), texto="Tiene contraseña: quítasela primero\npara usar lo demás")
        else:
            unir = self.unir()
            poner("etiqueta", None, QRectF(x + 4, y, w, 14),
                  texto=f"ARCHIVOS ({len(self.archivos)})" + ("  ·  EN ESTE ORDEN" if unir and len(self.archivos) > 1 else ""))
            y += 22
            con_interruptor = self.modo == "convertir" and len(self.archivos) >= 2
            espacio = izquierda.bottom() - 120 - (50 if con_interruptor else 0) - (34 if editar else 0) - y
            caben = max(1, int(espacio // 40))
            mostrar = self.archivos if len(self.archivos) <= caben else self.archivos[:caben - 1]
            flechas = editar and self.paso == "editar" and unir and len(self.archivos) > 1
            for i, ruta in enumerate(mostrar):
                poner("archivo", None, QRectF(x, y, w, 36), indice=i, ruta=ruta, numero=unir and len(self.archivos) > 1,
                      espacio_derecha=78 if flechas else 30)
                if flechas:
                    if i > 0:
                        poner("flecha", f"subir_{i}", QRectF(x + w - 78, y + 6, 24, 24), icono="arriba")
                    if i < len(self.archivos) - 1:
                        poner("flecha", f"bajar_{i}", QRectF(x + w - 54, y + 6, 24, 24), icono="abajo")
                if editar and self.paso == "editar":
                    poner("quitar", f"quitar_{i}", QRectF(x + w - 28, y + 6, 24, 24))
                y += 40
            if len(mostrar) < len(self.archivos):
                poner("pista", None, QRectF(x + 14, y, w, 18), texto=f"y {len(self.archivos) - len(mostrar)} más…")
                y += 24
            if editar:
                poner("enlace", "agregar", QRectF(x + 12, y, 120, 26), texto="+ Agregar más")
                y += 34
            if con_interruptor:
                poner("linea", None, QRectF(x + 8, y, w - 16, 1))
                forzado = any(tipo_de_archivo(a) == "pdf" for a in self.archivos)
                poner("interruptor", None if forzado else "unir", QRectF(x, y + 8, w, 36), texto="Unir en un solo PDF",
                      encendido=self.unir(), detalle="Hay PDF: se unen todos" if forzado else "")

        # --- Abajo: carpeta y botones ---
        abajo = izquierda.bottom()
        boton = QRectF(x, abajo - 38, w, 38)
        if self.modo == "vacio":
            poner("boton", "agregar", boton, texto="Elegir archivos", principal=True, habilitado=True)
            return lista
        if self.paso == "listo":
            poner("estado", None, QRectF(x, abajo - 118, w, 40), bien=True, titulo="¡Listo! Lo guardé", detalle=self.mensaje)
            un_pdf_nuevo = len(self.creados) == 1 and self.creados[0].suffix.lower() == ".pdf"
            if un_pdf_nuevo:
                poner("enlace", "seguir", QRectF(x + 4, abajo - 70, 150, 22), texto="Seguir con este PDF →")
            poner("enlace", "otro", QRectF(x + w - 92, abajo - 70, 92, 22), texto="Otro archivo", derecha=True)
            mitad = (w - 8) / 2
            poner("boton", "abrir_carpeta", QRectF(x, abajo - 38, mitad, 38), texto="Abrir carpeta", principal=False, habilitado=True)
            poner("boton", "abrir_archivo", QRectF(x + mitad + 8, abajo - 38, mitad, 38),
                  texto="Abrir PDF" if un_pdf_nuevo else "Ver archivos", principal=True, habilitado=True)
            return lista
        if self.paso == "error":
            poner("estado", None, QRectF(x, abajo - 118, w, 40), bien=False, titulo="No se pudo", detalle=self.mensaje)
        poner("carpeta", None, QRectF(x, abajo - 66, w, 20), texto=f"Guardar en: {self.nombre_carpeta()}")
        if self.carpeta_destino():
            poner("enlace", "carpeta_original", QRectF(x + w - 20, abajo - 68, 20, 22), texto="↺")
        poner("enlace", "carpeta", QRectF(x + w - (78 if self.carpeta_destino() else 56), abajo - 68, 56, 22), texto="Cambiar")
        if self.paso == "trabajando":
            total = max(1, len(self.en_trabajo))
            actual = min(total, int(self.avance_visual) + 1)
            lista.append(("boton", None, boton, dict(texto=f"{self.texto_trabajo} {actual} de {total}…", principal=True,
                                                    habilitado=True, progreso=self.avance_visual / total)))
        else:
            texto = "Reintentar" if self.paso == "error" else self.texto_boton()
            poner("boton", "principal", boton, texto=texto, principal=True, habilitado=self.se_puede_empezar())
        return lista

    def enlaces_seleccion(self, poner, x, y, w, todas=True):
        """'Todas · Ninguna' para elegir páginas rápido, y la ayuda de Shift+clic."""
        if todas:
            poner("enlace", "todas", QRectF(x + 14, y, 50, 20), texto="Todas")
        poner("enlace", "ninguna", QRectF(x + (70 if todas else 14), y, 64, 20), texto="Ninguna")
        poner("pista", None, QRectF(x + w - 128, y + 3, 128, 18), texto="Shift+clic: varias", color=COLOR_TEXTO_GRIS)
        return y + 24

    def controles(self, poner, x, y, w):
        """Los controles de la acción elegida (se despliegan debajo de ella)."""
        elegidas = self.elegidas()
        if self.accion == "rotar":
            ancho = (w - 24 - 12) / 3
            for k, (zona, texto) in enumerate((("izquierda", "⟲ Izquierda"), ("derecha", "⟳ Derecha"), ("medio", "180°"))):
                poner("pildora", zona, QRectF(x + 12 + k * (ancho + 6), y, ancho, 30), texto=texto, activo=False)
            y += 36
            if elegidas:
                poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto=f"Giras solo: {texto_de_paginas(elegidas)}", color=COLOR_LUZ)
            else:
                poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto="Se giran todas · o toca las que quieras →")
            y = self.enlaces_seleccion(poner, x, y + 20, w)
            if self.paginas_giradas():
                poner("enlace", "restablecer", QRectF(x + 14, y, 120, 20), texto="↺ Restablecer")
                y += 22
            return y
        if self.accion == "firma":
            return self.controles_firma(poner, x, y, w)
        if self.accion == "dividir":
            ancho = (w - 24 - 6) / 2
            poner("pildora", "elegir", QRectF(x + 12, y, ancho, 30), texto="Elegir páginas", activo=not self.cada_una)
            poner("pildora", "cada_una", QRectF(x + 18 + ancho, y, ancho, 30), texto="Todas separadas", activo=self.cada_una)
            y += 36
            if self.cada_una:
                poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto=f"Cada página en su propio PDF ({self.paginas})")
                return y + 22
            texto = f"{len(elegidas)} elegidas · {texto_de_paginas(elegidas)}" if elegidas else "Toca las páginas que quieres →"
            poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto=texto, color=COLOR_LUZ if elegidas else None)
            return self.enlaces_seleccion(poner, x, y + 20, w)
        if self.accion == "quitar":
            if elegidas:
                quedan = self.paginas - len(elegidas)
                texto = f"Se quitan: {texto_de_paginas(elegidas)} · quedan {quedan}"
                poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto=texto, color=COLOR_ROJO)
            else:
                poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto="Toca las páginas que quieres quitar →")
            poner("pista", None, QRectF(x + 14, y + 18, w - 14, 18), texto="Tu PDF original no se toca", color=COLOR_TEXTO_GRIS)
            return self.enlaces_seleccion(poner, x, y + 40, w, todas=False)
        if self.accion == "ordenar":
            poner("pildora", "invertir", QRectF(x + 12, y, 130, 30), texto="⇅ Invertir orden", activo=False)
            if self.orden_cambio():
                poner("enlace", "restablecer", QRectF(x + 152, y + 5, 110, 20), texto="↺ Restablecer")
            poner("pista", None, QRectF(x + 14, y + 38, w - 14, 18), texto="Arrastra las páginas a su nuevo lugar →")
            return y + 60
        if self.accion == "ligero":
            ancho = (w - 24 - 12) / 3
            for k, nivel in enumerate(NIVELES_TEXTO):
                poner("pildora", f"nivel_{nivel}", QRectF(x + 12 + k * (ancho + 6), y, ancho, 30),
                      texto=NIVELES_TEXTO[nivel][0], activo=self.nivel == nivel)
            poner("pista", None, QRectF(x + 14, y + 36, w - 14, 18), texto=NIVELES_TEXTO[self.nivel][1])
            poner("pista", None, QRectF(x + 14, y + 54, w - 14, 18), texto=f"Ahora pesa {tamano_legible(self.peso)}",
                  color=COLOR_TEXTO_GRIS)
            return y + 76
        if self.accion == "imagenes":
            poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto="Se guardan en una carpeta nueva")
            return y + 24
        if self.accion == "contrasena":
            titulos = ["Contraseña actual"] if self.protegido else ["Nueva contraseña", "Repítela"]
            for i, titulo in enumerate(titulos):
                poner("titulo_campo", None, QRectF(x + 14, y, w, 16), texto=titulo)
                poner("campo", None, QRectF(x + 12, y + 18, w - 24 - 38, 34), indice=i)
                if i == 0:
                    poner("ver_clave", "ver_clave", QRectF(x + w - 46, y + 20, 32, 30))
                y += 60
            aviso, color = self.aviso_contrasena()
            if aviso:
                poner("pista", None, QRectF(x + 14, y - 2, w - 14, 18), texto=aviso, color=color)
            elif not self.protegido:
                poner("pista", None, QRectF(x + 14, y - 2, w - 14, 18), texto="Guárdala bien: sin ella no se abre",
                      color=COLOR_TEXTO_GRIS)
            return y + 20
        return y

    def controles_firma(self, poner, x, y, w):
        ancho = (w - 24 - 12) / 3
        for k, (modo, texto) in enumerate(MODOS_FIRMA):
            poner("pildora", f"firma_modo_{modo}", QRectF(x + 12 + k * (ancho + 6), y, ancho, 30), texto=texto,
                  activo=self.firma_modo == modo)
        y += 38
        cuadro = QRectF(x + 12, y, w - 24, 84)
        if self.firma_modo == "dibujar":
            poner("firma_pad", "firma_pad", cuadro)
        elif self.firma_modo == "escribir":
            poner("campo_firma", None, QRectF(cuadro.left(), cuadro.top(), cuadro.width(), 32))
            poner("firma_vista", None, QRectF(cuadro.left(), cuadro.top() + 38, cuadro.width(), 46))
        else:
            mitad = (cuadro.width() - 6) / 2
            poner("pildora", "firma_pegar", QRectF(cuadro.left(), cuadro.top(), mitad, 28), texto="Pegar (Ctrl+V)", activo=False)
            poner("pildora", "firma_archivo", QRectF(cuadro.left() + mitad + 6, cuadro.top(), mitad, 28), texto="Elegir imagen…", activo=False)
            poner("firma_vista", None, QRectF(cuadro.left(), cuadro.top() + 34, cuadro.width(), 50))
        y = cuadro.bottom() + 8
        if self.firma_modo != "imagen":
            for k, nombre in enumerate(COLORES_FIRMA):
                poner("color_firma", f"firma_color_{nombre}", QRectF(x + 14 + k * 26, y, 22, 22), color=nombre)
        if self.firma_imagen() is not None:
            poner("enlace", "firma_borrar", QRectF(x + w - 70, y, 58, 22), texto="Borrar", derecha=True)
        y += 28
        if self.firma_imagen() is None:
            pista = {"dibujar": "Firma con el mouse en el cuadro blanco", "escribir": "Escribe tu nombre arriba",
                     "imagen": "Copia la foto de tu firma y pégala"}[self.firma_modo]
        elif self.firma_lugar is None:
            pista = "Ahora toca la página donde va →"
        else:
            pista = "Arrástrala · la esquina cambia el tamaño"
        poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto=pista,
              color=COLOR_LUZ if self.firma_imagen() is not None else None)
        return y + 24

    def firma_imagen(self):
        """La firma lista para ponerla (QImage con fondo transparente) o None si todavía no hay."""
        color = QColor(*COLORES_FIRMA[self.firma_color])
        clave = (self.firma_modo, self.firma_color, len(self.firma_trazos), sum(len(t) for t in self.firma_trazos),
                 self.campo_firma.text(), id(self.firma_pegada))
        if self.cache_firma[0] == clave:
            return self.cache_firma[1]
        imagen = None
        if self.firma_modo == "dibujar" and any(len(t) > 1 for t in self.firma_trazos):
            lienzo_w, lienzo_h, grosor = 900, 300, 9
            puntos = [p for trazo in self.firma_trazos for p in trazo]
            izquierda = max(0, min(p.x() for p in puntos) * lienzo_w - grosor)
            arriba = max(0, min(p.y() for p in puntos) * lienzo_h - grosor)
            derecha = min(lienzo_w, max(p.x() for p in puntos) * lienzo_w + grosor)
            abajo = min(lienzo_h, max(p.y() for p in puntos) * lienzo_h + grosor)
            imagen = QImage(int(derecha - izquierda) + 1, int(abajo - arriba) + 1, QImage.Format_ARGB32)
            imagen.fill(Qt.transparent)
            pintor = QPainter(imagen)
            pintor.setRenderHint(QPainter.Antialiasing)
            lapiz = QPen(color, grosor)
            lapiz.setCapStyle(Qt.RoundCap)
            lapiz.setJoinStyle(Qt.RoundJoin)
            pintor.setPen(lapiz)
            for trazo in self.firma_trazos:
                if len(trazo) > 1:
                    camino = QPainterPath(QPointF(trazo[0].x() * lienzo_w - izquierda, trazo[0].y() * lienzo_h - arriba))
                    for p in trazo[1:]:
                        camino.lineTo(QPointF(p.x() * lienzo_w - izquierda, p.y() * lienzo_h - arriba))
                    pintor.drawPath(camino)
            pintor.end()
        elif self.firma_modo == "escribir" and self.campo_firma.text().strip():
            letra = QFont("Segoe Script", 64)
            letra.setStyleHint(QFont.Cursive)
            letra.setItalic(True)
            medidas = QFontMetricsF(letra)
            texto = self.campo_firma.text().strip()
            imagen = QImage(int(medidas.horizontalAdvance(texto) + 40), int(medidas.height() + 20), QImage.Format_ARGB32)
            imagen.fill(Qt.transparent)
            pintor = QPainter(imagen)
            pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
            pintor.setFont(letra)
            pintor.setPen(color)
            pintor.drawText(QRectF(0, 0, imagen.width(), imagen.height()), Qt.AlignCenter, texto)
            pintor.end()
        elif self.firma_modo == "imagen":
            imagen = self.firma_pegada
        self.cache_firma = (clave, imagen)
        return imagen

    def usar_imagen_de_firma(self, imagen):
        limpia = quitar_fondo_blanco(imagen) if imagen is not None and not imagen.isNull() else None
        if limpia is None:
            self.aviso, self.ms_aviso = "No encontré una firma en esa imagen", 2500
            return
        self.firma_modo, self.firma_pegada = "imagen", limpia
        self.volver_a_editar()

    def pegar_firma(self):
        imagen = QGuiApplication.clipboard().image()
        if imagen.isNull():
            self.aviso, self.ms_aviso = "No hay ninguna imagen copiada: copia la foto de tu firma", 2500
            return
        self.usar_imagen_de_firma(imagen)

    def elegir_imagen_de_firma(self):
        ruta, _ = QFileDialog.getOpenFileName(self, "Elige la imagen de tu firma", str(Path.home()),
                                              "Imágenes (*.png *.jpg *.jpeg *.bmp *.webp)")
        if ruta:
            self.usar_imagen_de_firma(QImage(ruta))

    def colocar_firma(self, pagina, punto):
        """Pone la firma en la página tocada, centrada donde hiciste clic."""
        imagen = self.firma_imagen()
        rect = next((r for p, r in self.paginas_en_vista() if p == pagina), None)
        if imagen is None or rect is None:
            self.aviso, self.ms_aviso = "Primero haz tu firma a la izquierda", 2000
            return
        ancho = 0.3
        alto = ancho * rect.width() * imagen.height() / max(1, imagen.width()) / rect.height()
        cx = (punto.x() - rect.left()) / rect.width()
        cy = (punto.y() - rect.top()) / rect.height()
        self.firma_lugar = (pagina, QRectF(limitar(cx - ancho / 2, 0, 1 - ancho), limitar(cy - alto / 2, 0, 1 - alto), ancho, alto))

    def lugar_firma(self):
        """(página, QRectF de 0 a 1) con la altura que pide la forma de la firma (así nunca se deforma)."""
        imagen = self.firma_imagen()
        if self.firma_lugar is None or imagen is None:
            return None
        pagina, lugar = self.firma_lugar
        proporcion = self.proporcion(self.documento, pagina) if self.documento is not None else 1.414
        alto = min(1.0, lugar.width() * imagen.height() / max(1, imagen.width()) / proporcion)
        return pagina, QRectF(lugar.left(), limitar(lugar.top(), 0, 1 - alto), lugar.width(), alto)

    def rect_firma_en_vista(self):
        """Dónde se ve la firma ahora (en la ventana), o None."""
        if self.lugar_firma() is None:
            return None
        pagina, lugar = self.lugar_firma()
        rect = next((r for p, r in self.paginas_en_vista() if p == pagina), None)
        if rect is None:
            return None
        return QRectF(rect.left() + lugar.left() * rect.width(), rect.top() + lugar.top() * rect.height(),
                      lugar.width() * rect.width(), lugar.height() * rect.height())

    def aviso_contrasena(self):
        if self.protegido or not self.campos[0].text():
            return "", None
        clave, repetida = self.campos[0].text(), self.campos[1].text()
        if len(clave) < 4:
            return "Muy corta: usa 4 caracteres o más", COLOR_ROJO
        if repetida and repetida != clave:
            return "No son iguales", COLOR_ROJO
        if len(clave) < 8:
            return f"Aceptable · {len(clave)} caracteres", COLOR_TEXTO_SUAVE
        return f"✓ Segura · {len(clave)} caracteres", COLOR_VERDE

    def texto_boton(self):
        n = len(self.archivos)
        if self.modo == "unir_pdfs":
            return f"Unir {n} PDF"
        if self.modo == "convertir":
            return f"Convertir y unir {n}" if self.unir() else f"Convertir {n} archivo{'s' if n != 1 else ''}"
        k = len(self.elegidas())
        if self.accion == "rotar":
            girados = len(self.paginas_giradas())
            return f"Guardar ({girados} girada{'s' if girados != 1 else ''})" if girados else "Guardar PDF"
        if self.accion == "dividir":
            if self.cada_una:
                return f"Separar en {self.paginas} PDF"
            return f"Sacar {k} página{'s' if k != 1 else ''}" if k else "Sacar páginas"
        if self.accion == "quitar":
            return f"Quitar {k} página{'s' if k != 1 else ''}" if k else "Quitar páginas"
        if self.accion == "firma":
            if self.firma_imagen() is None:
                return "Haz tu firma"
            return "Firmar PDF" if self.firma_lugar else "Toca dónde va"
        if self.accion == "ordenar":
            return "Guardar nuevo orden"
        if self.accion == "ligero":
            return "Hacer más ligero"
        if self.accion == "imagenes":
            return "Crear imágenes"
        if self.accion == "contrasena":
            return "Quitar contraseña" if self.protegido else "Proteger PDF"
        return "Elige qué hacer"

    def se_puede_empezar(self):
        if self.modo != "un_pdf":
            return bool(self.archivos)
        k = len(self.elegidas())
        if self.accion == "rotar":
            return bool(self.paginas_giradas())
        if self.accion == "dividir":
            return self.cada_una or k > 0
        if self.accion == "quitar":
            return 0 < k < self.paginas                 # no se pueden quitar todas
        if self.accion == "ordenar":
            return self.orden_cambio()
        if self.accion == "firma":
            return self.firma_imagen() is not None and self.firma_lugar is not None
        if self.accion in ("ligero", "imagenes"):
            return True
        if self.accion == "contrasena":
            if not self.campos[0].text():
                return False
            return self.protegido or (len(self.campos[0].text()) >= 4 and self.campos[0].text() == self.campos[1].text())
        return False

    # ==================================================
    #  8.5 Zonas, nombres y clics
    # ==================================================
    def zonas(self):
        zonas = {nombre: QRectF(centro.x() - 15, centro.y() - 15, 30, 30) for nombre, centro in self.botones_ventana().items()}
        if self.crece < 1 or self.cerrando:
            return zonas
        for _, zona, rect, _ in self.elementos():
            if zona:
                zonas[zona] = rect
        firma = self.rect_firma_en_vista() if self.accion == "firma" and self.paso == "editar" else None
        if firma is not None:                          # la firma va antes que la página (para poder moverla)
            zonas["firma_esquina"] = QRectF(firma.right() - 9, firma.bottom() - 9, 18, 18)
            zonas["firma_objeto"] = firma
        se_tocan = self.accion in SE_ELIGEN_PAGINAS + ("ordenar", "firma") and not (self.accion == "dividir" and self.cada_una)
        if self.modo == "un_pdf" and self.paso != "trabajando" and se_tocan and not (self.paso == "listo" and self.creados):
            area = self.area_paginas()
            for pagina, rect in self.paginas_en_vista():
                caja = rect.adjusted(-4, -4, 4, 4)
                if area.intersects(caja):
                    zonas[f"pagina_{pagina}"] = caja
        if self.modo == "vacio":
            zonas["agregar_vista"] = self.rect_vista()
        if self.muestra_zoom():
            zonas.update(self.zonas_zoom())
            if self.menu_zoom:                          # el menú abierto va primero; clic afuera lo cierra
                zonas = {**self.zonas_menu_zoom(), **zonas, "zoom_fuera": self.tarjeta()}
        return zonas

    def zona_en(self, punto):
        for zona, rect in self.zonas().items():
            if rect.contains(QPointF(punto)):
                return zona
        return None

    def nombre_de_zona(self, zona):
        """El nombre que aparece al dejar el mouse encima (para que todo se entienda)."""
        nombres = {"min": "Minimizar", "max": "Restaurar" if self.maximizada else "Maximizar", "cerrar": "Cerrar",
                    "carpeta_original": "Volver a la carpeta del archivo", "carpeta": "Elegir otra carpeta",
                    "ver_clave": "Ocultar la contraseña" if self.ver_clave else "Mostrar la contraseña",                    
                    "zoom_menos": "Alejar  (Ctrl + rueda)", "zoom_mas": "Acercar  (Ctrl + rueda)",
                    "vista_hojas": "Ver como hojas (todo el documento)", "vista_lectura": "Ver para leer (una debajo de otra)",
                    "zoom_menu": "Elegir tamaño", "firma_esquina": "Cambiar el tamaño",
                    "firma_objeto": "Arrastra para moverla", "firma_color_negro": "Tinta negra", "firma_color_azul": "Tinta azul"}
        if zona in nombres:
            return nombres[zona]
        if zona.startswith("acc_") and zona != f"acc_{self.accion}":
            return next((d for c, _, _, d in ACCIONES_VENTANILLA if c == zona[4:]), None)
        for inicio, texto in (("quitar_", "Quitar de la lista"), ("subir_", "Subir"), ("bajar_", "Bajar")):
            if zona.startswith(inicio):
                return texto
        return None

    def accion_zona(self, zona):
        registro.debug("Ventanilla, clic en: %s", zona)
        if zona == "cerrar":
            self.cerrar()
        elif zona == "min":
            self.showMinimized()
        elif zona == "max":
            self.alternar_maximizar()
        elif zona == "zoom_menos":
            self.cambiar_zoom(self.zoom_siguiente(-1))
        elif zona == "zoom_mas":
            self.cambiar_zoom(self.zoom_siguiente(1))
        elif zona == "zoom_menu":
            self.menu_zoom = not self.menu_zoom
        elif zona in ("vista_hojas", "vista_lectura"):
            modo = zona[6:]
            self.cambiar_zoom(self.zooms[modo], vista=modo)
        elif zona.startswith("zoom_op_"):
            self.menu_zoom = False
            clave = zona[8:]
            if clave == "toda":
                self.cambiar_zoom(ZOOM_TODA, vista="lectura")
            elif clave == "ancho":
                self.cambiar_zoom(1.0, vista="lectura")
            else:
                self.cambiar_zoom(float(clave))
        elif zona == "zoom_fuera":
            self.menu_zoom = False
        elif zona.startswith("firma_modo_"):
            self.firma_modo = zona[11:]
            if self.firma_modo == "escribir":
                QTimer.singleShot(0, self.campo_firma.setFocus)
        elif zona.startswith("firma_color_"):
            self.firma_color = zona[12:]
        elif zona == "firma_borrar":
            self.firma_trazos, self.firma_pegada, self.firma_lugar = [], None, None
            self.campo_firma.clear()
        elif zona == "firma_pegar":
            self.pegar_firma()
        elif zona == "firma_archivo":
            QTimer.singleShot(0, self.elegir_imagen_de_firma)
        elif zona == "acc_firma":
            self.volver_a_editar()
            self.accion, self.ms_vista = "firma", 0
            self.cambiar_zoom(ZOOM_TODA, vista="lectura")      # firmar se ve mejor con la hoja completa
        elif zona.startswith("acc_"):
            self.volver_a_editar()
            nueva = zona[4:]
            if nueva != self.accion:
                self.ms_vista = 0
                self.desplazamiento = 0
            self.accion = nueva
            if nueva == "contrasena":
                QTimer.singleShot(0, self.campos[0].setFocus)
        elif zona in ("izquierda", "derecha", "medio"):
            self.volver_a_editar()
            cuanto = {"izquierda": -90, "derecha": 90, "medio": 180}[zona]
            for i in (self.elegidas() or range(self.paginas)):     # las elegidas, o todas si no elegiste
                self.angulos[i] = self.angulos.get(i, 0) + cuanto
        elif zona == "restablecer":
            if self.accion == "rotar":
                self.angulos = {}
            else:
                self.orden = list(range(self.paginas))
        elif zona == "invertir":
            self.orden.reverse()
        elif zona == "todas":
            self.marcadas[self.accion] = set(range(self.paginas))
        elif zona == "ninguna":
            self.marcadas[self.accion] = set()
        elif zona in ("elegir", "cada_una"):
            self.cada_una = zona == "cada_una"
        elif zona.startswith("nivel_"):
            self.nivel = zona[6:]
        elif zona == "ver_clave":
            self.ver_clave = not self.ver_clave
            for campo in self.campos:
                campo.setEchoMode(QLineEdit.Normal if self.ver_clave else QLineEdit.Password)
        elif zona.startswith("pagina_"):
            self.tocar_pagina(int(zona.split("_")[1]))
        elif zona.startswith(("subir_", "bajar_")):
            i = int(zona.split("_")[1])
            j = i - 1 if zona.startswith("subir_") else i + 1
            self.archivos[i], self.archivos[j] = self.archivos[j], self.archivos[i]
        elif zona.startswith("quitar_"):
            del self.archivos[int(zona.split("_")[1])]
            self.al_cambiar_archivos()
        elif zona in ("agregar", "agregar_vista"):
            QTimer.singleShot(0, self.brooh.elegir_archivos)      # Brooh nos los manda de regreso con agregar()
        elif zona == "otro":
            self.archivos, self.paso = [], "editar"
            self.al_cambiar_archivos()
            QTimer.singleShot(0, self.brooh.elegir_archivos)
        elif zona == "seguir" and self.creados:
            self.archivos, self.paso = [self.creados[0]], "editar"
            self.al_cambiar_archivos()
        elif zona == "unir":
            self.brooh.config["unir_pdf"] = not self.brooh.config["unir_pdf"]
            guardar_config(self.brooh.config)
        elif zona == "carpeta":
            QTimer.singleShot(0, self.brooh.elegir_carpeta)
        elif zona == "carpeta_original":
            self.brooh.config["carpeta_pdf"] = None
            guardar_config(self.brooh.config)
        elif zona == "abrir_carpeta" and self.creados:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.creados[0].parent)))
        elif zona == "abrir_archivo" and self.creados:
            destino = self.creados[0] if len(self.creados) == 1 else self.creados[0].parent
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(destino)))
        elif zona == "principal" and self.se_puede_empezar() and not self.trabajando():
            self.empezar()

    def tocar_pagina(self, pagina):
        """Elegir o soltar una página. Con Shift elige todas las de en medio. Firmar: pone la firma ahí."""
        if self.accion == "firma":
            self.volver_a_editar()
            self.colocar_firma(pagina, self.ultimo_clic)
            return
        if self.accion not in SE_ELIGEN_PAGINAS:
            return
        self.volver_a_editar()
        marcadas = self.marcadas[self.accion]
        if self.con_shift and self.ultima_tocada is not None:
            desde, hasta = sorted((self.ultima_tocada, pagina))
            marcadas |= set(range(desde, hasta + 1))
        else:
            marcadas ^= {pagina}                              # ^= : si estaba la quita, si no la agrega
        self.ultima_tocada = pagina

    def volver_a_editar(self):
        """Después de '¡Listo!', tocar algo empieza de nuevo sobre el archivo que tienes (sin lo de antes)."""
        if self.paso in ("listo", "error"):
            if self.paso == "listo":
                self.limpiar_cambios()
            self.paso = "editar"
            self.ms_vista = 0

    # ==================================================
    #  8.6 Hacer el trabajo
    # ==================================================
    def empezar(self):
        if self.modo == "un_pdf":
            pdf = self.archivos[0]
            carpeta = self.brooh.carpeta_de_salida(pdf)
            elegidas = self.elegidas()
            trabajos = {
                "rotar": ("Girando", rotar_pdf, pdf, self.paginas_giradas(), carpeta),
                "dividir": ("Separando" if self.cada_una else "Sacando", dividir_pdf, pdf,
                            "" if self.cada_una else texto_de_paginas(elegidas), carpeta),
                "quitar": ("Quitando", quitar_paginas, pdf, set(elegidas), carpeta),
                "ordenar": ("Ordenando", ordenar_paginas, pdf, list(self.orden), carpeta),
                "ligero": ("Aligerando", aligerar_pdf, pdf, self.nivel, carpeta),
                "firma": ("Firmando", firmar_pdf, pdf, self.guardar_imagen_firma(), *self.lugar_para_pdf(), carpeta),
                "imagenes": ("Creando imagen", pdf_a_imagenes, pdf, carpeta),
                "contrasena": ("Quitando la contraseña" if self.protegido else "Protegiendo", cambiar_contrasena,
                               pdf, self.campos[0].text(), carpeta),
            }
            trabajo = trabajos[self.accion]
        else:
            if self.hilo_vista is not None and self.hilo_vista.isRunning():    # termina la vista previa y sigue solo
                self.empezar_al_terminar_vista = True
                self.paso, self.texto_trabajo = "trabajando", "Convirtiendo"
                self.en_trabajo, self.avance_visual, self.resultado_pendiente = self.que_se_trabaja(), 0.0, None
                self.progreso = (1, max(1, len(self.archivos)))
                return
            trabajo = ("Uniendo" if self.modo == "unir_pdfs" else "Convirtiendo", convertir_varios,
                       list(self.archivos), self.carpeta_destino(), self.unir(), self.ya_convertidos())
        texto, funcion, *argumentos = trabajo
        registro.info("Ventanilla, empiezo: %s", texto)
        self.paso, self.texto_trabajo = "trabajando", texto
        self.en_trabajo = self.que_se_trabaja()
        self.avance_visual, self.resultado_pendiente = 0.0, None
        self.progreso = (1, max(1, self.paginas if self.modo == "un_pdf" else len(self.archivos)))
        self.nombre_actual = self.archivos[0].name
        self.hilo = HiloTrabajo(funcion, *argumentos)
        self.hilo.avanzo.connect(self.al_avanzar)
        self.hilo.termino.connect(self.al_terminar)
        self.hilo.start()

    def guardar_imagen_firma(self):
        """La firma se guarda como PNG temporal para dársela al hilo de trabajo."""
        if self.accion != "firma" or self.firma_imagen() is None:
            return None
        ruta = Path(tempfile.gettempdir()) / "brooh_firma.png"
        self.firma_imagen().save(str(ruta))
        return ruta

    def lugar_para_pdf(self):
        if self.lugar_firma() is None:
            return 0, (0, 0, 0, 0)
        pagina, lugar = self.lugar_firma()
        return pagina, (lugar.left(), lugar.top(), lugar.width(), lugar.height())

    def que_se_trabaja(self):
        """Las páginas (o archivos) que la vista va a ir marcando mientras trabaja."""
        if self.modo != "un_pdf":
            return list(range(len(self.archivos)))
        if self.accion == "rotar":
            return sorted(self.paginas_giradas())
        if self.accion in ("quitar",) or (self.accion == "dividir" and not self.cada_una):
            return sorted(self.elegidas())
        if self.accion == "ordenar":
            return list(self.orden)
        if self.accion == "firma" and self.firma_lugar:
            return [self.firma_lugar[0]]
        return list(range(self.paginas))

    def al_avanzar(self, nombre, numero, total):
        self.nombre_actual, self.progreso = nombre, (numero, total)

    def al_terminar(self, creados, errores):
        """El hilo terminó. Si salió bien, esperamos a que la vista marque todas las páginas (da confianza)."""
        if creados and not errores:
            self.resultado_pendiente = (creados, errores)
        else:
            self.terminar_trabajo(creados, errores)

    def avanzar_vista(self, segundos):
        total = len(self.en_trabajo)
        if self.resultado_pendiente is not None:
            meta = total
        else:
            actual, de = self.progreso
            meta = total * (actual - 1) / max(de, 1)
        velocidad = max(1 / SEGUNDOS_POR_PAGINA, total / SEGUNDOS_MAXIMOS_VISTA)
        self.avance_visual = min(meta, self.avance_visual + velocidad * segundos)
        if self.resultado_pendiente is not None and self.avance_visual >= total:
            creados, errores = self.resultado_pendiente
            self.resultado_pendiente = None
            self.terminar_trabajo(creados, errores)

    def estado_en_trabajo(self, i):
        """Mientras trabaja: 'listo', 'ahora', 'espera' o None (esa página no se toca)."""
        if i not in self.en_trabajo:
            return None
        posicion = self.en_trabajo.index(i)
        hechas = int(self.avance_visual)
        return "listo" if posicion < hechas else ("ahora" if posicion == hechas else "espera")

    def terminar_trabajo(self, creados, errores):
        self.creados = creados
        self.documento_resultado = None
        if creados and not errores:
            self.paso = "listo"
            self.mensaje = creados[0].name if len(creados) == 1 else f"{len(creados)} archivos en «{creados[0].parent.name}»"
            if self.modo == "un_pdf" and self.accion == "ligero":
                antes, despues = self.peso, creados[0].stat().st_size
                self.mensaje = f"Pesaba {tamano_legible(antes)} → ahora {tamano_legible(despues)} (−{100 - despues * 100 // max(antes, 1)}%)"
            protegido_nuevo = self.modo == "un_pdf" and self.accion == "contrasena" and not self.protegido
            if len(creados) == 1 and creados[0].suffix.lower() == ".pdf" and not protegido_nuevo:
                self.documento_resultado = self.abrir_pdf(creados[0])
        else:
            self.paso = "error"
            self.mensaje = (f"{len(creados)} listos, {len(errores)} con error" if creados
                            else (errores[0] if errores else "No se pudo"))
            self.ms_curioso = 0
        if creados:
            self.brooh.carpeta_ultimo_pdf = creados[0].parent
        self.ms_listo = self.ms_vista = 0
        self.desplazamiento = 0
        registro.info("Ventanilla, terminé: %d creados, %d errores", len(creados), len(errores))

    def estado_archivo(self, i):
        """En la lista de archivos: 'espera', 'ahora', 'listo' o 'error'."""
        if self.paso == "trabajando":
            return self.estado_en_trabajo(i) or "espera"
        if self.paso == "listo":
            return "listo"
        if self.paso == "error":
            return "error"
        return "espera"

    # ==================================================
    #  8.7 Ventana: mostrar, cerrar, maximizar, mover y estirar
    # ==================================================
    def mostrar(self):
        if self.isMinimized():
            self.showNormal()
        self.raise_()
        self.activateWindow()

    def alternar_maximizar(self):
        if self.maximizada:
            self.maximizada = False
            self.setGeometry(self.geometria_normal)
        else:
            self.geometria_normal = self.geometry()
            self.maximizada = True
            self.setGeometry((self.screen() or QGuiApplication.primaryScreen()).availableGeometry())

    def maximizar_desde_windows(self):
        normal = self.normalGeometry()                # el tamaño de antes (para cuando la restaures)
        self.setWindowState(Qt.WindowNoState)
        if not self.maximizada:
            if normal.isValid() and normal.width() > 0:
                self.geometria_normal = normal
            self.maximizada = True
            self.setGeometry((self.screen() or QGuiApplication.primaryScreen()).availableGeometry())

    def cerrar(self):
        if self.trabajando():
            self.aviso, self.ms_aviso = "Espera, todavía estoy trabajando…", 2000
            return
        if self.isMinimized():
            self.showNormal()
        self.cerrando = True
        for campo in self.campos:
            campo.hide()

    def terminar_de_cerrar(self):
        self.cerrada = True
        self.reloj.stop()
        registro.info("Ventanilla cerrada")
        self.brooh.al_cerrar_ventanilla()
        self.close()

    def closeEvent(self, evento):
        if self.cerrada:
            super().closeEvent(evento)
            return
        evento.ignore()                               # Alt+F4 o cerrar desde la barra de tareas: con animación
        self.cerrar()

    def changeEvent(self, evento):
        """Minimizada: Brooh vuelve a aparecer arriba (para que no parezca que se cerró).
        Si Windows la maximiza por su cuenta (arrastrarla arriba o Win + ↑), usamos nuestro maximizar."""
        if evento.type() == QEvent.WindowStateChange and not self.cerrada and self.windowState() & Qt.WindowMaximized:
            QTimer.singleShot(0, self.maximizar_desde_windows)
        if evento.type() == QEvent.WindowStateChange and not self.cerrada:
            if self.isMinimized():
                self.brooh.reaparecer()
            elif not self.cerrando:
                self.brooh.esconderse()
        super().changeEvent(evento)

    def bordes_en(self, punto):
        """Qué bordes toca el mouse (para estirar la ventanilla)."""
        if self.maximizada:
            return None
        c, m = self.tarjeta(), BORDE_PARA_ESTIRAR
        x, y = punto.x(), punto.y()
        if not c.adjusted(-m, -m, m, m).contains(punto) or c.adjusted(m, m, -m, -m).contains(punto):
            return None
        bordes = []
        if x < c.left() + m:
            bordes.append(Qt.LeftEdge)
        if x > c.right() - m:
            bordes.append(Qt.RightEdge)
        if y < c.top() + m:
            bordes.append(Qt.TopEdge)
        if y > c.bottom() - m:
            bordes.append(Qt.BottomEdge)
        if not bordes:
            return None
        juntos = bordes[0]
        for borde in bordes[1:]:
            juntos = juntos | borde
        return juntos

    def cursor_para(self, bordes):
        izquierda_o_derecha = bool(bordes & (Qt.LeftEdge | Qt.RightEdge))
        arriba_o_abajo = bool(bordes & (Qt.TopEdge | Qt.BottomEdge))
        if izquierda_o_derecha and arriba_o_abajo:
            diagonal = bordes in (Qt.LeftEdge | Qt.TopEdge, Qt.RightEdge | Qt.BottomEdge)
            return Qt.SizeFDiagCursor if diagonal else Qt.SizeBDiagCursor
        return Qt.SizeHorCursor if izquierda_o_derecha else Qt.SizeVerCursor

    def en_encabezado(self, punto):
        c = self.tarjeta()
        return c.contains(punto) and punto.y() < c.top() + ENCABEZADO_ALTO

    def mouseMoveEvent(self, evento):
        punto = evento.position()
        self.ms_quieto = 0
        if self.dibujando:                                # firmar: dibujando en el cuadro blanco
            cuadro = next((r for t, _, r, _ in self.elementos() if t == "firma_pad"), None)
            if cuadro is not None and self.firma_trazos:
                self.firma_trazos[-1].append(QPointF(limitar((punto.x() - cuadro.left()) / cuadro.width(), 0, 1),
                                                     limitar((punto.y() - cuadro.top()) / cuadro.height(), 0, 1)))
            return
        if self.firma_arrastre is not None:               # firmar: moviendo o estirando la firma
            self.mover_firma(punto)
            return
        if self.arrastre is not None:                     # ordenar: llevando una página
            self.arrastre["punto"] = punto
            if not self.arrastre["empezo"] and (punto - self.arrastre["inicio"]).manhattanLength() > 6:
                self.arrastre["empezo"] = True
            if self.arrastre["empezo"]:
                self.arrastre["hacia"] = self.lugar_mas_cercano(punto)
                self.setCursor(Qt.ClosedHandCursor)
            return
        bordes = self.bordes_en(punto)
        zona = None if bordes else self.zona_en(punto)
        if zona != self.zona_bajo_mouse:
            self.ms_encima = 0
        self.zona_bajo_mouse = zona
        if bordes:
            self.setCursor(self.cursor_para(bordes))
        elif zona == "firma_esquina":
            self.setCursor(Qt.SizeFDiagCursor)
        elif zona == "firma_objeto" or (zona and zona.startswith("pagina_") and self.accion == "ordenar"):
            self.setCursor(Qt.OpenHandCursor)
        elif zona == "firma_pad":
            self.setCursor(Qt.CrossCursor)
        else:
            self.setCursor(Qt.PointingHandCursor if zona else Qt.ArrowCursor)

    def mover_firma(self, punto):
        pagina, inicial = self.firma_arrastre["lugar"]
        rect = next((r for p, r in self.paginas_en_vista() if p == pagina), None)
        if rect is None:
            return
        dx = (punto.x() - self.firma_arrastre["inicio"].x()) / rect.width()
        dy = (punto.y() - self.firma_arrastre["inicio"].y()) / rect.height()
        nuevo = QRectF(inicial)
        if self.firma_arrastre["tipo"] == "esquina":       # estirar sin deformar (misma proporción)
            ancho = limitar(inicial.width() + dx, 0.05, 1 - inicial.left())
            alto = ancho * inicial.height() / inicial.width()
            if inicial.top() + alto > 1:
                alto = 1 - inicial.top()
                ancho = alto * inicial.width() / inicial.height()
            nuevo.setSize(QSizeF(ancho, alto))
        else:
            nuevo.moveTo(limitar(inicial.left() + dx, 0, 1 - inicial.width()), limitar(inicial.top() + dy, 0, 1 - inicial.height()))
        self.firma_lugar = (pagina, nuevo)

    def lugar_mas_cercano(self, punto):
        lugares = self.lugares(self.area_paginas(), self.paginas, self.documento)
        return min(lugares, key=lambda lugar: (lugar[1].center() - punto).manhattanLength())[0]

    def mousePressEvent(self, evento):
        if evento.button() != Qt.LeftButton:
            return
        punto = evento.position()
        bordes = self.bordes_en(punto)
        if bordes:
            self.windowHandle().startSystemResize(bordes)
            return
        self.zona_presionada = self.zona_en(punto)
        if self.zona_presionada == "firma_pad":                 # empezar un trazo de la firma
            self.dibujando = True
            self.firma_trazos.append([])
            self.volver_a_editar()
            self.mouseMoveEvent(evento)
            return
        if self.zona_presionada in ("firma_objeto", "firma_esquina"):
            self.firma_arrastre = dict(tipo="esquina" if self.zona_presionada == "firma_esquina" else "mover",
                                       inicio=punto, lugar=(self.lugar_firma()[0], QRectF(self.lugar_firma()[1])))
            self.setCursor(Qt.ClosedHandCursor if self.zona_presionada == "firma_objeto" else Qt.SizeFDiagCursor)
            return
        if self.zona_presionada and self.zona_presionada.startswith("pagina_") and self.accion == "ordenar":
            pagina = int(self.zona_presionada.split("_")[1])
            self.arrastre = dict(pagina=pagina, inicio=punto, punto=punto, empezo=False, hacia=self.orden.index(pagina))
            self.volver_a_editar()
            return
        if self.zona_presionada is None and self.en_encabezado(punto):
            if self.maximizada:                        # al arrastrar una ventanilla maximizada, se restaura
                proporcion = punto.x() / max(1, self.width())
                self.maximizada = False
                global_ = evento.globalPosition()
                normal = self.geometria_normal
                self.setGeometry(int(global_.x() - normal.width() * proporcion), int(global_.y() - VENTANILLA_SOMBRA - 20),
                                normal.width(), normal.height())
            self.windowHandle().startSystemMove()

    def mouseReleaseEvent(self, evento):
        if self.dibujando or self.firma_arrastre is not None:
            self.dibujando, self.firma_arrastre, self.zona_presionada = False, None, None
            return
        self.ultimo_clic = evento.position()
        if self.arrastre is not None:
            if self.arrastre["empezo"]:
                self.orden = self.orden_en_vista()
            self.arrastre = None
            self.zona_presionada = None
            self.setCursor(Qt.OpenHandCursor)
            return
        zona = self.zona_en(evento.position())
        self.con_shift = bool(evento.modifiers() & Qt.ShiftModifier)
        if zona and zona == self.zona_presionada:
            self.accion_zona(zona)
        self.con_shift = False
        self.zona_presionada = None

    def mouseDoubleClickEvent(self, evento):
        if self.en_encabezado(evento.position()) and self.zona_en(evento.position()) is None:
            self.alternar_maximizar()

    def leaveEvent(self, evento):
        self.zona_bajo_mouse = None

    def wheelEvent(self, evento):
        """Rueda: bajar/subir. Shift + rueda: de lado. Ctrl + rueda: zoom por pasos (lo de bajo el mouse se queda quieto)."""
        if not self.rect_vista().contains(evento.position()):
            return
        self.menu_zoom = False
        delta = evento.angleDelta().y() or evento.angleDelta().x()
        if evento.modifiers() & Qt.ControlModifier:
            self.rueda_acumulada += delta
            pasos = int(self.rueda_acumulada / 120)
            if pasos:
                self.rueda_acumulada -= pasos * 120
                nuevo = self.zoom_real()
                for _ in range(abs(pasos)):                # varios pasos de la rueda de golpe
                    nuevo = self.zoom_siguiente(1 if pasos > 0 else -1, nuevo)
                self.cambiar_zoom(nuevo, evento.position())
            return
        self.ancla_zoom = None
        if self.vista == "lectura" and self.zooms["lectura"] == ZOOM_TODA and not evento.modifiers() & Qt.ShiftModifier:
            self.rueda_paginas += delta                    # hoja completa: la rueda pasa de hoja en hoja
            pasos = int(self.rueda_paginas / 120)
            if pasos:
                self.rueda_paginas -= pasos * 120
                self.ir_a_pagina(self.pagina_actual() - pasos)
            return
        paso = -90 if delta > 0 else 90
        if evento.modifiers() & Qt.ShiftModifier or evento.angleDelta().y() == 0:
            self.desplazamiento_x += paso
        else:
            self.desplazamiento += paso
        self.limitar_desplazamiento()

    def pagina_actual(self):
        """La posición de la hoja que está en medio de la vista."""
        que, fuente, cantidad = self.lo_que_se_ve()
        cantidad = cantidad if que == "paginas" else len(fuente)
        area = self.area_paginas()
        lugares = self.lugares(area, cantidad, fuente, desplazado=False)
        if not lugares:
            return 0
        medio = area.center().y() + self.desplazamiento
        return min(lugares, key=lambda lugar: abs(lugar[1].center().y() - medio))[0]

    def ir_a_pagina(self, posicion):
        """Lleva la vista (suave) a esa hoja, centrada."""
        que, fuente, cantidad = self.lo_que_se_ve()
        cantidad = cantidad if que == "paginas" else len(fuente)
        area = self.area_paginas()
        lugares = self.lugares(area, cantidad, fuente, desplazado=False)
        if not lugares:
            return
        rect = lugares[int(limitar(posicion, 0, len(lugares) - 1))][1]
        self.desplazamiento = rect.center().y() - area.center().y()
        self.limitar_desplazamiento()

    def keyPressEvent(self, evento):
        """Esc: primero cierra el menú o cancela lo que estás haciendo; si no hay nada, cierra.
        Ctrl + / Ctrl - : zoom por pasos.  Ctrl 0: 100%."""
        if evento.modifiers() & Qt.ControlModifier and evento.key() in (Qt.Key_Plus, Qt.Key_Equal, Qt.Key_Minus, Qt.Key_0):
            if evento.key() == Qt.Key_0:
                self.cambiar_zoom(1.0)
            else:
                self.cambiar_zoom(self.zoom_siguiente(-1 if evento.key() == Qt.Key_Minus else 1))
            return
        if evento.key() == Qt.Key_V and evento.modifiers() & Qt.ControlModifier and self.accion == "firma" \
                and not self.campo_firma.hasFocus():
            self.pegar_firma()
            return
        if self.vista == "lectura" and evento.key() in (Qt.Key_Down, Qt.Key_PageDown, Qt.Key_Space, Qt.Key_Up,
                                                        Qt.Key_PageUp, Qt.Key_Home, Qt.Key_End) and not self.campo_firma.hasFocus():
            saltos = {Qt.Key_Down: 1, Qt.Key_PageDown: 1, Qt.Key_Space: 1, Qt.Key_Up: -1, Qt.Key_PageUp: -1}
            if evento.key() == Qt.Key_Home:
                self.ir_a_pagina(0)
            elif evento.key() == Qt.Key_End:
                self.ir_a_pagina(10 ** 6)
            else:
                self.ir_a_pagina(self.pagina_actual() + saltos[evento.key()])
            return
        if evento.key() != Qt.Key_Escape:
            return super().keyPressEvent(evento)
        if self.menu_zoom:
            self.menu_zoom = False
        elif self.arrastre is not None:
            self.arrastre = None
        elif self.accion in SE_ELIGEN_PAGINAS and self.elegidas():
            self.marcadas[self.accion] = set()
        else:
            self.cerrar()

    def dragEnterEvent(self, evento):
        if evento.mimeData().hasUrls() and not self.trabajando():
            evento.acceptProposedAction()
            self.arrastrando_archivos = True

    def dragLeaveEvent(self, evento):
        self.arrastrando_archivos = False

    def dropEvent(self, evento):
        self.arrastrando_archivos = False
        archivos = self.brooh.archivos_validos(evento.mimeData())
        if archivos:
            evento.acceptProposedAction()
            self.agregar(archivos)
        else:
            self.aviso, self.ms_aviso = "Ese tipo de archivo no lo puedo usar", 2500
            self.ms_curioso = 0

    # ==================================================
    #  8.8 Animación y cara de Brooh
    # ==================================================
    def paso_de_animacion(self):
        if self.cerrada:                              # ya se cerró: no hay nada que animar
            return
        segundos = MS_POR_PASO / 1000
        self.tiempo += segundos
        self.dibujadas_en_este_paso = 0
        if self.paso == "trabajando":
            self.avanzar_vista(segundos)
        if self.cerrando:
            self.crece = max(0.0, self.crece - MS_POR_PASO / 300)
            if self.crece == 0:
                self.terminar_de_cerrar()
                return
        else:
            self.crece = min(1.0, self.crece + MS_POR_PASO / 450)
        for nombre in ("ms_vista", "ms_listo", "ms_encima", "ms_quieto"):
            setattr(self, nombre, getattr(self, nombre) + MS_POR_PASO)
        self.ms_aviso = max(0, self.ms_aviso - MS_POR_PASO)
        self.ms_curioso = max(0, self.ms_curioso - MS_POR_PASO)
        # Girar: resorte para que cada página gire con un rebote
        for i in set(self.angulos) | set(self.angulos_mostrados):
            meta, actual = self.angulos.get(i, 0), self.angulos_mostrados.get(i, 0.0)
            velocidad = (self.velocidades.get(i, 0.0) + (meta - actual) * 0.12) * 0.74
            self.velocidades[i], self.angulos_mostrados[i] = velocidad, actual + velocidad
        # Zoom: el que se ve se acerca suave al elegido (y lo de bajo el mouse se queda quieto)
        meta = self.zoom_real()
        self.zoom_visto += (meta - self.zoom_visto) * 0.25
        if abs(meta - self.zoom_visto) < 0.002:
            self.zoom_visto = meta
        if self.ancla_zoom is not None:
            self.seguir_ancla()
            if self.zoom_visto == meta:
                self.ancla_zoom = None
        self.limitar_desplazamiento()
        self.desplazamiento_mostrado += (self.desplazamiento - self.desplazamiento_mostrado) * 0.25
        self.desplazamiento_x_mostrado += (self.desplazamiento_x - self.desplazamiento_x_mostrado) * 0.25
        self.colocar_campos()
        self.update()

    def colocar_campos(self):
        """Los campos de contraseña son de verdad (QLineEdit): se ponen donde dice elementos()."""
        if self.tema_de_campos != COLOR_LUZ.name() + COLOR_BOTON.name():
            self.tema_de_campos = COLOR_LUZ.name() + COLOR_BOTON.name()
            for campo in self.campos:
                campo.setStyleSheet(
                    f"QLineEdit {{ background: {COLOR_BOTON.name()}; color: {COLOR_TEXTO.name()};"
                    f" border: 1px solid {COLOR_LINEA.name()}; border-radius: 9px; padding: 0 12px; font: 12pt 'Segoe UI'; }}"
                    f" QLineEdit:focus {{ border: 1.5px solid {COLOR_LUZ.name()}; }}")
        visibles = {}
        if self.crece >= 1 and not self.cerrando and self.modo == "un_pdf" and self.accion == "contrasena" \
                and self.paso in ("editar", "error"):
            visibles = {datos["indice"]: rect for tipo, _, rect, datos in self.elementos() if tipo == "campo"}
        for i, campo in enumerate(self.campos):
            if i in visibles:
                campo.setGeometry(visibles[i].toRect())
                campo.show()
            else:
                campo.hide()
        self.campo_firma.setStyleSheet(self.campos[0].styleSheet())
        lugar = None
        if self.crece >= 1 and not self.cerrando and self.modo == "un_pdf" and self.accion == "firma" \
                and self.firma_modo == "escribir" and self.paso in ("editar", "error", "listo"):
            lugar = next((r for t, _, r, _ in self.elementos() if t == "campo_firma"), None)
        if lugar is not None:
            self.campo_firma.setGeometry(lugar.toRect())
            self.campo_firma.show()
        else:
            self.campo_firma.hide()

    def apertura_ojos(self):
        return 0.12 if (self.tiempo % 4.2) > 4.05 else 1.0

    def expresion(self):
        """La cara de Brooh según lo que pasa."""
        if self.paso == "error" and self.ms_listo < 1500 or self.ms_aviso and not self.ms_curioso:
            return "sorprendido"
        if self.paso == "trabajando":
            return "concentrado"
        if self.ms_curioso:
            return "curioso"
        if self.ms_quieto > SEGUNDOS_PARA_SUENO * 1000:
            return "sueno"
        return "normal"

    def mirada(self):
        if self.paso == "trabajando":
            return (3.0, 3.0)                          # mira la vista, donde está pasando todo
        giro = max(self.velocidades.values(), key=abs, default=0.0)
        if self.accion == "rotar" and abs(giro) > 0.3:
            return (limitar(giro, -4, 4), 0.0)
        mouse = self.mapFromGlobal(QCursor.pos())
        ojos = self.posicion_ojos()
        return (limitar((mouse.x() - ojos.x()) / 200, -1, 1) * 3, limitar((mouse.y() - ojos.y()) / 200, -1, 1) * 2)

    def posicion_ojos(self):
        c = self.tarjeta()
        return QPointF(c.left() + 42, c.top() + 34)

    # ==================================================
    #  8.9 Dibujo
    # ==================================================
    def paintEvent(self, evento):
        self.inicio_dibujo = time.perf_counter()
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
        tarjeta = self.tarjeta()
        k = suave(self.crece)
        desde = self.desde.translated(-self.x(), -self.y())
        rect = QRectF(mezclar(desde.left(), tarjeta.left(), k), mezclar(desde.top(), tarjeta.top(), k),
                    mezclar(desde.width(), tarjeta.width(), k), mezclar(desde.height(), tarjeta.height(), k))
        radio = mezclar(22, 0 if self.maximizada else VENTANILLA_RADIO, k)
        forma = self.forma_tarjeta(rect, radio)

        # Sombra, fondo y textura de vidrio (es Brooh: el mismo vidrio que su pantalla)
        pintor.setPen(Qt.NoPen)
        if not self.maximizada:
            for i in range(VENTANILLA_SOMBRA // 2, 0, -1):
                pintor.setBrush(QColor(0, 0, 0, int(10 * k)))
                pintor.drawRoundedRect(rect.adjusted(-i, -i + 5, i, i + 5), radio + i, radio + i)
        degradado = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        degradado.setColorAt(0, COLOR_VENTANILLA_FONDO.lighter(112))
        degradado.setColorAt(1, COLOR_VENTANILLA_FONDO)
        pintor.setBrush(degradado)
        pintor.drawPath(forma)
        ojos_chicos = self.posicion_ojos()
        centro_ojos = QPointF(mezclar(rect.center().x(), ojos_chicos.x(), k), mezclar(rect.top() + 64, ojos_chicos.y(), k))
        pintar_vidrio(pintor, forma, rect, self.tiempo, centro_ojos)
        pintor.setBrush(Qt.NoBrush)
        pintor.setPen(QPen(QColor(255, 255, 255, 20), 1.2))
        pintor.drawPath(forma.translated(0, 1))
        pintor.setPen(QPen(COLOR_BARRA_BORDE, 1))
        pintor.drawPath(forma)

        # Los ojos de Brooh: empiezan grandes en el centro y se van al encabezado
        pintar_ojos(pintor, centro_ojos, mezclar(18, 11, k), mezclar(26, 16, k), self.apertura_ojos(),
                    self.mirada(), feliz=self.paso == "listo" and self.ms_listo < 2600, expresion=self.expresion())

        contenido = limitar((k - 0.6) / 0.4, 0, 1)
        if contenido > 0:
            pintor.setOpacity(contenido)
            pintor.setClipPath(forma)
            self.pintar_encabezado(pintor)
            self.pintar_izquierda(pintor)
            self.pintar_vista(pintor)
            self.pintar_menu_zoom(pintor)
            self.pintar_nombre_de_zona(pintor)
            if self.arrastrando_archivos:
                self.pintar_soltar(pintor)
        pintor.end()

    def pintar_encabezado(self, pintor):
        c = self.tarjeta()
        if self.modo == "un_pdf":
            titulo = self.archivos[0].name
            if self.protegido:
                detalle = "PDF con contraseña  ·  no puedo ver sus páginas"
            else:
                detalle = f"{self.paginas} página{'s' if self.paginas != 1 else ''}  ·  {tamano_legible(self.peso)}"
        elif self.modo == "convertir":
            titulo, detalle = "Convertir a PDF", f"{len(self.archivos)} archivo{'s' if len(self.archivos) != 1 else ''}"
        elif self.modo == "unir_pdfs":
            titulo, detalle = "Unir PDF", f"{len(self.archivos)} archivos  ·  usa ↑ ↓ para el orden"
        else:
            titulo, detalle = "Herramientas PDF", "Dame un archivo y te muestro qué puedo hacer"
        if self.ms_aviso:
            detalle = self.aviso
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QPointF(c.left() + 72, c.top() + 31),
                        pintor.fontMetrics().elidedText(titulo, Qt.ElideMiddle, int(c.width() - 230)))
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_ROJO if self.ms_aviso else COLOR_TEXTO_SUAVE)
        pintor.drawText(QPointF(c.left() + 72, c.top() + 49), detalle)
        for nombre, centro in self.botones_ventana().items():
            encima = self.zona_bajo_mouse == nombre
            if encima:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(con_transparencia(COLOR_ROJO, 200) if nombre == "cerrar" else COLOR_BOTON_ENCIMA)
                pintor.drawEllipse(centro, 14, 14)
            color = QColor("white") if encima and nombre == "cerrar" else (COLOR_TEXTO if encima else COLOR_TEXTO_GRIS)
            lapiz = QPen(color, 1.4)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.setBrush(Qt.NoBrush)
            if nombre == "min":
                pintor.drawLine(centro + QPointF(-5, 0), centro + QPointF(5, 0))
            elif nombre == "max":
                if self.maximizada:
                    pintor.drawRect(QRectF(centro.x() - 5, centro.y() - 3, 8, 8))
                    pintor.drawPolyline([centro + QPointF(-3, -3), centro + QPointF(-3, -5), centro + QPointF(5, -5),
                                        centro + QPointF(5, 3), centro + QPointF(3, 3)])
                else:
                    pintor.drawRoundedRect(QRectF(centro.x() - 5, centro.y() - 5, 10, 10), 1.5, 1.5)
            else:
                pintor.drawLine(centro + QPointF(-4.5, -4.5), centro + QPointF(4.5, 4.5))
                pintor.drawLine(centro + QPointF(-4.5, 4.5), centro + QPointF(4.5, -4.5))
        pintor.setPen(QPen(COLOR_LINEA, 1))
        pintor.drawLine(QPointF(c.left() + 18, c.top() + ENCABEZADO_ALTO), QPointF(c.right() - 18, c.top() + ENCABEZADO_ALTO))

    def pintar_nombre_de_zona(self, pintor):
        """El nombre de lo que tienes debajo del mouse (aparece si lo dejas quieto un momento)."""
        zona = self.zona_bajo_mouse
        if not zona or self.ms_encima < MS_PARA_NOMBRE:
            return
        texto = self.nombre_de_zona(zona)
        rect = self.zonas().get(zona)
        if not texto or rect is None:
            return
        pintor.save()
        pintor.setOpacity(suave((self.ms_encima - MS_PARA_NOMBRE) / 150))
        pintor.setFont(self.fuente_chica)
        ancho = pintor.fontMetrics().horizontalAdvance(texto) + 18
        c = self.tarjeta()
        x = limitar(rect.center().x() - ancho / 2, c.left() + 8, c.right() - ancho - 8)
        y = rect.bottom() + 6 if rect.bottom() + 32 < c.bottom() else rect.top() - 30
        caja = QRectF(x, y, ancho, 24)
        pintor.setPen(QPen(COLOR_ETIQUETA_BORDE, 1))
        pintor.setBrush(COLOR_ETIQUETA_FONDO)
        pintor.drawRoundedRect(caja, 12, 12)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(caja, Qt.AlignCenter, texto)
        pintor.restore()

    def pintar_izquierda(self, pintor):
        for tipo, zona, rect, datos in self.elementos():
            encima = zona is not None and zona == self.zona_bajo_mouse
            if tipo == "etiqueta":
                pintor.setFont(self.fuente_etiqueta)
                pintor.setPen(COLOR_TEXTO_GRIS)
                pintor.drawText(rect, Qt.AlignLeft | Qt.AlignVCenter, datos["texto"])
            elif tipo == "grande":
                pintor.setFont(self.fuente_grande)
                pintor.setPen(COLOR_TEXTO)
                pintor.drawText(rect, Qt.AlignLeft | Qt.AlignVCenter, datos["texto"])
            elif tipo in ("pista", "titulo_campo"):
                pintor.setFont(self.fuente_chica)
                pintor.setPen(datos.get("color") or COLOR_TEXTO_SUAVE)
                pintor.drawText(rect, Qt.AlignLeft | Qt.AlignTop, datos["texto"])
            elif tipo == "accion":
                self.pintar_accion(pintor, rect, datos, encima)
            elif tipo == "pildora":
                pintor.setPen(Qt.NoPen)
                if datos["activo"]:
                    pintor.setBrush(con_transparencia(COLOR_LUZ, 60))
                else:
                    pintor.setBrush(COLOR_BOTON_ENCIMA if encima else COLOR_BOTON)
                pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
                pintor.setFont(self.fuente_negrita)
                pintor.setPen(COLOR_LUZ if datos["activo"] else COLOR_TEXTO)
                pintor.drawText(rect, Qt.AlignCenter, datos["texto"])
            elif tipo == "archivo":
                self.pintar_fila_archivo(pintor, rect, datos)
            elif tipo == "quitar":
                pintar_icono(pintor, "close", rect.center(), 0.9, COLOR_ROJO if encima else COLOR_TEXTO_GRIS)
            elif tipo == "flecha":
                if encima:
                    pintor.setPen(Qt.NoPen)
                    pintor.setBrush(COLOR_BOTON_ENCIMA)
                    pintor.drawEllipse(rect.center(), 11, 11)
                pintar_icono(pintor, datos["icono"], rect.center(), 0.9, COLOR_TEXTO if encima else COLOR_TEXTO_GRIS)
            elif tipo == "firma_pad":
                self.pintar_cuadro_firma(pintor, rect, encima)
            elif tipo == "firma_vista":
                pintor.setPen(QPen(COLOR_LINEA, 1, Qt.DashLine))
                pintor.setBrush(QColor(255, 255, 255))
                pintor.drawRoundedRect(rect, 9, 9)
                imagen = self.firma_imagen()
                if imagen is not None:
                    caja = rect.adjusted(10, 6, -10, -6)
                    escala = min(caja.width() / imagen.width(), caja.height() / imagen.height())
                    tam = QSizeF(imagen.width() * escala, imagen.height() * escala)
                    pintor.drawImage(QRectF(caja.center() - QPointF(tam.width() / 2, tam.height() / 2), tam), imagen)
            elif tipo == "color_firma":
                elegido = self.firma_color == datos["color"]
                pintor.setPen(QPen(COLOR_LUZ, 2) if elegido else QPen(COLOR_LINEA, 1))
                pintor.setBrush(QColor(*COLORES_FIRMA[datos["color"]]))
                pintor.drawEllipse(rect.center(), 8 if elegido else 7, 8 if elegido else 7)
            elif tipo == "ver_clave":
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_BOTON_ENCIMA if encima else COLOR_BOTON)
                pintor.drawRoundedRect(rect, 9, 9)
                pintar_icono(pintor, "ojo_no" if self.ver_clave else "ojo", rect.center(), 1.0,
                            COLOR_LUZ if self.ver_clave else COLOR_TEXTO_SUAVE)
            elif tipo == "enlace":
                pintor.setFont(self.fuente_negrita)
                pintor.setPen(COLOR_LUZ_ENCIMA if encima else COLOR_LUZ)
                alineado = Qt.AlignRight if datos.get("derecha") else Qt.AlignLeft
                pintor.drawText(rect, alineado | Qt.AlignVCenter, datos["texto"])
            elif tipo == "linea":
                pintor.setPen(QPen(COLOR_LINEA, 1))
                pintor.drawLine(rect.topLeft(), rect.topRight())
            elif tipo == "interruptor":
                pintor.setFont(self.fuente)
                pintor.setPen(COLOR_TEXTO)
                pintor.drawText(QPointF(rect.left() + 14, rect.top() + 16), datos["texto"])
                if datos["detalle"]:
                    pintor.setFont(self.fuente_chica)
                    pintor.setPen(COLOR_TEXTO_SUAVE)
                    pintor.drawText(QPointF(rect.left() + 14, rect.top() + 31), datos["detalle"])
                centro = QPointF(rect.right() - 28, rect.top() + 13)
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_LUZ if datos["encendido"] else COLOR_INTERRUPTOR_APAGADO)
                pintor.drawRoundedRect(QRectF(centro.x() - 17, centro.y() - 10, 34, 20), 10, 10)
                pintor.setBrush(COLOR_PERILLA)
                pintor.drawEllipse(QPointF(centro.x() + (7 if datos["encendido"] else -7), centro.y()), 7.5, 7.5)
            elif tipo == "carpeta":
                pintar_icono(pintor, "folder", QPointF(rect.left() + 12, rect.center().y()), 0.9, COLOR_TEXTO_SUAVE)
                pintor.setFont(self.fuente_chica)
                pintor.setPen(COLOR_TEXTO_SUAVE)
                pintor.drawText(QRectF(rect.left() + 28, rect.top(), rect.width() - 110, rect.height()), Qt.AlignLeft | Qt.AlignVCenter,
                                pintor.fontMetrics().elidedText(datos["texto"], Qt.ElideMiddle, int(rect.width() - 110)))
            elif tipo == "estado":
                self.pintar_estado(pintor, rect, datos)
            elif tipo == "boton":
                self.pintar_boton(pintor, rect, datos, encima)

    def pintar_cuadro_firma(self, pintor, rect, encima):
        """El cuadro blanco donde se firma con el mouse."""
        pintor.save()
        pintor.setPen(QPen(COLOR_LUZ if encima or self.dibujando else COLOR_LINEA, 1.5))
        pintor.setBrush(QColor(255, 255, 255))
        pintor.drawRoundedRect(rect, 10, 10)
        linea = rect.bottom() - rect.height() * 0.25
        pintor.setPen(QPen(QColor(200, 204, 212), 1, Qt.DashLine))
        pintor.drawLine(QPointF(rect.left() + 14, linea), QPointF(rect.right() - 14, linea))
        if not self.firma_trazos:
            pintor.setFont(self.fuente_chica)
            pintor.setPen(QColor(150, 155, 165))
            pintor.drawText(rect.adjusted(0, 0, 0, -rect.height() * 0.3), Qt.AlignCenter, "Firma aquí con el mouse ✍")
        lapiz = QPen(QColor(*COLORES_FIRMA[self.firma_color]), 2.2)
        lapiz.setCapStyle(Qt.RoundCap)
        lapiz.setJoinStyle(Qt.RoundJoin)
        pintor.setPen(lapiz)
        pintor.setClipRect(rect)
        for trazo in self.firma_trazos:
            if len(trazo) > 1:
                camino = QPainterPath(QPointF(rect.left() + trazo[0].x() * rect.width(), rect.top() + trazo[0].y() * rect.height()))
                for p in trazo[1:]:
                    camino.lineTo(QPointF(rect.left() + p.x() * rect.width(), rect.top() + p.y() * rect.height()))
                pintor.drawPath(camino)
        pintor.restore()

    def pintar_firma_en_pagina(self, pintor, area):
        """La firma encima de su página, con su marco para moverla y la esquina para el tamaño."""
        if self.accion != "firma" or self.modo != "un_pdf" or (self.paso == "listo" and self.creados):
            return
        rect = self.rect_firma_en_vista()
        imagen = self.firma_imagen()
        if rect is None or imagen is None:
            return
        pintor.save()
        pintor.setClipRect(area.adjusted(-4, -4, 4, 4), Qt.IntersectClip)
        pintor.drawImage(rect, imagen)
        if self.paso == "editar":
            encima = self.zona_bajo_mouse in ("firma_objeto", "firma_esquina") or self.firma_arrastre is not None
            pintor.setPen(QPen(COLOR_LUZ, 1.5 if encima else 1, Qt.DashLine))
            pintor.setBrush(con_transparencia(COLOR_LUZ, 22 if encima else 0))
            pintor.drawRoundedRect(rect.adjusted(-4, -4, 4, 4), 6, 6)
            pintor.setPen(QPen(QColor("white"), 1.5))
            pintor.setBrush(COLOR_LUZ)
            pintor.drawEllipse(QPointF(rect.right() + 4, rect.bottom() + 4), 6, 6)
        pintor.restore()

    def pintar_accion(self, pintor, rect, datos, encima):
        pintor.save()
        if datos["bloqueada"]:
            pintor.setOpacity(pintor.opacity() * 0.35)
        if datos["activa"] or encima:
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(con_transparencia(COLOR_LUZ, 40) if datos["activa"] else COLOR_BOTON)
            pintor.drawRoundedRect(rect, 10, 10)
        if datos["activa"]:
            pintor.setBrush(COLOR_LUZ)
            pintor.drawRoundedRect(QRectF(rect.left(), rect.top() + 10, 3, rect.height() - 20), 1.5, 1.5)
        icono_y = rect.top() + 17
        pintar_icono(pintor, datos["icono"], QPointF(rect.left() + 22, icono_y), 1.0,
                    COLOR_LUZ if datos["activa"] else COLOR_TEXTO_SUAVE)
        pintor.setFont(self.fuente_negrita if datos["activa"] else self.fuente)
        pintor.setPen(COLOR_TEXTO if datos["activa"] or encima else COLOR_TEXTO_SUAVE)
        pintor.drawText(QPointF(rect.left() + 42, rect.top() + 21), datos["nombre"])
        if datos["activa"]:
            pintor.setFont(self.fuente_chica)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QPointF(rect.left() + 42, rect.top() + 38),
                            pintor.fontMetrics().elidedText(datos["descripcion"], Qt.ElideRight, int(rect.width() - 48)))
        pintor.restore()

    def pintar_insignia(self, pintor, rect, tipo):
        letras, color = INSIGNIAS.get(tipo, ("?", (120, 120, 130)))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(*color))
        pintor.drawRoundedRect(rect, 5, 5)
        pintor.setFont(self.fuente_etiqueta)
        pintor.setPen(QColor("white"))
        pintor.drawText(rect, Qt.AlignCenter, letras)

    def pintar_fila_archivo(self, pintor, rect, datos):
        estado = self.estado_archivo(datos["indice"])
        if estado == "ahora":
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(con_transparencia(COLOR_LUZ, 30))
            pintor.drawRoundedRect(rect, 10, 10)
        x = rect.left() + 8
        if datos["numero"]:
            pintor.setFont(self.fuente_etiqueta)
            pintor.setPen(COLOR_TEXTO_GRIS)
            pintor.drawText(QRectF(x - 4, rect.top(), 14, rect.height()), Qt.AlignCenter, str(datos["indice"] + 1))
            x += 14
        self.pintar_insignia(pintor, QRectF(x, rect.top() + 8, 30, 20), tipo_de_archivo(datos["ruta"]))
        derecha_libre = datos["espacio_derecha"] + 6
        pintor.setFont(self.fuente)
        pintor.setPen(COLOR_TEXTO)
        ancho = int(rect.right() - derecha_libre - (x + 40))
        pintor.drawText(QRectF(x + 40, rect.top(), ancho, rect.height()), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(datos["ruta"].name, Qt.ElideMiddle, ancho))
        derecha = QPointF(rect.right() - 16, rect.center().y())
        if estado == "listo":
            lapiz = QPen(COLOR_VERDE, 2)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawLine(derecha + QPointF(-5, 0), derecha + QPointF(-1, 4))
            pintor.drawLine(derecha + QPointF(-1, 4), derecha + QPointF(5, -4))
        elif estado == "ahora":
            lapiz = QPen(COLOR_LUZ, 2)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.setBrush(Qt.NoBrush)
            pintor.drawArc(QRectF(derecha.x() - 7, derecha.y() - 7, 14, 14), int(-self.tiempo * 360 * 16) % (360 * 16), 260 * 16)
        elif estado == "error":
            pintar_icono(pintor, "close", derecha, 0.8, COLOR_ROJO)

    def pintar_estado(self, pintor, rect, datos):
        color = COLOR_VERDE if datos["bien"] else COLOR_ROJO
        pop = suave(self.ms_listo / 350) if datos["bien"] else 1.0
        marca = QPointF(rect.left() + 16, rect.top() + 18)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(color, 50))
        pintor.drawEllipse(marca, 14 * pop, 14 * pop)
        lapiz = QPen(color, 2.4)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        if datos["bien"]:
            pintor.drawLine(marca + QPointF(-6, 0), marca + QPointF(-2, 4))
            pintor.drawLine(marca + QPointF(-2, 4), marca + QPointF(6, -5))
        else:
            pintor.drawLine(marca + QPointF(-5, -5), marca + QPointF(5, 5))
            pintor.drawLine(marca + QPointF(-5, 5), marca + QPointF(5, -5))
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QPointF(rect.left() + 40, rect.top() + 14), datos["titulo"])
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QPointF(rect.left() + 40, rect.top() + 30),
                        pintor.fontMetrics().elidedText(datos["detalle"], Qt.ElideMiddle, int(rect.width() - 44)))

    def pintar_boton(self, pintor, rect, datos, encima):
        pintor.save()
        pintor.setOpacity(pintor.opacity() * (1.0 if datos["habilitado"] else 0.4))
        pintor.setPen(Qt.NoPen)
        if datos["principal"]:
            pintor.setBrush(COLOR_LUZ_ENCIMA if encima else COLOR_LUZ)
        else:
            pintor.setBrush(COLOR_BOTON_ENCIMA if encima else COLOR_BOTON)
        pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
        if "progreso" in datos:                        # trabajando: el botón se llena como barra
            forma = QPainterPath()
            forma.addRoundedRect(rect, rect.height() / 2, rect.height() / 2)
            pintor.setClipPath(forma, Qt.IntersectClip)
            pintor.setBrush(QColor(255, 255, 255, 70))
            pintor.drawRect(QRectF(rect.left(), rect.top(), rect.width() * datos["progreso"], rect.height()))
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_SOBRE_LUZ if datos["principal"] else COLOR_TEXTO)
        pintor.drawText(rect, Qt.AlignCenter, datos["texto"])
        pintor.restore()

    # ---------- la vista (derecha) ----------
    def titulo_y_pie(self):
        """(título de la vista, nombre del resultado, detalle, color del ícono)"""
        donde = f"en «{self.nombre_carpeta()}»" if self.archivos else ""
        if self.paso == "listo":
            return "RESULTADO", self.mensaje, f"Guardado {donde}", COLOR_VERDE
        if self.paso == "error":
            return "NO SE PUDO", self.mensaje, "Revisa el registro (brooh.log) para más detalle", COLOR_ROJO
        if self.paso == "trabajando":
            titulo = self.titulo_y_pie_editar(donde)[0]
            if self.modo == "un_pdf" and self.en_trabajo:
                actual = min(len(self.en_trabajo), int(self.avance_visual) + 1)
                pagina = self.en_trabajo[actual - 1] + 1
                return titulo, f"{self.texto_trabajo} la página {pagina}…", f"{actual} de {len(self.en_trabajo)}", COLOR_LUZ
            return titulo, f"{self.texto_trabajo}…", f"«{self.nombre_actual}»", COLOR_LUZ
        return self.titulo_y_pie_editar(donde)

    def titulo_y_pie_editar(self, donde):
        if self.modo == "vacio":
            return "VISTA PREVIA", "Todavía no hay archivos", "Suéltalos aquí", COLOR_TEXTO_GRIS
        if self.modo != "un_pdf":
            n = len(self.archivos)
            preparando = sum(self.estado_vista(a) == "preparando" for a in self.archivos)
            if preparando:
                donde = f"Preparando la vista previa ({preparando})…  ·  {donde}"
            if self.unir():
                return "ASÍ QUEDARÁ  ·  1 PDF", f"{self.archivos[0].stem} (unido).pdf", f"{n} archivos en este orden  ·  {donde}", COLOR_LUZ
            return f"ASÍ QUEDARÁ  ·  {n} PDF", f"{n} PDF nuevo{'s' if n != 1 else ''}", f"Uno por archivo  ·  {donde}", COLOR_LUZ
        nombre = self.archivos[0].stem
        elegidas = self.elegidas()
        if self.accion == "rotar":
            girados = len(self.paginas_giradas())
            if not girados:
                return "ASÍ QUEDARÁ", "Usa ⟲ ⟳ a la izquierda para girar", donde, COLOR_TEXTO_GRIS
            return "ASÍ QUEDARÁ", f"{nombre} (rotado).pdf", f"{girados} de {self.paginas} páginas giradas  ·  {donde}", COLOR_LUZ
        if self.accion == "dividir":
            if self.cada_una:
                return "ASÍ QUEDARÁ", f"{self.paginas} PDF, uno por página", f"en la carpeta «{nombre} (páginas)»", COLOR_LUZ
            if elegidas:
                return "ELIGE LAS PÁGINAS", f"{nombre} (páginas {texto_de_paginas(elegidas)}).pdf", f"{len(elegidas)} páginas  ·  {donde}", COLOR_LUZ
            return "ELIGE LAS PÁGINAS", "Toca las páginas que quieres sacar", donde, COLOR_TEXTO_GRIS
        if self.accion == "quitar":
            if elegidas:
                quedan = self.paginas - len(elegidas)
                return "ELIGE LAS QUE SOBRAN", f"{nombre} (sin páginas {texto_de_paginas(elegidas)}).pdf", \
                    f"Quedan {quedan} página{'s' if quedan != 1 else ''}  ·  {donde}", COLOR_LUZ
            return "ELIGE LAS QUE SOBRAN", "Toca las páginas que quieres quitar", donde, COLOR_TEXTO_GRIS
        if self.accion == "ordenar":
            if self.orden_cambio():
                return "ARRASTRA PARA ORDENAR", f"{nombre} (ordenado).pdf", f"{self.paginas} páginas en el nuevo orden  ·  {donde}", COLOR_LUZ
            return "ARRASTRA PARA ORDENAR", "Arrastra una página a su nuevo lugar", donde, COLOR_TEXTO_GRIS
        if self.accion == "firma":
            if self.firma_lugar:
                return "ASÍ QUEDARÁ", f"{nombre} (firmado).pdf", f"Firma en la página {self.firma_lugar[0] + 1}  ·  {donde}", COLOR_LUZ
            if self.firma_imagen() is not None:
                return "TOCA DÓNDE VA TU FIRMA", "Toca la página donde quieres la firma", donde, COLOR_TEXTO_GRIS
            return "ASÍ QUEDARÁ", "Primero haz tu firma a la izquierda", donde, COLOR_TEXTO_GRIS
        if self.accion == "ligero":
            return "ASÍ QUEDARÁ", f"{nombre} (ligero).pdf", f"{NIVELES_TEXTO[self.nivel][1]}  ·  {donde}", COLOR_LUZ
        if self.accion == "imagenes":
            return "ASÍ QUEDARÁ", f"{self.paginas} imágenes PNG", f"en la carpeta «{nombre} (imágenes)»", COLOR_LUZ
        if self.accion == "contrasena":
            if self.protegido:
                return "ASÍ QUEDARÁ", f"{nombre} (sin contraseña).pdf", f"Se abrirá sin clave  ·  {donde}", COLOR_LUZ
            return "ASÍ QUEDARÁ", f"{nombre} (protegido).pdf", "Cifrado AES-256  ·  pedirá la clave al abrir", COLOR_LUZ
        return "VISTA PREVIA", self.archivos[0].name, "Elige a la izquierda qué hacer", COLOR_TEXTO_GRIS

    def pintar_vista(self, pintor):
        vista = self.rect_vista()
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_VENTANILLA_PANEL)
        pintor.drawRoundedRect(vista, 18, 18)
        titulo, nombre, detalle, color = self.titulo_y_pie()
        pintor.setFont(self.fuente_etiqueta)
        pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(QPointF(vista.left() + 18, vista.top() + 24), titulo)

        area = self.area_paginas()
        pintor.save()
        pintor.setClipRect(area.adjusted(-12, -4, 12, 2 if (self.con_resultado_abajo() or self.ancho_contenido > area.width()) else 12),Qt.IntersectClip)
        if self.modo == "vacio":
            self.pintar_vista_vacia(pintor, area)
        elif self.modo == "un_pdf" and self.accion == "contrasena" and self.paso != "listo":
            self.pintar_vista_contrasena(pintor, area)
        else:
            que, fuente, _ = self.lo_que_se_ve()
            if que == "paginas":
                self.pintar_paginas(pintor, area, fuente)
            else:
                self.pintar_archivos(pintor, area, fuente)
        pintor.restore()
        self.pintar_barra_lateral(pintor, area, vista)
        self.pintar_firma_en_pagina(pintor, area)
        self.pintar_barra_zoom(pintor)
        self.pintar_numero_de_pagina(pintor, area)
        if self.con_resultado_abajo():
            self.pintar_resultado_dividir(pintor, QRectF(area.left(), area.bottom() + 8, area.width(), 122))

        # Pie: el archivo que va a salir (o que salió)
        y = vista.bottom() - 46
        if self.paso == "trabajando":
            avance = self.avance_visual / max(1, len(self.en_trabajo))
            barra = QRectF(vista.left() + 18, y - 12, vista.width() - 36, 4)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_LINEA)
            pintor.drawRoundedRect(barra, 2, 2)
            pintor.setBrush(COLOR_LUZ)
            pintor.drawRoundedRect(QRectF(barra.left(), barra.top(), barra.width() * avance, 4), 2, 2)
        else:
            pintor.setPen(QPen(COLOR_LINEA, 1))
            pintor.drawLine(QPointF(vista.left() + 16, y - 10), QPointF(vista.right() - 16, y - 10))
        pintar_icono(pintor, "doc", QPointF(vista.left() + 30, y + 14), 1.0, color)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        ancho = int(vista.width() - 70)
        pintor.drawText(QPointF(vista.left() + 50, y + 12), pintor.fontMetrics().elidedText(nombre, Qt.ElideMiddle, ancho))
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QPointF(vista.left() + 50, y + 28), pintor.fontMetrics().elidedText(detalle, Qt.ElideMiddle, ancho))

    def pintar_barra_lateral(self, pintor, area, vista):
        """Si no cabe todo: barritas (abajo y/o a la derecha) y, en modo hojas, 'Páginas 1–12 de 80' arriba."""
        sobra_alto = self.alto_contenido > area.height() + 2
        sobra_ancho = self.ancho_contenido > area.width() + 2
        if not (sobra_alto or sobra_ancho):
            return
        que, fuente, cantidad = self.lo_que_se_ve()
        cantidad = cantidad if que == "paginas" else len(fuente)
        if self.vista == "hojas":
            visibles = [i for i, rect in self.lugares(area, cantidad, fuente) if rect.intersects(area)]
            if visibles:
                pintor.setFont(self.fuente_etiqueta)
                pintor.setPen(COLOR_TEXTO_GRIS)
                texto = f"{min(visibles) + 1}–{max(visibles) + 1} DE {cantidad}"
                derecha = self.rect_barra_zoom().left() - 10 if self.muestra_zoom() else vista.right() - 18
                pintor.drawText(QRectF(vista.left(), vista.top() + 12, derecha - vista.left(), 16), Qt.AlignRight | Qt.AlignVCenter, texto)
        pintor.setPen(Qt.NoPen)
        if sobra_alto:
            riel = QRectF(area.right() + 10, area.top(), 4, area.height())
            maximo = max(1.0, self.alto_contenido - area.height())
            alto = max(24.0, riel.height() * area.height() / self.alto_contenido)
            y = riel.top() + (riel.height() - alto) * limitar(self.desplazamiento_mostrado / maximo, 0, 1)
            pintor.setBrush(COLOR_LINEA)
            pintor.drawRoundedRect(riel, 2, 2)
            pintor.setBrush(COLOR_TEXTO_GRIS)
            pintor.drawRoundedRect(QRectF(riel.left(), y, 4, alto), 2, 2)
        if sobra_ancho:
            riel = QRectF(area.left(), area.bottom() + 3, area.width(), 4)
            maximo = max(1.0, self.ancho_contenido - area.width())
            ancho = max(24.0, riel.width() * area.width() / self.ancho_contenido)
            x = riel.left() + (riel.width() - ancho) * limitar(self.desplazamiento_x_mostrado / maximo, 0, 1)
            pintor.setBrush(COLOR_LINEA)
            pintor.drawRoundedRect(riel, 2, 2)
            pintor.setBrush(COLOR_TEXTO_GRIS)
            pintor.drawRoundedRect(QRectF(x, riel.top(), ancho, 4), 2, 2)

    def pintar_numero_de_pagina(self, pintor, area):
        """Modo lectura: 'Página 3 de 926' flotando abajo (la hoja que está en medio de la vista)."""
        que, fuente, cantidad = self.lo_que_se_ve()
        if self.vista != "lectura" or que != "paginas" or not cantidad or self.crece < 1:
            return
        medio = area.center().y()
        lugares = self.lugares(area, cantidad, fuente)
        actual = min(lugares, key=lambda lugar: 0 if lugar[1].top() <= medio <= lugar[1].bottom()
                     else min(abs(lugar[1].top() - medio), abs(lugar[1].bottom() - medio)))[0]
        texto = f"Página {actual + 1} de {cantidad}"
        pintor.save()
        pintor.setFont(self.fuente_negrita)
        ancho = pintor.fontMetrics().horizontalAdvance(texto) + 28
        pastilla = QRectF(area.center().x() - ancho / 2, area.bottom() - 34, ancho, 26)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(20, 22, 28, 215))
        pintor.drawRoundedRect(pastilla, 13, 13)
        pintor.setPen(QColor("white"))
        pintor.drawText(pastilla, Qt.AlignCenter, texto)
        pintor.restore()

    def aparece(self, i):
        """Las páginas aparecen una por una (0 -> 1)."""
        return suave((self.ms_vista / 1000 - 0.04 * min(i, 12)) / 0.3)

    def pintar_paginas(self, pintor, area, documento):
        es_el_pdf = self.modo == "un_pdf" and not (self.paso == "listo" and self.creados)
        accion = self.accion if es_el_pdf else None
        eligiendo = self.paso == "editar" and (accion in ("rotar", "quitar") or (accion == "dividir" and not self.cada_una))
        marcadas = self.elegidas() if accion in SE_ELIGEN_PAGINAS else set()
        lugares = self.paginas_en_vista()
        arrastrada = self.arrastre["pagina"] if (self.arrastre and self.arrastre["empezo"]) else None
        for posicion, (pagina, rect) in enumerate(lugares):
            if accion == "ordenar":                     # en ordenar las páginas se deslizan a su lugar
                anterior = self.posiciones.get(pagina, rect.topLeft())
                rect = QRectF(anterior + (rect.topLeft() - anterior) * 0.3, rect.size())
                self.posiciones[pagina] = rect.topLeft()
            if pagina == arrastrada:
                continue
            if not rect.adjusted(-20, -20, 20, 40).intersects(area):   # fuera de la vista: no se dibuja
                continue
            elegida = (pagina in marcadas) if eligiendo else None
            opacidad = 0.45 if (accion == "dividir" and eligiendo and marcadas and not elegida) else 1.0
            insignia, listo, resalte, tachada = None, False, False, False
            if self.paso == "editar" and accion == "imagenes":
                insignia = "PNG"
            elif self.paso == "editar" and accion == "dividir" and self.cada_una:
                insignia = f"PDF {pagina + 1}"
            elif accion == "ordenar" and pagina != posicion and self.paso != "listo":
                insignia = f"{posicion + 1}º"
            if accion == "quitar" and pagina in marcadas:
                tachada = True
                elegida = None
            if self.paso == "trabajando" and es_el_pdf:   # la vista enseña qué página se está trabajando
                estado = self.estado_en_trabajo(pagina)
                if estado is None:
                    opacidad = 0.3
                elif estado == "listo":
                    listo = accion != "quitar"
                    if accion == "quitar":
                        opacidad = 0.12                      # las quitadas se van desvaneciendo
                elif estado == "ahora":
                    resalte = True
                else:
                    opacidad = 0.55
            angulo = self.angulos_mostrados.get(pagina, 0.0) if accion == "rotar" else 0.0
            a = self.aparece(posicion)
            lado = max(rect.width(), rect.height()) / 0.68
            etiqueta = None if self.vista == "lectura" else (f"Página {pagina + 1}" if rect.width() >= 80 else str(pagina + 1))
            self.pintar_hoja(pintor, rect.center(), lado,
                             self.miniatura_pagina(documento, pagina, lado) if documento is not None else None,
                             angulo, a * opacidad, elegida, self.zona_bajo_mouse == f"pagina_{pagina}" or resalte,
                             insignia, etiqueta, candado=documento is None and self.protegido,
                             listo=listo, resalte=resalte, tachada=tachada,
                             rect=rect.translated(0, (1 - a) * 14 - (5 if elegida else 0)))
        if arrastrada is not None:                        # la que llevas con el mouse, encima de todo
            rect = next((r for p, r in lugares if p == arrastrada), QRectF(0, 0, 120, 160))
            rect = QRectF(self.arrastre["punto"] - QPointF(rect.width() / 2, rect.height() / 2), rect.size())
            lado = max(rect.width(), rect.height()) / 0.68
            pintor.save()
            pintor.translate(self.arrastre["punto"])
            pintor.scale(1.08, 1.08)
            pintor.translate(-self.arrastre["punto"])
            self.pintar_hoja(pintor, rect.center(), lado, self.miniatura_pagina(documento, arrastrada, lado),
                             -3, 0.95, None, True, None, None, rect=rect)
            pintor.restore()

    def pintar_archivos(self, pintor, area, rutas):
        unir = rutas is self.archivos and self.unir() and len(rutas) > 1
        for i, rect in self.lugares(area, len(rutas), rutas):
            if not rect.adjusted(-20, -20, 20, 40).intersects(area):
                continue
            lado = max(rect.width(), rect.height()) / 0.68
            ruta = rutas[i]
            estado = self.estado_archivo(i) if rutas is self.archivos else "listo"
            opacidad = self.aparece(i) * (0.4 if estado == "espera" and self.paso == "trabajando" else 1.0)
            if estado == "ahora":
                opacidad *= 0.7 + 0.3 * math.sin(self.tiempo * 6)
            tipo = "imagen" if ruta.suffix.lower() == ".png" else tipo_de_archivo(ruta)
            letras, color = INSIGNIAS.get(tipo, ("", (90, 90, 100)))
            etiqueta = ruta.name
            vista = self.estado_vista(ruta) if rutas is self.archivos else None
            if vista == "preparando":                  # mientras se prepara: la hoja respira
                opacidad *= 0.55 + 0.25 * math.sin(self.tiempo * 4)
                etiqueta = "Preparando vista previa…"
            elif vista == "lista" and self.documento_vista(ruta) is not None:
                paginas = self.documento_vista(ruta).pageCount()
                etiqueta = f"{ruta.name}  ·  {paginas} pág{'s' if paginas != 1 else ''}"
            self.pintar_hoja(pintor, rect.center(), lado, self.miniatura_archivo(ruta, lado), 0, opacidad, None, False,
                            letras if rutas is self.archivos else None, (f"{i + 1}. " if unir else "") + etiqueta,
                            listo=estado == "listo" and self.paso == "trabajando", color_insignia=color,
                            resalte=estado == "ahora", rect=rect)

    def pintar_hoja(self, pintor, centro, lado, imagen, angulo=0, opacidad=1.0, elegida=None, encima=False,
                    insignia=None, etiqueta=None, candado=False, listo=False, color_insignia=None, resalte=False, tachada=False,
                    rect=None):
        """Una página (o archivo). Con 'rect': justo en ese rectángulo (con su forma real).
        Sin 'rect': dentro de un cuadro de 'lado' x 'lado'."""
        if rect is not None:
            centro, ancho, alto, subir = rect.center(), rect.width(), rect.height(), 0.0
            if angulo:                                  # girando: se encoge lo justo para caber en su lugar
                coseno, seno = abs(math.cos(math.radians(angulo))), abs(math.sin(math.radians(angulo)))
                cabe = min(1.0, ancho / (ancho * coseno + alto * seno), alto / (ancho * seno + alto * coseno))
                ancho, alto = ancho * cabe, alto * cabe
        else:
            caja = lado * 0.68
            proporcion = imagen.height() / max(1, imagen.width()) if imagen is not None else 1.35
            alto, ancho = (caja, caja / proporcion) if proporcion >= 1 else (caja * proporcion, caja)
            subir = lado * 0.06
        pintor.save()
        pintor.setOpacity(pintor.opacity() * opacidad * (0.55 if tachada else 1.0))
        pintor.translate(centro + QPointF(0, -subir))
        if encima:
            pintor.scale(1.04, 1.04)
        pintor.rotate(angulo)
        hoja = QRectF(-ancho / 2, -alto / 2, ancho, alto)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 60))
        pintor.drawRoundedRect(hoja.translated(0, 3), 4, 4)
        forma = QPainterPath()
        forma.addRoundedRect(hoja, 4, 4)
        if imagen is not None:
            pintor.save()
            pintor.setClipPath(forma, Qt.IntersectClip)
            pintor.drawImage(hoja, imagen)
            pintor.restore()
        elif candado:
            pintor.setBrush(COLOR_BOTON)
            pintor.drawPath(forma)
            pintar_icono(pintor, "candado", QPointF(0, 0), 2.0, COLOR_TEXTO_GRIS)
        else:                                          # hoja en blanco con renglones (Word, Excel... o cargando)
            pintor.setBrush(QColor(255, 255, 255))
            pintor.drawPath(forma)
            margen = ancho * 0.14
            pintor.setBrush(QColor(205, 209, 216))
            renglon = hoja.top() + margen
            for k in range(8):
                if renglon > hoja.bottom() - margen:
                    break
                largo = (ancho - 2 * margen) * (0.5 if k == 0 else (0.65 if k % 4 == 3 else 1.0))
                pintor.drawRoundedRect(QRectF(hoja.left() + margen, renglon, largo, alto * 0.03), 1, 1)
                renglon += alto * 0.09
        if elegida is not None:
            pintor.setBrush(Qt.NoBrush)
            pintor.setPen(QPen(COLOR_LUZ if elegida else con_transparencia(COLOR_TEXTO_GRIS, 90), 2.4 if elegida else 1))
            pintor.drawRoundedRect(hoja.adjusted(-4, -4, 4, 4), 7, 7)
            marca = QPointF(hoja.right() - 2, hoja.top() + 2)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_LUZ if elegida else COLOR_BOTON_ENCIMA)
            pintor.drawEllipse(marca, 9, 9)
            if elegida:
                lapiz = QPen(COLOR_SOBRE_LUZ, 2)
                lapiz.setCapStyle(Qt.RoundCap)
                pintor.setPen(lapiz)
                pintor.drawLine(marca + QPointF(-4, 0), marca + QPointF(-1, 3))
                pintor.drawLine(marca + QPointF(-1, 3), marca + QPointF(4, -3))
        if tachada:                                    # quitar: marco rojo y una X grande
            pintor.setBrush(con_transparencia(COLOR_ROJO, 40))
            pintor.setPen(QPen(COLOR_ROJO, 2.4))
            pintor.drawRoundedRect(hoja.adjusted(-4, -4, 4, 4), 7, 7)
            lapiz = QPen(COLOR_ROJO, max(3.0, ancho * 0.05))
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            d = min(ancho, alto) * 0.25
            pintor.drawLine(QPointF(-d, -d), QPointF(d, d))
            pintor.drawLine(QPointF(-d, d), QPointF(d, -d))
        if resalte:                                     # la página que se está trabajando ahora
            pintor.setBrush(Qt.NoBrush)
            pintor.setPen(QPen(con_transparencia(COLOR_LUZ, int(150 + 100 * math.sin(self.tiempo * 9))), 3))
            pintor.drawRoundedRect(hoja.adjusted(-5, -5, 5, 5), 8, 8)
        if insignia:
            pintor.setFont(self.fuente_etiqueta)
            ancho_insignia = pintor.fontMetrics().horizontalAdvance(insignia) + 12
            rect = QRectF(hoja.right() - ancho_insignia + 6, hoja.bottom() - 14, ancho_insignia, 18)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(*color_insignia) if color_insignia else COLOR_LUZ)
            pintor.drawRoundedRect(rect, 6, 6)
            pintor.setPen(QColor("white") if color_insignia else COLOR_SOBRE_LUZ)
            pintor.drawText(rect, Qt.AlignCenter, insignia)
        if listo:
            marca = QPointF(hoja.right() - 2, hoja.top() + 2)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_VERDE)
            pintor.drawEllipse(marca, 9, 9)
            lapiz = QPen(QColor("white"), 2)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawLine(marca + QPointF(-4, 0), marca + QPointF(-1, 3))
            pintor.drawLine(marca + QPointF(-1, 3), marca + QPointF(4, -3))
        pintor.restore()
        if etiqueta:
            pintor.save()
            pintor.setOpacity(pintor.opacity() * opacidad)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(COLOR_ROJO if tachada else COLOR_TEXTO_SUAVE)
            if rect is not None:
                debajo = QRectF(rect.left() - 12, rect.bottom() + 4, rect.width() + 24, 16)
            else:
                debajo = QRectF(centro.x() - lado / 2 + 4, centro.y() + lado * 0.32, lado - 8, 16)
            texto = "Se quita" if tachada else etiqueta
            pintor.drawText(debajo, Qt.AlignCenter, pintor.fontMetrics().elidedText(texto, Qt.ElideMiddle, int(debajo.width())))
            pintor.restore()

    def pintar_resultado_dividir(self, pintor, rect):
        pintor.setFont(self.fuente_etiqueta)
        pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(QPointF(rect.left() + 2, rect.top() + 8), "RESULTADO")
        centro = QPointF(rect.center().x(), rect.top() + 66)
        elegidas = sorted(self.elegidas())
        if not elegidas:
            pintor.setFont(self.fuente_chica)
            pintor.drawText(QRectF(rect.left(), rect.top() + 20, rect.width(), 90), Qt.AlignCenter, "Aquí aparecerá tu PDF nuevo")
            return
        muestra = elegidas[-3:]
        for k, i in enumerate(muestra):
            desfase = (k - (len(muestra) - 1) / 2)
            self.pintar_hoja(pintor, centro + QPointF(desfase * 14, desfase * -3), 120,
                             self.miniatura_pagina(self.documento, i, 120), desfase * 5)
        insignia = QRectF(centro.x() + 30, centro.y() - 46, 0, 20)
        pintor.setFont(self.fuente_etiqueta)
        texto = texto_de_paginas(elegidas)
        insignia.setWidth(pintor.fontMetrics().horizontalAdvance(texto) + 18)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_LUZ)
        pintor.drawRoundedRect(insignia, 10, 10)
        pintor.setPen(COLOR_SOBRE_LUZ)
        pintor.drawText(insignia, Qt.AlignCenter, texto)

    def pintar_vista_contrasena(self, pintor, area):
        centro = area.center()
        lado = min(area.width(), area.height()) * 0.95
        self.pintar_hoja(pintor, centro, lado, self.miniatura_pagina(self.documento, 0, lado) if self.documento else None,
                        -3, self.aparece(0), candado=self.protegido)
        candado = centro + QPointF(lado * 0.2, lado * 0.16)
        latido = 1 + 0.04 * math.sin(self.tiempo * 3)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(COLOR_LUZ, 55))
        pintor.drawEllipse(candado, 40 * latido, 40 * latido)
        pintor.setBrush(COLOR_LUZ)
        pintor.drawRoundedRect(QRectF(candado.x() - 20, candado.y() - 6, 40, 32), 7, 7)
        lapiz = QPen(COLOR_LUZ, 6)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        pintor.setBrush(Qt.NoBrush)
        abierto = 9 if self.protegido else 0           # quitar contraseña: el candado se ve abierto
        pintor.drawArc(QRectF(candado.x() - 13 + abierto, candado.y() - 26 - abierto, 26, 34), 0, 180 * 16)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_SOBRE_LUZ)
        pintor.drawEllipse(candado + QPointF(0, 8), 4, 4)

    def pintar_vista_vacia(self, pintor, area):
        zona = area.adjusted(10, 10, -10, -10)
        encima = self.zona_bajo_mouse == "agregar_vista"
        pintor.setPen(QPen(COLOR_LUZ if encima else COLOR_LINEA, 1.5, Qt.DashLine))
        pintor.setBrush(con_transparencia(COLOR_LUZ, 18) if encima else Qt.NoBrush)
        pintor.drawRoundedRect(zona, 16, 16)
        pintar_icono(pintor, "doc", zona.center() + QPointF(0, -16), 2.2, COLOR_LUZ if encima else COLOR_TEXTO_GRIS)
        pintor.setFont(self.fuente)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(zona.left(), zona.center().y() + 14, zona.width(), 20), Qt.AlignCenter, "Suelta tus archivos o haz clic")

    def pintar_soltar(self, pintor):
        c = self.tarjeta().adjusted(10, 10, -10, -10)
        pintor.setPen(QPen(COLOR_LUZ, 2, Qt.DashLine))
        pintor.setBrush(con_transparencia(COLOR_VENTANILLA_FONDO, 220))
        pintor.drawRoundedRect(c, 18, 18)
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(COLOR_LUZ)
        pintor.drawText(c, Qt.AlignCenter, "Suéltalos y los agrego")


# ------------------------------------------------------------------
#  9. LA ISLA DE ESTUDIO (Pomodoro + música)
# ------------------------------------------------------------------
RITMOS = {"clasico": (25, 5), "largo": (50, 10)}   # minutos de enfoque y de descanso
DESCANSO_LARGO = 15                             # cada SESIONES_POR_RONDA sesiones, un descanso más largo
SESIONES_POR_RONDA = 4
SESIONES_MINIMO, SESIONES_MAXIMO = 1, 8         # cuántas sesiones de estudio (tú eliges); al final, "¡Terminaste!"
ALARMAS = [("campanita", "Campanita"), ("marimba", "Marimba"), ("digital", "Digital"),
           ("suave", "Suave"), ("ninguna", "Sin sonido")]
CARPETA_ALARMAS = Path(tempfile.gettempdir()) / "brooh_alarmas"
DISENOS_ISLA = [("estandar", "Música · Brooh · Reloj"), ("invertido", "Reloj · Brooh · Música"),
                ("solo_reloj", "Solo el reloj")]
ISLA_ANCHO = {"estandar": 520, "invertido": 520, "solo_reloj": 340}
ISLA_ALTO = 146
ISLA_ELEGIR = (440, 204)                        # la pantalla para elegir ritmo, sesiones y alarma
ISLA_PERSIANA = (300, 30)                       # enrollada: una barrita delgada arriba que no estorba
MARGEN_ISLA = 22                                # transparencia alrededor para la sombra
SEGUNDOS_AVISO = 8                              # al terminar un periodo se abre y avisa (y luego se vuelve a enrollar)
COLOR_FASE = {"enfoque": "LUZ", "descanso": "VERDE", "largo": "VERDE"}
NOMBRE_FASE = {"enfoque": "ENFOQUE", "descanso": "DESCANSO", "largo": "DESCANSO LARGO"}


def modulos_de_medios():
    """El control de medios de Windows (el panel de música de Windows). None si no está instalado.
    Se instala con: pip install winrt-Windows.Media.Control winrt-Windows.Storage.Streams winrt-Windows.Foundation"""
    import importlib
    for paquete in ("winrt", "winsdk"):
        try:
            return (importlib.import_module(f"{paquete}.windows.media.control"),
                    importlib.import_module(f"{paquete}.windows.storage.streams"))
        except ImportError:
            continue
    return None


def a_segundos(tiempo):
    """Windows da los tiempos como timedelta (o en 'ticks' de 100 nanosegundos)."""
    if hasattr(tiempo, "total_seconds"):
        return tiempo.total_seconds()
    return getattr(tiempo, "duration", 0) / 10_000_000


def crear_alarma(nombre):
    """Crea el sonido (un .wav) la primera vez y lo guarda. Cada nota es una suma de ondas que se apagan solas.
    campanita: dos campanadas brillantes · marimba: notas que suben · digital: bip-bip claro ·
    suave: un acorde tranquilo. Todas se repiten dos veces para que se escuchen bien."""
    import wave
    import struct
    ruta = CARPETA_ALARMAS / f"{nombre}.wav"
    if ruta.exists():
        return ruta
    CARPETA_ALARMAS.mkdir(parents=True, exist_ok=True)
    muestras_por_segundo = 44100
    # (empieza en segundo, frecuencia, cuánto dura, timbre)
    do, mi, sol, do_alto, mi_alto = 523.25, 659.25, 783.99, 1046.5, 1318.5
    notas = {
        "campanita": [(0.0, mi_alto, 1.6, "campana"), (0.32, do_alto, 1.8, "campana"),
                      (1.3, mi_alto, 1.6, "campana"), (1.62, do_alto, 2.0, "campana")],
        "marimba": [(t + r, f, 0.6, "marimba") for r in (0.0, 1.1) for t, f in ((0.0, do), (0.14, mi), (0.28, sol), (0.42, do_alto))],
        "digital": [(r + k * 0.2, 1760, 0.11, "bip") for r in (0.0, 0.95) for k in range(4)],
        "suave": [(0.0, do / 2, 2.6, "suave"), (0.05, mi / 2, 2.6, "suave"), (0.1, sol / 2, 2.6, "suave"),
                  (1.4, do, 2.2, "suave"), (1.45, mi, 2.2, "suave"), (1.5, sol, 2.2, "suave")],
    }[nombre]
    duracion = max(inicio + largo for inicio, _, largo, _ in notas) + 0.2
    sonido = [0.0] * int(duracion * muestras_por_segundo)
    timbres = {                                     # (armónicos y su fuerza, qué tan rápido se apaga)
        "campana": ([(1, 1.0), (2.76, 0.35), (5.4, 0.15)], 2.6),
        "marimba": ([(1, 1.0), (4, 0.25), (10, 0.05)], 6.0),
        "bip": ([(1, 1.0), (2, 0.2)], 0.0),
        "suave": ([(1, 1.0), (2, 0.3), (3, 0.1)], 1.4),
    }
    for inicio, frecuencia, largo, timbre in notas:
        armonicos, apagado = timbres[timbre]
        primera = int(inicio * muestras_por_segundo)
        for n in range(int(largo * muestras_por_segundo)):
            t = n / muestras_por_segundo
            entrada = min(1.0, t / (0.06 if timbre == "suave" else 0.004))     # empieza sin "clic"
            volumen = entrada * (math.exp(-apagado * t) if apagado else (1.0 if t < largo - 0.01 else 0.0))
            valor = sum(fuerza * math.sin(2 * math.pi * frecuencia * multiplo * t) for multiplo, fuerza in armonicos)
            if primera + n < len(sonido):
                sonido[primera + n] += valor * volumen
    pico = max(abs(v) for v in sonido) or 1.0
    with wave.open(str(ruta), "wb") as archivo:
        archivo.setnchannels(1)
        archivo.setsampwidth(2)
        archivo.setframerate(muestras_por_segundo)
        archivo.writeframes(b"".join(struct.pack("<h", int(32767 * 0.7 * v / pico)) for v in sonido))
    return ruta


def tocar_alarma(nombre):
    """Toca la alarma elegida (sin trabar a Brooh). Si no se puede, el 'bip' de siempre."""
    if nombre == "ninguna":
        return
    try:
        ruta = crear_alarma(nombre)
        import winsound
        winsound.PlaySound(str(ruta), winsound.SND_FILENAME | winsound.SND_ASYNC)
    except Exception as error:
        registro.debug("No pude tocar la alarma %s: %s", nombre, error)
        QApplication.beep()


class LectorMusica(QThread):
    """Cada segundo pregunta a Windows qué está sonando (Spotify, YouTube en el navegador...): título, artista,
    portada, si está sonando y por dónde va. También le manda ⏮ ⏯ ⏭. No necesita tu cuenta de Spotify."""
    cambio = Signal(dict)

    def __init__(self):
        super().__init__()
        self.ordenes = queue.Queue()                  # "anterior", "pausa" o "siguiente"
        self.seguir = True

    def run(self):
        modulos = modulos_de_medios() if sys.platform == "win32" else None
        if modulos is None:
            self.cambio.emit({"disponible": False})
            return
        import asyncio
        try:
            asyncio.run(self.vigilar(*modulos))
        except Exception:
            registro.exception("El lector de música se detuvo")
            self.cambio.emit({"disponible": False})

    async def vigilar(self, control, flujos):
        import asyncio
        gestor = await control.GlobalSystemMediaTransportControlsSessionManager.request_async()
        ultimo_titulo, portada = None, None
        while self.seguir:
            datos = {"disponible": True, "hay": False}
            sesion = gestor.get_current_session()
            try:
                while not self.ordenes.empty():
                    orden = self.ordenes.get_nowait()
                    if sesion is not None:
                        await {"anterior": sesion.try_skip_previous_async, "pausa": sesion.try_toggle_play_pause_async,
                               "siguiente": sesion.try_skip_next_async}[orden]()
                if sesion is not None:
                    propiedades = await sesion.try_get_media_properties_async()
                    titulo = propiedades.title or ""
                    if titulo != ultimo_titulo:              # la portada solo se pide al cambiar de canción
                        ultimo_titulo, portada = titulo, await self.leer_portada(propiedades, flujos)
                    linea = sesion.get_timeline_properties()
                    datos.update(hay=bool(titulo), titulo=titulo, artista=propiedades.artist or "",
                                 app=sesion.source_app_user_model_id or "", portada=portada,
                                 sonando=int(sesion.get_playback_info().playback_status) == 4,   # 4 = sonando
                                 posicion=a_segundos(linea.position), duracion=a_segundos(linea.end_time))
            except Exception as error:
                registro.debug("Música: %s", error)
            self.cambio.emit(datos)
            for _ in range(10):                              # espera 1 s, pero atiende las órdenes al momento
                if not self.seguir or not self.ordenes.empty():
                    break
                await asyncio.sleep(0.1)

    async def leer_portada(self, propiedades, flujos):
        try:
            if propiedades.thumbnail is None:
                return None
            flujo = await propiedades.thumbnail.open_read_async()
            tamano = int(flujo.size)
            leido = await flujo.read_async(flujos.Buffer(tamano), tamano, flujos.InputStreamOptions.READ_AHEAD)
            return bytes(memoryview(leido))
        except Exception as error:
            registro.debug("No pude leer la portada: %s", error)
            return None


class IslaPomodoro(QWidget):
    """
    Brooh convertido en isla de estudio, pegado arriba de la pantalla:
    música (izquierda) · ojos de Brooh (en medio) · reloj Pomodoro (derecha). No se duerme mientras estudias.
    Se puede enrollar como persiana (una barrita delgada) y, al terminar cada periodo, se abre sola y avisa.
    Pasos: 'elegir' (el ritmo) -> 'corriendo'.  Fases: 'enfoque', 'descanso', 'largo'.
    """

    def __init__(self, brooh, desde):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setMouseTracking(True)
        self.brooh = brooh
        self.ajustes = QSettings("Brooh", "Pomodoro")
        self.ritmo = self.ajustes.value("ritmo", "clasico")
        try:
            self.personal = [int(self.ajustes.value("enfoque", 30)), int(self.ajustes.value("descanso", 5))]
        except (TypeError, ValueError):
            self.personal = [30, 5]
        self.diseno = self.ajustes.value("diseno", "estandar")
        if self.diseno not in ISLA_ANCHO:
            self.diseno = "estandar"
        try:
            self.sesiones = int(limitar(int(self.ajustes.value("sesiones", 4)), SESIONES_MINIMO, SESIONES_MAXIMO))
        except (TypeError, ValueError):
            self.sesiones = 4
        self.alarma = self.ajustes.value("alarma", "campanita")
        if self.alarma not in dict(ALARMAS):
            self.alarma = "campanita"

        # Pomodoro
        self.paso = "elegir"
        self.fase = "enfoque"
        self.sesion = 1
        self.fin = 0.0                                # cuándo termina la fase (time.monotonic)
        self.pausa = None                             # en pausa: los segundos que faltaban
        self.duracion_fase = 1
        self.enrollada = False
        self.reenrollar = False                       # se abrió sola para avisar: luego se vuelve a enrollar
        self.aviso, self.ms_aviso = "", 0
        self.ms_confirmar_cierre = 0

        # Música
        self.musica = {"disponible": None}            # None = todavía no sé
        self.musica_hora = time.monotonic()
        self.portada = None

        # Animación y mouse
        self.tiempo = 0.0
        self.cerrando = False
        self.desde = QSizeF(desde.width(), desde.height())
        self.ancho_visto, self.alto_visto = float(desde.width()), float(desde.height())
        self.zona_bajo_mouse, self.zona_presionada = None, None
        self.ultima_mascara = None

        self.fuente = QFont("Segoe UI", 9)
        self.fuente_chica = QFont("Segoe UI", 8)
        self.fuente_negrita = QFont("Segoe UI", 9, QFont.DemiBold)
        self.fuente_etiqueta = QFont("Segoe UI", 7, QFont.Bold)
        self.fuente_reloj = QFont("Segoe UI", 15, QFont.Bold)
        self.fuente_titulo = QFont("Segoe UI", 11, QFont.Bold)

        ancho = max(ISLA_ANCHO.values()) + 2 * MARGEN_ISLA
        alto = max(ISLA_ALTO, ISLA_ELEGIR[1], int(desde.height())) + MARGEN_ISLA
        monitor = QGuiApplication.primaryScreen().geometry()
        self.setFixedSize(ancho, alto)
        self.move(monitor.center().x() - ancho // 2, monitor.top())

        self.lector = LectorMusica()
        _HILOS_VIVOS.append(self.lector)               # sigue vivo hasta terminar aunque cierres la isla
        lector = self.lector
        self.lector.finished.connect(lambda: _HILOS_VIVOS.remove(lector) if lector in _HILOS_VIVOS else None)
        self.lector.cambio.connect(self.al_cambiar_musica)
        self.lector.start()

        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self.paso_de_animacion)
        self.reloj.start(MS_POR_PASO)
        registro.info("Isla de estudio abierta")

    # ==================================================
    #  9.1 El Pomodoro
    # ==================================================
    def duraciones(self):
        """(enfoque, descanso) en segundos según el ritmo elegido."""
        enfoque, descanso = RITMOS.get(self.ritmo, self.personal)
        return enfoque * 60, descanso * 60

    def empezar(self):
        self.ajustes.setValue("ritmo", self.ritmo)
        self.ajustes.setValue("enfoque", self.personal[0])
        self.ajustes.setValue("descanso", self.personal[1])
        self.ajustes.setValue("sesiones", self.sesiones)
        self.ajustes.setValue("alarma", self.alarma)
        self.paso, self.sesion = "corriendo", 1
        self.iniciar_fase("enfoque")
        registro.info("Pomodoro: empieza (%s)", self.ritmo)

    def iniciar_fase(self, fase):
        enfoque, descanso = self.duraciones()
        self.fase = fase
        self.duracion_fase = {"enfoque": enfoque, "descanso": descanso, "largo": DESCANSO_LARGO * 60}[fase]
        self.fin = time.monotonic() + self.duracion_fase
        self.pausa = None

    def restante(self):
        return self.pausa if self.pausa is not None else max(0.0, self.fin - time.monotonic())

    def alternar_pausa(self):
        if self.pausa is None:
            self.pausa = self.restante()
        else:
            self.fin, self.pausa = time.monotonic() + self.pausa, None

    def siguiente_fase(self, avisar=True):
        if self.fase == "enfoque":
            if self.sesion >= self.sesiones:           # era la última: ¡terminaste!
                self.paso, self.pausa = "terminado", 0.0
                registro.info("Pomodoro: terminado (%d sesiones)", self.sesiones)
                minutos = self.sesiones * self.duraciones()[0] // 60
                self.avisar("¡Terminaste! 🎉",
                            f"¡Terminaste! {self.sesiones} {'sesión' if self.sesiones == 1 else 'sesiones'} · {minutos} min de estudio 🎉")
                return
            nueva = "largo" if self.sesion % SESIONES_POR_RONDA == 0 else "descanso"
            mensaje = "¡Bien hecho! Hora de descansar" if nueva == "descanso" else "¡Muy bien! Descanso largo"
        else:
            self.sesion += 1
            nueva, mensaje = "enfoque", "¡De vuelta al estudio!"
        self.iniciar_fase(nueva)
        registro.info("Pomodoro: %s (sesión %d de %d)", nueva, self.sesion, self.sesiones)
        if avisar:
            self.avisar(mensaje)

    def avisar(self, mensaje, en_bandeja=None):
        """Al terminar un periodo: se abre (si estaba enrollada), suena y lo dice también en la bandeja."""
        self.aviso, self.ms_aviso = mensaje, SEGUNDOS_AVISO * 1000
        if self.enrollada:
            self.enrollada, self.reenrollar = False, self.paso != "terminado"
        tocar_alarma(self.alarma)
        if getattr(self.brooh, "bandeja", None) is not None:
            self.brooh.bandeja.showMessage("Brooh", en_bandeja or mensaje, QSystemTrayIcon.Information, 4000)

    def texto_tiempo(self, segundos=None):
        segundos = int(round(self.restante() if segundos is None else segundos))
        horas, resto = divmod(segundos, 3600)
        return f"{horas}:{resto // 60:02d}:{resto % 60:02d}" if horas else f"{resto // 60:02d}:{resto % 60:02d}"

    # ==================================================
    #  9.2 La música
    # ==================================================
    def al_cambiar_musica(self, datos):
        if datos.get("portada") != self.musica.get("portada"):
            imagen = QImage.fromData(datos["portada"]) if datos.get("portada") else QImage()
            self.portada = None if imagen.isNull() else imagen
        self.musica, self.musica_hora = datos, time.monotonic()

    def posicion_musica(self):
        """Por dónde va la canción (Windows la avisa de vez en cuando; en medio la calculamos nosotros)."""
        posicion = self.musica.get("posicion", 0.0)
        if self.musica.get("sonando"):
            posicion += time.monotonic() - self.musica_hora
        return limitar(posicion, 0, max(0.0, self.musica.get("duracion", 0.0)))

    def nombre_app(self):
        app = self.musica.get("app", "").lower()
        for clave, nombre in (("spotify", "Spotify"), ("chrome", "Navegador"), ("msedge", "Navegador"),
                              ("firefox", "Navegador"), ("music", "Música")):
            if clave in app:
                return nombre
        return ""

    # ==================================================
    #  9.3 Medidas
    # ==================================================
    def tamano_meta(self):
        if self.cerrando:
            return self.desde.width(), self.desde.height()
        if self.enrollada:
            return ISLA_PERSIANA
        if self.paso == "elegir":
            return ISLA_ELEGIR
        return ISLA_ANCHO[self.diseno], ISLA_ALTO

    def forma(self):
        """El rectángulo de la isla (pegado arriba, centrado)."""
        return QRectF((self.width() - self.ancho_visto) / 2, 0, self.ancho_visto, self.alto_visto)

    def camino(self, r):
        radio = min(26.0, r.height() / 2.2)
        camino = QPainterPath()
        camino.moveTo(r.topLeft())
        camino.lineTo(r.topRight())
        camino.lineTo(r.right(), r.bottom() - radio)
        camino.quadTo(r.bottomRight(), QPointF(r.right() - radio, r.bottom()))
        camino.lineTo(r.left() + radio, r.bottom())
        camino.quadTo(r.bottomLeft(), QPointF(r.left(), r.bottom() - radio))
        camino.closeSubpath()
        return camino

    def tarjetas(self):
        """(tarjeta de la música o None, tarjeta del reloj, centro de los ojos) según el diseño."""
        r = self.forma()
        izquierda = QRectF(r.left() + 14, 12, 180, 100)
        derecha = QRectF(r.right() - 194, 12, 180, 100)
        if self.diseno == "invertido":
            return derecha, izquierda, QPointF(r.center().x(), 56)
        if self.diseno == "solo_reloj":
            return None, derecha, QPointF((r.left() + derecha.left()) / 2, 56)
        return izquierda, derecha, QPointF(r.center().x(), 56)

    def zonas(self, para_clic=True):
        r = self.forma()
        zonas = {}
        if para_clic and self.contenido() < 0.6:          # mientras cambia de tamaño no se puede hacer clic
            return zonas
        if self.enrollada:
            return {"desenrollar": r}
        if self.paso == "elegir":
            ancho = (r.width() - 40 - 16) / 3
            for k, clave in enumerate(("clasico", "largo", "personal")):
                zonas[f"ritmo_{clave}"] = QRectF(r.left() + 20 + k * (ancho + 8), 54, ancho, 42)
            columnas = (r.left() + 34, r.center().x() + 12)
            if self.ritmo == "personal":
                for nombre, x in zip(("enfoque", "descanso"), columnas):
                    zonas[f"{nombre}_menos"] = QRectF(x + 70, 104, 22, 20)
                    zonas[f"{nombre}_mas"] = QRectF(x + 124, 104, 22, 20)
            zonas["sesiones_menos"] = QRectF(columnas[0] + 70, 134, 22, 20)
            zonas["sesiones_mas"] = QRectF(columnas[0] + 124, 134, 22, 20)
            zonas["alarma_ant"] = QRectF(columnas[1] + 50, 134, 22, 20)
            zonas["alarma_sig"] = QRectF(columnas[1] + 150, 134, 22, 20)
            zonas["alarma_probar"] = QRectF(columnas[1] + 178, 134, 24, 20)
            zonas["empezar"] = QRectF(r.center().x() - 70, r.bottom() - 34, 140, 26)
            zonas["cerrar"] = QRectF(r.right() - 34, 8, 24, 24)
            return zonas
        musica, reloj, _ = self.tarjetas()
        if musica is not None and self.musica.get("hay"):
            fila = musica.top() + 58
            x0 = musica.left() + 76
            for k, nombre in enumerate(("m_anterior", "m_pausa", "m_siguiente")):
                zonas[nombre] = QRectF(x0 + k * 34 - 14, fila - 13, 28, 26)
        botones = ("t_otra", "t_parar") if self.paso == "terminado" else ("t_pausa", "t_saltar", "t_parar")
        for k, nombre in enumerate(botones):
            zonas[nombre] = QRectF(reloj.left() + 92 + k * 28, reloj.bottom() - 32, 24, 22)
        centro = r.center().x()
        for k, nombre in enumerate(("diseno", "enrollar", "cerrar")):
            zonas[nombre] = QRectF(centro + (k - 1) * 30 - 12, r.bottom() - 32, 24, 24)
        return zonas

    def zona_en(self, punto):
        for zona, rect in self.zonas().items():
            if rect.contains(QPointF(punto)):
                return zona
        return None

    def contenido(self):
        """Qué tan visible está el contenido (mientras la isla cambia de tamaño, se desvanece)."""
        meta_ancho, meta_alto = self.tamano_meta()
        diferencia = abs(self.ancho_visto - meta_ancho) + abs(self.alto_visto - meta_alto)
        return 0.0 if self.cerrando else limitar(1 - diferencia / 50)

    # ==================================================
    #  9.4 Clics y mouse
    # ==================================================
    def accion_zona(self, zona):
        registro.debug("Isla, clic en: %s", zona)
        if zona == "desenrollar":
            self.enrollada, self.reenrollar = False, False
        elif zona == "enrollar":
            self.enrollada = True
        elif zona.startswith("ritmo_"):
            self.ritmo = zona[6:]
        elif zona in ("sesiones_menos", "sesiones_mas"):
            self.sesiones = int(limitar(self.sesiones + (1 if zona.endswith("mas") else -1), SESIONES_MINIMO, SESIONES_MAXIMO))
        elif zona.endswith(("_menos", "_mas")):
            nombre, signo = zona.rsplit("_", 1)
            i, paso, minimo, maximo = (0, 5, 5, 120) if nombre == "enfoque" else (1, 1, 1, 30)
            self.personal[i] = int(limitar(self.personal[i] + (paso if signo == "mas" else -paso), minimo, maximo))
        elif zona in ("alarma_ant", "alarma_sig"):
            claves = [c for c, _ in ALARMAS]
            self.alarma = claves[(claves.index(self.alarma) + (1 if zona == "alarma_sig" else -1)) % len(claves)]
            tocar_alarma(self.alarma)                  # al cambiarla, suena para que la conozcas
        elif zona == "alarma_probar":
            tocar_alarma(self.alarma)
        elif zona == "t_otra":
            self.empezar()
        elif zona == "empezar":
            self.empezar()
        elif zona == "t_pausa":
            self.alternar_pausa()
        elif zona == "t_saltar":
            self.siguiente_fase(avisar=False)
        elif zona == "t_parar":
            self.paso = "elegir"
        elif zona == "diseno":
            claves = [c for c, _ in DISENOS_ISLA]
            self.diseno = claves[(claves.index(self.diseno) + 1) % len(claves)]
            self.ajustes.setValue("diseno", self.diseno)
            self.aviso, self.ms_aviso = dict(DISENOS_ISLA)[self.diseno], 1500
        elif zona in ("m_anterior", "m_pausa", "m_siguiente"):
            self.lector.ordenes.put({"m_anterior": "anterior", "m_pausa": "pausa", "m_siguiente": "siguiente"}[zona])
            if zona == "m_pausa":                    # se ve al instante (Windows lo confirma en un momento)
                self.musica["sonando"] = not self.musica.get("sonando")
                self.musica["posicion"], self.musica_hora = self.posicion_musica(), time.monotonic()
        elif zona == "cerrar":
            if self.paso == "corriendo" and not self.ms_confirmar_cierre:
                self.ms_confirmar_cierre = 3000
                self.aviso, self.ms_aviso = "Toca ✕ otra vez para terminar", 3000
            else:
                self.cerrar()

    def mouseMoveEvent(self, evento):
        self.zona_bajo_mouse = self.zona_en(evento.position())
        self.setCursor(Qt.PointingHandCursor if self.zona_bajo_mouse else Qt.ArrowCursor)

    def mousePressEvent(self, evento):
        if evento.button() == Qt.LeftButton:
            self.zona_presionada = self.zona_en(evento.position())

    def mouseReleaseEvent(self, evento):
        zona = self.zona_en(evento.position())
        if zona and zona == self.zona_presionada:
            self.accion_zona(zona)
        self.zona_presionada = None

    def leaveEvent(self, evento):
        self.zona_bajo_mouse = None

    def mostrar(self):
        self.enrollada = False
        self.show()
        self.raise_()

    def cerrar(self):
        self.cerrando = True
        self.enrollada = False

    def terminar_de_cerrar(self):
        self.reloj.stop()
        self.lector.seguir = False
        registro.info("Isla de estudio cerrada")
        self.brooh.al_cerrar_isla()
        self.close()

    # ==================================================
    #  9.5 Animación
    # ==================================================
    def paso_de_animacion(self):
        self.tiempo += MS_POR_PASO / 1000
        meta_ancho, meta_alto = self.tamano_meta()
        self.ancho_visto += (meta_ancho - self.ancho_visto) * 0.22
        self.alto_visto += (meta_alto - self.alto_visto) * 0.22
        if self.cerrando and abs(self.ancho_visto - meta_ancho) + abs(self.alto_visto - meta_alto) < 2:
            self.terminar_de_cerrar()
            return
        if self.paso == "corriendo" and self.pausa is None and self.restante() <= 0:
            self.siguiente_fase()
        self.ms_aviso = max(0, self.ms_aviso - MS_POR_PASO)
        self.ms_confirmar_cierre = max(0, self.ms_confirmar_cierre - MS_POR_PASO)
        if self.reenrollar and not self.ms_aviso and not self.underMouse():
            self.enrollada, self.reenrollar = True, False
        mascara = self.forma().toAlignedRect().adjusted(0, 0, 0, 2)
        if mascara != self.ultima_mascara:            # solo la isla recibe clics; lo de afuera pasa a tus ventanas
            self.setMask(QRegion(mascara))
            self.ultima_mascara = mascara
        self.update()

    def expresion(self):
        if self.ms_aviso > (SEGUNDOS_AVISO - 1.5) * 1000:
            return "sorprendido"
        if self.paso == "corriendo" and self.fase == "enfoque" and self.pausa is None:
            return "concentrado"
        return "normal"

    # ==================================================
    #  9.6 Dibujo
    # ==================================================
    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
        r = self.forma()
        camino = self.camino(r)
        pintor.setPen(Qt.NoPen)
        for i in range(12, 0, -2):
            pintor.setBrush(QColor(0, 0, 0, 12))
            pintor.drawPath(camino.translated(0, i * 0.6))
        degradado = QLinearGradient(r.topLeft(), r.bottomLeft())
        degradado.setColorAt(0, COLOR_VENTANILLA_FONDO.lighter(115))
        degradado.setColorAt(1, COLOR_VENTANILLA_FONDO)
        pintor.setBrush(degradado)
        pintor.drawPath(camino)
        _, _, ojos = self.tarjetas()
        pintar_vidrio(pintor, camino, r, self.tiempo, ojos if not self.enrollada else None)
        pintor.setBrush(Qt.NoBrush)
        pintor.setPen(QPen(QColor(255, 255, 255, 20), 1.2))
        pintor.drawPath(camino.translated(0, 1))

        contenido = self.contenido()
        pintor.setClipPath(camino)
        if self.cerrando or contenido < 1:            # transformándose: los ojos grandes en medio, como Brooh
            pintor.setOpacity(1 - contenido)
            pintar_ojos(pintor, QPointF(r.center().x(), min(r.height() * 0.42, 66)), 26 * min(1, r.height() / 156),
                        34 * min(1, r.height() / 156), self.apertura(), self.mirada(QPointF(r.center().x(), 60)))
        if contenido > 0:
            pintor.setOpacity(contenido)
            if self.enrollada:
                self.pintar_persiana(pintor, r)
            elif self.paso == "elegir":
                self.pintar_elegir(pintor, r)
            else:
                self.pintar_estudio(pintor, r)
        pintor.end()

    def apertura(self):
        return 0.12 if (self.tiempo % 4.6) > 4.45 else 1.0

    def mirada(self, centro):
        mouse = self.mapFromGlobal(QCursor.pos())
        return (limitar((mouse.x() - centro.x()) / 220, -1, 1) * 3, limitar((mouse.y() - centro.y()) / 160, -1, 1) * 2)

    def boton(self, pintor, zona, rect, dibujo, principal=False):
        """Un botón redondo con un dibujo sencillo (pausa, play, saltar, parar, cerrar, enrollar...)."""
        encima = self.zona_bajo_mouse == zona
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_LUZ if principal else (COLOR_BOTON_ENCIMA if encima else QColor(255, 255, 255, 18)))
        pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
        color = COLOR_SOBRE_LUZ if principal else (COLOR_TEXTO if encima else COLOR_TEXTO_SUAVE)
        lapiz = QPen(color, 1.6)
        lapiz.setCapStyle(Qt.RoundCap)
        lapiz.setJoinStyle(Qt.RoundJoin)
        pintor.setPen(lapiz)
        pintor.setBrush(color)
        c = rect.center()
        if dibujo == "pausa":
            pintor.drawLine(c + QPointF(-2.5, -4), c + QPointF(-2.5, 4))
            pintor.drawLine(c + QPointF(2.5, -4), c + QPointF(2.5, 4))
        elif dibujo == "play":
            pintor.drawPolygon(QPolygonF([c + QPointF(-3, -4.5), c + QPointF(4.5, 0), c + QPointF(-3, 4.5)]))
        elif dibujo in ("saltar", "anterior"):
            lado = 1 if dibujo == "saltar" else -1
            pintor.drawPolygon(QPolygonF([c + QPointF(-4 * lado, -4), c + QPointF(2 * lado, 0), c + QPointF(-4 * lado, 4)]))
            pintor.drawLine(c + QPointF(4 * lado, -4), c + QPointF(4 * lado, 4))
        elif dibujo == "parar":
            pintor.drawRoundedRect(QRectF(c.x() - 3.5, c.y() - 3.5, 7, 7), 1.2, 1.2)
        elif dibujo == "cerrar":
            pintor.drawLine(c + QPointF(-3.5, -3.5), c + QPointF(3.5, 3.5))
            pintor.drawLine(c + QPointF(-3.5, 3.5), c + QPointF(3.5, -3.5))
        elif dibujo == "enrollar":
            pintor.setBrush(Qt.NoBrush)
            pintor.drawPolyline([c + QPointF(-4, 2), c + QPointF(0, -2), c + QPointF(4, 2)])
        elif dibujo == "diseno":
            pintor.setBrush(Qt.NoBrush)
            pintor.drawLine(c + QPointF(-4.5, -2), c + QPointF(4.5, -2))
            pintor.drawPolyline([c + QPointF(2.5, -4), c + QPointF(4.5, -2), c + QPointF(2.5, 0)])
            pintor.drawLine(c + QPointF(4.5, 2.5), c + QPointF(-4.5, 2.5))
            pintor.drawPolyline([c + QPointF(-2.5, 0.5), c + QPointF(-4.5, 2.5), c + QPointF(-2.5, 4.5)])

    def tarjeta(self, pintor, caja):
        pintor.setPen(QPen(QColor(255, 255, 255, 18), 1))
        pintor.setBrush(QColor(255, 255, 255, 10))
        pintor.drawRoundedRect(caja, 16, 16)

    def pintar_estudio(self, pintor, r):
        musica, reloj, ojos = self.tarjetas()
        feliz = (self.fase != "enfoque" or self.paso == "terminado") and self.ms_aviso < (SEGUNDOS_AVISO - 1.5) * 1000
        pintar_ojos(pintor, ojos, 20, 28, self.apertura(), self.mirada(ojos), feliz=feliz, expresion=self.expresion())
        if musica is not None:
            self.pintar_musica(pintor, musica)
        self.pintar_reloj(pintor, reloj)
        for zona, dibujo in (("diseno", "diseno"), ("enrollar", "enrollar"), ("cerrar", "cerrar")):
            self.boton(pintor, zona, self.zonas(False)[zona], dibujo)
        ayudas = {"diseno": "Cambiar el diseño", "enrollar": "Enrollar (no estorba)", "cerrar": "Terminar"}
        texto = self.aviso if self.ms_aviso else ayudas.get(self.zona_bajo_mouse, "")
        if texto:
            pintor.setFont(self.fuente_negrita if self.ms_aviso else self.fuente_chica)
            pintor.setPen(COLOR_LUZ if self.ms_aviso else COLOR_TEXTO_SUAVE)
            cajas = [c for c in (musica, reloj) if c is not None]
            izquierda = max([c.right() for c in cajas if c.center().x() < ojos.x()], default=r.left())
            derecha = min([c.left() for c in cajas if c.center().x() > ojos.x()], default=r.right())
            ancho = derecha - izquierda
            pintor.drawText(QRectF(ojos.x() - ancho / 2 + 4, ojos.y() + 22, ancho - 8, 34),
                            Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, texto)

    def pintar_musica(self, pintor, caja):
        self.tarjeta(pintor, caja)
        disponible, hay = self.musica.get("disponible"), self.musica.get("hay")
        if not hay:
            nota = QPointF(caja.left() + 30, caja.center().y())
            lapiz = QPen(COLOR_TEXTO_GRIS, 1.8)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.setBrush(Qt.NoBrush)
            pintor.drawLine(nota + QPointF(5, -16), nota + QPointF(5, 6))
            pintor.drawLine(nota + QPointF(5, -16), nota + QPointF(14, -12))
            pintor.drawEllipse(nota + QPointF(0, 7), 5, 4)
            if disponible is False:
                titulo, detalle = "Música no disponible", "Falta un complemento:\nabre Brooh con probar.bat"
            elif disponible is None:
                titulo, detalle = "Buscando música…", ""
            else:
                titulo, detalle = "Sin música", "Abre Spotify y pon algo\npara estudiar 🎧"
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(caja.left() + 52, caja.top() + 26, caja.width() - 60, 18), Qt.AlignLeft, titulo)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(caja.left() + 52, caja.top() + 46, caja.width() - 60, 34), Qt.AlignLeft, detalle)
            return
        arte = QRectF(caja.left() + 12, caja.top() + 12, 50, 50)
        forma = QPainterPath()
        forma.addRoundedRect(arte, 10, 10)
        pintor.save()
        pintor.setClipPath(forma, Qt.IntersectClip)
        if self.portada is not None:
            pintor.drawImage(arte, self.portada)
        else:                                          # sin portada: un cuadro de color con una nota
            degradado = QLinearGradient(arte.topLeft(), arte.bottomRight())
            degradado.setColorAt(0, QColor(255, 140, 90))
            degradado.setColorAt(1, QColor(150, 60, 160))
            pintor.fillRect(arte, degradado)
        pintor.restore()
        x = arte.right() + 10
        ancho = int(caja.right() - x - 10)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x, caja.top() + 12, ancho, 18), Qt.AlignLeft,
                        pintor.fontMetrics().elidedText(self.musica.get("titulo", ""), Qt.ElideRight, ancho))
        detalle = " · ".join(t for t in (self.musica.get("artista", ""), self.nombre_app()) if t)
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(x, caja.top() + 30, ancho, 16), Qt.AlignLeft,
                        pintor.fontMetrics().elidedText(detalle, Qt.ElideRight, ancho))
        zonas = self.zonas(False)
        for zona, dibujo in (("m_anterior", "anterior"), ("m_pausa", "pausa" if self.musica.get("sonando") else "play"),
                             ("m_siguiente", "saltar")):
            if zona in zonas:
                self.boton(pintor, zona, zonas[zona], dibujo)
        duracion = self.musica.get("duracion", 0.0)
        if duracion > 0:
            barra = QRectF(caja.left() + 14, caja.bottom() - 22, caja.width() - 28, 3.5)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(255, 255, 255, 30))
            pintor.drawRoundedRect(barra, 2, 2)
            pintor.setBrush(QColor(240, 240, 245))
            pintor.drawRoundedRect(QRectF(barra.left(), barra.top(), barra.width() * self.posicion_musica() / duracion, 3.5), 2, 2)
            pintor.setFont(self.fuente_etiqueta)
            pintor.setPen(COLOR_TEXTO_GRIS)
            pintor.drawText(QRectF(barra.left(), barra.bottom() + 3, 60, 12), Qt.AlignLeft, self.texto_tiempo(self.posicion_musica()))
            pintor.drawText(QRectF(barra.right() - 60, barra.bottom() + 3, 60, 12), Qt.AlignRight, self.texto_tiempo(duracion))

    def pintar_reloj(self, pintor, caja):
        self.tarjeta(pintor, caja)
        color = COLOR_VERDE if self.paso == "terminado" else globals()["COLOR_" + COLOR_FASE[self.fase]]
        centro, radio = QPointF(caja.left() + 48, caja.center().y()), 34
        anillo = QRectF(centro.x() - radio, centro.y() - radio, 2 * radio, 2 * radio)
        pintor.setBrush(Qt.NoBrush)
        pintor.setPen(QPen(QColor(255, 255, 255, 25), 5.5))
        pintor.drawEllipse(anillo)
        lapiz = QPen(color if self.pausa is None or self.paso == "terminado" else COLOR_TEXTO_GRIS, 5.5)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        falta = 1.0 if self.paso == "terminado" else self.restante() / max(1, self.duracion_fase)
        pintor.drawArc(anillo, 90 * 16, int(360 * 16 * falta))          # el anillo se va vaciando
        if self.paso == "terminado":                    # una palomita en vez del tiempo
            lapiz = QPen(COLOR_VERDE, 4)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawLine(centro + QPointF(-11, 0), centro + QPointF(-3, 8))
            pintor.drawLine(centro + QPointF(-3, 8), centro + QPointF(12, -9))
        else:
            pintor.setFont(self.fuente_reloj)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(anillo, Qt.AlignCenter, self.texto_tiempo())
        x = caja.left() + 92
        pintor.setFont(self.fuente_etiqueta)
        pintor.setPen(color)
        terminado = self.paso == "terminado"
        pintor.drawText(QRectF(x, caja.top() + 16, caja.right() - x - 6, 14), Qt.AlignLeft,
                        "¡TERMINASTE!" if terminado else ("EN PAUSA" if self.pausa is not None else NOMBRE_FASE[self.fase]))
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(x, caja.top() + 31, caja.right() - x - 6, 14), Qt.AlignLeft,
                        f"{self.sesiones} de {self.sesiones} sesiones" if terminado else f"Sesión {self.sesion} de {self.sesiones}")
        hechas = self.sesiones if terminado else self.sesion - 1 + (0 if self.fase == "enfoque" else 1)
        separacion = min(13.0, (caja.right() - x - 14) / max(1, self.sesiones))
        for k in range(self.sesiones):
            pintor.setPen(Qt.NoPen)
            actual = k == self.sesion - 1 and self.fase == "enfoque" and not terminado
            pintor.setBrush(color if k < hechas else (con_transparencia(color, 110) if actual else QColor(255, 255, 255, 30)))
            pintor.drawEllipse(QPointF(x + 5 + k * separacion, caja.top() + 55), 3.6, 3.6)
        zonas = self.zonas(False)
        botones = ((("t_otra", "play"), ("t_parar", "parar")) if terminado else
                   (("t_pausa", "pausa" if self.pausa is None else "play"), ("t_saltar", "saltar"), ("t_parar", "parar")))
        for zona, dibujo in botones:
            self.boton(pintor, zona, zonas[zona], dibujo)

    def pintar_elegir(self, pintor, r):
        pintar_ojos(pintor, QPointF(r.center().x(), 20), 8, 11, self.apertura(), self.mirada(QPointF(r.center().x(), 20)))
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(r.left(), 30, r.width(), 20), Qt.AlignCenter, "¿Cuánto quieres estudiar?")
        zonas = self.zonas(False)
        opciones = {"clasico": ("25 / 5", "Clásico"), "largo": ("50 / 10", "Largo"),
                    "personal": (f"{self.personal[0]} / {self.personal[1]}", "A tu gusto")}
        for clave, (grande, chico) in opciones.items():
            caja = zonas[f"ritmo_{clave}"]
            elegido, encima = self.ritmo == clave, self.zona_bajo_mouse == f"ritmo_{clave}"
            pintor.setPen(QPen(COLOR_LUZ, 1.4) if elegido else Qt.NoPen)
            pintor.setBrush(con_transparencia(COLOR_LUZ, 45) if elegido else (COLOR_BOTON_ENCIMA if encima else QColor(255, 255, 255, 16)))
            pintor.drawRoundedRect(caja, 12, 12)
            pintor.setFont(self.fuente_titulo)
            pintor.setPen(COLOR_LUZ if elegido else COLOR_TEXTO)
            pintor.drawText(QRectF(caja.left(), caja.top() + 3, caja.width(), 20), Qt.AlignCenter, grande)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(caja.left(), caja.top() + 23, caja.width(), 16), Qt.AlignCenter, chico)
        columnas = (r.left() + 34, r.center().x() + 12)
        if self.ritmo == "personal":                  # Enfoque − 30 +   Descanso − 5 +
            for nombre, i, x in (("enfoque", 0, columnas[0]), ("descanso", 1, columnas[1])):
                self.pintar_ajuste(pintor, zonas, nombre, nombre.capitalize(), f"{self.personal[i]} min", x, 104)
        else:
            enfoque, descanso = RITMOS[self.ritmo]
            pintor.setFont(self.fuente_chica)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(r.left(), 104, r.width(), 20), Qt.AlignCenter,
                            f"{enfoque} min de estudio · {descanso} de descanso")
        self.pintar_ajuste(pintor, zonas, "sesiones", "Sesiones", str(self.sesiones), columnas[0], 134)
        x = columnas[1]                                # Alarma  ◂ Campanita ▸  ▶
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(x, 134, 50, 20), Qt.AlignLeft | Qt.AlignVCenter, "Alarma")
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x + 72, 134, 78, 20), Qt.AlignCenter, dict(ALARMAS)[self.alarma])
        for zona, dibujo in (("alarma_ant", "anterior_flecha"), ("alarma_sig", "siguiente_flecha"), ("alarma_probar", "play")):
            caja = zonas[zona]
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_BOTON_ENCIMA if self.zona_bajo_mouse == zona else QColor(255, 255, 255, 20))
            pintor.drawRoundedRect(caja, 8, 8)
            lapiz = QPen(COLOR_LUZ if zona == "alarma_probar" else COLOR_TEXTO, 1.6)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            c = caja.center()
            if dibujo == "play":
                pintor.setBrush(COLOR_LUZ)
                pintor.drawPolygon(QPolygonF([c + QPointF(-3, -4.5), c + QPointF(4.5, 0), c + QPointF(-3, 4.5)]))
            else:
                lado = -1 if dibujo == "anterior_flecha" else 1
                pintor.drawPolyline([c + QPointF(-2 * lado, -4), c + QPointF(2 * lado, 0), c + QPointF(-2 * lado, 4)])
        caja = zonas["empezar"]
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_LUZ_ENCIMA if self.zona_bajo_mouse == "empezar" else COLOR_LUZ)
        pintor.drawRoundedRect(caja, 12, 12)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_SOBRE_LUZ)
        pintor.drawText(caja, Qt.AlignCenter, "Empezar")
        self.boton(pintor, "cerrar", zonas["cerrar"], "cerrar")

    def pintar_ajuste(self, pintor, zonas, nombre, etiqueta, valor, x, y):
        """Una fila 'Etiqueta  −  valor  +'."""
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(x, y, 68, 20), Qt.AlignLeft | Qt.AlignVCenter, etiqueta)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x + 92, y, 32, 20), Qt.AlignCenter, valor.split()[0])
        for signo in ("menos", "mas"):
            caja = zonas[f"{nombre}_{signo}"]
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_BOTON_ENCIMA if self.zona_bajo_mouse == f"{nombre}_{signo}" else QColor(255, 255, 255, 20))
            pintor.drawRoundedRect(caja, 8, 8)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(caja, Qt.AlignCenter, "−" if signo == "menos" else "+")

    def pintar_persiana(self, pintor, r):
        """Enrollada: ojitos · 18:42 · ENFOQUE · ♪ canción, y una línea de progreso abajo."""
        color = globals()["COLOR_" + COLOR_FASE[self.fase]] if self.paso == "corriendo" else COLOR_LUZ
        pintar_ojos(pintor, QPointF(r.left() + 24, r.center().y() - 1), 4.5, 7, self.apertura(), (0, 0),
                    feliz=self.paso == "corriendo" and self.fase != "enfoque")
        x = r.left() + 44
        if self.paso == "terminado":
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(COLOR_VERDE)
            pintor.drawText(QRectF(x, r.top(), 160, r.height() - 2), Qt.AlignLeft | Qt.AlignVCenter, "✓ ¡Terminaste!")
            x += 110
        if self.paso == "corriendo":
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(COLOR_TEXTO)
            tiempo = ("⏸ " if self.pausa is not None else "") + self.texto_tiempo()
            pintor.drawText(QRectF(x, r.top(), 70, r.height() - 2), Qt.AlignLeft | Qt.AlignVCenter, tiempo)
            x += pintor.fontMetrics().horizontalAdvance(tiempo) + 8
            pintor.setFont(self.fuente_etiqueta)
            pintor.setPen(color)
            nombre = NOMBRE_FASE[self.fase].split()[0]
            pintor.drawText(QRectF(x, r.top(), 90, r.height() - 2), Qt.AlignLeft | Qt.AlignVCenter, nombre)
            x += pintor.fontMetrics().horizontalAdvance(nombre) + 10
        if self.musica.get("hay") and self.diseno != "solo_reloj":
            pintor.setFont(self.fuente_chica)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            cancion = "♪ " + " — ".join(t for t in (self.musica.get("titulo"), self.musica.get("artista")) if t)
            pintor.drawText(QRectF(x, r.top(), r.right() - x - 14, r.height() - 2), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(cancion, Qt.ElideRight, int(r.right() - x - 14)))
        if self.paso == "corriendo":
            hecho = 1 - self.restante() / max(1, self.duracion_fase)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(color)
            pintor.drawRoundedRect(QRectF(r.left() + 14, r.bottom() - 4, (r.width() - 28) * hecho, 2.5), 1.2, 1.2)


# ------------------------------------------------------------------
#  ARRANQUE
# ------------------------------------------------------------------
if __name__ == "__main__":
    preparar_registro()
    print("Iniciando Brooh..." + ("  [modo depuración]" if MODO_DEPURACION else ""))
    if ARGUMENTO_INICIO_WINDOWS in sys.argv:   # lo abrió Windows al encender: esperar a que el escritorio esté listo
        esperar_escritorio()
    if inicio_automatico_activo():             # actualiza el comando guardado (los viejos no esperaban)
        poner_inicio_automatico(True)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)   # sigue vivo aunque cierres el selector de archivos
    brooh = Brooh()
    brooh.show()
    sys.exit(app.exec())
