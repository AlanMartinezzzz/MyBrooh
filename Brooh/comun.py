"""Lo que usan todos los archivos de Brooh: las librerías de Python y de Qt, y la carpeta del programa.
(Parte de Brooh: antes vivía en main.py; ver docs/arquitectura.md.)"""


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
# El archivo que arranca Brooh (para iniciar con Windows/Mac y reiniciar). Ya no es «este» archivo (__file__),
# porque Brooh está repartido en varios: siempre es main.py, en la misma carpeta.
ARCHIVO_PRINCIPAL = Path(__file__).resolve().with_name("main.py")
# ---------------------------------------------------------------------------------------------------#
