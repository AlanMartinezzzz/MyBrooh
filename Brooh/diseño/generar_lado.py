"""
Genera las piezas con las que se arma Brooh en un costado, en las seis apariencias.

    original   → una máquina de arcade          analogico → un reloj de péndulo
    estandar   → un control remoto              abismo    → un farol de plata que cuelga
    relieve    → un reloj de pulsera            ruinas    → un pilar tallado

Por qué piezas y no una imagen por apariencia: las islas cambian de alto, se quitan y se abren. Aquí se dibuja cada parte una
sola vez, sin letras ni ojos, y piezas_lado.py las junta a la medida que haga falta.

Uso (solo cuando cambies el diseño):
    pip install pillow numpy
    python diseño/generar_lado.py            todas
    python diseño/generar_lado.py ruinas     solo una

Crea en Frames/lado/ un PNG por pieza (2 píxeles por unidad) y piezas.json, que dice dónde va el origen de cada una.
Las medidas son las de la pantalla: la orilla derecha está en x = 100.
"""
import json
import sys
from multiprocessing import Pool

from taller import *

SALIDA = Path(__file__).resolve().parent.parent / "Frames" / "lado"
sen, cos = (lambda g: math.sin(math.radians(g))), (lambda g: math.cos(math.radians(g)))



def guardar(L, nombre, recorte, origen=(0, 0), forma=None, corte=None):
    """Guarda un pedazo del lienzo. origen: el punto que se pone en su lugar. Si se puede estirar: forma, el rectángulo de la
    pieza sin su sombra, y corte, cuánto de cada orilla no se estira."""
    x0, y0, x1, y1 = (int(round(v * E)) for v in recorte)
    a = lim(L.a[y0:y1, x0:x1])
    c = tono(np.maximum(L.rgb[y0:y1, x0:x1], 0))
    a = np.maximum(a, lim(c.max(axis=2)))                        # lo que alumbra también se ve donde no hay nada detrás
    if x0 <= 0:                                                  # la sombra se apaga antes de la orilla de la imagen
        apaga = lim(np.arange(x1 - x0) / (6 * E))[None, :]
        c, a = c * apaga[..., None], a * apaga
    junto = np.dstack([c, a])
    alto, ancho = junto.shape[0] // 2, junto.shape[1] // 2
    junto = junto[:alto * 2, :ancho * 2].reshape(alto, 2, ancho, 2, 4).mean(axis=(1, 3))
    a = junto[..., 3:]
    rgba = np.dstack([lim(junto[..., :3] / np.maximum(a, 1e-4)), a])
    Image.fromarray((rgba * 255 + 0.5).astype("uint8"), "RGBA").save(SALIDA / f"{nombre}.png", optimize=True)
    if forma is None:
        return nombre, {"x": recorte[0] - origen[0], "y": recorte[1] - origen[1]}
    return nombre, {"margen": [forma[0] - recorte[0], forma[1] - recorte[1], recorte[2] - forma[2], recorte[3] - forma[3]], "corte": corte}


def orilla(f, g=0.7):
    return F(lambda X, Y: abs(f(X, Y)) - g / 2, f.b)


def tornillo(L, x, y, r=1.8, col=(170, 176, 190)):
    L.contacto(circ(x, y, r), None, r=0.6, op=0.5)
    L.solido(circ(x, y, r), col, bisel=r * 0.8, metal=1, rugoso=0.25)
    L.graba(linea([(x - r * 0.55, y - r * 0.3), (x + r * 0.55, y + r * 0.3)], 0.5), 0.7)


# ---------------------------------------------------------------------------------------------------------
#  Original: la máquina de arcade
# ---------------------------------------------------------------------------------------------------------
AZUL = (86, 140, 255)


def mueble(L, fuera, dentro, y0, y1, arriba=(44, 98, 255), abajo=(30, 68, 206)):
    """El costado azul y el frente oscuro, con su tira de luz en medio."""
    f0, f1 = forma(*fuera), forma(*dentro)
    L.sombra(f0, -3, 8, 6, 0.6)
    L.solido(f0, dos(arriba, abajo, y0, y1), bisel=3, rugoso=0.12, barniz=0.8)
    L.contacto(f1, f0, r=1.6, op=0.6, dx=-1.2, dy=1)
    L.solido(f1, dos((30, 33, 45), (20, 23, 32), y0, y1), bisel=1.6, rugoso=0.42, barniz=0.12)
    L.neon(F(lambda X, Y: np.maximum(abs(f1(X, Y)) - 0.55, X - 99.6), f1.b), AZUL, halo=2.4, nucleo=(208, 228, 255))


def vidrio_arcade(L, f, luz=0.2):
    L.hueco(f, (4, 5, 10), hondo=2)
    L.brillo((f.b[0] + f.b[2]) / 2, f.b[1] + (f.b[3] - f.b[1]) * 0.3, 28, 28, (40, 90, 240), luz, f)
    L.cristal(f, (120, 160, 255), op=0, filo=0.2, bisel=2.2, luz_abajo=0.2, reflejo=0.10)


def original():
    L = Lienzo(100, 130)                                         # el mueble derecho: se estira a lo alto
    mueble(L, [(104, -40), (20, -40), (20, 180), (104, 180)], [(104, -40), (30, -40), (30, 180), (104, 180)], -1, 0, (30, 68, 206), (30, 68, 206))
    yield guardar(L, "original_cuerpo", (0, 50, 100, 66))
    recto = L.rgb[55 * E].copy(), L.a[55 * E].copy()
    L = Lienzo(100, 260)                                         # arriba, con la marquesina de la portada
    mueble(L, [(104, 6), (18, 6), (12, 6, 12, 12), (12, 66), (12, 71, 15, 74), (20, 81), (20, 300), (104, 300)],
           [(104, 10.5), (27, 10.5), (23, 10.5, 23, 14.5), (23, 66), (23, 70, 26, 73), (30, 79), (30, 300), (104, 300)], 6, 100)
    L.hueco(caja(27, 15, 98, 69, 4).mas(1.2), (3, 4, 8), hondo=1)
    yield guardar(L, "original_marquesina", (0, 0, 100, 100), (0, 6))
    L = Lienzo(100, 160)                                         # arriba, sin música
    mueble(L, [(104, 6), (27, 6), (20, 6, 20, 13), (20, 220), (104, 220)], [(104, 10.5), (34, 10.5), (30, 10.5, 30, 14.5), (30, 220), (104, 220)], 6, 50)
    yield guardar(L, "original_tapa", (0, 0, 100, 50), (0, 6))
    L = Lienzo(100, 360)                                         # donde vive Brooh: la pantalla y la mesa de mandos
    mueble(L, [(104, 20), (20, 20), (20, 180), (9, 206), (6, 212, 6, 218), (6, 228), (6, 234, 11, 236), (20, 242), (20, 420), (104, 420)],
           [(104, 20), (30, 20), (30, 182), (20, 207), (17, 212, 17, 217), (17, 226), (17, 230, 21, 232), (30, 238), (30, 420), (104, 420)], -1, 0, (30, 68, 206), (30, 68, 206))
    L.hueco(forma((99, 109), (36, 109), (36, 182), (30, 196), (99, 196)), dos((8, 10, 16), (20, 23, 33), 109, 196), hondo=5)
    L.solido(caja(39.5, 113, 95.5, 186, 9), (24, 27, 37), bisel=2.4, rugoso=0.4, barniz=0.2)
    p = caja(43, 116.5, 92, 181, 8)
    L.hueco(p.mas(1.6), (4, 5, 9), hondo=1.2)
    L.solido(p, dos((18, 22, 36), (5, 6, 11), 116, 181), bisel=1.6, rugoso=0.05, barniz=0.25, canto=0.2)
    L.brillo(67.5, 150, 27, 26, (40, 96, 250), 0.5, p)
    z, X, Y = L.zona(p.b, 0)
    L.pon(z, (0, 0, 0), (0.5 + 0.5 * np.sin(Y * 2 * math.pi / 2)) * 0.14 * lim(0.5 - p(X, Y) * E))
    L.cristal(p, (120, 160, 255), op=0, filo=0.34, bisel=6, luz_abajo=0.3, reflejo=0.15)
    L.solido(forma((104, 194), (29, 194), (17.6, 214), (104, 214)), dos((38, 43, 60), (66, 74, 102), 194, 214), bisel=1.2, rugoso=0.3, barniz=0.3)
    frente = forma((104, 213), (17.4, 213), (17, 226), (17, 230, 21, 231), (104, 231))
    L.contacto(frente, None, r=3, op=0.7, dy=5)
    L.solido(frente, dos((44, 50, 70), (18, 20, 29), 213, 231), bisel=1.8, rugoso=0.3, barniz=0.3)
    L.neon(caja(24, 221.6, 99, 222.8, 0.6), AZUL, halo=1.8, nucleo=(214, 230, 255))
    L.hueco(elip(40, 206, 7.4, 4.2), (5, 6, 10), hondo=1.2)
    for bx, by, color in ((58, 207, (255, 204, 86)), (70, 202.5, (90, 226, 172)), (82.5, 207, (240, 245, 255)), (93, 201.5, (86, 140, 255))):
        L.solido(elip(bx, by + 1.2, 6.0, 4.2), (12, 14, 20), bisel=1.4, rugoso=0.3, barniz=0.4)
        L.solido(elip(bx, by - 0.4, 4.9, 3.4), color, bisel=2.8, rugoso=0.1, barniz=0.7, luz=1.05)
        L.brillo(bx, by, 6, 4.4, color, 0.16)
    ancho = 19 * E                                               # la sombra de la mesa se funde con la del costado recto
    for y in range(243 * E, 252 * E):
        t = (y / E - 243) / 9
        L.rgb[y, :ancho] += (recto[0][:ancho] - L.rgb[y, :ancho]) * t
        L.a[y, :ancho] += (recto[1][:ancho] - L.a[y, :ancho]) * t
    yield guardar(L, "original_brooh", (0, 104, 100, 252), (0, 104))
    L = Lienzo(60, 60)                                           # la palanca va aparte, porque se mueve
    L.solido(linea([(30, 40), (30, 24)], 3.0), (210, 216, 232), bisel=1.5, metal=1, rugoso=0.12)
    bola = circ(30, 22, 7.6)
    L.sombra(bola, 2, 6, 2.4, 0.6)
    L.solido(bola, (244, 58, 82), bisel=7.6, rugoso=0.08, barniz=1.0)
    yield guardar(L, "original_palanca", (18, 10, 46, 42), (30, 40))
    L = Lienzo(100, 150)
    f = caja(35, 20, 97, 120, 6)
    vidrio_arcade(L, f)
    yield guardar(L, "original_vidrio", (31, 16, 100, 124), forma=(35, 20, 97, 120), corte=[9, 9, 9, 9])
    L = Lienzo(100, 150)
    f = caja(35, 20, 97, 120, 5)
    L.hueco(f.mas(0.9), (3, 4, 8), hondo=1)
    L.solido(f, dos((62, 68, 88), (30, 34, 46), 20, 120), bisel=1.8, metal=0.5, rugoso=0.34)
    for x in (39.4, 92.6):
        for y in (24.4, 115.6):
            tornillo(L, x, y, 1.6)
    yield guardar(L, "original_placa", (31, 16, 100, 124), forma=(35, 20, 97, 120), corte=[9, 9, 9, 9])
    L = Lienzo(100, 80)
    L.solido(circ(50, 40, 29.4), (150, 158, 178), bisel=2.4, metal=1, rugoso=0.22)
    L.hueco(circ(50, 40, 26.6), (5, 6, 11), hondo=2.4)
    yield guardar(L, "original_pozo", (18, 8, 82, 72), (50, 40))
    L = Lienzo(100, 60)                                          # las ranuras de las monedas
    for x in (37, 63):
        L.hueco(caja(x - 9, 10, x + 9, 40, 3), (8, 9, 14), hondo=1.2)
        s = caja(x - 6.6, 12.6, x + 6.6, 30, 2)
        L.solido(s, dos((255, 120, 84), (214, 56, 44), 12, 30), bisel=2, rugoso=0.12, barniz=0.7, luz=1.1)
        L.hueco(caja(x - 1, 15, x + 1, 27.6, 1), (40, 6, 4), hondo=0.6)
        L.hueco(caja(x - 5, 33.6, x + 5, 36.8, 1), (2, 2, 4), hondo=0.6)
    yield guardar(L, "original_monedas", (24, 6, 76, 44), (50, 10))
    L = Lienzo(100, 80)                                          # la franja pintada del costado
    for k in range(3):
        L.plano(linea([(12, 30 + k * 15), (36, 0 + k * 15)], [7, 4, 2][k]), (150, 205, 255), 0.62 - 0.12 * k, dentro=caja(21.6, 0, 28.6, 80))
    yield guardar(L, "original_franja", (18, 0, 32, 60))
    L = Lienzo(100, 160)
    mueble(L, [(104, -60), (20, -60), (20, 90), (104, 90)], [(104, -60), (30, -60), (30, 90), (104, 90)], 20, 90, (30, 68, 206), (18, 40, 160))
    for x0, x1 in ((23, 39), (84, 104)):
        L.solido(caja(x0, 89, x1, 97, 2), (18, 20, 28), bisel=2, rugoso=0.5)
    yield guardar(L, "original_pie", (0, 60, 100, 116), (0, 97))
    L, f = Lienzo(230, 300), caja(15, 14, 207, 276, 15)          # una isla abierta
    L.sombra(f, -3, 8, 6, 0.6)
    L.solido(f, dos((44, 98, 255), (22, 48, 176), 14, 276), bisel=3, rugoso=0.12, barniz=0.8)
    g = f.mas(-4)
    L.solido(g, (14, 16, 24), bisel=1.4, rugoso=0.4, barniz=0.1)
    L.neon(orilla(g, 0.8), AZUL, halo=2.0, nucleo=(208, 228, 255))
    L.brillo(111, 80, 90, 70, (40, 90, 240), 0.14, g)
    yield guardar(L, "original_panel", (0, 0, 224, 300), forma=(15, 14, 207, 276), corte=[20, 20, 20, 20])


# ---------------------------------------------------------------------------------------------------------
#  Estándar: el control remoto
# ---------------------------------------------------------------------------------------------------------
def carbon(L, f, b=5.0, k=1.0, **otros):
    L.solido(f, dos(rgb((56, 57, 63)) * k, rgb((38, 39, 44)) * k, f.b[1], f.b[3]), bisel=b, rugoso=0.72, canto=0.75, **otros)


def pozo(L, f, hondo=2.2):
    L.hueco(f, dos((20, 21, 24), (27, 28, 32), f.b[1], f.b[3]), hondo=hondo, labio=0.16)


def suave(L, f, k=1.06, b=3.0):
    """Una pieza que apenas se levanta del mismo material."""
    L.sombra(f, 2, 3.6, 2.6, 0.42)
    L.sombra(f, -1.4, -1.8, 2.0, 0.07, (255, 255, 255))
    carbon(L, f, b, k)


def estandar():
    for nombre, ancho, alto, r in (("cuerpo", 68, 200, 33), ("panel", 192, 262, 24)):
        L, f = Lienzo(ancho + 44, alto + 44), caja(20, 16, 20 + ancho, 16 + alto, r)
        L.sombra(f, 3, 9, 6, 0.6)
        L.solido(f, (120, 123, 132), bisel=2.4, metal=0.95, rugoso=0.34)
        carbon(L, f.mas(-1.7), 9, 1.04)
        lados = r + 4
        yield guardar(L, "estandar_" + nombre, (0, 0, ancho + 42, alto + 44), forma=f.b, corte=[lados] * 4)
    L = Lienzo(80, 80)
    pozo(L, circ(40, 40, 28.5), 1.8)
    yield guardar(L, "estandar_pozo", (8, 8, 72, 72), (40, 40))
    L = Lienzo(80, 80)
    pozo(L, circ(40, 40, 28.5), 1.8)
    L.plano(anillo(40, 40, 24.4, 2.6), (255, 255, 255), 0.09)
    suave(L, circ(40, 40, 20), 1.12, 5)
    yield guardar(L, "estandar_perilla", (8, 8, 72, 72), (40, 40))
    L, v = Lienzo(80, 80), caja(13, 14, 67, 66, 22)              # el vidrio negro donde vive Brooh
    pozo(L, v.mas(1.6), 1.4)
    L.solido(v, (9, 10, 13), bisel=1.6, rugoso=0.06, barniz=0.3)
    L.brillo(40, 40, 22, 15, (90, 130, 220), 0.20, v)
    L.cristal(v, (200, 215, 255), op=0, filo=0.26, bisel=5, luz_abajo=0.05, reflejo=0.10)
    yield guardar(L, "estandar_ventana", (8, 8, 72, 72), (40, 40))
    L = Lienzo(60, 80)                                           # el botón del volumen
    suave(L, caja(16, 14, 44, 66, 14), 1.12, 5)
    yield guardar(L, "estandar_volumen", (4, 4, 58, 80), (30, 40))


# ---------------------------------------------------------------------------------------------------------
#  Relieve: el reloj de pulsera
# ---------------------------------------------------------------------------------------------------------
def acero(L, f, b=2.0, **otros):
    L.solido(f, (206, 208, 214), bisel=b, metal=1, rugoso=otros.pop("rugoso", 0.22), **otros)


def negro(L, f, hondo=2.4):
    L.hueco(f, (12, 12, 14), hondo=hondo, labio=0.22)


def mate(L, f, b=4.5, k=1.05):
    L.sombra(f, 3, 7, 5, 0.55)
    L.sombra(f, -1.6, -1.8, 2.2, 0.10, (255, 255, 255))
    L.solido(f, dos(rgb((66, 67, 74)) * k, rgb((38, 39, 44)) * k, f.b[1], f.b[3]), bisel=b, rugoso=0.78, canto=0.9)
    L.neon(orilla(f.mas(-3.6), 0.45), (200, 206, 220), halo=0.6, op=0.16)


def correa(L, pasos):
    f = forma(*pasos)
    L.sombra(f, 3, 7, 5, 0.5)
    L.solido(f, (43, 44, 49), bisel=5, rugoso=0.8, canto=0.7, relieve=lambda X, Y: -0.55 * ss(0.75, 1.0, np.cos(Y * 2 * math.pi / 6)))


def relieve():
    c = 58
    L = Lienzo(100, 90)
    correa(L, [(c - 20, -60), (c + 20, -60), (c + 20, 150), (c - 20, 150)])
    yield guardar(L, "relieve_correa", (20, 48, 100, 54))
    L = Lienzo(100, 90)                                          # la barra de la que cuelga
    barra = caja(34, 10, 112, 17, 3.5)
    L.sombra(barra, 2, 5, 3, 0.5)
    acero(L, barra, 3.4)
    L.solido(caja(94, 3, 112, 24, 3), (60, 61, 67), bisel=2.4, rugoso=0.5)
    correa(L, [(c - 20, 10), (c - 20, 4, c - 14, 4), (c + 14, 4), (c + 20, 4, c + 20, 10), (c + 20, 150), (c - 20, 150)])
    yield guardar(L, "relieve_barra", (20, 0, 100, 36))
    L = Lienzo(100, 150)                                         # la punta, con sus agujeros
    correa(L, [(c - 20, -60), (c + 20, -60), (c + 20, 50), (c + 17, 104), (c + 16, 120, c, 121), (c - 16, 120, c - 17, 104), (c - 20, 50)])
    for y in (84, 94, 104):
        negro(L, elip(c, y, 2.8, 2.0), 1.0)
    yield guardar(L, "relieve_punta", (20, 54, 100, 144), (0, 121))
    L, y = Lienzo(100, 130), 62                                  # el cronógrafo donde vive Brooh
    for l in (-1, 1):
        for s in (-1, 1):
            f = forma((c + l * 13, y + s * 30), (c + l * 26, y + s * 26), (c + l * 25, y + s * 47), (c + l * 15, y + s * 48))
            L.contacto(f, None, op=0.5)
            acero(L, f, 3, rugoso=0.35)
    for yy, w in ((y, 7), (y - 19, 4.5), (y + 19, 4.5)):
        corona = caja(12.5, yy - w, 24, yy + w, 2.2)
        L.sombra(corona, 2, 4, 2, 0.5)
        acero(L, corona, 1.8, rugoso=0.3)
        for i in range(int(w)):
            L.graba(linea([(13, yy - w + 1.4 + i * 2), (17, yy - w + 1.4 + i * 2)], 0.6), 0.5)
    f = circ(c, y, 41)
    L.sombra(f, 3, 8, 5, 0.55)
    L.solido(f, (170, 173, 181), bisel=5, metal=1, rugoso=0.3)
    L.solido(dentado(c, y, 37.4, 0.8, 90), (74, 76, 84), bisel=2.4, metal=0.8, rugoso=0.35)
    L.solido(circ(c, y, 35), (26, 27, 31), bisel=1.6, rugoso=0.3, barniz=0.3)
    for i in range(12):
        L.plano(linea([(c + 32.4 * sen(i * 30), y - 32.4 * cos(i * 30)), (c + 34.2 * sen(i * 30), y - 34.2 * cos(i * 30))], 1.0), (230, 232, 238), 0.9)
    e = circ(c, y, 30.6)
    negro(L, e, 2.6)
    for i in range(60):
        r0, gordo = 25.4 if i % 5 == 0 else 27.4, i % 5 == 0
        L.plano(linea([(c + r0 * sen(i * 6), y - r0 * cos(i * 6)), (c + 29 * sen(i * 6), y - 29 * cos(i * 6))], 1.1 if gordo else 0.4), (255, 255, 255), 0.9 if gordo else 0.32)
    L.brillo(c, y, 20, 12, (150, 160, 195), 0.24, e)
    L.cristal(circ(c, y, 34), (255, 255, 255), op=0, filo=0.4, bisel=6, luz_abajo=0.05, reflejo=0.13)
    yield guardar(L, "relieve_brooh", (6, 6, 100, 126), (c, y))
    L, f = Lienzo(100, 150), caja(27, 16, 89, 116, 14)
    mate(L, f)
    yield guardar(L, "relieve_modulo", (10, 4, 100, 146), forma=f.b, corte=[17, 17, 17, 17])
    L, f = Lienzo(80, 90), caja(10, 10, 60, 70, 9)
    negro(L, f, 2.2)
    yield guardar(L, "relieve_hueco", (6, 6, 64, 74), forma=f.b, corte=[11, 11, 11, 11])
    L, y = Lienzo(100, 100), 50
    f = circ(50, y, 33.5)
    L.contacto(f, None, r=3, op=0.7, dy=4)
    L.solido(f, (170, 173, 181), bisel=4, metal=1, rugoso=0.3)
    L.solido(circ(50, y, 29.8), (40, 41, 46), bisel=1.6, rugoso=0.5)
    g = circ(50, y, 27.4)
    negro(L, g, 2.2)
    L.cristal(g, (255, 255, 255), op=0, filo=0.3, bisel=5, luz_abajo=0.05, reflejo=0.10)
    yield guardar(L, "relieve_pozo", (6, 6, 94, 98), (50, y))
    L, f = Lienzo(230, 300), caja(15, 14, 207, 276, 18)
    mate(L, f)
    negro(L, f.mas(-6), 2.2)
    yield guardar(L, "relieve_panel", (0, 0, 224, 300), forma=f.b, corte=[22, 22, 22, 22])


# ---------------------------------------------------------------------------------------------------------
#  Analógico: el reloj de péndulo
# ---------------------------------------------------------------------------------------------------------
MALLA = 9 / (2 * 2 * 0.866)                                      # la malla se repite cada 9 píxeles: así no se nota la unión


def madera(X, Y):
    veta = ruido(*X.shape, 5, 5, 3, sx=0.5, sy=16)
    return rgb((176, 108, 62)) + (rgb((112, 62, 34)) - rgb((176, 108, 62))) * ss(0.25, 0.75, veta)[..., None]


def tabla(L, f):
    L.sombra(f, 3, 9, 6, 0.6)
    L.solido(f, madera, bisel=4.4, rugoso=0.42, barniz=0.22, canto=0.8, relieve=lambda X, Y: 0.10 * (ruido(*X.shape, 1.6, 3, 5, sx=0.4, sy=12) - 0.5))


def malla(L, f, k=1.0):
    def tono_malla(X, Y):
        alto = Y / (MALLA * 0.866)
        fila = np.floor(alto)
        x = (X / MALLA + 0.5 * (fila % 2)) % 1 - 0.5
        r = np.hypot(x * MALLA, ((alto % 1) - 0.5) * MALLA * 0.866)
        medio, lejos = (f.b[0] + f.b[2]) / 2, (f.b[2] - f.b[0]) / 2
        v = (1.10 - 0.40 * ((X - medio) / lejos) ** 2)[..., None]
        return (rgb((26, 24, 22)) + (rgb((84, 78, 72)) - rgb((26, 24, 22))) * ss(0.62, 0.95, r)[..., None]) * v * k
    L.solido(f, tono_malla, bisel=5, rugoso=0.8, canto=0.2)


def crema(L, f, b=1.8, metal=0.75):
    L.solido(f, (232, 228, 220), bisel=b, metal=metal, rugoso=0.3)


def analogico():
    c = 56
    for nombre, arriba in (("cuerpo", (52, 12)), ("tabla", (26, 12))):       # con la curva del reloj, o sola
        y, L = arriba[0], Lienzo(100, 250)
        f = forma((18, y), (18, 12, c, 12), (94, 12, 94, y), (94, 212), (94, 222, 84, 222), (28, 222), (18, 222, 18, 212)) if nombre == "cuerpo" else caja(18, 12, 94, 222, 12)
        tabla(L, f)
        for x in (24.4, 87.6):
            L.solido(circ(x, 212, 1.7), (232, 227, 218), bisel=1.2, metal=0.92, rugoso=0.30)
        yield guardar(L, "analogico_" + nombre, (0, 0, 100, 250), forma=(18, 12, 94, 222), corte=[20, 46 if nombre == "cuerpo" else 16, 20, 18])
    L, y = Lienzo(100, 100), 50                                  # la cara del reloj
    aro = circ(50, y, 34.9)
    L.contacto(aro, None, r=2.2, op=0.7, dy=3)
    L.solido(aro, (228, 224, 216), bisel=2.6, metal=0.8, rugoso=0.28)
    e = circ(50, y, 31.5)
    L.hueco(e, (250, 244, 232), hondo=1.6)
    for i in range(12):
        if i % 3:
            L.plano(linea([(50 + 25 * sen(i * 30), y - 25 * cos(i * 30)), (50 + 28.6 * sen(i * 30), y - 28.6 * cos(i * 30))], 1.1), (58, 42, 30), 0.9)
    centro = circ(50, y, 21.4)
    L.hueco(centro.mas(0.8), (18, 16, 15), hondo=2)
    malla(L, centro)
    L.cristal(e, (255, 255, 255), op=0, filo=0.3, bisel=4, luz_abajo=0, reflejo=0.12)
    yield guardar(L, "analogico_cara", (10, 10, 90, 94), (50, y))
    L, f = Lienzo(100, 140), caja(20, 20, 78, 114, 7)            # la ventanita de papel
    crema(L, f.mas(2))
    L.hueco(f, dos((250, 244, 232), (236, 226, 206), 20, 114), hondo=1.8)
    yield guardar(L, "analogico_papel", (14, 14, 84, 120), forma=f.b, corte=[10, 10, 10, 10])
    L, f = Lienzo(100, 140), caja(20, 20, 78, 114, 9)            # la caja del péndulo: marco, malla (se repite) y sombra de adentro
    crema(L, f.mas(2))
    L.hueco(f, (26, 20, 17), hondo=3)
    yield guardar(L, "analogico_caja", (14, 14, 84, 120), forma=f.b, corte=[12, 12, 12, 12])
    L = Lienzo(100, 90)
    malla(L, caja(20, -200, 78, 300, 0), 0.72)
    yield guardar(L, "analogico_malla", (20, 45, 78, 49.5))
    L = Lienzo(100, 140)
    L.hueco(f, (0, 0, 0), hondo=6, op=0)
    L.cristal(f, (255, 240, 224), op=0, filo=0.22, bisel=2.6, luz_abajo=0, reflejo=0.10)
    fuera = lambda X, Y: lim(0.5 - f(X, Y) * E)
    z, X, Y = L.zona((0, 0, 100, 140), 0)
    L.rgb *= fuera(X, Y)[..., None]
    L.a *= fuera(X, Y)
    yield guardar(L, "analogico_vidrio", (14, 14, 84, 120), forma=f.b, corte=[12, 12, 12, 12])
    L, k = Lienzo(80, 80), circ(40, 40, 15.5)                    # la perilla naranja
    L.sombra(k, 3, 8, 4, 0.6)
    L.solido(k, (196, 92, 40), bisel=2, rugoso=0.4)
    L.solido(circ(40, 39.4, 14.3), dos((255, 164, 100), (232, 108, 48), 24, 56), bisel=3.4, rugoso=0.38, barniz=0.12)
    L.solido(circ(40, 40, 10.5), dos((226, 112, 54), (240, 140, 78), 24, 56), bisel=1.4, rugoso=0.45, hunde=True, canto=0)
    yield guardar(L, "analogico_perilla", (12, 12, 72, 76), (40, 40))
    L, b = Lienzo(80, 80), circ(40, 40, 21.6)                    # la pesa del péndulo: su aro, para la portada
    L.sombra(b, 5, 7, 4.5, 0.6)
    L.solido(b, (236, 232, 225), bisel=2.2, metal=0.8, rugoso=0.24)
    L.hueco(circ(40, 40, 19), (20, 16, 14), hondo=1)
    L.solido(linea([(40, 21), (40, 15.6)], 5), (232, 227, 218), bisel=2, metal=0.92, rugoso=0.30)
    yield guardar(L, "analogico_pesa", (8, 8, 74, 76), (40, 40))
    L = Lienzo(230, 300)
    f = caja(15, 14, 207, 276, 16)
    tabla(L, f)
    g = f.mas(-6)
    crema(L, g)
    g = g.mas(-1.8)
    L.hueco(g, (34, 28, 24), hondo=3)
    yield guardar(L, "analogico_panel", (0, 0, 224, 300), forma=f.b, corte=[20, 20, 20, 20])


# ---------------------------------------------------------------------------------------------------------
#  Abismo: el farol de plata
# ---------------------------------------------------------------------------------------------------------
LUZ, ESMALTE, ESMALTE_HONDO = (104, 178, 255), (20, 30, 68), (7, 10, 27)


def plata(L, f, b=2.0, **otros):
    L.solido(f, (186, 200, 240), bisel=b, metal=1, rugoso=otros.pop("rugoso", 0.15), relieve=lambda X, Y: 0.016 * (ruido(*X.shape, 1.0, 3, 3, sx=6, sy=0.5) - 0.5), **otros)


def punta(L, x, y, r=1.7):
    L.brillo(x, y, 6.5, 6.5, LUZ, 0.75)
    L.plano(circ(x, y, r), (234, 245, 255), suave=0.25)


def filo_de_luna(L, f, y0, y1, k=1.0):
    """La luz azul que se junta abajo de cada pieza."""
    z, X, Y = L.zona(f.b, 8)
    d = f(X, Y)
    L.suma(z, rgb(LUZ), lim(0.5 - d * E) * np.exp(-((d + 1.0) / 2.6) ** 2) * ss(y0, y1, Y) * k)
    L.suma(z, rgb(LUZ), lim(0.5 + d * E) * np.exp(-np.maximum(d, 0) / 2.6) * ss(y0, y1, Y) * 0.30 * k)


def gema(L, x, y, r=3.0):
    plata(L, circ(x, y, r + 1.3), 1.2)
    L.solido(circ(x, y, r), (70, 140, 255), bisel=r, rugoso=0.1, barniz=1.2, luz=1.1)
    L.brillo(x + 0.3 * r, y + 0.4 * r, r * 0.7, r * 0.6, (150, 215, 255), 0.7, circ(x, y, r))


def montura(L, f, ancho=2.6):
    """Esmalte azul en un marco de plata."""
    L.sombra(f, 2.5, 6, 4.5, 0.5)
    plata(L, f, 2.2)
    L.graba(orilla(f.mas(-ancho + 0.3)), 0.5)
    L.solido(f.mas(-ancho), dos(ESMALTE, ESMALTE_HONDO, f.b[1], f.b[3]), bisel=2.2, hunde=True, rugoso=0.25, barniz=0.55, canto=0)
    L.plano(orilla(f.mas(-ancho - 2.0), 0.45), (112, 142, 220), 0.75)
    L.brillo((f.b[0] + f.b[2]) / 2, f.b[3] - 7, 24, 13, (60, 120, 245), 0.5, f.mas(-3))


def abismo():
    c = 55
    L = Lienzo(100, 80)                                          # el gancho: placa, brazo en voluta y hojas
    placa = forma((100, 2), (92.5, 2), (95, 9, 91.5, 17), (96, 24, 95.5, 30), (96, 37, 91.5, 43), (95, 52, 92.5, 60), (100, 60))
    v1, v2 = curva((94, 16), (80, 4, 58, 8, c, 30)), curva((c, 30), (c + 1, 42, c + 15, 42, c + 14, 31), (c + 13, 23, c + 5, 25, c + 7, 31), n=12)
    v3, v4 = curva((94, 48), (84, 44, 76, 34, 78, 16)), curva((85, 38), (78, 42, 73, 36, 77, 32), n=10)
    hoja, hoja2 = forma((71, 11.5), (64, 2, 54, 4), (60, 10, 71, 11.5)), forma((79, 14), (82, 5, 91, 5), (88, 13, 79, 14))
    L.sombra(placa | linea(v1, 3.6) | linea(v3, 2.6) | linea(v2, 3.2) | hoja, 2, 5, 3.4, 0.5)
    for v, a, b in ((v3, 2.6, 2.0), (v4, 2.4, 1.2), (v2, 3.4, 1.6), (v1, 3.8, 3.4)):
        plata(L, linea(v, a, b), 1.6)
    for h in (hoja, hoja2):
        plata(L, h, 2.4)
    L.graba(linea(curva((69, 10.6), (63, 6, 56, 4.6)), 0.5))
    plata(L, placa, 2.4)
    for y in (9, 53):
        plata(L, circ(96.4, y, 1.9), 1.6, rugoso=0.1)
    gema(L, 95.6, 31, 2.3)
    gema(L, 77, 13.6, 2.1)
    punta(L, 55.4, 3.8, 1.4)
    yield guardar(L, "abismo_gancho", (38, 0, 100, 74))
    L = Lienzo(40, 60)                                           # dos eslabones: la cadena los repite
    for i in range(-1, 14):
        y = 2.25 + i * 4.5
        e = elip(20, y, 2.5 if i % 2 == 0 else 1.0, 3.3)
        L.sombra(e, 1, 1.6, 1, 0.4)
        plata(L, e - elip(20, y, 1.2, 2.0) if i % 2 == 0 else e, 0.8)
    yield guardar(L, "abismo_cadena", (14, 27, 28, 36), (20, 27))
    L, f = Lienzo(120, 170), caja(28.5, 24, 91.5, 144, 31.5)     # la medalla: redonda arriba y abajo
    montura(L, f)
    filo_de_luna(L, f, 128, 143, 0.9)
    gema(L, 60, 144, 2.7)
    yield guardar(L, "abismo_medalla", (10, 6, 110, 170), forma=f.b, corte=[31, 32, 31, 32])
    L = Lienzo(120, 60)                                          # sus cuernitos
    for l in (-1, 1):
        h = poli([(60 + l * x, y) for x, y in curva((16.4, 37.2), (23.6, 34.8, 25.2, 19.6), (29.2, 31.6, 22.8, 41.2), (19.6, 42.8, 16.4, 37.2))])
        L.sombra(h, 2, 3, 2, 0.4)
        plata(L, h, 2.6)
        punta(L, 60 + l * 25.2, 19.4, 1.5)
    yield guardar(L, "abismo_cuernos", (18, 4, 102, 50), (60, 20))
    L = Lienzo(80, 80)                                           # el aro de la portada
    aro = circ(40, 40, 26.3)
    L.contacto(aro, None, r=2, op=0.7)
    plata(L, aro, 1.7)
    L.hueco(circ(40, 40, 24.4), (8, 12, 28), hondo=1)
    yield guardar(L, "abismo_aro", (8, 8, 74, 76), (40, 40))
    L, y = Lienzo(120, 150), 20                                  # el escudo de la hora
    f = poli(curva((60, y), (72, y + 8, 92, y + 6), (92, y + 84), (86, y + 97, 60, y + 106), (34, y + 97, 28, y + 84), (28, y + 6), (48, y + 8, 60, y)))
    montura(L, f)
    filo_de_luna(L, f, y + 82, y + 104, 0.9)
    for l in (-1, 1):
        plata(L, circ(60 + l * 29.4, y + 9.6, 1.5), 1.2)
    gema(L, 60, y + 4, 2.6)
    gema(L, 60, y + 105, 2.3)
    yield guardar(L, "abismo_escudo", (10, 4, 110, 150), forma=(28.5, y, 91.5, y + 106), corte=[28, 18, 28, 30])
    L, f = Lienzo(100, 100), circ(50, 46, 31)                    # la medalla redonda de Rendimiento
    montura(L, f)
    filo_de_luna(L, f, 60, 76, 0.8)
    for i in range(24):
        L.plano(linea([(50 + 25.4 * sen(i * 15), 46 - 25.4 * cos(i * 15)), (50 + 26.8 * sen(i * 15), 46 - 26.8 * cos(i * 15))], 0.5), (150, 176, 240), 0.7)
    gema(L, 50, 77, 2.4)
    yield guardar(L, "abismo_pozo", (6, 6, 94, 98), (50, 46))
    L = Lienzo(60, 80)                                           # el cristal de la punta
    p = poli(curva((24, 20), (30, 24, 36, 20), (34.4, 32), (30, 48), (25.6, 32)))
    L.brillo(30, 32, 10, 12, (80, 140, 255), 0.4)
    L.sombra(p, 1.5, 3, 2, 0.4)
    L.solido(p, dos((130, 185, 255), (24, 62, 170), 20, 48), bisel=5, rugoso=0.1, barniz=1.2, luz=1.1)
    L.graba(linea([(30, 24), (30, 46)], 0.4), 0.25, p)
    gema(L, 30, 21, 2.4)
    yield guardar(L, "abismo_cristal", (4, 4, 56, 66), (30, 20))
    yield from farol()
    L, f = Lienzo(230, 300), caja(15, 14, 207, 276, 22)
    montura(L, f, 3)
    filo_de_luna(L, f, 250, 276, 0.8)
    yield guardar(L, "abismo_panel", (0, 0, 224, 300), forma=f.b, corte=[28, 28, 28, 28])


def farol():
    """La casa de Brooh. Las medidas van en unidades del farol; s lo pone a su tamaño."""
    L, c, y, s = Lienzo(120, 180), 60, 24, 1.13

    def puntos(p, l=1):
        return [(c + l * x * s, y + yy * s) for x, yy in p]
    cuerpo = lambda *p: poli(puntos(curva(*p)))
    vidrio = cuerpo((-27, 24), (27, 24), (30, 58, 22, 88), (0, 97, -22, 88), (-30, 58, -27, 24))
    tejado = cuerpo((-34, 33), (-30, 15, -9, 11), (-5, 4, 0, 0), (5, 4, 9, 11), (30, 15, 34, 33), (18, 27, 0, 27), (-18, 27, -34, 33))
    base = cuerpo((-27, 84), (0, 97, 27, 84), (24, 98), (10, 103, 0, 115), (-10, 103, -24, 98))
    L.brillo(c, y + 70, 24, 62, (60, 120, 245), 0.30)
    L.sombra(tejado | vidrio | base, 2.5, 8, 6, 0.5)
    L.solido(vidrio, dos((9, 15, 44), (26, 66, 168), y + 30, y + 104), bisel=9, rugoso=0.12, barniz=0.5, canto=0)
    for px, py, rx, ry, color, op in ((0, 100, 32, 30, (86, 160, 255), 0.95), (0, 104, 18, 16, (190, 228, 255), 0.55), (0, 62, 30, 20, (40, 96, 220), 0.42)):
        L.brillo(c + px, y + py, rx, ry, color, op, vidrio)
    for px in (-21, 21):
        barrote = linea(puntos(curva((px, 25), (px * 1.14, 60, px * 0.8, 92))), 1.9) & vidrio
        L.contacto(barrote, vidrio, op=0.5)
        plata(L, barrote, 0.95)
    L.cristal(vidrio, (130, 185, 255), op=0, filo=0.7, bisel=6, luz_abajo=0.5, reflejo=0.12)
    for l in (-1, 1):
        h = poli(puntos(curva((13, 20), (38, 16, 32, -12), (45, 6, 27, 24), (18, 26, 13, 20)), l))
        L.sombra(h, 2, 4, 2.4, 0.45)
        plata(L, h, 3.6)
        for t in (5, 8, 11, 14):
            p = curva((16, 21), (37, 15, 33, -6), n=20)[t]
            L.graba(linea(puntos([(p[0] - 3, p[1] - 1.4), (p[0] + 0.4, p[1] + 1.2), (p[0] + 3.4, p[1] + 1.2)], l), 0.55), 0.5, h)
        punta(L, c + l * 32 * s, y - 12.5 * s, 1.8)
    L.contacto(tejado, vidrio, r=2.4, op=0.8, dy=3.6)
    plata(L, tejado, 4.4)
    L.contacto(base, vidrio, r=2, op=0.6, dy=-2)
    plata(L, base, 3.6)
    for l in (-1, 1):
        for w, a0 in ((10, 13), (18, 15.5), (26, 20)):
            L.graba(linea(puntos(curva((w * 0.62, a0 - 3.5), (w * 1.06, a0 + 3, w, a0 + 9.4), n=10), l), 0.75), 0.6, tejado)
        L.graba(linea(puntos(curva((4, 99), (13, 99, 19, 91.6), n=10), l), 0.7), 0.6, base)
    borde = np.array(puntos(curva((-30.5, 29.6), (-17, 24.4, 0, 24.4), (17, 24.4, 30.5, 29.6), n=14)))
    lejos = np.r_[0, np.cumsum(np.hypot(*np.diff(borde, axis=0).T))]
    for t in np.linspace(0, lejos[-1], 21):
        x, yy = np.interp(t, lejos, borde[:, 0]), np.interp(t, lejos, borde[:, 1])
        L.contacto(circ(x, yy, 0.85), None, r=0.6, op=0.5, dy=0.6)
        L.solido(circ(x, yy, 0.85), (214, 226, 255), bisel=0.85, metal=0.9, rugoso=0.2)
    filo_de_luna(L, base, y + 100, y + 124, 1.05)
    gema(L, c, y + 15 * s, 3.7)
    gema(L, c, y + 99 * s, 2.5)
    yield guardar(L, "abismo_brooh", (6, 0, 114, 174), (c, y))


# ---------------------------------------------------------------------------------------------------------
#  Ruinas: el pilar tallado
# ---------------------------------------------------------------------------------------------------------
def piedra(L, f, b=3.6, k=0.96, s=3):
    L.sombra(f, 3, 7, 4.6, 0.55)
    base = mancha(rgb((104, 108, 96)) * k, rgb((66, 70, 60)) * k, 10, s)
    L.solido(f, lambda X, Y: base(X, Y) * (0.78 + 0.42 * ruido(*X.shape, 0.9, 2, s + 3))[..., None], bisel=b, rugoso=0.92, canto=0.85,
             relieve=lambda X, Y: 0.75 * (ruido(*X.shape, 7, 5, s + 1) - 0.5) + 0.34 * (ruido(*X.shape, 1.0, 2, s + 2) - 0.5) - 0.7 * ss(0.70, 0.82, ruido(*X.shape, 2.2, 2, s + 5)))


def tosca(x0, y0, x1, y1, s, j=1.4, r=3.4):
    """Un bloque tallado a mano: los cantos no son rectos."""
    g, p = np.random.default_rng(s), []
    for (a, b), (c, d) in (((x0 + r, y0), (x1 - r, y0)), ((x1, y0 + r), (x1, y1 - r)), ((x1 - r, y1), (x0 + r, y1)), ((x0, y1 - r), (x0, y0 + r))):
        n = max(2, int(math.dist((a, b), (c, d)) / 9))
        p += [(a + (c - a) * i / n + g.uniform(-j, j) * 0.6, b + (d - b) * i / n + g.uniform(-j, j) * 0.6) for i in range(n + 1)]
    return poli(p)


def oro(L, f, b=0.8):
    L.graba(f.mas(0.55), 0.6, luz=0.3)
    L.solido(f, (236, 184, 84), bisel=b, metal=1, rugoso=0.24)


def mata(L, x, y, s=1.0, semilla=0, n=9):
    g, f = np.random.default_rng(semilla), None
    for _ in range(n):
        q = circ(x + g.normal(0, 4.2 * s), y + g.normal(0, 2.4 * s), g.uniform(2.2, 4.0) * s)
        f = q if f is None else f.funde(q, 1.4)
    L.sombra(f, 1, 2.6, 1.6, 0.5)
    L.solido(f, dos((92, 142, 62), (34, 68, 30), y - 6 * s, y + 6 * s), bisel=3.0 * s, rugoso=0.8, relieve=lambda X, Y: 0.5 * (ruido(*X.shape, 1.3, 2, 5) - 0.5))
    for _ in range(int(9 * s)):
        L.plano(circ(x + g.normal(0, 4.0 * s), y - 1 + g.normal(0, 2.2 * s), g.uniform(0.4, 0.8)), (170, 206, 104), 0.8, dentro=f)


def hojita(L, x, y, giro, largo=8.0, k=1.0):
    u = (sen(giro), -cos(giro))
    n, w = (-u[1], u[0]), largo * 0.30
    q = lambda a, b: (x + u[0] * a + n[0] * b, y + u[1] * a + n[1] * b)
    f = poli(curva(q(0, 0), (*q(largo * 0.4, w * 1.5), *q(largo, 0)), (*q(largo * 0.4, -w * 1.5), *q(0, 0)), n=9))
    L.contacto(f, None, r=0.9, op=0.45, dy=1.4)
    L.solido(f, dos(rgb((150, 196, 84)) * k, rgb((62, 116, 48)) * k, f.b[1], f.b[3]), bisel=largo * 0.22, rugoso=0.4, barniz=0.15)
    L.graba(linea([q(largo * 0.08, 0), q(largo * 0.86, 0)], 0.45), 0.35)


def grieta(L, p, dentro):
    L.graba(linea(p, 1.1, 0.3), 0.75, dentro, luz=0.25)


def ruinas():
    L = Lienzo(110, 330)                                         # la cornisa, pegada a la orilla
    piedra(L, tosca(88, -20, 116, 350, 30, 1.2, 2.5), 3.4, 0.82, 31)
    yield guardar(L, "ruinas_cornisa", (80, 20, 100, 310))
    for i, (x0, x1, semilla) in enumerate(((19, 93, 41), (20.6, 91.8, 43)), 1):
        L, f = Lienzo(100, 330), tosca(x0, 16, x1, 306, semilla)
        piedra(L, f, s=semilla)
        lugar = [(92, 44), (86, 50), (88, 58), (83, 64)] if i == 1 else [(20, 60), (26, 68), (24, 78), (30, 86)]
        grieta(L, lugar, f)
        yield guardar(L, f"ruinas_losa{i}", (4, 4, 100, 326), forma=(4, 16, 100, 306), corte=[0, 16, 0, 16])
    L, f = Lienzo(100, 130), tosca(20.6, 16, 91.8, 105, 42)      # la losa de Brooh, con su nicho
    piedra(L, f, s=42)
    n = forma((29, 29), (33, 25), (81, 25), (85, 29), (85, 91), (81, 95), (33, 95), (29, 91))
    L.graba(orilla(n.mas(2.4), 0.8), 0.6)
    L.hueco(n, (16, 15, 10), hondo=5, labio=0.4)
    yield guardar(L, "ruinas_brooh", (4, 4, 100, 126), (0, 16))
    L = Lienzo(80, 80)                                           # el aro de oro de la portada
    a = circ(40, 40, 25)
    L.graba(orilla(a.mas(5.4), 0.8), 0.5)
    L.solido(a.mas(2.6), (236, 184, 84), bisel=2, metal=1, rugoso=0.24, relieve=lambda X, Y: 0.12 * (ruido(*X.shape, 2.4, 3, 8) - 0.5))
    L.hueco(a, (24, 22, 14), hondo=1)
    yield guardar(L, "ruinas_aro", (6, 6, 74, 74), (40, 40))
    L, r = Lienzo(80, 80), circ(40, 40, 30)                      # el hueco del medidor
    L.graba(orilla(r.mas(2.2), 0.8), 0.6)
    L.hueco(r, (48, 51, 43), hondo=2)
    L.hueco(anillo(40, 40, 24, 4.8), (26, 28, 22), hondo=1.0)
    yield guardar(L, "ruinas_pozo", (4, 4, 76, 76), (40, 40))
    greca = [(x * 0.62, y * 0.62) for x, y in ((-7, 8), (-7, -7), (7, -7), (7, 5), (-1, 5), (-1, -1), (3, -1))]
    L = Lienzo(100, 40)                                          # las dos grecas, el listón y los rombos: todo de oro
    for l in (-1, 1):
        oro(L, linea([(50 + l * (23.6 - x), 16 + y) for x, y in greca], 1.05))
    yield guardar(L, "ruinas_greca", (14, 6, 86, 26), (50, 16))
    L = Lienzo(100, 40)
    for l in (-1, 1):
        oro(L, linea([(50 + l * 5, 16), (50 + l * 24, 16)], 0.9))
    oro(L, poligono(50, 16, 3.2, 4))
    yield guardar(L, "ruinas_liston", (20, 8, 80, 24), (50, 16))
    L = Lienzo(100, 40)
    for l in (-1, 1):
        oro(L, poligono(50 + l * 29.5, 16, 3.4, 4))
    yield guardar(L, "ruinas_rombos", (14, 8, 86, 24), (50, 16))
    for i, (s, semilla, n) in enumerate(((1.05, 32, 9), (0.85, 12, 9), (1.1, 27, 10)), 1):      # el musgo
        L = Lienzo(60, 40)
        mata(L, 30, 20, s, semilla, n)
        yield guardar(L, f"ruinas_musgo{i}", (8, 4, 52, 38), (30, 20))
    L = Lienzo(60, 40)
    hojita(L, 30, 28, -26, 10.5)
    hojita(L, 30, 28, 32, 9)
    yield guardar(L, "ruinas_brote", (16, 10, 46, 38), (30, 28))
    L, g = Lienzo(60, 200), np.random.default_rng(4)             # la liana que baja por el canto
    tallo = curva((32, 10), (20, 34, 28, 64), (34, 90, 25, 118), (19, 140, 27, 166), n=11)
    v, d = linea(tallo, 1.6), 0
    L.sombra(v, 1, 2.4, 1.4, 0.45)
    L.solido(v, (84, 104, 52), bisel=0.8, rugoso=0.7)
    for a, b in zip(tallo, tallo[1:]):
        d += math.dist(a, b)
        if d > 8 * g.uniform(0.6, 1.2):
            d, giro = 0, math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))
            hojita(L, *b, giro + g.choice((-1, 1)) * g.uniform(45, 95), g.uniform(5.5, 9.5), g.uniform(0.8, 1.1))
    yield guardar(L, "ruinas_liana", (6, 2, 50, 184), (32, 10))
    L, f = Lienzo(230, 300), tosca(15, 14, 207, 276, 51, 1.4, 5)
    piedra(L, f, s=51)
    g = caja(24, 23, 198, 267, 8)
    L.hueco(g, (30, 31, 23), hondo=3, op=0.86)
    L.solido(orilla(g.mas(1.2), 1.0), (236, 184, 84), bisel=0.6, metal=1, rugoso=0.24, op=0.75)
    yield guardar(L, "ruinas_panel", (0, 0, 224, 300), forma=(15, 14, 207, 276), corte=[24, 24, 24, 24])


APARIENCIAS = {"original": original, "estandar": estandar, "relieve": relieve, "analogico": analogico, "abismo": abismo, "ruinas": ruinas}


def hacer(nombre):
    return dict(APARIENCIAS[nombre]())


def todas_las_piezas(hacer, apariencias):
    """Dibuja las que se pidan (o todas) y las anota en piezas.json. También lo usa generar_arriba.py."""
    SALIDA.mkdir(parents=True, exist_ok=True)
    cuales = sys.argv[1:] or list(apariencias)
    lista = SALIDA / "piezas.json"
    todas = json.loads(lista.read_text(encoding="utf-8")) if lista.exists() else {}
    with Pool(min(4, len(cuales))) as varios:
        for piezas in varios.imap(hacer, cuales):
            todas.update(piezas)
    lista.write_text(json.dumps(dict(sorted(todas.items())), indent=1), encoding="utf-8")
    print(f"{len(todas)} piezas en {SALIDA}")


if __name__ == "__main__":
    todas_las_piezas(hacer, APARIENCIAS)
