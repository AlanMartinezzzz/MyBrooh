"""
Genera las piezas con las que se arma Brooh arriba de la pantalla, en las seis apariencias. Son los mismos objetos que en un
costado (generar_lado.py), acostados y más chicos.

Cada apariencia tiene:
    barra    → lo que junta a Brooh con sus islas (en Relieve es la correa y en Abismo, la cadena)
    isla     → el fondo de una isla compacta
    marco    → el cuerpo de una isla abierta y de lo que se platica
    brooh    → donde vive, con su cara en el origen, del tamaño que tiene cuando platica
    boton    → los botones de la plática
    ceja     → Brooh enrollado; al platicar se estira

Uso (solo cuando cambies el diseño):
    pip install pillow numpy
    python diseño/generar_arriba.py            todas
    python diseño/generar_arriba.py ruinas     solo una

Crea en Frames/arriba/ un PNG por pieza (2 píxeles por unidad) y piezas.json. Las junta piezas_arriba.py.
"""
import generar_lado
from generar_lado import *

SALIDA = generar_lado.SALIDA = generar_lado.SALIDA.parent / "arriba"
LARGO, ALTO = 760, 45                                             # la barra: se corta a la medida que haga falta
O = 20                                                            # el aire para su sombra
CARA = 54                                                         # dónde queda la cara de Brooh en su lienzo


def lienzo_de(ancho, alto):
    return Lienzo(ancho + 2 * O, alto + 2 * O + 4)


def estirable(L, nombre, f, corte):
    return guardar(L, nombre, (0, 0, L.W, L.H), forma=f.b, corte=list(corte) if isinstance(corte, tuple) else [corte] * 4)


def suelta(L, nombre, x, y, r):
    return guardar(L, nombre, (x - r, y - r, x + r, y + r), (x, y))


def lienzo_brooh():
    return Lienzo(2 * CARA, 2 * CARA), CARA, CARA


def marcos(prefijo, pintar, radio, ceja=9.5, largo=LARGO):
    """Las tres piezas del mismo material: la barra, el marco de lo que se abre y la ceja. pintar(lienzo, forma, cuál)."""
    for cual, ancho, alto, r in (("barra", largo, ALTO, radio[0]), ("marco", 240, 130, radio[1]), ("ceja", 60, 20, ceja)):
        if cual == "barra" and not largo:
            continue
        L, f = lienzo_de(ancho, alto), caja(O, O, O + ancho, O + alto, r)
        pintar(L, f, cual)
        yield estirable(L, f"{prefijo}_{cual}", f, (r + 6, min(r + 6, alto / 2 - 1)) * 2)


# ---------------------------------------------------------------------------------------------------------
#  Original: la máquina de arcade, acostada
# ---------------------------------------------------------------------------------------------------------
def original():
    def mesa(L, f, cual):
        chica = cual == "ceja"
        L.sombra(f, 0, 5, 4, 0.55)
        L.solido(f, dos((52, 108, 255), (28, 62, 196), f.b[1], f.b[3]), bisel=2.4, rugoso=0.12, barniz=0.8)
        q = f.mas(-2.4)
        L.solido(q, dos((30, 33, 45), (16, 19, 28), q.b[1], q.b[3]), bisel=1.4, rugoso=0.42, barniz=0.12)
        if cual == "marco":
            L.hueco(q.mas(-1.6), dos((13, 16, 27), (8, 10, 17), q.b[1], q.b[3]), hondo=1.8)
        if chica:
            L.hueco(q.mas(-0.9), (6, 8, 15), hondo=1)
            L.brillo(O + 30, O + 9, 22, 7, (40, 96, 250), 0.42, q.mas(-0.9))
        L.neon(orilla(q.mas(-0.3), 0.8), AZUL, halo=1.6 if chica else 2.0, nucleo=(208, 228, 255))
    yield from marcos("original", mesa, (12, 15))
    L, f = lienzo_de(120, 38), caja(O, O, O + 120, O + 38, 8)
    vidrio_arcade(L, f, 0.24)
    yield estirable(L, "original_isla", f, 14)
    L, x, y = lienzo_brooh()                                      # un televisor de tubo que sale de la mesa
    b, p = caja(x - 35, y - 29.5, x + 35, y + 29.5, 12), caja(x - 29, y - 24.5, x + 29, y + 24.5, 10)
    L.sombra(b, 0, 5, 4, 0.6)
    L.solido(b, dos((44, 49, 68), (24, 27, 37), y - 29, y + 29), bisel=3, rugoso=0.35, barniz=0.25)
    L.hueco(p.mas(1.6), (4, 5, 9), hondo=1.2)
    L.solido(p, dos((18, 22, 36), (5, 6, 11), y - 24, y + 24), bisel=1.6, rugoso=0.05, barniz=0.25, canto=0.2)
    L.brillo(x, y, 27, 22, (40, 96, 250), 0.5, p)
    z, X, Y = L.zona(p.b, 0)
    L.pon(z, (0, 0, 0), (0.5 + 0.5 * np.sin(Y * math.pi)) * 0.14 * lim(0.5 - p(X, Y) * E))      # las líneas del tubo
    L.cristal(p, (120, 160, 255), op=0, filo=0.34, bisel=5, luz_abajo=0.3, reflejo=0.13)
    yield suelta(L, "original_brooh", x, y, 48)
    L = Lienzo(48, 48)
    L.hueco(elip(24, 24, 5.4, 3.2), (5, 6, 10), hondo=1)
    yield suelta(L, "original_base", 24, 24, 12)
    L = Lienzo(48, 48)                                            # la palanca gira desde su base
    L.solido(linea([(24, 24), (24, 13)], 2.4), (210, 216, 232), bisel=1.2, metal=1, rugoso=0.12)
    L.solido(circ(24, 11, 5), (244, 58, 82), bisel=5, rugoso=0.08, barniz=1)
    yield suelta(L, "original_palanca", 24, 24, 22)
    for nombre, color, r in (("amarillo", (255, 204, 86), 4.2), ("verde", (90, 226, 172), 4.2), ("boton_x", (244, 58, 82), 9), ("boton_chat", (86, 140, 255), 9)):
        L = Lienzo(48, 48)
        L.solido(circ(24, 24 + 0.16 * r, 1.14 * r), (12, 14, 20), bisel=1.4, rugoso=0.3, barniz=0.4)
        L.solido(circ(24, 24, 0.94 * r), color, bisel=0.5 * r, rugoso=0.1, barniz=0.7, luz=1.02)
        yield suelta(L, "original_" + nombre, 24, 24, 16)


# ---------------------------------------------------------------------------------------------------------
#  Estándar: el control remoto, acostado
# ---------------------------------------------------------------------------------------------------------
def estandar():
    def control(L, f, cual):
        L.sombra(f, 0, 6, 4.5, 0.55)
        L.solido(f, (128, 131, 141), bisel=2.0, metal=0.95, rugoso=0.32)
        carbon(L, f.mas(-1.5), 5, 1.05)
        if cual == "ceja":
            q = f.mas(-2.8)
            L.hueco(q, (9, 10, 13), hondo=1.2)
            L.brillo(O + 30, O + 9, 20, 6, (90, 130, 220), 0.24, q)
        if cual == "marco":                                       # el vidrio oscuro donde se lee
            L.hueco(f.mas(-4.6), dos((15, 16, 20), (22, 23, 28), f.b[1], f.b[3]), hondo=2, labio=0.16)
    yield from marcos("estandar", control, (22.5, 24), 10)
    L, x, y = lienzo_brooh()
    v = caja(x - 31, y - 27, x + 31, y + 27, 25)
    pozo(L, v.mas(2), 1.6)
    L.solido(v, (9, 10, 13), bisel=1.6, rugoso=0.06, barniz=0.3)
    L.brillo(x, y, 25, 18, (90, 130, 220), 0.2, v)
    L.cristal(v, (200, 215, 255), op=0, filo=0.3, bisel=5, luz_abajo=0.05, reflejo=0.1)
    yield suelta(L, "estandar_brooh", x, y, 44)
    L = Lienzo(48, 48)
    suave(L, circ(24, 24, 9.4), 1.35, 3.4)
    yield suelta(L, "estandar_boton", 24, 24, 18)


# ---------------------------------------------------------------------------------------------------------
#  Relieve: el reloj de pulsera, acostado
# ---------------------------------------------------------------------------------------------------------
def relieve():
    def modulo(L, f, cual):
        if cual == "ceja":
            L.sombra(f, 0, 3.5, 2.6, 0.55)
            acero(L, f, 2.2, rugoso=0.3)
            negro(L, f.mas(-2.4), 1.4)
            return
        mate(L, f, 3.6, 1.12)
        negro(L, f.mas(-4.2), 2.2)
    yield from marcos("relieve", modulo, (13, 18), 9.5, 0)
    L, f = lienzo_de(120, 42), caja(O, O, O + 120, O + 42, 13)     # un eslabón: su pantallita y su bisel
    mate(L, f, 3.2, 1.12)
    negro(L, f.mas(-3), 1.8)
    yield estirable(L, "relieve_isla", f, 18)
    y0, y1, m = O + 8, O + ALTO - 8, O + ALTO / 2                 # la correa; su dibujo se repite cada 6
    nervios = lambda X, Y: -0.55 * ss(0.75, 1, np.cos(X * 2 * math.pi / 6))
    L = Lienzo(108, ALTO + 2 * O + 4)
    f = caja(-20, y0, 140, y1)
    L.sombra(f, 0, 5, 3.6, 0.5)
    L.solido(f, (43, 44, 49), bisel=4, rugoso=0.8, canto=0.7, relieve=nervios)
    yield guardar(L, "relieve_barra", (36, 0, 42, L.H), (36, O))
    L = Lienzo(72, ALTO + 2 * O + 4)                              # su punta, con los hoyitos: termina en x = 48
    f = forma((110, y0), (42, y0), (34, y0 + 2, 32.4, y0 + 9), (31, m, 32.4, y1 - 9), (34, y1 - 2, 42, y1), (110, y1))
    L.sombra(f, 0, 5, 3.6, 0.5)
    L.solido(f, (43, 44, 49), bisel=4, rugoso=0.8, canto=0.7, relieve=nervios)
    for x in (38, 45):
        negro(L, elip(x, m, 1.5, 2.1), 1)
    yield guardar(L, "relieve_punta", (0, 0, 48, L.H), (48, O))
    L = Lienzo(72, ALTO + 2 * O + 4)                              # la hebilla: empieza en x = 24
    f = caja(-40, y0, 34, y1)
    L.sombra(f, 0, 5, 3.6, 0.5)
    L.solido(f, (43, 44, 49), bisel=4, rugoso=0.8, canto=0.7, relieve=nervios)
    f = caja(27, y0 - 4, 40.4, y1 + 4, 5) - caja(31.2, y0 + 1.5, 36.4, y1 - 1.5, 2)
    L.sombra(f, 0, 4, 2.4, 0.5)
    acero(L, f, 1.8)
    yield guardar(L, "relieve_hebilla", (24, 0, 64, L.H), (24, O))
    L, x, y = lienzo_brooh()                                      # el reloj
    for lado in (-1, 1):
        for s in (-1, 1):
            f = forma((x + lado * 20, y + s * 9), (x + lado * 17, y + s * 20), (x + lado * 36.5, y + s * 18.5), (x + lado * 38, y + s * 10))
            L.contacto(f, None, op=0.5)
            acero(L, f, 2.4, rugoso=0.35)
    for dx, w, sale in ((0, 4.6, 4.4), (-12, 3, 1.8), (12, 3, 1.8)):
        f = caja(x + dx - w, y + 22, x + dx + w, y + 29 + sale, 1.6)
        L.sombra(f, 1, 2, 1.6, 0.5)
        acero(L, f, 1.5, rugoso=0.3)
    f = circ(x, y, 29.5)
    L.sombra(f, 0, 5, 4, 0.55)
    L.solido(f, (170, 173, 181), bisel=3.6, metal=1, rugoso=0.3)
    L.solido(dentado(x, y, 27, 0.6, 72), (74, 76, 84), bisel=1.8, metal=0.8, rugoso=0.35)
    L.solido(circ(x, y, 25.4), (26, 27, 31), bisel=1.2, rugoso=0.3, barniz=0.3)
    e = circ(x, y, 24)
    negro(L, e, 1.8)
    for i in range(12):
        L.plano(linea([(x + 20 * sen(i * 30), y - 20 * cos(i * 30)), (x + 22.8 * sen(i * 30), y - 22.8 * cos(i * 30))], 1), (255, 255, 255), 0.55)
    L.brillo(x, y, 15, 9, (150, 160, 195), 0.24, e)
    L.cristal(circ(x, y, 25), (255, 255, 255), op=0, filo=0.4, bisel=4.4, luz_abajo=0.05, reflejo=0.13)
    yield suelta(L, "relieve_brooh", x, y, 50)
    L = Lienzo(48, 48)                                            # una corona estriada
    f = circ(24, 24, 9.6)
    L.sombra(f, 0, 3, 2, 0.5)
    L.solido(dentado(24, 24, 9.6, 0.6, 30), (178, 181, 190), bisel=2, metal=1, rugoso=0.3)
    L.solido(circ(24, 24, 7.2), (30, 31, 35), bisel=1.2, rugoso=0.4)
    yield suelta(L, "relieve_boton", 24, 24, 18)


# ---------------------------------------------------------------------------------------------------------
#  Analógico: el reloj de madera, acostado
# ---------------------------------------------------------------------------------------------------------
def madera_acostada(X, Y):
    veta = ruido(*X.shape, 5, 5, 3, sx=16, sy=0.5)
    return rgb((176, 108, 62)) + (rgb((112, 62, 34)) - rgb((176, 108, 62))) * ss(0.25, 0.75, veta)[..., None]


def analogico():
    def tabla_acostada(L, f, cual):
        L.sombra(f, 0, 6, 4.5, 0.55)
        L.solido(f, madera_acostada, bisel=3.2, rugoso=0.42, barniz=0.22, canto=0.8,
                 relieve=lambda X, Y: 0.1 * (ruido(*X.shape, 1.6, 3, 5, sx=12, sy=0.4) - 0.5))
        if cual == "barra":
            for x in (f.b[0] + 4.6, f.b[2] - 4.6):
                L.solido(circ(x, O + ALTO / 2, 1.4), (232, 227, 218), bisel=1, metal=0.92, rugoso=0.3)
            return
        q = f.mas(-2.6 if cual == "ceja" else -5)
        crema(L, q.mas(1.1), 1.2)
        L.hueco(q, (26, 20, 17), hondo=1.8)
        malla(L, q.mas(-0.5), 0.62 if cual == "marco" else 0.72)
    yield from marcos("analogico", tabla_acostada, (13, 17), 9.5)
    L, f = lienzo_de(240, 130), caja(O, O, O + 240, O + 130, 17)  # lo que se platica va escrito en papel
    tabla_acostada(L, f, "barra")
    q = f.mas(-5)
    crema(L, q.mas(1.1), 1.2)
    L.hueco(q, dos((250, 244, 232), (236, 226, 206), O, O + 130), hondo=1.8)
    yield estirable(L, "analogico_papel", f, 23)
    for nombre in ("isla", "carta"):                              # con música, la tela de una bocina; la hora, en papel
        L, f = lienzo_de(120, 38), caja(O, O, O + 120, O + 38, 9)
        crema(L, f, 1.6)
        if nombre == "carta":
            L.hueco(f.mas(-1.6), dos((250, 244, 232), (236, 226, 206), O, O + 38), hondo=1.8)
        else:
            L.hueco(f.mas(-1.6), (26, 20, 17), hondo=2.2)
            malla(L, f.mas(-2.1), 0.72)
            L.cristal(f.mas(-1.6), (255, 240, 224), op=0, filo=0.2, bisel=2.4, luz_abajo=0, reflejo=0.05)
        yield estirable(L, "analogico_" + nombre, f, 14)
    L, x, y = lienzo_brooh()                                      # la carátula
    a, e, ce = circ(x, y, 29.5), circ(x, y, 26.8), circ(x, y, 20.6)
    L.sombra(a, 0, 5, 3.6, 0.6)
    L.solido(a, (228, 224, 216), bisel=2.4, metal=0.8, rugoso=0.28)
    L.hueco(e, (250, 244, 232), hondo=1.2)
    for i in range(12):
        L.plano(linea([(x + 22.4 * sen(i * 30), y - 22.4 * cos(i * 30)), (x + 25 * sen(i * 30), y - 25 * cos(i * 30))], 1.2 if i % 3 == 0 else 0.8), (58, 42, 30), 0.9)
    L.hueco(ce.mas(0.7), (18, 16, 15), hondo=1.6)
    malla(L, ce)
    L.cristal(e, (255, 255, 255), op=0, filo=0.3, bisel=4, luz_abajo=0, reflejo=0.12)
    yield suelta(L, "analogico_brooh", x, y, 46)
    L = Lienzo(48, 48)                                            # una perilla
    f = circ(24, 24, 9.8)
    L.sombra(f, 0, 3, 2, 0.5)
    L.solido(f, (196, 92, 40), bisel=1.6, rugoso=0.4)
    L.solido(circ(24, 23.7, 8.8), dos((255, 164, 100), (232, 108, 48), 14, 34), bisel=2.4, rugoso=0.38, barniz=0.12)
    yield suelta(L, "analogico_boton", 24, 24, 18)


# ---------------------------------------------------------------------------------------------------------
#  Abismo: el farol de plata, colgado de una cadena
# ---------------------------------------------------------------------------------------------------------
def abismo():
    def medalla(L, f, cual):
        montura(L, f, 1.8 if cual == "ceja" else 2.6)
        filo_de_luna(L, f, f.b[3] - 12, f.b[3], 0.8)
    yield from marcos("abismo", medalla, (20, 20), 9.5, 0)
    L, f = lienzo_de(120, 41), caja(O, O, O + 120, O + 41, 19.5)
    medalla(L, f, "isla")
    for x in (O + 0.6, O + 119.4):
        gema(L, x, O + 20.5, 1.7)
    yield estirable(L, "abismo_isla", f, (24, 20, 24, 20))
    m = O + ALTO / 2
    L = Lienzo(80, ALTO + 2 * O + 4)                              # la cadena: su dibujo se repite cada 9
    for i in range(18):
        x = i * 4.5
        a = elip(x, m, 3.3, 2.5 if i % 2 == 0 else 1.0)
        L.sombra(a, 0, 1.8, 1, 0.45)
        plata(L, a - elip(x, m, 1.9, 1.2) if i % 2 == 0 else a, 0.8)
    yield guardar(L, "abismo_barra", (36, 0, 45, L.H), (36, O))
    for lado, nombre in ((-1, "punta"), (1, "hebilla")):          # las volutas de las orillas
        L, x = Lienzo(72, ALTO + 2 * O + 4), 36
        for v in (linea(curva((x, m), (x + lado * 9, m - 1, x + lado * 13, m - 8), (x + lado * 15, m - 14, x + lado * 10.6, m - 13), (x + lado * 7.6, m - 11.6, x + lado * 10.4, m - 9), n=10), 2.4, 1.1),
                  linea(curva((x + lado * 3, m), (x + lado * 10, m + 3, x + lado * 12, m + 9), (x + lado * 12, m + 13, x + lado * 8.6, m + 11), n=10), 1.9, 0.9)):
            L.sombra(v, 0, 3, 2, 0.45)
            plata(L, v, 1.2)
        punta(L, x + lado * 12.6, m - 9, 1)
        yield guardar(L, "abismo_" + nombre, (0, 0, L.W, L.H), (x, O))
    L, c, y, a, s = Lienzo(108, 124), 54, 22, 0.98, 0.76          # el farol: su cara queda a 57·s de la punta del tejado
    P = lambda p, lado=1: [(c + lado * px * a, y + py * s) for px, py in p]
    cu = lambda *p: poli(P(curva(*p)))
    vidrio = cu((-27, 24), (27, 24), (30, 58, 22, 88), (0, 97, -22, 88), (-30, 58, -27, 24))
    tejado = cu((-34, 33), (-30, 15, -9, 11), (-5, 4, 0, 0), (5, 4, 9, 11), (30, 15, 34, 33), (18, 27, 0, 27), (-18, 27, -34, 33))
    base = cu((-27, 84), (0, 97, 27, 84), (24, 98), (10, 103, 0, 113), (-10, 103, -24, 98))
    L.brillo(c, y + 60 * s, 26, 40 * s, (60, 120, 245), 0.3)
    L.sombra(tejado | vidrio | base, 0, 4, 3.6, 0.5)
    L.solido(vidrio, dos((9, 15, 44), (26, 66, 168), y + 26 * s, y + 92 * s), bisel=7 * s, rugoso=0.12, barniz=0.5, canto=0)
    for py, rx, ry, co, op in ((88, 30, 27, (86, 160, 255), 0.9), (92, 16, 14, (190, 228, 255), 0.5), (55, 28, 18, (40, 96, 220), 0.42)):
        L.brillo(c, y + py * s, rx * a, ry * s, co, op, vidrio)
    for px in (-23, 23):
        plata(L, linea(P(curva((px, 25), (px * 1.12, 60, px * 0.8, 92))), 1.4) & vidrio, 0.8)
    L.cristal(vidrio, (130, 185, 255), op=0, filo=0.7, bisel=4 * s, luz_abajo=0.5, reflejo=0.12)
    for lado in (-1, 1):
        q = poli(P(curva((13, 20), (36, 16, 31, -8), (43, 6, 27, 24), (18, 26, 13, 20)), lado))
        L.sombra(q, 1, 2.4, 1.6, 0.45)
        plata(L, q, 2.4)
        punta(L, c + lado * 31 * a, y - 8 * s, 1.1)
    L.contacto(tejado, vidrio, r=1.6, op=0.8, dy=2.4)
    plata(L, tejado, 3)
    plata(L, base, 2.4)
    for lado in (-1, 1):
        for w, a0 in ((10, 13), (18, 15.5), (26, 20)):
            L.graba(linea(P(curva((w * 0.62, a0 - 3.5), (w * 1.06, a0 + 3, w, a0 + 9.4), n=8), lado), 0.6), 0.6, tejado)
    filo_de_luna(L, base, y + 88 * s, y + 110 * s, 1)
    gema(L, c, y + 15 * s, 2.4)
    gema(L, c, y + 98 * s, 1.8)
    yield guardar(L, "abismo_brooh", (4, 0, 104, 122), (c, y + 57 * s))
    L = Lienzo(48, 48)
    f = circ(24, 24, 10)
    montura(L, f, 1.8)
    filo_de_luna(L, f, 28, 34, 0.7)
    yield suelta(L, "abismo_boton", 24, 24, 19)


# ---------------------------------------------------------------------------------------------------------
#  Ruinas: el dintel de piedra
# ---------------------------------------------------------------------------------------------------------
def ruinas():
    def dintel(L, f, cual):
        x0, y0, x1, y1 = f.b
        f = tosca(x0, y0, x1, y1, 41, 0.5 if cual == "ceja" else 1.0, 3.2)
        piedra(L, f, 2 if cual == "ceja" else 3, 1.04, 41)
        if cual == "barra":
            for x, s in ((x0 + 4, 32), (x1 - 5, 27)):
                mata(L, x, y0 + 1.5, 0.62, s, 8)
            grieta(L, [(x0 + 5, y1 - 6), (x0 + 11, y1 - 12), (x0 + 14, y1 - 19)], f)
            return
        q = caja(x0, y0, x1, y1, 6).mas(-2.8 if cual == "ceja" else -5)
        L.hueco(q, (22, 21, 15) if cual == "ceja" else (33, 34, 26), hondo=1.4 if cual == "ceja" else 2.6, op=0.9)
        L.solido(orilla(q.mas(0.7), 0.8), (236, 184, 84), bisel=0.5, metal=1, rugoso=0.24, op=0.8)
        if cual == "marco":
            mata(L, x1 - 9, y1 - 1.5, 0.66, 27, 9)
            mata(L, x0 + 4, y0 + 3, 0.56, 12, 8)
    yield from marcos("ruinas", dintel, (3.2, 6), 6)
    L, f = lienzo_de(120, 38), caja(O, O, O + 120, O + 38, 5)      # tallada en la losa, con su filo de oro
    L.hueco(f, (26, 26, 19), hondo=2, op=0.72, labio=0.3)
    L.solido(orilla(f.mas(-2.2), 0.7), (236, 184, 84), bisel=0.5, metal=1, rugoso=0.24, op=0.6)
    yield estirable(L, "ruinas_isla", f, 12)
    L, x, y = lienzo_brooh()                                      # el nicho
    f = tosca(x - 35, y - 29.5, x + 35, y + 29.5, 42, 0.9, 3.4)
    piedra(L, f, 3.2, 1.04, 42)
    w, h = 27, 23.6
    n = forma((x - w, y - h + 4), (x - w + 4, y - h), (x + w - 4, y - h), (x + w, y - h + 4), (x + w, y + h - 4), (x + w - 4, y + h), (x - w + 4, y + h), (x - w, y + h - 4))
    L.graba(orilla(n.mas(1.8), 0.7), 0.6)
    L.hueco(n, (16, 15, 10), hondo=3, labio=0.4)
    L.brillo(x, y, 20, 17, (255, 184, 80), 0.24, n)
    mata(L, x - 32, y + 27, 0.6, 12, 8)
    mata(L, x + 33, y - 27, 0.55, 27, 8)
    yield suelta(L, "ruinas_brooh", x, y, 47)
    L = Lienzo(48, 48)
    f = circ(24, 24, 9.8)
    L.sombra(f, 0, 3, 2, 0.5)
    L.solido(f, (236, 184, 84), bisel=1.6, metal=1, rugoso=0.24)
    L.hueco(circ(24, 24, 8), (34, 32, 22), hondo=1.2)
    yield suelta(L, "ruinas_boton", 24, 24, 18)


APARIENCIAS = {"original": original, "estandar": estandar, "relieve": relieve, "analogico": analogico, "abismo": abismo, "ruinas": ruinas}


def hacer(nombre):
    return dict(APARIENCIAS[nombre]())


if __name__ == "__main__":
    todas_las_piezas(hacer, APARIENCIAS)
