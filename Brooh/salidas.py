"""Cómo se va y cómo regresa Brooh, según de qué está hecho.
(Parte de Brooh; ver docs/arquitectura.md → «Salidas y regresos».)

    laca    → un televisor de arcade: cada pieza se apaga, queda una línea de luz y se mete en él
    vidrio  → una gota: él se bebe las piezas, y al regresar caen y se estiran
    relieve → una correa: se dobla eslabón por eslabón y se guarda bajo la carátula
    tela    → un acordeón de madera
    abismo  → un farol: la cadena recoge las piezas y él sube
    piedra  → bloques que suben en tres tiempos, con grietas de oro y polvo

Mientras se mueven no se vuelven a dibujar: se les toma una Foto y se cortan, doblan y estiran pedazos de ella. Aquí todo se mide
a lo largo de la orilla de la pantalla (x) y de la orilla hacia adentro (y); así el mismo movimiento sirve arriba y en los
costados (Brooh.a_lo_largo() lo acomoda). k va de 0 (en su lugar) a 1 (ya se fue)."""
from collections import namedtuple

from comun import *
from ajustes import *
from utilidades import *
from temas import *
from dibujos import *
from dibujos import _azar_fijo
from piezas_lado import FINO, PREFIJO, SUELTO, pieza, pintar_ojos_cerrados
registrar_tema(globals())          # recibe MATERIAL_ACTUAL y los colores cuando cambias de estilo

# Lo que tarda cada movimiento, en segundos
SE_GUARDA, SE_MUESTRA = 0.95, 1.1          # enrollarse y mostrarse
DESPIERTA, SE_DUERME = 0.72, 0.62
OYE, ADIOS = 1.05, 0.95                    # «Oye Brooh», y cuando se despide
PLATA, ORO, BLANCO = "#dfe9ff", "#ffd983", "#ffffff"


# ---------------------------------------------------------------------------------------------------------
#  El ritmo
# ---------------------------------------------------------------------------------------------------------
def lineal(k, desde, hasta):
    """La parte del movimiento que va de 'desde' a 'hasta', de 0 a 1."""
    return limitar((k - desde) / (hasta - desde))


def tramo(k, desde, hasta):
    """Igual, pero arranca y frena suave."""
    x = lineal(k, desde, hasta)
    return x * x * (3 - 2 * x)


def pasa(x):
    """De 0 a 1: se pasa un poquito y regresa."""
    if x <= 0 or x >= 1:
        return float(x > 0)
    x -= 1
    return 1 + 2.2 * x ** 3 + 1.2 * x ** 2


def tres(k):
    """En tres tiempos, como algo muy pesado."""
    return (tramo(k, 0, 0.26) + tramo(k, 0.37, 0.63) + tramo(k, 0.74, 1)) / 3


def arco(k):
    """Sube y baja: 0, 1, 0."""
    return math.sin(math.pi * limitar(k))


# ---------------------------------------------------------------------------------------------------------
#  Con qué se dibuja
# ---------------------------------------------------------------------------------------------------------
class Foto:
    """Un dibujo ya hecho y su lugar (x, y, w, h). Se puede cortar sin copiarlo."""
    def __init__(self, imagen, x, y, w=None, h=None, ox=0.0, oy=0.0):
        self.imagen, self.x, self.y, self.ox, self.oy = imagen, x, y, ox, oy
        medida = imagen.deviceIndependentSize()
        self.w, self.h = medida.width() if w is None else w, medida.height() if h is None else h

    def corte(self, a, b):
        """El pedazo que va de a hasta b, a lo largo."""
        a, b = max(a, self.x), min(b, self.x + self.w)
        return Foto(self.imagen, a, self.y, max(0.0, b - a), self.h, self.ox + a - self.x, self.oy)

    def sin_orillas(self):
        """Sin lo transparente (ni la sombra) de sus dos puntas: se dobla desde donde empieza de verdad."""
        lleno = QRegion(QBitmap.fromImage(self.imagen.toImage().createAlphaMask(Qt.ThresholdDither))).boundingRect()
        puntos = self.imagen.devicePixelRatio()
        return self.corte(self.x + lleno.left() / puntos - 2, self.x + (lleno.right() + 1) / puntos + 2) if lleno.width() > 4 else self

    def debajo_de(self, y):
        return Foto(self.imagen, self.x, y, self.w, max(0.0, self.y + self.h - y), self.ox, self.oy + y - self.y)

    def partes(self, cuantas, al_reves=False):
        ancho = self.w / cuantas
        orden = range(cuantas - 1, -1, -1) if al_reves else range(cuantas)
        return [Foto(self.imagen, self.x + i * ancho, self.y, ancho, self.h, self.ox + i * ancho, self.oy) for i in orden]

    def renglones(self, cuantos):
        alto = self.h / cuantos
        return [Foto(self.imagen, self.x, self.y + i * alto, self.w, alto, self.ox, self.oy + i * alto) for i in range(cuantos)]

    def pinta(self, p, x=None, y=None, w=None, h=None):
        caja = QRectF(self.x if x is None else x, self.y if y is None else y, self.w if w is None else w, self.h if h is None else h)
        if caja.width() > 0.05 and caja.height() > 0.05:
            puntos = self.imagen.devicePixelRatio()
            p.drawPixmap(caja, self.imagen, QRectF(self.ox * puntos, self.oy * puntos, self.w * puntos, self.h * puntos))
        return caja


def luz_de_salida():
    """La luz con la que se mueven sus piezas."""
    return QColor("#ffe2a6") if MATERIAL_ACTUAL == "relieve" else QColor(COLOR_LUZ)


def tono(color, a):
    color = QColor(color)
    color.setAlphaF(limitar(a))
    return color


def tinte(p, caja, color, a):
    """Pinta solo lo que ya estaba dibujado."""
    if a > 0.004:
        p.setCompositionMode(QPainter.CompositionMode_SourceAtop)
        p.fillRect(caja, tono(color, a))
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)


def mota(p, x, y, r, color, a):
    """Un puntito de luz."""
    if a <= 0.01 or r <= 0:
        return
    luz = QRadialGradient(QPointF(x, y), r * 3.2)
    luz.setColorAt(0, tono(BLANCO, a))
    luz.setColorAt(0.22, tono(color, a * 0.8))
    luz.setColorAt(1, tono(color, 0))
    p.setPen(Qt.NoPen)
    p.setBrush(luz)
    p.drawEllipse(QPointF(x, y), r * 3.2, r * 3.2)


def brillante(p, forma, color, a, grosor=1.4, halo=7.0):
    """Un trazo encendido."""
    if a <= 0.01:
        return
    p.setBrush(Qt.NoBrush)
    for ancho, fuerza in ((halo, 0.16), (halo * 0.5, 0.3), (grosor, 1.0)):
        p.setPen(QPen(tono(color, a * fuerza), ancho, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(forma)


def linea(*puntos):
    camino = QPainterPath(QPointF(*puntos[0]))
    for punto in puntos[1:]:
        camino.lineTo(*punto)
    return camino


def raya(p, x0, x1, y, a, grosor=1.6):
    """La línea de luz de una tele que se apaga."""
    if a <= 0.01 or abs(x1 - x0) < 0.4:
        return
    luz = luz_de_salida()
    for ancho, fuerza, color in ((9, 0.12, luz), (5, 0.28, luz), (grosor, 1.0, BLANCO)):
        p.setPen(QPen(tono(color, a * fuerza), ancho, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(x0, y), QPointF(x1, y))


def polvo(p, x0, x1, y, k, cuantas, semilla):
    """Polvo de oro que cae de la piedra."""
    for i in range(cuantas):
        espera = _azar_fijo(i, semilla) * 0.4
        q = lineal(k, espera, espera + 0.6)
        if 0 < q < 1:
            mota(p, mezclar(x0, x1, _azar_fijo(i, semilla + 1)), y + (18 + 40 * _azar_fijo(i, semilla + 2)) * q * q,
                 0.5 + 0.6 * _azar_fijo(i, semilla + 3), "#e8bd5c", 0.85 * (1 - q))


def cadena(p, camino, a, corre=0.0):
    pluma = QPen(tono("#d6e8ff", a), 2)
    pluma.setDashPattern([1.5, 1.2])
    pluma.setDashOffset(corre)
    p.setBrush(Qt.NoBrush)
    p.setPen(pluma)
    p.drawPath(camino)


def redonda(x, y, w, h, r):
    forma = QPainterPath()
    r = max(0.0, min(r, w / 2, h / 2))
    forma.addRoundedRect(QRectF(x, y, max(0.0, w), max(0.0, h)), r, r)
    return forma


def cometa(p, desde, hasta, k, color, cola=1):
    """Una luz que viaja en arco, con su cola. cola=-1: viene de regreso (k baja), así que le queda del otro lado."""
    if not 0 < k < 1:
        return
    for i in range(11, -1, -1):
        q = k - cola * i * 0.022
        if 0 <= q <= 1:
            lugar = en_arco(desde, hasta, q)
            mota(p, lugar.x(), lugar.y(), (3.4 - i * 0.25) * arco(k * 1.05), color, (1 - i / 12) * min(1.0, k * 8, (1 - k) * 8))


def en_arco(desde, hasta, k):
    s = k * k * (3 - 2 * k)
    medio = QPointF(mezclar(desde.x(), hasta.x(), 0.25), mezclar(desde.y(), hasta.y(), 0.95))
    return desde * (1 - s) ** 2 + medio * 2 * s * (1 - s) + hasta * s * s


# ---------------------------------------------------------------------------------------------------------
#  Guardar una pieza. hacia: 1 si se mete hacia adelante, -1 hacia atrás. cara: dónde está la de él. grosor: lo que mide de alto
# ---------------------------------------------------------------------------------------------------------
def _apagar(p, f, k, hacia, cara, grosor):
    a, b, y = tramo(k, 0, 0.42), tramo(k, 0.4, 1), cara.y()
    if a < 0.999:
        tinte(p, f.pinta(p, y=y - (y - f.y) * (1 - a * 0.97), h=f.h * (1 - a * 0.97)), PLATA, a * 0.85)
    fuera, dentro = (f.x + 4, f.x + f.w) if hacia > 0 else (f.x + f.w - 4, f.x)
    raya(p, mezclar(fuera, cara.x(), b), mezclar(dentro, cara.x(), limitar(b * 1.7)), y, tramo(k, 0.25, 0.42) * (1 - b ** 5), 2)


def _beber(p, f, k, hacia, cara, grosor):
    q = tramo(k, 0, 1)
    w, alto = f.w * (1 - q), grosor * (1 - 0.5 * tramo(k, 0.55, 1)) * (1 + 0.07 * math.sin(k * math.pi * 3) * (1 - k))
    if w < 1:
        return
    y, x = grosor / 2 + 1.5 - alto / 2, f.x + f.w - w if hacia > 0 else f.x
    p.save()
    p.setClipPath(redonda(x - 2, y - 1, w + 4, alto + 4 + 10 * (1 - lineal(k, 0, 0.12)), alto / 2 * lineal(k, 0, 0.12)), Qt.IntersectClip)
    f.pinta(p, x=f.x + hacia * f.w * q * 0.55)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(tono(BLANCO, 0.55 * arco(k)), 2))
    p.drawPath(redonda(x - 1, y, w + 2, alto, alto / 2))
    p.restore()
    mota(p, x + 4 if hacia > 0 else x + w - 4, y + 7, 1.6, "#dcebff", 0.8 * arco(k))


def _doblar_correa(p, f, k, hacia, cara, grosor):
    n = max(3, round(f.w / 19))
    x, cae, ancho = f.x + f.w if hacia > 0 else f.x, tramo(k, 0.55, 1), f.w / n
    for i, eslabon in enumerate(f.partes(n, al_reves=hacia > 0)):
        espera = (n - 1 - i) / n * 0.5
        o = tramo(k, espera, espera + 0.5) * math.pi / 2
        w = ancho * math.cos(o)
        if w < 0.15:
            continue
        x0 = x - w if hacia > 0 else x
        caja = eslabon.pinta(p, x0, f.y + 7 * math.sin(o) * (1 - cae), w + 0.3)
        if o > 0.01:
            tinte(p, caja, "#000000", 0.72 * math.sin(o))
            tinte(p, QRectF(x0 if hacia > 0 else x0 + w - 1, caja.y() + 5, 1, grosor - 7), BLANCO, 0.5 * math.sin(2 * o))
        x += -w if hacia > 0 else w


def _plegar(p, f, k, hacia, cara, grosor):
    n, o = 10, tramo(k, 0, 0.96) * math.pi / 2
    w, x = f.w / n * math.cos(o), f.x + f.w if hacia > 0 else f.x
    if w < 0.12:
        return
    p.setOpacity(p.opacity() * (1 - tramo(k, 0.8, 0.94)))
    for i, hoja in enumerate(f.partes(n, al_reves=hacia > 0)):
        sube = (1 if i % 2 else -1) * math.sin(o) * 4.5
        p.save()
        p.setTransform(QTransform(1, sube / w, 0, 1, x - w if hacia > 0 else x, f.y - sube / 2 + (1 - math.cos(o)) * 2), True)
        caja = hoja.pinta(p, 0, 0, w + 0.3)
        if o > 0.01:
            tinte(p, caja, *(("#140800", 0.6 * math.sin(o)) if i % 2 else ("#ffdcb4", 0.16 * math.sin(o))))
        p.restore()
        x += -w if hacia > 0 else w


def _recoger(p, f, k, hacia, cara, grosor):
    q, medio, centro = tramo(k, 0, 1), grosor / 2 + 2, cara.x()
    x, y = mezclar(f.x + f.w / 2, centro, q * q * 0.4 + q * 0.6), mezclar(f.y + medio, medio + 2, q) + 15 * arco(q)
    if 0.01 < k < 0.98:
        camino = QPainterPath(QPointF(centro, medio))
        camino.quadTo(QPointF((centro + x) / 2, medio + 4 + 10 * arco(q)), QPointF(x, y))
        cadena(p, camino, 0.85 * arco(k))
    p.save()
    p.setOpacity(p.opacity() * (1 - tramo(k, 0.78, 1)))
    p.translate(x, y)
    p.rotate(math.degrees(-hacia * 0.2 * arco(q) * math.cos(q * 5)))
    p.scale(mezclar(1, 0.1, q), mezclar(1, 0.1, q))
    tinte(p, f.pinta(p, -f.w / 2, -medio), "#04091e", 0.6 * tramo(k, 0, 0.6))
    p.restore()
    for i in range(9):
        m = lineal(k, 0.1 + 0.05 * i, 0.55 + 0.05 * i)
        if 0 < m < 1:
            mota(p, mezclar(f.x + f.w * _azar_fijo(i, 4), centro, tramo(m, 0, 1)), medio + 16 * math.sin(m * math.pi * 2 + i) * (1 - m),
                 0.8 + _azar_fijo(i, 5) * 0.8, "#c8dcff", arco(m))


def _subir_bloques(p, f, k, hacia, cara, grosor):
    n = max(2, round(f.w / 46))
    for i, bloque in enumerate(f.partes(n, al_reves=hacia < 0)):
        q = lineal(k, i / n * 0.42, i / n * 0.42 + 0.58)
        y = f.y - (f.h + 8) * tres(q)
        bloque.pinta(p, y=y)
        if 0.001 < q < 1:
            h = min(grosor, f.h - 14) / 43
            for x in (bloque.x + 0.6, bloque.x + bloque.w - 0.6):
                brillante(p, linea((x, y + 4 * h), (x + 2, y + 15 * h), (x - 1.5, y + 26 * h), (x + 0.5, y + 40 * h)), ORO, arco(q * 1.25), 1.3, 5)
            polvo(p, bloque.x, bloque.x + bloque.w, max(2.0, y + f.h - 6), q, 6, i * 7 + (3 if hacia > 0 else 50))


GUARDAR = {"laca": _apagar, "vidrio": _beber, "relieve": _doblar_correa, "tela": _plegar, "abismo": _recoger, "piedra": _subir_bloques}
UNA_POR_UNA = ("laca", "abismo")           # en estos cada isla se va por su cuenta; en los demás, todo su lado es una sola pieza


def guardar_pieza(p, foto, k, hacia, cara, grosor):
    if k <= 0:
        foto.pinta(p)
    elif k < 1:
        GUARDAR[MATERIAL_ACTUAL](p, foto, k, hacia, cara, grosor)


# ---------------------------------------------------------------------------------------------------------
#  Enrollarse: las islas se meten en él, y él se vuelve una pestaña en la orilla
# ---------------------------------------------------------------------------------------------------------
class Retrato:
    """Lo que hace falta para enrollarlo: sus islas, su cuerpo sin ojos (y cómo pintarlo vivo, si se puede), la pestaña, por
    dónde se separan las islas, dónde está su cara y qué tan gruesa es su barra. clave: si cambia, hay que retratarlo otra vez."""
    def __init__(self, clave, barra, cuerpo, vivo, ceja, cortes, cara, grosor):
        self.clave, self.barra, self.cuerpo, self.vivo, self.ceja = clave, barra, cuerpo, vivo, ceja
        self.cortes, self.cara, self.grosor = cortes, cara, grosor


Suelta = namedtuple("Suelta", "foto hacia cara grosor")      # una isla que Brooh se lleva: hacia dónde se dobla, su cara y lo que mide de alto


def pintar_enrollado(p, r, k):
    """k: 0 = todo a la vista, 1 = solo la pestaña. Sus ojos los pinta quien llama: nunca se apagan, viajan."""
    centro, final = r.cara.x(), r.barra.x + r.barra.w
    come = 0.0
    for hacia, espera, (desde, hasta) in ((-1, 0.0, (centro, final)), (1, 0.06, (r.barra.x, centro))):
        lado = r.barra.corte(desde, hasta)
        cortes = [c for c in r.cortes if desde + 8 < c < hasta - 8] if MATERIAL_ACTUAL in UNA_POR_UNA else []
        orillas = [desde, *sorted(cortes), hasta]
        piezas = [lado.corte(a, b) for a, b in zip(orillas, orillas[1:])]
        if hacia < 0:
            piezas.reverse()                                       # primero la de más afuera
        p.save()
        p.setClipRect(QRectF(desde, 0, hasta - desde, 400), Qt.IntersectClip)
        for i, pieza_ in enumerate(piezas):
            empieza = espera + 0.2 * i / max(1, len(piezas) - 1)
            acaba = empieza + (0.44 if len(piezas) > 1 else 0.64) - espera
            guardar_pieza(p, pieza_, lineal(k, empieza, acaba), hacia, r.cara, r.grosor)
            come += max(0.0, 1 - abs(k - acaba) / 0.06)
        p.restore()
    p.save()                                                       # cada isla que entra lo hace latir
    if not r.vivo:                                                 # en un costado él ya estaba en la foto de la barra
        p.setOpacity(p.opacity() * lineal(k, 0, 0.08))
    crece = 1 + 0.07 * min(1.0, come)
    p.translate(centro, r.cara.y())
    p.scale(crece, crece)
    p.translate(-centro, -r.cara.y())
    _a_pestaña(p, r, lineal(k, 0.62, 1))
    p.restore()
    if come > 0:
        mota(p, centro, r.cara.y(), 7, luz_de_salida(), 0.5 * min(1.0, come))


def _a_pestaña(p, r, k):
    """Su aparato se vuelve la pestaña de la orilla."""
    n, c, m, x, y = r.cuerpo, r.ceja, MATERIAL_ACTUAL, r.cara.x(), r.cara.y()
    fin, dx, dy = c.y + c.h / 2 if c else y, n.x - x, n.y - y      # fin: a qué altura queda la pestaña
    if k <= 0:
        r.vivo(p) if r.vivo else n.pinta(p)
        return
    p.save()
    antes = p.opacity()
    if c is None:                                                  # va platicando: la cápsula la pinta quien llama
        p.setOpacity(antes * (1 - tramo(k, 0, 0.6)))
        n.pinta(p)
    elif m == "laca":
        a, b, medio = tramo(k, 0, 0.4), tramo(k, 0.48, 0.95), mezclar(y, fin, tramo(k, 0, 1))
        if a < 0.999:
            tinte(p, n.pinta(p, n.x - 8 * a, medio + dy * (1 - a * 0.96), n.w + 16 * a, n.h * (1 - a * 0.96)), PLATA, a * 0.8)
        raya(p, x - 36 * (1 - b * 0.3), x + 36 * (1 - b * 0.3), medio, tramo(k, 0.25, 0.42) * (1 - b), 2.2)
        if b > 0:
            tinte(p, c.pinta(p, y=fin - c.h / 2 * b, h=c.h * b), PLATA, 0.8 * (1 - b))
    elif m == "vidrio":
        a, b = tramo(k, 0, 0.62), pasa(tramo(k, 0.5, 1))
        z = mezclar(1, 0.42, a)
        p.setOpacity(antes * (1 - tramo(k, 0.5, 0.66)))
        n.pinta(p, x + dx * z, mezclar(n.y, 2, a), n.w * z, n.h * z * (1 + 0.16 * arco(a)))
        p.setOpacity(antes)
        if b > 0:
            w = mezclar(18, c.w, b)
            p.setClipPath(redonda(x - w / 2, c.y - 1, w, c.h + 2, mezclar(11, 1, tramo(k, 0.85, 1))), Qt.IntersectClip)
            c.pinta(p)
    elif m == "relieve":
        a, b = tramo(k, 0, 0.5), tramo(k, 0.5, 1)
        if a < 1:
            p.save()
            p.translate(x, mezclar(y, fin, a))
            p.rotate(17 * a)
            p.scale(1, max(0.01, math.cos(a * math.pi / 2)))
            tinte(p, n.pinta(p, dx, dy), "#000000", 0.6 * a)
            p.restore()
        if b > 0:
            c.pinta(p, y=c.y + 10 * (1 - b), h=c.h * b)
            tinte(p, QRectF(mezclar(c.x, c.x + c.w, b) - 7, c.y, 14, c.h), BLANCO, 0.6 * arco(b))
    elif m == "tela":
        a, b = tramo(k, 0, 0.62), pasa(tramo(k, 0.42, 0.95))
        p.save()
        p.setOpacity(antes * (1 - tramo(k, 0.5, 0.68)))
        p.translate(x, mezclar(y, fin, a))
        p.rotate(-137 * a)
        p.scale(mezclar(1, 0.4, a), mezclar(1, 0.4, a))
        n.pinta(p, dx, dy)
        p.restore()
        if b > 0:
            c.pinta(p, y=c.y - (c.h + 2) * (1 - b))
    elif m == "abismo":
        a, b = tramo(k, 0, 0.7), tramo(k, 0.3, 0.9)
        cadena(p, linea((x, 0), (x, max(0.0, 6 - 50 * a))), 0.9, 15 * a)
        p.save()
        p.translate(x, 0)
        p.rotate(5.7 * math.sin(a * 7) * (1 - a))
        n.pinta(p, dx, n.y - (n.h + 6) * a)
        p.restore()
        mota(p, x, fin, 9 * arco(b) + 1, "#8fc1ff", 0.75 * arco(b))
        p.setOpacity(antes * b)
        c.pinta(p)
    else:
        a, b = tres(lineal(k, 0, 0.62)), pasa(tramo(k, 0.36, 0.95))
        n.pinta(p, y=n.y - (n.h + 6) * a)
        polvo(p, n.x, n.x + n.w, 30 * (1 - a), lineal(k, 0.1, 0.8), 9, 90)
        if b > 0:
            c.pinta(p, y=c.y - (c.h + 2) * (1 - b))
            brillante(p, redonda(c.x + 4, c.y + 3, c.w - 8, c.h - 8, 3), ORO, arco(tramo(k, 0.6, 1)))
    p.restore()


def guardar_cuerpo(p, n, k, x, y):
    """Al cerrar Brooh: su aparato se guarda solo, sin dejar pestaña. (x, y): dónde está su cara."""
    if k >= 1:
        return
    m, s = MATERIAL_ACTUAL, tramo(k, 0, 1)
    if m in ("abismo", "piedra"):
        n.pinta(p, y=n.y - (n.h + 6) * (s if m == "abismo" else tres(k)))
        if m == "piedra":
            polvo(p, n.x, n.x + n.w, 30 * (1 - k), k, 9, 90)
        return
    p.save()
    p.translate(x, y)
    if m == "laca":
        p.scale(1 + 0.3 * s, 1 - 0.96 * s)
    else:
        p.rotate({"relieve": 115, "tela": -172}.get(m, 0) * s)
        p.scale(1 - 0.9 * s, 1 - 0.9 * s + (0.2 * arco(s) if m == "vidrio" else 0))
    caja = n.pinta(p, n.x - x, n.y - y)
    if m == "laca":
        tinte(p, caja, PLATA, 0.9 * s)
    p.restore()


# ---------------------------------------------------------------------------------------------------------
#  «Oye Brooh»: la placa donde platica, y la luz que recorre su barra
# ---------------------------------------------------------------------------------------------------------
def pintar_placa_saliendo(p, f, placa, piso, k):
    """k: 0 = guardada detrás de la barra, 1 = afuera. piso: la orilla de abajo de la barra; placa: su lugar, sin la sombra."""
    m, x = MATERIAL_ACTUAL, placa.center().x()
    if k <= 0:
        return
    p.save()
    p.setClipRect(QRectF(f.x - 40, piso - 2, f.w + 80, 400), Qt.IntersectClip)
    asoma = f.debajo_de(piso)
    guardada, ancho, alto = f.y + f.h - piso + 2, placa.width(), placa.bottom() - piso
    if m == "laca":
        a, b = tramo(k, 0, 0.38), tramo(k, 0.34, 1)
        if b > 0:
            tinte(p, asoma.pinta(p, h=asoma.h * b), PLATA, 0.85 * (1 - b))
        raya(p, x - ancho / 2 * a, x + ancho / 2 * a, piso + 1.5 + (alto - 2) * b, 1 - tramo(k, 0.72, 1), 2)
    elif m == "vidrio":
        h, w = mezclar(6, alto, pasa(tramo(k, 0, 0.7))), mezclar(34, ancho, pasa(tramo(k, 0.3, 1)))
        forma, antes = redonda(x - w / 2, piso - 22, w, h + 22, 21), p.opacity()
        p.setOpacity(antes * tramo(k, 0.8, 1))                      # su sombra llega al final
        f.pinta(p)
        p.setOpacity(antes)
        p.save()
        p.setClipPath(forma, Qt.IntersectClip)
        f.pinta(p)
        p.restore()
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(tono("#dcebff", 0.75 * arco(k)), 2))
        p.drawPath(forma)
    elif m == "relieve":
        y = piso
        for i, eslabon in enumerate(asoma.renglones(6)):
            q = tramo(k, i / 6 * 0.55, i / 6 * 0.55 + 0.45)
            h = eslabon.h * math.sin(q * math.pi / 2)
            if h >= 0.2:
                tinte(p, eslabon.pinta(p, y=y, h=h + 0.3), "#000000", 0.7 * math.cos(q * math.pi / 2))
                y += h
    elif m == "tela":                                              # como papel de una impresora: a jalones
        f.pinta(p, y=f.y - guardada * (1 - sum(tramo(k, i * 0.2, i * 0.2 + 0.15) for i in range(5)) / 5))
    elif m == "abismo":
        baja = -(f.h - 10) * (1 - pasa(tramo(k, 0, 0.86)))
        p.translate(x, 0)
        p.rotate(2 * math.sin(k * 13) * (1 - k))
        p.translate(-x, 0)
        for lado in (-1, 1):
            cuelga = x + lado * (placa.width() / 2 - 26)
            cadena(p, linea((cuelga, piso - 7), (cuelga, max(piso - 7, f.y + baja + 8))), 0.9 * (1 - tramo(k, 0.7, 1)))
        tinte(p, f.pinta(p, y=f.y + baja), "#04091e", 0.62 * (1 - tramo(k, 0.55, 1)))
    else:
        f.pinta(p, y=f.y - guardada * (1 - tres(k)))
        polvo(p, f.x + 10, f.x + f.w - 10, piso + (f.h - 32) * tres(k), k, 16, 31)
        grieta = linea((placa.left() + 6, piso), (placa.left() + 6, placa.bottom() - 6), (placa.right() - 6, placa.bottom() - 6), (placa.right() - 6, piso))
        brillante(p, grieta, ORO, arco(tramo(k, 0.45, 1)))
    p.restore()


def pintar_ola(p, k, centro, desde, hasta, y):
    """Una luz que sale de él y recorre su barra hacia los dos lados."""
    fuerza = arco(lineal(k, 0.05, 0.75))
    if fuerza < 0.01:
        return
    for lado, punta in ((-1, desde), (1, hasta)):
        x = mezclar(centro, punta, tramo(k, 0.05, 0.75))
        raya(p, centro + lado * max(0.0, abs(x - centro) - 46 * fuerza), x, y, fuerza * 0.7, 1.3)
        mota(p, x, y, 3.0, luz_de_salida(), fuerza)


# ---------------------------------------------------------------------------------------------------------
#  La parte de la ventana: retratarse y ponerse en movimiento
# ---------------------------------------------------------------------------------------------------------
class Salidas:
    """Es una parte de la clase Brooh (ventana_brooh.py)."""
    retrato = None                     # mientras se enrolla o se muestra
    _foto_despierto = None             # su pantalla vacía, mientras despierta o se duerme
    _foto_placa = None

    def a_lo_largo(self):
        """De las medidas de aquí (a lo largo de la orilla, de la orilla hacia adentro) a las de la ventana."""
        if not self.al_lado():
            return QTransform()
        return QTransform(0, 1, 1, 0, 0, 0) if self.lugar() == "izquierda" else QTransform(0, 1, -1, 0, self.borde_lado(), 0)

    def retratar(self, caja, pintar):
        """La Foto de lo que pinta pintar(pintor) dentro de esa caja de la ventana, ya acomodada a lo largo."""
        puntos = self.devicePixelRatioF()
        lienzo = QPixmap((QSizeF(self.size()) * puntos).toSize())
        lienzo.fill(Qt.transparent)
        lienzo.setDevicePixelRatio(puntos)
        pintor = QPainter(lienzo)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
        with guardar_de_una():                              # con las mismas piezas que se van a ver después: no cambia de brillo
            pintar(pintor)
        pintor.end()
        fina = QRectF(caja.topLeft() * puntos, caja.size() * puntos).toAlignedRect() & lienzo.rect()      # en pixeles completos: no se ve borrosa
        lienzo.setDevicePixelRatio(1)
        foto = lienzo.copy(fina)
        lugar = QRectF(QPointF(fina.topLeft()) / puntos, QSizeF(fina.size()) / puntos)
        if self.al_lado():
            foto = foto.transformed(QTransform(0, 1, 1, 0, 0, 0) if self.lugar() == "izquierda" else QTransform(0, -1, 1, 0, 0, 0))
            lugar = self.a_lo_largo().inverted()[0].mapRect(lugar)
        foto.setDevicePixelRatio(puntos)
        return Foto(foto, lugar.x(), lugar.y())

    # ---------- enrollarse ----------
    def retratar_enrollado(self):
        """Se retrata una vez, al empezar a moverse."""
        platica = self.voz_on > 0.3
        clave = VARIANTE_ACTUAL, self.config.get("tono"), self.lugar(), self.devicePixelRatioF(), self.size().toTuple(), platica
        if self.retrato is not None and self.retrato.clave == clave:
            return self.retrato
        antes, al_lado = (self.enrollado_k, self.ojos_k, self.voz_on, self.baila_k, self.apertura), self.al_lado()
        self.enrollado_k, self.ojos_k, self.voz_on, self.baila_k, self.apertura = 1e-6, 0.0, 0.0, 0.0, 0.0      # todo a la vista, dormido y sin sus ojos: esos van aparte
        largo, vivo, cortes = self.a_lo_largo().inverted()[0], None, []
        cara = largo.map(self.lugar_ojos_dormido()[0] if al_lado else self.cara_arriba()[0])
        if al_lado:
            ancho, remates, tramos = self.acomodo_lado()
            brooh = [t for t in tramos if t.nombre == "brooh"]
            todo = self.rect_pieza_lado().adjusted(-14, -16, 14, 16)
            for caja in self.mascara_lado():
                todo = todo.united(QRectF(caja))
            suyo = self.rect_pastilla().adjusted(-14, -remates[0] - 16, 14, remates[1] + 16)
            solo = lambda p: self.pintar_pieza_lado(p, 1.0, ancho, remates, brooh, con_brooh=True)
            se_ven = [t for t in tramos if t.peso > 0.3 and not self.suelta(t.nombre)]
            cortes = [b.a for a, b in zip(se_ven, se_ven[1:]) if "brooh" not in (a.nombre, b.nombre)]
            grosor = max([ancho] + [t.caja.right() for t in se_ven])
        else:
            encoge, islas = self.encoger_islas(), []
            self.midiendo_islas = True
            for _, isla, k in self.islas_en_la_barra():
                islas.append(encoge.mapRect(isla)) if k > 0.3 else None
            barra = encoge.mapRect(self.barras()[0])
            self.midiendo_islas = False
            islas.sort(key=QRectF.left)
            cortes = [(a.right() + b.left()) / 2 for a, b in zip(islas, islas[1:])]
            todo = barra.adjusted(-30, -barra.top(), 30, 16)
            for isla in islas:
                todo = todo.united(isla.adjusted(-12, 0, 12, 18))
            grosor = max([barra.bottom()] + [isla.bottom() + 3 for isla in islas])
            suyo, solo = QRectF(VENTANA_ANCHO / 2 - 60, 0, 120, 66), self.pintar_cuerpo_dormido
            vivo = lambda p: self.pintar_cuerpo_dormido(p)

        def con_todo(p):
            self.pintar_islas(p, sueltas=False)
            if not al_lado:
                self.pintar_alas(p, 1.0)
        barra, cuerpo, ceja = self.retratar(todo, con_todo).sin_orillas(), self.retratar(suyo, solo), None
        if not platica:
            self.enrollado_k = 1.0
            ceja = self.retratar(self.rect_ceja().adjusted(-4, -4, 4, 8), lambda p: self.pintar_ceja(p, 1.0))
        self.enrollado_k, self.ojos_k, self.voz_on, self.baila_k, self.apertura = antes
        self.retrato = Retrato(clave, barra, cuerpo, vivo, ceja, cortes, cara, grosor)
        return self.retrato

    def hueco_enrollado(self):
        """Lo que ocupa mientras se enrolla, para la máscara."""
        barra = self.retratar_enrollado().barra
        return self.a_lo_largo().mapRect(QRectF(barra.x - 6, 0, barra.w + 12, barra.y + barra.h + 34))

    def pintar_enrollandose(self, pintor, sueño, k):
        al_empezar = sueño * (1 - lineal(k, 0, 0.15))
        self.pintar_rayitas(pintor, al_empezar)
        if not self.al_lado():
            self.pintar_placa(pintor, sueño * (1 - lineal(k, 0, 0.5)))
        r = self.retratar_enrollado()
        pintor.save()
        pintor.setOpacity(sueño)
        pintor.setTransform(self.a_lo_largo(), True)
        pintar_enrollado(pintor, r, k)
        pintor.restore()
        if r.ceja is None:
            self.pintar_ceja(pintor, sueño * tramo(k, 0.7, 1))
        else:
            self.pintar_ojos_enrollandose(pintor, sueño, k)
        if al_empezar > 0.01:
            self.pintar_suenos(pintor, al_empezar)
            if self.config.get("no_molestar"):
                self.pintar_luna_no_molestar(pintor, al_empezar)
        pintor.setOpacity(1)

    def pintar_ojos_enrollandose(self, pintor, sueño, k):
        """Viajan de su cara a la pestaña, y en el camino se abren."""
        q, abre = tramo(k, 0.62, 0.92), tramo(k, 0.72, 0.84)
        (desde, chico), hasta = self.lugar_ojos_dormido(False), self.lugar_ojos_dormido(True)[0] + self.baile_en_pestaña()
        respira = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(self.tiempo * 1.8))
        opacidad, centro = sueño * self.ojos_k * self.quedan_ojos(), mezclar(desde, hasta, q)
        if abre < 1:
            pintor.setOpacity(opacidad * mezclar(max(respira, self.baila_k), 1, lineal(k, 0, 0.15)) * (1 - abre))
            pintar_ojos_cerrados(pintor, centro, mezclar(chico, 5.5, q), self.baila_k, self.pose_ojos, self.golpe, self.calidez_ojos)
        if abre > 0:
            pintor.setOpacity(opacidad * abre)
            pintar_ojos(pintor, centro, mezclar(chico, 5.5, q), 6, mezclar(0.2, self.apertura_ojos_ceja(), tramo(k, 0.76, 1)),
                        self.mirada(centro, 0.5) if k > 0.9 else (0, 0))

    # ---------- despertar ----------
    def foto_despierto(self, caja, pintar):
        """Su pantalla sin nada adentro: lo que se arma al despertar."""
        if self._foto_despierto is None:
            self._foto_despierto = self.retratar(caja, pintar)
        return self._foto_despierto

    def pintar_viva(self, pintor, a, forma, vacia):
        """Ya armada, la foto se vuelve su pantalla viva de a poco: lo que sigue a tu mouse no aparece de golpe."""
        k = lineal(a, 0.72, 0.985)
        if k > 0:
            pintor.save()
            pintor.setClipPath(forma, Qt.IntersectClip)
            pintor.setOpacity(k)
            vacia(pintor)
            pintor.restore()

    def pintar_encendido(self, pintor):
        """Al despertar, una luz sale del centro de la barra y enciende los botones a su paso."""
        b, medio, luz = lineal(self.apertura, 0.6, 0.97), PANTALLA_ANCHO / 2, luz_de_salida()
        if not 0 < b < 1:
            return
        lejos = tramo(b, 0, 1) * (medio - 14)
        for x in [x for _, _, x, _ in BARRA]:
            lugar, llega = self.punto_barra(x, 0), abs(x - medio)
            mota(pintor, lugar.x(), lugar.y(), 5, luz, 0.75 * arco(lineal(lejos, llega, llega + 42)))
        for lado in (-1, 1):
            lugar = self.punto_barra(medio + lado * lejos, 0)
            mota(pintor, lugar.x(), lugar.y(), 3, luz, arco(b))

    def barra_encendida(self):
        """Hasta dónde se ve ya la barra de botones."""
        medio = PANTALLA_ANCHO / 2
        lejos = tramo(lineal(self.apertura, 0.6, 0.97), 0, 1) * (medio + 20)
        return QRectF(self.punto_barra(medio - lejos, 0), self.punto_barra(medio + lejos, 0)).normalized().adjusted(-1, -1, 1, 1) \
            .adjusted(*((-46, 0, 46, 0) if self.al_lado() else (0, -46, 0, 46)))

    # ---------- cerrar y abrir ----------
    def foto_isla(self, nombre):
        """Una isla con su pedazo de barra, para que Brooh se la lleve (actor.py). «consola» es su aparato: ahí viven sus ojos."""
        largo, zona = self.a_lo_largo().inverted()[0], self.lugar_isla(nombre).translated(-QPointF(self.pos())).toAlignedRect()
        cara = largo.map(self.punto_casa() - QPointF(self.pos()))
        if nombre == "consola":
            foto = self.retratar(QRectF(zona), lambda p: self.render(p, zona.topLeft(), QRegion(zona), QWidget.RenderFlag(0)))
            return Suelta(foto, 0, cara, 2 * cara.y())
        hacia = 1 if largo.mapRect(QRectF(zona)).center().x() < cara.x() else -1
        if self.al_lado():
            ancho, _, tramos = self.acomodo_lado(entero=True)
            suya = [t for t in tramos if t.nombre == ("musica" if nombre == "iniciar" else nombre)]
            foto = self.retratar(QRectF(zona), lambda p: self.pintar_pieza_lado(p, 1.0, ancho, (SUELTO[MATERIAL_ACTUAL],) * 2, suya))
            return Suelta(foto.sin_orillas(), hacia, cara, max(ancho, suya[0].caja.right()))
        encoge, lejos = self.encoger_islas(), lambda caja: (cara.x() - caja.left() if hacia > 0 else caja.right() - cara.x())
        self.midiendo_islas = True
        cajas = {n: encoge.mapRect(getattr(self, lugar)()) for n, (_, visible, lugar, _) in self.ISLAS.items() if getattr(self, visible) > 0.3}
        self.midiendo_islas = False
        antes = max([35.0] + [lejos(caja) for caja in cajas.values() if lejos(caja) < lejos(cajas[nombre]) - 1])      # 35: hasta ahí llega él
        fuera, self.islas_fuera = self.islas_fuera, set(self.ISLAS) - {nombre}       # solo ella y su barra, desde donde acaba la anterior
        try:
            foto = self.retratar(QRectF(zona).adjusted(-40, -zona.top(), 40, 6), lambda p: self.pintar_islas(p, sueltas=False)).sin_orillas()
        finally:
            self.islas_fuera = fuera
        foto = foto.corte(foto.x, cara.x() - antes) if hacia > 0 else foto.corte(cara.x() + antes, foto.x + foto.w)
        return Suelta(foto, hacia, cara, max(self.piso_barra(), cajas[nombre].bottom() + 3))

    # ---------- «Oye Brooh» ----------
    def foto_placa(self, placa, pintar):
        """La placa mientras sale. Si lo que dice la hace crecer, se retrata otra vez."""
        foto, medida = self._foto_placa or (None, None)
        if foto is None or max(abs(medida.width() - placa.width()), abs(medida.height() - placa.height())) > 2:
            foto = self.retratar(placa.adjusted(-12, -8, 12, 18), pintar)
            self._foto_placa = foto, placa.size()
        return foto


# ---------------------------------------------------------------------------------------------------------
#  Al abrir y cerrar el programa llega y se va por una puerta de su material
# ---------------------------------------------------------------------------------------------------------
PUERTA = QSizeF(188, 228)


def pintar_puerta(p, k, tiempo):
    """(0, 0): su centro. k: 0 = no está, 1 = abierta."""
    if k <= 0:
        return
    m, luz, w, h = MATERIAL_ACTUAL, luz_de_salida(), PUERTA.width(), PUERTA.height()
    x, y = -w / 2, -h / 2
    p.save()
    antes = p.opacity()
    mota(p, 0, 0, 60 * k, luz, 0.35 * k)

    def adentro(forma):
        """Lo que se ve del otro lado: luz."""
        p.save()
        p.setClipPath(forma, Qt.IntersectClip)
        caja = QRectF(x - 60, y - 60, w + 120, h + 120)
        p.fillRect(caja, QColor("#0b0f1c"))
        brillo = QRadialGradient(QPointF(0, 12), h * 0.72)
        for donde, color, a in ((0, BLANCO, 1.0), (0.35, luz, 0.95), (1, luz, 0.35)):
            brillo.setColorAt(donde, tono(color, a))
        p.fillRect(caja, brillo)

    if m == "laca":                                                # una tele grande que se enciende
        ancho, alto = w * tramo(k, 0, 0.45), max(3.0, h * tramo(k, 0.4, 1))
        forma = redonda(-ancho / 2, -alto / 2, ancho, alto, 27)
        adentro(forma)
        for i in range(0, int(h), 6):
            p.fillRect(QRectF(x, y + i, w, 2), QColor(0, 10, 50, 40))
        p.restore()
        brillante(p, forma, PLATA, 1.0, 4, 18)
    elif m == "vidrio":                                            # una burbuja
        r, late = 112 * pasa(k), 0.05 * math.sin(tiempo * 5)
        forma = QPainterPath()
        forma.addEllipse(QPointF(0, 0), r * (1 + late), r * (1 - late))
        adentro(forma)
        p.restore()
        brillante(p, forma, "#e6f1ff", 0.9, 3.5, 12)
        p.setPen(QPen(tono(BLANCO, 0.75), 7, Qt.SolidLine, Qt.RoundCap))
        lejos = max(0.0, r - 15)
        p.drawArc(QRectF(-lejos, -lejos, 2 * lejos, 2 * lejos), 108 * 16, 40 * 16)
    elif m == "relieve":                                           # el iris de un reloj
        r, abre = 118 * tramo(k, 0, 0.35), tramo(k, 0.3, 1)
        forma = QPainterPath()
        forma.addEllipse(QPointF(0, 0), r, r)
        adentro(forma)
        for i in range(8):
            p.save()
            p.rotate(i * 45 + 52 * abre)
            p.setPen(QPen(QColor("#6d737d"), 1.5))
            p.setBrush(QColor("#23262c" if i % 2 else "#2e3239"))
            corre = r * abre * 1.02
            p.drawPolygon(QPolygonF([QPointF(corre, -1.3 * r), QPointF(corre, 0.42 * r), QPointF(1.6 * r, 1.2 * r), QPointF(1.6 * r, -1.3 * r)]))
            p.restore()
        p.restore()
        metal = QLinearGradient(-r, -r, r + 0.1, r + 0.1)
        for donde, color in ((0, "#f4f5f7"), (0.5, "#777d87"), (1, "#dfe2e6")):
            metal.setColorAt(donde, QColor(color))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QBrush(metal), 12))
        p.drawPath(forma)
    elif m == "tela":                                              # dos hojas de madera
        abre, forma = tramo(k, 0.28, 1), redonda(x, y, w, h, 21)
        p.setOpacity(antes * tramo(k, 0, 0.3))
        adentro(forma)
        hoja = w / 2 * (1 - 0.86 * abre)
        for lado in (-1, 1):
            p.save()
            p.setTransform(QTransform(1, -lado * 0.16 * abre, 0, 1, lado * w / 2, y), True)
            caja = QRectF(0 if lado < 0 else -hoja, 0, hoja, h)
            _de_su_barra(p, caja, 4, a_lo_alto=True)
            p.fillRect(caja, tono("#1e0c02", 0.12 + 0.4 * abre))
            p.setPen(QPen(QColor(50, 22, 6, 204), 3))
            p.setBrush(Qt.NoBrush)
            p.drawRect(caja)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#ff9254"))
            p.drawEllipse(QPointF(-lado * (hoja - 13 * (1 - 0.7 * abre)), h / 2), 6 * (1 - 0.5 * abre), 6 * (1 - 0.5 * abre))
            p.restore()
        p.restore()
        p.setBrush(Qt.NoBrush)
        for color, grosor in (("#8a4a22", 12), ("#d18a55", 2)):
            p.setPen(QPen(QColor(color), grosor))
            p.drawPath(forma)
    elif m == "abismo":                                            # un arco de luz que se dibuja desde el suelo
        a, arriba = tramo(k, 0, 0.8), y - 38
        forma = QPainterPath(QPointF(x, -y))
        forma.lineTo(x, arriba + 94)
        forma.quadTo(QPointF(x, arriba + 30), QPointF(0, arriba))
        forma.quadTo(QPointF(-x, arriba + 30), QPointF(-x, arriba + 94))
        forma.lineTo(-x, -y)
        p.save()
        p.setClipRect(QRectF(-w, -y - (h + 40) * a, 2 * w, (h + 40) * a + 8), Qt.IntersectClip)
        adentro(forma)
        p.restore()
        brillante(p, forma, "#e6f3ff", 1.0, 4, 16)
        p.restore()
        for i in range(14):
            sube = (tiempo * 0.35 + _azar_fijo(i, 8)) % 1
            mota(p, (_azar_fijo(i, 9) - 0.5) * w * 1.2, -y - sube * (h + 40), 1.4 + 1.4 * _azar_fijo(i, 2), "#c8dcff", a * arco(sube))
    else:                                                          # un dintel que se arma bloque por bloque, y su losa sube
        abre, forma = tramo(k, 0.3, 1), redonda(x, y, w, h, 7)
        p.setOpacity(antes * tramo(k, 0.1, 0.35))
        adentro(forma)
        _de_su_barra(p, QRectF(x, y - h * tres(lineal(k, 0.35, 1)), w, h), 3)
        p.restore()
        bloques = [(QRectF(lado * (w / 2 + 16) - 20, y + (3 - i) * h / 4, 40, h / 4 + 1), i * 0.07) for i in range(4) for lado in (-1, 1)]
        bloques += [(QRectF(x - 36 + i * (w + 72) / 4, y - 38, (w + 72) / 4, 40), 0.25 + i * 0.04) for i in range(4)]
        for caja, espera in bloques:
            z = tramo(k, espera, espera + 0.22)
            p.setOpacity(antes * z)
            _de_su_barra(p, caja.translated(0, -21 * (1 - z)))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(0, 0, 0, 120), 1.5))
            p.drawRect(caja.translated(0, -21 * (1 - z)))
        p.setOpacity(antes)
        brillante(p, redonda(x + 3, y + 2, w - 6, h - 2, 4), ORO, abre, 3, 11)
    p.restore()


def _de_su_barra(p, caja, veces=1, a_lo_alto=False):
    """La madera o la piedra de su barra, para hacer otras cosas con ella."""
    imagen, d = pieza(f"arriba/{PREFIJO[MATERIAL_ACTUAL]}_barra")
    if imagen.isNull():
        p.fillRect(caja, QColor(90, 70, 50))
        return
    margen = [v * FINO for v in d.get("margen", (0, 0, 0, 0))]
    alto = imagen.height() - margen[1] - margen[3]
    de = QRectF(margen[0] + 30 * FINO, margen[1] + alto * 0.12, alto, alto * 0.76)
    for i in range(veces):
        pedazo = QRectF(caja.x(), caja.y() + i * caja.height() / veces, caja.width(), caja.height() / veces + 0.5)
        p.drawPixmap(pedazo, imagen, de)
