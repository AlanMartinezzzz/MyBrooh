"""Pruebas de los útiles de la Libreta y de ampliar su ventana. Uso: python prueba_herramientas.py
Usa una carpeta de usuario de mentira: no toca tus apuntes."""
import math
import os
import sys
import tempfile
from pathlib import Path

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts")
import libreta as guardado

guardado.CARPETA_LIBRETA = casa / "Libreta"                # nunca en los Documentos de verdad
from comun import *
from temas import *
from hoja import ANCHO, ANCHO_COMODO, GROSORES, HECHO, NEGRO, PENDIENTE, VINETA, figura
from ventana_libreta import UTILES, VentanaLibreta
from datetime import date
from PySide6.QtGui import QMouseEvent, QTextCursor, QWheelEvent
from PySide6.QtTest import QTest


def fallo(*error):
    traceback.print_exception(*error)
    sys.stdout.flush()
    os._exit(1)


sys.excepthook = fallo
app = QApplication(sys.argv)
cargar_fuentes()


class BroohDeMentira:
    config = {"tamanos_ventanas": {}}
    dialogo_abierto = False

    def sonar(self, _):
        pass


# ---------- las figuras que salen perfectas ----------
def temblando(puntos, n=24):
    """Los mismos lados, con muchos puntos y el pulso de una mano."""
    return [(a[0] + (b[0] - a[0]) * i / n + 1.5 * math.sin(i * 1.7), a[1] + (b[1] - a[1]) * i / n + 1.5 * math.cos(i * 2.3), 2.0)
            for a, b in zip(puntos, puntos[1:]) for i in range(n)]


assert figura(temblando([(100, 100), (300, 104)])) [0][1] == figura(temblando([(100, 100), (300, 104)]))[1][1]      # casi derecha: derecha
inclinada = figura(temblando([(100, 100), (300, 220)]))
assert len(inclinada) == 2 and inclinada[0][1] != inclinada[1][1]
circulo = figura([(200 + 60 * math.cos(a / 10) + math.sin(a), 200 + 57 * math.sin(a / 10), 2.0) for a in range(62)])
assert len(circulo) == 65 and circulo[0] == circulo[-1] or math.dist(circulo[0], circulo[-1]) < 1e-6
radios = [math.dist(p, (200, 200)) for p in circulo]
assert max(radios) - min(radios) < 4                       # quedó redondo
cuadro = figura(temblando([(100, 100), (260, 102), (258, 200), (99, 199), (100, 100)]))
assert len(cuadro) == 5 and len({round(x) for x, _ in cuadro}) == 2 and len({round(y) for _, y in cuadro}) == 2, cuadro
assert len(figura(temblando([(100, 200), (180, 80), (260, 200), (100, 200)]))) == 4                  # triángulo
assert figura(temblando([(100, 100), (200, 160), (120, 220), (240, 300)])) is None                   # una letra no se toca
assert figura([(10, 10, 2), (11, 10, 2)]) is None and figura([(10, 10, 2)] * 5) is None              # un puntito tampoco

# ---------- la ventana ----------
v = VentanaLibreta(BroohDeMentira())
hoja = v.libreta.nueva_hoja("Mate", "Uno", titulo="Prueba")
v.abrir(hoja)
v.resize(v.normal)
v.show()
v.llegar()
m = v.mesa


def tocar(zona):
    assert zona in v.zonas(), (zona, sorted(v.zonas()))
    QTest.mouseClick(v, Qt.LeftButton, pos=(v.zonas()[zona].center() * v.escala_ventana()).toPoint())


def mover(x, y, tipo=QEvent.MouseMove):
    app.sendEvent(m.viewport(), QMouseEvent(tipo, QPointF(m.mapFromScene(QPointF(x, y))), QPointF(),
                                            Qt.NoButton if tipo == QEvent.MouseMove else Qt.LeftButton,
                                            Qt.NoButton if tipo == QEvent.MouseButtonRelease else Qt.LeftButton, Qt.NoModifier))


def raya(*puntos, soltar=True):
    mover(*puntos[0], QEvent.MouseButtonPress)
    for p in puntos[1:]:
        mover(*p)
    if soltar:
        mover(*puntos[-1], QEvent.MouseButtonRelease)


def esperar(que, dice):
    for _ in range(500):
        if que():
            return
        QTest.qWait(10)
    raise AssertionError(dice)


# ---------- cada útil recuerda su tinta y su grosor ----------
assert list(v.abre) == [modo for modo, *_ in UTILES] and m.modo == "escribir"
for i, (modo, *_) in enumerate(UTILES):                    # Ctrl+1 a Ctrl+5
    QTest.keyClick(v, Qt.Key_1 + i, Qt.ControlModifier)
    assert m.modo == modo and v.ayuda_de(f"modo={modo}").endswith(f"Ctrl+{i + 1}")
    assert not v.grab().isNull() and all(v.tarjeta().contains(r) for r in v.zonas().values()), modo
tocar("modo=marcador")
tocar("grosor=2")
tocar("tinta=#7ddc6b")
tocar("modo=pluma")
tocar("grosor=0")
raya((150, 400), (250, 430), (300, 400))
tocar("modo=marcador")
raya((150, 500), (300, 500))
fina, gruesa = m.trazos
assert (fina.color, gruesa.color) == (NEGRO, "#7ddc6b") and gruesa.puntos[0][2] == GROSORES["marcador"][2] > 10 * fina.puntos[0][2]
assert m.utiles["pluma"][0] == NEGRO

# ---------- deshacer y rehacer ----------
tocar("deshacer")
assert m.trazos == [fina]
QTest.keyClick(m, Qt.Key_Y, Qt.ControlModifier)
assert m.trazos == [fina, gruesa]
tocar("deshacer")
tocar("rehacer")
assert m.trazos == [fina, gruesa] and not m.adelante
tocar("rehacer")                                           # ya no hay: no pasa nada
tocar("deshacer")
raya((150, 550), (300, 550))                               # dibujar algo nuevo olvida lo que se podía rehacer
assert not m.adelante and len(m.trazos) == 2

# ---------- el lazo: elegir, mover, pintar y borrar ----------
tocar("modo=lazo")
raya((120, 370), (330, 370), (330, 460), (120, 460), (120, 372))
assert m.elegidos == [fina] and m.hormigas.isActive() and not v.grab().isNull()
raya((220, 420), (240, 440), (270, 470))                   # agarrado de adentro
movida = m.elegidos[0]
assert movida is not fina and movida in m.trazos and fina not in m.trazos
dx, dy = movida.puntos[0][0] - fina.puntos[0][0], movida.puntos[0][1] - fina.puntos[0][1]
assert abs(dx - 50) < 2 and abs(dy - 50) < 2 and movida.pos() == QPointF(), (dx, dy)
assert m.datos()["tinta"] and any(t["p"].split()[0] == f"{movida.puntos[0][0]:.1f}" for t in m.datos()["tinta"])       # se guarda donde quedó
tocar("tinta=#d8453a")
assert m.elegidos[0].color == "#d8453a" and m.utiles["pluma"][0] == NEGRO
QTest.keyClick(m, Qt.Key_Delete)
assert len(m.trazos) == 1 and not m.elegidos and not m.hormigas.isActive()
for _ in range(3):
    QTest.keyClick(m, Qt.Key_Z, Qt.ControlModifier)        # borrar, pintar y mover, uno por uno
assert fina in m.trazos and fina.pos() == QPointF() and fina.scene() is m.scene()
raya((600, 700), (640, 700), (640, 740))                   # vacío: no elige nada ni cuenta para deshacer
assert not m.elegidos and len(m.adelante) == 3
raya((120, 370), (330, 370), (330, 460), (120, 460), (120, 372))
tocar("quitar_elegidos")
assert fina not in m.trazos
raya((140, 530), (310, 530), (310, 570), (140, 570), (140, 532))
assert m.elegidos
tocar("modo=escribir")                                     # cambiar de útil suelta lo elegido
assert not m.elegidos

# ---------- dejar la pluma quieta: la figura sale perfecta ----------
tocar("modo=pluma")
antes = len(m.trazos)
raya(*[(x, y) for x, y, _ in temblando([(120, 620), (420, 626)])], soltar=False)
esperar(lambda: m.recta is not None, "la línea no se enderezó")
assert len(m.trazo.puntos) == 2
mover(420, 720)                                            # sin soltar, la línea se estira
assert len(m.trazo.puntos) == 2 and abs(m.trazo.puntos[1][1] - 720) < 2
mover(420, 720, QEvent.MouseButtonRelease)
assert len(m.trazos) == antes + 1 and m.recta is None and m.trazo is None
raya(*[(x, y) for x, y, _ in temblando([(120, 640), (260, 642), (258, 740), (119, 739), (120, 642)])], soltar=False)
esperar(lambda: m.trazo is None, "el cuadro no salió")
assert len(m.trazos[-1].puntos) == 5
mover(300, 700)                                            # lo que sigas moviendo no cuenta
mover(300, 700, QEvent.MouseButtonRelease)
assert len(m.trazos) == antes + 2 and len(m.trazos[-1].puntos) == 5

# ---------- acercar y alejar ----------
def ancho():
    return m.transform().m11() * ANCHO


completo = ancho()
assert completo <= m.viewport().width() + 1
fijo = QPointF(200, 150)
abajo = m.en_papel(fijo)
app.sendEvent(m.viewport(), QWheelEvent(fijo, QPointF(m.viewport().mapToGlobal(fijo)), QPoint(), QPoint(0, 480), Qt.NoButton, Qt.ControlModifier,
                                        Qt.NoScrollPhase, False))
assert m.zoom > 1.5 and abs(ancho() / completo - m.zoom) < 0.02
assert math.dist(m.en_papel(fijo).toTuple(), abajo.toTuple()) < 4      # lo que está bajo el mouse no se mueve
tocar("pestana=hoja")
tocar("zoom")
assert m.zoom == 1 and abs(ancho() - completo) < 1
for _ in range(20):
    tocar("menos")
assert m.zoom == 0.5
tocar("zoom")

# ---------- títulos, listas y pendientes ----------
tocar("modo=escribir")
m.enfocar()
m.cuerpo.setPlainText("")


def escribe(letras):
    QTest.keyClicks(m.viewport(), letras)


def enter():
    QTest.keyClick(m.viewport(), Qt.Key_Return)


escribe("# Tema")
enter()
escribe("- uno")
enter()
escribe("dos")
enter()
enter()                                                    # un renglón vacío termina la lista
escribe("[] leer")
enter()
escribe("hacer")
enter()
enter()
escribe("a # b - c")                                       # a medio renglón son letras normales
parrafos = m.cuerpo.parrafos()
assert parrafos == [[["Tema", "nt"]], [[VINETA + "uno", ""]], [[VINETA + "dos", ""]], [[PENDIENTE + "leer", ""]],
                    [[PENDIENTE + "hacer", ""]], [["a # b - c", ""]]], parrafos
punto = m.cuerpo.document().documentLayout().blockBoundingRect(m.cuerpo.document().findBlockByNumber(3))
QTest.mouseClick(m.viewport(), Qt.LeftButton, pos=m.mapFromScene(m.cuerpo.mapToScene(punto.left() + 7, punto.center().y())))
assert m.cuerpo.parrafos()[3] == [[HECHO + "leer", ""]]
assert m.cuerpo.parrafos()[4] == [[PENDIENTE + "hacer", ""]]
v.guardar()
v.abrir(hoja)                                              # guardado y abierto: igual
assert m.cuerpo.parrafos()[0] == [["Tema", "nt"]] and m.cuerpo.parrafos()[3] == [[HECHO + "leer", ""]]
m.enfocar()
escribe("x")
tocar("pestana=insertar")
tocar("formato=lista")
assert m.cuerpo.parrafos()[-1][0][0].startswith(VINETA)
tocar("formato=pendiente")
assert m.cuerpo.parrafos()[-1][0][0].startswith(PENDIENTE)
tocar("formato=pendiente")                                 # otra vez: lo quita
assert m.cuerpo.parrafos()[-1] == [["a # b - cx", ""]] or m.cuerpo.parrafos()[-1] == [["xa # b - c", ""]], m.cuerpo.parrafos()[-1]
tocar("pestana=texto")
tocar("formato=titulo")
assert m.cuerpo.parrafos()[-1][0][1] == "nt"
tocar("formato=titulo")
assert m.cuerpo.parrafos()[-1][0][1] == ""
tocar("deshacer")                                          # escribiendo, deshace lo escrito y no la tinta
assert m.cuerpo.parrafos()[-1][0][1] == "nt"
enter()
escribe("resaltado")
cursor = m.cuerpo.textCursor()
cursor.movePosition(QTextCursor.StartOfBlock)
cursor.movePosition(QTextCursor.EndOfBlock, QTextCursor.KeepAnchor)
m.cuerpo.setTextCursor(cursor)
for estilo in ("cursiva", "tachado", "resaltar"):
    tocar(f"formato={estilo}")
assert set(m.cuerpo.parrafos()[-1][0][1]) >= set("cxr"), m.cuerpo.parrafos()[-1]
v.guardar()
v.abrir(hoja)                                              # los estilos nuevos se guardan
assert set(m.cuerpo.parrafos()[-1][0][1]) >= set("cxr") and m.cuerpo.parrafos()[-1][0][0] == "resaltado"
tocar("pestana=insertar")
m.enfocar()
tocar("fecha_hoy")
assert str(date.today().year) in m.cuerpo.toPlainText().splitlines()[-1]
m.hacer_pdf(casa / "todo.pdf")
assert (casa / "todo.pdf").stat().st_size > 3000

# ---------- esconder las listas ----------
antes = m.width()
tocar("listas")
assert v.fotos and not m.isVisible() and not v.grab().isNull()
esperar(lambda: not v.fotos, "las listas no terminaron")
assert m.isVisible() and m.width() > antes * 1.5 and not v.busca.isVisible() and "nueva_materia" not in v.zonas()
assert all(v.tarjeta().contains(r) for r in v.zonas().values())
QTest.keyClick(v, Qt.Key_F, Qt.ControlModifier)            # buscar las regresa
esperar(lambda: not v.fotos, "las listas no regresaron")
assert v.busca.isVisible() and abs(m.width() - antes) <= 1

# ---------- ampliar: más hoja, no letras más grandes ----------
v.lugar_amplio = lambda pantalla=None: QRect(0, 44, 1920, 990)       # la pantalla de mentira es muy chica
chica = v.geometry()
tocar("ampliar")
assert v.vuelo and not m.isVisible() and not v.grab().isNull()
tocar_en_vuelo = v.geometry()
v.ampliar()                                                # a medio vuelo no hace caso
assert v.geometry() == tocar_en_vuelo
esperar(lambda: v.vuelo is None, "no terminó de ampliarse")
assert v.geometry() == QRect(0, 44, 1920, 990) and v.esta_amplia() and v.escala_ventana() == v.ZOOM_MAXIMO and m.isVisible()
assert ancho() <= ANCHO_COMODO + 1 and m.viewport().width() > ANCHO_COMODO
assert abs(m.mapFromScene(QPointF(ANCHO / 2, 0)).x() - m.viewport().width() / 2) < 3       # la hoja, en medio de la mesa
assert QRectF(v.rect()).contains(v.tarjeta_real()) and not v.grab().isNull()
QTest.keyClick(v, Qt.Key_F11)
esperar(lambda: v.vuelo is None, "no regresó")
assert v.geometry() == chica and m.isVisible()
v.close()

# ---------- los dibujos guardados se ven igual que los directos ----------
pieza = QRectF(10.3, 8.6, 38.1, 20.2)


def adentro(p):
    p.setPen(QPen(QColor("white"), 1))
    p.setBrush(QColor("navy"))
    p.drawRoundedRect(pieza, 10, 10)


def perilla(p):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("gold"))
    p.drawEllipse(pieza.center(), 5, 5)


def afuera(p):                                             # una pieza con otra adentro, como un interruptor con su pozo
    dibujo_guardado(p, "adentro", pieza, 4, adentro)
    perilla(p)


def foto(dibujar):
    imagen = QImage(90, 60, QImage.Format_ARGB32_Premultiplied)
    imagen.fill(QColor("gray"))
    p = QPainter(imagen)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(1.5, 1.5)
    dibujar(p)
    p.end()
    return imagen


bien = foto(lambda p: (adentro(p), perilla(p)))
for _ in range(2):                                         # la de adentro ya se guardó en otro lugar, medio píxel corrida
    foto(lambda p: (p.translate(0.35, 0.35), dibujo_guardado(p, "adentro", pieza, 4, adentro)))
for vez in range(5):
    salio = foto(lambda p: dibujo_guardado(p, "afuera", pieza, 8, afuera))
    peor = max(abs(a - b) for x in range(90) for y in range(60)
               for a, b in zip(bien.pixelColor(x, y).getRgb(), salio.pixelColor(x, y).getRgb()))
    assert peor <= 4, f"la vez {vez + 1} salió distinto: {peor}"
print("Útiles de la Libreta y ampliar: bien")
sys.stdout.flush()
os._exit(0)
