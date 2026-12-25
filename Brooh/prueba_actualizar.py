"""Prueba de «Actualizar con un clic»: solo se instala lo que Alan firmó, y el cambio de carpeta funciona.

Usa una llave de prueba y archivos locales (sin internet). En Windows y Mac también hace el cambio de verdad
con un Brooh falso en una carpeta temporal.   python prueba_actualizar.py
"""
import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import actualizaciones as a

fallos = []


def revisar(nombre, condicion):
    print(("ok   " if condicion else "FALLA") + " " + nombre)
    if not condicion:
        fallos.append(nombre)


privada = Ed25519PrivateKey.generate()
a.LLAVE_PUBLICA = base64.b64encode(privada.public_key().public_bytes(
    serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()
otra = Ed25519PrivateKey.generate()
raiz = Path(tempfile.mkdtemp(prefix="brooh_prueba_act_"))
servidor = raiz / "github"
dentro = "Brooh.app/Contents/MacOS/Brooh" if a.ES_MAC else "Brooh/Brooh.exe"


def publicar(etiqueta, archivos, firmada_como=None, llave=privada):
    """Pone un .zip y su firma donde Brooh los buscaría."""
    carpeta = servidor / etiqueta
    carpeta.mkdir(parents=True, exist_ok=True)
    comprimido = carpeta / a.ZIP_DEL_SISTEMA
    with zipfile.ZipFile(comprimido, "w") as z:
        for nombre, datos in archivos.items():
            z.writestr(nombre, datos)
    huella = hashlib.sha256(comprimido.read_bytes()).hexdigest()
    firma = llave.sign(a.mensaje_firmado(firmada_como or etiqueta, a.ZIP_DEL_SISTEMA, huella))
    (carpeta / (a.ZIP_DEL_SISTEMA + ".sig")).write_text(base64.b64encode(firma).decode(), encoding="ascii")


def preparar(etiqueta, instalada):
    try:
        return a.preparar_version(etiqueta, instalada, origen=servidor.as_uri() + "/")
    except Exception as error:
        return a.motivo_de(error)


instalada = raiz / "programas" / ("Brooh.app" if a.ES_MAC else "Brooh")
(instalada / Path(dentro).relative_to(Path(dentro).parts[0])).parent.mkdir(parents=True)
(instalada / "vieja.txt").write_text("vieja")
nuevo = {dentro: "brooh nuevo", Path(dentro).parts[0] + "/nueva.txt": "nueva"}

publicar("v9.0.0", nuevo)
lista = preparar("v9.0.0", instalada)
revisar("una versión firmada por Alan queda lista", isinstance(lista, Path) and (lista / "nueva.txt").exists())

publicar("v9.0.1", nuevo, llave=otra)
revisar("firma de otra llave: no instala", preparar("v9.0.1", instalada) == "la firma no es de Brooh")

publicar("v9.0.2", nuevo, firmada_como="v1.0.0")
revisar("un .zip viejo con otra etiqueta: no instala", preparar("v9.0.2", instalada) == "la firma no es de Brooh")

publicar("v9.0.3", nuevo)
sig = servidor / "v9.0.3" / (a.ZIP_DEL_SISTEMA + ".sig")
(servidor / "v9.0.3" / a.ZIP_DEL_SISTEMA).write_bytes(b"PK cambiado por alguien")
revisar("el .zip cambiado después de firmar: no instala", preparar("v9.0.3", instalada) == "la firma no es de Brooh")
sig.write_text("basura", encoding="ascii")
revisar("firma rota: no instala", preparar("v9.0.3", instalada) == "la firma no es de Brooh")

publicar("v9.0.4", {**nuevo, "../../fuera.txt": "trampa"})
revisar("zip que escribe fuera de su carpeta: no instala",
        preparar("v9.0.4", instalada) == "el archivo comprimido es inseguro" and not (raiz / "fuera.txt").exists())

publicar("v9.0.5", {"otra_cosa/leeme.txt": "no soy Brooh"})
revisar("zip firmado pero sin Brooh: no instala", preparar("v9.0.5", instalada) == "el archivo no trae a Brooh")

revisar("etiqueta rara: no instala", preparar("v9; rm -rf /", instalada) == "versión rara")
revisar("la versión vieja sigue intacta", (instalada / "vieja.txt").read_text() == "vieja")
revisar("desde el código, Brooh no se actualiza", a.carpeta_instalada() is None)

if sys.platform in ("win32", "darwin"):
    lista = preparar("v9.0.0", instalada)
    programa = "Brooh.exe"
    if not a.ES_MAC:          # el «Brooh nuevo» que se abre es un programa de Windows que no muestra nada y termina
        shutil.copy(Path(os.environ["SystemRoot"]) / "System32" / "rundll32.exe", lista / programa)
    viejo = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(3)"])     # hace de Brooh abierto
    a.lanzar_cambio(lista, instalada, proceso=viejo.pid, programa=programa)
    time.sleep(1)
    revisar("no cambia nada mientras Brooh sigue abierto", (instalada / "vieja.txt").exists())
    viejo.wait()
    for _ in range(60):
        if (instalada / "nueva.txt").exists() and not list(instalada.parent.glob("*.brooh-viejo-*")) \
                and not (instalada.parent / ".brooh-nuevo").exists():
            break
        time.sleep(0.5)
    revisar("al cerrarse, la carpeta nueva toma su lugar", (instalada / "nueva.txt").exists())
    revisar("la vieja y la temporal se borran", not (instalada / "vieja.txt").exists()
            and not list(instalada.parent.glob("*.brooh-viejo-*")) and not (instalada.parent / ".brooh-nuevo").exists())

# reemplazar una versión ya publicada: espera los .zip nuevos y nunca firma los que ya estaban
import firmar
pasos, vistas = [], iter(("viejo", "viejo", "nuevo"))


def gh_de_mentira(*pide):
    pasos.append(pide[1])
    if pide[1] == "view":
        cual = next(vistas)
        return json.dumps({"assets": [{"id": cual + n, "name": n, "state": "uploaded"} for n in firmar.ARCHIVOS]})
    if pide[1] == "download":
        Path(pide[pide.index("-D") + 1], pide[pide.index("-p") + 1]).write_bytes(b"nuevo")


(raiz / "llave.dat").write_bytes(b"cifrada")
with patch.object(firmar, "gh", gh_de_mentira), patch.object(firmar, "LLAVE", raiz / "llave.dat"), patch.object(firmar.time, "sleep", lambda _: pasos.append("espera")), \
        patch.object(firmar, "_dpapi", lambda *_: privada.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())), \
        patch.object(firmar.subprocess, "run", lambda orden, **_: pasos.append(orden[-1])):
    firmar.reemplazar("v9.1.0")
revisar("al reemplazar una versión, mueve su etiqueta, construye y firma solo los .zip nuevos",
        pasos == ["view", "refs/remotes/origin/main:refs/tags/v9.1.0", "run", "view", "espera", "view", "download", "upload", "download", "upload"])

shutil.rmtree(raiz, ignore_errors=True)
print("\nTodo bien." if not fallos else f"\n{len(fallos)} fallaron.")
sys.exit(1 if fallos else 0)
