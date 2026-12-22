"""El material de cada estilo: cómo se pintan paneles, islas, botones, pistas, interruptores y separadores.
(Parte de Brooh; ver docs/arquitectura.md → «Materiales».)

Cada estilo tiene un MATERIAL (temas.py → VARIANTES[...]["material"]):
    laca    → Original: puertas negras sin orillas y, abajo, una tira de luz azul que alumbra lo que tiene debajo
    vidrio  → Estándar: lo pinta cada archivo como siempre (aquí las funciones devuelven False o None)
    relieve → negro en relieve: lo que tocas sobresale (sombra oscura abajo, luz arriba) y lo elegido se hunde
    tela    → radio de hoy: grafito cálido, canto de aluminio satinado, cuero caramelo en la barra y naranja para lo elegido
    abismo  → caverna: marco de plata con filigrana en las esquinas, luz pálida que brilla
    piedra  → templo: piedra con grano, filo de oro, remaches y gemas

Las funciones que pintan una pieza devuelven False (o None) en Estándar: así quien las llama hace
    if not pintar_superficie(...):
        ...lo de siempre...
y el estilo original no cambia."""
import functools

from comun import *
from ajustes import *
from utilidades import *
from temas import *
from dibujos import *
from dibujos import _azar_fijo

registrar_tema(globals())          # recibe MATERIAL_ACTUAL y los colores cuando cambias de estilo


def guardada(aire):
    """Para las piezas que solo dependen de su rect y sus opciones: se dibujan una vez y después se pegan.
    aire: cuánto se salen su sombra o su halo del rect (un número, o una función del rect)."""
    def envolver(pintar):
        @functools.wraps(pintar)
        def pieza(pintor, rect, *opciones, **otras):
            if MATERIAL_ACTUAL == "vidrio":
                return pintar(pintor, rect, *opciones, **otras)
            return dibujo_guardado(pintor, (pintar.__name__, opciones, tuple(otras.items())), rect,
                                   aire(rect) if callable(aire) else aire, lambda p: pintar(p, rect, *opciones, **otras))
        return pieza
    return envolver


# Colores fijos de cada material (los del tema viven en temas.py; estos son del «objeto»: aluminio, plata, oro...)
ALUMINIO, ALUMINIO_OSCURO, NARANJA = QColor(226, 222, 215), QColor(150, 146, 139), QColor(255, 146, 84)
PLATA, LUZ_PALIDA = QColor(196, 210, 235), QColor(191, 227, 255)
COBALTO, COBALTO_HONDO, LED = QColor(62, 116, 255), QColor(34, 78, 220), QColor(206, 224, 255)
ORO, ORO_OSCURO, MUSGO, PIEDRA_BORDE = QColor(217, 173, 79), QColor(107, 77, 22), QColor(143, 196, 90), QColor(31, 30, 26)

# Qué tan redondas son las esquinas en cada material (None = la mitad del alto: una pastilla)
RADIO_VENTANA = {"laca": 26, "vidrio": 22, "relieve": 26, "tela": 22, "abismo": 6, "piedra": 10}
RADIO_BOTON_MATERIAL = {"laca": None, "vidrio": None, "relieve": None, "tela": None, "abismo": 2, "piedra": 6}
RADIO_ISLA = {"laca": 30, "vidrio": 28, "relieve": 28, "tela": 26, "abismo": 22, "piedra": 22}        # ya extendidas


def material():
    return MATERIAL_ACTUAL


def radio_isla(rect):
    """Las islas flotan: de chiquitas son una pastilla, como la del iPhone, y al crecer una tarjeta muy redonda."""
    return min(rect.width() / 2, rect.height() / 2, RADIO_ISLA[MATERIAL_ACTUAL])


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
    pasos = capas if capas < 4 else min(16, 3 * capas)       # las sombras grandes, en más pasos: se apagan sin que se noten escalones
    for i in range(pasos, 0, -1):
        tono = color if pasos == capas else _rgba(color, round(2 * color.alpha() * capas / pasos * (1 - i / (pasos + 1))))
        lapiz = QPen(tono, ancho * capas * i / pasos)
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
#  Adornos sueltos: remaches, filigrana, rombos, gemas
# ---------------------------------------------------------------------------------------------------------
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


def luz_de_abajo(pintor, rect, radio, fuerza=1.0, color=None):
    """La lucecita de la orilla de abajo (de Brooh, sus islas y su pantalla), hecha con el material de cada estilo. fuerza sube
    con la música. Todas comparten centro y largo; lo que cambia es de dónde sale la luz.
    Late todo el tiempo, así que cada nivel de fuerza se dibuja una vez y después se pega: de a 0.04 no se nota el escalón."""
    fuerza = round(limitar(fuerza, 0, 1.6) / 0.04) * 0.04
    franja = QRectF(rect.left(), rect.bottom() - 18, rect.width(), 18)       # solo se guarda la orilla, no toda la pieza
    dibujo_guardado(pintor, ("luz", radio, rect.height(), round(fuerza, 2), color.rgba() if color else None), franja, 13,
                    lambda p: _luz_de_abajo(p, rect, radio, fuerza, color))


def largo_de_luz(rect, radio):
    """Hasta dónde llega la luz de abajo a cada lado del centro: se apaga antes de las esquinas."""
    return max(7.0, min(rect.width() * 0.36, rect.width() / 2 - radio * 0.6))


def _luz_de_abajo(pintor, rect, radio, fuerza, color):
    largo = largo_de_luz(rect, radio)
    pintor.save()
    pintor.setPen(Qt.NoPen)
    if MATERIAL_ACTUAL == "vidrio":                              # sigue la curva del vidrio: necesita su forma completa
        _luz_de_canto(pintor, rect, radio, color or COLOR_LUZ, fuerza)
    pintor.translate(rect.center().x(), rect.bottom())
    LUCES[MATERIAL_ACTUAL](pintor, largo, color, fuerza)
    pintor.restore()


def _luz_de_canto(pintor, rect, radio, color, fuerza):
    """Estándar: la luz viaja por dentro del vidrio y se le escapa por el canto de abajo, hasta donde empieza a subir la curva."""
    pintor.save()
    pintor.setClipRect(QRectF(rect.left(), rect.bottom() - min(16.0, rect.height() * 0.45), rect.width(), 20), Qt.IntersectClip)
    canto = QLinearGradient(rect.left(), 0, rect.right(), 0)
    for donde, alfa in ((0, 0), (0.14, 70), (0.5, 255), (0.86, 70), (1, 0)):
        canto.setColorAt(donde, _rgba(color.lighter(125), alfa * min(1.0, fuerza)))
    pintor.setPen(QPen(QBrush(canto), 1.5))
    pintor.setBrush(Qt.NoBrush)
    pintor.drawPath(forma_redondeada(rect.adjusted(0.8, 0.8, -0.8, -0.8), max(2.0, radio - 0.8)))
    pintor.restore()


def _luz_vidrio(pintor, largo, color, fuerza):
    _resplandor(pintor, largo, color or COLOR_LUZ, fuerza, ((6.0, 50), (-17.0, 62)))   # se queda más adentro del vidrio que afuera


def celdas_ranura(largo):
    """Los LED de la ranura de Relieve, de izquierda a derecha. Siempre son impares: hay uno en medio."""
    medio = min(30.0, largo * 0.72)
    mitad = int((medio - 2.6) / 4)
    for i in range(-mitad, mitad + 1):
        yield QRectF(4 * i - 1.5, -3.3, 3, 1.8)


def _luz_ranura(pintor, largo, color, fuerza):
    """Relieve: una fila de LED blancos al fondo de una ranura, como el medidor de un equipo de sonido."""
    color, medio = color or COLOR_LUZ, min(30.0, largo * 0.72)
    _resplandor(pintor, medio * 1.3, color, fuerza, ((7.0, 42), (-9.0, 26)))
    ranura = QRectF(-medio, -4.2, 2 * medio, 3.6)                # pegada a la orilla: no toca ni los ojos ni las letras
    pintor.setBrush(QColor(255, 255, 255, 26))                   # el canto de abajo de la ranura recibe la luz
    pintor.drawRoundedRect(ranura.translated(0, 0.8), 1.8, 1.8)
    pintor.setBrush(QColor(8, 8, 10))
    pintor.drawRoundedRect(ranura, 1.8, 1.8)
    for celda in celdas_ranura(largo):
        pintor.setBrush(_rgba(color, (235 - 175 * abs(celda.center().x()) / medio) * min(1.0, fuerza)))
        pintor.drawRoundedRect(celda, 0.9, 0.9)


def _luz_dial(pintor, largo, color, fuerza):
    """Analógico: el dial encendido de la radio, con una marca cada 5 y una más alta cada 20."""
    color = color or NARANJA
    _resplandor(pintor, largo, color, fuerza, ((8.0, 70), (-9.0, 26)))
    for k in range(-int(largo / 5), int(largo / 5) + 1):
        vivo, alto = 1 - 0.75 * (abs(5 * k) / largo) ** 2, 4.4 if k % 4 == 0 else 2.8
        pintor.setBrush(_rgba(color, 235 * vivo * min(1.0, 0.35 + fuerza) * (1 if k % 4 == 0 else 0.7)))
        pintor.drawRoundedRect(QRectF(5 * k - 0.6, -1.6 - alto, 1.2, alto), 0.6, 0.6)


def _luz_plancton(pintor, largo, color, fuerza):
    """Abismo: un rombo engarzado del que salen dos hilos de luz, con plancton que brilla a su alrededor."""
    color = color or LUZ_PALIDA
    _resplandor(pintor, largo, QColor(120, 176, 255), fuerza, ((12.0, 105), (-14.0, 44)))
    hilo = QLinearGradient(-largo, 0, largo, 0)
    for donde, alfa in ((0, 0), (0.5, 235), (1, 0)):
        hilo.setColorAt(donde, _rgba(color, alfa * min(1.0, fuerza)))
    pintor.setBrush(hilo)
    pintor.drawPolygon(QPolygonF([QPointF(-largo, -0.6), QPointF(0, -1.9), QPointF(largo, -0.6), QPointF(0, 0.7)]))
    for x, y, tam, alfa in ((-0.74, -3.4, 1.1, 90), (-0.5, -2.4, 0.7, 60), (-0.26, -3.6, 0.9, 75), (0.26, -2.4, 0.9, 75),
                            (0.5, -3.6, 0.7, 60), (0.74, -2.4, 1.1, 90)):
        pintor.setBrush(_rgba(color, alfa * min(1.6, fuerza)))
        pintor.drawEllipse(QPointF(largo * x, y), tam, tam)
    rombo(pintor, QPointF(0, -0.6), 2.7 if largo < 60 else 3.4, _rgba(color, 255 * min(1.0, 0.4 + fuerza)))


def puntos_grieta(largo):
    """Por dónde pasa la grieta de Ruinas: siempre igual para el mismo largo."""
    tramos, hondo = max(4, round(2 * largo / 8)), min(1.0, largo / 26)                           # en lo chiquito, casi recta
    return [QPointF(-largo + 2 * largo * i / tramos + (5 * _azar_fijo(i, 31) - 2.5) * hondo * (0 < i < tramos),
                    -1.9 + (3.2 * _azar_fijo(i, 32) - 1.6) * hondo) for i in range(tramos + 1)]


def _luz_grieta(pintor, largo, color, fuerza):
    """Ruinas: la piedra se rajó y por la grieta se escapa la luz dorada de adentro del templo."""
    color, hondo, puntos = color or ORO, min(1.0, largo / 26), puntos_grieta(largo)
    _resplandor(pintor, largo, color, fuerza, ((9.0, 84), (-11.0, 40)))
    grieta = QPainterPath(puntos[0])
    for i, punto in enumerate(puntos[1:], 1):
        grieta.lineTo(punto)
        if hondo == 1 and i % 4 == 2:                       # de vez en cuando se abre una ramita hacia arriba
            grieta.lineTo(punto + QPointF(5 * _azar_fijo(i, 33) - 2.5, -1.8))
            grieta.moveTo(punto)
    pintor.setBrush(Qt.NoBrush)
    for ancho, tono, alfa in ((3.0, QColor(18, 13, 5), 190), (2.0, color, 200), (0.9, QColor(255, 240, 190), 255)):
        fuerte = 1.0 if ancho > 2.5 else min(1.0, fuerza)       # la raja siempre está; la luz de adentro es la que late
        luz = QLinearGradient(-largo, 0, largo, 0)
        for donde, cuanto in ((0, 0), (0.22, 0.75), (0.5, 1), (0.78, 0.75), (1, 0)):
            luz.setColorAt(donde, _rgba(tono, alfa * cuanto * fuerte))
        pintor.setPen(QPen(QBrush(luz), ancho, Qt.SolidLine, Qt.RoundCap, Qt.MiterJoin))
        pintor.drawPath(grieta)


def _luz_tira(pintor, largo, color, fuerza):
    """Original: la luz que llevan debajo los muebles de cocina. Una línea fina en la orilla de abajo y lo que alumbra hacia
    el piso. Se apaga antes de las esquinas."""
    color = color or COBALTO
    linea = QLinearGradient(-largo, 0, largo, 0)
    for donde, tono, alfa in ((0, color, 0), (0.25, color, 170), (0.5, LED, 255), (0.75, color, 170), (1, color, 0)):
        linea.setColorAt(donde, _rgba(tono, alfa * min(1.0, fuerza)))
    pintor.fillRect(QRectF(-largo, -1.7, 2 * largo, 1.7), linea)
    _resplandor(pintor, largo, color, fuerza, ((9.0, 120), (-13.0, 46)))     # hacia abajo alumbra; hacia adentro solo se refleja


LUCES = {"laca": _luz_tira, "vidrio": _luz_vidrio, "relieve": _luz_ranura, "tela": _luz_dial, "abismo": _luz_plancton,
         "piedra": _luz_grieta}


def _resplandor(pintor, largo, color, fuerza, capas):
    """Lo que alumbra una luz puesta en (0, 0). capas: (alto, alfa); alto negativo = hacia arriba."""
    for alto, alfa in capas:
        luz = QRadialGradient(0, 0, largo)
        luz.setColorAt(0, _rgba(color, alfa * min(1.6, fuerza)))
        luz.setColorAt(0.5, _rgba(color, alfa * 0.35 * min(1.6, fuerza)))
        luz.setColorAt(1, _rgba(color, 0))
        pintor.save()
        pintor.scale(1, alto / largo)
        pintor.fillRect(QRectF(-largo, 0, 2 * largo, largo), luz)
        pintor.restore()


def _filo(pintor, forma, rect, color, desde, hasta, ancho=1.0):
    """El contorno de una pieza, con la luz cambiando de arriba (desde) a abajo (hasta)."""
    filo = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    filo.setColorAt(0, _rgba(color, desde))
    filo.setColorAt(1, _rgba(color, hasta))
    pintor.setBrush(Qt.NoBrush)
    pintor.setPen(QPen(QBrush(filo), ancho))
    pintor.drawPath(forma)


# ---------------------------------------------------------------------------------------------------------
#  Superficies: ventanas, islas, tarjetas, la barra de botones
# ---------------------------------------------------------------------------------------------------------
def pintar_superficie(pintor, rect, radio, tipo="ventana"):
    """El cuerpo de una pieza con el material del estilo. tipo: ventana, isla, tarjeta o barra.
    Devuelve su forma (QPainterPath), o None en Estándar (el que llama pinta la suya)."""
    if MATERIAL_ACTUAL == "vidrio":
        return None
    dibujo_guardado(pintor, ("superficie", radio, tipo), rect, 26, lambda p: _pintar_superficie(p, rect, radio, tipo))
    return forma_redondeada(rect, radio)


def _pintar_superficie(pintor, rect, radio, tipo):
    m = MATERIAL_ACTUAL
    forma = forma_redondeada(rect, radio)
    arriba, abajo = _colores_de(tipo)
    grande = tipo in ("ventana", "tarjeta") and rect.width() > 120 and rect.height() > 80
    isla = tipo == "isla"
    pintor.save()
    pintor.setPen(Qt.NoPen)
    if m == "laca":
        if tipo == "barra":                                  # la cubierta donde se apoyan los botones
            pintor.setBrush(QColor(5, 7, 12, 200))
            pintor.drawPath(forma)
            _filo(pintor, forma, rect, QColor(0, 0, 0), 120, 0)
            _filo(pintor, forma, rect, LED, 0, 30)
            pintor.restore()
            return
        if isla:
            _halo(pintor, forma, QPointF(0, 5), QColor(0, 0, 0, 16), 5, 2.6)
        elif tipo == "ventana":                              # más grande: su sombra es más ancha y más suave
            _halo(pintor, forma, QPointF(0, 6), QColor(0, 0, 0, 9), 9, 2.7)
        cuerpo = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        cuerpo.setColorAt(0, arriba)
        cuerpo.setColorAt(1, abajo)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(cuerpo)
        pintor.drawPath(forma)
        _filo(pintor, forma, rect, LED, 46, 10)              # sin orilla: solo la luz que le pega en el canto
        if isla:                                             # el brillo de la laca: una franja de luz arriba
            pintor.setPen(QPen(QColor(255, 255, 255, 34), 1.4, Qt.SolidLine, Qt.RoundCap))
            pintor.drawLine(QPointF(rect.left() + radio * 1.1, rect.top() + 2.2), QPointF(rect.right() - radio * 1.1, rect.top() + 2.2))
        if tipo != "tarjeta":
            luz_de_abajo(pintor, rect, radio)
    elif m == "relieve":
        if tipo == "barra":                                  # la barra de botones va hundida: los botones salen de ella
            pintor.setBrush(QColor(24, 24, 27))
            pintor.drawPath(forma)
            _sombra_interior(pintor, forma, QColor(0, 0, 0), QColor(255, 255, 255), 0.9)
            pintor.restore()
            return
        _halo(pintor, forma, QPointF(4, 5.5), QColor(0, 0, 0, 18), 5, 2.6)
        _halo(pintor, forma, QPointF(-3, -3), QColor(255, 255, 255, 5), 4, 2.2)
        cuerpo = QLinearGradient(rect.topLeft(), rect.bottomRight())
        cuerpo.setColorAt(0, arriba.lighter(104))
        cuerpo.setColorAt(1, abajo)
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(QColor(255, 255, 255, 9), 1))
        pintor.drawPath(forma)
        if isla:                                             # una ranura maquinada: sombra y luz, una junto a otra
            ranura = forma_redondeada(rect.adjusted(3.5, 3.5, -3.5, -3.5), max(2.0, radio - 3.5))
            pintor.setBrush(Qt.NoBrush)
            pintor.setPen(QPen(QColor(0, 0, 0, 60), 1))
            pintor.drawPath(ranura)
            pintor.setPen(QPen(QColor(255, 255, 255, 16), 1))
            pintor.drawPath(ranura.translated(0, 1))
    elif m == "tela":
        if tipo == "barra":                                  # la franja de cuero donde se apoyan los botones
            cuero = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            cuero.setColorAt(0, QColor(112, 71, 45))
            cuero.setColorAt(1, QColor(84, 52, 33))
            pintor.setBrush(cuero)
            pintor.drawPath(forma)
            _sombra_interior(pintor, forma, QColor(0, 0, 0), QColor(255, 226, 200), 0.3)
            pintor.restore()
            return
        _halo(pintor, forma, QPointF(0, 6), QColor(0, 0, 0, 16), 4, 3)
        cuerpo = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        cuerpo.setColorAt(0, arriba)
        cuerpo.setColorAt(1, abajo)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(cuerpo)
        pintor.drawPath(forma)
        _filo(pintor, forma, rect, ALUMINIO, 170 if isla else 130, 34)     # el canto de aluminio: la luz le cae de arriba
    elif m == "abismo":
        if not isla:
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
        if grande:
            t = 30 if tipo == "ventana" else 22
            for x, gx in ((rect.left() - 4, 1), (rect.right() + 4, -1)):
                for y, gy in ((rect.top() - 4, 1), (rect.bottom() + 4, -1)):
                    filigrana(pintor, QPointF(x, y), t, gx, gy)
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
        if isla:
            _filo(pintor, forma_redondeada(rect.adjusted(3, 3, -3, -3), max(2.0, radio - 3)), rect, ORO, 50, 190, 1.2)
        elif tipo != "barra":
            interior = forma_redondeada(rect.adjusted(6, 6, -6, -6), max(2.0, radio - 4))
            pintor.setPen(QPen(_rgba(ORO, 110), 1))
            pintor.drawPath(interior)
        if grande:
            for x, y in ((rect.left() + 3.5, rect.top() + 3.5), (rect.right() - 3.5, rect.top() + 3.5),
                         (rect.left() + 3.5, rect.bottom() - 3.5), (rect.right() - 3.5, rect.bottom() - 3.5)):
                remache(pintor, QPointF(x, y), 3.8 if tipo == "ventana" else 3.0)
        if isla and rect.width() > 60:                       # en las islas, musgo en dos esquinas opuestas
            for c, largo, giro, color in ((QPointF(rect.left() + radio * 0.55, rect.bottom() - 1), 9, -30, QColor(110, 154, 68)),
                                          (QPointF(rect.left() + radio * 0.55 + 7, rect.bottom() + 1), 7, 10, QColor(143, 196, 90)),
                                          (QPointF(rect.right() - radio * 0.6, rect.top() + 1), 9, 205, QColor(94, 138, 58))):
                hoja(pintor, c, largo, giro, color)
        if tipo == "ventana":                                 # un poco de musgo en dos esquinas
            for c, largo, giro, color in ((QPointF(rect.left() + 10, rect.bottom() - 3), 15, -25, QColor(110, 154, 68)),
                                          (QPointF(rect.left() + 22, rect.bottom() + 1), 11, 15, QColor(143, 196, 90)),
                                          (QPointF(rect.right() - 12, rect.top() + 3), 14, 200, QColor(94, 138, 58))):
                hoja(pintor, c, largo, giro, color)
    if isla and m != "laca":                                  # la de Original ya va arriba: también la llevan sus ventanas
        luz_de_abajo(pintor, rect, radio)
    pintor.restore()


def pintar_capa_pantalla(pintor, forma, rect, tiempo, centro_luz=None, colgada=True):
    """Encima de la pantalla de Brooh (y de la ventanilla): el acabado del material, en vez del vidrio.
    colgada: pegada a la orilla de arriba (en un costado no lo está).
    Devuelve False en Estándar (ahí se pinta el vidrio de siempre)."""
    if MATERIAL_ACTUAL == "vidrio":
        luz_de_abajo(pintor, rect, 30)
        return False
    luz = centro_luz and (round(centro_luz.x() - rect.x(), 1), round(centro_luz.y() - rect.y(), 1))
    dibujo_guardado(pintor, ("capa", luz, colgada), rect, 10, lambda p: _pintar_capa_pantalla(p, forma, rect, tiempo, centro_luz, colgada),
                    int(tiempo * 10) if luz else 0)          # solo respira la luz, y despacio
    pintar_ambiente(pintor, rect, tiempo, forma)
    return True


def _pintar_capa_pantalla(pintor, forma, rect, tiempo, centro_luz, colgada):
    m = MATERIAL_ACTUAL
    if m == "laca":                                          # su tira de luz: alumbra hacia abajo, fuera de la pantalla
        luz_de_abajo(pintor, rect, 30)
    pintor.save()
    pintor.setClipPath(forma, Qt.IntersectClip)
    pintor.setPen(Qt.NoPen)
    if m == "relieve":                                       # un filo de luz arriba-izquierda, sombra abajo
        _sombra_interior(pintor, forma, QColor(0, 0, 0), QColor(255, 255, 255), 0.35)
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
        pintor.drawPath(forma_redondeada(rect.adjusted(6, 4 if colgada else 6, -6, -6), 22, colgada))
    if centro_luz is not None and COLOR_BRILLO_OJOS is not None:      # la luz que respira detrás de los ojos
        respira = 0.75 + 0.25 * math.sin(tiempo * 1.6)
        luz = QRadialGradient(centro_luz, min(rect.width(), rect.height()) * 0.75)
        luz.setColorAt(0, con_transparencia(COLOR_BRILLO_OJOS, int((38 if m in ("abismo", "laca") else 24) * respira)))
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
    if m != "laca":                                           # la luz de su orilla, encima del marco
        luz_de_abajo(pintor, rect, 30)


# ---------------------------------------------------------------------------------------------------------
#  Pistas hundidas (canal de los segmentos, interruptores, deslizadores, cajas de texto)
# ---------------------------------------------------------------------------------------------------------
@guardada(3)
def pintar_pozo(pintor, rect, radio):
    """Un canal hundido. Devuelve False en Estándar."""
    m = MATERIAL_ACTUAL
    if m == "vidrio":
        return False
    forma = forma_redondeada(rect, radio)
    pintor.save()
    pintor.setPen(Qt.NoPen)
    if m == "laca":
        pintor.setBrush(QColor(4, 6, 11, 190))
        pintor.drawPath(forma)
        _filo(pintor, forma, rect, LED, 8, 34)
    elif m == "relieve":
        pintor.setBrush(QColor(24, 24, 27))
        pintor.drawPath(forma)
        _sombra_interior(pintor, forma, QColor(0, 0, 0), QColor(255, 255, 255))
    elif m == "tela":
        pintor.setBrush(QColor(24, 23, 22))
        pintor.drawPath(forma)
        _sombra_interior(pintor, forma, QColor(0, 0, 0), QColor(255, 246, 236), 0.7)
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
@guardada(lambda rect: 14 + max(rect.width() * 0.3, rect.height() * 0.5))      # el halo del botón principal en Abismo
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
    if m == "laca":
        azul = principal or activo
        if azul and not presionado:                          # alumbra lo que tiene debajo
            _halo(pintor, forma, QPointF(0, 3), _rgba(COBALTO, 26 if encima else 17), 4, 2.6)
            pintor.setPen(Qt.NoPen)
        arriba, abajo = ((COBALTO, COBALTO_HONDO) if azul else (QColor(38, 50, 78), QColor(26, 35, 57)) if encima
                         else (QColor(25, 31, 46), QColor(16, 20, 31)))
        cuerpo = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        cuerpo.setColorAt(0, arriba.lighter(112) if azul and encima else arriba)
        cuerpo.setColorAt(1, abajo)
        pintor.setBrush(abajo if presionado else cuerpo)
        pintor.drawPath(forma)
        _filo(pintor, forma, rect, LED, 90 if azul else 34, 12)
        color = QColor(255, 255, 255) if azul or encima else QColor(188, 200, 226)
    elif m == "relieve":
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
    elif m == "tela":
        if principal or activo:
            cuerpo = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            cuerpo.setColorAt(0, NARANJA.darker(108) if presionado else NARANJA.lighter(112 if encima else 106))
            cuerpo.setColorAt(1, NARANJA.darker(116))
            pintor.setBrush(cuerpo)
            pintor.drawPath(forma)
            color = QColor(36, 17, 6)
        else:                                                # sirve igual sobre el cuero que sobre el grafito
            pintor.setBrush(QColor(255, 246, 236, 38) if encima or presionado else QColor(0, 0, 0, 74))
            pintor.drawPath(forma)
            color = COLOR_TEXTO if encima else QColor(226, 220, 211)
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
@guardada(8)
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
    elif m == "laca" and activo:
        pintar_boton_material.__wrapped__(pintor, pista, principal=True)
    else:
        pintar_pozo(pintor, pista, radio)
    pintor.setPen(Qt.NoPen)
    c = perilla.center()
    if m == "laca":
        pintor.setBrush(QColor(0, 0, 0, 70))
        pintor.drawEllipse(perilla.translated(0, 0.8))
        pintor.setBrush(QColor(255, 255, 255) if activo else QColor(134, 148, 178))
        pintor.drawEllipse(perilla)
    elif m == "relieve":
        _halo(pintor, forma_redondeada(perilla, d / 2), QPointF(0.8, 1.2), QColor(0, 0, 0, 50), 2, 1.2)
        cara = QLinearGradient(perilla.topLeft(), perilla.bottomRight())
        cara.setColorAt(0, QColor(52, 53, 58))
        cara.setColorAt(1, QColor(32, 33, 36))
        pintor.setBrush(cara)
        pintor.drawEllipse(perilla)
        if activo:
            pintor.setBrush(QColor(255, 255, 255))
            pintor.drawEllipse(c, d * 0.13, d * 0.13)
    elif m == "tela":
        if activo:
            pintor.setBrush(NARANJA)
            pintor.drawRoundedRect(pista, radio, radio)
        cara = QLinearGradient(perilla.topLeft(), perilla.bottomLeft())
        cara.setColorAt(0, QColor(252, 250, 246))
        cara.setColorAt(1, ALUMINIO if activo else ALUMINIO_OSCURO)
        pintor.setBrush(cara)
        pintor.setPen(QPen(QColor(0, 0, 0, 60), 0.8))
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


@guardada(8)
def pintar_opcion_elegida(pintor, celda):
    """La opción elegida de un control de segmentos. Devuelve el color de su texto, o None en Estándar."""
    m = MATERIAL_ACTUAL
    if m == "vidrio":
        return None
    radio = celda.height() / 2
    pintor.save()
    pintor.setPen(Qt.NoPen)
    if m == "laca":
        forma = forma_redondeada(celda, radio)
        cara = QLinearGradient(celda.topLeft(), celda.bottomLeft())
        cara.setColorAt(0, QColor(38, 54, 96))
        cara.setColorAt(1, QColor(24, 35, 66))
        pintor.setBrush(cara)
        pintor.drawPath(forma)
        _filo(pintor, forma, celda, LED, 40, 10)
        luz_de_abajo(pintor, celda, radio, 0.8)
        color = QColor(255, 255, 255)
    elif m == "relieve":
        forma = forma_redondeada(celda, radio)
        _halo(pintor, forma, QPointF(1.6, 2.2), QColor(0, 0, 0, 36), 3, 1.4)
        cara = QLinearGradient(celda.topLeft(), celda.bottomRight())
        cara.setColorAt(0, QColor(48, 49, 54))
        cara.setColorAt(1, QColor(34, 35, 38))
        pintor.setBrush(cara)
        pintor.setPen(QPen(QColor(255, 255, 255, 10), 0.8))
        pintor.drawPath(forma)
        color = QColor(255, 255, 255)
    elif m == "tela":
        pintor.setBrush(_rgba(NARANJA, 44))
        pintor.drawPath(forma_redondeada(celda, radio))
        color = NARANJA.lighter(114)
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


@guardada(3)
def pintar_eleccion_menu(pintor, caja):
    """La sección elegida en el menú de Ajustes. Devuelve el color de su texto, o None en Estándar."""
    m = MATERIAL_ACTUAL
    if m == "vidrio":
        return None
    pintor.save()
    pintor.setPen(Qt.NoPen)
    if m == "laca":                                          # la tira, de pie a la izquierda, y la pared que alumbra
        luz = QLinearGradient(caja.topLeft(), caja.topRight())
        luz.setColorAt(0, _rgba(COBALTO, 105))
        luz.setColorAt(1, _rgba(COBALTO, 12))
        pintor.setBrush(luz)
        pintor.drawRoundedRect(caja, 12, 12)
        pintor.setBrush(LED)
        pintor.drawRoundedRect(QRectF(caja.left() + 3, caja.center().y() - 8, 2.6, 16), 1.3, 1.3)
        color = QColor(255, 255, 255)
    elif m == "relieve":
        pintar_pozo(pintor, caja, 12)
        color = QColor(255, 255, 255)
    elif m == "tela":
        pintor.setBrush(_rgba(NARANJA, 34))
        pintor.drawRoundedRect(caja, 12, 12)
        color = NARANJA.lighter(114)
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


@guardada(8)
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
    if m == "laca":
        linea = QLinearGradient(desde, hasta)
        for donde, alfa in ((0, 0), (0.5, 24 if sencillo else 150), (1, 0)):
            linea.setColorAt(donde, _rgba(LED if sencillo else COBALTO.lighter(130), alfa))
        pintor.setPen(QPen(QBrush(linea), 1 if sencillo else 1.3))
        pintor.drawLine(desde, hasta)
    elif m == "relieve":
        pintor.setPen(QPen(QColor(0, 0, 0, 120), 1))
        pintor.drawLine(desde, hasta)
        pintor.setPen(QPen(QColor(255, 255, 255, 12), 1))
        pintor.drawLine(desde + corre, hasta + corre)
    elif m == "tela":
        linea = QLinearGradient(desde, hasta)
        for donde, alfa in ((0, 0), (0.2, 34 if sencillo else 80), (0.8, 34 if sencillo else 80), (1, 0)):
            linea.setColorAt(donde, _rgba(ALUMINIO, alfa))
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
