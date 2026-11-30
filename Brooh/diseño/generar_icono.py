"""
Genera el LOGO de Brooh (estilo nuevo: oscuro, en relieve, con ojos que brillan).

Uso (solo cuando cambies el logo):
    pip install pillow numpy
    python diseño/generar_icono.py

Crea:
    brooh.ico          -> ícono del programa (.exe y acceso directo), con varios tamaños adentro
    Frames/icono.png   -> ícono de la bandeja del sistema (junto al reloj)
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np

AQUI = Path(__file__).resolve().parent.parent
FRAMES = AQUI / "Frames"
T = 1024                                    # se dibuja grande y luego se reduce

FONDO_ARRIBA, FONDO_ABAJO = (40, 42, 50), (18, 19, 23)
CUERPO, SOMBRA, LUZ = (44, 46, 54), (8, 8, 11), (96, 100, 114)
OJO, BRILLO = (225, 238, 255), (110, 170, 255)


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

    # 2) Brooh en relieve
    w = 900 if ojos_grandes else 760
    h = int(w * 403 / 544); x0, y0 = (T - w) // 2, (T - h) // 2 + 20
    cuerpo = (78, 82, 94) if ojos_grandes else CUERPO
    b = Image.new("L", (T, T), 0); b.paste(silueta().resize((w, h), Image.LANCZOS), (x0, y0))
    pintar(img, ImageChops.offset(b, 0, 26).filter(ImageFilter.GaussianBlur(28)), SOMBRA, 0.9)
    pintar(img, b, cuerpo)
    pintar(img, ImageChops.multiply(ImageChops.subtract(b, ImageChops.offset(b, 10, 10).filter(ImageFilter.GaussianBlur(8))), b), LUZ, 0.9)
    pintar(img, ImageChops.multiply(ImageChops.subtract(b, ImageChops.offset(b, -10, -10).filter(ImageFilter.GaussianBlur(8))), b), SOMBRA, 0.7)

    # 3) Ojos que brillan (más grandes en los tamaños chiquitos para que se vean)
    s = w / 544
    ew, eh = (128, 180) if ojos_grandes else (92, 132)      # ojos grandes, como los de Brooh despierto
    gap = ew * 1.35
    ojos = Image.new("L", (T, T), 0); d = ImageDraw.Draw(ojos)
    cy = y0 + 205 * s
    for cx in (T / 2 - gap / 2 - ew / 2, T / 2 + gap / 2 + ew / 2):
        d.rounded_rectangle((cx - ew / 2, cy - eh / 2, cx + ew / 2, cy + eh / 2), ew / 2, fill=255)
    pintar(img, ojos.filter(ImageFilter.GaussianBlur(34)), BRILLO, 1.0)
    pintar(img, ojos.filter(ImageFilter.GaussianBlur(12)), BRILLO, 0.9)
    pintar(img, ojos, OJO)
    brillo = Image.new("L", (T, T), 0); d = ImageDraw.Draw(brillo)            # el brillito de vidrio
    for cx in (T / 2 - gap / 2 - ew / 2, T / 2 + gap / 2 + ew / 2):
        bx, by = cx - ew * 0.17, cy - eh * 0.25
        d.ellipse((bx - ew * 0.13, by - eh * 0.085, bx + ew * 0.13, by + eh * 0.085), fill=255)
    pintar(img, brillo.filter(ImageFilter.GaussianBlur(2)), (255, 255, 255), 0.85)
    return img


def generar():
    normal, chico = logo(), logo(ojos_grandes=True)
    tamaños = [256, 128, 64, 48, 32, 24, 16]
    imagenes = [(chico if t <= 32 else normal).resize((t, t), Image.LANCZOS) for t in tamaños]
    imagenes[0].save(AQUI / "brooh.ico", sizes=[(t, t) for t in tamaños], append_images=imagenes[1:])
    chico.resize((64, 64), Image.LANCZOS).save(FRAMES / "icono.png")
    normal.resize((512, 512), Image.LANCZOS).save(AQUI / "diseño" / "logo_512.png")
    print("Listo: brooh.ico, Frames/icono.png y diseño/logo_512.png")


if __name__ == "__main__":
    generar()
