"""El material de cada estilo: cómo se pintan paneles, islas, botones, pistas, interruptores y separadores.
(Parte de Brooh; ver docs/arquitectura.md → «Materiales».)

Cada estilo tiene un MATERIAL (temas.py → VARIANTES[...]["material"]):
    vidrio  → Estándar: lo pinta cada archivo como siempre (aquí las funciones devuelven False o None)
    relieve → negro en relieve: lo que tocas sobresale (sombra oscura abajo, luz arriba) y lo elegido se hunde
    camara  → panel de cámara: carbón, filo y tornillos de latón, ámbar para lo elegido
    abismo  → caverna: marco de plata con filigrana en las esquinas, luz pálida que brilla
    piedra  → templo: piedra con grano, filo de oro, remaches y gemas

Las funciones que pintan una pieza devuelven False (o None) en Estándar: así quien las llama hace
    if not pintar_superficie(...):
        ...lo de siempre...
y el estilo original no cambia."""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from dibujos import *

registrar_tema(globals())          # recibe MATERIAL_ACTUAL y los colores cuando cambias de estilo

# Colores fijos de cada material (los del tema viven en temas.py; estos son del «objeto»: latón, plata, oro...)
LATON, LATON_OSCURO, AMBAR = QColor(184, 146, 90), QColor(110, 82, 41), QColor(226, 167, 64)
PLATA, LUZ_PALIDA = QColor(196, 210, 235), QColor(191, 227, 255)
ORO, ORO_OSCURO, MUSGO, PIEDRA_BORDE = QColor(217, 173, 79), QColor(107, 77, 22), QColor(143, 196, 90), QColor(31, 30, 26)

# Qué tan redondas son las esquinas en cada material (None = la mitad del alto: una pastilla)
RADIO_VENTANA = {"vidrio": 22, "relieve": 26, "camara": 10, "abismo": 6, "piedra": 10}
RADIO_BOTON_MATERIAL = {"vidrio": None, "relieve": None, "camara": 6, "abismo": 2, "piedra": 6}
RADIO_ISLA = {"vidrio": 21, "relieve": 22, "camara": 10, "abismo": 6, "piedra": 10}   # esquinas de abajo de las islas


def material():
    return MATERIAL_ACTUAL


def es_vidrio():
    return MATERIAL_ACTUAL == "vidrio"


def _rgba(color, alfa):
    c = QColor(color)
    c.setAlpha(max(0, min(255, int(alfa))))
    return c


def forma_redondeada(rect, radio, arriba_recto=False):
    """El camino de una pieza. arriba_recto: pegada a la orilla de arriba (islas, Brooh): solo redondeada abajo."""
    camino = QPainterPath()
    if arriba_recto:
        camino.addRoundedRect(rect.adjusted(0, -radio - 1, 0, 0), radio, radio)
    else:
        camino.addRoundedRect(rect, radio, radio)
    return camino


def _halo(pintor, camino, desplazamiento, color, capas=4, ancho=3.0):
    """Una sombra (o luz) suave alrededor de una pieza: el contorno con lápices cada vez más gruesos y casi invisibles."""
    pintor.save()
    pintor.setBrush(Qt.NoBrush)
    movido = camino.translated(desplazamiento)
    for i in range(capas, 0, -1):
        lapiz = QPen(color, ancho * i)
        lapiz.setJoinStyle(Qt.RoundJoin)
        pintor.setPen(lapiz)
        pintor.drawPath(movido)
    pintor.restore()


def _sombra_interior(pintor, camino, oscura, clara, fuerza=1.0):
    """Hundido: sombra por dentro arriba-izquierda y un filo de luz abajo-derecha."""
    pintor.save()
    pintor.setClipPath(camino, Qt.IntersectClip)
    pintor.setBrush(Qt.NoBrush)
    for i, alfa in ((3, 70), (2, 60), (1, 50)):
        pintor.setPen(QPen(_rgba(oscura, alfa * fuerza), 2.2 * i))
        pintor.drawPath(camino.translated(1.6 * i, 1.9 * i))
    if clara is not None:
        pintor.setPen(QPen(_rgba(clara, 16 * fuerza), 2.4))
        pintor.drawPath(camino.translated(-1.6, -1.6))
    pintor.restore()


def _colores_de(tipo):
    """(arriba, abajo) del cuerpo de cada tipo de pieza."""
    if tipo == "ventana":
        a, b = fondo_ventanas()
        return QColor(*a), QColor(*b)
    if tipo == "barra":
        return COLOR_BARRA_FONDO.lighter(108), COLOR_BARRA_FONDO
    if tipo == "tarjeta":
        a, b = fondo_ventanas()
        if MATERIAL_ACTUAL == "relieve":
            return QColor(*a), QColor(*b)
        return COLOR_BOTON.lighter(112), COLOR_BOTON
    return QColor(COLOR_ISLA_ARRIBA), QColor(COLOR_ISLA_ABAJO)


# ---------------------------------------------------------------------------------------------------------
#  Adornos sueltos: tornillos, remaches, filigrana, rombos, gemas
# ---------------------------------------------------------------------------------------------------------
def tornillo(pintor, centro, radio=3.2):
    """Un tornillo de cámara (con su ranura)."""
    pintor.save()
    pintor.setPen(QPen(QColor(0, 0, 0, 140), 0.8))
    cara = QRadialGradient(centro - QPointF(radio * 0.35, radio * 0.35), radio * 1.6)
    cara.setColorAt(0, QColor(150, 146, 136))
    cara.setColorAt(1, QColor(52, 51, 48))
    pintor.setBrush(cara)
    pintor.drawEllipse(centro, radio, radio)
    pintor.setPen(QPen(QColor(20, 20, 20, 170), 0.8))
    pintor.drawLine(centro + QPointF(-radio * 0.6, radio * 0.35), centro + QPointF(radio * 0.6, -radio * 0.35))
    pintor.restore()


def remache(pintor, centro, radio=3.6):
    """Un remache de oro (Ruinas)."""
    pintor.save()
    pintor.setPen(Qt.NoPen)
    pintor.setBrush(QColor(0, 0, 0, 110))
    pintor.drawEllipse(centro + QPointF(0, 0.8), radio, radio)
    cara = QRadialGradient(centro - QPointF(radio * 0.35, radio * 0.4), radio * 1.5)
    cara.setColorAt(0, QColor(251, 231, 168))
    cara.setColorAt(0.45, QColor(201, 162, 74))
    cara.setColorAt(1, QColor(107, 77, 22))
    pintor.setBrush(cara)
    pintor.drawEllipse(centro, radio, radio)
    pintor.restore()


def rombo(pintor, centro, tam, color, brillo=True):
    """Un rombo (Abismo): con brillo, parece una lucecita."""
    pintor.save()
    pintor.setPen(Qt.NoPen)
    if brillo:
        halo = QRadialGradient(centro, tam * 2.2)
        halo.setColorAt(0, _rgba(color, 90))
        halo.setColorAt(1, _rgba(color, 0))
        pintor.setBrush(halo)
        pintor.drawEllipse(centro, tam * 2.2, tam * 2.2)
    pintor.setBrush(color)
    pintor.drawPolygon(QPolygonF([centro + QPointF(0, -tam), centro + QPointF(tam, 0), centro + QPointF(0, tam),
                                  centro + QPointF(-tam, 0)]))
    pintor.restore()


def gema(pintor, centro, tam, verde=True):
    """Una gema tallada (Ruinas): verde y brillante = encendido, piedra gris = apagado."""
    pintor.save()
    puntos = QPolygonF([centro + QPointF(0, -tam), centro + QPointF(tam, 0), centro + QPointF(0, tam), centro + QPointF(-tam, 0)])
    if verde:
        halo = QRadialGradient(centro, tam * 2.4)
        halo.setColorAt(0, QColor(143, 196, 90, 110))
        halo.setColorAt(1, QColor(143, 196, 90, 0))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(halo)
        pintor.drawEllipse(centro, tam * 2.4, tam * 2.4)
    cara = QRadialGradient(centro - QPointF(tam * 0.3, tam * 0.35), tam * 1.4)
    if verde:
        cara.setColorAt(0, QColor(233, 255, 200))
        cara.setColorAt(0.4, QColor(143, 196, 90))
        cara.setColorAt(1, QColor(47, 90, 28))
    else:
        cara.setColorAt(0, QColor(181, 174, 152))
        cara.setColorAt(0.5, QColor(94, 90, 76))
        cara.setColorAt(1, QColor(42, 40, 34))
    pintor.setBrush(cara)
    pintor.setPen(QPen(ORO_OSCURO, 1))
    pintor.drawPolygon(puntos)
    pintor.setPen(QPen(QColor(255, 255, 255, 70), 0.8))
    pintor.drawLine(centro + QPointF(-tam * 0.45, -tam * 0.1), centro + QPointF(0, -tam * 0.6))
    pintor.restore()


def filigrana(pintor, esquina, tam, giro_x=1, giro_y=1, color=None):
    """La esquina de plata de Abismo: dos curvas, un rizo y un rombito. giro_x/giro_y (1 o -1) la voltean."""
    color = color or _rgba(QColor(214, 226, 248), 175)
    pintor.save()
    pintor.translate(esquina)
    pintor.scale(giro_x * tam / 40.0, giro_y * tam / 40.0)
    lapiz = QPen(color, 1.15 * 40.0 / tam)
    lapiz.setCapStyle(Qt.RoundCap)
    pintor.setPen(lapiz)
    pintor.setBrush(Qt.NoBrush)
    camino = QPainterPath()
    camino.moveTo(2, 38)
    camino.lineTo(2, 20)
    camino.cubicTo(2, 9, 9, 2, 20, 2)
    camino.lineTo(38, 2)
    camino.moveTo(8, 38)
    camino.lineTo(8, 22)
    camino.cubicTo(8, 13, 13, 8, 22, 8)
    camino.lineTo(38, 8)
    camino.moveTo(30, 2)
    camino.cubicTo(30, 8, 26, 12, 20, 12)
    camino.cubicTo(16, 12, 14, 15, 14, 19)
    camino.cubicTo(14, 24, 18, 27, 22, 25)
    pintor.drawPath(camino)
    pintor.setPen(Qt.NoPen)
    pintor.setBrush(_rgba(QColor(214, 226, 248), 205))
    pintor.drawPolygon(QPolygonF([QPointF(20, 15), QPointF(23, 18), QPointF(20, 21), QPointF(17, 18)]))
    pintor.restore()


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


# ---------------------------------------------------------------------------------------------------------
#  Superficies: ventanas, islas, tarjetas, la barra de botones
# ---------------------------------------------------------------------------------------------------------
def pintar_superficie(pintor, rect, radio, tipo="ventana", arriba_recto=False):
    """El cuerpo de una pieza con el material del estilo. tipo: ventana, isla, tarjeta o barra.
    Devuelve su forma (QPainterPath), o None en Estándar (el que llama pinta la suya)."""
    m = MATERIAL_ACTUAL
    if m == "vidrio":
        return None
    forma = forma_redondeada(rect, radio, arriba_recto)
    arriba, abajo = _colores_de(tipo)
    grande = tipo in ("ventana", "tarjeta") and rect.width() > 120 and rect.height() > 80
    pintor.save()
    pintor.setPen(Qt.NoPen)
    if m == "relieve":
        if tipo == "barra":                                  # la barra de botones va hundida: los botones salen de ella
            pintor.setBrush(QColor(24, 24, 27))
            pintor.drawPath(forma)
            _sombra_interior(pintor, forma, QColor(0, 0, 0), QColor(255, 255, 255), 0.9)
            pintor.restore()
            return forma
        _halo(pintor, forma, QPointF(4, 5.5), QColor(0, 0, 0, 18), 5, 2.6)
        if not arriba_recto:
            _halo(pintor, forma, QPointF(-3, -3), QColor(255, 255, 255, 5), 4, 2.2)
        cuerpo = QLinearGradient(rect.topLeft(), rect.bottomRight())
        cuerpo.setColorAt(0, arriba.lighter(104))
        cuerpo.setColorAt(1, abajo)
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(QColor(255, 255, 255, 9), 1))
        pintor.drawPath(forma)
    elif m == "camara":
        if not arriba_recto:
            pintor.setBrush(Qt.NoBrush)
            pintor.setPen(QPen(QColor(11, 11, 12), 6))
            pintor.drawPath(forma)
        _halo(pintor, forma, QPointF(0, 6), QColor(0, 0, 0, 16), 4, 3)
        cuerpo = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        cuerpo.setColorAt(0, arriba)
        cuerpo.setColorAt(1, abajo)
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(QColor(46, 47, 51), 1))
        pintor.drawPath(forma)
        if arriba_recto:                                     # islas: un filo de latón abajo
            pintor.setPen(QPen(_rgba(LATON, 120), 1.4))
            pintor.drawLine(QPointF(rect.left() + radio * 0.8, rect.bottom() - 1.2),
                            QPointF(rect.right() - radio * 0.8, rect.bottom() - 1.2))
        elif tipo != "barra":
            interior = forma_redondeada(rect.adjusted(5, 5, -5, -5), max(2.0, radio - 4))
            pintor.setBrush(Qt.NoBrush)
            pintor.setPen(QPen(_rgba(LATON, 70), 1))
            pintor.drawPath(interior)
        if grande:
            for x, y in ((rect.left() + 9, rect.top() + 9), (rect.right() - 9, rect.top() + 9),
                         (rect.left() + 9, rect.bottom() - 9), (rect.right() - 9, rect.bottom() - 9)):
                tornillo(pintor, QPointF(x, y), 3.2 if tipo == "ventana" else 2.6)
    elif m == "abismo":
        if not arriba_recto:
            pintor.setBrush(Qt.NoBrush)
            pintor.setPen(QPen(_rgba(PLATA, 34), 11))
            pintor.drawPath(forma)
            pintor.setPen(QPen(QColor(5, 8, 14, 240), 8))
            pintor.drawPath(forma)
        _halo(pintor, forma, QPointF(0, 8), QColor(0, 0, 0, 18), 5, 3)
        cuerpo = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        cuerpo.setColorAt(0, arriba)
        cuerpo.setColorAt(1, abajo)
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(_rgba(PLATA, 96 if tipo != "barra" else 60), 1))
        pintor.drawPath(forma)
        brillo = QRadialGradient(QPointF(rect.center().x(), rect.top()), max(rect.width(), rect.height()) * 0.7)
        brillo.setColorAt(0, QColor(110, 160, 240, 22))
        brillo.setColorAt(1, QColor(110, 160, 240, 0))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(brillo)
        pintor.drawPath(forma)
        if grande or (arriba_recto and rect.width() > 90 and tipo == "isla" and rect.height() > 70):
            t = 30 if tipo == "ventana" else 22
            if not arriba_recto:
                filigrana(pintor, QPointF(rect.left() - 4, rect.top() - 4), t, 1, 1)
                filigrana(pintor, QPointF(rect.right() + 4, rect.top() - 4), t, -1, 1)
            filigrana(pintor, QPointF(rect.left() - 4, rect.bottom() + 4), t, 1, -1)
            filigrana(pintor, QPointF(rect.right() + 4, rect.bottom() + 4), t, -1, -1)
    elif m == "piedra":
        _halo(pintor, forma, QPointF(0, 6), QColor(0, 0, 0, 20), 5, 3)
        cuerpo = QLinearGradient(rect.topLeft(), rect.bottomRight())
        cuerpo.setColorAt(0, arriba)
        cuerpo.setColorAt(0.5, mezclar_color(arriba, abajo, 0.6))
        cuerpo.setColorAt(1, abajo)
        pintor.setBrush(cuerpo)
        pintor.drawPath(forma)
        pintor.save()                                         # grano de piedra (dos pasadas: se nota más que el vidrio)
        pintor.setClipPath(forma, Qt.IntersectClip)
        grano = QPixmap.fromImage(textura_grano())
        pintor.drawTiledPixmap(rect, grano)
        pintor.drawTiledPixmap(rect, grano, QPointF(37, 53))
        pintor.restore()
        pintor.setBrush(Qt.NoBrush)
        pintor.setPen(QPen(PIEDRA_BORDE, 2))
        pintor.drawPath(forma)
        pintor.setPen(QPen(QColor(255, 240, 200, 26), 1))
        pintor.drawLine(QPointF(rect.left() + radio, rect.top() + 2), QPointF(rect.right() - radio, rect.top() + 2))
        if arriba_recto:
            pintor.setPen(QPen(_rgba(ORO, 150), 1.4))
            pintor.drawLine(QPointF(rect.left() + radio * 0.8, rect.bottom() - 2.5),
                            QPointF(rect.right() - radio * 0.8, rect.bottom() - 2.5))
        elif tipo != "barra":
            interior = forma_redondeada(rect.adjusted(6, 6, -6, -6), max(2.0, radio - 4))
            pintor.setPen(QPen(_rgba(ORO, 110), 1))
            pintor.drawPath(interior)
        if grande:
            for x, y in ((rect.left() + 3.5, rect.top() + 3.5), (rect.right() - 3.5, rect.top() + 3.5),
                         (rect.left() + 3.5, rect.bottom() - 3.5), (rect.right() - 3.5, rect.bottom() - 3.5)):
                remache(pintor, QPointF(x, y), 3.8 if tipo == "ventana" else 3.0)
        if tipo == "ventana":                                 # un poco de musgo en dos esquinas
            for c, largo, giro, color in ((QPointF(rect.left() + 10, rect.bottom() - 3), 15, -25, QColor(110, 154, 68)),
                                          (QPointF(rect.left() + 22, rect.bottom() + 1), 11, 15, QColor(143, 196, 90)),
                                          (QPointF(rect.right() - 12, rect.top() + 3), 14, 200, QColor(94, 138, 58))):
                hoja(pintor, c, largo, giro, color)
    pintor.restore()
    return forma


def pintar_capa_pantalla(pintor, forma, rect, tiempo, centro_luz=None):
    """Encima de la pantalla de Brooh (y de la ventanilla): el acabado del material, en vez del vidrio.
    Devuelve False en Estándar (ahí se pinta el vidrio de siempre)."""
    m = MATERIAL_ACTUAL
    if m == "vidrio":
        return False
    pintor.save()
    pintor.setClipPath(forma, Qt.IntersectClip)
    pintor.setPen(Qt.NoPen)
    if m == "relieve":                                       # un filo de luz arriba-izquierda, sombra abajo
        _sombra_interior(pintor, forma, QColor(0, 0, 0), QColor(255, 255, 255), 0.35)
    elif m == "camara":                                      # una rejilla de visor, casi invisible
        pintor.setPen(QPen(QColor(233, 224, 204, 9), 1))
        for i in (1, 2):
            x = rect.left() + rect.width() * i / 3
            y = rect.top() + rect.height() * i / 3
            pintor.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
            pintor.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
        pintor.setPen(QPen(_rgba(LATON, 90), 1.2))
        interior = forma_redondeada(rect.adjusted(5, 4, -5, -5), 24, True)
        pintor.setBrush(Qt.NoBrush)
        pintor.drawPath(interior)
    elif m == "abismo":
        viñeta = QRadialGradient(rect.center(), max(rect.width(), rect.height()) * 0.65)
        viñeta.setColorAt(0.5, QColor(0, 0, 0, 0))
        viñeta.setColorAt(1, QColor(0, 0, 0, 70))
        pintor.setBrush(viñeta)
        pintor.drawRect(rect)
    elif m == "piedra":
        grano = QPixmap.fromImage(textura_grano())
        pintor.drawTiledPixmap(rect, grano)
        pintor.drawTiledPixmap(rect, grano, QPointF(41, 23))
        pintor.setBrush(Qt.NoBrush)
        pintor.setPen(QPen(_rgba(ORO, 120), 1.2))
        pintor.drawPath(forma_redondeada(rect.adjusted(6, 4, -6, -6), 22, True))
    if centro_luz is not None and COLOR_BRILLO_OJOS is not None:      # la luz que respira detrás de los ojos
        respira = 0.75 + 0.25 * math.sin(tiempo * 1.6)
        luz = QRadialGradient(centro_luz, min(rect.width(), rect.height()) * 0.75)
        luz.setColorAt(0, con_transparencia(COLOR_BRILLO_OJOS, int((38 if m == "abismo" else 24) * respira)))
        luz.setColorAt(1, con_transparencia(COLOR_BRILLO_OJOS, 0))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(luz)
        pintor.drawRect(rect)
    pintor.restore()
    if m == "abismo":                                         # filigrana en las esquinas de abajo
        filigrana(pintor, QPointF(rect.left() + 2, rect.bottom() - 2), 26, 1, -1)
        filigrana(pintor, QPointF(rect.right() - 2, rect.bottom() - 2), 26, -1, -1)
    elif m == "piedra":
        remache(pintor, QPointF(rect.left() + 9, rect.bottom() - 9), 3.4)
        remache(pintor, QPointF(rect.right() - 9, rect.bottom() - 9), 3.4)
    pintar_ambiente(pintor, rect, tiempo, forma)
    return True


# ---------------------------------------------------------------------------------------------------------
#  Pistas hundidas (canal de los segmentos, interruptores, deslizadores, cajas de texto)
# ---------------------------------------------------------------------------------------------------------
def pintar_pozo(pintor, rect, radio):
    """Un canal hundido. Devuelve False en Estándar."""
    m = MATERIAL_ACTUAL
    if m == "vidrio":
        return False
    forma = forma_redondeada(rect, radio)
    pintor.save()
    pintor.setPen(Qt.NoPen)
    if m == "relieve":
        pintor.setBrush(QColor(24, 24, 27))
        pintor.drawPath(forma)
        _sombra_interior(pintor, forma, QColor(0, 0, 0), QColor(255, 255, 255))
    elif m == "camara":
        pintor.setBrush(QColor(12, 13, 14))
        pintor.setPen(QPen(QColor(42, 43, 46), 1))
        pintor.drawPath(forma)
        _sombra_interior(pintor, forma, QColor(0, 0, 0), None, 0.8)
    elif m == "abismo":
        pintor.setBrush(QColor(4, 7, 13, 200))
        pintor.setPen(QPen(_rgba(PLATA, 58), 1))
        pintor.drawPath(forma)
    elif m == "piedra":
        canal = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        canal.setColorAt(0, QColor(32, 31, 27))
        canal.setColorAt(1, QColor(44, 42, 37))
        pintor.setBrush(canal)
        pintor.drawPath(forma)
        _sombra_interior(pintor, forma, QColor(0, 0, 0), None, 0.9)
        pintor.setBrush(Qt.NoBrush)
        pintor.setPen(QPen(QColor(255, 240, 200, 24), 1))
        pintor.drawPath(forma.translated(0, 1))
    pintor.restore()
    return True


# ---------------------------------------------------------------------------------------------------------
#  Botones
# ---------------------------------------------------------------------------------------------------------
def pintar_boton_material(pintor, rect, radio=None, encima=False, presionado=False, activo=False, principal=False,
                          redondo=False):
    """Un botón con el material del estilo. redondo=True: círculo (o rombo en Abismo).
    Devuelve el color para su texto o ícono, o None en Estándar."""
    m = MATERIAL_ACTUAL
    if m == "vidrio":
        return None
    radio = rect.height() / 2 if radio is None else radio
    centro = rect.center()
    r = min(rect.width(), rect.height()) / 2
    if redondo:
        forma = QPainterPath()
        if m == "abismo":
            forma.addPolygon(QPolygonF([centro + QPointF(0, -r * 1.12), centro + QPointF(r * 1.12, 0),
                                        centro + QPointF(0, r * 1.12), centro + QPointF(-r * 1.12, 0)]))
            forma.closeSubpath()
        else:
            forma.addEllipse(centro, r, r)
    else:
        forma = forma_redondeada(rect, radio)
    pintor.save()
    pintor.setPen(Qt.NoPen)
    if m == "relieve":
        if principal and not presionado:
            _halo(pintor, forma, QPointF(3, 4), QColor(0, 0, 0, 26), 4, 2)
            cuerpo = QLinearGradient(rect.topLeft(), rect.bottomRight())
            cuerpo.setColorAt(0, QColor(250, 250, 251) if encima else QColor(244, 244, 245))
            cuerpo.setColorAt(1, QColor(200, 201, 204))
            pintor.setBrush(cuerpo)
            pintor.drawPath(forma)
            color = QColor(20, 21, 23)
        elif activo or presionado:
            pintor.setBrush(QColor(24, 24, 27))
            pintor.drawPath(forma)
            _sombra_interior(pintor, forma, QColor(0, 0, 0), QColor(255, 255, 255), 1.1)
            color = QColor(255, 255, 255)
        else:
            _halo(pintor, forma, QPointF(2.5, 3.2), QColor(0, 0, 0, 30), 3, 1.8)
            _halo(pintor, forma, QPointF(-1.8, -1.8), QColor(255, 255, 255, 6), 3, 1.6)
            cuerpo = QLinearGradient(rect.topLeft(), rect.bottomRight())
            cuerpo.setColorAt(0, QColor(46, 47, 52) if encima else QColor(39, 40, 44))
            cuerpo.setColorAt(1, QColor(28, 29, 32))
            pintor.setBrush(cuerpo)
            pintor.setPen(QPen(QColor(255, 255, 255, 8), 0.8))
            pintor.drawPath(forma)
            color = COLOR_TEXTO if encima else COLOR_TEXTO_SUAVE
    elif m == "camara":
        if principal:
            cuerpo = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            cuerpo.setColorAt(0, QColor(232, 202, 146) if encima else QColor(221, 189, 131))
            cuerpo.setColorAt(1, QColor(150, 116, 62) if presionado else QColor(163, 127, 69))
            pintor.setBrush(QColor(58, 42, 18))
            pintor.drawPath(forma.translated(0, 0 if presionado else 1.6))
            pintor.setBrush(cuerpo)
            pintor.setPen(QPen(LATON_OSCURO, 1))
            pintor.drawPath(forma)
            color = QColor(26, 20, 8)
        else:
            pintor.setBrush(QColor(28, 29, 32) if (encima or presionado) else QColor(15, 16, 17))
            pintor.setPen(QPen(QColor(110, 88, 52) if activo else QColor(52, 53, 57), 1))
            pintor.drawPath(forma)
            if redondo:
                pintor.setBrush(Qt.NoBrush)
                pintor.setPen(QPen(QColor(30, 31, 34), 1.6))
                pintor.drawEllipse(centro, r - 2.4, r - 2.4)
            if activo:
                if redondo:
                    pintor.setPen(QPen(_rgba(AMBAR, 200), 1.4))
                    pintor.setBrush(Qt.NoBrush)
                    pintor.drawEllipse(centro, r + 2.2, r + 2.2)
                else:
                    pintor.setPen(QPen(AMBAR, 2))
                    pintor.drawLine(QPointF(rect.left() + radio, rect.bottom() - 3), QPointF(rect.right() - radio, rect.bottom() - 3))
            color = AMBAR if activo else (COLOR_TEXTO if encima else QColor(189, 180, 160))
    elif m == "abismo":
        if principal or activo:
            halo = QRadialGradient(centro, max(rect.width(), rect.height()) * 0.8)
            halo.setColorAt(0, QColor(150, 200, 255, 60 if encima else 42))
            halo.setColorAt(1, QColor(150, 200, 255, 0))
            pintor.setBrush(halo)
            pintor.drawRect(rect.adjusted(-rect.width() * 0.3, -rect.height() * 0.5, rect.width() * 0.3, rect.height() * 0.5))
            cuerpo = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            cuerpo.setColorAt(0, QColor(191, 227, 255, 70))
            cuerpo.setColorAt(1, QColor(80, 130, 210, 30))
            pintor.setBrush(cuerpo)
            pintor.setPen(QPen(QColor(222, 236, 255, 215), 1))
            pintor.drawPath(forma)
            color = QColor(242, 248, 255)
        else:
            pintor.setBrush(QColor(20, 30, 52, 230) if (encima or presionado) else QColor(10, 16, 30, 220))
            pintor.setPen(QPen(_rgba(PLATA, 165 if encima else 100), 1))
            pintor.drawPath(forma)
            color = COLOR_TEXTO if encima else QColor(174, 187, 213)
        if not redondo and rect.width() > 70 and principal:      # rombitos a los lados del texto
            rombo(pintor, QPointF(rect.left() + 12, centro.y()), 3.2, LUZ_PALIDA)
            rombo(pintor, QPointF(rect.right() - 12, centro.y()), 3.2, LUZ_PALIDA)
    elif m == "piedra":
        if principal:
            pintor.setBrush(QColor(42, 36, 24))
            pintor.drawPath(forma.translated(0, 0 if presionado else 2.4))
            cuerpo = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            cuerpo.setColorAt(0, QColor(246, 216, 140) if encima else QColor(240, 207, 122))
            cuerpo.setColorAt(1, QColor(192, 143, 50))
            pintor.setBrush(cuerpo)
            pintor.setPen(QPen(ORO_OSCURO, 1))
            pintor.drawPath(forma)
            pintor.setPen(QPen(QColor(255, 250, 220, 140), 1))
            pintor.drawLine(QPointF(rect.left() + radio, rect.top() + 1.5), QPointF(rect.right() - radio, rect.top() + 1.5))
            color = QColor(42, 29, 8)
            if not redondo and rect.width() > 80:
                gema(pintor, QPointF(rect.left() + 13, centro.y()), 3.4)
                gema(pintor, QPointF(rect.right() - 13, centro.y()), 3.4)
        else:
            if not presionado:
                pintor.setBrush(QColor(0, 0, 0, 90))
                pintor.drawPath(forma.translated(0, 1.8))
            cara = QRadialGradient(centro - QPointF(r * 0.3, r * 0.4), max(rect.width(), rect.height()) * 0.8)
            cara.setColorAt(0, QColor(100, 96, 85) if encima else QColor(88, 85, 75))
            cara.setColorAt(1, QColor(50, 48, 42))
            pintor.setBrush(cara)
            pintor.setPen(QPen(PIEDRA_BORDE, 1.2))
            pintor.drawPath(forma)
            anillo = MUSGO if activo else QColor(184, 145, 63)
            pintor.setBrush(Qt.NoBrush)
            pintor.setPen(QPen(anillo, 1.8 if redondo else 1.1))
            if redondo:
                pintor.drawEllipse(centro, r - 1.6, r - 1.6)
            else:
                pintor.drawPath(forma_redondeada(rect.adjusted(2, 2, -2, -2), max(1.0, radio - 2)))
            if activo:
                halo = QRadialGradient(centro, r * 1.7)
                halo.setColorAt(0.55, QColor(143, 196, 90, 70))
                halo.setColorAt(1, QColor(143, 196, 90, 0))
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(halo)
                pintor.drawEllipse(centro, r * 1.7, r * 1.7)
            color = QColor(244, 227, 168) if (activo or encima) else QColor(217, 198, 144)
    pintor.restore()
    return color


# ---------------------------------------------------------------------------------------------------------
#  Interruptor, opción elegida, menú, filas y separadores
# ---------------------------------------------------------------------------------------------------------
def pintar_interruptor_material(pintor, pista, activo):
    """Un interruptor (pista = su rectángulo). Devuelve False en Estándar."""
    m = MATERIAL_ACTUAL
    if m == "vidrio":
        return False
    radio = pista.height() / 2
    d = pista.height() - 4
    x = pista.right() - 2 - d if activo else pista.left() + 2
    perilla = QRectF(x, pista.top() + 2, d, d)
    pintor.save()
    if m == "abismo":
        pintor.setPen(QPen(_rgba(PLATA, 150 if activo else 72), 0.9))
        pintor.setBrush(QColor(4, 7, 13, 200))
        pintor.drawRoundedRect(pista, radio, radio)
    else:
        pintar_pozo(pintor, pista, radio)
    pintor.setPen(Qt.NoPen)
    c = perilla.center()
    if m == "relieve":
        _halo(pintor, forma_redondeada(perilla, d / 2), QPointF(0.8, 1.2), QColor(0, 0, 0, 50), 2, 1.2)
        cara = QLinearGradient(perilla.topLeft(), perilla.bottomRight())
        cara.setColorAt(0, QColor(52, 53, 58))
        cara.setColorAt(1, QColor(32, 33, 36))
        pintor.setBrush(cara)
        pintor.drawEllipse(perilla)
        if activo:
            pintor.setBrush(QColor(255, 255, 255))
            pintor.drawEllipse(c, d * 0.13, d * 0.13)
    elif m == "camara":
        if activo:                                           # foquito ámbar del lado vacío
            luz = QPointF(pista.left() + radio, pista.center().y())
            pintor.setBrush(_rgba(AMBAR, 70))
            pintor.drawEllipse(luz, d * 0.32, d * 0.32)
            pintor.setBrush(AMBAR)
            pintor.drawEllipse(luz, d * 0.15, d * 0.15)
        cara = QRadialGradient(c - QPointF(d * 0.2, d * 0.25), d * 0.8)
        cara.setColorAt(0, QColor(241, 217, 166))
        cara.setColorAt(0.5, LATON)
        cara.setColorAt(1, LATON_OSCURO)
        pintor.setBrush(cara)
        pintor.setPen(QPen(QColor(11, 11, 12), 0.8))
        pintor.drawEllipse(perilla)
    elif m == "abismo":
        if activo:
            halo = QRadialGradient(c, d * 1.1)
            halo.setColorAt(0, QColor(170, 215, 255, 150))
            halo.setColorAt(1, QColor(170, 215, 255, 0))
            pintor.setBrush(halo)
            pintor.drawEllipse(c, d * 1.1, d * 1.1)
        cara = QRadialGradient(c - QPointF(d * 0.12, d * 0.15), d * 0.6)
        cara.setColorAt(0, QColor(255, 255, 255) if activo else QColor(86, 98, 122))
        cara.setColorAt(0.45, LUZ_PALIDA if activo else QColor(46, 56, 78))
        cara.setColorAt(1, QColor(76, 127, 200) if activo else QColor(28, 36, 56))
        pintor.setBrush(cara)
        pintor.drawEllipse(perilla.adjusted(1, 1, -1, -1))
    elif m == "piedra":
        gema(pintor, c, d * 0.46, activo)
    pintor.restore()
    return True


def pintar_opcion_elegida(pintor, celda):
    """La opción elegida de un control de segmentos. Devuelve el color de su texto, o None en Estándar."""
    m = MATERIAL_ACTUAL
    if m == "vidrio":
        return None
    radio = celda.height() / 2
    pintor.save()
    pintor.setPen(Qt.NoPen)
    if m == "relieve":
        forma = forma_redondeada(celda, radio)
        _halo(pintor, forma, QPointF(1.6, 2.2), QColor(0, 0, 0, 36), 3, 1.4)
        cara = QLinearGradient(celda.topLeft(), celda.bottomRight())
        cara.setColorAt(0, QColor(48, 49, 54))
        cara.setColorAt(1, QColor(34, 35, 38))
        pintor.setBrush(cara)
        pintor.setPen(QPen(QColor(255, 255, 255, 10), 0.8))
        pintor.drawPath(forma)
        color = QColor(255, 255, 255)
    elif m == "camara":
        pintor.setBrush(_rgba(AMBAR, 20))
        pintor.drawRoundedRect(celda, 3, 3)
        pintor.setPen(QPen(AMBAR, 1.6))
        pintor.drawLine(QPointF(celda.center().x() - 7, celda.bottom() - 1.5), QPointF(celda.center().x() + 7, celda.bottom() - 1.5))
        color = AMBAR
    elif m == "abismo":
        y = celda.bottom() - 2
        pintor.setPen(QPen(_rgba(LUZ_PALIDA, 220), 1))
        pintor.drawLine(QPointF(celda.left() + celda.width() * 0.2, y), QPointF(celda.right() - celda.width() * 0.2, y))
        rombo(pintor, QPointF(celda.center().x(), y), 2.8, LUZ_PALIDA)
        color = QColor(242, 248, 255)
    else:
        forma = forma_redondeada(celda, min(radio, 5))
        cara = QLinearGradient(celda.topLeft(), celda.bottomLeft())
        cara.setColorAt(0, QColor(240, 207, 122))
        cara.setColorAt(1, QColor(192, 143, 50))
        pintor.setBrush(cara)
        pintor.setPen(QPen(ORO_OSCURO, 0.8))
        pintor.drawPath(forma)
        color = QColor(42, 29, 8)
    pintor.restore()
    return color


def pintar_eleccion_menu(pintor, caja):
    """La sección elegida en el menú de Ajustes. Devuelve el color de su texto, o None en Estándar."""
    m = MATERIAL_ACTUAL
    if m == "vidrio":
        return None
    pintor.save()
    pintor.setPen(Qt.NoPen)
    if m == "relieve":
        pintar_pozo(pintor, caja, 12)
        color = QColor(255, 255, 255)
    elif m == "camara":
        pintor.setBrush(_rgba(AMBAR, 18))
        pintor.drawRect(caja)
        pintor.setBrush(AMBAR)
        pintor.drawRect(QRectF(caja.left(), caja.top() + 8, 2, caja.height() - 16))
        color = AMBAR
    elif m == "abismo":
        luz = QLinearGradient(caja.topLeft(), caja.topRight())
        luz.setColorAt(0, QColor(120, 170, 240, 46))
        luz.setColorAt(1, QColor(120, 170, 240, 0))
        pintor.setBrush(luz)
        pintor.drawRect(caja)
        rombo(pintor, QPointF(caja.left() + 7, caja.center().y()), 3, LUZ_PALIDA)
        color = QColor(242, 248, 255)
    else:
        cara = QLinearGradient(caja.topLeft(), caja.bottomLeft())
        cara.setColorAt(0, QColor(240, 207, 122))
        cara.setColorAt(1, QColor(192, 143, 50))
        pintor.setBrush(cara)
        pintor.setPen(QPen(ORO_OSCURO, 0.8))
        pintor.drawRoundedRect(caja, 5, 5)
        color = QColor(42, 29, 8)
    pintor.restore()
    return color


def pintar_fila_material(pintor, caja):
    """El fondo de una fila de Ajustes. Devuelve False en Estándar."""
    m = MATERIAL_ACTUAL
    if m == "vidrio":
        return False
    pintor.save()
    if m == "relieve":
        forma = forma_redondeada(caja, 14)
        _halo(pintor, forma, QPointF(2.5, 3), QColor(0, 0, 0, 22), 3, 1.8)
        _halo(pintor, forma, QPointF(-1.6, -1.6), QColor(255, 255, 255, 4), 3, 1.4)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(33, 34, 38))
        pintor.drawPath(forma)
    else:
        pintar_separador_material(pintor, QPointF(caja.left() + 6, caja.bottom() + 2), QPointF(caja.right() - 6, caja.bottom() + 2),
                                  sencillo=True)
    pintor.restore()
    return True


def pintar_separador_material(pintor, desde, hasta, sencillo=False):
    """Una línea que separa (horizontal o vertical). sencillo: sin adornos (entre filas). False en Estándar."""
    m = MATERIAL_ACTUAL
    if m == "vidrio":
        return False
    vertical = abs(hasta.x() - desde.x()) < abs(hasta.y() - desde.y())
    corre = QPointF(1, 0) if vertical else QPointF(0, 1)
    pintor.save()
    if m == "relieve":
        pintor.setPen(QPen(QColor(0, 0, 0, 120), 1))
        pintor.drawLine(desde, hasta)
        pintor.setPen(QPen(QColor(255, 255, 255, 12), 1))
        pintor.drawLine(desde + corre, hasta + corre)
    elif m == "camara":
        linea = QLinearGradient(desde, hasta)
        linea.setColorAt(0, _rgba(LATON, 0))
        linea.setColorAt(0.2, _rgba(LATON, 40 if sencillo else 130))
        linea.setColorAt(0.8, _rgba(LATON, 40 if sencillo else 130))
        linea.setColorAt(1, _rgba(LATON, 0))
        pintor.setPen(QPen(QBrush(linea), 1))
        pintor.drawLine(desde, hasta)
    elif m == "abismo":
        linea = QLinearGradient(desde, hasta)
        linea.setColorAt(0, _rgba(PLATA, 0))
        linea.setColorAt(0.5, _rgba(PLATA, 50 if sencillo else 120))
        linea.setColorAt(1, _rgba(PLATA, 0))
        pintor.setPen(QPen(QBrush(linea), 1))
        pintor.drawLine(desde, hasta)
        if not sencillo:
            medio = (desde + hasta) / 2
            rombo(pintor, medio, 3.4, LUZ_PALIDA)
            paso = QPointF(0, 9) if vertical else QPointF(9, 0)
            rombo(pintor, medio - paso, 2.2, PLATA, False)
            rombo(pintor, medio + paso, 2.2, PLATA, False)
    else:
        pintor.setPen(QPen(QColor(0, 0, 0, 120), 1))
        pintor.drawLine(desde, hasta)
        pintor.setPen(QPen(QColor(255, 240, 200, 20), 1))
        pintor.drawLine(desde + corre, hasta + corre)
    pintor.restore()
    return True
