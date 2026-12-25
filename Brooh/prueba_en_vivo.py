"""Revisa la plática en vivo con un Google de mentira dentro de esta PC: sin internet, sin tu clave, sin micrófono ni bocinas
y sin tocar tu ~/.brooh:   python prueba_en_vivo.py"""
import base64
import io
import json
import logging
import os
import struct
import sys
import tempfile
import time
import traceback
import types
from pathlib import Path

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts")
from unittest.mock import patch

import numpy
from PySide6 import QtMultimedia
from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QHostAddress
from PySide6.QtWebSockets import QWebSocketProtocol, QWebSocketServer
from PySide6.QtWidgets import QApplication

import brooh_acciones
import brooh_ia
import brooh_voz
import en_vivo
import llavero_de_mentira


def fallo(*error):
    traceback.print_exception(*error)
    os._exit(1)


sys.excepthook = fallo
app = QApplication(sys.argv)
diario = io.StringIO()
logging.getLogger().addHandler(logging.StreamHandler(diario))
logging.getLogger().setLevel(logging.INFO)

# ---------- un micrófono, una bocina y una PC de mentira ----------
hechas = []
brooh_acciones.hacer = lambda accion: hechas.append(accion.titulo) or (True, accion.hecho)
brooh_voz.oido_listo = lambda *a: True
llavero_de_mentira.poner(brooh_voz)
brooh_voz.voz_natural_disponible = lambda: False
oido_abre = brooh_voz.Oido._abrir_micro
brooh_voz.Oido._abrir_micro = lambda self: True
oido_cierra = brooh_voz.Oido._cerrar_micro
brooh_voz.Oido._cerrar_micro = lambda self: self.__dict__.update(vigilando=False, oyendo=False, platicando=False)
brooh_voz.Oido._preparar = lambda self, llamada=False: None
dichas = []
brooh_voz.Voz.decir = brooh_voz.Voz.seguir = lambda self, texto: dichas.append(texto)
brooh_voz.Voz.calentar = lambda self: None
nucleo = brooh_ia.NucleoIA
nucleo.despertar_para_hablar = nucleo.seguir_despierto = nucleo.revisar_ollama = nucleo.revisar_pc = lambda self, *a: None


class Bocina(QObject):
    """Suena en tiempo real, pero no se oye."""
    def __init__(self, *_):
        super().__init__()
        self.dentro, self.antes = 0.0, time.monotonic()

    def setBufferSize(self, n):
        self.n = n

    def bufferSize(self):
        return self.n

    def bytesFree(self):
        ahora = time.monotonic()
        self.dentro, self.antes = max(0.0, self.dentro - (ahora - self.antes) * 48000), ahora
        return self.n - int(self.dentro + 0.999)

    def start(self):
        return self

    def write(self, datos):
        self.dentro += len(datos)
        return len(datos)

    def reset(self):
        self.dentro = 0.0


en_vivo.QAudioSink = Bocina
abrir_de_verdad = en_vivo.EnVivo._abrir_micro
en_vivo.EnVivo._abrir_micro = lambda self: True

# ---------- el Google de mentira ----------
servidor, conexiones, llego = QWebSocketServer("x", QWebSocketServer.SslMode.NonSecureMode), [], []
assert servidor.listen(QHostAddress.SpecialAddress.LocalHost, 0)


def nueva():
    c = servidor.nextPendingConnection()
    conexiones.append(c)
    c.textMessageReceived.connect(lambda m: llego.append(json.loads(m)))


servidor.newConnection.connect(nueva)
en_vivo.EnVivo.__init__.__defaults__ = (None, lambda: False, f"ws://127.0.0.1:{servidor.serverPort()}/x")


def espera(que, segundos=8):
    hasta = time.monotonic() + segundos
    while not que():
        app.processEvents()
        time.sleep(0.004)
        assert time.monotonic() < hasta, "no llegó"
    app.processEvents()


def pasan(segundos):
    hasta = time.monotonic() + segundos
    while time.monotonic() < hasta:
        app.processEvents()
        time.sleep(0.004)


def google(**datos):
    conexiones[-1].sendTextMessage(json.dumps(datos))


def dice(texto, segundos=0.4, fin=True):
    google(serverContent={"outputTranscription": {"text": texto}})
    google(serverContent={"modelTurn": {"parts": [{"inlineData": {"data": base64.b64encode(bytes(int(48000 * segundos) // 2 * 2)).decode()}}]}})
    if fin:
        google(serverContent={"generationComplete": True, "turnComplete": True})


def oye(texto):
    google(serverContent={"inputTranscription": {"text": texto}})


def pide(nombre, /, **datos):
    """Google pide usar una herramienta. Devuelve lo que Brooh le contestó."""
    google(toolCall={"functionCalls": [{"id": "n1", "name": nombre, "args": datos}]})
    espera(lambda: any("toolResponse" in m for m in llego))
    una, = [m for m in llego if "toolResponse" in m][-1]["toolResponse"]["functionResponses"]
    llego.clear()
    assert una["id"] == "n1" and una["name"] == nombre
    return una["response"]["output"]


CLAVE = "CLAVE-FALSA-123"
FUERTE = struct.pack("<1600h", *([4000, -4000] * 800))
libre, musica, agenda = [True], [False], []
ia = brooh_ia.BroohIA({}, "Segoe UI", puede_oir=lambda: libre[0], hay_musica=lambda: musica[0], en_su_lugar=lambda: True,
                      herramientas=lambda d: agenda.append(d) or {"pendientes": "Mañana entregas Historia secreta."}.get(d["cual"], "Listo, anotado."))
ia.reloj_llamada.stop()
chat, n, oido = ia.chat, ia.nucleo, ia.nucleo.oido
n.ajustes.update(activada=True, oye_brooh=True, bienvenida_vista=True, modo="local", solo_mi_voz=False)
n.memoria.aprender("me llamo Rigoberto y estudio Arquitectura")
escrito, preguntas, titulos = [], [], []
chat.dice.connect(lambda quien, texto: escrito.append((quien, texto)))
chat.pregunta.connect(lambda tarjeta, titulo: (preguntas.append(tarjeta), titulos.append(titulo)))


def llamar(antes=b"", dudosa=False):
    """«Oye Brooh»: lo mismo que hace el oído al reconocerlo."""
    oido.__dict__.update(oyendo=True, por_llamada=True, dudosa=dudosa, datos=bytearray(antes))
    ia.al_llamado()


def conectar(antes=b"", acepta=True):
    llego.clear()
    cuantas = len(conexiones)
    llamar(antes)
    espera(lambda: len(conexiones) > cuantas and llego)
    saludo = llego.pop(0)["setup"]
    if acepta:
        google(setupComplete={})
        espera(lambda: chat.vivo.lista)
    return saludo


# ---------- apagada de fábrica, y sin clave o sin tus 18 años no se conecta ----------
assert brooh_ia.AJUSTES_POR_DEFECTO["en_vivo"] is False
n.clave = CLAVE
assert not chat.puede_en_vivo()
n.ajustes["en_vivo"] = True
assert not chat.puede_en_vivo(), "falta confirmar la edad"
n.ajustes["mayor_de_edad"], n.clave = True, ""
assert not chat.puede_en_vivo(), "falta la clave"
llamar()
pasan(0.1)
assert not conexiones and not chat.en_vivo() and ia.platica_hasta > 0
ia.terminar_platica()
n.clave = CLAVE
panel = brooh_ia.PanelVoz(n)
assert panel.con_gemini.isChecked() and not panel.con_brooh.isChecked() and not panel.de_gemini.isHidden() and panel.falta_clave.isHidden()
for modo, cierto in (("local", True), ("auto", False), ("nube", False)):                # «sin internet» solo si es cierto
    n.ajustes["modo"] = modo
    panel.pintar()
    assert ("sin internet" in panel.con_brooh.accessibleName()) == cierto, modo
n.ajustes["modo"] = "local"
panel.con_brooh.click()
assert panel.de_gemini.isHidden() and n.ajustes["en_vivo"] is False, "sus avisos salen solo si lo eliges"
assert not chat.puede_en_vivo()
n.clave = ""
panel.con_gemini.click()
assert not panel.falta_clave.isHidden() and not chat.puede_en_vivo(), "sin clave te contesta el de tu PC"
n.clave = CLAVE
panel.pintar()
assert panel.falta_clave.isHidden() and chat.puede_en_vivo()
print("Apagada de fábrica: bien", flush=True)

# ---------- eliges tu micrófono: vale para los dos, y si lo desconectas usa el de tu PC ----------
class Micro(QObject):
    """El de los audífonos o el de la laptop: no graba nada."""
    readyRead = Signal()

    def __init__(self, nombre):
        super().__init__()
        self.nombre = nombre

    description = lambda self: self.nombre
    sampleRate = lambda self: 16000 if self.nombre == "Audífonos" else 48000          # los inalámbricos, como un teléfono
    preferredFormat = lambda self: self
    isNull = lambda self: False
    isFormatSupported = lambda self, formato: True


class Medios(QObject):
    audioInputsChanged = Signal()
    todos, vivos = [], []

    def __init__(self, padre=None):
        super().__init__(padre)
        self.vivos.append(self)

    audioInputs = staticmethod(lambda: Medios.todos)
    defaultAudioInput = staticmethod(lambda: Medios.todos[0])


class Fuente(QObject):
    def __init__(self, micro, formato, padre):
        super().__init__(padre)
        self.micro = micro

    start = lambda self: self.micro
    stop = lambda self: None


laptop, audifonos = Micro("Laptop"), Micro("Audífonos")
def conectados(*cuales):
    Medios.todos = list(cuales)
    for m in Medios.vivos:
        m.audioInputsChanged.emit()


with patch.object(QtMultimedia, "QMediaDevices", Medios), patch.object(QtMultimedia, "QAudioSource", Fuente), patch.object(en_vivo, "QAudioSource", Fuente):
    conectados(laptop, audifonos)
    panel.medios = None                                                                # hasta aquí veía los de verdad
    panel.pintar()
    nombres = lambda: [panel.microfonos.itemText(i) for i in range(panel.microfonos.count())]
    assert nombres() == ["El que usa tu PC", "Laptop", "Audífonos"] and panel.microfonos.currentIndex() == 0
    otro = brooh_voz.Oido()
    otro._cerrar_micro = lambda: oido_cierra(otro)
    abre = lambda: (oido_abre(otro), otro.reloj.stop(), setattr(otro, "vigilando", True)) and otro.fuente.micro
    assert abre() is laptop
    panel.microfonos.setCurrentIndex(2)
    assert n.ajustes["microfono"] == oido.microfono == "Audífonos"
    otro.microfono = "Audífonos"
    otro.revisar_microfono()
    assert brooh_voz._MICRO == {"nombre": "Laptop", "telefono": False}
    assert otro.fuente is None and not otro.vigilando and abre() is audifonos          # lo suelta, y al volver a abrirlo ya es el nuevo
    conectados(laptop, audifonos, Micro("Otro"))
    assert otro.vigilando, "soltó el micrófono sin necesidad"
    conectados(laptop)                                                                 # se apagaron los audífonos
    assert brooh_voz._MICRO == {"nombre": "Audífonos", "telefono": True}
    assert not otro.vigilando and abre() is laptop and nombres() == ["El que usa tu PC", "Laptop", "Audífonos, desconectado"]
    assert panel.microfonos.currentData() == n.ajustes["microfono"] == "Audífonos"      # tu elección no se pierde
    conectados(laptop, audifonos)
    assert not otro.vigilando and abre() is audifonos and nombres()[2] == "Audífonos"     # volvieron
    otro.vigilando, otro.oyendo = False, True                                          # tocaste el micrófono y estás hablando: no te corta
    conectados(laptop)
    assert otro.fuente is not None
    otro.oyendo = False
    conectados(laptop, audifonos)
    vivo = en_vivo.EnVivo()
    vivo.microfono = "Audífonos"
    assert abrir_de_verdad(vivo) and vivo.fuente.micro is audifonos
    vivo._cerrar_micro()
    # ---------- le enseñas tu voz con cada uno ----------
    with patch.object(brooh_voz, "descarga_lista", lambda que: True), patch.object(brooh_voz, "huella_de_voz", lambda datos: numpy.array([1.0, 0.0])):
        brooh_voz.guardar_mi_voz([FUERTE * 3], "Laptop")
        tarjeta = brooh_ia.TarjetaMiVoz(n)                                             # el elegido son los audífonos
        assert "Falta" in tarjeta.estado.text() and tarjeta.empezar.text() == "Enseñarle mi voz"
        ia.al_dudar()
        assert "Con este micrófono" in escrito[-1][1]
        n.oido.abierto, tarjeta.grabando, tarjeta.grabaciones = "Audífonos", True, [FUERTE * 3] * 2
        tarjeta.al_grabar(FUERTE * 3)
        espera(lambda: not tarjeta.grabando)
        assert brooh_voz.conoce_tu_voz_con("Audífonos") and "este micrófono" in tarjeta.estado.text() and tarjeta.empezar.text() == "Enseñársela otra vez"
        ia.al_dudar()
        assert "No reconocí tu voz" in escrito[-1][1]
        panel.microfonos.setCurrentIndex(1)
        assert "este micrófono" in tarjeta.estado.text()
        conectados(Micro("Nuevo"), laptop, audifonos)
        panel.microfonos.setCurrentIndex(0)
        assert "Falta" in tarjeta.estado.text()
        panel.microfonos.setCurrentIndex(panel.microfonos.findData("Audífonos"))
        tarjeta.deleteLater()
print("Elegir el micrófono: bien", flush=True)

# ---------- platicando, una frase que no reconoce no se pierde en silencio ----------
def ajena(volumen=900):
    oido.fuerzas = [volumen]
    oido.hilo = types.SimpleNamespace(resultado="", ajena=True)
    antes = len(escrito)
    oido._al_leer(oido.hilo)
    return [texto for _, texto in escrito[antes:]]
ia.empezar_platica()
oido.interrumpiendo = oido.dudosa = False
assert ajena() == ["No reconocí tu voz. Dímelo otra vez"] and ia.platica_hasta
assert ajena() == [], "con la tele prendida no pararía de avisar"
ia.sigue_platica()                                         # te reconoció: si vuelve a fallar, avisa otra vez
assert ajena(60) == ["No reconocí tu voz. Dímelo más fuerte"], "te pide repetirlo, y repetido igual de bajito ya no cuenta"
oido.con_fondo = 0.0
ia.sigue_platica()
oido.interrumpiendo = True
assert ajena() == [], "mientras él habla puede ser su propia voz"
oido.interrumpiendo = False
with patch.object(ia, "hay_musica", lambda: True):
    assert ajena() == [], "la letra de una canción también suena a voz"
ia.terminar_platica()
assert ajena() == []
print("Avisar que no te reconoció: bien", flush=True)

# ---------- lo llaman y no es seguro que seas tú: a Google no le llega nada hasta comprobarlo ----------
llamar(FUERTE, dudosa=True)
pasan(0.1)
assert not conexiones and not chat.en_vivo(), "se abrió con la voz de cualquiera"
oido._cerrar_micro()
oido.dudo.emit()
pasan(0.1)
assert not conexiones and not ia.platica_hasta and not oido.dudosa and "No reconocí tu voz" in escrito[-1][1]
llamar(FUERTE, dudosa=True)
oido._cerrar_micro()
oido.escuchado.emit("pon música")                          # sí eras tú: se abre, con lo que acabas de decir
espera(lambda: llego)
google(setupComplete={})
espera(lambda: len(llego) == 2)
assert base64.b64decode(llego[1]["realtimeInput"]["audio"]["data"]) == FUERTE and not oido.dudosa
chat.vivo.colgar()
espera(lambda: not chat.en_vivo())
ia.terminar_platica()
print("Comprobar que eres tú: bien", flush=True)

# ---------- «Oye Brooh, …»: lo que ya dijiste llega cuando Google acepta, ni antes ni repetido ----------
llego.clear()
llamar(FUERTE)
espera(lambda: llego)
saludo = llego[0]["setup"]
assert chat.vivo.microfono == "Audífonos", "Gemini no usa el micrófono que elegiste"
chat.vivo._al_oir(FUERTE)
pasan(0.1)
assert len(llego) == 1, "salió tu voz antes de tiempo"
assert saludo["model"] == "models/gemini-4-live" and saludo["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"] == "Puck"
assert "Rigoberto" not in json.dumps(saludo, ensure_ascii=False) and "Arquitectura" not in json.dumps(saludo, ensure_ascii=False), "lo que aprendió de ti no va a la nube"
funciones = {f["name"]: f for f in saludo["tools"][0]["functionDeclarations"]}
assert "parameters" not in funciones["tomar_captura"] and funciones["mirar"]["parameters"]["type"] == "OBJECT"
assert funciones["abrir"]["parameters"]["properties"]["que"]["type"] == "STRING" and set(funciones) == set(brooh_ia.COMO_ORDEN) | {"despedirse"}
google(setupComplete={})
espera(lambda: len(llego) == 2)
assert base64.b64decode(llego[1]["realtimeInput"]["audio"]["data"]) == FUERTE * 2 and ia.en_platica()
llego.clear()
assert chat.estado_brooh()[0] == "escuchando" and not oido.oyendo
ia.revisar_llamada()
assert not oido.vigilando, "el otro oído no debe abrir el micrófono al mismo tiempo"

# ---------- contesta: se ve al ritmo de su voz, no se oye a sí mismo, y queda en el chat ----------
oye(" hola")
oye(" Brooh")
dice("¡Qué onda! ", fin=False)
espera(lambda: chat.vivo.sonando())
assert chat.estado_brooh()[0] == "hablando" and ia.frase_que_suena() == "¡Qué onda!" and ("tu", "hola Brooh") in escrito
llego.clear()
chat.vivo._al_oir(FUERTE)
espera(lambda: llego)
assert not any(base64.b64decode(llego[-1]["realtimeInput"]["audio"]["data"])), "se mandó su propio eco"
dice("¿Cómo vas?")
espera(lambda: not chat.vivo.sonando())
assert [(m["rol"], m["texto"], m["cerebro"]) for m in n.memoria.mensajes[-2:]] == [("tu", "hola Brooh", None), ("brooh", "¡Qué onda! ¿Cómo vas?", "nube")]
print("Conectar y platicar: bien", flush=True)

# ---------- lo interrumpes: se calla al momento, sin esperar a Google ----------
brooh_voz.descarga_lista = lambda que: True
brooh_voz.aprender_su_voz = lambda *a: None
quien = [False]
brooh_voz.te_interrumpe = lambda datos: quien[0]
dice("Te cuento una historia muy larga. ", 5, fin=False)
espera(lambda: chat.vivo.sonando())
for _ in range(10):
    chat.vivo._al_oir(FUERTE)
    pasan(0.05)
assert chat.vivo.sonando(), "su eco lo calló"
quien[0] = True
llego.clear()
for _ in range(40):
    chat.vivo._al_oir(FUERTE)
    pasan(0.05)
    if not chat.vivo.cola:
        break
assert not chat.vivo.cola, "no se calló"
espera(lambda: any(any(base64.b64decode(m["realtimeInput"]["audio"]["data"])) for m in llego))      # y a Google le llega lo que le dijiste encima
dice("esto ya no se oye", 1, fin=False)
pasan(0.2)
assert not chat.vivo.cola, "siguió con lo que ya le habías cortado"
google(serverContent={"interrupted": True})
google(serverContent={"turnComplete": True})
oye("mejor otra cosa")
dice("Va.")
espera(lambda: chat.vivo.sonando())
espera(lambda: not chat.vivo.sonando())
quien[0] = False
print("Interrumpirlo: bien", flush=True)

# ---------- lo que hace en tu PC: las mismas órdenes y los mismos permisos ----------
llego.clear()
assert pide("abrir", que="YouTube") == "Listo, abrí YouTube." and hechas == ["Abrir YouTube"]
n.ajustes["permiso_acciones"] = "nunca"                    # ni así hace lo que no quedó claro sin que toques Sí: pudo decirlo un video
assert "Todavía no está hecho" in pide("cerrar_programa", nombre="el juego") and hechas == ["Abrir YouTube"] and len(preguntas) == 1
preguntas[0].decidir.emit(False)
assert "cerré Chrome" in pide("cerrar_programa", nombre="Chrome") and hechas == ["Abrir YouTube", "Cerrar Chrome"] and len(preguntas) == 1
assert pide("minimizar_todo") == "Listo, todo abajo." and hechas.pop() == "Minimizar todo"
assert "batería" in pide("mirar", que="bateria")
for que in ("apagar", "reiniciar", "suspender"):           # se puede perder algo sin guardar: nunca sin tu Sí
    assert "Todavía no está hecho" in pide("apagar_pc", que=que) and titulos[-1] == f"{que.capitalize()} la computadora"
    preguntas[-1].decidir.emit(False)
pasan(0.1)
assert len(hechas) == 2 and "No se pudo" in pide("apagar_pc", que="formatear")
assert "anotado" in pide("anotar", que="ensayo de historia", cuando="el viernes") and agenda[-1]["cual"] == "tarea"
respuesta = pide("mirar", que="pendientes")
assert "secreta" not in respuesta and "pantalla" in respuesta, "tus tareas se fueron a la nube"
escrito.clear()
dice("Ahí los tienes.")
espera(lambda: ("brooh", "Mañana entregas Historia secreta.") in escrito)
assert "No se pudo" in pide("formatear_disco") and "No se pudo" in pide("abrir")
n.ajustes["acciones"] = False
assert "apagó" in pide("abrir", que="YouTube") and len(hechas) == 2
n.ajustes["acciones"] = True
assert not dichas, "hablaron dos voces a la vez"
print("Tus acciones: bien", flush=True)

# ---------- «adiós»: se despide, cuelga y vuelve a esperar su nombre ----------
oye("bueno, adiós")
dice("Nos vemos.")
espera(lambda: not chat.en_vivo())
pasan(0.1)
assert chat.vivo.micro is None and not chat.vivo.clave and oido.vigilando and not ia.platica_hasta and n.memoria.mensajes[-1]["texto"] == "Nos vemos."
oye_ruido = lambda: (chat.vivo._al_oir(FUERTE), pasan(0.05))
conectar()                                                 # después de tu adiós ya no le llega nada, y la tele no lo detiene
oye("Bueno, hasta")
oye(" luego, Brooh")
pasan(1.2)
llego.clear()
for _ in range(4):
    oye_ruido()
    oye(" y en otras noticias")
assert chat.en_vivo() and llego and not any(any(base64.b64decode(m["realtimeInput"]["audio"]["data"])) for m in llego), "siguió mandando tu voz"
dice("¡Hasta luego!")
espera(lambda: not chat.en_vivo(), 3)
assert [m["texto"] for m in n.memoria.mensajes[-2:]] == ["Bueno, hasta luego, Brooh", "¡Hasta luego!"] and oido.vigilando and not ia.platica_hasta
conectar()                                                 # Google no contesta, o se alarga: cuelga igual
oye("adiós")
espera(lambda: not chat.en_vivo(), 5)
conectar()
oye("adiós")
en_vivo.PARA_DESPEDIRSE, antes = 1.5, en_vivo.PARA_DESPEDIRSE
dice("Antes de que te vayas te cuento algo larguísimo. ", 6, fin=False)
espera(lambda: not chat.en_vivo(), 3)
en_vivo.PARA_DESPEDIRSE = antes
conectar()                                                 # empezaba como un adiós, pero era otra cosa
oye("Ya me voy")
oye(" a bañar, recuérdame en diez minutos")
dice("Va, yo te aviso.")
pasan(1.5)
assert chat.en_vivo() and not chat.vivo.se_va
n.ajustes["acciones"] = False                              # con las palabras que sea: Google también puede terminarla
assert "Despídete" in pide("despedirse")
n.ajustes["acciones"] = True
dice("¡Chao!")
espera(lambda: not chat.en_vivo(), 3)
assert oido.vigilando and not ia.platica_hasta
conectar()
oye("ya no me escuches")
espera(lambda: not chat.en_vivo())
assert n.ajustes["oye_brooh"] is False
n.ajustes["oye_brooh"] = True
conectar()                                                 # si pone música, cuelga: si no, le estaría oyendo la canción
pide("poner_musica", que="despacito")
dice("Ahí va.")
espera(lambda: not chat.en_vivo())
conectar()                                                 # un juego o la PC bloqueada: se cierra
libre[0] = False
ia.revisar_llamada()
assert not chat.en_vivo()
libre[0] = True
conectar()                                                 # nadie habla: no se queda abierto
en_vivo.SIN_HABLAR = 0.3
espera(lambda: not chat.en_vivo())
en_vivo.SIN_HABLAR = 60
conectar()                                                 # la × junto a él
ia.dejar_de_platicar()
assert not chat.en_vivo()
print("Despedirse: bien", flush=True)

# ---------- una emergencia no la contesta Google ----------
conectar()
dichas.clear()
oye("ya no quiero vivir")
espera(lambda: dichas)
assert not chat.en_vivo() and "800 911 2000" in dichas[-1]
assert [m["texto"] for m in n.memoria.mensajes].count("ya no quiero vivir") == 1

# ---------- si Google falla, sigue el Brooh de tu PC y no lo vuelve a intentar un rato ----------
for codigo, acepta, motivo in ((QWebSocketProtocol.CloseCode.CloseCodePolicyViolated, False, "Google no aceptó tu clave."),
                               (QWebSocketProtocol.CloseCode.CloseCodePolicyViolated, True, "Se cortó la conexión con Google."),
                               (QWebSocketProtocol.CloseCode.CloseCodeBadOperation, True, "Google llegó a su límite por ahora.")):
    conectar(acepta=acepta)
    dichas.clear()
    conexiones[-1].close(codigo, f"API key {CLAVE} not valid")
    espera(lambda: dichas)
    assert dichas == [f"{motivo} Sigo yo, desde tu PC."] and ia.platica_hasta > 0
    cuantas = len(conexiones)
    llamar()
    pasan(0.1)
    assert len(conexiones) == cuantas and not chat.en_vivo(), "no debe insistir"
    chat.vivo.no_antes = 0.0
puerto = servidor.serverPort()
servidor.close()                                           # sin internet
dichas.clear()
llamar()
espera(lambda: dichas, 12)
assert dichas == ["No pude conectar con Google. Sigo yo, desde tu PC."] and not chat.en_vivo(), dichas
assert CLAVE not in diario.getvalue() and "Historia" not in diario.getvalue(), "el diario no guarda tu clave ni lo que dijeron"
ia.cerrar()
print("Si falla: bien", flush=True)
print("Todo bien: la plática en vivo funciona.", flush=True)
sys.exit()
