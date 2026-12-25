"""Usa a Brooh sin orden, como alguien que toca todo: abre ventanas, aprieta botones, escribe, arrastra y cambia de apariencia.
Encuentra lo que falla cuando las cosas pasan en un orden que nadie pensó. No abre nada ni toca tu ~/.brooh.
    python prueba_al_azar.py              un minuto, distinto cada vez
    python prueba_al_azar.py 7 120        la semilla 7 (repite los mismos toques) durante 120 segundos
Mientras corre, tu computadora está cerrada con llave: internet, abrir programas o páginas, el registro de Windows, las
teclas, el volumen, el micrófono, la papelera y los archivos de fuera contestan «no se puede». Así también revisa que
Brooh aguante cuando algo no está."""
import faulthandler
import json
import logging
import os
import queue
import random
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path
from types import SimpleNamespace

semilla = int(sys.argv[1]) if len(sys.argv) > 1 else random.randrange(10000)
segundos = float(sys.argv[2]) if len(sys.argv) > 2 else 60
azar = random.Random(semilla)
casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
(casa / "temporal").mkdir()                                # también los temporales: Brooh sabe borrarlos
tempfile.tempdir = str(casa / "temporal")
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), TEMP=tempfile.tempdir, TMP=tempfile.tempdir, TMPDIR=tempfile.tempdir,
                  LOCALAPPDATA=str(casa), APPDATA=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts")
(casa / ".brooh").mkdir()
(casa / ".brooh" / "config.json").write_text(json.dumps({"intro": False, "recorrido_visto": True, "musica": False, "hoy": False, "rendimiento": False}))
import libreta
libreta.CARPETA_LIBRETA = casa / "Libreta"
from main import *
from pypdf.errors import PyPdfError
from PySide6.QtCore import QEvent, QMimeData, qInstallMessageHandler
from PySide6.QtGui import QDesktopServices, QDropEvent, QKeyEvent, QMouseEvent, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractButton, QDialog, QLineEdit, QMenu, QPlainTextEdit, QTextEdit
import brooh_acciones
import brooh_ia
import brooh_voz
import cuadros
import enfoque
import medios
import ventana_brooh

ultimos, fallas, avisos_qt, negados = [], [], set(), 0


def fallo(*error):                                         # se anota y se sigue: una sola corrida puede encontrar varios
    texto = "".join(traceback.format_exception(*error))
    if texto.splitlines()[-1] not in [f.splitlines()[-1] for f in fallas]:
        fallas.append(texto)
        print(f"\nFALLA después de: {' → '.join(ultimos[-6:])}\n{texto}", flush=True)


sys.excepthook = fallo


def aviso_qt(tipo, donde, texto):
    if "ainter" in texto or "QObject" in texto:            # algo se dibujó mal
        if texto not in avisos_qt:
            pila = [f"{Path(p.filename).name}:{p.lineno} {p.name}" for p in traceback.extract_stack()[:-1] if str(CARPETA) in p.filename]
            print(f"\nDIBUJO: {texto}\n  después de: {' → '.join(ultimos[-6:])}\n  en: {' < '.join(pila[:-6:-1])}", flush=True)
        avisos_qt.add(texto)


qInstallMessageHandler(aviso_qt)
app = QApplication(sys.argv)
cargar_fuentes()

# ---------- la computadora, cerrada con llave ----------
PROHIBIDO = {"subprocess.Popen", "os.system", "os.startfile", "os.startfile/2", "socket.connect", "socket.getaddrinfo", "webbrowser.open",
             "winreg.SetValue", "winreg.CreateKey", "winreg.DeleteKey", "winreg.DeleteValue"}
BORRA = {"os.remove", "os.rename", "os.rmdir", "shutil.rmtree", "shutil.move"}
MIO = [str(casa).lower()]


def guardia(evento, datos):
    global negados
    fuera = lambda ruta: isinstance(ruta, (str, os.PathLike)) and not any(str(Path(ruta).absolute()).lower().startswith(m) for m in MIO)
    if (evento in PROHIBIDO or evento in BORRA and fuera(datos[0])
            or evento == "open" and isinstance(datos[1], str) and set(datos[1]) & set("wax+") and fuera(datos[0]) and "NUL" not in str(datos[0]).upper()):
        negados += 1
        raise PermissionError(f"la prueba no deja: {evento}")


def no_se_puede(*datos, **mas):
    global negados
    negados += 1
    return 0


if os.name == "nt":
    import ctypes
    import win32api
    import win32job
    for biblioteca, funciones in ((ctypes.windll.user32, "keybd_event mouse_event SendInput ShowWindow SetForegroundWindow RegisterHotKey SystemParametersInfoW LockWorkStation"),
                                  (ctypes.windll.shell32, "ShellExecuteW SHEmptyRecycleBinW SHChangeNotify"), (ctypes.windll.powrprof, "SetSuspendState")):
        for funcion in funciones.split():
            setattr(biblioteca, funcion, no_se_puede)
    jaula = win32job.CreateJobObject(None, "")             # aquí es Windows quien lo impide: Qt abre programas sin avisarle a Python
    reglas = win32job.QueryInformationJobObject(jaula, win32job.JobObjectExtendedLimitInformation)
    reglas["BasicLimitInformation"].update(LimitFlags=win32job.JOB_OBJECT_LIMIT_ACTIVE_PROCESS, ActiveProcessLimit=1)
    win32job.SetInformationJobObject(jaula, win32job.JobObjectExtendedLimitInformation, reglas)
    win32job.AssignProcessToJobObject(jaula, win32api.GetCurrentProcess())
from PySide6.QtCore import QProcess
assert not QProcess.startDetached(sys.executable, ["-c", "pass"])[0] or os.name != "nt", "el candado no cierra: no sigo"
sys.addaudithook(guardia)
QDesktopServices.openUrl = QProcess.startDetached = lambda *a: [bool(no_se_puede()), 0] if len(a) > 1 else bool(no_se_puede())
medios.controlar, medios.salida_de_sonido, medios.que_hay = lambda *_: "mal", lambda: None, lambda: []
ventana_brooh.ventana_en_pantalla_completa = lambda: None
ventana_brooh.reiniciar_brooh = lambda *a: None
enfoque.cerrar_distraccion = ventana_brooh.cerrar_distraccion = lambda *a: True
ventana_brooh.ventana_adelante = lambda: (1, azar.choice(["YouTube - Google Chrome", "Tarea - Word", "", "Un juego"]), azar.choice(["chrome.exe", "winword.exe", "juego::Uno"]))
brooh_acciones.hacer = lambda accion: (azar.random() < 0.7, accion.hecho)
brooh_voz.Oido._abrir_micro = lambda self: False
brooh_voz.Voz.seguir = brooh_voz.Voz.decir = lambda self, *a, **k: None
VolumenMusica.poner = VolumenMusica.silenciar = lambda self, *a: None
VolumenMusica.tecla = staticmethod(lambda cual: None)
cuadros.Cuadro.exec = lambda self: azar.choice([0, 1])     # los cuadros contestan solos: a veces sí, a veces cancelar
for nombre, nada in (("getOpenFileName", ("", "")), ("getOpenFileNames", ([], "")), ("getSaveFileName", ("", "")), ("getExistingDirectory", "")):
    setattr(QFileDialog, nombre, staticmethod(lambda *a, _nada=nada, **k: _nada))


def contestar():
    """Un menú o un cuadro esperan a que alguien elija: aquí elige la prueba."""
    menu, cuadro = QApplication.activePopupWidget(), QApplication.activeModalWidget()
    if isinstance(menu, QMenu):
        opciones = [a for a in menu.actions() if a.isEnabled() and not a.isSeparator()]
        if opciones and azar.random() < 0.7:
            menu.setActiveAction(azar.choice(opciones))
            QTest.keyClick(menu, Qt.Key_Return)
        menu.close()
    elif isinstance(cuadro, QDialog):
        cuadro.done(azar.choice([0, 1]))


responde = QTimer(app)
responde.timeout.connect(contestar)
responde.start(40)


def musica(self, activar):
    self.lector_musica = SimpleNamespace(ordenes=queue.Queue(), wait=lambda *a: True) if activar else None
    self.musica = {"hay": True, "sonando": azar.random() < 0.7, "titulo": azar.choice(["Una canción", "Ñ" * 90, ""]), "artista": "Alguien", "duracion": azar.choice([0, 200.0]),
                   "posicion": 80.0, "app": "Spotify.exe"} if activar else {"disponible": None}


Brooh.encender_musica = musica


class Errores(logging.Handler):                            # lo que Brooh atrapó y anotó: no lo tira, pero conviene verlo
    vistos = {}

    def emit(self, nota):
        if nota.exc_info and nota.exc_info[0] and not issubclass(nota.exc_info[0], (OSError, PyPdfError)):   # sin internet y con archivos rotos, eso es lo normal
            self.vistos.setdefault(nota.getMessage(), "".join(traceback.format_exception(*nota.exc_info))[-900:])


registro.addHandler(Errores(logging.ERROR))
aplicar_tema(estilo="estandar")
b = Brooh()
b.show()
(casa / "tarea.pdf").write_bytes(b"%PDF-1.4 roto")         # uno dañado, uno vacío y uno con nombre raro
(casa / "vacia.docx").write_bytes(b"")
(casa / "Ensayo ñandú #1 100%.txt").write_text("Hola", encoding="utf-8")
ABRIR = ["abrir_libreta", "abrir_agenda", "abrir_manual", "abrir_ajustes", "abrir_primeros_pasos", "abrir_ia", "abrir_enfoque", "abrir_novedades", "abrir_celular", "abrir_apariencia",
         "abrir_ajustes_correo", "ver_recorrido"]
TEXTOS = ["hola", "abre youtube", "ñ" * 300, "", "<b>x</b>", "50%s {0}", "¿qué tengo mañana?", "2/0", "😀 tarea", "avísame en 1 minuto"]


def ventanas_abiertas():
    return [v for v in app.topLevelWidgets() if v.isVisible() and (hasattr(v, "zonas") or v.findChildren(QAbstractButton))]


def raton(ventana, desde, hasta, boton=Qt.LeftButton):
    for tipo, punto, abajo in ((QEvent.MouseMove, desde, Qt.NoButton), (QEvent.MouseButtonPress, desde, boton), (QEvent.MouseMove, hasta, boton), (QEvent.MouseButtonRelease, hasta, Qt.NoButton)):
        QApplication.sendEvent(ventana, QMouseEvent(tipo, QPointF(punto), QPointF(ventana.mapToGlobal(QPointF(punto).toPoint())),
                                                    Qt.NoButton if tipo == QEvent.MouseMove else boton, abajo, Qt.NoModifier))


def tocar(ventana):
    if ventana is b and azar.random() < 0.7:               # dormido casi no hay qué tocar
        b.abierto, b.apertura, b.ms_mantener_abierto = True, 1.0, 5000
    if hasattr(ventana, "zonas"):
        zonas = {z: r for z, r in ventana.zonas().items() if z != "salir" and isinstance(r, (QRect, QRectF))}
        for zona, caja in zonas.items():
            assert all(abs(n) < 1e5 for n in (caja.x(), caja.y(), caja.width(), caja.height())), (type(ventana).__name__, zona, caja)
        if not zonas:
            return "nada"
        zona = azar.choice(list(zonas))
        punto = QPointF(zonas[zona].center()) * (ventana.escala_ventana() if hasattr(ventana, "escala_ventana") else 1)
        raton(ventana, punto, punto)
        return f"{type(ventana).__name__}.{zona}"
    boton = azar.choice([p for p in ventana.findChildren(QAbstractButton) if p.isVisible() and p.isEnabled()] or [None])
    if boton is None:
        return "nada"
    boton.click()
    return f"{type(ventana).__name__}[{boton.text()[:18]}]"


def un_paso():
    ventana, suerte = azar.choice(ventanas_abiertas() or [b]), azar.random()
    punto = lambda: QPointF(azar.uniform(0, ventana.width()), azar.uniform(0, ventana.height()))
    if suerte < 0.60:
        return tocar(ventana)
    if suerte < 0.70:
        cual = azar.choice(ABRIR)
        getattr(b, cual)()
        return cual
    if suerte < 0.76:                                      # arrastrar, de donde sea a donde sea
        raton(ventana, punto(), punto(), azar.choice([Qt.LeftButton, Qt.LeftButton, Qt.RightButton]))
        return f"arrastra en {type(ventana).__name__}"
    if suerte < 0.82:
        campo = azar.choice([p for t in (QLineEdit, QTextEdit, QPlainTextEdit) for p in ventana.findChildren(t) if p.isVisible() and p.isEnabled()] or [ventana])
        if campo is not ventana:
            getattr(campo, "setText", getattr(campo, "setPlainText", None))(azar.choice(TEXTOS))
        tecla = azar.choice([Qt.Key_Return, Qt.Key_Escape, Qt.Key_Tab, Qt.Key_Left, Qt.Key_Right, Qt.Key_Down, Qt.Key_Delete, Qt.Key_F11, Qt.Key_Z])
        for tipo in (QEvent.KeyPress, QEvent.KeyRelease):
            QApplication.sendEvent(campo, QKeyEvent(tipo, tecla, azar.choice([Qt.NoModifier, Qt.ControlModifier])))
        return f"tecla {tecla.name} en {type(campo).__name__}"
    if suerte < 0.86:
        lugar = punto()
        QApplication.sendEvent(ventana, QWheelEvent(lugar, QPointF(ventana.mapToGlobal(lugar.toPoint())), QPoint(), QPoint(0, azar.choice([-360, 120, 960])), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
        return f"rueda en {type(ventana).__name__}"
    if suerte < 0.89:
        datos = QMimeData()
        datos.setUrls([QUrl.fromLocalFile(str(azar.choice([p for p in casa.iterdir() if p.is_file()] + [casa / "no existe.pdf"])))])
        evento = QDropEvent(punto(), Qt.CopyAction, datos, Qt.LeftButton, Qt.NoModifier)
        if hasattr(ventana, "dropEvent"):
            ventana.dropEvent(evento)
        return f"suelta un archivo en {type(ventana).__name__}"
    if suerte < 0.94:
        estilo, lugar = azar.choice(ESTILOS)[0], azar.choice(["arriba", "izquierda", "derecha"])
        aplicar_tema(estilo=estilo)
        b.config.update(estilo=estilo, lugar=lugar, enrollado=azar.random() < 0.3, no_molestar=azar.random() < 0.3)
        b.usar_tema()
        b.aplicar_posicion()
        return f"{estilo} {lugar}"
    if suerte < 0.97:
        ventana.grab()
        return "foto"
    if ventana is not b:
        ventana.close()
    return f"cierra {type(ventana).__name__}"


faulthandler.enable()                                      # si Qt se cae de golpe o algo se traba, dice en qué línea
faulthandler.dump_traceback_later(segundos + 45, exit=True)
print(f"Semilla {semilla}, {segundos:.0f} segundos", flush=True)
fin, toques, lento, inicio, trabones = time.monotonic() + segundos, 0, (0.0, ""), time.monotonic(), {}


def vigilar():
    """Si un toque tarda más de 0.4 s, anota qué estaba haciendo Brooh: eso es lo que se siente trabado."""
    while True:
        time.sleep(0.1)
        if time.monotonic() - inicio > 0.4:
            with open(casa / "pila.txt", "w+", encoding="utf-8", errors="replace") as nota:     # sys._current_frames() retendría el pincel de quien dibuja
                faulthandler.dump_traceback(nota)
                nota.seek(0)
                hilo = nota.read().split("\n\n")[-1]
            pila = [f"{Path(r.split(chr(34))[1]).name}{r.split(chr(34))[2]}" for r in hilo.splitlines() if str(CARPETA) in r]
            trabones[" < ".join(pila[:3])] = trabones.get(" < ".join(pila[:3]), 0) + 1


threading.Thread(target=vigilar, daemon=True).start()
while time.monotonic() < fin and len(fallas) < 8:
    inicio = time.monotonic()
    try:
        ultimos.append(un_paso())
        b.paso_de_animacion()
        QTest.qWait(azar.choice([0, 0, 5, 30]))
    except Exception:
        ultimos.append("(aquí)")
        fallo(*sys.exc_info())
    tardo = time.monotonic() - inicio
    lento = max(lento, (tardo, ultimos[-1]))
    toques += 1
print(f"{toques} toques, {negados} cosas que la prueba no dejó hacer. Lo más lento: {lento[0]:.2f} s, {lento[1]}")
for donde, veces in sorted(trabones.items(), key=lambda t: -t[1])[:6]:
    print(f"  trabado {veces / 10:.1f} s en {donde}")
for mensaje, detalle in Errores.vistos.items():
    print(f"\nBrooh lo atrapó: {mensaje}\n{detalle}")
print("Al azar: bien" if not fallas and not avisos_qt else f"Al azar: {len(fallas) + len(avisos_qt)} fallas. Repítelo con: python prueba_al_azar.py {semilla} {segundos:.0f}", flush=True)
if os.name == "nt":                                        # con hilos a medias, os._exit a veces se queda esperando
    win32api.TerminateProcess(win32api.GetCurrentProcess(), 1 if fallas or avisos_qt else 0)
os._exit(1 if fallas or avisos_qt else 0)
