"""Estirar con el mouse las ventanas sin marco. Primero se le pide al sistema (en Windows trae imán a los bordes);
donde el sistema no sabe hacerlo (Mac), la ventana cambia de tamaño aquí."""
from comun import *
from PySide6.QtCore import QObject
from shiboken6 import isValid

GROSOR = 5                           # px a cada lado del borde donde se puede agarrar
IZQ, DER, ARR, ABA = Qt.LeftEdge, Qt.RightEdge, Qt.TopEdge, Qt.BottomEdge


def cursor_para(bordes):
    de_lado, de_alto = bool(bordes & (IZQ | DER)), bool(bordes & (ARR | ABA))
    if de_lado and de_alto:
        return Qt.SizeFDiagCursor if bordes in (IZQ | ARR, DER | ABA) else Qt.SizeBDiagCursor
    return Qt.SizeHorCursor if de_lado else Qt.SizeVerCursor


class Estiron:
    """Un estirón a mano: desde que presionas el borde hasta que lo sueltas."""

    def __init__(self, ventana, bordes, punto):
        self.ventana, self.bordes, self.punto, self.antes = ventana, bordes, punto, ventana.geometry()

    def mover(self, punto):
        d, g, v = punto - self.punto, QRect(self.antes), self.ventana
        if self.bordes & IZQ:
            g.setLeft(min(g.left() + d.x(), g.right() + 1 - v.minimumWidth()))
        if self.bordes & DER:
            g.setRight(max(g.right() + d.x(), g.left() - 1 + v.minimumWidth()))
        if self.bordes & ARR:
            g.setTop(min(g.top() + d.y(), g.bottom() + 1 - v.minimumHeight()))
        if self.bordes & ABA:
            g.setBottom(max(g.bottom() + d.y(), g.top() - 1 + v.minimumHeight()))
        v.setGeometry(g)


def empezar_a_estirar(ventana, bordes, punto):
    """None si el sistema se encarga; si no, un Estiron al que hay que avisarle cuando se mueve el mouse."""
    manija = ventana.windowHandle()
    if manija is not None and manija.startSystemResize(bordes):
        return None
    return Estiron(ventana, bordes, punto)


def pintar_agarradera(pintor, caja, color):
    """Las tres rayitas de la esquina: dicen que la ventana se puede estirar."""
    pintor.save()
    pintor.setPen(QPen(color, 1.3, Qt.SolidLine, Qt.RoundCap))
    for i in (4, 8, 12):
        pintor.drawLine(QPointF(caja.right() - 7 - i, caja.bottom() - 7), QPointF(caja.right() - 7, caja.bottom() - 7 - i))
    pintor.restore()


class Borde(QWidget):
    """Una orilla invisible, encima de la ventana, que se puede jalar."""

    def __init__(self, ventana, bordes):
        super().__init__(ventana)
        self.bordes, self.estiron = bordes, None
        self.setCursor(cursor_para(bordes))

    def mousePressEvent(self, evento):
        if evento.button() == Qt.LeftButton:
            self.estiron = empezar_a_estirar(self.window(), self.bordes, evento.globalPosition().toPoint())

    def mouseMoveEvent(self, evento):
        if self.estiron is not None:
            self.estiron.mover(evento.globalPosition().toPoint())

    def mouseReleaseEvent(self, evento):
        self.estiron = None


class BordesParaEstirar(QObject):
    """Pone las cuatro orillas y las cuatro esquinas. caja() dice dónde está la tarjeta (sin su sombra)."""

    def __init__(self, ventana, caja):
        super().__init__(ventana)
        self.ventana, self.caja = ventana, caja
        self.orillas = [Borde(ventana, b) for b in (IZQ, DER, ARR, ABA, IZQ | ARR, DER | ARR, IZQ | ABA, DER | ABA)]
        ventana.installEventFilter(self)
        self.acomodar()

    def eventFilter(self, objeto, evento):
        if isValid(self.ventana) and evento.type() in (QEvent.Resize, QEvent.Show, QEvent.WindowStateChange):
            self.acomodar()
        return False

    def acomodar(self):
        c, g, e = self.caja().toRect(), GROSOR, 16             # e: lado de las esquinas
        x0, x1, y0, y1 = c.left() - g, c.right() - g, c.top() - g, c.bottom() - g
        lugares = [(x0, y0, 2 * g, c.height()), (x1, y0, 2 * g, c.height()), (x0, y0, c.width(), 2 * g), (x0, y1, c.width(), 2 * g),
                   (x0, y0, e, e), (c.right() + g - e, y0, e, e), (x0, c.bottom() + g - e, e, e),
                   (c.right() + g - e, c.bottom() + g - e, e, e)]
        for orilla, lugar in zip(self.orillas, lugares):
            orilla.setGeometry(*lugar)
            orilla.setVisible(not self.ventana.isMaximized())
            orilla.raise_()
