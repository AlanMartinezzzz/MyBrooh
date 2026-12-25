"""Junta en fuentes/licencias/librerias.txt la licencia de Python y de cada librería que viaja con Brooh.

Se corre a mano cuando cambia requirements.txt:  python juntar_licencias.py
"""
import re
import sys
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path

from packaging.requirements import Requirement

AQUI = Path(__file__).parent
DESTINO = AQUI / "fuentes" / "licencias" / "librerias.txt"
SOLO_PARA_CONSTRUIR = {"pyinstaller", "pyinstaller-hooks-contrib", "altgraph", "macholib", "pefile", "pywin32-ctypes", "setuptools"}
CON_SU_TEXTO_APARTE = {"pyside6", "pyside6-addons", "pyside6-essentials", "pyside6-pdf", "pyside6-webengine", "shiboken6"}   # LGPL-3.0.txt
# No traen el texto en su paquete, o solo se instalan en Mac: su licencia y su página
SIN_TEXTO = {
    "cobble": "BSD 2-Clause · https://github.com/mwilliamson/python-cobble",
    "ctranslate2": "MIT · https://github.com/OpenNMT/CTranslate2",
    "tokenizers": "Apache 2.0 · https://github.com/huggingface/tokenizers",
    "sherpa-onnx-core": "Apache 2.0 · https://github.com/k2-fsa/sherpa-onnx",
    "onnxruntime": "MIT · https://github.com/microsoft/onnxruntime",
    "protobuf": "BSD 3-Clause · https://github.com/protocolbuffers/protobuf",
    "flatbuffers": "Apache 2.0 · https://github.com/google/flatbuffers",
    "pyobjc-core": "MIT · https://github.com/ronaldoussoren/pyobjc",
    "pyobjc-framework-cocoa": "MIT · https://github.com/ronaldoussoren/pyobjc",
    "pyobjc-framework-vision": "MIT · https://github.com/ronaldoussoren/pyobjc",
    "pyobjc-framework-quartz": "MIT · https://github.com/ronaldoussoren/pyobjc",
    "pyobjc-framework-coreml": "MIT · https://github.com/ronaldoussoren/pyobjc",
}


def librerias():
    """Las de requirements.txt y las que ellas necesitan: {nombre: paquete, o None si aquí no está instalada}."""
    faltan = [Requirement(linea) for linea in (AQUI.parent / "requirements.txt").read_text(encoding="utf-8").splitlines()
              if linea.strip() and not linea.startswith("#")]
    vistas = {}
    while faltan:
        nombre = re.sub(r"[-_.]+", "-", faltan.pop().name).lower()
        if nombre in vistas or nombre in SOLO_PARA_CONSTRUIR:
            continue
        try:
            vistas[nombre] = distribution(nombre)
        except PackageNotFoundError:
            vistas[nombre] = None
            continue
        necesita = [Requirement(r) for r in vistas[nombre].requires or []]
        faltan += [r for r in necesita if r.marker is None or r.marker.evaluate({"extra": ""})]      # las opcionales o de otro Python, no
    return vistas


def textos_de(paquete):
    """Los textos de licencia que trae, sin repetir."""
    archivos = [a for a in paquete.files or [] if re.search(r"licen[sc]e|copying|notice", a.name, re.I) and a.suffix not in (".py", ".pyc")]
    return list(dict.fromkeys(Path(paquete.locate_file(a)).read_text(encoding="utf-8", errors="replace").strip() for a in archivos))


def juntar():
    partes = {}                                   # texto -> librerías que lo comparten (así no se repite)
    partes[(Path(sys.base_prefix) / "LICENSE.txt").read_text(encoding="utf-8").strip()] = [f"Python {sys.version.split()[0]}"]
    sin_licencia = []
    for nombre, paquete in sorted(librerias().items()):
        if nombre in CON_SU_TEXTO_APARTE:
            continue
        textos = textos_de(paquete) if paquete else []
        if not textos and nombre in SIN_TEXTO:
            textos = [SIN_TEXTO[nombre]]
        elif not textos and paquete:
            sin_licencia.append(nombre)
        for texto in textos:
            partes.setdefault(texto, []).append(f"{nombre} {paquete.version}" if paquete else nombre)
    for nombre in SIN_TEXTO:                               # las que esta computadora no instala, pero sí las de GitHub, que arman Brooh
        quienes = partes.setdefault(SIN_TEXTO[nombre], [])
        if not any(q.startswith(nombre) for q in quienes):
            quienes.append(nombre)
    raya = "=" * 100
    todo = "\n\n\n".join(f"{raya}\n{', '.join(quienes)}\n{raya}\n\n{texto}" for texto, quienes in partes.items())
    DESTINO.write_text("LICENCIAS DE PYTHON Y DE LAS LIBRERÍAS QUE USA BROOH\n\n\n" + todo + "\n", encoding="utf-8")
    return sin_licencia


if __name__ == "__main__":
    faltan = juntar()
    print(f"Listo: {DESTINO} ({DESTINO.stat().st_size // 1024} KB)")
    if faltan:
        sys.exit("Sin texto de licencia, agrégalas a SIN_TEXTO: " + ", ".join(faltan))
