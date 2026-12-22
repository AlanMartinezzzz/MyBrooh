"""Cómo despierta Brooh en cada apariencia: el movimiento de su cuerpo, según de qué está hecho.
(Parte de Brooh; ver docs/arquitectura.md → «Despertar».)

La pantalla no se estira: su imagen se corta en piezas que salen de detrás de las otras hasta quedar completa, así sus
esquinas y su material siempre miden lo mismo. 'a' es la apertura: 0 = dormido, 1 = despierto."""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from materiales import NARANJA, ORO, PLATA, _rgba
registrar_tema(globals())          # recibe MATERIAL_ACTUAL cuando cambias de estilo

# (jalón, freno) del resorte: más jalón = más rápido. Ninguno se pasa más de 1 %: un rebote visible cansa
RESORTES = {"laca": (0.040, 0.72), "vidrio": (0.032, 0.76), "relieve": (0.040, 0.70), "tela": (0.042, 0.73),
            "abismo": (0.040, 0.71), "piedra": (0.046, 0.67)}
AL_DORMIR = (0.12, 0.6)            # igual en todas: rápido, para no estorbar
DORMIDO_ANCHO, DORMIDO_ALTO = 104, 40
PLACA, ORILLA = 60, 50             # Abismo: lo que mide de ancho cada placa de su caparazón


def resorte_de(abierto):
    return RESORTES[MATERIAL_ACTUAL] if abierto else AL_DORMIR


def tramo(a, desde, hasta):
    """La parte de la animación que va de 'desde' a 'hasta', de 0 a 1: arranca y frena suave."""
    x = limitar((a - desde) / (hasta - desde))
    return x * x * (3 - 2 * x)


def placas(a):
    """Abismo: cuánto siguen escondidas las placas de en medio y las de la orilla. Salen una tras otra."""
    medio = PLACA * (1 - tramo(a, 0.05, 0.7))
    return medio, medio + ORILLA * (1 - tramo(a, 0.4, 0.98))


def medida(a):
    """(ancho, alto) de lo que ya se ve de la pantalla."""
    m = MATERIAL_ACTUAL
    if m == "abismo":
        return PANTALLA_ANCHO - 2 * placas(a)[1], mezclar(DORMIDO_ALTO, PANTALLA_ALTO, tramo(a, 0, 0.75))
    if m == "laca":                                      # los controles se separan y después baja la pantalla
        w, h = tramo(a, 0, 0.7), tramo(a, 0.25, 0.98)
    elif m == "relieve":                                 # primero sale del material y luego se ensancha
        w, h = tramo(a, 0.15, 0.98), tramo(a, 0, 0.85)
    elif m == "tela":
        w, h = tramo(a, 0, 0.6), tramo(a, 0, 0.6)        # rápido: lo que se luce es la tela
    elif m == "piedra":                                  # pesada: baja en tres escalones
        w, h = tramo(a, 0, 0.45), (tramo(a, 0.02, 0.3) + tramo(a, 0.36, 0.62) + tramo(a, 0.68, 0.97)) / 3
    else:
        w, h = tramo(a, 0, 0.92), tramo(a, 0.06, 0.98)   # el vidrio fluye parejo
    return mezclar(DORMIDO_ANCHO, PANTALLA_ANCHO, w), mezclar(DORMIDO_ALTO, PANTALLA_ALTO, h)


def pintar_cuerpo(pintor, imagen, a, pantalla, lienzo):
    """La imagen de Brooh despierto, armada con sus piezas. pantalla: dónde queda completa. lienzo: con su sombra."""
    if imagen.isNull():
        return
    w, h = medida(a)
    if w > pantalla.width() - 0.5 and h > pantalla.height() - 0.5:
        pintor.drawPixmap(lienzo, imagen, QRectF(imagen.rect()))
        return
    dpr = imagen.devicePixelRatio()
    pixel = lambda v: round(v * dpr) / dpr                   # en pixeles completos: sin rayitas entre pieza y pieza
    p, medio, falta = pantalla, pantalla.center().x(), pixel((pantalla.width() - w) / 2)
    columnas = (lienzo.left(), medio - falta, falta), (medio + falta, lienzo.right(), -falta)
    sube, abajo = pixel(p.height() - h), pixel(min(44.0, h / 2 if MATERIAL_ACTUAL == "laca" else h))   # la orilla de abajo, con sus
    corte = p.bottom() - abajo                               # esquinas redondas (Original también las tiene arriba)
    for desde, hasta, corre in columnas:
        for arriba, fin, mueve in ((lienzo.top(), corte - sube, 0), (corte, lienzo.bottom(), -sube)):
            pieza = QRectF(desde, arriba, hasta - desde, fin - arriba)
            if pieza.height() > 0:
                pintor.drawPixmap(pieza.translated(corre, mueve), imagen,
                                  QRectF((desde - lienzo.left()) * dpr, (arriba - lienzo.top()) * dpr, pieza.width() * dpr, pieza.height() * dpr))


def pintar_acento(pintor, rect, a):
    """Lo que solo hace ese material mientras se abre. Quien la llama ya recortó el pintor a la forma de la pantalla."""
    m, pasa = MATERIAL_ACTUAL, math.sin(math.pi * limitar(a))
    if a >= 0.985:
        return
    pintor.save()
    pintor.setPen(Qt.NoPen)
    if m == "vidrio":                                        # un reflejo lo recorre de lado a lado
        ancho = rect.width() * 0.35
        x = rect.left() - ancho + limitar(a) * (rect.width() + ancho)
        reflejo = QLinearGradient(QPointF(x, rect.top()), QPointF(x + ancho, rect.top() + ancho * 0.5))
        for donde, alfa in ((0, 0), (0.45, 46), (0.55, 46), (1, 0)):
            reflejo.setColorAt(donde, QColor(255, 255, 255, int(alfa * pasa)))
        pintor.fillRect(rect, reflejo)
    elif m == "relieve":                                     # sube del material: la sombra que lo tapaba se va
        sombra = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        sombra.setColorAt(0, QColor(0, 0, 0, int(130 * (1 - limitar(a)))))
        sombra.setColorAt(1, QColor(0, 0, 0, int(40 * (1 - limitar(a)))))
        pintor.fillRect(rect, sombra)
    elif m == "tela":
        _tela(pintor, rect, a)
    elif m == "abismo":                                      # la luz se cuela entre placa y placa
        centro, dentro = rect.center().x(), PANTALLA_ANCHO / 2 - ORILLA - PLACA
        for x in (dentro, dentro + PLACA - placas(a)[0]):
            for lado in (-1, 1):
                junta = centro + lado * x
                sombra = QLinearGradient(junta, 0, junta + lado * 16, 0)          # la de afuera sale de debajo
                sombra.setColorAt(0, QColor(0, 0, 0, int(150 * pasa)))
                sombra.setColorAt(1, QColor(0, 0, 0, 0))
                pintor.fillRect(QRectF(min(junta, junta + lado * 16), rect.top(), 16, rect.height()), sombra)
                luz = QLinearGradient(junta, rect.top(), junta, rect.bottom())
                for donde, alfa in ((0, 0), (0.5, 150), (1, 0)):
                    luz.setColorAt(donde, _rgba(PLATA, int(alfa * pasa)))
                pintor.fillRect(QRectF(junta - 0.6, rect.top(), 1.2, rect.height()), luz)
    elif m == "piedra":                                      # una grieta de oro que se enciende y se cierra
        pintor.setBrush(Qt.NoBrush)
        grieta, x = QPainterPath(QPointF(rect.center().x(), rect.top())), rect.center().x()
        for i, corre in enumerate((-7, 5, -4, 9, -2, 6), 1):
            grieta.lineTo(x + corre, rect.top() + rect.height() * i / 6)
        for grosor, alfa in ((7, 26), (3, 70), (1.1, 220)):
            pintor.setPen(QPen(_rgba(ORO, int(alfa * pasa)), grosor, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            pintor.drawPath(grieta)
    pintor.restore()


def _tela(pintor, rect, a):
    """Analógico: la tela de su radio se abre desde el centro hacia los lados, con una aguja encendida en cada orilla."""
    abre = tramo(a, 0.25, 0.98) * rect.width() / 2
    for lado in (-1, 1):
        filo = rect.center().x() + lado * abre
        mitad = QRectF(QPointF(filo, rect.top()), QPointF(rect.right() if lado > 0 else rect.left(), rect.bottom())).normalized()
        fondo = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        fondo.setColorAt(0, QColor(74, 71, 69))
        fondo.setColorAt(1, QColor(46, 44, 43))
        pintor.fillRect(mitad, fondo)
        pintor.fillRect(mitad, QBrush(QColor(18, 17, 17, 190), Qt.Dense6Pattern))      # el tejido
        luz = QLinearGradient(filo, 0, filo - lado * 26, 0)
        luz.setColorAt(0, _rgba(NARANJA, 90))
        luz.setColorAt(1, _rgba(NARANJA, 0))
        pintor.fillRect(QRectF(min(filo, filo - lado * 26), rect.top(), 26, rect.height()), luz)
        pintor.fillRect(QRectF(filo - 0.7, rect.top(), 1.4, rect.height()), NARANJA)
