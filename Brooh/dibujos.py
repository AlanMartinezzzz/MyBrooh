"""Sección 6b: dibujos compartidos (íconos, ojos de Brooh, vidrio).
(Parte de Brooh: antes vivía en main.py; ver docs/arquitectura.md.)"""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from sistema import *
from config import *
from herramientas_pdf import *
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema


# ------------------------------------------------------------------
#  6b. DIBUJOS COMPARTIDOS (los usan Brooh y la ventanilla)
# ------------------------------------------------------------------
def acento_de_luz(luz):
    """El color del modo enfoque: en Estándar cambia con la hora; en los demás estilos es el color del estilo."""
    return QColor(luz[8]) if ESTILO_ACTUAL == "estandar" else QColor(COLOR_LUZ)


def dibujar_simbolo(pintor, nombre, centro, radio, color):
    """Símbolos de control dibujados con formas (se ven iguales en Windows y Mac, sin depender de la fuente)."""
    t = radio * 0.42                                  # tamaño del símbolo dentro del botón
    pintor.save()
    pintor.setPen(Qt.NoPen)
    pintor.setBrush(color)
    x, y = centro.x(), centro.y()

    def triangulo(punta_x, direccion, alto):
        pintor.drawPolygon(QPolygonF([QPointF(punta_x, y), QPointF(punta_x - direccion * alto * 1.05, y - alto),
                                      QPointF(punta_x - direccion * alto * 1.05, y + alto)]))
    if nombre == "play":
        triangulo(x + t * 0.95, 1, t)
    elif nombre == "pause":
        ancho = t * 0.42
        for dx in (-t * 0.5, t * 0.5):
            pintor.drawRoundedRect(QRectF(x + dx - ancho / 2, y - t, ancho, 2 * t), ancho / 2.5, ancho / 2.5)
    elif nombre == "stop":
        pintor.drawRoundedRect(QRectF(x - t * 0.8, y - t * 0.8, t * 1.6, t * 1.6), t * 0.3, t * 0.3)
    elif nombre in ("prev", "next"):
        d = 1 if nombre == "next" else -1
        alto = t * 0.8
        triangulo(x + d * t * 0.15, d, alto)
        triangulo(x + d * (t * 0.15 + alto), d, alto)
        pintor.drawRoundedRect(QRectF(x + d * (t * 0.15 + alto) - (0 if d > 0 else t * 0.28), y - alto, t * 0.28, 2 * alto), 1, 1)
    elif nombre in ("menos", "mas"):
        grosor = max(1.6, t * 0.34)
        pintor.drawRoundedRect(QRectF(x - t, y - grosor / 2, 2 * t, grosor), grosor / 2, grosor / 2)
        if nombre == "mas":
            pintor.drawRoundedRect(QRectF(x - grosor / 2, y - t, grosor, 2 * t), grosor / 2, grosor / 2)
    pintor.restore()


def pintar_icono(pintor, tipo, centro, tamano, color):
    """Íconos de línea simples. 'tamano' = 1 es el tamaño normal de la barra."""
    rect = QRectF(centro.x() - 10 * tamano, centro.y() - 10 * tamano, 20 * tamano, 20 * tamano)
    pintor.save()                                     # algunos íconos dejan el pincel sin color: lo de después no se veía
    dibujo_guardado(pintor, ("icono", tipo, round(tamano, 3), QColor(color).rgba()), rect, 4,
                    lambda p: _pintar_icono(p, tipo, centro, tamano, color))
    pintor.restore()


def _pintar_icono(pintor, tipo, centro, tamano, color):
    lapiz = QPen(color, 1.6)
    lapiz.setCapStyle(Qt.RoundCap)
    lapiz.setJoinStyle(Qt.RoundJoin)
    pintor.setPen(lapiz)
    pintor.setBrush(Qt.NoBrush)
    P = lambda x, y: QPointF(centro.x() + x * tamano, centro.y() + y * tamano)
    if tipo == "doc":
        hoja = QPainterPath(P(-5.5, -7.5))
        hoja.lineTo(P(2, -7.5))
        hoja.lineTo(P(5.5, -4))
        hoja.lineTo(P(5.5, 7.5))
        hoja.lineTo(P(-5.5, 7.5))
        hoja.closeSubpath()
        pintor.drawPath(hoja)
        pintor.drawLine(P(2, -7.5), P(2, -4))
        pintor.drawLine(P(2, -4), P(5.5, -4))
        for y in (0, 3.5):
            pintor.drawLine(P(-2.8, y), P(2.8, y))
    elif tipo == "bell":
        ruta = QPainterPath(P(-6, 3.5))
        ruta.lineTo(P(-6, -0.5))
        ruta.arcTo(QRectF(P(-6, -6.5), P(6, 5.5)), 180, -180)
        ruta.lineTo(P(6, 3.5))
        pintor.drawPath(ruta)
        pintor.drawLine(P(-7.5, 3.5), P(7.5, 3.5))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color)
        pintor.drawEllipse(P(0, 6.3), 1.4 * tamano, 1.4 * tamano)
    elif tipo in ("chincheta", "chincheta_suelta"):
        suelta = tipo == "chincheta_suelta"
        if suelta:                                    # suelta: inclinada y hueca, como sacada del corcho
            pintor.translate(centro)
            pintor.rotate(35)
            pintor.translate(-centro)
        pintor.drawLine(P(0, 1.5), P(0, 8))           # la aguja
        cuerpo = QPainterPath(P(-2.6, -4.5))
        cuerpo.lineTo(P(2.6, -4.5))
        cuerpo.lineTo(P(4.8, 1.5))
        cuerpo.lineTo(P(-4.8, 1.5))
        cuerpo.closeSubpath()
        cuerpo.addRoundedRect(QRectF(P(-4.2, -8), P(4.2, -4.5)), 1.4 * tamano, 1.4 * tamano)
        pintor.setBrush(Qt.NoBrush if suelta else color)
        pintor.drawPath(cuerpo.simplified())
    elif tipo == "check":
        pintor.drawEllipse(centro, 7 * tamano, 7 * tamano)
        ruta = QPainterPath(P(-3.2, 0.2))
        ruta.lineTo(P(-1, 2.6))
        ruta.lineTo(P(3.4, -2.4))
        pintor.drawPath(ruta)
    elif tipo == "tijera":                                  # ✂ dos aros y dos hojas que se cruzan
        pintor.drawEllipse(P(-4, 4.5), 2.6 * tamano, 2.6 * tamano)
        pintor.drawEllipse(P(4, 4.5), 2.6 * tamano, 2.6 * tamano)
        pintor.drawLine(P(-2.3, 2.5), P(5, -7))
        pintor.drawLine(P(2.3, 2.5), P(-5, -7))
    elif tipo == "chat":
        pintor.drawRoundedRect(QRectF(P(-7, -5.5), P(7, 4)), 3.5 * tamano, 3.5 * tamano)
        ruta = QPainterPath(P(-3, 4))
        ruta.lineTo(P(-4.5, 7.5))
        ruta.lineTo(P(1, 4))
        pintor.drawPath(ruta)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color)
        for dx in (-3, 0, 3):
            pintor.drawEllipse(P(dx, -0.8), 1.0 * tamano, 1.0 * tamano)
    elif tipo == "gear":
        pintor.drawEllipse(centro, 5 * tamano, 5 * tamano)
        for k in range(8):
            angulo = k * math.pi / 4
            pintor.drawLine(P(5 * math.cos(angulo), 5 * math.sin(angulo)),
                            P(7.5 * math.cos(angulo), 7.5 * math.sin(angulo)))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color)
        pintor.drawEllipse(centro, 1.6 * tamano, 1.6 * tamano)
    elif tipo == "cuadricula":                              # cuatro cuadritos: todas las herramientas
        for x, y in ((-3.6, -3.6), (3.6, -3.6), (-3.6, 3.6), (3.6, 3.6)):
            pintor.drawRoundedRect(QRectF(P(x - 2.6, y - 2.6), P(x + 2.6, y + 2.6)), 1.3 * tamano, 1.3 * tamano)
    elif tipo == "micro":                                   # un micrófono: hablarle
        pintor.drawRoundedRect(QRectF(P(-2.8, -7), P(2.8, 2)), 2.8 * tamano, 2.8 * tamano)
        pintor.drawArc(QRectF(P(-5.5, -4), P(5.5, 5)), 200 * 16, 140 * 16)
        pintor.drawLine(P(0, 5), P(0, 7.5))
    elif tipo == "power":
        pintor.drawArc(QRectF(P(-6, -6), P(6, 6)), 120 * 16, 300 * 16)   # círculo abierto arriba
        pintor.drawLine(P(0, -8), P(0, -1))
    elif tipo == "folder":
        ruta = QPainterPath(P(-6, -4.5))
        ruta.lineTo(P(-2, -4.5))
        ruta.lineTo(P(-0.5, -3))
        ruta.lineTo(P(6, -3))
        ruta.lineTo(P(6, 4.5))
        ruta.lineTo(P(-6, 4.5))
        ruta.closeSubpath()
        pintor.drawPath(ruta)
    elif tipo == "celular":                                 # un celular con una flechita que baja: lo que manda llega aquí
        pintor.drawRoundedRect(QRectF(P(-4.5, -7), P(4.5, 7)), 1.8 * tamano, 1.8 * tamano)
        pintor.drawLine(P(-1.2, 5), P(1.2, 5))
        pintor.drawLine(P(0, -3.5), P(0, 1.5))
        pintor.drawPolyline(QPolygonF([P(-2, -0.4), P(0, 1.6), P(2, -0.4)]))
    elif tipo == "libreta":                                 # un cuaderno con su lomo y dos renglones
        pintor.drawRoundedRect(QRectF(P(-5.5, -7), P(6, 7)), 1.8 * tamano, 1.8 * tamano)
        pintor.drawLine(P(-2.2, -7), P(-2.2, 7))
        for y in (-3, 0.5):
            pintor.drawLine(P(0.8, y), P(3.4, y))
    elif tipo == "calendario":                              # una hoja del mes con sus anillas y un día marcado
        pintor.drawRoundedRect(QRectF(P(-6.5, -5.5), P(6.5, 6.5)), 1.8 * tamano, 1.8 * tamano)
        pintor.drawLine(P(-6.5, -2), P(6.5, -2))
        for x in (-3, 3):
            pintor.drawLine(P(x, -7.5), P(x, -4.5))
        pintor.drawEllipse(P(2.8, 2.6), 0.7 * tamano, 0.7 * tamano)
    elif tipo == "sobre":
        pintor.drawRoundedRect(QRectF(P(-6.5, -4.8), P(6.5, 4.8)), 1.5, 1.5)
        pintor.drawPolyline([P(-6, -3.8), P(0, 1), P(6, -3.8)])
    elif tipo == "letra":                                   # una T: escribir
        pintor.drawPolyline(QPolygonF([P(-5.5, -3.5), P(-5.5, -6), P(5.5, -6), P(5.5, -3.5)]))
        pintor.drawLine(P(0, -6), P(0, 6.5))
        pintor.drawLine(P(-2.5, 6.5), P(2.5, 6.5))
    elif tipo == "pluma":                                   # la punta de una pluma fuente
        pintor.drawPolygon(QPolygonF([P(-7, 7), P(-4.5, -1.5), P(1, -5), P(5, -1), P(1.5, 4.5)]))
        pintor.drawLine(P(-7, 7), P(-1.5, 1.5))
        pintor.drawPolyline(QPolygonF([P(1, -5), P(3.5, -7.5), P(7.5, -3.5), P(5, -1)]))
    elif tipo == "marcador":                                # la punta cortada y la raya que deja
        pintor.drawPolygon(QPolygonF([P(-3.5, 1), P(3.5, -7), P(7, -3.5), P(0, 4)]))
        pintor.drawPolyline(QPolygonF([P(-3.5, 1), P(-4.5, 4.5), P(-3.5, 5), P(0, 4)]))
        pintor.drawLine(P(-7, 8), P(6, 8))
    elif tipo == "goma":
        pintor.drawPolygon(QPolygonF([P(-7, 1.5), P(1.5, -7), P(7, -1.5), P(-0.5, 6), P(-3, 6)]))
        pintor.drawLine(P(-2.8, -2.7), P(2.8, 2.8))
        pintor.drawLine(P(-0.5, 6), P(7, 6))
    elif tipo == "lazo":
        puntos = QPen(pintor.pen())
        puntos.setDashPattern([1.6, 2.2])
        pintor.setPen(puntos)
        pintor.drawEllipse(P(0, -1.8), 7 * tamano, 4.6 * tamano)
        pintor.setPen(lapiz)
        cuerda = QPainterPath(P(-3.5, 2.5))
        cuerda.cubicTo(P(-6, 4), P(-3, 5.5), P(-5, 8))
        pintor.drawPath(cuerda)
    elif tipo in ("deshacer", "rehacer"):                   # la flecha que regresa, y su espejo
        d = 1 if tipo == "deshacer" else -1
        pintor.drawPolyline(QPolygonF([P(-2.5 * d, -6.5), P(-6 * d, -3), P(-2.5 * d, 0.5)]))
        vuelta = QPainterPath(P(-6 * d, -3))
        vuelta.lineTo(P(2 * d, -3))
        vuelta.cubicTo(P(8 * d, -3), P(8 * d, 5.5), P(2 * d, 5.5))
        vuelta.lineTo(P(-2 * d, 5.5))
        pintor.drawPath(vuelta)
    elif tipo == "panel":                                   # una ventana con su lista a un lado
        pintor.drawRoundedRect(QRectF(P(-7, -6), P(7, 6)), 2.5 * tamano, 2.5 * tamano)
        pintor.drawLine(P(-2.2, -6), P(-2.2, 6))
    elif tipo == "dividir":
        pintor.drawRoundedRect(QRectF(P(-6.5, -5.5), P(-1, 5.5)), 1, 1)
        pintor.drawRoundedRect(QRectF(P(1, -5.5), P(6.5, 5.5)), 1, 1)
    elif tipo == "imagen":
        pintor.drawRoundedRect(QRectF(P(-6.5, -5), P(6.5, 5)), 1.5, 1.5)
        montana = QPainterPath(P(-5, 3.5))
        montana.lineTo(P(-1.5, -0.5))
        montana.lineTo(P(1, 2))
        montana.lineTo(P(2.5, 0.5))
        montana.lineTo(P(5, 3.5))
        pintor.drawPath(montana)
    elif tipo == "candado":
        pintor.drawRoundedRect(QRectF(P(-5, -1), P(5, 6)), 1.5, 1.5)
        pintor.drawArc(QRectF(P(-3.2, -6.5), P(3.2, 3)), 0, 180 * 16)
    elif tipo == "basura":
        pintor.drawLine(P(-6.5, -4.5), P(6.5, -4.5))
        pintor.drawPolyline([P(-2, -4.5), P(-2, -7), P(2, -7), P(2, -4.5)])
        pintor.drawPolyline([P(-4.8, -4.5), P(-4, 7), P(4, 7), P(4.8, -4.5)])
        pintor.drawLine(P(-1.5, -1.5), P(-1.3, 4))
        pintor.drawLine(P(1.5, -1.5), P(1.3, 4))
    elif tipo == "ordenar":
        pintor.drawLine(P(-3.5, 7), P(-3.5, -7))
        pintor.drawPolyline([P(-6.5, -4), P(-3.5, -7), P(-0.5, -4)])
        pintor.drawLine(P(3.5, -7), P(3.5, 7))
        pintor.drawPolyline([P(0.5, 4), P(3.5, 7), P(6.5, 4)])
    elif tipo == "ligero":
        pintor.drawLine(P(0, -8), P(0, -2.5))
        pintor.drawPolyline([P(-3, -5.5), P(0, -2.5), P(3, -5.5)])
        pintor.drawLine(P(0, 8), P(0, 2.5))
        pintor.drawPolyline([P(-3, 5.5), P(0, 2.5), P(3, 5.5)])
        pintor.drawLine(P(-7, 0), P(7, 0))
    elif tipo in ("ojo", "ojo_no"):
        forma = QPainterPath(P(-7.5, 0))
        forma.quadTo(P(0, -7), P(7.5, 0))
        forma.quadTo(P(0, 7), P(-7.5, 0))
        pintor.drawPath(forma)
        pintor.drawEllipse(P(0, 0), 2.4 * tamano, 2.4 * tamano)
        if tipo == "ojo_no":
            pintor.drawLine(P(-6, 6), P(6, -6))
    elif tipo == "reloj":
        pintor.drawEllipse(P(0, 1), 6.5 * tamano, 6.5 * tamano)
        pintor.drawLine(P(0, 1), P(0, -2.5))
        pintor.drawLine(P(0, 1), P(2.8, 2.6))
        pintor.drawLine(P(-2, -7.5), P(2, -7.5))
    elif tipo == "firma":
        trazo = QPainterPath(P(-7.5, 3))
        trazo.cubicTo(P(-5, -7), P(-2.5, 6), P(0, 0))
        trazo.cubicTo(P(2, -5), P(4, 5), P(7.5, -2.5))
        pintor.drawPath(trazo)
        pintor.drawLine(P(-7.5, 7), P(7.5, 7))
    elif tipo in ("arriba", "abajo"):
        lado = -1 if tipo == "arriba" else 1
        pintor.drawPolyline([P(-4.5, -2.2 * lado), P(0, 2.2 * lado), P(4.5, -2.2 * lado)])
    elif tipo == "nota":
        pintor.drawEllipse(P(-3, 5), 2.6 * tamano, 2.2 * tamano)
        pintor.drawPolyline([P(-0.4, 5), P(-0.4, -7), P(5, -4.5)])
    elif tipo == "luna":
        luna = QPainterPath(P(2, -7))
        luna.cubicTo(P(-11, -6), P(-8, 11), P(6.5, 4))
        luna.cubicTo(P(-1, 5), P(-3, -2), P(2, -7))
        pintor.drawPath(luna)
    elif tipo == "sol":
        pintor.drawEllipse(P(0, 0), 3.2 * tamano, 3.2 * tamano)
        for i in range(8):
            a = i * math.pi / 4
            pintor.drawLine(P(5.6 * math.cos(a), 5.6 * math.sin(a)), P(7.6 * math.cos(a), 7.6 * math.sin(a)))
    elif tipo == "pulso":
        pintor.drawPolyline([P(-8, 0), P(-4, 0), P(-1.5, -6), P(2, 6), P(4, 0), P(8, 0)])
    elif tipo == "altavoz":
        pintor.drawPolygon(QPolygonF([P(-7, -2.5), P(-4, -2.5), P(0, -6), P(0, 6), P(-4, 2.5), P(-7, 2.5)]))
        pintor.drawLine(P(3, -2.5), P(7.5, 2.5))
        pintor.drawLine(P(3, 2.5), P(7.5, -2.5))
    elif tipo == "close":
        pintor.drawLine(P(-3, -3), P(3, 3))
        pintor.drawLine(P(-3, 3), P(3, -3))
    elif tipo == "reset":
        pintor.drawArc(QRectF(P(-4.5, -4.5), P(4.5, 4.5)), 90 * 16, 270 * 16)
        pintor.drawLine(P(0, -4.5), P(2.2, -6.5))
        pintor.drawLine(P(0, -4.5), P(2.2, -2.5))


def color_entre(a, b, t):
    """Un color entre a y b (t = 0 -> a, t = 1 -> b)."""
    return QColor(int(a.red() + (b.red() - a.red()) * t), int(a.green() + (b.green() - a.green()) * t),
                  int(a.blue() + (b.blue() - a.blue()) * t), int(a.alpha() + (b.alpha() - a.alpha()) * t))


EXPRESIONES = {   # cómo cambia cada ojo: (alto del izquierdo, alto del derecho, apertura, mirada extra x, y)
    "normal": (1.0, 1.0, 1.0, 0, 0),
    "curioso": (1.12, 0.88, 1.0, 2, -1),     # llegó un archivo: un ojo más grande, mira hacia arriba
    "concentrado": (1.0, 1.0, 0.55, 0, 2),   # trabajando: ojos entrecerrados
    "sorprendido": (1.2, 1.2, 1.0, 0, -1),   # algo salió mal
    "sueno": (1.0, 1.0, 0.3, 0, 3),          # a punto de dormirse
    "preocupado": (0.92, 0.92, 0.72, 0, 2),  # hay una entrega hoy o atrasada: mira hacia abajo, inquieto
    "disfrutando": (0.8, 0.8, 1.0, 0, -1),   # suena tu canción: ojos relajados, mirando un poquito arriba
    "guino": (1.0, 0.12, 1.0, 0, 0),         # ¡listo! te guiña un ojo
    "emocionado": (1.16, 1.16, 1.0, 0, -2),  # vas a empezar algo: ojos grandes
    "enfocado": (0.9, 0.9, 0.62, 0, 1),      # tu sesión corre: concentrado contigo
}


INCLINACION = {"enfocado": 0.3, "preocupado": -0.26}   # ojos con el borde de arriba inclinado (decidido / triste)


def forma_mochi(rect, abajo_ancho=0.06, curva=2.7):
    """La forma de un ojo de Brooh: un «squircle» (entre cuadrado y círculo, como un mochi) un poquito más ancho
    abajo, para que se sienta blandito. curva: 2 = elipse; más alto = más cuadrado."""
    camino = QPainterPath()
    cx, cy, a, b = rect.center().x(), rect.center().y(), rect.width() / 2, rect.height() / 2
    puntos = 44 if rect.width() > 10 else 24
    for i in range(puntos):
        angulo = 2 * math.pi * i / puntos
        c, s = math.cos(angulo), math.sin(angulo)
        x = math.copysign(abs(c) ** (2 / curva), c)
        y = math.copysign(abs(s) ** (2 / curva), s)
        x *= 1 + abajo_ancho * y                       # y > 0 es abajo: ahí se ensancha
        punto = QPointF(cx + x * a, cy + y * b)
        camino.moveTo(punto) if i == 0 else camino.lineTo(punto)
    camino.closeSubpath()
    return camino


def curva_parpadeo(avance):
    """Qué tan abiertos están los ojos durante un parpadeo (avance de 0 a 1). Cierra rápido, se queda un
    instante cerrado y abre con un rebotito (se pasa un poquito de abierto, como gelatina)."""
    if avance < 0.36:
        return 1 - 0.94 * (avance / 0.36) ** 2         # cierra acelerando
    if avance < 0.5:
        return 0.06                                    # cerrado un instante
    q = (avance - 0.5) / 0.5                           # abre frenando y rebota
    return min(1.06, 0.06 + 1.0 * (1 - (1 - q) ** 3) + 0.1 * math.sin(q * math.pi) * q)


def parpadeo_ciclico(tiempo, periodo, duracion=0.28):
    """Para las ventanitas que parpadean «cada tanto» (ventanilla, islas): 1 casi siempre y, al final de cada
    periodo, un parpadeo suave con curva_parpadeo (en vez de saltar de abierto a cerrado)."""
    fase = tiempo % periodo
    if fase < periodo - duracion:
        return 1.0
    return curva_parpadeo((fase - (periodo - duracion)) / duracion)


def pintar_ojos(pintor, centro, ancho, alto, apertura=1.0, mirar=(0.0, 0.0), feliz=False, expresion="normal"):
    """Ojos de Brooh, estilo pantallita OLED (tipo mochi): formas lisas de un solo color, sin degradados.
    El brillo es un puntito recortado (se ve la pantalla a través), así sigue siendo de un solo color.
    Al parpadear, el ojo se aplasta hacia abajo y se ensancha un poco (squash). feliz=True -> ojos ^ ^.
    expresion: ver EXPRESIONES e INCLINACION."""
    espacio = ancho * 1.35
    alto_izquierdo, alto_derecho, apertura_extra, extra_x, extra_y = EXPRESIONES.get(expresion, EXPRESIONES["normal"])
    inclinacion = INCLINACION.get(expresion, 0.0)
    escala_mirada = ancho / 26                            # la mirada extra es proporcional al tamaño
    for lado in (-1, 1):
        x = centro.x() + lado * (espacio / 2 + ancho / 2) + mirar[0] + extra_x * escala_mirada
        y = centro.y() + mirar[1] + extra_y * escala_mirada
        if feliz or (expresion == "guino" and lado > 0):   # el ojo guiñado también es un arquito ^
            lapiz = QPen(COLOR_OJO, ancho * (0.46 if feliz else 0.36))
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.setBrush(Qt.NoBrush)
            arco = QPainterPath(QPointF(x - ancho * 0.56, y + alto * 0.16))          # ^ gordito, puntas redondas
            arco.cubicTo(QPointF(x - ancho * 0.42, y - alto * 0.34), QPointF(x + ancho * 0.42, y - alto * 0.34),
                         QPointF(x + ancho * 0.56, y + alto * 0.16))
            pintor.drawPath(arco)
            continue
        factor = apertura * apertura_extra * (alto_izquierdo if lado < 0 else alto_derecho)
        alto_ahora = max(2.0, alto * factor)
        cerrado = limitar(1 - factor)                     # 0 = abierto, 1 = cerrado
        ancho_ahora = ancho * (1 + 0.1 * cerrado * (apertura < 0.999))   # squash: al cerrarse se ensancha
        y += (alto - alto_ahora) * 0.32 * (apertura < 0.999)              # el párpado baja: el ojo se va abajo
        ojo = QRectF(x - ancho_ahora / 2, y - alto_ahora / 2, ancho_ahora, alto_ahora)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_OJO)
        if alto_ahora < ancho_ahora * 0.32:               # casi cerrado: una rayita con puntas redondas
            pintor.drawRoundedRect(ojo, alto_ahora / 2, alto_ahora / 2)
            continue
        forma = forma_mochi(ojo, curva=2.7 if alto_ahora > ancho_ahora * 0.9 else 2.3)
        if inclinacion and alto_ahora > ancho * 0.6:
            # Corta la parte de arriba con una línea inclinada (como una ceja). Positivo = el lado de adentro baja.
            baja = abs(inclinacion) * alto_ahora
            adentro_baja = (inclinacion > 0)
            izq_baja = (lado < 0) != adentro_baja             # ¿qué lado del ojo queda más abajo?
            arriba_izq = ojo.top() + (baja if izq_baja else 0)
            arriba_der = ojo.top() + (0 if izq_baja else baja)
            corte = QPainterPath()
            corte.addPolygon(QPolygonF([QPointF(ojo.left() - 2, arriba_izq), QPointF(ojo.right() + 2, arriba_der),
                                        QPointF(ojo.right() + 2, ojo.bottom() + 2), QPointF(ojo.left() - 2, ojo.bottom() + 2)]))
            forma = forma.intersected(corte)
        pintor.drawPath(forma)


def pintar_hada(pintor, punto, tiempo, opacidad=1.0):
    """La hadita de luz que distrae a Brooh: una bolita cálida con dos alitas que aletean."""
    if opacidad <= 0.01:
        return
    pintor.save()
    pintor.setOpacity(pintor.opacity() * opacidad)
    pintor.setPen(Qt.NoPen)
    aleteo = 0.3 + 0.7 * abs(math.sin(tiempo * 38))
    pintor.setBrush(QColor(255, 250, 230, 110))
    for lado in (-1, 1):
        pintor.drawEllipse(QPointF(punto.x() + lado * 4.2, punto.y() - 1.2), 3.4, 2.6 * aleteo)
    for radio, alfa in ((7.5, 30), (5, 60)):
        pintor.setBrush(QColor(255, 236, 170, alfa))
        pintor.drawEllipse(punto, radio, radio)
    pintor.setBrush(QColor(255, 246, 214))
    pintor.drawEllipse(punto, 2.6, 2.6)
    pintor.restore()


_GRANO = {}


def textura_grano(tamano=128):
    """Un cuadrito de 'grano' de vidrio (puntitos claros y oscuros casi invisibles). Se hace una vez y se repite."""
    if tamano not in _GRANO:
        imagen = QImage(tamano, tamano, QImage.Format_ARGB32)
        imagen.fill(QColor(0, 0, 0, 0))
        azar = random.Random(7)
        for _ in range(tamano * tamano // 3):
            claro = azar.random() < 0.5
            alfa = azar.randint(4, 11) if claro else azar.randint(8, 18)
            imagen.setPixelColor(azar.randrange(tamano), azar.randrange(tamano),
                                 QColor(255, 255, 255, alfa) if claro else QColor(0, 0, 0, alfa))
        _GRANO[tamano] = imagen
    return _GRANO[tamano]


def pintar_vidrio(pintor, forma, rect, tiempo, centro_luz=None):
    """La 'textura' de Brooh encima de su pantalla: grano fino, reflejo en diagonal, orillas más oscuras
    y una luz azul que respira detrás de los ojos. forma = el QPainterPath de la pantalla."""
    luz = centro_luz and (round(centro_luz.x() - rect.x(), 1), round(centro_luz.y() - rect.y(), 1))
    dibujo_guardado(pintor, ("vidrio", luz), rect, 0, lambda p: _pintar_vidrio(p, forma, rect, tiempo, centro_luz),
                    int(tiempo * 10) if luz else 0)          # solo respira la luz, y despacio
    pintar_ambiente(pintor, rect, tiempo, forma)


def _pintar_vidrio(pintor, forma, rect, tiempo, centro_luz):
    pintor.save()
    pintor.setClipPath(forma, Qt.IntersectClip)
    pintor.setPen(Qt.NoPen)
    pintor.drawTiledPixmap(rect, QPixmap.fromImage(textura_grano()))
    viñeta = QRadialGradient(rect.center(), max(rect.width(), rect.height()) * 0.62)
    viñeta.setColorAt(0.55, QColor(0, 0, 0, 0))
    viñeta.setColorAt(1, QColor(0, 0, 0, 55 if COLOR_BRILLO_OJOS is not None else 18))
    pintor.setBrush(viñeta)
    pintor.drawRect(rect)
    reflejo = QPainterPath()
    reflejo.moveTo(rect.left() + rect.width() * 0.06, rect.top())
    reflejo.lineTo(rect.left() + rect.width() * 0.30, rect.top())
    reflejo.lineTo(rect.left() + rect.width() * 0.14, rect.bottom())
    reflejo.lineTo(rect.left() - rect.width() * 0.10, rect.bottom())
    reflejo.closeSubpath()
    brillo = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    brillo.setColorAt(0, QColor(255, 255, 255, 16))
    brillo.setColorAt(1, QColor(255, 255, 255, 0))
    pintor.setBrush(brillo)
    pintor.drawPath(reflejo)
    if centro_luz is not None and COLOR_BRILLO_OJOS is not None:      # luz que respira (más fuerte, más suave...)
        respira = 0.75 + 0.25 * math.sin(tiempo * 1.6)
        luz = QRadialGradient(centro_luz, min(rect.width(), rect.height()) * 0.75)
        luz.setColorAt(0, con_transparencia(COLOR_BRILLO_OJOS, int(30 * respira)))
        luz.setColorAt(1, con_transparencia(COLOR_BRILLO_OJOS, 0))
        pintor.setBrush(luz)
        pintor.drawRect(rect)
    pintor.restore()


def _encendido(pintor, trazo, grosor, color, luz, brilla=0.0):
    """Un trazo con su resplandor detrás. La sombra lo separa del metal y de los fondos claros."""
    pintor.setBrush(Qt.NoBrush)
    pintor.setPen(QPen(QColor(0, 0, 0, 90), grosor * 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    pintor.drawPath(trazo.translated(0, grosor * 0.5))
    for ancho, fuerza in ((grosor * 3.4, 0.12 + 0.2 * brilla), (grosor * 2, 0.2 + 0.2 * brilla)):
        pintor.setPen(QPen(con_transparencia(luz, int(255 * fuerza)), ancho, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        pintor.drawPath(trazo)
    pintor.setPen(QPen(color, grosor, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    pintor.drawPath(trazo)


_ICONOS = {}


def _pegar_icono(pintor, centro, tamano, giro, clave, dibujar):
    """Un icono que flota en cada cuadro: se dibuja una vez por tamaño, con dibujar(pintor, tamano), y después solo se pega."""
    de = max(2, round(tamano * 2)) / 2                         # de medio píxel en medio píxel
    lado, fino = de * 2.4 + 8, 2 * pintor.device().devicePixelRatioF()
    llave = clave, de, fino
    foto = _ICONOS.get(llave)
    if foto is None:
        if len(_ICONOS) > 300:
            _ICONOS.clear()
        foto = _ICONOS[llave] = QPixmap(math.ceil(lado * fino), math.ceil(lado * fino))
        foto.setDevicePixelRatio(fino)
        foto.fill(Qt.transparent)
        p = QPainter(foto)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(lado / 2, lado / 2)
        dibujar(p, de)
        p.end()
    pintor.save()
    pintor.setRenderHint(QPainter.SmoothPixmapTransform)
    pintor.translate(centro)
    pintor.rotate(giro)
    pintor.scale(tamano / de, tamano / de)
    pintor.drawPixmap(QPointF(-lado / 2, -lado / 2), foto)
    pintor.restore()


def pintar_zeta(pintor, centro, tamano, giro, color, luz):
    """Una z de sueño."""
    def dibujar(p, tamano):
        m = tamano / 2
        trazo = QPainterPath(QPointF(-m * 0.86, -m))
        for x, y in ((0.86, -1), (-0.86, 1), (0.86, 1)):
            trazo.lineTo(x * m, y * m)
        _encendido(p, trazo, max(1.1, tamano * 0.2), color, luz)
    _pegar_icono(pintor, centro, tamano, giro, ("z", color.rgba(), luz.rgba()), dibujar)


def pintar_nota(pintor, centro, tamano, giro, color, brilla=0.0, doble=False):
    """Una nota de música. doble: dos corcheas unidas. brilla: con cada bajo se enciende (0 a 1)."""
    brilla = round(brilla * 6) / 6                             # en siete pasos: así se guarda
    def dibujar(p, tamano):
        m, claro = tamano / 2, mezclar_color(color, QColor(255, 255, 255), 0.35 + 0.4 * brilla)
        palos, cabezas = QPainterPath(), ((-0.75, 0.72), (0.62, 0.52)) if doble else ((-0.3, 0.72),)
        for x, y in cabezas:
            palos.moveTo((x + 0.36) * m, y * m)
            palos.lineTo((x + 0.36) * m, (y - 1.62) * m)
        if doble:                                              # la barra que las une
            for baja in (0, 0.42):
                palos.moveTo(-0.39 * m, (-0.9 + baja) * m)
                palos.lineTo(0.98 * m, (-1.1 + baja) * m)
        else:                                                  # su colita
            palos.cubicTo(QPointF(0.2 * m, -0.42 * m), QPointF(0.95 * m, -0.5 * m), QPointF(0.62 * m, 0.25 * m))
        _encendido(p, palos, max(0.9, tamano * 0.13), claro, color, brilla)
        p.setPen(Qt.NoPen)
        p.setBrush(claro)
        for x, y in cabezas:
            p.save()
            p.translate(x * m, y * m)
            p.rotate(-22)
            p.drawEllipse(QPointF(0, 0), 0.44 * m, 0.33 * m)
            p.restore()
    _pegar_icono(pintor, centro, tamano, giro, ("nota", doble, brilla, color.rgba()), dibujar)


def _azar_fijo(i, sal):
    """Un número entre 0 y 1 que siempre es el mismo para la misma mota (i): así cada una tiene su lugar y su
    ritmo, sin guardar listas. (Es el truco de 'seno grande': sin(x) * 43758 tiene decimales que parecen al azar.)"""
    x = math.sin(i * 12.9898 + sal * 78.233) * 43758.5453
    return x - math.floor(x)


def hoja(pintor, centro, largo, giro, color):
    """Una hojita de musgo (Ruinas)."""
    pintor.save()
    pintor.translate(centro)
    pintor.rotate(giro)
    camino = QPainterPath()
    camino.moveTo(-largo / 2, 0)
    camino.cubicTo(-largo * 0.25, -largo * 0.3, largo * 0.25, -largo * 0.3, largo / 2, 0)
    camino.cubicTo(largo * 0.25, largo * 0.3, -largo * 0.25, largo * 0.3, -largo / 2, 0)
    pintor.setPen(Qt.NoPen)
    pintor.setBrush(color)
    pintor.drawPath(camino)
    pintor.setPen(QPen(QColor(20, 40, 10, 110), 0.8))
    pintor.drawLine(QPointF(-largo * 0.4, 0), QPointF(largo * 0.38, 0))
    pintor.restore()


_RAYO = {}


def _rayo(color):
    """Un rayo de luz con las orillas desvanecidas. Se hace una vez por color y se estira."""
    clave = color.rgb()
    if clave not in _RAYO:
        imagen = QImage(64, 64, QImage.Format_ARGB32_Premultiplied)
        imagen.fill(Qt.transparent)
        baja, cruza = QLinearGradient(0, 0, 0, 64), QLinearGradient(0, 0, 64, 0)
        for donde, alfa in ((0, 255), (0.5, 120), (1, 0)):
            baja.setColorAt(donde, con_transparencia(color, alfa))
        for donde, alfa in ((0, 0), (0.35, 255), (0.65, 255), (1, 0)):
            cruza.setColorAt(donde, QColor(0, 0, 0, alfa))
        pincel = QPainter(imagen)
        pincel.fillRect(imagen.rect(), baja)
        pincel.setCompositionMode(QPainter.CompositionMode_DestinationIn)
        pincel.fillRect(imagen.rect(), cruza)
        pincel.end()
        _RAYO[clave] = imagen
    return _RAYO[clave]


def _rayos(pintor, rect, tiempo, color, fuerza):
    """Rayos de luz que entran por arriba, de lado, y respiran cada uno a su ritmo. Van tan despacio que 6 dibujos por
    segundo bastan: son lo más caro de una ventana grande."""
    dibujo_guardado(pintor, ("rayos", color.rgb(), fuerza), rect, 0, lambda p: _pintar_rayos(p, rect, tiempo, color, fuerza),
                    int(tiempo * 6))


def _pintar_rayos(pintor, rect, tiempo, color, fuerza):
    pintor.save()
    pintor.setClipRect(rect, Qt.IntersectClip)
    pintor.setRenderHint(QPainter.SmoothPixmapTransform)
    pintor.translate(rect.topLeft())
    pintor.shear(0.3, 0)                                       # entran inclinados
    antes = pintor.opacity()
    for i in range(3):
        x = rect.width() * (0.1 + 0.3 * i + 0.02 * math.sin(tiempo * 0.11 + i * 2))
        pintor.setOpacity(antes * fuerza * (0.55 + 0.45 * math.sin(tiempo * 0.3 + i * 1.7)))
        pintor.drawImage(QRectF(x, 0, rect.width() * (0.13 + 0.08 * _azar_fijo(i, 5)), rect.height() * 0.9), _rayo(color))
    pintor.restore()


_RATON = {"lugar": None, "caso": 0.0, "hora": 0.0, "visto": None, "movio": -9.0, "vel": QPointF(0, 0), "giro": 0.0, "pasos": []}
ESTELA = 0.45                                                   # cuántos segundos recuerda por dónde pasaste


def _al_dibujo(pintor, punto):
    """Un punto de la pantalla de tu PC en las medidas de lo que se está pintando."""
    return pintor.worldTransform().inverted()[0].map(QPointF(punto) - QPointF(pintor.device().mapToGlobal(QPoint(0, 0))))


def raton(pintor, rect, exacto=False):
    """(dónde está tu mouse en las medidas del dibujo, cuánto caso hacerle de 0 a 1). El ambiente lo sigue con calma: llega
    un poquito después que él y, si lo dejas quieto o se va, se olvida de a poco. exacto: sin esa calma, el lugar de este momento."""
    lienzo = pintor.device()
    if not isinstance(lienzo, QWidget):                         # una foto o un dibujo guardado: ahí no hay mouse
        return rect.center(), 0.0
    r, ahora = _RATON, time.monotonic()
    dt = ahora - r["hora"]
    if dt > 0.004:                                             # una vez por cuadro, aunque haya varias ventanas
        r["hora"], dt, real = ahora, min(dt, 0.1), QCursor.pos()
        paso = QPointF(real - (r["visto"] or real))
        r["vel"] += (paso / dt - r["vel"]) * (1 - math.exp(-dt * 14))
        r["giro"] = (r["giro"] + math.copysign(math.hypot(paso.x(), paso.y()), paso.x() or paso.y())) % 720
        r["pasos"] = [p for p in r["pasos"] if ahora - p[0] < ESTELA]
        if real != r["visto"] and (not r["pasos"] or ahora - r["pasos"][-1][0] > 0.015):      # con unos 30 puntos basta
            r["pasos"].append((ahora, real))
        if real != r["visto"]:
            r["visto"], r["movio"] = real, ahora
        r["lugar"] = QPointF(real) if r["lugar"] is None else r["lugar"] + (QPointF(real) - r["lugar"]) * (1 - math.exp(-dt * 9))
        meta = 1.0 if ahora - r["movio"] < 1.5 else 0.0
        r["caso"] += (meta - r["caso"]) * (1 - math.exp(-dt * (5 if meta else 1.6)))
    aqui = _al_dibujo(pintor, QCursor.pos() if exacto else r["lugar"])
    fuera = math.hypot(max(rect.left() - aqui.x(), 0, aqui.x() - rect.right()), max(rect.top() - aqui.y(), 0, aqui.y() - rect.bottom()))
    return aqui, r["caso"] * limitar(1 - fuera / 60)


def _luz_que_sigue(pintor, rect, color, alfa, tamano):
    """Una luz muy tenue que acompaña a tu mouse por dentro de la pieza."""
    aqui, caso = raton(pintor, rect, exacto=True)
    if caso > 0.02:
        luz = QRadialGradient(aqui, tamano)
        luz.setColorAt(0, con_transparencia(color, int(alfa * caso)))
        luz.setColorAt(1, con_transparencia(color, 0))
        pintor.fillRect(rect, luz)


_MOTA = {}


def _mota(halo, centro):
    """Una motita de luz ya dibujada: su centro mide 1 y su halo 5. Pegarla cuesta mucho menos que pintarla."""
    clave = halo.rgb()
    if clave not in _MOTA:
        imagen = QImage(80, 80, QImage.Format_ARGB32_Premultiplied)
        imagen.fill(Qt.transparent)
        pincel = QPainter(imagen)
        pincel.setRenderHint(QPainter.Antialiasing)
        pincel.setPen(Qt.NoPen)
        luz = QRadialGradient(QPointF(40, 40), 40)
        luz.setColorAt(0, con_transparencia(halo, 90))
        luz.setColorAt(1, con_transparencia(halo, 0))
        pincel.setBrush(luz)
        pincel.drawRect(imagen.rect())
        pincel.setBrush(con_transparencia(centro, 235))
        pincel.drawEllipse(QPointF(40, 40), 8, 8)
        pincel.end()
        _MOTA[clave] = imagen
    return _MOTA[clave]


def _lucecitas(pintor, rect, tiempo, suben):
    """Motas de luz pálida que suben y se apagan (suben=True), o luciérnagas que flotan y parpadean. Las motas se apartan de
    tu mouse, como el agua; las luciérnagas se acercan a curiosear."""
    aqui, caso = raton(pintor, rect)
    mota = _mota(QColor(150, 190, 255), QColor(226, 238, 255)) if suben else _mota(QColor(190, 226, 96), QColor(244, 252, 190))
    antes = pintor.opacity()
    pintor.setRenderHint(QPainter.SmoothPixmapTransform)
    for i in range(int(min(28, max(7, rect.width() * rect.height() / 5200)))):
        a, b, c = _azar_fijo(i, 1), _azar_fijo(i, 2), _azar_fijo(i, 3)
        if suben:
            vuelta = (tiempo / (14 + 10 * c) + b) % 1.0          # 0 = abajo, 1 = arriba
            x = rect.left() + rect.width() * a + 7 * math.sin(tiempo * 0.35 + i * 1.9)
            y = rect.bottom() + 6 - vuelta * (rect.height() + 12)
            alfa = math.sin(math.pi * vuelta) * (0.45 + 0.55 * c)
            radio = 0.7 + 1.2 * c
        else:
            x = rect.left() + rect.width() * (0.04 + 0.92 * a) + 10 * math.sin(tiempo * 0.45 + i * 2.1)
            y = rect.top() + rect.height() * (0.12 + 0.8 * b) + 7 * math.sin(tiempo * 0.37 + i * 1.3)
            alfa = max(0.0, math.sin(tiempo * (0.9 + 0.5 * c) + i * 2.4)) ** 2
            radio = 1.0 + 0.9 * c
        if alfa < 0.03:
            continue
        dx, dy = x - aqui.x(), y - aqui.y()
        lejos, alcance = math.hypot(dx, dy) or 1.0, 70 if suben else 130
        if caso > 0.02 and lejos < alcance:
            k = caso * (1 - lejos / alcance) ** 2 * (30 / lejos if suben else -0.7 * (1 - 14 / max(14, lejos)))
            x, y = x + dx * k, y + dy * k
        pintor.setOpacity(antes * alfa)
        pintor.drawImage(QRectF(x - radio * 5, y - radio * 5, radio * 10, radio * 10), mota)
    pintor.setOpacity(antes)


def ambiente_cocina(pintor, rect, tiempo):
    """Original: una cocina moderna de noche. Puertas negras sin jaladeras, la tira de luz de arriba que lo baña todo de
    azul, un destello que la recorre y un reflejo que pasa de puerta en puerta."""
    puertas = max(3, round(rect.width() / 190))
    ancho = rect.width() / puertas
    dibujo_guardado(pintor, "cocina", rect, 0, lambda p: _puertas_y_luz(p, rect, puertas))
    k = (tiempo % 13) / 4
    if k < 1:                                                  # cada puerta lo refleja un poquito corrido: no son un solo vidrio
        x, banda = rect.left() - rect.width() * 0.4 + suave(k) * rect.width() * 1.6, rect.width() * 0.16
        for i in range(puertas):
            puerta = QRectF(rect.left() + i * ancho, rect.top(), ancho, rect.height())
            desde = x + (14 if i % 2 else -6)
            if desde + banda < puerta.left() or desde > puerta.right():
                continue
            reflejo = QLinearGradient(desde, 0, desde + banda, 0)
            for donde, alfa in ((0, 0), (0.5, 13), (1, 0)):
                reflejo.setColorAt(donde, QColor(170, 200, 255, alfa))
            pintor.fillRect(puerta, reflejo)
    k = (tiempo % 6.5) / 2.6
    if k < 1:
        largo = rect.width() * 0.13
        x = rect.left() - largo + suave(k) * (rect.width() + 2 * largo)
        destello = QLinearGradient(x - largo, 0, x + largo, 0)
        for donde, alfa in ((0, 0), (0.5, 200), (1, 0)):
            destello.setColorAt(donde, QColor(226, 238, 255, alfa))
        pintor.fillRect(QRectF(rect.left(), rect.top(), rect.width(), 1.6), destello)
    aqui, caso = raton(pintor, rect, exacto=True)              # la tira se aviva encima de tu mouse y baña lo que tocas
    if caso > 0.02:
        tramo = QLinearGradient(aqui.x() - 90, 0, aqui.x() + 90, 0)
        for donde, alfa in ((0, 0), (0.5, 190), (1, 0)):
            tramo.setColorAt(donde, QColor(190, 214, 255, int(alfa * caso)))
        pintor.fillRect(QRectF(rect.left(), rect.top(), rect.width(), 1.8), tramo)
        _luz_que_sigue(pintor, rect, QColor(70, 124, 255), 34, 130)


def _puertas_y_luz(pintor, rect, puertas):
    for i in range(1, puertas):                                # la junta: una ranura oscura con su filo de luz
        x = rect.left() + i * rect.width() / puertas
        for corre, color in ((0, QColor(0, 0, 0, 60)), (1, QColor(170, 200, 255, 9))):
            pintor.fillRect(QRectF(x + corre, rect.top(), 1, rect.height()), color)
    azul, alto = QColor(58, 112, 255), min(230.0, rect.height() * 0.6)
    bano = QLinearGradient(0, rect.top(), 0, rect.top() + alto)
    for donde, alfa in ((0, 46), (0.25, 24), (1, 0)):
        bano.setColorAt(donde, con_transparencia(azul, alfa))
    pintor.fillRect(QRectF(rect.left(), rect.top(), rect.width(), alto), bano)
    tira = QLinearGradient(rect.left(), 0, rect.right(), 0)
    for donde, alfa in ((0, 0), (0.5, 150), (1, 0)):
        tira.setColorAt(donde, QColor(140, 180, 255, alfa))
    pintor.fillRect(QRectF(rect.left(), rect.top(), rect.width(), 1.4), tira)


def ambiente_cristal(pintor, rect, tiempo):
    """Estándar, la pantalla de una consola: cada tanto un reflejo cruza el cristal. Tu mouse lo alumbra por dentro."""
    _luz_que_sigue(pintor, rect, QColor(150, 190, 255), 26, 140)
    k = (tiempo % 12) / 2.4
    if k >= 1:
        return
    ancho = rect.width() * 0.22
    x = rect.left() - 2 * ancho + suave(k) * (rect.width() + 4 * ancho)
    reflejo = QLinearGradient(QPointF(x, rect.top()), QPointF(x + ancho, rect.top() + ancho * 0.4))
    for donde, alfa in ((0, 0), (0.5, 16), (1, 0)):
        reflejo.setColorAt(donde, QColor(190, 215, 255, alfa))
    pintor.fillRect(rect, reflejo)


def ambiente_taller(pintor, rect, tiempo):
    """Relieve: la lámpara que alumbra las piezas se pasea despacio por arriba; del otro lado cae la sombra. Si mueves el
    mouse, la lámpara va hacia él."""
    aqui, caso = raton(pintor, rect)
    lado = mezclar(math.sin(tiempo * 0.18), limitar((aqui.x() - rect.center().x()) / (0.45 * rect.width()), -1, 1), caso)
    largo = max(rect.width(), rect.height()) * 0.8
    for x, y, color, alfa in ((0.5 + 0.45 * lado, rect.top(), 255, 20), (0.5 - 0.45 * lado, rect.bottom(), 0, 60)):
        luz = QRadialGradient(QPointF(rect.left() + rect.width() * x, y), largo)
        luz.setColorAt(0, QColor(color, color, color, int(alfa * (1 + 0.5 * caso))))
        luz.setColorAt(1, QColor(color, color, color, 0))
        pintor.fillRect(rect, luz)


def _parada(rect):
    """¿Es la pantalla de Brooh en un costado? Alta y angosta: los adornos no pueden meterse al contenido."""
    return rect.width() < 300 < rect.height()


def ambiente_radio(pintor, rect, tiempo):
    """Analógico: detrás del vidrio del dial. Una luz tibia que sube de abajo, las rayitas de las emisoras y su aguja naranja,
    que se pasea despacio."""
    ventana = rect.height() > 300 and not _parada(rect)            # ahí arriba va el título: solo queda la luz
    luz = QRadialGradient(QPointF(rect.center().x(), rect.bottom()), max(rect.width(), rect.height()) * 0.6)
    luz.setColorAt(0, QColor(255, 170, 96, 14 if ventana else 26 + int(6 * math.sin(tiempo * 0.7))))
    luz.setColorAt(1, QColor(255, 170, 96, 0))
    pintor.fillRect(rect, luz)
    if ventana:
        return
    orilla, arriba = 34.0, rect.top() + 7
    largo = rect.width() - 2 * orilla
    dibujo_guardado(pintor, "emisoras", QRectF(rect.x(), rect.y(), rect.width(), 16), 0, lambda p: [
        p.fillRect(QRectF(rect.left() + orilla + largo * i / 40 - 0.4, arriba, 0.8, 5 if i % 5 == 0 else 3), QColor(250, 236, 214, 60))
        for i in range(41)])
    donde = 0.5 + 0.4 * math.sin(tiempo * 0.21)
    pintor.fillRect(QRectF(rect.left() + orilla + largo * donde - 0.7, arriba - 1, 1.4, 7.5), QColor(255, 146, 84, 200))


# ---------- la señal de cada apariencia: lo que acompaña a tu mouse en la pantalla de Brooh ----------
# Cada una recibe (pintor, dónde está tu mouse, cuánto se ve de 0 a 1). El lugar es exacto: suavizarlo lo deja atrás.
def _pluma(color, alfa, grueso):
    return QPen(con_transparencia(color, int(limitar(alfa) * 255)), grueso, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


def _senal_cruceta(pintor, aqui, caso):
    """Original: la cruceta de una consola. Se prende la flecha hacia donde vas."""
    vel = _RATON["vel"]
    for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        hacia = limitar((vel.x() * x + vel.y() * y) / 500)
        punta = aqui + QPointF(x, y) * (mezclar(30, 21, caso) + 5 * hacia)
        ala, atras = QPointF(y, x) * 4.5, QPointF(x, y) * -4.5
        flecha = QPolygonF([punta + atras + ala, punta, punta + atras - ala])
        if hacia > 0.05:
            pintor.setPen(_pluma(QColor(86, 140, 255), 0.45 * hacia * caso, 6))
            pintor.drawPolyline(flecha)
        pintor.setPen(_pluma(mezclar_color(QColor(120, 160, 240), QColor(236, 243, 255), hacia), (0.55 + 0.45 * hacia) * caso, 1.8))
        pintor.drawPolyline(flecha)


def _reja(aqui, paso, alcance):
    """Los lugares de una reja fija que están cerca de tu mouse, y qué tanto (de 0 a 1)."""
    for i in range(int((aqui.x() - alcance) // paso), int((aqui.x() + alcance) // paso) + 1):
        for j in range(int((aqui.y() - alcance) // paso), int((aqui.y() + alcance) // paso) + 1):
            punto = QPointF((i + 0.5) * paso, (j + 0.5) * paso)
            cerca = 1 - math.hypot(punto.x() - aqui.x(), punto.y() - aqui.y()) / alcance
            if cerca > 0.03:
                yield punto, cerca


_PUNTOS = []


def _puntos():
    """El punto de luz en seis tonos, de azul a casi blanco, ya dibujados: pegarlos cuesta mucho menos que pintarlos."""
    for i in range(len(_PUNTOS), 6):
        imagen = QImage(20, 20, QImage.Format_ARGB32_Premultiplied)
        imagen.fill(Qt.transparent)
        pincel = QPainter(imagen)
        pincel.setRenderHint(QPainter.Antialiasing)
        pincel.setPen(Qt.NoPen)
        pincel.setBrush(mezclar_color(QColor(130, 175, 255), QColor(222, 234, 255), i / 5))
        pincel.drawEllipse(QRectF(1, 1, 18, 18))
        pincel.end()
        _PUNTOS.append(imagen)
    return _PUNTOS


def _senal_puntos(pintor, aqui, caso):
    """Estándar: el vidrio esconde una reja de puntos de luz. Los que están cerca de tu mouse se prenden, crecen y se apartan."""
    pintor.setRenderHint(QPainter.SmoothPixmapTransform)
    antes, puntos = pintor.opacity(), _puntos()
    for punto, cerca in _reja(aqui, 11, 78):
        k = cerca ** 1.4 * caso
        alfa = limitar(0.1 + k) * limitar(k * 5)
        if alfa < 0.02:
            continue
        punto, radio = punto + (punto - aqui) * (0.16 * k), 0.8 + 1.8 * k
        pintor.setOpacity(antes * alfa)
        pintor.drawImage(QRectF(punto.x() - radio, punto.y() - radio, 2 * radio, 2 * radio), puntos[round(5 * limitar(k * 1.6 - 0.3))])
    pintor.setOpacity(antes)


_TECLITA = []


def _teclita():
    """Una pieza tallada de 12 x 12 con su sombra, ya dibujada (4 veces más grande: se ve nítida en cualquier pantalla)."""
    if not _TECLITA:
        imagen = QImage(64, 72, QImage.Format_ARGB32_Premultiplied)
        imagen.fill(Qt.transparent)
        pincel = QPainter(imagen)
        pincel.setRenderHint(QPainter.Antialiasing)
        pincel.scale(4, 4)
        pincel.setPen(Qt.NoPen)
        pieza = QRectF(2, 2, 12, 12)
        pincel.setBrush(QColor(0, 0, 0, 170))
        pincel.drawRoundedRect(pieza.translated(0, 3), 3, 3)
        cuerpo = QLinearGradient(pieza.topLeft(), pieza.bottomLeft())
        cuerpo.setColorAt(0, QColor(98, 98, 102))
        cuerpo.setColorAt(1, QColor(44, 44, 47))
        pincel.setBrush(cuerpo)
        pincel.drawRoundedRect(pieza, 3, 3)
        pincel.setBrush(QColor(255, 255, 255, 90))               # la luz en su filo de arriba
        pincel.drawRoundedRect(QRectF(3.6, 2.3, 8.8, 0.9), 0.45, 0.45)
        pincel.end()
        _TECLITA.append(imagen)
    return _TECLITA[0]


def _senal_teclitas(pintor, aqui, caso):
    """Relieve: el material está hecho de teclitas. Las que están cerca de tu mouse se levantan."""
    pintor.setRenderHint(QPainter.SmoothPixmapTransform)
    antes, pieza = pintor.opacity(), _teclita()
    for punto, cerca in _reja(aqui, 15, 82):
        k = cerca ** 1.2 * caso
        pintor.setOpacity(antes * limitar(k * 1.5))
        pintor.drawImage(QRectF(punto.x() - 8, punto.y() - 8 - 2.4 * k, 16, 18), pieza)
    pintor.setOpacity(antes)


def _senal_estela(pintor, aqui, caso):
    """Abismo: el mar brilla por donde pasas. Una estela que se adelgaza y se apaga, con un rombo de luz en la punta."""
    ahora, luz = time.monotonic(), QColor(150, 200, 255)
    al_dibujo, origen = pintor.worldTransform().inverted()[0], QPointF(pintor.device().mapToGlobal(QPoint(0, 0)))
    puntos = [(1 - (ahora - hora) / ESTELA, al_dibujo.map(QPointF(lugar) - origen)) for hora, lugar in _RATON["pasos"]] + [(1.0, aqui)]
    for grueso, alfa, salta in ((9, 0.16, 3), (2.2, 0.75, 1)):    # el resplandor es borroso: le bastan menos tramos
        tramo = puntos[::-1][::salta]
        for (k, b), (_, a) in zip(tramo, tramo[1:]):
            if k > 0:
                pluma = _pluma(luz, alfa * k * k * caso, grueso * k)
                pluma.setCapStyle(Qt.FlatCap)                    # con puntas redondas se enciman y parece un rosario
                pintor.setPen(pluma)
                pintor.drawLine(a, b)
    mota, r = _mota(QColor(150, 190, 255), QColor(226, 238, 255)), mezclar(10, 17, caso)
    antes = pintor.opacity()
    for i, (k, lugar) in enumerate(puntos[::4]):                 # y suelta unas motitas que se abren
        if 0 < k < 0.95:
            lejos = 16 * (1 - k)
            lugar, chica = lugar + QPointF(math.sin(lugar.x() * 1.7) * lejos, math.cos(lugar.y() * 2.3) * lejos), 5 * k
            pintor.setOpacity(antes * k * caso)
            pintor.drawImage(QRectF(lugar.x() - chica, lugar.y() - chica, 2 * chica, 2 * chica), mota)
    pintor.setOpacity(antes)
    pintor.setBrush(Qt.NoBrush)
    for grueso, alfa in ((5, 0.18), (1.4, 0.85)):
        pintor.setPen(_pluma(QColor(206, 228, 255), alfa * caso, grueso))
        pintor.drawPolygon(QPolygonF([aqui + QPointF(0, -r), aqui + QPointF(r, 0), aqui + QPointF(0, r), aqui + QPointF(-r, 0)]))


def _senal_sello(pintor, aqui, caso):
    """Ruinas: un sello de oro del templo. Gira con tu mouse, como una rueda de piedra."""
    r, oro = mezclar(26, 18, caso), QColor(240, 200, 108)
    pintor.translate(aqui)
    pintor.rotate(_RATON["giro"] * 0.5)
    pintor.setBrush(Qt.NoBrush)
    for grueso, alfa in ((5, 0.14), (1.5, 0.9)):
        pintor.setPen(_pluma(oro, alfa * caso, grueso))
        for i in range(4):                                       # cuatro arcos, y entre ellos una cuenta
            pintor.drawArc(QRectF(-r, -r, 2 * r, 2 * r), (90 * i + 14) * 16, 62 * 16)
    pintor.setPen(_pluma(oro, 0.55 * caso, 1.2))
    for i in range(8):
        giro = math.radians(45 * i + 22.5)
        pintor.drawLine(QPointF(math.cos(giro), math.sin(giro)) * (r - 5), QPointF(math.cos(giro), math.sin(giro)) * (r - 3))
    pintor.setPen(Qt.NoPen)
    pintor.setBrush(con_transparencia(QColor(255, 226, 150), int(240 * caso)))
    for x, y in ((r, 0), (-r, 0), (0, r), (0, -r)):
        pintor.drawEllipse(QPointF(x, y), 1.9, 1.9)


def _senal_cuadrito(pintor, aqui, caso):
    """Analógico: cuatro esquinitas que enfocan lo que señalas."""
    pintor.setPen(_pluma(QColor(255, 214, 184), 0.78 * caso, 1.5))
    lado_x, lado_y = mezclar(26, 17, caso), mezclar(22, 15, caso)
    for sx in (-1, 1):
        for sy in (-1, 1):
            esquina = aqui + QPointF(sx * lado_x, sy * lado_y)
            pintor.drawPolyline(QPolygonF([esquina - QPointF(sx * 5, 0), esquina, esquina - QPointF(0, sy * 5)]))


SENALES = {"cocina": _senal_cruceta, "cristal": _senal_puntos, "taller": _senal_teclitas, "radio": _senal_cuadrito,
           "caverna": _senal_estela, "selva": _senal_sello}
SENALES_DETRAS = ("cristal", "taller")                            # estas son del fondo: van detrás de sus ojos, textos y botones


def pintar_senal(pintor, rect, forma, detras=False, fuerza=1.0):
    """Lo especial de la pantalla de cada apariencia, pegado a tu mouse. Se llama dos veces: antes de pintar el contenido
    (detras=True) y al final; cada señal sale solo en la que le toca. fuerza: qué tanto se ve."""
    ambiente = datos_variante()["ambiente"]
    if (ambiente in SENALES_DETRAS) != detras:
        return
    aqui, caso = raton(pintor, rect, exacto=True)
    if caso < 0.02:
        return
    pintor.save()
    pintor.setClipPath(forma, Qt.IntersectClip)
    pintor.setBrush(Qt.NoBrush)
    pintor.setOpacity(pintor.opacity() * fuerza)
    pintor.translate(rect.topLeft())                              # así las rejas no se mueven aunque Brooh cambie de lugar
    SENALES[ambiente](pintor, aqui - rect.topLeft(), caso)
    pintor.restore()


def ambiente_caverna(pintor, rect, tiempo):
    """Abismo: estás en el fondo. Luz que se cuela de arriba, puntas de roca y motas que suben."""
    _rayos(pintor, rect, tiempo, QColor(150, 190, 255), 0.13)
    dibujo_guardado(pintor, "rocas", QRectF(rect.x(), rect.y(), rect.width(), min(50.0, rect.height())), 0, lambda p: _rocas(p, rect))
    _lucecitas(pintor, rect, tiempo, True)


def _rocas(pintor, rect):
    alto = min(46.0, rect.height() * 0.13)
    for capa, (cuanto, alfa) in enumerate(((1.0, 34), (0.6, 62))):  # las de atrás son más largas y más claras
        rocas, x, i = QPainterPath(rect.topLeft()), rect.left(), 0
        while x < rect.right():
            ancho = alto * (0.5 + 0.9 * _azar_fijo(i, 7 + capa))
            rocas.lineTo(x + ancho * 0.5, rect.top() + alto * cuanto * (0.25 + 0.75 * _azar_fijo(i, 9 + capa)))
            x, i = x + ancho, i + 1
            rocas.lineTo(x, rect.top() + alto * cuanto * 0.12)
        rocas.lineTo(rect.right() + alto, rect.top())
        pintor.fillPath(rocas, QColor(2, 4, 10, alfa))


def ambiente_selva(pintor, rect, tiempo):
    """Ruinas: la selva se comió el templo. Sol entre las hojas, lianas que se mecen en las orillas, hojas que caen
    y luciérnagas."""
    _rayos(pintor, rect, tiempo, QColor(255, 226, 140), 0.13)
    parada = _parada(rect)
    for i in range(2 if parada else 4):                        # dos lianas por lado (una, en la orilla, si es angosta)
        lado, dentro = 1 if i % 2 == 0 else -1, i // 2
        x0 = (rect.left() if lado > 0 else rect.right()) + lado * (1 if parada else 5 + 8 * dentro)
        largo = min(230.0, rect.height() * (0.42 - 0.2 * dentro + 0.08 * _azar_fijo(i, 4)))
        liana, cuantas = QPainterPath(QPointF(x0, rect.top())), max(3, int(largo / 11))
        verde = QColor(110, 154, 68) if dentro else QColor(84, 124, 52)
        hojas = []
        for j in range(1, cuantas + 1):
            k = j / cuantas
            punto = QPointF(x0 + lado * 2.5 * math.sin(j * 1.1 + i) + 5 * k * k * math.sin(tiempo * 0.7 + i * 1.6 + k), rect.top() + largo * k)
            liana.lineTo(punto)
            hojas.append((punto, 9 - 3 * k, (35 if j % 2 else 145) + 8 * math.sin(tiempo * 0.9 + j)))
        pintor.setBrush(Qt.NoBrush)
        pintor.setPen(QPen(con_transparencia(verde.darker(130), 190), 1.3))
        pintor.drawPath(liana)
        for punto, tam, giro in hojas:
            hoja(pintor, punto + QPointF(math.cos(math.radians(giro)), math.sin(math.radians(giro))) * tam * 0.5, tam, giro,
                 con_transparencia(verde, 200))
    for i in range(3):                                         # las que se sueltan
        a, c = _azar_fijo(i, 11), _azar_fijo(i, 12)
        k = (tiempo / (15 + 8 * c) + a) % 1.0
        lugar = QPointF(rect.left() + rect.width() * (0.1 + 0.8 * ((a * 7 + i * 0.37) % 1)) + 22 * math.sin(tiempo * 0.8 + i * 2),
                        rect.top() + rect.height() * k)
        hoja(pintor, lugar, 9, 60 * math.sin(tiempo * 1.1 + i), con_transparencia(QColor(170, 176, 80), int(120 * math.sin(math.pi * k))))
    pintor.setPen(Qt.NoPen)
    _lucecitas(pintor, rect, tiempo, False)


AMBIENTES = {"cocina": ambiente_cocina, "cristal": ambiente_cristal, "taller": ambiente_taller, "radio": ambiente_radio,
             "caverna": ambiente_caverna, "selva": ambiente_selva}


def pintar_ambiente(pintor, rect, tiempo, forma=None):
    """El lugar donde vive cada estilo, detrás del texto: Brooh despierto, la ventanilla, Ajustes, el Manual...
    Todo se calcula con el tiempo; lo que casi no cambia se guarda dibujado."""
    if rect.width() < 20 or rect.height() < 20:
        return
    pintor.save()
    if forma is not None:
        pintor.setClipPath(forma, Qt.IntersectClip)
    pintor.setPen(Qt.NoPen)
    AMBIENTES[datos_variante()["ambiente"]](pintor, rect, tiempo)
    pintor.restore()
