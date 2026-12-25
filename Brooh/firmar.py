"""Firma de Alan para las versiones de Brooh (solo en la PC de Alan; no va dentro de Brooh).

    python firmar.py crear              crea la llave (una sola vez) y una copia para guardar en una USB
    python firmar.py crear copia.pem    recupera la llave desde esa copia (PC nueva)
    python firmar.py firmar [v1.2.3]    espera los .zip de esa versión en GitHub, los firma y sube la firma
    python firmar.py reemplazar         cambia los .zip de la versión ya publicada por los del código de hoy, y los firma

La llave secreta se guarda con candado de Windows (DPAPI): solo tu usuario puede abrirla.
Brooh trae la parte pública y no instala ningún .zip que no traiga esta firma.
"""
import base64
import hashlib
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from actualizaciones import firma_valida, mensaje_firmado
from ajustes import VERSION
from seguridad import _dpapi

REPO = "AlanMartinezzzz/MyBrooh"
ARCHIVOS = ("Brooh-Windows.zip", "Brooh-Mac.zip")
LLAVE = Path.home() / ".brooh-firma" / "llave.dat"
ESPERA_MAXIMA = 90 * 60          # GitHub tarda unos 20 minutos en construir los dos


def publica_de(privada):
    crudo = privada.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return base64.b64encode(crudo).decode("ascii")


def crear(copia=None):
    if LLAVE.exists():
        sys.exit("Ya tienes una llave. No la cambio: los Brooh instalados solo confían en esa.")
    if copia:
        privada = serialization.load_pem_private_key(Path(copia).read_bytes(), password=None)
    else:
        privada = Ed25519PrivateKey.generate()
        respaldo = Path.home() / "Desktop" / "Llave de Brooh - copia para USB.pem"
        respaldo.write_bytes(privada.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                   serialization.NoEncryption()))
        print(f"Copia de tu llave: {respaldo}\nPásala a una USB y bórrala del Escritorio. No la compartas.")
    crudo = privada.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                                  serialization.NoEncryption())
    LLAVE.parent.mkdir(exist_ok=True)
    LLAVE.write_bytes(_dpapi(crudo, True))
    print(f"Llave pública (va en LLAVE_PUBLICA de actualizaciones.py):\n{publica_de(privada)}")


def gh(*argumentos):
    return subprocess.run(["gh", *argumentos, "--repo", REPO], capture_output=True, text=True, check=True).stdout


def archivos(etiqueta):
    return json.loads(gh("release", "view", etiqueta, "--json", "assets"))["assets"]


def reemplazar(etiqueta):
    """La misma versión con el código de hoy. Su etiqueta también se mueve: si no, apuntaría al código anterior."""
    viejos = {a["id"] for a in archivos(etiqueta)}
    subprocess.run(["git", "push", "--force", "origin", f"refs/remotes/origin/main:refs/tags/{etiqueta}"], cwd=Path(__file__).parent, check=True)
    gh("workflow", "run", "construir.yml", "-f", f"version={etiqueta}")
    firmar(etiqueta, viejos)


def firmar(etiqueta, viejos=()):
    privada = Ed25519PrivateKey.from_private_bytes(_dpapi(LLAVE.read_bytes(), False))
    print(f"Esperando a que GitHub construya {etiqueta}. Puede tardar unos 20 minutos.")
    limite = time.time() + ESPERA_MAXIMA
    while True:
        try:
            listos = {a["name"] for a in archivos(etiqueta) if a.get("state", "uploaded") == "uploaded" and a["id"] not in viejos}
        except subprocess.CalledProcessError:
            listos = set()                      # la versión aún no está publicada
        faltan = [n for n in ARCHIVOS if n not in listos]
        if not faltan or time.time() > limite:
            break
        time.sleep(30)
    with tempfile.TemporaryDirectory() as carpeta:
        for nombre in ARCHIVOS:
            if nombre in faltan:
                print(f"{nombre}: no llegó, no lo firmo.")
                continue
            gh("release", "download", etiqueta, "-p", nombre, "-D", carpeta, "--clobber")
            huella = hashlib.sha256(Path(carpeta, nombre).read_bytes()).hexdigest()
            firma = base64.b64encode(privada.sign(mensaje_firmado(etiqueta, nombre, huella))).decode("ascii")
            assert firma_valida(etiqueta, nombre, huella, firma, publica_de(privada))
            Path(carpeta, nombre + ".sig").write_text(firma, encoding="ascii")
            gh("release", "upload", etiqueta, str(Path(carpeta, nombre + ".sig")), "--clobber")
            print(f"{nombre}: firmado.")
    if faltan:
        sys.exit(1)


if __name__ == "__main__":
    orden = sys.argv[1:2]
    if orden == ["crear"]:
        crear(sys.argv[2] if len(sys.argv) > 2 else None)
    elif orden == ["firmar"]:
        firmar(sys.argv[2] if len(sys.argv) > 2 else "v" + VERSION)
    elif orden == ["reemplazar"]:
        reemplazar("v" + VERSION)
    else:
        print(__doc__)
