"""Seguridad de Brooh: funciones pequeñas para que nada raro se cuele.

Regla de oro: lo que viene de afuera (nombres de archivos, nombres de programas,
texto de la IA, documentos, internet) es DATO, nunca una orden. Antes de meterlo en
un comando o un script, pasa por aquí.
"""
import hashlib
import re
from pathlib import Path
from urllib.parse import urlparse

ESQUEMAS_PERMITIDOS = ("http", "https", "mailto")


def aps(texto):
    """Prepara un texto para ir entre comillas dentro de un script de AppleScript."""
    texto = str(texto).replace("\x00", "")
    texto = texto.replace("\\", "\\\\").replace('"', '\\"')
    return texto.replace("\r", " ").replace("\n", " ")


def ps_comilla(texto):
    """Prepara un texto para ir entre comillas simples dentro de PowerShell."""
    return str(texto).replace("\x00", "").replace("'", "''").replace("\r", " ").replace("\n", " ")


def direccion_segura(direccion):
    """True solo para enlaces web normales (https, http, mailto) sin usuario:clave incrustado."""
    try:
        partes = urlparse(str(direccion).strip())
    except ValueError:
        return False
    if partes.scheme.lower() not in ESQUEMAS_PERMITIDOS:
        return False
    if partes.scheme.lower() == "mailto":
        return True
    return bool(partes.hostname) and partes.username is None and partes.password is None


def abrir_enlace_seguro(direccion):
    """Abre un enlace solo si es web normal. Devuelve True si lo abrió."""
    if not direccion_segura(direccion):
        return False
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QDesktopServices
    return QDesktopServices.openUrl(QUrl(str(direccion).strip()))


def conectar_enlaces_seguros(etiqueta):
    """Hace que una etiqueta de texto solo abra enlaces web (nada de file:// ni programas)."""
    etiqueta.setOpenExternalLinks(False)
    etiqueta.linkActivated.connect(abrir_enlace_seguro)


def sha256_de(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()


def coincide_sha256(ruta, esperado):
    """Compara la huella SHA-256 de un archivo con la que debe tener."""
    return sha256_de(ruta).lower() == str(esperado).strip().lower()


def nombre_de_archivo_limpio(nombre):
    """Un nombre sin rutas ni caracteres raros."""
    return re.sub(r"[^\w.\- ]", "_", Path(str(nombre)).name)[:120] or "archivo"
