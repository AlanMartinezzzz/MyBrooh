"""
Genera el LOGO de Brooh (estilo nuevo: oscuro, en relieve, con ojos que brillan).

Uso (solo cuando cambies el logo):
    pip install pillow numpy
    python diseño/generar_icono.py

Crea, para cada estilo (sufijo: "", "_abismo", "_ruinas"... ver estilos_diseño.py):
    Frames/iconos/icono{sufijo}.png  -> ícono de la bandeja y de las ventanas
    Frames/iconos/brooh{sufijo}.ico  -> ícono de los accesos directos (Escritorio e Inicio) en Windows
Y solo con Original, el de fábrica (el .exe siempre lleva el mismo):
    brooh.ico                -> ícono del programa (.exe)
    diseño/logo_512.png      -> ícono de la app en Mac
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np
from estilos_diseño import VARIANTES, ALUMINIO, pintar_musgo, pintar_brote, pintar_motas, contorno, borde_superior

AQUI = Path(__file__).resolve().parent.parent
FRAMES = AQUI / "Frames"
T = 1024                                    # se dibuja grande y luego se reduce

FONDO_ARRIBA, FONDO_ABAJO = (40, 42, 50), (18, 19, 23)
CUERPO, SOMBRA, LUZ = (44, 46, 54), (8, 8, 11), (96, 100, 114)
CUERPO_CHICO = (78, 82, 94)
OJO, BRILLO = (225, 238, 255), (110, 170, 255)
DETALLE = None


def pintar(img, m, color, op=1.0):
    capa = Image.new("RGBA", img.size, color + (0,))
    capa.putalpha(Image.fromarray(np.clip(np.array(m, float) * op, 0, 255).astype("uint8")))
    img.alpha_composite(capa)


def silueta():
    a = np.array(Image.open(FRAMES / "mando_01.png").convert("RGBA"))
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    for cx in (187.5, 355.5):                                     # tapar los ojos originales
        m = ((xx - cx) ** 2 + (yy - 212.5) ** 2 <= 62 ** 2) & (a[:, :, 3] > 0)
        a[m, 3] = 255
    return Image.fromarray(a).split()[3]


def logo(ojos_grandes=False):
    """ojos_grandes=True: versión para tamaños chiquitos (bandeja): Brooh más grande, más claro y ojos grandes."""
    img = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    # 1) Cuadro redondeado con degradado (como los íconos de apps)
    caja = Image.new("L", (T, T), 0)
    ImageDraw.Draw(caja).rounded_rectangle((40, 40, T - 40, T - 40), 230, fill=255)
    grad = np.zeros((T, T, 4), np.uint8)
    for i, c in enumerate(FONDO_ARRIBA):
        grad[..., i] = np.linspace(c, FONDO_ABAJO[i], T)[:, None]
    grad[..., 3] = np.array(caja)
    img.alpha_composite(Image.fromarray(grad))
    borde = ImageChops.subtract(caja, caja.filter(ImageFilter.MinFilter(9)))
    pintar(img, ImageChops.multiply(borde, Image.fromarray(np.linspace(255, 40, T).astype(np.uint8)[:, None].repeat(T, 1))), (255, 255, 255), 0.25)
    if DETALLE == "aluminio":                                     # Analógico: aro de aluminio
        aro = Image.new("L", (T, T), 0)
        ImageDraw.Draw(aro).rounded_rectangle((78, 78, T - 78, T - 78), 196, fill=255)
        pintar(img, contorno(aro, 7), ALUMINIO, 0.9)
    elif DETALLE == "motas" and not ojos_grandes:                 # Abismo: motas de luz en el fondo
        pintar_motas(img, caja, 26, 9)
    elif DETALLE == "led":                                        # Original: su tira de luz en la orilla de abajo
        for y, alto, color, fuerza, borroso in ((T - 40, 190, BRILLO, 0.75, 60), (T - 52, 26, OJO, 1.0, 7)):
            luz = Image.new("L", (T, T), 0)
            ImageDraw.Draw(luz).ellipse((T * 0.24, y - alto / 2, T * 0.76, y + alto / 2), fill=255)
            pintar(img, ImageChops.multiply(luz.filter(ImageFilter.GaussianBlur(borroso)), caja), color, fuerza)

    # 2) Brooh en relieve (siempre el mismo mando con dos ojos)
    w = 900 if ojos_grandes else 760
    h = int(w * 403 / 544); x0, y0 = (T - w) // 2, (T - h) // 2 + 20
    cuerpo = CUERPO_CHICO if ojos_grandes else CUERPO
    b = Image.new("L", (T, T), 0); b.paste(silueta().resize((w, h), Image.LANCZOS), (x0, y0))
    pintar(img, ImageChops.offset(b, 0, 26).filter(ImageFilter.GaussianBlur(28)), SOMBRA, 0.9)
    pintar(img, b, cuerpo)
    pintar(img, ImageChops.multiply(ImageChops.subtract(b, ImageChops.offset(b, 10, 10).filter(ImageFilter.GaussianBlur(8))), b), LUZ, 0.9)
    pintar(img, ImageChops.multiply(ImageChops.subtract(b, ImageChops.offset(b, -10, -10).filter(ImageFilter.GaussianBlur(8))), b), SOMBRA, 0.7)
    if DETALLE == "musgo":                                        # Ruinas: musgo abajo y un brote arriba
        if not ojos_grandes:
            pintar_musgo(img, [(x0 + w * 0.18, y0 + h * 0.88, 1.0), (x0 + w * 0.8, y0 + h * 0.92, 0.7)], 70, b)
        hombro = x0 + w * 0.74
        pintar_brote(img, hombro, borde_superior(b, hombro) + 14, 230 if ojos_grandes else 190)

    # 3) Ojos que brillan (más grandes en los tamaños chiquitos para que se vean)
    s = w / 544
    ew, eh = (128, 180) if ojos_grandes else (92, 132)      # ojos grandes, como los de Brooh despierto
    gap = ew * 1.35
    ojos = Image.new("L", (T, T), 0); d = ImageDraw.Draw(ojos)
    cy = y0 + 205 * s
    for cx in (T / 2 - gap / 2 - ew / 2, T / 2 + gap / 2 + ew / 2):
        d.rounded_rectangle((cx - ew / 2, cy - eh / 2, cx + ew / 2, cy + eh / 2), ew / 2, fill=255)
    if BRILLO:                                                    # Relieve claro: ojos sin brillo
        pintar(img, ojos.filter(ImageFilter.GaussianBlur(34)), BRILLO, 1.0)
        pintar(img, ojos.filter(ImageFilter.GaussianBlur(12)), BRILLO, 0.9)
    pintar(img, ojos, OJO)
    brillo = Image.new("L", (T, T), 0); d = ImageDraw.Draw(brillo)            # el brillito de vidrio
    for cx in (T / 2 - gap / 2 - ew / 2, T / 2 + gap / 2 + ew / 2):
        bx, by = cx - ew * 0.17, cy - eh * 0.25
        d.ellipse((bx - ew * 0.13, by - eh * 0.085, bx + ew * 0.13, by + eh * 0.085), fill=255)
    pintar(img, brillo.filter(ImageFilter.GaussianBlur(2)), (255, 255, 255), 0.85)
    return img


def generar(variante="estandar"):
    global FONDO_ARRIBA, FONDO_ABAJO, CUERPO, CUERPO_CHICO, SOMBRA, LUZ, OJO, BRILLO, DETALLE
    datos, sufijo = VARIANTES[variante]["icono"], VARIANTES[variante]["sufijo"]
    FONDO_ARRIBA, FONDO_ABAJO = datos["FONDO_ARRIBA"], datos["FONDO_ABAJO"]
    CUERPO, CUERPO_CHICO, SOMBRA, LUZ = datos["CUERPO"], datos["CUERPO_CHICO"], datos["SOMBRA"], datos["LUZ"]
    OJO, BRILLO, DETALLE = datos["OJO"], datos["BRILLO"], VARIANTES[variante]["detalle"]
    normal, chico = logo(), logo(ojos_grandes=True)
    tamaños = [256, 128, 64, 48, 32, 24, 16]
    imagenes = [(chico if t <= 32 else normal).resize((t, t), Image.LANCZOS) for t in tamaños]
    (FRAMES / "iconos").mkdir(exist_ok=True)
    imagenes[0].save(FRAMES / "iconos" / f"brooh{sufijo}.ico", sizes=[(t, t) for t in tamaños], append_images=imagenes[1:])
    chico.resize((64, 64), Image.LANCZOS).save(FRAMES / "iconos" / f"icono{sufijo}.png")
    if variante == "original":                                    # el del programa no cambia con el estilo
        imagenes[0].save(AQUI / "brooh.ico", sizes=[(t, t) for t in tamaños], append_images=imagenes[1:])
        normal.resize((512, 512), Image.LANCZOS).save(AQUI / "diseño" / "logo_512.png")
    print("Listo: ícono", variante)


if __name__ == "__main__":
    for nombre in VARIANTES:
        generar(nombre)
