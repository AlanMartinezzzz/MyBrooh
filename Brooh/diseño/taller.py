"""
Taller: dibuja piezas con volumen y luz de estudio. Lo usa generar_lado.py.

Cada forma es una función de distancia: dice a cuántas unidades de su orilla está cada punto (negativo = adentro).
Con esa distancia se calcula el relieve, y con el relieve, cómo le pega la luz (siempre desde arriba a la izquierda).
Las medidas son las de la pantalla; E dice cuántos píxeles se dibujan por cada una.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image

E = 4


def lim(x, a=0.0, b=1.0):
    return np.clip(x, a, b)


def ss(a, b, x):
    t = lim((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def norm(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def caja_blur(a, r):
    r = int(max(1, round(r)))
    for eje in (0, 1):
        p = [(0, 0)] * a.ndim
        p[eje] = (r + 1, r)
        c = np.cumsum(np.pad(a, p, mode='edge'), axis=eje, dtype=np.float64)
        n = c.shape[eje]
        a = (np.take(c, range(2 * r + 1, n), axis=eje) - np.take(c, range(0, n - 2 * r - 1), axis=eje)) / (2 * r + 1)
    return a


def blur(a, r):
    r = r * E
    if r < 0.6:
        return a
    for _ in range(3):
        a = caja_blur(a, r * 0.98)
    return a


def ruido(h, w, celda, oct=4, semilla=0, sx=1.0, sy=1.0):
    """Ruido suave (0 a 1). celda: tamaño de la mancha en unidades."""
    g = np.random.default_rng(semilla)
    out = np.zeros((h, w))
    amp = 1
    tot = 0
    for o in range(oct):
        c = max(1.0, celda * E / 2 ** o)
        nh, nw = (int(h / (c * sy)) + 3, int(w / (c * sx)) + 3)
        im = Image.fromarray((g.random((nh, nw)) * 255).astype('uint8')).resize((max(w, int(nw * c * sx)), max(h, int(nh * c * sy))), Image.BICUBIC)
        out += np.asarray(im, float)[:h, :w] / 255 * amp
        tot += amp
        amp *= 0.5
    return out / tot


class F:

    def __init__(self, f, b):
        self.f, self.b = (f, b)

    def __call__(self, X, Y):
        return self.f(X, Y)

    def __or__(self, o):
        return F(lambda X, Y: np.minimum(self.f(X, Y), o.f(X, Y)), (min(self.b[0], o.b[0]), min(self.b[1], o.b[1]), max(self.b[2], o.b[2]), max(self.b[3], o.b[3])))

    def __and__(self, o):
        return F(lambda X, Y: np.maximum(self.f(X, Y), o.f(X, Y)), (max(self.b[0], o.b[0]), max(self.b[1], o.b[1]), min(self.b[2], o.b[2]), min(self.b[3], o.b[3])))

    def __sub__(self, o):
        return F(lambda X, Y: np.maximum(self.f(X, Y), -o.f(X, Y)), self.b)

    def mas(self, r):
        return F(lambda X, Y: self.f(X, Y) - r, (self.b[0] - r, self.b[1] - r, self.b[2] + r, self.b[3] + r))

    def funde(self, o, k):

        def f(X, Y):
            a, b = (self.f(X, Y), o.f(X, Y))
            h = lim(0.5 + 0.5 * (b - a) / k)
            return b * (1 - h) + a * h - k * h * (1 - h)
        u = self | o
        return F(f, (u.b[0] - k / 3, u.b[1] - k / 3, u.b[2] + k / 3, u.b[3] + k / 3))


def circ(x, y, r):
    return F(lambda X, Y: np.hypot(X - x, Y - y) - r, (x - r, y - r, x + r, y + r))


def elip(x, y, a, b):
    return poli([(x + a * math.cos(t), y + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 72, endpoint=False)])


def caja(x0, y0, x1, y1, r=0):
    cx, cy, w, h = ((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 - r, (y1 - y0) / 2 - r)

    def f(X, Y):
        qx, qy = (abs(X - cx) - w, abs(Y - cy) - h)
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    return F(f, (x0, y0, x1, y1))


def _seg(X, Y, a, b):
    dx, dy = (b[0] - a[0], b[1] - a[1])
    t = lim(((X - a[0]) * dx + (Y - a[1]) * dy) / (dx * dx + dy * dy + 1e-09))
    return (X - a[0] - t * dx) ** 2 + (Y - a[1] - t * dy) ** 2


def poli(p):
    p = [tuple(q) for q in p]
    xs, ys = zip(*p)

    def f(X, Y):
        d = np.full(np.broadcast(X, Y).shape, 1000000000.0)
        s = np.ones(d.shape, bool)
        for i in range(len(p)):
            a, b = (p[i - 1], p[i])
            if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 1e-06:
                continue
            np.minimum(d, _seg(X, Y, a, b), out=d)
            if a[1] != b[1]:
                s ^= ((a[1] > Y) != (b[1] > Y)) & (X < (b[0] - a[0]) * (Y - a[1]) / (b[1] - a[1]) + a[0])
        return np.sqrt(d) * np.where(s, 1, -1)
    return F(f, (min(xs), min(ys), max(xs), max(ys)))


def curva(*pasos, n=14):
    """Puntos de un camino: (x,y) recta, (cx,cy,x,y) curva, (c1,c2,x,y) curva doble."""
    pts = [pasos[0]]
    for s in pasos[1:]:
        a = pts[-1]
        if len(s) == 2:
            pts.append(s)
            continue
        for i in range(1, n + 1):
            t = i / n
            u = 1 - t
            if len(s) == 4:
                pts.append((u * u * a[0] + 2 * u * t * s[0] + t * t * s[2], u * u * a[1] + 2 * u * t * s[1] + t * t * s[3]))
            else:
                pts.append((u ** 3 * a[0] + 3 * u * u * t * s[0] + 3 * u * t * t * s[2] + t ** 3 * s[4], u ** 3 * a[1] + 3 * u * u * t * s[1] + 3 * u * t * t * s[3] + t ** 3 * s[5]))
    return pts


def espejo(p, cx):
    return p + [(2 * cx - x, y) for x, y in reversed(p)]


def forma(*pasos):
    return poli(curva(*pasos))


def linea(pts, g, g1=None):
    n = len(pts) - 1
    w = lambda t: g if g1 is None else g + (g1 - g) * t
    r = max(g, g1 or 0) / 2
    xs, ys = zip(*pts)

    def f(X, Y):
        d = None
        for i in range(n):
            k = np.sqrt(_seg(X, Y, pts[i], pts[i + 1])) - w((i + 0.5) / n) / 2
            d = k if d is None else np.minimum(d, k)
        return d
    return F(f, (min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r))


def anillo(x, y, r, g, a0=0, a1=360):
    if a1 - a0 >= 360:
        return F(lambda X, Y: abs(np.hypot(X - x, Y - y) - r) - g / 2, (x - r - g, y - r - g, x + r + g, y + r + g))
    return linea([(x + r * math.sin(math.radians(a)), y - r * math.cos(math.radians(a))) for a in np.linspace(a0, a1, max(3, int((a1 - a0) / 6)))], g)


def poligono(x, y, r, n, giro=0):
    return poli([(x + r * math.sin(math.radians(giro + 360 * i / n)), y - r * math.cos(math.radians(giro + 360 * i / n))) for i in range(n)])


def dentado(x, y, r, hondo, n):
    return F(lambda X, Y: np.hypot(X - x, Y - y) - r + hondo * (0.5 + 0.5 * np.cos(np.arctan2(Y - y, X - x) * n)), (x - r, y - r, x + r, y + r))


def estudio(Rx, Ry, s):
    """Lo que refleja el material: una ventana grande arriba a la izquierda, una tira a la derecha y el piso oscuro. s: qué tan difuso."""
    cielo = 0.3 + 0.34 * ss(0.9, -1.0, Ry)
    ventana = ss(-0.95 - s, -0.62 + s * 0.3, Ry) * ss(-0.12 + s, -0.42 - s * 0.3, Ry) * ss(0.62 + s, 0.25 - s * 0.3, Rx)
    tira = ss(0.42 - s, 0.66 + s * 0.2, Rx) * ss(1.0 + s, 0.84 - s * 0.2, Rx) * ss(0.8, 0.3, Ry)
    rebote = ss(0.45 - s, 0.95, Ry) * 0.3
    return cielo * (1 - 0.55 * ss(-0.1 - s, 0.35 + s, Ry)) + 1.15 * ventana * (1 - 0.45 * s) + 0.5 * tira * (1 - 0.4 * s) + rebote


KEY = norm((-0.5, -0.78, 0.72))


class Lienzo:

    def __init__(self, W=100, H=520):
        self.W, self.H = (W, H)
        self.rgb = np.zeros((H * E, W * E, 3))
        self.a = np.zeros((H * E, W * E))

    def zona(self, b, m=2):
        x0, y0 = (max(0, int((b[0] - m) * E)), max(0, int((b[1] - m) * E)))
        x1, y1 = (min(self.W * E, int((b[2] + m) * E) + 1), min(self.H * E, int((b[3] + m) * E) + 1))
        Y, X = np.mgrid[y0:y1, x0:x1]
        return ((slice(y0, y1), slice(x0, x1)), (X + 0.5) / E, (Y + 0.5) / E)

    def pon(self, z, color, m):
        """color sobre lo que hay, con la máscara m."""
        m = lim(m)
        self.rgb[z] = self.rgb[z] * (1 - m[..., None]) + np.asarray(color) * m[..., None]
        self.a[z] = self.a[z] * (1 - m) + m

    def suma(self, z, color, m):
        self.rgb[z] += np.asarray(color) * m[..., None]
        self.a[z] = np.maximum(self.a[z], lim(m * np.max(color) * 0.9))

    def plano(self, f, color, op=1.0, suave=0, dentro=None):
        z, X, Y = self.zona(f.b, 2 + suave)
        d = f(X, Y)
        m = ss(suave + 0.5 / E, -suave - 0.5 / E, d) * op
        if dentro is not None:
            m = m * lim(0.5 - dentro(X, Y) * E)
        self.pon(z, rgb(color) if not callable(color) else color(X, Y), m)

    def sombra(self, f, dx=2, dy=5, r=4, op=0.5, color=(2, 4, 10)):
        b = f.b
        g = (b[0] + dx - r * 3, b[1] + dy - r * 3, b[2] + dx + r * 3, b[3] + dy + r * 3)
        z, X, Y = self.zona(g, 0)
        self.pon(z, rgb(color), blur(lim(0.5 - f(X - dx, Y - dy) * E), r) * op)

    def contacto(self, f, dentro, r=1.2, op=0.6, dx=0.6, dy=1.6):
        """Sombra corta de una pieza sobre otra."""
        g = (f.b[0] - r * 3, f.b[1] - r * 3, f.b[2] + r * 3 + dx, f.b[3] + r * 3 + dy)
        z, X, Y = self.zona(g, 0)
        m = blur(lim(0.5 - f(X - dx, Y - dy) * E), r) * op
        if dentro is not None:
            m = m * lim(0.5 - dentro(X, Y) * E)
        self.pon(z, (0, 0, 0), m)

    def solido(self, f, color, bisel=3, metal=0.0, rugoso=0.35, barniz=0.0, relieve=None, hunde=False, perfil=1.0, tinte=None, op=1.0, luz=1.0, canto=0.5):
        """Una pieza con volumen. color: rgb o función (X,Y). relieve: función (X,Y,forma del arreglo) -> altura en unidades."""
        z, X, Y = self.zona(f.b, 2)
        d = -f(X, Y)
        m = lim(0.5 + d * E) * op
        t = lim(d / bisel)
        h = bisel * perfil * np.sqrt(np.maximum(0, 1 - (1 - t) ** 2))
        if hunde:
            h = -h
        if relieve is not None:
            h = h + relieve(X, Y) * ss(0, bisel * 0.8, d)
        h = blur(h, 0.22)
        gy, gx = np.gradient(h, 1 / E)
        n = 1 / np.sqrt(gx * gx + gy * gy + 1)
        nx, ny, nz = (-gx * n, -gy * n, n)
        al = np.broadcast_to(color(X, Y) if callable(color) else rgb(color), X.shape + (3,)).astype(float)
        dif = lim(nx * KEY[0] + ny * KEY[1] + nz * KEY[2])
        Rx, Ry = (2 * nz * nx, 2 * nz * ny)
        alto = (Y - f.b[1]) / max(1, f.b[3] - f.b[1])
        Rx = Rx + 0.22 * ((X - f.b[0]) / max(1, f.b[2] - f.b[0]) - 0.5)
        Ry = Ry + 0.34 * (alto - 0.5)
        env = estudio(Rx, Ry, rugoso)
        fres = 0.05 + 0.95 * (1 - nz) ** 4
        mate = al * (0.34 + 0.86 * dif)[..., None]
        met = al * (0.12 + 1.35 * env)[..., None] * (0.75 + 0.35 * dif)[..., None]
        c = mate * (1 - metal) + met * metal
        H = norm(KEY + np.array((0, 0, 1.0)))
        esp = lim(nx * H[0] + ny * H[1] + nz * H[2]) ** (6 + 240 * (1 - rugoso) ** 3)
        c = c + (esp * (0.1 + 0.5 * metal) * (1 - rugoso * 0.7))[..., None]
        if barniz:
            c = c + (barniz * (env * (0.05 + fres * 0.8) + 0.75 * lim(nx * H[0] + ny * H[1] + nz * H[2]) ** 160))[..., None]
        c = c + (canto * 0.25 * ss(0.55, 0.0, d) * lim(-ny - nx * 0.5) * (1 - metal * 0.3))[..., None]
        c = c * (1 - 0.28 * ss(0.0, 1.0, lim(ny + nx * 0.35)) * (1 - metal * 0.4))[..., None]
        if tinte is not None:
            c = c * rgb(tinte)
        self.pon(z, c * luz, m)

    def hueco(self, f, color, hondo=2.0, op=1.0, labio=0.35):
        """Una parte hundida: sombra adentro arriba a la izquierda y un labio de luz abajo."""
        z, X, Y = self.zona(f.b, 3)
        d = f(X, Y)
        m = lim(0.5 - d * E)
        self.pon(z, (1, 1, 1), ss(1.1, 0.1, d) * ss(-0.3, 0.1, d) * lim((Y - (f.b[1] + f.b[3]) / 2) / ((f.b[3] - f.b[1]) / 2) + 0.1) * labio)
        self.pon(z, (0, 0, 0), ss(1.2, 0.0, d) * ss(-0.3, 0.1, d) * lim(-(Y - (f.b[1] + f.b[3]) / 2) / ((f.b[3] - f.b[1]) / 2) + 0.1) * 0.55)
        c = np.broadcast_to(color(X, Y) if callable(color) else rgb(color), X.shape + (3,)).astype(float)
        self.pon(z, c, m * op)
        som = blur(lim(0.5 + f(X - hondo * 0.4, Y - hondo) * E), hondo * 0.7)
        self.pon(z, (0, 0, 0), m * som * 0.75)

    def cristal(self, f, color=(120, 170, 255), op=0.16, filo=0.55, bisel=4.0, luz_abajo=0.35, reflejo=0.16, tinte_filo=None):
        """Vidrio grueso: casi transparente al centro, denso y brillante en el canto."""
        z, X, Y = self.zona(f.b, 2)
        d = -f(X, Y)
        m = lim(0.5 + d * E)
        co = rgb(color)
        cf = rgb(color if tinte_filo is None else tinte_filo)
        t = lim(d / bisel)
        h = bisel * np.sqrt(np.maximum(0, 1 - (1 - t) ** 2))
        gy, gx = np.gradient(blur(h, 0.2), 1 / E)
        n = 1 / np.sqrt(gx * gx + gy * gy + 1)
        nx, ny, nz = (-gx * n, -gy * n, n)
        self.pon(z, co, m * op)
        self.pon(z, (0, 0, 0), m * ss(bisel * 1.5, 0, d) * 0.16)
        fres = (1 - nz) ** 2.2
        env = estudio(2 * nz * nx, 2 * nz * ny, 0.08)
        self.suma(z, (1, 1, 1), m * fres * env * filo)
        self.suma(z, cf, m * fres * filo * (0.35 + 0.6 * lim(ny * 0.8 + nx * 0.6)))
        v = (Y - f.b[1]) / max(1, f.b[3] - f.b[1])
        self.suma(z, cf, m * ss(0.45, 1.05, v) * ss(0, bisel * 1.6, d) * luz_abajo * 0.5)
        u = X - f.b[0] + (Y - f.b[1]) * 0.55
        w = f.b[2] - f.b[0]
        self.suma(z, (1, 1, 1), m * ss(bisel * 0.6, bisel * 1.2, d) * reflejo * (ss(w * 0.3, w * 0.36, u) * ss(w * 0.86, w * 0.8, u) + 0.6 * ss(w * 0.93, w * 0.97, u) * ss(w * 1.08, w * 1.04, u)) * (1 - 0.7 * v))
        self.suma(z, (1, 1, 1), m * ss(0.15, 0.45, d) * ss(1.0, 0.5, d) * lim(-ny - 0.6 * nx) * 0.55 * filo)

    def brillo(self, x, y, rx, ry, color, op=0.6, dentro=None):
        z, X, Y = self.zona((x - rx * 2.6, y - ry * 2.6, x + rx * 2.6, y + ry * 2.6), 0)
        m = np.exp(-((X - x) / rx) ** 2 - ((Y - y) / ry) ** 2) * op
        if dentro is not None:
            m = m * lim(0.5 - dentro(X, Y) * E)
        self.suma(z, rgb(color), m)

    def neon(self, f, color, op=1.0, halo=3.0, nucleo=(255, 255, 255), dentro=None):
        g = halo * 3
        z, X, Y = self.zona(f.b, g)
        d = f(X, Y)
        m = lim(0.5 - d * E)
        q = 1
        if dentro is not None:
            q = lim(0.5 - dentro(X, Y) * E)
        self.suma(z, rgb(color), np.exp(-np.maximum(d, 0) / halo * 1.6) * 0.55 * ss(g, g * 0.4, d) * op * q)
        self.pon(z, rgb(nucleo) * 0.75 + rgb(color) * 0.35, m * op * q)

    def graba(self, f, op=0.6, dentro=None, luz=0.4):
        """Una línea tallada: sombra y, tantito abajo, luz."""
        z, X, Y = self.zona(f.b, 2)
        q = 1 if dentro is None else lim(0.5 - dentro(X, Y) * E)
        self.pon(z, (1, 1, 1), lim(0.5 - f(X - 0.35, Y - 0.45) * E) * luz * q)
        self.pon(z, (0, 0, 0), lim(0.5 - f(X, Y) * E) * op * q)


def rgb(c):
    c = np.asarray(c, float)
    return c / 255 if c.max() > 1.01 else c


def tono(c):
    """Las luces muy fuertes se redondean en vez de quemarse."""
    return np.where(c < 0.8, c, 0.8 + 0.2 * (1 - np.exp(-(np.maximum(c, 0.8) - 0.8) / 0.2)))


def dos(a, b, y0, y1):
    a, b = (rgb(a), rgb(b))
    return lambda X, Y: a + (b - a) * ss(y0, y1, Y)[..., None]


def mancha(a, b, celda, semilla=0, oct=5, sx=1.0, sy=1.0, c0=0.3, c1=0.7):
    a, b = (rgb(a), rgb(b))
    return lambda X, Y: a + (b - a) * ss(c0, c1, ruido(*X.shape, celda, oct, semilla, sx, sy))[..., None]
