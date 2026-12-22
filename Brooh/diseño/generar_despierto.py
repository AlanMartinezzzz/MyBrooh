"""
Genera las imágenes de Brooh DESPIERTO: una pantalla de vidrio oscura (tema oscuro).

Las sombras suaves se calculan UNA vez aquí; Brooh solo pega la imagen y dibuja encima
lo que cambia (ojos, barra de botones y el contenido de la pantalla).

Uso (solo cuando cambies el diseño):
    pip install pillow numpy
    python diseño/generar_despierto.py

Crea en Frames/, para cada estilo (sufijo: "", "_abismo", "_ruinas"... ver estilos_diseño.py):
    despierto_base{sufijo}.png -> la pantalla con su sombra, borde y reflejo
    despierto_silueta.png      -> solo la forma (para saber dónde se puede hacer clic; es igual en todos, aunque
                                  en Original las esquinas de arriba también sean redondas)
    lado_despierto{sufijo}.png -> la misma pantalla, parada, para Brooh en un costado (orilla izquierda; la derecha es su espejo)

IMPORTANTE: VENTANA y PANTALLA deben ser iguales a WIN_W/WIN_H y EXPANDIDO de main.py.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np
from estilos_diseño import VARIANTES, ALUMINIO, pintar_musgo, contorno

FRAMES = Path(__file__).resolve().parent.parent / "Frames"
VENTANA = (400, 180)        # = WIN_W, WIN_H
PANTALLA = (360, 156)       # = EXPANDIDO
RADIO = 30                  # esquinas de abajo
VENTANA_LADO, PANTALLA_LADO, ARRIBA_LADO = (268, 392), (240, 348), 16   # = LIENZO_LADO, DESPIERTO_LADO y LIENZO_LADO_Y
SALIDA, SS = 2, 3           # se guarda al doble; supermuestreo para bordes suaves
K = SALIDA * SS
FONDO = (14, 15, 19)

# Los colores de cada estilo están en estilos_diseño.py (VARIANTES[...]["despierto"])


def px(v): return int(round(v * K))


def pintar(img, m, color, op=1.0):
    capa = Image.new("RGBA", img.size, color + (0,))
    capa.putalpha(Image.fromarray(np.clip(np.array(m, float) * op, 0, 255).astype("uint8")))
    img.alpha_composite(capa)


def forma(fn, size):
    m = Image.new("L", size, 0); fn(ImageDraw.Draw(m)); return m


def generar(tema="estandar", lado=False):
    t = dict(VARIANTES[tema]["despierto"], sufijo=VARIANTES[tema]["sufijo"])
    detalle = VARIANTES[tema]["detalle"]
    ventana, pantalla = (VENTANA_LADO, PANTALLA_LADO) if lado else (VENTANA, PANTALLA)
    W, H = px(ventana[0]), px(ventana[1])
    x0 = 0 if lado else (ventana[0] - pantalla[0]) / 2
    flota = detalle == "led"                             # Original no cuelga de la orilla: redonda por los cuatro lados
    caja = (px(x0), 0 if flota else -px(RADIO), px(x0 + pantalla[0]), px(pantalla[1]))   # si cuelga, arriba queda recto
    if lado:                                             # en un costado, lo recto es el lado de la orilla
        caja = (0 if flota else -px(RADIO), px(ARRIBA_LADO), px(pantalla[0]), px(ARRIBA_LADO + pantalla[1]))
    pant = forma(lambda d: d.rounded_rectangle(caja, px(RADIO), fill=255), (W, H))

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sombra = pant.filter(ImageFilter.GaussianBlur(px(8 if flota else 10))).transform(pant.size, Image.AFFINE, (1, 0, 0, 0, 1, -px(8)))
    if flota and not lado:                               # la ventana empieza aquí: la sombra nace de a poco, sin un corte
        nace = np.clip(np.arange(H) / px(34), 0, 1) * 255
        sombra = ImageChops.multiply(sombra, Image.fromarray(nace.astype(np.uint8)[:, None].repeat(W, 1)))
    pintar(img, sombra, (0, 0, 0), t["SOMBRA"])
    pintar(img, pant, t["FONDO"])
    if "FONDO_ARRIBA" in t:                              # Abismo y Ruinas: un poco más claro arriba (profundidad)
        degradado = Image.fromarray(np.linspace(255, 0, H).astype(np.uint8)[:, None].repeat(W, 1))
        pintar(img, ImageChops.multiply(pant, degradado), t["FONDO_ARRIBA"])
    if t.get("HUNDIDO"):                                 # Relieve: la pantalla se ve hundida (sombra por dentro)
        hueco = ImageChops.subtract(pant, ImageChops.offset(pant, px(3), px(4)).filter(ImageFilter.GaussianBlur(px(5))))
        pintar(img, ImageChops.multiply(hueco, pant), (0, 0, 0), t["HUNDIDO"])
    adentro = forma(lambda d: d.rounded_rectangle((caja[0] + px(1.5), caja[1] + (px(1.5) if flota or lado else 0), caja[2] - px(1.5), caja[3] - px(1.5)), px(RADIO - 1.5), fill=255), (W, H))
    pintar(img, ImageChops.subtract(pant, adentro), t.get("COLOR_BORDE", (255, 255, 255)), t["BORDE"])  # borde de luz
    reflejo = forma(lambda d: d.polygon([(caja[0], 0), (caja[0] + px(110), 0), (caja[0] + px(50), caja[3]), (caja[0], caja[3])], fill=255), (W, H))
    pintar(img, ImageChops.multiply(pant, reflejo), (255, 255, 255), t["REFLEJO"])                 # reflejo del vidrio
    if detalle == "aluminio":                            # Analógico: el canto de su radio, una franja satinada arriba
        y0 = caja[1] if lado else 0
        franja = ImageChops.multiply(pant, forma(lambda d: d.rectangle((0, y0, W, y0 + px(4)), fill=255), (W, H)))
        pintar(img, franja, ALUMINIO)
        pintar(img, ImageChops.multiply(pant, forma(lambda d: d.rectangle((0, y0 + px(4), W, y0 + px(5)), fill=255), (W, H))), (0, 0, 0), 0.35)
    elif detalle == "musgo":                             # Ruinas: musgo que creció en las esquinas de la pantalla
        x, y = max(0, caja[0]), max(0, caja[1])
        pintar_musgo(img, [(x + px(10), y + px(2), 1.0), (x + px(40), y + px(1), 0.5),
                           (caja[2] - px(14), y + px(3), 0.85), (x + px(8), caja[3] - px(18), 0.5)], px(9), pant)

    final = (ventana[0] * SALIDA, ventana[1] * SALIDA)
    img.resize(final, Image.LANCZOS).save(FRAMES / f"{'lado_despierto' if lado else 'despierto_base'}{t['sufijo']}.png")
    if not flota and not lado:
        sil = Image.new("RGBA", (W, H), (255, 255, 255, 0)); sil.putalpha(pant)
        sil.resize(final, Image.LANCZOS).save(FRAMES / "despierto_silueta.png")
    print("Listo: tema", tema)


if __name__ == "__main__":
    for nombre in VARIANTES:
        generar(nombre)
        generar(nombre, lado=True)
