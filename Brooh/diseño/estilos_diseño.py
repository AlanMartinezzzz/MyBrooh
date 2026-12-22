"""
Los colores y detalles de cada estilo para los scripts de diseño (dormido, despierto e ícono).

Brooh SIEMPRE tiene sus dos ojos. Dormido, cada estilo tiene su propio aparato (generar_dormido.py); en el ícono sigue
siendo el mando (la silueta sale de Frames/mando_01.png):
    original        → el de fábrica: negro mate y azul, con una tira de luz. Una consola portátil que flota
    estandar        → el primer Brooh: oscuro con ojos azules
    relieve         → negro mate en relieve (desde Beta v3 ya no hay versión clara)
    analogico       → tela grafito, aluminio satinado y cuero caramelo, como una radio de hoy con aire clásico
    abismo          → azul noche, filo de plata, ojos pálidos y motas de luz
    ruinas          → piedra con musgo y filo de oro viejo, ojos ámbar y un brote de hojas (no lleva sombrero)

El "sufijo" va en el nombre de los archivos: dormido_base_abismo.png, iconos/icono_abismo.png...
Debe ser igual al de VARIANTES en temas.py.
"""
import math
import random
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

ALUMINIO = (226, 222, 215)
MUSGO_OSCURO, MUSGO, MUSGO_CLARO = (52, 84, 40), (88, 128, 58), (140, 182, 92)
HOJA, HOJA_CLARA = (104, 162, 72), (164, 210, 112)

VARIANTES = {
    "original": dict(
        sufijo="_original",
        dormido=dict(CUERPO=(17, 21, 32), CUERPO_ABAJO=(5, 6, 10), LADO=(74, 128, 255), LADO_ABAJO=(26, 58, 184),
                     SOMBRA=(0, 1, 5), LUZ=(96, 120, 184), FILO=(206, 224, 255), OJO=(232, 241, 255), BRILLO=(64, 122, 255),
                     SOMBRA_PISO=0.5),
        despierto=dict(FONDO=(8, 10, 16), FONDO_ARRIBA=(17, 21, 32), SOMBRA=0.6, BORDE=0.16, REFLEJO=0.02,
                       COLOR_BORDE=(206, 224, 255)),
        icono=dict(FONDO_ARRIBA=(26, 40, 88), FONDO_ABAJO=(6, 8, 16), CUERPO=(22, 30, 54), CUERPO_CHICO=(44, 62, 116),
                   SOMBRA=(0, 0, 4), LUZ=(96, 128, 216), OJO=(236, 244, 255), BRILLO=(64, 122, 255)),
        detalle="led"),
    "estandar": dict(
        sufijo="",
        dormido=dict(CUERPO=(33, 34, 40), SOMBRA=(6, 6, 9), LUZ=(74, 77, 88), OJO=(220, 235, 255),
                     BRILLO=(110, 170, 255), SOMBRA_PISO=0.55),
        despierto=dict(FONDO=(14, 15, 19), SOMBRA=0.55, BORDE=0.14, REFLEJO=0.035),
        icono=dict(FONDO_ARRIBA=(40, 42, 50), FONDO_ABAJO=(18, 19, 23), CUERPO=(44, 46, 54), CUERPO_CHICO=(78, 82, 94),
                   SOMBRA=(8, 8, 11), LUZ=(96, 100, 114), OJO=(225, 238, 255), BRILLO=(110, 170, 255)),
        detalle=None),
    "relieve": dict(
        sufijo="_relieve",
        dormido=dict(CUERPO=(36, 37, 41), SOMBRA=(6, 6, 8), LUZ=(74, 75, 82), OJO=(240, 240, 244),
                     BRILLO=(190, 190, 202), SOMBRA_PISO=0.55),
        despierto=dict(FONDO=(22, 23, 26), FONDO_ARRIBA=(32, 33, 37), SOMBRA=0.55, BORDE=0.10, REFLEJO=0.03,
                       HUNDIDO=0.32),
        icono=dict(FONDO_ARRIBA=(48, 49, 54), FONDO_ABAJO=(18, 19, 21), CUERPO=(40, 41, 46), CUERPO_CHICO=(76, 77, 84),
                   SOMBRA=(4, 4, 6), LUZ=(98, 99, 108), OJO=(242, 242, 246), BRILLO=(190, 190, 202)),
        detalle=None),
    "analogico": dict(
        sufijo="_analogico",
        dormido=dict(CUERPO=(180, 117, 73), CUERPO_ABAJO=(130, 80, 48), SOMBRA=(12, 9, 7), LUZ=(238, 196, 160), OJO=(255, 243, 226),
                     BRILLO=(255, 190, 140), SOMBRA_PISO=0.5),
        despierto=dict(FONDO=(30, 29, 28), FONDO_ARRIBA=(48, 46, 44), SOMBRA=0.55, BORDE=0.2, REFLEJO=0.03,
                       COLOR_BORDE=(226, 222, 215)),
        icono=dict(FONDO_ARRIBA=(190, 126, 80), FONDO_ABAJO=(112, 68, 41), CUERPO=(52, 49, 47),
                   CUERPO_CHICO=(62, 58, 56), SOMBRA=(24, 13, 7), LUZ=(120, 114, 109), OJO=(255, 243, 226),
                   BRILLO=(255, 170, 110)),
        detalle="aluminio"),
    "abismo": dict(
        sufijo="_abismo",
        dormido=dict(CUERPO=(24, 30, 48), SOMBRA=(2, 4, 10), LUZ=(60, 72, 106), OJO=(240, 244, 255),
                     BRILLO=(130, 178, 240), SOMBRA_PISO=0.6),
        despierto=dict(FONDO=(10, 13, 24), FONDO_ARRIBA=(18, 24, 44), SOMBRA=0.6, BORDE=0.30, REFLEJO=0.04,
                       COLOR_BORDE=(196, 210, 235)),
        icono=dict(FONDO_ARRIBA=(28, 38, 66), FONDO_ABAJO=(6, 8, 18), CUERPO=(28, 36, 58), CUERPO_CHICO=(58, 72, 108),
                   SOMBRA=(0, 0, 4), LUZ=(78, 94, 136), OJO=(240, 244, 255), BRILLO=(130, 178, 240)),
        detalle="motas"),
    "ruinas": dict(
        sufijo="_ruinas",
        dormido=dict(CUERPO=(58, 61, 53), SOMBRA=(14, 15, 12), LUZ=(100, 104, 90), OJO=(255, 228, 160),
                     BRILLO=(236, 172, 72), SOMBRA_PISO=0.55),
        despierto=dict(FONDO=(24, 26, 22), FONDO_ARRIBA=(34, 37, 31), SOMBRA=0.55, BORDE=0.45, REFLEJO=0.03,
                       COLOR_BORDE=(217, 173, 79)),
        icono=dict(FONDO_ARRIBA=(54, 60, 48), FONDO_ABAJO=(22, 25, 20), CUERPO=(66, 70, 60), CUERPO_CHICO=(98, 104, 88),
                   SOMBRA=(8, 9, 7), LUZ=(116, 122, 104), OJO=(255, 228, 160), BRILLO=(236, 172, 72)),
        detalle="musgo"),
}


def pintar(img, mascara, color, opacidad=1.0):
    """Pinta 'color' sobre img donde la máscara (blanco = sí) lo diga."""
    capa = Image.new("RGBA", img.size, tuple(color[:3]) + (0,))
    a = np.clip(np.array(mascara, float) * opacidad, 0, 255).astype("uint8")
    capa.putalpha(Image.fromarray(a))
    img.alpha_composite(capa)


def manchas(tamano, centros, radio, semilla, cuantas=14, umbral=0.42):
    """Manchas orgánicas (musgo): muchos círculos alrededor de cada centro, desenfocados y recortados.
    Así el borde queda irregular, como algo que creció ahí."""
    azar = random.Random(semilla)
    m = Image.new("L", tamano, 0)
    d = ImageDraw.Draw(m)
    for cx, cy, escala in centros:
        for _ in range(cuantas):
            r = radio * escala * azar.uniform(0.35, 1.0)
            x = cx + azar.gauss(0, radio * escala * 0.9)
            y = cy + azar.gauss(0, radio * escala * 0.55)
            d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    a = np.array(m.filter(ImageFilter.GaussianBlur(radio * 0.35)), float) / 255
    a = np.clip((a - umbral) * 5, 0, 1)
    return Image.fromarray((a * 255).astype("uint8"))


def pintar_musgo(img, centros, radio, recorte, semilla=7):
    """Musgo en dos tonos con puntitos claros, solo dentro de 'recorte' (la forma donde crece)."""
    from PIL import ImageChops
    base = ImageChops.multiply(manchas(img.size, centros, radio, semilla), recorte)
    encima = ImageChops.multiply(manchas(img.size, centros, radio * 0.6, semilla + 1, cuantas=9, umbral=0.5), base)
    sombra = ImageChops.offset(base, 0, max(1, int(radio * 0.12))).filter(ImageFilter.GaussianBlur(radio * 0.12))
    pintar(img, ImageChops.multiply(sombra, recorte), (0, 0, 0), 0.35)
    pintar(img, base, MUSGO_OSCURO)
    pintar(img, encima, MUSGO, 0.9)
    azar = random.Random(semilla + 2)
    puntos = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(puntos)
    for cx, cy, escala in centros:
        for _ in range(10):
            x, y = cx + azar.gauss(0, radio * escala * 0.7), cy + azar.gauss(0, radio * escala * 0.4)
            r = radio * azar.uniform(0.05, 0.11)
            d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    pintar(img, ImageChops.multiply(puntos, encima), MUSGO_CLARO, 0.9)


def hoja(base_x, base_y, largo, ancho, angulo):
    """Los puntos de una hoja: nace en (base_x, base_y) y apunta hacia 'angulo' (grados, 0 = derecha)."""
    a = math.radians(angulo)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    lado1, lado2 = [], []
    for i in range(21):
        t = i / 20
        w = math.sin(math.pi * t) ** 0.8 * ancho / 2
        px_, py_ = base_x + ux * largo * t, base_y + uy * largo * t
        lado1.append((px_ + nx * w, py_ + ny * w))
        lado2.append((px_ - nx * w, py_ - ny * w))
    return lado1 + lado2[::-1]


def pintar_brote(img, x, y, s):
    """Un brote de dos hojas (el detalle de Ruinas). (x, y) es donde nace; s es su tamaño."""
    tallo = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(tallo)
    puntos = [(x + s * 0.06 * math.sin(t * 2.4), y - s * 0.42 * t) for t in np.linspace(0, 1, 12)]
    d.line(puntos, fill=255, width=max(1, int(s * 0.07)))
    pintar(img, tallo, MUSGO_OSCURO)
    tx, ty = puntos[-1]
    for angulo, largo, color in ((-150, 0.55, HOJA), (-35, 0.62, HOJA_CLARA)):
        m = Image.new("L", img.size, 0)
        ImageDraw.Draw(m).polygon(hoja(tx, ty, s * largo, s * 0.3, angulo), fill=255)
        pintar(img, m.filter(ImageFilter.GaussianBlur(max(1, s * 0.03))), (0, 0, 0), 0.25)
        pintar(img, m, color)
        vena = Image.new("L", img.size, 0)
        a = math.radians(angulo)
        ImageDraw.Draw(vena).line((tx, ty, tx + math.cos(a) * s * largo * 0.8, ty + math.sin(a) * s * largo * 0.8),
                                  fill=255, width=max(1, int(s * 0.025)))
        pintar(img, vena, MUSGO_OSCURO, 0.6)


def pintar_motas(img, recorte, cuantas, tamano, semilla=3, color=(190, 215, 255)):
    """Motas de luz flotando (el detalle de Abismo), solo dentro de 'recorte'."""
    from PIL import ImageChops
    azar = random.Random(semilla)
    m = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(m)
    W, H = img.size
    for _ in range(cuantas):
        x, y, r = azar.uniform(0, W), azar.uniform(0, H), tamano * azar.uniform(0.4, 1.0)
        d.ellipse((x - r, y - r, x + r, y + r), fill=int(255 * azar.uniform(0.4, 1.0)))
    m = ImageChops.multiply(m, recorte)
    pintar(img, m.filter(ImageFilter.GaussianBlur(tamano * 1.6)), color, 0.8)
    pintar(img, m, (236, 244, 255), 0.9)


def contorno(mascara, grosor):
    """Solo el borde de una forma (para el aro de aluminio)."""
    from PIL import ImageChops
    return ImageChops.subtract(mascara, mascara.filter(ImageFilter.MinFilter(grosor * 2 + 1)))


def borde_superior(mascara, x):
    """La primera fila (de arriba hacia abajo) donde la forma tiene algo en la columna x."""
    columna = np.array(mascara)[:, int(x)]
    filas = np.nonzero(columna > 128)[0]
    return int(filas[0]) if len(filas) else 0
