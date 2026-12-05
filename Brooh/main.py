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
import re  # buscar patrones en texto (ej. «1 hora» en el modo enfoque)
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
from PySide6.QtCore import QDate, QTime, QLocale, QTimeZone   # isla Hoy: hora, fecha y zona horaria
from PySide6.QtCore import QStandardPaths                    # Captura: la carpeta Imágenes
from PySide6.QtCore import QProcess                          # Ajustes: reiniciar Brooh para cambiar su tamaño
from PySide6.QtCore import QPoint                            # Mac: recordar dónde debe estar la ventana de Brooh
from PySide6.QtGui import (
    QPixmap, QPainter, QColor, QFont, QPainterPath, QPen, QCursor,
    QGuiApplication, QDesktopServices, QRegion, QIcon, QRadialGradient, QLinearGradient, QPolygonF, QImage, QBitmap,
    QPdfWriter, QPageSize, QPageLayout, QFontMetricsF,
    QBrush, QConicalGradient     # relieve 3D del modo enfoque
)
from PySide6.QtWidgets import QApplication, QWidget, QFileDialog, QSystemTrayIcon, QMenu, QLineEdit
from PySide6.QtWidgets import QMessageBox, QInputDialog   # preguntas (Modo juego, ciudad del clima)
from PySide6.QtWidgets import QDialog, QCalendarWidget, QVBoxLayout   # Tareas: elegir otra fecha
from PySide6.QtMultimedia import QSoundEffect

# Cuando es .exe, PyInstaller guarda las imágenes en sys._MEIPASS
CARPETA = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
# ---------------------------------------------------------------------------------------------------#



# ------------------------------------------------------------------
#  1. AJUSTES (Cambiar si queremos )
# ------------------------------------------------------------------
# --- Tamaños (en píxeles) ---
VENTANA_ANCHO, VENTANA_ALTO = 1400, 180          # la ventana real; NO cambia de tamaño, solo se anima lo de adentro
LIENZO_ANCHO = 400                              # Brooh mide 400 de ancho; los lados (transparentes) son para las islas
LIENZO_X = (VENTANA_ANCHO - LIENZO_ANCHO) / 2   # dónde empieza Brooh dentro de la ventana
TAMANO_DORMIDO = (100, 46)                      # zona de Brooh dormido (ancho, alto), incluye la sombra
TAMANO_DESPIERTO = (360, 156)                   # la pantalla cuando Brooh despierta (ancho, alto)
MARGEN_SUPERIOR = 0                             # separación con el borde de arriba (modo fijo)
ES_MAC = sys.platform == "darwin"               # Brooh también corre en Mac (ver docs/desarrollo.md)
try:                                            # certificados de internet: sin esto, en la app de Mac el clima
    import certifi                              # (y la portada de Spotify) fallaban con "CERTIFICATE_VERIFY_FAILED"
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
except Exception:
    pass
VERSION = "1.0.0-beta.2"                        # la versión publicada (igual que en CHANGELOG.md)
NOMBRE_VERSION = "1.0 Beta 2"
FUENTE_UI = "Helvetica Neue" if ES_MAC else "Segoe UI"   # la letra del sistema en cada uno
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
        "isla_arriba": (30, 31, 38),           # el material de las islas (degradado de arriba a abajo)
        "isla_abajo": (19, 20, 25),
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
        "isla_arriba": (232, 234, 239),
        "isla_abajo": (218, 221, 228),
    },
}


# Los colores del tema actual (aplicar_tema() los llena; aquí solo se declaran para que el editor los conozca)
COLOR_LUZ = COLOR_LUZ_ENCIMA = COLOR_SOBRE_LUZ = COLOR_OJO = COLOR_BRILLO_OJOS = COLOR_TEXTO =\
COLOR_TEXTO_SUAVE = COLOR_TEXTO_GRIS = COLOR_ROJO = COLOR_BOTON = COLOR_BOTON_ENCIMA =\
COLOR_ACTIVO_FONDO = COLOR_LINEA = COLOR_BARRA_FONDO = COLOR_BARRA_BORDE = COLOR_ETIQUETA_FONDO =\
COLOR_ETIQUETA_BORDE = COLOR_RESALTE = COLOR_SOLTAR_FONDO = COLOR_INTERRUPTOR_APAGADO =\
COLOR_PERILLA = COLOR_Z = COLOR_VERDE = COLOR_VENTANILLA_FONDO = COLOR_VENTANILLA_PANEL =\
COLOR_ISLA_ARRIBA = COLOR_ISLA_ABAJO = None


# Estilos (Ajustes → Apariencia). Cada estilo cambia TODO: el tema (claro u oscuro), Brooh, las islas y las ventanas.
#   formal   → blanco y negro, claro y sobrio (para la oficina)
#   estandar → el Brooh original, oscuro con azul
#   pastel   → claro y divertido, en el color que elijas (rosa, lila, durazno, menta o cielo)
ESTILOS = [("formal", "Formal"), ("estandar", "Estándar"), ("pastel", "Pastel")]
TEMA_DE_ESTILO = {"formal": "claro", "estandar": "oscuro", "pastel": "claro"}
COLORES_PASTEL = [("rosa", "Rosa", (226, 96, 156)), ("lila", "Lila", (146, 104, 222)),
                  ("durazno", "Durazno", (236, 128, 88)), ("menta", "Menta", (34, 166, 136)),
                  ("cielo", "Cielo", (66, 146, 230))]
COLOR_PASTEL_ACTUAL = "rosa"


def _mezcla(a, b, cuanto):
    return tuple(int(round(x + (y - x) * cuanto)) for x, y in zip(a, b))


def cambios_pastel(color):
    """El estilo Pastel se arma desde UN color: fondos casi blancos teñidos de él y el acento en él."""
    blanco = (255, 255, 255)
    return {"luz": color, "luz_encima": _mezcla(color, blanco, 0.22), "sobre_luz": blanco,
            "ojo": _mezcla(color, (30, 20, 40), 0.55), "texto": _mezcla((34, 30, 44), color, 0.18),
            "texto_suave": _mezcla((100, 92, 112), color, 0.22), "texto_gris": _mezcla((150, 142, 160), color, 0.2),
            "boton": _mezcla(blanco, color, 0.12), "boton_encima": _mezcla(blanco, color, 0.2),
            "activo_fondo": _mezcla(blanco, color, 0.16), "linea": _mezcla(blanco, color, 0.26),
            "barra_fondo": _mezcla(blanco, color, 0.09), "etiqueta_fondo": _mezcla(blanco, color, 0.03),
            "interruptor_apagado": _mezcla(blanco, color, 0.3), "z": _mezcla(color, (40, 20, 40), 0.25),
            "ventanilla_fondo": _mezcla(blanco, color, 0.04), "ventanilla_panel": _mezcla(blanco, color, 0.1),
            "isla_arriba": _mezcla(blanco, color, 0.07), "isla_abajo": _mezcla(blanco, color, 0.16)}


CAMBIOS_DE_ESTILO = {
    "formal": {
        # Blanco: papel y grafito. Grises con contraste, acento negro, sin brillos de color.
        "claro": {"luz": (28, 28, 30), "luz_encima": (64, 64, 68), "sobre_luz": (255, 255, 255),
                  "ojo": (24, 24, 26), "texto": (20, 20, 22), "texto_suave": (88, 88, 94), "texto_gris": (138, 138, 144),
                  "rojo": (186, 46, 46), "boton": (234, 234, 236), "boton_encima": (220, 220, 224),
                  "activo_fondo": (226, 226, 230), "linea": (206, 206, 210), "barra_fondo": (240, 240, 242),
                  "barra_borde": (0, 0, 0, 26), "etiqueta_fondo": (250, 250, 250), "etiqueta_borde": (0, 0, 0, 30),
                  "interruptor_apagado": (200, 200, 204), "z": (60, 60, 64), "verde": (40, 40, 44),
                  "ventanilla_fondo": (246, 246, 247), "ventanilla_panel": (232, 232, 235),
                  "isla_arriba": (246, 246, 247), "isla_abajo": (228, 228, 231)},
        # Negro: ébano y plata. Negro profundo, texto blanco, acento plateado.
        "oscuro": {"luz": (232, 232, 236), "luz_encima": (255, 255, 255), "sobre_luz": (12, 12, 14),
                   "ojo": (244, 244, 246), "brillo_ojos": (170, 170, 176), "texto": (238, 238, 240),
                   "texto_suave": (160, 160, 166), "texto_gris": (112, 112, 118), "rojo": (232, 96, 96),
                   "boton": (24, 24, 26), "boton_encima": (38, 38, 42), "activo_fondo": (32, 32, 36), "linea": (52, 52, 56),
                   "barra_fondo": (12, 12, 13), "barra_borde": (255, 255, 255, 20), "etiqueta_fondo": (26, 26, 28),
                   "interruptor_apagado": (48, 48, 52), "z": (210, 210, 214), "verde": (226, 226, 230),
                   "ventanilla_fondo": (8, 8, 9), "ventanilla_panel": (20, 20, 22),
                   "isla_arriba": (22, 22, 24), "isla_abajo": (8, 8, 9)},
    },
}
TONOS_FORMAL = [("blanco", "Blanco"), ("negro", "Negro")]
TEMA_ACTUAL = "oscuro"
# Las ventanas (Ajustes, Manual, Políticas): color de arriba y de abajo de la tarjeta
FONDO_VENTANAS = {"estandar": ((36, 38, 48), (20, 21, 27)), "formal": ((250, 250, 251), (236, 236, 238)),
                  "formal_negro": ((26, 26, 28), (8, 8, 9))}
ESTILO_ACTUAL = "estandar"


def ventana_clara():
    return TEMA_ACTUAL == "claro"


def color_ventana(clave, alfa=None):
    """Colores de texto y vidrio de las ventanas propias, según si el estilo es claro u oscuro."""
    if clave == "vidrio":                                  # capas encima del fondo (filas, canales, brillos)
        return QColor(255, 255, 255, alfa) if not ventana_clara() else QColor(0, 0, 0, int(alfa * 0.55))
    if clave == "canal":
        return QColor(0, 0, 0, 80) if not ventana_clara() else QColor(0, 0, 0, 22)
    oscuro = {"texto": (236, 238, 244), "suave": (170, 174, 188), "tenue": (120, 126, 140)}
    claro = {"texto": (22, 22, 28), "suave": (92, 92, 104), "tenue": (140, 140, 150)}
    if ESTILO_ACTUAL == "pastel":
        claro = {k: _mezcla(v, COLORES_PASTEL_DICT.get(COLOR_PASTEL_ACTUAL, (226, 96, 156)), 0.18) for k, v in claro.items()}
    return QColor(*(claro if ventana_clara() else oscuro)[clave])


COLORES_PASTEL_DICT = {c: rgb for c, _, rgb in COLORES_PASTEL}


def fondo_ventanas():
    if ESTILO_ACTUAL == "pastel":
        color = COLORES_PASTEL_DICT.get(COLOR_PASTEL_ACTUAL, (226, 96, 156))
        return _mezcla((255, 255, 255), color, 0.05), _mezcla((255, 255, 255), color, 0.14)
    if ESTILO_ACTUAL == "formal" and TEMA_ACTUAL == "oscuro":
        return FONDO_VENTANAS["formal_negro"]
    return FONDO_VENTANAS.get(ESTILO_ACTUAL, FONDO_VENTANAS["estandar"])


def aplicar_tema(nombre, estilo=None, color_pastel=None):
    """Crea las variables COLOR_LUZ, COLOR_TEXTO... con los colores del tema elegido (y su estilo).
    Ejemplo: "luz" -> COLOR_LUZ. Todo el dibujo usa estas variables, por eso cambia de golpe."""
    global ESTILO_ACTUAL, COLOR_PASTEL_ACTUAL, TEMA_ACTUAL
    TEMA_ACTUAL = nombre
    if estilo is not None:
        ESTILO_ACTUAL = estilo if estilo in TEMA_DE_ESTILO else "estandar"
    if color_pastel in COLORES_PASTEL_DICT:
        COLOR_PASTEL_ACTUAL = color_pastel
    colores = dict(TEMAS[nombre])
    if ESTILO_ACTUAL == "pastel" and nombre == "claro":
        colores.update(cambios_pastel(COLORES_PASTEL_DICT[COLOR_PASTEL_ACTUAL]))
    else:
        colores.update(CAMBIOS_DE_ESTILO.get(ESTILO_ACTUAL, {}).get(nombre, {}))
    for clave, valor in colores.items():
        globals()["COLOR_" + clave.upper()] = QColor(*valor) if valor else None


aplicar_tema("oscuro")


def siempre_visible_en_mac(ventana):
    """En Mac: las ventanas 'Tool' se esconden cuando usas otra app y macOS les dibuja una sombra (el
    'óvalo negro' de los bordes de luz). Brooh y sus islas deben quedarse, sin sombra y en TODOS los escritorios."""
    if ES_MAC:
        ventana.setAttribute(Qt.WA_MacAlwaysShowToolWindow, True)
        ventana.setWindowFlag(Qt.NoDropShadowWindowHint, True)
        QTimer.singleShot(0, lambda: en_todos_los_escritorios(ventana))


def permiso_de_pantalla_mac():
    """Mac: para fotografiar la pantalla (Captura) macOS pide «Grabación de pantalla». La primera vez sale
    su ventana de permiso; devuelve True si ya está dado."""
    try:
        import Quartz
        if Quartz.CGPreflightScreenCaptureAccess():
            return True
        Quartz.CGRequestScreenCaptureAccess()
        return False
    except Exception:
        return True                                   # sin el complemento: intentamos igual


def traer_brooh_al_frente():
    """Mac: Brooh vive sin ícono en el Dock; para que un cuadro (ej. la ciudad del clima) salga al frente
    hay que activar la app primero."""
    if not ES_MAC:
        return
    try:
        from AppKit import NSApp
        NSApp.activateIgnoringOtherApps_(True)
    except Exception:
        pass


def en_todos_los_escritorios(ventana):
    """Mac: que la ventana aparezca en todos los escritorios (Spaces) y sobre apps en pantalla completa."""
    if not ES_MAC:
        return
    try:
        import objc
        from AppKit import NSStatusWindowLevel
        vista = objc.objc_object(c_void_p=int(ventana.winId()))
        nsventana = vista.window()
        # 1 = en todos los escritorios, 16 = fija (no se mueve con Mission Control), 256 = sobre pantalla completa
        nsventana.setCollectionBehavior_(1 | 16 | 256)
        nsventana.setLevel_(NSStatusWindowLevel)
        nsventana.setHasShadow_(False)
    except Exception as error:
        registro.info("Mac: no pude poner la ventana en todos los escritorios (%s)", error)


def arriba_de_la_pantalla(pantalla=None):
    """Dónde empieza la pantalla arriba. En Mac, debajo de la barra de menús (ahí no se puede dibujar)."""
    pantalla = pantalla or QGuiApplication.primaryScreen()
    return (pantalla.availableGeometry() if ES_MAC else pantalla.geometry()).top()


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
    {"id": "enfoque", "icono": "reloj", "nombre": "Modo enfoque", "listo": True,
    "descripcion": "Dile qué vas a hacer: te cuida, te recuerda y pinta tu pantalla de azul"},
    {"id": "recordatorios", "icono": "bell", "nombre": "Recordatorios",
    "descripcion": "Brooh te avisará a la hora que le digas"},
    {"id": "tareas", "icono": "check", "nombre": "Tareas y entregas", "listo": True,
    "descripcion": "Tus pendientes con fecha de entrega"},
    {"id": "captura", "icono": "tijera", "nombre": "Captura inteligente", "listo": True,
    "descripcion": "Recorta la pantalla y copia su texto"},
    {"id": "ia", "icono": "chat", "nombre": "Brooh IA", "listo": True,
    "descripcion": "Pregúntale lo que sea: piensa en tu PC (gratis y privado) o en la nube"},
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


def resorte(valor, velocidad, meta, fuerza=0.03, freno=0.84, minimo=-0.25, maximo=1.0):
    """Un paso de un resorte: el valor persigue la meta, se pasa un poquito y rebota (como gelatina).
    Devuelve (valor, velocidad). Se queda quieto cuando ya llegó."""
    velocidad = (velocidad + (meta - valor) * fuerza) * freno
    valor = min(maximo, max(minimo, valor + velocidad))
    if abs(meta - valor) < 0.002 and abs(velocidad) < 0.002:
        return meta, 0.0
    return valor, velocidad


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
    ("enfoque", "reloj", 117, "Modo enfoque"),
    ("captura", "tijera", 153, "Captura inteligente"),
    ("ia", "chat", 189, "Brooh IA (Ctrl + Shift + Espacio)"),
    ("opciones", "gear", 243, "Ajustes"),
    ("salir", "power", 279, "Salir"),
]
BARRA_SEPARADOR_X = 216
BARRA_FONDO = (60, 300)                         # dónde empieza y termina el fondo de la barra (x)
TAREAS_ACTIVAS = False          # "Tareas y entregas" está en pausa (esperando una idea mejor); tus datos no se borran                         # dónde empieza y termina el fondo de la barra (x)

# Botones de "Vista" en la pantalla de Opciones: (zona, símbolo, texto)
OPCIONES_VISTA = [("tema", "◐", "Tema"), ("estilo_musica", "♪", "Música"), ("centrar", "◎", "Centrar"),
                  ("ocultar", "-", "Ocultar")]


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
    "musica": True,              # mostrar tu música (Spotify...) en Brooh dormido y despierto
    "estilo_musica": "ritmo",    # "ritmo" (islas: Brooh se mueve con la música) o "clasica" (alitas y panel)
    "hoy": True,                 # la isla Hoy (hora, fecha y clima) junto a Brooh dormido
    "ciudad_clima": None,        # None = la de tu zona horaria de Windows
    "rendimiento": True,         # la isla Rendimiento (CPU, GPU, RAM, red, disco)
    "modo_juego": False,         # barra de FPS al jugar (usa PresentMon; pide un permiso una vez)
    "islas_arriba": "siempre",   # si una ventana usa la parte de arriba (Chrome, Word...): "siempre", "discretas" o "escondidas"
    "enrollado": False,          # botón rápido ▴: Brooh enrollado, solo se asoman sus ojitos
    "islas_guardadas": False,    # botón rápido: islas guardadas en rayitas (aunque no haya ventanas arriba)
    "no_molestar": False,        # botón rápido 🌙: no despierta al pasar el mouse ni manda avisos
    "aviso_tareas": None,        # el día en que ya avisó las entregas (para avisar solo una vez al día)
    "tablero": False,            # (quitado en 1.0 Beta 2) el tablero de racha/nivel al despertar
    "habla": True,               # Brooh dice cositas con burbujitas (ánimo, recordatorios)
    "sonidos": True,             # sonidito al tocar botones e interruptores
    "estilo": "estandar",        # formal (blanco y negro) / estandar / pastel
    "color_pastel": "rosa",      # el color del estilo Pastel
    "formal_tono": "blanco",     # el estilo Formal: blanco o negro
    "sonido_estilo": "suave",    # el paquete de sonidos (ver PAQUETES_SONIDO)
    "volumen_sonidos": "medio",  # bajo / medio / alto
    "vista_islas": {},           # cuánto muestra cada isla: "poco", "normal" o "mucho"
    "ultima_app_musica": None,   # tu app de música (para la isla "Abrir Spotify" cuando la cierras)
    "luz_enfoque": "auto",       # luz del modo enfoque: "auto" (según la hora) o una franja fija
    "intensidad_enfoque": "media",   # "suave", "media" o "fuerte"
    "pantalla_foco": True,       # bordes de luz en la pantalla durante el enfoque
    "cerrar_distracciones": True,    # el escudo cierra TikTok, Shorts... (si no, solo avisa)
    "lado_enfoque": "izquierda", # la isla de enfoque: junto a la música o junto a Hoy
    "brooh_calido": True,        # de noche los ojos de Brooh se vuelven cálidos
    "intro": True,               # la pantalla de inicio al abrir Brooh
    "escala": "estandar",        # tamaño de Brooh: "pequeno", "estandar", "grande" o "ultra"
    "politicas": None,           # la versión de las políticas que aceptaste (se pregunta una sola vez)
    "version_config": 4,         # sube cuando un cambio necesita arreglar configuraciones viejas (ver cargar_config)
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
        if guardada.get("version_config", 1) < 2:
            # v2 (2026-12-01): llegan las islas. Las configuraciones viejas guardaron "clasica" sin que nadie
            # la escogiera (se guarda todo junto), así que una sola vez pasamos a "ritmo".
            config["estilo_musica"] = "ritmo"
            config["version_config"] = 2
        if guardada.get("version_config", 1) < 3:
            # v3 (2026-12-01): las islas siempre se ven; guardarlas con ventanas arriba es una opción que tú eliges
            config["islas_arriba"] = "siempre"
            config["version_config"] = 3
        if guardada.get("version_config", 1) < 4:
            # v4 (1.0 Beta 2): el tablero se quitó (se veía confuso al despertar)
            config["tablero"] = False
            config["version_config"] = 4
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


AGENTE_MAC = Path.home() / "Library" / "LaunchAgents" / "com.brooh.app.plist"   # "Iniciar con tu Mac"


def inicio_automatico_activo():
    if ES_MAC:
        return AGENTE_MAC.exists()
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
    if ES_MAC:                                  # en Mac: un "LaunchAgent" (lo que usa macOS para abrir apps al entrar)
        try:
            if not activar:
                AGENTE_MAC.unlink(missing_ok=True)
                return True
            if getattr(sys, "frozen", False):
                programa = [sys.executable]
            else:
                programa = [sys.executable, str(Path(__file__).resolve())]
            argumentos = "".join(f"<string>{a}</string>" for a in programa)
            AGENTE_MAC.parent.mkdir(parents=True, exist_ok=True)
            AGENTE_MAC.write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                  '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                                  '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0"><dict>'
                                  '<key>Label</key><string>com.brooh.app</string>'
                                  f'<key>ProgramArguments</key><array>{argumentos}</array>'
                                  '<key>RunAtLoad</key><true/></dict></plist>\n', encoding="utf-8")
            return True
        except Exception:
            registro.exception("No pude cambiar el inicio automático en Mac")
            return False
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
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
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


# ---------- Convertidor INCLUIDO en Brooh (sin instalar nada) ----------
# Si no hay Office, LibreOffice ni Pages, Brooh convierte él solo: Word (.docx), Excel (.xlsx, .csv),
# PowerPoint (.pptx) y texto (.txt). Se ve más sencillo que con Office, pero siempre funciona.
CONVERTIBLES_INCLUIDOS = {".docx", ".txt", ".xlsx", ".csv", ".pptx"}
MARGEN_HOJA_MM = 18


def _escribir_pdf_html(html, destino, base=None, horizontal=False):
    """Un HTML a PDF tamaño carta, con márgenes y páginas automáticas (QTextDocument + QPdfWriter)."""
    from PySide6.QtGui import QTextDocument
    from PySide6.QtCore import QMarginsF, QSizeF, QUrl
    pdf = QPdfWriter(str(destino))
    pdf.setPageSize(QPageSize(QPageSize.Letter))
    pdf.setPageOrientation(QPageLayout.Landscape if horizontal else QPageLayout.Portrait)
    pdf.setPageMargins(QMarginsF(MARGEN_HOJA_MM, MARGEN_HOJA_MM, MARGEN_HOJA_MM, MARGEN_HOJA_MM), QPageLayout.Millimeter)
    pdf.setResolution(96)
    documento = QTextDocument()
    documento.setDefaultFont(QFont(FUENTE_UI, 10))
    if base:
        documento.setBaseUrl(QUrl.fromLocalFile(str(base) + "/"))
    documento.setHtml(html)
    area = pdf.pageLayout().paintRectPixels(pdf.resolution())
    documento.setPageSize(QSizeF(area.width(), area.height()))
    documento.print_(pdf)


def _html_seguro(texto):
    import html as _html
    return _html.escape(str(texto))


def convertir_incluido(archivo, destino):
    """Convierte con lo que trae Brooh. Lanza un error con un mensaje claro si no se puede."""
    extension = archivo.suffix.lower()
    if extension == ".txt":
        texto = archivo.read_text(encoding="utf-8", errors="replace")
        _escribir_pdf_html(f"<pre style='font-family:{FUENTE_UI};white-space:pre-wrap'>{_html_seguro(texto)}</pre>", destino)
    elif extension == ".docx":
        import mammoth
        carpeta = Path(tempfile.mkdtemp(prefix="brooh_docx_"))
        contador = [0]

        def guardar_imagen(imagen):                      # las imágenes del Word van a archivos al lado
            contador[0] += 1
            nombre = f"imagen{contador[0]}.{(imagen.content_type or 'image/png').split('/')[-1]}"
            with imagen.open() as datos:
                (carpeta / nombre).write_bytes(datos.read())
            return {"src": nombre}
        with open(archivo, "rb") as datos:
            resultado = mammoth.convert_to_html(
                datos, convert_image=mammoth.images.img_element(guardar_imagen),
                style_map="p[style-name='Title'] => h1.titulo:fresh\np[style-name='Subtitle'] => h2:fresh\n"
                          "p[style-name='Título'] => h1.titulo:fresh\np[style-name='Subtítulo'] => h2:fresh")
        estilo = ("<style>body{font-size:11pt;line-height:1.35} h1.titulo{font-size:26pt} h1{font-size:20pt} h2{font-size:16pt} h3{font-size:13pt}"
                  "table{border-collapse:collapse} td,th{border:1px solid #999;padding:4px} img{max-width:100%}</style>")
        _escribir_pdf_html(estilo + resultado.value, destino, base=carpeta)
    elif extension in (".xlsx", ".csv"):
        hojas = []
        if extension == ".csv":
            import csv
            with open(archivo, encoding="utf-8", errors="replace", newline="") as datos:
                hojas.append((archivo.stem, list(csv.reader(datos))))
        else:
            import openpyxl
            libro = openpyxl.load_workbook(archivo, data_only=True, read_only=True)
            for hoja in libro.worksheets:
                filas = [["" if v is None else v for v in fila] for fila in hoja.iter_rows(values_only=True)]
                while filas and not any(str(v).strip() for v in filas[-1]):
                    filas.pop()
                hojas.append((hoja.title, filas[:3000]))
        columnas = max((len(f) for _, filas in hojas for f in filas), default=0)
        partes = ["<style>table{border-collapse:collapse;font-size:9pt} td{border:1px solid #bbb;padding:3px 5px}"
                  "h2{font-size:13pt}</style>"]
        for nombre, filas in hojas:
            partes.append(f"<h2>{_html_seguro(nombre)}</h2><table>")
            for fila in filas:
                partes.append("<tr>" + "".join(f"<td>{_html_seguro(v)}</td>" for v in fila) + "</tr>")
            partes.append("</table><br>")
        _escribir_pdf_html("".join(partes), destino, horizontal=columnas > 7)
    elif extension == ".pptx":
        _pptx_a_pdf(archivo, destino)
    else:
        raise RuntimeError(f"Brooh no puede abrir {extension} solo: guárdalo como "
                           f"{ {'.doc': '.docx', '.ppt': '.pptx', '.xls': '.xlsx'}.get(extension, '.docx') } o instala LibreOffice")


def _pptx_a_pdf(archivo, destino):
    """Cada diapositiva a una hoja: fondos de color, imágenes y textos en su lugar (versión sencilla)."""
    from pptx import Presentation
    from pptx.util import Emu
    presentacion = Presentation(str(archivo))
    ancho_emu, alto_emu = presentacion.slide_width or Emu(9144000), presentacion.slide_height or Emu(5143500)
    pdf = QPdfWriter(str(destino))
    pdf.setPageSize(QPageSize(QSizeF(ancho_emu / 36000, alto_emu / 36000), QPageSize.Millimeter))
    pdf.setPageMargins(QMarginsF(0, 0, 0, 0))
    pdf.setResolution(96)
    pintor = QPainter(pdf)
    escala = pdf.width() / ancho_emu
    for numero, diapositiva in enumerate(presentacion.slides):
        if numero:
            pdf.newPage()
        pintor.fillRect(QRectF(0, 0, pdf.width(), pdf.height()), QColor(255, 255, 255))
        for figura in diapositiva.shapes:
            if figura.left is None or figura.width is None:
                continue
            caja = QRectF(figura.left * escala, figura.top * escala, figura.width * escala, figura.height * escala)
            try:
                relleno = figura.fill
                if relleno.type == 1 and relleno.fore_color and relleno.fore_color.type is not None:   # color sólido
                    pintor.fillRect(caja, QColor("#" + str(relleno.fore_color.rgb)))
            except Exception:
                pass
            if figura.shape_type == 13:                      # imagen
                try:
                    imagen = QImage.fromData(figura.image.blob)
                    if not imagen.isNull():
                        pintor.drawImage(caja, imagen)
                except Exception:
                    pass
            if getattr(figura, "has_text_frame", False) and figura.text_frame.text.strip():
                y = caja.top() + 4
                es_titulo = False
                try:                                         # los títulos heredan su tamaño del diseño: 36 pt
                    es_titulo = figura.is_placeholder and int(figura.placeholder_format.type) in (1, 3)
                except Exception:
                    pass
                for parrafo in figura.text_frame.paragraphs:
                    texto = "".join(r.text for r in parrafo.runs) or parrafo.text
                    if not texto.strip():
                        y += 8
                        continue
                    tamano = next((r.font.size.pt for r in parrafo.runs if r.font.size), 36 if es_titulo else 20)
                    fuente = QFont(FUENTE_UI)
                    fuente.setPixelSize(max(8, int(tamano * 12700 * escala)))   # 1 punto = 12700 EMU
                    fuente.setBold(any(r.font.bold for r in parrafo.runs))
                    pintor.setFont(fuente)
                    color = QColor(30, 30, 30)
                    try:
                        if parrafo.runs and parrafo.runs[0].font.color and parrafo.runs[0].font.color.rgb:
                            color = QColor("#" + str(parrafo.runs[0].font.color.rgb))
                    except Exception:
                        pass
                    pintor.setPen(color)
                    linea = QRectF(caja.left() + 6, y, caja.width() - 12, caja.bottom() - y)
                    usado = pintor.boundingRect(linea, Qt.TextWordWrap | Qt.AlignLeft, texto)
                    pintor.drawText(linea, Qt.TextWordWrap | Qt.AlignLeft, texto)
                    y += usado.height() + 4
                    if y > caja.bottom():
                        break
    pintor.end()


APPS_APPLE = {"word": "Pages", "powerpoint": "Keynote", "excel": "Numbers"}   # Mac: Word->Pages, etc.


def app_apple_instalada(tipo):
    """¿Esta Mac tiene Pages / Keynote / Numbers? (vienen gratis con la Mac o en el App Store)"""
    app = APPS_APPLE.get(tipo)
    return bool(app) and any(Path(base, f"{app}.app").exists() for base in ("/Applications", str(Path.home() / "Applications")))


def convertir_con_apps_apple(tipo, grupo, carpeta_para, al_convertir, errores):
    """Mac sin LibreOffice: Pages, Keynote o Numbers abren el archivo y lo exportan a PDF (con AppleScript).
    La primera vez macOS pide permiso para que Brooh controle esa app: hay que tocar «Permitir»."""
    app = APPS_APPLE[tipo]
    listos = set()
    for archivo in grupo:
        temporal = Path(tempfile.mkdtemp(prefix="brooh_apple_")) / f"{archivo.stem}.pdf"
        script = (f'tell application "{app}"\n'
                  f'  set documento to open (POSIX file "{archivo}")\n'
                  f'  export documento to (POSIX file "{temporal}") as PDF\n'
                  f'  close documento saving no\n'
                  f'end tell')
        try:
            salida = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=180)
            if temporal.exists():
                destino = nombre_libre(carpeta_para(archivo) / f"{archivo.stem}.pdf")
                shutil.move(str(temporal), str(destino))
                listos.add(archivo)
                al_convertir(archivo, destino)
            else:
                errores[archivo] = f"{app} no pudo convertirlo"
                registro.warning("%s no convirtió %s: %s", app, archivo, salida.stderr.strip())
        except Exception as error:
            errores[archivo] = f"{app} no pudo convertirlo"
            registro.exception("Error con %s al convertir %s: %s", app, archivo, error)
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
        if pendientes and ES_MAC:                          # Mac: Pages, Keynote o Numbers (sin instalar nada)
            for tipo in ("word", "powerpoint", "excel"):
                grupo = [a for a in pendientes if tipo_de_archivo(a) == tipo]
                if grupo and app_apple_instalada(tipo):
                    for archivo in grupo:
                        problemas.pop(archivo, None)
                    listos = convertir_con_apps_apple(tipo, grupo, carpeta_para, al_convertir, problemas)
                    pendientes = [a for a in pendientes if a not in listos]
        for archivo in list(pendientes):                    # último recurso: el convertidor que trae Brooh
            if archivo.suffix.lower() not in CONVERTIBLES_INCLUIDOS:
                continue
            try:
                destino = nombre_libre(carpeta_para(archivo) / f"{archivo.stem}.pdf")
                convertir_incluido(archivo, destino)
                problemas.pop(archivo, None)
                pendientes.remove(archivo)
                al_convertir(archivo, destino)
            except Exception as error:
                registro.exception("Convertidor incluido: %s", archivo)
                problemas[archivo] = f"no pude convertirlo ({error})"
        for archivo in pendientes:
            extension = archivo.suffix.lower()
            nuevo = {".doc": ".docx", ".ppt": ".pptx", ".xls": ".xlsx"}.get(extension)
            if nuevo:
                problemas.setdefault(archivo, f"guárdalo como {nuevo} y suéltalo otra vez")
            else:
                problemas.setdefault(archivo, f"Brooh todavía no convierte {extension}")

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
def acento_de_luz(luz):
    """El color del modo enfoque: en Estándar cambia con la hora; en Formal y Pastel es el color del estilo."""
    return QColor(luz[8]) if ESTILO_ACTUAL == "estandar" else QColor(COLOR_LUZ)


def dibujar_simbolo(pintor, nombre, centro, radio, color):
    """Símbolos de control dibujados con formas (se ven iguales en Windows y Mac, sin depender de la fuente)."""
    t = radio * 0.42                                  # tamaño del símbolo dentro del botón
    pintor.save()
    pintor.setPen(Qt.NoPen)
    pintor.setBrush(color)
    x, y = centro.x(), centro.y()

    def triangulo(punta_x, direccion, alto):
        pintor.drawPolygon(QPolygonF([QPointF(punta_x, y), QPointF(punta_x - direccion * alto * 1.05, y - alto),
                                      QPointF(punta_x - direccion * alto * 1.05, y + alto)]))
    if nombre == "play":
        triangulo(x + t * 0.95, 1, t)
    elif nombre == "pause":
        ancho = t * 0.42
        for dx in (-t * 0.5, t * 0.5):
            pintor.drawRoundedRect(QRectF(x + dx - ancho / 2, y - t, ancho, 2 * t), ancho / 2.5, ancho / 2.5)
    elif nombre == "stop":
        pintor.drawRoundedRect(QRectF(x - t * 0.8, y - t * 0.8, t * 1.6, t * 1.6), t * 0.3, t * 0.3)
    elif nombre in ("prev", "next"):
        d = 1 if nombre == "next" else -1
        alto = t * 0.8
        triangulo(x + d * t * 0.15, d, alto)
        triangulo(x + d * (t * 0.15 + alto), d, alto)
        pintor.drawRoundedRect(QRectF(x + d * (t * 0.15 + alto) - (0 if d > 0 else t * 0.28), y - alto, t * 0.28, 2 * alto), 1, 1)
    elif nombre in ("menos", "mas"):
        grosor = max(1.6, t * 0.34)
        pintor.drawRoundedRect(QRectF(x - t, y - grosor / 2, 2 * t, grosor), grosor / 2, grosor / 2)
        if nombre == "mas":
            pintor.drawRoundedRect(QRectF(x - grosor / 2, y - t, grosor, 2 * t), grosor / 2, grosor / 2)
    pintor.restore()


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
    elif tipo == "tijera":                                  # ✂ dos aros y dos hojas que se cruzan
        pintor.drawEllipse(P(-4, 4.5), 2.6 * tamano, 2.6 * tamano)
        pintor.drawEllipse(P(4, 4.5), 2.6 * tamano, 2.6 * tamano)
        pintor.drawLine(P(-2.3, 2.5), P(5, -7))
        pintor.drawLine(P(2.3, 2.5), P(-5, -7))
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
    "preocupado": (0.92, 0.92, 0.72, 0, 2),  # hay una entrega hoy o atrasada: mira hacia abajo, inquieto
    "disfrutando": (0.8, 0.8, 1.0, 0, -1),   # suena tu canción: ojos relajados, mirando un poquito arriba
    "guino": (1.0, 0.12, 1.0, 0, 0),         # ¡listo! te guiña un ojo
    "emocionado": (1.16, 1.16, 1.0, 0, -2),  # vas a empezar algo: ojos grandes
    "enfocado": (0.9, 0.9, 0.62, 0, 1),      # tu sesión corre: concentrado contigo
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
        siempre_visible_en_mac(self)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        siempre_visible_en_mac(self)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setFixedSize(VENTANA_ANCHO, VENTANA_ALTO)

        self.config = cargar_config()
        self.inicio_con_windows = inicio_automatico_activo()

        # Fuentes (se crean una sola vez para no gastar tiempo al dibujar)
        self.fuente_texto = QFont(FUENTE_UI, 8)
        self.fuente_negrita = QFont(FUENTE_UI, 8, QFont.DemiBold)
        self.fuente_titulo = QFont(FUENTE_UI, 9, QFont.Bold)
        self.fuente_simbolo = QFont("Segoe UI Symbol", 9)
        self.fuente_z = [QFont(FUENTE_UI, 9, QFont.Bold), QFont(FUENTE_UI, 12, QFont.Bold)]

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
            silueta = silueta.scaled(LIENZO_ANCHO, VENTANA_ALTO)
            self.region_despierto = QRegion(QBitmap.fromImage(silueta.createAlphaMask())).translated(int(LIENZO_X), 0)
        else:
            self.region_despierto = QRegion(int(LIENZO_X), 0, LIENZO_ANCHO, VENTANA_ALTO)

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
        QTimer.singleShot(1500, lambda: self.encender_musica(self.config["musica"]))
        # --- Tu música (Spotify...) en Brooh dormido y despierto ---
        self.musica = {"disponible": None}     # lo que está sonando (lo llena LectorMusica)
        self.musica_hora = time.monotonic()
        self.portada_musica = None
        self.ultima_vez_sonando = 0.0
        self.alas = 0.0                        # dormido: las alitas de música (0 = escondidas, 1 = afuera)
        self.panel_musica = 0.0                # despierto: el panel de música junto a los ojos
        self.volumen = VolumenMusica()
        self.nivel_volumen, self.silenciado = None, False
        self.ms_leer_volumen = 0
        self.lector_musica = None
        self.saliendo = False                  # Brooh se está cerrando: ya no se encienden lectores nuevos
        QApplication.instance().aboutToQuit.connect(self.marcar_salida)   # (va primero: antes que los apagados)
        self.en_pantalla_completa = False      # hay un video/juego en pantalla completa en el monitor de Brooh
        self.ventana_arriba = False            # una ventana (Chrome, Word...) usa la parte de arriba donde van las islas
        self.revelar_hasta = 0.0               # modo discretas: las islas se ven hasta esta hora (mouse arriba)
        self.rayitas = 0.0                     # 0 = islas normales; 1 = guardadas en rayitas
        # --- Botones rápidos junto al mando (▴ enrollar, islas, no molestar) ---
        self.rapidos = 0.0                     # 0 = escondidos, 1 = afuera (salen al acercar el mouse)
        self.enrollado_k = 1.0 if self.config.get("enrollado") else 0.0   # animación de enrollarse (con resorte)
        self.vel_enrollado = 0.0
        self.guardado = 0.0                    # islas guardadas: 0 = abajo, 1 = enrolladas arriba (con resorte)
        self.vel_guardado = 0.0
        self.mirada_ceja = (0.0, 0.0)
        # --- Tareas y entregas ---
        self.tareas = cargar_tareas() if TAREAS_ACTIVAS else []
        self.enfoque = leer_enfoque()               # lo que has hecho en modo enfoque (memoria por tema)
        self.enfoque_minutos = 60                   # duración elegida en la pantalla "¿Qué vas a hacer?"
        self.cierre_enfoque = None                  # al terminar una sesión: {tema, clave, minutos} para "¿en qué te quedaste?"
        self.sesion = None                          # la sesión de enfoque que está corriendo (vive aquí, con tus islas)
        self.aviso_distraccion = None               # la tarjeta "TikTok no es Cálculo" (se crea la primera vez)
        self.anillo_visto, self.ms_luz = 0.0, 0
        self.ms_guino, self.rebote, self.perillas = 0, {}, {}   # guiño, rebote de los botones, interruptores
        self.vis_iniciar, self.reproducir_al_abrir = 0.0, 0.0   # isla "Abrir Spotify" (cuando cierras la música)
        self.anchos_vistos = {}                     # el ancho de cada isla (se anima al cambiar de vista)
        self.altos_vistos = {}
        self.isla_vista, self.ms_vista = None, 0    # la barrita − Poco/Normal/Mucho + bajo la isla del mouse
        self.vis_enf, self.ext_enf, self.enf_abierta, self.ms_cerrar_enf = 0.0, 0.0, False, 0   # la isla de enfoque
        self.tema_borrado, self.ms_deshacer = None, 0       # por si borraste un tema sin querer
        self.modo_tarea = None                 # None o "nueva" (escribiendo una tarea)
        self.chip_fecha = "manana"             # la fecha elegida para la tarea nueva
        self.fecha_otra = None                 # 'AAAA-MM-DD' si escogiste otra en el calendario
        self.desde_tarea = 0                   # para bajar con la rueda en la lista
        self.hechas_ahora = {}                 # id -> hora en que la marcaste (para su animación)
        self.ms_feliz = 0                      # Brooh feliz un ratito (al completar o agregar una tarea)
        self.campo_tarea = CampoTarea(self)
        self.campo_tarea.hide()
        self.campo_tarea.setPlaceholderText("¿Qué tienes que entregar?")
        self.campo_tarea.setMaxLength(120)
        self.campo_tarea.returnPressed.connect(self.guardar_tarea_nueva)
        self.campo_tarea.cancelar.connect(self.cancelar_tarea_nueva)
        self.campo_enfoque = CampoTarea(self)       # "¿Qué vas a hacer?" y "¿En qué te quedaste?"
        self.campo_enfoque.hide()
        self.campo_enfoque.setMaxLength(90)
        self.campo_enfoque.returnPressed.connect(self.enter_en_enfoque)
        self.campo_enfoque.cancelar.connect(self.salir_de_enfoque)
        self.campo_enfoque.textChanged.connect(self.al_escribir_enfoque)
        QTimer.singleShot(4000, self.avisar_entregas_del_dia)
        # --- Captura inteligente ---
        self.recorte = None
        # --- Brooh IA (vive en brooh_ia.py; se carga la primera vez que la abres) ---
        self.ia = None
        self.atajo_ia = None
        QTimer.singleShot(1500, self.preparar_atajo_ia)
        self.copiados = []                     # portapapeles con memoria (solo mientras Brooh está abierto)
        self.desde_copiado = 0
        self.ms_recopiado, self.recopiado = 0, None
        QGuiApplication.clipboard().dataChanged.connect(self.al_copiar)
        # --- Metas, Mi día, progreso y vida de Brooh ---
        self.metas = leer_json(ARCHIVO_METAS, [])
        self.progreso = leer_json(ARCHIVO_PROGRESO, {"enfoque": {}, "hechas": {}, "xp": 0})
        self.filtro_tareas = "midia"           # "midia", "todas" o el id de una meta
        self.meta_nueva = None                 # la meta de la tarea que estás escribiendo
        self.panel_tablero = 0.0               # el tablero al despertar (0..1)
        self.burbuja = None                    # lo que Brooh está diciendo: {"texto", "desde", "hasta"}
        self.ultima_burbuja = 0.0
        self.confeti = []                      # papelitos de colores (cuando terminas algo)
        self.respirar_desde = 0.0              # pantalla "Respira conmigo"
        self.ms_animo = 90 * 60 * 1000         # cada hora y media, si hay pendientes, Brooh te anima un poquito
        QTimer.singleShot(4500, self.saludar)
        self.oculto = 0.0                      # 0 = se ve; 1 = escondido (por la pantalla completa)
        self.golpe = 0.0                       # "Al ritmo": qué tan fuerte está sonando (0 a 1, suavizado)
        self.hora_golpe = 0.0
        self.mini = 0.0                        # "Al ritmo" dormido: la isla de música a la izquierda (0 a 1)
        self.isla_musica_abierta = False       # la isla de música: compacta (False) o extendida (True)
        self.extension = 0.0                   # animación de compacta (0) a extendida (1)
        self.ms_cerrar_isla = 0                # se cierra sola si quitas el mouse un ratito
        self.color_portada = None              # el color principal de la portada (para pintar la isla)
        self.fuente_isla = QFont(FUENTE_UI, 11, QFont.DemiBold)
        # --- Isla Hoy (hora, fecha y clima) ---
        self.vis_hoy = 0.0                     # 0 = escondida, 1 = afuera
        self.hoy_abierta = False
        self.ext_hoy = 0.0                     # compacta (0) -> extendida (1)
        self.ms_cerrar_hoy = 0
        self.clima = {}
        self.lector_clima = None
        self.fuente_hoy = QFont(FUENTE_UI, 9, QFont.DemiBold)
        self.fuente_reloj = QFont(FUENTE_UI, 20, QFont.DemiBold)
        formato = QLocale.system().timeFormat(QLocale.ShortFormat)
        self.doce_horas = "a" in formato.lower()                     # tu Windows usa AM/PM
        QTimer.singleShot(1800, lambda: self.encender_hoy(self.config["hoy"]))
        # --- Isla Rendimiento y Modo juego ---
        self.vis_rend = 0.0
        self.rend_abierta = False
        self.ext_rend = 0.0
        self.ms_cerrar_rend = 0
        self.rendimiento = {}
        self.lector_rendimiento = None
        self.lector_fps = None
        self.barra_juego = None
        self.descarga_pm = None
        self.fuente_rend = QFont(FUENTE_UI, 10, QFont.DemiBold)
        QTimer.singleShot(2100, lambda: self.encender_rendimiento(self.config["rendimiento"] or self.config["modo_juego"]))
        QTimer.singleShot(2400, lambda: self.encender_juego(self.config["modo_juego"], preguntar=False))
        self.ms_volumen_abierto = 0            # "Al ritmo": el volumen se abre al pasar por la bocina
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
        self.bandeja.setToolTip(f"Brooh {NOMBRE_VERSION}")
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
            y = arriba_de_la_pantalla() + MARGEN_SUPERIOR
        self.mover_dentro_de_pantalla(x, y)

    def mover_dentro_de_pantalla(self, x, y):
        todo = QGuiApplication.primaryScreen().virtualGeometry()
        # los lados transparentes de la ventana pueden salirse de la pantalla (así Brooh llega hasta la orilla)
        x = min(max(x, todo.left() - int(LIENZO_X)), todo.right() - VENTANA_ANCHO + 1 + int(LIENZO_X))
        y = min(max(y, todo.top()), todo.bottom() - VENTANA_ALTO + 1)
        self.posicion_deseada = QPoint(x, y)          # dónde DEBE estar (Mac a veces la empuja; ver paso_de_animacion)
        self.move(x, y)

    def centrar(self):
        self.config["posicion"] = None
        guardar_config(self.config)
        monitor = QGuiApplication.primaryScreen().geometry()
        self.mover_dentro_de_pantalla(monitor.center().x() - VENTANA_ANCHO // 2, arriba_de_la_pantalla() + MARGEN_SUPERIOR)

    # ======================================================
    #  7.3b Tema claro / oscuro
    # ======================================================
    def usar_tema(self, nombre):
        """Cambia colores e imágenes al tema elegido (con su estilo y la calidez de la hora)."""
        estilo = self.config.get("estilo", "estandar")
        nombre = TEMA_DE_ESTILO.get(estilo, "oscuro")                          # el estilo decide claro u oscuro
        if estilo == "formal" and self.config.get("formal_tono") == "negro":
            nombre = "oscuro"
        self.config["tema"] = nombre
        aplicar_tema(nombre, estilo, self.config.get("color_pastel", "rosa"))
        self.luz_brooh = self.luz_actual()
        if self.config.get("brooh_calido", True):
            aplicar_calidez(nombre, self.luz_brooh[9])
        self.preparar_imagenes()
        self.update()

    def luz_actual(self):
        """La franja de luz que se usa ahora: la de la sesión (fija), la que elegiste, o la de la hora."""
        sesion = getattr(self, "sesion", None)
        if sesion is not None:
            return franja(sesion.luz)
        eleccion = self.config.get("luz_enfoque", "auto")
        return franja(None if eleccion == "auto" else eleccion)

    def preparar_imagenes(self):
        """Nitidez: las imágenes se reducen UNA vez al tamaño exacto de tu pantalla (con buen filtro), así se
        dibujan pixel por pixel en vez de estirarse en cada cuadro. De noche, sus ojitos se tiñen cálidos."""
        tema = self.config["tema"]
        dpr = max(1.0, self.devicePixelRatioF())
        self._dpr_imagenes = dpr
        calidez = self.luz_brooh[9] if (tema == "oscuro" and self.config.get("brooh_calido", True)) else 0.0

        def ajustar(imagen, ancho, alto, tinte=0.0):
            if imagen.isNull():
                return imagen
            nueva = imagen.scaled(int(round(ancho * dpr)), int(round(alto * dpr)), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            if tinte > 0:
                pintor = QPainter(nueva)
                pintor.setCompositionMode(QPainter.CompositionMode_SourceAtop)
                pintor.fillRect(nueva.rect(), QColor(255, 172, 112, int(150 * tinte)))
                pintor.end()
            nueva.setDevicePixelRatio(dpr)
            return nueva
        tinte_cuerpo = None
        if ESTILO_ACTUAL == "pastel":                 # Pastel: el cuerpo de Brooh toma un toque de su color
            tinte_cuerpo = QColor(*COLORES_PASTEL_DICT[COLOR_PASTEL_ACTUAL])
            tinte_cuerpo.setAlpha(46)
        elif ESTILO_ACTUAL == "formal" and tema == "claro":   # Formal blanco: un gris grafito elegante
            tinte_cuerpo = QColor(70, 72, 78, 40)
        if tinte_cuerpo is not None:
            color = tinte_cuerpo
            original = ajustar

            def ajustar(imagen, ancho, alto, tinte=0.0):
                nueva = original(imagen, ancho, alto, tinte)
                if not nueva.isNull():
                    pintor = QPainter(nueva)
                    pintor.setCompositionMode(QPainter.CompositionMode_SourceAtop)
                    pintor.fillRect(nueva.rect(), color)
                    pintor.end()
                return nueva
        self.img_dormido = ajustar(self.imagenes[tema]["dormido"], 120, 54)
        self.img_dormido_ojos = ajustar(self.imagenes[tema]["dormido_ojos"], 120, 54, calidez)
        self.img_despierto = ajustar(self.imagenes[tema]["despierto"], LIENZO_ANCHO, VENTANA_ALTO)

    def revisar_luz(self):
        """Cada minuto: si cambió la franja (y no hay sesión a medias), Brooh cambia su calidez."""
        nueva = self.luz_actual()
        if nueva[0] != self.luz_brooh[0] and self.apertura < 0.05:
            self.usar_tema(self.config["tema"])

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
    def empuje_islas(self):
        """Con Brooh despierto su pantalla es más ancha que el trapecio: las islas se hacen a un lado
        (sin desaparecer) para no quedar debajo."""
        abierto = limitar(self.apertura)
        if abierto < 0.001:
            return 0.0
        return max(0.0, (PANTALLA_ANCHO * self.escala_despierto() - TRAPECIO_ARRIBA) / 2 + 6) * suave(abierto)

    def escala_despierto(self):
        """Qué tan grande se dibuja la pantalla: chiquita al empezar a despertar, completa al final."""
        return mezclar(0.28, 1.0, limitar(self.apertura, 0.0, 1.05))

    def rect_visible(self):
        """El rectángulo (en la pantalla del monitor) que ocupa Brooh ahora mismo."""
        escala = self.escala_despierto()
        ancho, alto = int(PANTALLA_ANCHO * escala), int(PANTALLA_ALTO * escala)
        return QRect(self.x() + (VENTANA_ANCHO - ancho) // 2, self.y(), ancho, alto)

    def actualizar_mascara(self):
        """La máscara decide dónde la ventana recibe clics; lo de afuera pasa a las ventanas de abajo.
        Dormido: el mando + las islas que estén afuera (se recalcula mientras crecen)."""
        piezas = []
        if self.oculto > 0.95:                     # escondido por la pantalla completa: los clics pasan
            if self._mascara_actual != "oculto":
                self.setMask(QRegion(0, 0, 1, 1))
                self._mascara_actual = "oculto"
            return
        if self.apertura < 0.02 and self.enrollado_k > 0.5:  # enrollado: solo la cejita (y su nombre al pasar)
            piezas.append(self.rect_ceja().toAlignedRect())
            if self.rect_burbuja() is not None:
                piezas.append(self.rect_burbuja().adjusted(-4, -8, 4, 4).toAlignedRect())
            if self.zona_bajo_mouse == "r_mostrar":
                caja = self.rect_ceja()
                piezas.append(QRect(int(caja.center().x() - 90), int(caja.bottom()), 180, 26))
            forma = ("enrollado",) + tuple(p.getRect() for p in piezas)
        elif self.apertura < 0.02:
            piezas.append(QRect(int(VENTANA_ANCHO / 2 - TAMANO_DORMIDO[0] / 2), 0, TAMANO_DORMIDO[0], TAMANO_DORMIDO[1]))
            if self.rapidos > 0.02:                        # los botones rápidos (y su nombre al pasar)
                piezas.append(QRect(int(VENTANA_ANCHO / 2 - 48), 38, 96, 36))
                if self.zona_bajo_mouse in dict(self.RAPIDOS):
                    piezas.append(QRect(int(VENTANA_ANCHO / 2 - 130), 70, 260, 24))
            if self.alas > 0.02:
                piezas += [ala.toAlignedRect() for ala in self.alas_musica()]
            if self.mini > 0.02 and self.guardado < 0.6:
                piezas.append(self.rect_isla_dormido().adjusted(0, 0, 0, 4).toAlignedRect())
            if self.vis_iniciar > 0.02 and self.guardado < 0.6:
                piezas.append(self.rect_isla_iniciar().adjusted(0, 0, 0, 4).toAlignedRect())
            if self.vis_hoy > 0.02 and self.guardado < 0.6:
                piezas.append(self.rect_isla_hoy().adjusted(0, 0, 0, 4).toAlignedRect())
            if self.vis_rend > 0.02 and self.guardado < 0.6:
                piezas.append(self.rect_isla_rend().adjusted(0, 0, 0, 4).toAlignedRect())
            if self.vis_enf > 0.02 and self.guardado < 0.6:
                piezas.append(self.rect_isla_enf().adjusted(0, 0, 0, 4).toAlignedRect())
            nombre = self.rect_nombre_isla()
            if nombre is not None:
                piezas.append(nombre.toAlignedRect())
            if self.barra_vista_visible():
                piezas.append(self.rect_barra_vista().adjusted(-2, -6, 2, 4).toAlignedRect())
            burbuja = self.rect_burbuja()
            if burbuja is not None:                        # lo que Brooh está diciendo
                piezas.append(burbuja.adjusted(-4, -8, 4, 4).toAlignedRect())
            if self.confeti:
                piezas.append(QRect(int(VENTANA_ANCHO / 2 - 200), 0, 400, VENTANA_ALTO))
            if self.rayitas > 0.02:                        # las rayitas reciben el mouse (para sacar las islas)
                piezas += [caja.adjusted(0, 0, 0, 4).toAlignedRect() for _, caja in self.rects_rayitas()]
            forma = ("dormido",) + tuple(pieza.getRect() for pieza in piezas)
        elif self.apertura > 0.97 and abs(self.velocidad_apertura) < 0.01:
            islas = self.piezas_islas()
            forma = ("despierto",) + tuple(p.getRect() for p in islas)
        else:
            islas = self.piezas_islas()
            forma = ("animando",) + tuple(p.getRect() for p in islas)
        if forma == self._mascara_actual:
            return
        if piezas:
            region = QRegion()
            for pieza in piezas:
                region = region.united(QRegion(pieza))
            self.setMask(region)
        elif forma[0] == "despierto":
            region = QRegion(self.region_despierto)
            for pieza in islas:
                region = region.united(QRegion(pieza))
            self.setMask(region)
        else:
            region = QRegion(int(LIENZO_X), 0, LIENZO_ANCHO, VENTANA_ALTO)
            for pieza in islas:
                region = region.united(QRegion(pieza))
            self.setMask(region)
        self._mascara_actual = forma

    def piezas_islas(self):
        """Los rectángulos de las islas que se ven (para la máscara con Brooh despierto)."""
        if self.enrollado_k > 0.5 or self.guardado > 0.6:
            return []
        piezas = []
        for visible, rect in ((self.mini, self.rect_isla_dormido), (self.vis_iniciar, self.rect_isla_iniciar),
                              (self.vis_hoy, self.rect_isla_hoy), (self.vis_rend, self.rect_isla_rend),
                              (self.vis_enf, self.rect_isla_enf)):
            if visible > 0.02:
                piezas.append(rect().adjusted(0, 0, 0, 4).toAlignedRect())
        return piezas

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
            mouse_encima = self.mouse_sobre_trapecio(mouse) or self.mouse_sobre_alas(mouse)   # dormido: trapecio o alitas

        # 1b) ¿Estás viendo algo en pantalla completa en este monitor? Brooh se hace a un lado (cada ~0.5 s)
        if self.pasos % 40 == 0:
            completa = ventana_en_pantalla_completa()
            centro = QRect(self.x() + VENTANA_ANCHO // 2, self.y() + 10, 1, 1).center()
            self.en_pantalla_completa = completa is not None and completa[1].contains(centro)
        if self.pasos % 40 == 20:                   # (desfasado del de pantalla completa, para repartir el trabajo)
            self.ventana_arriba = ventana_ocupa_zona(self.zona_islas().translated(self.x(), self.y()))
        # 1c) Mac: la ventana de Brooh mide 1400 de ancho y sus lados se salen de la pantalla. Cuando Brooh se
        #     activa (por ejemplo, al abrir una ventana suya), macOS la empuja para que "quepa" y las islas saltaban.
        #     Si se movió sola, vuelve a su lugar.
        if ES_MAC and self.pasos % 10 == 5 and not self.moviendo_ventana:
            deseada = getattr(self, "posicion_deseada", None)
            if deseada is not None and self.pos() != deseada:
                registro.info("Mac: la ventana se movió sola de %s a %s; la regreso", deseada.toTuple(), self.pos().toTuple())
                self.mover_dentro_de_pantalla(deseada.x(), deseada.y())
        guardadas = self.islas_guardadas(mouse)
        # Botones rápidos: salen al acercar el mouse al mando (y Brooh dormido y desenrollado)
        punto = QPointF(mouse) - QPointF(self.x(), self.y())
        cerca = (math.hypot(punto.x() - VENTANA_ANCHO / 2, punto.y() - 24) < 120 and punto.y() < 100) or \
            any(c.adjusted(-6, -6, 6, 6).contains(punto) for c in self.zonas_rapidos().values())
        meta = 1.0 if cerca and self.apertura < 0.05 and not self.config.get("enrollado") and self.oculto < 0.5 else 0.0
        self.rapidos += (meta - self.rapidos) * (0.22 if meta else 0.14)
        meta = 1.0 if self.config.get("enrollado") and not self.arrastrando_archivos else 0.0
        self.enrollado_k, self.vel_enrollado = resorte(self.enrollado_k, self.vel_enrollado, meta)
        en_rayitas = guardadas and not self.config.get("enrollado") and \
            (self.config.get("islas_arriba") == "discretas" or self.config.get("islas_guardadas"))
        self.rayitas += ((1.0 if en_rayitas else 0.0) - self.rayitas) * 0.16
        # Las islas suben enrollándose (y bajan desenrollándose con rebote), en cascada: música, Hoy, Rendimiento
        self.guardado, self.vel_guardado = resorte(self.guardado, self.vel_guardado, 1.0 if guardadas else 0.0)
        if self.guardado > 0.5:
            self.isla_musica_abierta = self.hoy_abierta = self.rend_abierta = False
        if self.en_pantalla_completa and not (self.arrastrando_archivos or self.dialogo_abierto):
            mouse_encima = False                       # no se despierta encima de tu video o juego
        meta_oculto = 1.0 if self.en_pantalla_completa and self.apertura < 0.05 else 0.0
        if abs(meta_oculto - self.oculto) > 0.001:
            self.oculto += (meta_oculto - self.oculto) * 0.18
            if abs(meta_oculto - self.oculto) < 0.01:
                self.oculto = meta_oculto
            self.setWindowOpacity(1.0 - suave(self.oculto))

        if self.modo_tarea == "nueva" and (self.pantalla != "tareas" or self.apertura < 0.5):
            self.cancelar_tarea_nueva()                  # saliste de Tareas: se cancela lo que escribías
        if self.modo_tarea == "nueva" and self.apertura > 0.97:
            caja = rect_en_pantalla(MARGEN + 8, 37, PANTALLA_ANCHO - MARGEN - 8, 57).toRect()
            if self.campo_tarea.geometry() != caja:
                self.campo_tarea.setGeometry(caja)
                self.campo_tarea.setStyleSheet(
                    "QLineEdit { background: transparent; border: none; color: %s; font-family: 'Segoe UI'; font-size: 9pt;"
                    " selection-background-color: %s; }" % (COLOR_TEXTO.name(), COLOR_LUZ.name()))
            if not self.campo_tarea.isVisible():
                self.campo_tarea.show()
        if self.sesion is not None:
            self.revisar_sesion()
        self.animar_aviso()
        self.ms_luz -= MS_POR_PASO
        if self.ms_luz <= 0:
            self.ms_luz = 60000
            self.revisar_luz()
        meta_anillo = self.sesion.restante() / max(1, self.sesion.duracion) if self.sesion else (1.0 if self.pantalla == "enfoque" else 0.0)
        self.anillo_visto += (meta_anillo - self.anillo_visto) * 0.08
        escribiendo = self.pantalla == "enfoque_fin"          # empezar ya no pide escribir: solo el tiempo
        if escribiendo and self.apertura > 0.97:
            y = 36 if self.pantalla == "enfoque" else 55
            x = 102 if self.pantalla == "enfoque" else MARGEN + 8
            caja = rect_en_pantalla(x, y + 1, PANTALLA_ANCHO - MARGEN - 8, y + 21).toRect()
            if self.campo_enfoque.geometry() != caja:
                self.campo_enfoque.setGeometry(caja)
                self.campo_enfoque.setStyleSheet(
                    "QLineEdit { background: transparent; border: none; color: %s; font-family: 'Segoe UI'; font-size: 9pt;"
                    " selection-background-color: %s; }" % (COLOR_TEXTO.name(), COLOR_LUZ.name()))
            if not self.campo_enfoque.isVisible():
                self.campo_enfoque.show()
        elif not self.campo_enfoque.isHidden() and (not escribiendo or self.apertura < 0.5):
            self.campo_enfoque.hide()
            self.campo_enfoque.clearFocus()
        if self.ms_feliz > 0:
            self.ms_feliz -= MS_POR_PASO
        if self.ms_guino > 0:
            self.ms_guino -= MS_POR_PASO
        self.revisar_mouse_encima()
        self.animar_vistas()
        for zona in list(self.rebote):                   # el "pop" después de un clic
            self.rebote[zona] *= 0.86
            if self.rebote[zona] < 0.02:
                del self.rebote[zona]
        if self.ms_recopiado > 0:
            self.ms_recopiado -= MS_POR_PASO

        # 2) ¿Debe estar despierto?
        ocupado = self.arrastrando_archivos or self.dialogo_abierto or self.modo_tarea == "nueva" or self.pantalla in ("respirar", "enfoque_fin") \
            or (self.pantalla == "enfoque" and self.sesion is None)
        if self.config.get("enrollado") and not self.arrastrando_archivos:
            mouse_encima = False                       # enrollado: solo despierta si tocas sus ojitos
        if self.config["abrir_al_pasar"] and not self.config.get("no_molestar"):
            quiere_abrir = mouse_encima
        else:                                          # (No molestar: igual que "despertar con clic")
            quiere_abrir = mouse_encima and self.abierto_por_clic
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

        # 5b) Tu música: las alitas (dormido) y el panel (despierto) salen y se esconden suave
        self.alas += ((1.0 if self.musica_sonando() and not self.al_ritmo() else 0.0) - self.alas) * 0.12
        self.actualizar_golpe()
        self.mini += ((1.0 if self.isla_dormido_visible(mouse) else 0.0) - self.mini) * 0.14
        self.vis_iniciar += ((1.0 if self.isla_iniciar_visible() else 0.0) - self.vis_iniciar) * 0.14
        if self.mini < 0.5 or self.apertura > 0.05:
            self.isla_musica_abierta = False
        if self.isla_musica_abierta:
            dentro = self.rect_isla_dormido().adjusted(-10, 0, 10, 12).translated(self.x(), self.y()).contains(QPointF(mouse))
            self.ms_cerrar_isla = 2500 if (dentro or self.mouse_presionado) else self.ms_cerrar_isla - MS_POR_PASO
            if self.ms_cerrar_isla <= 0:
                self.isla_musica_abierta = False
        # isla Hoy: sale cuando está encendida; se extiende y se encoge igual que la de música
        self.vis_hoy += ((1.0 if self.config["hoy"] else 0.0) - self.vis_hoy) * 0.14
        if self.vis_hoy < 0.5 or self.apertura > 0.05:
            self.hoy_abierta = False
        if self.hoy_abierta:
            dentro = self.rect_isla_hoy().adjusted(-10, 0, 10, 12).translated(self.x(), self.y()).contains(QPointF(mouse))
            self.ms_cerrar_hoy = 2500 if (dentro or self.mouse_presionado) else self.ms_cerrar_hoy - MS_POR_PASO
            if self.ms_cerrar_hoy <= 0:
                self.hoy_abierta = False
        meta_hoy = 1.0 if self.hoy_abierta else 0.0
        self.ext_hoy += (meta_hoy - self.ext_hoy) * 0.16
        if abs(meta_hoy - self.ext_hoy) < 0.002:
            self.ext_hoy = meta_hoy
        # isla de enfoque: sale mientras corre una sesión; se extiende y se encoge igual que Hoy
        self.vis_enf += ((1.0 if self.sesion is not None else 0.0) - self.vis_enf) * 0.14
        if self.vis_enf < 0.5 or self.apertura > 0.05:
            self.enf_abierta = False
        if self.enf_abierta:
            dentro = self.rect_isla_enf().adjusted(-10, 0, 10, 12).translated(self.x(), self.y()).contains(QPointF(mouse))
            self.ms_cerrar_enf = 2500 if (dentro or self.mouse_presionado) else self.ms_cerrar_enf - MS_POR_PASO
            if self.ms_cerrar_enf <= 0:
                self.enf_abierta = False
        meta_enf = 1.0 if self.enf_abierta else 0.0
        self.ext_enf += (meta_enf - self.ext_enf) * 0.16
        if abs(meta_enf - self.ext_enf) < 0.002:
            self.ext_enf = meta_enf
        if self.ms_deshacer > 0:
            self.ms_deshacer -= MS_POR_PASO
            if self.ms_deshacer <= 0:
                self.tema_borrado = None
        # isla Rendimiento
        self.vis_rend += ((1.0 if self.config["rendimiento"] else 0.0) - self.vis_rend) * 0.14
        if self.vis_rend < 0.5 or self.apertura > 0.05:
            self.rend_abierta = False
        if self.rend_abierta:
            dentro = self.rect_isla_rend().adjusted(-10, 0, 10, 12).translated(self.x(), self.y()).contains(QPointF(mouse))
            self.ms_cerrar_rend = 2500 if (dentro or self.mouse_presionado) else self.ms_cerrar_rend - MS_POR_PASO
            if self.ms_cerrar_rend <= 0:
                self.rend_abierta = False
        meta_rend = 1.0 if self.rend_abierta else 0.0
        self.ext_rend += (meta_rend - self.ext_rend) * 0.16
        if abs(meta_rend - self.ext_rend) < 0.002:
            self.ext_rend = meta_rend
        meta = 1.0 if self.isla_musica_abierta else 0.0
        self.extension += (meta - self.extension) * 0.16     # suave, como un resorte sin rebote
        if abs(meta - self.extension) < 0.002:
            self.extension = meta
        if self.zona_bajo_mouse in ("mus_mute", "mus_vol", "mus_vol_menos", "mus_vol_mas") or \
                (self.mouse_presionado and self.zona_presionada == "mus_vol"):
            self.ms_volumen_abierto = 1500
        elif self.ms_volumen_abierto > 0:
            self.ms_volumen_abierto -= MS_POR_PASO
        self.panel_musica += ((1.0 if self.musica_visible() else 0.0) - self.panel_musica) * 0.15
        self.panel_tablero += ((1.0 if self.tablero_visible() else 0.0) - self.panel_tablero) * 0.15
        self.mover_confeti()
        if self.burbuja is not None and time.monotonic() > self.burbuja["hasta"]:
            self.burbuja = None
        if self.pantalla == "respirar" and self.fase_respirar() is None and \
                time.monotonic() - self.respirar_desde > 63:
            self.pantalla = "enfoque" if self.sesion is not None else "inicio"   # terminó el minuto (y 3 s de "¡bien hecho!")
        self.ms_animo -= MS_POR_PASO
        if self.ms_animo <= 0:                            # de vez en cuando, un empujoncito (si hay pendientes)
            self.ms_animo = 90 * 60 * 1000
            ultimo = self.ultimos_temas(1)
            if self.isla is None and self.enfoque_hoy() == 0 and 8 <= QTime.currentTime().hour() < 22:
                if ultimo:
                    self.decir(frase("animo", t=ultimo[0]["nombre"]), segundos=6)
                else:
                    self.decir(frase("animo_libre"), segundos=6)
        if self.apertura > 0.9 and self.panel_musica > 0.5:
            self.ms_leer_volumen -= MS_POR_PASO
            if self.ms_leer_volumen <= 0 and not (self.mouse_presionado and self.zona_presionada == "mus_vol"):
                self.ms_leer_volumen = 1000
                nivel, silenciado = self.volumen.leer(self.musica.get("app", ""))
                if nivel is not None:
                    self.nivel_volumen, self.silenciado = nivel, silenciado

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
        if animando or self.abierto or self.pasos % 3 == 0 or self.confeti or self.burbuja is not None:
            self.update()

    # ======================================================
    #  7.6 Dibujo general
    # ======================================================
    def showEvent(self, evento):
        super().showEvent(evento)
        en_todos_los_escritorios(self)               # Mac: en todos los escritorios (Spaces)

    def paintEvent(self, event):
        if abs(self.devicePixelRatioF() - getattr(self, "_dpr_imagenes", 0)) > 0.01:   # cambiaste de monitor o de escala
            self.preparar_imagenes()
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)

        # sueño: 1 = dormido en su trapecio, 0 = despierto. Cambia rápido al empezar a despertar.
        sueño = 1 - limitar(self.apertura * 3)
        if self.oculto > 0.98:                      # escondido mientras ves algo en pantalla completa
            pintor.end()
            return

        if sueño < 0.99:
            pintor.save()
            # La pantalla crece desde arriba al centro (donde está el trapecio)
            escala = self.escala_despierto()
            pintor.translate(VENTANA_ANCHO / 2, 0)
            pintor.scale(escala, escala)
            pintor.translate(-VENTANA_ANCHO / 2, 0)
            pintor.setOpacity(1 - sueño)
            if not self.img_despierto.isNull():
                pintor.drawPixmap(QRectF(LIENZO_X, 0, LIENZO_ANCHO, VENTANA_ALTO), self.img_despierto,
                                  QRectF(self.img_despierto.rect()))
            # Textura de vidrio encima (grano, reflejo, orillas y la luz que respira detrás de los ojos)
            forma = QPainterPath()
            forma.addRoundedRect(QRectF(PANTALLA_X, -30, PANTALLA_ANCHO, PANTALLA_ALTO + 30), 30, 30)   # arriba recto
            luz = self.centro_ojos_inicio() if self.pantalla == "inicio" else None
            pintar_vidrio(pintor, forma, QRectF(PANTALLA_X, 0, PANTALLA_ANCHO, PANTALLA_ALTO), self.tiempo, luz)
            detalles = limitar((self.apertura - 0.55) / 0.35)   # los detalles aparecen al final
            if detalles > 0.01:
                pintor.setOpacity(detalles)
                self.pintar_barra(pintor, detalles)
                pintor.setOpacity(detalles)
                self.pintar_pantalla(pintor)
            pintor.restore()

        if sueño <= 0.01 and limitar(self.enrollado_k) < 0.99:   # despierto: las islas siguen ahí, a los lados
            pintor.save()
            self.pintar_islas(pintor)
            pintor.restore()
            pintor.setOpacity(1)
        if sueño > 0.01:
            e = limitar(self.enrollado_k)
            if e < 0.99:                                 # al enrollarse, todo se va hacia arriba
                pintor.save()
                estira = min(1.0, self.enrollado_k)      # negativo = se pasó al bajar: se estira y rebota
                if abs(estira) > 0.001:
                    pintor.scale(1, 1 - estira)
                self.pintar_dormido(pintor, sueño)
                if self.config.get("no_molestar"):
                    self.pintar_luna_no_molestar(pintor, sueño)
                self.pintar_aviso_entregas(pintor, sueño)
                self.pintar_nombre_isla(pintor, sueño)
                self.pintar_barra_vista(pintor, sueño)
                pintor.restore()
                pintor.setOpacity(1)
            if 0.02 < e < 0.98:
                self.pintar_rodillo(pintor, sueño, e)
            self.pintar_rapidos(pintor, sueño * (1 - e))
            if e > 0.01:
                self.pintar_ceja(pintor, sueño, e)
        if self.oculto < 0.5:
            pintor.setOpacity(1)
            self.pintar_burbuja(pintor)                 # lo que dice Brooh (dormido o despierto)
            self.pintar_confeti(pintor)                 # ¡celebración!
        if MOSTRAR_ZONAS:
            self.pintar_depuracion(pintor)
        pintor.end()

    def pintar_dormido(self, pintor, sueño):
        """Brooh dormido en su trapecio: imagen fija + ojos que 'respiran' + sus z."""
        if self.img_dormido.isNull():
            return
        self.pintar_rayitas(pintor, sueño)             # islas guardadas (si una ventana usa la parte de arriba)
        self.pintar_islas(pintor)
        self.pintar_alas(pintor, sueño)                # tu música: las alitas van detrás del trapecio
        if self.mini > 0.01:
            self.pintar_dormido_al_ritmo(pintor, sueño)
            return
        destino = QRectF(VENTANA_ANCHO / 2 - 60, 0, 120, 54)     # 120 x 54 = tamaño de la imagen en pantalla
        pintor.setOpacity(sueño)
        pintor.drawPixmap(destino, self.img_dormido, QRectF(self.img_dormido.rect()))
        self.pintar_ojos_y_z(pintor, sueño, destino)

    def pintar_islas(self, pintor):
        """Todas las islas (siempre visibles: dormido o despierto; solo se van si las enrollas o guardas)."""
        pintor.save()
        self.enrollar_isla(pintor, 1)
        self.pintar_isla_hoy(pintor, 1.0)              # la isla Hoy (hora, fecha y clima), a la derecha
        pintor.restore()
        pintor.save()
        self.enrollar_isla(pintor, 2)
        self.pintar_isla_rend(pintor, 1.0)             # la isla Rendimiento, después de Hoy
        pintor.restore()
        pintor.save()
        self.enrollar_isla(pintor, 3)
        self.pintar_isla_enf(pintor, 1.0)              # tu sesión de enfoque (junto a la música o junto a Hoy)
        pintor.restore()
        pintor.save()
        self.enrollar_isla(pintor, 0)
        self.pintar_isla_iniciar(pintor, 1.0)          # sin música: "Abrir Spotify" (la isla no se pierde)
        pintor.restore()
        if self.mini > 0.01:
            pintor.save()
            self.enrollar_isla(pintor, 0)
            self.pintar_isla_dormido(pintor, suave(self.mini))
            pintor.restore()
        pintor.setOpacity(1)

    def pintar_ojos_y_z(self, pintor, sueño, destino):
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

    def pintar_alas(self, pintor, sueño):
        """Dormido con música: a la izquierda la portada girando como disco + la canción; a la derecha un ecualizador."""
        cuanto = suave(self.alas) * sueño
        if cuanto < 0.01:
            return
        izquierda, derecha = self.alas_musica()
        oscuro = self.config["tema"] != "claro"
        fondo = COLOR_ISLA_ARRIBA
        pintor.save()
        for ala, lado in ((izquierda, -1), (derecha, 1)):
            ancho = ala.width() * cuanto
            visible = QRectF(ala.right() - ancho if lado < 0 else ala.left(), ala.top(), ancho, ala.height())
            forma = QPainterPath()
            forma.addRoundedRect(visible.adjusted(0, -14, 0, 0), 13, 13)          # arriba recto (pegado al borde)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(0, 0, 0, 40))
            pintor.drawPath(forma.translated(0, 2))
            pintor.setBrush(fondo)
            pintor.setPen(QPen(QColor(255, 255, 255, 18) if oscuro else QColor(0, 0, 0, 20), 1))
            pintor.drawPath(forma)
            pintor.save()
            pintor.setClipPath(forma)
            pintor.setOpacity(limitar((cuanto - 0.4) / 0.6))
            if lado < 0:                               # portada girando + nombre de la canción
                disco = QPointF(ala.left() + 18, ala.center().y())
                pintor.save()
                pintor.translate(disco)
                pintor.rotate(self.tiempo * 40 % 360)
                circulo = QPainterPath()
                circulo.addEllipse(QPointF(0, 0), 10, 10)
                pintor.setClipPath(circulo, Qt.IntersectClip)
                if self.portada_musica is not None:
                    pintor.drawImage(QRectF(-10, -10, 20, 20), self.portada_musica)
                else:
                    pintor.fillRect(QRectF(-10, -10, 20, 20), COLOR_LUZ)
                pintor.restore()
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(fondo)
                pintor.drawEllipse(disco, 2.5, 2.5)                       # el hoyito del disco
                pintor.setFont(self.fuente_texto)
                pintor.setPen(COLOR_TEXTO)
                ancho_texto = int(ala.width() - 44)
                pintor.drawText(QRectF(ala.left() + 34, ala.top(), ancho_texto, ala.height()), Qt.AlignVCenter | Qt.AlignLeft,
                                pintor.fontMetrics().elidedText(self.musica.get("titulo", ""), Qt.ElideRight, ancho_texto))
            else:                                      # ecualizador que baila con la música
                for k in range(5):
                    altura = 4 + 11 * (0.5 + 0.5 * math.sin(self.tiempo * (5.5 + k * 0.7) + k * 1.3))
                    x = ala.left() + 14 + k * 7
                    pintor.setPen(Qt.NoPen)
                    pintor.setBrush(COLOR_LUZ)
                    pintor.drawRoundedRect(QRectF(x, ala.center().y() + 7 - altura, 4, altura), 2, 2)
            pintor.restore()
        pintor.restore()

    def pintar_dormido_al_ritmo(self, pintor, sueño):
        """Dormido con música: Brooh sigue dormido en su mando (ojos cerraditos que se mecen con el ritmo y
        notitas en vez de z) y a su izquierda la isla de música."""
        k = suave(self.mini)
        pintor.save()
        pintor.setOpacity(sueño)
        destino = QRectF(VENTANA_ANCHO / 2 - 60, 0, 120, 54)
        pintor.drawPixmap(destino, self.img_dormido, QRectF(self.img_dormido.rect()))
        # los ojos cerraditos: se mecen con cada golpe (y respiran un poquito, como siempre)
        respira = 0.5 + 0.5 * math.sin(self.tiempo * 1.8)
        pintor.setOpacity(sueño * (0.6 + 0.25 * respira + 0.15 * self.golpe))
        pintor.drawPixmap(destino.translated(0, -2.5 * self.golpe * k), self.img_dormido_ojos,
                          QRectF(self.img_dormido_ojos.rect()))
        # notitas que suben en vez de las z (sueña con tu canción)
        pintor.setOpacity(sueño)
        centro_x = VENTANA_ANCHO / 2
        color = self.color_portada or COLOR_LUZ
        for i, (dx, dy) in enumerate([(28, 16), (35, 8)]):
            fase = (self.tiempo * 0.6 + i * 0.5) % 1.0
            alfa = int(255 * k * math.sin(fase * math.pi) * 0.8)
            pintor.setPen(con_transparencia(color, alfa))
            pintor.setFont(self.fuente_z[i])
            pintor.drawText(QPointF(centro_x + dx + 2 * math.sin(fase * 6), dy + 6 - fase * 6), "♪")
        pintor.restore()

    def pintar_isla_dormido(self, pintor, k):
        """La isla de música: compacta (portada, canción, ecualizador) o extendida (todo para controlarla).
        Al tocarla crece suave; el contenido de un tamaño se desvanece y aparece el del otro."""
        isla = self.rect_isla_dormido()
        visible = QRectF(isla.right() - isla.width() * k, isla.top(), isla.width() * k, isla.height())
        forma = QPainterPath()
        forma.addRoundedRect(visible.adjusted(0, -22, 0, 0), 21, 21)          # arriba recto, pegado a la orilla
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
        acento = self.color_portada or COLOR_LUZ
        # sombra suave en capas (se ve "flotando" sin manchas)
        pintor.setPen(Qt.NoPen)
        for capa in range(3):
            pintor.setBrush(QColor(0, 0, 0, (16 if not claro else 9) - capa * 4))
            pintor.drawPath(forma.translated(0, 1.5 + capa * 1.5))
        fondo = QLinearGradient(visible.topLeft(), visible.bottomLeft())    # el mismo material del mando
        fondo.setColorAt(0, COLOR_ISLA_ARRIBA)
        fondo.setColorAt(1, COLOR_ISLA_ABAJO)
        pintor.setBrush(fondo)
        pintor.setPen(QPen(tenue(14), 1))
        pintor.drawPath(forma)
        self.pintar_latido_isla(pintor, visible)
        if k < 0.35:
            return
        pintor.save()
        pintor.setClipPath(forma)
        base = pintor.opacity() * limitar((k - 0.35) / 0.65)
        e = suave(self.extension)
        # --- compacta ---
        if e < 0.6 and self.vista("musica") == "mucho":
            pintor.setOpacity(base * (1 - e / 0.6))
            self.pintar_mucho_musica(pintor, isla, acento, tenue)
        elif e < 0.6:
            pintor.setOpacity(base * (1 - e / 0.6))
            arte = QRectF(isla.left() + 10, isla.top() + 8, 26, 26)
            self.pintar_portada(pintor, arte, 7)
            x0, x1 = arte.right() + 9, isla.right() - 44
            ancho = int(x1 - x0)
            if self.vista("musica") == "mucho" and self.musica.get("duracion", 0) > 0:   # Mucho: progreso abajo
                riel = QRectF(x0, isla.bottom() - 6, x1 - x0 + 30, 2)
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(tenue(26))
                pintor.drawRoundedRect(riel, 1, 1)
                pintor.setBrush(acento)
                avance = limitar(self.posicion_musica() / max(1.0, self.musica.get("duracion", 1.0)))
                pintor.drawRoundedRect(QRectF(riel.left(), riel.top(), riel.width() * avance, 2), 1, 1)
            if ancho < 36:                                   # Poco: solo portada y ecualizador
                ancho = 0
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(x0, isla.top() + 6, ancho, 15), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(self.musica.get("titulo", ""), Qt.ElideRight, ancho))
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(x0, isla.top() + 20, ancho, 14), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(self.musica.get("artista", ""), Qt.ElideRight, ancho))
            self.pintar_ecualizador(pintor, QPointF(isla.right() - 36, isla.top() + 21), acento, 1.0)
        # --- extendida ---
        if e > 0.4:
            pintor.setOpacity(base * limitar((e - 0.4) / 0.6))
            arte = QRectF(isla.left() + 16, isla.top() + 14, 58, 58)
            self.pintar_portada(pintor, arte, 12)
            x0, x1 = arte.right() + 12, isla.right() - 52
            ancho = int(x1 - x0)
            pintor.setFont(self.fuente_isla)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(x0, isla.top() + 22, ancho, 20), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(self.musica.get("titulo", ""), Qt.ElideRight, ancho))
            pintor.setFont(self.fuente_texto)
            if self.zona_bajo_mouse == "mus_app":
                pintor.setPen(acento)
                texto = f"Abrir en {nombre_de_app(self.musica.get('app'))}  ↗"
            else:
                pintor.setPen(COLOR_TEXTO_SUAVE)
                texto = self.musica.get("artista", "")
            pintor.drawText(QRectF(x0, isla.top() + 42, ancho, 15), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(texto, Qt.ElideRight, ancho))
            self.pintar_ecualizador(pintor, QPointF(isla.right() - 34, isla.top() + 40), acento, 1.25)
            # progreso: 1:42 ━━━━●──── -2:19
            duracion = self.musica.get("duracion", 0.0)
            posicion = self.posicion_musica()
            y = isla.top() + 94
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            if duracion > 0:
                pintor.drawText(QRectF(isla.left() + 12, y - 8, 36, 16), Qt.AlignRight | Qt.AlignVCenter, formato_tiempo(posicion))
                pintor.drawText(QRectF(isla.right() - 48, y - 8, 40, 16), Qt.AlignLeft | Qt.AlignVCenter,
                                "-" + formato_tiempo(max(0.0, duracion - posicion)))
            else:
                pintor.drawText(QRectF(isla.left(), y - 8, isla.width(), 16), Qt.AlignCenter, "En vivo")
            riel = QRectF(isla.left() + 54, y - 2, isla.width() - 108, 4)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(tenue(24))
            if duracion > 0:
                pintor.drawRoundedRect(riel, 2, 2)
            if duracion > 0:
                lleno = riel.width() * posicion / duracion
                pintor.setBrush(acento)
                pintor.drawRoundedRect(QRectF(riel.left(), riel.top(), lleno, 4), 2, 2)
                pintor.setBrush(COLOR_TEXTO)
                radio = 6 if self.zona_bajo_mouse == "mus_progreso" else 4.5     # se agranda: "puedes tocarme"
                pintor.drawEllipse(QPointF(riel.left() + lleno, riel.center().y()), radio, radio)
            # controles y volumen
            zonas = self.zonas_isla_dormido()
            if zonas:
                for zona, dibujo in (("mus_ant", "anterior"), ("mus_pausa", "pausa" if self.musica.get("sonando") else "play"),
                                     ("mus_sig", "siguiente")):
                    caja = zonas[zona]
                    encima = self.zona_bajo_mouse == zona
                    pintor.setPen(Qt.NoPen)
                    pintor.setBrush(tenue(26 if encima else 14) if zona != "mus_pausa" else tenue(34 if encima else 22))
                    pintor.drawEllipse(caja.center(), caja.width() / 2, caja.height() / 2)
                    pintor.save()
                    pintor.translate(caja.center())
                    escala = 1.5 if zona == "mus_pausa" else 1.15
                    pintor.scale(escala, escala)
                    self.pintar_control_musica(pintor, QRectF(-8, -8, 16, 16), dibujo, True, False, tenue)
                    pintor.restore()
                color = COLOR_TEXTO if self.zona_bajo_mouse in ("mus_mute", "mus_vol") else COLOR_TEXTO_SUAVE
                nivel = 0.0 if self.silenciado else (self.nivel_volumen if self.nivel_volumen is not None else 0.5)
                self.pintar_bocina(pintor, zonas["mus_mute"].center(), color, self.silenciado or nivel == 0)
                if "mus_vol" in zonas:
                    riel = zonas["mus_vol"]
                    linea = QRectF(riel.left(), riel.center().y() - 2, riel.width(), 4)
                    pintor.setPen(Qt.NoPen)
                    pintor.setBrush(tenue(24))
                    pintor.drawRoundedRect(linea, 2, 2)
                    pintor.setBrush(acento)
                    pintor.drawRoundedRect(QRectF(linea.left(), linea.top(), linea.width() * nivel, 4), 2, 2)
                    pintor.setBrush(COLOR_TEXTO)
                    pintor.drawEllipse(QPointF(linea.left() + linea.width() * nivel, linea.center().y()), 5, 5)
                else:
                    for zona, texto in (("mus_vol_menos", "−"), ("mus_vol_mas", "+")):
                        pintor.setFont(self.fuente_negrita)
                        pintor.setPen(COLOR_TEXTO if self.zona_bajo_mouse == zona else COLOR_TEXTO_SUAVE)
                        pintor.drawText(zonas[zona], Qt.AlignCenter, texto)
        pintor.restore()

    NOMBRES_ISLAS = {"isla_abrir": ("Tu música · toca para ver más", "rect_isla_dormido"),
                     "hoy_abrir": ("Hoy · toca para ver la semana y el clima", "rect_isla_hoy"),
                     "rend_abrir": ("Rendimiento · toca para ver más", "rect_isla_rend"),
                     "enf_abrir": ("Modo enfoque · toca para ver el reloj", "rect_isla_enf"),
                     "mus_iniciar": ("Abrir tu música y darle play", "rect_isla_iniciar"),
}

    def rect_nombre_isla(self):
        """Dónde va el nombre de la isla que tienes bajo el mouse (o None)."""
        nombre = self.NOMBRES_ISLAS.get(self.zona_bajo_mouse)
        if nombre is None or self.apertura > 0.05 or self.guardado > 0.3 or self.barra_vista_visible():
            return None
        isla = getattr(self, nombre[1])()
        return QRectF(isla.center().x() - 120, isla.bottom() + 4, 240, 20)

    def pintar_nombre_isla(self, pintor, sueño):
        caja = self.rect_nombre_isla()
        if caja is not None:
            self.pintar_etiqueta(pintor, self.NOMBRES_ISLAS[self.zona_bajo_mouse][0], caja.center(), sueño)
            pintor.setOpacity(1)

    def pintar_fondo_isla(self, pintor, visible):
        """El 'cuerpo' de una isla: mismo material que el mando, arriba recto, sombra suave. Devuelve su forma."""
        forma = QPainterPath()
        forma.addRoundedRect(visible.adjusted(0, -22, 0, 0), 21, 21)
        claro = self.config["tema"] == "claro"
        pintor.setPen(Qt.NoPen)
        for capa in range(3):
            pintor.setBrush(QColor(0, 0, 0, (16 if not claro else 9) - capa * 4))
            pintor.drawPath(forma.translated(0, 1.5 + capa * 1.5))
        fondo = QLinearGradient(visible.topLeft(), visible.bottomLeft())
        fondo.setColorAt(0, COLOR_ISLA_ARRIBA)
        fondo.setColorAt(1, COLOR_ISLA_ABAJO)
        pintor.setBrush(fondo)
        pintor.setPen(QPen(QColor(0, 0, 0, 14) if claro else QColor(255, 255, 255, 14), 1))
        pintor.drawPath(forma)
        self.pintar_latido_isla(pintor, visible)
        return forma

    def pintar_latido_isla(self, pintor, visible):
        """Con tu canción, una lucecita abajo de cada isla late con el ritmo (del color de la portada)."""
        if self.golpe < 0.03 or visible.width() < 30:
            return
        color = self.color_portada or COLOR_LUZ
        ancho = visible.width() * (0.22 + 0.18 * self.golpe)
        pintor.save()
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(color, int(40 + 150 * self.golpe)))
        pintor.drawRoundedRect(QRectF(visible.center().x() - ancho / 2, visible.bottom() - 3, ancho, 2.2), 1.1, 1.1)
        pintor.restore()

    def pintar_isla_hoy(self, pintor, sueño):
        """Isla Hoy. Compacta: 11:41 AM | ☁ 24°. Extendida: hora grande, ciudad, fecha, la semana con hoy
        marcado y el clima de las próximas horas."""
        k = suave(self.vis_hoy)
        if k < 0.01:
            return
        claro = self.config["tema"] == "claro"
        isla = self.rect_isla_hoy()
        pintor.save()
        pintor.setOpacity(sueño)
        visible = QRectF(isla.left(), isla.top(), isla.width() * k, isla.height())
        forma = self.pintar_fondo_isla(pintor, visible)
        if k < 0.35:
            pintor.restore()
            return
        pintor.setClipPath(forma)
        base = sueño * limitar((k - 0.35) / 0.65)
        e = suave(self.ext_hoy)
        ahora = QTime.currentTime()
        if self.doce_horas:
            hora_texto, sufijo = f"{(ahora.hour() + 11) % 12 + 1}:{ahora.minute():02d}", ("AM" if ahora.hour() < 12 else "PM")
        else:
            hora_texto, sufijo = f"{ahora.hour()}:{ahora.minute():02d}", ""
        clima = self.clima
        tipo, descripcion = tipo_de_clima(clima.get("codigo"), clima.get("es_dia", True)) if clima.get("ok") else ("nube", "")
        temp = f"{round(clima['temp'])}°" if clima.get("ok") else "--°"
        # --- compacta: 11:41 AM | ☁ 24° ---
        if e < 0.6 and self.vista("hoy") == "mucho":   # Mucho: hora grande, fecha completa y el clima con máx/mín
            pintor.setOpacity(base * (1 - e / 0.6))
            self.pintar_mucho_hoy(pintor, isla, hora_texto, sufijo, tipo, temp, claro)
        elif e < 0.6 and self.vista("hoy") == "poco":    # Poco: solo la hora
            pintor.setOpacity(base * (1 - e / 0.6))
            pintor.setFont(self.fuente_hoy)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(isla.left(), isla.top(), isla.width(), 34), Qt.AlignCenter, hora_texto)
        elif e < 0.6:
            pintor.setOpacity(base * (1 - e / 0.6))
            pintor.setFont(self.fuente_hoy)
            medida = pintor.fontMetrics()
            texto_hora = f"{hora_texto} {sufijo}".strip()
            if self.vista("hoy") == "mucho":                 # Mucho: también el día ("mar 1")
                texto_hora += "  ·  " + QLocale(QLocale.Spanish).toString(QDate.currentDate(), "ddd d").replace(".", "")
            ancho_total = medida.horizontalAdvance(texto_hora) + 21 + 22 + medida.horizontalAdvance(temp)
            x = isla.left() + (isla.width() - ancho_total) / 2
            y = isla.top() + 17
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(x, isla.top(), 200, 34), Qt.AlignLeft | Qt.AlignVCenter, texto_hora)
            x += medida.horizontalAdvance(texto_hora) + 10
            pintor.setPen(QPen(QColor(0, 0, 0, 30) if claro else QColor(255, 255, 255, 30), 1))
            pintor.drawLine(QPointF(x, y - 7), QPointF(x, y + 7))
            x += 11
            pintar_clima(pintor, tipo, QPointF(x + 9, y), 17, claro)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(x + 21, isla.top(), 60, 34), Qt.AlignLeft | Qt.AlignVCenter, temp)
        # --- extendida ---
        if e > 0.4:
            pintor.setOpacity(base * limitar((e - 0.4) / 0.6))
            izquierda, derecha = isla.left() + 16, isla.right() - 16
            pintor.setFont(self.fuente_reloj)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(izquierda, isla.top() + 6, 140, 32), Qt.AlignLeft | Qt.AlignVCenter, hora_texto)
            if sufijo:
                ancho_hora = pintor.fontMetrics().horizontalAdvance(hora_texto)
                pintor.setFont(self.fuente_hoy)
                pintor.setPen(COLOR_TEXTO_SUAVE)
                pintor.drawText(QRectF(izquierda + ancho_hora + 4, isla.top() + 14, 30, 22), Qt.AlignLeft | Qt.AlignVCenter, sufijo)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            ciudad = clima.get("ciudad") or (self.config.get("ciudad_clima") or ciudad_de_mi_zona())
            encima = self.zona_bajo_mouse == "hoy_ciudad"
            fuente = QFont(self.fuente_texto)
            fuente.setUnderline(encima)
            pintor.setFont(fuente)
            pintor.setPen(COLOR_TEXTO if encima else COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(derecha - 120, isla.top() + 12, 120, 16), Qt.AlignRight | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(ciudad, Qt.ElideRight, 104) + "  ✎")
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            hoy = QDate.currentDate()
            fecha = QLocale(QLocale.Spanish).toString(hoy, "dddd d 'de' MMMM")
            semana = [t for t in self.tareas if not t.get("hecha") and dias_para(t) is not None and dias_para(t) < 7]
            if semana:
                fecha += f"  ·  {len(semana)} {'entrega' if len(semana) == 1 else 'entregas'}"
            pintor.drawText(QRectF(izquierda, isla.top() + 38, 230, 15), Qt.AlignLeft | Qt.AlignVCenter, fecha)
            # la semana: L M M J V S D con hoy en un circulito
            lunes = hoy.addDays(1 - hoy.dayOfWeek())
            paso = (derecha - izquierda) / 7
            for i, letra in enumerate("LMMJVSD"):
                dia = lunes.addDays(i)
                cx = izquierda + paso * (i + 0.5)
                es_hoy = dia == hoy
                pintor.setFont(self.fuente_texto)
                pintor.setPen(COLOR_LUZ if es_hoy else COLOR_TEXTO_GRIS)
                pintor.drawText(QRectF(cx - 12, isla.top() + 58, 24, 13), Qt.AlignCenter, letra)
                if es_hoy:
                    pintor.setPen(Qt.NoPen)
                    pintor.setBrush(COLOR_LUZ)
                    pintor.drawEllipse(QPointF(cx, isla.top() + 82), 10, 10)
                pintor.setFont(self.fuente_hoy if es_hoy else self.fuente_texto)
                pintor.setPen(COLOR_SOBRE_LUZ if es_hoy else COLOR_TEXTO)
                pintor.drawText(QRectF(cx - 12, isla.top() + 74, 24, 16), Qt.AlignCenter, str(dia.day()))
                iso = dia.toString("yyyy-MM-dd")             # ese día hay entregas: un puntito de color
                if any(t.get("fecha") == iso and not t.get("hecha") for t in self.tareas):
                    pintor.setPen(Qt.NoPen)
                    pintor.setBrush(COLORES_ENTREGA["atrasada" if dia < hoy else "hoy"])
                    pintor.drawEllipse(QPointF(cx, isla.top() + 96), 2.2, 2.2)
            pintor.setPen(QPen(QColor(0, 0, 0, 22) if claro else QColor(255, 255, 255, 18), 1))
            pintor.drawLine(QPointF(izquierda, isla.top() + 102), QPointF(derecha, isla.top() + 102))
            # el clima: ahora y las próximas horas
            if clima.get("ok"):
                columnas = [("Ahora", clima["temp"], clima["codigo"], clima["es_dia"])]
                columnas += [(hora_corta(h["hora"], self.doce_horas), h["temp"], h["codigo"], h["es_dia"]) for h in clima["horas"]]
                paso = (derecha - izquierda) / len(columnas)
                for i, (etiqueta, grados, codigo, es_dia) in enumerate(columnas):
                    cx = izquierda + paso * (i + 0.5)
                    pintor.setFont(self.fuente_texto)
                    pintor.setPen(COLOR_TEXTO_GRIS)
                    pintor.drawText(QRectF(cx - 30, isla.top() + 108, 60, 13), Qt.AlignCenter, etiqueta)
                    pintar_clima(pintor, tipo_de_clima(codigo, es_dia)[0], QPointF(cx, isla.top() + 134), 22, claro)
                    pintor.setFont(self.fuente_hoy)
                    pintor.setPen(COLOR_TEXTO)
                    pintor.drawText(QRectF(cx - 30, isla.top() + 148, 60, 16), Qt.AlignCenter, f"{round(grados)}°")
            else:
                pintor.setFont(self.fuente_texto)
                pintor.setPen(COLOR_TEXTO_SUAVE)
                aviso = clima.get("error") or "Buscando el clima…"
                if clima.get("error", "").startswith("No encontré"):
                    aviso += "\nToca el nombre de la ciudad (arriba) para cambiarla."
                elif clima.get("error"):
                    aviso += "\nLo intento otra vez en un ratito."
                pintor.drawText(QRectF(izquierda, isla.top() + 108, derecha - izquierda, 56), Qt.AlignCenter | Qt.TextWordWrap, aviso)
        pintor.restore()

    def pintar_isla_rend(self, pintor, sueño):
        """Isla Rendimiento. Compacta: anillito de CPU + % + lucecita de estado que late. Extendida: tres medidores
        de vidrio (CPU, GPU, RAM) y pastillas con la red y el disco."""
        k = suave(self.vis_rend)
        if k < 0.01:
            return
        claro = self.config["tema"] == "claro"
        isla = self.rect_isla_rend()
        pintor.save()
        pintor.setOpacity(sueño)
        forma = self.pintar_fondo_isla(pintor, QRectF(isla.left(), isla.top(), isla.width() * k, isla.height()))
        if k < 0.35:
            pintor.restore()
            return
        pintor.setClipPath(forma)
        base = sueño * limitar((k - 0.35) / 0.65)
        e = suave(self.ext_rend)
        r = self.rendimiento
        cpu = r.get("cpu")
        carga = max(cpu or 0, r.get("ram") or 0)
        estado = QColor(76, 196, 106) if carga < 70 else QColor(240, 190, 70) if carga < 90 else QColor(235, 90, 80)
        # --- compacta "Mucho": CPU, GPU y RAM con sus barritas ---
        if e < 0.6 and self.vista("rend") == "mucho":
            pintor.setOpacity(base * (1 - e / 0.6))
            self.pintar_mucho_rend(pintor, isla, r, claro)
        # --- compacta: un anillito de vidrio con tu CPU ---
        elif e < 0.6:
            pintor.setOpacity(base * (1 - e / 0.6))
            centro_y = isla.top() + 17
            centro = QPointF(isla.left() + 22, centro_y)
            pintor.setPen(QPen(QColor(255, 255, 255, 22) if not claro else QColor(0, 0, 0, 22), 2.6))
            pintor.setBrush(Qt.NoBrush)
            pintor.drawEllipse(centro, 8, 8)
            lapiz = QPen(COLORES_RENDIMIENTO["cpu"], 2.6)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawArc(QRectF(centro.x() - 8, centro.y() - 8, 16, 16), 90 * 16, -int(360 * 16 * limitar((cpu or 0) / 100)))
            pintor.setFont(self.fuente_hoy)
            pintor.setPen(COLOR_TEXTO)
            if self.vista("rend") != "poco":                  # Poco: solo el anillito y la luz
                pintor.drawText(QRectF(isla.left() + 36, isla.top(), 44, 34), Qt.AlignLeft | Qt.AlignVCenter,
                                "--%" if cpu is None else f"{round(cpu)}%")
            late = 0.5 + 0.5 * math.sin(self.tiempo * (2 if carga < 70 else 5))   # late más rápido si va pesado
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(con_transparencia(estado, int(50 * late)))
            pintor.drawEllipse(QPointF(isla.right() - 16, centro_y), 6.5, 6.5)
            pintor.setBrush(estado)
            pintor.drawEllipse(QPointF(isla.right() - 16, centro_y), 3.5, 3.5)
        # --- extendida ---
        if e > 0.4:
            pintor.setOpacity(base * limitar((e - 0.4) / 0.6))
            pintor.setFont(self.fuente_hoy)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(isla.left() + 14, isla.top() + 6, 200, 20), Qt.AlignLeft | Qt.AlignVCenter, "Rendimiento")
            if self.config["modo_juego"] and self.barra_juego is not None and self.barra_juego.datos.get("juego"):
                pintor.setFont(self.fuente_texto)
                pintor.setPen(COLOR_TEXTO_SUAVE)
                pintor.drawText(QRectF(isla.right() - 150, isla.top() + 6, 136, 20), Qt.AlignRight | Qt.AlignVCenter,
                                "" + self.barra_juego.datos["juego"])

            def mbps(valor):
                return "--" if valor is None else (f"{valor:.1f}" if valor < 100 else f"{round(valor)}")
            # tres medidores de vidrio: CPU, GPU y RAM (como el reloj del modo enfoque)
            ram_detalle = "" if r.get("ram_usada") is None else f"{r['ram_usada']:.1f}/{r['ram_total']:.0f} GB"
            medidores = [("cpu", "CPU", cpu, ""), ("gpu", "GPU", r.get("gpu"), ""), ("ram", "RAM", r.get("ram"), ram_detalle)]
            paso = (isla.width() - 28) / 3
            for i, (clave, nombre, valor, detalle) in enumerate(medidores):
                centro = QPointF(isla.left() + 14 + paso * (i + 0.5), isla.top() + 66)
                self.pintar_anillo_3d(pintor, centro, 23, limitar((valor or 0) / 100), COLORES_RENDIMIENTO[clave], True,
                                      "--" if valor is None else f"{round(valor)}%", "", aura=False)
                pintor.setFont(self.fuente_texto)
                pintor.setPen(COLOR_TEXTO_SUAVE)
                pintor.drawText(QRectF(centro.x() - paso / 2, isla.top() + 96, paso, 14), Qt.AlignCenter,
                                nombre + (f" · {detalle}" if detalle else ""))
            # abajo: red y disco en pastillas de vidrio
            pastillas = [("bajada", f"↓ {mbps(r.get('bajada'))} Mbps", None), ("subida", f"↑ {mbps(r.get('subida'))} Mbps", None),
                         ("disco", "Disco " + ("--" if r.get("disco") is None else f"{round(r['disco'])}%"), r.get("disco"))]
            ancho = (isla.width() - 28 - 12) / 3
            for i, (clave, texto, porcentaje) in enumerate(pastillas):
                caja = QRectF(isla.left() + 14 + i * (ancho + 6), isla.top() + 120, ancho, 24)
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(QColor(0, 0, 0, 50) if not claro else QColor(0, 0, 0, 12))
                pintor.drawRoundedRect(caja.translated(0, 1), 12, 12)
                vidrio = QLinearGradient(caja.topLeft(), caja.bottomLeft())
                vidrio.setColorAt(0, QColor(255, 255, 255, 24) if not claro else QColor(255, 255, 255, 200))
                vidrio.setColorAt(1, QColor(255, 255, 255, 8) if not claro else QColor(240, 242, 246, 200))
                pintor.setBrush(vidrio)
                pintor.drawRoundedRect(caja, 12, 12)
                if porcentaje is not None:                     # el disco se "llena" por dentro
                    pintor.setBrush(con_transparencia(COLORES_RENDIMIENTO[clave], 70))
                    relleno = QPainterPath()
                    relleno.addRoundedRect(caja, 12, 12)
                    pintor.save()
                    pintor.setClipPath(relleno)
                    pintor.drawRect(QRectF(caja.left(), caja.top(), caja.width() * limitar(porcentaje / 100), caja.height()))
                    pintor.restore()
                pintor.setFont(self.fuente_texto)
                pintor.setPen(COLORES_RENDIMIENTO[clave].lighter(115) if not claro else COLOR_TEXTO)
                pintor.drawText(caja, Qt.AlignCenter, texto)
        pintor.restore()

    def pintar_ecualizador(self, pintor, centro, color, escala):
        """5 barritas que bailan con la canción (con el golpe real si se puede medir)."""
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color)
        for i in range(5):
            onda = 0.5 + 0.5 * math.sin(self.tiempo * (5.2 + i * 0.9) + i * 1.7)
            altura = (3 + 11 * (onda * 0.55 + self.golpe * 0.45)) * escala if self.musica.get("sonando") else 3 * escala
            x = centro.x() + (i - 2) * 5 * escala
            pintor.drawRoundedRect(QRectF(x - 1.5 * escala, centro.y() - altura / 2, 3 * escala, altura), 1.5 * escala, 1.5 * escala)

    def pintar_musica_ritmo(self, pintor):
        """Despierto 'Al ritmo': portada grande, canción, artista, ⏮ ⏯ ⏭, progreso con tiempos y el volumen parado."""
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)   # sombrita según el tema
        tarjeta = self.rect_tarjeta_musica()
        zonas = self.zonas_musica()
        # portada
        arte = QRectF(tarjeta.left() + 6, tarjeta.top() + 6, 66, 66)
        self.pintar_portada(pintor, arte, 10)
        # canción y artista
        x = arte.right() + 10
        ancho = int(tarjeta.right() - x - 4)
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x, tarjeta.top() + 8, ancho, 18), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(self.musica.get("titulo", ""), Qt.ElideRight, ancho))
        pintor.setFont(self.fuente_texto)
        if self.zona_bajo_mouse in ("mus_app", "mus_app_t"):
            pintor.setPen(COLOR_LUZ)
            texto = f"Abrir en {nombre_de_app(self.musica.get('app'))}  ↗"
        else:
            pintor.setPen(COLOR_TEXTO_SUAVE)
            texto = self.musica.get("artista", "")
        pintor.drawText(QRectF(x, tarjeta.top() + 26, ancho, 15), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(texto, Qt.ElideRight, ancho))
        for zona, dibujo in (("mus_ant", "anterior"), ("mus_pausa", "pausa" if self.musica.get("sonando") else "play"),
                             ("mus_sig", "siguiente")):
            self.pintar_control_musica(pintor, zonas[zona], dibujo, self.zona_bajo_mouse == zona, zona == "mus_pausa", tenue)
        # progreso con tiempos (como en tu foto)
        duracion = self.musica.get("duracion", 0.0)
        barra = QRectF(arte.left(), tarjeta.bottom() - 18, tarjeta.right() - 4 - arte.left(), 3)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(tenue(28))
        pintor.drawRoundedRect(barra, 1.5, 1.5)
        if duracion > 0:
            pintor.setBrush(COLOR_TEXTO)
            pintor.drawRoundedRect(QRectF(barra.left(), barra.top(), barra.width() * self.posicion_musica() / duracion, 3), 1.5, 1.5)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            tiempos = QRectF(barra.left(), barra.bottom() + 1, barra.width(), 13)
            pintor.drawText(tiempos, Qt.AlignLeft | Qt.AlignVCenter, formato_tiempo(self.posicion_musica()))
            pintor.drawText(tiempos, Qt.AlignRight | Qt.AlignVCenter, formato_tiempo(duracion))
        # una rayita que separa la música de Brooh
        pintor.setPen(QPen(tenue(18), 1))
        pintor.drawLine(punto_en_pantalla(236, 24), punto_en_pantalla(236, 94))
    def pintar_portada(self, pintor, arte, radio):
        """La portada de la canción con esquinas redondas (o un degradado si la app no manda portada)."""
        forma = QPainterPath()
        forma.addRoundedRect(arte, radio, radio)
        pintor.save()
        pintor.setClipPath(forma, Qt.IntersectClip)
        if self.portada_musica is not None:
            pintor.drawImage(arte, self.portada_musica)
        else:
            degradado = QLinearGradient(arte.topLeft(), arte.bottomRight())
            degradado.setColorAt(0, QColor(255, 140, 90))
            degradado.setColorAt(1, QColor(150, 60, 160))
            pintor.fillRect(arte, degradado)
        pintor.restore()
        pintor.setPen(QPen(QColor(255, 255, 255, 22), 1))
        pintor.setBrush(Qt.NoBrush)
        pintor.drawRoundedRect(arte.adjusted(0.5, 0.5, -0.5, -0.5), radio, radio)

    def pintar_panel_musica(self, pintor):
        """Despierto con música: portada, canción, ⏮ ⏯ ⏭, progreso y volumen (junto a los ojos)."""
        caja = self.rect_panel_musica()
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)   # sombrita según el tema
        pintor.setPen(QPen(tenue(16), 1))
        pintor.setBrush(tenue(9))
        pintor.drawRoundedRect(caja, 14, 14)
        arte = QRectF(caja.left() + 8, caja.top() + 8, 40, 40)
        forma = QPainterPath()
        forma.addRoundedRect(arte, 8, 8)
        pintor.save()
        pintor.setClipPath(forma, Qt.IntersectClip)
        if self.portada_musica is not None:
            pintor.drawImage(arte, self.portada_musica)
        else:
            degradado = QLinearGradient(arte.topLeft(), arte.bottomRight())
            degradado.setColorAt(0, QColor(255, 140, 90))
            degradado.setColorAt(1, QColor(150, 60, 160))
            pintor.fillRect(arte, degradado)
        pintor.restore()
        x = arte.right() + 8
        ancho = int(caja.right() - x - 8)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x, caja.top() + 7, ancho, 14), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(self.musica.get("titulo", ""), Qt.ElideRight, ancho))
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(x, caja.top() + 20, ancho, 13), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(self.musica.get("artista", ""), Qt.ElideRight, ancho))
        zonas = self.zonas_musica()
        for zona, dibujo in (("mus_ant", "anterior"), ("mus_pausa", "pausa" if self.musica.get("sonando") else "play"),
                             ("mus_sig", "siguiente")):
            self.pintar_control_musica(pintor, zonas[zona], dibujo, self.zona_bajo_mouse == zona, zona == "mus_pausa", tenue)
        duracion = self.musica.get("duracion", 0.0)
        barra = QRectF(caja.left() + 10, caja.top() + 61, caja.width() - 20, 3)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(tenue(28))
        pintor.drawRoundedRect(barra, 1.5, 1.5)
        if duracion > 0:
            pintor.setBrush(COLOR_TEXTO)
            pintor.drawRoundedRect(QRectF(barra.left(), barra.top(), barra.width() * self.posicion_musica() / duracion, 3), 1.5, 1.5)
        # Volumen: 🔈 y la barrita (o − / + si no se puede leer el volumen de la app)
        mute = zonas["mus_mute"]
        color = COLOR_TEXTO if self.zona_bajo_mouse == "mus_mute" else COLOR_TEXTO_SUAVE
        self.pintar_bocina(pintor, mute.center(), color, self.silenciado or self.nivel_volumen == 0)
        if "mus_vol" in zonas:
            riel = zonas["mus_vol"]
            nivel = 0.0 if self.silenciado else (self.nivel_volumen if self.nivel_volumen is not None else 0.5)
            linea = QRectF(riel.left(), riel.center().y() - 2, riel.width(), 4)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(tenue(28))
            pintor.drawRoundedRect(linea, 2, 2)
            pintor.setBrush(COLOR_LUZ)
            pintor.drawRoundedRect(QRectF(linea.left(), linea.top(), linea.width() * nivel, 4), 2, 2)
            encima = self.zona_bajo_mouse == "mus_vol" or (self.mouse_presionado and self.zona_presionada == "mus_vol")
            pintor.setBrush(COLOR_TEXTO)
            pintor.drawEllipse(QPointF(linea.left() + linea.width() * nivel, linea.center().y()), 6 if encima else 5, 6 if encima else 5)
        else:
            for zona, texto in (("mus_vol_menos", "−"), ("mus_vol_mas", "+")):
                caja_boton = zonas[zona]
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_BOTON_ENCIMA if self.zona_bajo_mouse == zona else tenue(18))
                pintor.drawRoundedRect(caja_boton, 9, 9)
                pintor.setFont(self.fuente_negrita)
                pintor.setPen(COLOR_TEXTO)
                pintor.drawText(caja_boton, Qt.AlignCenter, texto)

    def pintar_control_musica(self, pintor, rect, dibujo, encima, principal, tenue):
        pintor.setPen(Qt.NoPen)
        if principal or encima:
            pintor.setBrush(tenue(36 if principal else 22))
            pintor.drawEllipse(rect.center(), 11, 11)
        color = COLOR_TEXTO if encima or principal else COLOR_TEXTO_SUAVE
        pintor.setBrush(color)
        lapiz = QPen(color, 1.6)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        c = rect.center()
        if dibujo == "pausa":
            pintor.drawLine(c + QPointF(-2.5, -4), c + QPointF(-2.5, 4))
            pintor.drawLine(c + QPointF(2.5, -4), c + QPointF(2.5, 4))
        elif dibujo == "play":
            pintor.drawPolygon(QPolygonF([c + QPointF(-2.5, -4.5), c + QPointF(4.5, 0), c + QPointF(-2.5, 4.5)]))
        else:
            lado = 1 if dibujo == "siguiente" else -1
            pintor.drawPolygon(QPolygonF([c + QPointF(-3.5 * lado, -4), c + QPointF(2 * lado, 0), c + QPointF(-3.5 * lado, 4)]))
            pintor.drawLine(c + QPointF(4 * lado, -4), c + QPointF(4 * lado, 4))

    def pintar_bocina(self, pintor, c, color, silencio):
        lapiz = QPen(color, 1.4)
        lapiz.setCapStyle(Qt.RoundCap)
        lapiz.setJoinStyle(Qt.RoundJoin)
        pintor.setPen(lapiz)
        pintor.setBrush(color)
        pintor.drawPolygon(QPolygonF([c + QPointF(-6, -2), c + QPointF(-3, -2), c + QPointF(1, -5.5),
                                      c + QPointF(1, 5.5), c + QPointF(-3, 2), c + QPointF(-6, 2)]))
        pintor.setBrush(Qt.NoBrush)
        if silencio:
            pintor.drawLine(c + QPointF(3.5, -3), c + QPointF(8, 3))
            pintor.drawLine(c + QPointF(3.5, 3), c + QPointF(8, -3))
        else:
            pintor.drawArc(QRectF(c.x() - 3, c.y() - 4, 8, 8), -50 * 16, 100 * 16)
            pintor.drawArc(QRectF(c.x() - 4, c.y() - 7, 14, 14), -50 * 16, 100 * 16)

    # ======================================================
    #  7.7 La barra de botones
    # ======================================================
    def pintar_barra(self, pintor, opacidad):
        # Fondo de la barra: una cápsula un poco más clara
        fondo = rect_en_pantalla(BARRA_FONDO[0], BARRA_Y - 17, BARRA_FONDO[1], BARRA_Y + 17)
        claro = self.config["tema"] == "claro"
        pintor.setPen(Qt.NoPen)                          # cápsula de vidrio: sombra, cuerpo y filo de luz arriba
        pintor.setBrush(QColor(0, 0, 0, 30 if not claro else 14))
        pintor.drawRoundedRect(fondo.translated(0, 1.6), 17, 17)
        cuerpo = QLinearGradient(fondo.topLeft(), fondo.bottomLeft())
        cuerpo.setColorAt(0, COLOR_BARRA_FONDO.lighter(125 if not claro else 103))
        cuerpo.setColorAt(1, COLOR_BARRA_FONDO.darker(110 if not claro else 103))
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(COLOR_BARRA_BORDE, 1))
        pintor.drawRoundedRect(fondo, 17, 17)
        pintor.setPen(QPen(QColor(255, 255, 255, 22 if not claro else 120), 0.8))
        pintor.drawLine(QPointF(fondo.left() + 16, fondo.top() + 0.8), QPointF(fondo.right() - 16, fondo.top() + 0.8))
        if self.golpe > 0.03:                            # la barra late con tu canción
            pintor.setPen(QPen(con_transparencia(self.color_portada or COLOR_LUZ, int(90 * self.golpe)), 1.2))
            pintor.setBrush(Qt.NoBrush)
            pintor.drawRoundedRect(fondo.adjusted(-1, -1, 1, 1), 18, 18)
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
                if zona == "enfoque" and self.sesion is not None:
                    nombre = f"{self.sesion.tema} · faltan {self.sesion.texto_tiempo()}"
                self.pintar_etiqueta(pintor, nombre, punto_en_pantalla(x, BARRA_Y - 28), opacidad * brillo)

    def herramienta(self, zona):
        return next((h for h in INVENTARIO if h["id"] == zona), None)

    def boton_activo(self, zona):
        """¿Este botón corresponde a lo que se ve ahora en la pantalla?"""
        return ((zona == "pdf" and self.pantalla == "pdf")
                or (zona in ("tareas", "captura") and self.pantalla == zona)
                or (zona == "enfoque" and self.pantalla in ("enfoque", "enfoque_fin"))
                or (zona == "ia" and self.ia is not None and self.ia.isVisible())
                or (zona == "opciones" and self.pantalla == "opciones")
                or (self.pantalla == "pronto" and self.herramienta_pronto is not None
                    and self.herramienta_pronto["id"] == zona))

    def pintar_boton_barra(self, pintor, zona, icono, x, opacidad):
        brillo = self.brillo.get(zona, 0.0)
        sacude = math.sin(self.sacudida.get(zona, 0.0) * 45) * 4 * self.sacudida.get(zona, 0.0)
        presionado = self.mouse_presionado and self.zona_presionada == zona and self.zona_bajo_mouse == zona
        centro = punto_en_pantalla(x + sacude, BARRA_Y + (1.2 if presionado else 0))
        pop = self.rebote.get(zona, 0.0)
        radio = RADIO_BOTON * (1 + 0.07 * brillo + 0.14 * math.sin(pop * math.pi) * pop - (0.06 if presionado else 0)
                               + 0.03 * self.golpe)        # crece con el mouse, se hunde al presionar, hace "pop"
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
            if not presionado:                               # sombrita debajo: el botón "flota"
                pintor.setBrush(QColor(0, 0, 0, 45))
                pintor.drawEllipse(centro + QPointF(0, 1.3), radio, radio)
            base = self.mezclar_color(COLOR_BOTON, COLOR_BOTON_ENCIMA, brillo)
            esfera = QRadialGradient(centro + QPointF(-radio * 0.35, -radio * 0.45), radio * 1.5)
            esfera.setColorAt(0, base.lighter(135 if not presionado else 105))
            esfera.setColorAt(1, base.darker(112 if not presionado else 130))
            pintor.setBrush(esfera)
            pintor.setPen(QPen(QColor(255, 255, 255, 16), 0.8))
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
        pintor.setPen(Qt.NoPen)                               # sombrita: flota encima de lo que haya detrás
        pintor.setBrush(QColor(0, 0, 0, 90))
        pintor.drawRoundedRect(caja.translated(0, 1.5), 8, 8)
        pintor.setPen(QPen(COLOR_ETIQUETA_BORDE, 1))
        fondo = QColor(COLOR_ETIQUETA_FONDO)
        fondo.setAlpha(250)                                   # sólida: el texto de atrás no se cuela
        pintor.setBrush(fondo)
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
        if expresion == "normal" and self.sesion is not None and self.sesion.aviso is not None:
            expresion = "preocupado"                 # te fuiste a YouTube: Brooh se preocupa
        if expresion == "normal" and self.ms_guino > 0:
            expresion = "guino"                      # ¡listo! (guardaste, empezaste, deshiciste)
        if expresion == "normal" and self.zona_bajo_mouse in ("e_empezar", "c_recortar", "soltar"):
            expresion = "emocionado"                 # vas a empezar algo
        if expresion == "normal" and self.sesion is not None and self.sesion.pausa is None and self.pantalla == "enfoque":
            expresion = "enfocado"
        if expresion == "normal" and self.musica_sonando() and self.pantalla == "inicio":
            expresion = "disfrutando"                # suena tu canción
        if expresion == "normal" and self.pantalla in ("inicio", "tareas") and self.entregas_urgentes():
            expresion = "preocupado"                 # hay algo para hoy o atrasado
        pintar_ojos(pintor, centro, ancho, alto, apertura, mirar, feliz=self.ms_feliz > 0, expresion=expresion)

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
            centro = self.centro_ojos_inicio()
            tamano = mezclar(1.0, 0.85, suave(self.panel_musica))     # con música, los ojos se hacen un poquito
            if self.al_ritmo():
                tamano = mezclar(1.0, 0.78, suave(self.panel_musica)) * (1.0 + 0.06 * self.golpe)   # ...y "laten"
            self.dibujar_ojos(pintor, centro, 26 * tamano, 34 * tamano, ojos_abiertos, self.mirada(centro, 1.0))
            if self.panel_musica > 0.01:
                pintor.setOpacity(opacidad * suave(self.panel_musica))
                if self.al_ritmo():
                    self.pintar_musica_ritmo(pintor)
                else:
                    self.pintar_panel_musica(pintor)
                pintor.setOpacity(opacidad)
            elif self.panel_tablero > 0.01:                # sin música: tu día de un vistazo
                pintor.setOpacity(opacidad * suave(self.panel_tablero))
                self.pintar_tablero(pintor)
                pintor.setOpacity(opacidad)
            return

        # Encabezado: ojitos chiquitos + título + botón ✕ para regresar
        centro_ojos = punto_en_pantalla(MARGEN + 12, CONTENIDO_Y + 9)
        self.dibujar_ojos(pintor, centro_ojos, 7, 9, ojos_abiertos, self.mirada(centro_ojos, 0.3))
        titulos = {"pdf": "Herramientas PDF", "opciones": "Opciones", "islas": "Islas",
                   "tareas": "Tareas", "respirar": "Respira conmigo",
                   "enfoque": "Modo enfoque", "enfoque_fin": "¡Sesión terminada!",
                   "captura": "Captura inteligente",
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
        elif self.pantalla == "islas":
            self.pintar_pantalla_islas(pintor)
        elif self.pantalla == "tareas":
            self.pintar_pantalla_tareas(pintor)
        elif self.pantalla == "captura":
            self.pintar_pantalla_captura(pintor)
        elif self.pantalla == "respirar":
            self.pintar_respirar(pintor)
        elif self.pantalla == "enfoque" and self.sesion is not None:
            self.pintar_enfoque_vivo(pintor)
        elif self.pantalla == "enfoque":
            self.pintar_pantalla_enfoque(pintor)
        elif self.pantalla == "enfoque_fin":
            self.pintar_enfoque_fin(pintor)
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
        vivo = self.arrastrando_archivos or encima
        pozo = QLinearGradient(zona.topLeft(), zona.bottomLeft())           # hundido: oscuro arriba, más claro abajo
        pozo.setColorAt(0, QColor(0, 0, 0, 70))
        pozo.setColorAt(1, con_transparencia(COLOR_LUZ, 40) if self.arrastrando_archivos else QColor(255, 255, 255, 8))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(pozo)
        pintor.drawRoundedRect(zona, 12, 12)
        if vivo:                                                           # luz que respira en la orilla
            aura = 0.5 + 0.5 * math.sin(self.tiempo * 3)
            pintor.setPen(QPen(con_transparencia(COLOR_LUZ, int(60 + 80 * aura)), 2.4))
            pintor.setBrush(Qt.NoBrush)
            pintor.drawRoundedRect(zona.adjusted(-1, -1, 1, 1), 13, 13)
        lapiz = QPen(COLOR_LUZ if vivo else COLOR_LINEA, 1.2)
        lapiz.setStyle(Qt.DashLine)
        lapiz.setDashOffset(-self.tiempo * 6 if vivo else 0)               # la línea punteada "camina"
        pintor.setPen(lapiz)
        pintor.setBrush(Qt.NoBrush)
        pintor.drawRoundedRect(zona.adjusted(3, 3, -3, -3), 10, 10)
        if self.arrastrando_archivos:
            primera, segunda = "Suéltalos aquí ✦", "y te muestro qué puedo hacer"
        elif self.ventanilla is not None:
            primera, segunda = "Tu ventanilla sigue abierta", "Haz clic para volver a ella"
        else:
            primera, segunda = "Arrastra tus archivos aquí", "o haz clic para elegirlos · Word, Excel, fotos o PDF"
        flota = math.sin(self.tiempo * 2.2) * (2.5 if vivo else 1.2)          # el ícono flota (con su sombrita)
        icono = QPointF(zona.center().x(), zona.top() + 17 + flota - (2 if vivo else 0))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 50))
        pintor.drawEllipse(QPointF(icono.x(), zona.top() + 29), 9 - flota * 0.6, 2)
        self.dibujar_icono(pintor, "doc", icono, 1.1, COLOR_LUZ if vivo else COLOR_TEXTO_GRIS)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(zona.left(), zona.top() + 30, zona.width(), 16), Qt.AlignCenter, primera)
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(zona.left(), zona.top() + 46, zona.width(), 14), Qt.AlignCenter, segunda)

    def filas_opciones(self):
        return [("t_abrir_al_pasar", "Abrir al pasar el mouse", self.config["abrir_al_pasar"]),
                ("t_iniciar_windows", "Iniciar con tu Mac" if ES_MAC else "Iniciar con Windows", self.inicio_con_windows),
                ("t_mover_libre", "Moverlo libremente", self.config["mover_libre"]),
                ("abrir_islas", "Islas (música, hoy…)", None)]          # None = abre otra pantalla ›

    def filas_islas(self):
        return [("t_musica", "Música (Spotify y más)", self.config["musica"]),
                ("t_hoy", "Hoy: hora, fecha y clima", self.config["hoy"]),
                ("t_rendimiento", "Rendimiento: CPU, GPU, RAM", self.config["rendimiento"]),
                ("t_juego", "Modo juego: FPS al jugar", self.config["modo_juego"])]

    def rect_fila(self, i):
        return rect_en_pantalla(MARGEN - 4, 44 + i * 16, 206, 60 + i * 16)     # 4 filas caben arriba de la barra

    def rect_vista(self, i):
        return rect_en_pantalla(230, 45 + i * 16, PANTALLA_ANCHO - MARGEN, 59 + i * 16)     # 4 botones arriba de la barra

    def pintar_pantalla_opciones(self, pintor):
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(rect_en_pantalla(MARGEN + 2, 32, 200, 44), Qt.AlignVCenter | Qt.AlignLeft, "GENERAL")
        pintor.drawText(rect_en_pantalla(232, 32, PANTALLA_ANCHO, 44), Qt.AlignVCenter | Qt.AlignLeft, "VISTA")
        pintor.setPen(QPen(COLOR_LINEA, 1))
        pintor.drawLine(punto_en_pantalla(218, 36), punto_en_pantalla(218, 108))

        self.pintar_filas(pintor, self.filas_opciones())

        for i, (zona, simbolo, texto) in enumerate(OPCIONES_VISTA):
            caja = self.rect_vista(i)
            self.pintar_boton_relieve(pintor, caja, "", self.zona_bajo_mouse == zona, zona=zona)
            if self.mouse_presionado and self.zona_presionada == zona and self.zona_bajo_mouse == zona:
                caja = caja.translated(0, 1.2)
            pintor.setFont(self.fuente_simbolo)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(caja.x() + 5, caja.y(), 14, caja.height()), Qt.AlignCenter, simbolo)
            if zona == "tema":
                texto = "Tema: " + ("Oscuro" if self.config["tema"] == "oscuro" else "Claro")
            elif zona == "estilo_musica":
                texto = "Música: " + ("Al ritmo" if self.config["estilo_musica"] == "ritmo" else "Clásica")
            pintor.setFont(self.fuente_texto)
            pintor.drawText(caja.adjusted(24, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, texto)

    def pintar_filas(self, pintor, filas):
        """Filas de opciones: texto + interruptor (o › si la fila abre otra pantalla)."""
        for i, (zona, texto, activo) in enumerate(filas):
            fila = self.rect_fila(i)
            if self.zona_bajo_mouse == zona:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_RESALTE)
                pintor.drawRoundedRect(fila, 7, 7)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(fila.adjusted(6, 0, -34, 0), Qt.AlignVCenter | Qt.AlignLeft, texto)
            if activo is None:                         # abre otra pantalla
                pintor.setFont(self.fuente_titulo)
                pintor.setPen(COLOR_TEXTO_SUAVE)
                pintor.drawText(QRectF(fila.right() - 24, fila.top(), 18, fila.height()), Qt.AlignCenter, "›")
                continue
            self.pintar_interruptor(pintor, QRectF(fila.right() - 30, fila.center().y() - 6.5, 24, 13), activo, zona)

    def pintar_interruptor(self, pintor, pista, activo, zona):
        """Interruptor 3D: canal hundido que se llena de luz y una perilla-esfera que se desliza con rebote."""
        k = self.perillas.get(zona, 1.0 if activo else 0.0)
        k += ((1.0 if activo else 0.0) - k) * 0.3                   # se desliza (no salta)
        self.perillas[zona] = k
        pintor.save()
        pintor.setPen(Qt.NoPen)
        canal = QLinearGradient(pista.topLeft(), pista.bottomLeft())
        apagado = COLOR_INTERRUPTOR_APAGADO
        canal.setColorAt(0, self.mezclar_color(apagado.darker(125), COLOR_LUZ.darker(125), k))
        canal.setColorAt(1, self.mezclar_color(apagado.lighter(110), COLOR_LUZ.lighter(105), k))
        pintor.setBrush(canal)
        pintor.drawRoundedRect(pista, 6.5, 6.5)
        pintor.setPen(QPen(QColor(0, 0, 0, 70), 0.8))                 # sombra interior arriba (hundido)
        pintor.drawLine(QPointF(pista.left() + 5, pista.top() + 1), QPointF(pista.right() - 5, pista.top() + 1))
        x = mezclar(pista.left() + 6.5, pista.right() - 6.5, k)
        centro = QPointF(x, pista.center().y())
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 60))
        pintor.drawEllipse(centro + QPointF(0, 1.1), 5.4, 5.4)
        esfera = QRadialGradient(centro + QPointF(-1.6, -2), 7)
        esfera.setColorAt(0, QColor(255, 255, 255))
        esfera.setColorAt(1, COLOR_PERILLA.darker(115))
        pintor.setBrush(esfera)
        pintor.drawEllipse(centro, 5.2, 5.2)
        pintor.restore()

    # ---------- Pantalla: Islas ----------
    def pintar_pantalla_islas(self, pintor):
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(rect_en_pantalla(MARGEN + 2, 32, 200, 44), Qt.AlignVCenter | Qt.AlignLeft, "JUNTO A BROOH DORMIDO")
        self.pintar_filas(pintor, self.filas_islas())
        pintor.setPen(QPen(COLOR_LINEA, 1))
        pintor.drawLine(punto_en_pantalla(218, 36), punto_en_pantalla(218, 108))
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(rect_en_pantalla(232, 32, PANTALLA_ANCHO, 44), Qt.AlignVCenter | Qt.AlignLeft, "CON PESTAÑAS")
        modo = self.config.get("islas_arriba", "siempre")
        _, nombre, explicacion = next(m for m in MODOS_ISLAS_ARRIBA if m[0] == modo)
        caja = self.rect_vista(0)
        self.pintar_boton_relieve(pintor, caja, "", self.zona_bajo_mouse == "modo_islas", zona="modo_islas")
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(caja.adjusted(10, 0, -8, 0), Qt.AlignVCenter | Qt.AlignLeft, nombre)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(caja.adjusted(10, 0, -8, 0), Qt.AlignVCenter | Qt.AlignRight, "▸")
        pintor.drawText(rect_en_pantalla(230, 64, PANTALLA_ANCHO - MARGEN, 108), Qt.AlignLeft | Qt.TextWordWrap, explicacion)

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
        elif self.pantalla == "inicio" and self.panel_musica > 0.9:
            resultado.update(self.zonas_musica())
        elif self.pantalla == "inicio" and self.panel_tablero > 0.9:
            resultado.update(self.zonas_tablero())
        if self.pantalla == "opciones":
            for i, (zona, _, _) in enumerate(self.filas_opciones()):
                resultado[zona] = self.rect_fila(i)
            for i, (zona, _, _) in enumerate(OPCIONES_VISTA):
                resultado[zona] = self.rect_vista(i)
        if self.pantalla == "tareas":
            resultado.update(self.zonas_tareas())
        if self.pantalla == "captura":
            resultado.update(self.zonas_captura())
        if self.pantalla == "enfoque":
            resultado.update(self.zonas_enfoque_vivo() if self.sesion is not None else self.zonas_enfoque())
        if self.pantalla == "enfoque_fin":
            resultado.update(self.zonas_enfoque_fin())
        if self.pantalla == "islas":
            for i, (zona, _, _) in enumerate(self.filas_islas()):
                resultado[zona] = self.rect_fila(i)
            resultado["modo_islas"] = self.rect_vista(0)
        return resultado

    def zona_en(self, punto):
        """¿Qué zona hay en este punto de la ventana? None si ninguna."""
        if self.apertura < 0.9:
            if self.apertura < 0.05 and self.enrollado_k > 0.5:    # enrollado: solo la cejita con sus ojos
                return "r_mostrar" if self.rect_ceja().contains(QPointF(punto)) else None
            if self.apertura < 0.05 and self.rapidos > 0.6:         # los botones rápidos junto al mando
                for zona, caja in self.zonas_rapidos().items():
                    if caja.contains(QPointF(punto)):
                        return zona
            if self.guardado > 0.3:                                 # islas enrolladas: no reciben clics
                return None
            if self.apertura < 0.05 and self.barra_vista_visible():     # − / + bajo la isla
                for zona, caja in self.zonas_barra_vista().items():
                    if caja.contains(QPointF(punto)):
                        return zona
            if self.apertura < 0.05 and self.vis_iniciar > 0.9 and self.rect_isla_iniciar().contains(QPointF(punto)):
                return "mus_iniciar"                                 # "Abrir Spotify"
            if self.apertura < 0.05 and self.mini > 0.9:            # dormido con su isla de música
                for zona, caja in self.zonas_isla_dormido().items():
                    if caja.contains(QPointF(punto)):
                        return zona
            if self.apertura < 0.05 and self.vis_hoy > 0.9:         # dormido con su isla Hoy
                for zona, caja in self.zonas_isla_hoy().items():
                    if caja.contains(QPointF(punto)):
                        return zona
            if self.apertura < 0.05 and self.vis_rend > 0.9:        # dormido con su isla Rendimiento
                for zona, caja in self.zonas_isla_rend().items():
                    if caja.contains(QPointF(punto)):
                        return zona
            if self.apertura < 0.05 and self.vis_enf > 0.9:         # dormido con tu sesión de enfoque
                for zona, caja in self.zonas_isla_enf().items():
                    if caja.contains(QPointF(punto)):
                        return zona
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

    def sonar(self, nombre="clic"):
        if getattr(self, "sonidos", None) is None:
            self.sonidos = Sonidos(self.config)          # se crean la primera vez que hacen falta
        self.sonidos.sonar(nombre)

    def sonido_de(self, zona):
        """Qué sonido va con cada botón: los interruptores suenan distinto al encender y al apagar."""
        interruptores = {"t_abrir_al_pasar": "abrir_al_pasar", "t_mover_libre": "mover_libre", "t_hoy": "hoy",
                         "t_musica": "musica", "t_rendimiento": "rendimiento", "t_juego": "modo_juego"}
        if zona in interruptores:
            return "apagar" if self.config.get(interruptores[zona]) else "encender"
        if zona.startswith(("vis_", "md_tema_")) or zona in ("mus_vol_menos", "mus_vol_mas"):
            return "tic"
        return "clic"

    def accion(self, zona):
        registro.debug("Clic en: %s", zona)
        self.sonar(self.sonido_de(zona))
        self.rebote[zona] = 1.0                          # el botón hace "pop" al soltarlo
        herramienta = self.herramienta(zona)
        if herramienta is not None:
            if herramienta["id"] == "pdf" and self.ventanilla is not None:
                self.ventanilla.mostrar()               # ya hay una ventanilla: volver a ella
            elif herramienta["id"] == "enfoque":
                if self.pantalla == "enfoque":
                    self.salir_de_enfoque()
                elif self.sesion is not None:              # ya hay una sesión: verla
                    self.pantalla, self.anillo_visto = "enfoque", 0.0
                else:
                    self.abrir_enfoque()
            elif herramienta["id"] == "ia":
                self.abrir_ia()
            elif herramienta.get("listo"):
                self.pantalla = "inicio" if self.pantalla == herramienta["id"] else herramienta["id"]
            else:                                   # bloqueada: se sacude y la pantalla dice "Próximamente"
                self.sacudida[zona] = 1.0
                self.herramienta_pronto = herramienta
                self.pantalla = "pronto"
        elif zona == "opciones":
            self.abrir_ajustes()
        elif zona == "volver":
            self.cancelar_tarea_nueva()
            self.cierre_enfoque = None
            self.pantalla = "inicio"
        elif zona.startswith(("dur_", "e_", "tema_", "f_")):
            self.accion_enfoque(zona)
        elif zona.startswith("v_"):
            self.accion_sesion(zona)
        elif zona == "salir":
            self.terminar_sesion(completa=False, en_silencio=True)     # lo que llevabas se guarda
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
        elif zona == "isla_abrir":
            self.isla_musica_abierta, self.ms_cerrar_isla = True, 2500
            self.hoy_abierta = self.rend_abierta = self.enf_abierta = False   # una isla extendida a la vez
        elif zona == "hoy_abrir":
            self.hoy_abierta, self.ms_cerrar_hoy = True, 2500
            self.isla_musica_abierta = self.rend_abierta = self.enf_abierta = False
        elif zona == "rend_abrir":
            self.rend_abierta, self.ms_cerrar_rend = True, 2500
            self.isla_musica_abierta = self.hoy_abierta = self.enf_abierta = False
        elif zona == "mus_iniciar":
            self.iniciar_musica()
        elif zona.startswith("vis_"):
            _, isla, nivel = zona.split("_")
            self.cambiar_vista(isla, nivel=int(nivel))
        elif zona == "enf_abrir":
            self.enf_abierta, self.ms_cerrar_enf = True, 2500
            self.isla_musica_abierta = self.hoy_abierta = self.rend_abierta = False
        elif zona == "enf_cerrar":
            self.enf_abierta = False
        elif zona.startswith("enf_"):
            self.accion_sesion("v_" + zona[4:])
        elif zona == "rend_cerrar":
            self.rend_abierta = False
        elif zona == "t_rendimiento":
            self.config["rendimiento"] = not self.config["rendimiento"]
            guardar_config(self.config)
            self.encender_rendimiento(self.config["rendimiento"] or self.config["modo_juego"])
        elif zona == "t_juego":
            self.config["modo_juego"] = not self.config["modo_juego"]
            guardar_config(self.config)
            self.encender_juego(self.config["modo_juego"])
        elif zona == "hoy_cerrar":
            self.hoy_abierta = False
        elif zona == "hoy_ciudad":
            self.cambiar_ciudad()
        elif zona.startswith("c_"):
            self.accion_captura(zona)
        elif zona == "md_abrir":
            self.abrir_enfoque()
        elif zona.startswith("md_tema_"):
            tema = self.enfoque["temas"].get(zona[8:])
            if self.sesion is not None:
                self.pantalla, self.anillo_visto = "enfoque", 0.0
            elif tema is not None:                         # ▶ seguir con ese tema (misma duración que la última vez)
                self.empezar_enfoque(tema["nombre"], int(tema.get("plan", 60)))
        elif zona == "md_respirar":
            self.pantalla, self.respirar_desde = "respirar", time.monotonic()
        elif zona.startswith("md_ok_"):
            tarea = self.tarea_por_id(zona[6:])
            if tarea is not None and not tarea.get("hecha"):
                tarea["hecha"], tarea["hecha_en"] = True, datetime.now().isoformat(timespec="seconds")
                guardar_tareas(self.tareas)
                self.ms_feliz = 1600
                self.celebrar_tarea(tarea, self.zonas().get(zona))
        elif zona in ("t_nueva", "t_guardar", "t_filtro", "t_meta", "t_meta_nueva") or zona.startswith(("fecha_", "tarea_")):
            self.accion_tarea(zona)
        elif zona == "r_enrollar":
            self.config["enrollado"] = True
            guardar_config(self.config)
            self.isla_musica_abierta = self.hoy_abierta = self.rend_abierta = False
        elif zona == "r_mostrar":
            self.config["enrollado"] = False
            guardar_config(self.config)
        elif zona == "r_islas":
            self.config["islas_guardadas"] = not self.config.get("islas_guardadas")
            guardar_config(self.config)
            self.isla_musica_abierta = self.hoy_abierta = self.rend_abierta = False
        elif zona == "r_nomolestar":
            self.config["no_molestar"] = not self.config.get("no_molestar")
            guardar_config(self.config)
        elif zona == "abrir_islas":
            self.pantalla = "islas"
        elif zona == "modo_islas":                   # Discretas → Siempre visibles → Escondidas → ...
            modos = [m[0] for m in MODOS_ISLAS_ARRIBA]
            actual = self.config.get("islas_arriba", "siempre")
            self.config["islas_arriba"] = modos[(modos.index(actual) + 1) % len(modos)] if actual in modos else modos[0]
            guardar_config(self.config)
        elif zona == "t_hoy":
            self.config["hoy"] = not self.config["hoy"]
            guardar_config(self.config)
            self.encender_hoy(self.config["hoy"])
        elif zona == "isla_cerrar":
            self.isla_musica_abierta = False
        elif zona == "t_musica":
            self.config["musica"] = not self.config["musica"]
            guardar_config(self.config)
            self.encender_musica(self.config["musica"])
        elif zona in ("mus_ant", "mus_pausa", "mus_sig") and self.lector_musica is not None:
            self.lector_musica.ordenes.put({"mus_ant": "anterior", "mus_pausa": "pausa", "mus_sig": "siguiente"}[zona])
            if zona == "mus_pausa":                  # se ve al momento, y no "rebota" mientras la app confirma
                self.musica["posicion"], self.musica_hora = self.posicion_musica(), time.monotonic()
                self.musica["sonando"] = not self.musica.get("sonando")
                self.sonando_forzado, self.forzado_hasta = self.musica["sonando"], time.monotonic() + 2.5
                self.ultima_vez_sonando = time.monotonic()
        elif zona == "mus_progreso" and self.lector_musica is not None:
            zonas = self.zonas_isla_dormido() if self.apertura < 0.5 else self.zonas_musica()
            barra = zonas.get("mus_progreso")
            punto = getattr(self, "punto_soltado", None)
            if barra is not None and punto is not None:
                segundos = limitar((punto.x() - barra.left()) / barra.width()) * self.musica.get("duracion", 0.0)
                self.lector_musica.ordenes.put(("posicion", segundos))
                self.musica["posicion"], self.musica_hora = segundos, time.monotonic()   # se ve al instante
        elif zona.startswith("mus_app"):
            abrir_app_de_musica(self.musica.get("app", ""))
        elif zona == "mus_mute":
            if self.volumen.disponible:
                self.silenciado = not self.silenciado
                self.volumen.silenciar(self.musica.get("app", ""), self.silenciado)
            else:
                VolumenMusica.tecla("silencio")
        elif zona in ("mus_vol_menos", "mus_vol_mas"):
            self.cambiar_volumen(0.06 if zona == "mus_vol_mas" else -0.06)
        elif zona == "t_mover_libre":
            self.config["mover_libre"] = not self.config["mover_libre"]
            guardar_config(self.config)
            self.aplicar_posicion()
        elif zona == "t_iniciar_windows":
            if poner_inicio_automatico(not self.inicio_con_windows):
                self.inicio_con_windows = not self.inicio_con_windows
        elif zona == "tema":
            self.alternar_tema()
        elif zona == "estilo_musica":
            self.config["estilo_musica"] = "clasica" if self.config["estilo_musica"] == "ritmo" else "ritmo"
            guardar_config(self.config)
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
        if self.zona_presionada == "mus_vol":
            self.poner_volumen_desde(evento.position())

    def mouseMoveEvent(self, evento):
        if self.mouse_presionado and self.zona_presionada == "mus_vol":    # arrastrando el volumen
            self.poner_volumen_desde(evento.position())
            return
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
        self.punto_soltado = evento.position()
        self.mouse_presionado = False
        if self.moviendo_ventana:
            self.moviendo_ventana = False
            self.config["posicion"] = [self.x() + VENTANA_ANCHO // 2, self.y()]
            guardar_config(self.config)
            self.setCursor(Qt.OpenHandCursor)
            return
        zona = self.zona_en(evento.position())
        if self.zona_presionada == "mus_vol":
            self.zona_presionada = None
            return
        if self.zona_presionada and zona == self.zona_presionada:
            self.accion(self.zona_presionada)
        elif self.zona_presionada is None and self.apertura < 0.5:
            self.abierto_por_clic = True      # modo "despertar con clic"

    def leaveEvent(self, evento):
        self.zona_bajo_mouse = None

    def revisar_mouse_encima(self):
        """En Mac, cuando usas otra app, Brooh no recibe 'el mouse se movió'. Por eso lo revisa él mismo:
        así los nombres de las herramientas y los botones se iluminan siempre."""
        if self.mouse_presionado or not self.isVisible():
            return
        self.ms_revisar_mouse = getattr(self, "ms_revisar_mouse", 0) - MS_POR_PASO
        if self.ms_revisar_mouse > 0:
            return
        self.ms_revisar_mouse = 36
        punto = self.mapFromGlobal(QCursor.pos())
        if not self.rect().contains(punto):
            if self.zona_bajo_mouse is not None and not self.underMouse():
                self.zona_bajo_mouse = None
            return
        zona = self.zona_en(QPointF(punto))
        if zona != self.zona_bajo_mouse:
            self.zona_bajo_mouse = zona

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
        if self.isla is not None and self.isla.isVisible():   # arriba está la isla de estudio: Brooh sigue escondido
            return
        if self.recorte is not None and self.recorte.isVisible():  # estás recortando la pantalla
            return
        self.pantalla = "inicio"
        self.aplicar_posicion()
        self.show()
        self.raise_()                                 # por encima de los bordes azules del modo enfoque
        self.reloj.start(MS_POR_PASO)

    def al_cerrar_ventanilla(self):
        """La ventanilla se encogió de regreso: Brooh vuelve a su lugar."""
        self.ventanilla = None
        self.reaparecer()

    # ---------- tu música ----------
    def encender_musica(self, activar):
        """Empieza (o deja) de escuchar qué suena en tus apps de música."""
        if activar and self.saliendo:
            return
        if activar and self.lector_musica is None:
            self.lector_musica = LectorMusica()
            _HILOS_VIVOS.append(self.lector_musica)
            lector = self.lector_musica
            lector.finished.connect(lambda: _HILOS_VIVOS.remove(lector) if lector in _HILOS_VIVOS else None)
            lector.cambio.connect(self.al_cambiar_musica)
            QApplication.instance().aboutToQuit.connect(self.apagar_musica)
            lector.start()
        elif not activar:
            self.apagar_musica()
            self.musica = {"disponible": None}

    def apagar_musica(self):
        if self.lector_musica is not None:
            self.lector_musica.seguir = False
            self.lector_musica.wait(1500)
            self.lector_musica = None

    def al_cambiar_musica(self, datos):
        if datos.get("hay") and time.monotonic() < getattr(self, "forzado_hasta", 0):
            if datos.get("sonando") != self.sonando_forzado:  # la app todavía no se entera de tu clic: no rebotar
                datos = dict(datos, sonando=self.sonando_forzado, posicion=self.posicion_musica())
            else:
                self.forzado_hasta = 0                         # ya coincide: listo
        if datos.get("portada") != self.musica.get("portada"):
            imagen = QImage.fromData(datos["portada"]) if datos.get("portada") else QImage()
            self.portada_musica = None if imagen.isNull() else imagen
            self.color_portada = color_de_portada(self.portada_musica)
        self.musica, self.musica_hora = datos, time.monotonic()
        if datos.get("sonando"):
            self.ultima_vez_sonando = time.monotonic()
        app = datos.get("app") or ""
        if datos.get("hay") and app and es_app_de_musica(app) and self.config.get("ultima_app_musica") != app:
            self.config["ultima_app_musica"] = app           # para ofrecerte abrirla cuando la cierres
            guardar_config(self.config)
        if self.reproducir_al_abrir and datos.get("hay") and self.lector_musica is not None:
            if time.monotonic() < self.reproducir_al_abrir and not datos.get("sonando"):
                self.lector_musica.ordenes.put("pausa")      # se abrió: ¡play! (sin que tengas que ir a Spotify)
            self.reproducir_al_abrir = 0.0

    def isla_iniciar_visible(self):
        """La isla de música no desaparece: si cerraste tu app de música, se queda como 'Abrir Spotify'."""
        if not (self.config["musica"] and self.al_ritmo() and self.config.get("ultima_app_musica")):
            return False
        return self.mini < 0.5 and not self.isla_dormido_visible(QPointF(-99999, -99999))

    def rect_isla_iniciar(self):
        derecha = VENTANA_ANCHO / 2 - TRAPECIO_ARRIBA / 2 - 8 - self.empuje_islas()
        return QRectF(derecha - 196, 0, 196, 34)

    def iniciar_musica(self):
        app = self.config.get("ultima_app_musica") or ""
        nombre = nombre_de_app(app)
        if self.musica.get("hay") and self.lector_musica is not None:   # está abierta pero en pausa: play
            self.lector_musica.ordenes.put("pausa")
            self.musica["sonando"] = True
            return
        if abrir_app_de_musica(app):
            self.reproducir_al_abrir = time.monotonic() + 25
            self.decir(f"Abriendo {nombre}…", segundos=3, importante=True)
        else:
            self.decir(f"No pude abrir {nombre}", segundos=3, importante=True)

    def pintar_isla_iniciar(self, pintor, sueño):
        """'Abrir Spotify': logo de la app, su nombre y un botón ▶ de vidrio. Un toque y suena."""
        k = suave(self.vis_iniciar)
        if k < 0.01:
            return
        isla = self.rect_isla_iniciar()
        app = self.config.get("ultima_app_musica") or ""
        nombre = nombre_de_app(app)
        verde = QColor(30, 215, 96) if "spotify" in app.lower() else COLOR_LUZ
        pintor.save()
        pintor.setOpacity(sueño)
        visible = QRectF(isla.right() - isla.width() * k, isla.top(), isla.width() * k, isla.height())
        forma = self.pintar_fondo_isla(pintor, visible)
        if k < 0.35:
            pintor.restore()
            return
        pintor.setClipPath(forma)
        pintor.setOpacity(sueño * limitar((k - 0.35) / 0.65))
        encima = self.zona_bajo_mouse == "mus_iniciar"
        centro = QPointF(isla.left() + 22, isla.top() + 17)                 # el logo: círculo con 3 ondas
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(verde)
        pintor.drawEllipse(centro, 10, 10)
        lapiz = QPen(QColor(18, 18, 18), 1.6)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        for i, (ancho, y) in enumerate(((11, -3.2), (9, 0.3), (7, 3.4))):
            camino = QPainterPath(QPointF(centro.x() - ancho / 2, centro.y() + y))
            camino.quadTo(QPointF(centro.x(), centro.y() + y - 2.2), QPointF(centro.x() + ancho / 2, centro.y() + y + 0.8))
            pintor.drawPath(camino)
        x0 = isla.left() + 40
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x0, isla.top() + 3, 120, 16), Qt.AlignLeft | Qt.AlignVCenter,
                        f"Abrir {nombre}" if not self.musica.get("hay") else (self.musica.get("titulo") or nombre))
        pintor.setFont(self.fuente_texto)
        pintor.setPen(verde if encima else COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(x0, isla.top() + 17, 120, 14), Qt.AlignLeft | Qt.AlignVCenter,
                        "Toca para escuchar" if not self.musica.get("hay") else "En pausa · toca ▶")
        boton = QPointF(isla.right() - 20, isla.top() + 17)                  # ▶ de vidrio que respira
        respira = 0.5 + 0.5 * math.sin(self.tiempo * 2)
        presionado = self.mouse_presionado and self.zona_presionada == "mus_iniciar" and encima
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(verde, int(30 + 40 * respira)))
        pintor.drawEllipse(boton, 13, 13)
        if not presionado:
            pintor.setBrush(QColor(0, 0, 0, 70))
            pintor.drawEllipse(boton + QPointF(0, 1.3), 10, 10)
        else:
            boton = boton + QPointF(0, 1)
        esfera = QRadialGradient(boton + QPointF(-3, -4), 14)
        esfera.setColorAt(0, verde.lighter(130))
        esfera.setColorAt(1, verde.darker(125))
        pintor.setBrush(esfera)
        pintor.drawEllipse(boton, 10, 10)
        pintor.setBrush(QColor(18, 18, 18))
        pintor.drawPolygon(QPolygonF([boton + QPointF(-3, -4.5), boton + QPointF(-3, 4.5), boton + QPointF(4.5, 0)]))
        pintor.restore()

    def posicion_musica(self):
        posicion = self.musica.get("posicion", 0.0)
        if self.musica.get("sonando"):
            posicion += time.monotonic() - self.musica_hora
        return limitar(posicion, 0, max(0.0, self.musica.get("duracion", 0.0)))

    def al_ritmo(self):
        return self.config.get("estilo_musica") == "ritmo"

    def musica_sonando(self):
        """Dormido: las alitas solo salen mientras suena una canción."""
        return bool(self.config["musica"] and self.musica.get("hay") and self.musica.get("sonando"))

    def actualizar_golpe(self):
        """Qué tan fuerte suena la canción ahorita (0 a 1). Lo llaman Brooh y la ventanilla; corre máx. cada 30 ms."""
        ahora = time.monotonic()
        if ahora - self.hora_golpe < 0.03:
            return
        self.hora_golpe = ahora
        if self.musica_sonando():                         # (en los dos estilos: Brooh sigue el ritmo en todos lados)
            pico = self.volumen.pico(self.musica.get("app", ""))
            if pico is None:                   # sin medidor: un pulso a 120 golpes por minuto
                pico = max(0.0, math.sin(ahora * math.pi * 2)) ** 3
            # sube rápido con cada golpe y baja despacito (así se ve "bailar" y no temblar)
            self.golpe = pico if pico > self.golpe else self.golpe * 0.82 + pico * 0.18
        else:
            self.golpe *= 0.8

    # ---------- isla Hoy ----------
    def encender_hoy(self, activar):
        if activar and self.saliendo:
            return
        if activar and self.lector_clima is None:
            self.lector_clima = LectorClima(self.config.get("ciudad_clima") or ciudad_de_mi_zona())
            _HILOS_VIVOS.append(self.lector_clima)
            lector = self.lector_clima
            lector.finished.connect(lambda: _HILOS_VIVOS.remove(lector) if lector in _HILOS_VIVOS else None)
            lector.listo.connect(self.al_llegar_clima)
            QApplication.instance().aboutToQuit.connect(self.apagar_hoy)
            lector.start()
        elif not activar:
            self.apagar_hoy()

    def apagar_hoy(self):
        if self.lector_clima is not None:
            self.lector_clima.seguir = False
            if not self.lector_clima.wait(1500):           # estaba esperando a internet: no lo esperamos más
                self.lector_clima.listo.disconnect()
            self.lector_clima = None

    def al_llegar_clima(self, datos):
        if datos.get("ok") or not self.clima.get("ok"):      # si falla, nos quedamos con el último clima bueno
            self.clima = datos

    def rect_isla_hoy(self):
        """La isla Hoy, a la derecha del mando. Compacta 138 x 34; extendida 264 x 172."""
        k = suave(self.ext_hoy)
        ancho, alto = mezclar(self.ancho_isla("hoy"), 264, k), mezclar(self.alto_isla("hoy"), 172, k)
        izquierda = VENTANA_ANCHO / 2 + TRAPECIO_ARRIBA / 2 + 8 + 62 * suave(self.alas) + self.empuje_islas()
        return QRectF(izquierda, 0, ancho, alto)

    def zonas_isla_hoy(self):
        isla = self.rect_isla_hoy()
        if self.ext_hoy < 0.05:
            return {"hoy_abrir": isla}
        if self.ext_hoy > 0.95:                       # el nombre de la ciudad se puede tocar para cambiarla
            return {"hoy_ciudad": QRectF(isla.right() - 136, isla.top() + 8, 122, 24), "hoy_cerrar": isla}
        return {}

    def cambiar_ciudad(self):
        actual = self.config.get("ciudad_clima") or ""
        traer_brooh_al_frente()
        self.dialogo_abierto = True
        texto, aceptado = QInputDialog.getText(
            None, "Ciudad del clima", "¿De qué ciudad quieres el clima?\n(Déjalo vacío para usar la de tu zona horaria.)",
            QLineEdit.Normal, actual or ciudad_de_mi_zona())
        self.dialogo_abierto = False
        if not aceptado:
            return
        texto = texto.strip()
        self.config["ciudad_clima"] = None if not texto or texto == ciudad_de_mi_zona() else texto
        guardar_config(self.config)
        self.clima = {}                               # "Buscando el clima…"
        self.apagar_hoy()
        self.encender_hoy(self.config["hoy"])

    def marcar_salida(self):
        self.saliendo = True

    # ---------- isla Rendimiento ----------
    def encender_rendimiento(self, activar):
        if activar and self.saliendo:
            return
        if activar and self.lector_rendimiento is None:
            self.lector_rendimiento = LectorRendimiento()
            _HILOS_VIVOS.append(self.lector_rendimiento)
            lector = self.lector_rendimiento
            lector.finished.connect(lambda: _HILOS_VIVOS.remove(lector) if lector in _HILOS_VIVOS else None)
            lector.datos.connect(self.al_llegar_rendimiento)
            QApplication.instance().aboutToQuit.connect(self.apagar_rendimiento)
            lector.start()
        elif not activar:
            self.apagar_rendimiento()

    def apagar_rendimiento(self):
        if self.lector_rendimiento is not None:
            self.lector_rendimiento.seguir = False
            self.lector_rendimiento.wait(2000)
            self.lector_rendimiento = None

    def al_llegar_rendimiento(self, datos):
        if datos.get("ok"):
            self.rendimiento = datos

    def rect_isla_rend(self):
        """La isla Rendimiento, a la derecha de la isla Hoy. Compacta 100 x 34; extendida 292 x 176."""
        k = suave(self.ext_rend)
        ancho, alto = mezclar(self.ancho_isla("rend"), 292, k), mezclar(self.alto_isla("rend"), 176, k)
        hoy = self.rect_isla_hoy()
        izquierda = hoy.left() + (hoy.width() + 8) * suave(self.vis_hoy)
        return QRectF(izquierda, 0, ancho, alto)

    def zonas_isla_rend(self):
        if self.ext_rend < 0.05:
            return {"rend_abrir": self.rect_isla_rend()}
        if self.ext_rend > 0.95:
            return {"rend_cerrar": self.rect_isla_rend()}
        return {}

    # ---------- Modo juego ----------
    def encender_juego(self, activar, preguntar=True):
        """Prende o apaga la barra de FPS. Al prenderla revisa (y si dejas, resuelve) lo que hace falta:
        PresentMon descargado y el permiso de Windows para medir FPS."""
        if activar and self.saliendo:
            return
        if not activar:
            if self.lector_fps is not None:
                self.lector_fps.seguir = False
                self.lector_fps.wait(4000)
                self.lector_fps = None
            if self.barra_juego is not None:
                self.barra_juego.close()
                self.barra_juego = None
            if not self.saliendo:
                self.encender_rendimiento(self.config["rendimiento"])
            return
        if preguntar and ruta_presentmon() is None:
            self.dialogo_abierto = True
            respuesta = QMessageBox.question(
                None, "Modo juego",
                "Para medir los FPS de tus juegos, Brooh usa PresentMon (gratis, de Intel).\n\n"
                "¿Lo descargo de su página oficial (unos 2 MB)?")
            self.dialogo_abierto = False
            if respuesta == QMessageBox.Yes:
                self.descarga_pm = DescargaPresentMon()
                _HILOS_VIVOS.append(self.descarga_pm)
                self.descarga_pm.terminado.connect(self.al_descargar_presentmon)
                self.descarga_pm.start()
                self.avisar("Modo juego", "Descargando PresentMon…")
        elif preguntar and not tengo_permiso_fps():
            self.preguntar_permiso_fps()
        self.encender_rendimiento(True)               # la barra también muestra CPU, GPU y RAM
        if self.lector_fps is None:
            self.barra_juego = BarraJuego(self)
            self.lector_fps = LectorFPS()
            _HILOS_VIVOS.append(self.lector_fps)
            lector = self.lector_fps
            lector.finished.connect(lambda: _HILOS_VIVOS.remove(lector) if lector in _HILOS_VIVOS else None)
            lector.fps.connect(self.barra_juego.al_llegar)
            lector.fps.connect(self.avisar_si_falta_algo_fps)
            QApplication.instance().aboutToQuit.connect(lambda: self.encender_juego(False))
            lector.start()

    def avisar_si_falta_algo_fps(self, datos):
        """La barra de FPS no se puede tocar (los clics la atraviesan), así que si falta algo para medir FPS,
        Brooh lo explica UNA vez por sesión con una notificación de Windows."""
        estado = datos.get("estado")
        if estado not in ("sin_permiso", "sin_presentmon") or getattr(self, "ya_avise_fps", False) \
                or self.config.get("no_molestar"):
            return
        self.ya_avise_fps = True
        if estado == "sin_presentmon":
            texto = "Para ver los FPS falta PresentMon. En Opciones → Islas apaga y prende Modo juego para descargarlo."
        else:
            texto = ("Para ver los FPS, Windows pide un permiso. Si ya lo diste, cierra sesión y vuelve a entrar. "
                     "Si no, en Opciones → Islas apaga y prende Modo juego.")
        try:
            self.bandeja.showMessage("Modo juego", texto, QSystemTrayIcon.Information, 9000)
        except Exception as error:
            registro.info("No pude avisar en la bandeja: %s", error)

    def al_descargar_presentmon(self, ruta, error):
        if error:
            registro.info("No pude descargar PresentMon: %s", error)
            self.avisar("Modo juego", "No pude descargar PresentMon")
            return
        registro.info("PresentMon descargado en %s", ruta)
        if not tengo_permiso_fps():
            self.preguntar_permiso_fps()
        else:
            self.avisar("Modo juego", "¡Listo! Abre un juego")

    def preguntar_permiso_fps(self):
        self.dialogo_abierto = True
        respuesta = QMessageBox.question(
            None, "Modo juego",
            "Windows solo deja medir FPS a quien tenga permiso de 'registro de rendimiento'.\n\n"
            "¿Te lo doy ahora? (Es una sola vez; Windows te va a pedir confirmar.)")
        self.dialogo_abierto = False
        if respuesta == QMessageBox.Yes and pedir_permiso_fps():
            self.dialogo_abierto = True
            QMessageBox.information(None, "Modo juego",
                                    "¡Listo! Para que funcione, cierra sesión de Windows y vuelve a entrar "
                                    "(o reinicia la compu) una vez.")
            self.dialogo_abierto = False

    # ---------- islas discretas (cuando una ventana usa la parte de arriba) ----------
    def zona_islas(self):
        """Toda la franja de arriba donde pueden ir las islas (en la ventana de Brooh), aunque estén guardadas."""
        izquierda = VENTANA_ANCHO / 2 - TRAPECIO_ARRIBA / 2 - 8 - 196
        derecha = VENTANA_ANCHO / 2 + TRAPECIO_ARRIBA / 2 + 8 + 138 + 8 + 100
        return QRect(int(izquierda), 0, int(derecha - izquierda), 46)

    def islas_guardadas(self, mouse):
        """¿Las islas deben guardarse ahorita? Solo si una ventana usa la parte de arriba y el modo no es 'siempre'.
        En modo 'discretas', llevar el mouse al borde de arriba (o a una isla abierta) las saca un ratito."""
        if self.config.get("enrollado"):
            return False          # enrollado: las islas NO se apagan (se correrían); suben junto con Brooh
        modo = self.config.get("islas_arriba", "siempre")
        if self.config.get("islas_guardadas"):
            modo = "discretas"                             # el botón rápido las guarda en rayitas
        elif modo == "siempre" or not self.ventana_arriba:
            return False
        if self.apertura > 0.05:
            return False
        if modo == "escondidas":
            return True
        punto = QPointF(mouse) - QPointF(self.x(), self.y())
        orilla = QRectF(self.zona_islas()).adjusted(0, -4, 0, 0)
        orilla.setHeight(12)                               # la franjita de arriba donde están las rayitas
        revelada = time.monotonic() < self.revelar_hasta
        islas = [self.rect_isla_dormido(), self.rect_isla_hoy(), self.rect_isla_rend()]
        if orilla.contains(punto) or (revelada and any(r.adjusted(-12, 0, 12, 14).contains(punto) for r in islas)) \
                or self.isla_musica_abierta or self.hoy_abierta or self.rend_abierta or self.mouse_presionado:
            self.revelar_hasta = time.monotonic() + 0.7      # se quedan mientras estés ahí (y un poquito más)
        return time.monotonic() >= self.revelar_hasta

    # ---------- Tareas y entregas ----------
    def tareas_pendientes(self):
        """Las que faltan (ordenadas por fecha) + las que acabas de marcar (se van con su animación).
        Según el filtro: Mi día (las 3 más urgentes), Todas, o solo las de una meta."""
        ahora = time.monotonic()
        lista = [t for t in self.tareas if not t.get("hecha") or ahora - self.hechas_ahora.get(t["id"], -99) < 1.4]
        if self.filtro_tareas not in ("midia", "todas"):
            lista = [t for t in lista if t.get("meta") == self.filtro_tareas]
        lista = sorted(lista, key=orden_tareas)
        if self.filtro_tareas == "midia":
            lista = lista[:3]
        return lista

    def entregas_urgentes(self):
        """Pendientes para hoy o atrasadas (Brooh se preocupa por estas)."""
        return [t for t in self.tareas if not t.get("hecha") and (dias_para(t) is not None and dias_para(t) <= 0)]

    def rect_fila_tarea(self, i):
        return rect_en_pantalla(MARGEN - 4, 38 + i * 24, PANTALLA_ANCHO - MARGEN + 4, 60 + i * 24)

    def tareas_visibles(self):
        lista = self.tareas_pendientes()
        self.desde_tarea = int(limitar(self.desde_tarea, 0, max(0, len(lista) - FILAS_TAREAS)))
        return lista[self.desde_tarea:self.desde_tarea + FILAS_TAREAS]

    def zonas_tareas(self):
        zonas = {"t_nueva": rect_en_pantalla(PANTALLA_ANCHO - MARGEN - 46, CONTENIDO_Y, PANTALLA_ANCHO - MARGEN - 26, CONTENIDO_Y + 18),
                 "t_filtro": rect_en_pantalla(96, CONTENIDO_Y + 1, PANTALLA_ANCHO - MARGEN - 52, CONTENIDO_Y + 17)}
        if self.modo_tarea == "nueva":
            zonas["t_meta"] = rect_en_pantalla(MARGEN, 87, 190, 105)
            zonas["t_meta_nueva"] = rect_en_pantalla(194, 87, 262, 105)
            x = MARGEN
            for clave, texto, _ in CHIPS_FECHA + [("otra", self.texto_chip_otra(), None)]:
                ancho = QFontMetricsF(self.fuente_texto).horizontalAdvance(texto) + 14
                zonas[f"fecha_{clave}"] = rect_en_pantalla(x, 64, x + ancho, 80)
                x += ancho + 4
            zonas["t_guardar"] = rect_en_pantalla(PANTALLA_ANCHO - MARGEN - 70, 87, PANTALLA_ANCHO - MARGEN, 105)
            return zonas
        for i, tarea in enumerate(self.tareas_visibles()):
            fila = self.rect_fila_tarea(i)
            zonas[f"tarea_ok_{tarea['id']}"] = QRectF(fila.left(), fila.top(), 24, fila.height())
            for k, nombre in enumerate(("borrar", "pomo", "cinco")):          # de derecha a izquierda
                zonas[f"tarea_{nombre}_{tarea['id']}"] = QRectF(fila.right() - 24 - k * 22, fila.top() + 2, 20, fila.height() - 4)
            zonas[f"tarea_fila_{tarea['id']}"] = fila
        return zonas

    def texto_chip_otra(self):
        if self.chip_fecha == "otra" and self.fecha_otra:
            return "" + QLocale(QLocale.Spanish).toString(QDate.fromString(self.fecha_otra, "yyyy-MM-dd"), "d MMM").rstrip(".")
        return "Otra"

    def empezar_tarea_nueva(self):
        self.modo_tarea = "nueva"
        self.chip_fecha, self.fecha_otra = "manana", None
        self.meta_nueva = self.filtro_tareas if self.meta_por_id(self.filtro_tareas) else None
        self.campo_tarea.clear()
        self.activateWindow()                       # para poder escribir (Brooh casi nunca toma el teclado)
        self.campo_tarea.show()
        self.campo_tarea.setFocus()

    def cancelar_tarea_nueva(self):
        self.modo_tarea = None
        self.campo_tarea.hide()
        self.campo_tarea.clearFocus()

    def guardar_tarea_nueva(self):
        texto = self.campo_tarea.text().strip()
        if not texto:
            self.campo_tarea.setFocus()
            return
        if self.chip_fecha == "otra":
            fecha = self.fecha_otra
        else:
            dias = dict((c, d) for c, _, d in CHIPS_FECHA)[self.chip_fecha]
            fecha = None if dias is None else QDate.currentDate().addDays(dias).toString("yyyy-MM-dd")
        import uuid
        self.tareas.append({"id": uuid.uuid4().hex[:8], "texto": texto, "fecha": fecha, "hecha": False,
                            "creada": datetime.now().isoformat(timespec="seconds"), "minutos": 0,
                            "meta": self.meta_nueva})
        guardar_tareas(self.tareas)
        registro.info("Tarea nueva: %s (%s)", texto, fecha or "sin fecha")
        self.cancelar_tarea_nueva()
        self.ms_feliz = 900
        self.decir(frase("nueva"), segundos=2.5, importante=True)

    def tarea_por_id(self, identificador):
        return next((t for t in self.tareas if t.get("id") == identificador), None)

    def accion_tarea(self, zona):
        if zona == "t_nueva":
            if self.modo_tarea == "nueva":
                self.cancelar_tarea_nueva()
            else:
                self.empezar_tarea_nueva()
        elif zona == "t_guardar":
            self.guardar_tarea_nueva()
        elif zona == "t_filtro":
            self.siguiente_filtro()
        elif zona == "t_meta":                        # Sin meta → meta 1 → meta 2 → ...
            opciones = [None] + [m["id"] for m in self.metas]
            actual = self.meta_nueva if self.meta_nueva in opciones else None
            self.meta_nueva = opciones[(opciones.index(actual) + 1) % len(opciones)]
            self.campo_tarea.setFocus()
        elif zona == "t_meta_nueva":
            nueva = self.crear_meta()
            if nueva:
                self.meta_nueva = nueva
            self.activateWindow()
            self.campo_tarea.setFocus()
        elif zona.startswith("fecha_"):
            clave = zona[6:]
            if clave == "otra":
                self.dialogo_abierto = True
                fecha = elegir_fecha(self.fecha_otra)
                self.dialogo_abierto = False
                if fecha:
                    self.chip_fecha, self.fecha_otra = "otra", fecha
            else:
                self.chip_fecha = clave
            self.activateWindow()
            self.campo_tarea.setFocus()
        elif zona.startswith("tarea_ok_"):
            tarea = self.tarea_por_id(zona[9:])
            if tarea is not None:
                tarea["hecha"] = not tarea.get("hecha")
                tarea["hecha_en"] = datetime.now().isoformat(timespec="seconds") if tarea["hecha"] else None
                if tarea["hecha"]:
                    self.hechas_ahora[tarea["id"]] = time.monotonic()
                    self.ms_feliz = 1600                # ¡Brooh se alegra!
                guardar_tareas(self.tareas)
                if tarea["hecha"]:
                    self.celebrar_tarea(tarea, self.zonas().get(zona))
        elif zona.startswith("tarea_borrar_"):
            tarea = self.tarea_por_id(zona[13:])
            if tarea is not None:
                self.tareas.remove(tarea)
                guardar_tareas(self.tareas)
        elif zona.startswith("tarea_pomo_") or zona.startswith("tarea_cinco_"):
            cinco = zona.startswith("tarea_cinco_")
            tarea = self.tarea_por_id(zona[12:] if cinco else zona[11:])
            if tarea is not None:
                self.abrir_isla()
                if self.isla is not None:
                    self.isla.tarea_id, self.isla.tarea_texto = tarea["id"], tarea["texto"]
                    if cinco:                                # "Solo 5 minutos": empezar es lo más difícil
                        self.isla.ritmo, self.isla.sesiones = "cinco", 1
                        self.isla.empezar()
                        self.isla.aviso, self.isla.ms_aviso = "Solo 5 min: ¡empezar es lo más difícil!", 3500

    def celebrar_tarea(self, tarea, caja=None):
        """Confeti, una frase y progreso. Si fue la última de su meta (o de hoy), ¡fiesta más grande!"""
        self.registrar("hechas", 1)
        origen = caja.center() if caja is not None else None
        meta = tarea.get("meta")
        hechas, total = self.avance_meta(meta) if meta else (0, 0)
        if meta and total >= 2 and hechas == total:
            self.lanzar_confeti(origen, 70)
            self.decir(frase("meta") + f"  «{self.meta_por_id(meta)['nombre']}»", segundos=5, importante=True)
        elif not self.entregas_urgentes() and any(dias_para(t) == 0 for t in self.tareas if t.get("hecha") and t is tarea):
            self.lanzar_confeti(origen, 50)
            self.decir(frase("todo_hoy"), segundos=4, importante=True)
        else:
            self.lanzar_confeti(origen, 30)
            self.decir(frase("hecha"), segundos=2.5, importante=True)

    def sumar_minutos_tarea(self, identificador, minutos):
        """El Pomodoro avisa cuánto estudiaste para esta tarea."""
        tarea = self.tarea_por_id(identificador)
        if tarea is not None and minutos > 0:
            tarea["minutos"] = int(tarea.get("minutos", 0)) + int(minutos)
            guardar_tareas(self.tareas)

    def avisar_entregas_del_dia(self):
        """Una vez al día (al abrir Brooh): 'Hoy entregas: ...' en una notificación."""
        hoy = QDate.currentDate().toString("yyyy-MM-dd")
        urgentes = self.entregas_urgentes()
        if not urgentes or self.config.get("no_molestar") or self.config.get("aviso_tareas") == hoy:
            return
        self.config["aviso_tareas"] = hoy
        guardar_config(self.config)
        nombres = ", ".join(t["texto"] for t in sorted(urgentes, key=orden_tareas)[:3])
        try:
            self.bandeja.showMessage("Tareas y entregas", f"Para hoy (o atrasado): {nombres}", QSystemTrayIcon.Information, 8000)
        except Exception:
            pass

    AYUDAS_TAREA = {"cinco": "Solo 5 minutos", "pomo": "Pomodoro para esta tarea", "borrar": "Borrar"}

    def pintar_pantalla_tareas(self, pintor):
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
        zonas = self.zonas_tareas()
        # ＋ (o ✕ pequeño si estás escribiendo)
        boton = zonas["t_nueva"]
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_LUZ if self.zona_bajo_mouse == "t_nueva" else tenue(22))
        pintor.drawEllipse(boton.center(), 9, 9)
        lapiz = QPen(COLOR_SOBRE_LUZ if self.zona_bajo_mouse == "t_nueva" else COLOR_TEXTO, 1.6)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        c = boton.center()
        giro = 45 if self.modo_tarea == "nueva" else 0
        pintor.save()
        pintor.translate(c)
        pintor.rotate(giro)
        pintor.drawLine(QPointF(-4, 0), QPointF(4, 0))
        pintor.drawLine(QPointF(0, -4), QPointF(0, 4))
        pintor.restore()

        filtro = zonas["t_filtro"]                           # ☀ Mi día / Todas / una meta (tócalo para cambiar)
        color_filtro = self.color_meta(self.filtro_tareas)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(tenue(30) if self.zona_bajo_mouse == "t_filtro" else tenue(14))
        pintor.drawRoundedRect(filtro, 8, 8)
        if color_filtro is not None:
            pintor.setBrush(color_filtro)
            pintor.drawEllipse(QPointF(filtro.left() + 10, filtro.center().y()), 3.5, 3.5)
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO)
        texto_filtro = pintor.fontMetrics().elidedText(self.texto_filtro() + "  ▸", Qt.ElideRight, int(filtro.width() - 24))
        pintor.drawText(filtro.adjusted(18 if color_filtro is not None else 8, 0, -6, 0), Qt.AlignVCenter | Qt.AlignLeft, texto_filtro)

        if self.modo_tarea == "nueva":                       # ---- escribiendo una tarea ----
            caja = rect_en_pantalla(MARGEN, 36, PANTALLA_ANCHO - MARGEN, 58)
            pintor.setPen(QPen(COLOR_LUZ, 1.2))
            pintor.setBrush(tenue(10))
            pintor.drawRoundedRect(caja, 9, 9)
            for zona, rect in zonas.items():
                if not zona.startswith("fecha_"):
                    continue
                elegido = zona[6:] == self.chip_fecha
                encima = self.zona_bajo_mouse == zona
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_LUZ if elegido else (tenue(30) if encima else tenue(14)))
                pintor.drawRoundedRect(rect, 8, 8)
                pintor.setFont(self.fuente_texto)
                pintor.setPen(COLOR_SOBRE_LUZ if elegido else COLOR_TEXTO)
                texto = self.texto_chip_otra() if zona == "fecha_otra" else next(t for c, t, _ in CHIPS_FECHA if c == zona[6:])
                pintor.drawText(rect, Qt.AlignCenter, texto)
            meta = zonas["t_meta"]                           # a qué meta va (tócalo para cambiar) y ＋ Meta
            color = self.color_meta(self.meta_nueva)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(tenue(30) if self.zona_bajo_mouse == "t_meta" else tenue(14))
            pintor.drawRoundedRect(meta, 9, 9)
            pintor.setBrush(color or COLOR_TEXTO_GRIS)
            pintor.drawEllipse(QPointF(meta.left() + 11, meta.center().y()), 4, 4)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO)
            nombre = self.meta_por_id(self.meta_nueva)["nombre"] if self.meta_por_id(self.meta_nueva) else "Sin meta"
            pintor.drawText(meta.adjusted(20, 0, -6, 0), Qt.AlignVCenter | Qt.AlignLeft,
                            pintor.fontMetrics().elidedText(nombre + "  ▸", Qt.ElideRight, int(meta.width() - 26)))
            nueva_meta = zonas["t_meta_nueva"]
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(tenue(30) if self.zona_bajo_mouse == "t_meta_nueva" else tenue(14))
            pintor.drawRoundedRect(nueva_meta, 9, 9)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(nueva_meta, Qt.AlignCenter, "＋ Meta")
            guardar = zonas["t_guardar"]
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_LUZ_ENCIMA if self.zona_bajo_mouse == "t_guardar" else COLOR_LUZ)
            pintor.drawRoundedRect(guardar, 9, 9)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(COLOR_SOBRE_LUZ)
            pintor.drawText(guardar, Qt.AlignCenter, "Guardar")
            return

        visibles = self.tareas_visibles()
        if not visibles:                                       # ---- lista vacía ----
            centro = punto_en_pantalla(PANTALLA_ANCHO / 2, 58)
            pintor.setPen(QPen(COLOR_VERDE, 2.2))
            pintor.setBrush(Qt.NoBrush)
            pintor.drawEllipse(centro, 11, 11)
            pintor.drawPolyline(QPolygonF([centro + QPointF(-5, 0), centro + QPointF(-1.5, 4), centro + QPointF(5.5, -4)]))
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(rect_en_pantalla(0, 74, PANTALLA_ANCHO, 88), Qt.AlignCenter, "¡Nada pendiente!")
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(rect_en_pantalla(0, 89, PANTALLA_ANCHO, 103), Qt.AlignCenter, "Toca ＋ para agregar una entrega")
            return

        ahora = time.monotonic()
        for i, tarea in enumerate(visibles):                   # ---- las tareas ----
            fila = self.rect_fila_tarea(i)
            ident = tarea["id"]
            encima_fila = self.zona_bajo_mouse is not None and self.zona_bajo_mouse.endswith(ident)
            hecha_hace = ahora - self.hechas_ahora.get(ident, -99)
            progreso = limitar(hecha_hace / 0.35) if tarea.get("hecha") else 0.0     # animación de la palomita
            salida = limitar((hecha_hace - 0.9) / 0.5) if tarea.get("hecha") else 0.0  # luego se desvanece
            pintor.save()
            pintor.setOpacity(pintor.opacity() * (1 - salida))
            if encima_fila:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_RESALTE)
                pintor.drawRoundedRect(fila, 8, 8)
            color_meta = self.color_meta(tarea.get("meta"))
            if color_meta is not None:                       # una rayita del color de su meta
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(color_meta)
                pintor.drawRoundedRect(QRectF(fila.left() + 1, fila.top() + 5, 3, fila.height() - 10), 1.5, 1.5)
            # el circulito: se llena y sale la palomita (con un saltito)
            centro = QPointF(fila.left() + 13, fila.center().y())
            salto = 1 + 0.25 * math.sin(progreso * math.pi)
            pintor.setPen(QPen(COLOR_VERDE if progreso > 0 else (COLOR_TEXTO if self.zona_bajo_mouse == f"tarea_ok_{ident}" else COLOR_TEXTO_GRIS), 1.5))
            pintor.setBrush(con_transparencia(COLOR_VERDE, int(255 * progreso)) if progreso > 0 else Qt.NoBrush)
            pintor.drawEllipse(centro, 6.5 * salto, 6.5 * salto)
            if progreso > 0:
                trazo = QPainterPath()
                trazo.moveTo(centro + QPointF(-3, 0.2))
                trazo.lineTo(centro + QPointF(-0.8, 2.6))
                trazo.lineTo(centro + QPointF(3.4, -2.6))
                lapiz = QPen(QColor(255, 255, 255), 1.7)
                lapiz.setCapStyle(Qt.RoundCap)
                lapiz.setJoinStyle(Qt.RoundJoin)
                pintor.setPen(lapiz)
                pintor.setBrush(Qt.NoBrush)
                parcial = QPainterPath()
                largo = trazo.length() * progreso
                for k in range(21):                            # dibuja solo una parte: "se va escribiendo"
                    punto = trazo.pointAtPercent(trazo.percentAtLength(largo * k / 20))
                    parcial.moveTo(punto) if k == 0 else parcial.lineTo(punto)
                pintor.drawPath(parcial)
            # el texto (tachado al completarla) y los minutos estudiados
            entrega, nivel = texto_entrega(tarea)
            derecha = fila.right() - (74 if encima_fila else 6)
            x = fila.left() + 26
            ancho_fecha = QFontMetricsF(self.fuente_texto).horizontalAdvance(entrega) + 8 if entrega else 0
            texto = tarea["texto"] + (f"  · {tarea['minutos']} min" if tarea.get("minutos") else "")
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE if tarea.get("hecha") else COLOR_TEXTO)
            ancho = int(derecha - ancho_fecha - x - 4)
            corto = pintor.fontMetrics().elidedText(texto, Qt.ElideRight, ancho)
            pintor.drawText(QRectF(x, fila.top(), ancho, fila.height()), Qt.AlignLeft | Qt.AlignVCenter, corto)
            if progreso > 0:
                largo = pintor.fontMetrics().horizontalAdvance(corto) * progreso
                pintor.setPen(QPen(COLOR_TEXTO_SUAVE, 1.2))
                pintor.drawLine(QPointF(x, fila.center().y() + 0.5), QPointF(x + largo, fila.center().y() + 0.5))
            if entrega:
                color = COLORES_ENTREGA.get(nivel)
                pastilla = QRectF(derecha - ancho_fecha, fila.center().y() - 7.5, ancho_fecha, 15)
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(con_transparencia(color, 40) if color else tenue(14))
                pintor.drawRoundedRect(pastilla, 7.5, 7.5)
                pintor.setPen(color or COLOR_TEXTO_SUAVE)
                pintor.drawText(pastilla, Qt.AlignCenter, entrega)
            if encima_fila and not tarea.get("hecha"):           # ⏱ estudiar con Pomodoro · 🗑 borrar
                for zona, dibujo in ((f"tarea_cinco_{ident}", "5"), (f"tarea_pomo_{ident}", "reloj"),
                                     (f"tarea_borrar_{ident}", "basura")):
                    caja = zonas[zona]
                    activo = self.zona_bajo_mouse == zona
                    if activo:
                        pintor.setPen(Qt.NoPen)
                        pintor.setBrush(con_transparencia(COLOR_ROJO, 50) if dibujo == "basura" else tenue(26))
                        pintor.drawEllipse(caja.center(), 9, 9)
                    color = (COLOR_ROJO if dibujo == "basura" else COLOR_TEXTO) if activo else COLOR_TEXTO_SUAVE
                    if dibujo == "5":                        # "Solo 5 minutos"
                        pintor.setFont(self.fuente_negrita)
                        pintor.setPen(color)
                        pintor.drawText(caja, Qt.AlignCenter, "5'")
                    else:
                        pintar_icono(pintor, dibujo, caja.center(), 0.62, color)
            pintor.restore()
        for nombre, ayuda in self.AYUDAS_TAREA.items():      # el nombre del botón bajo el mouse (abajo, chiquito)
            if self.zona_bajo_mouse and self.zona_bajo_mouse.startswith(f"tarea_{nombre}_"):
                pintor.setFont(self.fuente_texto)
                pintor.setPen(COLOR_LUZ)
                pintor.drawText(rect_en_pantalla(0, 106, PANTALLA_ANCHO - MARGEN, 114), Qt.AlignRight | Qt.AlignVCenter, ayuda)
        total = len(self.tareas_pendientes())
        if total > FILAS_TAREAS:                               # hay más: rayitas a la derecha (usa la rueda)
            pintor.setPen(Qt.NoPen)
            for k in range(total - FILAS_TAREAS + 1):
                pintor.setBrush(COLOR_TEXTO if k == self.desde_tarea else tenue(40))
                pintor.drawEllipse(punto_en_pantalla(PANTALLA_ANCHO - 6, 50 + k * 7), 1.8, 1.8)

    # ---------- Metas y progreso ----------
    def meta_por_id(self, identificador):
        return next((m for m in self.metas if m.get("id") == identificador), None)

    def color_meta(self, identificador):
        meta = self.meta_por_id(identificador)
        return COLORES_METAS[meta.get("color", 0) % len(COLORES_METAS)] if meta else None

    def avance_meta(self, identificador):
        de_la_meta = [t for t in self.tareas if t.get("meta") == identificador]
        return len([t for t in de_la_meta if t.get("hecha")]), len(de_la_meta)

    def crear_meta(self):
        self.dialogo_abierto = True
        nombre, aceptado = QInputDialog.getText(None, "Nueva meta", "Una meta, materia o proyecto\n(ej. «Pasar Cálculo», «Mi tienda en línea»):")
        self.dialogo_abierto = False
        nombre = nombre.strip()
        if not aceptado or not nombre:
            return None
        import uuid
        meta = {"id": uuid.uuid4().hex[:8], "nombre": nombre[:40], "color": len(self.metas) % len(COLORES_METAS),
                "creada": datetime.now().isoformat(timespec="seconds")}
        self.metas.append(meta)
        escribir_json(ARCHIVO_METAS, self.metas)
        return meta["id"]

    def texto_filtro(self):
        if self.filtro_tareas == "midia":
            return "Mi día"
        if self.filtro_tareas == "todas":
            pendientes = len([t for t in self.tareas if not t.get("hecha")])
            return f"Todas  ·  {pendientes}"
        meta = self.meta_por_id(self.filtro_tareas)
        if meta is None:
            return "Todas"
        hechas, total = self.avance_meta(meta["id"])
        return f"{meta['nombre']}  {hechas}/{total}"

    def siguiente_filtro(self):
        opciones = ["midia", "todas"] + [m["id"] for m in self.metas]
        actual = self.filtro_tareas if self.filtro_tareas in opciones else "todas"
        self.filtro_tareas = opciones[(opciones.index(actual) + 1) % len(opciones)]
        self.desde_tarea = 0

    def registrar(self, tipo, cantidad=1):
        """Suma al progreso de hoy: minutos de enfoque o tareas hechas (para la racha y el nivel)."""
        nivel_antes = self.nivel()
        dia = hoy_iso()
        racha_antes = calcular_racha(self.progreso)
        self.progreso.setdefault(tipo, {})[dia] = self.progreso.setdefault(tipo, {}).get(dia, 0) + cantidad
        self.progreso["xp"] = self.progreso.get("xp", 0) + (cantidad if tipo == "enfoque" else 10 * cantidad)
        escribir_json(ARCHIVO_PROGRESO, self.progreso)
        racha = calcular_racha(self.progreso)
        if self.nivel() > nivel_antes:
            self.decir(frase("nivel", n=self.nivel()), segundos=5, importante=True)
            self.lanzar_confeti(None, 50)
        elif racha > racha_antes and racha >= 2:
            self.decir(f"¡Racha de {racha} días!", segundos=5, importante=True)

    def nivel(self):
        return 1 + int(self.progreso.get("xp", 0)) // XP_POR_NIVEL

    def enfoque_hoy(self):
        return int(self.progreso.get("enfoque", {}).get(hoy_iso(), 0))

    # ---------- Brooh habla (burbujitas) ----------
    def decir(self, texto, segundos=4.0, importante=False):
        """Una burbujita con lo que piensa Brooh. Las que no pediste no salen seguido ni con No molestar."""
        ahora = time.monotonic()
        if not importante and (not self.config.get("habla", True) or self.config.get("no_molestar")
                               or ahora - self.ultima_burbuja < 25 or self.en_pantalla_completa):
            return
        self.burbuja = {"texto": texto, "desde": ahora, "hasta": ahora + segundos}
        self.ultima_burbuja = ahora

    def saludar(self):
        """Una vez al día, al abrir Brooh: saludo + lo de hoy + racha."""
        if self.progreso.get("saludo") == hoy_iso():
            return
        self.progreso["saludo"] = hoy_iso()
        escribir_json(ARCHIVO_PROGRESO, self.progreso)
        urgentes = self.entregas_urgentes()
        racha = calcular_racha(self.progreso)
        if urgentes:
            texto = f"{saludo_del_momento()} Hoy tienes {len(urgentes)} {'entrega' if len(urgentes) == 1 else 'entregas'}"
        elif self.ultimos_temas(1) and self.ultimos_temas(1)[0].get("ultima") == hoy_iso(-1):
            t = self.ultimos_temas(1)[0]
            texto = f"{saludo_del_momento()} Ayer: {t['nombre']} {texto_duracion(t.get('ultimos_min', 0))}. ¿Seguimos?"
        elif racha >= 2:
            texto = f"{saludo_del_momento()} Llevas {racha} días seguidos"
        else:
            texto = f"{saludo_del_momento()} ¿Qué logramos hoy?"
        self.decir(texto, segundos=6, importante=True)

    def rect_burbuja(self):
        if self.burbuja is None:
            return None
        metricas = QFontMetricsF(self.fuente_negrita)
        ancho = min(300, metricas.horizontalAdvance(self.burbuja["texto"]) + 26)
        if self.apertura < 0.05:                             # dormido: debajo del mando
            arriba = 22 if self.enrollado_k > 0.5 else 50
            return QRectF(VENTANA_ANCHO / 2 - ancho / 2, arriba, ancho, 26)
        if self.pantalla == "inicio":                        # despierto: arriba de los ojos
            ojos = self.centro_ojos_inicio()
            x = limitar(ojos.x() - ancho / 2, PANTALLA_X + 10, PANTALLA_X + PANTALLA_ANCHO - ancho - 10)
            return QRectF(x, CONTENIDO_Y + 2, ancho, 24)
        return None

    def pintar_burbuja(self, pintor):
        caja = self.rect_burbuja()
        if caja is None or self.rapidos > 0.3:
            return
        if self.apertura < 0.05 and max(self.extension, self.ext_hoy, self.ext_rend, self.ext_enf) > 0.3:
            return                                           # hay una isla abierta: no la tapa
        ahora = time.monotonic()
        aparece = limitar((ahora - self.burbuja["desde"]) / 0.35)
        se_va = limitar((self.burbuja["hasta"] - ahora) / 0.3)
        k = min(aparece, se_va)
        rebote = 1 + 0.12 * math.sin(aparece * math.pi) * (1 - aparece * 0.5)    # sale con un saltito
        pintor.save()
        pintor.setOpacity(k)
        centro = caja.center()
        pintor.translate(centro)
        pintor.scale(mezclar(0.6, 1.0, suave(aparece)) * rebote, mezclar(0.6, 1.0, suave(aparece)) * rebote)
        pintor.translate(-centro)
        claro = self.config["tema"] == "claro"
        fondo = QColor(250, 251, 253) if not claro else QColor(32, 34, 42)
        texto = QColor(25, 28, 38) if not claro else QColor(240, 242, 247)
        forma = QPainterPath()
        forma.addRoundedRect(caja, 12, 12)
        pico = QPolygonF([QPointF(centro.x() - 6, caja.top() + 1), QPointF(centro.x(), caja.top() - 6),
                          QPointF(centro.x() + 6, caja.top() + 1)])
        if self.apertura < 0.05:
            forma.addPolygon(pico)                           # la colita apunta a Brooh
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 50))
        pintor.drawPath(forma.simplified().translated(0, 2))
        pintor.setBrush(fondo)
        pintor.drawPath(forma.simplified())
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(texto)
        pintor.drawText(caja.adjusted(10, 0, -10, 0), Qt.AlignCenter,
                        pintor.fontMetrics().elidedText(self.burbuja["texto"], Qt.ElideRight, int(caja.width() - 20)))
        pintor.restore()

    # ---------- confeti ----------
    def lanzar_confeti(self, origen=None, cantidad=36):
        """Papelitos de colores que salen disparados y caen girando (al terminar tareas y metas)."""
        if origen is None:
            origen = QPointF(VENTANA_ANCHO / 2, 30 if self.apertura < 0.5 else 60)
        colores = [QColor(79, 179, 230), QColor(240, 150, 90), QColor(110, 200, 120), QColor(240, 200, 80),
                   QColor(240, 110, 140), QColor(190, 120, 230)]
        for _ in range(cantidad):
            angulo = random.uniform(-math.pi * 0.95, -math.pi * 0.05)          # hacia arriba, abanico
            fuerza = random.uniform(2.2, 5.2)
            self.confeti.append({"x": origen.x(), "y": origen.y(), "vx": math.cos(angulo) * fuerza,
                                 "vy": math.sin(angulo) * fuerza, "giro": random.uniform(0, 360),
                                 "vg": random.uniform(-12, 12), "color": random.choice(colores),
                                 "vida": random.uniform(1.1, 1.8), "nace": time.monotonic(),
                                 "ancho": random.uniform(3, 5.5), "alto": random.uniform(5, 8)})

    def mover_confeti(self):
        ahora = time.monotonic()
        vivos = []
        for p in self.confeti:
            p["vy"] += 0.16                                  # gravedad
            p["vx"] *= 0.985                                 # el aire los frena un poquito
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["giro"] += p["vg"]
            if ahora - p["nace"] < p["vida"] and p["y"] < VENTANA_ALTO + 10:
                vivos.append(p)
        self.confeti = vivos

    def pintar_confeti(self, pintor):
        if not self.confeti:
            return
        ahora = time.monotonic()
        pintor.save()
        pintor.setPen(Qt.NoPen)
        for p in self.confeti:
            edad = (ahora - p["nace"]) / p["vida"]
            pintor.setOpacity(1 - max(0.0, edad - 0.7) / 0.3)
            pintor.save()
            pintor.translate(p["x"], p["y"])
            pintor.rotate(p["giro"])
            pintor.scale(1, abs(math.cos(math.radians(p["giro"] * 2))) * 0.8 + 0.2)   # como si girara en 3D
            pintor.setBrush(p["color"])
            pintor.drawRoundedRect(QRectF(-p["ancho"] / 2, -p["alto"] / 2, p["ancho"], p["alto"]), 1, 1)
            pintor.restore()
        pintor.restore()

    # ---------- tablero al despertar ----------
    def tablero_visible(self):
        return bool(self.config.get("tablero", True) and self.pantalla == "inicio" and not self.musica_visible())

    def mi_dia(self):
        """Las 3 tareas que Brooh te sugiere para hoy (lo más urgente primero)."""
        return sorted([t for t in self.tareas if not t.get("hecha")], key=orden_tareas)[:3]

    def zonas_tablero(self):
        caja = self.rect_panel_musica()
        zonas = {"md_abrir": QRectF(caja.left() + 8, caja.top() + 26, caja.width() - 16, 13)}
        for i, tema in enumerate(self.ultimos_temas(2)):
            zonas[f"md_tema_{tema['clave']}"] = QRectF(caja.left() + 5, caja.top() + 40 + i * 18, caja.width() - 10, 17)
        zonas["md_respirar"] = QRectF(caja.right() - 80, caja.bottom() - 20, 74, 16)
        return zonas

    def pintar_tablero(self, pintor):
        """Tu día de un vistazo: racha, enfoque de hoy, "Seguir con…" (lo último que hiciste), nivel y respirar."""
        caja = self.rect_panel_musica()
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
        pintor.setPen(QPen(tenue(16), 1))
        pintor.setBrush(tenue(9))
        pintor.drawRoundedRect(caja, 14, 14)
        racha = calcular_racha(self.progreso)
        x = caja.left() + 7
        pintor.setFont(self.fuente_texto)
        for texto in (f"Racha: {racha} {'día' if racha == 1 else 'días'}", f"Hoy: {self.enfoque_hoy()} min"):
            ancho = QFontMetricsF(self.fuente_texto).horizontalAdvance(texto) + 12
            pastilla = QRectF(x, caja.top() + 6, ancho, 16)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(tenue(14))
            pintor.drawRoundedRect(pastilla, 8, 8)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(pastilla, Qt.AlignCenter, texto)
            x += ancho + 4
        zonas = self.zonas_tablero()
        temas = self.ultimos_temas(2)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_LUZ if self.zona_bajo_mouse == "md_abrir" else COLOR_TEXTO_GRIS)
        pintor.drawText(zonas["md_abrir"], Qt.AlignLeft | Qt.AlignVCenter, "SEGUIR CON…  ›" if temas else "MODO ENFOQUE  ›")
        if not temas:
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(caja.left() + 9, caja.top() + 41, caja.width() - 18, 32), Qt.AlignLeft | Qt.TextWordWrap,
                            "¿Qué vas a hacer hoy? Dímelo y yo te cuido")
        for tema in temas:
            fila = zonas[f"md_tema_{tema['clave']}"]
            encima = self.zona_bajo_mouse == f"md_tema_{tema['clave']}"
            if encima:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(tenue(14))
                pintor.drawRoundedRect(fila, 6, 6)
            pintor.setPen(Qt.NoPen)                          # ▶ (tócalo y empiezas otra vez)
            pintor.setBrush(COLOR_LUZ if encima else con_transparencia(COLOR_LUZ, 150))
            c = QPointF(fila.left() + 9, fila.center().y())
            pintor.drawPolygon(QPolygonF([c + QPointF(-3, -4.5), c + QPointF(-3, 4.5), c + QPointF(4.5, 0)]))
            cuando = hace_cuanto(tema.get("ultima"))
            pintor.setFont(self.fuente_texto)
            ancho_cuando = QFontMetricsF(self.fuente_texto).horizontalAdvance(cuando) + 4
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(fila.adjusted(0, 0, -5, 0), Qt.AlignRight | Qt.AlignVCenter, cuando)
            texto = tema["nombre"] + (f" · {tema['quedaste']}" if tema.get("quedaste") else "")
            pintor.setPen(COLOR_TEXTO)
            ancho = int(fila.width() - 20 - ancho_cuando - 8)
            pintor.drawText(QRectF(fila.left() + 18, fila.top(), ancho, fila.height()), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(texto, Qt.ElideRight, ancho))
        # abajo: tu nivel (con su barrita) y respirar
        nivel = self.nivel()
        avance = (self.progreso.get("xp", 0) % XP_POR_NIVEL) / XP_POR_NIVEL
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        abajo = QRectF(caja.left() + 9, caja.bottom() - 20, 60, 16)
        pintor.drawText(abajo, Qt.AlignLeft | Qt.AlignVCenter, f"Nivel {nivel}")
        riel = QRectF(abajo.right() + 2, abajo.center().y() - 1.5, 40, 3)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(tenue(26))
        pintor.drawRoundedRect(riel, 1.5, 1.5)
        pintor.setBrush(QColor(240, 200, 80))
        pintor.drawRoundedRect(QRectF(riel.left(), riel.top(), riel.width() * avance, 3), 1.5, 1.5)
        boton = zonas["md_respirar"]
        pintor.setBrush(tenue(30) if self.zona_bajo_mouse == "md_respirar" else tenue(14))
        pintor.drawRoundedRect(boton, 8, 8)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(boton, Qt.AlignCenter, "Respirar")

    # ---------- Modo enfoque (le dices qué vas a hacer; Brooh recuerda y te cuida) ----------
    def ultimos_temas(self, cuantos=3):
        temas = [dict(t, clave=c) for c, t in self.enfoque.get("temas", {}).items()]
        return sorted(temas, key=lambda t: t.get("ultima", ""), reverse=True)[:cuantos]

    def abrir_enfoque(self, texto=""):
        """Empezar es fácil: solo eliges cuánto tiempo (se recuerda el de la última vez)."""
        self.pantalla = "enfoque"
        self.anillo_visto = 0.0
        self.campo_enfoque.setText(texto)
        self.campo_enfoque.hide()
        ultima = self.enfoque["temas"].get(clave_tema("Enfoque"), {}).get("plan")
        if ultima and not texto:
            self.enfoque_minutos = int(ultima)

    def enfocar_campo(self):
        self.activateWindow()                         # para poder escribir (Brooh casi nunca toma el teclado)
        self.campo_enfoque.show()
        self.campo_enfoque.setFocus()

    def salir_de_enfoque(self):
        self.campo_enfoque.hide()
        self.campo_enfoque.clearFocus()
        if self.pantalla == "enfoque_fin":
            self.cierre_enfoque = None
        self.pantalla = "inicio"

    def al_escribir_enfoque(self, texto):
        if self.pantalla == "enfoque":
            minutos = entender_enfoque(texto)[1]
            if minutos:                               # escribiste "1 hora" / "30 min": se marca solo
                self.enfoque_minutos = minutos

    def tema_escrito(self):
        """El tema que estás escribiendo, si Brooh ya lo conoce (para recordarte la vez pasada)."""
        nombre = entender_enfoque(self.campo_enfoque.text())[0]
        return self.enfoque["temas"].get(clave_tema(nombre)) if nombre else None

    def enter_en_enfoque(self):
        if self.pantalla == "enfoque":
            self.accion_enfoque("e_empezar")
        elif self.pantalla == "enfoque_fin":
            self.accion_enfoque("f_guardar")

    def empezar_enfoque(self, nombre, minutos):
        clave = clave_tema(nombre)
        conocido = self.enfoque["temas"].get(clave)
        if conocido is not None:
            nombre = conocido["nombre"]               # se queda como lo escribiste la primera vez
        self.enfoque["temas"].setdefault(clave, {"nombre": nombre, "minutos": 0})["plan"] = minutos
        escribir_json(ARCHIVO_ENFOQUE, self.enfoque)
        self.campo_enfoque.hide()
        self.campo_enfoque.clearFocus()
        luz = self.luz_actual()[0]
        self.sesion = SesionEnfoque(nombre, clave, minutos, luz)
        self.sesion.focos = [VentanaFoco(pantalla) for pantalla in QGuiApplication.screens()]
        self.raise_()                                   # Brooh y sus islas, encima de los bordes de luz
        self.pantalla, self.anillo_visto = "enfoque", 0.0
        self.ms_mantener_abierto = 2500                  # un momento despierto para ver el anillo llenarse
        self.ms_guino = 700
        recuerdo = f"Seguías en: {conocido['quedaste']}" if conocido and conocido.get("quedaste") else ""
        animo = "¡A concentrarnos!" if nombre == "Enfoque" else f"¡A darle con {nombre}!"
        self.decir(recuerdo or ("Solo 5 min: ¡empezar es lo más difícil!" if minutos <= 5 else animo),
                   segundos=4, importante=True)
        registro.info("Modo enfoque: %s (%d min, luz %s)", nombre, minutos, luz)

    def terminar_sesion(self, completa=True, en_silencio=False):
        """Se acabó el tiempo (o la terminaste): se guarda lo que hiciste y Brooh pregunta en qué te quedaste."""
        if completa and not en_silencio:
            self.sonar("exito")
        sesion = self.sesion
        if sesion is None:
            return
        self.sesion = None
        sesion.aviso = None
        minutos = sesion.minutos_hechos()
        for foco in sesion.focos:
            foco.quitar()
        if minutos > 0:
            self.registrar("enfoque", minutos)
            self.al_terminar_enfoque(sesion.tema, sesion.clave, minutos)
        self.revisar_luz()
        if en_silencio or self.cierre_enfoque is None:
            if self.pantalla == "enfoque":
                self.pantalla = "inicio"
            return
        if completa:
            self.ms_feliz = 2500                          # ojos ^ ^ de orgullo
            tocar_alarma(str(QSettings("Brooh", "Pomodoro").value("alarma", "campanita")))
            self.lanzar_confeti(None, 45)
            if getattr(self, "bandeja", None) is not None:
                self.bandeja.showMessage("Brooh", f"¡{texto_duracion(minutos)} de {sesion.tema}!", QSystemTrayIcon.Information, 5000)
        self.pantalla = "enfoque_fin"
        tema = self.enfoque["temas"].get(self.cierre_enfoque["clave"], {})
        self.campo_enfoque.setText(tema.get("quedaste", ""))
        self.campo_enfoque.selectAll()
        self.campo_enfoque.setPlaceholderText("¿En qué te quedaste? (te lo recuerdo la próxima vez)")
        self.ms_mantener_abierto = 4000
        QTimer.singleShot(500, self.enfocar_campo)

    def revisar_sesion(self):
        """Cada paso: el reloj, las pausas del cuerpo, si te distrajiste, la pantalla completa y los bordes de luz."""
        sesion = self.sesion
        corriendo = sesion.pausa is None
        if corriendo and sesion.restante() <= 0:
            self.terminar_sesion(True)
            return
        if corriendo and sesion.hecho() >= sesion.proxima_pausa:
            sesion.proxima_pausa += MINUTOS_ENTRE_PAUSAS * 60
            if sesion.restante() > 60:                    # al final no: ya casi terminas
                texto = PAUSAS_CUIDADO[sesion.indice_pausa % len(PAUSAS_CUIDADO)]
                respirar = sesion.indice_pausa % len(PAUSAS_CUIDADO) == 0
                sesion.indice_pausa += 1
                self.decir(texto, segundos=7, importante=True)
                if respirar and not sesion.hay_completa and self.recorte is None:
                    # Respirar de verdad: Brooh despierta y guía la respiración un minuto (sus ojos se inflan)
                    self.pantalla, self.respirar_desde = "respirar", time.monotonic()
                if getattr(self, "bandeja", None) is not None and not self.config.get("no_molestar"):
                    self.bandeja.showMessage("Brooh", texto, QSystemTrayIcon.Information, 4000)
                deseada = self.config.get("luz_enfoque", "auto")
                deseada = franja(None if deseada == "auto" else deseada)[0]
                if deseada != sesion.luz:                  # cambió la hora: la luz cambia AHORA (en la pausa), despacio
                    sesion.luz_anterior, sesion.luz, sesion.mezcla = sesion.luz, deseada, 0.0
        sesion.ms_mirar -= MS_POR_PASO
        if sesion.ms_mirar <= 0:
            sesion.ms_mirar = 1000
            sesion.hay_completa = ventana_en_pantalla_completa() is not None
            self.revisar_distraccion(corriendo)
        # Luz: mezcla suave (60 s) entre franjas y aparece/desaparece con la pausa o la pantalla completa
        if sesion.mezcla < 1.0:
            sesion.mezcla = min(1.0, sesion.mezcla + MS_POR_PASO / 60000)
        antes, ahora_f = franja(sesion.luz_anterior), franja(sesion.luz)
        color = mezclar_color(QColor(antes[5]), QColor(ahora_f[5]), suave(sesion.mezcla))
        multiplicador = dict((c, m) for c, _, m in INTENSIDADES).get(self.config.get("intensidad_enfoque", "media"), 1.0)
        intensidad = mezclar(antes[6], ahora_f[6], suave(sesion.mezcla)) * multiplicador
        if sesion.aviso is not None:                     # advertencia: la luz de las orillas late
            intensidad *= 1.35 + 0.25 * math.sin(self.tiempo * 4)
        meta = 1.0 if corriendo and not sesion.hay_completa and self.config.get("pantalla_foco", True) else 0.0
        if abs(meta - sesion.foco) > 0.002:
            sesion.foco += (meta - sesion.foco) * 0.04
            if abs(meta - sesion.foco) < 0.01:
                sesion.foco = meta
        for foco in sesion.focos:
            foco.poner_luz(color, intensidad)
            foco.poner_opacidad(sesion.foco)

    def revisar_distraccion(self, corriendo):
        """Cada segundo: ¿lo que tienes adelante es entretenimiento? 5 s -> advertencia -> 15 s -> se cierra.
        La cuenta es de TU distracción, no de una pestaña: si saltas de un video a otro, no vuelve a empezar."""
        sesion = self.sesion
        ventana, titulo, programa = ventana_adelante() if corriendo else (0, "", "")
        if programa == "brooh":                          # estás tocando a Brooh (o su advertencia): no cuenta
            return
        tipo, sitio, video = self.clasificar_adelante(titulo, programa, sesion)
        ahora = time.monotonic()
        if tipo == "ok" or (tipo == "duda" and (video or sitio) in sesion.permitidos):
            if sesion.aviso is not None:                 # te saliste (y no regresaste en 2 s): ¡bien!
                if ahora - sesion.aviso.get("visto", ahora) > 2:
                    sesion.aviso, sesion.distraido_desde = None, None
                    self.decir("¡Eso! De vuelta a lo tuyo", segundos=2.5, importante=True)
            else:
                sesion.distraido_desde = None
            return
        if sesion.aviso is not None:                     # sigue distraído (esta pestaña u otra): la cuenta sigue
            sesion.aviso.update(ventana=ventana, titulo=titulo, programa=programa, sitio=sitio, video=video,
                                tipo=tipo, visto=ahora)
            if ahora >= sesion.aviso["hasta"] and self.config.get("cerrar_distracciones", True):
                self.cerrar_aviso_ahora()
            return
        if sesion.distraido_desde is None:
            sesion.distraido_desde = ahora
        if ahora - sesion.distraido_desde < SEGUNDOS_ANTES_DE_AVISAR:
            return
        repetido = ahora - sesion.ultimo_aviso.get("todo", -1e9) < 120
        segundos = SEGUNDOS_DE_AVISO_REPETIDO if repetido else SEGUNDOS_DE_AVISO
        sesion.ultimo_aviso["todo"] = ahora
        sesion.aviso = {"ventana": ventana, "titulo": titulo, "programa": programa, "sitio": sitio, "video": video,
                        "hasta": ahora + segundos, "tipo": tipo, "visto": ahora}
        encabezado = "Este video no parece de estudio" if tipo == "duda" else f"{sitio} no es {sesion.tema}"
        if self.config.get("cerrar_distracciones", True):
            detalle = ("Ya te avisé: " if repetido else "") + ("lo cierro en {s} s si sigues aquí" if es_navegador(programa)
                                                               else "lo minimizo en {s} s si sigues aquí")
        else:
            detalle = "Tú decides. ¿Volvemos a lo tuyo?"
        if self.aviso_distraccion is None:
            self.aviso_distraccion = AvisoDistraccion(self)
        self.aviso_distraccion.mostrar(encabezado, detalle, segundos, con_permiso=tipo == "duda")
        registro.info("Distracción: %s (%s)", sitio, tipo)

    def clasificar_adelante(self, titulo, programa, sesion):
        tipo, sitio, video = clasificar_ventana(titulo, programa) if (titulo or programa) else ("ok", "", "")
        if tipo == "ok" and sesion.hay_completa and not es_navegador(programa):   # un juego en pantalla completa
            juego = juego_en_pantalla()
            if juego:
                tipo, sitio = "distrae", juego.rsplit(".", 1)[0].capitalize()
        return tipo, sitio, video

    def cerrar_aviso_ahora(self):
        sesion = self.sesion
        aviso = sesion.aviso if sesion is not None else None
        if aviso is None:
            return
        sesion.aviso, sesion.distraido_desde = None, None
        ventana, titulo, programa = ventana_adelante()          # lo que está adelante JUSTO AHORA
        tipo = self.clasificar_adelante(titulo, programa, sesion)[0]
        if tipo == "ok" or programa == "brooh":
            return                                               # ya te fuiste: no cierro nada
        if cerrar_distraccion(ventana, titulo, programa):
            sesion.cerradas += 1
            sesion.distraido_desde = time.monotonic() - SEGUNDOS_ANTES_DE_AVISAR   # si sigue otro video: aviso corto
            accion = "Cerré" if es_navegador(programa) else "Minimicé"
            self.decir(f"{accion} {aviso['sitio']}. ¡De vuelta a {sesion.tema}!", segundos=4, importante=True)
            registro.info("Distracción cerrada: %s", aviso["sitio"])

    def respuesta_aviso(self, zona):
        """Los botones de la advertencia."""
        sesion = self.sesion
        if sesion is None or sesion.aviso is None:
            return
        if zona == "cerrar_ya":
            self.cerrar_aviso_ahora()
        elif zona == "permitir" and sesion.aviso.get("tipo") == "duda":   # solo un video "random", nunca ocio
            sesion.permitidos.add(sesion.aviso["video"] or sesion.aviso["sitio"])
            sesion.aviso, sesion.distraido_desde = None, None
            self.decir("Ok, confío en ti", segundos=2.5, importante=True)

    def animar_aviso(self):
        """La tarjeta de advertencia aparece y se va suave."""
        tarjeta = self.aviso_distraccion
        if tarjeta is None:
            return
        meta = 1.0 if self.sesion is not None and self.sesion.aviso is not None else 0.0
        if abs(meta - tarjeta.k) > 0.01 or meta > 0:
            tarjeta.k += (meta - tarjeta.k) * 0.2
            tarjeta.update()
        if meta == 0 and tarjeta.k < 0.02 and tarjeta.isVisible():
            tarjeta.hide()

    def accion_sesion(self, zona):
        sesion = self.sesion
        if zona == "v_islas":
            if self.apertura < 0.5:                       # desde la isla dormida: despierta en la pantalla del enfoque
                self.enf_abierta = False
                self.abierto_por_clic, self.ms_mantener_abierto = True, 2000
                self.pantalla, self.anillo_visto = "enfoque", 0.0
            else:
                self.pantalla = "islas"
        elif zona == "v_luz":
            claves = ["auto"] + [f[0] for f in FRANJAS]
            actual = self.config.get("luz_enfoque", "auto")
            self.config["luz_enfoque"] = claves[(claves.index(actual) + 1) % len(claves) if actual in claves else 0]
            guardar_config(self.config)
            if sesion is not None:                        # lo eliges tú: cambia ya (despacio)
                nueva = self.luz_actual_elegida()
                if nueva != sesion.luz:
                    sesion.luz_anterior, sesion.luz, sesion.mezcla = sesion.luz, nueva, 0.0
            self.usar_tema(self.config["tema"])
        elif zona == "v_lado":                           # la isla de enfoque: junto a la música o junto a Hoy
            self.config["lado_enfoque"] = "derecha" if self.config.get("lado_enfoque", "izquierda") == "izquierda" else "izquierda"
            guardar_config(self.config)
        elif zona == "v_escudo":                         # cerrar distracciones: sí / no (solo avisar)
            self.config["cerrar_distracciones"] = not self.config.get("cerrar_distracciones", True)
            guardar_config(self.config)
            self.decir("Cerraré las distracciones" if self.config["cerrar_distracciones"] else "Solo te avisaré",
                       segundos=2.5, importante=True)
        elif zona == "v_intensidad":
            claves = [c for c, _, _ in INTENSIDADES]
            actual = self.config.get("intensidad_enfoque", "media")
            self.config["intensidad_enfoque"] = claves[(claves.index(actual) + 1) % len(claves) if actual in claves else 1]
            guardar_config(self.config)
        elif sesion is None:
            return
        elif zona == "v_pausa":
            sesion.alternar_pausa()
        elif zona == "v_mas":
            sesion.sumar(5)
            self.decir("+5 min. ¡Tú puedes!", segundos=2.5, importante=True)
        elif zona == "v_terminar":
            self.terminar_sesion(completa=False)

    def luz_actual_elegida(self):
        eleccion = self.config.get("luz_enfoque", "auto")
        return franja(None if eleccion == "auto" else eleccion)[0]

    def accion_enfoque(self, zona):
        if zona in ("e_menos", "e_mas"):                   # − / +: pasos cómodos (5, 10, 15 ... 3 horas)
            actual = self.enfoque_minutos
            if zona == "e_mas":
                self.enfoque_minutos = next((m for m in PASOS_MINUTOS if m > actual), PASOS_MINUTOS[-1])
            else:
                self.enfoque_minutos = next((m for m in reversed(PASOS_MINUTOS) if m < actual), PASOS_MINUTOS[0])
            return
        if zona.startswith("dur_"):
            self.enfoque_minutos = int(zona[4:])
            nombre = entender_enfoque(self.campo_enfoque.text())[0]
            if entender_enfoque(self.campo_enfoque.text())[1]:   # escribiste "1 hora": el chip manda
                self.campo_enfoque.setText(nombre)
            self.anillo_visto = 0.0
        elif zona.startswith("tema_x_"):                     # borrar un tema (con "Deshacer" unos segundos)
            clave = zona[7:]
            tema = self.enfoque["temas"].pop(clave, None)
            if tema is not None:
                sesiones = [x for x in self.enfoque.get("sesiones", []) if x.get("clave") == clave]
                self.enfoque["sesiones"] = [x for x in self.enfoque.get("sesiones", []) if x.get("clave") != clave]
                escribir_json(ARCHIVO_ENFOQUE, self.enfoque)
                self.tema_borrado, self.ms_deshacer = (clave, tema, sesiones), 6000
                registro.info("Tema borrado: %s", tema.get("nombre"))
        elif zona == "e_deshacer" and self.tema_borrado is not None:
            clave, tema, sesiones = self.tema_borrado
            self.enfoque["temas"][clave] = tema
            self.enfoque["sesiones"] = sorted(self.enfoque.get("sesiones", []) + sesiones, key=lambda x: x.get("fecha", ""))
            escribir_json(ARCHIVO_ENFOQUE, self.enfoque)
            self.tema_borrado, self.ms_deshacer = None, 0
            self.ms_guino = 700
        elif zona.startswith("tema_"):
            tema = self.enfoque["temas"].get(zona[5:])
            if tema is not None:
                self.campo_enfoque.setText(tema["nombre"])
                self.enfoque_minutos = int(tema.get("plan", self.enfoque_minutos))
                self.enfocar_campo()
        elif zona == "e_empezar" and self.sesion is None:
            nombre, minutos = entender_enfoque(self.campo_enfoque.text())
            self.empezar_enfoque(nombre or "Enfoque", minutos or self.enfoque_minutos)
        elif zona in ("f_guardar", "f_saltar") and self.cierre_enfoque is not None:
            texto = self.campo_enfoque.text().strip()
            tema = self.enfoque["temas"].get(self.cierre_enfoque["clave"])
            if zona == "f_guardar" and texto and tema is not None:
                tema["quedaste"] = texto
                escribir_json(ARCHIVO_ENFOQUE, self.enfoque)
                self.decir("¡Anotado! Te lo recuerdo la próxima", segundos=3, importante=True)
                self.ms_guino = 800
            self.cierre_enfoque = None
            self.salir_de_enfoque()

    def al_terminar_enfoque(self, nombre, clave, minutos):
        """La isla avisa cuánto estuviste. Se guarda en la memoria del tema y en las sesiones de la semana."""
        if minutos < 1:
            return
        tema = self.enfoque["temas"].setdefault(clave, {"nombre": nombre, "minutos": 0})
        tema["minutos"] = int(tema.get("minutos", 0)) + minutos
        tema["ultima"], tema["ultimos_min"] = hoy_iso(), minutos
        self.enfoque["sesiones"] = (self.enfoque.get("sesiones", []) + [{"clave": clave, "fecha": hoy_iso(), "min": minutos}])[-500:]
        escribir_json(ARCHIVO_ENFOQUE, self.enfoque)
        self.cierre_enfoque = {"nombre": tema["nombre"], "clave": clave, "minutos": minutos}

    def resumen_semana(self):
        """'Matemática 3 h 20 · Inglés 1 h' (los últimos 7 días)."""
        desde = hoy_iso(-6)
        suma = {}
        for sesion in self.enfoque.get("sesiones", []):
            if sesion.get("fecha", "") >= desde:
                suma[sesion["clave"]] = suma.get(sesion["clave"], 0) + int(sesion.get("min", 0))
        partes = sorted(suma.items(), key=lambda x: -x[1])[:3]
        return " · ".join(f"{self.enfoque['temas'].get(c, {}).get('nombre', c)} {texto_duracion(m)}" for c, m in partes)

    def zonas_enfoque(self):
        zonas = {"e_menos": rect_en_pantalla(16, 58, 44, 86), "e_mas": rect_en_pantalla(150, 58, 178, 86)}
        for i, minutos in enumerate(MINUTOS_RAPIDOS):
            zonas[f"dur_{minutos}"] = rect_en_pantalla(196 + i * 50, 52, 242 + i * 50, 70)
        zonas["e_empezar"] = rect_en_pantalla(196, 78, PANTALLA_ANCHO - MARGEN, 104)
        return zonas

    def pintar_caja_texto(self, pintor, y, tenue):
        caja = rect_en_pantalla(MARGEN, y, PANTALLA_ANCHO - MARGEN, y + 22)
        pintor.setPen(QPen(COLOR_LUZ, 1.2))
        pintor.setBrush(tenue(10))
        pintor.drawRoundedRect(caja, 9, 9)

    def pintar_chip(self, pintor, rect, texto, elegido, encima, tenue):
        if encima and self.mouse_presionado:
            rect = rect.translated(0, 1)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_LUZ if elegido else (tenue(30) if encima else tenue(14)))
        pintor.drawRoundedRect(rect, 8, 8)
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_SOBRE_LUZ if elegido else COLOR_TEXTO)
        pintor.drawText(rect, Qt.AlignCenter, pintor.fontMetrics().elidedText(texto, Qt.ElideRight, int(rect.width() - 8)))

    def pintar_boton_luz(self, pintor, rect, texto, zona):
        """Botón principal de vidrio de color: sombra, brillo arriba; se hunde al presionarlo."""
        presionado = self.mouse_presionado and self.zona_presionada == zona and self.zona_bajo_mouse == zona
        pintor.setPen(Qt.NoPen)
        if presionado:
            rect = rect.translated(0, 1.2)
        else:
            pintor.setBrush(QColor(0, 0, 0, 70))
            pintor.drawRoundedRect(rect.translated(0, 1.4), 9, 9)
        color = COLOR_LUZ_ENCIMA if self.zona_bajo_mouse == zona else COLOR_LUZ
        relieve = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        relieve.setColorAt(0, color.lighter(112))
        relieve.setColorAt(1, color.darker(118 if not presionado else 135))
        pintor.setBrush(relieve)
        pintor.drawRoundedRect(rect, 9, 9)
        pintor.setPen(QPen(QColor(255, 255, 255, 80), 0.8))
        pintor.drawLine(QPointF(rect.left() + 8, rect.top() + 0.7), QPointF(rect.right() - 8, rect.top() + 0.7))
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_SOBRE_LUZ)
        pintor.drawText(rect, Qt.AlignCenter, texto)

    def pintar_pantalla_enfoque(self, pintor):
        """Empezar: solo «¿cuánto tiempo?». Un reloj de vidrio con − y +, tres tiempos rápidos y Empezar."""
        zonas = self.zonas_enfoque()
        luz = self.luz_actual()
        acento = acento_de_luz(luz)
        minutos = self.enfoque_minutos
        horas, resto = divmod(minutos, 60)
        grande = f"{horas}:{resto:02d}" if horas else str(minutos)
        self.pintar_anillo_3d(pintor, punto_en_pantalla(97, 72), 38, limitar(self.anillo_visto * minutos / 120 + 0.02),
                              acento, True, grande, "horas" if horas else "min")
        for zona, signo in (("e_menos", "−"), ("e_mas", "+")):
            self.pintar_boton_redondo(pintor, zonas[zona], {"−": "menos", "+": "mas"}[signo], zona, acento)
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(rect_en_pantalla(196, 32, PANTALLA_ANCHO - MARGEN, 48), Qt.AlignLeft | Qt.AlignVCenter, "¿Cuánto tiempo?")
        pintor.setFont(self.fuente_texto)
        for m in MINUTOS_RAPIDOS:
            zona = f"dur_{m}"
            rect = zonas[zona]
            elegido = m == minutos
            pintor.setPen(Qt.NoPen)
            if elegido:
                pintor.setBrush(QColor(0, 0, 0, 70))
                pintor.drawRoundedRect(rect.translated(0, 1.2), 9, 9)
                relieve = QLinearGradient(rect.topLeft(), rect.bottomLeft())
                relieve.setColorAt(0, acento.lighter(115))
                relieve.setColorAt(1, acento.darker(120))
                pintor.setBrush(relieve)
            else:
                pintor.setBrush(QColor(255, 255, 255, 30 if self.zona_bajo_mouse == zona else 14)
                                if self.config["tema"] != "claro" else QColor(0, 0, 0, 22 if self.zona_bajo_mouse == zona else 10))
            pintor.drawRoundedRect(rect, 9, 9)
            pintor.setFont(self.fuente_negrita if elegido else self.fuente_texto)
            pintor.setPen(COLOR_SOBRE_LUZ if elegido else COLOR_TEXTO_SUAVE)
            pintor.drawText(rect, Qt.AlignCenter, f"{m // 60} h" if m % 60 == 0 else f"{m} min")
        boton = zonas["e_empezar"]                          # Empezar: grande, con brillo del color de la hora
        encima = self.zona_bajo_mouse == "e_empezar"
        presionado = encima and self.mouse_presionado and self.zona_presionada == "e_empezar"
        aura = 0.5 + 0.5 * math.sin(self.tiempo * 1.6)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(acento, int(30 + 34 * aura)))
        pintor.drawRoundedRect(boton.adjusted(-3, -2, 3, 3), 15, 15)
        if presionado:
            boton = boton.translated(0, 1.3)
        else:
            pintor.setBrush(QColor(0, 0, 0, 90))
            pintor.drawRoundedRect(boton.translated(0, 1.8), 13, 13)
        relieve = QLinearGradient(boton.topLeft(), boton.bottomLeft())
        relieve.setColorAt(0, acento.lighter(125 if encima else 112))
        relieve.setColorAt(1, acento.darker(125))
        pintor.setBrush(relieve)
        pintor.drawRoundedRect(boton, 13, 13)
        pintor.setPen(QPen(QColor(255, 255, 255, 110), 0.9))
        pintor.drawLine(QPointF(boton.left() + 12, boton.top() + 0.8), QPointF(boton.right() - 12, boton.top() + 0.8))
        pintor.setFont(QFont(FUENTE_UI, 10, QFont.Bold))
        pintor.setPen(COLOR_SOBRE_LUZ)
        pintor.drawText(boton, Qt.AlignCenter, "▶  Empezar")

    def pintar_boton_redondo(self, pintor, rect, texto, zona, acento, principal=False):
        """Botón-esfera 3D: sombra, cuerpo con reflejo arriba, se hunde al presionarlo y hace pop."""
        encima = self.zona_bajo_mouse == zona
        presionado = encima and self.mouse_presionado and self.zona_presionada == zona
        pop = self.rebote.get(zona, 0.0)
        radio = min(rect.width(), rect.height()) / 2 * (1 + 0.1 * math.sin(pop * math.pi) * pop - (0.05 if presionado else 0))
        centro = rect.center() + QPointF(0, 1.2 if presionado else 0)
        pintor.save()
        pintor.setPen(Qt.NoPen)
        if encima:
            halo = QRadialGradient(centro, radio * 1.6)
            halo.setColorAt(0.6, con_transparencia(acento, 70))
            halo.setColorAt(1, con_transparencia(acento, 0))
            pintor.setBrush(halo)
            pintor.drawEllipse(centro, radio * 1.6, radio * 1.6)
        if not presionado:
            pintor.setBrush(QColor(0, 0, 0, 90))
            pintor.drawEllipse(centro + QPointF(0, 1.8), radio, radio)
        esfera = QRadialGradient(centro + QPointF(-radio * 0.35, -radio * 0.45), radio * 1.5)
        if principal:
            esfera.setColorAt(0, acento.lighter(135))
            esfera.setColorAt(1, acento.darker(135))
        else:
            claro = self.config["tema"] == "claro"
            esfera.setColorAt(0, QColor(255, 255, 255) if claro else COLOR_BOTON_ENCIMA.lighter(170))
            esfera.setColorAt(1, QColor(214, 218, 228) if claro else COLOR_BOTON.darker(110))
        pintor.setBrush(esfera)
        pintor.drawEllipse(centro, radio, radio)
        brillo = QRadialGradient(centro + QPointF(0, -radio * 0.5), radio * 0.7)
        brillo.setColorAt(0, QColor(255, 255, 255, 70))
        brillo.setColorAt(1, QColor(255, 255, 255, 0))
        pintor.setBrush(brillo)
        pintor.drawEllipse(centro + QPointF(0, -radio * 0.45), radio * 0.7, radio * 0.45)
        color = COLOR_SOBRE_LUZ if principal else (acento if encima else COLOR_TEXTO)
        if texto in ("prev", "next", "play", "pause", "stop", "menos", "mas"):
            dibujar_simbolo(pintor, texto, centro, radio, color)
        else:
            pintor.setFont(QFont(FUENTE_UI, max(7, int(radio * 0.62)), QFont.Bold))
            pintor.setPen(color)
            pintor.drawText(QRectF(centro.x() - radio, centro.y() - radio, radio * 2, radio * 2), Qt.AlignCenter, texto)
        pintor.restore()

    def zonas_enfoque_fin(self):
        return {"f_saltar": rect_en_pantalla(PANTALLA_ANCHO - MARGEN - 140, 84, PANTALLA_ANCHO - MARGEN - 78, 102),
                "f_guardar": rect_en_pantalla(PANTALLA_ANCHO - MARGEN - 72, 84, PANTALLA_ANCHO - MARGEN, 102)}

    def pintar_enfoque_fin(self, pintor):
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
        cierre = self.cierre_enfoque or {"nombre": "", "minutos": 0}
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_VERDE)
        pintor.drawText(rect_en_pantalla(MARGEN + 2, 34, PANTALLA_ANCHO - MARGEN, 52), Qt.AlignLeft | Qt.AlignVCenter,
                        f"✓ {texto_duracion(cierre['minutos'])} de {cierre['nombre']}. ¿En qué te quedaste?")
        self.pintar_caja_texto(pintor, 55, tenue)
        zonas = self.zonas_enfoque_fin()
        self.pintar_chip(pintor, zonas["f_saltar"], "Saltar", False, self.zona_bajo_mouse == "f_saltar", tenue)
        self.pintar_boton_luz(pintor, zonas["f_guardar"], "Guardar", "f_guardar")
        semana = self.resumen_semana()
        if semana:
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            caja = rect_en_pantalla(MARGEN + 2, 84, PANTALLA_ANCHO - MARGEN - 146, 102)
            pintor.drawText(caja, Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText("Semana: " + semana, Qt.ElideRight, int(caja.width())))

    def update_islas_y_ventanas(self):
        """Tras cambiar el estilo: que todo se vuelva a pintar con los colores nuevos."""
        for ventana in QApplication.topLevelWidgets():
            if ventana.isVisible():
                ventana.update()

    def abrir_manual(self):
        if getattr(self, "ventana_manual", None) is None or not self.ventana_manual.isVisible():
            self.ventana_manual = VentanaManual(self)
        self.ventana_manual.mostrar()

    # ---------- Ajustes (la ventana ordenada) ----------
    def abrir_ajustes(self):
        if getattr(self, "ventana_ajustes", None) is None or not self.ventana_ajustes.isVisible():
            self.ventana_ajustes = VentanaAjustes(self)
        self.ventana_ajustes.mostrar()

    def aplicar_ajuste(self, clave, valor):
        """Cambia un ajuste desde la ventana de Ajustes y hace lo que ese ajuste necesita."""
        c = self.config
        if clave == "iniciar":
            if poner_inicio_automatico(bool(valor)):
                self.inicio_con_windows = bool(valor)
            return
        if clave == "tema":
            if valor != c["tema"]:
                self.alternar_tema()
            return
        if clave in ("sonido_estilo", "volumen_sonidos"):
            c[clave] = valor
            guardar_config(c)
            self.sonar("encender")                            # así lo escuchas al elegirlo
            return
        if clave in ("estilo", "color_pastel", "formal_tono"):
            c[clave] = valor
            guardar_config(c)
            self.usar_tema(c["tema"])
            self.update_islas_y_ventanas()
            return
        if clave == "manual":
            self.abrir_manual()
            return
        if clave == "ciudad":
            self.cambiar_ciudad()
            return
        if clave == "carpeta_pdf":
            carpeta = QFileDialog.getExistingDirectory(None, "¿Dónde guardo tus PDF?", c.get("carpeta_pdf") or str(Path.home()))
            c["carpeta_pdf"] = carpeta or None
        elif clave.startswith("vista_"):
            c.setdefault("vista_islas", {})[clave[6:]] = valor
        else:
            c[clave] = valor
        guardar_config(c)
        if clave == "musica":
            self.encender_musica(valor)
        elif clave == "hoy":
            self.encender_hoy(valor)
        elif clave == "rendimiento":
            self.encender_rendimiento(valor or c["modo_juego"])
        elif clave == "modo_juego":
            self.encender_juego(valor)
        elif clave == "mover_libre":
            self.aplicar_posicion()
        elif clave in ("luz_enfoque", "brooh_calido"):
            if self.sesion is not None and clave == "luz_enfoque":     # cambia ya (despacio)
                nueva = self.luz_actual_elegida()
                if nueva != self.sesion.luz:
                    self.sesion.luz_anterior, self.sesion.luz, self.sesion.mezcla = self.sesion.luz, nueva, 0.0
            self.usar_tema(c["tema"])

    # ---------- vistas de las islas (Poco / Normal / Mucho) ----------
    def vista(self, isla):
        vista = self.config.get("vista_islas", {}).get(isla, "normal")
        vista = vista if vista in VISTAS_ISLA else "normal"
        if vista == "mucho" and self.apertura > 0.3:     # despierto: a los lados no cabe "Mucho" (vuelve al dormir)
            return "normal"
        return vista

    def ancho_isla(self, isla):
        """El ancho compacto de la isla (animado: al cambiar de vista crece o se encoge suave)."""
        meta = ANCHOS_ISLA[isla][VISTAS_ISLA.index(self.vista(isla))]
        return self.anchos_vistos.get(isla, meta)

    def alto_isla(self, isla):
        meta = ALTOS_ISLA[isla][VISTAS_ISLA.index(self.vista(isla))]
        return self.altos_vistos.get(isla, meta)

    def animar_vistas(self):
        for isla, altos in ALTOS_ISLA.items():
            meta = altos[VISTAS_ISLA.index(self.vista(isla))]
            actual = self.altos_vistos.get(isla, meta)
            self.altos_vistos[isla] = meta if abs(meta - actual) < 0.3 else actual + (meta - actual) * 0.2
        for isla, anchos in ANCHOS_ISLA.items():
            meta = anchos[VISTAS_ISLA.index(self.vista(isla))]
            actual = self.anchos_vistos.get(isla, meta)
            self.anchos_vistos[isla] = meta if abs(meta - actual) < 0.3 else actual + (meta - actual) * 0.2
        zona = self.zona_bajo_mouse or ""
        isla = ZONA_A_ISLA.get(zona) or (zona.split("_")[1] if zona.startswith("vis_") else None)
        if isla and self.apertura < 0.05:
            self.isla_vista, self.ms_vista = isla, 900          # se queda un momento para que llegues a los botones
        elif self.ms_vista > 0:
            self.ms_vista -= MS_POR_PASO
            if self.ms_vista <= 0:
                self.isla_vista = None

    def rect_isla_por_nombre(self, isla):
        return {"musica": self.rect_isla_dormido, "hoy": self.rect_isla_hoy, "rend": self.rect_isla_rend,
                "enf": self.rect_isla_enf}[isla]()

    def barra_vista_visible(self):
        isla = self.isla_vista
        if isla is None or self.apertura > 0.05 or self.guardado > 0.3:
            return False
        extendida = {"musica": self.extension, "hoy": self.ext_hoy, "rend": self.ext_rend, "enf": self.ext_enf}[isla]
        visible = {"musica": self.mini, "hoy": self.vis_hoy, "rend": self.vis_rend, "enf": self.vis_enf}[isla]
        return extendida < 0.05 and visible > 0.9

    def rect_barra_vista(self):
        """La barrita va debajo de la isla, crece HACIA AFUERA (lejos del mando) y nunca tapa los botoncitos
        de debajo de Brooh."""
        isla = self.rect_isla_por_nombre(self.isla_vista)
        ancho, alto = 132.0, 24.0
        centro = VENTANA_ANCHO / 2
        rapidos = QRectF(centro - 46, 40, 96, 30)                     # los 3 botoncitos de debajo del mando
        if isla.center().x() < centro:
            izquierda = min(isla.left(), rapidos.left() - 8 - ancho)
        else:
            izquierda = max(isla.right() - ancho, rapidos.right() + 8)
        izquierda = limitar(izquierda, 4, VENTANA_ANCHO - ancho - 4)
        return QRectF(izquierda, isla.bottom() + 6, ancho, alto)

    def zonas_barra_vista(self):
        caja = self.rect_barra_vista()
        ancho = (caja.width() - 40) / 3
        return {f"vis_{self.isla_vista}_{i}": QRectF(caja.left() + 37 + i * ancho, caja.top() + 3, ancho - 2, caja.height() - 6)
                for i in range(3)}

    def cambiar_vista(self, isla, paso=None, nivel=None):
        actual = VISTAS_ISLA.index(self.vista(isla))
        nueva = int(limitar(actual + paso if nivel is None else nivel, 0, len(VISTAS_ISLA) - 1))
        if nueva != actual:
            self.config.setdefault("vista_islas", {})[isla] = VISTAS_ISLA[nueva]
            guardar_config(self.config)

    def pintar_barra_vista(self, pintor, sueño):
        """Bajo la isla del mouse: «Hoy  [▪] [▪▪] [▪▪▪]». Cada botón dice cuánto muestra la isla."""
        if not self.barra_vista_visible():
            return
        caja = self.rect_barra_vista()
        isla = self.isla_vista
        nivel = VISTAS_ISLA.index(self.vista(isla))
        claro = self.config["tema"] == "claro"
        pintor.save()
        pintor.setOpacity(sueño)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 70))
        pintor.drawRoundedRect(caja.translated(0, 1.6), 12, 12)
        cuerpo = QLinearGradient(caja.topLeft(), caja.bottomLeft())
        cuerpo.setColorAt(0, COLOR_BOTON_ENCIMA.lighter(112 if not claro else 100))
        cuerpo.setColorAt(1, COLOR_BARRA_FONDO)
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(COLOR_BARRA_BORDE, 1))
        pintor.drawRoundedRect(caja, 12, 12)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(caja.left() + 8, caja.top(), 30, caja.height()), Qt.AlignLeft | Qt.AlignVCenter,
                        {"musica": "♪", "hoy": "☼", "rend": "◔", "enf": "◷"}[isla])
        canal = QRectF(caja.left() + 35, caja.top() + 2, caja.width() - 37, caja.height() - 4)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 60 if not claro else 16))
        pintor.drawRoundedRect(canal, canal.height() / 2, canal.height() / 2)
        for i, (zona, rect) in enumerate(self.zonas_barra_vista().items()):
            elegido = i == nivel
            encima = self.zona_bajo_mouse == zona
            if elegido:                                              # el elegido "sale" del canal con luz
                pintor.setBrush(QColor(0, 0, 0, 70))
                pintor.drawRoundedRect(rect.translated(0, 1), rect.height() / 2, rect.height() / 2)
                relieve = QLinearGradient(rect.topLeft(), rect.bottomLeft())
                relieve.setColorAt(0, COLOR_LUZ.lighter(115))
                relieve.setColorAt(1, COLOR_LUZ.darker(122))
                pintor.setBrush(relieve)
                pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
            elif encima:
                pintor.setBrush(QColor(255, 255, 255, 26) if not claro else QColor(0, 0, 0, 16))
                pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
            color = COLOR_SOBRE_LUZ if elegido else (COLOR_TEXTO if encima else COLOR_TEXTO_GRIS)
            pintor.setBrush(color)                                    # rayitas: 1, 2 o 3 = cuánto se ve
            for k in range(i + 1):
                alto = 4 + k * 2.2
                pintor.drawRoundedRect(QRectF(rect.center().x() - (i + 1) * 2.6 + k * 5.2, rect.center().y() + 4 - alto,
                                              3.2, alto), 1.2, 1.2)
        pintor.restore()

    # ---------- Vista "Mucho" de cada isla (más alta: se ve todo) ----------
    def boton_mini(self, pintor, centro, radio, texto, zona, acento, principal=False):
        rect = QRectF(centro.x() - radio, centro.y() - radio, radio * 2, radio * 2)
        self.pintar_boton_redondo(pintor, rect, texto, zona, acento, principal)

    def botones_mucho_musica(self, isla):
        y = isla.top() + 22
        return [("mus_ant", QRectF(isla.right() - 84, y - 9, 18, 18)), ("mus_pausa", QRectF(isla.right() - 60, y - 12, 24, 24)),
                ("mus_sig", QRectF(isla.right() - 30, y - 9, 18, 18))]

    def pintar_mucho_musica(self, pintor, isla, acento, tenue):
        arte = QRectF(isla.left() + 10, isla.top() + 9, 46, 46)
        self.pintar_portada(pintor, arte, 10)
        x0, x1 = arte.right() + 10, isla.right() - 94
        ancho = int(x1 - x0)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x0, isla.top() + 8, ancho, 15), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(self.musica.get("titulo", ""), Qt.ElideRight, ancho))
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(x0, isla.top() + 22, ancho, 14), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(self.musica.get("artista", ""), Qt.ElideRight, ancho))
        sonando = self.musica.get("sonando")
        for zona, rect in self.botones_mucho_musica(isla):
            texto = {"mus_ant": "prev", "mus_sig": "next", "mus_pausa": "pause" if sonando else "play"}[zona]
            self.pintar_boton_redondo(pintor, rect, texto, zona, acento, principal=zona == "mus_pausa")
        duracion = self.musica.get("duracion", 0.0)
        riel = QRectF(x0 + 30, isla.bottom() - 15, isla.right() - 48 - x0 - 30, 3)    # lejos de las esquinas redondas
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(tenue(28))
        pintor.drawRoundedRect(riel, 1.5, 1.5)
        if duracion > 0:
            posicion = self.posicion_musica()
            avance = limitar(posicion / max(1.0, duracion))
            pintor.setBrush(acento)
            pintor.drawRoundedRect(QRectF(riel.left(), riel.top(), riel.width() * avance, 3), 1.5, 1.5)
            pintor.drawEllipse(QPointF(riel.left() + riel.width() * avance, riel.center().y()), 3, 3)
            pintor.setFont(QFont(FUENTE_UI, 7))
            pintor.setPen(COLOR_TEXTO_GRIS)
            minuto = lambda seg: f"{int(seg) // 60}:{int(seg) % 60:02d}"
            pintor.drawText(QRectF(x0, riel.center().y() - 6, 28, 12), Qt.AlignLeft | Qt.AlignVCenter, minuto(posicion))
            pintor.drawText(QRectF(riel.right() + 4, riel.center().y() - 6, 30, 12), Qt.AlignLeft | Qt.AlignVCenter, minuto(duracion))
        else:
            self.pintar_ecualizador(pintor, QPointF(riel.left() + 18, riel.top() - 2), acento, 0.8)

    def pintar_mucho_hoy(self, pintor, isla, hora_texto, sufijo, tipo, temp, claro):
        pintor.setFont(QFont(FUENTE_UI, 17, QFont.Bold))
        pintor.setPen(COLOR_TEXTO)
        medida = pintor.fontMetrics()
        pintor.drawText(QRectF(isla.left() + 14, isla.top() + 6, 140, 30), Qt.AlignLeft | Qt.AlignVCenter, hora_texto)
        if sufijo:
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(isla.left() + 18 + medida.horizontalAdvance(hora_texto), isla.top() + 12, 30, 20),
                            Qt.AlignLeft | Qt.AlignVCenter, sufijo)
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        fecha = QLocale(QLocale.Spanish).toString(QDate.currentDate(), "dddd d 'de' MMM").replace(".", "")
        pintor.drawText(QRectF(isla.left() + 15, isla.top() + 36, isla.width() - 90, 16), Qt.AlignLeft | Qt.AlignVCenter,
                        fecha.capitalize())
        x = isla.right() - 74
        pintor.setPen(QPen(QColor(0, 0, 0, 26) if claro else QColor(255, 255, 255, 26), 1))
        pintor.drawLine(QPointF(x - 6, isla.top() + 12), QPointF(x - 6, isla.bottom() - 12))
        pintar_clima(pintor, tipo, QPointF(x + 14, isla.top() + 21), 22, claro)
        pintor.setFont(QFont(FUENTE_UI, 12, QFont.Bold))
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x + 28, isla.top() + 8, 44, 26), Qt.AlignLeft | Qt.AlignVCenter, temp)
        clima = self.clima
        if clima.get("ok") and clima.get("max") is not None:
            pintor.setFont(QFont(FUENTE_UI, 7))
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(x, isla.top() + 36, 72, 16), Qt.AlignCenter,
                            f"↑{round(clima['max'])}°  ↓{round(clima['min'])}°")

    def pintar_mucho_rend(self, pintor, isla, r, claro):
        filas = (("cpu", "CPU", r.get("cpu")), ("gpu", "GPU", r.get("gpu")), ("ram", "RAM", r.get("ram")))
        for i, (clave, nombre, valor) in enumerate(filas):
            y = isla.top() + 13 + i * 16
            pintor.setFont(QFont(FUENTE_UI, 7, QFont.DemiBold))
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(isla.left() + 12, y - 7, 30, 14), Qt.AlignLeft | Qt.AlignVCenter, nombre)
            canal = QRectF(isla.left() + 42, y - 3, isla.width() - 92, 6)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(0, 0, 0, 22) if claro else QColor(0, 0, 0, 90))
            pintor.drawRoundedRect(canal, 3, 3)
            if valor is not None:
                lleno = QRectF(canal.left(), canal.top(), max(6.0, canal.width() * limitar(valor / 100)), canal.height())
                relleno = QLinearGradient(lleno.topLeft(), lleno.bottomLeft())
                relleno.setColorAt(0, COLORES_RENDIMIENTO[clave].lighter(125))
                relleno.setColorAt(1, COLORES_RENDIMIENTO[clave].darker(110))
                pintor.setBrush(relleno)
                pintor.drawRoundedRect(lleno, 3, 3)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(isla.right() - 46, y - 8, 36, 16), Qt.AlignRight | Qt.AlignVCenter,
                            "--" if valor is None else f"{round(valor)}%")

    def botones_mucho_enf(self, isla):
        y = isla.center().y()
        return [("enf_pausa", QRectF(isla.right() - 70, y - 14, 28, 28)), ("enf_mas", QRectF(isla.right() - 36, y - 11, 22, 22))]

    def pintar_mucho_enf(self, pintor, isla, sesion, acento, corriendo, progreso):
        centro = QPointF(isla.left() + 32, isla.center().y())
        pintor.setPen(QPen(QColor(255, 255, 255, 26) if self.config["tema"] != "claro" else QColor(0, 0, 0, 22), 4))
        pintor.setBrush(Qt.NoBrush)
        pintor.drawEllipse(centro, 20, 20)
        lapiz = QPen(acento if corriendo else COLOR_TEXTO_GRIS, 4)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        pintor.drawArc(QRectF(centro.x() - 20, centro.y() - 20, 40, 40), 90 * 16, int(360 * 16 * progreso))
        pintor.setFont(QFont(FUENTE_UI, 8, QFont.Bold))
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(centro.x() - 20, centro.y() - 20, 40, 40), Qt.AlignCenter, f"{int(round(progreso * 100))}%")
        x = isla.left() + 62
        pintor.setFont(QFont(FUENTE_UI, 16, QFont.Bold))
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x, isla.top() + 6, isla.right() - 80 - x, 28), Qt.AlignLeft | Qt.AlignVCenter, sesion.texto_tiempo())
        pintor.setFont(self.fuente_texto)
        pintor.setPen(acento if corriendo else COLOR_TEXTO_SUAVE)
        linea = sesion.texto_proxima() if corriendo else "En pausa"
        pintor.drawText(QRectF(x, isla.top() + 34, isla.right() - 80 - x, 16), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(linea, Qt.ElideRight, int(isla.right() - 80 - x)))
        for zona, rect in self.botones_mucho_enf(isla):
            texto = ("pause" if corriendo else "play") if zona == "enf_pausa" else "+5"
            self.pintar_boton_redondo(pintor, rect, texto, zona, acento, principal=zona == "enf_pausa")

    # ---------- isla de enfoque (dormido) ----------
    def rect_isla_enf(self):
        """La isla de tu sesión. Compacta 176 x 34; extendida 252 x 150. A la izquierda de la música
        (o del mando) o a la derecha de Hoy y Rendimiento, como elijas con ⇄."""
        k = suave(self.ext_enf)
        ancho, alto = mezclar(self.ancho_isla("enf"), 252, k), mezclar(self.alto_isla("enf"), 150, k)
        centro = VENTANA_ANCHO / 2
        empuje = self.empuje_islas()
        if self.config.get("lado_enfoque", "izquierda") == "derecha":
            izquierda = centro + TRAPECIO_ARRIBA / 2 + 8 + 62 * suave(self.alas) + empuje
            izquierda += (self.rect_isla_hoy().width() + 8) * suave(self.vis_hoy)
            izquierda += (self.rect_isla_rend().width() + 8) * suave(self.vis_rend)
            izquierda = min(izquierda, VENTANA_ANCHO - ancho - 4)
            return QRectF(izquierda, 0, ancho, alto)
        derecha = centro - TRAPECIO_ARRIBA / 2 - 8 - 122 * suave(self.alas) * (1 - suave(self.mini)) - empuje
        derecha -= (self.rect_isla_dormido().width() + 8) * suave(self.mini)
        derecha -= 204 * suave(self.vis_iniciar) * (1 - suave(self.mini))
        if derecha - ancho < 4:                          # no cabe a la izquierda (Brooh despierto y vistas grandes):
            izquierda = centro + TRAPECIO_ARRIBA / 2 + 8 + empuje   # se pasa al otro lado, después de Hoy y Rendimiento
            izquierda += (self.rect_isla_hoy().width() + 8) * suave(self.vis_hoy)
            izquierda += (self.rect_isla_rend().width() + 8) * suave(self.vis_rend)
            return QRectF(min(izquierda, VENTANA_ANCHO - ancho - 4), 0, ancho, alto)
        return QRectF(derecha - ancho, 0, ancho, alto)

    def zonas_isla_enf(self):
        isla = self.rect_isla_enf()
        if self.ext_enf < 0.05 and self.vista("enf") == "mucho" and self.alto_isla("enf") > 56:
            zonas = dict(self.botones_mucho_enf(isla))
            zonas["enf_abrir"] = isla
            return zonas
        if self.ext_enf < 0.05:
            return {"enf_abrir": isla}
        if self.ext_enf < 0.95:
            return {}
        x, y = isla.left() + 92, isla.top() + 68
        zonas = {"enf_pausa": QRectF(x, y, 50, 18), "enf_mas": QRectF(x + 54, y, 46, 18),
                 "enf_terminar": QRectF(x + 104, y, 46, 18),

                 "enf_islas": QRectF(isla.left() + 92, isla.top() + 116, 150, 18)}
        zonas["enf_cerrar"] = QRectF(isla.left(), isla.top(), isla.width(), 60)
        return zonas

    def pintar_isla_enf(self, pintor, sueño):
        """Compacta: anillito + tema + tiempo. Extendida: reloj de vidrio, la próxima pausa y sus botones."""
        k = suave(self.vis_enf)
        sesion = self.sesion
        if k < 0.01 or sesion is None:
            return
        isla = self.rect_isla_enf()
        pintor.save()
        pintor.setOpacity(sueño)
        derecha_fija = self.config.get("lado_enfoque", "izquierda") != "derecha"
        ancho = isla.width() * k                         # sale estirándose desde el lado de Brooh
        visible = QRectF(isla.right() - ancho if derecha_fija else isla.left(), isla.top(), ancho, isla.height())
        forma = self.pintar_fondo_isla(pintor, visible)
        if k < 0.35:
            pintor.restore()
            return
        pintor.setClipPath(forma)
        base = sueño * limitar((k - 0.35) / 0.65)
        e = suave(self.ext_enf)
        luz = franja(sesion.luz)
        acento = acento_de_luz(luz)
        corriendo = sesion.pausa is None
        progreso = sesion.restante() / max(1, sesion.duracion)
        if corriendo:                                     # una luz del color de la hora que respira en la orilla
            aura = 0.5 + 0.5 * math.sin(self.tiempo * 1.1)
            pintor.setOpacity(base * (0.25 + 0.25 * aura))
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(acento)
            pintor.drawRoundedRect(QRectF(isla.center().x() - 20, isla.bottom() - 3, 40, 2), 1, 1)
        if e < 0.6 and self.vista("enf") == "mucho":     # --- Mucho: el cronómetro completo ---
            pintor.setOpacity(base * (1 - e / 0.6))
            self.pintar_mucho_enf(pintor, isla, sesion, acento, corriendo, progreso)
        elif e < 0.6:                                       # --- compacta ---
            pintor.setOpacity(base * (1 - e / 0.6))
            centro = QPointF(isla.left() + 18, isla.top() + 17)
            pintor.setPen(QPen(QColor(255, 255, 255, 26), 2.6))
            pintor.setBrush(Qt.NoBrush)
            pintor.drawEllipse(centro, 7, 7)
            lapiz = QPen(acento if corriendo else COLOR_TEXTO_GRIS, 2.6)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawArc(QRectF(centro.x() - 7, centro.y() - 7, 14, 14), 90 * 16, int(360 * 16 * progreso))
            tiempo = ("‖ " if not corriendo else "") + sesion.texto_tiempo()
            pintor.setFont(self.fuente_hoy)
            ancho_tiempo = pintor.fontMetrics().horizontalAdvance(tiempo)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(isla.left(), isla.top(), isla.width() - 12, 34), Qt.AlignRight | Qt.AlignVCenter, tiempo)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            espacio = int(isla.width() - 34 - ancho_tiempo - 18)
            if self.vista("enf") == "mucho" and corriendo:    # Mucho: el tema y abajo la próxima pausa
                pintor.drawText(QRectF(isla.left() + 32, isla.top() + 3, espacio, 15), Qt.AlignLeft | Qt.AlignVCenter,
                                pintor.fontMetrics().elidedText(sesion.tema, Qt.ElideRight, espacio))
                pintor.setPen(acento)
                pintor.drawText(QRectF(isla.left() + 32, isla.top() + 17, espacio, 14), Qt.AlignLeft | Qt.AlignVCenter,
                                pintor.fontMetrics().elidedText(sesion.texto_proxima(), Qt.ElideRight, espacio))
            elif espacio > 30:                                # Poco: solo el anillito y el tiempo
                pintor.drawText(QRectF(isla.left() + 32, isla.top(), espacio, 34), Qt.AlignLeft | Qt.AlignVCenter,
                                pintor.fontMetrics().elidedText(sesion.tema, Qt.ElideRight, espacio))
        if e > 0.4:                                       # --- extendida ---
            pintor.setOpacity(base * limitar((e - 0.4) / 0.6))
            self.pintar_anillo_3d(pintor, QPointF(isla.left() + 48, isla.top() + 62), 30, progreso, acento, corriendo,
                                  sesion.texto_tiempo(), "en pausa" if not corriendo else "")
            x = isla.left() + 92
            pintor.setFont(self.fuente_titulo)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(x, isla.top() + 14, isla.right() - x - 10, 20), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(sesion.tema, Qt.ElideRight, int(isla.right() - x - 10)))
            pintor.setFont(self.fuente_texto)
            pintor.setPen(acento if corriendo else COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(x, isla.top() + 36, isla.right() - x - 10, 16), Qt.AlignLeft | Qt.AlignVCenter,
                            sesion.texto_proxima() if corriendo else "Toca ▶ para seguir")
            textos = {"enf_pausa": "‖ Pausa" if corriendo else "▶ Seguir", "enf_mas": "+5 min", "enf_terminar": "■ Fin",
                      "enf_islas": "Ver en grande  ›"}
            zonas = self.zonas_isla_enf()
            for zona, texto in textos.items():
                if zona not in zonas:
                    continue
                self.pintar_boton_relieve(pintor, zonas[zona], texto, self.zona_bajo_mouse == zona,
                                          principal=zona in ("enf_pausa", "enf_mas"), zona=zona)
        pintor.restore()

    def pintar_boton_relieve(self, pintor, rect, texto, encima, principal=False, zona=None):
        """Un botoncito con relieve: luz arriba, sombra abajo. Al presionarlo se hunde y al soltarlo hace "pop"."""
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
        presionado = zona is not None and self.mouse_presionado and self.zona_presionada == zona and encima
        pop = self.rebote.get(zona, 0.0) if zona else 0.0
        pintor.save()
        if presionado or pop > 0.02:
            c = rect.center()
            escala = 0.95 if presionado else 1 + 0.08 * math.sin(pop * math.pi) * pop
            pintor.translate(c.x(), c.y() + (1.2 if presionado else 0))
            pintor.scale(escala, escala)
            pintor.translate(-c.x(), -c.y())
        pintor.setPen(Qt.NoPen)
        if not presionado:
            pintor.setBrush(QColor(0, 0, 0, 60))
            pintor.drawRoundedRect(rect.translated(0, 1.2), 8, 8)
        relieve = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        relieve.setColorAt(0, tenue(40 if encima else 26))
        relieve.setColorAt(1, tenue(16 if encima else 8))
        pintor.setBrush(relieve)
        pintor.drawRoundedRect(rect, 8, 8)
        pintor.setPen(QPen(tenue(30), 0.8))
        pintor.drawLine(QPointF(rect.left() + 6, rect.top() + 0.6), QPointF(rect.right() - 6, rect.top() + 0.6))
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO if encima or principal else COLOR_TEXTO_SUAVE)
        pintor.drawText(rect, Qt.AlignCenter, pintor.fontMetrics().elidedText(texto, Qt.ElideRight, int(rect.width() - 4)))
        pintor.restore()

    # ---------- Modo enfoque: dibujo en 3D ----------
    def pintar_anillo_3d(self, pintor, centro, radio, progreso, acento, corriendo, texto, subtexto="", aura=True):
        """Un reloj que parece una pieza de vidrio: sombra, bisel, cara interior con reflejo y un arco de luz."""
        pintor.save()
        pintor.setPen(Qt.NoPen)
        for i in range(6, 0, -1):                          # sombra suave debajo
            pintor.setBrush(QColor(0, 0, 0, 14))
            pintor.drawEllipse(centro + QPointF(0, 3 + i * 0.6), radio + 4 + i, radio + 2 + i)
        if corriendo and aura:                             # aura que respira (muy lenta: no distrae)
            aura = 0.5 + 0.5 * math.sin(self.tiempo * 1.1)
            halo = QRadialGradient(centro, radio + 16)
            halo.setColorAt(0.62, con_transparencia(acento, 0))
            halo.setColorAt(0.80, con_transparencia(acento, int(26 + 26 * aura)))
            halo.setColorAt(1.0, con_transparencia(acento, 0))
            pintor.setBrush(halo)
            pintor.drawEllipse(centro, radio + 16, radio + 16)
        claro = self.config["tema"] == "claro"
        cuerpo = QRadialGradient(centro + QPointF(-radio * 0.35, -radio * 0.45), radio * 1.6)
        cuerpo.setColorAt(0, QColor(255, 255, 255) if claro else QColor(58, 64, 80))
        cuerpo.setColorAt(1, COLOR_ISLA_ABAJO.darker(108) if claro else QColor(20, 22, 29))
        pintor.setBrush(cuerpo)
        pintor.drawEllipse(centro, radio + 5, radio + 5)
        bisel = QLinearGradient(centro + QPointF(0, -radio - 5), centro + QPointF(0, radio + 5))
        bisel.setColorAt(0, QColor(255, 255, 255, 55))
        bisel.setColorAt(0.5, QColor(255, 255, 255, 8))
        bisel.setColorAt(1, QColor(0, 0, 0, 90))
        pintor.setPen(QPen(QBrush(bisel), 1.2))
        pintor.setBrush(Qt.NoBrush)
        pintor.drawEllipse(centro, radio + 5, radio + 5)
        anillo = QRectF(centro.x() - radio, centro.y() - radio, 2 * radio, 2 * radio)
        pintor.setPen(QPen(QColor(0, 0, 0, 34 if claro else 110), 7))       # canal hundido del anillo
        pintor.drawEllipse(anillo)
        pintor.setPen(QPen(QColor(255, 255, 255, 16), 5))
        pintor.drawEllipse(anillo.translated(0, 0.6))
        color = acento if corriendo else QColor(140, 146, 160)
        if progreso > 0.002:
            degradado = QConicalGradient(centro, 90)
            degradado.setColorAt(0.0, color.lighter(118))
            degradado.setColorAt(1.0, color.darker(150))
            if corriendo and aura:                         # brillo detrás del arco
                lapiz = QPen(con_transparencia(color, 50), 11)
                lapiz.setCapStyle(Qt.RoundCap)
                pintor.setPen(lapiz)
                pintor.drawArc(anillo, 90 * 16, int(360 * 16 * progreso))
            lapiz = QPen(QBrush(degradado), 5.5)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawArc(anillo, 90 * 16, int(360 * 16 * progreso))
            angulo = math.radians(90 + 360 * progreso)     # la puntita del arco brilla
            punta = centro + QPointF(radio * math.cos(angulo), -radio * math.sin(angulo))
            brillo = QRadialGradient(punta, 7)
            brillo.setColorAt(0, QColor(255, 255, 255, 230))
            brillo.setColorAt(0.35, con_transparencia(color.lighter(130), 200))
            brillo.setColorAt(1, con_transparencia(color, 0))
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(brillo)
            pintor.drawEllipse(punta, 7, 7)
        cara = QRadialGradient(centro + QPointF(0, -radio * 0.5), radio)
        cara.setColorAt(0, QColor(255, 255, 255) if claro else QColor(42, 46, 58))
        cara.setColorAt(1, COLOR_ISLA_ARRIBA if claro else QColor(24, 26, 33))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(cara)
        pintor.drawEllipse(centro, radio - 7, radio - 7)
        reflejo = QPainterPath()                           # reflejo de vidrio arriba
        reflejo.addEllipse(QRectF(centro.x() - (radio - 12), centro.y() - (radio - 9), 2 * (radio - 12), radio - 6))
        brillo_cara = QLinearGradient(centro + QPointF(0, -radio), centro)
        brillo_cara.setColorAt(0, QColor(255, 255, 255, 30))
        brillo_cara.setColorAt(1, QColor(255, 255, 255, 0))
        pintor.setBrush(brillo_cara)
        pintor.drawPath(reflejo)
        fuente = QFont(self.fuente_titulo)
        fuente.setPointSizeF(radio * (0.41 if len(texto) <= 5 else 0.31))     # "1:37:12" también cabe
        fuente.setBold(True)
        pintor.setFont(fuente)
        pintor.setPen(COLOR_TEXTO)
        arriba = 15 if subtexto else 11                    # con "en pausa" debajo, los números suben un poco
        pintor.drawText(QRectF(centro.x() - radio, centro.y() - arriba, 2 * radio, 20), Qt.AlignCenter, texto)
        if subtexto:
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(centro.x() - radio, centro.y() + 5, 2 * radio, 14), Qt.AlignCenter, subtexto)
        pintor.restore()

    def zonas_enfoque_vivo(self):
        return {"v_pausa": rect_en_pantalla(186, 62, 218, 94), "v_mas": rect_en_pantalla(240, 66, 264, 90),
                "v_terminar": rect_en_pantalla(286, 66, 310, 90)}

    def pintar_enfoque_vivo(self, pintor):
        """La sesión en grande y sencilla: el reloj de vidrio y tres botones redondos (pausa, +5, terminar)."""
        sesion = self.sesion
        acento = acento_de_luz(franja(sesion.luz))
        corriendo = sesion.pausa is None
        self.pintar_anillo_3d(pintor, punto_en_pantalla(97, 72), 38, limitar(self.anillo_visto), acento, corriendo,
                              sesion.texto_tiempo(), "en pausa" if not corriendo else "quedan")
        pintor.setFont(self.fuente_texto)
        pintor.setPen(acento if corriendo else COLOR_TEXTO_SUAVE)
        linea = sesion.texto_proxima() if corriendo else "En pausa · sin prisa"
        pintor.drawText(rect_en_pantalla(168, 36, PANTALLA_ANCHO - MARGEN, 52), Qt.AlignCenter,
                        pintor.fontMetrics().elidedText(linea, Qt.ElideRight, 170))
        zonas = self.zonas_enfoque_vivo()
        self.pintar_boton_redondo(pintor, zonas["v_pausa"], "pause" if corriendo else "play", "v_pausa", acento, principal=True)
        self.pintar_boton_redondo(pintor, zonas["v_mas"], "+5", "v_mas", acento)
        self.pintar_boton_redondo(pintor, zonas["v_terminar"], "stop", "v_terminar", acento)
        pintor.setFont(QFont(FUENTE_UI, 7))
        pintor.setPen(COLOR_TEXTO_GRIS)
        for zona, texto in (("v_pausa", "Pausa" if corriendo else "Seguir"), ("v_mas", "+5 min"), ("v_terminar", "Terminar")):
            r = zonas[zona]
            pintor.drawText(QRectF(r.center().x() - 30, r.bottom() + 3, 60, 12), Qt.AlignCenter, texto)

    # Respira conmigo: 4 s inhalar, 2 s sostener, 6 s exhalar (12 s por ciclo, 5 ciclos = 1 minuto)
    CICLO_RESPIRAR = [("Inhala…", 4), ("Sostén…", 2), ("Exhala…", 6)]

    def fase_respirar(self):
        """(texto, cuánto están inflados los ojos 0..1, segundos que faltan) o None al terminar."""
        pasado = time.monotonic() - self.respirar_desde
        if pasado >= 60:
            return None
        en_ciclo = pasado % 12
        for texto, duracion in self.CICLO_RESPIRAR:
            if en_ciclo < duracion:
                t = en_ciclo / duracion
                inflado = {"Inhala…": suave(t), "Sostén…": 1.0, "Exhala…": 1 - suave(t)}[texto]
                return texto, inflado, 60 - pasado
            en_ciclo -= duracion
        return "Exhala…", 0.0, 60 - pasado

    def pintar_respirar(self, pintor):
        fase = self.fase_respirar()
        if fase is None:
            pintor.setFont(self.fuente_titulo)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(rect_en_pantalla(0, 50, PANTALLA_ANCHO, 74), Qt.AlignCenter, "¡Bien hecho!")
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(rect_en_pantalla(0, 74, PANTALLA_ANCHO, 92), Qt.AlignCenter, "Un minuto para ti. Ya puedes seguir.")
            return
        texto, inflado, falta = fase
        centro = punto_en_pantalla(PANTALLA_ANCHO / 2, 62)
        escala = mezclar(0.7, 1.25, inflado)
        luz = QRadialGradient(centro, 60 * escala)                    # una luz suave que crece y se encoge
        luz.setColorAt(0, con_transparencia(COLOR_LUZ, int(70 * inflado + 20)))
        luz.setColorAt(1, con_transparencia(COLOR_LUZ, 0))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(luz)
        pintor.drawEllipse(centro, 60 * escala, 60 * escala)
        pintar_ojos(pintor, centro, 20 * escala, 26 * escala, mezclar(0.35, 1.0, inflado), (0, 0))
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(rect_en_pantalla(0, 92, PANTALLA_ANCHO, 108), Qt.AlignCenter, texto)
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(rect_en_pantalla(PANTALLA_ANCHO - 70, 36, PANTALLA_ANCHO - MARGEN, 50), Qt.AlignRight | Qt.AlignVCenter,
                        f"{int(falta)} s")

    # ---------- Captura inteligente ----------
    def iniciar_recorte(self):
        """Brooh se hace a un lado, se toma la foto de la pantalla y aparece el recorte."""
        if self.recorte is not None:
            return
        if ES_MAC and not permiso_de_pantalla_mac():
            self.decir("Dame permiso de «Grabación de pantalla» en Ajustes del Sistema → Privacidad y seguridad, "
                       "y vuelve a intentarlo", segundos=8, importante=True)
            return
        self.pantalla = "inicio"
        self.esconderse()
        QTimer.singleShot(260, self.tomar_foto)

    def tomar_foto(self):
        pantalla = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        for foco in list(_FOCOS):                   # los bordes azules del modo enfoque no salen en la foto
            foco.hide()
        foto = pantalla.grabWindow(0)
        for foco in list(_FOCOS):
            if foco.opacidad > 0.01:
                foco.show()
        self.recorte = RecorteDePantalla(self, foto, pantalla.geometry())
        self.recorte.show()
        self.recorte.activateWindow()
        self.recorte.setFocus()

    def al_copiar(self):
        """Portapapeles con memoria: guarda lo último que copiaste (textos e imágenes), solo en memoria."""
        try:
            datos = QGuiApplication.clipboard().mimeData()
            if datos is None:
                return
            if datos.hasImage():
                imagen = QGuiApplication.clipboard().image()
                if imagen.isNull():
                    return
                nuevo = {"tipo": "imagen", "imagen": imagen, "texto": f"Imagen {imagen.width()} × {imagen.height()}"}
            elif datos.hasText() and datos.text().strip():
                texto = datos.text().strip()
                self.copiados = [c for c in self.copiados if c.get("texto") != texto or c["tipo"] != "texto"]
                nuevo = {"tipo": "texto", "texto": texto}
            else:
                return
            nuevo["hora"] = time.monotonic()
            self.copiados.insert(0, nuevo)
            del self.copiados[15:]
        except Exception as error:
            registro.debug("Portapapeles: %s", error)

    POR_PAGINA_COPIADOS = 3

    def zonas_captura(self):
        if not self.copiados:
            self.ver_historial = False
        if getattr(self, "ver_historial", False):                 # el historial, en su propia vista
            zonas = {"c_volver": rect_en_pantalla(MARGEN, 34, MARGEN + 62, 48),
                     "c_borrar": rect_en_pantalla(PANTALLA_ANCHO - MARGEN - 50, 34, PANTALLA_ANCHO - MARGEN, 48)}
            for i, copiado in enumerate(self.copiados[self.desde_copiado:self.desde_copiado + self.POR_PAGINA_COPIADOS]):
                zonas[f"c_item_{self.desde_copiado + i}"] = rect_en_pantalla(MARGEN, 53 + i * 19, PANTALLA_ANCHO - MARGEN - 6, 70 + i * 19)
            return zonas
        zonas = {"c_recortar": rect_en_pantalla(MARGEN, 34, PANTALLA_ANCHO - MARGEN, 92)}
        if self.copiados:
            zonas["c_historial"] = rect_en_pantalla(PANTALLA_ANCHO - MARGEN - 96, 95, PANTALLA_ANCHO - MARGEN, 109)
        return zonas

    def accion_captura(self, zona):
        if zona == "c_historial":
            self.ver_historial, self.desde_copiado = True, 0
        elif zona == "c_volver":
            self.ver_historial = False
        elif zona == "c_recortar":
            self.iniciar_recorte()
        elif zona == "c_borrar":
            self.copiados.clear()
            self.desde_copiado = 0
        elif zona.startswith("c_item_"):
            i = int(zona[7:])
            if i < len(self.copiados):
                copiado = self.copiados[i]
                if copiado["tipo"] == "imagen":
                    QGuiApplication.clipboard().setImage(copiado["imagen"])
                else:
                    QGuiApplication.clipboard().setText(copiado["texto"])
                self.recopiado, self.ms_recopiado = copiado.get("texto"), 1300

    def pintar_pantalla_captura(self, pintor):
        """Lo importante es recortar: una tarjeta grande. Lo que copiaste vive aparte (🕘 Copiado ›)."""
        if getattr(self, "ver_historial", False) and self.copiados:
            self.pintar_historial_copiado(pintor)
            return
        claro = self.config["tema"] == "claro"
        zonas = self.zonas_captura()
        boton = zonas["c_recortar"]
        encima = self.zona_bajo_mouse == "c_recortar"
        presionado = self.mouse_presionado and self.zona_presionada == "c_recortar" and encima
        pop = self.rebote.get("c_recortar", 0.0)
        pintor.save()
        c = boton.center()
        escala = 0.985 if presionado else 1 + 0.03 * math.sin(pop * math.pi) * pop
        pintor.translate(c.x(), c.y() + (1.4 if presionado else 0))
        pintor.scale(escala, escala)
        pintor.translate(-c.x(), -c.y())
        pintor.setPen(Qt.NoPen)
        if encima and not presionado:
            halo = QRadialGradient(c, boton.width() * 0.6)
            halo.setColorAt(0, con_transparencia(COLOR_LUZ, 60))
            halo.setColorAt(1, con_transparencia(COLOR_LUZ, 0))
            pintor.setBrush(halo)
            pintor.drawRoundedRect(boton.adjusted(-6, -5, 6, 7), 22, 22)
        if not presionado:
            pintor.setBrush(QColor(0, 0, 0, 90 if not claro else 40))
            pintor.drawRoundedRect(boton.translated(0, 2), 16, 16)
        cuerpo = QLinearGradient(boton.topLeft(), boton.bottomLeft())
        cuerpo.setColorAt(0, (COLOR_LUZ_ENCIMA if encima else COLOR_LUZ).lighter(110))
        cuerpo.setColorAt(1, COLOR_LUZ.darker(130 if presionado else 120))
        pintor.setBrush(cuerpo)
        pintor.drawRoundedRect(boton, 16, 16)
        pintor.setPen(QPen(QColor(255, 255, 255, 110), 0.9))
        pintor.drawLine(QPointF(boton.left() + 16, boton.top() + 0.8), QPointF(boton.right() - 16, boton.top() + 0.8))
        # la mini pantalla con su marco de selección (izquierda)
        mini = QRectF(boton.left() + 10, boton.top() + 9, 104, boton.height() - 18)
        pintor.setPen(Qt.NoPen)
        hundida = QLinearGradient(mini.topLeft(), mini.bottomLeft())
        hundida.setColorAt(0, QColor(8, 12, 24, 200))
        hundida.setColorAt(1, QColor(18, 26, 46, 170))
        pintor.setBrush(hundida)
        pintor.drawRoundedRect(mini, 9, 9)
        for k, ancho in enumerate((0.7, 0.45, 0.6, 0.5)):
            pintor.setBrush(QColor(255, 255, 255, 26))
            pintor.drawRoundedRect(QRectF(mini.left() + 8, mini.top() + 7 + k * 8, (mini.width() - 16) * ancho, 3.2), 1.6, 1.6)
        abre = 0.5 + 0.5 * math.sin(self.tiempo * (3.2 if encima else 1.6))
        marco = mini.adjusted(16 - 6 * abre, 8 - 3 * abre, -16 + 6 * abre, -8 + 3 * abre)
        pintor.setBrush(QColor(255, 255, 255, 30))
        pintor.drawRect(marco)
        lapiz = QPen(QColor(255, 255, 255, 230), 1.1)
        lapiz.setDashPattern([3, 3])
        lapiz.setDashOffset(-self.tiempo * (16 if encima else 7))
        pintor.setPen(lapiz)
        pintor.drawRect(marco)
        esquina = QPen(QColor(255, 255, 255), 2.0)
        esquina.setCapStyle(Qt.RoundCap)
        pintor.setPen(esquina)
        for x, y, dx, dy in ((marco.left(), marco.top(), 1, 1), (marco.right(), marco.top(), -1, 1),
                             (marco.left(), marco.bottom(), 1, -1), (marco.right(), marco.bottom(), -1, -1)):
            pintor.drawLine(QPointF(x, y), QPointF(x + 6 * dx, y))
            pintor.drawLine(QPointF(x, y), QPointF(x, y + 6 * dy))
        # tijera en su esfera + textos (derecha)
        centro_t = QPointF(mini.right() + 26, boton.top() + 19)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 70))
        pintor.drawEllipse(centro_t + QPointF(0, 1.4), 12, 12)
        esfera = QRadialGradient(centro_t + QPointF(-3, -4), 16)
        esfera.setColorAt(0, QColor(255, 255, 255))
        esfera.setColorAt(1, QColor(222, 230, 245))
        pintor.setBrush(esfera)
        pintor.drawEllipse(centro_t, 12, 12)
        pintor.save()
        pintor.translate(centro_t)
        pintor.rotate(math.sin(self.tiempo * 9) * 12 if encima else -20)
        pintar_icono(pintor, "tijera", QPointF(0, 0), 0.72, COLOR_LUZ.darker(150))
        pintor.restore()
        pintor.setFont(QFont(FUENTE_UI, 10, QFont.Bold))
        pintor.setPen(COLOR_SOBRE_LUZ)
        pintor.drawText(QRectF(centro_t.x() + 18, boton.top() + 9, boton.right() - centro_t.x() - 26, 20),
                        Qt.AlignLeft | Qt.AlignVCenter, "Recortar pantalla")
        pintor.setFont(self.fuente_texto)
        pintor.setPen(con_transparencia(COLOR_SOBRE_LUZ, 200))
        pintor.drawText(QRectF(mini.right() + 12, boton.top() + 31, boton.right() - mini.right() - 22, 13),
                        Qt.AlignLeft | Qt.AlignVCenter, "Arrastra sobre lo que quieras")
        pintor.setFont(QFont(FUENTE_UI, 7))
        pintor.setPen(con_transparencia(COLOR_SOBRE_LUZ, 170))
        pintor.drawText(QRectF(mini.right() + 12, boton.top() + 44, boton.right() - mini.right() - 22, 11),
                        Qt.AlignLeft | Qt.AlignVCenter, "Texto · Imagen · PDF")
        pintor.restore()
        if "c_historial" in zonas:                               # chiquito, abajo a la derecha
            caja = zonas["c_historial"]
            encima_h = self.zona_bajo_mouse == "c_historial"
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(con_transparencia(COLOR_LUZ, 60) if encima_h else (QColor(255, 255, 255, 14) if not claro else QColor(0, 0, 0, 12)))
            pintor.drawRoundedRect(caja, caja.height() / 2, caja.height() / 2)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO if encima_h else COLOR_TEXTO_SUAVE)
            pintor.drawText(caja, Qt.AlignCenter, f"Copiado ({len(self.copiados)})  ›")

    def pintar_historial_copiado(self, pintor):
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
        zonas = self.zonas_captura()
        for zona, texto, rojo in (("c_volver", "‹ Volver", False), ("c_borrar", "Borrar", True)):
            caja = zonas[zona]
            encima = self.zona_bajo_mouse == zona
            pintor.setPen(Qt.NoPen)
            pintor.setBrush((con_transparencia(COLOR_ROJO, 60) if rojo else con_transparencia(COLOR_LUZ, 60)) if encima else tenue(14))
            pintor.drawRoundedRect(caja, caja.height() / 2, caja.height() / 2)
            pintor.setFont(self.fuente_texto)
            pintor.setPen((COLOR_ROJO if rojo else COLOR_TEXTO) if encima else COLOR_TEXTO_SUAVE)
            pintor.drawText(caja, Qt.AlignCenter, texto)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(rect_en_pantalla(MARGEN + 70, 34, PANTALLA_ANCHO - MARGEN - 56, 48), Qt.AlignCenter, "COPIADO HACE POCO")
        ahora = time.monotonic()
        for zona, caja in zonas.items():
            if not zona.startswith("c_item_"):
                continue
            copiado = self.copiados[int(zona[7:])]
            encima = self.zona_bajo_mouse == zona
            recien = self.ms_recopiado > 0 and self.recopiado == copiado.get("texto")
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(tenue(26 if encima else 10))
            pintor.drawRoundedRect(caja, 8, 8)
            icono = QRectF(caja.left() + 4, caja.top() + 3, caja.height() - 6, caja.height() - 6)
            if copiado["tipo"] == "imagen":
                pintor.drawImage(icono, copiado["imagen"].scaled(24, 24, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation))
            else:
                pintor.setBrush(con_transparencia(COLOR_LUZ, 120))
                pintor.drawRoundedRect(icono, 3, 3)
            minutos = int((ahora - copiado["hora"]) / 60)
            derecha = "✓ Copiado" if recien else ("Copiar" if encima else ("ahora" if minutos < 1 else f"{minutos} min"))
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_VERDE if recien else (COLOR_LUZ if encima else COLOR_TEXTO_GRIS))
            pintor.drawText(caja.adjusted(0, 0, -8, 0), Qt.AlignVCenter | Qt.AlignRight, derecha)
            ancho = int(caja.width() - icono.width() - 80)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(icono.right() + 7, caja.top(), ancho, caja.height()), Qt.AlignVCenter | Qt.AlignLeft,
                            pintor.fontMetrics().elidedText(" ".join(copiado["texto"].split()), Qt.ElideRight, ancho))
        if len(self.copiados) > self.POR_PAGINA_COPIADOS:
            pintor.setPen(Qt.NoPen)
            for k in range(len(self.copiados) - self.POR_PAGINA_COPIADOS + 1):
                pintor.setBrush(COLOR_LUZ if k == self.desde_copiado else tenue(45))
                pintor.drawEllipse(punto_en_pantalla(PANTALLA_ANCHO - MARGEN + 2, 60 + k * 6), 1.6, 1.6)

    # ---------- Brooh IA (el código está en brooh_ia.py) ----------
    def colores_ia(self):
        """Los colores del estilo actual, para que la ventana de la IA (y la cara de Brooh en ella) combine con Brooh."""
        if ESTILO_ACTUAL == "pastel" and ventana_clara():      # el cuerpo de Brooh: igual que su pantalla
            color = COLORES_PASTEL_DICT[COLOR_PASTEL_ACTUAL]
            cuerpo = (_mezcla((255, 255, 255), color, 0.04), _mezcla((255, 255, 255), color, 0.16))
        elif ventana_clara():
            cuerpo = ((252, 252, 253), (226, 227, 232))
        elif ESTILO_ACTUAL == "formal":
            cuerpo = ((26, 26, 28), (4, 4, 5))
        else:
            cuerpo = ((36, 38, 47), (12, 13, 17))
        return {"claro": ventana_clara(), "acento": QColor(COLOR_LUZ), "fondo": fondo_ventanas(),
                "ojo": QColor(COLOR_OJO), "brillo_ojos": QColor(COLOR_BRILLO_OJOS) if COLOR_BRILLO_OJOS else None,
                "cuerpo": cuerpo}

    def abrir_ia(self, texto=None, escuchar=False):
        """Abre (o cierra) Brooh IA. La primera vez carga brooh_ia.py; si aún no la activaste, sale el asistente.
        escuchar=True: abre y empieza a escuchar el micrófono (el atajo para hablar)."""
        if self.ia is None:
            try:
                import brooh_ia
                self.ia = brooh_ia.BroohIA(self.colores_ia(), FUENTE_UI, self.preparar_atajo_ia, siempre_visible_en_mac,
                                           herramientas=self.herramienta_desde_ia)
            except Exception:
                registro.exception("No pude abrir Brooh IA")
                self.avisar("Brooh IA", "No pude abrirla (mira brooh.log)")
                return
        self.ia.aplicar_colores(self.colores_ia())
        self.ia.abrir(texto, escuchar)

    def herramienta_desde_ia(self, datos):
        """Brooh IA pide usar una herramienta («empieza el modo enfoque de 45 minutos», «toma una captura»)."""
        cual = datos.get("cual")
        if cual == "enfoque":
            if self.sesion is None:
                self.empezar_enfoque(datos.get("nombre") or "Enfoque", int(datos.get("minutos") or 25))
            else:
                self.pantalla, self.anillo_visto = "enfoque", 0.0
                self.ms_mantener_abierto = max(self.ms_mantener_abierto, 3000)
        elif cual == "captura":
            QTimer.singleShot(350, self.iniciar_recorte)       # un momento para que la ventana de la IA no salga en la foto
        elif cual == "pdf":
            if self.ventanilla is not None:
                self.ventanilla.mostrar()
            else:
                self.pantalla = "pdf"
                self.ms_mantener_abierto = max(self.ms_mantener_abierto, 6000)

    def preparar_atajo_ia(self, encender=None):
        """Ctrl + Shift + Espacio abre Brooh IA desde cualquier app (Windows y Mac), y Ctrl + Alt + Espacio
        (Mac: Option + Shift + Espacio) la abre escuchando. Solo si dijiste que sí a Brooh IA: si no, no registra nada."""
        try:
            import brooh_ia
            if encender is None:
                encender = brooh_ia.ia_activada()
            if encender and self.atajo_ia is None:
                self.atajo_ia = brooh_ia.AtajoGlobal(self.abrir_ia, lambda: self.abrir_ia(escuchar=True))
            elif not encender and self.atajo_ia is not None:
                self.atajo_ia.quitar()
                self.atajo_ia = None
        except Exception:
            registro.exception("No pude preparar el atajo de Brooh IA")

    # ---------- botones rápidos junto al mando ----------
    RAPIDOS = [("r_enrollar", "Enrollar a Brooh (solo quedan sus ojitos)"),
               ("r_islas", "Guardar islas"),
               ("r_nomolestar", "No molestar")]

    def zonas_rapidos(self):
        """Los 3 botoncitos, en fila justo debajo del mando (a los lados están las islas)."""
        centro = VENTANA_ANCHO / 2
        return {zona: QRectF(centro - 40 + i * 28, 44, 24, 24) for i, (zona, _) in enumerate(self.RAPIDOS)}

    def nombre_rapido(self, zona):
        if zona == "r_islas":
            return "Mostrar islas" if self.config.get("islas_guardadas") else "Guardar islas (rayitas)"
        if zona == "r_nomolestar":
            return "Quitar No molestar" if self.config.get("no_molestar") else "No molestar (no despierta ni avisa)"
        return dict(self.RAPIDOS).get(zona, "")

    def rect_ceja(self):
        """Enrollado: la cejita de arriba donde se asoman los ojos."""
        return QRectF(VENTANA_ANCHO / 2 - 26, 0, 52, 17)

    def pintar_rapidos(self, pintor, opacidad):
        """Los botoncitos salen de debajo del mando uno tras otro, con un rebotito; al apretarlos se hunden."""
        if self.rapidos < 0.01 or opacidad < 0.01:
            return
        claro = self.config["tema"] == "claro"
        pintor.save()
        for i, (zona, caja) in enumerate(self.zonas_rapidos().items()):
            k = limitar(self.rapidos * 1.5 - i * 0.22)          # uno tras otro
            if k <= 0:
                continue
            rebote = 1 + 0.18 * math.sin(k * math.pi) * (1 - k)  # se pasa un poquito y regresa
            escala = mezclar(0.4, 1.0, suave(k)) * rebote
            apretado = self.mouse_presionado and self.zona_presionada == zona and self.zona_bajo_mouse == zona
            encima = self.zona_bajo_mouse == zona
            activo = (zona == "r_islas" and self.config.get("islas_guardadas")) or \
                     (zona == "r_nomolestar" and self.config.get("no_molestar"))
            centro = caja.center() + QPointF(0, (1 - suave(k)) * -14 + (2 if apretado else 0))
            radio = 12 * escala
            pintor.setOpacity(opacidad * suave(k))
            pintor.setPen(Qt.NoPen)
            if not apretado:                                     # la "base" del botón (como de verdad)
                pintor.setBrush(QColor(0, 0, 0, 70 if not claro else 40))
                pintor.drawEllipse(centro + QPointF(0, 2), radio, radio)
            fondo = QLinearGradient(centro - QPointF(0, radio), centro + QPointF(0, radio))
            fondo.setColorAt(0, COLOR_ISLA_ARRIBA.lighter(112 if encima else 104) if not claro else COLOR_ISLA_ARRIBA)
            fondo.setColorAt(1, QColor(214, 218, 225) if claro else QColor(24, 25, 31))
            pintor.setBrush(fondo)
            pintor.setPen(QPen(COLOR_LUZ, 1.4) if activo else QPen(QColor(255, 255, 255, 18) if not claro else QColor(0, 0, 0, 18), 1))
            pintor.drawEllipse(centro, radio, radio)
            color = COLOR_LUZ if activo else (COLOR_TEXTO if encima else COLOR_TEXTO_SUAVE)
            lapiz = QPen(color, 1.6)
            lapiz.setCapStyle(Qt.RoundCap)
            lapiz.setJoinStyle(Qt.RoundJoin)
            pintor.setPen(lapiz)
            pintor.setBrush(Qt.NoBrush)
            s = escala
            if zona == "r_enrollar":                             # ▴ chevron
                pintor.drawPolyline(QPolygonF([centro + QPointF(-4.5 * s, 2.5 * s), centro + QPointF(0, -2 * s),
                                               centro + QPointF(4.5 * s, 2.5 * s)]))
            elif zona == "r_islas":                              # 3 islitas (o 3 rayitas si están guardadas)
                alto = 1.2 if self.config.get("islas_guardadas") else 4.5
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(color)
                for dx, ancho in ((-5.5, 4), (0, 3), (5.5, 4)):
                    pintor.drawRoundedRect(QRectF(centro.x() + (dx - ancho / 2) * s, centro.y() - 3.5 * s, ancho * s, alto * s * 1.2), 1, 1)
                pintor.setPen(lapiz)
                pintor.drawLine(centro + QPointF(-7 * s, -4.5 * s), centro + QPointF(7 * s, -4.5 * s))
            else:                                                # 🌙 lunita
                luna = QPainterPath()
                luna.addEllipse(centro, 5 * s, 5 * s)
                mordida = QPainterPath()
                mordida.addEllipse(centro + QPointF(2.8 * s, -2.4 * s), 4.3 * s, 4.3 * s)
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(color)
                pintor.drawPath(luna.subtracted(mordida))
        pintor.restore()
        if self.zona_bajo_mouse in dict(self.RAPIDOS) and self.rapidos > 0.8:
            caja = self.zonas_rapidos()[self.zona_bajo_mouse]
            self.pintar_etiqueta(pintor, self.nombre_rapido(self.zona_bajo_mouse), QPointF(caja.center().x(), 82), opacidad)
            pintor.setOpacity(1)

    def pintar_aviso_entregas(self, pintor, sueño):
        """Dormido: una burbujita '!' que late junto al mando si tienes una entrega hoy o atrasada."""
        urgentes = self.entregas_urgentes()
        if not urgentes or self.config.get("no_molestar"):
            return
        atrasada = any(dias_para(t) < 0 for t in urgentes)
        color = COLORES_ENTREGA["atrasada" if atrasada else "hoy"]
        late = 1 + 0.12 * (0.5 + 0.5 * math.sin(self.tiempo * 3))
        centro = QPointF(VENTANA_ANCHO / 2 + 44, 30)
        pintor.save()
        pintor.setOpacity(sueño)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 60))
        pintor.drawEllipse(centro + QPointF(0, 1.2), 6.5 * late, 6.5 * late)
        pintor.setBrush(color)
        pintor.drawEllipse(centro, 6.5 * late, 6.5 * late)
        pintor.setPen(QPen(QColor(30, 20, 10), 1.8, Qt.SolidLine, Qt.RoundCap))
        pintor.drawLine(centro + QPointF(0, -3), centro + QPointF(0, 0.8))
        pintor.drawPoint(centro + QPointF(0, 3.2))
        pintor.restore()

    def pintar_luna_no_molestar(self, pintor, sueño):
        """No molestar: una lunita sobre el mando."""
        pintor.save()
        pintor.setOpacity(sueño * 0.9)
        luna = QPainterPath()
        centro = QPointF(VENTANA_ANCHO / 2 - 36, 9)
        luna.addEllipse(centro, 4, 4)
        mordida = QPainterPath()
        mordida.addEllipse(centro + QPointF(2.2, -2), 3.5, 3.5)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_LUZ)
        pintor.drawPath(luna.subtracted(mordida))
        pintor.restore()

    def pintar_ceja(self, pintor, opacidad, e):
        """Enrollado: una cejita pegada arriba y los ojos de Brooh asomándose (te miran)."""
        caja = self.rect_ceja()
        pintor.save()
        pintor.setOpacity(opacidad * limitar((e - 0.35) / 0.65))
        forma = QPainterPath()
        forma.addRoundedRect(caja.adjusted(0, -10, 0, 0), 10, 10)
        claro = self.config["tema"] == "claro"
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 45 if not claro else 25))
        pintor.drawPath(forma.translated(0, 1.5))
        fondo = QLinearGradient(caja.topLeft(), caja.bottomLeft())
        fondo.setColorAt(0, COLOR_ISLA_ARRIBA)
        fondo.setColorAt(1, QColor(214, 218, 225) if claro else QColor(22, 23, 28))
        pintor.setBrush(fondo)
        pintor.drawPath(forma)
        # los ojos bajan desde adentro (como asomándose) y miran hacia el mouse
        asomo = suave(limitar((e - 0.5) / 0.5))
        encima = self.zona_bajo_mouse == "r_mostrar"
        centro = QPointF(caja.center().x(), mezclar(-4, 8, asomo) + (1 if encima else 0))
        ojos = self.mirada(centro, 0.5)
        pintar_ojos(pintor, centro, 5.5, 7 if encima else 6, self.apertura_ojos_ceja(), ojos)
        pintor.restore()
        if encima:
            self.pintar_etiqueta(pintor, "Toca para mostrar a Brooh", QPointF(caja.center().x(), caja.bottom() + 14), opacidad)
            pintor.setOpacity(1)

    def pintar_rodillo(self, pintor, opacidad, e):
        """Mientras Brooh se enrolla (o desenrolla): un rodillo con brillo de cilindro en la orilla de abajo,
        como el de una persiana. Va de lado a lado de lo que se está enrollando."""
        izquierda = VENTANA_ANCHO / 2 - TRAPECIO_ARRIBA / 2
        derecha = VENTANA_ANCHO / 2 + TRAPECIO_ARRIBA / 2
        if self.mini > 0.05:
            izquierda = min(izquierda, self.rect_isla_dormido().left())
        if self.vis_iniciar > 0.05:
            izquierda = min(izquierda, self.rect_isla_iniciar().left())
        for visible, rect in ((self.vis_hoy, self.rect_isla_hoy), (self.vis_rend, self.rect_isla_rend),
                              (self.vis_enf, self.rect_isla_enf)):
            if visible > 0.05:
                derecha = max(derecha, rect().right())
                izquierda = min(izquierda, rect().left())
        y = 46 * (1 - e)                                   # la orilla de abajo va subiendo
        alto = 8
        rodillo = QRectF(izquierda + 6, y - alto / 2, derecha - izquierda - 12, alto)
        claro = self.config["tema"] == "claro"
        brillo = QLinearGradient(rodillo.topLeft(), rodillo.bottomLeft())   # luz arriba, sombra abajo = cilindro
        brillo.setColorAt(0.0, QColor(150, 155, 168) if claro else QColor(70, 73, 86))
        brillo.setColorAt(0.35, QColor(250, 251, 253) if claro else QColor(120, 125, 142))
        brillo.setColorAt(1.0, QColor(170, 175, 186) if claro else QColor(24, 25, 30))
        pintor.save()
        pintor.setOpacity(opacidad * math.sin(math.pi * e) ** 0.6)   # aparece al empezar y se va al terminar
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 50))
        pintor.drawRoundedRect(rodillo.translated(0, 2), alto / 2, alto / 2)
        pintor.setBrush(brillo)
        pintor.drawRoundedRect(rodillo, alto / 2, alto / 2)
        pintor.restore()

    def apertura_ojos_ceja(self):
        """Enrollado también parpadea de vez en cuando (sigue vivo ahí arriba)."""
        fase = (self.tiempo % 4.2) / 4.2
        return 0.15 if fase > 0.965 else 1.0

    def plegado(self, orden):
        """Cuánto está enrollada la isla número 'orden' (0 música, 1 Hoy, 2 Rendimiento, 3 enfoque): van en cascada.
        Puede ser un poquito negativo (al bajar se estira y rebota)."""
        g = self.guardado
        if g <= 0:
            return g
        return limitar(g * 1.45 - orden * 0.15)

    def enrollar_isla(self, pintor, orden):
        """Aplica el enrollado vertical (desde arriba) antes de dibujar una isla."""
        g = self.plegado(orden)
        if abs(g) > 0.001:
            pintor.scale(1, max(0.0, 1 - g))

    def rects_rayitas(self):
        """Dónde van las rayitas (una por cada isla prendida) cuando las islas están guardadas."""
        rayitas = []
        if self.config["musica"] and self.al_ritmo() and self.musica.get("hay") and self.musica.get("sonando"):
            isla = self.rect_isla_dormido()
            rayitas.append(("musica", QRectF(isla.left() + 30, 0, isla.width() - 30, 6)))
        elif self.isla_iniciar_visible():
            isla = self.rect_isla_iniciar()
            rayitas.append(("musica", QRectF(isla.left() + 30, 0, isla.width() - 30, 6)))
        hoy = VENTANA_ANCHO / 2 + TRAPECIO_ARRIBA / 2 + 8
        if self.config["hoy"]:
            rayitas.append(("hoy", QRectF(hoy, 0, self.ancho_isla("hoy"), 6)))
            hoy += self.ancho_isla("hoy") + 8
        if self.config["rendimiento"]:
            rayitas.append(("rend", QRectF(hoy, 0, self.ancho_isla("rend"), 6)))
            hoy += self.ancho_isla("rend") + 8
        if self.sesion is not None:                    # la isla de enfoque también se guarda en una rayita
            if self.config.get("lado_enfoque", "izquierda") == "derecha":
                rayitas.append(("enfoque", QRectF(hoy, 0, self.ancho_isla("enf"), 6)))
            else:
                derecha = VENTANA_ANCHO / 2 - TRAPECIO_ARRIBA / 2 - 8 - (204 if rayitas and rayitas[0][0] == "musica" else 0)
                rayitas.append(("enfoque", QRectF(derecha - self.ancho_isla("enf"), 0, self.ancho_isla("enf"), 6)))
        return rayitas

    def pintar_rayitas(self, pintor, sueño):
        """Las islas guardadas: rayitas finas pegadas arriba, con una lucecita del color de cada isla."""
        k = suave(self.rayitas) * sueño
        if k < 0.01:
            return
        claro = self.config["tema"] == "claro"
        r = self.rendimiento
        carga = max(r.get("cpu") or 0, r.get("ram") or 0)
        colores = {"musica": self.color_portada or COLOR_LUZ, "hoy": QColor(79, 179, 230),
                   "rend": QColor(76, 196, 106) if carga < 70 else QColor(240, 190, 70) if carga < 90 else QColor(235, 90, 80),
                   "enfoque": acento_de_luz(franja(self.sesion.luz)) if self.sesion is not None else COLOR_LUZ}
        pintor.save()
        pintor.setOpacity(k)
        for nombre, caja in self.rects_rayitas():
            ancho = caja.width() * mezclar(0.4, 1.0, k)               # salen estirándose desde su centro
            caja = QRectF(caja.center().x() - ancho / 2, caja.top(), ancho, caja.height())
            forma = QPainterPath()
            forma.addRoundedRect(caja.adjusted(0, -6, 0, 0), 5, 5)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(0, 0, 0, 30))
            pintor.drawPath(forma.translated(0, 1))
            pintor.setBrush(QColor(225, 228, 234) if claro else QColor(26, 27, 33))
            pintor.drawPath(forma)
            luz = colores[nombre]
            if nombre == "musica":                                     # la lucecita late con la canción
                luz = QColor(luz)
                luz.setAlphaF(0.55 + 0.45 * self.golpe)
            pintor.setBrush(luz)
            pintor.drawRoundedRect(QRectF(caja.center().x() - 9, caja.bottom() - 3, 18, 2), 1, 1)
        pintor.restore()

    def isla_dormido_visible(self, mouse):
        """Dormido 'Al ritmo': la isla de música sale mientras suena (y unos segundos después de pausar,
        o mientras tengas el mouse encima, para que puedas darle play otra vez)."""
        if not (self.config["musica"] and self.al_ritmo() and self.musica.get("hay")):
            return False
        encima = self.mini > 0.5 and self.rect_isla_dormido().translated(self.x(), self.y()).contains(QPointF(mouse))
        return bool(self.musica.get("sonando") or time.monotonic() - self.ultima_vez_sonando < 8 or encima)

    def rect_isla_dormido(self):
        """La isla de música de Brooh dormido, a la izquierda del mando (con un espacito entre los dos).
        Compacta: 196 x 42 (portada, canción, ecualizador). Extendida: 312 x 170 (todo para controlarla)."""
        k = suave(self.extension)
        ancho, alto = mezclar(self.ancho_isla("musica"), 312, k), mezclar(self.alto_isla("musica"), 170, k)
        derecha = VENTANA_ANCHO / 2 - TRAPECIO_ARRIBA / 2 - 8 - self.empuje_islas()
        return QRectF(derecha - ancho, 0, ancho, alto)

    def zonas_isla_dormido(self):
        isla = self.rect_isla_dormido()
        if self.extension < 0.05 and self.vista("musica") == "mucho" and self.alto_isla("musica") > 58:
            zonas = dict(self.botones_mucho_musica(isla))
            zonas["isla_abrir"] = isla
            return zonas
        if self.extension < 0.95:
            return {"isla_abrir": isla} if self.extension < 0.05 else {}
        zonas = {"mus_app": QRectF(isla.left() + 14, isla.top() + 12, isla.width() - 76, 62),   # la canción: abre Spotify
                 "isla_cerrar": QRectF(isla.left(), isla.top(), isla.width(), 76)}   # tocar arriba la encoge
        if self.musica.get("duracion", 0.0) > 0:                                     # la barra: adelantar/atrasar
            zonas["mus_progreso"] = QRectF(isla.left() + 50, isla.top() + 84, isla.width() - 100, 20)
        centro_y = isla.top() + 132
        zonas["mus_ant"] = QRectF(isla.left() + 18, centro_y - 15, 30, 30)
        zonas["mus_pausa"] = QRectF(isla.left() + 56, centro_y - 19, 38, 38)
        zonas["mus_sig"] = QRectF(isla.left() + 102, centro_y - 15, 30, 30)
        zonas["mus_mute"] = QRectF(isla.right() - 118, centro_y - 11, 22, 22)
        riel = QRectF(isla.right() - 92, centro_y - 8, 74, 16)
        if self.volumen.disponible:
            zonas["mus_vol"] = riel
        else:
            zonas["mus_vol_menos"] = QRectF(riel.left(), riel.top(), riel.width() / 2, riel.height())
            zonas["mus_vol_mas"] = QRectF(riel.center().x(), riel.top(), riel.width() / 2, riel.height())
        return zonas

    def brinco(self):
        """'Al ritmo': cuánto suben los ojos ahorita (en píxeles)."""
        if not (self.al_ritmo() and self.musica_sonando()):
            return 0.0
        return -4.0 * self.golpe

    def musica_visible(self):
        """Despierto: el panel se queda un rato aunque pauses (para que puedas darle play otra vez)."""
        reciente = time.monotonic() - self.ultima_vez_sonando < 120
        return bool(self.config["musica"] and self.musica.get("hay") and (self.musica.get("sonando") or reciente))

    def centro_ojos_inicio(self):
        """Los ojos en la pantalla de inicio: en medio, o a la izquierda si está el panel de música o el tablero.
        'Al ritmo': con música se van a la derecha (la música va a la izquierda) y brincan con ella."""
        y = (CONTENIDO_Y + BARRA_Y - 18) / 2 + 2
        if self.al_ritmo() and self.panel_musica >= self.panel_tablero:
            k = suave(self.panel_musica)
            return punto_en_pantalla(mezclar(PANTALLA_ANCHO / 2, 279, k), mezclar(y, 58, k) + self.brinco())
        x = mezclar(PANTALLA_ANCHO / 2, 82, suave(max(self.panel_musica, self.panel_tablero)))
        return punto_en_pantalla(x, y)

    def rect_musica_ritmo(self):
        """Despierto 'Al ritmo': la tarjeta de música (izquierda) + la barra de volumen (derecha)."""
        return rect_en_pantalla(10, 10, PANTALLA_ANCHO - 8, 108)

    def rect_tarjeta_musica(self):
        return rect_en_pantalla(12, 12, 226, 106)

    def rect_panel_musica(self):
        return rect_en_pantalla(150, CONTENIDO_Y, PANTALLA_ANCHO - 12, BARRA_Y - 22)

    def alas_musica(self):
        """Los rectángulos de las alitas de Brooh dormido (completas): izquierda y derecha."""
        centro = VENTANA_ANCHO / 2
        return (QRectF(centro - TRAPECIO_ARRIBA / 2 - 128 + 6, 0, 128, 28),
                QRectF(centro + TRAPECIO_ARRIBA / 2 - 6, 0, 62, 28))

    def mouse_sobre_alas(self, punto):
        if self.alas < 0.3:
            return False
        return any(ala.translated(self.x(), self.y()).contains(QPointF(punto)) for ala in self.alas_musica())

    def zonas_musica(self):
        if self.al_ritmo():
            tarjeta = self.rect_tarjeta_musica()
            x = tarjeta.left() + 82
            zonas = {"mus_ant": QRectF(x - 2, tarjeta.top() + 46, 24, 24),
                     "mus_pausa": QRectF(x + 26, tarjeta.top() + 44, 28, 28),
                     "mus_sig": QRectF(x + 58, tarjeta.top() + 46, 24, 24),
                     "mus_app": QRectF(tarjeta.left() + 6, tarjeta.top() + 6, 66, 66),          # la portada
                     "mus_app_t": QRectF(x - 6, tarjeta.top() + 6, tarjeta.right() - x + 2, 36)}   # la canción
            if self.musica.get("duracion", 0.0) > 0:
                zonas["mus_progreso"] = QRectF(tarjeta.left() + 4, tarjeta.bottom() - 26, tarjeta.width() - 6, 14)
            return zonas                                            # (el volumen está en la isla de música)
        caja = self.rect_panel_musica()
        arte_derecha = caja.left() + 52
        zonas = {nombre: QRectF(arte_derecha + 4 + k * 30, caja.top() + 33, 26, 22)
                 for k, nombre in enumerate(("mus_ant", "mus_pausa", "mus_sig"))}
        zonas["mus_app"] = QRectF(caja.left() + 8, caja.top() + 8, 40, 40)
        zonas["mus_app_t"] = QRectF(arte_derecha, caja.top() + 6, caja.width() - 60, 26)
        if self.musica.get("duracion", 0.0) > 0:
            zonas["mus_progreso"] = QRectF(caja.left() + 8, caja.top() + 55, caja.width() - 16, 12)
        fila = caja.top() + 78
        zonas["mus_mute"] = QRectF(caja.left() + 6, fila - 10, 22, 20)
        if self.volumen.disponible:
            zonas["mus_vol"] = QRectF(caja.left() + 32, fila - 8, caja.width() - 44, 16)
        else:
            zonas["mus_vol_menos"] = QRectF(caja.left() + 34, fila - 10, 24, 20)
            zonas["mus_vol_mas"] = QRectF(caja.left() + 62, fila - 10, 24, 20)
        return zonas

    def poner_volumen_desde(self, punto):
        zonas = self.zonas_isla_dormido() if self.apertura < 0.5 else self.zonas_musica()
        barra = zonas.get("mus_vol")
        if barra is None:
            return
        if barra.height() > barra.width():           # barra parada: arriba = más fuerte
            self.nivel_volumen = limitar((barra.bottom() - punto.y()) / barra.height())
        else:
            self.nivel_volumen = limitar((punto.x() - barra.left()) / barra.width())
        self.silenciado = False
        self.volumen.poner(self.musica.get("app", ""), self.nivel_volumen)

    def cambiar_volumen(self, cuanto):
        if self.volumen.disponible:
            actual = self.nivel_volumen if self.nivel_volumen is not None else 0.5
            self.nivel_volumen = limitar(actual + cuanto)
            self.silenciado = False
            self.volumen.poner(self.musica.get("app", ""), self.nivel_volumen)
        else:
            VolumenMusica.tecla("mas" if cuanto > 0 else "menos")

    def wheelEvent(self, evento):
        """La rueda del mouse encima del panel de música sube o baja el volumen (y en Tareas, baja la lista)."""
        if self.pantalla == "enfoque" and self.sesion is None and self.apertura > 0.9:
            self.accion_enfoque("e_mas" if evento.angleDelta().y() > 0 else "e_menos")
            self.sonar("tic")
            return
        if self.pantalla == "captura" and self.apertura > 0.9 and getattr(self, "ver_historial", False):
            self.desde_copiado = int(limitar(self.desde_copiado + (1 if evento.angleDelta().y() < 0 else -1),
                                             0, max(0, len(self.copiados) - self.POR_PAGINA_COPIADOS)))
            return
        if self.pantalla == "tareas" and self.apertura > 0.9 and self.modo_tarea is None:
            self.desde_tarea += 1 if evento.angleDelta().y() < 0 else -1
            return
        if self.apertura < 0.05 and self.mini > 0.9 and self.rect_isla_dormido().contains(evento.position()):
            self.ms_volumen_abierto = 2500                 # dormido: la rueda sobre la isla también
            self.cambiar_volumen(0.05 if evento.angleDelta().y() > 0 else -0.05)
            return
        caja = self.rect_musica_ritmo() if self.al_ritmo() else self.rect_panel_musica()
        if self.pantalla == "inicio" and self.panel_musica > 0.5 and caja.contains(evento.position()):
            self.ms_volumen_abierto = 2500
            self.cambiar_volumen(0.05 if evento.angleDelta().y() > 0 else -0.05)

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
            if self.cierre_enfoque is not None:          # terminó una sesión: "¿en qué te quedaste?"
                self.pantalla = "enfoque_fin"
                self.campo_enfoque.clear()
                tema = self.enfoque["temas"].get(self.cierre_enfoque["clave"], {})
                self.campo_enfoque.setText(tema.get("quedaste", ""))
                self.campo_enfoque.selectAll()
                self.campo_enfoque.setPlaceholderText("¿En qué te quedaste? (te lo recuerdo la próxima vez)")
                self.ms_mantener_abierto = 4000
                QTimer.singleShot(400, self.enfocar_campo)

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

        self.fuente = QFont(FUENTE_UI, 9)
        self.fuente_chica = QFont(FUENTE_UI, 8)
        self.fuente_negrita = QFont(FUENTE_UI, 9, QFont.DemiBold)
        self.fuente_etiqueta = QFont(FUENTE_UI, 7, QFont.Bold)
        self.fuente_titulo = QFont(FUENTE_UI, 12, QFont.Bold)
        self.fuente_grande = QFont(FUENTE_UI, 11)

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
        # Siempre empieza en "lectura" (como un lector de PDF): la hoja completa, una debajo de otra.
        # "Hojas" (ver todas de un vistazo) sigue a un clic.
        self.vista, self.zooms["lectura"] = "lectura", ZOOM_TODA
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

        # Los ojos de Brooh: empiezan grandes en el centro y se van al encabezado (y bailan con tu música)
        self.brooh.actualizar_golpe()
        centro_ojos += QPointF(0, self.brooh.brinco() * mezclar(1.0, 0.5, k))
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
            pintor.drawText(rect.adjusted(0, 0, 0, -rect.height() * 0.3), Qt.AlignCenter, "Firma aquí con el mouse")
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
RITMOS = {"clasico": (25, 5), "largo": (50, 10), "cinco": (5, 1)}   # minutos de enfoque y de descanso ("cinco" = Solo 5 minutos)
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


# ---------- Captura inteligente ----------
CARPETA_CAPTURAS = CARPETA_DATOS / "capturas"


def modulos_ocr():
    """El lector de texto de Windows (OCR). Viene con Windows 10/11; Python lo usa con winrt."""
    import importlib
    for paquete in ("winrt", "winsdk"):
        try:
            return (importlib.import_module(f"{paquete}.windows.media.ocr"),
                    importlib.import_module(f"{paquete}.windows.graphics.imaging"),
                    importlib.import_module(f"{paquete}.windows.storage"))
        except ImportError:
            continue
    return None


class LectorTexto(QThread):
    """Lee el texto de una imagen con el OCR de Windows (sin internet). En segundo plano."""
    listo = Signal(str, str)                      # (texto, error)

    def __init__(self, ruta):
        super().__init__()
        self.ruta = ruta

    async def leer(self):
        modulos = modulos_ocr()
        if modulos is None:
            raise RuntimeError("Falta el complemento para leer texto (abre Brooh con probar.bat)")
        ocr, imagenes, almacen = modulos
        archivo = await almacen.StorageFile.get_file_from_path_async(str(self.ruta))
        flujo = await archivo.open_async(almacen.FileAccessMode.READ)
        decodificador = await imagenes.BitmapDecoder.create_async(flujo)
        mapa = await decodificador.get_software_bitmap_async()
        motor = ocr.OcrEngine.try_create_from_user_profile_languages()
        if motor is None:
            raise RuntimeError("Tu Windows no tiene un idioma instalado para leer texto")
        resultado = await motor.recognize_async(mapa)
        return "\n".join(linea.text for linea in resultado.lines)

    def leer_mac(self):
        """Mac: el lector de texto de Apple (Vision), el mismo que usa Fotos. Sin internet."""
        try:
            import Quartz
            import Vision
            from Foundation import NSURL
        except ImportError:
            raise RuntimeError("Falta el complemento de Apple para leer texto")
        fuente = Quartz.CGImageSourceCreateWithURL(NSURL.fileURLWithPath_(str(self.ruta)), None)
        imagen = Quartz.CGImageSourceCreateImageAtIndex(fuente, 0, None)
        pedido = Vision.VNRecognizeTextRequest.alloc().init()
        pedido.setRecognitionLevel_(0)                     # 0 = preciso
        pedido.setUsesLanguageCorrection_(True)
        try:
            pedido.setRecognitionLanguages_(["es-ES", "en-US"])
        except Exception:
            pass
        manejador = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(imagen, None)
        manejador.performRequests_error_([pedido], None)
        return "\n".join(str(linea.topCandidates_(1)[0].string()) for linea in (pedido.results() or []))

    def run(self):
        if ES_MAC:
            try:
                self.listo.emit(self.leer_mac(), "")
            except Exception as error:
                registro.info("OCR Mac: %s", error)
                self.listo.emit("", str(error))
            return
        try:
            import asyncio
            self.listo.emit(asyncio.run(self.leer()), "")
        except Exception as error:
            registro.info("OCR: %s", error)
            self.listo.emit("", str(error))


class RecorteDePantalla(QWidget):
    """Captura inteligente: la pantalla se congela, arrastras un rectángulo y eliges qué hacer con él."""
    ACCIONES = [("texto", "Copiar texto"), ("imagen", "Copiar imagen"), ("guardar", "Guardar"),
                ("pdf", "Llevar a PDF"), ("cerrar", "✕")]

    def __init__(self, brooh, foto, geometria):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.brooh, self.foto = brooh, foto
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setGeometry(geometria)
        self.setMouseTracking(True)
        self.setCursor(Qt.CrossCursor)
        self.inicio = None
        self.seleccion = QRect()
        self.paso = "eligiendo"                   # eligiendo -> acciones -> mensaje
        self.mensaje = ""
        self.encima = None
        self.lector = None
        self.fuente = QFont(FUENTE_UI, 9, QFont.DemiBold)
        self.fuente_chica = QFont(FUENTE_UI, 8)
        self.volver_brooh = True                  # al cerrar: ¿Brooh regresa? (no si te vas a la ventanilla)

    # --- qué se recortó ---
    def imagen_recortada(self):
        escala = self.foto.devicePixelRatio()
        r = self.seleccion
        return self.foto.copy(QRect(int(r.x() * escala), int(r.y() * escala),
                                    int(r.width() * escala), int(r.height() * escala))).toImage()

    def rects_acciones(self):
        """La barrita de acciones debajo del recorte (o arriba si no cabe)."""
        metricas = QFontMetricsF(self.fuente)
        anchos = [metricas.horizontalAdvance(t) + 22 for _, t in self.ACCIONES]
        total = sum(anchos) + 6 * (len(anchos) - 1) + 12
        x = limitar(self.seleccion.center().x() - total / 2, 8, self.width() - total - 8)
        y = self.seleccion.bottom() + 12 if self.seleccion.bottom() + 52 < self.height() else self.seleccion.top() - 46
        rects, x = {}, x + 6
        for (clave, _), ancho in zip(self.ACCIONES, anchos):
            rects[clave] = QRectF(x, y + 6, ancho, 26)
            x += ancho + 6
        return rects, QRectF(rects["texto"].left() - 6, y, total, 38)

    # --- mouse y teclado ---
    def keyPressEvent(self, evento):
        if evento.key() == Qt.Key_Escape:
            self.close()

    def mousePressEvent(self, evento):
        if evento.button() != Qt.LeftButton or self.paso == "mensaje":
            return
        if self.paso == "acciones":
            rects, _ = self.rects_acciones()
            for clave, caja in rects.items():
                if caja.contains(evento.position()):
                    self.hacer(clave)
                    return
        self.paso, self.inicio = "eligiendo", evento.position().toPoint()
        self.seleccion = QRect(self.inicio, self.inicio)
        self.update()

    def mouseMoveEvent(self, evento):
        if self.inicio is not None and self.paso == "eligiendo":
            self.seleccion = QRect(self.inicio, evento.position().toPoint()).normalized()
        elif self.paso == "acciones":
            rects, _ = self.rects_acciones()
            self.encima = next((c for c, caja in rects.items() if caja.contains(evento.position())), None)
            self.setCursor(Qt.PointingHandCursor if self.encima else Qt.CrossCursor)
        self.update()

    def mouseReleaseEvent(self, evento):
        if self.inicio is None or self.paso != "eligiendo":
            return
        self.inicio = None
        if self.seleccion.width() > 6 and self.seleccion.height() > 6:
            self.paso = "acciones"
        else:
            self.seleccion = QRect()
        self.update()

    # --- acciones ---
    def avisar(self, texto, cerrar_en=1100):
        self.paso, self.mensaje = "mensaje", texto
        self.update()
        if cerrar_en:
            QTimer.singleShot(cerrar_en, self.close)

    def guardar_png(self, carpeta, nombre=None):
        carpeta.mkdir(parents=True, exist_ok=True)
        ruta = carpeta / (nombre or f"Captura {datetime.now():%Y-%m-%d %H-%M-%S}.png")
        self.imagen_recortada().save(str(ruta))
        return ruta

    def hacer(self, clave):
        portapapeles = QGuiApplication.clipboard()
        if clave == "cerrar":
            self.close()
        elif clave == "imagen":
            portapapeles.setImage(self.imagen_recortada())
            self.avisar("¡Imagen copiada!  Pégala con Ctrl + V")
        elif clave == "guardar":
            carpeta = Path(QStandardPaths.writableLocation(QStandardPaths.PicturesLocation)) / "Brooh"
            ruta = self.guardar_png(carpeta)
            registro.info("Captura guardada: %s", ruta)
            self.avisar("Guardada en Imágenes › Brooh", 1500)
        elif clave == "pdf":
            ruta = self.guardar_png(CARPETA_CAPTURAS)
            self.volver_brooh = False
            self.close()
            QTimer.singleShot(150, lambda: self.brooh.agregar_archivos([ruta]))   # la ventanilla la convierte
            return
        elif clave == "texto":
            imagen = self.imagen_recortada()
            if imagen.width() < 700:              # textos chiquitos se leen mejor más grandes
                imagen = imagen.scaledToWidth(imagen.width() * 2, Qt.SmoothTransformation)
            CARPETA_CAPTURAS.mkdir(parents=True, exist_ok=True)
            ruta = CARPETA_CAPTURAS / "para_leer.png"
            imagen.save(str(ruta))
            self.avisar("Leyendo el texto…", 0)
            self.lector = LectorTexto(ruta)
            _HILOS_VIVOS.append(self.lector)
            self.lector.listo.connect(self.al_leer)
            self.lector.start()

    def al_leer(self, texto, error):
        if error or not texto.strip():
            self.avisar(error or "No encontré texto en ese recorte", 2200)
            return
        QGuiApplication.clipboard().setText(texto)
        lineas = len(texto.splitlines())
        self.avisar(f"¡Texto copiado!  {lineas} {'línea' if lineas == 1 else 'líneas'} · pégalo con Ctrl + V", 1500)

    def closeEvent(self, evento):
        self.brooh.recorte = None
        if self.volver_brooh:
            self.brooh.reaparecer()
        super().closeEvent(evento)

    # --- dibujo ---
    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        pintor.drawPixmap(self.rect(), self.foto)
        sombra = QPainterPath()
        sombra.addRect(QRectF(self.rect()))
        if not self.seleccion.isNull():
            hueco = QPainterPath()
            hueco.addRoundedRect(QRectF(self.seleccion), 4, 4)
            sombra = sombra.subtracted(hueco)
        pintor.fillPath(sombra, QColor(8, 10, 18, 150))
        if not self.seleccion.isNull():
            pintor.setPen(QPen(COLOR_LUZ, 2))
            pintor.setBrush(Qt.NoBrush)
            pintor.drawRoundedRect(QRectF(self.seleccion), 4, 4)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(255, 255, 255))
            for esquina in (self.seleccion.topLeft(), self.seleccion.topRight(), self.seleccion.bottomLeft(), self.seleccion.bottomRight()):
                pintor.drawEllipse(QPointF(esquina), 4, 4)
            medida = f"{self.seleccion.width()} × {self.seleccion.height()}"
            self.pastilla(pintor, medida, QPointF(self.seleccion.left() + 40, max(14, self.seleccion.top() - 14)), self.fuente_chica)
        if self.paso == "eligiendo" and self.seleccion.isNull():
            self.pastilla(pintor, "Arrastra para recortar  ·  Esc para salir", QPointF(self.width() / 2, 40), self.fuente)
        elif self.paso == "acciones":
            rects, fondo = self.rects_acciones()
            pintor.setPen(QPen(QColor(255, 255, 255, 20), 1))
            pintor.setBrush(QColor(22, 23, 29, 240))
            pintor.drawRoundedRect(fondo, 19, 19)
            for clave, texto in self.ACCIONES:
                caja = rects[clave]
                principal = clave == "texto"
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_LUZ if principal else (QColor(255, 255, 255, 34) if self.encima == clave else QColor(255, 255, 255, 12)))
                pintor.drawRoundedRect(caja, 13, 13)
                pintor.setFont(self.fuente)
                pintor.setPen(QColor(10, 14, 24) if principal else QColor(235, 238, 245))
                pintor.drawText(caja, Qt.AlignCenter, texto)
        elif self.paso == "mensaje":
            centro = QPointF(self.seleccion.center()) if not self.seleccion.isNull() else QPointF(self.width() / 2, 60)
            self.pastilla(pintor, self.mensaje, centro, self.fuente, grande=True)
        pintor.end()

    def pastilla(self, pintor, texto, centro, fuente, grande=False):
        pintor.setFont(fuente)
        ancho = QFontMetricsF(fuente).horizontalAdvance(texto) + (36 if grande else 22)
        alto = 34 if grande else 24
        caja = QRectF(centro.x() - ancho / 2, centro.y() - alto / 2, ancho, alto)
        pintor.setPen(QPen(QColor(255, 255, 255, 22), 1))
        pintor.setBrush(QColor(22, 23, 29, 235))
        pintor.drawRoundedRect(caja, alto / 2, alto / 2)
        pintor.setPen(QColor(235, 238, 245))
        pintor.drawText(caja, Qt.AlignCenter, texto)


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


APPS_DE_MUSICA = {        # parte del nombre de la app en Windows -> parte del nombre de su programa (para el volumen)
    "spotify": "spotify", "zunemusic": "media.player", "applemusic": "applemusic", "itunes": "itunes",
    "amazonmusic": "amazon music", "deezer": "deezer", "tidal": "tidal", "musicbee": "musicbee",
    "aimp": "aimp", "foobar": "foobar", "winamp": "winamp", "qobuz": "qobuz",
}


# ---------- Tareas y entregas ----------
ARCHIVO_TAREAS = CARPETA_DATOS / "tareas.json"
FILAS_TAREAS = 3                         # cuántas tareas caben en la pantalla de Brooh (la rueda baja a las demás)
ARCHIVO_METAS = CARPETA_DATOS / "metas.json"          # tus metas / materias / proyectos (con su color)
ARCHIVO_PROGRESO = CARPETA_DATOS / "progreso.json"    # minutos de enfoque y tareas hechas por día (racha y nivel)
COLORES_METAS = [QColor(79, 179, 230), QColor(240, 150, 90), QColor(110, 200, 120), QColor(190, 120, 230),
                 QColor(240, 200, 80), QColor(240, 110, 140), QColor(90, 205, 195), QColor(165, 165, 180)]
XP_POR_NIVEL = 300                                    # 1 minuto de enfoque = 1 punto; 1 tarea hecha = 10


ARCHIVO_ENFOQUE = CARPETA_DATOS / "enfoque.json"     # memoria del modo enfoque: temas y sesiones
CHIPS_DURACION = [(5, "5 min"), (30, "30 min"), (60, "1 hora"), (120, "2 horas")]
MINUTOS_RAPIDOS = [25, 45, 60]                        # los 3 tiempos de un toque en la pantalla de enfoque
PASOS_MINUTOS = [5, 10, 15, 20, 25, 30, 40, 45, 50, 60, 75, 90, 105, 120, 150, 180]
MINUTOS_ENTRE_PAUSAS = 15                             # cada cuánto Brooh te cuida (respirar, agua, estirarte)
PAUSAS_CUIDADO = ["Respira hondo 3 veces conmigo", "Toma un poco de agua", "Levántate y estírate un momento"]
DISTRACCIONES = ("youtube", "tiktok", "instagram", "netflix", "twitch", "facebook", "reddit", "prime video",
                 "disney+", "twitter")                # si pasas 30 s aquí, Brooh pregunta si sigues con lo tuyo


# La luz del modo enfoque según la hora: (clave, nombre, desde hh, mm, símbolo, color de la viñeta,
#  intensidad (0-1 en las esquinas), temperatura, acento del anillo, calidez de Brooh 0-1)
FRANJAS = [
    ("madrugada", "Madrugada", 0, 0, "", "#A8603E", 0.24, "2200 K", "#D69A78", 0.40),
    ("manana", "Mañana", 6, 0, "", "#5B9BE0", 0.50, "6000 K", "#7DB6FF", 0.00),
    ("tarde", "Tarde", 12, 0, "", "#4C9FB8", 0.44, "5000 K", "#6CC7CF", 0.05),
    ("atardecer", "Atardecer", 17, 30, "", "#E0965E", 0.40, "4000 K", "#F2AE76", 0.15),
    ("noche", "Noche", 20, 0, "", "#C47A48", 0.32, "3000 K", "#E8A97A", 0.28),
]
INTENSIDADES = [("suave", "Suave", 0.6), ("media", "Media", 1.0), ("fuerte", "Fuerte", 1.35)]


def franja(clave=None):
    """La franja de luz por su clave, o la que toca ahora según el reloj de Windows."""
    if clave:
        for f in FRANJAS:
            if f[0] == clave:
                return f
    ahora = QTime.currentTime()
    minutos = ahora.hour() * 60 + ahora.minute()
    actual = FRANJAS[0]
    for f in FRANJAS:
        if f[2] * 60 + f[3] <= minutos:
            actual = f
    return actual


def mezclar_color(a, b, cuanto):
    return QColor(int(mezclar(a.red(), b.red(), cuanto)), int(mezclar(a.green(), b.green(), cuanto)),
                  int(mezclar(a.blue(), b.blue(), cuanto)), int(mezclar(a.alpha(), b.alpha(), cuanto)))


def aplicar_calidez(tema, calidez):
    """De noche, la luz de Brooh se vuelve más cálida (menos azul): ojos, su brillo y las z."""
    if tema != "oscuro" or calidez <= 0:
        return
    for nombre, calido in (("OJO", QColor(255, 232, 205)), ("BRILLO_OJOS", QColor(255, 176, 120)), ("Z", QColor(250, 228, 200))):
        actual = globals()["COLOR_" + nombre]
        if actual is not None:
            globals()["COLOR_" + nombre] = mezclar_color(actual, calido, calidez)


class SesionEnfoque:
    """Una sesión del modo enfoque: tema, reloj, pausas del cuerpo, distracciones y la luz que se usa."""

    def __init__(self, tema, clave, minutos, luz):
        self.tema, self.clave, self.minutos = tema, clave, minutos
        self.duracion = minutos * 60
        self.fin = time.monotonic() + self.duracion
        self.pausa = None                                   # en pausa: los segundos que faltaban
        self.proxima_pausa, self.indice_pausa = MINUTOS_ENTRE_PAUSAS * 60, 0
        self.ms_mirar, self.distraido_desde, self.ultima_distraccion = 0, None, -1e9
        self.hay_completa = False
        self.aviso = None                      # la advertencia activa: {ventana, titulo, programa, sitio, hasta}
        self.permitidos = set()                # lo que dijiste que es para estudiar (sitio o video)
        self.ultimo_aviso = {}                 # sitio -> cuándo avisé (si regresas pronto, el aviso es corto)
        self.cerradas = 0                      # cuántas distracciones cerró Brooh en esta sesión
        self.luz, self.luz_anterior, self.mezcla = luz, luz, 1.0   # la luz no cambia a media sesión (solo en pausas)
        self.focos, self.foco = [], 0.0

    def restante(self):
        return self.pausa if self.pausa is not None else max(0.0, self.fin - time.monotonic())

    def hecho(self):
        return self.duracion - self.restante()

    def minutos_hechos(self):
        return int(round(self.hecho() / 60))

    def alternar_pausa(self):
        if self.pausa is None:
            self.pausa = self.restante()
        else:
            self.fin, self.pausa = time.monotonic() + self.pausa, None

    def sumar(self, minutos):
        self.duracion += minutos * 60
        if self.pausa is not None:
            self.pausa += minutos * 60
        else:
            self.fin += minutos * 60

    def texto_tiempo(self):
        segundos = int(round(self.restante()))
        horas, resto = divmod(segundos, 3600)
        return f"{horas}:{resto // 60:02d}:{resto % 60:02d}" if horas else f"{resto // 60:02d}:{resto % 60:02d}"

    def texto_proxima(self):
        falta = (self.proxima_pausa - self.hecho()) / 60
        if self.restante() - falta * 60 <= 60:
            return "Ya casi terminas"
        nombre = PAUSAS_CUIDADO[self.indice_pausa % len(PAUSAS_CUIDADO)]
        return f"{nombre.split()[0]} {['Respirar', 'Agua', 'Estirarte'][self.indice_pausa % 3]} en {max(1, math.ceil(falta))} min"


ENTRETENIMIENTO = {"tiktok": "TikTok", "instagram": "Instagram", "netflix": "Netflix", "twitch": "Twitch",
                   "facebook": "Facebook", "reddit": "Reddit", "disney+": "Disney+", "prime video": "Prime Video",
                   "twitter": "X (Twitter)", " / x": "X (Twitter)", "kick.com": "Kick", "pinterest": "Pinterest",
                   "9gag": "9GAG", "crunchyroll": "Crunchyroll", "hbo max": "Max", "star+": "Star+", "snapchat": "Snapchat",
                   "roblox": "Roblox", "poki": "Poki", "friv": "Friv", "crazygames": "CrazyGames", "miniclip": "Miniclip",
                   "y8 ": "Y8", "kongregate": "Kongregate", "itch.io": "itch.io", "on steam": "Steam",
                   "welcome to steam": "Steam", "steam community": "Steam", "epic games store": "Epic Games",
                   "cuevana": "Cuevana",
                   "pelisplus": "PelisPlus", "pornhub": "Sitio para adultos", "xvideos": "Sitio para adultos",
                   "onlyfans": "OnlyFans", "kwai": "Kwai", "likee": "Likee", "• threads": "Threads",
                   "now.gg": "now.gg", "geforce now": "GeForce NOW", "xbox cloud": "Xbox Cloud", "chess.com": "Chess.com",
                   "lichess": "Lichess", "coolmath": "Coolmath Games", "kizi": "Kizi", "1v1.lol": "1v1.LOL",
                   "krunker": "Krunker", "agar.io": "Agar.io", "slither.io": "Slither.io", "geometry dash": "Geometry Dash",
                   "subway surfers": "Subway Surfers", "minecraft classic": "Minecraft"}
SITIOS_DE_VIDEO = ("youtube", "vimeo", "dailymotion")       # aquí se revisa video por video (estricto)
# Lo que SIEMPRE es entretenimiento, aunque el título diga "tutorial" (ej. "tutorial de Fortnite")
PALABRAS_DE_OCIO = ("fortnite", "minecraft", "roblox", "gta", "free fire", "freefire", "valorant", "league of legends",
                    "lol", "fifa", "ea fc", "call of duty", "warzone", "rocket league", "among us", "clash royale",
                    "clash of clans", "brawl stars", "pokemon", "pokémon", "zelda", "mario", "genshin", "apex", "overwatch",
                    "counter strike", "cs2", "csgo", "dota", "pubg", "fall guys", "five nights", "fnaf", "sims",
                    "gameplay", "speedrun", "let's play", "lets play", "videojuego", "gamer", "gaming",
                    "meme", "memes", "reacción", "reaccion", "reaccionando", "reacting", "broma", "prank",
                    "funny", "chistoso", "chistosos", "gracioso", "graciosos", "humor", "comedia", "compilation",
                    "recopilación", "recopilacion", "clips", "highlights", "mejores momentos", "trailer",
                    "tráiler", "teaser", "vlog", "asmr", "challenge", "reto", "official video", "video oficial",
                    "official music", "music video", "lyric", "lyrics", "live stream", "karaoke",
                    "#shorts", "#short", "shorts", "reels", "tiktok", "episodio", "episode", "temporada", "season",
                    "película", "pelicula", "full movie", "novela", "anime", "goles", "resumen del partido",
                    "nba", "boxeo", "ufc", "wwe", "chisme", "farándula", "farandula", "drama", "storytime", "unboxing",
                    "mukbang", "top 10", "top 5", "curiosidades", "misterios", "terror", "creepypasta", "mrbeast")
# Señales claras de estudio o trabajo (sin una de estas, un video es "random" y se cierra)
PALABRAS_DE_ESTUDIO = ("tutorial", "curso", "clase", "lección", "leccion", "lecture", "course", "aprende", "learn",
                       "cómo hacer", "como hacer", "cómo usar", "como usar", "cómo resolver", "como resolver",
                       "how to", "paso a paso", "explicación", "explicacion", "explicado", "explained", "ejercicio",
                       "ejercicios", "resuelto", "resueltos", "problema resuelto", "examen", "parcial", "repaso",
                       "introducción a", "introduccion a", "fundamentos", "teoría", "teoria", "conceptos", "guía",
                       "guia", "universidad", "bachillerato", "khan academy", "crash course", "conferencia", "seminario",
                       "webinar", "masterclass", "documental educativo", "teorema", "fórmula", "formula", "demostración",
                       "demostracion", "método", "metodo", "práctica", "practica", "laboratorio", "taller", "workshop",
                       # materias y herramientas de estudiantes, ingenieros y administradores
                       "matemática", "matematica", "cálculo", "calculo", "álgebra", "algebra", "derivada", "derivadas",
                       "integral", "integrales", "límite", "limites", "ecuación", "ecuaciones", "trigonometría",
                       "geometría", "estadística", "estadistica", "probabilidad", "física", "fisica", "química",
                       "quimica", "biología", "biologia", "programación", "programacion", "python", "java ", "javascript",
                       "c++", "c#", "sql", "base de datos", "algoritmo", "estructura de datos", "redes", "electrónica",
                       "circuito", "circuitos", "termodinámica", "mecánica", "estática", "dinámica", "resistencia de materiales",
                       "autocad", "solidworks", "matlab", "excel", "word", "powerpoint", "power bi", "contabilidad",
                       "finanzas", "economía", "economia", "administración", "administracion", "marketing", "costos",
                       "presupuesto", "inglés", "ingles", "gramática", "redacción", "ensayo", "investigación", "tesis",
                       "apa", "historia de", "filosofía", "psicología", "derecho", "medicina", "anatomía")
NAVEGADORES = ("chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "opera_gx.exe", "vivaldi.exe",
               "arc.exe", "iexplore.exe",
               "google chrome", "microsoft edge", "brave browser", "vivaldi", "opera", "arc", "safari", "firefox")   # Mac
JUEGOS_PROGRAMAS = {"steam.exe": "Steam", "epicgameslauncher.exe": "Epic Games", "robloxplayerbeta.exe": "Roblox",
                    "minecraft.exe": "Minecraft", "javaw.exe": "Minecraft", "riotclientservices.exe": "Riot",
                    "leagueclient.exe": "League of Legends", "valorant.exe": "Valorant", "fortniteclient-win64-shipping.exe":
                    "Fortnite", "battle.net.exe": "Battle.net", "eadesktop.exe": "EA", "rocketleague.exe": "Rocket League",
                    "genshinimpact.exe": "Genshin Impact", "tiktok.exe": "TikTok", "instagram.exe": "Instagram",
                    "netflix.exe": "Netflix",
                    "steam": "Steam", "steam_osx": "Steam", "roblox": "Roblox", "robloxplayer": "Roblox",
                    "minecraft": "Minecraft", "league of legends": "League of Legends", "tiktok": "TikTok"}   # Mac
SEGUNDOS_ANTES_DE_AVISAR = 5          # en una distracción: Brooh espera 5 s (pudo ser un clic sin querer)
SEGUNDOS_DE_AVISO = 15                # ...avisa, y si sigues ahí 15 s más, la cierra
SEGUNDOS_DE_AVISO_REPETIDO = 6        # si regresas a lo mismo en menos de 2 min, el aviso es más corto


PALABRAS_JUEGO_WEB = ("juego", "juegos", "jugar", "game", "games", "gaming", "unblocked", "minijuegos", "play free",
                      "free online", "online game", ".io")
CARPETAS_DE_JUEGOS = ("\\steamapps\\", "\\epic games\\", "\\riot games\\", "\\roblox\\", "\\gog galaxy\\games",
                      "\\xboxgames\\", "\\ea games\\", "\\ubisoft game launcher\\games", "\\minecraft")


def es_navegador(programa):
    return programa in NAVEGADORES


def tiene_palabra(texto, palabras):
    """¿Alguna palabra está en el texto? Se buscan con espacios alrededor (así 'mario' no salta en 'mariposa')."""
    texto = " " + " ".join(re.sub(r"[|·,.:;!?¡¿()\[\]\-—_/\"']+", " ", texto.lower()).split()) + " "
    return any((" " + p.strip() + " ") in texto if not p.startswith(("#", "c+", "c#")) else p in texto for p in palabras)


def clasificar_ventana(titulo, programa=""):
    """¿Lo que tienes adelante ayuda o distrae? Modo ESTRICTO: solo vemos el TÍTULO de la ventana.
    - Redes, streaming y juegos: siempre distraen.
    - Videos (YouTube...): distraen si tienen algo de ocio; ayudan SOLO si se ve claro que son de estudio
      o trabajo; si no se sabe (algo 'random'), cuentan como distracción ('duda').
    Devuelve ('ok' | 'distrae' | 'duda', nombre del sitio, título del video)."""
    if programa in JUEGOS_PROGRAMAS:
        return "distrae", JUEGOS_PROGRAMAS[programa], ""
    if programa.startswith("juego::"):                          # un juego instalado (Steam, Epic, App Store…)
        return "distrae", programa[7:], ""
    texto = titulo.lower()
    if programa in NAVEGADORES or not programa:
        for clave, nombre in ENTRETENIMIENTO.items():
            if clave in texto:
                return "distrae", nombre, ""
    sitio = next((v for v in SITIOS_DE_VIDEO if v in texto), None)
    if sitio is None and (programa in NAVEGADORES or not programa) and titulo:   # juegos en la web
        if (tiene_palabra(titulo, PALABRAS_JUEGO_WEB) or re.search(r"\w\.io\b", texto)) \
                and not tiene_palabra(titulo, PALABRAS_DE_ESTUDIO):
            return "distrae", "un juego en línea", ""
    if sitio is None or (programa and programa not in NAVEGADORES):
        return "ok", "", ""
    nombre = {"youtube": "YouTube", "vimeo": "Vimeo", "dailymotion": "Dailymotion"}[sitio]
    encontrado = re.search(r"^(.*?)\s[-—|]\s*(YouTube|Vimeo|Dailymotion)\b", titulo, re.IGNORECASE)
    video = encontrado.group(1).strip() if encontrado else ""
    if not video or video.lower() in ("youtube", "inicio", "home"):   # la página de inicio: puro entretenimiento
        return "distrae", nombre, ""
    if tiene_palabra(video, PALABRAS_DE_OCIO):
        return "distrae", "Shorts" if "short" in video.lower() else nombre, video
    if tiene_palabra(video, PALABRAS_DE_ESTUDIO):
        return "ok", nombre, video
    return "duda", nombre, video


def ventana_adelante():
    """(identificador, título, programa) de la ventana que estás usando."""
    if ES_MAC:
        return ventana_adelante_mac()
    if sys.platform != "win32":
        return 0, "", ""
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        ventana = user32.GetForegroundWindow()
        largo = user32.GetWindowTextLengthW(ventana)
        texto = ctypes.create_unicode_buffer(largo + 1)
        user32.GetWindowTextW(ventana, texto, largo + 1)
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(ventana, ctypes.byref(pid))
        if pid.value == os.getpid():
            return ventana, "", "brooh"
        try:
            import psutil
            proceso = psutil.Process(pid.value)
            programa = proceso.name().lower()
            ruta = (proceso.exe() or "").lower()
            if any(carpeta in ruta for carpeta in CARPETAS_DE_JUEGOS):   # Steam, Epic, Riot, Roblox, Xbox…
                programa = "juego::" + proceso.name().rsplit(".", 1)[0].capitalize()
        except Exception:
            programa = ""
        return ventana, texto.value, programa
    except Exception:
        return 0, "", ""


def cerrar_distraccion(ventana, titulo_esperado, programa):
    """Cierra SOLO la pestaña de adelante (Ctrl+W) si esa ventana sigue al frente mostrando lo mismo.
    Si es una app (no un navegador), la minimiza: nunca cierra programas ni pierde tu trabajo."""
    if ES_MAC:
        if programa.startswith("juego::"):
            applescript(f'tell application "System Events" to set visible of process "{ventana}" to false')
            return True
        return cerrar_distraccion_mac(ventana, titulo_esperado)
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        user32 = ctypes.windll.user32
        if programa not in NAVEGADORES:
            user32.ShowWindow(ventana, 6)                       # 6 = minimizar
            return True
        if user32.GetForegroundWindow() != ventana:            # cambiaste de ventana justo ahora: no hago nada
            return False
        titulo_ahora = ventana_adelante()[1]                    # cambiaste a una pestaña buena: no la cierro
        if clasificar_ventana(titulo_ahora, programa)[0] == "ok":
            return False
        for tecla in (0x10, 0x12, 0x5B):                       # suelta Shift, Alt y Windows por si los tenías
            user32.keybd_event(tecla, 0, 2, 0)
        user32.keybd_event(0x11, 0, 0, 0)                      # Ctrl
        user32.keybd_event(0x57, 0, 0, 0)                      # W
        user32.keybd_event(0x57, 0, 2, 0)
        user32.keybd_event(0x11, 0, 2, 0)
        return True
    except Exception:
        registro.exception("No pude cerrar la distracción")
        return False


class AvisoDistraccion(QWidget):
    """La advertencia: Brooh preocupado, 'TikTok no es Cálculo', una cuenta regresiva y dos botones.
    Aparece arriba (debajo de Brooh) sin quitarte el teclado."""
    ANCHO, ALTO = 372, 78

    def __init__(self, brooh):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        siempre_visible_en_mac(self)
        self.setMouseTracking(True)
        self.brooh = brooh
        self.setFixedSize(self.ANCHO + 24, self.ALTO + 24)
        self.titulo, self.detalle, self.k, self.encima = "", "", 0.0, None
        self.desde, self.hasta = 0.0, 1.0
        self.fuente = QFont(FUENTE_UI, 9)
        self.fuente_negrita = QFont(FUENTE_UI, 10, QFont.DemiBold)

    def colocar(self):
        caja = self.brooh.geometry()
        self.move(caja.center().x() - self.width() // 2, caja.top() + 58)

    def mostrar(self, titulo, detalle, segundos, con_permiso=False):
        self.titulo, self.detalle, self.con_permiso = titulo, detalle, con_permiso
        self.desde, self.hasta = time.monotonic(), time.monotonic() + segundos
        self.colocar()
        self.show()
        self.raise_()

    def tarjeta(self):
        return QRectF(12, 8, self.ANCHO, self.ALTO)

    def botones(self):
        t = self.tarjeta()
        if not getattr(self, "con_permiso", False):         # ocio claro: no hay excusa, solo "Ciérrala ya"
            return {"cerrar_ya": QRectF(t.right() - 106, t.bottom() - 30, 96, 22)}
        return {"cerrar_ya": QRectF(t.right() - 226, t.bottom() - 30, 96, 22),
                "permitir": QRectF(t.right() - 124, t.bottom() - 30, 114, 22)}

    def mouseMoveEvent(self, evento):
        self.encima = next((z for z, r in self.botones().items() if r.contains(evento.position())), None)
        self.setCursor(Qt.PointingHandCursor if self.encima else Qt.ArrowCursor)
        self.update()

    def mouseReleaseEvent(self, evento):
        zona = next((z for z, r in self.botones().items() if r.contains(evento.position())), None)
        if zona:
            self.brooh.respuesta_aviso(zona)

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        t = self.tarjeta()
        pintor.setOpacity(self.k)
        pintor.setPen(Qt.NoPen)
        for i in range(5, 0, -1):
            pintor.setBrush(QColor(0, 0, 0, 14))
            pintor.drawRoundedRect(t.adjusted(-i, -i + 3, i, i + 3), 18 + i, 18 + i)
        cuerpo = QLinearGradient(t.topLeft(), t.bottomLeft())
        cuerpo.setColorAt(0, QColor(40, 34, 32))
        cuerpo.setColorAt(1, QColor(22, 20, 22))
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(QColor(240, 150, 90, 120), 1))
        pintor.drawRoundedRect(t, 18, 18)
        falta = limitar((self.hasta - time.monotonic()) / max(0.1, self.hasta - self.desde))
        centro = QPointF(t.left() + 34, t.center().y())          # Brooh preocupado dentro de su cuenta regresiva
        pintor.setPen(QPen(QColor(255, 255, 255, 25), 3))
        pintor.setBrush(QColor(16, 15, 18))
        pintor.drawEllipse(centro, 22, 22)
        lapiz = QPen(QColor(240, 150, 90), 3)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        pintor.drawArc(QRectF(centro.x() - 22, centro.y() - 22, 44, 44), 90 * 16, int(360 * 16 * falta))
        pintar_ojos(pintor, centro + QPointF(0, 1), 7, 11, 1.0, (0, 0.3), expresion="preocupado")   # (dibuja los dos)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(QColor(244, 236, 226))
        pintor.drawText(QRectF(t.left() + 66, t.top() + 8, t.width() - 76, 20), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(self.titulo, Qt.ElideRight, int(t.width() - 76)))
        pintor.setFont(self.fuente)
        pintor.setPen(QColor(200, 186, 172))
        segundos = max(0, math.ceil(self.hasta - time.monotonic()))
        pintor.drawText(QRectF(t.left() + 66, t.top() + 27, t.width() - 76, 16), Qt.AlignLeft | Qt.AlignVCenter,
                        self.detalle.format(s=segundos))
        for zona, texto in (("cerrar_ya", "Ciérrala ya"), ("permitir", "Sí es de estudio")):
            if zona not in self.botones():
                continue
            r = self.botones()[zona]
            encima = self.encima == zona
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(0, 0, 0, 70))
            pintor.drawRoundedRect(r.translated(0, 1.2), 10, 10)
            relieve = QLinearGradient(r.topLeft(), r.bottomLeft())
            if zona == "cerrar_ya":
                relieve.setColorAt(0, QColor(250, 170, 110) if encima else QColor(240, 155, 95))
                relieve.setColorAt(1, QColor(200, 110, 60))
            else:
                relieve.setColorAt(0, QColor(255, 255, 255, 46 if encima else 30))
                relieve.setColorAt(1, QColor(255, 255, 255, 14))
            pintor.setBrush(relieve)
            pintor.drawRoundedRect(r, 10, 10)
            pintor.setPen(QColor(30, 20, 14) if zona == "cerrar_ya" else QColor(236, 228, 218))
            pintor.drawText(r, Qt.AlignCenter, texto)


VISTAS_ISLA = ["poco", "normal", "mucho"]
NOMBRES_VISTA = {"poco": "Poco", "normal": "Normal", "mucho": "Mucho"}
ANCHOS_ISLA = {"musica": (110, 196, 286), "hoy": (78, 138, 220), "rend": (58, 100, 212), "enf": (112, 176, 250)}
ALTOS_ISLA = {"musica": (42, 42, 64), "hoy": (34, 34, 62), "rend": (34, 34, 62), "enf": (34, 34, 62)}   # Mucho: más alta
NOMBRE_ISLA = {"musica": "Música", "hoy": "Hoy", "rend": "Rendimiento", "enf": "Enfoque"}
ZONA_A_ISLA = {"isla_abrir": "musica", "hoy_abrir": "hoy", "rend_abrir": "rend", "enf_abrir": "enf"}


def leer_enfoque():
    datos = leer_json(ARCHIVO_ENFOQUE, {})
    if not isinstance(datos, dict):
        datos = {}
    datos.setdefault("temas", {})
    datos.setdefault("sesiones", [])
    return datos


def entender_enfoque(texto):
    """'Estudiar matemática 1 hora' -> ('Matemática', 60). Saca la duración y el verbo del principio."""
    texto = " ".join(texto.split())
    minutos = None
    patrones = [(r"\bmedia\s+hora\b", lambda m: 30), (r"\buna\s+hora\b", lambda m: 60),
                (r"(\d+(?:[.,]\d+)?)\s*(?:h|hr|hrs|hora|horas)\b", lambda m: round(float(m.group(1).replace(",", ".")) * 60)),
                (r"(\d+)\s*(?:m|min|mins|minuto|minutos)\b", lambda m: int(m.group(1)))]
    for patron, valor in patrones:
        encontrado = re.search(patron, texto, re.IGNORECASE)
        if encontrado:
            minutos = int(limitar(valor(encontrado), 1, 240))
            texto = (texto[:encontrado.start()] + texto[encontrado.end():]).strip()
            break
    texto = re.sub(r"\s+(por|durante|unos|unas)$", "", texto, flags=re.IGNORECASE).strip(" ,.-")
    texto = re.sub(r"^(voy a |quiero |necesito )?(estudiar|repasar|hacer|trabajar en|leer|practicar|terminar|avanzar)\s+",
                   "", texto, flags=re.IGNORECASE).strip()
    texto = re.sub(r"^(el|la|los|las|mi|mis)\s+", "", texto, flags=re.IGNORECASE).strip()
    nombre = texto[:1].upper() + texto[1:] if texto else ""
    return nombre, minutos


def clave_tema(nombre):
    """'Matemática' y 'matematica' son lo mismo."""
    import unicodedata
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", nombre.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", sin_tildes).strip("_") or "enfoque"


def texto_duracion(minutos):
    minutos = int(minutos)
    if minutos < 60:
        return f"{minutos} min"
    horas, resto = divmod(minutos, 60)
    return f"{horas} h {resto:02d}" if resto else f"{horas} {'hora' if horas == 1 else 'horas'}"


def hace_cuanto(fecha):
    if not fecha:
        return ""
    dias = QDate.fromString(fecha, "yyyy-MM-dd").daysTo(QDate.currentDate())
    return "hoy" if dias <= 0 else ("ayer" if dias == 1 else f"hace {dias} días")


def titulo_ventana_adelante():
    """El título de la ventana que estás usando (para notar si te distrajiste)."""
    if sys.platform != "win32":
        return ""
    try:
        import ctypes
        user32 = ctypes.windll.user32
        ventana = user32.GetForegroundWindow()
        largo = user32.GetWindowTextLengthW(ventana)
        texto = ctypes.create_unicode_buffer(largo + 1)
        user32.GetWindowTextW(ventana, texto, largo + 1)
        return texto.value
    except Exception:
        return ""


def leer_json(ruta, defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return defecto
    except Exception:
        registro.exception("No pude leer %s", ruta)
        return defecto


def escribir_json(ruta, datos):
    """Guarda en un .tmp y luego lo renombra (así nunca queda a medias)."""
    try:
        CARPETA_DATOS.mkdir(exist_ok=True)
        temporal = ruta.with_suffix(".tmp")
        temporal.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
        temporal.replace(ruta)
    except Exception:
        registro.exception("No pude guardar %s", ruta)


def hoy_iso(dias=0):
    return QDate.currentDate().addDays(dias).toString("yyyy-MM-dd")


def calcular_racha(progreso):
    """Días seguidos (hasta hoy, o hasta ayer si hoy aún no haces nada) con enfoque o con alguna tarea hecha."""
    def activo(dia):
        return progreso.get("enfoque", {}).get(dia, 0) > 0 or progreso.get("hechas", {}).get(dia, 0) > 0
    dias, desde = 0, 0 if activo(hoy_iso()) else -1
    while activo(hoy_iso(desde - dias)):
        dias += 1
    return dias


FRASES = {                                            # lo que dice Brooh (se escoge una al azar)
    "hecha": ["¡Una menos!", "¡Eso! Sigue así", "¡Bien hecho!", "¡Tachada! ✓", "¡Me encanta verte avanzar!"],
    "nueva": ["¡Anotado!", "Listo, yo te la cuido", "Guardada. ¡Tú puedes!"],
    "todo_hoy": ["¡Terminaste todo lo de hoy!", "¡Día completo! Descansa un poco"],
    "meta": ["¡Meta cumplida!", "¡Lo lograste! Esa meta es tuya"],
    "animo": ["¿Le damos un rato a {t}?", "Un pasito hoy con {t}", "¿Y si empiezas solo 5 min de {t}?"],
    "animo_libre": ["¿Qué vas a hacer hoy? Toca el reloj y te acompaño", "¿Y si empiezas solo 5 minutos?"],
    "manana": ["Mañana entregas «{t}». ¿Avanzamos un poco?"],
    "nivel": ["¡Subiste a nivel {n}!"],
}


def frase(tipo, **datos):
    return random.choice(FRASES[tipo]).format(**datos)


def saludo_del_momento():
    hora = QTime.currentTime().hour()
    return "¡Buenos días!" if hora < 12 else ("¡Buenas tardes!" if hora < 19 else "¡Buenas noches!")
CHIPS_FECHA = [("hoy", "Hoy", 0), ("manana", "Mañana", 1), ("tres", "3 días", 3), ("semana", "1 semana", 7),
               ("sin", "Sin fecha", None)]
DIAS_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def cargar_tareas():
    try:
        tareas = json.loads(ARCHIVO_TAREAS.read_text(encoding="utf-8"))
        return [t for t in tareas if isinstance(t, dict) and t.get("texto")]
    except FileNotFoundError:
        return []
    except Exception:
        registro.exception("No pude leer las tareas; empiezo con la lista vacía (el archivo queda como .roto)")
        try:
            ARCHIVO_TAREAS.replace(ARCHIVO_TAREAS.with_suffix(".roto"))
        except Exception:
            pass
        return []


def guardar_tareas(tareas):
    if not TAREAS_ACTIVAS:                  # en pausa: no tocar tu archivo de tareas
        return
    """Se guarda primero en un archivo temporal y luego se cambia de nombre: así nunca queda a medias."""
    try:
        CARPETA_DATOS.mkdir(exist_ok=True)
        temporal = ARCHIVO_TAREAS.with_suffix(".tmp")
        temporal.write_text(json.dumps(tareas, indent=2, ensure_ascii=False), encoding="utf-8")
        temporal.replace(ARCHIVO_TAREAS)
    except Exception:
        registro.exception("No pude guardar las tareas")


def dias_para(tarea):
    """Cuántos días faltan para la entrega (negativo = atrasada). None si no tiene fecha."""
    if not tarea.get("fecha"):
        return None
    fecha = QDate.fromString(tarea["fecha"], "yyyy-MM-dd")
    return QDate.currentDate().daysTo(fecha) if fecha.isValid() else None


def texto_entrega(tarea):
    """(texto, nivel): 'Hoy', 'Mañana', 'viernes', '12 dic' o 'Atrasada 2 d'. Nivel: atrasada, hoy, pronto, normal, sin."""
    dias = dias_para(tarea)
    if dias is None:
        return "", "sin"
    if dias < 0:
        return f"Atrasada {-dias} d", "atrasada"
    if dias == 0:
        return "Hoy", "hoy"
    if dias == 1:
        return "Mañana", "pronto"
    fecha = QDate.currentDate().addDays(dias)
    if dias < 7:
        return DIAS_SEMANA[fecha.dayOfWeek() - 1], "pronto" if dias <= 2 else "normal"
    return QLocale(QLocale.Spanish).toString(fecha, "d MMM").rstrip("."), "normal"


COLORES_ENTREGA = {"atrasada": QColor(235, 90, 80), "hoy": QColor(240, 175, 60), "pronto": QColor(230, 200, 110)}


def orden_tareas(tarea):
    dias = dias_para(tarea)
    return (dias is None, dias if dias is not None else 0, tarea.get("creada", ""))


class CampoTarea(QLineEdit):
    """La cajita para escribir una tarea. Esc = cancelar."""
    cancelar = Signal()

    def keyPressEvent(self, evento):
        if evento.key() == Qt.Key_Escape:
            self.cancelar.emit()
            return
        super().keyPressEvent(evento)


def elegir_fecha(inicial=None):
    """Un calendario para escoger otra fecha. Devuelve 'AAAA-MM-DD' o None si cancelas."""
    dialogo = QDialog(None, Qt.WindowStaysOnTopHint)
    dialogo.setWindowTitle("Fecha de entrega")
    calendario = QCalendarWidget(dialogo)
    calendario.setLocale(QLocale(QLocale.Spanish))
    calendario.setMinimumDate(QDate.currentDate())
    calendario.setGridVisible(False)
    if inicial:
        calendario.setSelectedDate(QDate.fromString(inicial, "yyyy-MM-dd"))
    calendario.activated.connect(dialogo.accept)                 # doble clic en un día = listo
    caja = QVBoxLayout(dialogo)
    caja.addWidget(calendario)
    if dialogo.exec() == QDialog.Accepted:
        return calendario.selectedDate().toString("yyyy-MM-dd")
    return None


def applescript(codigo, espera=2.0):
    """Corre un AppleScript (solo Mac) y devuelve lo que contesta ('' si falla).
    La primera vez macOS pide permiso de 'Automatización' para Brooh: hay que aceptarlo."""
    if not ES_MAC:
        return ""
    try:
        return subprocess.run(["osascript", "-e", codigo], capture_output=True, text=True, timeout=espera).stdout.strip()
    except Exception:
        return ""


NAVEGADORES_MAC = {"google chrome": "chrome", "microsoft edge": "chrome", "brave browser": "chrome", "vivaldi": "chrome",
                   "opera": "chrome", "arc": "chrome", "safari": "safari", "firefox": "otro"}


_JUEGOS_MAC = {}


def es_juego_mac(app):
    """¿Esa app de Mac es un juego? Lo dice su propia ficha (Info.plist): categoría «games»."""
    if app in _JUEGOS_MAC:
        return _JUEGOS_MAC[app]
    juego = False
    try:
        import plistlib
        ruta = applescript('tell application "System Events" to get POSIX path of (application file of '
                           '(first application process whose frontmost is true))')
        if ruta:
            with open(Path(ruta) / "Contents" / "Info.plist", "rb") as archivo:
                ficha = plistlib.load(archivo)
            juego = "games" in str(ficha.get("LSApplicationCategoryType", "")).lower()
    except Exception:
        pass
    _JUEGOS_MAC[app] = juego or app.lower() in JUEGOS_PROGRAMAS
    return _JUEGOS_MAC[app]


def ventana_adelante_mac():
    """Mac: (app, título de la pestaña o ventana, app en minúsculas)."""
    app = applescript('tell application "System Events" to get name of first application process whose frontmost is true')
    if not app:
        return 0, "", ""
    if app.lower() in ("python", "brooh"):
        return app, "", "brooh"
    if es_juego_mac(app):
        return app, app, "juego::" + app
    tipo = NAVEGADORES_MAC.get(app.lower())
    titulo = ""
    if tipo == "chrome":
        titulo = applescript(f'tell application "{app}" to get title of active tab of front window')
    elif tipo == "safari":
        titulo = applescript('tell application "Safari" to get name of current tab of front window')
    else:
        titulo = applescript('tell application "System Events" to tell (first application process whose frontmost is true) '
                             'to get name of front window')
    return app, (f"{titulo} - {app}" if titulo else app), app.lower()


def cerrar_distraccion_mac(app, titulo_esperado):
    adelante = ventana_adelante_mac()
    if adelante[0] != app or clasificar_ventana(adelante[1], adelante[2])[0] == "ok":
        return False                                             # cambiaste a algo bueno: no cierro nada
    tipo = NAVEGADORES_MAC.get(app.lower())
    if tipo == "chrome":
        applescript(f'tell application "{app}" to close active tab of front window')
    elif tipo == "safari":
        applescript('tell application "Safari" to close current tab of front window')
    elif tipo == "otro":                                         # Firefox: Cmd+W (pide permiso de Accesibilidad)
        applescript('tell application "System Events" to keystroke "w" using command down')
    else:                                                        # una app: se esconde (no se cierra)
        applescript(f'tell application "System Events" to set visible of process "{app}" to false')
    return True


def nombre_de_app(app):
    """'Spotify.exe' -> 'Spotify' (para decir "Abrir en Spotify")."""
    app = (app or "").lower()
    for clave, nombre in (("spotify", "Spotify"), ("zunemusic", "Reproductor multimedia"), ("applemusic", "Apple Music"),
                          ("itunes", "iTunes"), ("amazonmusic", "Amazon Music"), ("deezer", "Deezer"),
                          ("tidal", "Tidal"), ("musicbee", "MusicBee"), ("aimp", "AIMP"), ("foobar", "foobar2000"),
                          ("winamp", "Winamp"), ("qobuz", "Qobuz"), ("music", "Música")):
        if clave in app:
            return nombre
    return "la app de música"


def abrir_app_de_musica(app):
    """Trae al frente la app que está sonando (Spotify, Reproductor multimedia...)."""
    app = app or ""
    if ES_MAC:                                              # en Mac: "open -a Spotify" (o Música)
        try:
            subprocess.Popen(["open", "-a", "Music" if "applemusic" in app.lower() else (app or "Spotify")])
            return True
        except Exception:
            return False
    try:
        if "spotify" in app.lower():                         # Spotify entiende "spotify:" y se pone al frente
            QDesktopServices.openUrl(QUrl("spotify:"))
            return True
        if "!" in app:                                       # apps de la Tienda: "Paquete!App"
            subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + app])
            return True
        if sys.platform == "win32":                         # programa normal: buscamos su ventana y la traemos
            import ctypes
            import psutil
            user32 = ctypes.windll.user32
            ids = {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == app.lower()}
            encontrada = []

            def revisar(ventana, _):
                pid = ctypes.c_ulong()
                user32.GetWindowThreadProcessId(ventana, ctypes.byref(pid))
                if pid.value in ids and user32.IsWindowVisible(ventana) and user32.GetWindowTextLengthW(ventana):
                    encontrada.append(ventana)
                    return False
                return True
            user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(revisar), 0)
            if encontrada:
                user32.ShowWindow(encontrada[0], 9)          # 9 = restaurar si estaba minimizada
                user32.SetForegroundWindow(encontrada[0])
                return True
    except Exception as error:
        registro.info("No pude abrir la app de música %s: %s", app, error)
    return False


def es_app_de_musica(app):
    """Solo apps de música (Spotify, Reproductor multimedia...). Navegadores (YouTube, videos) no cuentan."""
    app = (app or "").lower()
    return any(clave in app for clave in APPS_DE_MUSICA)


class VolumenMusica:
    """El volumen SOLO de la app de música (no el de toda la computadora), con el mezclador de Windows (pycaw).
    Si pycaw no está instalado, 'disponible' es False y se usan las teclas de volumen de Windows."""

    def __init__(self):
        self.disponible = False
        self.antes_de_silenciar = {}
        if ES_MAC:                           # Mac: Spotify y Música tienen su propio volumen (AppleScript)
            self.disponible = True
            return
        if sys.platform == "win32":
            try:
                from pycaw.pycaw import AudioUtilities
                self.utilidades = AudioUtilities
                self.disponible = True
            except Exception as error:
                registro.info("Volumen por app no disponible (falta pycaw): %s", error)

    def controles(self, app):
        """Los controles de volumen de las sesiones de audio de esa app."""
        clave = next((APPS_DE_MUSICA[c] for c in APPS_DE_MUSICA if c in (app or "").lower()), None)
        if not self.disponible or clave is None:
            return []
        try:
            return [sesion.SimpleAudioVolume for sesion in self.utilidades.GetAllSessions()
                    if sesion.Process is not None and clave in sesion.Process.name().lower()]
        except Exception as error:
            registro.debug("Volumen: %s", error)
            return []

    def pico(self, app):
        """Qué tan fuerte suena la app AHORITA (0 a 1): el medidor que ves en el mezclador de Windows.
        Con esto Brooh se mueve con los golpes de la canción. None si no se puede saber."""
        if not self.disponible:
            return None
        ahora = time.monotonic()
        if ahora - getattr(self, "hora_medidores", -99) > 10:     # buscar las sesiones cuesta: cada 10 s
            self.hora_medidores, self.medidores = ahora, []
            try:
                from pycaw.pycaw import IAudioMeterInformation
                clave = next((APPS_DE_MUSICA[c] for c in APPS_DE_MUSICA if c in (app or "").lower()), None)
                for sesion in self.utilidades.GetAllSessions():
                    if clave and sesion.Process is not None and clave in sesion.Process.name().lower():
                        self.medidores.append(sesion._ctl.QueryInterface(IAudioMeterInformation))
            except Exception as error:
                registro.debug("Medidor de sonido: %s", error)
        try:
            return max((float(m.GetPeakValue()) for m in self.medidores), default=None)
        except Exception:
            self.hora_medidores = -99
            return None

    @staticmethod
    def app_mac(app):
        return "Music" if "applemusic" in (app or "").lower() else ("Spotify" if "spotify" in (app or "").lower() else None)

    def leer(self, app):
        """(volumen de 0 a 1, silenciado) o (None, False) si no se puede saber."""
        if ES_MAC:
            nombre = self.app_mac(app)
            texto = applescript(f'tell application "{nombre}" to sound volume') if nombre else ""
            try:
                valor = int(float(texto)) / 100
                return valor, valor == 0 and app in self.antes_de_silenciar
            except ValueError:
                return None, False
        controles = self.controles(app)
        if not controles:
            return None, False
        try:
            return float(controles[0].GetMasterVolume()), bool(controles[0].GetMute())
        except Exception:
            return None, False

    def poner(self, app, valor):
        if ES_MAC:
            nombre = self.app_mac(app)
            if nombre:
                applescript(f'tell application "{nombre}" to set sound volume to {int(limitar(valor) * 100)}')
                self.antes_de_silenciar.pop(app, None)
            return
        for control in self.controles(app):
            try:
                control.SetMasterVolume(float(limitar(valor)), None)
                if valor > 0:
                    control.SetMute(0, None)
            except Exception as error:
                registro.debug("No pude cambiar el volumen: %s", error)

    def silenciar(self, app, silencio):
        if ES_MAC:                           # Spotify no tiene "silencio": se baja a 0 y se recuerda el nivel
            nombre = self.app_mac(app)
            if not nombre:
                return
            if silencio:
                actual = self.leer(app)[0]
                self.antes_de_silenciar[app] = actual if actual else 0.5
                applescript(f'tell application "{nombre}" to set sound volume to 0')
            else:
                nivel = self.antes_de_silenciar.pop(app, 0.5)
                applescript(f'tell application "{nombre}" to set sound volume to {int(nivel * 100)}')
            return
        for control in self.controles(app):
            try:
                control.SetMute(1 if silencio else 0, None)
            except Exception as error:
                registro.debug("No pude silenciar: %s", error)

    @staticmethod
    def tecla(cual):
        """Sin pycaw: las teclas de volumen de Windows (cambian el volumen de toda la computadora)."""
        if ES_MAC:
            orden = {"menos": "set volume output volume ((output volume of (get volume settings)) - 6)",
                     "mas": "set volume output volume ((output volume of (get volume settings)) + 6)",
                     "silencio": "set volume output muted (not (output muted of (get volume settings)))"}[cual]
            applescript(orden)
            return
        try:
            import ctypes
            codigo = {"menos": 0xAE, "mas": 0xAF, "silencio": 0xAD}[cual]
            ctypes.windll.user32.keybd_event(codigo, 0, 0, 0)
            ctypes.windll.user32.keybd_event(codigo, 0, 2, 0)
        except Exception as error:
            registro.debug("Tecla de volumen: %s", error)


# ---------- Isla Hoy: el clima ----------
CLIMA_CADA_MINUTOS = 20                 # cada cuánto pregunta el clima (Open-Meteo pide no exagerar)


def tipo_de_clima(codigo, es_dia=True):
    """Código del clima (WMO, el que usan los servicios del clima) -> (dibujo, texto en español)."""
    codigo = int(codigo or 0)
    if codigo == 0:
        return ("sol" if es_dia else "luna"), "Despejado"
    if codigo in (1, 2):
        return ("sol_nube" if es_dia else "luna_nube"), "Algo nublado"
    if codigo == 3:
        return "nube", "Nublado"
    if codigo in (45, 48):
        return "niebla", "Niebla"
    if 51 <= codigo <= 57:
        return "llovizna", "Llovizna"
    if 61 <= codigo <= 67 or 80 <= codigo <= 82:
        return "lluvia", "Lluvia"
    if 71 <= codigo <= 77 or codigo in (85, 86):
        return "nieve", "Nieve"
    if codigo >= 95:
        return "tormenta", "Tormenta"
    return "nube", "Nublado"


def pintar_clima(pintor, tipo, centro, tamano, claro=False):
    """Dibuja el icono del clima con figuras (se ve nítido a cualquier tamaño, sin imágenes)."""
    s = tamano / 24                                        # todo está pensado para 24 px
    c = QPointF(centro)
    amarillo, luna = QColor(255, 196, 61), (QColor(110, 128, 200) if claro else QColor(196, 208, 255))
    nube = QColor(120, 132, 152) if claro else QColor(214, 222, 236)
    azul = QColor(80, 165, 255)
    pintor.save()
    pintor.setRenderHint(QPainter.Antialiasing)

    def sol(centro_sol, radio):
        pintor.setPen(QPen(amarillo, 1.8 * s, Qt.SolidLine, Qt.RoundCap))
        for i in range(8):
            angulo = math.radians(i * 45)
            a = centro_sol + QPointF(math.cos(angulo), math.sin(angulo)) * (radio + 2.5 * s)
            b = centro_sol + QPointF(math.cos(angulo), math.sin(angulo)) * (radio + 5 * s)
            pintor.drawLine(a, b)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(amarillo)
        pintor.drawEllipse(centro_sol, radio, radio)

    def lunita(centro_luna, radio):
        forma = QPainterPath()
        forma.addEllipse(centro_luna, radio, radio)
        mordida = QPainterPath()
        mordida.addEllipse(centro_luna + QPointF(radio * 0.55, -radio * 0.45), radio * 0.85, radio * 0.85)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(luna)
        pintor.drawPath(forma.subtracted(mordida))

    def nubecita(centro_nube, escala=1.0, color=None):
        k = s * escala
        forma = QPainterPath()
        forma.addRoundedRect(QRectF(centro_nube.x() - 9 * k, centro_nube.y() - 1 * k, 18 * k, 8 * k), 4 * k, 4 * k)
        forma.addEllipse(centro_nube + QPointF(-3.5 * k, -1 * k), 5 * k, 5 * k)
        forma.addEllipse(centro_nube + QPointF(3 * k, -2.5 * k), 6 * k, 6 * k)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color or nube)
        pintor.drawPath(forma.simplified())

    if tipo == "sol":
        sol(c, 5.5 * s)
    elif tipo == "luna":
        lunita(c, 7 * s)
    elif tipo in ("sol_nube", "luna_nube"):
        if tipo == "sol_nube":
            sol(c + QPointF(-3.5 * s, -3.5 * s), 4.5 * s)
        else:
            lunita(c + QPointF(-3.5 * s, -4 * s), 5.5 * s)
        nubecita(c + QPointF(2 * s, 3 * s), 0.85)
    elif tipo == "niebla":
        pintor.setPen(QPen(nube, 2 * s, Qt.SolidLine, Qt.RoundCap))
        for i, ancho in enumerate((16, 12, 16)):
            y = c.y() - 5 * s + i * 5 * s
            pintor.drawLine(QPointF(c.x() - ancho / 2 * s, y), QPointF(c.x() + ancho / 2 * s, y))
    else:
        nubecita(c + QPointF(0, -3 * s))
        if tipo in ("llovizna", "lluvia"):
            pintor.setPen(QPen(azul, 1.7 * s, Qt.SolidLine, Qt.RoundCap))
            gotas = 3 if tipo == "lluvia" else 2
            for i in range(gotas):
                x = c.x() + (i - (gotas - 1) / 2) * 5 * s
                pintor.drawLine(QPointF(x, c.y() + 6 * s), QPointF(x - 1.5 * s, c.y() + 10 * s))
        elif tipo == "nieve":
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(235, 242, 255) if not claro else QColor(150, 170, 200))
            for i in range(3):
                pintor.drawEllipse(QPointF(c.x() + (i - 1) * 5 * s, c.y() + 8 * s), 1.4 * s, 1.4 * s)
        elif tipo == "tormenta":
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(amarillo)
            pintor.drawPolygon(QPolygonF([c + QPointF(1 * s, 3 * s), c + QPointF(-3 * s, 9 * s), c + QPointF(0, 9 * s),
                                          c + QPointF(-1.5 * s, 13 * s), c + QPointF(4 * s, 6.5 * s), c + QPointF(1 * s, 6.5 * s),
                                          c + QPointF(3 * s, 3 * s)]))
    pintor.restore()


def ciudad_de_mi_zona():
    """La ciudad de tu zona horaria de Windows: 'America/Guatemala' -> 'Guatemala'."""
    try:
        zona = bytes(QTimeZone.systemTimeZoneId()).decode()
        return zona.split("/")[-1].replace("_", " ") or "Guatemala"
    except Exception:
        return "Guatemala"


def hora_corta(hora, doce_horas):
    """15 -> '3 PM' (o '15:00' si tu Windows usa 24 horas)."""
    if not doce_horas:
        return f"{hora}:00"
    return f"{(hora + 11) % 12 + 1} {'AM' if hora < 12 else 'PM'}"


class LectorClima(QThread):
    """Pregunta el clima a Open-Meteo (gratis y sin cuenta) cada 20 minutos. Funciona en segundo plano para
    que Brooh nunca se trabe esperando a internet."""
    listo = Signal(dict)

    def __init__(self, ciudad):
        super().__init__()
        self.ciudad = ciudad
        self.seguir = True
        self.lugar = None                  # (latitud, longitud, nombre) cuando ya encontró la ciudad

    def pedir(self, url):
        import urllib.request
        solicitud = urllib.request.Request(url, headers={"User-Agent": "Brooh/1.0"})
        with urllib.request.urlopen(solicitud, timeout=10) as respuesta:
            return json.loads(respuesta.read().decode("utf-8"))

    def consultar(self):
        from urllib.parse import quote
        if self.lugar is None:
            busqueda = self.pedir("https://geocoding-api.open-meteo.com/v1/search?count=1&language=es&name="
                                  + quote(self.ciudad))
            primero = (busqueda.get("results") or [None])[0]
            if not primero:
                return {"ok": False, "error": f"No encontré la ciudad «{self.ciudad}»"}
            self.lugar = (primero["latitude"], primero["longitude"], primero.get("name", self.ciudad))
        latitud, longitud, nombre = self.lugar
        datos = self.pedir(
            f"https://api.open-meteo.com/v1/forecast?latitude={latitud}&longitude={longitud}"
            "&current=temperature_2m,weather_code,is_day&hourly=temperature_2m,weather_code,is_day"
            "&daily=temperature_2m_max,temperature_2m_min&timezone=auto&forecast_days=2")
        actual, horas = datos["current"], datos["hourly"]
        ahora = actual["time"][:13]                                   # "2026-12-01T12"
        inicio = next((i for i, t in enumerate(horas["time"]) if t.startswith(ahora)), 0)
        siguientes = []
        for salto in (3, 6, 9):
            i = inicio + salto
            if i < len(horas["time"]):
                siguientes.append({"hora": int(horas["time"][i][11:13]), "temp": horas["temperature_2m"][i],
                                   "codigo": horas["weather_code"][i], "es_dia": bool(horas["is_day"][i])})
        return {"ok": True, "ciudad": nombre, "temp": actual["temperature_2m"], "codigo": actual["weather_code"],
                "es_dia": bool(actual["is_day"]), "max": datos["daily"]["temperature_2m_max"][0],
                "min": datos["daily"]["temperature_2m_min"][0], "horas": siguientes}

    def run(self):
        while self.seguir:
            try:
                resultado = self.consultar()
            except Exception as error:
                registro.info("Clima: no pude consultarlo (%s)", error)
                resultado = {"ok": False, "error": "Sin conexión"}
            self.listo.emit(resultado)
            if resultado.get("ok"):
                espera = CLIMA_CADA_MINUTOS * 60
            elif resultado.get("error", "").startswith("No encontré"):
                espera = 6 * 3600                     # la ciudad no existe: esperar a que la cambies
            else:
                espera = 120                          # sin internet: reintenta en 2 min
            for _ in range(espera * 2):
                if not self.seguir:
                    return
                self.msleep(500)


# ---------- Isla Rendimiento ----------
COLORES_RENDIMIENTO = {"cpu": QColor(79, 179, 230), "ram": QColor(230, 177, 58), "gpu": QColor(229, 83, 75),
                       "bajada": QColor(93, 202, 165), "subida": QColor(93, 202, 165), "disco": QColor(110, 150, 245)}


class LectorRendimiento(QThread):
    """Cada segundo mide CPU, RAM, disco, red (psutil) y GPU (contadores de Windows). En segundo plano."""
    datos = Signal(dict)

    def __init__(self):
        super().__init__()
        self.seguir = True

    def abrir_gpu(self):
        """El % de la tarjeta de video: Windows lo cuenta por 'motor' (3D, video...). Sumamos los motores 3D.
        AddEnglishCounter funciona aunque tu Windows esté en español."""
        try:
            import win32pdh
            consulta = win32pdh.OpenQuery()
            contador = win32pdh.AddEnglishCounter(consulta, r"\GPU Engine(*)\Utilization Percentage")
            win32pdh.CollectQueryData(consulta)
            return win32pdh, consulta, contador
        except Exception as error:
            registro.info("GPU: no hay contadores (%s)", error)
            return None

    def leer_gpu(self, gpu):
        if gpu is None:
            return None
        if gpu == "mac":                      # Mac: el chip dice cuánto usa su GPU (sin permisos especiales)
            try:
                salida = subprocess.run(["ioreg", "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator"],
                                        capture_output=True, text=True, timeout=2).stdout
                encontrado = re.search(r'"Device Utilization %"\s*=\s*(\d+)', salida)
                return float(encontrado.group(1)) if encontrado else None
            except Exception:
                return None
        win32pdh, consulta, contador = gpu
        try:
            win32pdh.CollectQueryData(consulta)
            valores = win32pdh.GetFormattedCounterArray(contador, win32pdh.PDH_FMT_DOUBLE)
            return min(100.0, sum(v for nombre, v in valores.items() if "engtype_3d" in nombre.lower()))
        except Exception:
            return None                       # a veces el primer dato no está listo; el siguiente sí

    def run(self):
        try:
            import psutil
        except ImportError:
            self.datos.emit({"ok": False, "error": "Falta psutil"})
            return
        gpu = self.abrir_gpu() if sys.platform == "win32" else ("mac" if ES_MAC else None)
        psutil.cpu_percent(None)
        red_antes, hora_antes = psutil.net_io_counters(), time.monotonic()
        disco = Path.home().anchor or "/"
        while self.seguir:
            self.msleep(1000)
            if not self.seguir:
                break
            try:
                ram = psutil.virtual_memory()
                red, hora = psutil.net_io_counters(), time.monotonic()
                segundos = max(0.2, hora - hora_antes)
                self.datos.emit({
                    "ok": True, "cpu": psutil.cpu_percent(None), "gpu": self.leer_gpu(gpu),
                    "ram_usada": ram.used / 1024 ** 3, "ram_total": ram.total / 1024 ** 3, "ram": ram.percent,
                    "disco": psutil.disk_usage(disco).percent,
                    "bajada": (red.bytes_recv - red_antes.bytes_recv) * 8 / 1e6 / segundos,   # megabits por segundo
                    "subida": (red.bytes_sent - red_antes.bytes_sent) * 8 / 1e6 / segundos})
                red_antes, hora_antes = red, hora
            except Exception as error:
                registro.debug("Rendimiento: %s", error)


def pintar_icono_hw(pintor, tipo, centro, color, tamano=14):
    """Iconitos de la isla Rendimiento (chip, memoria, tarjeta de video, flechas de red, disco), dibujados."""
    s = tamano / 14
    c = QPointF(centro)
    pintor.save()
    lapiz = QPen(color, 1.4 * s)
    lapiz.setCapStyle(Qt.RoundCap)
    lapiz.setJoinStyle(Qt.RoundJoin)
    pintor.setPen(lapiz)
    pintor.setBrush(Qt.NoBrush)
    if tipo == "cpu":
        pintor.drawRoundedRect(QRectF(c.x() - 4.5 * s, c.y() - 4.5 * s, 9 * s, 9 * s), 1.5 * s, 1.5 * s)
        pintor.drawRect(QRectF(c.x() - 1.8 * s, c.y() - 1.8 * s, 3.6 * s, 3.6 * s))
        for k in (-2, 0, 2):
            for a, b in (((k, -4.5), (k, -6.5)), ((k, 4.5), (k, 6.5)), ((-4.5, k), (-6.5, k)), ((4.5, k), (6.5, k))):
                pintor.drawLine(c + QPointF(a[0] * s, a[1] * s), c + QPointF(b[0] * s, b[1] * s))
    elif tipo == "ram":
        pintor.drawRoundedRect(QRectF(c.x() - 6.5 * s, c.y() - 3.5 * s, 13 * s, 6 * s), 1 * s, 1 * s)
        for k in (-4, -1.3, 1.3, 4):
            pintor.drawLine(c + QPointF(k * s, 2.5 * s), c + QPointF(k * s, 4.5 * s))
    elif tipo == "gpu":
        pintor.drawRoundedRect(QRectF(c.x() - 6.5 * s, c.y() - 4 * s, 13 * s, 8 * s), 1.5 * s, 1.5 * s)
        pintor.drawEllipse(c + QPointF(1.5 * s, 0), 2.2 * s, 2.2 * s)
        pintor.drawLine(c + QPointF(-4 * s, -1.5 * s), c + QPointF(-2.5 * s, -1.5 * s))
        pintor.drawLine(c + QPointF(-4 * s, 1.5 * s), c + QPointF(-2.5 * s, 1.5 * s))
    elif tipo in ("bajada", "subida"):
        signo = 1 if tipo == "bajada" else -1
        pintor.drawLine(c + QPointF(0, -5.5 * s * signo), c + QPointF(0, 5.5 * s * signo))
        pintor.drawLine(c + QPointF(-4 * s, 1.5 * s * signo), c + QPointF(0, 5.5 * s * signo))
        pintor.drawLine(c + QPointF(4 * s, 1.5 * s * signo), c + QPointF(0, 5.5 * s * signo))
    elif tipo == "disco":
        for k in (-3.5, 0, 3.5):
            pintor.drawEllipse(QRectF(c.x() - 5.5 * s, c.y() + k * s - 1.8 * s, 11 * s, 3.6 * s))
    pintor.restore()


# ---------- Modo juego: FPS con PresentMon ----------
CARPETA_PRESENTMON = CARPETA_DATOS / "PresentMon"
NO_SON_JUEGOS = {"explorer.exe", "brooh.exe", "python.exe", "pythonw.exe", "chrome.exe", "msedge.exe",
                 "firefox.exe", "opera.exe", "opera_gx.exe", "brave.exe", "vivaldi.exe", "applicationframehost.exe",
                 "searchhost.exe", "shellexperiencehost.exe", "startmenuexperiencehost.exe", "lockapp.exe",
                 # reproductores, presentaciones y llamadas: pantalla completa pero NO son juegos
                 "vlc.exe", "wmplayer.exe", "mpc-hc.exe", "mpc-hc64.exe", "mpv.exe", "potplayermini.exe",
                 "potplayermini64.exe", "potplayer64.exe", "video.ui.exe", "microsoft.media.player.exe", "netflix.exe",
                 "powerpnt.exe", "acrord32.exe", "acrobat.exe", "zoom.exe", "teams.exe", "ms-teams.exe",
                 "discord.exe", "spotify.exe", "obs64.exe"}


def ruta_presentmon():
    """Dónde está PresentMon: junto a Brooh (carpeta 'herramientas') o el que Brooh descargó."""
    for carpeta in (Path(__file__).resolve().parent / "herramientas", CARPETA_PRESENTMON):
        if carpeta.exists():
            for archivo in sorted(carpeta.glob("PresentMon*.exe"), reverse=True):
                return archivo
    return None


def tengo_permiso_fps():
    """Medir FPS usa el 'rastreo de eventos' de Windows: hay que ser administrador o estar en el grupo
    'Usuarios del registro de rendimiento' (S-1-5-32-559)."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        if ctypes.windll.shell32.IsUserAnAdmin():
            return True
        salida = subprocess.run(["whoami", "/groups", "/fo", "csv", "/nh"], capture_output=True, text=True,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=10).stdout
        return "S-1-5-32-559" in salida
    except Exception:
        return False


def pedir_permiso_fps():
    """Una sola vez: te agrega al grupo 'Usuarios del registro de rendimiento' (Windows pide confirmar).
    Después hay que cerrar sesión y volver a entrar."""
    import ctypes
    usuario = f"{os.environ.get('USERDOMAIN', '')}\\{os.environ.get('USERNAME', '')}".strip("\\")
    comando = f"-NoProfile -WindowStyle Hidden -Command \"Add-LocalGroupMember -SID 'S-1-5-32-559' -Member '{usuario}'\""
    resultado = ctypes.windll.shell32.ShellExecuteW(None, "runas", "powershell.exe", comando, None, 0)
    return resultado > 32                     # > 32 = Windows lo aceptó (dijiste que sí)


class DescargaPresentMon(QThread):
    """Descarga PresentMon (gratis, de Intel) desde su página oficial en GitHub a ~/.brooh/PresentMon."""
    terminado = Signal(str, str)              # (ruta, error)

    def run(self):
        import urllib.request
        try:
            solicitud = urllib.request.Request("https://api.github.com/repos/GameTechDev/PresentMon/releases/latest",
                                               headers={"User-Agent": "Brooh/1.0", "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(solicitud, timeout=15) as respuesta:
                version = json.loads(respuesta.read().decode("utf-8"))
            archivo = next((a for a in version.get("assets", []) if a["name"].lower().startswith("presentmon")
                            and a["name"].lower().endswith("x64.exe")), None)
            if archivo is None:
                self.terminado.emit("", "No encontré PresentMon en la página oficial")
                return
            CARPETA_PRESENTMON.mkdir(parents=True, exist_ok=True)
            destino = CARPETA_PRESENTMON / archivo["name"]
            temporal = destino.with_suffix(".descargando")
            with urllib.request.urlopen(archivo["browser_download_url"], timeout=60) as respuesta, open(temporal, "wb") as salida:
                shutil.copyfileobj(respuesta, salida)
            temporal.replace(destino)
            self.terminado.emit(str(destino), "")
        except Exception as error:
            self.terminado.emit("", str(error))


def ventana_en_pantalla_completa():
    """¿La ventana de adelante tapa TODO su monitor (video, juego, presentación)?
    Devuelve (id del programa, rectángulo del monitor) o None. El escritorio no cuenta."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        ventana = user32.GetForegroundWindow()
        if not ventana:
            return None
        clase = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(ventana, clase, 64)
        if clase.value in ("Progman", "WorkerW", "Shell_TrayWnd"):
            return None
        rect = wintypes.RECT()
        user32.GetWindowRect(ventana, ctypes.byref(rect))

        class INFO_MONITOR(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                        ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]
        info = INFO_MONITOR()
        info.cbSize = ctypes.sizeof(INFO_MONITOR)
        user32.GetMonitorInfoW(user32.MonitorFromWindow(ventana, 2), ctypes.byref(info))
        m = info.rcMonitor
        if not (rect.left <= m.left and rect.top <= m.top and rect.right >= m.right and rect.bottom >= m.bottom):
            return None
        # Una ventana maximizada normal tiene barra de título; un video, juego o presentación en pantalla completa no.
        # (Así no se confunde cuando la barra de tareas se oculta sola y lo maximizado tapa todo el monitor.)
        WS_CAPTION = 0x00C00000
        estilo = user32.GetWindowLongW(ventana, -16)            # -16 = GWL_STYLE
        if estilo & WS_CAPTION == WS_CAPTION:
            return None
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(ventana, ctypes.byref(pid))
        if pid.value == os.getpid():                    # una ventana de Brooh no cuenta
            return None
        return pid.value, QRect(m.left, m.top, m.right - m.left, m.bottom - m.top)
    except Exception:
        return None


MODOS_ISLAS_ARRIBA = [("siempre", "Siempre visibles", "Las islas siempre están, aunque haya ventanas arriba."),
                      ("discretas", "Discretas", "Se guardan en rayitas; lleva el mouse arriba para verlas."),
                      ("escondidas", "Escondidas", "Desaparecen mientras esa ventana esté adelante.")]


def ventana_ocupa_zona(zona):
    """¿La ventana de adelante (Chrome, Word...) tiene su parte de arriba dentro de 'zona' (en la pantalla)?
    Se usa para guardar las islas y no tapar pestañas ni barras de título."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        ventana = user32.GetForegroundWindow()
        if not ventana or user32.IsIconic(ventana) or not user32.IsWindowVisible(ventana):
            return False
        clase = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(ventana, clase, 64)
        if clase.value in ("Progman", "WorkerW", "Shell_TrayWnd"):
            return False
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(ventana, ctypes.byref(pid))
        if pid.value == os.getpid():                       # las ventanas de Brooh no cuentan
            return False
        rect = wintypes.RECT()
        # El borde "real" (sin la sombra invisible que Windows 10/11 agrega alrededor de las ventanas)
        if ctypes.windll.dwmapi.DwmGetWindowAttribute(ventana, 9, ctypes.byref(rect), ctypes.sizeof(rect)) != 0:
            user32.GetWindowRect(ventana, ctypes.byref(rect))
        return QRect(rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top).intersects(zona)
    except Exception:
        return False


def juego_en_pantalla():
    """¿Hay un juego en pantalla completa? Devuelve el nombre del programa (ej. 'valorant.exe') o None.
    Juego = la ventana de adelante tapa todo el monitor y no es el escritorio, un navegador ni un reproductor."""
    if sys.platform != "win32":
        return None
    completa = ventana_en_pantalla_completa()
    if completa is None:
        return None
    try:
        import psutil
        nombre = psutil.Process(completa[0]).name()
        return None if nombre.lower() in NO_SON_JUEGOS else nombre
    except Exception:
        return None


class LectorFPS(QThread):
    """Modo juego: cuando hay un juego en pantalla completa, corre PresentMon y cuenta sus cuadros por segundo."""
    fps = Signal(dict)

    def __init__(self):
        super().__init__()
        self.seguir = True
        self.proceso = None
        self.tiempos = {}                      # programa -> [(hora, ms entre cuadros), ...]
        self.candado = threading.Lock()

    def leer_salida(self, proceso):
        """Lee lo que escribe PresentMon (una fila CSV por cada cuadro del juego)."""
        columnas = None
        for linea in proceso.stdout:
            partes = linea.strip().split(",")
            if columnas is None:
                if "Application" in partes and "MsBetweenPresents" in partes:
                    columnas = (partes.index("Application"), partes.index("MsBetweenPresents"))
                continue
            try:
                programa, ms = partes[columnas[0]].lower(), float(partes[columnas[1]])
            except (ValueError, IndexError):
                continue
            with self.candado:
                lista = self.tiempos.setdefault(programa, [])
                lista.append((time.monotonic(), ms))
                if len(lista) > 2000:
                    del lista[:1000]

    def arrancar(self, ruta):
        if self.proceso is not None and self.proceso.poll() is None:
            return
        self.proceso = subprocess.Popen(
            [str(ruta), "--output_stdout", "--session_name", "BroohFPS", "--stop_existing_session",
             "--no_track_display", "--no_track_input", "--no_track_gpu"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        threading.Thread(target=self.leer_salida, args=(self.proceso,), daemon=True).start()

    def detener(self):
        if self.proceso is not None:
            try:
                self.proceso.terminate()
                self.proceso.wait(3)
            except Exception:
                pass
            self.proceso = None
        with self.candado:
            self.tiempos.clear()

    def run(self):
        while self.seguir:
            juego = juego_en_pantalla()
            datos = {"juego": juego, "fps": None, "estado": "ok"}
            if juego:
                ruta = ruta_presentmon()
                if ruta is None:
                    datos["estado"] = "sin_presentmon"
                elif not tengo_permiso_fps():
                    datos["estado"] = "sin_permiso"
                else:
                    try:
                        self.arrancar(ruta)
                    except Exception as error:
                        registro.info("PresentMon no arrancó: %s", error)
                        datos["estado"] = "error"
                    ahora = time.monotonic()
                    with self.candado:
                        recientes = [ms for hora, ms in self.tiempos.get(juego.lower(), []) if ahora - hora < 1.0]
                    if recientes:
                        datos["fps"] = 1000.0 / (sum(recientes) / len(recientes))
            else:
                self.detener()                  # sin juego, PresentMon descansa
            self.fps.emit(datos)
            for _ in range(5):
                if not self.seguir:
                    break
                self.msleep(100)
        self.detener()


class BarraJuego(QWidget):
    """La barra de FPS en la esquina mientras juegas. Los clics la atraviesan (no estorba al juego)."""
    ANCHO, ALTO = 372, 58

    def __init__(self, brooh):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.brooh = brooh
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        siempre_visible_en_mac(self)
        self.setFixedSize(self.ANCHO + 16, self.ALTO + 16)
        self.datos = {}
        self.visible = 0.0
        self.fuente_chica = QFont(FUENTE_UI, 7)
        self.fuente_valor = QFont(FUENTE_UI, 10, QFont.DemiBold)
        self.fuente_fps = QFont(FUENTE_UI, 15, QFont.Bold)
        pantalla = QGuiApplication.primaryScreen().geometry()
        self.move(pantalla.left() + 8, pantalla.top() + 8)
        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self.paso)
        self.reloj.start(33)

    def al_llegar(self, datos):
        self.datos = datos

    def paso(self):
        meta = 1.0 if self.datos.get("juego") else 0.0
        self.visible += (meta - self.visible) * 0.15
        if self.visible > 0.01 and not self.isVisible():
            self.show()
        elif self.visible <= 0.01 and self.isVisible():
            self.hide()
        if self.isVisible():
            self.update()

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        pintor.setOpacity(suave(self.visible))
        caja = QRectF(8, 8, self.ANCHO, self.ALTO)
        forma = QPainterPath()
        forma.addRoundedRect(caja, 18, 18)
        for capa in range(3):
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(0, 0, 0, 30 - capa * 9))
            pintor.drawPath(forma.translated(0, 1.5 + capa * 1.5))
        fondo = QLinearGradient(caja.topLeft(), caja.bottomLeft())
        fondo.setColorAt(0, QColor(30, 31, 38, 240))
        fondo.setColorAt(1, QColor(19, 20, 25, 240))
        pintor.setBrush(fondo)
        pintor.setPen(QPen(QColor(255, 255, 255, 16), 1))
        pintor.drawPath(forma)
        rendimiento = self.brooh.rendimiento if self.brooh is not None else {}
        fps = self.datos.get("fps")
        estado = self.datos.get("estado")
        if fps is not None:
            texto_fps, color_fps = f"{round(fps)}", (QColor(93, 202, 120) if fps >= 60 else QColor(240, 190, 70) if fps >= 30 else QColor(235, 90, 80))
        else:
            texto_fps = "—"
            color_fps = QColor(235, 238, 245)
        tarjetas = [("FPS", texto_fps, None, color_fps)]
        for clave, nombre in (("cpu", "CPU"), ("gpu", "GPU"), ("ram", "RAM")):
            valor = rendimiento.get(clave)
            tarjetas.append((nombre, "—" if valor is None else f"{round(valor)}%", valor, COLORES_RENDIMIENTO[clave]))
        x = caja.left() + 7
        anchos = [96, 82, 82, 82]
        for (nombre, valor, porcentaje, color), ancho in zip(tarjetas, anchos):
            tarjeta = QRectF(x, caja.top() + 7, ancho, caja.height() - 14)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(255, 255, 255, 12))
            pintor.drawRoundedRect(tarjeta, 11, 11)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(QColor(150, 156, 170))
            pintor.drawText(QRectF(tarjeta.left() + 9, tarjeta.top() + 4, ancho - 12, 12), Qt.AlignLeft | Qt.AlignVCenter, nombre)
            pintor.setFont(self.fuente_fps if nombre == "FPS" else self.fuente_valor)
            pintor.setPen(color if nombre == "FPS" else QColor(235, 238, 245))
            pintor.drawText(QRectF(tarjeta.left() + 9, tarjeta.top() + 15, ancho - 12, 20), Qt.AlignLeft | Qt.AlignVCenter, valor)
            if nombre == "FPS" and fps is None and estado in ("sin_presentmon", "sin_permiso"):
                pintor.setFont(self.fuente_chica)
                pintor.setPen(QColor(150, 156, 170))
                pintor.drawText(QRectF(tarjeta.left() + 34, tarjeta.top() + 15, ancho - 38, 20), Qt.AlignLeft | Qt.AlignVCenter,
                                "falta permiso" if estado == "sin_permiso" else "falta PresentMon")
            if porcentaje is not None:
                riel = QRectF(tarjeta.left() + 9, tarjeta.bottom() - 7, ancho - 18, 3)
                pintor.setBrush(QColor(255, 255, 255, 22))
                pintor.drawRoundedRect(riel, 1.5, 1.5)
                pintor.setBrush(color)
                pintor.drawRoundedRect(QRectF(riel.left(), riel.top(), riel.width() * limitar(porcentaje / 100), 3), 1.5, 1.5)
            x += ancho + 6
        pintor.end()


def color_de_portada(imagen):
    """El color 'con más vida' de una portada (para pintar la isla de música con él). None si no hay portada."""
    if imagen is None or imagen.isNull():
        return None
    chica = imagen.scaled(16, 16, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    mejor, puntos = None, -1.0
    for y in range(16):
        for x in range(16):
            c = chica.pixelColor(x, y)
            puntos_c = c.hsvSaturationF() * 0.7 + c.valueF() * 0.3        # colorido y no muy oscuro
            if puntos_c > puntos:
                mejor, puntos = c, puntos_c
    color = QColor.fromHsvF(max(0.0, mejor.hsvHueF()), min(0.85, max(0.45, mejor.hsvSaturationF())),
                            max(0.80, mejor.valueF()))
    return color


def formato_tiempo(segundos):
    """125 -> '2:05'"""
    segundos = max(0, int(segundos))
    return f"{segundos // 60}:{segundos % 60:02d}"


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
    """Cada segundo pregunta a Windows qué está sonando en una app de MÚSICA (Spotify, Reproductor multimedia...;
    nada de videos del navegador): título, artista, portada, si está sonando y por dónde va.
    También le manda ⏮ ⏯ ⏭. No necesita tu cuenta de Spotify."""
    cambio = Signal(dict)

    def __init__(self):
        super().__init__()
        self.ordenes = queue.Queue()                  # "anterior", "pausa", "siguiente" o ("posicion", segundos)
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
            sesion = None
            try:                                         # solo apps de música; primero la que está sonando
                musica = [m for m in gestor.get_sessions() if es_app_de_musica(m.source_app_user_model_id)]
                musica.sort(key=lambda m: int(m.get_playback_info().playback_status) != 4)
                sesion = musica[0] if musica else None
            except Exception as error:
                registro.debug("Sesiones de música: %s", error)
            try:
                while not self.ordenes.empty():
                    orden = self.ordenes.get_nowait()
                    if sesion is None:
                        continue
                    if isinstance(orden, tuple) and orden[0] == "posicion":   # adelantar / atrasar la canción
                        await sesion.try_change_playback_position_async(int(orden[1] * 10_000_000))   # en "ticks" de 100 ns
                    else:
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


_FOCOS = []                                     # las ventanas de bordes azules abiertas ahora


class VentanaFoco(QWidget):
    """Un brillo azul suave en las orillas de un monitor mientras estás en modo enfoque.
    No tapa nada: es transparente al mouse (los clics pasan) y no sale en capturas de pantalla."""

    def __init__(self, pantalla):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        siempre_visible_en_mac(self)
        self.setGeometry(pantalla.geometry())
        self.color, self.intensidad = QColor(91, 155, 224), 0.5
        self.opacidad = 0.0
        self.setWindowOpacity(0.0)
        _FOCOS.append(self)
        if sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.user32.SetWindowDisplayAffinity(int(self.winId()), 0x11)   # fuera de capturas
            except Exception:
                pass

    def poner_opacidad(self, valor):
        if abs(valor - self.opacidad) < 0.004:
            return
        self.opacidad = valor
        if valor <= 0.01:
            self.hide()
        else:
            if not self.isVisible():
                self.show()
            self.setWindowOpacity(valor)

    def poner_luz(self, color, intensidad):
        if color != self.color or abs(intensidad - self.intensidad) > 0.005:
            self.color, self.intensidad = QColor(color), intensidad
            self.update()

    def quitar(self):
        if self in _FOCOS:
            _FOCOS.remove(self)
        self.close()
        self.deleteLater()

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        pintor.translate(w / 2, h / 2)
        pintor.scale(w / 2, h / 2)                   # un círculo de radio 1 = un óvalo del tamaño del monitor
        degradado = QRadialGradient(QPointF(0, 0), 1.42)
        maximo = int(255 * limitar(self.intensidad, 0, 0.7))           # el centro (≈56 %) siempre queda limpio
        degradado.setColorAt(0.0, con_transparencia(self.color, 0))
        degradado.setColorAt(0.56, con_transparencia(self.color, 0))
        degradado.setColorAt(0.72, con_transparencia(self.color, int(maximo * 0.45)))
        degradado.setColorAt(1.0, con_transparencia(self.color.darker(115), maximo))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(degradado)
        pintor.drawRect(QRectF(-1, -1, 2, 2))


class LectorMusicaMac(QThread):
    """Mac: cada segundo pregunta a Spotify (o a la app Música) qué suena, con AppleScript.
    Mismas señales y órdenes que el de Windows, así el resto de Brooh no cambia."""
    cambio = Signal(dict)
    SCRIPT = {
        "Spotify": ('if application "Spotify" is running then tell application "Spotify" to return (player state as text) '
                    '& "|" & name of current track & "|" & artist of current track & "|" & player position & "|" '
                    '& (duration of current track) / 1000 & "|" & artwork url of current track'),
        "AppleMusic": ('if application "Music" is running then tell application "Music" to return (player state as text) '
                       '& "|" & name of current track & "|" & artist of current track & "|" & player position & "|" '
                       '& duration of current track & "|"'),
    }
    ORDENES = {"anterior": "previous track", "pausa": "playpause", "siguiente": "next track"}

    def __init__(self):
        super().__init__()
        self.ordenes = queue.Queue()
        self.seguir = True
        self.portadas = {}

    def portada(self, url):
        if not url or url in self.portadas:
            return self.portadas.get(url)
        try:
            import urllib.request
            self.portadas[url] = urllib.request.urlopen(url, timeout=4).read()
        except Exception:
            self.portadas[url] = None
        return self.portadas[url]

    def run(self):
        while self.seguir:
            datos = {"disponible": True, "hay": False}
            for app, script in self.SCRIPT.items():
                partes = applescript(script).split("|")
                if len(partes) < 5 or not partes[1]:
                    continue
                estado, titulo, artista, posicion, duracion = partes[:5]
                datos = {"disponible": True, "hay": True, "app": app, "titulo": titulo, "artista": artista,
                         "sonando": estado.strip().lower() == "playing",
                         "posicion": float(posicion.replace(",", ".") or 0), "duracion": float(duracion.replace(",", ".") or 0),
                         "portada": self.portada(partes[5].strip()) if len(partes) > 5 else None}
                if datos["sonando"]:
                    break
            while not self.ordenes.empty():
                orden = self.ordenes.get_nowait()
                if not datos.get("hay"):
                    continue
                nombre = "Music" if datos["app"] == "AppleMusic" else "Spotify"
                if isinstance(orden, tuple) and orden[0] == "posicion":
                    applescript(f'tell application "{nombre}" to set player position to {orden[1]:.1f}')
                elif orden in self.ORDENES:
                    applescript(f'tell application "{nombre}" to {self.ORDENES[orden]}')
            self.cambio.emit(datos)
            for _ in range(10):
                if not self.seguir:
                    break
                time.sleep(0.1)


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
        siempre_visible_en_mac(self)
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

        # Modo enfoque (cuando le dices a Brooh qué vas a hacer)
        self.tema, self.clave_tema, self.minutos_sesion = None, None, 0
        self.proxima_pausa, self.indice_pausa = MINUTOS_ENTRE_PAUSAS * 60, 0
        self.ms_mirar, self.distraido_desde, self.ultima_distraccion = 0, None, -1e9
        self.focos, self.foco, self.hay_completa = [], 0.0, False
        self.ms_auto_cerrar, self.registrado = 0, False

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

        self.fuente = QFont(FUENTE_UI, 9)
        self.fuente_chica = QFont(FUENTE_UI, 8)
        self.fuente_negrita = QFont(FUENTE_UI, 9, QFont.DemiBold)
        self.fuente_etiqueta = QFont(FUENTE_UI, 7, QFont.Bold)
        self.fuente_reloj = QFont(FUENTE_UI, 15, QFont.Bold)
        self.fuente_reloj_chica = QFont(FUENTE_UI, 11, QFont.Bold)
        self.fuente_titulo = QFont(FUENTE_UI, 11, QFont.Bold)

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
        if self.tema:                                  # modo enfoque: una sola sesión del largo que dijiste
            return self.minutos_sesion * 60, 5 * 60
        enfoque, descanso = RITMOS.get(self.ritmo, self.personal)
        return enfoque * 60, descanso * 60

    def empezar(self):
        if self.ritmo == "cinco":                      # "Solo 5 minutos" no cambia tus ajustes guardados
            self.paso, self.sesion = "corriendo", 1
            self.iniciar_fase("enfoque")
            return
        self.ajustes.setValue("ritmo", self.ritmo)
        self.ajustes.setValue("enfoque", self.personal[0])
        self.ajustes.setValue("descanso", self.personal[1])
        self.ajustes.setValue("sesiones", self.sesiones)
        self.ajustes.setValue("alarma", self.alarma)
        self.paso, self.sesion = "corriendo", 1
        self.iniciar_fase("enfoque")
        registro.info("Pomodoro: empieza (%s)", self.ritmo)

    def empezar_sesion(self, tema, clave, minutos, recuerdo=""):
        """Modo enfoque: 'Matemática' por 60 min, con pausas del cuerpo y los bordes azules."""
        self.tema, self.clave_tema, self.minutos_sesion = tema, clave, minutos
        self.sesiones, self.sesion, self.paso = 1, 1, "corriendo"
        self.proxima_pausa, self.indice_pausa = MINUTOS_ENTRE_PAUSAS * 60, 0
        self.ms_auto_cerrar, self.registrado = 0, False
        self.iniciar_fase("enfoque")
        if not self.focos:
            self.focos = [VentanaFoco(pantalla) for pantalla in QGuiApplication.screens()]
        self.aviso = recuerdo or ("Solo 5 min: ¡empezar es lo más difícil!" if minutos <= 5 else f"¡A darle con {tema}!")
        self.ms_aviso = 4000

    def minutos_hechos(self):
        if self.paso == "terminado":
            return round(self.duracion_fase / 60)
        if self.paso == "corriendo" and self.fase == "enfoque":
            return round((self.duracion_fase - self.restante()) / 60)
        return 0

    def cuidar(self, texto):
        """Una pausa del cuerpo o una pregunta: en la isla si la ves; si estás con Brooh, en su burbuja."""
        if self.isVisible():
            self.aviso, self.ms_aviso = texto, SEGUNDOS_AVISO * 1000
            if self.enrollada:
                self.enrollada, self.reenrollar = False, True
        else:
            self.brooh.decir(texto, segundos=6, importante=True)
        if getattr(self.brooh, "bandeja", None) is not None and not self.brooh.config.get("no_molestar"):
            self.brooh.bandeja.showMessage("Brooh", texto, QSystemTrayIcon.Information, 4000)

    def revisar_enfoque(self):
        """Cada paso: ¿toca una pausa del cuerpo? ¿te distrajiste? ¿hay algo en pantalla completa?"""
        corriendo = self.paso == "corriendo" and self.fase == "enfoque" and self.pausa is None
        if corriendo:
            hecho = self.duracion_fase - self.restante()
            if hecho >= self.proxima_pausa:
                self.proxima_pausa += MINUTOS_ENTRE_PAUSAS * 60
                if self.restante() > 60:               # al final no: ya casi terminas
                    self.cuidar(PAUSAS_CUIDADO[self.indice_pausa % len(PAUSAS_CUIDADO)])
                    self.indice_pausa += 1
        self.ms_mirar -= MS_POR_PASO
        if self.ms_mirar <= 0:
            self.ms_mirar = 1000
            self.hay_completa = ventana_en_pantalla_completa() is not None
            titulo = titulo_ventana_adelante().lower() if corriendo else ""
            if any(palabra in titulo for palabra in DISTRACCIONES):
                ahora = time.monotonic()
                if self.distraido_desde is None:
                    self.distraido_desde = ahora
                elif ahora - self.distraido_desde > 30 and ahora - self.ultima_distraccion > 600:
                    self.ultima_distraccion = ahora
                    self.cuidar(f"¿Sigues con {self.tema}?")
            else:
                self.distraido_desde = None
        # los bordes azules: solo mientras te enfocas (no en pausa, ni con un video o juego en pantalla completa)
        meta = 1.0 if corriendo and not self.hay_completa and self.brooh.config.get("pantalla_foco", True) else 0.0
        if abs(meta - self.foco) > 0.002:
            self.foco += (meta - self.foco) * 0.05
            if abs(meta - self.foco) < 0.01:
                self.foco = meta
            for foco in self.focos:
                foco.poner_opacidad(self.foco)
            if meta > 0 and self.isVisible():
                self.raise_()                          # la isla siempre encima de los bordes

    def quitar_focos(self):
        for foco in self.focos:
            foco.quitar()
        self.focos = []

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
        estudiado = 0
        if self.fase == "enfoque":                     # lo estudiado suma a tu día (racha y nivel) y a la tarea
            estudiado = round((self.duracion_fase - self.restante()) / 60)
            if estudiado > 0:
                self.brooh.registrar("enfoque", estudiado)
            if getattr(self, "tarea_id", None):
                self.brooh.sumar_minutos_tarea(self.tarea_id, estudiado)
        if self.fase == "enfoque" and self.tema:      # modo enfoque: terminó tu sesión
            self.paso, self.pausa = "terminado", 0.0
            self.brooh.al_terminar_enfoque(self.tema, self.clave_tema, estudiado)
            self.registrado = True
            self.avisar(f"¡{texto_duracion(estudiado)} de {self.tema}!")
            self.brooh.lanzar_confeti(None, 25)
            self.ms_auto_cerrar = 4500                 # y Brooh te pregunta en qué te quedaste
            return
        if self.fase == "enfoque":
            if self.sesion >= self.sesiones:           # era la última: ¡terminaste!
                self.paso, self.pausa = "terminado", 0.0
                registro.info("Pomodoro: terminado (%d sesiones)", self.sesiones)
                minutos = self.sesiones * self.duraciones()[0] // 60
                self.avisar("¡Terminaste!",
                            f"¡Terminaste! {self.sesiones} {'sesión' if self.sesiones == 1 else 'sesiones'} · {minutos} min de estudio")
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
        if not self.isVisible() and not self.cerrando:      # estabas con Brooh: la isla regresa a avisarte
            if self.brooh.ventanilla is None:
                self.mostrar()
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
        for clave, nombre in (("spotify", "Spotify"), ("zunemusic", "Reproductor"), ("applemusic", "Apple Music"),
                              ("itunes", "iTunes"), ("amazonmusic", "Amazon Music"), ("deezer", "Deezer"),
                              ("tidal", "Tidal"), ("music", "Música")):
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
            zonas["m_app"] = QRectF(musica.left() + 10, musica.top() + 10, musica.width() - 20, 36)   # abre Spotify
            if self.musica.get("duracion", 0.0) > 0:
                zonas["m_progreso"] = QRectF(musica.left() + 10, musica.bottom() - 30, musica.width() - 20, 16)
        botones = ("t_otra", "t_parar") if self.paso == "terminado" else ("t_pausa", "t_saltar", "t_parar")
        for k, nombre in enumerate(botones):
            zonas[nombre] = QRectF(reloj.left() + 92 + k * 28, reloj.bottom() - 32, 24, 22)
        centro = r.center().x()
        for k, nombre in enumerate(("diseno", "enrollar", "volver_brooh", "cerrar")):
            zonas[nombre] = QRectF(centro + (k - 1.5) * 30 - 12, r.bottom() - 32, 24, 24)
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
            if self.tema:                              # otra sesión igual
                self.empezar_sesion(self.tema, self.clave_tema, self.minutos_sesion)
            else:
                self.empezar()
        elif zona == "empezar":
            self.empezar()
        elif zona == "t_pausa":
            self.alternar_pausa()
        elif zona == "t_saltar":
            self.siguiente_fase(avisar=False)
        elif zona == "t_parar" and self.tema:          # modo enfoque: terminar aquí (se guarda lo que hiciste)
            self.cerrar()
        elif zona == "t_parar":
            self.paso = "elegir"
            if self.ritmo == "cinco":                  # volver a tu ritmo de siempre
                self.ritmo = str(self.ajustes.value("ritmo", "clasico"))
        elif zona == "diseno":
            claves = [c for c, _ in DISENOS_ISLA]
            self.diseno = claves[(claves.index(self.diseno) + 1) % len(claves)]
            self.ajustes.setValue("diseno", self.diseno)
            self.aviso, self.ms_aviso = dict(DISENOS_ISLA)[self.diseno], 1500
        elif zona == "m_progreso":
            barra = self.zonas(False).get("m_progreso")
            punto = getattr(self, "punto_soltado", None)
            if barra is not None and punto is not None:
                segundos = limitar((punto.x() - barra.left()) / barra.width()) * self.musica.get("duracion", 0.0)
                self.lector.ordenes.put(("posicion", segundos))
                self.musica["posicion"], self.musica_hora = segundos, time.monotonic()
        elif zona == "m_app":
            abrir_app_de_musica(self.musica.get("app", ""))
        elif zona == "volver_brooh":
            self.esconder_para_brooh()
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
        self.punto_soltado = evento.position()
        if zona and zona == self.zona_presionada:
            self.accion_zona(zona)
        self.zona_presionada = None

    def leaveEvent(self, evento):
        self.zona_bajo_mouse = None

    def mostrar(self):
        self.enrollada = False
        self.show()
        self.raise_()
        self.brooh.esconderse()                    # Brooh vuelve a ser la isla

    def esconder_para_brooh(self):
        """'Volver a Brooh': la isla se esconde (el Pomodoro y la música siguen) y Brooh regresa para que uses
        sus herramientas. El botón ⏱ de Brooh (o el aviso al terminar el periodo) te trae de vuelta."""
        self.hide()
        self.brooh.reaparecer()

    def cerrar(self):
        self.cerrando = True
        self.enrollada = False

    def terminar_de_cerrar(self):
        if self.tema and not self.registrado:          # cerraste antes de tiempo: igual cuenta lo que hiciste
            minutos = self.minutos_hechos()
            if minutos > 0:
                self.brooh.registrar("enfoque", minutos)
                self.brooh.al_terminar_enfoque(self.tema, self.clave_tema, minutos)
            self.registrado = True
        self.quitar_focos()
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
        if self.tema:
            self.revisar_enfoque()
        if self.ms_auto_cerrar > 0:
            self.ms_auto_cerrar -= MS_POR_PASO
            if self.ms_auto_cerrar <= 0 and not self.cerrando:
                self.cerrar()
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
        elif dibujo == "brooh":                      # un mandito: "volver a Brooh"
            pintor.setBrush(Qt.NoBrush)
            mandito = QPainterPath()
            mandito.moveTo(c + QPointF(-5.5, -3.5))
            mandito.lineTo(c + QPointF(5.5, -3.5))
            mandito.lineTo(c + QPointF(4, 3.5))
            mandito.lineTo(c + QPointF(-4, 3.5))
            mandito.closeSubpath()
            pintor.drawPath(mandito)
            pintor.setBrush(color)
            pintor.setPen(Qt.NoPen)
            pintor.drawEllipse(c + QPointF(-2, -0.5), 0.9, 0.9)
            pintor.drawEllipse(c + QPointF(2, -0.5), 0.9, 0.9)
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
        for zona, dibujo in (("diseno", "diseno"), ("enrollar", "enrollar"), ("volver_brooh", "brooh"), ("cerrar", "cerrar")):
            self.boton(pintor, zona, self.zonas(False)[zona], dibujo)
        ayudas = {"diseno": "Cambiar el diseño", "enrollar": "Enrollar (no estorba)",
                  "volver_brooh": "Volver a Brooh (el reloj sigue)", "cerrar": "Terminar",
                  "m_app": "Abrir la app de música", "m_progreso": "Adelantar o atrasar la canción"}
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
                titulo, detalle = "Sin música", "Abre Spotify y pon algo\npara estudiar"   # (solo apps de música)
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
        if self.zona_bajo_mouse == "m_app":
            detalle = f"Abrir en {nombre_de_app(self.musica.get('app'))}  ↗"
            pintor.setPen(COLOR_LUZ)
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
            texto = self.texto_tiempo()
            pintor.setFont(self.fuente_reloj if len(texto) <= 5 else self.fuente_reloj_chica)   # "1:00:00" cabe
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(anillo, Qt.AlignCenter, texto)
        x = caja.left() + 92
        pintor.setFont(self.fuente_etiqueta)
        pintor.setPen(color)
        terminado = self.paso == "terminado"
        pintor.drawText(QRectF(x, caja.top() + 16, caja.right() - x - 6, 14), Qt.AlignLeft,
                        "¡TERMINASTE!" if terminado else ("EN PAUSA" if self.pausa is not None else
                                                          (self.tema.upper()[:22] if self.tema else NOMBRE_FASE[self.fase])))
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        linea = f"{self.sesiones} de {self.sesiones} sesiones" if terminado else f"Sesión {self.sesion} de {self.sesiones}"
        if self.tema:                                   # modo enfoque: cuándo te toca la próxima pausa
            falta = (self.proxima_pausa - (self.duracion_fase - self.restante())) / 60
            proxima = PAUSAS_CUIDADO[self.indice_pausa % len(PAUSAS_CUIDADO)].split()[0]
            linea = ("¡Lo lograste!" if terminado else
                     (f"{proxima} en {max(1, math.ceil(falta))} min" if self.restante() - falta * 60 > 60
                      else "Ya casi terminas"))
        if getattr(self, "tarea_texto", None):          # estudiando para una tarea: se ve cuál
            linea += f" · {self.tarea_texto}"
        pintor.drawText(QRectF(x, caja.top() + 31, caja.right() - x - 6, 14), Qt.AlignLeft,
                        pintor.fontMetrics().elidedText(linea, Qt.ElideRight, int(caja.right() - x - 6)))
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
            tiempo = ("‖ " if self.pausa is not None else "") + self.texto_tiempo()
            pintor.drawText(QRectF(x, r.top(), 70, r.height() - 2), Qt.AlignLeft | Qt.AlignVCenter, tiempo)
            x += pintor.fontMetrics().horizontalAdvance(tiempo) + 8
            pintor.setFont(self.fuente_etiqueta)
            pintor.setPen(color)
            nombre = self.tema.upper()[:16] if self.tema else NOMBRE_FASE[self.fase].split()[0]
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

# ==================================================================
#  VENTANAS DE BROOH: Ajustes y Políticas (mismo estilo de vidrio 3D)
# ==================================================================
ESCALAS = [("pequeno", "Pequeño", 0.85), ("estandar", "Estándar", 1.0), ("grande", "Grande", 1.25), ("ultra", "Ultra", 1.5)]
POLITICAS_VERSION = "2026-12-04"                 # 1.0 Beta 3: se agregó Brooh IA (se piden otra vez)
URL_POLITICAS = "https://github.com/AlanMartinezzzz/MyBrooh/blob/main/docs/politicas.md"
URL_REPORTAR = "https://github.com/AlanMartinezzzz/MyBrooh/issues/new"


def factor_de_escala(clave):
    return next((f for c, _, f in ESCALAS if c == clave), 1.0)


def reiniciar_brooh():
    """Cierra Brooh y lo vuelve a abrir (para aplicar el tamaño nuevo)."""
    if getattr(sys, "frozen", False):
        QProcess.startDetached(sys.executable, sys.argv[1:])
    else:
        QProcess.startDetached(sys.executable, [str(Path(__file__).resolve())] + sys.argv[1:])
    QApplication.quit()


# ==================================================================
#  SONIDOS: clics "satisfactorios" hechos con matemáticas (no hay archivos que descargar)
# ==================================================================
CARPETA_SONIDOS = CARPETA_DATOS / "sonidos"
VERSION_SONIDOS = 2                     # si cambias la receta, sube este número para que se vuelvan a crear


def _onda(duracion, muestra):
    """Crea un sonido: 'muestra(t)' devuelve la amplitud (-1..1) en el segundo t. 44.1 kHz, 16 bits, mono."""
    import struct
    frecuencia = 44100
    total = int(duracion * frecuencia)
    datos = bytearray()
    for i in range(total):
        t = i / frecuencia
        valor = max(-1.0, min(1.0, muestra(t))) * min(1.0, (total - i) / (0.008 * frecuencia))   # se apaga suave al final
        datos += struct.pack("<h", int(valor * 32000))
    cabecera = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(datos), b"WAVE", b"fmt ", 16, 1, 1,
                           frecuencia, frecuencia * 2, 2, 16, b"data", len(datos))
    return cabecera + bytes(datos)


PAQUETES_SONIDO = [("suave", "Gota"), ("burbuja", "Burbuja"), ("madera", "Madera"), ("cristal", "Cristal"),
                   ("tecla", "Tecla")]
VOLUMENES_SONIDO = {"bajo": 0.45, "medio": 0.75, "alto": 1.0}


def _timbre(paquete):
    """Cada paquete es un 'instrumento': nota(frecuencia, t) → amplitud. Todos con ataque suave (sin chasquidos)
    y apagado rápido, para que sean agradables aunque los oigas cien veces."""
    import random
    azar = random.Random(11)
    ruido = [azar.uniform(-1, 1) for _ in range(2048)]
    ataque = lambda t: min(1.0, t / 0.003)              # 3 ms de entrada: nada de "clic" seco

    if paquete == "burbuja":                             # una burbujita: el tono sube un poquito
        def nota(f, t):
            return ataque(t) * math.sin(2 * math.pi * (f * 0.7 * t + f * 2.2 * t * t)) * math.exp(-t * 34)
        return nota, 0.11, 520
    if paquete == "madera":                              # "toc" de madera: corto y cálido
        def nota(f, t):
            cuerpo = math.sin(2 * math.pi * f * t) + 0.35 * math.sin(2 * math.pi * f * 2.76 * t)
            return ataque(t) * cuerpo * math.exp(-t * 55) * 0.8
        return nota, 0.09, 640
    if paquete == "cristal":                             # campanita muy suave
        def nota(f, t):
            return ataque(t) * (math.sin(2 * math.pi * f * t) + 0.25 * math.sin(2 * math.pi * f * 2.0 * t)) * math.exp(-t * 16) * 0.55
        return nota, 0.26, 1320
    if paquete == "tecla":                               # tecla suave de teclado (golpecito + tono grave)
        def nota(f, t):
            i = int(t * 44100)
            suave_ruido = (ruido[i % 2048] + ruido[(i + 1) % 2048] + ruido[(i + 2) % 2048]) / 3
            return ataque(t) * (0.55 * suave_ruido * math.exp(-t * 260) + 0.6 * math.sin(2 * math.pi * f * 0.5 * t) * math.exp(-t * 70))
        return nota, 0.07, 360

    def nota(f, t):                                      # "gota": redondita y grave (la de siempre, pero amable)
        return ataque(t) * math.sin(2 * math.pi * (f * t - f * 1.6 * t * t)) * math.exp(-t * 42)
    return nota, 0.1, 480


def _recetas(paquete="suave", volumen=0.75):
    nota, dur, f = _timbre(paquete)
    nivel = 0.42 * volumen                               # bajito por defecto: acompaña, no molesta

    def una(t):
        return nivel * nota(f, t)

    def tic(t):
        return nivel * 0.55 * nota(f * 1.25, t)

    def dos(f1, f2):
        def muestra(t):
            a = nota(f1, t)
            b = nota(f2, t - 0.055) if t > 0.055 else 0.0
            return nivel * 0.8 * (a * (1 if t < 0.055 else 0.4) + b)
        return muestra

    def exito(t):
        total = 0.0
        for i, factor in enumerate((1.0, 1.26, 1.5, 2.0)):
            t0 = t - i * 0.085
            if t0 > 0:
                total += nota(f * factor, t0) * (0.9 if i < 3 else 0.7)
        return nivel * 0.7 * total

    return {"clic": (dur, una), "tic": (dur * 0.7, tic), "encender": (dur + 0.07, dos(f, f * 1.5)),
            "apagar": (dur + 0.07, dos(f * 1.5, f)), "exito": (max(0.5, dur + 0.35), exito)}


class Sonidos:
    """Reproduce los sonidos de Brooh con lo que ya trae cada sistema (sin librerías extra):
    Windows → winsound · Mac → NSSound. Si algo falla, simplemente no suena (nunca traba a Brooh).
    Los .wav se crean la primera vez que eliges un paquete y volumen (después se reutilizan)."""

    def __init__(self, config):
        self.config = config
        self.archivos, self.mac = {}, {}
        self.efectos = {}
        self.ultimo = 0.0

    def archivo(self, nombre):
        paquete = self.config.get("sonido_estilo", "suave")
        volumen = self.config.get("volumen_sonidos", "medio")
        clave = (paquete, volumen, nombre)
        if clave not in self.archivos:
            try:
                CARPETA_SONIDOS.mkdir(parents=True, exist_ok=True)
                destino = CARPETA_SONIDOS / f"v{VERSION_SONIDOS}_{paquete}_{volumen}_{nombre}.wav"
                if not destino.exists():
                    duracion, muestra = _recetas(paquete, VOLUMENES_SONIDO.get(volumen, 0.75))[nombre]
                    destino.write_bytes(_onda(duracion, muestra))
                self.archivos[clave] = destino
            except Exception as error:
                registro.debug("Sin sonido %s: %s", clave, error)
                self.archivos[clave] = None
        return self.archivos[clave]

    def sonar(self, nombre="clic"):
        if not nombre or not self.config.get("sonidos", True):
            return
        ahora = time.monotonic()
        if ahora - self.ultimo < 0.05:                # dos clics pegados suenan a uno
            return
        self.ultimo = ahora
        archivo = self.archivo(nombre)
        if archivo is None:
            return
        try:
            if sys.platform == "win32":
                efecto = self.efectos.get(str(archivo))
                if efecto is None:
                    efecto = QSoundEffect()
                    efecto.setSource(QUrl.fromLocalFile(str(archivo)))
                    self.efectos[str(archivo)] = efecto
                efecto.play()
            elif ES_MAC:
                sonido = self.mac.get(str(archivo))
                if sonido is None:
                    from AppKit import NSSound
                    sonido = self.mac[str(archivo)] = NSSound.alloc().initWithContentsOfFile_byReference_(str(archivo), True)
                sonido.stop()
                sonido.play()
        except Exception as error:
            registro.debug("No sonó %s: %s", nombre, error)


class VentanaPintada(QWidget):
    """Base de las ventanas de Brooh: tarjeta de vidrio con sombra, encabezado para arrastrarla, ✕ para cerrar,
    y botones que se iluminan, se hunden al presionarlos y hacen "pop" al soltarlos."""
    ANCHO, ALTO, TITULO = 600, 420, ""

    def __init__(self, brooh):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        siempre_visible_en_mac(self)
        self.setMouseTracking(True)
        self.brooh = brooh
        self.setFixedSize(self.ANCHO + 40, self.ALTO + 40)
        self.encima = self.presionado = None
        self.arrastre = None
        self.rebote = {}
        self.k = 0.0                                   # animación de entrada
        self.fuente = QFont(FUENTE_UI, 10)
        self.fuente_chica = QFont(FUENTE_UI, 9)
        self.fuente_negrita = QFont(FUENTE_UI, 10, QFont.DemiBold)
        self.fuente_titulo = QFont(FUENTE_UI, 14, QFont.Bold)
        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self.paso)
        self.reloj.start(MS_POR_PASO)

    def tarjeta(self):
        return QRectF(20, 16, self.ANCHO, self.ALTO)

    def mostrar(self):
        pantalla = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        area = pantalla.availableGeometry()
        self.move(area.center().x() - self.width() // 2, area.center().y() - self.height() // 2)
        self.k = 0.0
        self.show()
        self.raise_()
        self.activateWindow()
        traer_brooh_al_frente()

    def paso(self):
        self.k += (1.0 - self.k) * 0.22
        for zona in list(self.rebote):
            self.rebote[zona] *= 0.86
            if self.rebote[zona] < 0.02:
                del self.rebote[zona]
        self.update()

    def zonas(self):
        t = self.tarjeta()
        return {"cerrar": QRectF(t.right() - 42, t.top() + 14, 26, 26)}

    def zona_en(self, punto):
        return next((z for z, r in self.zonas().items() if r.contains(punto)), None)

    def mousePressEvent(self, evento):
        if evento.button() != Qt.LeftButton:
            return
        self.presionado = self.zona_en(evento.position())
        if self.presionado is None and evento.position().y() < self.tarjeta().top() + 52:
            self.arrastre = evento.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, evento):
        if self.arrastre is not None:
            self.move(evento.globalPosition().toPoint() - self.arrastre)
            return
        self.encima = self.zona_en(evento.position())
        self.setCursor(Qt.PointingHandCursor if self.encima else Qt.ArrowCursor)

    def mouseReleaseEvent(self, evento):
        if self.arrastre is not None:
            self.arrastre = None
            return
        zona = self.zona_en(evento.position())
        if zona and zona == self.presionado:
            self.rebote[zona] = 1.0
            self.brooh.sonar(self.sonido_de(zona))
            self.al_tocar(zona, evento.position())
        self.presionado = None

    def keyPressEvent(self, evento):
        if evento.key() == Qt.Key_Escape:
            self.al_tocar("cerrar", QPointF())

    def sonido_de(self, zona):
        return "tic" if zona.startswith("sec=") or "=" in zona else "clic"

    def al_tocar(self, zona, punto):
        if zona == "cerrar":
            self.close()

    # --- dibujo común ---
    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        t = self.tarjeta()
        k = suave(limitar(self.k))
        pintor.setOpacity(k)
        c = t.center()
        pintor.translate(c)
        pintor.scale(0.96 + 0.04 * k, 0.96 + 0.04 * k)
        pintor.translate(-c)
        pintor.setPen(Qt.NoPen)
        for i in range(12, 0, -1):                       # sombra suave (ventana que flota)
            pintor.setBrush(QColor(0, 0, 0, 7))
            pintor.drawRoundedRect(t.adjusted(-i, -i + 6, i, i + 8), 22 + i, 22 + i)
        arriba, abajo = fondo_ventanas()
        cuerpo = QLinearGradient(t.topLeft(), t.bottomLeft())
        cuerpo.setColorAt(0, QColor(*arriba))
        cuerpo.setColorAt(1, QColor(*abajo))
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(color_ventana("vidrio", 22), 1))
        pintor.drawRoundedRect(t, 22, 22)
        pintor.setPen(QPen(color_ventana("vidrio", 34), 1))
        pintor.drawLine(QPointF(t.left() + 28, t.top() + 1), QPointF(t.right() - 28, t.top() + 1))
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(color_ventana("texto"))
        pintor.drawText(QRectF(t.left() + 24, t.top() + 12, 400, 30), Qt.AlignLeft | Qt.AlignVCenter, self.TITULO)
        cerrar = self.zonas()["cerrar"]
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color_ventana("vidrio", 30 if self.encima == "cerrar" else 12))
        pintor.drawEllipse(cerrar.center(), 13, 13)
        lapiz = QPen(color_ventana("texto"), 1.6)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        for dx, dy in ((-4, -4), (-4, 4)):
            pintor.drawLine(cerrar.center() + QPointF(dx, dy), cerrar.center() - QPointF(dx, dy))
        if ESTILO_ACTUAL == "pastel":                       # Pastel: unas estrellitas que titilan en la esquina
            for i, (dx, dy, r) in enumerate(((-70, 22, 3.2), (-96, 34, 2.2), (-120, 18, 1.6))):
                brillo = 0.5 + 0.5 * math.sin(time.monotonic() * 2 + i * 1.7)
                self.estrellita(pintor, QPointF(t.right() + dx, t.top() + dy), r, int(90 + 140 * brillo))
        self.pintar_contenido(pintor)

    @staticmethod
    def estrellita(pintor, centro, radio, alfa):
        pintor.save()
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(COLOR_LUZ.lighter(115), alfa))
        puntas = []
        for k in range(8):
            r = radio * (2.2 if k % 2 == 0 else 0.6)
            a = math.pi / 4 * k
            puntas.append(centro + QPointF(math.cos(a) * r, math.sin(a) * r))
        pintor.drawPolygon(QPolygonF(puntas))
        pintor.restore()

    def pintar_contenido(self, pintor):
        pass

    def boton(self, pintor, rect, texto, zona, principal=False, color=None):
        """Botón con relieve: se ilumina, se hunde al presionarlo y hace pop al soltarlo."""
        encima = self.encima == zona
        presionado = encima and self.presionado == zona
        pop = self.rebote.get(zona, 0.0)
        pintor.save()
        c = rect.center()
        escala = 0.96 if presionado else 1 + 0.07 * math.sin(pop * math.pi) * pop
        pintor.translate(c.x(), c.y() + (1.2 if presionado else 0))
        pintor.scale(escala, escala)
        pintor.translate(-c.x(), -c.y())
        pintor.setPen(Qt.NoPen)
        if not presionado:
            pintor.setBrush(QColor(0, 0, 0, 70))
            pintor.drawRoundedRect(rect.translated(0, 1.4), rect.height() / 2, rect.height() / 2)
        base = color or (COLOR_LUZ if principal else color_ventana("vidrio", 30))
        relieve = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        if principal or color:
            relieve.setColorAt(0, base.lighter(118 if encima else 108))
            relieve.setColorAt(1, base.darker(122))
        else:
            relieve.setColorAt(0, color_ventana("vidrio", 44 if encima else 30))
            relieve.setColorAt(1, color_ventana("vidrio", 14))
        pintor.setBrush(relieve)
        pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
        pintor.setPen(QPen(color_ventana("vidrio", 70 if (principal or color) else 30), 0.8))
        pintor.drawLine(QPointF(rect.left() + rect.height() / 2, rect.top() + 0.8),
                        QPointF(rect.right() - rect.height() / 2, rect.top() + 0.8))
        pintor.setFont(self.fuente_negrita if principal else self.fuente)
        pintor.setPen(COLOR_SOBRE_LUZ if (principal or color) else color_ventana("texto"))
        pintor.drawText(rect, Qt.AlignCenter, texto)
        pintor.restore()

    def interruptor(self, pintor, rect, activo, zona):
        """El mismo interruptor 3D de Brooh, dibujado más grande (se hizo para 24×13)."""
        pintor.save()
        pintor.translate(rect.topLeft())
        pintor.scale(rect.width() / 24, rect.height() / 13)
        self.brooh.pintar_interruptor(pintor, QRectF(0, 0, 24, 13), activo, "aj_" + zona)
        pintor.restore()

    def segmentos(self, pintor, rect, opciones, elegida, prefijo):
        """Un control con canal hundido; la opción elegida "sale" con luz."""
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color_ventana("canal"))
        pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
        ancho = rect.width() / len(opciones)
        for i, (valor, texto) in enumerate(opciones):
            celda = QRectF(rect.left() + i * ancho + 2, rect.top() + 2, ancho - 4, rect.height() - 4)
            zona = f"{prefijo}={valor}"
            if valor == elegida:
                pintor.setBrush(QColor(0, 0, 0, 60))
                pintor.drawRoundedRect(celda.translated(0, 1), celda.height() / 2, celda.height() / 2)
                relieve = QLinearGradient(celda.topLeft(), celda.bottomLeft())
                relieve.setColorAt(0, COLOR_LUZ.lighter(112))
                relieve.setColorAt(1, COLOR_LUZ.darker(120))
                pintor.setBrush(relieve)
                pintor.drawRoundedRect(celda, celda.height() / 2, celda.height() / 2)
            elif self.encima == zona:
                pintor.setBrush(color_ventana("vidrio", 22))
                pintor.drawRoundedRect(celda, celda.height() / 2, celda.height() / 2)
            pintor.setFont(self.fuente_negrita if valor == elegida else self.fuente_chica)
            pintor.setPen(COLOR_SOBRE_LUZ if valor == elegida else color_ventana("suave"))
            pintor.drawText(celda, Qt.AlignCenter, texto)
            pintor.setPen(Qt.NoPen)


# ---------- El manual: un librito con todo lo que Brooh hace (y lo que usa de tu compu, y por qué) ----------
# Cada página: (título, [párrafos]). Un párrafo que empieza con "• " es una viñeta; con "» " es un subtítulo.
PAGINAS_MANUAL = [
    ("Hola, soy Brooh", [
        "Vivo arriba, en el centro de tu pantalla. Cuando duermo soy un pequeño trapecio con ojitos; "
        "a mis lados están mis islas (música, hoy, rendimiento y enfoque).",
        "» Para despertarme",
        "• Pasa el mouse por encima (o haz clic, si así lo elegiste en Ajustes).",
        "• Al despertar ves mi pantalla y abajo mi barra: PDF, enfoque, captura, IA, ajustes y apagar.",
        "• Me vuelvo a dormir solo cuando te alejas.",
        "» Este manual",
        "Usa las flechas ‹ › (o las del teclado) para pasar las hojas. Esc lo cierra.",
    ]),
    ("Las islas", [
        "Son tarjetitas junto a mí que te muestran cosas útiles sin abrir nada.",
        "• Música: la canción, controles y volumen (Spotify, Apple Music, YouTube…).",
        "• Hoy: la hora, la fecha y el clima de tu ciudad.",
        "• Rendimiento: cuánto trabaja tu compu (CPU, GPU, memoria y red).",
        "• Enfoque: aparece cuando estás en una sesión de concentración.",
        "» Ver más o menos",
        "Pasa el mouse por una isla: abajo sale una barrita con 3 botones (▪ ▪▪ ▪▪▪). "
        "El primero muestra lo mínimo y el último lo más completo: la isla crece y lo muestra todo.",
        "Toca la isla para extenderla. Enciéndelas o apágalas en Ajustes → Islas.",
    ]),
    ("Herramientas PDF", [
        "Dame archivos y te muestro solo lo que sirve para ellos.",
        "• Arrástralos sobre mí, o toca el botón PDF de mi barra y elígelos.",
        "• Convertir a PDF: Word, Excel, PowerPoint, texto e imágenes (sin instalar nada más).",
        "• Unir, separar, quitar u ordenar páginas, girar, hacerlo más ligero, pasarlo a imágenes, "
        "ponerle o quitarle contraseña, y firmar.",
        "• Primero ves el documento como para leer. Puedes cambiar a «Hojas» para verlas todas.",
        "» Tus archivos",
        "Nunca cambio el original: guardo uno nuevo junto a él (o donde elijas en Ajustes → PDF).",
    ]),
    ("Modo enfoque", [
        "Para concentrarte: solo eliges cuánto tiempo y tocas Empezar.",
        "• Usa − y +, la rueda del mouse o un tiempo rápido (25 min, 45 min, 1 h).",
        "• Las orillas de tu pantalla se iluminan con la luz de la hora.",
        "• Cada 15 minutos te cuido: respirar (te guío un minuto), tomar agua o estirarte.",
        "• Pausa, +5 min o Terminar desde la isla o desde mi pantalla.",
        "» El escudo",
        "Si abres TikTok, Shorts, reels o un juego durante la sesión, primero te aviso; si sigues ahí, "
        "cierro esa pestaña o minimizo el juego. Nunca cierro programas ni borro nada. "
        "Se apaga en Ajustes → Modo enfoque.",
    ]),
    ("Captura inteligente", [
        "Toca la tijera y la tarjeta Recortar. Me hago a un lado y arrastras sobre lo que quieras.",
        "• Copiar texto: leo las letras de la imagen y las pego donde quieras (Ctrl/⌘ + V).",
        "• Copiar imagen, guardarla o llevarla a PDF.",
        "• Esc cancela.",
        "» Copiado hace poco",
        "Abajo, «Copiado» guarda lo último que copiaste. Toca una línea para copiarla otra vez. "
        "Solo vive en la memoria: se borra al cerrarme.",
    ]),
    ("Brooh IA", [
        "Toca el globo de chat de mi barra o presiona Ctrl + Shift + Espacio. Para hablarme: Ctrl + Alt + Espacio.",
        "• Es opcional: la primera vez te pregunto. Si dices que no, no descargo nada.",
        "• «Ábreme YouTube», «sube el volumen»: lo hago al instante. Si algo borra o cierra, te pregunto antes.",
        "• Pienso en tu PC con Ollama (gratis y privado). La nube (Gemini) es opcional y siempre te aviso.",
        "• Te escucho y te respondo con voz; tu voz no sale de tu PC. Cada respuesta dice LOCAL o NUBE.",
        "» Memoria",
        "Escribe «recuerda que …». En «Lo que sé de ti» ves, editas, exportas o borras todo; vive solo en tu PC.",
    ]),
    ("Ajustes", [
        "Todo está ordenado en una ventana: General, Apariencia (estilo y tamaño), Islas, "
        "Vista de islas, Modo enfoque, PDF, Privacidad y Acerca de. También eliges el tipo de sonido.",
        "• Estilos: Formal (blanco y negro), Estándar y Pastel (con 5 colores). Cambian todo.",
        "• Tamaño: Pequeño, Estándar, Grande o Ultra, para leer mejor.",
    ]),
    ("Lo que uso de tu compu (1/2)", [
        "Quiero que te sientas seguro. Esto es todo lo que le pido a tu computadora y por qué:",
        "• Título de la ventana de adelante — solo durante el modo enfoque, para saber si es una distracción. "
        "No lo guardo ni lo envío.",
        "• Tu música (control de medios) — para mostrar la canción y que puedas pausar o cambiarla.",
        "• Volumen de la app de música — para subirlo o bajarlo desde la isla.",
        "• Uso de CPU, GPU, memoria y red — solo números, para la isla Rendimiento.",
        "• La pantalla — solo en el momento en que tú tocas Recortar.",
    ]),
    ("Lo que uso de tu compu (2/2)", [
        "• El portapapeles — para «Copiado». Solo en memoria.",
        "• Internet — para el clima (Open-Meteo, solo el nombre de tu ciudad) y, si pones tu clave, la nube de Brooh IA.",
        "• Iniciar con tu compu — solo si lo activas en Ajustes → General.",
        "• Tus archivos — solo los que tú me das para convertir o editar.",
        "» Permisos en Mac",
        "Automatización (música y cerrar pestañas que distraen) y Grabación de pantalla (solo para Captura). "
        "Se quitan en Ajustes del Sistema → Privacidad y seguridad.",
    ]),
    ("Lo que NUNCA hago", [
        "• No tengo cuentas ni servidores: no subo tus datos a ningún lado.",
        "• No grabo tu pantalla ni lo que escribes.",
        "• No abro ni reviso tus archivos por mi cuenta.",
        "• No vendo ni comparto nada: no hay publicidad.",
        "• No cierro programas ni borro tu trabajo.",
        "» Tus datos",
        "Viven en la carpeta .brooh de tu usuario. Ábrela en Ajustes → Privacidad; si la borras, "
        "empiezo de cero.",
    ]),
    ("Trucos y ayuda", [
        "• Clic en la ✕ de una pantalla: me duermo.",
        "• No molestar (debajo de mí): no despierto solo ni mando avisos.",
        "• ▴ Enrollar: me escondo arriba y dejo solo una cejita.",
        "• Si me pierdes: clic en mi ícono junto al reloj (bandeja del sistema).",
        "» ¿Algo falló?",
        "Cuéntanos en GitHub (Ajustes → Acerca de Brooh → Reportar). Es una beta: tu reporte me ayuda "
        "a mejorar para todos. ¡Gracias por usarme!",
    ]),
]


class VentanaManual(VentanaPintada):
    """El manual de Brooh como un libro: se abre con una animación, dos hojas a la vez y las hojas
    se doblan al pasar página (‹ › o las flechas del teclado). La primera hoja es el índice."""
    ANCHO, ALTO, TITULO = 780, 500, "Manual de Brooh"

    def __init__(self, brooh):
        super().__init__(brooh)
        self.paginas = [("Índice", [])] + PAGINAS_MANUAL
        self.pliego = 0                     # qué par de hojas se ve (0 = índice + bienvenida)
        self.giro = 1.0                     # 0..1 la hoja que se está doblando
        self.direccion = 1
        self.abre = 0.0                     # el libro abriéndose

    def mostrar(self):
        self.abre = 0.0
        super().mostrar()

    def paso(self):
        self.abre += (1.0 - self.abre) * 0.12
        if self.giro < 1.0:
            self.giro = min(1.0, self.giro + 0.075)
        super().paso()

    def pliegos(self):
        return (len(self.paginas) + 1) // 2

    def libro(self):
        t = self.tarjeta()
        return QRectF(t.left() + 22, t.top() + 54, t.width() - 44, t.height() - 104)

    def zonas(self):
        zonas = super().zonas()
        t, libro = self.tarjeta(), self.libro()
        zonas["atras"] = QRectF(t.center().x() - 90, t.bottom() - 42, 34, 30)
        zonas["adelante"] = QRectF(t.center().x() + 56, t.bottom() - 42, 34, 30)
        if self.pliego == 0:                                      # índice: cada capítulo es tocable
            for n in range(1, len(self.paginas)):
                zonas[f"ir={n}"] = QRectF(libro.left() + 26, libro.top() + 64 + (n - 1) * 27, libro.width() / 2 - 52, 24)
        return zonas

    def ir(self, pliego):
        pliego = int(limitar(pliego, 0, self.pliegos() - 1))
        if pliego != self.pliego:
            self.direccion = 1 if pliego > self.pliego else -1
            self.anterior = self.pliego
            self.pliego, self.giro = pliego, 0.0

    def al_tocar(self, zona, punto):
        if zona == "cerrar":
            self.close()
        elif zona == "atras":
            self.ir(self.pliego - 1)
        elif zona == "adelante":
            self.ir(self.pliego + 1)
        elif zona.startswith("ir="):
            self.ir(int(zona[3:]) // 2)

    def sonido_de(self, zona):
        return "tic"

    def keyPressEvent(self, evento):
        if evento.key() in (Qt.Key_Right, Qt.Key_PageDown, Qt.Key_Space):
            self.ir(self.pliego + 1)
            self.brooh.sonar("tic")
        elif evento.key() in (Qt.Key_Left, Qt.Key_PageUp):
            self.ir(self.pliego - 1)
            self.brooh.sonar("tic")
        else:
            super().keyPressEvent(evento)

    def wheelEvent(self, evento):
        self.ir(self.pliego + (1 if evento.angleDelta().y() < 0 else -1))

    # --- dibujo ---
    def pintar_hoja(self, pintor, caja, numero, izquierda):
        """Una hoja de papel con su sombra hacia el lomo y el texto de la página 'numero'."""
        pintor.save()
        pintor.setPen(Qt.NoPen)
        papel = QLinearGradient(caja.topLeft(), caja.topRight())
        crema, sombra = QColor(250, 247, 240), QColor(226, 220, 208)
        if ESTILO_ACTUAL == "pastel":
            crema, sombra = QColor(255, 246, 250), QColor(238, 218, 230)
        elif ESTILO_ACTUAL == "formal":
            crema, sombra = QColor(252, 252, 252), QColor(222, 222, 222)
        papel.setColorAt(0, sombra if not izquierda else crema)
        papel.setColorAt(0.08 if not izquierda else 0.92, crema)
        papel.setColorAt(1, crema if not izquierda else sombra)
        pintor.setBrush(papel)
        radio = 10
        ruta = QPainterPath()
        ruta.addRoundedRect(caja, radio, radio)
        pintor.drawPath(ruta)
        if numero >= len(self.paginas):
            pintor.restore()
            return
        titulo, parrafos = self.paginas[numero]
        texto = caja.adjusted(28 if izquierda else 34, 22, -(34 if izquierda else 28), -34)
        tinta, suave = QColor(38, 36, 44), QColor(104, 100, 112)
        acento = COLOR_LUZ if ESTILO_ACTUAL != "formal" else QColor(20, 20, 20)
        if self.brooh.config["tema"] != "claro" and ESTILO_ACTUAL != "formal":
            acento = acento.darker(135)
        pintor.setFont(QFont(FUENTE_UI, 14, QFont.Bold))
        pintor.setPen(tinta)
        pintor.drawText(QRectF(texto.left(), texto.top(), texto.width(), 26), Qt.AlignLeft | Qt.AlignVCenter, titulo)
        pintor.setBrush(acento)
        pintor.setPen(Qt.NoPen)
        pintor.drawRoundedRect(QRectF(texto.left(), texto.top() + 30, 36, 3), 1.5, 1.5)
        y = texto.top() + 44
        if numero == 0:                                           # el índice
            pintor.setFont(QFont(FUENTE_UI, 10))
            for n in range(1, len(self.paginas)):
                fila = QRectF(texto.left() - 6, caja.top() + 64 + (n - 1) * 27, texto.width() + 12, 24)
                if self.encima == f"ir={n}":
                    pintor.setBrush(con_transparencia(acento, 40))
                    pintor.setPen(Qt.NoPen)
                    pintor.drawRoundedRect(fila, 8, 8)
                pintor.setPen(tinta)
                pintor.drawText(fila.adjusted(8, 0, -40, 0), Qt.AlignLeft | Qt.AlignVCenter, self.paginas[n][0])
                pintor.setPen(suave)
                pintor.drawText(fila.adjusted(0, 0, -8, 0), Qt.AlignRight | Qt.AlignVCenter, str(n + 1))
        for parrafo in parrafos:
            if parrafo.startswith("» "):
                y += 6
                pintor.setFont(QFont(FUENTE_UI, 10, QFont.Bold))
                pintor.setPen(acento)
                pintor.drawText(QRectF(texto.left(), y, texto.width(), 18), Qt.AlignLeft | Qt.AlignVCenter, parrafo[2:])
                y += 21
                continue
            viñeta = parrafo.startswith("• ")
            cuerpo = parrafo[2:] if viñeta else parrafo
            pintor.setFont(QFont(FUENTE_UI, 9))
            margen = 14 if viñeta else 0
            caja_texto = pintor.fontMetrics().boundingRect(QRect(0, 0, int(texto.width() - margen), 1000),
                                                           Qt.TextWordWrap, cuerpo)
            if viñeta:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(acento)
                pintor.drawEllipse(QPointF(texto.left() + 4, y + 8), 2.4, 2.4)
            pintor.setPen(tinta if viñeta else suave.darker(115))
            pintor.drawText(QRectF(texto.left() + margen, y, texto.width() - margen, caja_texto.height() + 2),
                            Qt.AlignLeft | Qt.TextWordWrap, cuerpo)
            y += caja_texto.height() + 6
        pintor.setFont(QFont(FUENTE_UI, 8))
        pintor.setPen(suave)
        pintor.drawText(QRectF(caja.left(), caja.bottom() - 26, caja.width(), 16), Qt.AlignCenter, str(numero + 1))
        pintor.restore()

    def pintar_contenido(self, pintor):
        libro = self.libro()
        abre = suave(limitar(self.abre))
        mitad = libro.width() / 2
        izq = QRectF(libro.left(), libro.top(), mitad, libro.height())
        der = QRectF(libro.center().x(), libro.top(), mitad, libro.height())
        pintor.setPen(Qt.NoPen)                                   # sombra del libro y la tapa
        pintor.setBrush(QColor(0, 0, 0, 90))
        pintor.drawRoundedRect(libro.adjusted(-6, 2, 6, 10), 16, 16)
        tapa = QLinearGradient(libro.topLeft(), libro.bottomLeft())
        tapa.setColorAt(0, COLOR_LUZ.darker(150))
        tapa.setColorAt(1, COLOR_LUZ.darker(230))
        pintor.setBrush(tapa)
        pintor.drawRoundedRect(libro.adjusted(-6, -4, 6, 6), 14, 14)
        base = self.pliego * 2
        viejo = getattr(self, "anterior", self.pliego) * 2
        volteando = self.giro < 1.0
        # debajo: mientras se voltea una hoja, del lado que se levanta se ve aún la página vieja
        izquierda = viejo if (volteando and self.direccion > 0) else base
        derecha = viejo + 1 if (volteando and self.direccion < 0) else base + 1
        self.pintar_hoja(pintor, der, derecha, False)
        pintor.save()
        pintor.translate(libro.center().x(), 0)
        pintor.scale(max(0.001, abre), 1)                         # al abrir, la hoja izquierda sale del lomo
        pintor.translate(-libro.center().x(), 0)
        self.pintar_hoja(pintor, izq, izquierda, True)
        pintor.restore()
        # la hoja que se dobla al pasar página
        if volteando:
            g = suave(self.giro)
            pintor.save()
            pintor.translate(libro.center().x(), 0)
            if self.direccion > 0:                                # adelante: la derecha vieja se dobla hacia la izquierda
                if g < 0.5:
                    pintor.scale(1 - 2 * g, 1)
                    pintor.translate(-libro.center().x(), 0)
                    self.pintar_hoja(pintor, der, viejo + 1, False)
                else:
                    pintor.scale(-(1 - 2 * g), 1)
                    pintor.translate(-libro.center().x(), 0)
                    self.pintar_hoja(pintor, izq, base, True)
            else:                                                 # atrás: la izquierda vieja se dobla a la derecha
                if g < 0.5:
                    pintor.scale(1 - 2 * g, 1)
                    pintor.translate(-libro.center().x(), 0)
                    self.pintar_hoja(pintor, izq, viejo, True)
                else:
                    pintor.scale(-(1 - 2 * g), 1)
                    pintor.translate(-libro.center().x(), 0)
                    self.pintar_hoja(pintor, der, base + 1, False)
            pintor.restore()
        lomo = QLinearGradient(QPointF(libro.center().x() - 10, 0), QPointF(libro.center().x() + 10, 0))
        lomo.setColorAt(0, QColor(0, 0, 0, 0))
        lomo.setColorAt(0.5, QColor(0, 0, 0, 55))
        lomo.setColorAt(1, QColor(0, 0, 0, 0))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(lomo)
        pintor.drawRect(QRectF(libro.center().x() - 10, libro.top(), 20, libro.height()))
        # flechas y "3 / 6"
        zonas = self.zonas()
        for zona, flecha, activa in (("atras", "‹", self.pliego > 0), ("adelante", "›", self.pliego < self.pliegos() - 1)):
            if activa:
                self.boton(pintor, zonas[zona], flecha, zona, principal=zona == "adelante")
        t = self.tarjeta()
        pintor.setFont(self.fuente)
        pintor.setPen(color_ventana("suave"))
        pintor.drawText(QRectF(t.center().x() - 50, t.bottom() - 42, 100, 30), Qt.AlignCenter,
                        f"{self.pliego + 1} / {self.pliegos()}")


class VentanaAjustes(VentanaPintada):
    def sonido_de(self, zona):
        if zona.startswith(("sonido_estilo=", "volumen_sonidos=")):
            return None                                   # suena el nuevo, después de cambiarlo (vista previa)
        fila = next((f for f in self.filas() if f[1] == zona), None)
        if fila is not None and fila[0] == "interruptor":
            return "apagar" if fila[4] else "encender"
        return super().sonido_de(zona)

    """Todos los ajustes de Brooh en un solo lugar, ordenados por secciones."""
    ANCHO, ALTO, TITULO = 720, 560, "Ajustes"
    SECCIONES = [("general", "◎", "General"), ("apariencia", "◐", "Apariencia"), ("islas", "▭", "Islas"),
                 ("vistas", "▤", "Vista de islas"), ("enfoque", "◷", "Modo enfoque"), ("pdf", "▣", "PDF"),
                 ("privacidad", "◈", "Privacidad"), ("acerca", "ℹ", "Acerca de Brooh")]

    def __init__(self, brooh):
        super().__init__(brooh)
        self.seccion = "general"
        self.cambio_seccion = 1.0
        self.escala_al_abrir = brooh.config.get("escala", "estandar")

    def paso(self):
        self.cambio_seccion += (1.0 - self.cambio_seccion) * 0.25
        super().paso()

    def filas(self):
        b, c = self.brooh, self.brooh.config
        mac = ES_MAC
        vista = lambda isla: c.get("vista_islas", {}).get(isla, "normal")
        tres = [("poco", "Poco"), ("normal", "Normal"), ("mucho", "Mucho")]
        if self.seccion == "general":
            return [("interruptor", "iniciar", "Iniciar con tu Mac" if mac else "Iniciar con Windows",
                     "Brooh se abre solo al encender tu computadora", b.inicio_con_windows),
                    ("interruptor", "abrir_al_pasar", "Despertar al pasar el mouse", "Si lo apagas, Brooh despierta con un clic",
                     c["abrir_al_pasar"]),
                    ("interruptor", "mover_libre", "Mover a Brooh libremente", "Arrástralo a cualquier parte de la pantalla",
                     c["mover_libre"]),
                    ("interruptor", "no_molestar", "No molestar", "No despierta solo ni manda avisos", c.get("no_molestar")),
                    ("interruptor", "habla", "Brooh habla", "Burbujitas con ánimo y recordatorios", c.get("habla", True)),
                    ("interruptor", "sonidos", "Sonidos", "Un sonidito suave al tocar botones", c.get("sonidos", True)),
                    ("segmentos", "sonido_estilo", "Tipo de sonido", "Tócalos para oírlos", c.get("sonido_estilo", "suave"),
                     PAQUETES_SONIDO),
                    ("segmentos", "volumen_sonidos", "Volumen de los sonidos", "Qué tan fuerte suenan",
                     c.get("volumen_sonidos", "medio"), [("bajo", "Bajo"), ("medio", "Medio"), ("alto", "Alto")]),
                    ("interruptor", "intro", "Pantalla de inicio", "La presentación al abrir Brooh", c.get("intro", True)),
                    ("boton", "manual", "Manual de Brooh", "Todo lo que puede hacer y qué usa de tu compu", "Abrir")]
        if self.seccion == "apariencia":
            filas = [("segmentos", "estilo", "Estilo", "Cambia todo: Brooh, islas y ventanas",
                      c.get("estilo", "estandar"), ESTILOS)]
            if c.get("estilo") == "formal":
                filas.append(("segmentos", "formal_tono", "Tono", "Blanco (papel y grafito) o Negro (ébano y plata)",
                              c.get("formal_tono", "blanco"), TONOS_FORMAL))
            if c.get("estilo") == "pastel":
                filas.append(("colores", "color_pastel", "Tu color", "El color de tu Brooh Pastel",
                              c.get("color_pastel", "rosa"), [(cl, n) for cl, n, _ in COLORES_PASTEL]))
            filas += [

                     ("segmentos", "escala", "Tamaño de Brooh", "Para leer mejor (al reiniciar)",
                      c.get("escala", "estandar"), [(cl, n) for cl, n, _ in ESCALAS]),
                     ("interruptor", "brooh_calido", "Luz cálida de noche", "Los ojos de Brooh se vuelven cálidos de noche",
                      c.get("brooh_calido", True))]
            if c.get("escala", "estandar") != self.escala_al_abrir:
                filas.append(("boton", "reiniciar", "Aplicar el tamaño nuevo", "Brooh se cierra y se abre en un segundo",
                              "Reiniciar Brooh"))
            return filas
        if self.seccion == "islas":
            filas = [("segmentos", "estilo_musica", "Estilo de música", "Islas al ritmo o alitas clásicas",
                      c["estilo_musica"], [("ritmo", "Al ritmo"), ("clasica", "Clásica")]),
                     ("interruptor", "musica", "Isla de música", "Spotify, Apple Music, YouTube…", c["musica"]),
                     ("interruptor", "hoy", "Isla Hoy", "Hora, fecha y clima", c["hoy"]),
                     ("interruptor", "rendimiento", "Isla Rendimiento", "CPU, GPU, RAM, red y disco", c["rendimiento"]),
                     ("segmentos", "islas_arriba", "Con ventanas arriba", "Qué hacen las islas si una ventana ocupa la parte de arriba",
                      c.get("islas_arriba", "siempre"), [("siempre", "Se ven"), ("discretas", "Rayitas"), ("escondidas", "Ocultas")]),
                     ("boton", "ciudad", "Ciudad del clima", c.get("ciudad_clima") or ciudad_de_mi_zona(), "Cambiar")]
            if not mac:
                filas.append(("interruptor", "modo_juego", "Modo juego", "Cuadros por segundo al jugar", c["modo_juego"]))
            return filas
        if self.seccion == "vistas":
            return [("segmentos", f"vista_{isla}", nombre, desc, vista(isla), tres)
                    for isla, nombre, desc in (("musica", "Música", "Portada · canción · progreso"),
                                               ("hoy", "Hoy", "Hora · clima · día"),
                                               ("rend", "Rendimiento", "CPU · CPU, GPU y RAM"),
                                               ("enf", "Enfoque", "Tiempo · tema · próxima pausa"))]
        if self.seccion == "enfoque":
            luces = [("auto", "Auto")] + [(f[0], f[1][:4] + ".") if len(f[1]) > 6 else (f[0], f[1]) for f in FRANJAS[1:]] + [("madrugada", "Madr.")]
            return [("segmentos", "luz_enfoque", "Luz de la pantalla", "Auto o la que prefieras",
                     c.get("luz_enfoque", "auto"), luces),
                    ("segmentos", "intensidad_enfoque", "Intensidad de la luz", "Qué tan fuertes son los bordes",
                     c.get("intensidad_enfoque", "media"), [(cl, n) for cl, n, _ in INTENSIDADES]),
                    ("interruptor", "pantalla_foco", "Bordes de luz", "Ilumina las orillas de la pantalla al concentrarte",
                     c.get("pantalla_foco", True)),
                    ("interruptor", "cerrar_distracciones", "Cerrar distracciones", "Si sigues en TikTok, Shorts o juegos, Brooh los cierra",
                     c.get("cerrar_distracciones", True)),
                    ("segmentos", "lado_enfoque", "Lugar de la isla", "Junto a la música o junto a Hoy",
                     c.get("lado_enfoque", "izquierda"), [("izquierda", "Izquierda"), ("derecha", "Derecha")])]
        if self.seccion == "pdf":
            return [("interruptor", "unir_pdf", "Unir en un solo PDF", "Varios archivos se juntan en uno", c.get("unir_pdf")),
                    ("boton", "carpeta_pdf", "Dónde guardar los PDF", c.get("carpeta_pdf") or "Junto al archivo original", "Elegir")]
        if self.seccion == "privacidad":
            return [("texto", "", "Tus datos se quedan en tu computadora",
                     "Temas, progreso y ajustes viven en la carpeta .brooh de tu usuario. Brooh no los sube a ningún lado."),
                    ("texto", "", "Internet", "Para el clima (Open-Meteo) y, solo si pones tu clave, la nube de Brooh IA."),
                    ("boton", "carpeta_datos", "Mi carpeta de datos", str(CARPETA_DATOS), "Abrir"),
                    ("boton", "politicas", "Políticas de Brooh", "Privacidad y términos de uso", "Leer")]
        return [("texto", "", f"Brooh {NOMBRE_VERSION}", f"Versión {VERSION} · hecho por Alan Martínez"),
                ("texto", "", "Es una beta", "Si algo falla, cuéntanos: así Brooh mejora para todos."),
                ("boton", "reportar", "Reportar un problema", "Abre un reporte en GitHub", "Reportar")]

    def rect_seccion(self, i):
        t = self.tarjeta()
        return QRectF(t.left() + 14, t.top() + 60 + i * 42, 176, 36)

    def rect_fila(self, i):
        t = self.tarjeta()
        return QRectF(t.left() + 214, t.top() + 58 + i * 48, t.width() - 236, 43)

    def control(self, fila, i):
        caja = self.rect_fila(i)
        tipo = fila[0]
        if tipo == "interruptor":
            return QRectF(caja.right() - 44, caja.center().y() - 11, 40, 22)
        if tipo == "segmentos":
            ancho = min(300.0, 74.0 * len(fila[5]))
            return QRectF(caja.right() - ancho, caja.center().y() - 15, ancho, 30)
        if tipo == "boton":
            return QRectF(caja.right() - 124, caja.center().y() - 15, 124, 30)
        if tipo == "colores":
            return QRectF(caja.right() - 36 * len(fila[5]), caja.center().y() - 15, 36 * len(fila[5]), 30)
        return None

    def zonas(self):
        zonas = super().zonas()
        for i, (clave, _, _) in enumerate(self.SECCIONES):
            zonas[f"sec={clave}"] = self.rect_seccion(i)
        for i, fila in enumerate(self.filas()):
            control = self.control(fila, i)
            if control is None:
                continue
            if fila[0] in ("segmentos", "colores"):
                ancho = control.width() / len(fila[5])
                for j, (valor, _) in enumerate(fila[5]):
                    zonas[f"{fila[1]}={valor}"] = QRectF(control.left() + j * ancho, control.top(), ancho, control.height())
            else:
                zonas[fila[1]] = control
        return zonas

    def al_tocar(self, zona, punto):
        if zona == "cerrar":
            self.close()
        elif zona.startswith("sec="):
            if zona[4:] != self.seccion:
                self.seccion, self.cambio_seccion = zona[4:], 0.0
        elif "=" in zona:
            clave, valor = zona.split("=", 1)
            self.brooh.aplicar_ajuste(clave, valor)
        elif zona == "reiniciar":
            reiniciar_brooh()
        elif zona == "politicas":
            QDesktopServices.openUrl(QUrl(URL_POLITICAS))
        elif zona == "reportar":
            QDesktopServices.openUrl(QUrl(URL_REPORTAR))
        elif zona == "carpeta_datos":
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(CARPETA_DATOS)))
        else:
            fila = next((f for f in self.filas() if f[1] == zona), None)
            if fila is not None and fila[0] == "interruptor":
                self.brooh.aplicar_ajuste(zona, not fila[4])
            elif fila is not None:
                self.brooh.aplicar_ajuste(zona, None)        # botones: ciudad, carpeta_pdf

    def pintar_contenido(self, pintor):
        t = self.tarjeta()
        pintor.setPen(QPen(color_ventana("vidrio", 16), 1))            # separador
        pintor.drawLine(QPointF(t.left() + 200, t.top() + 56), QPointF(t.left() + 200, t.bottom() - 18))
        for i, (clave, icono, nombre) in enumerate(self.SECCIONES):
            caja = self.rect_seccion(i)
            elegida = clave == self.seccion
            pintor.setPen(Qt.NoPen)
            if elegida:
                pintor.setBrush(QColor(0, 0, 0, 60))
                pintor.drawRoundedRect(caja.translated(0, 1.2), 12, 12)
                relieve = QLinearGradient(caja.topLeft(), caja.bottomLeft())
                relieve.setColorAt(0, color_ventana("vidrio", 34))
                relieve.setColorAt(1, color_ventana("vidrio", 14))
                pintor.setBrush(relieve)
                pintor.drawRoundedRect(caja, 12, 12)
                pintor.setBrush(COLOR_LUZ)
                pintor.drawRoundedRect(QRectF(caja.left() + 4, caja.top() + 9, 3, caja.height() - 18), 1.5, 1.5)
            elif self.encima == f"sec={clave}":
                pintor.setBrush(color_ventana("vidrio", 14))
                pintor.drawRoundedRect(caja, 12, 12)
            pintor.setFont(self.fuente)
            pintor.setPen(color_ventana("texto") if elegida else color_ventana("suave"))
            pintor.drawText(QRectF(caja.left() + 16, caja.top(), 24, caja.height()), Qt.AlignCenter, icono)
            pintor.setFont(self.fuente_negrita if elegida else self.fuente)
            pintor.drawText(QRectF(caja.left() + 44, caja.top(), caja.width() - 48, caja.height()), Qt.AlignLeft | Qt.AlignVCenter, nombre)
        pintor.setFont(self.fuente_chica)
        pintor.setPen(color_ventana("tenue"))
        pintor.drawText(QRectF(t.left() + 24, t.bottom() - 34, 170, 20), Qt.AlignLeft | Qt.AlignVCenter, f"Brooh {NOMBRE_VERSION}")
        # filas de la sección (aparecen deslizándose un poco)
        entra = suave(limitar(self.cambio_seccion))
        pintor.save()
        pintor.setOpacity(pintor.opacity() * entra)
        pintor.translate(14 * (1 - entra), 0)
        for i, fila in enumerate(self.filas()):
            caja = self.rect_fila(i)
            control = self.control(fila, i)
            ancho_texto = (control.left() - caja.left() - 14) if control else caja.width()
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(color_ventana("vidrio", 7))
            pintor.drawRoundedRect(caja, 14, 14)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(caja.left() + 14, caja.top() + 4, ancho_texto, 18), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(fila[2], Qt.ElideRight, int(ancho_texto)))
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(caja.left() + 14, caja.top() + 21, ancho_texto, 18), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(str(fila[3]), Qt.ElideRight, int(ancho_texto)))
            if fila[0] == "interruptor":
                self.interruptor(pintor, control, bool(fila[4]), fila[1])
            elif fila[0] == "segmentos":
                self.segmentos(pintor, control, fila[5], fila[4], fila[1])
            elif fila[0] == "boton":
                self.boton(pintor, control, fila[4], fila[1], principal=fila[1] == "reiniciar")
            elif fila[0] == "colores":                               # bolitas de color (la elegida con aro)
                ancho = control.width() / len(fila[5])
                for j, (valor, _) in enumerate(fila[5]):
                    centro = QPointF(control.left() + ancho * (j + 0.5), control.center().y())
                    color = QColor(*COLORES_PASTEL_DICT[valor])
                    elegido = valor == fila[4]
                    r = 11 if elegido or self.encima == f"{fila[1]}={valor}" else 9.5
                    pintor.setPen(Qt.NoPen)
                    pintor.setBrush(QColor(0, 0, 0, 40))
                    pintor.drawEllipse(centro + QPointF(0, 1.4), r, r)
                    esfera = QRadialGradient(centro + QPointF(-3, -4), r * 1.6)
                    esfera.setColorAt(0, color.lighter(140))
                    esfera.setColorAt(1, color.darker(110))
                    pintor.setBrush(esfera)
                    pintor.drawEllipse(centro, r, r)
                    if elegido:
                        pintor.setPen(QPen(color, 2))
                        pintor.setBrush(Qt.NoBrush)
                        pintor.drawEllipse(centro, r + 4, r + 4)
        pintor.restore()


def pintar_ojos_con(pintor, centro, ancho, alto, ojo, brillo, **opciones):
    """pintar_ojos() con otros colores (para mostrar cómo se vería Brooh en cada estilo sin cambiarlo)."""
    global COLOR_OJO, COLOR_BRILLO_OJOS
    antes = COLOR_OJO, COLOR_BRILLO_OJOS
    COLOR_OJO, COLOR_BRILLO_OJOS = ojo, brillo
    try:
        pintar_ojos(pintor, centro, ancho, alto, **opciones)
    finally:
        COLOR_OJO, COLOR_BRILLO_OJOS = antes


def colores_de_estilo(estilo, tono="blanco", color_pastel="rosa"):
    """(cuerpo arriba, cuerpo abajo, ojo, brillo) de Brooh en un estilo, para las vistas previas."""
    if estilo == "pastel":                       # los mismos colores que usa cambios_pastel() para las islas
        c = COLORES_PASTEL_DICT.get(color_pastel, (226, 96, 156))
        return (_mezcla((255, 255, 255), c, 0.07), _mezcla((255, 255, 255), c, 0.16),
                QColor(*_mezcla(c, (30, 20, 40), 0.55)), None)
    if estilo == "formal" and tono == "blanco":
        return (246, 246, 247), (228, 228, 231), QColor(24, 24, 26), None
    if estilo == "formal":
        return (22, 22, 24), (8, 8, 9), QColor(244, 244, 246), QColor(170, 170, 176)
    return (30, 31, 38), (19, 20, 25), QColor(220, 235, 255), QColor(110, 170, 255)


class VentanaPoliticas(VentanaPintada):
    """La bienvenida (la primera vez): pasos cortos y animados para conocer a Brooh, elegir cómo se ve,
    entender qué hace con tus datos, qué permisos pedirá, si quieres Brooh IA, y aceptar las políticas.
    Si solo cambiaron las políticas (una versión nueva), muestra únicamente lo nuevo y el último paso."""
    ANCHO, ALTO, TITULO = 640, 500, ""
    PASOS_PRIMERA_VEZ = ["hola", "aspecto", "privacidad", "permisos", "ia", "politicas"]
    PASOS_ACTUALIZACION = ["novedades", "politicas"]

    def __init__(self, brooh, al_aceptar):
        super().__init__(brooh)
        self.al_aceptar = al_aceptar
        self.acepta = False
        self.quiere_ia = None                       # None = no eligió · True / False
        primera_vez = not brooh.config.get("politicas")
        self.pasos = self.PASOS_PRIMERA_VEZ if primera_vez else self.PASOS_ACTUALIZACION
        self.indice = 0
        self.k_paso = 1.0                           # 0 → 1: la animación al cambiar de paso
        self.direccion = 1
        self.t = 0.0
        self.mirada = QPointF(0, 0)
        self.fuente_grande = QFont(FUENTE_UI, 21, QFont.Bold)
        self.fuente_media = QFont(FUENTE_UI, 11)

    # ---------- pasos ----------
    @property
    def actual(self):
        return self.pasos[self.indice]

    def ir(self, cuanto):
        nuevo = max(0, min(len(self.pasos) - 1, self.indice + cuanto))
        if nuevo != self.indice:
            self.direccion = 1 if nuevo > self.indice else -1
            self.indice, self.k_paso = nuevo, 0.0

    def paso(self):
        super().paso()
        self.t += MS_POR_PASO / 1000
        self.k_paso += (1.0 - self.k_paso) * 0.16
        cursor = self.mapFromGlobal(QCursor.pos())
        centro = self.tarjeta().center()
        meta = QPointF(limitar((cursor.x() - centro.x()) / 60, -4, 4), limitar((cursor.y() - centro.y()) / 80, -3, 3))
        self.mirada += (meta - self.mirada) * 0.15

    def config(self):
        return self.brooh.config

    def cambiar_estilo(self, estilo=None, tono=None, color=None):
        """Brooh (y esta ventana) cambia de estilo al instante: lo ves antes de decidir."""
        config = self.config()
        if estilo:
            config["estilo"] = estilo
        if tono:
            config["formal_tono"] = tono
        if color:
            config["color_pastel"] = color
        estilo = config.get("estilo", "estandar")
        tema = TEMA_DE_ESTILO.get(estilo, "oscuro")
        if estilo == "formal" and config.get("formal_tono") == "negro":
            tema = "oscuro"
        config["tema"] = tema
        aplicar_tema(tema, estilo, config.get("color_pastel", "rosa"))

    # ---------- zonas (dónde se puede tocar) ----------
    def zonas(self):
        t = self.tarjeta()
        z = {"cerrar": QRectF(t.right() - 42, t.top() + 14, 26, 26)}
        abajo = t.bottom() - 54
        if self.indice > 0:
            z["atras"] = QRectF(t.left() + 24, abajo, 100, 36)
        z["siguiente"] = QRectF(t.right() - 204, abajo, 180, 36)
        paso = self.actual
        if paso == "aspecto":
            for i, (estilo, _) in enumerate(ESTILOS):
                z[f"estilo={estilo}"] = self.rect_estilo(i)
            config = self.config()
            if config.get("estilo") == "formal":
                for i, (tono, _) in enumerate(TONOS_FORMAL):
                    z[f"tono={tono}"] = QRectF(t.center().x() - 110 + i * 112, t.top() + 318, 108, 32)
            elif config.get("estilo") == "pastel":
                for i, (color, _, _) in enumerate(COLORES_PASTEL):
                    z[f"color={color}"] = QRectF(t.center().x() - 110 + i * 46 - 14, t.top() + 320, 28, 28)
        elif paso == "ia":
            z["ia=si"] = QRectF(t.left() + 60, t.top() + 316, (t.width() - 136) / 2, 56)
            z["ia=no"] = QRectF(t.center().x() + 8, t.top() + 316, (t.width() - 136) / 2, 56)
        elif paso == "politicas":
            z["leer"] = QRectF(t.left() + 60, t.top() + 300, 260, 24)
            z["casilla"] = QRectF(t.left() + 60, t.top() + 336, 360, 30)
        return z

    def rect_estilo(self, i):
        t = self.tarjeta()
        ancho = (t.width() - 48 - 2 * 14) / 3
        return QRectF(t.left() + 24 + i * (ancho + 14), t.top() + 120, ancho, 180)

    def al_tocar(self, zona, punto):
        if zona == "cerrar":
            QApplication.quit()
        elif zona == "atras":
            self.ir(-1)
        elif zona == "siguiente":
            if self.actual == "politicas":
                if self.acepta:
                    self.aceptar()
            elif self.actual != "ia" or self.quiere_ia is not None:
                self.ir(1)
        elif zona.startswith("estilo="):
            self.cambiar_estilo(estilo=zona.split("=")[1])
        elif zona.startswith("tono="):
            self.cambiar_estilo(tono=zona.split("=")[1])
        elif zona.startswith("color="):
            self.cambiar_estilo(color=zona.split("=")[1])
        elif zona.startswith("ia="):
            self.quiere_ia = zona == "ia=si"
            QTimer.singleShot(260, lambda: self.ir(1))
        elif zona == "leer":
            QDesktopServices.openUrl(QUrl(URL_POLITICAS))
        elif zona == "casilla":
            self.acepta = not self.acepta

    def keyPressEvent(self, evento):
        if evento.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Right):
            self.al_tocar("siguiente", QPointF())
        elif evento.key() == Qt.Key_Left and self.indice > 0:
            self.ir(-1)
        else:
            super().keyPressEvent(evento)

    def aceptar(self):
        config = self.config()
        config["politicas"] = POLITICAS_VERSION
        guardar_config(config)
        registro.info("Bienvenida: estilo %s, Brooh IA %s", config.get("estilo"), self.quiere_ia)
        self.close()
        self.al_aceptar()

    # ---------- dibujo ----------
    def texto_boton(self):
        if self.actual == "ia" and self.quiere_ia is None:
            return "Elige una opción"
        return {"hola": "Empezar", "politicas": "Aceptar y empezar"}.get(self.actual, "Siguiente")

    def pintar_contenido(self, pintor):
        t = self.tarjeta()
        # los puntitos del avance (arriba al centro)
        for i in range(len(self.pasos)):
            activo = i == self.indice
            ancho = 22 if activo else 7
            x = t.center().x() - (len(self.pasos) * 13 + 15) / 2 + sum(35 if j == self.indice else 13 for j in range(i))
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_LUZ if i <= self.indice else color_ventana("vidrio", 40))
            pintor.drawRoundedRect(QRectF(x, t.top() + 24, ancho, 7), 3.5, 3.5)
        # el contenido del paso entra deslizándose
        k = suave(limitar(self.k_paso))
        pintor.save()
        pintor.setOpacity(pintor.opacity() * k)
        pintor.translate(36 * (1 - k) * self.direccion, 0)
        getattr(self, "pintar_" + self.actual)(pintor, t)
        pintor.restore()
        # botones de abajo
        zonas = self.zonas()
        if "atras" in zonas:
            self.boton(pintor, zonas["atras"], "Atrás", "atras")
        listo = (self.actual != "politicas" or self.acepta) and (self.actual != "ia" or self.quiere_ia is not None)
        if listo:
            self.boton(pintor, zonas["siguiente"], self.texto_boton(), "siguiente", principal=True)
        else:
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(color_ventana("vidrio", 12))
            pintor.drawRoundedRect(zonas["siguiente"], 18, 18)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("tenue"))
            pintor.drawText(zonas["siguiente"], Qt.AlignCenter, self.texto_boton())

    def titulo(self, pintor, t, y, texto, subtitulo=""):
        pintor.setFont(self.fuente_grande)
        pintor.setPen(color_ventana("texto"))
        pintor.drawText(QRectF(t.left() + 24, y, t.width() - 48, 40), Qt.AlignCenter, texto)
        if subtitulo:
            pintor.setFont(self.fuente_media)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(t.left() + 50, y + 40, t.width() - 100, 44), Qt.AlignHCenter | Qt.TextWordWrap, subtitulo)

    def brooh_mini(self, pintor, centro, ancho, alto, colores=None, apertura=None, feliz=False):
        """Brooh dibujado: su pantalla de vidrio y sus ojos (que te siguen con la mirada)."""
        arriba, abajo, ojo, brillo = colores or colores_de_estilo(self.config().get("estilo", "estandar"),
                                                                  self.config().get("formal_tono", "blanco"),
                                                                  self.config().get("color_pastel", "rosa"))
        caja = QRectF(centro.x() - ancho / 2, centro.y() - alto / 2, ancho, alto)
        pintor.setPen(Qt.NoPen)
        for i in range(6, 0, -1):
            pintor.setBrush(QColor(0, 0, 0, 10))
            pintor.drawRoundedRect(caja.adjusted(-i * 0.6, i * 0.4, i * 0.6, i * 1.3), alto * 0.3 + i, alto * 0.3 + i)
        cuerpo = QLinearGradient(caja.topLeft(), caja.bottomLeft())
        cuerpo.setColorAt(0, QColor(*arriba))
        cuerpo.setColorAt(1, QColor(*abajo))
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(QColor(255, 255, 255, 26) if brillo is not None else QColor(0, 0, 0, 22), 1))
        pintor.drawRoundedRect(caja, alto * 0.3, alto * 0.3)
        if brillo is not None:                                  # la luz que respira detrás de los ojos
            luz = QRadialGradient(caja.center(), alto * 0.7)
            luz.setColorAt(0, con_transparencia(brillo, int(40 + 14 * math.sin(self.t * 1.6))))
            luz.setColorAt(1, con_transparencia(brillo, 0))
            pintor.setBrush(luz)
            pintor.setPen(Qt.NoPen)
            pintor.drawRoundedRect(caja, alto * 0.3, alto * 0.3)
        if apertura is None:                                    # parpadea cada ~4 s
            apertura = 0.1 if (self.t % 4.2) < 0.14 else 1.0
        escala = alto / 100
        pintar_ojos_con(pintor, caja.center(), 15 * escala * 1.6, 30 * escala * 1.6, ojo, brillo,
                        apertura=apertura, mirar=(self.mirada.x() * escala, self.mirada.y() * escala), feliz=feliz)

    def tarjetita(self, pintor, rect, encima=False, elegida=False):
        pintor.setPen(QPen(COLOR_LUZ, 1.6) if elegida else Qt.NoPen)
        pintor.setBrush(color_ventana("vidrio", 22 if encima or elegida else 10))
        pintor.drawRoundedRect(rect, 16, 16)

    def icono(self, pintor, nombre, centro, tamano=26):
        """Íconos de línea (sin emojis) para las tarjetas."""
        lapiz = QPen(COLOR_LUZ, 2)
        lapiz.setCapStyle(Qt.RoundCap)
        lapiz.setJoinStyle(Qt.RoundJoin)
        pintor.setPen(lapiz)
        pintor.setBrush(Qt.NoBrush)
        s = tamano / 2
        c = centro
        pintor.save()
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(COLOR_LUZ, 34))
        pintor.drawEllipse(c, s * 1.55, s * 1.55)
        pintor.restore()
        if nombre == "casa":
            pintor.drawPolyline(QPolygonF([c + QPointF(-s * 0.7, -s * 0.05), c + QPointF(0, -s * 0.7),
                                           c + QPointF(s * 0.7, -s * 0.05)]))
            pintor.drawRect(QRectF(c.x() - s * 0.5, c.y() - s * 0.1, s, s * 0.75))
        elif nombre == "mundo":
            pintor.drawEllipse(c, s * 0.7, s * 0.7)
            pintor.drawEllipse(c, s * 0.3, s * 0.7)
            pintor.drawLine(c + QPointF(-s * 0.7, 0), c + QPointF(s * 0.7, 0))
        elif nombre == "mano":
            pintor.drawRoundedRect(QRectF(c.x() - s * 0.75, c.y() - s * 0.32, s * 1.5, s * 0.64), s * 0.32, s * 0.32)
            pintor.setBrush(COLOR_LUZ)
            pintor.drawEllipse(c + QPointF(s * 0.43, 0), s * 0.22, s * 0.22)
        elif nombre == "candado":
            pintor.drawRoundedRect(QRectF(c.x() - s * 0.55, c.y() - s * 0.05, s * 1.1, s * 0.75), 3, 3)
            pintor.drawArc(QRectF(c.x() - s * 0.35, c.y() - s * 0.65, s * 0.7, s * 0.9), 0, 180 * 16)
        elif nombre == "pantalla":
            pintor.drawRoundedRect(QRectF(c.x() - s * 0.7, c.y() - s * 0.5, s * 1.4, s * 0.9), 3, 3)
            pintor.drawLine(c + QPointF(-s * 0.3, s * 0.65), c + QPointF(s * 0.3, s * 0.65))
        elif nombre == "micro":
            pintor.drawRoundedRect(QRectF(c.x() - s * 0.22, c.y() - s * 0.65, s * 0.44, s * 0.8), s * 0.22, s * 0.22)
            pintor.drawArc(QRectF(c.x() - s * 0.45, c.y() - s * 0.4, s * 0.9, s * 0.8), 180 * 16, 180 * 16)
            pintor.drawLine(c + QPointF(0, s * 0.4), c + QPointF(0, s * 0.65))
        elif nombre == "engrane":
            pintor.drawEllipse(c, s * 0.28, s * 0.28)
            for k in range(8):
                a = math.pi / 4 * k
                pintor.drawLine(c + QPointF(math.cos(a) * s * 0.45, math.sin(a) * s * 0.45),
                                c + QPointF(math.cos(a) * s * 0.68, math.sin(a) * s * 0.68))
        elif nombre == "escudo":
            forma = QPainterPath(c + QPointF(0, -s * 0.7))
            forma.lineTo(c + QPointF(s * 0.6, -s * 0.45))
            forma.quadTo(c + QPointF(s * 0.55, s * 0.4), c + QPointF(0, s * 0.72))
            forma.quadTo(c + QPointF(-s * 0.55, s * 0.4), c + QPointF(-s * 0.6, -s * 0.45))
            forma.closeSubpath()
            pintor.drawPath(forma)

    def fila_con_icono(self, pintor, rect, icono, titulo, texto):
        self.tarjetita(pintor, rect)
        self.icono(pintor, icono, QPointF(rect.left() + 34, rect.center().y()), 22)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(color_ventana("texto"))
        pintor.drawText(QRectF(rect.left() + 66, rect.top() + 8, rect.width() - 80, 20), Qt.AlignLeft | Qt.AlignVCenter, titulo)
        pintor.setFont(self.fuente_chica)
        pintor.setPen(color_ventana("suave"))
        pintor.drawText(QRectF(rect.left() + 66, rect.top() + 28, rect.width() - 80, rect.height() - 32),
                        Qt.AlignLeft | Qt.TextWordWrap, texto)

    # --- cada paso ---
    def pintar_hola(self, pintor, t):
        brinco = math.sin(self.t * 2.2) * 3
        self.brooh_mini(pintor, QPointF(t.center().x(), t.top() + 150 + brinco), 210, 112)
        self.titulo(pintor, t, t.top() + 232, "Hola, soy Brooh", "Vivo arriba de tu pantalla y te ayudo a enfocarte, "
                                                                 "organizarte y hacer más en menos tiempo.")
        chips = ["Modo enfoque", "Tareas", "PDF", "Captura", "Brooh IA"]
        pintor.setFont(self.fuente_chica)
        anchos = [pintor.fontMetrics().horizontalAdvance(c) + 26 for c in chips]
        x = t.center().x() - (sum(anchos) + 8 * (len(chips) - 1)) / 2
        for i, (chip, ancho) in enumerate(zip(chips, anchos)):
            aparece = suave(limitar((self.k_paso - 0.3 - i * 0.08) / 0.4)) if self.k_paso < 1 else 1
            caja = QRectF(x, t.top() + 336 + 6 * (1 - aparece), ancho, 26)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(con_transparencia(COLOR_LUZ, 40))
            pintor.drawRoundedRect(caja, 13, 13)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(caja, Qt.AlignCenter, chip)
            x += ancho + 8

    def pintar_aspecto(self, pintor, t):
        self.titulo(pintor, t, t.top() + 50, "¿Cómo quieres verme?")
        pintor.setFont(self.fuente_chica)
        pintor.setPen(color_ventana("suave"))
        pintor.drawText(QRectF(t.left(), t.top() + 88, t.width(), 20), Qt.AlignCenter, "Lo cambias cuando quieras en Ajustes → Apariencia")
        config = self.config()
        descripciones = {"formal": "Sobrio, para la oficina", "estandar": "El original, oscuro con azul",
                         "pastel": "Claro y en tu color"}
        for i, (estilo, nombre) in enumerate(ESTILOS):
            caja = self.rect_estilo(i)
            elegido = config.get("estilo", "estandar") == estilo
            self.tarjetita(pintor, caja, self.encima == f"estilo={estilo}", elegido)
            colores = colores_de_estilo(estilo, config.get("formal_tono", "blanco") if estilo == "formal" else "blanco",
                                        config.get("color_pastel", "rosa"))
            alza = -4 if elegido else 0
            self.brooh_mini(pintor, QPointF(caja.center().x(), caja.top() + 64 + alza), 118, 64, colores,
                            feliz=elegido and (self.t % 5) < 0.8)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(caja.left(), caja.top() + 112, caja.width(), 22), Qt.AlignCenter, nombre)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(caja.left() + 8, caja.top() + 134, caja.width() - 16, 36), Qt.AlignHCenter | Qt.TextWordWrap,
                            descripciones[estilo])
        zonas = self.zonas()
        if config.get("estilo") == "formal":
            for tono, nombre in TONOS_FORMAL:
                rect = zonas[f"tono={tono}"]
                elegido = config.get("formal_tono", "blanco") == tono
                self.boton(pintor, rect, nombre, f"tono={tono}", principal=elegido)
        elif config.get("estilo") == "pastel":
            for color, nombre, rgb in COLORES_PASTEL:
                rect = zonas[f"color={color}"]
                elegido = config.get("color_pastel", "rosa") == color
                r = 12 if elegido or self.encima == f"color={color}" else 10
                pintor.setPen(Qt.NoPen)
                esfera = QRadialGradient(rect.center() + QPointF(-3, -4), r * 1.6)
                esfera.setColorAt(0, QColor(*rgb).lighter(140))
                esfera.setColorAt(1, QColor(*rgb).darker(110))
                pintor.setBrush(esfera)
                pintor.drawEllipse(rect.center(), r, r)
                if elegido:
                    pintor.setPen(QPen(QColor(*rgb), 2))
                    pintor.setBrush(Qt.NoBrush)
                    pintor.drawEllipse(rect.center(), r + 4, r + 4)

    def pintar_privacidad(self, pintor, t):
        self.titulo(pintor, t, t.top() + 50, "Tu privacidad, primero", "Lo importante, en corto:")
        tarjetas = [("casa", "Todo en tu PC", "Tus temas, tareas y ajustes no salen de tu computadora."),
                    ("mundo", "Internet, lo mínimo", "Solo para el clima y, si tú quieres, la nube de la IA."),
                    ("mano", "Tú decides", "Lo opcional viene apagado. Lo que borra algo te pregunta.")]
        ancho = (t.width() - 48 - 2 * 14) / 3
        for i, (icono, titulo, texto) in enumerate(tarjetas):
            aparece = suave(limitar((self.k_paso - i * 0.12) / 0.6))
            caja = QRectF(t.left() + 24 + i * (ancho + 14), t.top() + 150 + 14 * (1 - aparece), ancho, 200)
            self.tarjetita(pintor, caja)
            self.icono(pintor, icono, QPointF(caja.center().x(), caja.top() + 52), 30)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(caja.left(), caja.top() + 96, caja.width(), 22), Qt.AlignCenter, titulo)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(caja.left() + 14, caja.top() + 122, caja.width() - 28, 70),
                            Qt.AlignHCenter | Qt.TextWordWrap, texto)

    def pintar_permisos(self, pintor, t):
        self.titulo(pintor, t, t.top() + 50, "Lo que te pedirá", "Solo cuando haga falta, y siempre lo puedes negar.")
        if ES_MAC:
            filas = [("engrane", "Automatización", "Para leer tu música y cuidar el modo enfoque."),
                     ("pantalla", "Grabación de pantalla", "Solo para la captura inteligente."),
                     ("micro", "Micrófono", "Solo si le hablas a Brooh IA. Tu voz no sale de tu Mac.")]
        else:
            filas = [("candado", "Nada especial en Windows", "Brooh no pide permisos de administrador."),
                     ("micro", "Micrófono", "Solo si le hablas a Brooh IA. Tu voz no sale de tu PC.")]
        filas.append(("escudo", "El escudo del modo enfoque", "Mira la ventana de adelante y cierra distracciones "
                                                             "(TikTok, juegos). Lo puedes apagar."))
        y = t.top() + 138
        for i, (icono, titulo, texto) in enumerate(filas):
            aparece = suave(limitar((self.k_paso - i * 0.1) / 0.6))
            self.fila_con_icono(pintor, QRectF(t.left() + 40 + 16 * (1 - aparece), y, t.width() - 80, 62), icono, titulo, texto)
            y += 72

    def pintar_ia(self, pintor, t):
        self.brooh_mini(pintor, QPointF(t.center().x(), t.top() + 108), 150, 80, feliz=self.quiere_ia is True)
        self.titulo(pintor, t, t.top() + 160, "Brooh IA (opcional)")
        puntos = ["Le hablas y te contesta con voz", "«Ábreme YouTube»: lo hace al instante",
                  "Piensa en tu PC: gratis y privado"]
        pintor.setFont(self.fuente)
        for i, texto in enumerate(puntos):
            y = t.top() + 212 + i * 28
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_LUZ)
            pintor.drawEllipse(QPointF(t.center().x() - 150, y + 10), 3.5, 3.5)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(t.center().x() - 136, y, 330, 20), Qt.AlignLeft | Qt.AlignVCenter, texto)
        zonas = self.zonas()
        for zona, titulo, texto in (("ia=si", "Sí, quiero probarla", "Te guío en 3 pasos"),
                                    ("ia=no", "Ahora no", "La activas cuando quieras")):
            rect = zonas[zona]
            elegida = self.quiere_ia is (zona == "ia=si")
            self.tarjetita(pintor, rect, self.encima == zona, elegida)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(rect.left(), rect.top() + 8, rect.width(), 20), Qt.AlignCenter, titulo)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(rect.left(), rect.top() + 28, rect.width(), 18), Qt.AlignCenter, texto)

    def pintar_novedades(self, pintor, t):
        self.brooh_mini(pintor, QPointF(t.center().x(), t.top() + 120), 170, 90)
        self.titulo(pintor, t, t.top() + 184, "Brooh se actualizó", "Ahora trae Brooh IA: te escucha, te habla y hace "
                                                                    "cosas en tu PC. Es opcional y viene apagada.")
        for i, (icono, titulo) in enumerate((("micro", "Tu voz no sale de tu PC"), ("mano", "Pregunta antes de borrar"),
                                             ("mundo", "La nube, solo si tú quieres"))):
            centro = QPointF(t.center().x() + (i - 1) * 190, t.top() + 330)
            self.icono(pintor, icono, centro, 22)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(centro.x() - 90, centro.y() + 30, 180, 20), Qt.AlignCenter, titulo)

    def pintar_politicas(self, pintor, t):
        self.titulo(pintor, t, t.top() + 50, "Último paso", "Brooh es una beta: puede tener errores. Si encuentras "
                                                            "uno, cuéntanos en GitHub.")
        self.fila_con_icono(pintor, QRectF(t.left() + 40, t.top() + 168, t.width() - 80, 92), "candado",
                            "Nuestras políticas, en una frase",
                            "Tus datos se quedan en tu computadora, no vendemos nada ni mostramos anuncios, y todo lo "
                            "opcional (clima, nube, voz) lo decides tú.")
        zonas = self.zonas()
        pintor.setFont(self.fuente)
        pintor.setPen(COLOR_LUZ.lighter(115) if self.encima == "leer" else COLOR_LUZ)
        pintor.drawText(zonas["leer"], Qt.AlignLeft | Qt.AlignVCenter, "Leer las políticas completas ↗")
        casilla = zonas["casilla"]
        cuadro = QRectF(casilla.left(), casilla.center().y() - 10, 20, 20)
        pintor.setPen(QPen(COLOR_LUZ if self.acepta or self.encima == "casilla" else color_ventana("suave"), 1.5))
        pintor.setBrush(COLOR_LUZ if self.acepta else Qt.NoBrush)
        pintor.drawRoundedRect(cuadro, 6, 6)
        if self.acepta:
            lapiz = QPen(COLOR_SOBRE_LUZ, 2.2)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawPolyline(QPolygonF([cuadro.topLeft() + QPointF(5, 10), cuadro.topLeft() + QPointF(9, 14),
                                           cuadro.topLeft() + QPointF(15, 6)]))
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(color_ventana("texto"))
        pintor.drawText(QRectF(casilla.left() + 32, casilla.top(), casilla.width() - 32, casilla.height()),
                        Qt.AlignLeft | Qt.AlignVCenter, "Leí y acepto las políticas de Brooh")


class IntroBrooh(QWidget):
    """La presentación al abrir Brooh (~3 s): una tarjeta de vidrio aparece, los ojos de Brooh despiertan,
    se escribe su nombre, te saluda según la hora y la tarjeta vuela arriba, a donde vive Brooh.
    Un clic la salta. Al terminar llama a 'al_terminar'."""
    DURACION = 3.4
    ANCHO, ALTO = 460, 230

    def __init__(self, al_terminar, preparar=None):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        siempre_visible_en_mac(self)
        self.al_terminar = al_terminar
        self.preparar = preparar                      # arranque rápido: Brooh se construye MIENTRAS se ve la intro
        pantalla = QGuiApplication.primaryScreen().availableGeometry()
        self.setGeometry(pantalla)
        self.inicio = time.monotonic()
        self.salto = None
        self.acento = QColor(franja()[8])
        ahora = QTime.currentTime().hour()
        saludo = "Buenos días" if ahora < 12 else ("Buenas tardes" if ahora < 19 else "Buenas noches")
        nombre = ""
        try:
            import getpass
            usuario = getpass.getuser().split(".")[0].split()[0]
            nombre = usuario.capitalize() if usuario.isalpha() and len(usuario) <= 14 else ""
        except Exception:
            pass
        self.saludo = f"{saludo}{', ' + nombre if nombre else ''}"
        self.fecha = QLocale(QLocale.Spanish).toString(QDate.currentDate(), "dddd d 'de' MMMM").capitalize()
        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self.update)
        self.reloj.start(MS_POR_PASO)
        if preparar is not None:
            QTimer.singleShot(80, self.cargar)        # primero se ve la tarjeta; luego carga lo pesado

    def cargar(self):
        """Construye Brooh. En una compu lenta tarda más: ese tiempo NO cuenta para la animación
        (el reloj de la intro se "pausa"), así la presentación nunca se corta ni se salta."""
        antes = time.monotonic()
        try:
            self.preparar()
        finally:
            self.preparar = None
            self.inicio += time.monotonic() - antes

    def t(self):
        return time.monotonic() - self.inicio

    def mousePressEvent(self, evento):
        if self.salto is None and self.t() < self.DURACION - 0.8:
            self.salto = self.t()                     # salta directo a la salida

    def paintEvent(self, evento):
        t = self.t()
        if self.salto is not None:                    # al saltar: la salida empieza ya
            t = self.DURACION - 0.8 + (t - self.salto)
        if self.preparar is not None:                 # todavía cargando: espera antes de la salida
            t = min(t, self.DURACION - 0.81)
        if t >= self.DURACION:
            self.reloj.stop()
            self.hide()
            QTimer.singleShot(0, self.al_terminar)
            self.deleteLater()
            return
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        entra = suave(limitar(t / 0.5))
        sale = suave(limitar((t - (self.DURACION - 0.8)) / 0.8))
        # la tarjeta: aparece creciendo un poquito y al final vuela arriba (a donde vive Brooh) encogiéndose
        centro = QPointF(self.width() / 2, self.height() * 0.42)
        destino = QPointF(self.width() / 2, 30)
        c = QPointF(mezclar(centro.x(), destino.x(), sale), mezclar(centro.y(), destino.y(), sale))
        escala = mezclar(0.94, 1.0, entra) * mezclar(1.0, 0.18, sale)
        pintor.translate(c)
        pintor.scale(escala, escala)
        pintor.setOpacity(entra * (1 - sale * 0.85))
        tarjeta = QRectF(-self.ANCHO / 2, -self.ALTO / 2, self.ANCHO, self.ALTO)
        pintor.setPen(Qt.NoPen)
        for i in range(10, 0, -1):                    # sombra suave
            pintor.setBrush(QColor(0, 0, 0, 9))
            pintor.drawRoundedRect(tarjeta.adjusted(-i * 1.5, -i + 8, i * 1.5, i * 1.6 + 8), 30 + i, 30 + i)
        cuerpo = QLinearGradient(tarjeta.topLeft(), tarjeta.bottomLeft())
        cuerpo.setColorAt(0, QColor(34, 36, 45))
        cuerpo.setColorAt(1, QColor(16, 17, 22))
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(QColor(255, 255, 255, 20), 1))
        pintor.drawRoundedRect(tarjeta, 30, 30)
        pintor.setPen(QPen(QColor(255, 255, 255, 34), 1))
        pintor.drawLine(QPointF(tarjeta.left() + 34, tarjeta.top() + 1), QPointF(tarjeta.right() - 34, tarjeta.top() + 1))
        # la luz del color de la hora detrás de los ojos
        ojos = QPointF(0, -42)
        luz = QRadialGradient(ojos, 110)
        brillo = limitar((t - 0.3) / 0.6)
        luz.setColorAt(0, con_transparencia(self.acento, int(70 * brillo)))
        luz.setColorAt(1, con_transparencia(self.acento, 0))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(luz)
        pintor.drawEllipse(ojos, 110, 110)
        # los ojos despiertan (rayita -> abiertos), parpadean una vez y miran hacia el nombre
        apertura = suave(limitar((t - 0.35) / 0.45))
        if 1.75 < t < 1.92:
            apertura = 0.12
        mirar = (0, 2.5 * suave(limitar((t - 1.0) / 0.4)))
        pintar_ojos(pintor, ojos, 22, 30, max(0.08, apertura), mirar)
        # "Brooh": letra por letra, subiendo
        fuente = QFont(FUENTE_UI, 30, QFont.Bold)
        fuente.setLetterSpacing(QFont.AbsoluteSpacing, 1.5)
        pintor.setFont(fuente)
        metricas = QFontMetricsF(fuente)
        palabra = "Brooh"
        x = -metricas.horizontalAdvance(palabra) / 2
        for i, letra in enumerate(palabra):
            k = suave(limitar((t - 0.75 - i * 0.07) / 0.35))
            pintor.setOpacity(entra * (1 - sale * 0.85) * k)
            pintor.setPen(QColor(236, 238, 244))
            pintor.drawText(QPointF(x, 36 + 10 * (1 - k)), letra)
            x += metricas.horizontalAdvance(letra) + 1.5
        k = suave(limitar((t - 1.15) / 0.4))            # la pastillita de la versión
        pintor.setOpacity(entra * (1 - sale * 0.85) * k)
        pintor.setFont(QFont(FUENTE_UI, 7, QFont.Bold))
        etiqueta = QRectF(x + 8, 14, QFontMetricsF(QFont(FUENTE_UI, 7, QFont.Bold)).horizontalAdvance(NOMBRE_VERSION.upper()) + 12, 15)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(self.acento, 60))
        pintor.drawRoundedRect(etiqueta, 7.5, 7.5)
        pintor.setPen(self.acento.lighter(130))
        pintor.drawText(etiqueta, Qt.AlignCenter, NOMBRE_VERSION.upper())
        # saludo y fecha
        k = suave(limitar((t - 1.25) / 0.45))
        pintor.setOpacity(entra * (1 - sale * 0.85) * k)
        pintor.setFont(QFont(FUENTE_UI, 11))
        pintor.setPen(QColor(200, 204, 214))
        pintor.drawText(QRectF(-self.ANCHO / 2, 50, self.ANCHO, 22), Qt.AlignCenter, self.saludo)
        pintor.setFont(QFont(FUENTE_UI, 9))
        pintor.setPen(QColor(140, 146, 160))
        pintor.drawText(QRectF(-self.ANCHO / 2, 70, self.ANCHO, 18), Qt.AlignCenter, self.fecha)
        # la línea de carga: tus islas se preparan
        avance = suave(limitar((t - 0.9) / 1.6))
        riel = QRectF(-70, 96, 140, 3)
        pintor.setOpacity(entra * (1 - sale))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(255, 255, 255, 22))
        pintor.drawRoundedRect(riel, 1.5, 1.5)
        degradado = QLinearGradient(riel.topLeft(), riel.topRight())
        degradado.setColorAt(0, self.acento.darker(130))
        degradado.setColorAt(1, self.acento.lighter(120))
        pintor.setBrush(degradado)
        pintor.drawRoundedRect(QRectF(riel.left(), riel.top(), riel.width() * avance, 3), 1.5, 1.5)
        pintor.end()


if ES_MAC:
    LectorMusica = LectorMusicaMac               # en Mac la música se lee con AppleScript


if __name__ == "__main__":
    preparar_registro()
    print("Iniciando Brooh..." + ("  [modo depuración]" if MODO_DEPURACION else ""))
    if ARGUMENTO_INICIO_WINDOWS in sys.argv:   # lo abrió Windows al encender: esperar a que el escritorio esté listo
        esperar_escritorio()
    if inicio_automatico_activo():             # actualiza el comando guardado (los viejos no esperaban)
        poner_inicio_automatico(True)
    config_inicial = cargar_config()
    if config_inicial.get("escala", "estandar") != "estandar":   # tamaño de Brooh: se fija ANTES de crear la app
        os.environ["QT_SCALE_FACTOR"] = str(factor_de_escala(config_inicial["escala"]))
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)   # sigue vivo aunque cierres el selector de archivos
    if ES_MAC:                                 # en Mac: sin ícono en el Dock (vive arriba, como en Windows)
        try:
            from AppKit import NSApp, NSApplicationActivationPolicyAccessory
            NSApp.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
        except Exception:
            pass
    vivo = {}                                  # aquí queda Brooh cuando termina de construirse

    def construir():
        vivo["brooh"] = Brooh()

    def ofrecer_ia():
        if getattr(vivo.get("politicas"), "quiere_ia", False):   # en la bienvenida dijo «Sí» a Brooh IA
            QTimer.singleShot(2200, vivo["brooh"].abrir_ia)

    def arrancar():
        if config_inicial.get("intro", True) and ventana_en_pantalla_completa() is None:
            # arranque rápido (como Discord): la intro aparece al instante y Brooh carga detrás
            vivo["intro"] = IntroBrooh(lambda: (vivo["brooh"].show(), QTimer.singleShot(700, vivo["brooh"].saludar),
                                                ofrecer_ia()),
                                       preparar=construir)
            vivo["intro"].show()
        else:
            construir()
            vivo["brooh"].show()
            ofrecer_ia()

    if config_inicial.get("politicas") != POLITICAS_VERSION:    # la primera vez: aceptar las políticas (una sola vez)
        from types import SimpleNamespace
        sonidos = Sonidos(config_inicial)
        vivo["politicas"] = VentanaPoliticas(SimpleNamespace(config=config_inicial, pintar_interruptor=None,
                                                             sonar=sonidos.sonar), arrancar)
        vivo["politicas"].mostrar()
    else:
        arrancar()
    sys.exit(app.exec())
