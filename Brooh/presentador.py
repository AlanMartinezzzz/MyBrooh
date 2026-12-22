"""Brooh cuando te da la bienvenida, se despide o te enseña a usarlo: solo su pantallita, sus ojos y dos puñitos redondos.

Se mueve con resortes: cada parte persigue su meta, así nada brinca aunque cambie de idea a medio camino.
Lo usan el saludo (actor.py) y el recorrido (recorrido.py). (0, 0) es el centro de la pantallita."""
from comun import *
from utilidades import *
from temas import *
from dibujos import pintar_ojos, pintar_vidrio, parpadeo_ciclico
from materiales import pintar_superficie, pintar_capa_pantalla, forma_redondeada
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema

CUERPO = QRectF(-80, -54, 160, 108)
PUÑO = 18                            # su radio
# Dónde va cada puñito (izquierdo x, y · derecho x, y) en cada pose
POSES = {"guardados": (-48, 10, 48, 10), "quieto": (-104, 34, 104, 34), "saluda": (-104, 36, 112, -30),
         "levanta": (-40, -76, 40, -76), "señala": (-92, 42, 106, 0),
         "lleva": (-104, 34, 132, 8), "mete": (-104, 34, 132, 22), "despide": (-112, -30, 132, 8)}
SALUDAN = {"saluda": "dx", "despide": "ix"}                    # el puñito que va y viene
MALETA = QPointF(132, 52)            # su centro: cuelga del puñito derecho en «lleva» y «despide»
PARTES = {"ix": (150, 17), "iy": (150, 17), "dx": (150, 17), "dy": (150, 17), "giro": (90, 13), "mx": (130, 20), "my": (130, 20)}      # (fuerza, freno)
_PIEZAS = {}


def _pieza(nombre, rect, radio, escala, detalle=None):
    """La pantallita y los puñitos no cambian: se dibujan una vez por apariencia y luego solo se pegan."""
    llave = nombre, VARIANTE_ACTUAL, round(escala, 2)
    if llave not in _PIEZAS:
        if len(_PIEZAS) > 8:
            _PIEZAS.clear()
        caja = rect.adjusted(-22, -22, 22, 22)
        imagen = QPixmap(math.ceil(caja.width() * escala), math.ceil(caja.height() * escala))
        imagen.fill(Qt.transparent)
        p = QPainter(imagen)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(escala, escala)
        p.translate(-caja.topLeft())
        p.setPen(Qt.NoPen)
        for i in range(9, 0, -1):                          # su sombra, suave
            p.setBrush(QColor(0, 0, 0, 7))
            p.drawRoundedRect(rect.adjusted(-i, 3 - i * 0.6, i, 4 + i), radio + i, radio + i)
        if pintar_superficie(p, rect, radio, "isla") is None:
            color = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            color.setColorAt(0, QColor(92, 98, 116))
            color.setColorAt(1, QColor(52, 56, 70))
            p.setPen(QPen(QColor(255, 255, 255, 50), 1))
            p.setBrush(color)
            p.drawRoundedRect(rect, radio, radio)
        if detalle:
            detalle(p)
        p.end()
        _PIEZAS[llave] = imagen
    return _PIEZAS[llave]


def _brillo(p):
    """Los puñitos, un poco más claros que el marco: se ven también sobre un fondo negro."""
    luz = QRadialGradient(QPointF(-5, -7), PUÑO * 1.7)
    luz.setColorAt(0, QColor(255, 255, 255, 95))
    luz.setColorAt(1, QColor(255, 255, 255, 18))
    p.setPen(QPen(QColor(255, 255, 255, 70), 1.2))
    p.setBrush(luz)
    p.drawEllipse(QPointF(0, 0), PUÑO - 0.6, PUÑO - 0.6)


def _pantalla(p):
    rect = CUERPO.adjusted(8, 8, -8, -8)
    forma = forma_redondeada(rect, 26)
    arriba, abajo = datos_variante()["cuerpo"]
    color = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    color.setColorAt(0, QColor(*arriba))
    color.setColorAt(1, QColor(*abajo))
    p.fillPath(forma, color)
    if not pintar_capa_pantalla(p, forma, rect, 0.0):
        pintar_vidrio(p, forma, rect, 0.0)


def pintar_maleta(p, abre, atras, t=0.0):
    """La maleta donde guarda sus islas, del color de tu apariencia. Se pinta en dos partes, atras (la tapa abierta) y el
    frente, para que las islas entren por en medio. (0, 0) es su centro. t: el reloj, para el brillo que la recorre."""
    caja, cuero = QRectF(-46, -30, 92, 62), QColor(150, 98, 62)               # si el estilo casi no tiene color: café
    if COLOR_LUZ.hsvSaturationF() > 0.2:
        cuero = QColor.fromHsvF(COLOR_LUZ.hsvHueF(), limitar(COLOR_LUZ.hsvSaturationF(), 0.45, 0.68), 0.74)
    correa, metal = cuero.darker(190), QColor(244, 214, 140)
    p.setPen(Qt.NoPen)
    if atras:
        if abre > 0.02:                                    # la tapa, de pie detrás, y su forro
            tapa = QRectF(caja.left(), caja.top() + 8 - 54 * abre, caja.width(), 54 * abre)
            p.setBrush(cuero.darker(125))
            p.drawRoundedRect(tapa, 12, min(12, tapa.height() / 2))
            p.setBrush(cuero.darker(260))
            p.drawRoundedRect(tapa.adjusted(6, 6 * abre, -6, 0), 8, min(8, tapa.height() / 2))
        else:                                              # el asa
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(correa, 7, Qt.SolidLine, Qt.RoundCap))
            p.drawRoundedRect(QRectF(-17, caja.top() - 13, 34, 22), 9, 9)
        return
    for i in range(6, 0, -1):
        p.setBrush(QColor(0, 0, 0, 9))
        p.drawRoundedRect(caja.adjusted(-i, 3 - i * 0.5, i, 3 + i), 13 + i, 13 + i)
    color = QLinearGradient(caja.topLeft(), caja.bottomLeft())
    color.setColorAt(0, cuero.lighter(122))
    color.setColorAt(1, cuero.darker(125))
    p.setBrush(color)
    p.drawRoundedRect(caja, 13, 13)
    p.save()                                               # un brillo que la cruza de vez en cuando, como cuero encerado
    p.setClipPath(forma_redondeada(caja, 13))
    x = (t * 70) % 420 - 120
    brillo = QLinearGradient(QPointF(x - 30, caja.top()), QPointF(x + 30, caja.bottom()))
    for donde, alfa in ((0, 0), (0.5, 46), (1, 0)):
        brillo.setColorAt(donde, QColor(255, 255, 255, alfa))
    p.fillRect(caja, brillo)
    p.restore()
    p.setBrush(correa)
    for x in (-30, 20):
        p.drawRect(QRectF(x, caja.top(), 10, caja.height()))
        hebilla = QRectF(x - 1.5, caja.top() + 12, 13, 9)
        oro = QLinearGradient(hebilla.topLeft(), hebilla.bottomLeft())
        oro.setColorAt(0, metal.lighter(118))
        oro.setColorAt(1, metal.darker(135))
        p.setBrush(oro)
        p.drawRoundedRect(hebilla, 2.5, 2.5)
        destello = max(0.0, math.sin(t * 2.4 - x * 0.05)) ** 12       # cada hebilla brilla a su tiempo
        if destello > 0.02:
            p.setBrush(QColor(255, 255, 255, int(230 * destello)))
            p.drawEllipse(hebilla.center() + QPointF(-2.5, -1.5), 2.2, 1.4)
        p.setBrush(correa)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(255, 255, 255, 70), 1.4))
    p.drawRoundedRect(caja.adjusted(1, 1, -1, -1), 12, 12)
    pintar_ojos(p, QPointF(0, 6), 5, 11)                   # su calcomanía


class Presentador:
    """Brooh de frente. Dile una pose, llama a vivir(dt) en cada cuadro y píntalo."""

    def __init__(self, pose="guardados"):
        self.t, self.feliz, self.saluda = 0.0, False, None
        self.k_feliz = 0.0                                 # de ojos abiertos (0) a ojos ^ ^ (1), pasando por un parpadeo
        self.aplasta = 0.0                                 # + se achata (al caer de un brinco) · − se estira (en el aire)
        self.vida = dict(zip(PARTES, (*POSES[pose], 0.0, 0.0, 0.0)))
        self.metas, self.rapidez = dict(self.vida), dict.fromkeys(PARTES, 0.0)

    def poner(self, pose, feliz=False, mirar=(0.0, 0.0), giro=0.0):
        self.feliz, self.saluda = feliz, SALUDAN.get(pose)
        self.metas = dict(zip(PARTES, (*POSES[pose], giro, *mirar)))

    def vivir(self, dt):
        self.t += dt
        self.k_feliz = limitar(self.k_feliz + (dt if self.feliz else -dt) / 0.2)
        for parte, (fuerza, freno) in PARTES.items():
            meta = self.metas[parte]
            if parte == self.saluda:              # el puñito va y viene, sin prisa
                meta += 15 * math.sin(self.t * 8)
            self.rapidez[parte] += ((meta - self.vida[parte]) * fuerza - self.rapidez[parte] * freno) * dt
            self.vida[parte] += self.rapidez[parte] * dt

    def pintar(self, p):
        v = self.vida
        escala = max(0.25, abs(p.deviceTransform().m11())) * p.device().devicePixelRatioF()      # con zoom de pantalla, más puntos
        fina = min(4.0, math.ceil(escala * 2) / 2)         # de mediana a grande no se vuelve a dibujar en cada cuadro
        p.save()
        if self.aplasta:                                   # desde los pies: no se hunde ni flota
            p.translate(0, CUERPO.bottom())
            p.scale(1 + self.aplasta, 1 - self.aplasta)
            p.translate(0, -CUERPO.bottom())
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        puño = QRectF(-PUÑO, -PUÑO, 2 * PUÑO, 2 * PUÑO)

        def puñitos():
            imagen = _pieza("puño", puño, PUÑO, fina, _brillo)
            for x, y, fase in ((v["ix"], v["iy"], 0.0), (v["dx"], v["dy"], 0.9)):
                flota = 2.2 * math.sin(self.t * 2 - 0.6 - fase)                # flotan un poco después que él
                p.drawPixmap(puño.adjusted(-22, -22, 22, 22).translated(x, y + flota), imagen, QRectF(imagen.rect()))
        if v["dx"] > 60 or v["dy"] < -40:                  # guardados no se ven
            puñitos()
        p.save()
        p.translate(0, 2.5 * math.sin(self.t * 2))
        p.rotate(v["giro"])
        imagen = _pieza("cuerpo", CUERPO, 34, fina, _pantalla)
        p.drawPixmap(CUERPO.adjusted(-22, -22, 22, 22), imagen, QRectF(imagen.rect()))
        abre = abs(1 - 2 * self.k_feliz)
        if self.k_feliz > 0.5:
            p.translate(0, 4)
            p.scale(1, max(0.1, abre))
        pintar_ojos(p, QPointF(0, 0), 20, 40, abre * parpadeo_ciclico(self.t, 3.4), (v["mx"], v["my"]), feliz=self.k_feliz > 0.5)
        p.restore()
        p.restore()
