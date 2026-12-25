"""Que Brooh IA se descargue sola con un solo «sí»: Ollama, su cerebro, su voz y su oído. Y que los videos de ayuda abran.
No descarga nada de internet ni instala nada."""
import io
import os
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), LOCALAPPDATA=str(casa / "Local"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

import brooh_ia as ia
import brooh_voz
import libreta

libreta.CARPETA_LIBRETA = casa / "Libreta"
app = QApplication([])


def espera(que, segundos=8):
    limite = time.monotonic() + segundos
    while not que():
        assert time.monotonic() < limite, "tardó demasiado"
        QTest.qWait(10)


# ---------- qué piezas de voz le tocan a cada PC ----------
with patch.multiple(brooh_voz, oido_disponible=lambda: True, voz_natural_disponible=lambda: True):
    assert brooh_voz.piezas(7.8) == ["oido", "voz", "oido_preciso", "mi_voz"]         # una de 8 GB: Windows dice un poco menos
    assert brooh_voz.piezas(3.9) == ["oido", "voz", "mi_voz"]                         # con poca memoria, sin el oído grande
with patch.multiple(brooh_voz, oido_disponible=lambda: False, voz_natural_disponible=lambda: False):
    assert brooh_voz.piezas(16) == []                                                 # una copia sin la voz no ofrece nada
assert all(brooh_voz.megas(que) > 10 for que in brooh_voz.DESCARGAS)
print("Piezas para cada PC: bien", flush=True)

# ---------- la firma: solo vale la de Ollama ----------
for dice, vale in (("CN=Ollama Inc., O=Ollama Inc., L=Toronto, C=CA", True), ("O=Ollama Inc.", True), ("CN=X, O=Not Ollama Inc., C=CA", False),
                   ("CN=Ollama Inc., O=Otra Cosa, C=CA", False), ("CN=X, O=Ollama Inc. Falsa, C=CA", False), ("", False)):
    with patch.object(ia.subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=dice + "\r\n")):
        assert ia.lo_firmo_ollama("x.exe") is vale, dice
if ia.ES_WINDOWS:
    sin_firma = casa / "sin firma.exe"
    sin_firma.write_bytes(b"MZ" + bytes(500))
    assert not ia.lo_firmo_ollama(sin_firma)
    assert not ia.lo_firmo_ollama(Path(os.environ["SystemRoot"], "System32", "notepad.exe"))      # bien firmado, pero por Microsoft
print("Firma de Ollama: bien", flush=True)

# ---------- descargarlo: si se corta, sigue donde iba ----------
DATOS = os.urandom(3 * 1024 * 1024)
pedidos, cortar = [], [True]


class Respuesta(io.BytesIO):
    """Lo que contestaría ollama.com. (Un servidor de verdad en esta PC a veces cortaba la conexión sin motivo.)"""

    def __init__(self, desde, status):
        super().__init__(DATOS[desde:desde + 1024 * 1024] if cortar[0] else DATOS[desde:])
        self.status, self.headers = status, {"Content-Length": str(len(DATOS) - desde)}


def abrir_url(pedido, timeout=None):
    rango = pedido.get_header("Range")
    pedidos.append(rango)
    desde = int(rango[6:-1]) if rango else 0
    if desde >= len(DATOS):
        raise HTTPError(pedido.full_url, 416, "Range Not Satisfiable", {}, None)
    return Respuesta(desde, 206 if rango else 200)


corridos = []


def instalar(firma=True, codigo=0):
    """Corre el hilo de verdad, con una página de mentira y sin ejecutar nada. Devuelve (salió bien, mensaje, sin red)."""
    fin, hilo = [], ia.HiloOllama()
    hilo.terminado.connect(lambda bien, texto: fin.append((bien, texto)))

    def correr(orden, **_):
        assert Path(orden[0]).read_bytes() == DATOS, "se instaló algo incompleto"
        corridos.append(orden[1:])
        return SimpleNamespace(poll=lambda: codigo, returncode=codigo)
    with patch.object(brooh_voz.urllib.request, "urlopen", abrir_url), patch.object(ia, "lo_firmo_ollama", lambda ruta: firma), patch.object(ia.subprocess, "Popen", correr):
        hilo.run()
    return (*fin[0], hilo.sin_red)


assert str(ia.HiloOllama.CARPETA).startswith(str(casa))
bien, mensaje, sin_red = instalar()
assert not bien and sin_red and "Sigo en un minuto" in mensaje and not corridos          # se cortó: no instala, y guarda lo que llegó
cortar[0] = False
assert instalar() == (True, "", False) and pedidos == [None, "bytes=1048576-"]            # siguió donde iba
assert corridos == [["/VERYSILENT", "/NORESTART", "/SUPPRESSMSGBOXES"]] and not list(ia.HiloOllama.CARPETA.iterdir())
corridos.clear()
bien, mensaje, sin_red = instalar(firma=False)
assert not bien and not sin_red and "estos pasos" in mensaje and not corridos             # otra firma: no se ejecuta nunca
assert not list(ia.HiloOllama.CARPETA.iterdir()), "el instalador falso se queda en el disco"
assert instalar(codigo=5)[0] is False
(ia.HiloOllama.CARPETA / "OllamaSetup.exe.parcial").write_bytes(DATOS)                    # un pedazo que no cuadra: lo tira
assert not instalar()[0] and not list(ia.HiloOllama.CARPETA.iterdir()) and instalar()[0]
print("Instalar Ollama solo: bien", flush=True)

# ---------- un solo «sí» y se descarga todo, en orden ----------
ia.calcular_paleta({})
PC = {"ram_gb": 15.7, "ram_libre_gb": 8.0, "disco_libre_gb": 200.0, "vram_gb": 6.0, "apple_silicon": False, "sistema_viejo": False,
      "grafica": "", "sistema": "Windows 11", "procesador": ""}
listas, hecho, mundo = set(), [], {}


def nuevo(**pc):
    """Un núcleo que no toca internet: anota lo que pediría, y `mundo` dice cómo está la PC."""
    n = ia.NucleoIA()
    mundo.clear()
    mundo.update(ollama=None, instalado=False)
    listas.clear()
    hecho.clear()
    n.revisar_pc = lambda: n._al_saber_pc({**PC, **pc})
    n.revisar_ollama = lambda: n._al_saber_ollama(mundo["ollama"])
    n.descargar_voz = lambda que: (hecho.append(que), n.descargas_voz.__setitem__(que, SimpleNamespace(parar=False)))
    n.instalar_ollama = lambda: (hecho.append("ollama"), setattr(n, "hilo_ollama", SimpleNamespace(parar=False, sin_red=mundo.get("sin_red", False))))
    n.descargar = lambda modelo: (hecho.append(modelo), setattr(n, "hilo_descarga", True), n.descarga.update(modelo=modelo))
    n.listos = []
    n.todo_listo.connect(lambda: n.listos.append(1))
    return n


def llega_voz(n, bien=True):
    que = next(iter(n.descargas_voz))
    if bien:
        listas.add(que)
    n.descargas_voz.clear()
    if not bien:
        n.tropezar()
    n.cambio.emit()
    QTest.qWait(20)


def llega_ollama(n, error=""):
    n._al_terminar_ollama(not error, error)
    QTest.qWait(20)


mundo_real = patch.multiple(ia, ollama_instalado=lambda: mundo.get("instalado", False), ES_WINDOWS=True, ES_MAC=False,
                            abrir_ollama=lambda: hecho.append("abrir") or mundo.update(ollama=[]))
voz_real = patch.multiple(brooh_voz, descarga_lista=lambda que: que in listas, oido_disponible=lambda: True, voz_natural_disponible=lambda: True)
with mundo_real, voz_real:
    n = nuevo()
    asistente = ia.Asistente(n, "Segoe UI")
    asistente.show()
    QTest.qWait(50)
    dice = asistente.descargo.text()
    assert "Yo descargo todo: 6.0 GB" in dice and "Ollama" in dice and "Estándar: 3.3 GB" in dice, dice      # lo sabes antes de aceptar
    assert asistente.boton_siguiente.text() == "Sí, descargar todo" and not hecho                            # y nada empieza sin tu sí
    asistente.boton_siguiente.click()
    QTest.qWait(50)
    assert n.activada and hecho == ["oido", "ollama"] and ia.quedo_a_medias(), hecho                         # primero lo que oye «Oye Brooh»
    assert asistente.panel_cerebro.boton_accion.text() == "Instalando" and not asistente.panel_cerebro.boton_accion.isEnabled()
    assert asistente.boton_siguiente.text() == "Siguiente" and asistente.boton_secundario.isVisible()        # todavía se puede elegir solo la nube
    llega_voz(n)
    mundo.update(instalado=True)
    llega_ollama(n)
    n.reloj_ollama.timeout.emit()
    QTest.qWait(50)
    assert list(dict.fromkeys(hecho)) == ["oido", "ollama", "voz", "abrir", "qwen3.5:4b"], hecho             # Ollama, lo abre y baja su cerebro
    asistente.ir_a(2)
    assert not asistente.panel_habla.boton.isEnabled() and all(f.isVisible() for f in asistente.panel_habla.filas.values())
    llega_voz(n), llega_voz(n), llega_voz(n)
    assert hecho[-2:] == ["oido_preciso", "mi_voz"] and not n.listos and ia.quedo_a_medias()                  # falta el cerebro
    mundo.update(ollama=["qwen3.5:4b"])
    n.reloj_descarga = SimpleNamespace(stop=lambda: None)
    n._al_terminar_descarga(True, "")
    QTest.qWait(50)
    assert n.listos == [1] and not n.ajustes["preparar"] and not n.reloj_ollama.isActive() and not ia.quedo_a_medias()
    cuantas = len(hecho)
    n.seguir_preparando()
    assert len(hecho) == cuantas and n.listos == [1]
    asistente.ir_a(0)
    assert "Ya tienes todo" in asistente.descargo.text() and asistente.boton_siguiente.text() == "Sí, activar"
    asistente.close()
    print("Un solo sí: bien", flush=True)

    # ---------- «No, gracias»: no se descarga nada ----------
    n = nuevo()
    asistente = ia.Asistente(n, "Segoe UI")
    asistente.show()
    QTest.qWait(30)
    asistente.boton_secundario.click()
    QTest.qWait(30)
    assert not hecho and n.ajustes["activada"] is False and not n.ajustes["preparar"]
    asistente.close()

    # ---------- «Usaré solo la nube»: la voz sí, el cerebro no ----------
    n = nuevo()
    asistente = ia.Asistente(n, "Segoe UI")
    asistente.show()
    QTest.qWait(30)
    asistente.boton_siguiente.click()
    QTest.qWait(30)
    instalador = n.hilo_ollama
    asistente.boton_secundario.click()
    assert instalador.parar and n.ajustes["modo"] == "nube"
    llega_ollama(n)                                             # se detuvo: no es un fallo
    for _ in range(4):
        llega_voz(n)
    assert hecho.count("ollama") == 1 and "abrir" not in hecho and n.listos == [1] and n.tropiezos == 0, hecho
    asistente.close()
    print("No y solo la nube: bien", flush=True)

    # ---------- sin internet: espera un minuto, sigue, y a las seis se detiene ----------
    n = nuevo()
    mundo["sin_red"] = True
    asistente = ia.Asistente(n, "Segoe UI")
    asistente.siguiente()                                       # la vez pasada fue solo la nube: decir que sí la cambia
    assert n.ajustes["modo"] == "auto"
    QTest.qWait(30)
    llega_ollama(n, "Se cortó")
    assert hecho.count("ollama") == 1 and not n.ollama_a_mano                                # no insiste al momento
    for _ in range(9):
        n.no_antes = 0.0
        n.seguir_preparando()
        if n.hilo_ollama:
            llega_ollama(n, "Se cortó")
    assert hecho.count("ollama") == 6 and not n.preparando() and n.ajustes["preparar"]       # al abrir Brooh otra vez, sigue
    listas_antes = set(listas)
    otra_vez = nuevo()
    listas.update(listas_antes)
    assert otra_vez.ajustes["preparar"] and otra_vez.activada
    espera(lambda: "ollama" in hecho)
    print("Sin internet y al volver a abrir: bien", flush=True)

    # ---------- otra firma: enseña los pasos a mano y no lo intenta otra vez ----------
    llega_ollama(otra_vez, "No pude instalar Ollama. Instálalo tú con estos pasos.")
    otra_vez.no_antes = 0.0
    otra_vez.seguir_preparando()
    panel = ia.PanelCerebro(otra_vez)
    assert otra_vez.ollama_a_mano and hecho.count("ollama") == 1 and panel.boton_accion.text() == "Descargar Ollama" and "OllamaSetup.exe" in panel.texto_paso.text()
    otra_vez.activar(False)
    assert not otra_vez.ajustes["preparar"] and not ia.quedo_a_medias()                      # la apagas: deja de descargar

    # ---------- una PC que no puede: lo dice, y no baja un cerebro que no va a usar ----------
    n = nuevo(disco_libre_gb=9.0)
    n.ajustes["modo"] = "auto"
    n.activar(True), n.preparar_todo()
    QTest.qWait(30)
    assert "ollama" not in hecho and [nombre for nombre, _ in n.por_descargar()] == ["Su voz y su oído"], n.por_descargar()
    asistente = ia.Asistente(n, "Segoe UI")
    assert "no tiene memoria o espacio" in asistente.descargo.text()
    print("Firma ajena y PC sin espacio: bien", flush=True)

    # ---------- en Mac, Ollama se instala a mano y lo demás sigue solo ----------
    with patch.multiple(ia, ES_WINDOWS=False, ES_MAC=True):
        n = nuevo()
        n.activar(True), n.preparar_todo()
        QTest.qWait(30)
        assert hecho == ["oido"]
        mundo.update(instalado=True, ollama=[])
        n.reloj_ollama.timeout.emit()
        QTest.qWait(30)
        assert hecho == ["oido", "qwen3.5:4b"], hecho
        n.activar(False)
    print("En Mac: bien", flush=True)

# ---------- los videos de ayuda: existen, se abren, y el instalador los lleva ----------
import ayuda

abiertos = []
with patch.object(ayuda.QDesktopServices, "openUrl", lambda url: abiertos.append(url) or True):
    for cual in ayuda.VIDEOS:
        ayuda.ver_video(cual)
    assert [Path(u.toLocalFile()).name for u in abiertos] == list(ayuda.VIDEOS.values()) and all(Path(u.toLocalFile()).stat().st_size > 10 ** 6 for u in abiertos)
    abiertos.clear()
    with patch.object(ayuda, "CARPETA", casa / "sin videos"):
        ayuda.ver_video("nube")
    assert abiertos[0].toString().endswith("#videos")                                        # una copia sin ellos: en la página
aqui = Path(__file__).parent
for receta in (aqui / "actualizarBrooh.bat", aqui / "actualizarBrooh.command", aqui.parent / ".github" / "workflows" / "construir.yml"):
    texto = receta.read_text(encoding="utf-8")
    assert texto.count("videos") >= texto.count("--add-data") // 3 > 0, receta.name
pagina = (aqui.parent / "web" / "index.html").read_text(encoding="utf-8")
assert 'id="videos"' in pagina and all(f"videos/{nombre}" in pagina for nombre in ayuda.VIDEOS.values())
print("Videos de ayuda: bien", flush=True)

print("Todo bien: Brooh IA se descarga sola")
sys.stdout.flush()
sys.exit()
