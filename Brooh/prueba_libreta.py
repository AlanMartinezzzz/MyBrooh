"""Revisa la Libreta sin tocar tus Documentos ni tu ~/.brooh:  python prueba_libreta.py"""
import json
import os
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts")
(casa / ".brooh").mkdir()
(casa / ".brooh" / "config.json").write_text(json.dumps({"intro": False, "recorrido_visto": True, "musica": False, "hoy": False,
                                                        "rendimiento": False}))
import libreta as guardado
from agenda import aviso_de_entregas, juntar
from libreta import Libreta, cuando, nombre_de_archivo

guardado.CARPETA_LIBRETA = casa / "Libreta"                # nunca en los Documentos de verdad


def papelera(ruta):
    """Como la de verdad: responde True o False y nada más."""
    return bool(Path(ruta).rename(casa / f"basura_{Path(ruta).name}"))


guardado.QFile.moveToTrash = staticmethod(papelera)

# ---------- nombres y fechas ----------
assert nombre_de_archivo('¿Qué es? a/b: "c"') == "¿Qué es a b c" and nombre_de_archivo(" .. ") == "Sin título"
assert nombre_de_archivo("con") == "con 1" and len(nombre_de_archivo("a" * 300)) == 80 and nombre_de_archivo("../../x") == "x"
hoy = date(2026, 12, 16)                                   # miércoles
assert [cuando(d, hoy) for d in ("2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-23", None, "ayer")] == \
    ["Atrasada", "Para hoy", "Para mañana", "Para el viernes", "Para el 23 de diciembre", "", ""]

# ---------- avisos de entregas ----------
def una(titulo, entrega, **mas):
    return guardado.Hoja(casa / "Física" / "General" / "x.hoja", {"titulo": titulo, "entrega": entrega, **mas})


hoja_hoy, hoja_manana = una("Ensayo", "2026-12-16"), una("", "2026-12-17")


def aviso(hojas, hoy):
    sale = aviso_de_entregas(juntar(hojas), hoy)
    return sale and (sale[0], sale[1].hoja)


assert aviso([hoja_manana], hoy) == ("Para mañana *Física*. Toca y te llevo", hoja_manana)        # sin título, dice la materia
assert aviso([hoja_manana, hoja_hoy], hoy) == ("Para hoy *Ensayo* y mañana *1 más*. Toca y te llevo", hoja_hoy)
assert aviso([hoja_manana, hoja_manana], hoy)[0].startswith("Para mañana *2 tareas*")
assert aviso([una("Ensayo", "2026-12-16", entregada=True), una("Apunte", "2026-12-16", tipo="apunte"), una("Atrasada", "2026-12-15"),
              una("Lejos", "2026-12-18"), una("Sin fecha", None), una("Rara", 5)], hoy) is None
assert "*Comparación de los dos*" in aviso([una("Comparación de los dos * modelos económicos", "2026-12-16")], hoy)[0]
assert "*" + "a" * 24 + "*" in aviso([una("a" * 60, "2026-12-16")], hoy)[0]
assert aviso([una("Año nuevo", "2027-01-01")], date(2026, 12, 31))[1].titulo == "Año nuevo"

# ---------- guardar, leer, cambiar nombres ----------
l = Libreta()
assert l.materias() == [] and not guardado.CARPETA_LIBRETA.exists()          # abrirla no crea nada
cadena = l.nueva_hoja("Cálculo", "Derivadas", titulo="Regla de la cadena", texto=[[["Se deriva lo de ", ""], ["afuera", "n"]]])
assert l.nueva_hoja("calculo", "derivadas").materia == "Cálculo" and l.temas("Cálculo") == ["Derivadas"]     # sin duplicar
l.nueva_hoja("Historia", "Revolución Mexicana", titulo="Plan de San Luis", texto=[[["Madero llamó a las armas", ""]]])
assert l.color("Cálculo") != l.color("Historia")
cadena.datos["titulo"] = "Cadena: regla"
assert l.guardar(cadena) and cadena.ruta.name == "Cadena regla.hoja" and cadena.ruta.exists()
igual = l.nueva_hoja("Cálculo", "Derivadas", titulo="Cadena: regla")
assert igual.ruta.name == "Cadena regla 2.hoja" and l.guardar(igual) and igual.ruta.name == "Cadena regla 2.hoja"
(cadena.ruta.parent / "rota.hoja").write_text("{esto no")
l = Libreta()
assert len(l.hojas) == 4 and (cadena.ruta.parent / "rota.hoja").read_text() == "{esto no"
assert [h.titulo for h in l.buscar("REGLA afuera")] == ["Cadena: regla"] and l.buscar("madero histor") and not l.buscar("xyz")

# ---------- adivinar dónde va una tarea, y aprender ----------
assert l.adivinar("Tarea 3 regla de la cadena.pdf") == ("Cálculo", "Derivadas")
assert l.adivinar("Ensayo Revolucion Mexicana.docx") == ("Historia", "Revolución Mexicana")
assert l.adivinar("doc.pdf", "Francisco I. Madero y el plan de San Luis, la revolución") == ("Historia", "Revolución Mexicana")
assert l.adivinar("escaneo_0042.pdf") is None and Libreta(casa / "nada").adivinar("cadena.pdf") is None
original = casa / "mitocondrias.pdf"
original.write_bytes(b"%PDF-1.4")
assert l.adivinar(original.name) is None
tarea = l.guardar_tarea(original, "Biología", "Célula", "La mitocondria produce energía", "2026-12-18")
assert original.exists() and tarea.archivo.read_bytes() == b"%PDF-1.4" and l.adivinar("Mitocondria 2.pdf") == ("Biología", "Célula")
assert l.buscar("energia") == [tarea]
assert tarea.tipo == "tarea" and cadena.tipo == "apunte"                    # las de antes se acomodan solas
assert guardado.Hoja(cadena.ruta, {"tipo": "apunte", "entrega": "2026-12-18"}).tipo == "apunte"
assert guardado.Hoja(cadena.ruta, {"tipo": "raro", "entregada": True}).tipo == "tarea"

# ---------- mover, renombrar, borrar ----------
(casa / "Libreta" / "Historia" / "Revolución Mexicana" / "mitocondrias.pdf").write_text("otro")
l.mover(tarea, "Historia", "Revolución Mexicana")
assert tarea.archivo.name == "mitocondrias 2.pdf" and tarea.archivo.read_bytes() == b"%PDF-1.4" and tarea.materia == "Historia"
assert l.renombrar(casa / "Libreta" / "Historia", "Historia de México") and not l.renombrar(casa / "Libreta" / "Biología", "Cálculo")
assert {h.materia for h in l.hojas} == {"Cálculo", "Historia de México"} and l.color("Historia de México") == "#d98a3d"
tarea = l.buscar("energia")[0]
archivo = tarea.archivo
assert l.borrar(tarea) and not archivo.exists() and not tarea.ruta.exists() and len(l.hojas) == 4
tarea.datos["archivo"] = "../../fuera.txt"
assert tarea.archivo.parent == tarea.ruta.parent                             # nada de salirse de su carpeta
print("Libreta, guardar: bien", flush=True)

# ------------------------------------------------------------------
#  La ventana: con mouse, teclado, lápiz y archivos de verdad
# ------------------------------------------------------------------
from main import *
from recorrido import letras_de

import ventana_libreta
from hoja import ALTO, ANCHO, Trazo
from PySide6.QtCore import QMimeData
from PySide6.QtGui import QDropEvent, QInputDevice, QMouseEvent, QPointingDevice, QTabletEvent
from PySide6.QtTest import QTest
from pypdf import PdfReader, PdfWriter


def fallo(*error):                                         # también los que pasan dentro de Qt, que no detienen el programa
    traceback.print_exception(*error)
    os._exit(1)


sys.excepthook = fallo
app = QApplication(sys.argv)
cargar_fuentes()
guardado.CARPETA_LIBRETA = casa / "Ventana"
import ventana_brooh
ventana_brooh.ventana_en_pantalla_completa = lambda: None      # si tú ves un video, aquí no cuenta
b = Brooh()
b.show()
abiertos = []
QDesktopServices.openUrl = staticmethod(lambda url: abiertos.append(url.toLocalFile()))
respuestas = []
preguntar_de_verdad = ventana_libreta.cuadro_texto
ventana_libreta.cuadro_texto = lambda *a: respuestas.pop(0)


def abrir():
    b.accion("libreta")
    v = b.ventana_libreta
    v.resize(v.normal)
    v.k = 1.0
    v.repartir()
    return v


def tocar(v, zona):
    assert zona in v.zonas(), (zona, sorted(v.zonas()))
    QTest.mouseClick(v, Qt.LeftButton, pos=(v.zonas()[zona].center() * v.escala_ventana()).toPoint())


def fila_de(v, titulo):
    return next(f"fila={i}" for i, (c, _) in enumerate(v.filas_hojas()) if not isinstance(c, str) and c.titulo == titulo)


def esperar(que):
    limite = time.monotonic() + 10
    while not que():
        assert time.monotonic() < limite, "no llegó"
        QTest.qWait(10)


def en_pantalla(m, x, y):
    return m.mapFromScene(QPointF(x, y))


def raya(m, *puntos):
    QTest.mousePress(m.viewport(), Qt.LeftButton, pos=en_pantalla(m, *puntos[0]))
    for p in puntos[1:]:
        app.sendEvent(m.viewport(), QMouseEvent(QEvent.MouseMove, QPointF(en_pantalla(m, *p)), QPointF(), Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
    QTest.mouseRelease(m.viewport(), Qt.LeftButton, pos=en_pantalla(m, *puntos[-1]))


def soltar(v, *rutas):
    datos = QMimeData()
    datos.setUrls([QUrl.fromLocalFile(str(r)) for r in rutas])
    evento = QDropEvent(QPointF(50, 50), Qt.CopyAction | Qt.MoveAction, datos, Qt.LeftButton, Qt.NoModifier)
    v.dropEvent(evento)
    assert evento.dropAction() == Qt.CopyAction            # nunca «mover»


# ---------- empezar de cero y escribir ----------
v = abrir()
m = v.mesa
assert v.isVisible() and b.boton_activo("libreta") and not guardado.CARPETA_LIBRETA.exists() and not m.isVisible()
assert not v.grab().isNull()
respuestas.append("Cálculo")
tocar(v, "nueva_materia")
assert v.materia == "Cálculo" and v.hoja is not None and m.isVisible() and m.scene().focusItem() is m.titulo
QTest.keyClicks(m.viewport(), "Regla")
QTest.keyClick(m.viewport(), Qt.Key_Return)                # Enter en el título pasa al apunte
assert m.scene().focusItem() is m.cuerpo
assert m.cuerpo.font().isFeatureSet(QFont.Tag("liga")), "el PDF juntaría «fi» en un signo y no se podría buscar"
QTest.keyClicks(m.viewport(), "uno ")
QTest.keyClick(m.viewport(), Qt.Key_B, Qt.ControlModifier)
QTest.keyClicks(m.viewport(), "dos")
QGuiApplication.clipboard().setText("pegado\ncon renglones")
QTest.keyClick(m.viewport(), Qt.Key_V, Qt.ControlModifier)
assert v.sucia
esperar(lambda: not v.sucia)                               # se guarda solo
ruta = v.hoja.ruta
escrito = json.loads(ruta.read_text(encoding="utf-8"))
assert ruta.name == "Regla.hoja" and escrito["texto"][0][:2] == [["uno ", ""], ["dospegado", "n"]], escrito["texto"]
m.cuerpo.setPlainText("\n".join(f"renglón {n}" for n in range(60)))
assert len(m.paginas) >= 2 and m.sceneRect().height() >= 2 * ALTO       # la hoja crece sola
m.cuerpo.setPlainText("corto")

# ---------- dibujar, borrar y deshacer ----------
tocar(v, "modo=pluma")
raya(m, (200, 400), (260, 420), (330, 400))
assert len(m.trazos) == 1 and len(m.trazos[0].puntos) >= 3 and m.trazos[0].color == "#23262f"
tocar(v, "tinta=#2f6fe4")
tocar(v, "modo=marcador")
raya(m, (200, 300), (330, 300))
assert [(t.marca, t.color) for t in m.trazos] == [(False, "#23262f"), (True, "#ffd23e")]      # cada útil recuerda su tinta
lapiz = QPointingDevice("lápiz", 7, QInputDevice.DeviceType.Stylus, QPointingDevice.PointerType.Pen, QInputDevice.Capability.Pressure, 1, 1)
tocar(v, "modo=pluma")
for tipo, x, fuerza in ((QEvent.TabletPress, 200, 0.1), (QEvent.TabletMove, 240, 0.9), (QEvent.TabletRelease, 240, 0.0)):
    punto = QPointF(en_pantalla(m, x, 500))
    app.sendEvent(m.viewport(), QTabletEvent(tipo, lapiz, punto, punto, fuerza, 0, 0, 0, 0, 0, Qt.NoModifier,
                                             Qt.LeftButton, Qt.LeftButton if tipo != QEvent.TabletRelease else Qt.NoButton))
assert len(m.trazos) == 3 and m.trazos[2].puntos[0][2] < m.trazos[2].puntos[1][2]       # aprietas más: más gruesa
tocar(v, "modo=goma")
raya(m, (600, 800), (610, 800))                            # donde no hay nada: no cuenta para deshacer
raya(m, (265, 290), (265, 310))
assert len(m.trazos) == 2 and not any(t.marca for t in m.trazos)
QTest.keyClick(m, Qt.Key_Z, Qt.ControlModifier)
assert len(m.trazos) == 3
QTest.keyClick(m, Qt.Key_Z, Qt.ControlModifier)
assert len(m.trazos) == 2 and len(m.cuerpo.parrafos()) == 1
assert Trazo.de({"color": "#000000", "p": "1 2"}) is None and Trazo.de({"p": "nan 1 1", "color": "red"}) is None
assert "fondo" not in v.zonas()                          # el papel vive en la pestaña Hoja
tocar(v, "pestana=hoja")
tocar(v, "fondo")
assert m.fondo == "cuadro" and v.pestana == "hoja"
tocar(v, "modo=pluma")
assert v.pestana == "texto" and v.nombre_pestana("texto") == "Pluma" and "tinta=#2f6fe4" in v.zonas()

# ---------- cerrar y abrir: todo sigue ----------
antes = m.datos()
tocar(v, "cerrar")
assert not v.isVisible() and not b.boton_activo("libreta")
v = abrir()
m = v.mesa
assert m.datos() == antes and v.hoja.titulo == "Regla", (antes, m.datos())

# ---------- los cuadros salen encima de la Libreta, que va siempre arriba ----------
de_mentira = ventana_libreta.cuadro_texto


def responder(hacer):
    """A medio segundo de abrirse el cuadro: revisa que esté arriba y lo contesta."""
    def mirar():
        cuadro = app.activeModalWidget()
        assert cuadro.windowHandle().flags() & Qt.WindowStaysOnTopHint, cuadro
        hacer(cuadro)
    QTimer.singleShot(500, mirar)


ventana_libreta.cuadro_texto = preguntar_de_verdad
responder(lambda cuadro: (cuadro.findChild(QLineEdit).setText("Química"), cuadro.accept()))
assert v.preguntar("¿Cómo se llama tu materia?") == "Química" and not b.dialogo_abierto
ventana_libreta.cuadro_texto = de_mentira
assert "entrega" not in v.hoja.datos                       # la primera vez que le pones fecha
responder(lambda cuadro: cuadro.accept())
v.poner_fecha()
assert v.hoja.datos["entrega"] == date.today().isoformat() and v.texto_fecha() == "Para hoy"
responder(lambda cuadro: cuadro.done(2))
v.poner_fecha()
assert v.hoja.datos["entrega"] is None and v.texto_fecha() == "Poner fecha"
v.activateWindow()

# ---------- entregar un apunte ----------
tocar(v, "entregar")
pdf = v.hoja.pdf
assert pdf.name == "Regla entrega.pdf" and len(PdfReader(pdf).pages) == 1 and "corto" in PdfReader(pdf).pages[0].extract_text()
assert v.hoja.datos["entregada"] and v.texto_fecha() == "Entregada" and v.globo["titulo"] == "Lista para enviar"
assert not list(pdf.parent.glob("*.tmp"))
tocar(v, "entregar")                                       # otra vez: el mismo PDF, no uno nuevo
assert len(list(pdf.parent.glob("*.pdf"))) == 1
v.al_tocar("globo_no", None)

# ---------- soltar tareas ----------
pdf_tarea = casa / "Ensayo célula.pdf"
escritor = PdfWriter()
escritor.add_blank_page(612, 792)
escritor.add_blank_page(792, 612)                          # una acostada
escritor.write(pdf_tarea)
soltar(v, pdf_tarea, casa)
esperar(lambda: v.globo and v.globo.get("que"))
assert v.globo["titulo"] == "¿De qué es?" and v.campos[0].isVisible()
tocar(v, "acomodar")                                       # sin materia no guarda
assert v.globo
v.campos[0].setCurrentText("Biología")
v.campos[1].setCurrentText("Célula")
tocar(v, "acomodar")
assert pdf_tarea.exists() and v.hoja.archivo.is_file() and (v.hoja.materia, v.hoja.tema) == ("Biología", "Célula") and v.globo is None
m = v.mesa
assert [p.foto is not None for p in m.paginas] == [False, True, True, False]
tocar(v, "entregar")                                       # sin escribirle nada, tu archivo va tal como es
assert v.globo["lista"] == v.hoja.archivo and v.hoja.pdf is None
v.al_tocar("globo_no", None)
tocar(v, "modo=escribir")
QTest.mouseClick(m.viewport(), Qt.LeftButton, pos=en_pantalla(m, 300, 300))
QTest.keyClicks(m.viewport(), "mi respuesta")
QTest.mouseClick(m.viewport(), Qt.LeftButton, pos=en_pantalla(m, 100, 500))      # otro texto, y se arrepiente
assert len(m.cajas) == 2
tocar(v, "entregar")
hojas = PdfReader(v.hoja.pdf).pages
assert len(hojas) == 2 and "mi respuesta" in hojas[0].extract_text().replace("\t", " ") and len(m.cajas) == 1
assert hojas[1].mediabox.width > hojas[1].mediabox.height and not m.grab().isNull()
v.al_tocar("globo_no", None)
otra = casa / "Célula 2.txt"
otra.write_text("La célula y su membrana", encoding="utf-8")
soltar(v, otra, otra)                                      # dos seguidas, y ya sabe de qué son
for _ in range(2):
    esperar(lambda: v.globo and v.globo.get("que"))
    assert v.globo["titulo"] == "Esto parece de Biología" and v.campos[1].currentText() == "Célula"
    tocar(v, "acomodar")
assert v.hoja.archivo.name == "Célula 2 2.txt" and v.globo is None
tocar(v, "archivo")
assert Path(abiertos[-1]) == v.hoja.archivo
copiado = QMimeData()                                     # un archivo copiado en el Explorador, pegado con Ctrl+V
copiado.setUrls([QUrl.fromLocalFile(str(otra))])
QGuiApplication.clipboard().setMimeData(copiado)
v.mesa.enfocar()
QTest.keyClick(v.mesa.viewport(), Qt.Key_V, Qt.ControlModifier)
esperar(lambda: v.globo and v.globo.get("que"))
assert v.globo["titulo"] == "Esto parece de Biología" and "Célula 2" not in v.mesa.cuerpo.toPlainText()
v.al_tocar("globo_no", None)
soltar(v, casa)
assert v.globo["titulo"] == "Eso no lo puedo guardar"
v.al_tocar("globo_no", None)
tarea_foto = casa / "Foto célula.png"
QImage(400, 900, QImage.Format_RGB32).save(str(tarea_foto))
soltar(v, tarea_foto)
esperar(lambda: v.globo and v.globo.get("que"))
tocar(v, "acomodar")
assert v.mesa.paginas[1].alto == ANCHO * 900 / 400 and not v.grab().isNull()

# ---------- tareas y apuntes ----------
assert v.seccion == "tareas" and v.hoja.tipo == "tarea" and [g for g, _ in v.grupos()] == ["Por entregar", "Entregadas"]   # el ensayo ya se entregó
tocar(v, "seccion=apuntes")
assert v.seccion == "apuntes" and v.hoja is None and not v.grab().isNull()          # Biología aún no tiene apuntes
tocar(v, "nueva")
nuevo = v.hoja
assert nuevo.datos["tipo"] == "apunte" and "entregar" not in v.zonas() and "fecha" not in v.zonas()
tocar(v, "seccion=tareas")
assert v.hoja.tipo == "tarea" and "entregar" in v.zonas() and "fecha" in v.zonas()
v.abrir(nuevo)
dict(v.menu_de(next(f"fila={i}" for i, (c, _) in enumerate(v.filas_hojas()) if c is nuevo)))["Pasar a Tareas"]()
assert nuevo.tipo == "tarea" and v.seccion == "tareas" and "tipo" in nuevo.ruta.read_text(encoding="utf-8")
v.marcar(True)
assert nuevo in v.grupos()[1][1] and nuevo not in v.grupos()[0][1] and not v.grab().isNull()

# ---------- repasar un apunte con tarjetas ----------
from libreta import tarjetas_de
assert tarjetas_de([[["¿Qué es la célula?", "n"]], [["La unidad de la vida", ""]], [["", ""]], [["•  ¿Y el núcleo?", ""]],
                    [["Guarda el ADN", ""]], [["¿Sin respuesta?", ""]], [["¿Otra pregunta?", ""]]]) == \
    [("¿Qué es la célula?", "La unidad de la vida"), ("¿Y el núcleo?", "Guarda el ADN")]
tocar(v, "seccion=apuntes")
tocar(v, "nueva")
assert "repasar" in v.zonas() and "entregar" not in v.zonas()
tocar(v, "repasar")
assert v.repaso is None and v.globo["titulo"] == "Aún no hay preguntas"
v.al_tocar("globo_no", None)
v.mesa.cuerpo.setPlainText("¿Capital de Francia?\nParís\n¿Capital de Italia?\nRoma")
tocar(v, "repasar")
assert v.repaso and not v.mesa.isVisible() and v.repaso["cola"][0] == ("¿Capital de Francia?", "París") and not v.grab().isNull()
tocar(v, "rep_voltear")
tocar(v, "rep_mal")                                        # la que no sabías vuelve a salir al final
assert [p for p, _ in v.repaso["cola"]] == ["¿Capital de Italia?", "¿Capital de Francia?"]
for _ in range(2):
    tocar(v, "rep_voltear")
    tocar(v, "rep_bien")
assert not v.repaso["cola"] and v.repaso["bien"] == 1 and not v.grab().isNull()
v.guardar()
assert v.hoja.datos["repaso"] == {"¿Capital de Francia?": 1, "¿Capital de Italia?": 1}
v.hoja.datos["repaso"]["¿Capital de Italia?"] = 3
tocar(v, "rep_otra")                                       # la que menos has sabido sale primero
assert v.repaso["cola"][0][0] == "¿Capital de Francia?"
v.al_tocar("cerrar", None)                                 # Esc: termina el repaso, no cierra la libreta
assert v.repaso is None and v.isVisible() and v.mesa.isVisible()

# ---------- filtrar por tema ----------
tocar(v, "seccion=apuntes")
temas = v.temas_de()
assert temas and "tema=" in v.zonas() and "tema_nuevo" in v.zonas()
uno = temas[0]
tocar(v, f"tema={temas.index(uno)}")
assert v.filtro == uno and all(h.tema == uno for _, hojas in v.grupos() for h in hojas) and not v.grab().isNull()
tocar(v, "nueva")                                          # lo nuevo cae en el tema que estás viendo
assert v.hoja.tema == uno and v.mesa.titulo.vacio and v.mesa.titulo.document().isEmpty()
v.preguntar = lambda *a, **k: "Fotosíntesis"
tocar(v, "tema_nuevo")
del v.preguntar
assert v.hoja.tema == "Fotosíntesis" and v.filtro == "Fotosíntesis" and "Fotosíntesis" in v.temas_de()
tocar(v, "tema=")
assert v.filtro == ""

# ---------- buscar, mover, renombrar, borrar ----------
v.busca.setText("corto")
assert [getattr(c, "titulo", c) for c, _ in v.filas_hojas()] == ["Cálculo", "Regla"] and not v.grab().isNull()
tocar(v, fila_de(v, "Regla"))
assert v.hoja.titulo == "Regla"
tocar(v, "mover")
v.campos[1].setCurrentText("Derivadas")
tocar(v, "acomodar")
assert v.hoja.tema == "Derivadas" and v.hoja.pdf.is_file() and v.libreta.temas("Cálculo") == ["Derivadas"]      # el tema vacío se va
v.cambiar_tipo(v.hoja)                                     # en Apuntes se ven sus temas
respuestas.append("Derivadas e integrales")
dict(v.menu_de("fila=0"))["Cambiar nombre"]()
assert v.hoja.tema == "Derivadas e integrales" and v.hoja.titulo == "Regla"
respuestas.append("Cálculo I")
dict(v.menu_de(f"materia={v.libreta.materias().index('Cálculo')}"))["Cambiar nombre"]()
assert v.materia == v.hoja.materia == "Cálculo I"
respuestas.append("Biología")
dict(v.menu_de(f"materia={v.libreta.materias().index('Cálculo I')}"))["Cambiar nombre"]()
assert v.globo["titulo"] == "Ya existe ese nombre" and v.materia == "Cálculo I"
v.al_tocar("globo_no", None)
v.elegir_materia("Biología")
bio = v.libreta.carpeta / "Biología"
respuestas.append("Bio")                                   # con su PDF a la vista: el archivo no se queda agarrado
v.abrir(next(h for h in v.libreta.hojas if h.titulo == "Ensayo célula"))
v.grab()
dict(v.menu_de(f"materia={v.libreta.materias().index('Biología')}"))["Cambiar nombre"]()
assert v.hoja.materia == "Bio" and v.hoja.archivo.is_file() and not bio.exists(), v.globo
borrada = v.hoja
dict(v.menu_de(fila_de(v, "Ensayo célula")))["Borrar hoja"]()
assert borrada.ruta.exists()                               # primero pregunta
tocar(v, "globo_no")
assert borrada in v.libreta.hojas
dict(v.menu_de(fila_de(v, "Ensayo célula")))["Borrar hoja"]()
tocar(v, "borrar_ya")
assert not borrada.ruta.exists() and v.hoja is not borrada and v.materia == "Bio"
v.pedir_borrar("Bio")
tocar(v, "borrar_ya")
assert v.libreta.materias() == ["Cálculo I"] and v.materia == "Cálculo I"

# ---------- si el disco falla, lo dice y no pierde nada ----------
bueno = guardado.escribir_json
guardado.escribir_json = lambda *a: False
v.mesa.cuerpo.setPlainText("no me pierdas")
v.close()
assert v.isVisible() and v.globo["titulo"] == "No pude guardar" and v.sucia
guardado.escribir_json = bueno
tocar(v, "guardar_ya")
assert not v.sucia and v.globo is None and "no me pierdas" in v.hoja.ruta.read_text(encoding="utf-8")
v.close()
assert not v.isVisible()

# ---------- cada estilo, muchas filas, y sin dejar ventanas viejas ----------
for n in range(40):
    v.libreta.nueva_hoja("Cálculo I", "Derivadas e integrales", titulo=f"Hoja {n}")
for estilo in ("relieve", "analogico", "abismo", "ruinas", "estandar", "original"):
    aplicar_tema(estilo=estilo)
    v = abrir()
    assert all(v.tarjeta().contains(r) for r in v.zonas().values()) and not v.grab().isNull(), estilo
    v.corrido["hojas"] = 500
    assert all(r.bottom() <= v.partes()["hojas"].bottom() for z, r in v.zonas().items() if z.startswith("fila="))
    v.close()
    QTest.qWait(5)
assert sum(isinstance(w, VentanaLibreta) for w in app.topLevelWidgets()) == 1

# ---------- Brooh te avisa de tus entregas ----------
for largo in ("a" * 60, "Comparación de los dos modelos", "a b c d e f g h i j k l m n o p", "Laboratorio Electromagnetismo"):
    dice = aviso([una(largo, "2026-12-16"), *[una("Otra", "2026-12-17")] * 12], hoy)[0]
    assert max(letra[3] for letra in letras_de(dice)) < 2, dice             # dos renglones: con tres tapa los ojos de Brooh
manana = date.today() + timedelta(days=1)
tarea = Libreta().nueva_hoja("Entregas", "", titulo="Ensayo final", tipo="tarea", entrega=manana.isoformat())


def vigilar(espera=True):
    """Pide la revisión y espera a su hilo. True si salió la burbuja."""
    b.vigilar_entregas()
    assert b.leyendo_entregas == espera
    hasta = time.monotonic() + 10
    while b.leyendo_entregas and time.monotonic() < hasta:
        app.processEvents()
        time.sleep(0.01)
    assert not b.leyendo_entregas
    return b.burbuja is not None


b.show()
b.burbuja, b.en_pantalla_completa, b.apertura = None, False, 0.0
b.turno_entregas = lambda: hoy_iso()                       # por la mañana
b.config.update(entregas_avisadas="", avisar_entregas=False, no_molestar=False)
assert not vigilar(espera=False)                           # apagado en Ajustes
b.config.update(avisar_entregas=True, no_molestar=True)
assert not vigilar(espera=False)
b.config["no_molestar"], b.en_pantalla_completa = False, True
assert not vigilar(espera=False) and b.config["entregas_avisadas"] == ""      # ocupado: queda pendiente
b.en_pantalla_completa = False
assert vigilar() and "Ensayo final" in b.burbuja["texto"]
b.burbuja = None
assert not vigilar(espera=False)                           # una vez por turno
b.turno_entregas = lambda: hoy_iso() + " tarde"
assert vigilar()                                           # no la tocaste: otra vez en la tarde
b.config["entregas_avisadas"], b.turno_entregas = hoy_iso(-1) + " tarde", lambda: hoy_iso()
b.burbuja = None
assert vigilar()                                           # al otro día, de nuevo
assert b.zona_en(b.rect_burbuja().center()) == "burbuja"
b.accion("burbuja")
assert b.ventana_libreta.hoja.ruta == tarea.ruta and b.burbuja is None
b.config["entregas_avisadas"], bien = "", tarea.ruta.read_text(encoding="utf-8")
tarea.ruta.write_text("{a medio guardar", encoding="utf-8")
assert vigilar()                                           # con la Libreta abierta no lee el disco: usa sus hojas
tarea.ruta.write_text(bien, encoding="utf-8")
b.accion("burbuja")
b.turno_entregas = lambda: hoy_iso() + " tarde"
assert not vigilar(espera=False)                           # ya la viste: hoy no se repite
del b.turno_entregas
assert [b.turno_entregas(datetime(2026, 12, 22, h)) for h in (9, 17)] == ["2026-12-22", "2026-12-22 tarde"]
assert "2026-12-22" < "2026-12-22 tarde" < "2026-12-23"
b.ventana_libreta.close()

# ---------- salir de Brooh con algo sin guardar ----------
v = abrir()
v.mesa.cuerpo.setPlainText("lo último que escribí")
ruta = v.hoja.ruta
assert v.sucia
QTimer.singleShot(0, lambda: b.accion("salir"))
QTimer.singleShot(20000, lambda: (print("Brooh no se cerró", flush=True), os._exit(1)))
assert app.exec() == 0 and "lo último que escribí" in ruta.read_text(encoding="utf-8")
print("Libreta, ventana: bien", flush=True)
if os.name == "nt":                                        # igual que en prueba_ventanas.py: os._exit a veces se queda esperando
    import ctypes
    ctypes.windll.kernel32.TerminateProcess(ctypes.c_void_p(-1), 0)
os._exit(0)
