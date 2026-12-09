"""Avisos de versión nueva de Brooh.

Brooh solo MIRA la lista oficial de versiones en GitHub y te avisa. Nunca descarga ni
instala nada solo: la persona abre la página oficial y decide.
"""
import json
import re
import urllib.request

from PySide6.QtCore import QThread, Signal

from ajustes import VERSION

URL_VERSIONES = "https://api.github.com/repos/AlanMartinezzzz/MyBrooh/releases?per_page=10"
PREFIJO_OFICIAL = "https://github.com/AlanMartinezzzz/MyBrooh/"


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
        if r.get("draft") or not re.fullmatch(r"v?\d+\.\d+\.\d+([\-.][A-Za-z0-9.]+)?", etiqueta):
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
