"""Ayuda de Brooh: demos animadas (como un GIF hecho con dibujo), el botón rojo «? Ayuda» de cada
pantalla y el recorrido de bienvenida (se puede saltar y se repite desde el Manual).

Las demos se dibujan con QPainter: no pesan nada y se ven nítidas en cualquier pantalla.
"""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from dibujos import pintar_ojos
from PySide6.QtWidgets import QLabel, QHBoxLayout, QPushButton

ROJO_AYUDA = QColor(229, 72, 77)

# Qué explica cada demo: (título, texto). La clave es la pantalla de Brooh.
TEXTOS_AYUDA = {
    "despertar": ("Despierta a Brooh", "Pasa el mouse por encima de Brooh (arriba, al centro). Se despierta y te muestra su barra."),
    "islas": ("Las islas", "A los lados de Brooh: música, Hoy (hora y clima), Rendimiento y Enfoque. Pasa el mouse para "
                           "cambiar su tamaño."),
    "pdf": ("Herramientas PDF", "Arrastra archivos sobre Brooh. Word, fotos o Excel se convierten a PDF; si sueltas varios "
                                "PDF, ahí mismo eliges unirlos."),
    "enfoque": ("Modo enfoque", "Elige cuántos minutos y empieza. Brooh cuida que no te distraigas y te avisa al terminar."),
    "captura": ("Captura inteligente", "Recorta cualquier parte de la pantalla: copia el texto, tradúcelo, guárdalo o "
                                       "llévalo a PDF."),
    "tareas": ("Tareas", "Anota lo que tienes que hacer y márcalo al terminar. Brooh te recuerda lo de hoy."),
    "ia": ("Brooh IA", f"Tu asistente: escríbele o háblale ({ATAJO_IA}). Tus charlas recientes quedan a la izquierda."),
    "maestro": ("Maestro Brooh", "Aprende inglés jugando: misiones, vidas, XP y un jefe final. Ábrelo desde Brooh IA o "
                                 "diciendo «quiero aprender inglés»."),
    "ayuda": ("¿Dudas? Botón rojo", "En cada pantalla hay un botón rojo «? Ayuda». Pasa el mouse y ves cómo funciona."),
    "opciones": ("Ajustes", "Todo lo de Brooh en un lugar: estilo, islas, privacidad, versiones nuevas y más."),
    "islas_ajustes": ("Islas", "Enciende o apaga cada isla y elige cuánto muestra."),
}
PANTALLA_A_DEMO = {"pdf": "pdf", "enfoque": "enfoque", "captura": "captura", "tareas": "tareas",
                   "islas": "islas", "opciones": "opciones"}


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


def _mando(p, centro, ancho, ojos=1.0, feliz=False):
    """Un Brooh chiquito (cuerpo de mando + ojos) para las demos."""
    w, h = ancho, ancho * 0.62
    x, y = centro.x() - w / 2, centro.y() - h / 2
    cuerpo = QPainterPath()
    cuerpo.moveTo(x + w * 0.2, y)
    cuerpo.lineTo(x + w * 0.8, y)
    cuerpo.quadTo(x + w * 0.93, y, x + w * 0.95, y + h * 0.25)
    cuerpo.lineTo(x + w, y + h * 0.8)
    cuerpo.quadTo(x + w, y + h, x + w * 0.85, y + h)
    cuerpo.quadTo(x + w * 0.74, y + h, x + w * 0.68, y + h * 0.8)
    cuerpo.lineTo(x + w * 0.32, y + h * 0.8)
    cuerpo.quadTo(x + w * 0.26, y + h, x + w * 0.15, y + h)
    cuerpo.quadTo(x, y + h, x, y + h * 0.8)
    cuerpo.lineTo(x + w * 0.05, y + h * 0.25)
    cuerpo.quadTo(x + w * 0.07, y, x + w * 0.2, y)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(46, 48, 57))
    p.drawPath(cuerpo)
    pintar_ojos(p, QPointF(centro.x(), centro.y() - h * 0.08), w * 0.13, w * 0.17, ojos, (0, 0), feliz=feliz)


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
        caja = QRectF(self.rect()).adjusted(1, 1, -1, -1)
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
        _mando(p, QPointF(c.center().x(), c.top() + 30 + 20 * abierto), 54 + 30 * abierto, ojos=0.1 + 0.9 * abierto)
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
            p.setPen(QColor(229, 72, 77) if bloqueado else QColor(200, 205, 215))
            p.setFont(QFont(FUENTE_UI, 9, QFont.Bold if bloqueado else QFont.Normal))
            p.drawText(fila.adjusted(10, 0, -8, 0), Qt.AlignVCenter | Qt.AlignLeft, nombre)
            if bloqueado:
                p.drawText(fila.adjusted(10, 0, -10, 0), Qt.AlignVCenter | Qt.AlignRight, "bloqueado")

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

    def demo_tareas(self, p, c, t):
        tareas = ["Tarea de redes", "Estudiar inglés", "Proyecto final"]
        for i, nombre in enumerate(tareas):
            fila = QRectF(c.left() + 30, c.top() + 26 + i * 40, c.width() - 60, 30)
            hecha = t > 0.3 + i * 0.22
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 14))
            p.drawRoundedRect(fila, 9, 9)
            marca = QRectF(fila.left() + 10, fila.center().y() - 8, 16, 16)
            p.setPen(QPen(QColor(COLOR_LUZ), 1.6))
            p.setBrush(QColor(COLOR_LUZ) if hecha else Qt.NoBrush)
            p.drawRoundedRect(marca, 5, 5)
            if hecha:
                p.setPen(QPen(QColor(20, 20, 24), 2))
                p.drawPolyline(QPolygonF([QPointF(marca.left() + 3.5, marca.center().y()), QPointF(marca.left() + 7, marca.bottom() - 4),
                                          QPointF(marca.right() - 3, marca.top() + 4)]))
            fuente = QFont(FUENTE_UI, 9)
            fuente.setStrikeOut(hecha)
            p.setFont(fuente)
            p.setPen(QColor(140, 146, 160) if hecha else QColor(230, 234, 242))
            p.drawText(fila.adjusted(36, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, nombre)

    def demo_islas(self, p, c, t):
        _mando(p, QPointF(c.center().x(), c.top() + 34), 52)
        ancho = 60 + 50 * suave(_fase(t, 0.35, 0.6)) - 50 * suave(_fase(t, 0.8, 0.95))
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

    def demo_maestro(self, p, c, t):
        _mando(p, QPointF(c.left() + 56, c.center().y()), 70, feliz=t > 0.55)
        letras = [("A", QColor(139, 255, 106)), ("B", QColor(255, 90, 110)), ("X", QColor(77, 163, 255)), ("Y", QColor(255, 207, 90))]
        for i, (letra, color) in enumerate(letras):
            boton = QRectF(c.left() + 116 + (i % 2) * 88, c.top() + 46 + (i // 2) * 40, 80, 30)
            elegido = letra == "A" and t > 0.45
            p.setPen(QPen(color if elegido else QColor(255, 255, 255, 40), 2))
            p.setBrush(QColor(18, 41, 26) if elegido else QColor(255, 255, 255, 10))
            p.drawRoundedRect(boton, 9, 9)
            p.setPen(color)
            p.setFont(QFont(FUENTE_UI, 10, QFont.Bold))
            p.drawText(boton, Qt.AlignCenter, letra)
        p.setPen(QColor(139, 255, 106))
        p.setFont(QFont(FUENTE_UI, 9, QFont.Bold))
        p.drawText(QRectF(c.left() + 110, c.top() + 14, 180, 20), Qt.AlignCenter,
                   "¡CORRECTO! +50 XP" if t > 0.5 else "¿Cuál es la regla?")
        p.setPen(QColor(255, 79, 109))
        p.drawText(QRectF(c.left() + 110, c.bottom() - 30, 180, 20), Qt.AlignCenter, "♥♥♥  COMBO ×2" if t > 0.5 else "♥♥♥")

    def demo_ayuda(self, p, c, t):
        boton = QRectF(c.right() - 110, c.top() + 18, 84, 26)
        p.setPen(Qt.NoPen)
        p.setBrush(ROJO_AYUDA)
        p.drawRoundedRect(boton, 13, 13)
        p.setPen(QColor(255, 255, 255))
        p.setFont(QFont(FUENTE_UI, 9, QFont.Bold))
        p.drawText(boton, Qt.AlignCenter, "?  Ayuda")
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
                           "Aquí ves una demo de cómo funciona cada cosa.")

    def demo_opciones(self, p, c, t):
        for i, nombre in enumerate(["Iniciar con tu computadora", "Brooh habla", "Avisos de versiones"]):
            fila = QRectF(c.left() + 22, c.top() + 24 + i * 40, c.width() - 44, 30)
            encendido = (i != 1) or t > 0.5
            p.setPen(QColor(230, 234, 242))
            p.setFont(QFont(FUENTE_UI, 9))
            p.drawText(fila, Qt.AlignVCenter | Qt.AlignLeft, nombre)
            interruptor = QRectF(fila.right() - 40, fila.center().y() - 10, 40, 20)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(COLOR_LUZ) if encendido else QColor(70, 74, 86))
            p.drawRoundedRect(interruptor, 10, 10)
            p.setBrush(QColor(255, 255, 255))
            p.drawEllipse(QPointF(interruptor.right() - 10 if encendido else interruptor.left() + 10, interruptor.center().y()), 7, 7)

    demo_islas_ajustes = demo_opciones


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
        pie = QLabel("Clic en el botón: abre el Manual en esta página")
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


# El recorrido: (demo, título y texto salen de TEXTOS_AYUDA)
PASOS_RECORRIDO = ["despertar", "islas", "pdf", "captura", "enfoque", "ia", "maestro", "ayuda"]


class Recorrido(QWidget):
    """El recorrido de bienvenida: una tarjeta por función, con su demo animada. Se puede saltar."""
    terminado = Signal()

    def __init__(self):
        super().__init__(None, Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Recorrido por Brooh")
        self.indice = 0
        caja = QVBoxLayout(self)
        caja.setContentsMargins(26, 22, 26, 22)
        caja.setSpacing(12)
        self.paso = QLabel()
        self.paso.setStyleSheet(f"color: {QColor(COLOR_LUZ).name()}; font: bold 9pt '{FUENTE_UI}';")
        caja.addWidget(self.paso)
        self.titulo = QLabel()
        self.titulo.setStyleSheet(f"color: white; font: bold 17pt '{FUENTE_UI}';")
        caja.addWidget(self.titulo)
        self.demo = Demo("despertar", 420, 220)
        caja.addWidget(self.demo, 0, Qt.AlignHCenter)
        self.texto = QLabel()
        self.texto.setWordWrap(True)
        self.texto.setMinimumHeight(44)
        self.texto.setStyleSheet(f"color: #c3cad8; font: 11pt '{FUENTE_UI}';")
        caja.addWidget(self.texto)
        fila = QHBoxLayout()
        estilo = (f"QPushButton {{ color: #e8ecf6; background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.12);"
                  f" border-radius: 12px; padding: 9px 16px; font: 10pt '{FUENTE_UI}'; }}"
                  f"QPushButton:hover {{ border-color: {QColor(COLOR_LUZ).name()}; }}")
        self.saltar = QPushButton("Saltar recorrido")
        self.saltar.setStyleSheet(estilo)
        self.saltar.clicked.connect(self.cerrar)
        fila.addWidget(self.saltar)
        fila.addStretch(1)
        self.atras = QPushButton("‹ Atrás")
        self.atras.setStyleSheet(estilo)
        self.atras.clicked.connect(lambda: self.ir(self.indice - 1))
        fila.addWidget(self.atras)
        self.siguiente = QPushButton("Siguiente ›")
        self.siguiente.setStyleSheet(estilo.replace("rgba(255,255,255,0.06)", QColor(COLOR_LUZ).name()).replace(
            "color: #e8ecf6", "color: #0b0d12; font-weight: bold"))
        self.siguiente.clicked.connect(lambda: self.ir(self.indice + 1))
        fila.addWidget(self.siguiente)
        caja.addLayout(fila)
        self.setFixedWidth(500)
        self.ir(0)

    def ir(self, indice):
        if indice >= len(PASOS_RECORRIDO):
            self.cerrar()
            return
        self.indice = max(0, indice)
        tipo = PASOS_RECORRIDO[self.indice]
        titulo, texto = TEXTOS_AYUDA[tipo]
        self.paso.setText(f"RECORRIDO · {self.indice + 1} DE {len(PASOS_RECORRIDO)}")
        self.titulo.setText(titulo)
        self.texto.setText(texto)
        self.demo.cambiar(tipo)
        self.atras.setVisible(self.indice > 0)
        self.siguiente.setText("¡Listo!" if self.indice == len(PASOS_RECORRIDO) - 1 else "Siguiente ›")

    def mostrar(self):
        self.adjustSize()
        area = QGuiApplication.primaryScreen().availableGeometry()
        self.move(area.center().x() - self.width() // 2, area.center().y() - self.height() // 2)
        self.show()
        self.raise_()
        self.activateWindow()

    def cerrar(self):
        self.close()
        self.terminado.emit()

    def keyPressEvent(self, evento):
        if evento.key() == Qt.Key_Escape:
            self.cerrar()
        elif evento.key() in (Qt.Key_Right, Qt.Key_Return, Qt.Key_Enter):
            self.ir(self.indice + 1)
        elif evento.key() == Qt.Key_Left:
            self.ir(self.indice - 1)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(255, 255, 255, 30), 1))
        p.setBrush(QColor(18, 20, 26, 250))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 22, 22)
        p.end()
