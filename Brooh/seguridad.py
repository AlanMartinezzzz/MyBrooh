"""Seguridad de Brooh: funciones pequeñas para que nada raro se cuele.

Regla de oro: lo que viene de afuera (nombres de archivos, nombres de programas,
texto de la IA, documentos, internet) es DATO, nunca una orden. Antes de meterlo en
un comando o un script, pasa por aquí.
"""
import base64
import hashlib
import logging
import re
import shlex
import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlparse

ESQUEMAS_PERMITIDOS = ("http", "https", "mailto")
CAMPOS_MAILTO = {"to", "cc", "bcc", "subject", "body"}     # nada de «attach»: algunos programas de correo adjuntan tus archivos
COMILLAS_SIMPLES = "'\u2018\u2019\u201a\u201b"           # PowerShell también toma las comillas de Word (’ ‘) como comillas


def aps(texto):
    """Prepara un texto para ir entre comillas dentro de un script de AppleScript."""
    texto = str(texto).replace("\x00", "")
    texto = texto.replace("\\", "\\\\").replace('"', '\\"')
    return texto.replace("\r", " ").replace("\n", " ")


def ps_comilla(texto):
    """Prepara un texto para ir entre comillas simples dentro de PowerShell (cada comilla se duplica, también las de Word)."""
    texto = str(texto).replace("\x00", "").replace("\r", " ").replace("\n", " ")
    return "".join(c * 2 if c in COMILLAS_SIMPLES else c for c in texto)


def direccion_segura(direccion):
    """True solo para enlaces web normales (https, http, mailto) sin usuario:clave incrustado."""
    if any(ord(c) < 32 or ord(c) == 127 for c in str(direccion).strip()):
        return False                                   # un salto de línea escondido puede colar otra dirección
    try:
        partes = urlparse(str(direccion).strip())
    except ValueError:
        return False
    if partes.scheme.lower() not in ESQUEMAS_PERMITIDOS:
        return False
    if partes.scheme.lower() == "mailto":
        return all(campo.lower() in CAMPOS_MAILTO for campo, _ in parse_qsl(partes.query, keep_blank_values=True))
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


# ---------- las claves con candado ----------
# Windows cifra con DPAPI: solo TU usuario de Windows puede descifrarlas. Mac las guarda en el Llavero (Keychain).
# servicio: qué clave es. En el Llavero cada una tiene su nombre.
CUENTA_LLAVERO = "brooh"


def _dpapi(datos, cifrar):
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    memoria = ctypes.create_string_buffer(datos, len(datos))
    entrada = Blob(len(datos), ctypes.cast(memoria, ctypes.POINTER(ctypes.c_char)))
    salida = Blob()
    funcion = crypt32.CryptProtectData if cifrar else crypt32.CryptUnprotectData
    funcion.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                        wintypes.DWORD, ctypes.POINTER(Blob)]
    funcion.restype = wintypes.BOOL
    if not funcion(ctypes.byref(entrada), None, None, None, None, 0x1, ctypes.byref(salida)):   # 0x1 = sin ventanas
        raise OSError("Windows no pudo cifrar/descifrar la clave")
    try:
        return ctypes.string_at(salida.pbData, salida.cbData)
    finally:
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        kernel32.LocalFree(ctypes.cast(salida.pbData, ctypes.c_void_p))


def guardar_clave_segura(clave, servicio="Brooh IA"):
    """Guarda la clave con candado y devuelve lo que va en el archivo de ajustes (nunca la clave tal cual)."""
    if not clave:
        borrar_clave_segura(servicio)
        return ""
    if sys.platform == "win32":
        return "dpapi:" + base64.b64encode(_dpapi(clave.encode("utf-8"), True)).decode("ascii")
    if sys.platform == "darwin":
        try:
            # La orden va por la entrada (-i): escrita en el comando, otro programa podría leer la clave al listar procesos
            orden = shlex.join(["add-generic-password", "-U", "-a", CUENTA_LLAVERO, "-s", servicio, "-w", clave])
            subprocess.run(["security", "-i"], input=orden + "\n", text=True, capture_output=True, timeout=15)
        except subprocess.SubprocessError:
            pass
        if leer_clave_segura("llavero", servicio) != clave:        # con -i no siempre avisa si falló: se comprueba leyéndola
            raise OSError("el Llavero no guardó la clave")
        return "llavero"
    raise OSError("este sistema no tiene dónde guardar la clave con candado")


def leer_clave_segura(guardada, servicio="Brooh IA"):
    try:
        if guardada.startswith("dpapi:") and sys.platform == "win32":
            return _dpapi(base64.b64decode(guardada[6:]), False).decode("utf-8")
        if guardada == "llavero" and sys.platform == "darwin":
            r = subprocess.run(["security", "find-generic-password", "-a", CUENTA_LLAVERO, "-s", servicio, "-w"],
                               capture_output=True, text=True, timeout=15)
            return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        logging.getLogger("brooh").exception("No pude abrir la clave guardada")
    return ""


def borrar_clave_segura(servicio="Brooh IA"):
    if sys.platform == "darwin":
        try:
            subprocess.run(["security", "delete-generic-password", "-a", CUENTA_LLAVERO, "-s", servicio],
                           capture_output=True, timeout=15)
        except Exception:
            pass
