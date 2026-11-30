"""
Genera las imágenes de Brooh DORMIDO (estilo neumórfico, tema oscuro).

Por qué existe este script:
    Las sombras suaves del neumorfismo necesitan "desenfoque" (blur), que es lento.
    En vez de calcularlo 80 veces por segundo dentro de Brooh, lo calculamos UNA vez
    aquí y guardamos el resultado como PNG. Brooh solo pega esas imágenes.

Uso (solo cuando cambies el diseño):
    pip install pillow numpy
    python diseño/generar_dormido.py

Crea en la carpeta Frames/ (para el tema oscuro, y con _claro para el tema claro):
    dormido_base.png  -> el trapecio + su sombra + Brooh en relieve (sin ojos)
    dormido_ojos.png  -> los ojos cerrados con su brillo (Brooh los hace "respirar")
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np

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

# ---- Colores del tema oscuro ----
CUERPO = (33, 34, 40)
SOMBRA = (6, 6, 9)
LUZ = (74, 77, 88)
OJO = (220, 235, 255)
BRILLO = (110, 170, 255)

# Los dos temas. "sufijo" se agrega al nombre del archivo (tema claro -> dormido_base_claro.png)
TEMAS = {
    "oscuro": dict(sufijo="", CUERPO=(33, 34, 40), SOMBRA=(6, 6, 9), LUZ=(74, 77, 88),
                OJO=(220, 235, 255), BRILLO=(110, 170, 255), SOMBRA_PISO=0.55),
    "claro":  dict(sufijo="_claro", CUERPO=(234, 235, 239), SOMBRA=(150, 155, 170), LUZ=(255, 255, 255),
                OJO=(32, 35, 44), BRILLO=None, SOMBRA_PISO=0.25),
}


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


def generar(tema="oscuro"):
    global CUERPO, SOMBRA, LUZ, OJO, BRILLO
    t = TEMAS[tema]
    CUERPO, SOMBRA, LUZ, OJO, BRILLO = t["CUERPO"], t["SOMBRA"], t["LUZ"], t["OJO"], t["BRILLO"]
    W, H = px(ANCHO), px(ALTO)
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
    if BRILLO:                                           # el tema claro no lleva brillo
        pintar(capa_ojos, borrosa(ojos, 2.5), BRILLO, 0.9)
    pintar(capa_ojos, ojos, OJO)

    final = (W // SS, H // SS)
    base.resize(final, Image.LANCZOS).save(FRAMES / f"dormido_base{t['sufijo']}.png")
    capa_ojos.resize(final, Image.LANCZOS).save(FRAMES / f"dormido_ojos{t['sufijo']}.png")
    print("Listo: tema", tema)


if __name__ == "__main__":
    for nombre in TEMAS:
        generar(nombre)
