"""Brooh en un costado: el cuerpo que junta a Brooh y sus islas en un solo objeto alto, distinto en cada apariencia.
(Parte de Brooh; ver docs/arquitectura.md → «Brooh en un costado».)

    laca    → una máquina de arcade: la portada es su marquesina y Brooh vive en la pantalla
    vidrio  → un control remoto: Brooh está detrás del vidrio negro
    relieve → un reloj de pulsera: Brooh es la carátula y cada isla, un eslabón de la correa
    tela    → un reloj de péndulo: Brooh es la cara y tu portada, la pesa
    abismo  → un farol de plata que cuelga de un gancho, con sus medallas
    piedra  → un pilar tallado: cada losa es una isla y Brooh se asoma por el nicho

Las piezas se dibujan una sola vez con diseño/generar_lado.py y viven en Frames/lado/. Aquí se juntan a la medida que haga falta,
como si la orilla de la pantalla fuera siempre la derecha (x = 100): el lado izquierdo es el espejo.
costado.py decide dónde va cada cosa y dibuja lo de adentro (letras, portada, botones)."""
import json
from collections import namedtuple

from comun import *
from ajustes import *
from utilidades import *
from temas import *
from luces import _mancha, pintar_luz_viva
from materiales import _rgba, forma_redondeada, luz_de_abajo

registrar_tema(globals())          # recibe MATERIAL_ACTUAL y los colores cuando cambias de estilo

# dentro: de la orilla a lo de adentro; isla: lo que mide a lo ancho; sobra: lo que mide el cuerpo de más; bulto: lo que Brooh
# sobresale del cuerpo; hueco: entre una isla y otra; brooh: el alto de su parte; arriba y abajo: los remates del cuerpo
Medidas = namedtuple("Medidas", "dentro isla sobra bulto hueco brooh arriba abajo")
MEDIDAS_PIEZA = {"laca": Medidas(5, 58, 17, 14, 8, 144, 5, 14), "vidrio": Medidas(10, 56, 16, 0, 8, 64, 16, 34),
                 "relieve": Medidas(13, 58, 15, 14, 12, 100, 21, 46), "tela": Medidas(13, 56, 23, 0, 8, 78, 2, 18),
                 "abismo": Medidas(17, 56, 21, 9, 6, 134, 40, 24), "piedra": Medidas(14, 58, 23, 0, 5, 92, 8, 9)}
SIN_ARRIBA = {"laca": 6, "abismo": 22}                 # lo que crece el remate de arriba cuando no hay música: la tapa, más cadena
# Lo que mide el cuerpo arriba y abajo cuando una isla va sola, sin Brooh
SUELTO = {"laca": 14, "vidrio": 16, "relieve": 4, "tela": 14, "abismo": 14, "piedra": 5}

# Cada isla en Poco, Normal y Mucho: su alto. A lo ancho siempre miden lo mismo, para no tapar lo que tienes abierto
ALTOS_LADO = {
    "laca": {"musica": (66, 90, 204), "hoy": (62, 112, 144), "rend": (62, 118, 126), "enf": (60, 88, 164)},
    "vidrio": {"musica": (60, 104, 196), "hoy": (60, 112, 142), "rend": (58, 114, 126), "enf": (60, 88, 164)},
    "relieve": {"musica": (62, 114, 200), "hoy": (62, 120, 150), "rend": (60, 68, 126), "enf": (62, 88, 164)},
    "tela": {"musica": (58, 140, 212), "hoy": (58, 94, 126), "rend": (54, 72, 126), "enf": (60, 88, 164)},
    "abismo": {"musica": (64, 106, 202), "hoy": (68, 106, 142), "rend": (56, 63, 132), "enf": (60, 94, 170)},
    "piedra": {"musica": (68, 108, 204), "hoy": (62, 122, 154), "rend": (64, 92, 126), "enf": (62, 90, 164)}}
INICIAR_ALTO = {"laca": 90, "vidrio": 86, "relieve": 92, "tela": 92, "abismo": 96, "piedra": 96}      # «Abrir Spotify»

# Un pedazo del cuerpo. a y b: desde qué altura y hasta cuál; caja: lo de adentro; abierta: 0 a 1; nivel: 0, 1 o 2; peso: cuánto ha salido
Tramo = namedtuple("Tramo", "nombre a b caja abierta nivel peso")
AIRE = 30                                              # lo que se sale una sombra
FINO = 2                                               # cuántos píxeles tiene una pieza por unidad
PREFIJO = {"laca": "original", "vidrio": "estandar", "relieve": "relieve", "tela": "analogico", "abismo": "abismo", "piedra": "ruinas"}
_PIEZAS, _DATOS = {}, {}


def pieza(nombre):
    """(imagen, sus datos) de Frames/lado o, si su nombre empieza con «arriba/», de Frames/arriba. Se lee la primera vez que
    hace falta."""
    carpeta, _, sola = nombre.rpartition("/")
    lugar = CARPETA / "frames" / (carpeta or "lado")
    if carpeta not in _DATOS:
        try:
            _DATOS[carpeta] = json.loads((lugar / "piezas.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            registro.exception("No pude leer %s", lugar / "piezas.json")
            _DATOS[carpeta] = {}
    if nombre not in _PIEZAS:
        imagen = QImage(str(lugar / f"{sola}.png"))
        if imagen.isNull():
            registro.warning("No encontré la pieza %s", nombre)
        _PIEZAS[nombre] = QPixmap.fromImage(imagen.convertToFormat(QImage.Format_ARGB32_Premultiplied)) if not imagen.isNull() else QPixmap()
    return _PIEZAS[nombre], _DATOS[carpeta].get(sola, {"x": 0, "y": 0})


class Armado:
    """Donde se juntan las piezas: una imagen del doble de fina, para que las uniones caigan justo en un píxel."""
    def __init__(self, fuera, alto):
        self.fuera = math.ceil(fuera)
        self.imagen = QImage(self.fuera * FINO, math.ceil(alto + 2 * AIRE) * FINO, QImage.Format_ARGB32_Premultiplied)
        self.imagen.fill(Qt.transparent)
        self.p = QPainter(self.imagen)
        self.p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.p.translate((self.fuera - 100) * FINO, AIRE * FINO)
        self.prefijo = PREFIJO[MATERIAL_ACTUAL] + "_"

    def pon(self, nombre, x, y, opacidad=1.0, desde=None, hasta=None, escala=1.0):
        """Una pieza de tamaño fijo, con su origen en (x, y). desde y hasta: a qué alturas se recorta."""
        imagen, d = pieza(self.prefijo + nombre)
        if imagen.isNull() or opacidad < 0.01:
            return
        px, py = round((x + d["x"] * escala) * FINO), round((y + d["y"] * escala) * FINO)
        arriba = 0 if desde is None else max(0, round(desde * FINO) - py)
        abajo = imagen.height() if hasta is None else min(imagen.height(), round(hasta * FINO) - py)
        if abajo <= arriba:
            return
        self.p.setOpacity(opacidad)
        if escala == 1.0:
            self.p.drawPixmap(px, py + arriba, imagen, 0, arriba, imagen.width(), abajo - arriba)
        else:
            self.p.drawPixmap(QRectF(px, py, imagen.width() * escala, imagen.height() * escala), imagen, QRectF(imagen.rect()))
        self.p.setOpacity(1)

    def estira(self, nombre, x0, y0, x1, y1, opacidad=1.0):
        """Una pieza que crece: las esquinas quedan de su tamaño y solo se estira lo de en medio."""
        imagen, d = pieza(self.prefijo + nombre)
        if imagen.isNull() or "margen" not in d or opacidad < 0.01 or y1 - y0 < 3 or x1 - x0 < 3:
            return
        (mx, my, mx1, my1), corte = d["margen"], d["corte"]

        def cortes(largo, antes, despues, c0, c1, a, b):
            """Dónde se corta en la pieza y dónde caen esos cortes en el cuerpo."""
            a, b = round(a * FINO), round(b * FINO)
            cabe = min(1.0, (b - a) / max(1, (c0 + c1) * FINO))
            antes, despues, c0, c1 = (round(v * FINO) for v in (antes, despues, c0, c1))
            return (0, antes + c0, largo - despues - c1, largo), (a - antes, a + round(c0 * cabe), b - round(c1 * cabe), b + despues)
        de_x, a_x = cortes(imagen.width(), mx, mx1, corte[0], corte[2], x0, x1)
        de_y, a_y = cortes(imagen.height(), my, my1, corte[1], corte[3], y0, y1)
        self.p.setOpacity(opacidad)
        for i in range(3):
            for j in range(3):
                va = QRectF(a_x[i], a_y[j], a_x[i + 1] - a_x[i], a_y[j + 1] - a_y[j])
                de = QRectF(de_x[i], de_y[j], de_x[i + 1] - de_x[i], de_y[j + 1] - de_y[j])
                if va.width() > 0 and va.height() > 0 and de.width() > 0 and de.height() > 0:
                    self.p.drawPixmap(va, imagen, de)
        self.p.setOpacity(1)

    def columna(self, nombre, x, y0, y1):
        """Un pedazo que es igual a todo lo largo, de una altura a otra."""
        imagen, d = pieza(self.prefijo + nombre)
        a, b = round(y0 * FINO), round(y1 * FINO)
        if b > a and not imagen.isNull():
            self.p.drawPixmap(QRectF(round((x + d["x"]) * FINO), a, imagen.width(), b - a), imagen, QRectF(0, 0, imagen.width(), imagen.height()))

    def repite(self, nombre, x, y0, y1):
        """Un dibujo que se repite a lo alto: la correa, la malla y la cadena."""
        imagen, d = pieza(self.prefijo + nombre)
        a, b = round(y0 * FINO), round(y1 * FINO)
        if b > a and not imagen.isNull():
            self.p.drawTiledPixmap(QRect(round((x + d["x"]) * FINO), a, imagen.width(), b - a), imagen)

    def tira(self, nombre, x, y0, y1, opacidad=1.0):
        """La piedra no se estira ni se repite: se corta a la medida, y su canto de abajo se funde con lo de arriba."""
        imagen, d = pieza(self.prefijo + nombre)
        if imagen.isNull() or y1 - y0 < 8:
            return
        _, my, _, my1 = d.get("margen", (0, 0, 0, 0))
        base, funde = (round(v * FINO) for v in (my1 + 32, 16))
        clave = nombre + " de abajo"
        if clave not in _PIEZAS:
            pie = imagen.copy(0, imagen.height() - base, imagen.width(), base)
            p = QPainter(pie)
            p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
            luz = QLinearGradient(0, 0, 0, funde)
            luz.setColorAt(0, QColor(0, 0, 0, 0))
            luz.setColorAt(1, QColor(0, 0, 0))
            p.fillRect(pie.rect(), luz)
            p.end()
            _PIEZAS[clave] = pie
        px, a, b = round((x + (d.get("x") or 0)) * FINO), round((y0 - my) * FINO), round((y1 + my1) * FINO)
        self.p.setOpacity(opacidad)
        corta = b - base + funde
        self.p.drawPixmap(px, a, imagen, 0, 0, imagen.width(), max(0, min(corta - a, imagen.height() - base + funde)))
        self.p.drawPixmap(px, b - base, _PIEZAS[clave])
        self.p.setOpacity(1)

    def oscurece(self, y0, y1, cuanto):
        """La luz viene de arriba: el cuerpo se va apagando hacia abajo."""
        luz = QLinearGradient(0, y0 * FINO, 0, y1 * FINO)
        luz.setColorAt(0, QColor(0, 0, 0, 0))
        luz.setColorAt(1, QColor(0, 0, 0, cuanto))
        self.p.setCompositionMode(QPainter.CompositionMode_SourceAtop)
        self.p.fillRect(QRectF((100 - self.fuera) * FINO, -AIRE * FINO, self.imagen.width(), self.imagen.height()), luz)
        self.p.setCompositionMode(QPainter.CompositionMode_SourceOver)


# ---------------------------------------------------------------------------------------------------------
#  El cuerpo de cada apariencia. Todos reciben (armado, alto, tramos, con_brooh) y devuelven su silueta
# ---------------------------------------------------------------------------------------------------------
def centro_lado(material=None):
    """De la orilla al centro de las islas."""
    m = MEDIDAS_PIEZA[material or MATERIAL_ACTUAL]
    return m.dentro + m.isla / 2


def _visible(t):
    """(arriba, abajo, qué tanto se ve) lo compacto de una isla. Saliendo o abriéndose, se va con ella."""
    medio, alto = (t.a + t.b) / 2, t.b - t.a - MEDIDAS_PIEZA[MATERIAL_ACTUAL].hueco
    return medio - alto / 2, medio + alto / 2, limitar((t.peso - 0.35) / 0.65) * (1 - limitar(t.abierta / 0.6))


def _rect(x0, y0, x1, y1, r):
    return forma_redondeada(QRectF(x0, y0, x1 - x0, y1 - y0), min(r, (y1 - y0) / 2, (x1 - x0) / 2))


def _circulo(x, y, r):
    camino = QPainterPath()
    camino.addEllipse(QPointF(x, y), r, r)
    return camino


def _poligono(*puntos):
    camino = QPainterPath(QPointF(*puntos[0]))
    for punto in puntos[1:]:
        camino.lineTo(*punto)
    camino.closeSubpath()
    return camino


def _arcade(h, alto, tramos, con_brooh):
    """Original: una máquina de arcade vista de frente, pegada a la orilla."""
    musica = next((t for t in tramos if t.nombre == "musica" and t.peso > 0.02), None)
    brooh = next((t for t in tramos if t.nombre == "brooh"), None)
    k = limitar((musica.peso - 0.35) / 0.65) if musica is not None else 0.0
    baja = [(0, alto)] if brooh is None else [(0, brooh.a), (brooh.a + 146, alto)]
    fin = alto - 34                                              # donde empieza el pie
    cabeza = min(baja[0][1], fin)
    if k < 0.99:
        h.pon("tapa", 0, 0, hasta=cabeza)
        h.columna("cuerpo", 0, 44, cabeza)
    if musica is not None and k > 0.01:
        arriba = musica.a + 4 - 9                                # la portada queda justo en la marquesina
        h.pon("marquesina", 0, arriba, k, hasta=cabeza)
        h.columna("cuerpo", 0, arriba + 94, cabeza) if k > 0.99 else None
    if brooh is not None:
        h.pon("brooh", 0, brooh.a, hasta=max(fin, brooh.a + 130))
        h.columna("cuerpo", 0, brooh.a + 148, fin)
    h.pon("pie", 0, alto, desde=max(fin, brooh.a + 130 if brooh is not None else 0))
    for t in tramos:
        a, b, ve = _visible(t)
        if t.nombre == "brooh" or ve < 0.01:
            continue
        if t.nombre == "musica":
            if b - a > 87:
                h.estira("vidrio", 35, a + 62, 97, a + 88, ve)
            if b - a > 150:
                h.estira("vidrio", 35, a + 94, 97, b, ve)
        elif t.nombre == "rend" and t.nivel < 2:
            if t.nivel:
                h.estira("placa", 35, a, 97, b, ve)
                if b - a > 112:
                    h.pon("monedas", 66, a + 76, ve)
            h.pon("pozo", 66, a + (38 if t.nivel else 31), ve)
        else:
            h.estira("vidrio", 35, a, 97, b, ve)
    if brooh is not None and fin - brooh.a > 220:
        h.pon("franja", 0, fin - 62)
    # la silueta: el costado azul sale en la marquesina y en la mesa de mandos
    y = musica.a - 5 if k > 0.5 else 0
    izq = [(100, y)] + ([(14, y), (12, y + 4), (12, y + 62), (20, y + 76)] if k > 0.5 else [(24, 0), (20, 6)])
    if brooh is not None:
        izq += [(20, brooh.a + 74), (9, brooh.a + 101), (6, brooh.a + 110), (6, brooh.a + 127), (20, brooh.a + 138)]
    return _poligono(*izq, (20, alto - 8), (100, alto - 8))


def _remoto(h, alto, tramos, con_brooh):
    """Estándar: un control remoto delgado, de aluminio y negro mate."""
    c = 100 - centro_lado()
    h.estira("cuerpo", c - 34, 0, c + 34, alto)
    h.oscurece(0, alto, 60)
    for t in tramos:
        a, b, ve = _visible(t)
        if t.nombre == "brooh":
            h.pon("ventana", c, (t.a + t.b) / 2)
        elif t.nombre == "musica":
            h.pon("pozo", c, a + 30, ve)
        elif t.nombre == "rend" and t.nivel < 2:
            if t.nivel and b - a > 108:
                h.pon("volumen", c, a + 26, ve)
            h.pon("perilla", c, a + (min(84, max(29, b - a - 30)) if t.nivel else 29), ve)
    return _rect(c - 34, 0, c + 34, alto, 33)


def _reloj(h, alto, tramos, con_brooh):
    """Relieve: un reloj de pulsera colgado de una barra; cada isla es un eslabón de la misma correa."""
    c, silueta = 100 - centro_lado(), QPainterPath()
    if con_brooh:
        une = math.floor((alto - 67) / 6) * 6                    # las costillas de la correa van de 6 en 6
        h.pon("barra", 0, 0, hasta=36)
        h.repite("correa", 0, 36, une)
        h.pon("punta", 0, une + 67)
        silueta = _rect(c - 20, 3, c + 20, alto - 2, 16)
    elif len(tramos) > 1:
        h.repite("correa", 0, (tramos[0].a + tramos[0].b) / 2, (tramos[-1].a + tramos[-1].b) / 2)
    for t in tramos:
        a, b, ve = _visible(t)
        if t.nombre == "brooh":
            h.pon("brooh", c, (t.a + t.b) / 2)
            silueta = silueta.united(_circulo(c, (t.a + t.b) / 2, 41))
        elif t.nombre == "rend" and t.nivel < 2:
            h.pon("pozo", c, (a + b) / 2, ve, escala=1.0 if t.nivel else 0.88)
            silueta = silueta.united(_circulo(c, (a + b) / 2, 33.5 if t.nivel else 29.5))
        else:
            h.estira("modulo", c - 31, a, c + 31, b, ve)
            if t.nombre == "musica":
                h.estira("hueco", c - 25.5, a + 5.5, c + 25.5, a + 56.5, ve)
            elif t.nombre == "hoy":
                h.estira("hueco", c - 25, a + 6, c + 25, a + (56 if t.nivel == 0 else 66), ve)
            if b - a > 20:
                silueta = silueta.united(_rect(c - 31, a, c + 31, b, 14))
    return silueta


def _pendulo(h, alto, tramos, con_brooh):
    """Analógico: un reloj de péndulo de nogal. Rendimiento y tu música comparten la caja del péndulo."""
    c = 100 - centro_lado()
    h.estira("cuerpo" if con_brooh else "tabla", c - 38, 0, c + 38, alto)
    h.oscurece(0, alto, 70)
    caja = None                                                  # la caja del péndulo: de la perilla al final de la pesa
    for t in tramos:
        a, b, ve = _visible(t)
        if t.nombre == "brooh":
            h.pon("cara", c, t.a + 38)
        elif t.nombre == "hoy":
            h.estira("papel", c - 29, a, c + 29, b, ve)
        elif t.nombre == "enf":
            _caja_de_malla(h, c, a, b, ve)
        elif ve > 0.01:
            fin = b - (30 if t.nombre == "musica" and b - a > 90 else 0)
            if caja is not None and t.nombre == "musica" and caja[2] > 0.99 and ve > 0.99:
                caja = caja[0], fin, ve
            else:
                if caja is not None:
                    _caja_de_malla(h, c, *caja)
                caja = a, fin, ve
    if caja is not None:
        _caja_de_malla(h, c, *caja)
    for t in tramos:
        a, b, ve = _visible(t)
        if t.nombre == "rend" and t.nivel < 2:
            h.pon("perilla", c, a + (27, 30)[t.nivel], ve)
    abajo = _rect(c - 38, min(40, alto / 2), c + 38, alto, 12)
    return _rect(c - 38, 0, c + 38, alto - 14, 38).united(abajo) if con_brooh else _rect(c - 38, 0, c + 38, alto, 12)


def _caja_de_malla(h, c, a, b, ve):
    if b - a < 12 or ve < 0.01:
        return
    h.estira("caja", c - 29, a, c + 29, b, ve)
    h.p.save()
    h.p.setClipPath(QTransform.fromScale(FINO, FINO).map(_rect(c - 28.6, a + 0.4, c + 28.6, b - 0.4, 8.6)))
    h.p.setOpacity(ve)
    imagen, _ = pieza(h.prefijo + "malla")
    if not imagen.isNull():
        h.p.drawTiledPixmap(QRect(round((c - 29) * FINO), round(a * FINO), imagen.width(), round((b - a) * FINO)), imagen)
    h.p.restore()
    h.estira("vidrio", c - 29, a, c + 29, b, ve)


def _farol(h, alto, tramos, con_brooh):
    """Abismo: de un gancho de plata cuelgan sus medallas y el farol donde vive Brooh (el farol va aparte, porque se mece)."""
    c, silueta, abajo = 100 - centro_lado(), QPainterPath(), None      # abajo: donde termina la pieza anterior; de ahí sale la cadena
    if con_brooh:
        h.pon("gancho", 0, 0)
        abajo = 33
    piezas = []
    for t in tramos:
        a, b, ve = _visible(t)
        if t.nombre == "brooh":
            if abajo is not None:
                h.repite("cadena", c, abajo, t.a + 3)
            abajo = None
            continue
        if t.peso < 0.5:
            continue
        if t.abierta > 0.5:
            a, b = t.a + 3, t.b - 3
        if abajo is not None:
            h.repite("cadena", c, abajo, a + 1)
        abajo = b + 1
        piezas.append((t, a, b, ve))
    for t, a, b, ve in piezas:
        if t.nombre in ("musica", "enf"):
            h.pon("cuernos", c, a - 0.6, ve)
            h.estira("medalla", c - 31.5, a, c + 31.5, b, ve)
            if t.nombre == "musica":
                h.pon("aro", c, a + 32, ve)
        elif t.nombre == "hoy":
            h.estira("escudo", c - 31.5, a, c + 31.5, b, ve)
        elif t.nivel < 2:
            h.pon("pozo", c, a + 31 * (1 if t.nivel else 0.88), ve, escala=1.0 if t.nivel else 0.88)
        else:
            h.estira("medalla", c - 31.5, a, c + 31.5, b, ve)
        if t.nombre == "hoy" and ve > 0.5:
            silueta.addPath(_poligono((c, a), (c + 13, a + 5), (c + 31, a + 6), (c + 31, b - 23), (c + 24, b - 10), (c, b), (c - 24, b - 10),
                                      (c - 31, b - 23), (c - 31, a + 6), (c - 13, a + 5)))
        elif t.nombre == "rend" and t.nivel < 2 and ve > 0.5:
            r = 31 if t.nivel else 27.3
            silueta.addPath(_circulo(c, a + r, r))
        else:
            silueta.addPath(_rect(c - 31.5, a, c + 31.5, b, 31 if ve > 0.5 else 20))
    if con_brooh and abajo is not None:
        h.pon("cristal", c, abajo)
    return silueta


def _pilar(h, alto, tramos, con_brooh):
    """Ruinas: losas talladas contra la cornisa, con su musgo y su liana. Las que se abren son una losa más grande."""
    c, silueta = 100 - centro_lado(), QPainterPath()
    a_la_vista = [t for t in tramos if t.peso > 0.35]
    if con_brooh:
        for y in range(0, math.ceil(alto), 250):                 # la cornisa mide lo que haga falta
            h.tira("cornisa", 0, y, min(alto, y + 266))
    uniones = []
    for i, t in enumerate(a_la_vista):
        a, b, ve = _visible(t)
        a, b = a - 1.4, b + 1.4
        if t.nombre == "brooh":
            h.pon("brooh", 0, t.a + 1.5)
            silueta.addPath(_rect(c - 36.5, t.a + 1.5, c + 34.5, t.b - 1.5, 3))
            uniones.append((t.a, t.b))
            continue
        h.tira(f"losa{1 + i % 2}", 4, a, b, ve)
        silueta.addPath(_rect(c - 38, a, c + 35.5, b, 3))
        uniones.append((a, b))
    for t in a_la_vista:
        a, b, ve = _visible(t)
        if t.nombre == "musica":
            h.pon("aro", c, a + 34, ve)
        elif t.nombre == "hoy" and t.nivel and b - a > 108:
            h.pon("greca", c, a + 11, ve)
            h.pon("liston", c, a + 114, ve)
        elif t.nombre == "rend" and t.nivel < 2:
            h.pon("pozo", c, a + (32, 36)[t.nivel], ve)
            if t.nivel and b - a > 84:
                h.pon("rombos", c, a + 81, ve)
    for i, (a, b) in enumerate(uniones[:-1]):                    # el musgo crece en las juntas, a un lado y al otro
        h.pon("musgo2" if i % 2 else "musgo3", 92 if i % 2 == 0 else 23, b + 1)
    if con_brooh and uniones:
        arriba, fondo = uniones[0][0], uniones[-1][1]
        h.pon("musgo1", 26, arriba + 3)
        h.pon("musgo2", 82, arriba + 1)
        h.pon("brote", 48, arriba + 1)
        h.pon("musgo3", 27, fondo - 2)
        h.pon("musgo2", 75, fondo + 1)
        if fondo - arriba > 190:
            h.pon("liana", 22, arriba + 8)
    return silueta


CUERPOS = {"laca": _arcade, "vidrio": _remoto, "relieve": _reloj, "tela": _pendulo, "abismo": _farol, "piedra": _pilar}


def _ligera(camino):
    """La misma silueta con menos puntos. Al unir figuras Qt parte las curvas en cientos de pedacitos, y con tu música su borde
    se repasa en cada cuadro."""
    ligera = QPainterPath()
    for poligono in map(list, camino.toSubpathPolygons()):
        puntos = [poligono[0]]
        for punto in poligono[1:]:
            if math.hypot(punto.x() - puntos[-1].x(), punto.y() - puntos[-1].y()) > 2:
                puntos.append(punto)
        ligera.addPolygon(QPolygonF(puntos))
        ligera.closeSubpath()
    return ligera


def al_lugar(borde, sentido, y=0.0):
    """De las medidas de las piezas (la orilla en x = 100) a la ventana."""
    return QTransform(1, 0, 0, 1, borde - 100, y) if sentido < 0 else QTransform(-1, 0, 0, 1, borde + 100, y)


def pintar_cuerpo(pintor, borde, sentido, ancho, y, alto, tramos, remates, con_brooh):
    """Dibuja el cuerpo (una vez; después solo se pega) y devuelve su silueta en la ventana. y: dónde empieza."""
    locales = tuple(t._replace(a=t.a - y, b=t.b - y, caja=t.caja.translated(0, -y)) for t in tramos)
    m = MEDIDAS_PIEZA[MATERIAL_ACTUAL]
    fuera = max([ancho + m.bulto] + [t.caja.right() + 6 for t in locales]) + AIRE
    rect = QRectF(borde if sentido > 0 else borde - fuera, y, fuera, alto)
    lugar = al_lugar(borde, sentido, y)
    clave = ("pieza", sentido, con_brooh, round(alto, 1)) + tuple(
        (t.nombre, round(t.a, 1), round(t.b, 1), round(t.caja.right(), 1), round(t.abierta, 2), t.nivel, round(t.peso, 2)) for t in locales)

    def dibujar(p):
        h = Armado(fuera, alto)
        silueta = CUERPOS[MATERIAL_ACTUAL](h, alto, locales, con_brooh)
        for t in locales:                                        # una isla abierta: su panel sale del cuerpo hacia el centro
            if t.abierta > 0.01 and t.b - t.a > 40:
                x0 = 100 - t.caja.right() - 5
                h.estira("panel", x0, t.a + 1, 100 - m.dentro + 5, t.b - 1, limitar(t.abierta / 0.35) * limitar((t.peso - 0.35) / 0.65))
                silueta = silueta.united(_rect(x0, t.a + 1, 100 - m.dentro + 5, t.b - 1, 18))
        h.p.end()
        p.save()
        p.setTransform(lugar, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawImage(QRectF(100 - h.fuera, -AIRE, h.fuera, h.imagen.height() / FINO), h.imagen)
        p.restore()
        return _ligera(silueta)
    if any(0.005 < t.abierta < 0.995 or t.peso < 0.995 for t in locales):      # creciendo: cada cuadro es distinto, no sirve guardarlo
        return lugar.map(dibujar(pintor))
    return lugar.map(dibujo_guardado(pintor, clave, rect, AIRE + 1, dibujar))


# ---------------------------------------------------------------------------------------------------------
#  Lo vivo: lo que se mueve o alumbra encima del cuerpo
# ---------------------------------------------------------------------------------------------------------
def vaiven(tiempo, golpe=0.0):
    """Cuántos grados se mece el farol de Abismo."""
    return 1.5 * math.sin(tiempo * 1.1) + 0.4 * math.sin(tiempo * 2.3 + 1) + 1.3 * golpe * math.sin(tiempo * 3.1)


def lugar_ojos(a, b, tiempo, golpe):
    """(de la orilla hacia el centro, a qué altura, ancho de cada ojo) de sus ojos dormidos."""
    c = centro_lado()
    if MATERIAL_ACTUAL == "laca":
        return 32.5, a + 43, 9.0
    if MATERIAL_ACTUAL == "tela":
        return c, a + 38, 7.6
    if MATERIAL_ACTUAL == "abismo":                              # van dentro del farol: se mecen con él
        return c + 66 * math.sin(math.radians(vaiven(tiempo, golpe))), a + 2 + 66, 9.6
    if MATERIAL_ACTUAL == "piedra":
        return c, a + 45.5, 9.8
    return c, (a + b) / 2 - (1 if MATERIAL_ACTUAL == "vidrio" else 0), 9.0 if MATERIAL_ACTUAL == "vidrio" else 8.4


def color_ojos():
    return {"tela": QColor(255, 206, 160), "piedra": QColor(255, 210, 128)}.get(MATERIAL_ACTUAL, COLOR_OJO)


# ---------- Sus pasos de baile con los ojos ----------
# Cada paso dice cómo van sus ojos: x, y (en anchos de ojo), giro (grados), curva (+ sonríe, - arrullo), abre cada uno (0 a 1),
# desnivel (uno sube y el otro baja) y escala. Reciben: lado (-1 o 1, cambia con cada bombo), golpe y bombo (0 a 1), el tiempo
# y cuántos bombos van.
def _ojos(x=0.0, y=0.0, giro=0.0, curva=0.3, izq=0.0, der=0.0, desnivel=0.0, escala=1.0):
    return x, y, giro, curva, izq, der, desnivel, escala


OJOS_QUIETOS = _ojos(curva=0.0)
PASOS_OJOS = {
    "tranquila": (
        lambda lado, golpe, bombo, t, n: _ojos(0.42 * math.sin(t * 1.7), 0.12 * math.cos(t * 3.4), 8 * math.sin(t * 1.7), 0.26 + 0.1 * golpe),     # se mece
        lambda lado, golpe, bombo, t, n: _ojos(0, 0.26 * math.sin(t * 1.4), 5 * math.sin(t * 0.7), -0.3),                                      # lo arrulla
        lambda lado, golpe, bombo, t, n: _ojos(0.4 * math.sin(t * 0.8), 0, 0, 0.26, *(2 * [0.4 * limitar(1.6 * math.sin(t * 1.1))]))),            # se asoma soñando
    "urbana": (
        lambda lado, golpe, bombo, t, n: _ojos(0.1 * lado, 0.5 * bombo - 0.1, 0, 0.0),                                                        # cabecea
        lambda lado, golpe, bombo, t, n: _ojos(0.45 * lado, 0.16 * bombo, 11 * lado, 0.1, 0.22, 0.22),                                         # se recarga, con flow
        lambda lado, golpe, bombo, t, n: _ojos(0.14 * lado, -0.1 * bombo, 5 * lado, 0.36, 0.8 * (lado > 0), 0.8 * (lado < 0))),                   # guiña uno y otro
    "pop": (
        lambda lado, golpe, bombo, t, n: _ojos(0.42 * lado, -0.36 * golpe, 9 * lado, 0.3 + 0.24 * golpe),                                       # brinca
        lambda lado, golpe, bombo, t, n: _ojos(0.36 * math.cos(t * 5), 0.28 * math.sin(t * 5), 6 * math.cos(t * 5), 0.38),                      # da vueltas
        lambda lado, golpe, bombo, t, n: _ojos(0, -0.25 * golpe, 0, 0.45, *(2 * [0.85 * (lado > 0)]), 0.0, 1 + 0.12 * golpe)),                   # ¡sorpresa!
    "electronica": (
        lambda lado, golpe, bombo, t, n: _ojos(0.4 * (-1, 1, 1, -1)[n % 4], 0.26 * (-1, -1, 1, 1)[n % 4], 0, 0.0, 0.15, 0.15),                  # robot, por esquinas
        lambda lado, golpe, bombo, t, n: _ojos(0, 0, 0, 0.28, desnivel=0.42 * math.sin(t * 7)),                                               # ola: uno sube, otro baja
        lambda lado, golpe, bombo, t, n: _ojos(0, 0, 0, 0.0, *(2 * [0.12 + 0.88 * bombo]), 0.0, 1 + 0.2 * bombo)),                             # parpadea con el bombo
}


def pintar_ojos_cerrados(pintor, centro, ancho, baila=0.0, pose=OJOS_QUIETOS, golpe=0.0, calidez=0.0):
    """Dos rayitas con su brillo, con la misma separación que sus ojos abiertos. baila (0 a 1): con tu música hacen el paso
    que diga la pose (PASOS_OJOS). El lugar (x, y) ya viene en el centro. calidez: de noche, su luz es más suave."""
    color = mezclar_color(color_ojos(), QColor(255, 172, 112), 0.6 * calidez)
    if baila > 0.01:
        _, _, giro, curva, izq, der, desnivel, escala = pose
        grueso = limitar(ancho * 0.34, 1.5, 2.6)                   # arriba hay ojos muy chicos: su rayita es más fina
        pintor.save()
        pintor.translate(centro)
        pintor.rotate(giro * baila)
        pintor.scale(mezclar(1, escala, baila), mezclar(1, escala, baila))
        for lado, abre in ((-1, izq * baila), (1, der * baila)):
            x, y, medio = lado * 1.175 * ancho, lado * desnivel * ancho * baila, ancho / 2 - grueso * 0.38
            _mancha(pintor, x, y, ancho * (2.6 + 0.8 * golpe * baila), ancho * (1.5 + golpe * baila), color, 0.5 + 0.35 * golpe * baila)
            if abre > 0.12:                                        # abierto: la rayita crece a lo alto
                alto = mezclar(grueso, ancho * 1.55, (abre - 0.12) / 0.88)
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(color.lighter(112))
                redondo = min(ancho * 0.42, alto / 2)
                pintor.drawRoundedRect(QRectF(x - ancho * 0.45, y - alto / 2, ancho * 0.9, alto), redondo, redondo)
                continue
            sube = ancho * curva * baila * (1 - abre / 0.12)       # antes de abrirse se aplana
            ojo = QPainterPath(QPointF(x - medio, y + sube / 2))
            ojo.cubicTo(QPointF(x - medio * 0.7, y - sube * 0.85), QPointF(x + medio * 0.7, y - sube * 0.85), QPointF(x + medio, y + sube / 2))
            pintor.setBrush(Qt.NoBrush)
            pintor.setPen(QPen(color.lighter(112), grueso, Qt.SolidLine, Qt.RoundCap))
            pintor.drawPath(ojo)
        pintor.restore()
        return
    for lado in (-1, 1):
        x = centro.x() + lado * 1.175 * ancho
        _mancha(pintor, x, centro.y(), ancho * 2.6, ancho * 1.5, color, 0.5)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color.lighter(112))
        pintor.drawRoundedRect(QRectF(x - ancho / 2, centro.y() - 1.4, ancho, 2.8), 1.4, 1.4)


def _pegar(pintor, nombre, x, y, giro=0.0, sentido=-1):
    """Una pieza que se mueve, girada sobre su origen."""
    imagen, d = pieza(nombre)
    if imagen.isNull():
        return
    pintor.save()
    pintor.setRenderHint(QPainter.SmoothPixmapTransform)
    pintor.translate(x, y)
    if giro:
        pintor.rotate(giro)
    if sentido > 0:
        pintor.scale(-1, 1)
    pintor.drawPixmap(QRectF(d["x"], d["y"], imagen.width() / FINO, imagen.height() / FINO), imagen, QRectF(imagen.rect()))
    pintor.restore()


def pintar_vivo_detras(pintor, borde, sentido, a, b, tiempo, golpe, cerca, siguiente=None):
    """Lo que se mueve en la parte de Brooh, debajo de sus ojos. cerca: 0 a 1, tu mouse o que está despertando.
    siguiente: a qué altura empieza la isla de abajo (None: no hay)."""
    respira, m = 0.5 + 0.5 * math.sin(tiempo * 1.8), MATERIAL_ACTUAL
    x = lambda d: borde + sentido * d
    d, y, _ = lugar_ojos(a, b, tiempo, golpe)
    pintor.setPen(Qt.NoPen)
    if m == "laca":                                              # la pantalla se ilumina, los botones se prenden y la palanca juega sola
        _mancha(pintor, x(d), y + 3, 62, 66, COBALTO_VIVO, 0.16 + 0.12 * respira + 0.4 * golpe + 0.2 * cerca)
        for i, (lejos, baja, color) in enumerate(BOTONES):
            turno = max(0.0, math.cos(tiempo * 1.5 - i * math.pi / 2)) ** 6
            _mancha(pintor, x(lejos), a + baja, 22, 17, color, 0.55 * turno + 0.45 * golpe)
        ladea = 5 * math.sin(tiempo * 0.9) + 12 * golpe * math.sin(tiempo * 5.2)
        _pegar(pintor, "original_palanca", x(60), a + 102, ladea, sentido)
    elif m == "vidrio":
        _mancha(pintor, x(d), y + 2, 58, 40, QColor(110, 150, 240), 0.14 + 0.12 * respira + 0.4 * golpe + 0.2 * cerca)
    elif m == "relieve":                                         # el segundero: un arco de luz que da la vuelta cada minuto
        ahora = QTime.currentTime()
        vuelta = (ahora.second() + ahora.msec() / 1000) / 60
        aro = QRectF(x(d) - 29.6, y - 29.6, 59.2, 59.2)
        pintor.setBrush(Qt.NoBrush)
        for grueso, alfa in ((3.2, 50), (1.1, 255)):
            pintor.setPen(QPen(QColor(255, 206, 104, alfa), grueso, Qt.SolidLine, Qt.FlatCap))
            pintor.drawArc(aro, 90 * 16, -round(360 * 16 * vuelta))
        giro = math.radians(360 * vuelta)
        _mancha(pintor, x(d) + 29.6 * math.sin(giro), y - 29.6 * math.cos(giro), 13, 13, QColor(255, 206, 104), 0.9)
        _mancha(pintor, x(d), y, 44, 30, COLOR_LUZ, 0.10 + 0.08 * respira + 0.4 * golpe + 0.15 * cerca)
    elif m == "tela":                                            # los números, y la luz cálida detrás de la malla
        _mancha(pintor, x(d), y, 46, 34, QColor(255, 140, 70), 0.32 + 0.18 * respira + 0.4 * golpe + 0.2 * cerca)
        letra = fuente("texto", 6, QFont.DemiBold)
        letra.setPixelSize(8)
        pintor.setFont(letra)
        pintor.setPen(TINTA_CAFE)
        for i, numero in enumerate(("12", "3", "6", "9")):
            lugar = QPointF(x(d) + 26.6 * math.sin(i * math.pi / 2), y - 26.6 * math.cos(i * math.pi / 2))
            pintor.drawText(QRectF(lugar.x() - 8, lugar.y() - 6, 16, 12), Qt.AlignCenter, numero)
    elif m == "abismo":                                          # el farol se mece; su luz respira y atrae plancton
        giro, c = vaiven(tiempo, golpe), centro_lado()
        _mancha(pintor, x(c), a + 72, 128 + 12 * respira, 150 + 12 * respira, QColor(70, 130, 250), 0.20 + 0.14 * respira + 0.3 * golpe + 0.15 * cerca)
        radianes = math.radians(giro)
        punta = QPointF(x(c + 129 * math.sin(radianes)), a + 2 + 129 * math.cos(radianes))
        if siguiente is None:
            _pegar(pintor, "abismo_cristal", punta.x(), punta.y() + 1, -giro * sentido, sentido)
        else:
            _eslabones(pintor, punta, QPointF(x(c), siguiente + 1))
        _pegar(pintor, "abismo_brooh", x(c), a + 2, -giro * sentido, sentido)
        _mancha(pintor, x(d), y + 28, 50 + 8 * respira, 44 + 8 * respira, QColor(150, 205, 255), 0.18 + 0.22 * respira + 0.4 * golpe + 0.2 * cerca)
        for i in range(6):
            vuela, lejos = tiempo * (0.3 + 0.06 * i) + i * 2.1, 20 + 9 * (i % 3)
            _mancha(pintor, x(d + lejos * math.cos(vuela)), y + 34 * math.sin(vuela * 0.8 + i), 4.4, 4.4, QColor(206, 228, 255),
                    0.45 + 0.45 * math.sin(tiempo * 1.4 + i))
    elif m == "piedra":                                          # la lumbre del nicho, que tiembla como una vela
        tiembla = 0.5 + 0.3 * math.sin(tiempo * 1.8) + 0.12 * math.sin(tiempo * 7.3) + 0.08 * math.sin(tiempo * 12.1 + 1)
        _mancha(pintor, x(d), y + 8, 66, 62, QColor(255, 160, 60), 0.38 + 0.22 * tiembla + 0.4 * golpe + 0.2 * cerca)
        for i in range(4):                                       # luciérnagas alrededor del musgo
            vuela = tiempo * (0.35 + 0.05 * i) + i * 1.9
            _mancha(pintor, x(d + (34 + 7 * math.sin(vuela * 1.3)) * (1 if i % 2 else -1)), a + 46 + 52 * math.sin(vuela + i), 5, 5, QColor(222, 255, 150),
                    0.4 + 0.5 * math.sin(tiempo * 1.6 + i * 1.7))
    pintor.setPen(Qt.NoPen)


COBALTO_VIVO, TINTA_CAFE, TINTA_CAFE_SUAVE = QColor(60, 120, 255), QColor(58, 42, 30), QColor(110, 86, 66)
BOTONES = ((42, 103, QColor(255, 214, 110)), (30, 98, QColor(100, 240, 180)), (17.5, 103, QColor(240, 245, 255)), (7, 97, QColor(110, 160, 255)))


def _eslabones(pintor, desde, hasta):
    """La cadenita que une el farol con lo de abajo: va de donde esté su punta a donde cuelga la siguiente."""
    cuantos = max(1, round((hasta.y() - desde.y()) / 4.5))
    pintor.setBrush(Qt.NoBrush)
    for i in range(cuantos):
        medio = desde + (hasta - desde) * ((i + 0.5) / cuantos)
        for color, grueso in ((QColor(8, 12, 26, 150), 2.2), (QColor(200, 214, 248), 1.2)):
            pintor.setPen(QPen(color, grueso))
            pintor.drawEllipse(medio, 1.9 if i % 2 == 0 else 0.5, 2.7)
    pintor.setPen(Qt.NoPen)


def pintar_luces(pintor, borde, sentido, ancho, y, alto, tramos, remates, con_brooh, tiempo, golpe, color):
    """La lucecita de cada cuerpo, hecha con lo que tiene cada apariencia. Con tu música late con los bajos."""
    respira, m = 0.5 + 0.5 * math.sin(tiempo * 1.8), MATERIAL_ACTUAL
    x, c = (lambda d: borde + sentido * d), centro_lado()
    pintor.setPen(Qt.NoPen)
    if m == "laca":                                              # un pulso que recorre el tubo del costado, y la luz de la base
        tono = color or QColor(120, 170, 255)
        for i in range(2):
            avance = (tiempo * 0.16 + i / 2) % 1
            brilla = math.sin(avance * math.pi)
            for t in tramos:                                     # el tubo es recto en las islas; junto a Brooh se dobla
                if t.nombre not in ("brooh", "musica") and t.abierta < 0.05 and t.a < y + alto * avance < t.b:
                    _mancha(pintor, x(70), y + alto * avance, 9, 44, QColor(214, 230, 255), 0.9 * brilla)
        _mancha(pintor, x(35), y + alto - 7, 84, 16, tono, 0.4 + 0.25 * respira + 0.35 * golpe)
    elif m == "vidrio":                                          # la rayita de abajo
        tono, fondo = color or QColor(170, 205, 255), y + alto - (24 if con_brooh else 9)
        largo = 10 + 10 * golpe + 3 * respira
        _mancha(pintor, x(c), fondo, largo * 3.4, 20, tono, 0.45 + 0.3 * respira + 0.25 * golpe)
        pintor.setBrush(tono.lighter(118))
        pintor.drawRoundedRect(QRectF(x(c) - largo / 2, fondo - 0.9, largo, 1.8), 0.9, 0.9)
    elif m == "abismo":                                          # cada pieza junta luz en su gema
        for i, t in enumerate(tramos):
            if t.nombre != "brooh" and t.peso > 0.9:
                late = 0.5 + 0.5 * math.sin(tiempo * 1.8 - i * 0.9)
                _mancha(pintor, x(c), t.b - 6, 54, 26, QColor(110, 175, 255), 0.28 + 0.34 * late + 0.4 * golpe)
                _mancha(pintor, x(c), t.b - 4, 10, 10, QColor(224, 240, 255), 0.3 + 0.5 * late)
    elif m == "piedra":                                          # la lumbre se asoma por las juntas
        for i, (antes, t) in enumerate(zip(tramos, tramos[1:])):
            late = 0.5 + 0.5 * math.sin(tiempo * 1.5 - i * 1.1)
            if min(antes.peso, t.peso) > 0.9:
                _mancha(pintor, x(c), t.a, 74, 9, QColor(255, 176, 70), 0.30 + 0.35 * late + 0.4 * golpe)
        _mancha(pintor, x(c), y + alto - 4, 70, 14, QColor(255, 176, 70), 0.25 + 0.3 * respira + 0.4 * golpe)
    elif m == "relieve":                                         # la luz de abajo de cada eslabón
        for t in tramos:
            if t.nombre != "brooh" and t.peso > 0.9 and t.abierta < 0.05 and not (t.nombre == "rend" and t.nivel < 2):
                caja = QRectF(x(c) - 31, t.a + 6, 62, t.b - t.a - 12)
                luz_de_abajo(pintor, caja, 14, 0.4 + 0.25 * respira + golpe, color)
                pintar_luz_viva(pintor, caja, 14, tiempo, golpe)
    else:                                                        # Analógico: la de siempre, en el canto de la madera
        caja = QRectF(x(c) - 38, y, 76, alto)
        luz_de_abajo(pintor, caja, 12, 0.4 + 0.25 * respira + golpe, color)
        pintar_luz_viva(pintor, caja, 12, tiempo, golpe)


def pintar_pesa(pintor, borde, sentido, arriba, centro, tiempo, golpe, sonando):
    """El péndulo de Analógico, sin la portada: devuelve dónde quedó su centro. Con tu música va más lejos."""
    lejos = (5.5 if sonando else 2.6) * math.sin(tiempo * (2.6 if sonando else 1.3))
    c = borde + sentido * centro_lado()
    donde = QPointF(c + lejos, centro - lejos * lejos / 60)
    pintor.setPen(QPen(QColor(0, 0, 0, 70), 3, Qt.SolidLine, Qt.RoundCap))
    pintor.drawLine(QPointF(c + 3, arriba + 4), donde + QPointF(3, -18))
    for color, grueso in ((QColor(150, 146, 140), 2.8), (QColor(240, 237, 231), 1.4)):
        pintor.setPen(QPen(color, grueso, Qt.SolidLine, Qt.RoundCap))
        pintor.drawLine(QPointF(c, arriba), donde + QPointF(0, -20))
    pintor.setPen(Qt.NoPen)
    pintor.setBrush(QColor(232, 228, 220))
    pintor.drawEllipse(QPointF(c, arriba), 3.2, 3.2)
    _pegar(pintor, "analogico_pesa", donde.x(), donde.y(), -lejos * 0.7)
    return donde


# ---------------------------------------------------------------------------------------------------------
#  El medidor de Rendimiento, distinto en cada apariencia
# ---------------------------------------------------------------------------------------------------------
MEDIDOR = {"laca": (21.6, 3.8, QColor(255, 206, 92)), "vidrio": (24.4, 2.6, QColor(198, 218, 255)), "relieve": (23.2, 2.4, QColor(255, 206, 104)),
           "tela": (21.5, 2.0, QColor(255, 222, 184)), "abismo": (20, 3.6, QColor(255, 210, 110)), "piedra": (24, 4, QColor(240, 192, 96))}


def pintar_medidor(pintor, centro, avance, carga, escala=1.0):
    """Cómo va tu procesador, alrededor del número. Del color de tu apariencia; naranja si va cargado y rojo si ya no puede más."""
    m, avance = MATERIAL_ACTUAL, limitar(avance)
    radio, grueso, color = MEDIDOR[m]
    radio *= escala
    color = color if carga < 70 else QColor(255, 146, 64) if carga < 90 else QColor(240, 84, 76)
    if m in ("relieve", "tela"):                                 # puntitos que se van prendiendo
        cuantas = 24 if m == "relieve" else 27
        pintor.setPen(Qt.NoPen)
        for i in range(cuantas):
            giro, prendida = math.radians(-150 + 300 * i / (cuantas - 1)), i / (cuantas - 1) <= avance + 0.01
            x, y = centro.x() + radio * math.sin(giro), centro.y() - radio * math.cos(giro)
            if prendida:
                _mancha(pintor, x, y, 7, 7, color, 0.6)
            pintor.setBrush(color if prendida else QColor(255, 246, 230, 52))
            pintor.drawEllipse(QPointF(x, y), grueso / 2, grueso / 2)
        return
    pintor.setBrush(Qt.NoBrush)
    aro = QRectF(centro.x() - radio, centro.y() - radio, radio * 2, radio * 2)
    if m != "piedra":
        pintor.setPen(QPen(QColor(150, 178, 240, 40), grueso))
        pintor.drawEllipse(aro)
    for ancho, alfa in ((grueso * 2.2, 46), (grueso, 255)):
        pintor.setPen(QPen(_rgba(color, alfa), ancho, Qt.SolidLine, Qt.RoundCap))
        pintor.drawArc(aro, 90 * 16, -round(360 * 16 * avance))
