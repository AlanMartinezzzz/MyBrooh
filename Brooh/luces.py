"""La luz de las islas: su orilla encendida, el charco que alumbran abajo y lo que se mueve en él.
(Parte de Brooh; ver docs/arquitectura.md → «La luz de las islas».)

Lo quieto (orilla y charco) se dibuja una vez y se pega. Lo que se mueve son manchas de luz ya dibujadas: pegarlas cuesta casi nada."""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from dibujos import _azar_fijo
from materiales import (COBALTO, LED, LUZ_PALIDA, NARANJA, ORO, _filo, _resplandor, _rgba, celdas_ranura, forma_redondeada,
                        largo_de_luz, puntos_grieta)

registrar_tema(globals())          # recibe MATERIAL_ACTUAL y los colores cuando cambias de estilo

# De qué color alumbra cada material (None = la luz del estilo) y qué tanto se ve en toda la orilla
ORILLAS = {"laca": (COBALTO, 1.0), "vidrio": (None, 0.9), "relieve": (QColor(255, 255, 255), 0.55), "tela": (NARANJA, 0.8),
           "abismo": (QColor(120, 176, 255), 1.0), "piedra": (ORO, 0.75)}


def luz_de_filo(punto, alcance):
    """La luz que lleva tu mouse, del color del estilo: (la del borde, la bruma de adentro). Las dos se apagan a esa distancia."""
    color, fuerza = ORILLAS[MATERIAL_ACTUAL]
    color = QColor(color or COLOR_LUZ)
    if COLOR_ISLA_ARRIBA.lightness() < 128:                      # sobre lo oscuro, casi blanca con un toque de su color
        color = QColor(*(int(mezclar(c, 255, 0.55)) for c in color.getRgb()[:3]))
    luces = []
    for lejos, alfas in ((alcance, (235, 120, 0)), (alcance * 0.8, (36, 15, 0))):
        luz = QRadialGradient(punto, lejos)
        for parada, alfa in zip((0, 0.45, 1), alfas):
            luz.setColorAt(parada, con_transparencia(color, int(alfa * fuerza)))
        luces.append(luz)
    return luces


def contorno_de(imagen):
    """La orilla de una silueta: lo que se pierde al encogerla un píxel. Su sombra, medio transparente, no cuenta."""
    paso = max(1, round(imagen.devicePixelRatio()))
    adentro, orilla = QPixmap(imagen), QPixmap(imagen)
    for capa in (adentro, orilla):
        capa.setDevicePixelRatio(1)
    sola = QPixmap(orilla)
    p = QPainter(adentro)
    p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
    for x, y in ((paso, 0), (-paso, 0), (0, paso), (0, -paso)):
        p.drawPixmap(x, y, sola)
    p.end()
    p = QPainter(orilla)
    p.setCompositionMode(QPainter.CompositionMode_DestinationOut)
    p.drawPixmap(0, 0, adentro)
    p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
    for _ in range(3):
        p.drawPixmap(0, 0, sola)
    p.end()
    orilla.setDevicePixelRatio(imagen.devicePixelRatio())
    return orilla


def pintar_luz_isla(pintor, rect, radio, tiempo, golpe=0.0):
    """Toda la luz de una isla. tiempo: en segundos. golpe: los bajos de tu música (0 a 1)."""
    if rect.width() < 24 or rect.height() < 12:                  # apenas va saliendo
        return
    color, fuerza = ORILLAS[MATERIAL_ACTUAL]
    color = color or COLOR_LUZ
    dibujo_guardado(pintor, ("luz de isla", radio, color.rgba()), rect, 18, lambda p: _orilla_y_charco(p, rect, radio, color, fuerza))
    pintar_luz_viva(pintor, rect, radio, tiempo, golpe)


def pintar_luz_viva(pintor, rect, radio, tiempo, golpe=0.0):
    """Solo lo que se mueve en la orilla de abajo (también lo lleva Brooh dormido, entre sus islas)."""
    pintor.save()
    pintor.setPen(Qt.NoPen)
    pintor.setRenderHint(QPainter.SmoothPixmapTransform)
    pintor.translate(rect.center().x(), rect.bottom())
    # cada isla va un poquito después que la de junto: la luz pasa de una a otra
    VIDAS[MATERIAL_ACTUAL](pintor, largo_de_luz(rect, radio), ORILLAS[MATERIAL_ACTUAL][0] or COLOR_LUZ, tiempo - (rect.center().x() + rect.center().y()) / 260, limitar(golpe))
    pintor.restore()


def _orilla_y_charco(pintor, rect, radio, color, fuerza):
    pintor.save()
    pintor.save()
    pintor.setClipPath(forma_redondeada(rect, radio), Qt.IntersectClip)
    for ancho, alfa in ((11, 9), (7, 12), (4, 18)):              # la luz se mete un poquito hacia adentro
        _filo(pintor, forma_redondeada(rect, radio), rect, color, alfa * 0.5 * fuerza, alfa * 1.7 * fuerza, ancho)
    pintor.restore()
    _filo(pintor, forma_redondeada(rect.adjusted(0.6, 0.6, -0.6, -0.6), max(2.0, radio - 0.6)), rect, color.lighter(118),
          62 * fuerza, 175 * fuerza, 1.1)
    pintor.translate(rect.center().x(), rect.bottom())
    _resplandor(pintor, rect.width() * 0.47, color, 1.0, ((15.0, 150), (-min(20.0, rect.height() * 0.5), 58)))
    pintor.restore()


_MANCHAS = {}


def _mancha(pintor, x, y, ancho, alto, color, alfa):
    """Una mancha de luz con su centro en (x, y)."""
    if alfa < 0.02:
        return
    imagen = _MANCHAS.get(color.rgb())
    if imagen is None:
        imagen = _MANCHAS[color.rgb()] = QImage(64, 64, QImage.Format_ARGB32_Premultiplied)
        imagen.fill(Qt.transparent)
        luz = QRadialGradient(32, 32, 32)
        for donde, cuanto in ((0, 255), (0.25, 170), (0.55, 55), (1, 0)):
            luz.setColorAt(donde, _rgba(color, cuanto))
        pincel = QPainter(imagen)
        pincel.fillRect(imagen.rect(), luz)
        pincel.end()
    antes = pintor.opacity()
    pintor.setOpacity(antes * min(1.0, alfa))
    pintor.drawImage(QRectF(x - ancho / 2, y - alto / 2, ancho, alto), imagen)
    pintor.setOpacity(antes)


def _vida_tira(pintor, largo, color, t, golpe):
    """Original: un destello recorre la tira de lado a lado y alumbra el piso por donde pasa."""
    x = 0.84 * largo * math.sin(t * 0.9)
    orilla = 1 - (abs(x) / largo) ** 4
    _mancha(pintor, x, 1, min(96, 1.7 * largo), 26, color, orilla * (0.75 + 0.25 * golpe))
    _mancha(pintor, x, -0.9, min(64, 1.2 * largo), 5 + 2 * golpe, LED, orilla)
    _mancha(pintor, x, -0.9, min(22, 0.5 * largo), 4, QColor(255, 255, 255), orilla)


def _vida_vidrio(pintor, largo, color, t, golpe):
    """Estándar: dos reflejos, uno azul y uno violeta, viajan por el canto del vidrio y brillan más al cruzarse."""
    paso = math.sin(t * 0.7)
    for lado, tono in ((1, color), (-1, QColor(178, 142, 255))):
        x = lado * 0.72 * largo * paso
        _mancha(pintor, x, -1, min(84, 1.5 * largo), 22, tono, 0.7 + 0.3 * golpe)
        _mancha(pintor, x, -0.9, min(50, largo), 4.4, tono.lighter(135), 1.0)
    cruce = max(0.0, 1 - 3 * abs(paso))
    _mancha(pintor, 0, -0.9, min(60, 1.2 * largo), 6 + 8 * cruce, QColor(236, 240, 255), 0.9 * cruce)


def _vida_ranura(pintor, largo, color, t, golpe):
    """Relieve: los LED de la ranura se prenden en ola, del centro hacia afuera; con música miden los bajos."""
    celdas = list(celdas_ranura(largo))
    mitad = max(1, len(celdas) // 2)
    _mancha(pintor, 0, 2, 5 * len(celdas) + 14, 18, color, 0.24 + 0.14 * math.sin(t * 2.4) + 0.2 * golpe)     # primero, su brillo
    for i, celda in enumerate(celdas):
        lejos = abs(i - len(celdas) // 2)
        ola = (0.5 + 0.5 * math.cos(lejos * 0.75 - t * 2.4)) ** 2
        vivo = max(ola * 0.95, limitar(2.2 * golpe * 1.3 - 2 * lejos / mitad))
        if vivo > 0.05:
            pintor.setBrush(QColor(255, 255, 255, int(255 * vivo)))
            pintor.drawRoundedRect(celda, 0.9, 0.9)


def _vida_dial(pintor, largo, color, t, golpe):
    """Analógico: la aguja del dial busca estaciones; las marcas que tiene cerca se prenden."""
    cual, avance = divmod(t / 3.4, 1)
    lugar = lambda n: (2 * _azar_fijo(int(n), 41) - 1) * 0.82 * largo
    x = mezclar(lugar(cual), lugar(cual + 1), 0.5 - 0.5 * math.cos(math.pi * limitar(avance / 0.45)))      # arranca y frena suave
    x += min(1.6, 0.06 * largo) * math.sin(t * 2.1)              # ya en su estación, la afina tantito: nunca se queda tiesa
    _mancha(pintor, x, -1, min(76, 1.5 * largo), 26, color, 0.68 + 0.1 * math.sin(t * 1.7) + 0.22 * golpe)
    n = int((x - 14) // 5)
    for k in range(n, n + 7):
        cerca = 1 - abs(5 * k - x) / 16
        if cerca > 0 and abs(5 * k) <= largo:
            alto = (4.4 if k % 4 == 0 else 2.8) + (0.8 + 0.8 * golpe) * cerca
            pintor.setBrush(_rgba(QColor(255, 214, 184), 255 * cerca))
            pintor.drawRoundedRect(QRectF(5 * k - 0.6, -1.6 - alto, 1.2, alto), 0.6, 0.6)
    pintor.setBrush(QColor(255, 246, 236))
    pintor.drawRoundedRect(QRectF(x - 1, -7.6, 2, 6.8), 1, 1)


def _vida_plancton(pintor, largo, color, t, golpe):
    """Abismo: del rombo salen pulsos por los hilos de luz, y el plancton sube brillando."""
    respira = 0.5 + 0.5 * math.sin(t * 1.6)
    _mancha(pintor, 0, -0.6, min(64, 1.6 * largo), 22 + 6 * respira + 6 * golpe, color, 0.6 + 0.3 * respira)
    for atraso in (0, 0.5):
        d = (t * 0.34 + atraso) % 1
        for lado in (1, -1):
            _mancha(pintor, lado * d * largo, -0.6, min(30, 0.7 * largo), 5, QColor(226, 242, 255), math.sin(math.pi * min(1, d + 0.12)))
    tam = (2.7 if largo < 60 else 3.4) + 0.5 * respira
    pintor.setBrush(QColor(244, 250, 255))                       # el rombo, encima de su propio brillo
    pintor.drawPolygon(QPolygonF([QPointF(0, -0.6 - tam), QPointF(tam, -0.6), QPointF(0, -0.6 + tam), QPointF(-tam, -0.6)]))
    for i in range(max(3, min(9, int(largo / 9)))):
        sube = (t * (0.13 + 0.1 * _azar_fijo(i, 51)) + _azar_fijo(i, 52)) % 1
        x = (2 * _azar_fijo(i, 53) - 1) * largo + 3 * math.sin(t * 0.8 + i)
        tam = 3.4 + 2.4 * _azar_fijo(i, 54)
        _mancha(pintor, x, -2 - 14 * sube, tam, tam, LUZ_PALIDA, math.sin(math.pi * sube) * (0.75 + 0.25 * golpe))


def _vida_grieta(pintor, largo, color, t, golpe):
    """Ruinas: la energía del templo corre por la grieta, del centro a las puntas, y suelta chispas doradas."""
    puntos, d = puntos_grieta(largo), (t * 0.3) % 1
    vivo = math.sin(math.pi * min(1, d + 0.15))
    for lado in (1, -1):
        _mancha(pintor, lado * d * largo, -1, min(64, 1.3 * largo), 24, color, vivo * (0.8 + 0.2 * golpe))
    for a, b in zip(puntos, puntos[1:]):
        cerca = max(0.0, 1 - abs(abs(a.x() + b.x()) / 2 - d * largo) / max(10.0, 0.3 * largo)) * vivo
        cerca = max(cerca, 0.7 * golpe)
        if cerca > 0.03:
            pintor.setPen(QPen(QColor(255, 240, 196, int(255 * cerca)), 1.9, Qt.SolidLine, Qt.RoundCap))
            pintor.drawLine(a, b)
    pintor.setPen(Qt.NoPen)
    for i in range(max(2, min(7, int(largo / 11)))):
        sube = (t * (0.2 + 0.14 * _azar_fijo(i, 61)) + _azar_fijo(i, 62)) % 1
        x = (2 * _azar_fijo(i, 63) - 1) * 0.85 * largo + 4 * sube * math.sin(t + i)
        _mancha(pintor, x, -2 - 13 * sube, 3.6, 3.6, QColor(255, 216, 130), (1 - sube) * min(1, 8 * sube))


VIDAS = {"laca": _vida_tira, "vidrio": _vida_vidrio, "relieve": _vida_ranura, "tela": _vida_dial, "abismo": _vida_plancton,
         "piedra": _vida_grieta}
