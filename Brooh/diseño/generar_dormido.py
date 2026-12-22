"""
Genera las imágenes de Brooh DORMIDO en el aparato de cada estilo.

Por qué existe este script:
    Las sombras suaves necesitan "desenfoque" (blur), que es lento.
    En vez de calcularlo 80 veces por segundo dentro de Brooh, lo calculamos UNA vez
    aquí y guardamos el resultado como PNG. Brooh solo pega esas imágenes.

Uso (solo cuando cambies el diseño):
    pip install pillow numpy
    python diseño/generar_dormido.py

Crea en la carpeta Frames/, para cada estilo (sufijo: "", "_abismo", "_ruinas"... ver estilos_diseño.py):
    dormido_base{sufijo}.png  -> el aparato donde duerme, con su sombra y sin ojos (cada estilo tiene el suyo)
    dormido_ojos{sufijo}.png  -> los ojos cerrados con su brillo (Brooh los hace "respirar")
    dormido_vivo{sufijo}.png  -> lo que se mueve o alumbra: los lados de la consola, los faros, los glifos... (Estándar no tiene)
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import math
import numpy as np
from estilos_diseño import VARIANTES, pintar_musgo, pintar_brote, contorno

AQUI = Path(__file__).resolve().parent.parent          # carpeta Broo/
FRAMES = AQUI / "Frames"

# ---- Medidas en píxeles "lógicos" (lo que se ve en pantalla) ----
ANCHO, ALTO = 120, 54          # tamaño de la imagen completa
TRAP_ARRIBA, TRAP_ABAJO, TRAP_ALTO = 100, 76, 38   # trapecio invertido (igual que TRAPECIO_* en main.py)
RADIO_ESQUINA = 10            # qué tan redondas son las esquinas de abajo
BROOH_ANCHO = 44               # Brooh dormido
ESCALA = 2                     # se guarda al doble para pantallas nítidas
SS = 3                         # supermuestreo: se dibuja 3 veces más grande y se reduce (bordes suaves)
K = ESCALA * SS

# Los colores de cada estilo están en estilos_diseño.py (VARIANTES[...]["dormido"])


def px(v):
    return int(round(v * K))


def pintar(img, mascara, color, opacidad=1.0):
    capa = Image.new("RGBA", img.size, color + (0,))
    a = np.clip(np.array(mascara, float) * opacidad, 0, 255).astype("uint8")
    capa.putalpha(Image.fromarray(a))
    img.alpha_composite(capa)


def mover(m, dx, dy):
    return ImageChops.offset(m, px(dx), px(dy))


def borrosa(m, r):
    return m.filter(ImageFilter.GaussianBlur(px(r)))


def cuerpo_sin_ojos():
    """Toma el dibujo original de Brooh y le borra los ojos (los pinta de blanco)."""
    a = np.array(Image.open(FRAMES / "mando_01.png").convert("RGBA"))
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    for cx in (187.5, 355.5):                            # centros de los ojos en el dibujo original
        m = ((xx - cx) ** 2 + (yy - 212.5) ** 2 <= 62 ** 2) & (a[:, :, 3] > 0)
        a[m, :3] = 255
        a[m, 3] = 255
    return Image.fromarray(a).split()[3]                # solo la silueta (canal alfa)


def trapecio_redondeado(W, H, cx):
    """Trapecio invertido: ancho arriba, angosto abajo, esquinas de abajo redondeadas."""
    ta, tb, h, r = px(TRAP_ARRIBA) / 2, px(TRAP_ABAJO) / 2, px(TRAP_ALTO), px(RADIO_ESQUINA)
    arriba = -px(10)                                      # empieza fuera de la imagen: arriba queda recto
    esquinas = [(cx - ta, arriba), (cx + ta, arriba), (cx + tb, h), (cx - tb, h)]
    puntos = []
    for i, (x, y) in enumerate(esquinas):
        if y == arriba:                                   # esquinas de arriba: sin redondear
            puntos.append((x, y)); continue
        ax, ay = esquinas[i - 1]; bx, by = esquinas[(i + 1) % 4]
        def hacia(px_, py_):
            dx, dy = px_ - x, py_ - y; L = (dx * dx + dy * dy) ** 0.5
            return x + dx / L * r, y + dy / L * r
        p0, p2 = hacia(ax, ay), hacia(bx, by)
        for k in range(13):                               # curva suave entre p0 y p2 (control = la esquina)
            t = k / 12
            puntos.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * x + t * t * p2[0],
                           (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * y + t * t * p2[1]))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(puntos, fill=255)
    return m


def degradado(mascara, arriba, abajo, y0, y1):
    """La forma pintada de un color que cambia de arriba (fila y0) a abajo (fila y1)."""
    t = np.clip((np.arange(mascara.height) - y0) / (y1 - y0), 0, 1)[:, None, None]
    a = np.zeros((mascara.height, mascara.width, 4), np.uint8)
    a[..., :3] = np.array(arriba) * (1 - t) + np.array(abajo) * t
    a[..., 3] = np.array(mascara)
    return Image.fromarray(a)


def guardar(base, capa_ojos, sufijo, viva=None):
    if isinstance(viva, list):                           # varias piezas sueltas: una debajo de otra en la misma imagen
        pila = Image.new("RGBA", (base.width, base.height * len(viva)))
        for i, pieza in enumerate(viva):
            pila.paste(pieza, (0, i * base.height))
        viva = pila
    for nombre, capa in (("base", base), ("ojos", capa_ojos), ("vivo", viva)):
        if capa is not None:
            capa.resize((capa.width // SS, capa.height // SS), Image.LANCZOS).save(FRAMES / f"dormido_{nombre}{sufijo}.png")


# ---------------------------------------------------------------------------------------------------------
#  Los aparatos: cada estilo tiene el suyo (Estándar conserva el mando clásico, que dibuja generar)
# ---------------------------------------------------------------------------------------------------------
W, H = px(ANCHO), px(ALTO)


def forma(dibujar):
    """Una máscara dibujada en medidas lógicas: x = 0 es el centro de Brooh, y = 0 la orilla de arriba."""
    m = Image.new("L", (W, H), 0)
    dibujar(Lapiz(ImageDraw.Draw(m)))
    return m


class Lapiz:
    """ImageDraw con las medidas lógicas (px y centro ya puestos)."""
    def __init__(self, d):
        self.d = d

    def xy(self, puntos):
        return [(W / 2 + x * K, y * K) for x, y in puntos]

    def caja(self, x0, y0, x1, y1, radio, esquinas=None):
        self.d.rounded_rectangle(self.xy([(x0, y0), (x1, y1)]), px(radio), fill=255, corners=esquinas)

    def circulo(self, x, y, r):
        self.d.ellipse(self.xy([(x - r, y - r), (x + r, y + r)]), fill=255)

    def linea(self, puntos, grueso):
        self.d.line(self.xy(puntos), fill=255, width=px(grueso), joint="curve")

    def poligono(self, puntos):
        self.d.polygon(self.xy(puntos), fill=255)

    def cruceta(self, x, y, largo=4.6, grueso=1.5):
        self.caja(x - largo, y - grueso, x + largo, y + grueso, 0.8)
        self.caja(x - grueso, y - largo, x + grueso, y + largo, 0.8)

    def cuatro(self, x, y, lejos=3.5, r=1.5):
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            self.circulo(x + dx * lejos, y + dy * lejos, r)


def volumen(img, m, arriba, abajo, y0, y1, luz, fuerza=0.5, sombra=0.0, suave=0.9):
    """Una pieza con cuerpo: su sombra sobre lo de atrás, color de arriba a abajo y luz en la orilla de arriba a la izquierda."""
    if sombra:
        pintar(img, borrosa(mover(m, 0.5, 1.1), 1.2), (0, 0, 0), sombra)
    img.alpha_composite(degradado(m, arriba, abajo, px(y0), px(y1)))
    pintar(img, ImageChops.multiply(ImageChops.subtract(m, borrosa(mover(m, suave, suave), suave)), m), luz, fuerza)


def hueco(img, m, color, fuerza=0.8, luz=None):
    """Una pieza hundida: oscura, con la sombra del borde de arriba cayéndole adentro."""
    if luz:
        pintar(img, mover(m, 0.5, 0.7), luz, 0.45)
    pintar(img, m, color)
    pintar(img, ImageChops.multiply(ImageChops.subtract(m, borrosa(mover(m, 1, 1.6), 1.6)), m), (0, 0, 0), fuerza)


def al_piso(img, m, t):
    pintar(img, borrosa(mover(m, 0, 4), 4), (0, 0, 0), t["SOMBRA_PISO"])


def grano(img, m, fuerza, tamano=1, semilla=5):
    """Textura de cuero o piedra: puntitos claros y oscuros solo dentro de la pieza."""
    azar = np.random.default_rng(semilla).normal(0, 1, (H // tamano + 1, W // tamano + 1))
    ruido = Image.fromarray((np.clip(azar * 0.25 + 0.5, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    a = (np.array(ruido, float) - 127.5) * 2
    for signo, color in ((1, (255, 255, 255)), (-1, (0, 0, 0))):
        capa = Image.fromarray(np.clip(a * signo, 0, 255).astype(np.uint8))
        pintar(img, ImageChops.multiply(capa, m), color, fuerza)


def consola(t):
    """Original: una consola portátil. La pantalla negra es su cara y los lados azules (la capa viva) se separan al despertar."""
    base, lados = (Image.new("RGBA", (W, H), (0, 0, 0, 0)) for _ in range(2))
    for x0, x1, esquinas in ((-50, -28.5, (True, False, False, True)), (28.5, 50, (False, True, True, False))):
        lado = forma(lambda d: d.caja(x0, 0.4, x1, 37.6, 17, esquinas))
        al_piso(lados, lado, t)
        volumen(lados, lado, t["LADO"], t["LADO_ABAJO"], 0, 38, (190, 212, 255), 0.75, suave=0.8)
    palancas = forma(lambda d: (d.circulo(-39.5, 11.5, 4.4), d.circulo(39.5, 26.5, 4.4)))
    pintar(lados, mover(palancas, 0, 0.6), (150, 184, 255), 0.5)
    volumen(lados, palancas, (30, 38, 66), (8, 11, 22), 7, 31, t["LUZ"], 0.8)
    pintar(lados, forma(lambda d: (d.circulo(-39.5, 11.5, 2.3), d.circulo(39.5, 26.5, 2.3))), (6, 8, 16), 0.7)
    botones = forma(lambda d: (d.cruceta(-39.5, 26.5, 4.4, 1.45), d.cuatro(39.5, 11.5)))
    pintar(lados, mover(botones, 0, 0.6), (150, 184, 255), 0.5)
    pintar(lados, botones, (10, 14, 28))
    pantalla = forma(lambda d: d.caja(-29.5, 0, 29.5, 38, 5))
    al_piso(base, pantalla, t)
    base.alpha_composite(degradado(pantalla, t["CUERPO"], t["CUERPO_ABAJO"], 0, px(38)))
    reflejo = forma(lambda d: d.poligono([(-29.5, 0), (2, 0), (-16, 38), (-29.5, 38)]))
    pintar(base, ImageChops.multiply(reflejo, pantalla), (190, 212, 255), 0.035)
    pintar(base, contorno(pantalla, px(0.4)), t["FILO"], 0.22)
    return base, lados, (8.5, 20.5)


def escultura(t):
    """Relieve: un control de una sola pieza que sale de la orilla. Todo del mismo color: solo lo dibujan la luz y la sombra."""
    base, viva = (Image.new("RGBA", (W, H), (0, 0, 0, 0)) for _ in range(2))
    C, L, S = t["CUERPO"], t["LUZ"], t["SOMBRA"]
    cuerpo = forma(lambda d: d.caja(-50, -30, 50, 38, 17))
    al_piso(base, cuerpo, t)
    volumen(base, cuerpo, tuple(v + 6 for v in C), tuple(v - 7 for v in C), 0, 38, L, 0.3)
    pintar(base, ImageChops.multiply(ImageChops.subtract(cuerpo, borrosa(mover(cuerpo, -1.6, -1.6), 1.8)), cuerpo), L, 0.45)
    hueco(base, forma(lambda d: d.caja(-20, 8, 20, 29, 10.5)), tuple(v - 14 for v in C), 0.85, L)
    perilla = forma(lambda d: d.circulo(-34.5, 18.5, 8))
    teclas = forma(lambda d: (d.caja(27, 10, 42, 17, 3.5), d.caja(27, 20, 42, 27, 3.5)))
    for m in (perilla, teclas):
        pintar(base, borrosa(mover(m, 1.4, 1.8), 1.8), S, 0.95)
        pintar(base, borrosa(mover(m, -1, -1), 1.2), L, 0.5)
        volumen(base, m, tuple(v + 12 for v in C), tuple(v - 4 for v in C), 9, 28, L, 0.6)
    marca = forma(lambda d: d.linea([(-34.5, 12.6), (-34.5, 16)], 1.5))
    pintar(viva, borrosa(marca, 1.4), t["BRILLO"], 0.9)
    pintar(viva, marca, t["OJO"])
    return base, viva, (8, 18.8)


def tela(img, m, y0, y1):
    """La tela de una bocina: grafito con su tejido de puntitos, hundida en su marco."""
    img.alpha_composite(degradado(m, (74, 71, 69), (46, 44, 43), px(y0), px(y1)))
    ancho, alto = W / 2 / K, H / K
    puntos = [(-ancho + i * 1.7 + (0.85 if j % 2 else 0), j * 1.5) for j in range(int(alto / 1.5) + 1) for i in range(int(2 * ancho / 1.7) + 1)]
    pintar(img, ImageChops.multiply(m, forma(lambda d: [d.circulo(x, y, 0.42) for x, y in puntos])), (18, 17, 17), 0.8)
    pintar(img, ImageChops.multiply(ImageChops.subtract(m, borrosa(mover(m, 0.6, 1.2), 1.2)), m), (0, 0, 0), 0.6)


def perilla(base, viva, x, y, r):
    """La perilla naranja con su escala de puntos. Su marca va en la capa viva: es la que gira."""
    pintar(base, borrosa(mover(forma(lambda d: d.circulo(x, y, r + 0.6)), 0, 0.9), 0.7), (0, 0, 0), 0.45)
    volumen(base, forma(lambda d: d.circulo(x, y, r)), (255, 166, 110), (222, 112, 54), y - r, y + r, (255, 255, 255), 0.7)
    pintar(base, ImageChops.subtract(forma(lambda d: d.circulo(x, y, r * 0.74)), forma(lambda d: d.circulo(x, y, r * 0.74 - 0.35))), (0, 0, 0), 0.22)
    hacia = lambda grados, lejos: (x + math.cos(math.radians(grados)) * lejos, y + math.sin(math.radians(grados)) * lejos)
    pintar(base, forma(lambda d: [d.circulo(*hacia(-240 + i * 30, r + 2.6), 0.5) for i in range(11)]), (250, 236, 214), 0.9)
    pintar(viva, forma(lambda d: d.linea([hacia(-90, r * 0.35), hacia(-90, r * 0.8)], 1.1)), (66, 34, 18))


def radio(t):
    """Analógico: una radio de tela con marco de aluminio, su correa de cuero y una perilla naranja. Sus ojos brillan a
    través del tejido."""
    base, viva = (Image.new("RGBA", (W, H), (0, 0, 0, 0)) for _ in range(2))
    correa = forma(lambda d: d.caja(-55, 13.5, -47, 26.5, 2.6))
    volumen(base, correa, t["CUERPO"], t["CUERPO_ABAJO"], 13, 27, t["LUZ"], 0.5, 0.4)
    cuerpo = forma(lambda d: d.caja(-50, 2, 50, 38, 14))
    al_piso(base, cuerpo, t)
    volumen(base, cuerpo, (242, 239, 234), (178, 174, 167), 2, 38, (255, 255, 255), 0.8)
    frente = forma(lambda d: d.caja(-47.4, 4.6, 47.4, 35.4, 11.6))
    tela(base, frente, 4, 36)
    pintar(base, ImageChops.multiply(frente, borrosa(forma(lambda d: [d.circulo(x, 20, 7) for x in (-13, 13)]), 4)), t["BRILLO"], 0.25)
    volumen(base, forma(lambda d: d.caja(-41.2, 14.5, -39.6, 25.5, 0.8)), t["CUERPO"], t["CUERPO_ABAJO"], 14, 26, t["LUZ"], 0.3)
    perilla(base, viva, 36, 20, 6.6)
    return base, viva, (13, 20)


def curva(*puntos, pasos=14):
    """Una curva suave: sale de puntos[0], la jala cada punto impar y pasa por cada punto par."""
    salida = [puntos[0]]
    for (ax, ay), (bx, by), (cx, cy) in zip(puntos[::2], puntos[1::2], puntos[2::2]):
        for i in range(1, pasos + 1):
            u = i / pasos
            salida.append(tuple((1 - u) ** 2 * a + 2 * (1 - u) * u * b + u * u * c for a, b, c in ((ax, bx, cx), (ay, by, cy))))
    return salida


def bicho(t):
    """Abismo: un bicho bolita que duerme agarrado de la orilla, tapado con su caparazón. La capa viva trae sus piezas sueltas,
    una debajo de otra (Brooh las mueve por separado): antenas y patas, placa de atrás, placa de enfrente, luces y visera."""
    capas = [Image.new("RGBA", (W, H), (0, 0, 0, 0)) for _ in range(6)]
    base, patas, atras, frente, luces, visera = capas
    C, PLATA = t["CUERPO"], (186, 202, 234)
    CLARO, HONDO, BRILLA = (108, 132, 196), (36, 46, 84), (216, 228, 255)

    def coraza(img, m, y0, y1, sombra=0.75):             # una placa: volumen, orilla de abajo oscura y filo de plata
        volumen(img, m, CLARO, HONDO, y0, y1, BRILLA, 0.8, sombra, 0.6)
        pintar(img, ImageChops.multiply(ImageChops.subtract(m, borrosa(mover(m, -0.5, -1.4), 1.2)), m), (4, 7, 18), 0.6)
        pintar(img, contorno(m, px(0.2)), PLATA, 0.5)

    def pata(puntos, grueso):
        trazo = forma(lambda d: (d.linea(puntos, grueso), [d.circulo(x, y, grueso / 2) for x, y in puntos]))
        pintar(base if puntos[-1][1] < 0 else patas, borrosa(mover(trazo, 0, 1.2), 1), (0, 0, 0), 0.4)
        volumen(base if puntos[-1][1] < 0 else patas, trazo, (84, 102, 152), (34, 44, 76), -2, 30, BRILLA, 0.6, suave=0.4)

    panza = lambda x, lado, hondo: forma(lambda d: d.poligono([(-x, -12), (x, -12)] + curva((x, lado), (x - 5, hondo - 3), (0, hondo), (5 - x, hondo - 3), (-x, lado))))
    silueta = panza(39, 15, 36.5)
    al_piso(base, silueta, t)
    for lado in (-1, 1):
        pata([(lado * x, y) for x, y in ((34, 13), (43.5, 10), (47, 3), (46, -3))], 2.7)         # con esta se agarra de la orilla
        pata([(lado * x, y) for x, y in ((34, 21), (43.5, 26), (48, 20.5))], 2.6)
        antena = forma(lambda d: d.linea([(lado * x, y) for x, y in curva((33, 7), (41, 13.5), (51.5, 11.5))], 0.8))
        pintar(patas, antena, PLATA, 0.95)
        punta = forma(lambda d: d.circulo(lado * 52, 11.3, 1.5))
        pintar(patas, borrosa(punta, 1.6), t["BRILLO"])
        pintar(patas, punta, (232, 243, 255))

    # la cara: un hueco oscuro con su cruceta y sus botones; abajo, la luz que se ve cuando separa las placas
    cara = panza(36.5, 18, 34.5)
    pintar(base, cara, (6, 9, 19))
    pintar(base, ImageChops.multiply(borrosa(forma(lambda d: d.caja(-18, 13, 18, 23, 5)), 5), cara), (44, 72, 128), 0.55)
    pintar(base, ImageChops.multiply(borrosa(forma(lambda d: d.linea(curva((-33, 24), (0, 41), (33, 24)), 5)), 1.6), cara), (124, 186, 255), 0.95)
    botones = forma(lambda d: (d.cruceta(-25.5, 18, 4, 1.35), d.cuatro(25.5, 18, 3.2, 1.35)))
    pintar(base, borrosa(botones, 1.4), t["BRILLO"], 0.45)
    volumen(base, botones, (206, 222, 250), (128, 150, 200), 13, 23, (255, 255, 255), 0.5, suave=0.4)

    def banda(x, arriba, baja, alto, punta):             # una placa curva, con un pico en cada lado
        orilla = curva((-x, arriba), (0, arriba + baja), (x, arriba))
        abajo = curva((x - 3.5, arriba + alto), (0, arriba + alto + baja), (-x + 3.5, arriba + alto))
        return forma(lambda d: d.poligono(orilla + curva((x, arriba), (x + punta, arriba), (x + punta, arriba + alto * 0.5), (x + punta * 0.6, arriba + alto), (x - 3.5, arriba + alto))
                                       + abajo + curva((3.5 - x, arriba + alto), (-x - punta * 0.6, arriba + alto), (-x - punta, arriba + alto * 0.5), (-x - punta, arriba), (-x, arriba))))

    segunda, primera = banda(33, 21.6, 16.4, 6.6, 3.4), banda(38.5, 17, 13, 6.8, 4)
    coraza(atras, segunda, 21, 38, 0)
    coraza(frente, primera, 17, 32)
    pintar(frente, ImageChops.multiply(forma(lambda d: d.linea([(0, 22), (0, 31)], 0.5)), primera), (8, 12, 26), 0.7)
    puntos = forma(lambda d: [d.circulo(lado * x, y, 1.05) for lado in (-1, 1) for x, y in ((9, 26.6), (20, 25.2), (30, 23.1))])
    pintar(luces, borrosa(puntos, 1.5), t["BRILLO"])
    pintar(luces, puntos, (236, 246, 255))

    # la visera: tres segmentos encimados, con sus mejillas y dos cuernitos
    yelmo = forma(lambda d: d.poligono([(-40, -12), (40, -12)] + curva((41, 5), (42.5, 12), (38, 17.5), (34.5, 12.5), (27, 12.2), (0, 10.4), (-27, 12.2),
                                                                         (-34.5, 12.5), (-38, 17.5), (-42.5, 12), (-41, 5))))
    coraza(visera, yelmo, 2, 17)
    for y, x in ((6.2, 40.6), (1.4, 40)):
        media = ImageChops.multiply(yelmo, forma(lambda d: d.poligono([(-50, -12), (50, -12)] + curva((x, y + 2.4), (0, y - 1.6), (-x, y + 2.4)))))
        coraza(visera, media, y - 6, y + 4, 0.65)
    cresta = forma(lambda d: d.poligono([(0, 12.6), (-2.6, 8.4), (-1.2, -2), (1.2, -2), (2.6, 8.4)]))
    volumen(visera, cresta, (236, 242, 255), (132, 150, 196), -2, 13, (255, 255, 255), 0.5, 0.6, 0.4)
    for lado in (-1, 1):
        cuerno = forma(lambda d: d.poligono([(lado * x, y) for x, y in curva((37.5, 1), (46, 1.5), (48.5, 8.5)) + curva((48.5, 8.5), (43, 6), (39.5, 7.5))]))
        volumen(visera, cuerno, (238, 244, 255), (136, 152, 196), 0, 9, (255, 255, 255), 0.5, 0.5, 0.5)
    brillo = forma(lambda d: d.linea(curva((-33, 4.6), (-24, 2.6), (-9, 2.2)), 1))
    pintar(visera, borrosa(brillo, 0.35), (225, 235, 255), 0.75)
    return base, [patas, atras, frente, luces, visera], (7.1, 18)


def guardian(t):
    """Ruinas: un guardián de piedra que sale del techo, con su nicho, sus glifos de oro viejo, musgo y un brote."""
    base, viva = (Image.new("RGBA", (W, H), (0, 0, 0, 0)) for _ in range(2))
    C, L, S = t["CUERPO"], t["LUZ"], t["SOMBRA"]
    cuerpo = forma(lambda d: d.poligono([(-46, 6), (46, 6), (46, 17), (44.5, 18.5), (45, 31), (41, 33.5), (38, 38), (12, 38),
                                         (10.5, 36.6), (6, 38), (-35, 38), (-40, 35.5), (-41, 32), (-45, 30), (-44.5, 20), (-46, 18)]))
    dintel = forma(lambda d: d.poligono([(-50, -4), (50, -4), (50, 6), (48.5, 8.6), (22, 8.6), (21, 7.6), (18, 8.6), (-47, 8.6), (-50, 5.5)]))
    al_piso(base, ImageChops.lighter(cuerpo, dintel), t)
    for m, y0, y1, sombra in ((cuerpo, 6, 38, 0), (dintel, 0, 9, 0.8)):
        volumen(base, m, tuple(v + 16 for v in C), tuple(v - 12 for v in C), y0, y1, L, 0.8, sombra, 0.7)
        grano(base, m, 0.13, 7)
        grano(base, m, 0.10, 2, 8)
    grietas = forma(lambda d: (d.linea([(20, 38), (22.5, 33.5), (21.5, 31), (24.5, 28)], 0.5), d.linea([(-30, 0), (-28, 3.5), (-29.5, 6), (-27, 8.4)], 0.5)))
    pintar(base, mover(grietas, 0.3, 0.3), L, 0.5)
    pintar(base, grietas, S, 0.85)
    hueco(base, forma(lambda d: d.poligono([(-19, 13), (19, 13), (20.5, 15), (20.5, 29), (18.5, 31.5), (-18.5, 31.5), (-20.5, 29), (-20.5, 15)])),
          (24, 25, 21), 0.9, L)

    def glifos(d):
        d.linea([(-37.5, 16), (-28.5, 16), (-28.5, 28), (-37.5, 28), (-37.5, 20.5), (-32.5, 20.5), (-32.5, 24)], 1.1)
        d.linea([(33, 15.5), (38, 22), (33, 28.5), (28, 22), (33, 15.5), (33, 15.5)], 1.1)
        d.circulo(33, 22, 1.3)
    oro = forma(glifos)
    hueco(base, oro, (112, 84, 34), 0.5, L)
    pintar(viva, borrosa(oro, 1.5), t["BRILLO"], 0.9)
    pintar(viva, oro, (255, 214, 130))
    pintar_musgo(base, [(W / 2 - px(44), px(8), 1.0), (W / 2 - px(34), px(8.5), 0.6), (W / 2 + px(43), px(7.5), 0.8), (W / 2 + px(40), px(34), 0.7),
                        (W / 2 - px(38), px(35), 0.6)], px(4.2), ImageChops.lighter(cuerpo, dintel))
    pintar_brote(base, W / 2 - px(15), px(13.4), px(8))
    return base, viva, (8, 22.6)


APARATOS = {"original": consola, "relieve": escultura, "analogico": radio, "abismo": bicho, "ruinas": guardian}


def generar_aparato(tema):
    t = VARIANTES[tema]["dormido"]
    base, viva, (lejos, y) = APARATOS[tema](t)
    ojos = forma(lambda d: [d.caja(x - 4, y - 0.95, x + 4, y + 0.95, 0.95) for x in (-lejos, lejos)])
    capa_ojos = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pintar(capa_ojos, borrosa(ojos, 3), t["BRILLO"])
    pintar(capa_ojos, borrosa(ojos, 1.1), t["BRILLO"], 0.8)
    pintar(capa_ojos, ojos, t["OJO"])
    guardar(base, capa_ojos, VARIANTES[tema]["sufijo"], viva)
    print("Listo: tema", tema)


def generar(tema="estandar"):
    if tema in APARATOS:
        return generar_aparato(tema)
    t = VARIANTES[tema]["dormido"]
    CUERPO, SOMBRA, LUZ, OJO, BRILLO = t["CUERPO"], t["SOMBRA"], t["LUZ"], t["OJO"], t["BRILLO"]
    cx = W / 2

    # 1) Trapecio invertido que "cuelga" desde arriba
    trap = trapecio_redondeado(W, H, cx)

    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pintar(base, borrosa(mover(trap, 0, 4), 4), (0, 0, 0), t["SOMBRA_PISO"])          # sombra debajo
    pintar(base, trap, CUERPO)
    pintar(base, ImageChops.multiply(ImageChops.subtract(trap, borrosa(mover(trap, -2, -2), 2)), trap), LUZ, 0.5)

    # 2) Brooh en relieve dentro del trapecio
    sil = cuerpo_sin_ojos()
    bw = px(BROOH_ANCHO)
    bh = int(bw * sil.height / sil.width)
    bx, by = int(cx - bw / 2), px(3)
    b = Image.new("L", (W, H), 0)
    b.paste(sil.resize((bw, bh), Image.LANCZOS), (bx, by))
    pintar(base, ImageChops.multiply(borrosa(mover(b, 1, 1), 1.5), trap), SOMBRA, 0.95)   # sombra abajo-derecha
    pintar(base, b, CUERPO)
    pintar(base, ImageChops.multiply(ImageChops.subtract(b, borrosa(mover(b, 1, 1), 0.7)), b), LUZ, 0.55)  # luz arriba-izquierda

    # 3) Ojos cerrados con brillo
    esc = bw / sil.width
    ojos = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(ojos)
    for ex in (187.5, 355.5):
        d.rounded_rectangle((bx + (ex - 40) * esc, by + 205 * esc, bx + (ex + 40) * esc, by + 220 * esc),
                            8 * esc, fill=255)
    capa_ojos = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pintar(capa_ojos, borrosa(ojos, 2.5), BRILLO, 0.9)
    pintar(capa_ojos, ojos, OJO)

    guardar(base, capa_ojos, VARIANTES[tema]["sufijo"])
    print("Listo: tema", tema)


if __name__ == "__main__":
    for nombre in VARIANTES:
        generar(nombre)
