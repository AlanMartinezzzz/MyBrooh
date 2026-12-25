"""Revisa a Brooh en el costado izquierdo y derecho sin abrir ventanas ni tocar tu ~/.brooh:  python prueba_costado.py
Si le das una carpeta, ahí guarda fotos de las 6 apariencias:  python prueba_costado.py C:/fotos"""
import itertools
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
fotos = sys.argv[1] if len(sys.argv) > 1 else None
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts")
(casa / ".brooh").mkdir()
(casa / ".brooh" / "config.json").write_text(json.dumps({"intro": False, "recorrido_visto": True, "musica": False,
                                                        "hoy": False, "rendimiento": False}))
from main import *
from PySide6.QtCore import QEvent
from PySide6.QtGui import QMouseEvent
import despertar
import ventana_brooh
import temas
import piezas_lado
from piezas_lado import PASOS_OJOS, SUELTO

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


def mouse(tipo, local, botones):
    return QMouseEvent(tipo, QPointF(local), QPointF(b.mapToGlobal(local)), Qt.LeftButton, botones, Qt.NoModifier)


def dormir():
    b.abierto, b.apertura, b.ms_para_dormir, b.ms_mantener_abierto = False, 0.0, 0, 0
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


ventana_adentro = lambda caja: QRectF(b.rect()).contains(caja)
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
            cuerpo = b.rect_pieza_lado()                             # va dentro del cuerpo, que es delgado y toca la orilla
            assert cuerpo.contains(isla) and cuerpo.width() <= 100, (lado, nombre, isla, cuerpo)
            assert abs((cuerpo.left() if lado == "izquierda" else cuerpo.right()) - borde(lado)) <= 0.5, (lado, cuerpo)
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

# Un solo cuerpo, en las seis apariencias: sus tramos van seguidos, cabe en la pantalla y se cierra al guardar las islas
b.mini = b.vis_hoy = b.vis_rend = b.vis_enf = 1.0
for estilo, _ in ESTILOS:
    aplicar_tema(estilo=estilo)
    for lado, vista, abierta in itertools.product(("izquierda", "derecha"), VISTAS_ISLA, (None,) + ISLAS):
        lugar(lado, QRect(0, 0, 1536, 672))
        b.config["vista_islas"] = {n: vista for n in ISLAS}
        abrir(abierta)
        b.anchos_vistos.clear(); b.altos_vistos.clear()
        que = (estilo, lado, vista, abierta)
        ancho, remates, tramos = b.acomodo_lado()
        assert all(abs(t.b - otro.a) < 0.01 for t, otro in zip(tramos, tramos[1:])), que
        assert ventana_adentro(b.rect_pieza_lado()), (que, b.rect_pieza_lado())
        sueltos(list(b.riel().items()), que)
        b.actualizar_mascara()
        assert all(b.mask().contains(caja.center().toPoint()) for caja in b.riel().values()), que
        if vista == "normal":
            assert not b.grab().isNull(), que
    abrir(None)
    solo = b.rect_pieza_lado().height()
    b.guardado = 1.0
    assert b.rect_pieza_lado().height() < solo / 2 and QRectF(b.zona_islas()).height() > solo * 0.7, estilo      # pero su zona no cambia
    b.guardado, b.enrollado_k = 0.0, 1.0
    b.config.update(enrollado=True, islas_sueltas=["musica", "hoy"])                    # sueltas: sin tocar la cejita
    for t in b.acomodo_lado()[2]:
        if t.nombre in ("musica", "hoy"):
            fuera = SUELTO[temas.MATERIAL_ACTUAL]
            assert not b.en_su_lado(QRectF(0, t.a - fuera, 70, t.b - t.a + 2 * fuera)).intersects(b.rect_ceja()), (estilo, t)
    b.enrollado_k = 0.0
    b.config.update(enrollado=False, islas_sueltas=[])
assert len(piezas_lado._PIEZAS) > 50 and not [n for n, imagen in piezas_lado._PIEZAS.items() if imagen.isNull()]      # no falta ninguna pieza
aplicar_tema(estilo="estandar")
b.config["vista_islas"] = {}
lugar("derecha")                                                    # el control remoto: sus dos botones suben y bajan el volumen
with patch.object(b, "cambiar_volumen") as volumen:
    for zona, cuanto in (("mus_vol_mas", 0.06), ("mus_vol_menos", -0.06)):
        punto = b.zonas_isla_lado("rend")[zona].center().toPoint()
        assert b.zona_en(punto) == zona, (zona, b.zona_en(punto))
        b.mousePressEvent(mouse(QEvent.MouseButtonPress, punto, Qt.LeftButton))
        b.mouseReleaseEvent(mouse(QEvent.MouseButtonRelease, punto, Qt.NoButton))
        assert volumen.call_args and volumen.call_args.args == (cuanto,), (zona, volumen.call_args)
b.mini = b.vis_hoy = b.vis_rend = b.vis_enf = 0.0
print("Costado, un solo cuerpo: bien", flush=True)

# ---------- Tarea 4: despertar desde la orilla, con la pantalla parada ----------
for lado, altura in itertools.product(("izquierda", "derecha"), (1, 412, 5000)):
    lugar(lado, altura=altura)
    for apertura in (0.3, 1.0):
        b.apertura = apertura
        r = b.rect_visible()
        orilla = r.left() if lado == "izquierda" else r.right() + 1
        assert abs(orilla - b.x() - borde(lado)) <= 1, (lado, apertura, orilla)
        assert abs(r.width() - b.cajon()) <= 1 and (r.width() == DESPIERTO_LADO[0] if apertura == 1 else 0 < r.width() < DESPIERTO_LADO[0]), (lado, apertura, r)     # sale de la orilla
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
    ancho, alto = (int(max(v)) for v in zip(despertar.medida(apertura), despertar.DORMIDO))      # nunca menos que dormido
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
    abajo = b.y() + b.rect_pieza_lado().bottom()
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

# La luz de las islas: se mueve en todas las medidas
import luces


def luz_isla(estilo, ancho, alto, tiempo, golpe=0.0):
    aplicar_tema(estilo=estilo)
    im = QImage(ancho + 40, alto + 40, QImage.Format_ARGB32_Premultiplied)
    im.fill(QColor(20, 20, 24))
    p = QPainter(im)
    p.setRenderHint(QPainter.Antialiasing)
    luces.pintar_luz_viva(p, QRectF(20, 20, ancho, alto), min(ancho, alto, 60) / 2, tiempo, golpe)
    p.end()
    return im


for estilo, _ in ESTILOS:
    for ancho, alto in ((200, 32), (46, 100), (52, 17), (360, 155), (24, 12)):
        fotos = [luz_isla(estilo, ancho, alto, t) for t in (10.0, 10.7, 11.9)]
        assert len({bytes(f.constBits()) for f in fotos}) == 3, (estilo, ancho, "no se mueve")
        assert luz_isla(estilo, ancho, alto, 10.0, 1.0) != fotos[0], (estilo, ancho, "no siente la música")
        assert all(f.pixelColor(2, 2) == QColor(20, 20, 24) for f in fotos), (estilo, ancho, "alumbra donde no debe")
    vacia = luz_isla(estilo, 20, 8, 10.0)                  # apenas va saliendo: todavía sin luz
    assert vacia.pixelColor(30, 27) == QColor(20, 20, 24), estilo
print("Costado, la luz viva de las islas: bien", flush=True)

# La luz de tu mouse: enciende el borde que tienes cerca, no toca el centro (ahí va el texto) y lejos no hay nada
raton = QPoint()
ventana_brooh.QCursor.pos = staticmethod(lambda: b.mapToGlobal(raton))


def con_raton(x, y, dibujar):
    global raton
    raton = QPoint(x, y)
    im = QImage(400, 90, QImage.Format_ARGB32_Premultiplied)
    im.fill(QColor(20, 20, 24))
    p = QPainter(im)
    p.setRenderHint(QPainter.Antialiasing)
    dibujar(p)
    p.end()
    return im


caja = QRectF(20, 20, 360, 48)
for estilo, _ in ESTILOS:
    aplicar_tema(estilo=estilo)
    isla = lambda p: b.pintar_reflejo(p, materiales.forma_redondeada(caja, 24), caja)
    nada, cerca = con_raton(200, 400, isla), con_raton(330, 26, isla)
    assert nada == con_raton(200, 400, lambda p: None), (estilo, "brilla con el mouse lejos")
    borde, centro, otro = (cerca.pixelColor(x, y).lightness() for x, y in ((330, 20), (330, 44), (60, 20)))
    assert borde > 90 and centro < 60 and otro < 26, (estilo, borde, centro, otro)
    assert con_raton(70, 26, isla).pixelColor(70, 20).lightness() > 90, (estilo, "no sigue al mouse")
    assert cerca.pixelColor(330, 12) == QColor(20, 20, 24), (estilo, "se sale de la isla")
print("Costado, la luz de tu mouse: bien", flush=True)

# Arriba y despierto: sus ojos van en medio del espacio que les deja la música o el tablero
b.config["lugar"] = "arriba"
b.pantalla, b.golpe, b.bombo = "inicio", 0.0, 0.0
derecha = PANTALLA_X + PANTALLA_ANCHO
for estilo_musica, musica, tablero in (("ritmo", 1.0, 0.0), ("clasico", 1.0, 0.0), ("clasico", 0.0, 1.0)):
    b.config["estilo_musica"], b.panel_musica, b.panel_tablero = estilo_musica, musica, tablero
    desde, hasta = (PANTALLA_X + ventana_brooh.RAYA_MUSICA, derecha) if estilo_musica == "ritmo" else (PANTALLA_X, b.rect_panel_musica().left())
    assert abs(b.centro_ojos_inicio().x() - (desde + hasta) / 2) < 0.5, (estilo_musica, musica, "ojos corridos")

# Al despertar las islas se corren de píxel en píxel (así sirve lo guardado), y si un cuadro tarda, la animación no se atrasa
for i in range(101):
    b.apertura = i / 100
    corridas = (b.empuje_islas() + TRAPECIO_ARRIBA / 2 + 8) * ESCALA_ISLAS * b.devicePixelRatioF()
    assert abs(corridas - round(corridas)) < 1e-6, (i, corridas)
avances = []
for espera in (0.0, 0.036):
    b.apertura = 0.0
    b.ms_mantener_abierto, b.hora_paso_dado = 5000, time.perf_counter() - espera
    b.paso_de_animacion()
    avances.append(b.apertura)
assert avances[1] > 2.5 * avances[0] > 0, avances
print("Costado, ojos en medio y despertar a tiempo: bien", flush=True)

# Al salir, Brooh se despide en el centro del escritorio, no pegado a la orilla; y sus islas caben en su ventana mientras vuelan
for lado in ("izquierda", "derecha"):
    lugar(lado, app.primaryScreen().availableGeometry())
    b.apertura = 0.0
    with patch.object(b.actor, "empezar") as empezar, patch.object(b.actor, "_despedirse", side_effect=lambda piso, _: piso) as escena:
        b.actor.despedirse(None)
    piso, pantalla = escena.call_args[0][0], QRectF(app.primaryScreen().availableGeometry())
    assert abs(piso.x() - pantalla.center().x()) <= 1 and pantalla.adjusted(0, 200, 0, -200).contains(piso), (lado, piso)
    b.actor.ocupado = b.actor.fuera = b.actor.se_va = False
print("Costado, despedida: bien", flush=True)

# ---------- Llega con su maleta y arma su lugar pieza por pieza ----------
import actor
def escena(empieza):
    """Corre una escena del actor con un reloj de mentira. Devuelve lo que se vio en cada cuadro."""
    hora, vistos = [5000.0], []
    with patch.object(actor, "time", type("Reloj", (), {"monotonic": staticmethod(lambda: hora[0])})), patch.object(b.actor, "reloj"):
        empieza()
        while b.actor.escena is not None:
            hora[0] += 0.03
            b.actor.cuadro()
            if len(vistos) % 6 == 0:                             # solo se repinta su zona: si algo cae fuera, deja rastro
                foto = QImage(b.actor.size(), QImage.Format_ARGB32)
                foto.fill(0)
                b.actor.render(foto, QPoint(0, 0), QRegion(), QWidget.RenderFlag(0))
                rastro = QRegion(QBitmap.fromImage(foto.createAlphaMask(Qt.ThresholdDither))).subtracted(QRegion(b.actor.zona()))
                assert rastro.isEmpty(), (len(vistos), rastro.boundingRect(), b.actor.zona())
            brooh = next(t for t in b.acomodo_lado()[2] if t.nombre == "brooh") if b.al_lado() else None
            vistos.append((set(b.islas_fuera), brooh and brooh.a, set(b.actor.vuelan), b.actor.pos.x()))
            assert len(vistos) < 1500, "la escena no termina"
        b.actor.nubes = []
    return vistos
def en_casa():
    assert not b.islas_fuera and b.windowOpacity() == 1 and b.actor.maleta is None and not b.actor.ocupado and not b.actor.fuera and not b.actor.mudando
b.sesion, b.config["trato"], llego = None, None, []
def sonaron(vistos, sonar, guarda=False):
    """Cada cosa que sale de la maleta suena una nota más alta que la anterior; al guardarlas, al revés. Y el broche, una vez."""
    oidos = [llamada.args[0] for llamada in sonar.call_args_list if llamada.args[0] not in ("hola", "adios")]
    sonar.reset_mock()
    cosas = range(1, 1 + len({isla for v in vistos for isla in v[2]}))
    assert cosas and oidos == ([f"mete{i}" for i in reversed(cosas)] if guarda else ["abre", *(f"saca{i}" for i in cosas)]) + ["cierra"], oidos
with patch.object(b, "sonar") as sonar, patch.object(b, "saludo_del_dia", lambda: None):
    for lado in ("izquierda", "derecha"):
        lugar(lado, app.primaryScreen().availableGeometry())
        dormir()
        b.show()
        b.guardado = b.enrollado_k = b.oculto = b.mini = b.vis_iniciar = b.vis_enf = 0.0
        b.vis_hoy = b.vis_rend = 1.0
        for como in (lambda: b.actor.entrar(lambda: llego.append(lado)), b.actor.mudarse):
            vistos = escena(como)
            en_casa()
            sonaron(vistos, sonar)
            assert any("consola" in v[2] for v in vistos) and any("hoy" in v[2] for v in vistos), (lado, "no sacó sus cosas")
            alturas = {v[1] for v in vistos if v[1] is not None}
            assert len(alturas) == 1, (lado, "Brooh se movió mientras se armaba", alturas)
            puestas = [len(fuera) for fuera, *_ in vistos if "consola" not in fuera and fuera]
            assert puestas == sorted(puestas, reverse=True) and len(set(puestas)) > 1, (lado, "no fue pieza por pieza")
    assert len(llego) == 2
    # con la maleta a medias, sus tramos no ocupan lugar; y si cambias de lugar otra vez, empieza de nuevo sin perder nada
    b.llevar_islas(b.ISLAS)
    assert [t.nombre for t in b.acomodo_lado()[2] if t.peso > 0.01] == ["brooh"]
    with patch.object(actor, "time", type("Reloj", (), {"monotonic": staticmethod(time.monotonic)})), patch.object(b.actor, "reloj"):
        b.actor.mudarse()
        for _ in range(12):
            time.sleep(0.004)
            b.actor.cuadro()
    lugar("arriba")
    sonar.reset_mock()
    sonaron(escena(b.actor.mudarse), sonar)
    en_casa()
    for lado in ("arriba", "izquierda", "derecha"):              # lo cierras con su pantalla abierta: se duerme antes de guardar sus cosas
        lugar(lado, app.primaryScreen().availableGeometry())
        b.abierto, b.apertura, b.ms_mantener_abierto = True, 1.0, 5000
        def irse():
            b.actor.despedirse(lambda: llego.append("adiós"))
            cuadro = b.actor.cuadro
            def con_brooh():
                cuadro()
                b.hora_paso_dado = time.perf_counter() - 0.03
                b.paso_de_animacion()
                assert not b.actor.vuelan or b.apertura == 0, (lado, "guardó sus cosas con la pantalla abierta")
            b.actor.cuadro = con_brooh
        with patch.object(ventana_brooh, "ventana_en_pantalla_completa", lambda: None):      # si tú ves un video, aquí no cuenta
            sonaron(escena(irse), sonar, guarda=True)
        del b.actor.cuadro
        assert llego[-1] == "adiós" and b.actor.puerta is None and b.windowOpacity() < 0.05, (lado, "no se fue")
        llego.append(lado)
        b.actor.ocupado = b.actor.fuera = b.actor.se_va = False
        b.actor.maleta = None
        b.llevar_islas([])
        b.setWindowOpacity(1)
        dormir()
    lugar("arriba")
    b.vis_hoy = b.vis_rend = 1.0                                 # y con varias cosas que guardar
    vistos = escena(lambda: b.actor.despedirse(lambda: None))
    assert {"hoy", "rend", "consola"} <= {isla for v in vistos for isla in v[2]}
    sonaron(vistos, sonar, guarda=True)
    b.actor.ocupado = b.actor.fuera = b.actor.se_va = False
    b.actor.maleta = None
    b.llevar_islas([])
    b.setWindowOpacity(1)
    dormir()
    b.actor.ocupado = True                                       # si está saludando o despidiéndose, no lo interrumpe
    b.actor.mudarse()
    assert not b.actor.mudando
    b.actor.ocupado = False
print("Costado, llega con su maleta: bien", flush=True)

# ---------- Sus ojos siguen tu música ----------
class Oido:
    bajo, bombos = 0.0, 0
    estilo = "pop"
    def baile(self):
        return self.estilo, 0
for lado in ("izquierda", "derecha", "arriba"):
    lugar(lado)
    dormir()
    b.enrollado_k, oido = 0.0, Oido()
    b.config["musica"], b.musica = True, {"hay": True, "sonando": True, "titulo": "Una", "artista": "Dos", "app": "x"}
    reloj, b.hora_golpe, b.bombos_vistos, b.ms_paso = [1000.0], 0.0, 0, 16
    b.estilo_ojos, b.estilo_baile = None, ("pop", 1000.0)
    with patch.object(b, "lector_bajos", type("Lector", (), {"oido": oido, "funciona": True})()), patch.object(ventana_brooh.time, "monotonic", lambda: reloj[0]):
        quieto, lugares = None, []
        def pasa(cuadros):
            for _ in range(cuadros):
                reloj[0] += 0.04
                b.actualizar_golpe()
                b.mover_ojos_con_musica()
        for golpe in range(6):                                   # un bombo cada medio segundo
            oido.bombos, oido.bajo = golpe + 1, 1.0
            pasa(1)
            oido.bajo = 0.0
            pasa(11)
            lugares.append(b.pose_ojos[0])
        assert all(x * y < 0 and abs(y) > 0.3 for x, y in zip(lugares, lugares[1:])), lugares          # cada bombo, al otro lado
        oido.bombos, oido.bajo = 9, 1.0
        b.tiempo, b.baila_k = 1.0, 1.0
        pasa(2)
        arriba = b.lugar_ojos_dormido()[0].y()
        assert not b.grab().isNull()
        for estilo in PASOS_OJOS:                                # cada tipo de música, sus propios pasos, sin salirse del cristal
            oido.estilo, vistos = estilo, set()
            for golpe in range(60):
                oido.bombos, oido.bajo = oido.bombos + 1, 1.0
                pasa(1)
                oido.bajo = 0.0
                pasa(11)
                if b.estilo_ojos == estilo:
                    vistos.add(b.paso_ojos)
                x, y, giro, curva, izq, der, desnivel, escala = b.pose_ojos
                assert max(abs(x), abs(y), abs(desnivel)) <= 0.5 and abs(giro) <= 11 and 0 <= min(izq, der) and escala <= 1.2, (estilo, b.pose_ojos)
            assert vistos == {0, 1, 2}, (estilo, vistos)
            assert not b.grab().isNull()
        b.musica["sonando"], oido.bajo = False, 0.0                      # en pausa vuelven a su lugar
        pasa(150)
        assert b.baila_k < 0.01 and arriba < b.lugar_ojos_dormido()[0].y() - 1.5, (lado, arriba, b.lugar_ojos_dormido())
    b.musica = {}
print("Costado, ojos que siguen la música: bien", flush=True)

print("Costado: bien", flush=True)
os._exit(0)
