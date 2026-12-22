"""
Genera las imágenes de Brooh DORMIDO EN UN COSTADO (Ajustes → Apariencia → Lugar de Brooh: Izquierda o Derecha).

Arriba cada estilo duerme en su aparato (generar_dormido.py). En la orilla no es el mismo aparato girado: es una pieza
hermana, con las mismas texturas y colores, pero con su propio trabajo:
    estandar   → un mando de costado: Brooh en relieve, con su palanca arriba y su cruceta abajo
    original   → una pantalla de vidrio con su agarre azul, que se separa al acercarte (como los lados de la consola)
    relieve    → un fader de volumen: la perilla sube y baja con tu música
    analogico  → la radio parada: la misma tela, con sus ojos arriba y la perilla abajo, que gira con tu música
    abismo     → el bicho asomado: placas arriba y abajo, la cara con luz en la orilla y su antena
    ruinas     → una estela de piedra con su nicho, glifos de oro, musgo y un brote

Se dibuja para la orilla IZQUIERDA (x = -26 es el borde del monitor); para la derecha Brooh la voltea.

Uso (solo cuando cambies el diseño):
    pip install pillow numpy
    python diseño/generar_lado.py

Crea en Frames/, para cada estilo: lado_base{sufijo}.png, lado_ojos{sufijo}.png y lado_vivo{sufijo}.png (lo que se mueve
o alumbra; Estándar no tiene).
"""
from PIL import Image, ImageChops
import generar_dormido as g
from generar_dormido import px, pintar, mover, borrosa, forma, volumen, hueco, tela, perilla, al_piso, grano, degradado, curva, FRAMES, SS
from estilos_diseño import VARIANTES, pintar_musgo, pintar_brote, contorno

ANCHO, ALTO = 52, 132           # medidas lógicas de la imagen (igual que LADO_ANCHO y LADO_ALTO en ventana_brooh.py)
g.W, g.H = px(ANCHO), px(ALTO)  # forma(), grano() y el lápiz de generar_dormido usan estas medidas
W, H = g.W, g.H
FUERA = -40                     # lo que pasa del borde (-26) queda fuera del monitor: así la pieza queda plana en la orilla
DENTRO = (False, True, True, False)   # solo se redondean las esquinas de adentro


def nueva():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def mando(t):
    """Estándar: un mando de costado, mate. Brooh en relieve en medio, su palanca arriba y su cruceta abajo."""
    base = nueva()
    C, L, S = t["CUERPO"], t["LUZ"], t["SOMBRA"]
    cuerpo = forma(lambda d: d.caja(FUERA, 8, 16, 124, 14, DENTRO))
    al_piso(base, cuerpo, t)
    pintar(base, cuerpo, C)
    pintar(base, ImageChops.multiply(ImageChops.subtract(cuerpo, borrosa(mover(cuerpo, -2, -2), 2)), cuerpo), L, 0.5)
    sil = g.cuerpo_sin_ojos()                                 # el mismo Brooh que arriba, en relieve
    bw = px(32)
    bh = int(bw * sil.height / sil.width)
    bx, by = int(W / 2 + px(-5) - bw / 2), px(52)
    b = Image.new("L", (W, H), 0)
    b.paste(sil.resize((bw, bh), Image.LANCZOS), (bx, by))
    relieve = lambda m: (pintar(base, ImageChops.multiply(borrosa(mover(m, 1, 1), 1.5), cuerpo), S, 0.95), pintar(base, m, C),
                         pintar(base, ImageChops.multiply(ImageChops.subtract(m, borrosa(mover(m, 1, 1), 0.7)), m), L, 0.55))
    relieve(b)
    hueco(base, forma(lambda d: d.circulo(-5, 30, 8)), tuple(v - 12 for v in C), 0.85, L)   # la palanca: hueco y su domo
    relieve(forma(lambda d: d.circulo(-5, 30, 5.2)))
    relieve(forma(lambda d: d.cruceta(-5, 101, 6.2, 2)))
    esc = bw / sil.width
    ojos = [(bx + ex * esc - W / 2) / g.K for ex in (187.5, 355.5)]
    return base, None, (ojos, (by + 212.5 * esc) / g.K, 40 * esc / g.K)


def vidrio(t):
    """Original: una pantalla de vidrio con su agarre azul. El agarre (la capa viva) se separa al acercarte."""
    base, agarre = nueva(), nueva()
    pantalla = forma(lambda d: d.caja(FUERA, 14, 10, 118, 6, DENTRO))
    al_piso(base, pantalla, t)
    base.alpha_composite(degradado(pantalla, t["CUERPO"], t["CUERPO_ABAJO"], px(14), px(118)))
    reflejo = forma(lambda d: d.poligono([(FUERA, 14), (4, 14), (-26, 70), (FUERA, 70)]))
    pintar(base, ImageChops.multiply(reflejo, pantalla), (190, 212, 255), 0.04)
    pintar(base, contorno(pantalla, px(0.4)), t["FILO"], 0.22)
    lado = forma(lambda d: d.caja(9.5, 20, 21, 112, 11, DENTRO))
    al_piso(agarre, lado, t)
    volumen(agarre, lado, t["LADO"], t["LADO_ABAJO"], 20, 112, (190, 212, 255), 0.75, suave=0.8)
    palanca = forma(lambda d: d.circulo(15.2, 36, 3.6))
    pintar(agarre, mover(palanca, 0, 0.6), (150, 184, 255), 0.5)
    volumen(agarre, palanca, (30, 38, 66), (8, 11, 22), 32, 40, t["LUZ"], 0.8)
    botones = forma(lambda d: d.cuatro(15.2, 94, 2.9, 1.25))
    pintar(agarre, mover(botones, 0, 0.6), (150, 184, 255), 0.5)
    pintar(agarre, botones, (10, 14, 28))
    return base, agarre, ([-14, -2], 66, 4)


def fader(t):
    """Relieve: un fader de volumen de una sola pieza. Sus ojos duermen en la ranura de arriba; la perilla (capa viva) va
    en medio del riel y Brooh la sube y baja con tu música."""
    base, perilla = nueva(), nueva()
    C, L, S = t["CUERPO"], t["LUZ"], t["SOMBRA"]
    cuerpo = forma(lambda d: d.caja(FUERA, 8, 16, 124, 17, DENTRO))
    al_piso(base, cuerpo, t)
    volumen(base, cuerpo, tuple(v + 6 for v in C), tuple(v - 7 for v in C), 8, 124, L, 0.3)
    pintar(base, ImageChops.multiply(ImageChops.subtract(cuerpo, borrosa(mover(cuerpo, -1.6, -1.6), 1.8)), cuerpo), L, 0.45)
    hueco(base, forma(lambda d: d.caja(-18, 20, 8, 38, 9)), tuple(v - 14 for v in C), 0.85, L)
    hueco(base, forma(lambda d: d.caja(-7, 50, -3, 112, 2)), tuple(v - 18 for v in C), 0.9, L)
    marcas = forma(lambda d: [d.caja(1, y - 0.4, 5 if i % 2 == 0 else 3.4, y + 0.4, 0.4) for i, y in enumerate(range(52, 112, 6))])
    pintar(base, mover(marcas, 0, 0.5), S, 0.8)
    pintar(base, marcas, L, 0.7)
    pieza = forma(lambda d: d.caja(-15, 76, 5, 86, 3.5))
    pintar(perilla, borrosa(mover(pieza, 1.4, 1.8), 1.8), S, 0.95)
    pintar(perilla, borrosa(mover(pieza, -1, -1), 1.2), L, 0.5)
    volumen(perilla, pieza, tuple(v + 12 for v in C), tuple(v - 4 for v in C), 76, 86, L, 0.6)
    marca = forma(lambda d: d.linea([(-11, 81), (1, 81)], 1.2))
    pintar(perilla, borrosa(marca, 1.4), t["BRILLO"], 0.9)
    pintar(perilla, marca, t["OJO"])
    return base, perilla, ([-10.5, 0.5], 29, 3.6)


def radio(t):
    """Analógico: su radio, parada. Marco de aluminio, tela con sus ojos arriba, la perilla naranja abajo (su marca es la capa
    viva) y la correa de cuero en lo alto."""
    base, viva = nueva(), nueva()
    correa = forma(lambda d: d.caja(-13, 3.6, 3, 12, 2.6))
    volumen(base, correa, t["CUERPO"], t["CUERPO_ABAJO"], 3, 12, t["LUZ"], 0.5, 0.4)
    cuerpo = forma(lambda d: d.caja(FUERA, 8, 15, 124, 14, DENTRO))
    al_piso(base, cuerpo, t)
    volumen(base, cuerpo, (242, 239, 234), (178, 174, 167), 8, 124, (255, 255, 255), 0.8)
    frente = forma(lambda d: d.caja(FUERA, 10.6, 12.4, 121.4, 11.6, DENTRO))
    tela(base, frente, 10, 122)
    pintar(base, ImageChops.multiply(frente, borrosa(forma(lambda d: [d.circulo(x, 40, 6) for x in (-10.5, 0.5)]), 4)), t["BRILLO"], 0.25)
    perilla(base, viva, -5, 90, 8)
    volumen(base, forma(lambda d: d.caja(-11, 110, 1, 111.6, 0.8)), t["CUERPO"], t["CUERPO_ABAJO"], 109, 112, t["LUZ"], 0.3)
    return base, viva, ([-10.5, 0.5], 40, 3.8)


def asomado(t):
    """Abismo: el bicho bolita asomado en la orilla. Placas de su caparazón arriba y abajo, la cara oscura con su cruceta y
    sus botones, la luz azul que corre por la orilla de adentro y una antena (la luz y la punta son la capa viva)."""
    base, viva = nueva(), nueva()
    CLARO, HONDO, BRILLA, PLATA = (108, 132, 196), (36, 46, 84), (216, 228, 255), (186, 202, 234)

    def coraza(img, m, y0, y1, sombra=0.75):
        volumen(img, m, CLARO, HONDO, y0, y1, BRILLA, 0.8, sombra, 0.6)
        pintar(img, ImageChops.multiply(ImageChops.subtract(m, borrosa(mover(m, -0.5, -1.4), 1.2)), m), (4, 7, 18), 0.6)
        pintar(img, contorno(m, px(0.2)), PLATA, 0.5)

    antena = forma(lambda d: d.linea(curva((6, 16), (14, 10), (21, 4.5)), 0.8))
    pintar(base, antena, PLATA, 0.95)
    punta = forma(lambda d: d.circulo(21.5, 4.2, 1.5))
    pintar(viva, borrosa(punta, 1.6), t["BRILLO"])
    pintar(viva, punta, (232, 243, 255))
    cara = forma(lambda d: d.poligono([(FUERA, 12)] + curva((2, 12), (16, 14), (16, 40), (16, 66), (16, 92), (16, 118), (2, 120)) + [(FUERA, 120)]))
    al_piso(base, cara, t)
    pintar(base, cara, (6, 9, 19))
    pintar(base, ImageChops.multiply(borrosa(forma(lambda d: d.caja(-18, 52, 6, 80, 6)), 6), cara), (44, 72, 128), 0.55)
    orilla = forma(lambda d: d.linea(curva((12, 34), (18, 66), (12, 98)), 4.5))
    pintar(viva, ImageChops.multiply(borrosa(orilla, 1.6), cara), (124, 186, 255), 0.95)
    botones = forma(lambda d: (d.cruceta(-5, 44, 3.8, 1.3), d.cuatro(-5, 89, 3.1, 1.3)))
    pintar(base, borrosa(botones, 1.4), t["BRILLO"], 0.45)
    volumen(base, botones, (206, 222, 250), (128, 150, 200), 40, 93, (255, 255, 255), 0.5, suave=0.4)
    arriba = forma(lambda d: d.poligono([(FUERA, 6)] + curva((4, 6), (19, 8), (17, 22), (16, 30), (6, 31)) + curva((6, 31), (-12, 26), (-26, 30)) + [(FUERA, 30)]))
    abajo = forma(lambda d: d.poligono([(FUERA, 126)] + curva((4, 126), (19, 124), (17, 110), (16, 102), (6, 101)) + curva((6, 101), (-12, 106), (-26, 102)) + [(FUERA, 102)]))
    coraza(base, arriba, 6, 31)
    coraza(base, abajo, 101, 126)
    media = ImageChops.multiply(arriba, forma(lambda d: d.poligono([(FUERA, 0), (30, 0)] + curva((30, 18), (0, 12), (FUERA, 19)))))
    coraza(base, media, 6, 19, 0.6)
    puntos = forma(lambda d: [d.circulo(x, y, 0.95) for x, y in ((-16, 27.4), (-6, 26.6), (4, 28.8), (-16, 104.6), (-6, 105.4), (4, 103.2))])
    pintar(viva, borrosa(puntos, 1.5), t["BRILLO"])
    pintar(viva, puntos, (236, 246, 255))
    return base, viva, ([-11, 1], 66, 3.8)


def estela(t):
    """Ruinas: una estela de piedra con su remate, el nicho donde duermen los ojos, glifos de oro viejo (capa viva),
    grietas, musgo y un brote arriba."""
    base, viva = nueva(), nueva()
    C, L, S = t["CUERPO"], t["LUZ"], t["SOMBRA"]
    cuerpo = forma(lambda d: d.poligono([(FUERA, 14), (13, 14), (14.5, 30), (13, 33), (14, 62), (15, 88), (12.6, 92), (14, 114),
                                         (11, 120), (-4, 120), (-6, 118.4), (-10, 120), (FUERA, 120)]))
    remate = forma(lambda d: d.poligono([(FUERA, 4), (17, 4), (18.5, 7), (18, 15), (15.6, 17), (-6, 17), (-7.4, 16), (-9, 17), (FUERA, 17)]))
    al_piso(base, ImageChops.lighter(cuerpo, remate), t)
    for m, y0, y1, sombra in ((cuerpo, 14, 120, 0), (remate, 4, 17, 0.8)):
        volumen(base, m, tuple(v + 16 for v in C), tuple(v - 12 for v in C), y0, y1, L, 0.8, sombra, 0.7)
        grano(base, m, 0.13, 7)
        grano(base, m, 0.10, 2, 8)
    grietas = forma(lambda d: (d.linea([(8, 120), (6, 112), (9, 106), (7, 100)], 0.5), d.linea([(-20, 17), (-18, 24), (-21, 28)], 0.5)))
    pintar(base, mover(grietas, 0.3, 0.3), L, 0.5)
    pintar(base, grietas, S, 0.85)
    hueco(base, forma(lambda d: d.poligono([(-17, 54), (7, 54), (8.5, 56), (8.5, 72), (6.5, 74.5), (-17, 74.5), (-18.5, 72), (-18.5, 56)])),
          (24, 25, 21), 0.9, L)

    def glifos(d):
        d.linea([(-10, 28), (0, 28), (0, 40), (-10, 40), (-10, 32.5), (-4.5, 32.5), (-4.5, 36)], 1.1)
        d.linea([(-5, 88), (0.5, 95), (-5, 102), (-10.5, 95), (-5, 88), (-5, 88)], 1.1)
        d.circulo(-5, 95, 1.3)
    oro = forma(glifos)
    hueco(base, oro, (112, 84, 34), 0.5, L)
    pintar(viva, borrosa(oro, 1.5), t["BRILLO"], 0.9)
    pintar(viva, oro, (255, 214, 130))
    musgo = [(W / 2 + px(12), px(17), 0.8), (W / 2 + px(13), px(46), 0.6), (W / 2 + px(11), px(118), 0.9), (W / 2 - px(18), px(119), 0.6)]
    pintar_musgo(base, musgo, px(4.2), ImageChops.lighter(cuerpo, remate))
    pintar_brote(base, W / 2 + px(6), px(4.4), px(8))
    return base, viva, ([-10.5, 0.5], 64.2, 3.8)


PIEZAS = {"estandar": mando, "original": vidrio, "relieve": fader, "analogico": radio, "abismo": asomado, "ruinas": estela}


def generar(tema):
    t = VARIANTES[tema]["dormido"]
    base, viva, (xs, y, medio) = PIEZAS[tema](t)
    ojos = forma(lambda d: [d.caja(x - medio, y - 0.95, x + medio, y + 0.95, 0.95) for x in xs])
    capa_ojos = nueva()
    pintar(capa_ojos, borrosa(ojos, 3), t["BRILLO"])
    pintar(capa_ojos, borrosa(ojos, 1.1), t["BRILLO"], 0.8)
    pintar(capa_ojos, ojos, t["OJO"])
    sufijo = VARIANTES[tema]["sufijo"]
    for nombre, capa in (("base", base), ("ojos", capa_ojos), ("vivo", viva)):
        if capa is not None:
            capa.resize((capa.width // SS, capa.height // SS), Image.LANCZOS).save(FRAMES / f"lado_{nombre}{sufijo}.png")
    print("Listo: costado", tema)


if __name__ == "__main__":
    for nombre in VARIANTES:
        generar(nombre)
