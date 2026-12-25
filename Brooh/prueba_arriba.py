"""Revisa a Brooh arriba de la pantalla en las seis apariencias, sin abrir ventanas y sin tocar tu ~/.brooh: que ocupe poco, que
nada salga cortado, que sus islas sigan en su sitio y que lo que platica se lea, también enrollado.
python prueba_arriba.py [carpeta para guardar fotos]"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts")
(casa / ".brooh").mkdir()
(casa / ".brooh" / "config.json").write_text(json.dumps({"intro": False, "recorrido_visto": True, "musica": False, "lugar": "arriba",
                                                        "oye_avisado": True, "pista_despertar": False}))
fotos = Path(sys.argv[1]) if len(sys.argv) > 1 else None
from main import *
import libreta
import piezas_lado
import temas
from PySide6.QtWidgets import QWidget
from unittest.mock import patch

libreta.CARPETA_LIBRETA = casa / "Libreta"


def fallo(*error):
    traceback.print_exception(*error)
    os._exit(1)


sys.excepthook = fallo
app = QApplication(sys.argv)
cargar_fuentes()


class Chat:
    estado = "normal", 0.0

    def estado_brooh(self):
        return self.estado

    def a_la_vista(self):
        return False

    def en_vivo(self):
        return False


class IA:
    """Una Brooh IA de mentira: solo dice en qué anda."""
    chat, platica = Chat(), False

    def en_platica(self):
        return self.platica

    def frase_que_suena(self):
        return ""

    def espera_llamada(self):
        return True

    def __getattr__(self, _):
        return lambda *a, **k: None


b = Brooh()
b.show()
b.reloj.stop()
b.ia = ia = IA()
b.config.update(musica=True, hoy=True, rendimiento=True, estilo_musica="ritmo", ultima_app_musica="Spotify.exe")
b.musica = {"hay": True, "sonando": True, "titulo": "Una canción", "artista": "Alguien", "duracion": 200.0, "posicion": 80.0, "app": "Spotify.exe"}
b.clima = {"ok": True, "temp": 24, "codigo": 2, "es_dia": True, "max": 27, "min": 16, "ciudad": "San José",
           "horas": [{"hora": h, "temp": 24, "codigo": 2, "es_dia": True} for h in (15, 17, 19, 21)]}
ISLAS = "musica", "hoy", "rend"
FRASES = "Aquí estoy", "Mañana tienes el examen de Cálculo a las 10 y todavía te falta el ensayo de Historia, que vence el viernes"


def pon(dice="", enrollado=False, sueltas=(), vista="medio", pregunta=False, platica=None, **momento):
    """Deja a Brooh quieto en un momento."""
    b.config.update(enrollado=enrollado, islas_sueltas=list(sueltas), vista_islas={n: vista for n in (*ISLAS, "enf")})
    b.oculto = b.guardado = b.rapidos = b.apertura = b.golpe = b.bombo = b.baila_k = 0.0
    b.extension = b.ext_hoy = b.ext_rend = b.ext_enf = b.vis_iniciar = b.vis_enf = b.alas = 0.0
    b.mini = b.vis_hoy = b.vis_rend = b.ojos_k = 1.0
    b.enrollado_k, b.abierto, b.burbuja, b.zona_bajo_mouse = float(enrollado), False, None, None
    b.anchos_vistos.clear(), b.altos_vistos.clear()
    b.dicho, b.por_leer, b.por_decidir, b.placa = None, [], None, None
    b.voz_on = b.voz_viva = b.voz_abierta = 0.0
    b.voz_vista = b.voz_platico = -99
    ia.platica = bool(dice) if platica is None else platica
    ia.chat.estado = ("hablando", 0.5) if dice else ("normal", 0.0)
    b.ms_paso = 12
    if dice:
        b.al_decir_ia("brooh", dice)
        b.por_decidir = (None, time.monotonic() + 999) if pregunta else None
    for _ in range(160):
        b.animar_voz()
    for nombre, valor in momento.items():
        setattr(b, nombre, valor)
    b._mascara_actual = None
    b.actualizar_mascara()


def pinta(nombre=""):
    """(la foto, la caja de lo que se ve, dónde se pinta fuera de la máscara, si pasa)."""
    foto = QImage(b.size(), QImage.Format_ARGB32)
    foto.fill(0)
    mascara = QRegion(b.mask())
    b.setMask(QRegion(b.rect()))
    b.render(foto, QPoint(0, 0), QRegion(), QWidget.RenderFlag(0))
    b.setMask(mascara)
    if fotos and nombre:
        fotos.mkdir(parents=True, exist_ok=True)
        foto.save(str(fotos / f"arriba_{temas.VARIANTE_ACTUAL}_{nombre}.png"))
    solido = QRegion(QBitmap.fromImage(foto.createAlphaMask(Qt.ThresholdDither)))
    fuera = solido.subtracted(mascara)
    return foto, solido.boundingRect(), None if fuera.isEmpty() else fuera.boundingRect()


def contraste(a, c):
    luz = lambda color: sum(p * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
                            for p, v in zip((0.2126, 0.7152, 0.0722), color.getRgbF()[:3]))
    alto, bajo = sorted((luz(a), luz(c)), reverse=True)
    return (alto + 0.05) / (bajo + 0.05)


ANTES = 496, 50, 104              # lo que medía antes del rediseño: a lo ancho, hasta abajo, y hasta abajo al platicar
centro = VENTANA_ANCHO / 2
for estilo in ("original", "estandar", "relieve", "analogico", "abismo", "ruinas"):
    b.config["estilo"] = estilo
    b.usar_tema()
    material = temas.MATERIAL_ACTUAL

    # ---------- ocupa poco y nada sale cortado ----------
    pon()
    _, quieto, fuera = pinta("quieto")
    assert quieto.width() <= ANTES[0] and quieto.bottom() < ANTES[1] and not fuera, (estilo, quieto, fuera)
    orilla = b.rect_isla_hoy().toRect().adjusted(0, 24, 0, 2)
    vivas = []
    for b.tiempo in (10.0, 10.7, 11.9):
        vivas.append(pinta()[0].copy(orilla))
    assert vivas[0] != vivas[1] != vivas[2], (estilo, "la luz de sus islas no se mueve")
    pon(FRASES[0])
    _, caja, fuera = pinta("platica")
    assert caja.bottom() < ANTES[2] and caja.width() <= quieto.width() + 2 and not fuera, (estilo, caja, fuera)
    momentos = {"poco": dict(vista="poco"), "mucho": dict(vista="mucho"), "rapidos": dict(rapidos=1.0), "sigue": dict(platica=True),
                "sigue y rapidos": dict(platica=True, rapidos=1.0), "largo": dict(dice=FRASES[1]), "pregunta": dict(dice=FRASES[0], pregunta=True), "pregunta larga y rapidos": dict(dice=FRASES[1], pregunta=True, rapidos=1.0),
                "mucho y platica": dict(vista="mucho", dice=FRASES[0]), "musica abierta": dict(extension=1.0), "hora abierta": dict(ext_hoy=1.0),
                "baila": dict(golpe=1.0, bombo=0.5, baila_k=1.0), "enrollado": dict(enrollado=True),
                "enrollado platica": dict(enrollado=True, dice=FRASES[0]), "enrollado largo": dict(enrollado=True, dice=FRASES[1]),
                "enrollado pregunta": dict(enrollado=True, dice=FRASES[0], pregunta=True), "sueltas": dict(enrollado=True, sueltas=ISLAS),
                "sueltas y platica": dict(enrollado=True, sueltas=ISLAS, dice=FRASES[0])}
    for nombre, momento in momentos.items():
        pon(**momento)
        _, caja, fuera = pinta(nombre)
        assert not fuera, (estilo, nombre, fuera, caja, QRegion(b.mask()).boundingRect())

    # ---------- la barra llega hasta la última isla y, si se guardan o despierta, se acorta o se parte ----------
    pon()
    b.midiendo_islas = True
    (entera,) = b.barras()
    for isla in (b.rect_isla_dormido(), b.rect_isla_hoy(), b.rect_isla_rend()):
        assert entera.contains(isla), (estilo, entera, isla)
    b.mini = b.vis_hoy = b.vis_rend = 0.0
    (sola,) = b.barras()
    assert sola.width() < 100 and abs(sola.center().x() - centro) < 1, (estilo, sola)
    pon(apertura=0.6)
    b.midiendo_islas = True
    assert len(b.barras()) == 2 and not any(x.contains(QPointF(centro, 20)) for x in b.barras()), (estilo, b.barras())
    b.midiendo_islas = False

    # ---------- enrollado: solo la cejita; al platicar, una cápsula que no tapa las islas que se quedaron ----------
    pon(enrollado=True)
    assert (b.rect_ceja().width(), b.rect_ceja().height()) == (52, 17) and pinta()[1].bottom() < 24, (estilo, b.rect_ceja())
    assert b.zona_en(b.rect_ceja().center()) == "r_mostrar"
    pon(FRASES[0], enrollado=True)
    dicho, zonas = b.rect_dicho(), b.zonas_voz()
    assert b.rect_ceja().bottom() < 40 and all(b.rect_ceja().contains(x) for x in (dicho, *zonas.values())), (estilo, b.rect_ceja(), dicho)
    pon(FRASES[0], enrollado=True, sueltas=ISLAS)
    b.midiendo_islas = True
    islas = [b.encoger_islas().mapRect(x) for x in (b.rect_isla_dormido(), b.rect_isla_hoy(), b.rect_isla_rend())]
    b.midiendo_islas = False
    assert not any(b.rect_ceja().intersects(x) for x in islas), (estilo, b.rect_ceja(), islas)

    # ---------- lo que se lee contrasta con su placa ----------
    for enrollado in (False, True):
        pon(FRASES[0], enrollado=enrollado)
        placa, foto = b.rect_placa(), QImage(b.size(), QImage.Format_ARGB32)
        foto.fill(0)
        p = QPainter(foto)
        b.pintar_cuerpo_ceja(p, placa) if enrollado else b.pintar_placa(p, 1.0)
        p.end()
        fondo = foto.pixelColor(b.rect_dicho().center().toPoint())
        assert all(contraste(tinta, fondo) > 4.5 for tinta in b.tintas_placa()), (estilo, enrollado, fondo.getRgb())
    if material == "tela":                                     # la hora, en papel: letras oscuras; abierta, claras
        assert b.tinta_isla(QRectF(0, 0, 100, 38)).lightness() < 80 and b.tinta_isla(QRectF(0, 0, 100, 160)) == temas.COLOR_TEXTO

    # ---------- sus movimientos: a medio camino tampoco sale nada cortado ----------
    for que, dice in (("enrollado_k", ""), ("enrollado_k", FRASES[0]), ("voz_on", FRASES[0]), ("apertura", "")):
        for k in (0.06, 0.2, 0.35, 0.5, 0.65, 0.8, 0.95):
            pon(dice, **{que: k})
            b.abierto = que == "apertura"
            fuera = pinta(f"{que}_{'habla_' if dice else ''}{k}")[2]
            assert fuera is None, (estilo, que, dice, k, fuera)

    pon("", enrollado_k=0.5)                               # lo enrollas y cambias de apariencia con él despierto y sin islas
    b.apertura, b.retrato = 1.0, None
    for apagada in ("musica", "hoy", "rendimiento"):
        b.config[apagada] = False
    with patch.object(type(b), "islas_en_la_barra", lambda self: iter(())):
        assert not b.hueco_enrollado().isEmpty() and b.apertura == 1.0
    b.config.update(musica=True, hoy=True, rendimiento=True)
    b.retrato = None

    # ---------- la placa no brinca: crece y se encoge de a poco ----------
    pon(FRASES[0])
    b.dicho = ("brooh", FRASES[1][:80], time.monotonic() + 99)
    pasos = []
    for _ in range(60):
        antes = b.rect_placa().width()
        b.animar_voz()
        pasos.append(b.rect_placa().width() - antes)
    assert max(pasos) < 45 and min(pasos) >= 0 and abs(pasos[-1]) < 0.5, (estilo, max(pasos), min(pasos))
    print("ok", estilo, quieto.width(), quieto.bottom(), flush=True)

# ---------- no falta ninguna pieza ----------
faltan = [f"{prefijo}_{n}" for prefijo in piezas_lado.PREFIJO.values() for n in ("marco", "ceja", "brooh", "barra") if piezas_lado.pieza(f"arriba/{prefijo}_{n}")[0].isNull()]
assert not faltan, faltan
print("Brooh arriba: todo bien", flush=True)
os._exit(0)
