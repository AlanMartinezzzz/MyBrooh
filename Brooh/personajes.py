"""Los personajes que pasean por las ventanillas, dibujados con cuadritos: pocos colores, planos y nítidos.
Cómo se mueven está en mini_brooh.py.

Cada uno se arma con rectángulos en una hoja chiquita donde un píxel es un cuadrito: x = 0 es el centro y la fila -1 es
la que pisa el suelo. Luego la hoja se agranda sin suavizar. Para agregar uno: una línea en PERSONAJES_MINI y en
HABILIDADES_MINI (utilidades.py) y una función aquí, dentro de DIBUJOS."""
from comun import *
from utilidades import *
from temas import *

registrar_tema(globals())            # recibe ESTILO_ACTUAL: cada apariencia los viste a su manera (vestir())

ANCHO = 34                           # lo que mide Brooh de lado a lado
PISO = 17                            # del centro del cuerpo al suelo
CUADRITO = 2.5
MITAD, ARRIBA, ABAJO = 16, 18, 6     # la hoja: 32 cuadritos de ancho, 18 sobre el suelo y 6 debajo (el fuego del robot)
COLORES = {"arana": "#8d6fd1", "pixel": "#4fae7b", "mochi": "#e58f86", "ninja": "#4a5578", "robot": "#8fa3bd"}      # los demás: piel_de()
CABEZA = {"arana": -10, "fantasma": -12}                   # la fila de arriba del cuerpo (los demás: -11; el mochi la cambia al moverse)
PECHO = {"brooh": -5, "pixel": -5, "fantasma": -4}         # donde les cuelga la radio (los demás: -3)
ROJO, ROJO_OSCURO, METAL, NARANJA, ROSA = map(QColor, ("#e0583f", "#a83a2a", "#c3c9d6", "#ff9a4d", "#f08bab"))
PERILLA, CUERO, CUERO_OSCURO, TELA, HOJA, HOJA_OSCURA = map(QColor, ("#ff9254", "#b07246", "#8a5633", "#3a3736", "#8fc45a", "#5c8a3a"))
AUDIFONO = QColor("#39445f")


def transparente(color, alfa):
    color = QColor(color)
    color.setAlpha(int(limitar(alfa, 0, 255)))
    return color


def mezcla(a, b, cuanto):
    return QColor.fromRgbF(*(limitar(x + (y - x) * cuanto) for x, y in zip(a.getRgbF(), b.getRgbF())))


def piel_de(personaje, ojo):
    """Cada quien tiene su color; Brooh y el Fantasma toman el de los ojos de tu estilo."""
    estilo = QColor.fromHslF(max(0.0, ojo.hslHueF()), min(0.38, ojo.hslSaturationF()), 0.42)
    return mezcla(QColor(COLORES[personaje]), estilo, 0.15) if personaje in COLORES else estilo


def personaje_elegido(config):
    quien = config.get("mini_personaje", "brooh")
    return quien if quien in DIBUJOS else "brooh"


class Hoja:
    """La hoja de cuadritos de un personaje y la pose de este momento."""

    def __init__(self, p, personaje, colores, t, fase, camina, aire, apertura, feliz, mirar, motor, deshecho, voltea, espalda):
        _, abajo, self.ojo, _ = colores
        self.p, self.t, self.aire, self.motor, self.deshecho, self.espalda = p, t, aire, motor, deshecho, espalda
        self.camina, self.activo, self.apertura, self.feliz = camina, camina or aire or motor, apertura, feliz
        self.noche = QColor(*abajo[:3]).darker(150)
        self.piel = piel_de(personaje, self.ojo)
        self.sombra = mezcla(self.piel, self.noche, 0.45)
        self.lado = -1 if voltea < -0.3 else 1 if voltea > 0.3 else 0          # hacia dónde da la cara
        self.mira = round(limitar(voltea * 2 + mirar[0] * 0.2, -2, 2))
        self.cuadro = int(fase / math.pi) % 2 if camina else int(t * 7) % 2 if aire else 0       # qué pata va arriba
        self.respira = 0 if self.activo else int(t * 1.1) % 2                  # parado sube y baja un cuadrito
        self.cabeza, self.pecho, self.medio = CABEZA.get(personaje, -11), PECHO.get(personaje, -3), 7       # medio: medio cuerpo de ancho

    def __call__(self, color, x, y, ancho=1, alto=1):
        self.p.fillRect(x, y, ancho, alto, color)

    def bloque(self, x, y, ancho, alto, color=None, sombra=None):
        """Un cuerpo sin esquinas, con la fila de abajo más oscura."""
        color = color or self.piel
        self(color, x + 1, y, ancho - 2, 1)
        self(color, x, y + 1, ancho, alto - 2)
        self(sombra or self.sombra, x + 1, y + alto - 1, ancho - 2, 1)

    def patas(self, *lugares, ancho=2, color=None):
        for i, x in enumerate(lugares):
            sube = self.activo and i % 2 == self.cuadro
            self(color or self.sombra, x, -3, ancho, 2 if sube else 3)

    def ojos(self, y, separa=3, color=None):
        """Dos rectángulos: abiertos, cerrados (una rayita) o felices (una puntita hacia arriba)."""
        if self.espalda:
            return
        color = color or self.ojo
        for lado in (-1, 1):                               # el ojo de adelante se recorre menos: parece que gira
            x = lado * separa - 1 + (self.mira - lado if self.mira * lado > 0 else self.mira)
            if self.feliz:
                self(color, x, y, 2, 1)
                self(color, x - 1, y + 1)
                self(color, x + 2, y + 1)
            elif self.apertura < 0.4:
                self(color, x, y + 2, 2, 1)
            else:
                self(color, x, y, 2, 3)


def dibujar_brooh(h):
    h.patas(-5, 3)
    h.p.translate(0, h.respira)
    h.bloque(-7, -11, 14, 8, sombra=h.piel)                # recto arriba y más angosto abajo
    h(h.sombra, -5, -3, 10, 1)
    h.ojos(-9)


def dibujar_arana(h):
    for lado in (-1, 1):
        for i in range(3):                                 # tres arcos, uno dentro de otro: salen del cuerpo y bajan al suelo
            sube = h.activo and (i + (lado > 0)) % 2 == h.cuadro
            x, y = 7 + 2 * i, -4 - 2 * i
            h(h.sombra, 5 if lado > 0 else -x, y, x - 5, 1)
            h(h.sombra, x if lado > 0 else -x - 1, y + 1, 1, -y - 1 - sube)
    h.p.translate(0, h.respira)
    h.bloque(-5 - h.lado * 4, -12, 10, 8, h.sombra, h.sombra)                   # la panza, detrás
    if h.lado or h.espalda:
        h(h.ojo, -1 - h.lado * 6, -11, 2, 1)
    h.bloque(-6 + h.lado, -10, 12, 8)
    h.ojos(-7)
    if not h.espalda:
        for x in (-5, 4):                                  # dos ojitos más
            h(h.ojo, x + h.mira // 2, -9)


def dibujar_pixel(h):
    """Bloques grandes de tres tonos, con un par sueltos alrededor."""
    if h.deshecho < 0.05:
        h.patas(-6, -2, 1, 5, ancho=1)
        h.p.translate(0, h.respira)
        h(h.ojo, 7, -13 + int(h.t * 3) % 2)
        h(h.piel, -9, -8 - int(h.t * 2) % 2)
    tonos = (h.piel, mezcla(h.piel, h.sombra, 0.3), mezcla(h.piel, h.sombra, 0.6))
    for fila in range(4):
        for columna in range(7):
            if columna in (0, 6) and fila in (0, 3):       # sin esquinas: así se ve redondo
                continue
            lejos = QPointF((columna - 3) * 1.6 + (columna * 7 + fila * 5) % 7 - 3,
                            (fila - 2) * 1.2 + (columna * 5 + fila * 11) % 7 - 3) * h.deshecho
            grande = 1 if h.deshecho > 0.45 else 2
            h(tonos[(columna + fila * 2) % 3], round(-7 + columna * 2 + lejos.x()), round(-11 + fila * 2 + lejos.y()), grande, grande)
    if h.deshecho < 0.2:
        h.ojos(-9)


def dibujar_fantasma(h):
    tela, orilla = mezcla(h.ojo, h.piel, 0.22), mezcla(h.ojo, h.piel, 0.6)      # el único claro, con ojos oscuros
    h.p.translate(0, -1 - int(h.t * 1.6) % 2)
    onda = int(h.t * (6 if h.activo else 2)) % 2
    manos = -8 if h.aire or h.feliz else -6
    h(orilla, -7, manos, 14, 2)
    h(tela, -3, -13, 6, 1)
    h(tela, -5, -12, 10, 1)
    h(tela, -6, -11, 12, 8)
    h(orilla, -6, -4, 12, 1)
    for x in range(-6, 6, 4):                              # la orilla de la sábana ondea
        h(orilla, x + onda * 2, -3, 2, 1)
    h.ojos(-10, color=h.noche)
    if not h.espalda:
        h(h.noche, h.mira - 1, -6, 2, 2 if h.activo else 1)


def dibujar_mochi(h):
    estira = -2 if h.aire else (0, 1)[h.cuadro] if h.camina else h.respira         # alto y flaco, o bajo y gordo
    ancho, arriba = 8 - (estira < 0) + (estira > 0), -9 + estira
    h.cabeza, h.medio = arriba, ancho
    h(h.piel, -ancho + 4, arriba, 2 * ancho - 8, 1)
    h(h.piel, -ancho + 2, arriba + 1, 2 * ancho - 4, 1)
    h(h.piel, -ancho + 1, arriba + 2, 2 * ancho - 2, 1)
    h(h.piel, -ancho, arriba + 3, 2 * ancho, -arriba - 4)
    h(h.sombra, -ancho + 1, -1, 2 * ancho - 2, 1)
    h.ojos(arriba + 3)
    if not h.espalda:
        for x in (-7, 5):
            h(ROSA, x + h.mira // 2, arriba + 6, 2, 1)


def dibujar_ninja(h):
    atras = -1 if h.lado >= 0 else 1
    en = lambda x, ancho=1: x if atras > 0 else -x - ancho                      # del lado de atrás
    h.patas(-5, 3)
    h.p.translate(0, h.respira)
    for i in range(3):                                     # su espada, en la espalda
        h(METAL, en(5 + i, 2), -13 - i, 2, 1)
    h(h.ojo, en(4, 2), -12, 2, 1)
    aire = int(h.t * 8) % 2 if h.activo else 0
    h(ROJO, en(7, 3), -9 - aire, 3, 1)                     # las cintas
    h(ROJO, en(10, 2), -10 + aire, 2, 1)
    h(ROJO_OSCURO, en(7, 2), -8, 2, 1)
    h(ROJO_OSCURO, en(9, 2), -7 - aire, 2, 1)
    h.bloque(-7, -11, 14, 8, sombra=h.piel)
    h(h.sombra, -5, -3, 10, 1)
    h(ROJO, -7, -10, 14, 2)
    if not h.espalda:
        h(METAL, h.mira - 2, -10, 4, 2)
    h.ojos(-7)


def dibujar_robot(h):
    orilla = h.sombra
    if h.motor:                                            # el fueguito
        largo = 3 + int(h.t * 20) % 2
        h(NARANJA, -2, 0, 4, largo - 1)
        h(NARANJA, -1, 0, 2, largo)
        h(QColor("#fff0c2"), -1, 0, 2, 1)
    h(h.noche, -5, -3, 10, 3)                              # las orugas: los puntitos avanzan
    for x in range(-5 + h.cuadro, 5, 2):
        h(orilla, x, -2)
    h.p.translate(0, h.respira)
    h(orilla, -1, -13, 2, 2)
    h(ROJO if int(h.t * 2) % 2 else ROJO_OSCURO, -1, -14, 2, 1)
    if h.motor:
        ancho = (7, 3)[int(h.t * 24) % 2]
        h(h.ojo, -ancho, -15, 2 * ancho, 1)
    h(orilla, -8, -9, 16, 3)                               # los tornillos de los lados
    h.bloque(-7, -11, 14, 8)
    if h.espalda:                                          # atrás lleva su rejilla
        for y in (-9, -7, -5):
            h(orilla, -3, y, 6, 1)
        return
    h(h.noche, -6, -10, 12, 6)
    h.ojos(-9)


DIBUJOS = {"brooh": dibujar_brooh, "arana": dibujar_arana, "pixel": dibujar_pixel, "fantasma": dibujar_fantasma,
           "mochi": dibujar_mochi, "ninja": dibujar_ninja, "robot": dibujar_robot}


# ---------- lo que se ponen en cada apariencia ----------
# Se dibuja encima (o detrás) del personaje ya terminado: su forma, sus ojos y cómo se mueve no cambian.
def vestir_relieve(h, dibujo):
    """Tallado en la misma pieza que los botones: la luz le pega arriba y la sombra le queda abajo."""
    for color, alfa, corre in ((Qt.white, 95, 1), (Qt.black, 90, -1)):
        orilla = dibujo.copy()                             # lo que queda al quitarle el mismo dibujo corrido un cuadrito
        pincel = QPainter(orilla)
        pincel.setCompositionMode(QPainter.CompositionMode_DestinationOut)
        pincel.drawImage(0, corre, dibujo)
        pincel.setCompositionMode(QPainter.CompositionMode_SourceIn)
        pincel.fillRect(orilla.rect(), transparente(color, alfa))
        pincel.end()
        h.p.drawImage(-MITAD, -ARRIBA, orilla)


def vestir_original(h, dibujo):
    """Sus audífonos, con una luz azul que respira como la de Brooh."""
    luz = mezcla(QColor("#3e74ff"), QColor("#cee0ff"), 0.5 + 0.5 * math.sin(h.t * 2.2))
    h(AUDIFONO, -h.medio + 1, h.cabeza - 2, 2 * h.medio - 2, 1)
    for x in (-h.medio - 1, h.medio - 1):
        h(AUDIFONO, x, h.cabeza - 1, 2, 2)
    for x in (-h.medio - 2, h.medio):
        h(AUDIFONO, x, h.cabeza + 1, 2, 4)
        h(luz, x, h.cabeza + 2, 2, 2)


def vestir_analogico(h, dibujo):
    """Su radio de bolsillo al cuello, que de vez en cuando suelta una notita."""
    if h.espalda:
        h(CUERO_OSCURO, -4, h.cabeza + 4, 8, 1)            # por atrás solo se ve la correa
        return
    x, y = h.mira - 3, min(h.pecho, -3 - int(h.p.transform().dy() - ARRIBA))        # al respirar no se hunde en el piso
    h(METAL, x, y, 6, 3)
    h(TELA, x + 1, y + 1, 3, 2)
    h(PERILLA, x + 4, y + 1)
    h(CUERO, x, y + 2)
    sube = h.t % 7
    if sube < 1.2:                                         # la notita sube y se apaga
        nota = transparente("#ff9254", int(255 * (1 - sube / 1.2)))
        alto = y - 3 - int(sube * 4)
        h(nota, x + 7, alto, 1, 3)
        h(nota, x + 6, alto + 2)
        h(nota, x + 8, alto)


def vestir_abismo(h, dibujo):
    """Una capa que ondea y una lucecita que le da vueltas: allá abajo está oscuro."""
    tela, orilla = QColor("#33456f"), QColor("#24325a")
    h.p.setCompositionMode(QPainter.CompositionMode_SourceOver if h.espalda else QPainter.CompositionMode_DestinationOver)
    atras = -h.lado * 2                                    # de lado, la capa se queda atrás
    onda = int(h.t * (7 if h.activo else 1.5))
    for fila in range(h.cabeza + 4, -1):
        abre = min(2, (fila - h.cabeza - 4) // 2)
        h(tela if fila < -3 else orilla, -h.medio - abre + atras, fila, 2 * (h.medio + abre), 1)
    for i in range(6):                                     # la orilla rota
        if (i + onda) % 2:
            h(orilla, -h.medio - 2 + atras + i * 3, -1, 3, 1)
    vuelta = h.t * 1.3
    h.p.setCompositionMode(QPainter.CompositionMode_DestinationOver if math.sin(vuelta) > 0 else QPainter.CompositionMode_SourceOver)
    x, y = round(12 * math.cos(vuelta)), h.cabeza - 1 + round(1.5 * math.sin(h.t * 2))
    h(transparente("#bfe3ff", 110), x - 1, y, 3, 1)
    h(transparente("#bfe3ff", 110), x, y - 1, 1, 3)
    h.p.setCompositionMode(QPainter.CompositionMode_SourceOver if math.sin(vuelta) <= 0 or abs(x) > h.medio else QPainter.CompositionMode_DestinationOver)
    h(QColor("#f2fbff"), x, y)


def vestir_ruinas(h, dibujo):
    """Lleva tanto tiempo en el templo que le creció musgo y un brote en la cabeza."""
    h.p.setCompositionMode(QPainter.CompositionMode_SourceAtop)                 # el musgo solo cae sobre su cuerpo
    for x, ancho, baja in ((-7, 4, 2), (-3, 2, 1), (2, 3, 1), (5, 3, 3)):
        h(HOJA, x, h.cabeza, ancho, baja)
        h(HOJA_OSCURA, x, h.cabeza + baja, max(1, ancho - 2), 1)
    h.p.setCompositionMode(QPainter.CompositionMode_SourceOver)
    x, mece = -4, int(h.t * (5 if h.activo else 1.2)) % 2
    h(HOJA_OSCURA, x, h.cabeza - 2, 1, 2)
    h(HOJA, x - 3, h.cabeza - 3 - mece, 3, 1)
    h(HOJA, x - 2, h.cabeza - 4 - mece, 2, 1)
    h(HOJA, x + 1, h.cabeza - 4 + mece, 3, 1)
    h(HOJA, x + 1, h.cabeza - 5 + mece, 2, 1)


VESTIR = {"original": vestir_original, "relieve": vestir_relieve, "analogico": vestir_analogico, "abismo": vestir_abismo,
          "ruinas": vestir_ruinas}


def pintar_mini(p, personaje, colores, t=0.0, fase=0.0, camina=False, aire=False, apertura=1.0, feliz=False,
                mirar=(0.0, 0.0), motor=False, deshecho=0.0, voltea=0.0, vuelta=0.0, aplasta=0.0, sube=0.0, piso=True,
                saluda=False):
    """Dibuja a un personaje en este momento. fase: avanza al caminar · aire: lo tienes agarrado · motor: el robotito vuela ·
    deshecho: qué tan regados están los cuadritos del pixel (0 a 1) · voltea: hacia dónde da la cara (-1 a 1) ·
    vuelta: giro completo sobre sí mismo (0 a 1) · aplasta: se achata (+) o se estira (-) · sube: altura de su salto ·
    saluda: levanta la mano y la mueve."""
    frente = math.cos(vuelta * 2 * math.pi)
    dibujo = QImage(2 * MITAD, ARRIBA + ABAJO, QImage.Format_ARGB32_Premultiplied)
    dibujo.fill(Qt.transparent)
    pincel = QPainter(dibujo)
    pincel.translate(MITAD, ARRIBA)
    hoja = Hoja(pincel, personaje, colores, t, fase, camina, aire, apertura, feliz, mirar, motor,
                deshecho, limitar(voltea + math.sin(vuelta * 2 * math.pi), -1, 1), frente < 0)
    DIBUJOS.get(personaje, dibujar_brooh)(hoja)
    if ESTILO_ACTUAL in VESTIR and deshecho < 0.05:
        antes = pincel.transform()
        if ESTILO_ACTUAL == "relieve":                     # usa el dibujo entero, sin lo que subió al respirar
            pincel.resetTransform()
            pincel.translate(MITAD, ARRIBA)
        VESTIR[ESTILO_ACTUAL](hoja, dibujo.copy())
        pincel.setCompositionMode(QPainter.CompositionMode_SourceOver)
        pincel.setTransform(antes)
    if saluda:
        mano = mezcla(hoja.ojo, hoja.piel, 0.6) if personaje == "fantasma" else hoja.piel
        baja = 3 if personaje == "mochi" else 0            # el mochi es más bajito
        hoja(mano, 6, baja - 10, 4, 2)
        hoja(mano, 9 + int(t * 6) % 2, baja - 13, 2, 4)
    pincel.end()
    m = p.deviceTransform()                                # cada cuadrito mide píxeles enteros: todos salen iguales
    escala = math.hypot(m.m11(), m.m12()) or 1.0
    q = max(1, round(CUADRITO * escala)) / escala
    p.save()
    p.translate(0, PISO)
    if piso and deshecho < 1:                              # la sombra en el piso: más lejos, más chica
        ancho = round(6 * limitar(1 - sube / 26, 0.3, 1) * (1 - deshecho))
        p.fillRect(QRectF(-ancho * q, -q * 0.3, 2 * ancho * q, q), QColor(0, 0, 0, 80))
    p.translate(0, -sube)                                  # se achata desde los pies
    p.scale((1 + aplasta * 0.7) * max(0.15, abs(frente)), 1 - aplasta)
    p.setRenderHint(QPainter.SmoothPixmapTransform, False)
    p.drawImage(QRectF(-MITAD * q, -ARRIBA * q, 2 * MITAD * q, (ARRIBA + ABAJO) * q), dibujo)
    p.restore()
