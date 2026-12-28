"""Revisa lo que solo pasa en una Mac:  python prueba_mac.py
Funciona también en Windows: hace como si la computadora fuera una Mac y pone de mentira lo que contesta macOS. Eso revisa lo que
Brooh decide, no lo que hace macOS de verdad: para eso, en una Mac,  python prueba_mac.py pantalla
No abre nada tuyo, no toca tu ~/.brooh ni tus apps."""
import contextlib
import json
import os
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path
from types import ModuleType, SimpleNamespace

DE_VERDAD = "pantalla" in sys.argv                         # con ventanas reales de macOS
if DE_VERDAD and sys.platform != "darwin":
    sys.exit("«pantalla» solo funciona en una Mac")
casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_FONTDIR=r"C:\Windows\Fonts")
if not DE_VERDAD:
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
(casa / ".brooh").mkdir()
(casa / ".brooh" / "config.json").write_text(json.dumps({"intro": False, "recorrido_visto": True, "musica": False, "hoy": False, "rendimiento": False}))
from PySide6.QtCore import QObject
import comun                                               # lo de Python se carga antes: solo Brooh cree que es Mac
import asyncio, ctypes, multiprocessing, platform, socket, subprocess, urllib.request, uuid, zipfile
import psutil
sys.platform, platform.system, comun.winreg = "darwin", lambda: "Darwin", None

llamadas, contesta, tarda = [], {}, 0.0                    # lo que Brooh le pide a macOS, y lo que macOS le contestaría


def programa_falso(orden, **_):
    llamadas.append((orden, threading.current_thread() is threading.main_thread()))
    time.sleep(tarda)
    if orden[0] == "osascript":
        texto = next((v for k, v in contesta.items() if k in orden[-1]), "")
        return SimpleNamespace(returncode=0, stdout=texto, stderr="")
    return SimpleNamespace(returncode=0, stdout="", stderr="")


de_verdad, subprocess.run = subprocess.run, programa_falso
subprocess.Popen = lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError("nada de abrir programas en la prueba"))
from main import *
import brooh_acciones
import captura
import celular
import enfoque
import islas
import libreta
import medios
import mini_brooh
import sistema
import ventana_brooh
from mini_brooh import MiniBrooh, TOCABLE
from unittest.mock import patch
from PySide6.QtGui import QScreen
from PySide6.QtTest import QTest
from shiboken6 import isValid

assert ES_MAC
libreta.CARPETA_LIBRETA = casa / "Documentos" / "Libreta"
celular.carpeta_celular = lambda: casa / "Documentos" / "Del celular"
ventana_brooh.ventana_en_pantalla_completa = lambda: None  # si tú ves un video, aquí no cuenta


def fallo(*error):                                         # también los que pasan dentro de Qt, que no detienen el programa
    traceback.print_exception(*error)
    sys.stdout.flush()
    os._exit(1)


sys.excepthook = fallo
app = QApplication(sys.argv)
app.setQuitOnLastWindowClosed(False)
cargar_fuentes()


def hasta(que, segundos=6):
    fin = time.monotonic() + segundos
    while not que():
        assert time.monotonic() < fin, "no pasó a tiempo"
        QTest.qWait(20)


def mini_de(ventana):
    """El mini Brooh, ya parado en esa ventana."""
    hasta(lambda: any(m.anfitriona is ventana and m.isVisible() for m in ventana.findChildren(MiniBrooh)), 15)
    return next(m for m in ventana.findChildren(MiniBrooh) if m.anfitriona is ventana)


# ======================================================================
#  Con ventanas de verdad (solo en una Mac)
# ======================================================================
def con_pantalla():
    import Quartz
    from AppKit import NSScreen, NSWindow
    fotos = Path(os.environ.get("FOTOS", casa))
    fotos.mkdir(parents=True, exist_ok=True)
    da_clics = Quartz.CGPreflightPostEventAccess()         # ¿esta Mac deja mandar clics de verdad?

    def mouse_en(punto):                                   # así no hace falta el permiso de Accesibilidad
        Quartz.CGWarpMouseCursorPosition((punto.x(), punto.y()))
        QTest.qWait(200)

    def clic_en(punto):
        mouse_en(punto)
        for tipo in (Quartz.kCGEventLeftMouseDown, Quartz.kCGEventLeftMouseUp):
            Quartz.CGEventPost(Quartz.kCGHIDEventTap, Quartz.CGEventCreateMouseEvent(None, tipo, (punto.x(), punto.y()), Quartz.kCGMouseButtonLeft))
            QTest.qWait(80)

    def de_quien(numero):
        """La ventana de Brooh que tiene ese número, o el nombre de la otra app."""
        for w in app.topLevelWidgets():
            suya = sistema.ventana_de_mac(w) if w.isVisible() else None
            if suya is not None and suya.windowNumber() == numero:
                return w
        otra = next((v for v in Quartz.CGWindowListCopyWindowInfo(0, 0) or [] if v["kCGWindowNumber"] == numero), {})
        return f"{otra.get('kCGWindowOwnerName', 'nadie')} (capa {otra.get('kCGWindowLayer')})"

    latido = [time.monotonic(), 0.0]                       # la pausa más larga: si Brooh se congela, no late

    def late():
        latido[:] = time.monotonic(), max(latido[1], time.monotonic() - latido[0])
    pulso = QTimer()
    pulso.timeout.connect(late)
    pulso.start(20)

    b = Brooh()
    b.show()
    QTest.qWait(1500)
    yo, alto, mal = sistema.ventana_de_mac(b), NSScreen.screens()[0].frame().size.height, []
    print("Pantalla:", app.primaryScreen().geometry().getRect(), "· clics de verdad:", bool(da_clics), flush=True)
    QImage(300, 400, QImage.Format_RGB32).save(str(casa / "foto.png"))
    for nombre, abrir in (("ajustes", b.abrir_ajustes), ("libreta", b.abrir_libreta), ("agenda", b.abrir_agenda), ("celular", b.abrir_celular),
                          ("manual", b.abrir_manual), ("pdf", lambda: b.agregar_archivos([casa / "foto.png"]))):
        latido[:] = time.monotonic(), 0.0
        abrir()
        if nombre == "pdf":
            hasta(lambda: b.ventanilla is not None and b.ventanilla.isVisible())
        a = b.ventanilla if nombre == "pdf" else getattr(b, f"ventana_{nombre}")
        hasta(lambda: a.isMaximized() or any(m.anfitriona is a and m.isVisible() for m in a.findChildren(MiniBrooh)), 15)
        QTest.qWait(1200)                                  # ya acabó de abrirse
        pausa = latido[1]
        m = None if a.isMaximized() else mini_de(a)        # llena la pantalla: ahí el mini no va
        suya, mia = sistema.ventana_de_mac(a), m and sistema.ventana_de_mac(m)
        assert suya is not None and yo is not None, "no encontré las ventanas de macOS"
        if nombre == "pdf":
            equis, caja = a.botones_ventana()["cerrar"], QRectF(a.rect())
        else:
            z = a.escala_ventana()
            equis, caja = a.zonas()["cerrar"].center() * z, a.tarjeta_real()
        # 1) el nivel de cada una: Brooh sobre la barra de menús, su ventana no más arriba que los cuadros de macOS (8), y el mini sobre ella
        niveles = yo.level(), suya.level(), mia.level() if m else None
        fallas = [] if niveles[0] == 25 and niveles[1] <= 8 and (m is None or niveles[2] >= niveles[1]) else ["niveles"]
        # 2) quién recibe el clic, según macOS, en su ✕ y en nueve puntos de la ventana
        tapan, suyos = set(), 0
        for lugar in (equis, *(QPointF(caja.x() + caja.width() * x, caja.y() + caja.height() * y) for x in (0.2, 0.5, 0.8) for y in (0.25, 0.5, 0.75))):
            punto, limite = a.mapToGlobal(lugar.toPoint()), time.monotonic() + 5
            while True:                                    # si el muñequito está justo ahí, se espera a que se quite
                mouse_en(punto)
                quien = de_quien(NSWindow.windowNumberAtPoint_belowWindowWithWindowNumber_((punto.x(), alto - punto.y()), 0))
                if not isinstance(quien, MiniBrooh) or time.monotonic() > limite:
                    break
            suyos += quien is a
            if isinstance(quien, str):
                tapan.add(quien)                           # un aviso de otra app encima: no es cosa de Brooh
            elif quien is not a and not (quien is b and sistema.se_ve_en(b, b.mapFromGlobal(punto))):
                fallas.append(f"{type(quien).__name__} se queda con el clic en {punto.toTuple()}")
        if suyos < 5:
            fallas.append(f"solo {suyos} de 10 puntos le llegan")
        if m:                                              # encima del muñequito, él: se mueve, así que se le sigue
            limite = time.monotonic() + 6
            while mia.ignoresMouseEvents() and time.monotonic() < limite:
                mouse_en(m.mapToGlobal(m.pos.toPoint()))
            fallas += ["no se puede agarrar al mini"] * bool(mia.ignoresMouseEvents())
        if pausa > 3:
            fallas.append("se congela al abrir")
        with contextlib.suppress(Exception):
            de_verdad(["screencapture", "-x", str(fotos / f"{nombre}.png")], timeout=20)
        # 3) con clics de verdad: cambia de sección y se cierra con su ✕
        cerrada = lambda: not isValid(a) or not a.isVisible()
        if da_clics:
            try:
                if nombre == "ajustes":
                    clic_en(a.mapToGlobal((a.zonas()["sec=apariencia"].center() * z).toPoint()))
                    hasta(lambda: a.seccion == "apariencia", 3)
                clic_en(a.mapToGlobal(equis.toPoint()))
                hasta(cerrada, 4)
            except AssertionError:
                fallas.append("no obedece un clic de verdad")
        print(f"{nombre}: {'MAL · ' + '; '.join(fallas) if fallas else 'bien'} · niveles {niveles} · {suyos} de 10 puntos · pausa {pausa:.2f} s"
              f"{' · llena la pantalla' if m is None else ''}{f' · encima hay {sorted(tapan)}' if tapan else ''}", flush=True)
        mal += [nombre] if fallas else []
        if not cerrada():
            a.close()
        QTest.qWait(800)                                   # la de PDF se encoge y se destruye
    assert not mal, mal
    # 3) ningún paso del reloj se queda esperando a macOS
    pasos = []
    for _ in range(200):
        antes = time.perf_counter()
        b.paso_de_animacion()
        pasos.append(time.perf_counter() - antes)
    print(f"El paso más lento: {max(pasos) * 1000:.0f} ms", flush=True)
    assert max(pasos) < 0.5
    print("Ventanas de otras apps:", len(sistema.ventanas_de_mac()), "· adelante:", enfoque.app_adelante_mac()[1], "· red:", bool(celular.ip_de_mac()))
    assert enfoque.app_adelante_mac()[0]
    print("Mac, con ventanas de verdad: bien")


if DE_VERDAD:
    con_pantalla()
    sys.stdout.flush()
    os._exit(0)


# ======================================================================
#  Haciendo como si fuera una Mac
# ======================================================================
class VentanaFalsa:
    """Lo que Brooh usa de una NSWindow."""
    def __init__(self, nivel):
        self.nivel, self.ignora, self.numero = nivel, False, id(self)
        self.sobre, self.al_frente = None, 0

    def ignoresMouseEvents(self): return self.ignora
    def setIgnoresMouseEvents_(self, si): self.ignora = si
    def level(self): return self.nivel
    def setLevel_(self, nivel): self.nivel = nivel
    def windowNumber(self): return self.numero
    def orderWindow_relativeTo_(self, como, otra): self.sobre = otra
    def orderFrontRegardless(self): self.al_frente += 1
    def setCollectionBehavior_(self, _): pass
    def setHasShadow_(self, _): pass


falsas = {}
sistema.ventana_de_mac = lambda v: falsas.setdefault(id(v), VentanaFalsa(8 if v.windowFlags() & Qt.WindowStaysOnTopHint else 0))
appkit = ModuleType("AppKit")
appkit.NSApp = SimpleNamespace(activateIgnoringOtherApps_=lambda _: None, setActivationPolicy_=lambda _: None)
sys.modules["AppKit"] = appkit
b = Brooh()
b.show()
QTest.qWait(300)

# --- el mini no se queda con los clics de la ventana que acompaña, y va encima de ella ---
b.abrir_ajustes()
a = b.ventana_ajustes
QCursor.setPos(a.mapToGlobal(a.rect().center()))
m = mini_de(a)
hasta(lambda: falsas[id(m)].ignora)
assert falsas[id(m)].nivel in (falsas[id(a)].nivel, falsas[id(a)].nivel + 1) and falsas[id(m)].sobre == falsas[id(a)].numero
assert falsas[id(a)].al_frente                             # aunque macOS no quiera activar a Brooh, la ventana se ve
QCursor.setPos(m.mapToGlobal(m.pos.toPoint()))
hasta(lambda: not falsas[id(m)].ignora or QCursor.setPos(m.mapToGlobal(m.pos.toPoint())))      # encima de él, sí se deja agarrar
QCursor.setPos(a.mapToGlobal(a.rect().center()))
hasta(lambda: falsas[id(m)].ignora)
# --- los cuadros de macOS van en el nivel 8: solo Brooh, sus islas y su personaje van más arriba ---
for ventana, arriba in ((b, True), (b.actor, True), (a, False)):
    hasta(lambda: (falsas[id(ventana)].nivel == 25) == arriba)
a.close()
# --- su personaje, cuando viaja, atrapa el clic en él y no a su alrededor ---
b.actor.pos, b.actor.tam, b.actor.ocupado, b.actor.escena = QPointF(300, 300), 1.0, True, iter(lambda: None, 0)
for lejos, pasan in ((0, False), (90, True)):
    QCursor.setPos(300 + lejos, 300)
    b.actor.cuadro()
    assert falsas[id(b.actor)].ignora == pasan, lejos
b.actor.tam, b.actor.ocupado, b.actor.escena = 0.0, False, None
b.actor.hide()
print("Clics y niveles: bien")

# --- Brooh solo recibe el mouse donde está dibujado ---
falsa = falsas[id(b)]
QCursor.setPos(b.mapToGlobal(QPoint(5, b.height() - 5)))
hasta(lambda: falsa.ignora)
QCursor.setPos(b.mapToGlobal(QPoint(b.width() // 2, 8)))      # su lugar de siempre, arriba y en medio
hasta(lambda: not falsa.ignora)
for lugar in ("arriba", "derecha"):                        # dentro de su recorte también hay huecos donde no se ve nada
    b.aplicar_ajuste("lugar", lugar)
    QTest.qWait(1500)
    dibujo, huecos, suyos = b.grab().toImage(), [], []
    for y in range(4, b.height() - 4, 6):
        for x in range(4, b.width() - 4, 6):
            if b.mask().contains(QPoint(x, y)):
                (suyos if dibujo.pixelColor(x, y).alpha() > 200 else huecos if dibujo.pixelColor(x, y).alpha() == 0 else []).append(QPoint(x, y))
    assert huecos and suyos, lugar
    for puntos, pasan in ((huecos, True), (suyos, False)):
        for punto in puntos[::max(1, len(puntos) // 5)]:
            assert se_ve_en(b, punto) != pasan, (lugar, punto)
    dejar_pasar_clics(b, False)
    with patch.object(ventana_brooh, "se_ve_en", lambda ventana, punto: False):
        hasta(lambda: falsa.ignora)
b.aplicar_ajuste("lugar", "arriba")
QTest.qWait(300)
print("Brooh deja libre lo que no ocupa: bien")

# --- tocar su ícono abre el menú: no lo esconde ---
with patch.object(b, "alternar_visible") as alterna:
    b.al_clic_bandeja(QSystemTrayIcon.Trigger)
assert not alterna.called

# --- Captura: el recorte se ve aunque estés en otra app, y sin foto Brooh regresa ---
recorte = captura.RecorteDePantalla(b, QPixmap(40, 40), QRect(0, 0, 400, 300))
assert recorte.testAttribute(Qt.WA_MacAlwaysShowToolWindow)
recorte.texto_traducido = "Hola"
with patch.object(captura.QStandardPaths, "writableLocation", lambda donde: str(casa / donde.name)):      # por Documentos, macOS preguntaría detrás del recorte
    recorte.hacer("guardar_texto")
assert list((casa / "PicturesLocation" / "Brooh").glob("*.txt")) and not (casa / "DocumentsLocation").exists()
recorte.hide()
with patch.object(QScreen, "grabWindow", lambda *a: QPixmap()), patch.object(b, "reaparecer") as vuelve, patch.object(b, "decir") as dice:
    b.tomar_foto()
assert vuelve.called and dice.called and b.recorte is None
print("Captura: bien")

# --- el permiso viejo se borra una vez por cada copia de Brooh, y solo en la app instalada ---
llamadas.clear()
sistema.olvidar_permiso_viejo("ScreenCapture")
assert not llamadas
with patch.object(sys, "frozen", True, create=True):
    for _ in range(3):
        sistema.olvidar_permiso_viejo("ScreenCapture")
assert [o for o, _ in llamadas] == [["tccutil", "reset", "ScreenCapture", "com.brooh.app"]]


# --- sin permiso de Documentos: la Libreta y Del celular abren y dicen qué hacer ---
def negado(*a, **k):
    raise PermissionError(1, "Operation not permitted")


libreta.CARPETA_LIBRETA.mkdir(parents=True)
listar, crear = Path.iterdir, Path.mkdir
privada = lambda c: "Documentos" in c.parts
with patch.object(Path, "iterdir", lambda c: negado() if privada(c) else listar(c)), patch.object(Path, "mkdir", lambda c, *a, **k: negado() if privada(c) else crear(c, *a, **k)):
    assert libreta.Libreta().materias() == []
    b.abrir_libreta()
    v = b.ventana_libreta
    assert v.isVisible() and v.libreta.negada and not v.grab().isNull()
    v.materia = "Química"
    v.hoja_nueva()
    assert v.globo["titulo"] == libreta.SIN_DOCUMENTOS[0]
    v.close()
    assert "Archivos y carpetas" in b.anotar_tarea({"titulo": "Leer", "materia": "", "dia": "2026-12-30"})
    b.abrir_agenda()
    assert b.ventana_agenda.isVisible() and b.ventana_agenda.anotar("Leer", "", "2026-12-30") is None and not b.ventana_agenda.grab().isNull()
    b.ventana_agenda.close()
    # buscar el nombre de la compu en la red tarda 35 s en una Mac: encender no lo necesita
    with patch.object(celular, "ip_de_tu_red", lambda: "127.0.0.1"), patch.object(socket, "getfqdn", side_effect=AssertionError("no busques el nombre")):
        b.abrir_celular()
    c = b.ventana_celular
    assert c.isVisible() and c.negada and c.estado == "espera" and not c.grab().isNull()
    import http.client
    partes = urllib.parse.urlsplit(c.direccion)
    respuesta = []

    def mandar():
        con = http.client.HTTPConnection(partes.hostname, partes.port, timeout=10)
        con.request("POST", partes.path.rstrip("/") + "/subir?nombre=foto.jpg", b"x" * 50, {"Content-Length": "50"})
        r = con.getresponse()
        respuesta.append((r.status, r.read().decode("utf-8")))
    hilo = threading.Thread(target=mandar, daemon=True)
    hilo.start()
    hasta(lambda: respuesta, 12)
    assert respuesta[0][0] == 500 and "Documentos" in respuesta[0][1], respuesta
c.close()
assert libreta.Libreta().negada is False                   # con permiso, como siempre
print("Sin permiso de Documentos: bien")

# --- la dirección para el QR sale de las tarjetas de red, sin pedir el permiso de red local ---
AF = socket.AF_INET
tarjetas = {"lo0": [("127.0.0.1", AF)], "utun3": [("10.8.0.2", AF)], "bridge100": [("192.168.64.1", AF)], "en5": [("169.254.3.4", AF)],
            "en1": [("192.168.1.9", AF)], "en0": [("fe80::1", socket.AF_INET6), ("192.168.1.20", AF)]}
tarjetas = {n: [SimpleNamespace(address=d, family=f) for d, f in v] for n, v in tarjetas.items()}
prendidas = {n: SimpleNamespace(isup=True) for n in tarjetas}
with patch.object(psutil, "net_if_addrs", lambda: tarjetas), patch.object(psutil, "net_if_stats", lambda: prendidas), \
        patch.object(socket, "socket", side_effect=AssertionError("no hace falta conectar nada")):
    assert celular.ip_de_tu_red() == "192.168.1.20"
    prendidas["en0"].isup = False                          # wifi apagado: sigue la otra
    assert celular.ip_de_tu_red() == "192.168.1.9"
    prendidas["en1"].isup = False
    assert celular.ip_de_tu_red() is None
for malo in ("tarea.terminal", "a.scpt", "a.applescript", "a.workflow", "a.pkg", "a.DMG", "a.inetloc", "a.fileloc", "a.command", "a.tool", "a.mobileconfig"):
    assert celular.nombre_seguro(malo) is None, malo
assert celular.nombre_seguro("tarea.pages") == "tarea.pages"
print("Del celular: bien")

# --- la música: el volumen nunca espera a macOS en el hilo que dibuja, y un dato raro no la apaga ---
lector, volumen = islas.LectorMusicaMac(), islas.VolumenMusica()
junta = "|~|".join
contesta['application "Spotify"'] = junta(["paused", "Una | con raya", "Alguien", "12,5", "200.0", "40", ""])
contesta['application "Music"'] = junta(["playing", "Una radio", "", "missing value", "missing value", "70", ""])
datos = lector.mirar()
assert (datos["app"], datos["titulo"], datos["duracion"], datos["posicion"]) == ("AppleMusic", "Una radio", 0.0, 0.0)
assert volumen.leer("AppleMusic") == (0.7, False)
contesta['application "Music"'] = ""
assert lector.mirar()["titulo"] == "Una | con raya" and lector.mirar()["posicion"] == 12.5
llamadas.clear()
for nivel in (0.1, 0.2, 0.3):                              # arrastras la barra
    volumen.poner("Spotify", nivel)
assert not llamadas and volumen.leer("Spotify") == (0.3, False)
lector.mirar()
assert volumen.leer("Spotify") == (0.3, False)             # lo que leyó antes de tu cambio no lo pisa
llamadas.clear()
lector.atender()
assert [o[-1] for o, _ in llamadas] == ['tell application "Spotify" to set sound volume to 30']      # solo el último
volumen.silenciar("Spotify", True)
assert volumen.leer("Spotify") == (0.0, True) or volumen.leer("Spotify") == (0, True)
volumen.silenciar("Spotify", False)
assert volumen.leer("Spotify") == (0.3, False)
with patch.object(lector, "mirar", side_effect=[ValueError("raro"), {"disponible": True, "hay": False}, {"disponible": True, "hay": False}]):
    llego = []
    lector.cambio.connect(llego.append)
    lector.start()
    hasta(lambda: llego)                                   # el hilo siguió vivo después del error
    lector.seguir = False
    lector.wait(3000)
islas._VOLUMEN_MAC.clear()
islas._VOLUMEN_MAC["nivel"] = None

# «pausa la música» va a la que suena, no a la primera de la lista
contesta.clear()
contesta['application "Music" to return player state'] = "playing"
llamadas.clear()
assert brooh_acciones.tecla_musica("pausa") and llamadas[-1][0][-1] == 'tell application "Music" to pause'
contesta.clear()
assert not brooh_acciones.tecla_musica("pausa")            # nada abierto: no dice «Listo»
tarda = 1.0                                                # la apagas mientras macOS todavía no contesta
b.encender_musica(True)
hasta(lambda: "osascript" in llamadas[-1][0])
QTest.qWait(100)
antes = time.monotonic()
b.encender_musica(False)
assert time.monotonic() - antes < 0.3, "apagar la música detiene a Brooh"
tarda = 0.0
print("Música: bien")

# --- «revisa mi compu»: solo apps que macOS conoce por su nombre, nunca piezas del sistema ---
CHROME, SISTEMA_MAC = "/Applications/Google Chrome.app/Contents/", "/System/Library/"
abiertos = [("Google Chrome", CHROME + "MacOS/Google Chrome"), ("Google Chrome Helper", CHROME + "Frameworks/Google Chrome Helper.app/Contents/MacOS/Google Chrome Helper"),
            ("Electron", "/Applications/Visual Studio Code.app/Contents/MacOS/Electron"), ("Notes", "/System/Applications/Notes.app/Contents/MacOS/Notes"),
            ("com.apple.WebKit.WebContent", SISTEMA_MAC + "Frameworks/WebKit.framework/WebContent"), ("Dock", SISTEMA_MAC + "CoreServices/Dock.app/Contents/MacOS/Dock"),
            ("mds_stores", None), ("Finder", SISTEMA_MAC + "CoreServices/Finder.app/Contents/MacOS/Finder")]
with patch.object(psutil, "process_iter", lambda datos: [SimpleNamespace(info={"name": n, "exe": e, "memory_info": SimpleNamespace(rss=10 ** 9)}) for n, e in abiertos]):
    assert {p["nombre"]: p["procesos"] for p in brooh_acciones.estado_pc()["programas"]} == {
        "Chrome": ["Google Chrome"], "VS Code": ["Visual Studio Code"], "Notes": ["Notes"]}
    for dicho, app in (("vs code", "Visual Studio Code"), ("notas", "Notes"), ("chrome", "Google Chrome")):
        assert brooh_acciones.procesos_de(brooh_acciones.APODOS.get(dicho, dicho)) == [app], dicho
    assert not brooh_acciones.procesos_de("dock") and not brooh_acciones.procesos_de("electron")
print("Revisa mi compu: bien")

# --- qué app usas: al instante, y si es Brooh, la de atrás ---
quien = {"pid": 900}


def de_mentira(pid):
    nombre = {900: "Google Chrome", 901: "Chess", os.getpid(): "Brooh"}.get(pid)
    return nombre and SimpleNamespace(processIdentifier=lambda: pid, localizedName=lambda: nombre, hide=lambda: quien.update(escondida=pid),
                                      bundleURL=lambda: SimpleNamespace(path=lambda: str(casa / f"{nombre}.app")))


appkit.NSWorkspace = SimpleNamespace(sharedWorkspace=lambda: SimpleNamespace(frontmostApplication=lambda: de_mentira(quien["pid"])))
appkit.NSRunningApplication = SimpleNamespace(runningApplicationWithProcessIdentifier_=de_mentira)
juego = casa / "Chess.app" / "Contents"
juego.mkdir(parents=True)
import plistlib
(juego / "Info.plist").write_bytes(plistlib.dumps({"LSApplicationCategoryType": "public.app-category.board-games"}))
contesta["title of active tab"] = "Gatos - YouTube"
tarda = 0.5
llamadas.clear()
antes = time.monotonic()
primera = enfoque.ventana_adelante()
assert time.monotonic() - antes < 0.2 and primera == ("Google Chrome", "Google Chrome", "google chrome"), primera
hasta(lambda: enfoque.ventana_adelante()[1] == "Gatos - YouTube - Google Chrome")
assert not any(principal for _, principal in llamadas), "esperó a macOS en el hilo que dibuja"
quien["pid"] = os.getpid()
assert enfoque.ventana_adelante()[2] == "brooh"
with patch.object(enfoque, "ventanas_de_mac", lambda: [(900, QRect(0, 0, 900, 700))]):
    assert medios.ventana_al_frente() == ("Gatos - YouTube - Google Chrome", "google chrome")
    llamadas.clear()
    tarda = 0.0
    assert brooh_acciones._cerrar_en_mac("", "pestaña", None, "la pestaña") is None
    assert llamadas[-1][0][-1] == 'tell application "Google Chrome" to close active tab of front window'
quien["pid"] = 901
assert enfoque.ventana_adelante() == ("Chess", "Chess", "juego::Chess")
assert enfoque.cerrar_distraccion("Chess", "Chess", "juego::Chess")
hasta(lambda: quien.get("escondida") == 901)               # un juego se esconde, no se cierra
quien["pid"] = 900
contesta["title of active tab"] = "Tarea de química - Google Docs"
llamadas.clear()
enfoque.cerrar_distraccion("Google Chrome", "", "google chrome")      # cambiaste a tu tarea justo antes
QTest.qWait(300)
assert not any("close" in o[-1] for o, _ in llamadas)
print("Qué app usas: bien")

# --- pantalla completa: un video sí; una ventana agrandada o una chica, no ---
cuartz = ModuleType("Quartz")
sys.modules["Quartz"] = cuartz
m = QGuiApplication.primaryScreen().geometry()
opciones = {"son": 0}
appkit.NSApplication = SimpleNamespace(sharedApplication=lambda: SimpleNamespace(currentSystemPresentationOptions=lambda: opciones["son"]))


def hay(*cuales):
    cuartz.CGWindowListCopyWindowInfo = lambda *_: [
        {"kCGWindowBounds": {"X": x, "Y": y, "Width": w, "Height": h}, "kCGWindowLayer": capa, "kCGWindowOwnerPID": pid} for pid, capa, x, y, w, h in cuales]


W, H = m.width(), m.height()
hay((os.getpid(), 25, 0, 0, W, H), (900, 0, 0, 0, W, 80), (900, 0, 0, 0, W, H))
assert islas.ventana_en_pantalla_completa() == (900, m)    # la barra de Safari va en otra ventana, adelante
hay((901, 0, 100, 100, 300, 300), (900, 0, 0, 0, W, H))
assert islas.ventana_en_pantalla_completa() is None        # hay otra app adelante
hay((900, 0, 0, 32, W, H - 32))
assert islas.ventana_en_pantalla_completa() is None        # agrandada, con la barra de menús a la vista
opciones["son"] = 1024
assert islas.ventana_en_pantalla_completa() == (900, m)    # en una Mac con muesca, el video empieza debajo de ella
hay()
assert islas.ventana_en_pantalla_completa() is None
print("Pantalla completa: bien")

# --- papelera, apps y bloquear ---
with patch.object(os, "listdir", negado):
    assert brooh_acciones.medir_papelera() == (None, 0)    # «Sin permiso para medir», con el botón encendido
(casa / ".Trash").mkdir()
(casa / ".Trash" / "viejo.txt").write_bytes(b"x" * 10)
time.sleep(0.05)
assert brooh_acciones.medir_papelera() == (10, 1)
apps, escritorio = casa / "Apps", casa / "Desktop"
(apps / "Keynote.app").mkdir(parents=True)
escritorio.mkdir()
with patch.object(Path, "iterdir", lambda c: negado() if c == escritorio else listar(c)), patch.object(brooh_acciones, "CARPETAS_DE_APPS_MAC", (apps, casa / "no existe")), \
        patch.dict(brooh_acciones._APPS, cuando=-9999.0):
    assert brooh_acciones.apps_instaladas() == ["Keynote"]
llamadas.clear()
with patch.object(ctypes, "CDLL", lambda _: SimpleNamespace(SACLockScreenImmediate=lambda: 0)):
    assert brooh_acciones.bloquear_pc() and not llamadas
with patch.object(ctypes, "CDLL", side_effect=OSError):
    assert brooh_acciones.bloquear_pc() and llamadas[-1][0][0] == "pmset"
print("Papelera, apps y bloquear: bien")
print("Mac: bien")
sys.stdout.flush()
os._exit(0)
