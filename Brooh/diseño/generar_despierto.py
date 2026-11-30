"""
Genera las imágenes de Brooh DESPIERTO: una pantalla de vidrio oscura (tema oscuro).

Las sombras suaves se calculan UNA vez aquí; Brooh solo pega la imagen y dibuja encima
lo que cambia (ojos, barra de botones y el contenido de la pantalla).

Uso (solo cuando cambies el diseño):
    pip install pillow numpy
    python diseño/generar_despierto.py

Crea en Frames/:
    despierto_base.png     -> la pantalla con su sombra, borde y reflejo
    despierto_silueta.png  -> solo la forma (para saber dónde se puede hacer clic)

IMPORTANTE: VENTANA y PANTALLA deben ser iguales a WIN_W/WIN_H y EXPANDIDO de main.py.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np

FRAMES = Path(__file__).resolve().parent.parent / "Frames"
VENTANA = (400, 180)        # = WIN_W, WIN_H
PANTALLA = (360, 156)       # = EXPANDIDO
RADIO = 30                  # esquinas de abajo
SALIDA, SS = 2, 3           # se guarda al doble; supermuestreo para bordes suaves
K = SALIDA * SS
FONDO = (14, 15, 19)

# Los dos temas (tema claro -> despierto_base_claro.png)
TEMAS = {
    "oscuro": dict(sufijo="", FONDO=(14, 15, 19), SOMBRA=0.55, BORDE=0.14, REFLEJO=0.035),
    "claro":  dict(sufijo="_claro", FONDO=(238, 239, 243), SOMBRA=0.28, BORDE=0.9, REFLEJO=0.35),
}


def px(v): return int(round(v * K))


def pintar(img, m, color, op=1.0):
    capa = Image.new("RGBA", img.size, color + (0,))
    capa.putalpha(Image.fromarray(np.clip(np.array(m, float) * op, 0, 255).astype("uint8")))
    img.alpha_composite(capa)


def forma(fn, size):
    m = Image.new("L", size, 0); fn(ImageDraw.Draw(m)); return m


def generar(tema="oscuro"):
    t = TEMAS[tema]
    W, H = px(VENTANA[0]), px(VENTANA[1])
    x0 = (VENTANA[0] - PANTALLA[0]) / 2
    caja = (px(x0), -px(RADIO), px(x0 + PANTALLA[0]), px(PANTALLA[1]))      # empieza arriba de la ventana: arriba queda recto
    pant = forma(lambda d: d.rounded_rectangle(caja, px(RADIO), fill=255), (W, H))

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sombra = pant.filter(ImageFilter.GaussianBlur(px(10))).transform(pant.size, Image.AFFINE, (1, 0, 0, 0, 1, -px(8)))
    pintar(img, sombra, (0, 0, 0), t["SOMBRA"])
    pintar(img, pant, t["FONDO"])
    adentro = forma(lambda d: d.rounded_rectangle((caja[0] + px(1.5), caja[1], caja[2] - px(1.5), caja[3] - px(1.5)), px(RADIO - 1.5), fill=255), (W, H))
    pintar(img, ImageChops.subtract(pant, adentro), (255, 255, 255), t["BORDE"])                   # borde de luz
    reflejo = forma(lambda d: d.polygon([(caja[0], 0), (caja[0] + px(110), 0), (caja[0] + px(50), caja[3]), (caja[0], caja[3])], fill=255), (W, H))
    pintar(img, ImageChops.multiply(pant, reflejo), (255, 255, 255), t["REFLEJO"])                 # reflejo del vidrio

    final = (VENTANA[0] * SALIDA, VENTANA[1] * SALIDA)
    img.resize(final, Image.LANCZOS).save(FRAMES / f"despierto_base{t['sufijo']}.png")
    sil = Image.new("RGBA", (W, H), (255, 255, 255, 0)); sil.putalpha(pant)
    sil.resize(final, Image.LANCZOS).save(FRAMES / "despierto_silueta.png")
    print("Listo: tema", tema)


if __name__ == "__main__":
    for nombre in TEMAS:
        generar(nombre)
