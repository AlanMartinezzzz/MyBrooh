"""Prueba de ataque: le lanzamos a Brooh entradas hechas para colarse y ninguna debe pasar.
Corre en una carpeta de usuario de mentira (no toca tus archivos ni tus accesos directos)."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts")
(casa / ".brooh").mkdir()
from main import *
import brooh_acciones
import brooh_ia as ia
import config as modulo_config
from brooh_voz import _dentro
from seguridad import aps, direccion_segura, ps_comilla

fallas = []


def debe(cumple, que):
    if not cumple:
        fallas.append(que)
        print("SE COLÓ:", que)


# 1) Enlaces: solo web normal. Nada de programas, archivos, scripts ni usuario:clave escondidos
for malo in ["javascript:alert(1)", "file:///C:/Windows/System32/calc.exe", r"C:\Windows\System32\calc.exe",
             r"\\servidor\carpeta\virus.exe", "ms-settings:", "data:text/html,<script>alert(1)</script>",
             "vbscript:msgbox(1)", "http://usuario:clave@banco-falso.com", "https://banco.com@ladron.com/",
             "http:///sin-servidor", "search-ms:query=x&crumb=location:\\\\ladron\\share", "shell:startup",
             "mailto:a@b.com?attach=C:/Users/ana/.brooh/config.json", "mailto:a@b.com?ATTACHMENT=%2Fetc%2Fpasswd",
             "https://bien.com\nfile:///C:/x", " javascript:alert(1)", "JaVaScRiPt:alert(1)"]:
    debe(not direccion_segura(malo), f"enlace aceptado: {malo!r}")
for bueno in ["https://www.google.com/search?q=brooh", "http://example.com", "mailto:hola@brooh.app?subject=Hola&body=Qué tal"]:
    debe(direccion_segura(bueno), f"enlace bueno rechazado: {bueno!r}")

# 2) PowerShell: el texto entre comillas sigue siendo texto, aunque traiga comillas de Word (’ ‘), $() o ;
if sys.platform == "win32":
    for carga in ["'; Write-Output COLADO; '", "’; Write-Output COLADO; ’", "‘; Write-Output COLADO; ‘",
                  "‚; Write-Output COLADO; ‛", "$(Write-Output COLADO)", "`; Write-Output COLADO", "a'b’c‘d"]:
        salida = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
                                 f"Write-Output '{ps_comilla(carga)}'"],
                                capture_output=True, text=True, encoding="utf-8", timeout=30).stdout.strip()
        debe(salida == carga, f"PowerShell: {carga!r} salió como {salida!r}")

# 3) AppleScript: ni comillas ni saltos de línea rompen la cadena
for carga in ['"; do shell script "rm -rf ~"; "', 'a\\"b', "uno\ndos\rtres"]:
    escapado = aps(carga)
    debe("\n" not in escapado and "\r" not in escapado, f"AppleScript: salto de línea en {carga!r}")
    debe(all(escapado[i - 1] == "\\" for i, c in enumerate(escapado) if c == '"'), f"AppleScript: comilla suelta en {carga!r}")

# 4) Archivos comprimidos: nada escribe fuera de su carpeta («zip slip»)
carpeta = casa / "voz"
de_windows = ["C:/Windows/fuera.txt", "..\\fuera.txt"] if sys.platform == "win32" else []       # en Mac son nombres normales: se quedan dentro
for nombre in ["../fuera.txt", "voz/../../fuera.txt", "/Windows/fuera.txt", *de_windows]:
    debe(not _dentro(carpeta, nombre), f"zip slip: {nombre!r}")
debe(_dentro(carpeta, "voz/voice.bin"), "zip normal rechazado")

# 5) Abrir cosas: nunca un programa o script, aunque exista en tu PC
abiertos = []
brooh_acciones.os.startfile = lambda ruta, *a: abiertos.append(str(ruta))
for nombre in ["virus.exe", "virus.bat", "virus.cmd", "virus.ps1", "virus.vbs", "virus.js", "virus.lnk", "virus.msi",
               "virus.scr", "virus.hta", "virus.com", "virus.pif", "virus.reg", "virus.cpl", "virus.url", "VIRUS.EXE",
               "virus.pdf.exe", "virus.exe."]:
    (casa / nombre).write_text("x")
    debe(not brooh_acciones.abrir_direccion(str(casa / nombre)), f"abrió un programa: {nombre}")
(casa / "tarea.pdf").write_text("x")
debe(brooh_acciones.abrir_direccion(str(casa)) and brooh_acciones.abrir_direccion(str(casa / "tarea.pdf")),
     "no abrió una carpeta o un documento")
debe(not brooh_acciones.abrir_direccion(str(casa / "no_existe.pdf")), "abrió algo que no existe")
debe(all(not a.lower().rstrip(".").endswith(tuple(brooh_acciones.EXTENSIONES_PROGRAMAS)) for a in abiertos),
     f"llegó a os.startfile: {abiertos}")

# 6) Órdenes escondidas: lo que el cerebro proponga con documentos abiertos SIEMPRE pregunta, en cualquier modo
for orden in ["cierra explorer", "quita onedrive del inicio", "abre youtube.com", "silencio", "bloquea la pc"]:
    accion = brooh_acciones.entender(orden)
    if accion is None:
        continue
    for modo in ("nunca", "cambios", "siempre"):
        debe(ia.hay_que_preguntar(accion, modo, del_cerebro=True, con_documentos=True),
             f"orden escondida sin preguntar: {orden!r} en modo {modo}")
for frase in [r"abre C:\Windows\System32\calc.exe", "abre file:///C:/Windows/System32/cmd.exe", "abre javascript:alert(1)",
              "abre ..\\..\\Windows\\System32", "cierra todo", "cierra brooh"]:
    accion = brooh_acciones.entender(frase)
    debe(accion is None or accion.tipo not in ("carpeta", "cerrar") and
         (accion.tipo != "app" or not set("\\/:") & set(accion.datos["nombre"]) and ".exe" not in accion.datos["nombre"]) and
         (accion.tipo != "web" or direccion_segura(accion.datos["url"])), f"orden peligrosa entendida: {frase!r} → {accion}")
texto = "Hola [[HACER: cierra explorer]] y [[ hacer : bloquea la pc ]] [[BUSCAR: claves]]"
debe("HACER" not in ia.sin_ordenes(texto) and "BUSCAR" not in ia.sin_ordenes(texto), "se ven las órdenes ocultas")

# 7) Ajustes alterados a mano: valores de otro tipo no entran (Brooh no debe tronar al abrir)
for basura in ['{"estilo": 5, "tema": ["x"], "posicion": "aqui", "musica": "si", "vista_islas": [1], "politicas": 3,'
               ' "volumen_sonidos": null, "version_config": "5", "ciudad_clima": {"a": 1}, "carpeta_pdf": 7}',
               '[1, 2, 3]', '"texto"', '{"estilo": "original"', "\x00\xff", '{"__proto__": {"x": 1}, "eval": "rm"}']:
    (casa / ".brooh" / "config.json").write_text(basura, encoding="utf-8", errors="ignore")
    c = modulo_config.cargar_config()
    for clave, valor in modulo_config.CONFIG_POR_DEFECTO.items():
        permitido = modulo_config.TIPOS_SI_VACIO.get(clave, ()) if valor is None else type(valor)
        debe(type(c[clave]) is type(valor) or valor is None and (c[clave] is None or isinstance(c[clave], permitido)),
             f"ajuste {clave} quedó como {c[clave]!r} con {basura[:30]!r}")
    debe(set(c) == set(modulo_config.CONFIG_POR_DEFECTO), f"entraron claves raras con {basura[:30]!r}")

# 8) Tu clave de Gemini nunca se guarda tal cual
if sys.platform == "win32":
    from seguridad import guardar_clave_segura, leer_clave_segura
    guardada = guardar_clave_segura("AIza-clave-secreta-123", "Prueba Brooh")
    debe("clave-secreta" not in guardada and guardada.startswith("dpapi:"), "la clave se guardó a la vista")
    debe(leer_clave_segura(guardada, "Prueba Brooh") == "AIza-clave-secreta-123", "la clave no se pudo volver a leer")
    debe(leer_clave_segura("dpapi:basura!!", "Prueba Brooh") == "", "una clave dañada tronó")

print(f"{len(fallas)} ataques se colaron" if fallas else "Ningún ataque se coló")
sys.stdout.flush()
os._exit(1 if fallas else 0)
