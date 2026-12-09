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
        elif ancho >= 9 and alto_ahora > ancho * 0.8:
            # Brillo recortado: dos puntitos por donde se ve la pantalla (se mueven un poco al revés de la mirada)
            brillo = QPainterPath()
            r = ancho_ahora * 0.1
            bx = ojo.left() + ancho_ahora * 0.3 - mirar[0] * 0.15
            by = ojo.top() + alto_ahora * 0.22 - mirar[1] * 0.15
            brillo.addEllipse(QPointF(bx, by), r, r * 1.15)
            brillo.addEllipse(QPointF(bx + r * 1.7, by + r * 1.1), r * 0.45, r * 0.45)
            forma = forma.subtracted(brillo)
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
    pintar_ambiente(pintor, rect, tiempo)
    pintor.restore()


def _azar_fijo(i, sal):
    """Un número entre 0 y 1 que siempre es el mismo para la misma mota (i): así cada una tiene su lugar y su
    ritmo, sin guardar listas. (Es el truco de 'seno grande': sin(x) * 43758 tiene decimales que parecen al azar.)"""
    x = math.sin(i * 12.9898 + sal * 78.233) * 43758.5453
    return x - math.floor(x)


def pintar_ambiente(pintor, rect, tiempo, forma=None):
    """Lo que se mueve en las pantallas de algunos estilos (Brooh despierto, la ventanilla, Ajustes, el Manual...):
       Abismo → motas de luz pálida que suben despacio y se apagan
       Ruinas → luciérnagas que flotan y se encienden y apagan
    Todo se calcula con el tiempo, así que no guarda nada y cuesta muy poco."""
    tipo = datos_variante()["ambiente"]
    if tipo is None or rect.width() < 20 or rect.height() < 20:
        return
    pintor.save()
    if forma is not None:
        pintor.setClipPath(forma, Qt.IntersectClip)
    pintor.setPen(Qt.NoPen)
    cuantas = int(min(28, max(7, rect.width() * rect.height() / 5200)))
    for i in range(cuantas):
        a, b, c = _azar_fijo(i, 1), _azar_fijo(i, 2), _azar_fijo(i, 3)
        if tipo == "motas":
            vuelta = (tiempo / (14 + 10 * c) + b) % 1.0          # 0 = abajo, 1 = arriba
            x = rect.left() + rect.width() * a + 7 * math.sin(tiempo * 0.35 + i * 1.9)
            y = rect.bottom() + 6 - vuelta * (rect.height() + 12)
            alfa = math.sin(math.pi * vuelta) * (0.45 + 0.55 * c)
            radio = 0.7 + 1.2 * c
            color_halo, color_centro = QColor(150, 190, 255), QColor(226, 238, 255)
        else:
            x = rect.left() + rect.width() * (0.04 + 0.92 * a) + 10 * math.sin(tiempo * 0.45 + i * 2.1)
            y = rect.top() + rect.height() * (0.12 + 0.8 * b) + 7 * math.sin(tiempo * 0.37 + i * 1.3)
            alfa = max(0.0, math.sin(tiempo * (0.9 + 0.5 * c) + i * 2.4)) ** 2
            radio = 1.0 + 0.9 * c
            color_halo, color_centro = QColor(190, 226, 96), QColor(244, 252, 190)
        if alfa < 0.03:
            continue
        halo = QRadialGradient(QPointF(x, y), radio * 5)
        halo.setColorAt(0, con_transparencia(color_halo, int(90 * alfa)))
        halo.setColorAt(1, con_transparencia(color_halo, 0))
        pintor.setBrush(halo)
        pintor.drawEllipse(QPointF(x, y), radio * 5, radio * 5)
        pintor.setBrush(con_transparencia(color_centro, int(235 * alfa)))
        pintor.drawEllipse(QPointF(x, y), radio, radio)
    pintor.restore()
