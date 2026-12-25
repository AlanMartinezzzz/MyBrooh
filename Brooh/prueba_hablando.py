"""Revisa la plática con Brooh desde su lugar, sin abrir ventanas, sin micrófono ni bocinas y sin tocar tu ~/.brooh:
python prueba_hablando.py"""
import itertools
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts")
(casa / ".brooh" / "ia").mkdir(parents=True)
(casa / ".brooh" / "config.json").write_text(json.dumps({"intro": False, "recorrido_visto": True, "musica": False,
                                                        "hoy": False, "rendimiento": False}))
(casa / ".brooh" / "ia" / "ajustes.json").write_text(json.dumps({"activada": True, "oye_brooh": False, "bienvenida_vista": True,
                                                                "modo": "local"}))
from main import *
import brooh_acciones
import brooh_ia
import brooh_voz
import libreta
import ventana_brooh
from PySide6.QtTest import QTest
import shiboken6

libreta.CARPETA_LIBRETA = casa / "Libreta"


def fallo(*error):
    traceback.print_exception(*error)
    os._exit(1)


sys.excepthook = fallo
app = QApplication(sys.argv)
cargar_fuentes()

# ---------- un micrófono, una voz y una PC de mentira ----------
dichas, hechas = [], []
brooh_voz.oido_listo = lambda *a: True
brooh_voz.voz_natural_disponible = lambda: False
brooh_voz.Oido._abrir_micro = lambda self: True
brooh_voz.Oido._cerrar_micro = lambda self: self.__dict__.update(vigilando=False, oyendo=False, platicando=False)
brooh_voz.Oido._preparar = lambda self, llamada=False: None
brooh_voz.Voz.calentar = lambda self: None
brooh_voz.Voz.seguir = lambda self, texto: dichas.append(texto)
brooh_ia.NucleoIA.despertar_para_hablar = brooh_ia.NucleoIA.seguir_despierto = brooh_ia.NucleoIA.revisar_ollama = brooh_ia.NucleoIA.revisar_pc = lambda self, *a: None
brooh_acciones.hacer = lambda accion: hechas.append(accion.titulo) or (True, accion.hecho)
ventana_brooh.nadie_en_la_pc = lambda *a: False
ventana_brooh.ventana_en_pantalla_completa = lambda: None

b = Brooh()
b.show()
b.reloj.stop()
b.area_lado = lambda: QRect(0, 0, 1536, 816)
assert b.cargar_ia()
ia, chat, oido = b.ia, b.ia.chat, b.ia.nucleo.oido
ia.reloj_llamada.stop()


def pasos(cuantos=120):
    b.ms_paso = 12
    for _ in range(cuantos):
        b.animar_voz()


def lugar(cual, enrollado=False):
    b.config.update(lugar=cual, enrollado=enrollado)
    b.enrollado_k = float(enrollado)
    b.aplicar_posicion()
    b.apertura = b.rapidos = b.oculto = 0.0
    b.abierto, b.burbuja = False, None


def llamar(frase):
    """«Oye Brooh…» y luego lo que quieres."""
    ia.platica_hasta = 0.0
    oido._cerrar_micro()
    ia.revisar_llamada()
    oido.vigilando, oido.oyendo, oido.por_llamada = False, True, True
    oido.llamado.emit()
    aviso = b.dicho[1] if b.dicho else None
    oido.oyendo = False
    oido.escuchado.emit(frase)
    return aviso


def esperar(que):
    for _ in range(300):
        if que():
            return
        QTest.qWait(10)
    raise AssertionError("no pasó")


# ---------- espera, te oye y contesta sin abrir el chat ----------
lugar("derecha")
ia.revisar_llamada()
assert oido.vigilando and ia.espera_llamada()                                          # la × de antes lo dejó apagado: vuelve a venir encendido
pasos(400)
assert b.voz_on == 0 and b.quedan_ojos() == 1.0 and not b.zonas_voz()                  # espera tu llamada con sus ojos de siempre
assert b.config["oye_avisado"] is True                                                 # y te avisó una vez que escucha
b.burbuja = None
assert llamar("abre YouTube") in brooh_ia.TE_OIGO
esperar(lambda: hechas and dichas)
assert not chat.isVisible() and hechas == ["Abrir YouTube"], hechas
assert dichas[-1].split(",")[0] in brooh_ia.HECHO and dichas[-1].endswith("abrí YouTube."), dichas
assert b.dicho[:2] == ("tu", "abre YouTube")                                          # mientras, se lee lo que entendió
b.ia.frase_que_suena = lambda: "Abrí YouTube"                                          # y al hablar, sus palabras
pasos()
assert b.dicho[:2] == ("brooh", "Abrí YouTube") and "voz_chat" in b.zonas_voz()
del b.ia.frase_que_suena
QTest.qWait(1600)
pasos()
assert b.dicho is None and b.voz_viva < 0.02 and b.voz_on > 0.98 and set(b.zonas_voz()) == {"voz_quitar", "voz_chat"}      # calló, pero siguen platicando

# ---------- sigue oyendo sin que repitas su nombre ----------
def sigo(frase):
    """Lo siguiente que dices, sin «Oye Brooh»."""
    ia.revisar_llamada()
    assert oido.platicando and not oido.vigilando and ia.espera_llamada()
    oido._cerrar_micro()
    oido.escuchado.emit(frase)


hechas.clear()
sigo("siguiente canción")
esperar(lambda: hechas)
assert hechas == ["Pasar al siguiente"] and chat.estado_brooh()[0] != "escuchando"
ia.revisar_llamada()
b.dicho, b.por_leer = None, []
pasos()
assert b.voz_abierta > 0.98 and b.voz_viva < 0.02                                      # callados: el aro completo, y sin parecer que escucha algo
sigo("gracias, es todo")
assert dichas[-1] in brooh_ia.HASTA_LUEGO and len(hechas) == 1
ia.revisar_llamada()
assert oido.vigilando and not oido.platicando                                          # vuelve a esperar «Oye Brooh»
for frase, grupo in (("Adiós", brooh_ia.HASTA_LUEGO), ("ya me voy a dormir, buenas noches", brooh_ia.BUENAS_NOCHES), ("See you later!", brooh_ia.SEE_YOU)):
    llamar(frase)
    assert dichas[-1] in grupo and len(hechas) == 1 and not chat.isVisible(), frase      # se va, en tu idioma, y no contesta más
    ia.revisar_llamada()
    assert oido.vigilando and not oido.platicando and not ia.en_platica(), frase
antes = len(dichas)
llamar("ya no quiero vivir")                                                           # esto no lo decide un cerebro: siempre dice a quién llamar
assert "800 911 2000" in dichas[-1] and "911" in dichas[-1] and chat.hilo is None
llamar("cuéntame un chiste")
assert dichas[-1] in brooh_ia.CHISTES and chat.hilo is None
llamar("cuánto es 17 por 24")
assert dichas[-1] == "Da 408." and len(dichas) == antes + 3
llamar("abre YouTube")
ia.hay_musica = lambda: True                                                           # con música y sin conocer tu voz, una canción parecería tu voz
ia.sigue_platica()
ia.revisar_llamada()
assert oido.vigilando and not oido.platicando
ia.hay_musica = lambda: False
oido.sonando = 1.0                                                                     # un video habla igual que una canción canta
llamar("abre YouTube")
ia.revisar_llamada()
assert oido.vigilando and not oido.platicando, "con un video puesto se quedó platicando con el video"
oido.sonando = 0.0
# mientras te oye o te contesta, el video suena bajito; si pediste oírlo, no
with patch.object(medios, "bajar_lo_demas") as baja:
    ia.platica_hasta = time.monotonic() + 300
    ia.acomodar_volumen()
    assert baja.call_args.args == (True,)
    chat.al_terminar_accion(brooh_acciones.entender("sube el volumen"), chat.agregar(brooh_ia.TarjetaAccion("volumen", "Subir el volumen", "haciendo")), True, "Listo.")
    ia.acomodar_volumen()
    assert baja.call_args.args == (False,), "le pediste más volumen y se lo quitó"
    ia.platica_hasta = 0.0
    ia.nucleo.voz.callar()
    ia.acomodar_volumen()
    assert baja.call_args.args == (False,) and not chat.deja_sonar
ia.nucleo.ajustes["platica_seguida"] = False
llamar("abre YouTube")
ia.revisar_llamada()
assert oido.vigilando and not oido.platicando
ia.nucleo.ajustes["platica_seguida"] = True
QTest.qWait(1600)

# ---------- interrumpirlo mientras piensa o habla ----------
class Pensando:
    parar = False

    def detener(self):
        self.parar = True

    def wait(self):
        pass


voz = ia.nucleo.voz
hechas.clear()
ia.platica_hasta = time.monotonic() + 300
oido._cerrar_micro()
chat.hilo = pensaba = Pensando()
ia.revisar_llamada()
assert oido.platicando and oido.interrumpiendo and oido.por_nombre                      # piensa y te oye; como no conoce tu voz, pide que quede claro que es con él
for escribio, vale in (("No, espera, mejor abre Spotify.", True), ("Abre YouTube", True), ("Espera", True), ("Adiós", True), ("Mañana vamos por el pan", False), ("cierra Chrome", False)):
    assert oido._vale(type("Hilo", (), {"resultado": escribio, "llamado": False})) is vale, escribio
voz.dijo, antes_dijo = ["Goodbye se dice adiós.", "También hasta luego."], voz.dijo
for escribio in ("Adiós.", "Hasta luego"):                                             # lo acaba de decir él: es su eco, no tú
    assert not oido._vale(type("Hilo", (), {"resultado": escribio, "llamado": False})), escribio
voz.dijo = antes_dijo
oido._cerrar_micro()
oido.escuchado.emit("No, espera, mejor abre Spotify.")
assert pensaba.parar and not hechas                                                     # suelta lo que pensaba…
chat.al_soltar_hilo()
esperar(lambda: hechas)
assert hechas == ["Abrir Spotify"]                                                      # …y hace lo nuevo
hechas.clear()
QTest.qWait(700)
voz.hablando = True
ia.revisar_llamada()
assert oido.platicando and oido.interrumpiendo
oido.interrumpe.emit()
assert voz.pausada
oido._cerrar_micro()
oido.sigue.emit()                                                                       # era un ruido o su eco: sigue donde iba
esperar(lambda: not voz.pausada)
assert voz.hablando and oido.platicando
oido.interrumpe.emit()
oido._cerrar_micro()
oido.escuchado.emit("Espera.")
assert not voz.hablando and not voz.pausada and not hechas and b.dicho[1] == "Te escucho"
QTest.qWait(500)
assert oido.platicando and not oido.interrumpiendo                                      # callado: te oye como siempre
for frase, apaga in (("Adiós", False), ("no, ya no me escuches", True)):               # te despides mientras habla o piensa: se va igual, y no termina lo que decía
    for pensando in (False, True):
        ia.platica_hasta = time.monotonic() + 300
        voz.hablando, chat.hilo = not pensando, Pensando() if pensando else None
        ia.revisar_llamada()
        oido._cerrar_micro()
        oido.escuchado.emit(frase)
        assert not ia.en_platica() and not ia.platica_hasta and ia.nucleo.ajustes["oye_brooh"] is not apaga, (frase, pensando)
        assert not voz.hablando and (not pensando or chat.hilo.parar), (frase, pensando)
        assert "ya no te escucho" in dichas[-1] if apaga else dichas[-1] in brooh_ia.HASTA_LUEGO
        chat.al_soltar_hilo()
        ia.nucleo.ajustes["oye_brooh"] = True
        ia.revisar_llamada()
        assert oido.vigilando and not oido.platicando
b.dicho = None

# ---------- abre sus herramientas y dice cómo se usan ----------
usadas = []
with patch.object(type(b.los_comandos()), "hacer", lambda self, clave: usadas.append(clave)):
    llamar("quiero mandar una foto a la computadora")
    assert usadas == ["celular"] and "código" in dichas[-1] and not chat.isVisible(), (usadas, dichas[-1])
    llamar("quiero pasar una imagen a pdf")
    assert usadas == ["celular", "pdf"] and "Arrastra" in dichas[-1] and b.ms_mantener_abierto >= 15000
    b.ms_mantener_abierto = 0
for frase, clave, valor in (("no me molestes", "no_molestar", True), ("ya puedes avisarme", "no_molestar", False)):
    llamar(frase)
    assert b.config["no_molestar"] is valor, frase
b.config["no_molestar"] = False
QTest.qWait(1600)

# ---------- cerrar se hace al decirlo; si no quedó claro qué, pregunta ahí mismo y se toca ----------
hechas.clear()
llamar("cierra Chrome")
QTest.qWait(150)
assert hechas == ["Cerrar Chrome"] and b.por_decidir is None, hechas
for zona, hace in (("voz_no", 0), ("voz_si", 1)):
    hechas.clear()
    llamar("cierra el juego")
    pasos()
    assert not hechas and not chat.isVisible() and b.dicho[1] == "Cerrar lo que tienes al frente\n¿Lo hago?", b.dicho
    b.accion(b.zona_en(b.zonas_voz()[zona].center()))
    QTest.qWait(150)
    assert len(hechas) == hace and b.por_decidir is None, (zona, hechas)

# ---------- sin voz en voz alta, lo enseña escrito y completo ----------
ia.nucleo.ajustes["voz_habla"] = "nunca"
dichas.clear()
largo = "La fotosíntesis convierte la luz en alimento. " * 5
chat.dice.emit("brooh", largo)
leido = [b.dicho[1]] + [t for _, t in b.por_leer]
assert " ".join(leido) == largo.strip() and max(map(len, leido)) <= 100 and not dichas
ia.nucleo.ajustes["voz_habla"] = "cuando_hablo"

# ---------- al chat: lo que no cabe a su lado, si lo pides o con el globito ----------
for frase, abre in (("vamos al chat", 1), ("ábrelo en el chat", 1), ("Mejor pásame al chat, por favor.", 1), ("chat", 1), ("abre ChatGPT", 0),
                    ("abre el chat de mamá", 0), ("qué es un chat", 0)):
    assert bool(brooh_ia.AL_CHAT.fullmatch(brooh_acciones.normalizar(frase))) == bool(abre), frase
llamar("¿qué puedes hacer?")
assert chat.isVisible()
pasos(1)
assert b.dicho is None                                                                 # ahí se lee todo: a su lado ya no
chat.hide()
b.accion("voz_chat")
assert chat.isVisible() and ia.espera_llamada()
chat.hide()
b.hide()                                                                               # Brooh no está a la vista: como antes, en el chat
llamar("abre YouTube")
assert chat.isVisible()
chat.hide()
b.show()
b.reloj.stop()
QTest.qWait(200)

# ---------- la × ----------
llamar("abre YouTube")
pasos()
assert len(b.RAPIDOS) == 3
oido.vigilando, oido.hilo = False, object()                                            # la tocas mientras entendía una frase
b.accion(b.zona_en(b.zonas_voz()["voz_quitar"].center()))
assert oido.hilo is None and not ia.en_platica() and ia.espera_llamada()               # esa frase ya no se hace, pero sigue ahí para cuando lo llames
ia.revisar_llamada()
pasos(400)
assert oido.vigilando and b.voz_on == 0 and b.quedan_ojos() == 1.0 and not b.zonas_voz()       # sus ojos de siempre

# ---------- «ya no me escuches» sí lo apaga ----------
llamar("ya no me escuches")
ia.revisar_llamada()
pasos(400)
assert not oido.vigilando and not oido.platicando and not ia.espera_llamada()
assert json.loads((casa / ".brooh" / "ia" / "ajustes.json").read_text(encoding="utf-8"))["oye_brooh"] is False
assert b.RAPIDOS[-1][0] == "r_oye"                                                     # y el micrófono, a mano para volver
b.rapidos = 1.0
b.burbuja = None
b.accion(b.zona_en(b.zonas_rapidos()["r_oye"].center()))
assert ia.espera_llamada() and oido.platicando                  # lo tocaste: puedes hablarle ya
b.rapidos = 0.0
sigo("adiós")

# ---------- en Ajustes → Brooh IA están todos sus ajustes, con el interruptor arriba ----------
b.abrir_seccion("ia")
v = b.ventana_ajustes
esperar(lambda: v.panel_ia is not None and v.panel_ia.isVisible())
assert v.tarjeta_real().contains(QRectF(v.panel_ia.geometry()))
for enciende in (False, True):
    QTest.mouseClick(v, Qt.LeftButton, pos=(v.zonas()["oye_brooh"].center() * v.escala_ventana()).toPoint())
    assert ia.espera_llamada() is enciende, v.zonas()
assert b.config["voz_a_mano"] is False
QTest.mouseClick(v, Qt.LeftButton, pos=(v.zonas()["sec=general"].center() * v.escala_ventana()).toPoint())
assert not v.panel_ia.isVisible()                                                      # en otra sección no estorba
v.close()
shiboken6.delete(v)                                              # ya borrada, prender o apagar Brooh IA no debe buscarla
b.ventana_ajustes = None
ia.nucleo.activacion.emit(True)

# ---------- lo que sabe de este momento solo se lo dice al cerebro de tu PC, y solo si viene al caso ----------
b.pendientes, b.pendientes_leidos = [("Ensayo [de] ética", "Filosofía", (date.today() + timedelta(days=1)).isoformat())], time.monotonic()
b.musica = {"hay": True, "sonando": True, "titulo": "Lofi"}
assert "entrega mañana «Ensayo de ética» de Filosofía" in chat.al_oido("qué tengo de tarea") and "Lofi" not in chat.al_oido("qué tengo de tarea")
assert "Lofi" in chat.al_oido("qué canción es") and "[Datos" not in chat.al_oido("qué es un átomo")
assert brooh_ia.AL_INGLES in chat.al_oido("what is the capital of France")
for dice, aviso in (("¿Quién escribió Pedro Páramo?", brooh_ia.SOLO_EL_DATO), ("oye, ¿en qué año empezó la Revolución?", brooh_ia.SOLO_EL_DATO), ("¿Qué es la fotosíntesis?", brooh_ia.BIEN_EXPLICADO),
                    ("explícame qué son las derivadas", brooh_ia.BIEN_EXPLICADO), ("¿Cuál es la mejor manera de estudiar?", ""), ("¿Quién eres tú?", ""), ("¿Qué es eso?", ""), ("me da flojera", "")):
    assert [a for a in (brooh_ia.SOLO_EL_DATO, brooh_ia.BIEN_EXPLICADO) if a in chat.al_oido(dice)] == [a for a in (aviso,) if a], dice      # un dato, sin adornos
chat.memoria.agregar("tu", "reprobé el examen")
assert chat.al_oido("y ahora qué hago con la tarea") == brooh_ia.EN_SERIO              # a lo triste no le habla de tareas ni le hace bromas

# ---------- tareas, avisos, clima y música: los contesta Brooh con lo que pasó de verdad, sin el cerebro ----------
def dice(texto):
    chat.enviar_texto(texto)
    return chat.memoria.mensajes[-1]["texto"]


chat.nueva_conversacion()
with patch.object(brooh_ia.ChatIA, "preguntar", lambda self, texto, *a, **k: self.memoria.agregar("tu", "CEREBRO " + texto)):
    assert "«Ensayo de historia» para mañana" in dice("anota que mañana entrego el ensayo de historia")
    assert [h.titulo for h in libreta.Libreta().hojas] == ["Ensayo de historia"]        # de verdad quedó en la Libreta
    assert "Ensayo de historia" in dice("qué tengo para mañana")
    assert dice("recuérdame sacar la ropa") == "¿Cuándo te aviso?" and "sacar la ropa" in dice("en 10 minutos")
    assert len(b.config["avisos"]) == 1 == len(cargar_config()["avisos"]) and "sacar la ropa" in dice("qué avisos tengo")
    b.config["avisos"][0][0], b.config["no_molestar"] = "2026-01-01T07:00:00", True
    b.burbuja = None
    b.revisar_avisos()
    assert b.config["avisos"] == [] and "sacar la ropa" in b.burbuja["texto"] and "Se me pasó" in b.burbuja["texto"]           # sale también en No molestar
    b.config["no_molestar"], b.burbuja = False, None
    comandos_ = b.los_comandos()
    comandos_.ordenar(brooh_acciones.entender("qué tengo para mañana"), "qué tengo para mañana")
    assert "Ensayo de historia" in b.burbuja["texto"]                                       # en los comandos rápidos, lo dice en una burbuja
    b.burbuja = None
    with patch.object(type(b), "abrir_ia", lambda self, texto="", **k: hechas.append(("chat", texto))):
        comandos_.ordenar(brooh_acciones.entender("recuérdame comprar pan"), "recuérdame comprar pan")
    assert hechas.pop() == ("chat", "recuérdame comprar pan")
    assert dice("quita mis alarmas") == "No tenías avisos puestos."
    assert dice("qué canción es esta") == "Es «Lofi»." and "isla Hoy" in dice("qué clima hace")
    assert dice("me llamo Luis").startswith("Mucho gusto, Luis") and dice("cómo me llamo") == "Te llamas Luis."
    assert "Se llama Luis" in dice("qué sabes de mí") and dice("olvida que me llamo Luis").startswith("Listo, lo olvidé")
    antes = len(chat.memoria.mensajes)
    chat.enviar_texto("sí mamá ya voy, deja termino aquí", por_voz=True)
    assert len(chat.memoria.mensajes) == antes                                             # no era para él
    chat.enviar_texto("asdkjh qwlkj")
    assert len(chat.memoria.mensajes) == antes
    chat.enviar_texto("habla más lento")
    assert ia.nucleo.ajustes["voz_velocidad"] == 0.85
    assert dice("por qué el cielo es azul") == "CEREBRO por qué el cielo es azul"
# Ollama cerrado: lo abre y contesta solo, sin que preguntes otra vez
respondio = []
with patch.object(type(ia.nucleo), "estado_local", lambda self: estado), patch.object(type(ia.nucleo), "abrir_ollama", lambda self: hechas.append("abrir_ollama")), \
        patch.object(brooh_ia.ChatIA, "responder", lambda self, texto, *a, **k: respondio.append(texto)):
    estado = "cerrado"
    chat.enviar_texto("qué es un átomo")
    chat.enviar_texto("qué es una célula")
    assert hechas.count("abrir_ollama") == 1 and not respondio
    estado = "listo"
    ia.nucleo.cambio.emit()
    assert respondio == ["qué es una célula"] and chat.espera_ollama is None
chat.hide()                                                                                # con el chat abierto, todo se lee ahí

# ---------- cabe, no se encima y no lo despierta, en cada apariencia y lugar ----------
estilos = dict.fromkeys(("original", "estandar", "relieve", "analogico", "abismo", "ruinas"))
textos = ("Sí", "Una frase larga de las que dice de una vez, con lo más que puede llegar a medir un pedacito, así.")
for estilo, cual, enrollado in itertools.product(estilos, ("arriba", "izquierda", "derecha"), (False, True)):
    b.config["estilo"] = estilo
    b.usar_tema()
    lugar(cual, enrollado)
    for texto, pregunta, cerca in itertools.product(textos, (False, True), (0.0, 1.0)):
        que = estilo, cual, enrollado, texto[:3], pregunta, cerca
        b.rapidos = 0.0 if enrollado else cerca
        b.dicho, b.por_leer = ("brooh", texto, time.monotonic() + 99), []
        b.por_decidir = (None, time.monotonic() + 99) if pregunta else None
        pasos()
        zonas, dicho = b.zonas_voz(), b.rect_dicho()
        assert set(zonas) == {"voz_quitar", "voz_chat"} | ({"voz_si", "voz_no"} if pregunta else set()), que
        cajas = [dicho, zonas["voz_quitar"], zonas["voz_chat"]] + ([] if enrollado or not cerca else list(b.zonas_rapidos().values()))
        for caja in cajas:
            assert QRectF(b.rect()).contains(caja), (que, caja)
            for x, y in ((0.1, 0.1), (0.9, 0.1), (0.1, 0.9), (0.9, 0.9)):
                punto = QPointF(b.pos()) + QPointF(caja.x() + caja.width() * x, caja.y() + caja.height() * y)
                assert enrollado or not b.mouse_sobre_trapecio(punto.toPoint()), (que, caja)      # enrollado solo despierta con un clic
        for una, otra in itertools.combinations(cajas, 2):
            assert not una.intersects(otra), (que, una, otra)
        b._mascara_actual = None
        b.actualizar_mascara()
        for zona, caja in zonas.items():
            assert b.mask().contains(caja.center().toPoint()) and b.zona_en(caja.center()) == zona, (que, zona)
    b.grab()                                                                           # se dibuja sin fallar
    if enrollado:
        continue
    b.apertura, b.abierto = 1.0, True                                                  # despierto, la plática va dentro de su pantalla
    for texto, pregunta in itertools.product(textos, (False, True)):
        b.dicho, b.por_decidir = ("brooh", texto, time.monotonic() + 99), (None, time.monotonic() + 99) if pregunta else None
        pasos()
        zonas = b.zonas_voz()
        assert b.platica_despierto() > 0.95 and set(zonas) == {"voz_quitar", "voz_chat"} | ({"voz_si", "voz_no"} if pregunta else set()), (estilo, cual)
        for una, otra in itertools.combinations([b.rect_dicho(), *zonas.values()], 2):
            assert not una.intersects(otra), (estilo, cual, texto[:3], una, otra)
        assert all(QRectF(b.rect()).contains(z) and b.zona_en(z.center()) == nombre for nombre, z in zonas.items()), (estilo, cual)
    b.grab()
ia.cerrar()
print("Platicar desde su lugar: bien", flush=True)
sys.exit()                                             # como sale Brooh: con os._exit se caía con las ventanas abiertas
