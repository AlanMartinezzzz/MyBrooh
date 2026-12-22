"""Revisa a Brooh en el costado izquierdo y derecho sin abrir ventanas ni tocar tu ~/.brooh:  python prueba_costado.py
Si le das una carpeta, ahí guarda fotos de las 6 apariencias:  python prueba_costado.py C:/fotos"""
import itertools
import json
import os
import sys
import tempfile
import time
from pathlib import Path

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
fotos = sys.argv[1] if len(sys.argv) > 1 else None
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts")
(casa / ".brooh").mkdir()
(casa / ".brooh" / "config.json").write_text(json.dumps({"intro": False, "recorrido_visto": True, "musica": False,
                                                        "hoy": False, "rendimiento": False}))
from main import *
import despertar
import ventana_brooh

app = QApplication(sys.argv)
cargar_fuentes()
aplicar_tema(estilo="estandar")
b = Brooh()
b.show()
ventana_brooh.ventana_en_pantalla_completa = lambda: None      # si tú ves un video, aquí no cuenta


def lugar(nombre, area=QRect(0, 0, 1536, 824), altura=None):
    b.config.update(lugar=nombre, altura_lado=altura)
    b.area_lado = lambda: area
    b.aplicar_posicion()


def borde(lado):
    return 0 if lado == "izquierda" else ANCHO_LADO


# ---------- Tarea 1: lugar y posición de la ventana ----------
arriba_antes = (b.x(), b.height())
lugar("izquierda", QRect(48, 0, 1488, 824))                     # la barra de tareas a la izquierda
assert b.lugar() == "izquierda" and b.al_lado()
assert b.x() == 48 and (b.width(), b.height()) == (ANCHO_LADO, ALTO_LADO), (b.x(), b.size())
assert abs(b.y() + b.rect_pastilla().center().y() - 412) <= 1, b.y()
lugar("derecha", QRect(0, 0, 1488, 824))
assert b.x() + ANCHO_LADO == 1488, b.x()
for altura in (10, 5000):                                        # nunca fuera del área, y en una pantalla baja la ventana se achica
    lugar("izquierda", QRect(0, 0, 1536, 720), altura)
    assert b.y() == 0 and b.height() == 720, (altura, b.y(), b.height())
    assert QRectF(b.rect()).contains(b.rect_pastilla()), altura
b.config.update(mover_libre=True, posicion=[300, 300])           # el costado manda sobre «Mover libremente»
lugar("izquierda")
assert b.x() == 0
b.config.update(mover_libre=False, posicion=None, lugar="cualquier cosa")
assert b.lugar() == "arriba" and not b.al_lado()
lugar("arriba")
assert (b.width(), b.height()) == (VENTANA_ANCHO, VENTANA_ALTO) and (b.x(), b.height()) == arriba_antes
print("Costado, lugar: bien", flush=True)

# ---------- Tarea 2: Brooh dormido en el costado ----------
from PySide6.QtGui import QCursor


def paso_con_mouse(punto):
    ventana_brooh.QCursor.pos = staticmethod(lambda: punto)
    b.paso_de_animacion()


def dormir():
    b.abierto, b.apertura, b.velocidad_apertura, b.ms_para_dormir, b.ms_mantener_abierto = False, 0.0, 0.0, 0, 0
    b.burbuja = None


for estilo, _ in ESTILOS:
    aplicar_tema(estilo=estilo)
    b.config["estilo"] = estilo
    b.usar_tema()
    for lado in ("izquierda", "derecha"):
        lugar(lado)
        dormir()
        pastilla = b.rect_pastilla()
        assert QRectF(b.rect()).contains(pastilla), (estilo, lado, pastilla)
        orilla = pastilla.left() if lado == "izquierda" else pastilla.right()
        assert abs(orilla - borde(lado)) <= 0.5, (estilo, lado, orilla)
        b.actualizar_mascara()
        assert b.mask().contains(pastilla.center().toPoint()), (estilo, lado)
        imagen = b.grab().toImage()
        assert any(imagen.pixelColor(int(pastilla.center().x()) + dx, int(pastilla.center().y()) + dy).alpha() > 0
                   for dx in (-8, 0, 8) for dy in (-20, 0, 20)), (estilo, lado, "no se pintó")
        if fotos:
            imagen.save(f"{fotos}/costado_{lado}_{estilo}.png")
        adentro = (pastilla.width() / 2 + 30) * (1 if lado == "izquierda" else -1)   # 30 px hacia el centro de la pantalla
        lejos = b.mapToGlobal(pastilla.center().toPoint() + QPoint(int(adentro), 0))
        paso_con_mouse(lejos)
        assert not b.abierto, (estilo, lado, "despertó lejos")
        paso_con_mouse(b.mapToGlobal(pastilla.center().toPoint()))
        assert b.abierto, (estilo, lado, "no despertó")
        dormir()
paso_con_mouse(QPoint(-5000, -5000))
lugar("izquierda")
dormir()
print("Costado, dormido: bien", flush=True)

# ---------- Tarea 3: el riel de islas, parado y sin encimarse ----------
aplicar_tema(estilo="estandar")
b.config["estilo"] = "estandar"
b.usar_tema()
ISLAS = ("musica", "hoy", "rend", "enf")
ABIERTA = {"musica": ("isla_musica_abierta", "extension"), "hoy": ("hoy_abierta", "ext_hoy"),
           "rend": ("rend_abierta", "ext_rend"), "enf": ("enf_abierta", "ext_enf")}


def abrir(nombre):
    for isla, (bandera, cuanto) in ABIERTA.items():
        setattr(b, bandera, isla == nombre)
        setattr(b, cuanto, 1.0 if isla == nombre else 0.0)


def sueltos(cajas, que):
    """Todo dentro de la ventana y nada encima de otra cosa."""
    for i, (nombre, caja) in enumerate(cajas):
        assert QRectF(b.rect()).contains(caja), (que, nombre, caja, b.height())
        for otro, otra in cajas[i + 1:]:
            assert not caja.intersects(otra), (que, nombre, otro, caja, otra)


b.mini = b.vis_hoy = b.vis_rend = b.vis_enf = 1.0
b.rapidos = 1.0
for lado, alto, donde, enfoque in itertools.product(("izquierda", "derecha"), (672, 720, 816, 1040), (0.0, 0.5, 1.0), ("izquierda", "derecha")):
    b.config["lado_enfoque"] = enfoque
    lugar(lado, QRect(0, 0, 1536, alto), max(1, alto * donde))
    for vistas in itertools.product(VISTAS_ISLA, repeat=4):
        b.config["vista_islas"] = dict(zip(ISLAS, vistas))
        for abierta in (None,) + (ISLAS if len(set(vistas)) == 1 else ()):
            abrir(abierta)
            b.anchos_vistos.clear(); b.altos_vistos.clear()
            cajas = list(b.riel().items()) + list(b.zonas_rapidos().items())
            que = (lado, alto, donde, enfoque, vistas, abierta)
            sueltos(cajas, que)
            for b.isla_vista in ISLAS:                             # el selector, junto a cualquiera de ellas
                if b.barra_vista_visible():
                    caja = b.rect_barra_vista()
                    assert caja.height() > caja.width(), que
                    sueltos(cajas + [("selector " + b.isla_vista, caja)], que)
abrir(None)
b.rapidos, b.isla_vista = 0.0, None
b.config["lado_enfoque"] = "izquierda"

for lado in ("izquierda", "derecha"):                               # las tres vistas de verdad, con un clic en el selector
    lugar(lado)
    dormir()
    b.vis_rend = b.vis_enf = 0.0
    for nombre in ("musica", "hoy"):
        altos = []
        for i, vista in enumerate(VISTAS_ISLA):
            b.isla_vista = nombre
            b.cambiar_vista(nombre, nivel=i)
            b.anchos_vistos.clear(); b.altos_vistos.clear()
            assert b.config["vista_islas"][nombre] == vista == b.vista(nombre), (lado, nombre, vista)
            zona = b.zonas_barra_vista()[f"vis_{nombre}_{i}"]
            assert b.zona_en(zona.center().toPoint()) == f"vis_{nombre}_{i}", (lado, nombre, vista)
            isla = b.riel()[nombre]
            assert isla.height() >= isla.width() and isla.width() <= 64, (lado, nombre, vista, isla)      # crece a lo alto
            assert isla.height() > isla.width() * 1.5 or vista == "poco", (lado, nombre, vista, isla)
            assert abs((isla.left() if lado == "izquierda" else isla.right()) - borde(lado)) <= 4.5, (lado, nombre, isla)
            altos.append(isla.height())
        assert altos[0] < altos[1] < altos[2], (lado, nombre, altos)
    b.isla_vista = None
    assert b.zona_en(b.riel()["hoy"].center().toPoint()) == "hoy_abrir", lado
    b.vis_rend = b.vis_enf = 1.0
    if fotos:
        b.oculto = 0
        b.grab().save(f"{fotos}/columna_{lado}.png")

lugar("izquierda", QRect(0, 0, 1536, 672))                          # si no caben todas, manda la última que cambiaste
b.config["vista_islas"] = {n: "mucho" for n in ISLAS}
for nombre in ISLAS:
    b.cambiar_vista(nombre, nivel=2)
    assert b.vista(nombre) == "mucho", nombre
lugar("arriba")
assert all(b.vista(n) == "mucho" for n in ISLAS)                   # arriba, tal como las elegiste
b.config["vista_islas"], b.ultima_vista = {}, None
b.mini = b.vis_hoy = b.vis_rend = b.vis_enf = 0.0
b.config.update(hoy=True, rendimiento=True)
for lado in ("izquierda", "derecha"):                            # guardadas: rayitas paradas en la orilla
    lugar(lado)
    rayitas = [caja for _, caja in b.rects_rayitas()]
    assert len(rayitas) == 2 and all(r.height() > r.width() and QRectF(b.rect()).contains(r) for r in rayitas), (lado, rayitas)
    assert QRectF(b.zona_islas()).contains(rayitas[0]), lado
b.config.update(hoy=False, rendimiento=False)
print("Costado, islas: bien", flush=True)

# ---------- Tarea 4: despertar desde la orilla, con la pantalla parada ----------
for lado, altura in itertools.product(("izquierda", "derecha"), (1, 412, 5000)):
    lugar(lado, altura=altura)
    for apertura in (0.3, 1.0):
        b.apertura = apertura
        r = b.rect_visible()
        orilla = r.left() if lado == "izquierda" else r.right() + 1
        assert abs(orilla - b.x() - borde(lado)) <= 1, (lado, apertura, orilla)
        assert abs(r.width() - DESPIERTO_LADO[0] * suave(apertura)) <= 1, (lado, apertura, r)     # sale como cajón, sin achicarse
        assert r.height() == DESPIERTO_LADO[1] > DESPIERTO_LADO[0], (lado, apertura, r)
        assert b.geometry().contains(r) and r.contains(b.mapToGlobal(b.rect_pastilla().center().toPoint())) or apertura < 1, (lado, altura, r)

b.enfoque["temas"] = {n: {"nombre": n, "ultima": hoy_iso(), "ultimos_min": 25} for n in ("Matemática", "Inglés", "Historia", "Física")}
b.copiados = [{"tipo": "texto", "texto": "Hola", "hora": 0.0}] * 9
ENTERAS = ("_cerrar", "co_abrir")                                   # lo de adentro va encima de estas a propósito
for lado, (pantalla, extra) in itertools.product(("izquierda", "derecha"), (
        ("inicio", {}), ("inicio", {"panel_musica": 1.0}), ("inicio", {"panel_tablero": 1.0}), ("pdf", {}), ("captura", {}),
        ("captura", {"ver_historial": True}), ("enfoque", {}), ("enfoque_fin", {}), ("islas", {}), ("correo", {}), ("respirar", {}))):
    lugar(lado)
    b.abierto, b.apertura, b.pantalla, b.pantalla_vista = True, 1.0, pantalla, pantalla
    b.panel_musica = b.panel_tablero = 0.0
    b.ver_historial, b.desde_copiado = False, 0
    b.cierre_enfoque = {"nombre": "Matemática", "minutos": 25, "clave": "m"}
    b.respirar_desde = time.monotonic()
    for nombre, valor in extra.items():
        setattr(b, nombre, valor)
    zonas = b.zonas()
    if extra.get("panel_musica"):
        zonas.update({n: r for n, r in b.zonas_musica().items() if not n.endswith("_cerrar")})
    if extra.get("panel_tablero"):
        zonas.update(b.zonas_tablero())
    caja, que = b.rect_despierto(), (lado, pantalla, extra)
    ys = [zonas[z].center().y() for z, *_ in BARRA]
    assert ys == sorted(ys) and len({round(zonas[z].center().x(), 1) for z, *_ in BARRA}) == 1, que       # la barra, parada
    cajas = [(n, r) for n, r in zonas.items() if not any(e in n for e in ENTERAS)]
    for i, (n, r) in enumerate(cajas):
        assert caja.contains(r), (que, n, r, caja)
        for m, otra in cajas[i + 1:]:
            assert not r.adjusted(1, 1, -1, -1).intersects(otra.adjusted(1, 1, -1, -1)), (que, n, m, r, otra)
    assert not b.grab().isNull()
    b.actualizar_mascara()
    assert b.mask().contains(caja.center().toPoint()) and not b.piezas_islas(), que       # las islas se guardan mientras está despierto
b.pantalla = b.pantalla_vista = "inicio"
b.panel_musica = b.panel_tablero = 0.0
dormir()
lugar("arriba")
for apertura in (0.3, 1.0):                                       # arriba: igual que siempre
    b.apertura = apertura
    ancho, alto = map(int, despertar.medida(apertura))
    assert (ancho, alto) == (PANTALLA_ANCHO, PANTALLA_ALTO) or apertura < 1
    assert b.rect_visible() == QRect(b.x() + (VENTANA_ANCHO - ancho) // 2, b.y(), ancho, alto)
if fotos:
    for estilo, lado in (("original", "derecha"), ("ruinas", "izquierda")):
        aplicar_tema(estilo=estilo)
        b.config["estilo"] = estilo
        b.usar_tema()
        lugar(lado)
        b.abierto, b.apertura, b.oculto = True, 1.0, 0
        b.grab().save(f"{fotos}/despierto_{lado}_{estilo}.png")
    dormir()
    aplicar_tema(estilo="estandar")
    b.config["estilo"] = "estandar"
    b.usar_tema()
b.apertura = 0.0
print("Costado, despertar: bien", flush=True)

# ---------- Tarea 5: enrollado, burbuja, pista, rápidos y correo ----------
ventana = lambda: QRectF(b.rect())


def junto(caja, lado, pastilla):
    """Al lado de la pastilla, hacia el centro de la pantalla, a 16 px o menos."""
    if lado == "izquierda":
        return 0 <= caja.left() - pastilla.right() <= 16
    return 0 <= pastilla.left() - caja.right() <= 16
for lado in ("izquierda", "derecha"):
    lugar(lado)
    dormir()
    pastilla = b.rect_pastilla()
    b.rapidos = 1.0
    for zona, caja in b.zonas_rapidos().items():
        assert ventana().contains(caja) and junto(caja, lado, pastilla), (lado, zona, caja)
    b.rapidos = 0.0
    b.decir("Hola, aquí estoy", segundos=3, importante=True)
    burbuja = b.rect_burbuja()
    assert ventana().contains(burbuja) and junto(burbuja, lado, pastilla), (lado, burbuja)
    b.burbuja = None
    b.config["pista_despertar"] = True
    pista = b.rect_pista()
    assert ventana().contains(pista) and junto(pista, lado, pastilla), (lado, pista)    # a su lado, con la flecha hacia él
    b.config["pista_despertar"] = False
    b.correo.escena = {"desde": time.monotonic()}
    aviso = b.correo.rect_aviso()
    assert ventana().contains(aviso) and junto(aviso, lado, pastilla), (lado, aviso)
    b.correo.escena = None
    b.config.update(enrollado=True, islas_sueltas=["musica"])     # enrollado: la cejita en la orilla
    b.enrollado_k = 1.0
    ceja = b.rect_ceja()
    assert (ceja.width(), ceja.height()) == (22, 52), (lado, ceja)
    assert abs((ceja.left() if lado == "izquierda" else ceja.right()) - borde(lado)) <= 0.5, (lado, ceja)
    assert b.zona_en(ceja.center().toPoint()) == "r_mostrar", lado
    b.mini = 1.0
    musica = b.rect_isla_dormido()
    assert b.zona_en(musica.center().toPoint()) is not None, (lado, "la isla suelta no tiene clic")
    b.actualizar_mascara()
    assert b.mask().contains(ceja.center().toPoint()) and b.mask().contains(musica.center().toPoint()), lado
    b.config.update(enrollado=False, islas_sueltas=[])
    b.enrollado_k, b.mini = 0.0, 0.0
b.musica_sonando = lambda: True                                    # con música: sin alitas en los costados
for _ in range(30):
    paso_con_mouse(QPoint(-5000, -5000))
assert b.alas < 0.01, b.alas
del b.musica_sonando
print("Costado, enrollado y avisos: bien", flush=True)

# ---------- Tarea 6: arrastrar la altura ----------
from PySide6.QtGui import QMouseEvent
from PySide6.QtCore import QEvent


def mouse(tipo, local, botones):
    return QMouseEvent(tipo, QPointF(local), QPointF(b.mapToGlobal(local)), Qt.LeftButton, botones, Qt.NoModifier)


for lado in ("izquierda", "derecha"):
    lugar(lado)
    dormir()
    b.config["mover_libre"] = False                               # en un costado se arrastra siempre
    altura = lambda: b.y() + b.rect_pastilla().center().y()        # a qué altura de la pantalla está Brooh
    x0, antes = b.x(), altura()

    def arrastrar(cuanto):
        centro = b.rect_pastilla().center().toPoint()
        b.mousePressEvent(mouse(QEvent.MouseButtonPress, centro, Qt.LeftButton))
        final = b.mapToGlobal(centro) + QPoint(30, cuanto)
        b.mouseMoveEvent(mouse(QEvent.MouseMove, centro + QPoint(30, cuanto), Qt.LeftButton))
        b.mouseReleaseEvent(mouse(QEvent.MouseButtonRelease, b.mapFromGlobal(final), Qt.NoButton))

    arrastrar(120)
    assert b.x() == x0 and abs(altura() - antes - 120) <= 1, (lado, altura(), antes)
    guardada = altura()
    assert abs(b.config["altura_lado"] - guardada) <= 1, (lado, b.config["altura_lado"], guardada)
    b.aplicar_posicion()
    assert abs(altura() - guardada) <= 1, lado                    # la altura guardada vuelve al mismo lugar
    arrastrar(3000)
    abajo = b.y() + b.rect_pastilla().bottom()
    assert 814 <= abajo <= 824, (lado, abajo)                     # hasta la orilla de abajo, no más
    dormir()
print("Costado, arrastrar: bien", flush=True)

# Despertar: en ningún momento se queda sin ojos, y al terminar están donde los dibuja su pantalla
b.abierto, b.mini, b.vis_hoy, b.vis_rend, b.oculto = True, 0.0, 0.0, 0.0, 0.0
for estilo, _ in ESTILOS:
    aplicar_tema(estilo=estilo)
    b.config["estilo"] = estilo
    b.usar_tema()
    for lado in ("arriba", "izquierda"):
        lugar(lado)
        for apertura in (0.0, 0.05, 0.12, 0.3, 0.6, 0.98, 0.99, 1.0):
            b.apertura = apertura
            b.actualizar_mascara()
            b.setMask(QRegion(b.rect()))
            fotos_ojos = []
            for b.ojos_k in (1.0, 0.0):
                fotos_ojos.append(b.grab().toImage())
            assert fotos_ojos[0] != fotos_ojos[1], (estilo, lado, apertura, "se quedó sin ojos")
b.ojos_k, b.apertura, b.abierto = 1.0, 0.0, False
print("Costado, ojos que viajan: bien", flush=True)

# La lucecita de abajo: cada apariencia tiene la suya, centrada en su orilla, y con la música alumbra más
import materiales


def luz(estilo, ancho, alto, fuerza):
    aplicar_tema(estilo=estilo)
    im = QImage(ancho + 40, alto + 40, QImage.Format_ARGB32_Premultiplied)
    im.fill(QColor(20, 20, 24))
    p = QPainter(im)
    p.setRenderHint(QPainter.Antialiasing)
    materiales.luz_de_abajo(p, QRectF(20, 20, ancho, alto), min(ancho, alto, 60) / 2, fuerza)
    p.end()
    return im


for ancho, alto in ((200, 32), (46, 46), (52, 17), (360, 155)):
    vistas = []
    for estilo, _ in ESTILOS:
        brillos = []
        for fuerza in (0.3, 1.0):
            im = luz(estilo, ancho, alto, fuerza)
            brillos.append(sum(im.pixelColor(x, y).lightness() for x in range(20, 20 + ancho) for y in range(alto + 10, alto + 26)))
            assert im.pixelColor(22, 22) == QColor(20, 20, 24), (estilo, ancho, "alumbra donde no debe")
        assert brillos[1] > brillos[0] > 21 * ancho * 16, (estilo, ancho, brillos)
        assert all(im != otra for otra in vistas), (estilo, "tiene la luz de otra apariencia")
        vistas.append(im)
print("Costado, la luz de cada apariencia: bien", flush=True)

print("Costado: bien", flush=True)
os._exit(0)
