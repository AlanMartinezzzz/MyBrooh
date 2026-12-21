"""Versiones nuevas de Brooh: avisar y actualizar con un clic.

Brooh mira la lista oficial de versiones en GitHub y te avisa. Solo se actualiza si tú tocas
Actualizar, y solo si el .zip trae la firma de Alan: sin ella no instala nada.
"""
import base64
import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from ajustes import VERSION
from brooh_voz import _dentro

URL_VERSIONES = "https://api.github.com/repos/AlanMartinezzzz/MyBrooh/releases?per_page=10"
PREFIJO_OFICIAL = "https://github.com/AlanMartinezzzz/MyBrooh/"
DESCARGAS_OFICIALES = PREFIJO_OFICIAL + "releases/download/"
FORMA_ETIQUETA = r"v?\d+\.\d+\.\d+([\-.][A-Za-z0-9.]+)?"
LLAVE_PUBLICA = "X4d7ARC+2SUWy3JkOpaKtOETMnjMGw4EoxjgFxvKebs="   # la llave pública de Alan (Ed25519); la crea «python firmar.py crear»
ES_MAC = sys.platform == "darwin"
ZIP_DEL_SISTEMA = "Brooh-Mac.zip" if ES_MAC else "Brooh-Windows.zip"
TOPE_ZIP = 1024 ** 3        # un Brooh pesa unos 200 MB: más de 1 GB es sospechoso


def _clave(version):
    """'v1.0.0-beta.3' -> ((1,0,0), (0,'beta',3)); una versión final le gana a sus betas."""
    v = str(version).strip().lstrip("vV")
    numeros, _, pre = v.partition("-")
    n = tuple(int(x) for x in re.findall(r"\d+", numeros)[:3]) or (0,)
    if not pre:
        return n, (1, "", 0)
    partes = re.findall(r"[A-Za-z]+|\d+", pre)
    texto = partes[0].lower() if partes else ""
    num = int(partes[1]) if len(partes) > 1 and partes[1].isdigit() else 0
    return n, (0, texto, num)


def es_mas_nueva(candidata, actual=VERSION):
    try:
        return _clave(candidata) > _clave(actual)
    except Exception:
        return False


def buscar_version_nueva():
    """Devuelve (etiqueta, enlace, titulo) de la versión más nueva, o None si ya estás al día."""
    pedido = urllib.request.Request(URL_VERSIONES, headers={"User-Agent": "Brooh/" + VERSION,
                                                           "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(pedido, timeout=10) as respuesta:
        lista = json.loads(respuesta.read(2_000_000).decode("utf-8"))
    mejor = None
    for r in lista:
        etiqueta = str(r.get("tag_name", ""))
        enlace = str(r.get("html_url", ""))
        if r.get("draft") or not re.fullmatch(FORMA_ETIQUETA, etiqueta):
            continue
        if not enlace.startswith(PREFIJO_OFICIAL):
            continue                                   # solo enlaces de la página oficial de Brooh
        if es_mas_nueva(etiqueta) and (mejor is None or es_mas_nueva(etiqueta, mejor[0])):
            mejor = (etiqueta, enlace, str(r.get("name") or etiqueta)[:80])
    return mejor


class HiloActualizacion(QThread):
    """Mira en segundo plano. Si no hay internet, calla."""
    resultado = Signal(str, str, str, bool)       # etiqueta, enlace, titulo, salió_bien

    def run(self):
        try:
            nueva = buscar_version_nueva()
            self.resultado.emit(*(nueva or ("", "", "")), True)
        except Exception:
            self.resultado.emit("", "", "", False)


# ---------- Actualizar con un clic ----------

def mensaje_firmado(etiqueta, nombre, huella):
    """Lo que firma Alan. La versión va dentro: nadie puede hacer pasar un .zip viejo por uno nuevo."""
    return f"Brooh\n{etiqueta}\n{nombre}\n{huella}".encode("utf-8")


def firma_valida(etiqueta, nombre, huella, firma, llave=None):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    try:
        publica = Ed25519PublicKey.from_public_bytes(base64.b64decode(llave or LLAVE_PUBLICA))
        publica.verify(base64.b64decode(firma), mensaje_firmado(etiqueta, nombre, huella))
        return True
    except Exception:
        return False


def carpeta_instalada():
    """Lo que se cambia: la carpeta Brooh en Windows o Brooh.app en Mac. None si corre desde el código."""
    if not getattr(sys, "frozen", False):
        return None
    programa = Path(sys.executable).resolve()
    return programa.parents[2] if ES_MAC else programa.parent       # Brooh.app/Contents/MacOS/Brooh


def se_puede_actualizar():
    carpeta = carpeta_instalada()
    return bool(LLAVE_PUBLICA) and carpeta is not None and sys.platform in ("win32", "darwin") \
        and all(os.access(c, os.W_OK) for c in (carpeta, carpeta.parent))


def _bajar(url, destino, avisar, tope):
    """Baja a un archivo y devuelve su huella SHA-256."""
    huella, bajado = hashlib.sha256(), 0
    pedido = urllib.request.Request(url, headers={"User-Agent": "Brooh/" + VERSION})
    with urllib.request.urlopen(pedido, timeout=30) as respuesta, open(destino, "wb") as archivo:
        total = int(respuesta.headers.get("Content-Length") or 0)
        while trozo := respuesta.read(256 * 1024):
            bajado += len(trozo)
            if bajado > tope:
                raise ValueError("la descarga es demasiado grande")
            archivo.write(trozo)
            huella.update(trozo)
            if total and avisar:
                avisar(f"Descargando {bajado * 100 // total} %")
    return huella.hexdigest()


def preparar_version(etiqueta, carpeta, avisar=None, origen=DESCARGAS_OFICIALES):
    """Baja la versión, comprueba la firma y la deja lista junto a la actual. Devuelve la carpeta nueva."""
    if not re.fullmatch(FORMA_ETIQUETA, etiqueta):
        raise ValueError("versión rara")
    url = f"{origen}{etiqueta}/{ZIP_DEL_SISTEMA}"
    lugar = Path(carpeta).parent / ".brooh-nuevo"          # en el mismo disco: así el cambio es instantáneo
    shutil.rmtree(lugar, ignore_errors=True)
    lugar.mkdir()
    comprimido = lugar / ZIP_DEL_SISTEMA
    huella = _bajar(url, comprimido, avisar, TOPE_ZIP)
    firma = lugar / (ZIP_DEL_SISTEMA + ".sig")
    _bajar(url + ".sig", firma, None, 1024)
    if avisar:
        avisar("Comprobando la firma")
    if not firma_valida(etiqueta, ZIP_DEL_SISTEMA, huella, firma.read_text("ascii").strip()):
        raise ValueError("la firma no es de Brooh")
    if avisar:
        avisar("Preparando")
    with zipfile.ZipFile(comprimido) as archivo:
        if not all(_dentro(lugar, n) for n in archivo.namelist()) or \
                sum(i.file_size for i in archivo.infolist()) > 3 * TOPE_ZIP:
            raise ValueError("el archivo comprimido es inseguro")
        if not ES_MAC:
            archivo.extractall(lugar)
    if ES_MAC:          # ditto guarda los enlaces y permisos que Brooh.app necesita; zipfile los pierde
        subprocess.run(["ditto", "-x", "-k", str(comprimido), str(lugar)], check=True, timeout=600)
    comprimido.unlink()
    firma.unlink()
    nueva = lugar / ("Brooh.app" if ES_MAC else "Brooh")
    programa = nueva / ("Contents/MacOS/Brooh" if ES_MAC else "Brooh.exe")
    if not programa.is_file():
        raise ValueError("el archivo no trae a Brooh")
    return nueva


CAMBIO_WINDOWS = r"""param([int]$Proceso, [string]$Vieja, [string]$Nueva, [string]$Programa)
$respaldo = "$Vieja.brooh-viejo-$Proceso"
Wait-Process -Id $Proceso -Timeout 60 -ErrorAction SilentlyContinue
for ($i = 0; $i -lt 40 -and (Test-Path -LiteralPath $Vieja); $i++) {
  try { Rename-Item -LiteralPath $Vieja -NewName (Split-Path $respaldo -Leaf) -ErrorAction Stop }
  catch { Start-Sleep -Milliseconds 500 }
}
if (Test-Path -LiteralPath $Vieja) { Start-Process -FilePath (Join-Path $Vieja $Programa); exit 1 }
try { Move-Item -LiteralPath $Nueva -Destination $Vieja -ErrorAction Stop }
catch { Rename-Item -LiteralPath $respaldo -NewName (Split-Path $Vieja -Leaf); Start-Process -FilePath (Join-Path $Vieja $Programa); exit 1 }
Start-Process -FilePath (Join-Path $Vieja $Programa)
Remove-Item -LiteralPath (Split-Path $Nueva), $respaldo -Recurse -Force -ErrorAction SilentlyContinue
"""

CAMBIO_MAC = """PROCESO=$1; VIEJA=$2; NUEVA=$3
while kill -0 "$PROCESO" 2>/dev/null; do sleep 0.5; done
RESPALDO="$VIEJA.brooh-viejo-$PROCESO"
mv "$VIEJA" "$RESPALDO" || { open "$VIEJA"; exit 1; }
if ! mv "$NUEVA" "$VIEJA"; then mv "$RESPALDO" "$VIEJA"; open "$VIEJA"; exit 1; fi
open "$VIEJA"
rm -rf "$RESPALDO" "$(dirname "$NUEVA")"
"""


def lanzar_cambio(nueva, carpeta, proceso=None, programa=None):
    """Deja corriendo un ayudante que espera a que Brooh se cierre, cambia la carpeta y lo vuelve a abrir.
    Si algo falla, regresa la versión de antes."""
    proceso = str(proceso or os.getpid())
    guion = Path(tempfile.mkdtemp(prefix="brooh-cambio-")) / ("cambio.sh" if ES_MAC else "cambio.ps1")
    guion.write_text(CAMBIO_MAC if ES_MAC else CAMBIO_WINDOWS, encoding="utf-8")
    if ES_MAC:
        subprocess.Popen(["/bin/sh", str(guion), proceso, str(carpeta), str(nueva)], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
                          "-File", str(guion), proceso, str(carpeta), str(nueva),
                          programa or Path(sys.executable).name],
                         creationflags=0x08000000 | 0x00000200,        # sin ventana · grupo propio
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def motivo_de(error):
    if isinstance(error, (urllib.error.URLError, TimeoutError)):
        return "no hay internet"
    if isinstance(error, PermissionError):
        return "no puedo escribir en su carpeta"
    if isinstance(error, ValueError):
        return str(error)
    return "algo falló"


class HiloInstalar(QThread):
    """Baja y prepara la versión nueva en segundo plano."""
    avance = Signal(str)
    terminado = Signal(str, str)          # carpeta nueva (vacía si falló), motivo

    def __init__(self, etiqueta, carpeta):
        super().__init__()
        self.etiqueta, self.carpeta = etiqueta, carpeta

    def run(self):
        try:
            self.terminado.emit(str(preparar_version(self.etiqueta, self.carpeta, self.avance.emit)), "")
        except Exception as error:
            logging.getLogger("brooh").exception("No pude preparar la versión nueva")
            shutil.rmtree(Path(self.carpeta).parent / ".brooh-nuevo", ignore_errors=True)
            self.terminado.emit("", motivo_de(error))
