"""Ayuda de Brooh: demos animadas (como un GIF hecho con dibujo) y el «?» de ayuda de cada pantalla.
Las demos también salen en el recorrido (recorrido.py).

Las demos se dibujan con QPainter: no pesan nada y se ven nítidas en cualquier pantalla.
"""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from dibujos import pintar_ojos
from PySide6.QtWidgets import QLabel

# Qué explica cada demo: (título, texto). La clave es la pantalla de Brooh.
TEXTOS_AYUDA = {
    "islas": ("Las islas", "Música, hora, clima y más, a los lados de Brooh."),
    "pdf": ("Herramientas PDF", "Arrastra archivos sobre Brooh y elige qué hacer."),
    "celular": ("Del celular", "Escanea el código y manda fotos a tu compu."),
    "enfoque": ("Modo enfoque", "Elige los minutos y empieza. Brooh te cuida."),
    "captura": ("Captura inteligente", "Recorta la pantalla y copia o traduce su texto."),
    "ayuda": ("¿Dudas? Toca «?»", "Deja el mouse en «?» para ver un ejemplo."),
}
PANTALLA_A_DEMO = {"pdf": "pdf", "enfoque": "enfoque", "captura": "captura", "islas": "islas", "celular": "celular"}


# Los videos paso a paso: están una sola vez, en la página web, y el instalador lleva una copia para verlos sin internet.
VIDEOS = {"gmail": "conecta-tu-gmail.mp4", "nube": "activa-la-nube.mp4"}


def ver_video(cual):
    """Abre un video de ayuda en tu reproductor. Si esta copia de Brooh no lo trae, lo abre en la página."""
    for carpeta in (CARPETA / "videos", CARPETA.parent / "web" / "videos"):
        if (carpeta / VIDEOS[cual]).exists() and QDesktopServices.openUrl(QUrl.fromLocalFile(str(carpeta / VIDEOS[cual]))):
            return
    QDesktopServices.openUrl(QUrl("https://alanmartinezzzz.github.io/MyBrooh/#videos"))


def _cursor(p, punto, apretado=False):
    """Una flechita de mouse."""
    x, y = punto.x(), punto.y()
    flecha = QPolygonF([QPointF(x, y), QPointF(x, y + 15), QPointF(x + 4, y + 11), QPointF(x + 7, y + 17),
                        QPointF(x + 9.5, y + 16), QPointF(x + 6.5, y + 10), QPointF(x + 11, y + 10)])
    p.setPen(QPen(QColor(20, 20, 24), 1.2))
    p.setBrush(QColor(255, 255, 255))
    p.drawPolygon(flecha)
    if apretado:
        p.setPen(QPen(QColor(255, 255, 255, 140), 2))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(punto, 9, 9)


def _ir(a, b, t):
    """De a hacia b, suave (t de 0 a 1)."""
    t = suave(limitar(t))
    return QPointF(mezclar(a.x(), b.x(), t), mezclar(a.y(), b.y(), t))


def _fase(t, desde, hasta):
    return limitar((t - desde) / max(0.001, hasta - desde))


def _pantallita(p, centro, ancho, ojos=1.0, feliz=False):
    """Un Brooh chiquito para las demos: su pantallita y sus ojos."""
    caja = QRectF(centro.x() - ancho / 2, centro.y() - ancho * 0.33, ancho, ancho * 0.66)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(70, 75, 90))
    p.drawRoundedRect(caja, ancho * 0.2, ancho * 0.2)
    orilla = ancho * 0.05
    p.setBrush(QColor(*datos_variante()["cuerpo"][0]))
    p.drawRoundedRect(caja.adjusted(orilla, orilla, -orilla, -orilla), ancho * 0.16, ancho * 0.16)
    pintar_ojos(p, centro, ancho * 0.13, ancho * 0.24, ojos, (0, 0), feliz=feliz)


class Demo(QWidget):
    """Una animación corta que se repite (como un GIF) mostrando cómo se usa algo."""

    def __init__(self, tipo, ancho=300, alto=168):
        super().__init__()
        self.tipo = tipo
        self.setFixedSize(ancho, alto)
        self.inicio = time.monotonic()
        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self.update)
        self.reloj.start(33)

    def cambiar(self, tipo):
        self.tipo, self.inicio = tipo, time.monotonic()
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        escala = self.width() / 300                        # las demos están pensadas a 300 de ancho
        p.scale(escala, escala)
        caja = QRectF(0, 0, 300, self.height() / escala).adjusted(1, 1, -1, -1)
        p.setPen(QPen(QColor(255, 255, 255, 22), 1))
        p.setBrush(QColor(16, 17, 22))
        p.drawRoundedRect(caja, 14, 14)
        t = ((time.monotonic() - self.inicio) % 3.6) / 3.6
        dibujar = getattr(self, "demo_" + self.tipo, self.demo_despertar)
        p.save()
        p.setClipRect(caja.adjusted(2, 2, -2, -2))
        dibujar(p, caja, t)
        p.restore()
        p.end()

    # --- cada demo ---
    def demo_despertar(self, p, c, t):
        arriba = QPointF(c.center().x(), c.top() + 30)
        abierto = _fase(t, 0.35, 0.55)
        if abierto > 0:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(28, 30, 38))
            p.drawRoundedRect(QRectF(c.center().x() - 90 * abierto, c.top() + 8, 180 * abierto, 110 * abierto), 14, 14)
            for i in range(4):
                p.setBrush(QColor(60, 64, 78))
                p.drawEllipse(QPointF(c.center().x() - 45 + i * 30, c.top() + 100 * abierto), 9 * abierto, 9 * abierto)
        _pantallita(p, QPointF(c.center().x(), c.top() + 30 + 20 * abierto), 54 + 30 * abierto, ojos=0.1 + 0.9 * abierto)
        cursor = _ir(QPointF(c.right() - 40, c.bottom() - 20), QPointF(arriba.x() + 6, arriba.y() + 6), _fase(t, 0.0, 0.35))
        _cursor(p, cursor)

    def demo_pdf(self, p, c, t):
        caja = QRectF(c.center().x() + 10, c.top() + 28, 120, 110)
        p.setPen(QPen(QColor(COLOR_LUZ), 1.5, Qt.DashLine))
        p.setBrush(QColor(255, 255, 255, 8))
        p.drawRoundedRect(caja, 12, 12)
        p.setPen(QColor(150, 156, 170))
        p.setFont(QFont(FUENTE_UI, 8))
        p.drawText(caja.adjusted(0, 0, 0, -8), Qt.AlignHCenter | Qt.AlignBottom, "Suelta aquí")
        llegada = _fase(t, 0.1, 0.5)
        archivo = _ir(QPointF(c.left() + 50, c.top() + 60), QPointF(caja.center().x() - 14, caja.center().y() - 22), llegada)
        convertido = _fase(t, 0.6, 0.8)
        hoja = QRectF(archivo.x(), archivo.y(), 28, 36)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(80, 140, 255) if convertido < 0.5 else QColor(229, 72, 77))
        p.drawRoundedRect(hoja, 4, 4)
        p.setPen(QColor(255, 255, 255))
        p.setFont(QFont(FUENTE_UI, 7, QFont.Bold))
        p.drawText(hoja, Qt.AlignCenter, "DOC" if convertido < 0.5 else "PDF")
        _cursor(p, QPointF(archivo.x() + 18, archivo.y() + 26), apretado=llegada < 1)
        if convertido >= 1:
            p.setPen(QColor(120, 220, 150))
            p.setFont(QFont(FUENTE_UI, 9, QFont.Bold))
            p.drawText(QRectF(c.left(), c.bottom() - 26, c.width(), 18), Qt.AlignCenter, "¡Listo! Tu PDF está junto al original")

    def demo_enfoque(self, p, c, t):
        centro = QPointF(c.center().x() - 50, c.center().y())
        p.setPen(QPen(QColor(255, 255, 255, 30), 8))
        p.drawEllipse(centro, 44, 44)
        p.setPen(QPen(QColor(COLOR_LUZ), 8, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(QRectF(centro.x() - 44, centro.y() - 44, 88, 88), 90 * 16, int(-360 * 16 * t))
        p.setPen(QColor(235, 238, 245))
        p.setFont(QFont(FUENTE_UI, 13, QFont.Bold))
        minutos = int(25 - 25 * t)
        p.drawText(QRectF(centro.x() - 40, centro.y() - 12, 80, 24), Qt.AlignCenter, f"{minutos:02d}:00")
        x = c.center().x() + 30
        for i, (nombre, bloqueado) in enumerate([("TikTok", t > 0.3), ("Shorts", t > 0.55), ("Tu tarea", False)]):
            fila = QRectF(x, c.top() + 34 + i * 34, 110, 26)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 14))
            p.drawRoundedRect(fila, 8, 8)
            rojo = QColor(229, 72, 77)
            letra = QFont(FUENTE_UI, 9, QFont.Bold if bloqueado else QFont.Normal)
            letra.setStrikeOut(bloqueado)                   # bloqueado: tachado (no cabe la palabra junto al nombre)
            p.setFont(letra)
            p.setPen(rojo if bloqueado else QColor(200, 205, 215))
            p.drawText(fila.adjusted(10, 0, -30, 0), Qt.AlignVCenter | Qt.AlignLeft, nombre)
            if bloqueado:                                   # y un circulito rojo con ✕ a la derecha
                punto = QPointF(fila.right() - 15, fila.center().y())
                p.setPen(Qt.NoPen)
                p.setBrush(rojo)
                p.drawEllipse(punto, 7, 7)
                p.setPen(QPen(QColor(255, 255, 255), 1.6, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(punto + QPointF(-2.6, -2.6), punto + QPointF(2.6, 2.6))
                p.drawLine(punto + QPointF(-2.6, 2.6), punto + QPointF(2.6, -2.6))

    def demo_captura(self, p, c, t):
        p.setPen(Qt.NoPen)
        for i in range(4):
            p.setBrush(QColor(255, 255, 255, 30))
            p.drawRoundedRect(QRectF(c.left() + 24, c.top() + 22 + i * 16, 200 - i * 30, 7), 3, 3)
        inicio = QPointF(c.left() + 18, c.top() + 14)
        fin = QPointF(c.left() + 230, c.top() + 82)
        arrastre = _fase(t, 0.08, 0.45)
        esquina = _ir(inicio, fin, arrastre)
        p.setPen(QPen(QColor(COLOR_LUZ), 1.5, Qt.DashLine))
        p.setBrush(con_transparencia(QColor(COLOR_LUZ), 30))
        p.drawRect(QRectF(inicio, esquina))
        _cursor(p, esquina, apretado=arrastre < 1)
        aparece = _fase(t, 0.5, 0.62)
        if aparece > 0:
            p.setOpacity(aparece)
            x = c.left() + 22
            for nombre in ("Copiar texto", "Traducir", "Guardar"):
                ancho = QFontMetricsF(QFont(FUENTE_UI, 8)).horizontalAdvance(nombre) + 18
                pastilla = QRectF(x, c.top() + 100, ancho, 24)
                resalta = nombre == "Traducir" and t > 0.75
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(COLOR_LUZ) if resalta else QColor(255, 255, 255, 26))
                p.drawRoundedRect(pastilla, 12, 12)
                p.setPen(QColor(20, 20, 24) if resalta else QColor(230, 234, 242))
                p.setFont(QFont(FUENTE_UI, 8))
                p.drawText(pastilla, Qt.AlignCenter, nombre)
                x += ancho + 8
            p.setOpacity(1)
        if t > 0.85:
            p.setPen(QColor(120, 220, 150))
            p.setFont(QFont(FUENTE_UI, 9, QFont.Bold))
            p.drawText(QRectF(c.left(), c.bottom() - 30, c.width(), 18), Qt.AlignCenter, "«Hello» → «Hola»")

    def demo_celular(self, p, c, t):
        """Un celular a la izquierda; su foto vuela hasta Brooh, que se pone feliz."""
        celular = QRectF(c.left() + 34, c.center().y() - 46, 54, 92)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(40, 44, 56))
        p.drawRoundedRect(celular, 10, 10)
        p.setBrush(QColor(90, 150, 255))
        p.drawRoundedRect(celular.adjusted(5, 9, -5, -14), 4, 4)
        llega = QPointF(c.right() - 90, c.center().y())
        _pantallita(p, llega, 76, feliz=t > 0.62)
        vuela = _fase(t, 0.2, 0.6)
        if 0 < vuela < 1:
            foto = _ir(celular.center() - QPointF(14, 16), llega - QPointF(14, 16), vuela)
            p.setBrush(QColor(240, 180, 90))
            p.drawRoundedRect(QRectF(foto, QSizeF(28, 32)), 5, 5)

    def demo_libreta(self, p, c, t):
        hoja = QRectF(c.center().x() - 90, c.top() + 16, 180, c.height() - 32)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(245, 243, 236))
        p.drawRoundedRect(hoja, 10, 10)
        p.setPen(QColor(40, 44, 56))
        p.setFont(QFont(FUENTE_UI, 11, QFont.Bold))
        titulo = "Biología"
        p.drawText(QRectF(hoja.left() + 18, hoja.top() + 12, 150, 22), Qt.AlignVCenter, titulo[:int(len(titulo) * _fase(t, 0.05, 0.3) + 0.5)])
        p.setFont(QFont(FUENTE_UI, 9))
        for i, (tarea, desde) in enumerate((("Leer el tema 3", 0.5), ("Hacer el mapa", 0.72))):
            y, hecha = hoja.top() + 48 + i * 30, _fase(t, desde, desde + 0.06)
            casilla = QRectF(hoja.left() + 18, y, 16, 16)
            p.setPen(QPen(QColor(COLOR_LUZ) if hecha else QColor(150, 150, 155), 1.6))
            p.setBrush(QColor(COLOR_LUZ) if hecha else QColor(255, 255, 255))
            p.drawRoundedRect(casilla, 5, 5)
            if hecha:
                p.setPen(QPen(QColor(20, 24, 34), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPolyline(QPolygonF([casilla.topLeft() + QPointF(4, 8), casilla.topLeft() + QPointF(7, 11.5), casilla.topLeft() + QPointF(12, 5)]))
            p.setPen(QColor(40, 44, 56, 120 if hecha else 255))
            p.drawText(QRectF(casilla.right() + 10, y - 2, 120, 20), Qt.AlignVCenter, tarea)
        uno, dos = QPointF(hoja.left() + 27, hoja.top() + 58), QPointF(hoja.left() + 27, hoja.top() + 88)
        cursor = _ir(QPointF(hoja.right() + 20, hoja.bottom()), uno, _fase(t, 0.32, 0.5)) if t < 0.56 else _ir(uno, dos, _fase(t, 0.58, 0.72))
        _cursor(p, cursor)

    def demo_islas(self, p, c, t):
        _pantallita(p, QPointF(c.center().x(), c.top() + 34), 52)
        ancho = 60 + 38 * suave(_fase(t, 0.35, 0.6)) - 38 * suave(_fase(t, 0.8, 0.95))
        for lado, nombre in ((-1, "♪ Música"), (1, "17° Hoy")):
            isla = QRectF(c.center().x() + lado * 44 - (ancho if lado < 0 else 0), c.top() + 22, ancho, 26)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(36, 38, 46))
            p.drawRoundedRect(isla, 13, 13)
            p.setPen(QColor(230, 234, 242))
            p.setFont(QFont(FUENTE_UI, 8))
            p.drawText(isla, Qt.AlignCenter, nombre)
        _cursor(p, _ir(QPointF(c.right() - 30, c.bottom() - 20), QPointF(c.center().x() + 80, c.top() + 36), _fase(t, 0.0, 0.3)))
        p.setPen(QColor(150, 156, 170))
        p.setFont(QFont(FUENTE_UI, 8))
        p.drawText(QRectF(c.left(), c.bottom() - 40, c.width(), 18), Qt.AlignCenter, "Poco · Normal · Mucho")

    def demo_ia(self, p, c, t):
        lateral = QRectF(c.left() + 10, c.top() + 10, 70, c.height() - 20)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 10))
        p.drawRoundedRect(lateral, 8, 8)
        for i in range(4):
            p.setBrush(QColor(255, 255, 255, 30 if i else 60))
            p.drawRoundedRect(QRectF(lateral.left() + 8, lateral.top() + 10 + i * 18, 54, 9), 4, 4)
        escrito = "¿Qué es una API?"[:int(len("¿Qué es una API?") * _fase(t, 0.05, 0.35))]
        burbuja = QRectF(c.right() - 150, c.top() + 18, 136, 26)
        if escrito:
            p.setBrush(QColor(COLOR_LUZ))
            p.drawRoundedRect(burbuja, 12, 12)
            p.setPen(QColor(20, 20, 24))
            p.setFont(QFont(FUENTE_UI, 8))
            p.drawText(burbuja, Qt.AlignCenter, escrito)
        respuesta = _fase(t, 0.45, 0.8)
        if respuesta > 0:
            p.setPen(Qt.NoPen)
            for i in range(3):
                largo = (150 - i * 30) * respuesta
                p.setBrush(QColor(255, 255, 255, 40))
                p.drawRoundedRect(QRectF(c.left() + 94, c.top() + 60 + i * 16, largo, 8), 4, 4)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 18))
        p.drawRoundedRect(QRectF(c.left() + 90, c.bottom() - 36, c.width() - 104, 24), 12, 12)

    def demo_ayuda(self, p, c, t):
        boton = QRectF(c.right() - 60, c.top() + 18, 24, 24)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 34 if t > 0.3 else 0))      # se aclara cuando llega el mouse
        p.drawEllipse(boton)
        p.setPen(QColor(230, 234, 242) if t > 0.3 else QColor(255, 255, 255, 120))
        p.setFont(QFont(FUENTE_UI, 10, QFont.Bold))
        p.drawText(boton, Qt.AlignCenter, "?")
        p.setPen(QColor(255, 255, 255, 120))
        p.drawText(QRectF(c.right() - 34, c.top() + 18, 24, 24), Qt.AlignCenter, "✕")
        llega = _fase(t, 0.05, 0.35)
        _cursor(p, _ir(QPointF(c.left() + 40, c.bottom() - 30), boton.center(), llega))
        abre = _fase(t, 0.4, 0.55)
        if abre > 0:
            ventana = QRectF(c.left() + 26, c.top() + 56, (c.width() - 70) * abre, 86 * abre)
            p.setPen(QPen(QColor(255, 255, 255, 40), 1))
            p.setBrush(QColor(30, 32, 40))
            p.drawRoundedRect(ventana, 10, 10)
            if abre >= 1:
                p.setPen(QColor(230, 234, 242))
                p.setFont(QFont(FUENTE_UI, 8))
                p.drawText(ventana.adjusted(10, 6, -10, -6), Qt.AlignLeft | Qt.TextWordWrap,
                           "Un ejemplo de cómo funciona.")

class GloboAyuda(QWidget):
    """Lo que sale al pasar el mouse por el botón rojo: título, demo animada y dos líneas de texto."""

    def __init__(self):
        super().__init__(None, Qt.ToolTip | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        caja = QVBoxLayout(self)
        caja.setContentsMargins(14, 12, 14, 14)
        caja.setSpacing(8)
        self.titulo = QLabel()
        self.titulo.setStyleSheet(f"color: white; font: bold 11pt '{FUENTE_UI}';")
        caja.addWidget(self.titulo)
        self.demo = Demo("pdf")
        caja.addWidget(self.demo)
        self.texto = QLabel()
        self.texto.setWordWrap(True)
        self.texto.setFixedWidth(300)
        self.texto.setStyleSheet(f"color: #c3cad8; font: 9pt '{FUENTE_UI}';")
        caja.addWidget(self.texto)
        pie = QLabel("Tócalo para abrir el Manual")
        pie.setStyleSheet(f"color: #8b93a5; font: 8pt '{FUENTE_UI}';")
        caja.addWidget(pie)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(255, 255, 255, 30), 1))
        p.setBrush(QColor(22, 24, 30, 248))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 16, 16)
        p.end()

    def mostrar(self, tipo, punto_global):
        titulo, texto = TEXTOS_AYUDA.get(tipo, TEXTOS_AYUDA["ayuda"])
        self.titulo.setText(titulo)
        self.texto.setText(texto)
        self.demo.cambiar(tipo)
        self.adjustSize()
        pantalla = QGuiApplication.screenAt(punto_global) or QGuiApplication.primaryScreen()
        area = pantalla.availableGeometry()
        x = int(limitar(punto_global.x() - self.width() / 2, area.left() + 8, area.right() - self.width() - 8))
        y = int(limitar(punto_global.y() + 16, area.top() + 8, area.bottom() - self.height() - 8))
        self.move(x, y)
        self.show()
        self.raise_()
