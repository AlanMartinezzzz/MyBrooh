"""Revisa lo más delicado (privacidad, PDF, ajustes, órdenes y distracciones) sin tocar tu ~/.brooh:
python prueba_basica.py"""
import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts")
(casa / ".brooh").mkdir()
from main import *
import brooh_ia as ia
import config as modulo_config
import enfoque
import herramientas_pdf as hp
import llavero_de_mentira
import ventanas as modulo_ventanas
from brooh_acciones import entender, sacar_duracion
import pptx
import shiboken6
from pypdf import PdfReader

app = QApplication([])

# ---------- privacidad ----------
DIFICIL = "Analiza con detalle las ventajas y desventajas de trabajar desde casa para una empresa"


def tu(texto): return {"rol": "tu", "texto": texto}
def brooh(texto, cerebro): return {"rol": "brooh", "texto": texto, "cerebro": cerebro}
def a_la_nube(*mensajes): return [m["texto"] for m in ia.mensajes_para_cerebro("", list(mensajes), "nube")[1]]


assert a_la_nube(tu("hola"), brooh("¡hola!", "local"), tu("mi contraseña es gato123"), brooh("ok", "local"), tu(DIFICIL)) \
    == ["hola", "¡hola!", DIFICIL]                                       # lo privado se queda, con su respuesta
assert a_la_nube(tu("¿cuál era?"), brooh("tu contraseña es gato123", "local"), tu(DIFICIL)) == [DIFICIL]
assert a_la_nube(tu("mi pin es 1234"), tu(DIFICIL)) == [DIFICIL]         # sin respuesta también
assert a_la_nube(brooh("gato123", "local"), tu(DIFICIL)) == [DIFICIL]    # una respuesta suelta no se puede revisar
assert a_la_nube(tu("mi pin es 1234"), brooh("ok", "nube"), tu("sigue")) == ["mi pin es 1234", "ok", "sigue"]
assert a_la_nube(tu("mi pin es 1234")) == ["mi pin es 1234"]             # tu último mensaje: ya diste permiso
assert len(ia.mensajes_para_cerebro("", [tu("mi pin es 1"), tu("b")], "local")[1]) == 2
memoria = SimpleNamespace(perfil={}, recuerdos=["mi pin es 1234", "me gusta el mate"], aprendido=[], documentos_de_la_conversacion=list)
assert "1234" in ia.instrucciones(memoria, "local")[0]
assert "1234" not in ia.instrucciones(memoria, "nube")[0] and "mate" in ia.instrucciones(memoria, "nube")[0]


def reintentar(cerebro, modo="auto"):
    """Qué cerebro responde al tocar «Reintentar» después de que falló ese cerebro."""
    usados = []
    ia.ChatIA.reintentar(SimpleNamespace(
        ultima=(DIFICIL, None), hilo=None, cerebro=cerebro, motivo="", memoria=SimpleNamespace(mensajes=[tu(DIFICIL)]),
        boton_reintentar=SimpleNamespace(hide=lambda: None), quitar_mensaje_actual=lambda: None,
        nucleo=SimpleNamespace(ajustes={"modo": modo}, estado_local=lambda: "listo", hay_clave=True),
        responder=lambda texto, mostrar, cual, *_, **__: usados.append(cual)))
    return usados


assert reintentar("local") == ["local"]                                  # elegiste tu PC: nunca pasa a la nube
assert reintentar("nube") == ["nube"] and reintentar("nube", modo="local") == ["local"]


def con_documento(texto, hay_pc=True, modo="auto"):
    """Con «No volver a preguntar» marcado, ¿qué pasa al mandar esta pregunta con este documento? Dos veces seguidas."""
    pasos = []
    chat = SimpleNamespace(
        hilo=None, documentos_permitidos=set(), no_preguntar=ia.QCheckBox(), tarjeta_nube=ia.QWidget(), campo=ia.QWidget(),
        memoria=SimpleNamespace(documentos_de_la_conversacion=lambda: [{"id": "d", "letras": len(texto)}], texto_documento=lambda _: texto),
        nucleo=SimpleNamespace(activada=True, hay_clave=True, estado_local=lambda: "listo" if hay_pc else "falta",
                               ajustes={"modo": modo, "preguntar_nube": False}),
        responder=lambda texto, mostrar, cerebro, motivo: pasos.append(cerebro))

    def pedir_permiso(*pendiente):
        pasos.append("pregunta")
        chat.pendiente = pendiente
        ia.ChatIA.decidir_nube(chat, "nube")
    chat.pedir_permiso_nube = pedir_permiso
    for _ in range(2):
        ia.ChatIA.preguntar(chat, "¿Qué dice?")
    return pasos


for caso in ({}, {"hay_pc": False}, {"modo": "nube"}):
    assert con_documento("Historial médico. " * 1000, **caso) == ["pregunta", "nube", "nube"], caso    # avisa una vez por documento
    assert con_documento("El gato come pescado. " * 1000, **caso) == ["nube", "nube"], caso
assert con_documento("Historial médico") == ["local", "local"]          # no sale de tu PC: no hay nada que preguntar
antes = time.perf_counter()
assert not ia.es_privado("a" * 300_000) and time.perf_counter() - antes < 5     # un texto sin espacios no la atasca
assert ia.es_privado("escribe a ana.lopez+x@correo.com.mx")
print("Privacidad: bien", flush=True)

# ---------- Brooh IA busca en internet lo que no sabe (sin salir a internet: las páginas son de mentira) ----------
import internet
assert internet.hace_falta("¿Quién ganó el partido de ayer?") and internet.hace_falta("¿Cuánto mide la Torre del Reformador?")
assert not any(map(internet.hace_falta, ("hola", "ponme un video", "¿Cómo estás?", "Resume esto", "dato " * 80)))
assert internet.no_supo("No tengo información actualizada sobre eso") and not internet.no_supo("Canberra es la capital")
NOTICIAS = (b"<rss><channel><item><title>La Torre del Reformador cumple 90 - Prensa Libre</title><source>Prensa Libre</source>"
            b"<link>https://x.com/a</link><pubDate>Thu, 17 Dec 2026 10:00:00 GMT</pubDate></item><item><title>Otra cosa - Medio"
            b"</title><source>Medio</source><link>https://x.com/b</link><pubDate>x</pubDate></item></channel></rss>")
PAGINA = {"query": {"pages": {"1": {"pageid": 1, "index": 1, "title": "Torre del Reformador", "fullurl": "https://es.wikipedia.org/t",
                                    "extract": "La Torre del Reformador mide 71,85 m."}}}}


def de_mentira(url, otra_vez=True):
    if "news.google" in url:
        return NOTICIAS
    if "generator=search" in url:
        return json.dumps(PAGINA).encode()
    raise OSError("sin internet")                           # lo demás falla: lo que ya encontró no se pierde


internet._bajar = de_mentira
hallado = internet.buscar("¿Cuánto mide la Torre del Reformador?")
assert hallado[0]["sitio"] == "Wikipedia: Torre del Reformador" and "71,85" in hallado[0]["texto"]
assert [n["sitio"] for n in hallado[1:]] == ["Prensa Libre"]                    # la que no habla de eso se queda fuera
assert "71,85" in internet.para_el_cerebro(hallado, "local") and internet.fuentes(hallado).startswith("[Wikipedia")
puede = lambda **ajustes: ia.NucleoIA.puede_buscar(SimpleNamespace(ajustes=ajustes))
assert puede(modo="auto") and not puede(modo="local") and not puede(modo="auto", internet=False)     # «Solo mi PC» nunca sale
assert ia.sin_ordenes("Hola [[BUSCAR: torre]]") == "Hola" and ia.PATRON_BUSCAR.search("[[BUSCAR: torre]]")[1] == "torre"
assert ia.formulas_legibles(r"Ley: $I = \frac{V}{R}$ y `\frac{a}{b}`") == r"Ley: I = V / R y `\frac{a}{b}`"
assert ia.formulas_legibles("Cuesta $20 y $30 = $50") == "Cuesta $20 y $30 = $50"
assert ia.es_de_razonar("Tengo 3 manzanas y compro el doble, ¿cuántas tengo?") and ia.es_de_razonar("¿Cuál es la derivada de x^3?")
assert ia.es_de_razonar("¿Cuánto es doce por ocho?") and not ia.es_de_razonar("¿por qué el cielo es azul?")
assert not any(map(ia.es_de_razonar, ("hola", "Explícame la ley de Ohm", "resume este texto de 2024")))     # pensar tarda: solo cuentas
assert ia.cerebro_por_id("qwen3.5:4b")["piensa"] and not ia.cerebro_por_id("qwen2.5:14b").get("piensa")
print("Internet: bien", flush=True)

# ---------- Mi PC / Investigar ----------
import brooh_acciones as ba
for frase, tipo in (("mi compu va muy lenta", "doctor"), ("optimiza mi pc", "doctor"), ("cierra discord", "cerrar"),
                    ("quita steam del inicio", "inicio"), ("baja el brillo", "brillo"), ("pon el modo oscuro", "tema"),
                    ("abre los ajustes del wifi", "ajustes"), ("como va mi pc", "limpieza")):
    assert entender(frase).tipo == tipo, frase
assert entender("cierra la sesion") is None and entender("abre ajustes de cohetes").tipo != "ajustes"   # solo secciones conocidas
assert not entender("cierra discord").permiso and entender("quita steam del inicio").permiso     # cerrar se hace al decirlo; lo del inicio pregunta
assert entender("quita el modo oscuro").datos == {"oscuro": False}
ejemplos = {"nombre": "Discord", "nivel": 40, "direccion": "bajar", "activar": False, "accion": "siguiente",
            "seccion": "wifi", "que": "Spotify", "minutos": 45, "cual": "celular", "cuando": "mañana"}
for herramienta in ia.HERRAMIENTAS_PC:                  # cada herramienta del cerebro es una orden que Brooh entiende
    funcion = herramienta["function"]
    argumentos = {c: ejemplos[c] for c in funcion["parameters"]["properties"]}
    orden = ia.orden_de({"function": {"name": funcion["name"], "arguments": argumentos}})
    assert entender(orden) is not None, (funcion["name"], orden)
assert ia.orden_de({"function": {"name": "borrar_todo", "arguments": {}}}) is None                # inventada: nada
assert ia.orden_de({"function": {"name": "abrir", "arguments": {}}}) is None                      # incompleta: nada
assert ia.orden_de({"function": {"name": "abrir", "arguments": '{"que": "[[x]] YouTube"}'}}) == "abre x YouTube"
sistema = ia.instrucciones(ia.Memoria(), "nube", True, False)[0]
assert ia.SIN_ORDENES in sistema and ia.ORDENES_PARA_LA_PC[1] not in sistema                                # «Investigar» no toca tu PC
assert internet.hace_falta("¿Quién inventó la bombilla?", "local", True)                          # «Investigar» busca todo
assert not internet.hace_falta("¿Cómo se llama mi perro?", "local", True)
assert ba.parecido("edge", "MicrosoftEdgeAutoLaunch_58F0") and not ba.parecido("ed", "Edge")
for frase in ("revisa el estado de mi pc", "checa mi compu", "que tiene mi pc"):
    assert entender(frase).tipo == "doctor", frase
assert entender("revisa el codigo de mi pc") is None                                              # eso es para el cerebro
assert ia.es_de_tu_pc("¿Por qué mi compu se calienta?") and ia.es_de_tu_pc("baja el brillo porfa")  # pasa solo a «Mi PC»
assert not ia.es_de_tu_pc("¿Qué es la fotosíntesis?") and not ia.es_de_tu_pc("¿Qué puedes hacer?")
assert not internet.hace_falta("¿Qué puedes hacer?", "local", True)                              # preguntas a Brooh: no se buscan
assert ia.LO_QUE_PUEDE in ia.instrucciones(ia.Memoria(), "local", False, True)[0]                  # sabe lo que puede hacer
print("Mi PC: bien", flush=True)

# ---------- Permiso, nube segura, vigilar tu PC y voz ----------
import brooh_voz
cerrar, abrir, hora = entender("quita discord del inicio"), entender("abre youtube"), entender("que hora es")
assert ia.hay_que_preguntar(cerrar) and not ia.hay_que_preguntar(abrir)                          # «Solo si es importante o duda»
assert ia.hay_que_preguntar(abrir, "cambios", del_cerebro=True)                                   # lo que propone el cerebro
assert ia.hay_que_preguntar(abrir, "siempre") and not ia.hay_que_preguntar(hora, "siempre")       # la hora solo se dice
assert not ia.hay_que_preguntar(cerrar, "nunca") and not ia.hay_que_preguntar(abrir, "nunca", del_cerebro=True)
assert ia.hay_que_preguntar(abrir, "nunca", del_cerebro=True, con_documentos=True)                # un documento puede traer órdenes
assert ia.AJUSTES_POR_DEFECTO["permiso_acciones"] == "cambios"
for texto, tapado in (("escribe a ana.lopez@gmail.com", "escribe a [correo]"),
                      ("mi cel es +52 55 1234 5678", "mi cel es [teléfono]"),
                      ("pagué con 4152 3134 5678 9012", "pagué con [tarjeta]"),
                      ("mi contraseña es gato123", "mi contraseña es [contraseña]"),
                      ("password: Abc!99 y ya", "password: [contraseña] y ya")):
    assert ia.tapar_datos(texto) == tapado, (texto, ia.tapar_datos(texto))
for texto in ("2 + 2", "de 1990-2000", "pi es 3.1416", "llamé a las 10:30"):                       # lo normal no cambia
    assert ia.tapar_datos(texto) == texto, texto
assert ba.aviso_de_pc(8, [], []) and "disco" in ba.aviso_de_pc(8, [], [])[0]
nuevo = ba.aviso_de_pc(50, [{"clave": "Discord", "nombre": "Discord"}], [])
assert nuevo and "Discord" in nuevo[0]
assert ba.aviso_de_pc(50, [{"clave": "Discord", "nombre": "Discord"}], None) is None             # la 1.ª vez solo aprende
assert ba.aviso_de_pc(50, [{"clave": "Discord", "nombre": "Discord"}], ["Discord"]) is None
frases, hasta = brooh_voz.frases_listas("Hola, soy Brooh y te ayudo con tu computadora. Ahora reviso la memo")
assert frases == "Hola, soy Brooh y te ayudo con tu computadora." and hasta == len(frases)
assert brooh_voz.frases_listas("Corto. Más") == ("", 0)                                            # muy poco: espera
assert "print" not in brooh_voz.frases_listas("Mira este ejemplo de código que te dejo aquí:\n```\nprint(1). otra cosa. y")[0]
assert "HACER" not in brooh_voz.frases_listas("Lo puedo hacer yo ahora mismo, sin problema.\n[[HACER: abre yo")[0]
assert brooh_voz.frases_listas("Primera frase larga de verdad para hablar. Segunda frase que también es bastante larga. Y", 42) \
    == (" Segunda frase que también es bastante larga.", 87)                                                  # sigue desde donde iba
for titulo, ayuda, orden in ia.SUGERENCIAS:                 # cada botón de la bienvenida hace algo de verdad
    assert orden in ("resumir", "investigar") or entender(orden) is not None, orden
assert entender("Abre los ajustes del wifi").tipo == "ajustes"                                   # el botón de Mac
assert ia.QUE_PUEDES.fullmatch(ba.normalizar("¿Qué puedes hacer?")) and ia.QUE_PUEDES.fullmatch("y que mas puedes hacer")
assert not ia.QUE_PUEDES.fullmatch(ba.normalizar("¿Qué puedes hacer con Excel?"))                # eso lo responde el cerebro
dichas = []                                                 # el chat habla mientras escribe (sin abrir ventanas)
memoria_falsa = SimpleNamespace(actual="charla")
chat = SimpleNamespace(nucleo=SimpleNamespace(ajustes={"voz_habla": "cuando_hablo"}, voz=SimpleNamespace(seguir=dichas.append)),
                       por_voz=True, dicho=0, hablado=0, memoria=memoria_falsa, conversacion_pregunta="charla",
                       conectar_oido=lambda: None, respuesta_actual="", en_su_lugar=lambda: False)
chat.en_vivo, chat.toca_hablar = lambda: False, lambda: ia.ChatIA.toca_hablar(chat)
for trozo in ("Claro, te explico cómo funciona la memoria de tu", " computadora. La RAM guarda lo que usas", " ahora mismo. Y"):
    chat.respuesta_actual += trozo
    ia.ChatIA.hablar_mientras_escribe(chat)
assert dichas == ["Claro, te explico cómo funciona la memoria de tu computadora."]               # habla antes de terminar
ia.ChatIA.hablar_mientras_escribe(chat, chat.respuesta_actual + " el disco, lo que guardas.")
assert dichas[1] == " La RAM guarda lo que usas ahora mismo. Y el disco, lo que guardas."         # al final, lo que faltó
chat.por_voz, chat.dicho, chat.hablado, dichas[:] = False, 0, 0, []
ia.ChatIA.hablar_mientras_escribe(chat, "Otra frase bastante larga para que se pueda leer en voz alta.")
assert dichas == []                                                                              # escribiste: no lee
notas = []                                                  # lo detienes mientras despierta: no se queda «Despertando»
burbuja = SimpleNamespace(poner_espera=notas.append, poner_nota=notas.append)
chat = SimpleNamespace(reloj_pintar=SimpleNamespace(stop=lambda: None), memoria=memoria_falsa, conversacion_pregunta="charla",
                       pintar_trozos=lambda: None, hilo=SimpleNamespace(encontrado=[], cortada=False, parar=True, respaldo=False, no_entendio=False),
                       mensaje_actual=burbuja, boton_reintentar=SimpleNamespace(show=lambda: notas.append("reintentar")),
                       ofrecer_acciones=lambda _: None, en_su_lugar=lambda: False, cerebro="local", nucleo=SimpleNamespace(avisar_lentitud=lambda _: None))
ia.ChatIA.al_terminar(chat, "", 0.0)
assert notas == ["", "Lo detuviste.", "reintentar"], notas
notas[:] = []                                               # la nube tarda: avisa, nunca responde tu PC por su cuenta
burbuja.poner_texto, burbuja.poner_nota = notas.append, lambda nota, tipo: notas.append(nota)
chat.cerebro, chat.respuesta_actual, chat.responder = "nube", "", lambda *a, **k: notas.append("tu PC")
chat.nucleo = SimpleNamespace(estado_local=lambda: "listo")
ia.ChatIA.al_fallar(chat, "nube_lenta")
assert notas == list(ia.ERRORES["nube_lenta"]) + ["reintentar"], notas
assert ia.elegir_cerebro("auto", True, True, "hola, ¿qué hora es en Japón?") == ("nube", "investigar")   # Investigar: la nube
assert ia.elegir_cerebro("auto", True, True, "mi contraseña es gato123")[0] == "local"                   # lo privado no sale
assert ia.elegir_cerebro("auto", True, False, "hola") == ("local", "simple")                              # sin clave: tu PC
hilo, llamados = ia.HiloRespuesta("nube", "lite", "clave", "sistema", []), []   # lo difícil: el potente, y si no, el rápido


def gemini_falso(modelo, espera):
    llamados.append((modelo, espera))
    if modelo == "flash":
        raise TimeoutError("ocupado")
    yield "Hola"


hilo.potente, hilo.desde_gemini = "flash", gemini_falso
assert list(hilo.desde_nube()) == ["Hola"] and hilo.respaldo
assert llamados == [("flash", ia.ESPERA_POTENTE), ("lite", ia.ESPERA_NUBE)] and hilo.potente is None
print("Permiso, nube, PC y voz: bien", flush=True)

# ---------- un solo Brooh ----------
uno = tomar_candado()
assert uno and tomar_candado() is None                                   # el segundo no entra
threading.Timer(0.5, uno.close).start()
dos = tomar_candado(10)                                                  # al reiniciarse, espera a que el viejo termine
assert dos
dos.close()
abiertos = []
modulo_ventanas.QProcess = SimpleNamespace(startDetached=lambda programa, argumentos: abiertos.append(argumentos[1:]))
sys.argv[1:] = [ARGUMENTO_INICIO_WINDOWS, ARGUMENTO_REINICIO]
modulo_ventanas.reiniciar_brooh([ARGUMENTO_APARIENCIA])
assert abiertos == [[ARGUMENTO_REINICIO, ARGUMENTO_APARIENCIA]]
print("Un solo Brooh: bien", flush=True)

# ---------- ajustes ----------
ajustes = {**modulo_config.CONFIG_POR_DEFECTO, "estilo": "ruinas"}
guardar_config(ajustes)
assert cargar_config()["estilo"] == "ruinas" and [p.name for p in ARCHIVO_CONFIG.parent.glob("config*")] == ["config.json"]
fsync = os.fsync


def apagon(_):
    raise OSError("se fue la luz")


progreso = enfoque.ARCHIVO_PROGRESO
ia.guardar_json(ia.ARCHIVO_RECUERDOS, ["uno"])
modulo_config.escribir_json(progreso, ["uno"])
os.fsync = apagon
registro.disabled = True
guardar_config({**ajustes, "estilo": "relieve"})
ia.guardar_json(ia.ARCHIVO_RECUERDOS, ["dos"])
modulo_config.escribir_json(progreso, ["dos"])
os.fsync, registro.disabled = fsync, False
assert cargar_config()["estilo"] == "ruinas"                             # el archivo bueno sigue entero
assert ia.leer_json(ia.ARCHIVO_RECUERDOS, []) == enfoque.leer_json(progreso, []) == ["uno"]
registro.disabled = True                                                # una lista donde va tu progreso: Brooh entraba sin ojos
assert enfoque.leer_json(progreso, {"xp": 0}) == {"xp": 0} and ia.leer_json(ia.ARCHIVO_RECUERDOS, {}) == {}
registro.disabled = False

# ---------- el Llavero de Mac (de mentira) ----------
import shlex
import seguridad
llavero, comandos = {}, []


def security(comando, input="", **_):
    comandos.append(comando)
    orden = shlex.split(input) if comando[1] == "-i" else comando[1:]
    servicio = orden[orden.index("-s") + 1]
    if orden[0] == "add-generic-password" and servicio != "bloqueado":
        llavero[servicio] = orden[orden.index("-w") + 1]
    return SimpleNamespace(returncode=0 if servicio in llavero else 44, stdout=llavero.get(servicio, "") + "\n")


de_verdad = seguridad.sys, seguridad.subprocess
seguridad.sys = SimpleNamespace(platform="darwin")
seguridad.subprocess = SimpleNamespace(run=security, SubprocessError=seguridad.subprocess.SubprocessError)
clave = "ab cd'ef\"$1\\"
assert seguridad.guardar_clave_segura(clave, "Brooh Correo") == "llavero" and llavero == {"Brooh Correo": clave}
assert not any(clave in parte for comando in comandos for parte in comando)      # en la lista de procesos no se ve
try:
    seguridad.guardar_clave_segura(clave, "bloqueado")
    raise AssertionError("no avisó que el Llavero falló")
except OSError as error:
    assert clave not in str(error)
seguridad.sys, seguridad.subprocess = de_verdad
print("Ajustes: bien", flush=True)

# ---------- la voz natural ----------
import io
import tarfile
import threading
import types
import brooh_voz
import numpy
from unittest.mock import patch
(casa / "alterado.bz2").write_bytes(b"esto no es la voz")
try:
    brooh_voz.HiloDescargaVoz("voz")._bajar((casa / "alterado.bz2").as_uri(), casa / "supertonic-3.tar.bz2", "")
    raise AssertionError("aceptó una voz alterada")
except ValueError as error:
    assert "SHA-256" in str(error) and not list(casa.glob("supertonic-3*"))
# lo que se escribe no es lo que se dice
for escrito, dicho in (("Son las 3:45 p. m.", "Son las tres cuarenta y cinco de la tarde"), ("a la 1:05", "a la una cero cinco"),
                       ("1 GB de 120.5 GB, 35%", "un giga de ciento veinte punto cinco gigas, treinta y cinco por ciento"),
                       ("Hace 24 °C a 60 km/h", "Hace veinticuatro grados a sesenta kilómetros por hora"),
                       ("1 tarea, 21 días y 31 alumnas", "una tarea, veintiún días y treinta y una alumnas"),
                       ("$1,250 el 15/03/2026", "mil doscientos cincuenta el quince de marzo de dos mil veintiséis"),
                       ("Son 3, 4 y 5. De 6-7", "Son tres, cuatro y cinco. De seis a siete"), ("versión 1.0.4 y mp3", "versión uno punto cero punto cuatro y mp3"),
                       ("el 15/40/2026", "el quince/cuarenta/dos mil veintiséis"), ("007", "cero cero siete")):
    assert brooh_voz.como_se_dice(escrito) == dicho, (escrito, brooh_voz.como_se_dice(escrito))
assert [brooh_voz.en_palabras(n) for n in (0, 100, 1001, 21000, 2500000)] == ["cero", "cien", "mil uno", "veintiún mil", "dos millones quinientos mil"]
assert brooh_voz.limpiar_para_voz("**Pasos**\n1. Abre Brooh 🎧\n2. Listo") == "Pasos. Abre Bro. Listo"
assert brooh_voz.frases_listas("¡Claro que sí! Te cu", primera=True) == ("", 0)                          # tan corta se acaba antes de tener lista la que sigue
assert brooh_voz.frases_listas("¡Claro que sí! Te cuento cómo va. Lue", primera=True)[0] == "¡Claro que sí! Te cuento cómo va."
assert brooh_voz.partir_frases("¡Perfecto! Ahora sí vamos con calma. ¿Empezamos?", primera=True)[0] == "¡Perfecto! Ahora sí vamos con calma."
assert brooh_voz.frases_listas("Son las 3 p. m. y ya casi es la hora de salir de la escuela") == ("", 0)     # «p.» no termina la frase
larga = "Las plantas usan la luz del sol para fabricar su comida, y mientras lo hacen " + "sueltan el oxígeno que respiramos " * 2
assert brooh_voz.frases_listas(larga)[0].endswith("comida,") and brooh_voz.frases_listas(larga[:70])[0] == ""
pedazos = brooh_voz.partir_frases("¡Claro! " + "una palabra y otra " * 30 + "fin. Listo. Ya.")
assert pedazos[0] == "¡Claro!" and max(map(len, pedazos)) <= 130 and " ".join(pedazos) == "¡Claro! " + "una palabra y otra " * 30 + "fin. Listo. Ya."
assert brooh_voz.partir_frases("… 🎧 .") == [] and brooh_voz.es_ingles("You can open the settings") and not brooh_voz.es_ingles("Abre los ajustes")
ruido = numpy.concatenate([numpy.zeros(30000), 0.3 * numpy.sin(numpy.arange(44100) * 0.05), numpy.zeros(30000)])
datos, niveles = brooh_voz.preparar_sonido(ruido, 44100)
assert 1.0 < len(datos) / 88200 < 1.4 and max(niveles) == 1 and brooh_voz.preparar_sonido(numpy.zeros(4410), 44100) is None

# descargarla: solo saca lo suyo, no escribe fuera de su carpeta y se lleva la voz vieja
def paquete(archivos):
    with tarfile.open(casa / "voz.tar.bz2", "w:bz2") as tira:
        for nombre in archivos:
            pieza = tarfile.TarInfo(nombre)
            pieza.size = 3
            tira.addfile(pieza, io.BytesIO(b"voz"))
    return (casa / "voz.tar.bz2").as_uri()
carpeta = casa / "voz"
(carpeta / "piper").mkdir(parents=True)
(carpeta / "es_MX-vieja-high.onnx").touch()
with patch.multiple(brooh_voz, CARPETA_VOZ=carpeta, CARPETA_NATURAL=carpeta / "supertonic-3", HUELLAS={}, voz_natural_disponible=lambda: True):
    for archivos, sale_bien in ((["../../fuera.txt", "x/tts.json"], False),
                                (["x/" + a for a in brooh_voz.VOZ_ARCHIVOS] + ["x/otro.exe", "../../fuera.txt"], True)):
        fin = []
        with patch.dict(brooh_voz.COMPRIMIDOS, voz=(paquete(archivos), carpeta / "supertonic-3", brooh_voz.VOZ_ARCHIVOS, 9999)):
            hilo = brooh_voz.HiloDescargaVoz("voz")
            hilo.terminado.connect(lambda bien, mensaje: fin.append(bien))
            hilo.run()
        assert fin == [sale_bien] and brooh_voz.voz_natural_lista() == sale_bien
        assert (carpeta / "piper").exists() != sale_bien                        # la vieja se va solo si la nueva quedó bien
    assert {r.name for r in (carpeta / "supertonic-3").iterdir()} == set(brooh_voz.VOZ_ARCHIVOS)
    assert not list(casa.rglob("fuera.txt")) and not list(carpeta.glob("*.onnx")) and not list(carpeta.glob("*.bz2"))

    # el oído preciso llega igual, y el de antes se va solo si el nuevo quedó completo
    (carpeta / "whisper-small").mkdir()
    with patch.dict(brooh_voz.OIDOS, oido_preciso=carpeta / "parakeet-v3"):
        for archivos, sale_bien in ((["x/tokens.txt"], False), (["x/" + a for a in brooh_voz.PARAKEET_ARCHIVOS] + ["x/test_wavs/es.wav"], True)):
            fin = []
            with patch.dict(brooh_voz.COMPRIMIDOS, oido_preciso=(paquete(archivos), carpeta / "parakeet-v3", brooh_voz.PARAKEET_ARCHIVOS, 9999)):
                hilo = brooh_voz.HiloDescargaVoz("oido_preciso")
                hilo.terminado.connect(lambda bien, mensaje: fin.append(bien))
                hilo.run()
            assert fin == [sale_bien] and (carpeta / "whisper-small").exists() != sale_bien and brooh_voz.oido_completo("oido_preciso") == sale_bien
        assert {r.name for r in (carpeta / "parakeet-v3").iterdir()} == set(brooh_voz.PARAKEET_ARCHIVOS)

    # habla: en orden, sin repetir, y al callarla no se cuela nada de lo anterior
    dichas, sono, hilos_de_bocina = [], [], set()
    class Motor:
        def generate(self, texto, orden):
            time.sleep(0.03)
            if "falla" in texto:
                raise RuntimeError("falla a propósito")
            dichas.append((texto, orden.sid, orden.extra["lang"]))
            return SimpleNamespace(samples=0.3 * numpy.sin(numpy.arange(4410) * 0.05), sample_rate=44100)
    class BocinaDeMentira(brooh_voz.Bocina):
        def abrir(self, turno):
            self.turno = turno
        def poner(self, turno, sonido):
            hilos_de_bocina.add(threading.get_ident())
            if turno == self.turno:
                sono.append(turno)
                self.empieza.emit(turno, sonido[1], time.monotonic())
                time.sleep(0.02)
                self.callada.emit(turno)
        def cortar(self, turno):
            self.turno = turno
    def espera(que, segundos=5):
        limite = time.monotonic() + segundos
        while not que():
            app.processEvents()
            time.sleep(0.005)
            assert time.monotonic() < limite, "la voz se quedó esperando"
    falso = types.ModuleType("sherpa_onnx")
    falso.GenerationConfig = SimpleNamespace
    with patch.dict(sys.modules, sherpa_onnx=falso), patch.object(brooh_voz, "Bocina", BocinaDeMentira), \
            patch.dict(brooh_voz._MOTOR_VOZ, motor=Motor()), patch.object(brooh_voz.registro, "exception") as anotado:
        voz, fin = brooh_voz.Voz({"voz_natural": "alma", "voz_velocidad": 1.2}), []
        voz.termino.connect(lambda: fin.append(1))
        voz.seguir("¡Claro! Son las 3:45. Esta frase falla aquí mismo, qué cosa. Y con esta se acaba la prueba.")
        assert voz.hablando
        voz.seguir("You can open the settings.")
        espera(lambda: fin)
        assert [d[0] for d in dichas] == ["¡Claro! Son las tres cuarenta y cinco.", "Y con esta se acaba la prueba.", "You can open the settings."]
        assert {d[1] for d in dichas} == {brooh_voz.VOCES["alma"][1]} and [d[2] for d in dichas] == ["es"] * 2 + ["en"]
        assert fin == [1] and not voz.hablando and voz.nivel() == 0 and hilos_de_bocina != {threading.get_ident()}
        assert anotado.call_count == 1                                          # la que falló se anota y sigue con las demás
        dichas.clear(), sono.clear()
        voz.decir("Esto se calla antes de sonar. Y esto otro tampoco se debe escuchar nunca.")
        voz.callar()
        assert not voz.hablando and len(fin) == 2
        voz.decir("Listo.")
        turno = voz.turno
        espera(lambda: len(fin) == 3)
        assert sono == [turno] and dichas[-1][0] == "Listo." and len(dichas) <= 2, (sono, dichas)
        voz.decir("🎧")                                                          # nada que decir: ni empieza
        assert not voz.hablando
        assert voz.reloj_soltar.isActive()                                      # callada: soltará su memoria
        voz.decir("Adiós, me voy a la mitad de esto.")
        voz.cerrar()
        espera(lambda: not voz.hilos)
        assert not voz.hilo_bocina.isRunning()

    # la primera vez que le hablas te ofrece la voz natural, y al bajarla eliges
    ofrecidas = []
    charla = SimpleNamespace(nucleo=SimpleNamespace(ajustes={"voz_tipo": "natural"}, guardar=lambda: None), poner_descarga=ofrecidas.append,
                             en_su_lugar=lambda: False)
    ia.ChatIA.ofrecer_voz(charla)
    assert ofrecidas == []                                                      # ya la tienes
    with patch.object(brooh_voz, "voz_natural_lista", lambda: False):
        ia.ChatIA.ofrecer_voz(charla), ia.ChatIA.ofrecer_voz(charla)
    assert ofrecidas == ["voz"]                                                 # una sola vez
print("Voz natural: bien", flush=True)

# ---------- PDF ----------
salida = casa / "salida"
salida.mkdir()
originales = []
for carpeta in ("a", "b", "c"):
    (casa / carpeta).mkdir()
    originales.append(casa / carpeta / ("Informe.docx" if carpeta == "c" else "informe.docx"))
    originales[-1].write_text(carpeta)


def office_de_mentira(_comando, al_leer, _segundos, variables):
    for i, linea in enumerate(variables["BROOH_LISTA"].split("\n")):
        origen, destino = linea.split("|")
        Path(destino).write_text(Path(origen).read_text())
        al_leer(f"OK\t{i}")


hp.ejecutar_leyendo = office_de_mentira
mapa, problemas = {}, {}
hp.convertir_con_office("word", originales, lambda _: salida, mapa.__setitem__, problemas)
assert [mapa[a].read_text() for a in originales] == ["a", "b", "c"] and not problemas      # ninguno pisa a otro

import sys
import tempfile as carpetas
carpetas.tempdir = str(casa / "temporal")                                # para ver que no deje nada tirado
(casa / "temporal").mkdir()
sys.modules["mammoth"] = SimpleNamespace(
    images=SimpleNamespace(img_element=lambda f: f),
    convert_to_html=lambda datos, convert_image, style_map: SimpleNamespace(
        value="<p>Hola</p><img src='%s'>" % convert_image(SimpleNamespace(content_type="image/png", open=lambda: open(hp.CARPETA / "brooh.ico", "rb")))["src"]))
hp._docx_a_pdf(originales[0], salida / "word.pdf")
assert "Hola" in PdfReader(str(salida / "word.pdf")).pages[0].extract_text()
correr, hp.subprocess.run = hp.subprocess.run, lambda *a, **k: SimpleNamespace(stderr="no quiso")
errores = {}
hp.convertir_con_apps_apple("word", originales[:1], lambda _: salida, mapa.__setitem__, errores)
hp.subprocess.run = correr
assert originales[0] in errores and not list((casa / "temporal").iterdir())
carpetas.tempdir = None

from PIL import Image
foto, derecha = Image.new("RGB", (400, 300), "white"), Image.new("RGB", (400, 300), "white")
exif = foto.getexif()
exif[0x0112] = 6                                                         # «gírame»: así guarda el celular una foto vertical
foto.save(casa / "celular.jpg", exif=exif)
derecha.save(casa / "normal.jpg")


def hoja(nombre):
    hp.imagen_a_pdf(casa / nombre, salida / "foto.pdf")
    caja = PdfReader(str(salida / "foto.pdf")).pages[0].mediabox
    return "vertical" if caja.height > caja.width else "horizontal"


assert hoja("celular.jpg") == "vertical" and hoja("normal.jpg") == "horizontal"
print("PDF: bien", flush=True)

# ---------- órdenes ----------
for frase, espera in {
    "sube el volumen": "Subir el volumen", "¿puedes bajar el volumen, por favor?": "Bajar el volumen",
    "pon el volumen al 30": "Volumen al 30 %", "volumen al 50%": "Volumen al 50 %", "pon el sonido al cien": "Volumen al 100 %",
    "pon el volumen al 20 en la compu": "Volumen al 20 %", "más volumen": "Subir el volumen", "volumen más alto": "Subir el volumen",
    "quita el sonido": "Silenciar", "silencio": "Silenciar",
    "¿cómo calculo el volumen de un cubo en litros?": None, "explica el volumen de un cilindro en cm3": None,
    "volumen de un cubo": None, "libera memoria": "Revisar memoria y limpieza", "limpia mi compu": "Revisar memoria y limpieza",
    "ayúdame a liberar espacio en el disco": "Revisar memoria y limpieza", "vacía la papelera": "Revisar memoria y limpieza",
    "borra los archivos temporales": "Revisar memoria y limpieza", "libera un poco de memoria ram": "Revisar memoria y limpieza",
    "optimiza este código para que use menos memoria": None, "¿cómo borro la caché de mi app en Python?": None,
    "empieza el modo enfoque": "Modo enfoque 25 min", "empieza el modo enfoque de media hora": "Modo enfoque 30 min",
    "pon enfoque hora y media": "Modo enfoque 90 min", "enfoque de 1 hora y 30 minutos, empieza": "Modo enfoque 90 min",
    "quiero un modo enfoque de 1,5 horas": "Modo enfoque 90 min", "inicia enfoque 45": "Modo enfoque 45 min",
    "Empieza el modo enfoque de 25 minutos": "Modo enfoque 25 min", "activa el enfoque de cuarenta y cinco minutos": "Modo enfoque 45 min",
}.items():
    accion = entender(frase)
    assert (accion and accion.titulo) == espera, (frase, accion)
for frase, espera in {"Física 2 horas y media": (150, "Física"), "1h leer": (60, "leer"), "una hora": (60, ""),
                      "3 ejercicios": (None, "3 ejercicios"), "leer 1 hora y 3 ejercicios": (60, "leer  y 3 ejercicios")}.items():
    assert sacar_duracion(frase) == espera, (frase, sacar_duracion(frase))
assert entender_enfoque("Estudiar matemática 1 hora y 20 min") == ("Matemática", 80)
assert entender_enfoque("Estudiar matemática 1 hora") == ("Matemática", 60)
print("Órdenes: bien", flush=True)

# ---------- convertidor incluido ----------
def como_pdf(nombre, datos):
    (casa / nombre).write_bytes(datos)
    hp.convertir_incluido(casa / nombre, casa / "salida.pdf")
    return " ".join("\n".join(p.extract_text() for p in PdfReader(str(casa / "salida.pdf")).pages).split())


for formato in ("utf-8", "utf-8-sig", "cp1252", "utf-16"):
    texto = "Mañana es el año".encode(formato)
    assert como_pdf("nota.txt", texto) == "Mañana es el año" == ia.leer_documento(casa / "nota.txt"), formato
    assert como_pdf("lista.csv", "Niño;Nota\r\nMuñoz;9,5\r\n".encode(formato)) == "lista Niño Nota Muñoz 9,5", formato
hp.FUENTE_UI, letra_de_siempre = QFontDatabase.applicationFontFamilies(
    QFontDatabase.addApplicationFont(str(CARPETA / "fuentes" / "AlegreyaSans-Regular.ttf")))[0], hp.FUENTE_UI      # una que junta «fi»
assert como_pdf("nota.txt", "filas y oficina".encode()) == "filas y oficina", "esas palabras no se podrían buscar en el PDF"
diapositivas = pptx.Presentation()
diapositivas.slides.add_slide(diapositivas.slide_layouts[5]).shapes.title.text = "filas y oficina"
diapositivas.save(casa / "clase.pptx")
assert "filas y oficina" in como_pdf("clase.pptx", (casa / "clase.pptx").read_bytes())
hp.FUENTE_UI = letra_de_siempre
for texto, separador in {"a,b": ",", "a\tb,c\td": "\t", "solo uno": ",", "Notas\na;b": ";", '"Ventas, enero, 2024";Total': ";"}.items():
    assert hp.separador_csv(texto) == separador, texto
hoja = SimpleNamespace(title="Datos", iter_rows=lambda **_: [(f"fila{i}",) for i in range(1, cuantas + 1)])
sys.modules["openpyxl"] = SimpleNamespace(load_workbook=lambda *_, **__: SimpleNamespace(worksheets=[hoja]))
hp.FILAS_MAXIMAS = cuantas = 50
assert "solo" not in como_pdf("datos.xlsx", b"")
cuantas = 60
texto = como_pdf("datos.xlsx", b"")
assert texto.startswith("Datos: solo las primeras 50 filas de 60 ") and "fila50" in texto and "fila51" not in texto
print("Convertidor: bien", flush=True)

# ---------- distracciones ----------
CHROME = " - Google Chrome"
for titulo in ("Frivolidad y sociedad - Documentos de Google", "Socket.IO", "draw.io", "Cálculo I tutorial - YouTube"):
    assert enfoque.clasificar_ventana(titulo + CHROME, "chrome.exe")[0] == "ok", titulo
for titulo in ("(2) Facebook", "TikTok - Make Your Day", "Friv: juegos", "Cuevana3 | Ver", "Inicio / X", "Disney+ | Series",
               "Paper.io 2", "Minecraft gameplay - YouTube", "YouTube"):
    assert enfoque.clasificar_ventana(titulo + CHROME, "chrome.exe")[0] == "distrae", titulo
sesion = SesionEnfoque("Cálculo", "calculo", 25, franja())
ensayo, programa = "Ensayo: TikTok y la atención - Documentos de Google" + CHROME, "chrome.exe"
falso = SimpleNamespace(sesion=sesion, decir=lambda *_, **__: None)
clasificar = lambda titulo: Brooh.clasificar_adelante(falso, titulo, programa, sesion)[0]
assert clasificar(ensayo) == "distrae"
sesion.aviso = {"video": "", "titulo": ensayo, "tipo": "distrae"}
Brooh.respuesta_aviso(falso, "permitir")
assert clasificar(ensayo) == "ok" and clasificar("TikTok - Make Your Day" + CHROME) == "distrae"    # solo esa página
for antes, despues in (("(1) Instagram" + CHROME, "(23) Instagram" + CHROME), ("Twitch" + CHROME, "(9+) Twitch" + CHROME),
                       ("Reddit y 1 página más - Personal: Microsoft Edge", "Reddit y 2 páginas más - Personal: Microsoft Edge"),
                       ("(3) Minecraft gameplay - YouTube" + CHROME, "(4) Minecraft gameplay - YouTube" + CHROME)):
    tipo, _, video = Brooh.clasificar_adelante(falso, antes, programa, sesion)
    assert tipo == "distrae" == clasificar(despues), antes
    sesion.aviso = {"video": video, "titulo": antes, "tipo": tipo}
    Brooh.respuesta_aviso(falso, "permitir")
    assert clasificar(antes) == clasificar(despues) == "ok", despues     # el número cambia solo: sigue siendo la misma página
assert enfoque.titulo_fijo("Física y 3 páginas de apuntes (2024)") == "Física y 3 páginas de apuntes (2024)"
assert set(AvisoDistraccion(falso).botones()) == {"cerrar_ya", "permitir"}
print("Distracciones: bien", flush=True)

# ---------- los bajos: el bombo sí, platillos y voces no ----------
import numpy as np
# ---------- el oído: lo que Whisper escribió de verdad con voces de prueba ----------
import brooh_voz
from brooh_acciones import corregir_oido
for oyo, orden in (("Arre medio tuve.", "Abre YouTube"), ("abrego tuve", "Abre YouTube"), ("Oye, bro, abren espotifi.", "Abre Spotify"),
                   ("¡Agrío WhatsApp!", "Abre WhatsApp"), ("Abri clas rom.", "Abre Classroom"), ("Abre discorbe.", "Abre Discord"),
                   ("Son el volumen.", "Sube el volumen"), ("abre discord", "Abre Discord"), ("Pon pausa.", "Pon pausa.")):
    assert corregir_oido(oyo, ["Discord", "Steam"]) == orden, (oyo, corregir_oido(oyo, ["Discord", "Steam"]))
for frase in ("cuál es la capital de Francia", "me duele la cabeza", "ya me voy a dormir", "abre la mente", "la música me gusta",
              "gracias", "para qué sirve esto", "cierra discorbe", "Abre el brillo.", "dime a qué hora sale el sol"):
    assert corregir_oido(frase, ["Discord"]) == frase, frase                  # no inventa órdenes, y nunca corrige hacia cerrar
for que, frases in {
    "pausa": ("pon pausa", "para la música", "pausa", "pausa el video", "pausa todo", "ponle pausa a todo", "pausa lo que estoy viendo",
              "páusale", "pausa la película", "pausa el video de youtube", "pon en pausa la serie", "ahora pausa el video", "ya páusalo", "y pausa la música"),
    "seguir": ("sigue", "quítale la pausa", "dale play al video", "sigue con la película", "reanuda la música", "continúa el video", "que continúe el video", "que siga el video", "que siga",
               "continúe el video", "ahora continúa el video", "ahora sí continúa el video", "ya continúa el video", "bueno, continúa el video", "continúa reproduciendo el video",
               "sigue reproduciendo", "quiero que continúes el video", "haz que siga el video", "quiero seguir viendo el video", "seguir con el video", "continúa viendo la película",
               "dale continuar", "dale a continuar al video", "ponle continuar", "reproduce el video", "vuelve a poner el video", "pon el video otra vez", "pon a reproducir el video",
               "quita el video de pausa", "ya no lo pauses", "prosigue el video", "sigue el de youtube", "inicia el video", "continúa donde iba"),
    "siguiente": ("siguiente video", "otra canción", "cambia de video"), "anterior": ("video anterior", "canción anterior"),
    "alternar": ("pausa o sigue",)}.items():
    for frase in frases:
        assert entender(frase) is not None and entender(frase).datos["tecla"] == que, frase
assert entender("continúa el video").datos.get("video") and entender("pausa YouTube").datos.get("video") and not entender("sigue la música").datos.get("video")
for frase in ("súbele al video", "súbele un poco a la música", "sube el volumen del video"):
    assert entender(frase).datos == {"cambio": "mas"}, frase
assert entender("bájale al video").datos == {"cambio": "menos"} and entender("quítale el sonido al video").datos == {"cambio": "silencio"}
assert entender("regresa el sonido").datos == {"cambio": "con_sonido"}
for frase in ("¿qué estoy viendo?", "cómo se llama este video", "qué video es este", "de quién es este video"):
    assert entender(frase).datos["cual"] == "viendo", frase
for frase in ("quiero que sigas", "quiero que continúes", "qué sigue", "¿qué sigue después?", "sigue explicando", "continúa con la explicación", "sigue lloviendo", "y para eso", "quiero seguir estudiando", "el video sigue en pausa",
              "para eso", "para mañana", "pausa para comer", "detén la descarga", "qué estoy viendo mal en esta ecuación", "sube el video"):
    assert entender(frase) is None, frase                                     # es plática, no una orden

# ---------- lo que suena en la computadora, con reproductores de mentira ----------
import medios
class Reproductor:
    def __init__(self, app, titulo, suena, obedece=True):
        self.source_app_user_model_id, self.titulo, self.suena, self.obedece = app, titulo, suena, obedece
    async def try_get_media_properties_async(self): return SimpleNamespace(title=self.titulo, artist="Alguien")
    async def _pon(self, suena): self.suena = suena if self.obedece else self.suena; return self.obedece
    def try_pause_async(self): return self._pon(False)
    def try_play_async(self): return self._pon(True)
    async def try_skip_next_async(self): self.titulo = "Otro"; return True
video, musica, viejo = Reproductor("Chrome", "Un video", True), Reproductor("Spotify.exe", "Una rola", True), Reproductor("vlc.exe", "Vieja", False)
puestos = [video, musica, viejo]
async def _sesiones(): return sorted([(r, r.source_app_user_model_id, r.suena) for r in puestos], key=lambda r: not r[2])
antes = medios._sesiones, medios.sys.platform, medios.modulos_de_medios
medios._sesiones, medios.modulos_de_medios = _sesiones, lambda: (None, None)
with patch.object(medios.sys, "platform", "win32"):
    assert medios.que_estas_viendo() == "Tienes puesto «Un video», de Alguien, en Chrome."
    assert medios.controlar("pausa") == "bien" and not video.suena and not musica.suena, "«pausa» calla todo lo que suene"
    assert medios.controlar("pausa") == "nada" and not video.suena, "«pausa» dos veces no lo vuelve a poner"
    assert medios.controlar("seguir") == "bien" and video.suena and musica.suena and not viejo.suena, "sigue lo que Brooh pausó, no otra cosa"
    assert medios.controlar("seguir") == "ya" and medios.controlar("siguiente") == "bien" and video.titulo == "Otro"
    class Terco(Reproductor):                                                # Spotify a veces le dice a Windows que suena, y no suena
        async def try_pause_async(self): return True
    puestos[:] = [Terco("Spotify.exe", "Una rola", True), video]
    for pausas in (1, 2):                                                     # y si lo dices dos veces, igual
        for _ in range(pausas):
            medios.controlar("pausa")
        assert not video.suena and medios.controlar("seguir") == "bien" and video.suena, f"Spotify no deja seguir el video ({pausas})"
    assert medios.controlar("alternar") == "bien" and not video.suena and medios.controlar("alternar") == "bien" and video.suena, "el botón de pausar o seguir"
    video.suena = False                                                       # lo pausaste tú con el mouse
    assert medios.controlar("seguir", video=True) == "bien" and video.suena, "dijiste «el video», no la música"
    puestos[:] = [video, musica]
    musica.suena = True
    assert medios.controlar("pausa", video=True) == "bien" and not video.suena and musica.suena, "«pausa el video» no calla la música"
    assert medios.controlar("pausa") == "bien" and medios.controlar("seguir", video=True) == "bien" and video.suena and not musica.suena
    assert medios.controlar("seguir") == "bien" and musica.suena, "y la música sigue cuando la pidas"
    video.obedece = False
    assert medios.controlar("pausa") == "mal" and not musica.suena
    puestos.clear()
    assert medios.controlar("pausa") is None                                  # nadie le avisa a Windows: toca la tecla del teclado
medios._sesiones, _, medios.modulos_de_medios = antes


# ---------- mientras te oye, lo demás suena bajito, y siempre vuelve a como estaba ----------
class Volumen:
    def __init__(self, nivel):
        self.nivel = nivel

    GetMasterVolume = lambda self: self.nivel

    def SetMasterVolume(self, nivel, _):
        self.nivel = nivel


navegador, callado, movido = Volumen(0.8), Volumen(0.5), Volumen(1.0)
suenan = [("navegador", True, navegador), ("callado", False, callado), ("movido", True, movido)]
medios.bajar_lo_demas(True)
assert navegador.nivel == 0.8 and not medios.ANTES.exists(), "una prueba no toca el volumen de nadie"
with patch.object(medios, "BAJA", True), patch.object(medios, "_sesiones_de_sonido", lambda: suenan), patch.object(medios.sys, "platform", "win32"):
    medios.ANTES.parent.mkdir(exist_ok=True)
    medios.bajar_lo_demas(True, espera=True)
    medios.bajar_lo_demas(True, espera=True)                                   # dos veces no lo baja más
    assert round(navegador.nivel, 3) == 0.08 and callado.nivel == 0.5 and round(movido.nivel, 3) == 0.1
    movido.nivel = 0.6                                                         # lo moviste tú: se respeta
    medios.bajar_lo_demas(False, espera=True)
    assert navegador.nivel == 0.8 and movido.nivel == 0.6 and not medios.ANTES.exists()
    medios.bajar_lo_demas(True, espera=True)
    medios._debe[0] = False                                                    # Brooh se cerró de golpe con todo bajito…
    abierto = suenan.pop(0)
    medios._mezclar()
    assert movido.nivel == 0.6 and navegador.nivel < 0.1 and medios.leer_volumenes() == {"navegador": 0.8}      # … y el navegador ya no estaba abierto
    suenan.append(abierto)
    medios._mezclar()
    assert navegador.nivel == 0.8 and not medios.ANTES.exists(), "se quedó bajito para siempre"
    medios.ANTES.write_text("roto", encoding="utf-8")
    assert medios.leer_volumenes() == {}
    medios.ANTES.unlink()
print("Lo que suena en tu computadora: bien", flush=True)
assert brooh_voz.partir_frases("Es el proceso por el cual las plantas usan luz solar para convertir agua y dióxido de carbono en energía.", primera=True)[0] \
    == "Es el proceso por el cual las plantas usan luz solar"                 # empieza a hablar pronto, y corta donde se toma aire
assert brooh_voz.partir_frases("Son las tres de la tarde.", primera=True) == ["Son las tres de la tarde."]
larga = "Es el proceso por el cual las plantas usan luz solar para convertir agua y di"                  # sin comas ni punto: no espera a que termine
assert brooh_voz.frases_listas(larga, primera=True) == ("Es el proceso por el cual las plantas usan luz solar ", 53) and brooh_voz.frases_listas(larga) == ("", 0)
assert brooh_voz.frases_listas(larga[:50], primera=True) == ("", 0)
def oye(volumenes):
    oido = brooh_voz.Oido()
    return [oido.hay_voz(v) for v in volumenes]
assert oye([2000, 1800, 300, 2200])[0]                                        # hablas desde el primer instante: te oye
assert any(oye([60, 55, 300, 280])) and not any(oye([200, 210, 190, 205] * 5))   # micro bajito sí; el puro ventilador no
assert all(oye([250, 240, 260] * 20 + [470, 500])[-2:]), "con el ventilador prendido no te oye"
assert all(oye([0, 0, 40, 90])[-2:]) and not any(oye([0, 12, 25] * 5)), "en un cuarto callado hay que acercarse para que oiga"
class Micro:                                                                  # algunos entregan el sonido en migajas de 10 ms: solas, engañan
    def __init__(self, migajas):
        self.migajas = migajas
    def readAll(self):
        return SimpleNamespace(data=lambda: self.migajas.pop(0))
trozos, migajas = [], [bytes([i]) * 320 for i in range(9)]
oido = SimpleNamespace(dispositivo=Micro(list(migajas)), suelto=b"", original=None, PEDAZO=brooh_voz.Oido.PEDAZO, _recibir=lambda trozo, original: trozos.append(trozo),
                       _guardar=lambda oyo, sono: None)
for _ in migajas:
    brooh_voz.Oido._leer(oido)
assert [len(t) for t in trozos] == [1280, 1280] and b"".join(trozos) + oido.suelto == b"".join(migajas), "se perdió sonido al juntarlo"
import numpy
voz = numpy.concatenate([numpy.zeros(16000), 0.05 * numpy.sin(numpy.arange(16000) * 0.1), numpy.zeros(16000)]).astype(numpy.float32)
lista = brooh_voz.preparar_audio(voz)
assert 15000 < len(lista) < 30000 and 0.8 < abs(lista).max() <= 0.91          # sin silencios y a buen volumen
assert not len(brooh_voz.preparar_audio(numpy.zeros(0, numpy.float32))) and not brooh_voz.preparar_audio(numpy.zeros(9000, numpy.float32)).any()
# ---------- «Oye Brooh»: lo que Whisper escribió de verdad con diez voces ----------
for oyo, resto in (("Oye Brooh, abre YouTube.", "abre YouTube."), ("Oye Bro, ¿qué hora es?", "qué hora es?"), ("oye brú", ""),
                   ("Oyebro qué hora es", "qué hora es"), ("Hoy bro, pausa", "pausa")):
    assert brooh_voz.LLAMADA.match(oyo) and brooh_voz.quitar_llamada(oyo) == resto, (oyo, brooh_voz.quitar_llamada(oyo))
for oyo in ("Oye, ¿me pasas la sal?", "Hoy brilla el sol.", "Oye, Bruno, ven acá.", "Oye brother, mira esto.", "Oye pero espera.",
            "Mi hermano dijo que hoy no viene.", "La Broohería", "Vamos a abrir el libro, bro."):
    assert not brooh_voz.LLAMADA.match(oyo) and brooh_voz.quitar_llamada(oyo) == oyo, oyo
assert all(brooh_voz.OTRO_NOMBRE.search(n) for n in ("Oye Bruno", "Oye, vruno venaca", "Oye brother", "Oye Broder", "Hoy es Bruno", "Oye, broma",
                                                                "Oye, ¿bruto o neto?", "Ay, Bruno, no me digas", "Hoy hubo un problema", "Hoy brilla el sol"))
assert not any(brooh_voz.OTRO_NOMBRE.search(n) for n in ("Oye Brooh, escríbele a Bruno", "bueno, abre YouTube", "Ay, bueno, abre YouTube", "Oye, bro, ¿qué es bueno para la tos?", "Oye bruado abre Spotify", "Oye, bro, abre", "oye brú"))


from PySide6.QtCore import QByteArray
from PySide6.QtTest import QTest


def vigilante(respuesta):
    """Un Oido sin micrófono que espera «Oye Brooh», y una función para «hablarle» (segundos, volumen)."""
    o, hechos = brooh_voz.Oido(), []
    o._abrir_micro, o._preparar = lambda: True, lambda *_: None
    o.llamado.connect(lambda: hechos.append("llamado"))
    o.estado.connect(hechos.append)
    brooh_voz.oido_listo, brooh_voz.leer_llamada = lambda: True, lambda audio: respuesta
    o.vigilar()

    def suena(segundos, volumen):
        for _ in range(int(segundos * 20)):
            o._recibir(numpy.full(800, volumen, numpy.int16).tobytes())
    return o, hechos, suena


def revisado(o, callado=True):
    """Como si hubiera pasado la pausa: revisa y espera a que el hilo se cierre (si no, al tirar este Oido se caería). callado=False: sigue sonando."""
    o._revisar_llamada(time.monotonic() + callado)
    for _ in range(200):
        if o.hilo_llamada is None and not o.hilos:
            return
        QTest.qWait(10)


antes = brooh_voz.oido_listo, brooh_voz.leer_llamada
o, hechos, suena = vigilante("abre YouTube")
suena(30, 20)
assert o.vigilando and not o.ocupado and len(o.datos) <= o.ANTES, "guarda lo que oye en silencio"
suena(0.1, 5000)                                                               # un golpe en la mesa: ni lo revisa
revisado(o)
assert o.vigilando and not hechos and not o.hablo
suena(1, 5000)
revisado(o)
assert hechos == ["llamado", "escuchando"] and o.oyendo and o.por_llamada and len(o.datos) > o.ANTES   # ya dijo qué quiere: no se pierde
o.cancelar()
o, hechos, suena = vigilante("")
suena(1, 5000)
revisado(o)
assert o.oyendo and not o.hablo and len(o.datos) <= o.ANTES, "solo lo llamaste: debe esperar lo que quieres"
suena(0.1, 5000)                                                               # una tecla o una respiración antes de tu pregunta
o.ultimo_sonido -= 1
o._revisar()
assert o.oyendo and not o.hablo and not o.hilos, "un ruidito lo hizo dejar de escuchar"
suena(1, 5000)
o.ultimo_sonido -= 0.5
assert o.hablo and o.voz_oida >= o.VOZ_MINIMA                                  # y tu pregunta sí cuenta
avisos = []
o.repite.connect(lambda: avisos.append("repite"))
o.fallo.connect(avisos.append)
o._cerrar_micro()
o._al_entender("")
assert o.oyendo and avisos == ["repite"], "no te entendió y dejó de escuchar sin avisar"
o._cerrar_micro()
o._al_entender("")
assert not o.oyendo and avisos == ["repite"]                                   # solo insiste una vez, y vuelve a esperarte
o.cancelar()
o, hechos, suena = vigilante(None)
suena(3, 5000)
revisado(o, callado=False)
assert o.vigilando and not hechos and len(o.datos) <= o.ANTES, "no era con él: se tira"
suena(20, 5000)
assert len(o.datos) <= o.ANTES and not o.hablo, "guarda una plática que no es con él"
suena(0.4, 9000)                                                              # la tele sigue, y tú lo llamas por encima
assert o.hablo and o.voz_oida >= o.VOZ_MINIMA, "con la tele de fondo no oye que lo llamas"
suena(2, 1000)                                                                # se quedó en bajito: tu voz normal ya vuelve a contar
o._otra_frase()
suena(0.4, 5000)
assert o.hablo and o.voz_oida >= o.VOZ_MINIMA, "sigue esperando algo tan fuerte como lo de antes"
o._otra_frase()
suena(2, 0)
assert not o.hablo and o.fondo == 0                                           # hubo una pausa: lista para la siguiente
suena(1, 1000)                                                                # lo llamas cuando la tele apenas empezaba su frase
suena(0.2, 6000)
assert o.hablo and o.voz_oida < 0.3 and len(o.datos) <= o.ANTES + 6400, "tu llamada quedó en medio de lo que decía la tele"
o._otra_frase()
o.ultimo_dato -= 10
o._revisar()
assert not o.vigilando, "un micrófono desconectado se queda esperando para siempre"
o, hechos, suena = vigilante(None)                                             # le hablas bajito, en un cuarto callado
for vez in range(4):
    suena(2, 0)
    suena(0.5, 90)
    assert o.voz_oida >= o.VOZ_MINIMA, f"te oyó mal {vez} veces y ya no te deja repetirlo igual de bajito"
    revisado(o)
suena(2, 0)
suena(0.5, 90)
assert not o.hablo and o.pide_mas_fuerte(), "una tele bajita lo tiene revisando sin parar"
suena(0.5, 300)
assert o.hablo                                                                 # y si le hablas normal, te oye
o._otra_frase()
o.con_fondo = 0.0
o.bajitas.clear()
suena(2, 0)
suena(0.5, 90)                                                                # un ruidito, y lo llamas mientras todavía lo está revisando
o._revisar_llamada(time.monotonic() + 1)
suena(0.6, 5000)
while o.hilo_llamada is not None or o.hilos:
    QTest.qWait(10)
assert o.hablo and 0.55 < o.voz_oida < 0.65 and o.fondo < 200, "por revisar un ruidito tiró el principio de tu llamada"
assert 0.6 * 32000 <= len(o.datos) <= 0.6 * 32000 + o.ANTES, "se quedó con el ruidito, o con menos de lo que dijiste"
for mientras in (True, False):                                                 # no te entendió, y repites «Oye Brooh» igual de fuerte: antes se perdía completa
    o._otra_frase()
    suena(2, 0)
    suena(0.6, 5000)
    o._revisar_llamada(time.monotonic() + 1)
    suena(0.4, 0)
    suena(0.3 * mientras, 5000)                                               # empiezas a repetirlo mientras todavía lo revisa, o apenas terminó
    while o.hilo_llamada is not None or o.hilos:
        QTest.qWait(10)
    suena(0.6 - 0.3 * mientras, 5000)
    assert o.hablo and 0.55 < o.voz_oida < 0.65, f"repites «Oye Brooh» igual de fuerte y no te oye ({mientras})"
    assert len(o.datos) >= 0.6 * 32000 + 0.2 * 32000, "le cortó el principio a la segunda llamada"
o._otra_frase()
suena(2, 0)
suena(1, 5000)
antes_de = o.voz_oida
suena(1, 90)
assert o.voz_oida == antes_de, "ya terminaste de hablar, y una tele bajita alarga tu frase"
o.dejar_de_vigilar()
o.por_llamada, oidas = True, []
o.escuchado.connect(oidas.append)
o._al_entender("Oye, Bruno, ven acá.")
o._al_entender("pon pausa")
assert oidas == ["pon pausa"]
# ---------- platicar sin repetir «Oye Brooh» ----------
o, hechos, suena = vigilante(None)
finales = []
o.sigue.connect(lambda: finales.append("sigue"))
o.fin_platica.connect(lambda: finales.append("fin"))
o.escuchado.connect(finales.append)
o.platicar("es", time.monotonic() + 60)
suena(30, 20)
assert o.platicando and not o.vigilando and not o.te_oye() and len(o.datos) <= o.ANTES      # callado: ni se guarda ni parece que escucha
o._revisar()
suena(1, 5000)
assert o.te_oye() and o.oyendo                                                 # hablas sin llamarlo, y te oye
o._otra_frase()
suena(2, 0)
suena(1, 60)
suena(0.2, 600)
assert o.hablo and o.voz_oida < 0.3, "tu frase quedó pegada a la de la tele"
o.hilo = SimpleNamespace(resultado="hola", ajena=True)                         # algo bajito que no eras tú
o._otra_frase()
suena(0.5, 90)
o.sigue.disconnect()
o._al_leer(o.hilo)
assert o.pide_mas_fuerte(), "una tele bajita no lo deja oírte"
o.con_fondo = 0.0
o.sigue.connect(lambda: finales.append("sigue"))
o.dejar_de_vigilar()
assert not o.oyendo and not o.platicando                                       # un juego, o su propia voz: suelta el micrófono
o.hablo, o.voz_oida = False, 0.0                                               # (lo hace abrir el micrófono de verdad)
o.platicar("es", time.monotonic() - 1)
o._revisar()
assert finales == ["fin"] and not o.oyendo                                     # nadie habló: vuelve a esperar su nombre
o.platicar("es", time.monotonic() + 60)
o._cerrar_micro()
for nada in ("", "Mmm.", "Ajá."):
    o._al_entender(nada)
o._al_entender("Mamá, ya voy")
assert finales == ["fin", "sigue", "sigue", "sigue", "Mamá, ya voy"]
o.platicar("es", time.monotonic() + 60)
o.empezar()
assert o.oyendo and not o.platicando and not o.por_llamada                     # tocaste el micrófono: ese turno es tuyo
o.cancelar()
for adios in ("Gracias, es todo", "adiós Brooh", "chao", "nos vemos mañana", "Ya me voy a dormir, buenas noches", "ya vete", "cállate", "That's all. Thank you.", "See you later!", "I gotta go, bye",
              "Hasta luego.", "Adiós, Bruno.", "A Dios.", "hasta luego, amigo mío", "hasta más tarde", "hasta el lunes", "nos vemos al rato", "ahí nos vemos", "al rato", "te marco luego", "otro día seguimos",
              "ya me retiro", "ya me fui", "me voy a mi clase", "adiós, que tengas buen día", "que descanses", "con eso es todo", "eso era todo", "ya no necesito más", "terminamos por hoy", "ya puedes descansar",
              "termina la plática", "cuelga", "corta la llamada", "gracias Gemini, hasta luego", "sale, nos vemos", "ya te dije que adiós", "Bueno Brooh, ya me tengo que ir, luego seguimos platicando, adiós.",
              "babay", "talk to you later", "have a good day"):
    assert ia.despedida(adios) == "adiós", adios
for adios in ("ya no me escuches", "deja de escucharme", "stop listening", "adiós, ya no escuches"):
    assert ia.despedida(adios) == "apaga", adios
assert ia.despedida("ok gracias") == "gracias"
for frase in ("gracias a Dios", "cómo se dice adiós en francés", "nada más quiero saber la hora", "pon música", "ya", "terminé la tarea y ahora qué",
              "déjame pensar", "me voy a presentar mañana, ayúdame", "pon la canción adiós", "mi novia me dejó, me dijo adiós", "adiós a mis vacaciones, tengo tarea", "ya no quiero vivir, adiós", "me quiero morir, adiós", "adiós mundo", "buen día", "silencio",
              "me voy a bañar, recuérdame en 10 minutos", "hasta mañana tengo para entregar el ensayo", "más tarde qué tengo", "cierra Spotify", "termina el modo enfoque", "déjame ver", "ya terminé el ensayo, revísalo",
              "ya me voy a dormir " * 50):                                     # la última trababa la búsqueda
    assert not ia.despedida(frase), frase

# ---------- solo tu voz ----------
llavero_de_mentira.poner(brooh_voz)
with tempfile.TemporaryDirectory() as carpeta, patch.object(brooh_voz, "MI_VOZ", Path(carpeta) / "mi_voz.dat"), \
        patch.object(brooh_voz, "descarga_lista", lambda que: True), patch.dict(brooh_voz._QUIEN, clear=True), \
        patch.object(brooh_voz, "huella_de_voz", lambda datos: numpy.array([1.0, 0.0] if abs(datos).max() > 0.5 else [0.0, 1.0])), \
        patch.object(brooh_voz, "preparar_audio", lambda datos: datos):
    tuya, otra = numpy.full(32000, 20000, numpy.int16).tobytes(), numpy.full(32000, 3000, numpy.int16).tobytes()
    assert brooh_voz.es_tu_voz(brooh_voz._muestras(otra)), "sin enseñarle tu voz, vale la de cualquiera"
    brooh_voz.guardar_mi_voz([tuya] * 3)
    if sys.platform == "win32":
        assert brooh_voz.MI_VOZ.read_text(encoding="utf-8").startswith("dpapi:"), "tu voz quedó sin cifrar"
    brooh_voz._QUIEN.clear()                                                   # como al abrir Brooh otra vez
    assert brooh_voz.es_tu_voz(brooh_voz._muestras(tuya)) and not brooh_voz.es_tu_voz(brooh_voz._muestras(otra))
    with patch.object(brooh_voz, "huella_de_voz", lambda datos: numpy.array([0.3, 0.95])):       # tu voz desde el otro lado del cuarto
        assert brooh_voz.es_tu_llamada(None) and brooh_voz.es_tu_voz(brooh_voz._muestras(tuya)), "lo que dices después se compara también con tu llamada"
    assert not brooh_voz.es_tu_llamada(brooh_voz._muestras(otra)) and "llamada" not in brooh_voz._QUIEN, "una llamada dudosa no sirve para comparar"
    with patch.object(brooh_voz, "leer_llamada", lambda audio: ""):
        for audio, duda in ((tuya, False), (otra, True)):                      # si duda no te rechaza: escucha y lo comprueba con lo que digas
            llamada = brooh_voz.HiloLlamada(audio, solo_tu_voz=True)
            llamada.run()
            assert llamada.dudosa is duda
        llamada = brooh_voz.HiloLlamada(otra)
        llamada.run()
        assert not llamada.dudosa, "sin enseñarle tu voz no hay nada que comprobar"
    # «Oye Brooh» es muy corto y tu propia voz baja a 0.2: se abre y lo comprueba con lo que digas. Antes se quedaba callado
    for resto, parecido, abre in (("", 0.2, True), ("", 0.1, False), ("abre YouTube", 0.2, False)):
        o, hechos, suena = vigilante(resto)
        o.solo_tu_voz = True
        with patch.object(brooh_voz, "huella_de_voz", lambda datos: numpy.array([parecido, 0.9])):
            suena(1, 3000)
            revisado(o)
        assert hechos == (["llamado", "escuchando"] if abre else []) and (o.dudosa or not abre), (resto, parecido, hechos)
        assert "llamada" not in brooh_voz._QUIEN
        o.cancelar()
    o, dudas = brooh_voz.Oido(), []
    o.dudo.connect(lambda: dudas.append(1))
    o.sigue.connect(lambda: dudas.append("sigue"))
    o.escuchado.connect(lambda texto: dudas.append(texto))
    for ajena, sale in ((True, [1, "sigue"]), (False, ["abre YouTube"])):
        o.hilo = SimpleNamespace(ajena=ajena, resultado="" if ajena else "abre YouTube")
        o.dudosa = o.por_llamada = True
        dudas.clear()
        o._al_leer(o.hilo)
        assert dudas == sale, dudas
    # si duda de quién lo llamó, no se abre: lo comprueba callado con lo siguiente que oiga
    for resto, sigue, abre in (("", [(None, 3000), (None, 20000)], True),         # habla la tele y luego tú
                               ("", [(None, 3000)] * 3, False), ("abre YouTube", [], False),
                               ("", [("", 3000)], True),                           # lo llaman dos veces seguidas: ahora sí pregunta
                               ("", [("tarde", 0), (None, 20000)], False)):        # pasó el rato: hablar ya no lo abre
        o, hechos, suena = vigilante("")
        o.solo_tu_voz, oye = True, [resto]
        brooh_voz.leer_llamada = lambda audio: oye[0]
        suena(1, 3000)
        revisado(o)
        assert not hechos and o.vigilando, "se abrió sin saber quién lo llamó"
        for oye[0], volumen in sigue:
            if oye[0] == "tarde":
                o.duda = 0.0
                continue
            revisado(o)                                                        # la pausa entre frase y frase
            suena(1, volumen)
            revisado(o)
        assert hechos == (["llamado", "escuchando"] if abre else []) and o.vigilando is not abre, (resto, sigue, hechos)
        assert not abre or o.dudosa is (oye[0] == "") and len(o.datos) > 0
        o.cancelar()
    hilo = brooh_voz.HiloWhisper(otra, solo_tu_voz=True)
    hilo.run()
    assert hilo.ajena and hilo.resultado == "", "escribió lo que dijo otra persona"
    # un «adiós» trae tan poca voz que a veces no te reconoce: si es corto revisa si te despediste, y nada más
    with patch.object(brooh_voz, "modelo_oido", lambda carpeta: None), patch.object(brooh_voz, "leer_frase", lambda modelo, datos, segundos: (oyo.append(1) or dicho, "es")):
        for dicho, segundos, sale in (("Adiós.", 2, "Adiós."), ("Oye Brooh, hasta luego", 2, "hasta luego"), ("ya no me escuches", 2, "adiós"), ("abre YouTube", 2, ""), ("gracias", 2, ""), ("adiós", 6, "")):
            hilo, oyo = brooh_voz.HiloWhisper(numpy.full(16000 * segundos, 3000, numpy.int16).tobytes(), solo_tu_voz=True), []
            hilo.run()
            assert (hilo.resultado, hilo.ajena) == (sale, not sale) and len(oyo) == (segundos < 6), (dicho, segundos, hilo.resultado)
    # con otro micrófono suenas distinto: tu voz se guarda una vez por cada uno, y cuenta la del que está abierto
    tuyo, en_audifonos = brooh_voz._muestras(tuya), brooh_voz._muestras(otra)
    with patch.dict(brooh_voz._MICRO, nombre="Audífonos", telefono=True):
        assert not brooh_voz.conoce_tu_voz_con("Audífonos") and brooh_voz.es_tu_voz(tuyo) and not brooh_voz.es_tu_voz(en_audifonos)
        brooh_voz.guardar_mi_voz([otra] * 3, "Audífonos")
        for _ in range(2):
            assert brooh_voz.conoce_tu_voz_con("Audífonos") and not brooh_voz.conoce_tu_voz_con("Laptop")
            assert brooh_voz.es_tu_voz(en_audifonos) and brooh_voz.es_tu_llamada(en_audifonos)
            assert not brooh_voz.es_tu_voz(tuyo) and not brooh_voz.es_tu_llamada(tuyo), "con los audífonos comparó con tu voz de la laptop"
            brooh_voz._QUIEN.clear()                                           # como al abrir Brooh otra vez
        largo = numpy.zeros(48000, dtype=numpy.float32)
        for telefono, cuanto, vale in ((True, 0.45, False), (True, 0.49, True), (False, 0.45, True)):      # por Bluetooth todas las voces se parecen más
            suya = float(cuanto) * brooh_voz.mi_voz()[0] + (1 - cuanto ** 2) ** 0.5 * numpy.array([-brooh_voz.mi_voz()[0][1], brooh_voz.mi_voz()[0][0]])
            with patch.dict(brooh_voz._MICRO, telefono=telefono), patch.object(brooh_voz, "huella_de_voz", lambda datos: suya):
                assert brooh_voz.es_tu_voz(largo) is vale, (telefono, cuanto)
    with patch.dict(brooh_voz._MICRO, nombre="Laptop", telefono=False):        # con uno nuevo le sirven todas las que conoce
        assert brooh_voz.es_tu_voz(tuyo) and brooh_voz.es_tu_voz(en_audifonos)
        brooh_voz.guardar_mi_voz([tuya] * 3, "Laptop")
        assert brooh_voz.es_tu_voz(tuyo) and not brooh_voz.es_tu_voz(en_audifonos)
        dañado = brooh_voz._archivo_mi_voz("Audífonos")
        dañado.write_text("dañado", encoding="utf-8")
        brooh_voz._QUIEN.clear()
        assert brooh_voz.es_tu_voz(tuyo), "un archivo dañado se llevó a los demás"
    with patch.dict(brooh_voz._MICRO, nombre="Audífonos"):
        assert not brooh_voz.es_tu_voz(en_audifonos), "un archivo dañado le abre la puerta a cualquiera"
    # la aprende como suenas de cerca y también de lejos (los audífonos siempre están cerca)
    for telefono, cuantas in ((False, 6), (True, 3)):
        with patch.dict(brooh_voz._MICRO, nombre="", telefono=telefono), patch.object(brooh_voz, "huella_de_voz", lambda datos: oyo.append(datos) or numpy.array([1.0, 0.0])):
            oyo.clear()
            brooh_voz.guardar_mi_voz([tuya] * 3)
        assert len(oyo) == cuantas and (telefono or not any(numpy.allclose(lejos, tuyo) for lejos in oyo[3:])), (telefono, len(oyo))
    lejos = brooh_voz._de_lejos(tuyo, 0)
    assert len(lejos) == len(tuyo) and abs(numpy.abs(lejos).max() - tuyo.max()) < 0.01 and numpy.isfinite(brooh_voz._de_lejos(tuyo * 0, 0)).all()
    # y mientras hablas aprende cómo suenas hoy: lo que ya reconoció sin duda le ayuda con lo que sigue
    def suena(cuanto, lado=1):
        with patch.object(brooh_voz, "huella_de_voz", lambda datos: numpy.array([cuanto, lado * (1 - cuanto ** 2) ** 0.5])):
            return brooh_voz.es_tu_voz(largo)
    with patch.dict(brooh_voz._MICRO, nombre="", telefono=False):
        assert not suena(0.35) and suena(0.45) and not suena(0.35), "aprendió de una frase que quizá no era tuya"
        assert suena(0.6) and suena(0.35) and not suena(0.35, -1), "no aprendió cómo suenas hoy, o ya le cree a cualquiera"
        with patch.dict(brooh_voz._MICRO, nombre="Audífonos"):
            assert not suena(0.35), "con otro micrófono suenas distinto"
        for _ in range(9):
            suena(0.6)
        assert len(brooh_voz._QUIEN["hoy"]) == 6
        brooh_voz.guardar_mi_voz([tuya] * 3)
        assert not suena(0.35), "al enseñársela otra vez, empieza de nuevo"
        suena(0.6)
    brooh_voz.olvidar_mi_voz()
    assert not list(Path(carpeta).iterdir()) and brooh_voz.mi_voz() is None and "hoy" not in brooh_voz._QUIEN

# ---------- sus herramientas, la música y sus ajustes, hablando como hablas ----------
for frase, espera in (("quiero mandar una foto a la computadora", "celular"), ("cómo paso fotos de mi celular a la compu", "celular"),
                      ("quiero mandar una imagen para pasarla a pdf", "pdf"), ("cómo convierto una imagen a pdf", "pdf"), ("abre la libreta", "libreta"),
                      ("abre mi agenda", "agenda"), ("revisa mi correo", "correo"), ("quiero respirar un momento", "md_respirar")):
    accion = entender(frase)
    assert accion.datos == {"cual": "comando", "clave": espera} and not accion.permiso, (frase, accion)
for frase, clave, valor in (("no me molestes", "no_molestar", True), ("quita el no molestar", "no_molestar", False), ("enróllate", "enrollado", True),
                            ("quita la isla de música", "musica", False), ("ponte a la izquierda", "lugar", "izquierda")):
    assert entender(frase).datos == {"cual": "ajuste", "clave": clave, "valor": valor}, frase
assert entender("cambia al estilo ruinas").permiso and entender("cierra Brooh").permiso                    # lo reinicia o lo cierra: pregunta
assert entender("pon la canción Despacito").datos == {"buscar": "despacito"} and entender("otra canción").datos == {"tecla": "siguiente"}
assert entender("pon música").datos == {"cual": "musica"} and entender("más bajito").datos == {"cambio": "menos"}
for frase in ("juega Rocket League", "quiero jugar a Rocket League", "dale clic a Rocket League", "abre el juego Rocket League"):
    assert entender(frase).tipo == "app" and entender(frase).datos["nombre"] == "rocket league", frase
for frase, tipo, en_espanol in (("Open YouTube.", "web", "Abrir YouTube"), ("can you open the calculator please", "app", "Abrir la calculadora"), ("next song", "musica", "Pasar al siguiente"), ("resume the video", "musica", "Seguir con lo que tenías"), ("pause everything", "musica", "Poner pausa"), ("unmute", "volumen", "Regresar el sonido"), ("what am I watching", "herramienta", "Ver qué tienes puesto"),
                                ("turn it down", "volumen", "Bajar el volumen"), ("take a screenshot", "herramienta", "Captura de pantalla"),
                                ("start a 45 minute focus session", "herramienta", "Modo enfoque 45 min"), ("send a photo from my phone", "herramienta", "Del celular")):
    accion = entender(frase)
    assert accion and (accion.tipo, accion.titulo) == (tipo, en_espanol), (frase, accion)
assert all(map(brooh_voz.es_ingles, ("tell me a joke", "what is the capital of France", "I need help"))) and not any(map(brooh_voz.es_ingles, ("cuéntame un chiste", "sí", "no", "abre Spotify")))
assert entender("Open YouTube").hecho == "Done, opening YouTube." and entender("I have an exam tomorrow") is None and entender("what is the last one") is None
for frase, da in (("¿Cuánto es 17 por 24?", "408"), ("cuánto es 2 más 3 por 4", "14"), ("10 menos 4 menos 3", "3"), ("el 15% de 1,250", "187.5"), ("0.1 + 0.2", "0.3"),
                  ("what's 100 divided by 8", "12.5"), ("¿Cuánto es ocho por siete?", "56"), ("cuánto es ciento veinticuatro más treinta y uno", "155"), ("uno por uno", None), ("5 entre 0", None), ("5-3", None), ("24", None), ("cuánto es la mitad de 8", None)):
    assert ba.cuenta(frase) == da, (frase, ba.cuenta(frase))
with patch.dict(ba._APPS, nombres=["Rocket League", "Steam"]):
    assert entender("vamos a jugar Rocket League").datos["nombre"] == "rocket league" and entender("entra a Steam").tipo == "app"
    assert entender("quiero jugar fútbol") is None and entender("abre Minecraft").tipo == "app"      # si dices «abre», sí te avisa que no está
# ---------- «blog de notas»: adivina la app por cómo suena ----------
mias = ["Bloc de notas", "Computer Management", "Discord", "Disk Cleanup", "HP Smart", "McAfee", "Minecraft Launcher", "Obsidian", "Rocket League", "Steam", "WhatsApp", "Word"]
with patch.dict(ba._APPS, nombres=mias, tuyas=["Obsidian", "Rocket League"], carpetas={"universidad": Path.home() / "Universidad"}):
    for oyo, abre in (("abre blog de notas", "Abrir el Bloc de notas"), ("quiero el blog de notas", "Abrir el Bloc de notas"), ("ábreme el bloque de notas para escribir mi tarea", "Abrir el Bloc de notas"),
                      ("cierra el blog de notas", "Cerrar Bloc de notas"), ("abre estim", "Abrir Steam"), ("abre guor", "Abrir Word"), ("abre disco", "Abrir Discord"), ("hable Discord", "Abrir Discord"),
                      ("abre el guasap", "Abrir WhatsApp"), ("juega roquet lig", "Abrir Rocket League"), ("abre osidian", "Abrir Obsidian"), ("abre la carpeta universidad", "Abrir Universidad")):
        accion = entender(corregir_oido(oyo, mias))
        assert accion and accion.titulo == abre and not accion.permiso, (oyo, accion)
    assert entender("abre maincra").permiso and entender("abre maincra").titulo == "Abrir Minecraft Launcher"      # se parece poco: pregunta
    for frase in ("qué es un blog de notas", "hazme un blog de viajes", "vamos a comer", "vamos a la universidad", "necesito café", "quiero un proyecto", "quiero dormir"):
        assert entender(corregir_oido(frase, mias)) is None, (frase, entender(corregir_oido(frase, mias)))
    assert entender("abre el juego de los carritos").datos["duda"] and ba.app_mencionada("Abro Rocket League, el de los carros.") == "Rocket League"
    assert ba.app_mencionada("No la encuentro.") is None and "Rocket League" in ba.pista_oido()
assert entender("abre discord").datos == {"nombre": "discord", "duda": True}      # sin conocer tus apps no adivina: la busca al abrirla
with patch.object(ba, "abrir_app", side_effect=lambda d: d["nombre"] == "obsidian"), patch.object(ba, "apps_instaladas", lambda: mias):
    assert ba.hacer(entender("abre osidian")) == (True, "Listo, abrí Obsidian.") and not ba.hacer(entender("abre zzgrf"))[0]
for dicho, queda in (("No, espera, mejor abre Spotify", "abre Spotify"), ("No me espera, mejor abre Spotify", "abre Spotify"), ("¡No, para!", ""), ("Espera.", ""),
                     ("Oye Brooh, para", ""), ("Wait, open Spotify", "open Spotify"), ("No, me refería a la de Italia", "me refería a la de Italia"),
                     ("No, perdón, ¿cuál es la capital de Italia?", "¿cuál es la capital de Italia?"), ("No, ¡para!", ""),
                     ("para la música", "para la música"), ("no me molestes", "no me molestes"), ("No entiendo", "No entiendo")):
    assert brooh_voz.sin_interrupcion(dicho) == queda, (dicho, brooh_voz.sin_interrupcion(dicho))
# ---------- oye mientras él habla, y su propio eco no cuenta ----------
import numpy
azar = numpy.random.default_rng(4)


def sonido_de_voz(segundos, tono):
    """Algo parecido a una voz: sílabas con sus armónicos."""
    t = numpy.arange(int(segundos * 16000)) / 16000
    silabas = numpy.repeat(azar.uniform(0, 1, int(segundos * 5) + 1) ** 2, 3200)[:len(t)]
    return silabas * sum(numpy.sin(2 * numpy.pi * tono * k * t + k) / k for k in range(1, 25)) * 3000


suya, tuya, reloj_falso = sonido_de_voz(8, 130), sonido_de_voz(1.5, 210), [1000.0]
boca = type("Boca", (), {"hablando": True, "pausada": False, "frase": "", "dijo": [], "usa_voz_natural": lambda s: True})()
boca.tonos = brooh_voz.tonos_de(suya, 16000)
boca.sonaba = lambda cuando: boca.tonos[int((cuando - 1000) / 0.025)] if 0 <= int((cuando - 1000) / 0.025) < len(boca.tonos) else 0.0
llega_al_micro = numpy.concatenate([numpy.zeros(1600), suya])[:len(suya)] * 0.6 + azar.normal(0, 20, len(suya))      # 0.1 s después
for encimada in (False, True):
    oye, oyo = brooh_voz.Oido(), []
    oye.boca, oye.oyendo, oye.platicando, oye.interrumpiendo = boca, True, True, True
    oye.interrumpe.connect(lambda: oyo.append(reloj_falso[0]))
    oye.inicio = oye.ultimo_dato = 1000.0
    oye.fin = 9999.0
    oye._entender = lambda: None                                               # aquí no se transcribe: solo si se calla y cuándo
    micro = llega_al_micro.copy()
    if encimada:
        micro[80000:80000 + len(tuya)] += tuya
    with patch.object(brooh_voz.time, "monotonic", lambda: reloj_falso[0]), patch.object(brooh_voz, "descarga_lista", lambda que: True), \
            patch.object(brooh_voz, "te_interrumpe", lambda datos: True), patch.object(brooh_voz.HiloInterrumpe, "start", lambda hilo: hilo.run()):
        for i in range(0, len(micro) - 400, 400):
            reloj_falso[0] = 1000 + (i + 400) / 16000
            oye._recibir(micro[i:i + 400].astype(numpy.int16).tobytes())
            if i % 1600 == 0 and not oyo:
                oye._revisar()
    assert (1005 < oyo[0] < 1006.6) if encimada else not oyo, (encimada, oyo)
# ---------- se trababa: su eco lo callaba. Ahora se calla solo si reconoce tu voz ----------
yo, el = numpy.eye(3, dtype=numpy.float32)[:2]
class Modelo:                                                                  # la voz le llega siempre con un siseo: los silencios en cero lo confunden
    accept_waveform, input_finished = lambda self, _, datos: vistos.append(datos), lambda self: None
    create_stream, compute = lambda self: self, lambda self, _: [3.0, 4.0]
vistos, limpio = [], numpy.concatenate([numpy.zeros(4000), 0.5 * numpy.sin(numpy.arange(8000) * 0.1), numpy.zeros(4000)]).astype(numpy.float32)
with patch.dict(sys.modules, sherpa_onnx=SimpleNamespace()), patch.dict(brooh_voz._QUIEN, modelo=Modelo()):
    assert [round(float(x), 2) for x in brooh_voz.huella_de_voz(limpio)] == [0.6, 0.8] and len(brooh_voz.huella_de_voz(limpio)) == 2
assert 0 < abs(vistos[0][:4000]).max() < 0.01 and (vistos[0] == vistos[1]).all() and vistos[0].dtype == numpy.float32, "le llegan silencios en cero, o cada vez distinto"
with patch.object(brooh_voz, "mi_voz", lambda: yo), patch.object(brooh_voz, "huella_de_voz", lambda datos: suena), patch.dict(brooh_voz._QUIEN, {"suya": el}):
    for suena, es in ((el * 0.5 + yo * 0.2, False), (yo * 0.5 + el * 0.1, True), (yo * 0.4 + el * 0.28, True), (yo * 0.25 + el * 0.2, "quizá"), (yo * 0.1 + el * 0.1, None)):
        assert brooh_voz.te_interrumpe(b"\0" * 32000) == es, (suena, brooh_voz.te_interrumpe(b"\0" * 32000))
    with patch.object(brooh_voz, "mi_voz", lambda: None):
        suena = el * 0.5
        assert brooh_voz.te_interrumpe(b"\0" * 32000) is False               # sin conocer tu voz, al menos conoce la suya
oye, oyo = brooh_voz.Oido(), []
oye.boca, oye.oyendo, oye.voz_oida, oye.datos = boca, True, 0.6, bytearray(32000)
oye.interrumpe.connect(lambda: oyo.append(1))
with patch.object(brooh_voz, "descarga_lista", lambda que: True), patch.object(brooh_voz.HiloInterrumpe, "start", lambda hilo: hilo.run()):
    with patch.object(brooh_voz, "te_interrumpe", lambda datos: False):
        oye._averiguar()
    assert not oyo and not oye.paro and oye.voz_oida == 0                      # era él: lo tira y sigue hablando
    oye.voz_oida = 0.6
    with patch.object(brooh_voz, "te_interrumpe", lambda datos: None):
        oye._averiguar()
    assert not oyo and oye.voz_oida == 0.6                                     # no quedó claro: sigue hablando y sigue oyendo
    with patch.object(brooh_voz, "te_interrumpe", lambda datos: "quizá"):
        oye.voz_oida = 1.0
        oye._averiguar()
        assert not oyo                                                         # parecía él mismo o tú: una vez no basta…
        oye.voz_oida = 1.4
        oye._averiguar()
    assert oyo == [1] and oye.paro                                             # …dos sí
boca.dijo, oye.encima = ["¿Te sientes mejor o sigues con esa sensación de pesadez?", "¿Quieres que cierre Chrome ahora?"], True
for llego, queda in (("Sensación de pesadez. Ciérrame el administrador de tareas.", "Ciérrame el administrador de tareas."), ("Con esa sensación de pesadez.", ""),
                     ("Cierra Chrome ahora.", "Cierra Chrome ahora."), ("Me siento mejor. Gracias.", "Me siento mejor. Gracias."), ("Chrome.", "Chrome.")):
    assert oye._sin_su_voz(llego) == queda, (llego, oye._sin_su_voz(llego))
oye.encima = False
assert oye._sin_su_voz("Con esa sensación de pesadez.") == "Con esa sensación de pesadez."      # él ya llevaba rato callado: lo dijiste tú
# ---------- lo que no se pudo, no dice «Listo», y el cerebro sabe cómo va la PC de verdad ----------
with patch.object(ba, "ventanas_abiertas", lambda: [ba.Ventana(1, "Administrador de tareas", "taskmgr.exe", "TaskManagerWindow")]), \
        patch.object(ba, "procesos_de", lambda nombre: ["Taskmgr.exe"]), patch.object(ba, "_pedir_cierre", lambda v: "protegida"), patch.multiple(ba, ES_WINDOWS=True, ES_MAC=False):
    assert ba.hacer(entender("cierra el administrador de tareas")) == (False, "No pude cerrar el Administrador de tareas. Windows lo protege: ciérralo con su X.")
with patch.object(ba, "bloquear_pc", lambda: False):
    assert ba.hacer(entender("bloquea la pc")) == (False, "No pude hacerlo esta vez.")
for frase, habla in (("¿Qué programas están usando más memoria?", True), ("¿Cuántas pestañas tengo abiertas?", True), ("Mi memoria está muy llena", True), ("¿Ya lo cerraste?", True),
                     ("tengo demasiadas cosas abiertas", True), ("¿Por qué va tan lenta?", True), ("Explícame qué es un programa social", False), ("los procesos de la mitosis", False),
                     ("cómo mejoro mi memoria para el examen", False), ("¿cuándo cerraron las escuelas?", False)):
    assert bool(ia.HABLA_DE_TU_PC.search(ba.normalizar(frase))) is habla, frase
assert ba.como_va_tu_pc().startswith("[" + ia.DATOS_TUYOS[0])                  # con esa marca, la respuesta nunca va a la nube
assert brooh_voz.sin_repetir("Cierra el blog de notas. Cierra el blog de notas. Cierra el blog de notas. Cierra el") == "Cierra el blog de notas."
assert brooh_voz.sin_repetir("Abre YouTube. Luego pon música.") == "Abre YouTube. Luego pon música."
for frase in ("vamos a comer", "vamos a la tienda", "muéstrame cómo se hace una suma", "qué es un pdf", "resume este pdf", "quiero comprar una libreta", "pon atención", "cuál es la mejor canción de Queen", "mi celular no prende",
              "quiero hablar de música", "cómo quito una mancha en una foto", "manda un mensaje a mi mamá", "qué es una agenda"):
    assert entender(frase) is None, (frase, entender(frase))                  # preguntas y plática: van al cerebro

# Windows limpia el micrófono y deforma las palabras. La señal limpia dice cuándo hablas; la original, qué dices
VOZ_LIMPIA, VOZ_ORIGINAL = (numpy.full(640, fuerte, numpy.int16).tobytes() for fuerte in (5000, 300))


class Original:
    no_entrega, cerrado, llega = lambda self: False, False, VOZ_ORIGINAL
    lee = lambda self: None if self.llega is None else (self.llega, bytes(len(self.llega)))      # y en las bocinas, silencio

    def cerrar(self):
        self.cerrado = True


o, hechos, suena = vigilante(None)
o.dispositivo, o.original, o.abierto = SimpleNamespace(readAll=lambda: QByteArray(limpio)), Original(), "Laptop"
limpio = VOZ_LIMPIA
for _ in range(25):
    o._leer()
assert set(numpy.frombuffer(bytes(o.datos), numpy.int16)) == {300}, "entiende la señal deformada"
assert o.hablo and 0.9 < o.voz_oida < 1.1 and o.nivel_actual == 1.0
limpio = bytes(1280)
for _ in range(25):
    o._leer()
assert 0.9 < o.voz_oida < 1.1, "el ruido del cuarto no lo deja saber que terminaste"
with patch.object(brooh_voz, "tonos_de", lambda sonido, frecuencia: 1 / 0 if sonido[0] else numpy.zeros((1, 14))), \
        patch.object(o, "boca", SimpleNamespace(hablando=True, pausada=False, sonaba=lambda cuando: numpy.zeros(14), usa_voz_natural=lambda: True)):
    o._leer()                                                                  # su propio eco también se mide en la limpia
o.original.llega, limpio = None, VOZ_LIMPIA                                    # se desconectó: sigue con la limpia
o._leer()
assert bytes(o.datos[-1280:]) == VOZ_LIMPIA
quedo = o.original
o._cerrar_micro()
assert quedo.cerrado and o.original is None, "dejó el micrófono abierto"
o, hechos, suena = vigilante(None)
o.dispositivo, o.original, o.abierto = SimpleNamespace(readAll=lambda: QByteArray(limpio)), Original(), "Laptop"
o.original.no_entrega, o.original.llega, quedo = lambda: True, bytes(1280), o.original     # un micrófono que lo acepta, pero no entrega nada: no se queda sordo
for _ in range(25):
    o._leer()
assert quedo.cerrado and o.original is None and o.sin_original == "Laptop" and bytes(o.datos[-1280:]) == VOZ_LIMPIA
o._cerrar_micro()
assert brooh_voz.original_de(SimpleNamespace(id=lambda: QByteArray(b"no existe"))) is None
# con la PC ocupada, el original empieza tarde: lo espera. Antes se rendía, y hasta reiniciar entendía la señal deformada
if sys.platform == "win32":                                                    # ese módulo habla con Windows: en Mac no se usa
    from microfono_original import MicrofonoOriginal
    lento = MicrofonoOriginal("")
    assert lento.lee() == (b"", b"") and not lento.no_entrega()                    # todavía se está abriendo
    o, hechos, suena = vigilante(None)
    o.dispositivo, o.original, o.abierto = SimpleNamespace(readAll=lambda: QByteArray(VOZ_LIMPIA * 10)), lento, "Laptop"
    o._leer()
    assert o.voz_oida >= o.VOZ_MINIMA and o.original is lento and o.sin_original is None, "se rindió porque empezó tarde"
    lento.funciona = True
    lento.listo.set()
    lento.trozos.append((10_000_000, VOZ_ORIGINAL, time.monotonic() - 1))
    o._leer()
    assert bytes(o.datos).endswith(VOZ_ORIGINAL) and lento.suena
    lento.suena, lento.desde = False, time.monotonic() - 3
    o._leer()
    assert o.original is None and o.sin_original == "Laptop" and time.monotonic() < o.otra_vez < time.monotonic() + 301
    o._cerrar_micro()
    lento.funciona = False
    assert lento.lee() is None                                                     # se desconectó
    with patch.object(MicrofonoOriginal, "start", lambda self: None), patch.object(brooh_voz, "ES_WINDOWS", True):
        assert brooh_voz.original_de(SimpleNamespace(id=lambda: QByteArray(b"lento"))) is not None, "tardó en abrir y lo descartó"


# ---------- un video hablando no reemplaza lo que dices: se resta lo que salía por las bocinas ----------
def habla_falsa(semilla, segundos, tono):
    """Algo que cambia como una voz: un zumbido con sílabas y soplidos."""
    al_azar, t = numpy.random.default_rng(semilla), numpy.arange(16000 * segundos) / 16000
    silabas = numpy.repeat(al_azar.uniform(0, 1, segundos * 8), 2000)
    baila = tono * (1 + 0.2 * numpy.repeat(al_azar.uniform(-1, 1, segundos * 8), 2000))
    return (silabas * (numpy.sign(numpy.sin(2 * numpy.pi * numpy.cumsum(baila) / 16000)) + al_azar.normal(0, 0.3, len(t))) * 0.1).astype(numpy.float32)


a_bytes = lambda datos: (datos.clip(-1, 1) * 32767).astype(numpy.int16).tobytes()
el_video, dices = habla_falsa(1, 9, 210), habla_falsa(2, 9, 120)
dices[:5 * 16000] = 0                                                          # cinco segundos de puro video y luego hablas
cuarto = numpy.random.default_rng(3).normal(0, 1, 2400) * numpy.exp(-numpy.arange(2400) / 400) * 0.05
cuarto[0] = 1
rebota = numpy.concatenate([numpy.zeros(900), numpy.convolve(el_video, cuarto)])[:len(el_video)].astype(numpy.float32)      # llega tarde y con eco
frase = 4 * 16000
parecido = lambda audio: numpy.corrcoef(numpy.frombuffer(audio, numpy.int16), dices[-frase:])[0, 1]
junto = a_bytes(rebota + dices)
assert parecido(junto[-frase * 2:]) < 0.8 and parecido(brooh_voz.solo_lo_tuyo(junto[-frase * 2:], (junto, a_bytes(el_video)))) > 0.95, "no le quitó el video"
adelantado = numpy.concatenate([numpy.zeros(3000, numpy.float32), el_video])[:len(el_video)]
assert parecido(brooh_voz.solo_lo_tuyo(junto[-frase * 2:], (junto, a_bytes(adelantado)))) > 0.95, "Windows marcó las bocinas con la hora adelantada"
puro = a_bytes(rebota)
assert brooh_voz.solo_lo_tuyo(puro[-frase * 2:], (puro, a_bytes(el_video))) == b"", "un video sin nadie hablando no es una frase"
solo = a_bytes(dices)
assert parecido(brooh_voz.solo_lo_tuyo(solo[-frase * 2:], (solo, a_bytes(el_video)))) > 0.98, "con audífonos no hay nada que quitar"
assert brooh_voz.solo_lo_tuyo(solo[-frase * 2:], (solo, bytes(len(solo)))) == brooh_voz.solo_lo_tuyo(solo[-frase * 2:], None) == solo[-frase * 2:]
for conoce in (True, False):
    hilo = brooh_voz.HiloWhisper(puro[-frase * 2:], solo_tu_voz=conoce, juntos=(puro, a_bytes(el_video)))
    hilo.run()
    assert (hilo.resultado, hilo.ajena) == ("", conoce), "contestó a un video"
# el micrófono y las bocinas llegan en pedazos y a destiempo: se acomodan por su hora
if sys.platform == "win32":
    from microfono_original import Bocinas
    bocinas, hora_de = Bocinas(), lambda muestra: muestra * 10_000_000 // 16000
    bocinas.anotar(hora_de(1000), b"\1\0" * 160)
    bocinas.anotar(hora_de(1165), b"\2\0" * 160)                                    # el reloj brincó cinco muestras: va seguido
    assert bocinas.entre(990, 20) == bytes(20) + b"\1\0" * 10 and bocinas.entre(1155, 10) == b"\1\0" * 5 + b"\2\0" * 5
    bocinas.anotar(hora_de(5320), b"\3\0" * 160)                                    # un rato sin sonar nada
    assert bocinas.entre(1315, 10) == b"\2\0" * 5 + bytes(10) and bocinas.entre(5475, 10) == b"\3\0" * 5 + bytes(10) and bocinas.entre(9000, 3) == bytes(6)
o = brooh_voz.Oido()
for _ in range(100):
    o.datos.extend(b"\5\0" * 640)
    o._guardar(b"\5\0" * 640, b"\0\4" * 640)
assert o.suena_algo() and len(o._juntos()[0]) == len(o._juntos()[1]) == len(o.oyo)
del o.datos[:-3200]
assert [len(x) for x in o._juntos(640)] == [128000 - 640] * 2
o.boca = SimpleNamespace(hablando=True)
for _ in range(100):
    o._guardar(b"\5\0" * 640, bytes(1280))
assert o.suena_algo() and len(o.oyo) == 256000, "mientras Brooh habla no cuenta: también sale por las bocinas"
o._guardar(None, None)
assert o._juntos() is None
brooh_voz.oido_listo, brooh_voz.leer_llamada = antes


# ---------- contesta rápido: empieza a entenderte antes de estar seguro de que terminaste ----------
class WhisperDeMentira(brooh_voz.QThread):
    listo, hechos = brooh_voz.Signal(object), []

    def __init__(self, audio, idioma, solo_tu_voz=False, callado=None, juntos=None):
        super().__init__()
        self.ajena = False
        self.resultado, self.texto = None, f"frase {len(self.hechos)}"
        self.hechos.append(len(audio))

    def run(self):
        self.resultado = self.texto
        self.listo.emit(self)


with patch.object(brooh_voz, "HiloWhisper", WhisperDeMentira), patch.object(brooh_voz, "oido_listo", lambda: True), \
        patch.object(brooh_voz, "ES_MAC", False):
    o, oidas = brooh_voz.Oido(), []
    o._abrir_micro, o._preparar = lambda: True, lambda *_: None
    o.escuchado.connect(oidas.append)
    o.empezar()
    habla = lambda: [o._recibir(numpy.full(800, 5000, numpy.int16).tobytes()) for _ in range(20)]
    habla()
    o.ultimo_sonido -= 0.5
    o._revisar()
    assert o.adelanto is not None and o.oyendo                                # una pausa corta: ya la va entendiendo, y sigue oyendo
    QTest.qWait(60)
    assert not oidas, "contestó antes de que terminaras"
    habla()                                                                   # seguiste hablando: lo adelantado se tira
    assert o.adelanto is None
    for pausa in (0.5, 0.95):
        o.ultimo_sonido = time.monotonic() - pausa
        o._revisar()
    for _ in range(500):                                                      # con la PC ocupada, el hilo tarda en arrancar
        if oidas and not o.hilos:                                             # y a que termine de cerrarse
            break
        QTest.qWait(10)
    assert oidas == ["frase 1"] and len(WhisperDeMentira.hechos) == 2 and WhisperDeMentira.hechos[1] > WhisperDeMentira.hechos[0]
assert brooh_voz.SE_REPITE.search("Cuéntame un chisco. Cuéntame un chisco.") and not brooh_voz.SE_REPITE.search("Abre YouTube y sube el volumen.")
assert "voz alta" in ia.instrucciones(ia.Memoria(), "local", hablado=True)[0] and "voz alta" not in ia.instrucciones(ia.Memoria(), "local")[0]
assert brooh_voz.apps_instaladas() is brooh_voz.apps_instaladas()             # buscarlas tarda 3 s: una vez, no en cada frase

import sistema
assert sistema.nadie_en_la_pc(-1)                                             # pasó más de ese tiempo sin tocarla: suelta el micrófono
import brooh_acciones                                                          # una app con acento rompía la lista de la tienda
with patch.object(brooh_acciones.subprocess, "run", lambda *a, **k: SimpleNamespace(stdout="Cámara|cam!App\nReloj|reloj!App" if k.get("encoding") == "utf-8" else None)):
    assert brooh_acciones._el_mas_parecido(brooh_acciones._apps_de_la_tienda(), "camara") == "cam!App"
assert brooh_acciones._el_mas_parecido([("Rocket League®", "a"), ("League of Legends", "b")], "rocket league") == "a"
assert brooh_acciones._el_mas_parecido([("Steam", "a")], "minecraft") is None
print("Oye Brooh: bien", flush=True)

antes = brooh_voz.OIDOS, brooh_voz.oido_disponible, brooh_voz.voz_natural_disponible
brooh_voz.OIDOS, brooh_voz.oido_disponible, brooh_voz.voz_natural_disponible = {que: Path(tempfile.mkdtemp()) for que in antes[0]}, lambda: True, lambda: True
for que in (None, "oido", "oido_preciso"):                                    # con los dos, usa el preciso; a medias, ninguno
    for archivo in {None: (), "oido": brooh_voz.WHISPER_ARCHIVOS, "oido_preciso": brooh_voz.PARAKEET_ARCHIVOS}[que]:
        assert brooh_voz.carpeta_oido() != brooh_voz.OIDOS[que], "usa un oído a medio descargar"
        (brooh_voz.OIDOS[que] / archivo).touch()
    assert brooh_voz.carpeta_oido() == brooh_voz.OIDOS.get(que), que
brooh_voz.OIDOS, brooh_voz.oido_disponible, brooh_voz.voz_natural_disponible = antes
assert {"whisper-base/model.bin", *(f"{carpeta.name}.tar.bz2" for _, carpeta, _, _ in brooh_voz.COMPRIMIDOS.values())} <= set(brooh_voz.HUELLAS)      # ninguno sin verificar

class OyeEsto(brooh_voz.OidoPreciso):
    def __init__(self, texto):
        self.motor = SimpleNamespace(create_stream=lambda: SimpleNamespace(accept_waveform=lambda *a: None, result=SimpleNamespace(text=texto)), decode_stream=lambda f: None)
for dicho, sale in (("See.", ("Sí.", "es")), ("Open the calculator.", ("Open the calculator.", "en")), (" Abre YouTube. ", ("Abre YouTube.", "es"))):
    assert brooh_voz.leer_frase(OyeEsto(dicho), numpy.zeros(16000), 5) == sale, dicho
for dicho, sale in (("Oye bro, abre YouTube.", "abre YouTube."), ("Oye bro.", ""), ("Oye Bruno, ven.", None), ("Oye buru.", None),
                    ("Hoy hubo mucho tráfico.", None)):                          # solo con el oído preciso
    with patch.object(brooh_voz, "oido_completo", lambda que: False), patch.object(brooh_voz, "modelo_oido", lambda c: OyeEsto(dicho)):
        assert brooh_voz.leer_llamada(b"\1\0" * 16000) == sale, dicho
# un timbre o un golpe: con la pista lee «Oye Brooh», y sin ella cualquier cosa
for sin, fino, sale in (("¡Suscríbete!", "", None), ("POR POR POR", "Whoa.", None), ("Oye, ven.", "O yeven.", None), ("Oye brú.", "", ""), ("Hoy es pro", "", ""),
                        ("only blue are", "", ""), ("¿Adié lo?", "Oye bro.", "")):
    with patch.object(brooh_voz, "oido_completo", lambda que: True), patch.object(brooh_voz, "_oir", lambda *a: None), \
            patch.object(brooh_voz, "modelo_oido", lambda c: OyeEsto(fino) if c == brooh_voz.OIDOS["oido_preciso"] else None), \
            patch.object(brooh_voz, "_escribir", lambda m, o, pista="", **k: "Oye Brooh." if pista else sin):
        assert brooh_voz.leer_llamada(b"\1\0" * 16000) == sale, (sin, fino)


# de corrido junta tu nombre con lo que pides, y el oído preciso descarta lo que no era contigo
for con, sin, fino, tanto, sale in (
        ("Oye Broqueora es.", "¿Oye broquera vez?", "Oye, bro, ¿qué hora es?", 0.8, "qué hora es?"), ("Oye proponte emporizador.", "Hoy propon.", "Oye, pero pon un temporizador.", 0.0, "pon un temporizador."),
        ("Oye Broqueora es.", "oye bloque", "", 0.5, "Oye Broqueora es."), ("Oye Profe una duda.", "Oye profe", "Oye, profe, una duda.", 0.0, None),
        ("Oye Brooh, se la pisa.", "Oye, probaste", "Oye, ¿probaste la pizza?", 0.26, None), ("Oye Brooh, no te creas.", "hoy el broma", "Oye, broma, no te creas.", 0.4, None),
        ("Oye Prestame.", "Oye, pero", "Oye, pero ya es tarde.", 0.05, None), ("Hoy brincamos.", "", "Oye, bro.", 0.9, None)):
    with patch.object(brooh_voz, "oido_completo", lambda que: True), patch.object(brooh_voz, "_oir", lambda *a: "lo que oyó"), \
            patch.object(brooh_voz, "_que_tan_bro", lambda *a: tanto), \
            patch.object(brooh_voz, "modelo_oido", lambda c: OyeEsto(fino) if c == brooh_voz.OIDOS["oido_preciso"] else None), \
            patch.object(brooh_voz, "_escribir", lambda m, o, pista="", **k: con if pista else sin):
        salio = brooh_voz.leer_llamada(b"\1\0" * 16000)
        assert salio == sale or (salio or "").strip("¿ ") == sale, (con, fino, salio)


# hablabas o algo sonó justo antes, sin medio segundo de pausa: «Oye Brooh» viene al final de la frase
def pedazos(*partes):
    return b"".join(numpy.resize(numpy.array([volumen, -volumen], numpy.int16), int(segundos * 16000)).tobytes() for segundos, volumen in partes)


for audio, dura in ((pedazos((1, 5000), (0.2, 0), (0.8, 5000), (0.5, 0)), 1.4), (pedazos((1, 5000), (0.2, 0), (0.4, 5000), (0.2, 0), (0.4, 5000)), 1.1),
                    (pedazos((2, 5000)), None), (pedazos((0.5, 0), (0.8, 5000), (0.5, 0)), None), (pedazos((1, 5000), (0.2, 0), (2, 5000)), None),
                    (pedazos((1, 5000), (0.2, 0), (0.2, 5000)), None), (b"", None)):
    ultimo = brooh_voz.lo_ultimo(audio)
    assert (ultimo is None) if dura is None else dura - 0.1 < len(ultimo) / 32000 < dura + 0.1 and audio.endswith(ultimo), (dura, ultimo and len(ultimo) / 32000)
junto = pedazos((1, 5000), (0.2, 0), (0.8, 5000), (0.3, 0))
for lee, sale in ((lambda audio: "" if len(audio) < 50000 else None, ""), (lambda audio: "abre YouTube" if len(audio) < 50000 else None, None), (lambda audio: None, None)):
    with patch.object(brooh_voz, "leer_llamada", lee), patch.object(brooh_voz, "es_tu_llamada", lambda datos: comparo.append(len(datos)) or True):
        comparo, salio, llamada = [], [], brooh_voz.HiloLlamada(junto, solo_tu_voz=True)
        llamada.listo.connect(salio.append)
        llamada.run()
        assert salio == [sale] and all(n < 25000 for n in comparo), "compara tu voz solo con la llamada, sin lo que sonó antes"


class LetrasDeMentira:                                                         # « Oye» son dos letras de las suyas, y «,» una más
    SUYAS = ["Ġbro", "ĠBro", "Ġbru", "ĠBru", "Ġno", "Ġven"]

    def token_to_id(self, letra):
        return self.SUYAS.index(letra) if letra in self.SUYAS else 9

    def encode(self, texto, **_):
        return SimpleNamespace(ids=[7] * (3 if texto.endswith(",") else 2) if texto.startswith(" Oye") and len(texto) < 6 else [8] * 5)


def oye_que(con, sin):
    """Un Whisper que escribe otra cosa, pero al que «bro» le parece así de probable después de «Oye»: con la pista y sin ella."""
    def generate(oido, pedidos, max_length, return_logits_vocab, **_):
        cuantas = sum(letra == 7 for letra in pedidos[0])
        assert return_logits_vocab and max_length > len(pedidos[0])
        tanto = con if 8 in pedidos[0] else sin
        lugar = numpy.log(numpy.array([tanto * 0.75, tanto * 0.25, 1e-12, 1e-12, 1 - tanto, 1e-12]))
        return [SimpleNamespace(logits=[[numpy.log(numpy.full(6, 1 / 6))[None]] * cuantas + [lugar[None]] + [numpy.zeros((1, 6))]])]
    return SimpleNamespace(hf_tokenizer=LetrasDeMentira(), model=SimpleNamespace(generate=generate))


# con eco escribe «Oye, no» o «¡Voy a ir!», pero «bro» todavía le parece probable. Los números son de voces y ruidos de verdad
for sin, tantos, sale in (("Oye, no.", (0.64, 0.008), ""), ("¡Voy a ir!", (0.55, 0.012), ""), ("oyendo", (0.93, 0.004), ""),
                          ("Oh, yeah, loco.", (0.82, 0.0005), None), ("¿Ogi, pero no?", (0.75, 0.0006), None), ("¡Suscríbete!", (0.41, 0.002), None)):
    with patch.object(brooh_voz, "oido_completo", lambda que: True), patch.object(brooh_voz, "_oir", lambda *a: "lo que oyó"), \
            patch.object(brooh_voz, "modelo_oido", lambda c: OyeEsto("Oh yeah.") if c == brooh_voz.OIDOS["oido_preciso"] else oye_que(*tantos)), \
            patch.object(brooh_voz, "_escribir", lambda m, o, pista="", **k: "Oye Brooh." if pista else sin):
        assert brooh_voz.leer_llamada(b"\1\0" * 16000) == sale, (sin, tantos)
assert brooh_acciones.corregir_oido("Bájala el brillo que me lastima los ojos.") == "Bájale al brillo que me lastima los ojos."
for oyo, orden in (("Con música tranquila.", "Pon música tranquila."), ("con música para estudiar", "Pon música para estudiar"), ("Con el volumen a 50.", "Pon el volumen a 50."),
                   ("Con la canción Tití me preguntó", "Pon la canción Tití me preguntó"), *((igual, igual) for igual in (
                       "Con música estudio mejor.", "Con música de fondo estudio mejor.", "Con calma.", "Con mucho gusto.", "Con mis amigos.", "Con la tarea de cálculo tengo dudas."))):
    assert brooh_acciones.corregir_oido(oyo) == orden, (oyo, brooh_acciones.corregir_oido(oyo))      # «Pon» le suena a «Con»

import despertar
import salidas
import sonidos
assert max(salidas.DESPIERTA, salidas.SE_DUERME) < 0.8 and max(salidas.SE_GUARDA, salidas.SE_MUESTRA, salidas.OYE, salidas.ADIOS) < 1.2      # nunca te hace esperar
assert acercar(0.98, 1.0, 0.05) == 1.0 and acercar(0.02, 0.0, 0.05) == 0.0 and abs(acercar(0.5, 1.0, 0.1) - 0.6) < 1e-9                       # llega justo, sin pasarse
instrumentos = set()
for estilo, _ in ESTILOS:
    aplicar_tema(estilo=estilo)
    pasos = [despertar.medida(i / 100) for i in range(101)]
    assert all(x[0] <= y[0] + 0.01 and x[1] <= y[1] + 0.01 for x, y in zip(pasos, pasos[1:])), (estilo, "se encoge al abrir")
    assert pasos[-1] == (PANTALLA_ANCHO, PANTALLA_ALTO), (estilo, pasos[-1])
    recetas = sonidos._recetas(sonidos.MATERIAL_ACTUAL)
    assert {f"{que}{i}" for que in ("saca", "mete") for i in range(1, 6)} | {"abre", "cierra"} <= set(recetas), estilo      # la maleta
    for nombre in recetas:
        onda = np.frombuffer(sonidos._onda(*recetas[nombre])[44:], np.int16) / 32768
        assert 0.02 < abs(onda).max() < 0.2 and abs(np.diff(onda)).max() < 0.03, (estilo, nombre, "suena fuerte o truena")
    instrumentos.add(sonidos._onda(*recetas["listo"]))
assert len(instrumentos) == len(ESTILOS)
aplicar_tema(estilo="original")
print("Despertar y sonidos: bien", flush=True)

from bajos import Oido
fs, paso = 48000, 576
t_ = np.arange(fs * 4) / fs
ruido = np.random.default_rng(1).standard_normal(len(t_))
platillo, voz = 0.2 * ruido * (np.sin(2 * np.pi * 8000 * t_) > 0), 0.4 * np.sin(2 * np.pi * 440 * t_)
envolvente = np.zeros(len(t_))
for inicio in np.arange(0, 4, 0.5):                       # 8 bombos de 60 Hz, uno cada medio segundo
    i, n = int(inicio * fs), int(0.15 * fs)
    envolvente[i:i + n] = np.exp(-np.arange(n) / (0.04 * fs))
for senal, bombos in ((0.8 * envolvente * np.sin(2 * np.pi * 60 * t_) + platillo + voz, 8), (platillo + voz, 0)):
    oido = Oido(fs)
    for k in range(0, len(t_), paso):
        oido.escuchar(senal[k:k + paso], ahora=k / fs)
    assert oido.bombos == bombos, (oido.bombos, bombos)
# el estilo de baile sale del tempo: balada, reggaetón, pop con golpes chuecos, electrónica pareja; sin bombo, tranquila
for bpm, chueco, estilo in ((60, 0, "tranquila"), (92, 0, "urbana"), (112, 0.08, "pop"), (126, 0, "electronica")):
    oido, hora = Oido(), 0.0
    for i in range(12):
        oido.golpes.append(hora)
        hora += 60 / bpm * (1 + (chueco if i % 2 else -chueco))          # pop: un golpe se adelanta, otro se atrasa
    assert oido.baile(oido.golpes[-1] + 0.1)[0] == estilo, (bpm, oido.baile(oido.golpes[-1] + 0.1))
assert Oido().baile(5)[0] == "tranquila"
print("Bajos: bien", flush=True)

# ---------- la nube de Google: solo con clave y con 18 años confirmados, por el camino que sea ----------
nucleo = ia.NucleoIA()
nucleo.ajustes.update(mayor_de_edad=False, clave_guardada="", modo="nube")
nucleo.clave, pedidas = "clave-de-prueba-1234", []
nucleo.tarea = lambda funcion, *datos, al_terminar=None: pedidas.append(funcion.__name__)
assert not nucleo.hay_clave and nucleo.falta_edad
nucleo.buscar_modelo_nube()
panel, otro = ia.PanelNube(nucleo), ia.PanelNube(nucleo)
assert "Confirma tu edad" in panel.estado_clave.text() and not panel.boton_probar.isEnabled()
panel.campo.setText("otra")
panel.probar()                                            # con Enter, sin confirmar
assert pedidas == [], pedidas                              # ni una pregunta a Google
panel.edad.setChecked(True)
assert nucleo.hay_clave and otro.edad.isChecked() and otro.boton_probar.isEnabled()
assert ia.cargar_ajustes()["mayor_de_edad"] is True        # se recuerda
panel.probar()
assert pedidas == ["probar_clave"], pedidas
otro.edad.setChecked(False)
assert not nucleo.hay_clave and not panel.edad.isChecked()
# ---------- con «Oye Brooh», lo que no se deshace o no quedó claro pregunta siempre: pudo decirlo un video ----------
for modo, por_voz, llamado, queda in (("nunca", True, True, "cambios"), ("nunca", True, False, "nunca"), ("nunca", False, True, "nunca"),
                                      ("siempre", True, True, "siempre")):
    assert ia.ChatIA.modo_permiso(SimpleNamespace(por_voz=por_voz, nucleo=SimpleNamespace(
        ajustes={"permiso_acciones": modo}, _oido=SimpleNamespace(por_llamada=llamado)))) == queda, (modo, por_voz, llamado)
assert ia.AJUSTES_POR_DEFECTO["oye_brooh"] is True        # siempre puedes llamarlo; si lo apagas, se queda apagado
with tempfile.TemporaryDirectory() as carpeta, patch.object(ia, "ARCHIVO_AJUSTES", Path(carpeta) / "ajustes.json"):
    for guardado, queda in (({"activada": True, "oye_brooh": False}, True), ({"activada": True, "oye_brooh": False, "oye_de_fabrica": True}, False)):
        ia.ARCHIVO_AJUSTES.write_text(json.dumps(guardado), encoding="utf-8")
        assert ia.cargar_ajustes()["oye_brooh"] is queda, guardado
        with patch.object(ia.brooh_voz, "oido_listo", lambda *a: False):
            assert not ia.espera_oye_brooh(), "sin su oído descargado no hay nada que escuchar"
nucleo.ajustes["mayor_de_edad"] = "sí"                     # un archivo cambiado a mano no cuenta
assert not nucleo.hay_clave
for ventana in (panel, otro):                               # os._exit con estos paneles vivos hace fallar a Qt al cerrar
    shiboken6.delete(ventana)
print("Edad para la nube: bien", flush=True)

# El asistente ofrece el oído y la voz: sin ellos «Oye Brooh» no funciona, y la bienvenida lo promete
ia.calcular_paleta({})
nucleo, de_verdad, pedidas, listas = ia.NucleoIA(), brooh_voz.descarga_lista, [], set()
nucleo.descargar_voz = lambda que: (pedidas.append(que), nucleo.descargas_voz.setdefault(que, None), nucleo.avance_voz.emit(que, "Conectando", -1))
nucleo.estado_local, brooh_voz.descarga_lista = lambda: "sin_ollama", lambda que: que in listas
nucleo.revisar_pc = nucleo.revisar_ollama = nucleo.vigilar_ollama = nucleo.preparar_todo = lambda *_: None      # la descarga sola va en prueba_descargas.py
nucleo.pc = {"ram_gb": 7.8, "disco_libre_gb": 200.0, "vram_gb": 0.0, "apple_silicon": False, "sistema_viejo": False, "grafica": "", "sistema": "Windows 11"}
asistente = ia.Asistente(nucleo, "Segoe UI")
asistente.show()
def se_ven(): return [b.text() for b in (asistente.boton_secundario, asistente.boton_siguiente) if b.isVisible()]
asistente.boton_siguiente.click()
assert asistente.indicador.text() == "PASO 2 DE 4" and se_ven() == ["Usaré solo la nube", "Más tarde"]     # sin cerebro no dice «Siguiente»
asistente.boton_secundario.click()                         # «Usaré solo la nube» también pasa por la voz
assert asistente.titulo.text() == "Habla con Brooh" and se_ven() == ["Más tarde"] and not pedidas
habla = asistente.panel_habla
assert habla.boton.text() == "Descargar todo" and not any(f.boton.isVisible() for f in habla.filas.values())
habla.boton.click()
assert pedidas == ["oido", "voz", "oido_preciso", "mi_voz"] and not habla.boton.isEnabled() and se_ven() == ["Siguiente"]     # sigue mientras se descarga
nucleo.descargas_voz.clear(); listas.update(("oido", "oido_preciso", "mi_voz"))
nucleo.avance_voz.emit("oido", "", 1.0); nucleo.avance_voz.emit("voz", "Sin internet", -3)           # uno falló: solo se reintenta ese
assert habla.boton.isEnabled() and habla.boton.text() == "Descargar" and se_ven() == ["Siguiente"]
habla.boton.click()
assert pedidas[4:] == ["voz"]
nucleo.descargas_voz.clear(); listas.add("voz"); nucleo.avance_voz.emit("voz", "", 1.0)
assert not habla.boton.isVisible()
asistente.boton_siguiente.click()
assert asistente.indicador.text() == "PASO 4 DE 4" and asistente.boton_siguiente.text() == "Terminar" and "Ahora no" in se_ven()
asistente.boton_atras.click()
assert asistente.titulo.text() == "Habla con Brooh"
brooh_voz.oido_disponible, hay_oido = lambda: False, brooh_voz.oido_disponible                        # una copia sin el oído
brooh_voz.voz_natural_disponible, hay_voz = lambda: False, brooh_voz.voz_natural_disponible
sin_voz = ia.Asistente(nucleo, "Segoe UI"); sin_voz.show(); sin_voz.ir_a(2)
assert not sin_voz.panel_habla.boton.isVisible() and sin_voz.boton_siguiente.isVisible()
brooh_voz.descarga_lista, brooh_voz.oido_disponible, brooh_voz.voz_natural_disponible = de_verdad, hay_oido, hay_voz
asistente.close(); sin_voz.close()
print("Asistente con la voz: bien", flush=True)

# ---------- recados, memoria y órdenes: los entiende Brooh, sin importar qué cerebro tengas ----------
import recados
from datetime import datetime as fecha_hora
martes = fecha_hora(2026, 12, 22, 21, 0)
for dicho, espera in (("recuérdame en 10 minutos sacar la ropa", ("aviso", "2026-12-22T21:10:00", "sacar la ropa")),
                      ("no quiero que se me olvide llamar a mi abuela a las 8 de la noche", ("aviso", "2026-12-23T20:00:00", "llamar a mi abuela")),
                      ("anota que mañana entrego el ensayo de historia", ("tarea", "Ensayo de historia", "2026-12-23", "Historia")),
                      ("apunta por favor el examen de química que es el lunes", ("tarea", "El examen de química", "2026-12-28", "Química")),
                      ("recuérdame comprar pan", ("falta", "momento")), ("avísame todos los días a las 8", ("falta", "repetir")),
                      ("recuérdame cómo se deriva", None), ("se me olvidó la tarea", None), ("qué es un recordatorio", None)):
    assert (tuple(hecho.values()) if (hecho := recados.recado(dicho, martes)) else None) == espera, (dicho, hecho)
pendientes = [("Ensayo", "Historia", "2026-12-23"), ("Examen de física", "Física", "2026-12-28")]
for dicho, espera in (("¿Qué tengo para mañana?", "Mañana tienes: "), ("¿Cuándo es mi examen de física?", "Examen de física: es "), ("¿Cuándo es mi examen de arte?", "")):
    dice = recados.lo_que_toca(pendientes, recados.pregunta_pendientes(dicho), martes.date())
    assert (espera.lower() in dice.lower()) if espera else dice == "", (dicho, dice)
assert recados.cuenta_de_dias("cuántos días faltan para navidad", martes.date()).startswith("Faltan 3 días")
assert [h[1] for h in recados.hechos_de("me llamo Luis y estudio ingeniería civil", martes.date())] == ["Se llama Luis", "Estudia ingeniería civil"]
for secreto in ("mi contraseña es gato123", "tengo depresión", "debo 5000 pesos", "¿me llamo Luis?"):
    assert recados.hechos_de(secreto) == [], secreto
assert recados.no_era_para_mi("sí mamá ya voy, deja termino aquí") and not recados.no_era_para_mi("mi mamá se enojó conmigo")
assert recados.son_letras_al_azar("asdkjh qwlkj") and not any(map(recados.son_letras_al_azar, ("xd", "hola", "jajaja", "sen(x)", "NaCl")))
memoria = ia.Memoria()
memoria.aprender("me llamo Luis y odio las explicaciones largas")
memoria.aprender("me llamo Pedro")                          # lo nuevo reemplaza a lo viejo
sabe = memoria.todo_lo_que_sabe()
assert "Se llama Pedro" in sabe and "Se llama Luis" not in sabe and ia.Memoria().todo_lo_que_sabe() == sabe          # sigue ahí al volver a abrir
assert "Pedro" in ia.instrucciones(memoria, "local", False, True)[0] and "Pedro" not in ia.instrucciones(memoria, "nube", False, True)[0]    # nunca va a la nube
assert "Se llama Pedro" in json.dumps(memoria.aprendido) and memoria.olvidar("me llamo Pedro") == ["Se llama Pedro"] and "Se llama Pedro" not in ia.Memoria().todo_lo_que_sabe()
memoria.aprender("estudio ingeniería civil")
memoria.aprender("mi examen de física es mañana a las 9")
assert memoria.lo_que_me_contaste("¿Qué estudio?") == "Estudias ingeniería civil." and "a las 9" in memoria.lo_que_me_contaste("¿Cuándo es mi examen?")
assert memoria.lo_que_me_contaste("¿Cuándo es mi examen de arte?") == "" == memoria.lo_que_me_contaste("qué es la física")
memoria.aprender("me llamo Luis")
corto = ia.instrucciones(memoria, "local", False, True, modelo=ia.CEREBROS[0]["id"])[0]
assert ia.SENCILLOS[0] == ia.CEREBROS[0]["id"] and "gravedad" not in corto and "Luis" not in corto and "SEGURIDAD" in corto                  # el Mini copia los ejemplos
assert ia.ES_SERIO.search("estoy nervioso por mi examen") and ia.PIDE_ALGO.match("oye y cual es la capital de francia") and not ia.PIDE_ALGO.match("el otro perro dijo que la silla come azul")
memoria.cambiar_recuerdos([])
memoria.agregar("tu", "qué tengo mañana")
memoria.agregar("brooh", "Ensayo de historia", solo_pc=True)
memoria.agregar("tu", "qué es un átomo")
assert "Ensayo" not in json.dumps(ia.sin_privados(memoria.mensajes), ensure_ascii=False) and len(ia.sin_privados(memoria.mensajes)) == 1      # tus tareas no viajan con la charla
memoria.nueva_conversacion()
assert ia.leer_json(ia.ARCHIVO_APRENDIDO, None) == []
for dicho, espera in (("sube el volumen y pon música", ["volumen", "herramienta"]), ("abre word y excel", ["app", "app"]), ("busca ropa y zapatos", ["web"]),
                      ("abre youtube y pon lofi", ["web"]), ("no se oye nada", ["volumen"]), ("está muy oscura la pantalla", ["brillo"]), ("minimiza todo", ["escritorio"]),
                      ("me distraigo mucho, ayúdame a estudiar media hora", ["herramienta"]), ("cómo le hago para estudiar 2 horas", []), ("sácame la calculadora", ["app"]),
                      ("me duelen los ojos con tanta luz", ["brillo"]), ("me duelen los ojos", []), ("cuánto es 5 y 5", []), ("apaga la luz", []), ("no se oye bien la explicación del profe", [])):
    assert [a.tipo for a in ba.entender_todo(dicho)] == espera, (dicho, ba.entender_todo(dicho))
apagar = entender("apaga la computadora")
assert apagar.tipo == "apagar" and all(ia.hay_que_preguntar(apagar, modo) for modo in ("siempre", "cambios", "nunca"))    # puede haber algo sin guardar
with patch.object(ba.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as corre:
    assert ES_MAC or ba.apagar_pc("apagar") and corre.call_args[0][0] == ["shutdown", "/s", "/t", "0"]                      # sin forzar los programas
assert ia.DE_ALGUIEN.match("y cuando murio") and not ia.DE_ALGUIEN.match("mi perro murio")
assert all(ia.PRESUME.search(recados.plano(t)) for t in ("Listo, lo anoté.", "Te aviso a las 8.", "Puse una alarma.")) and not ia.PRESUME.search("te recuerdo que la formula es otra")
for pregunta, hoja in (("cómo conecto mi correo", "Conectar tu Gmail"), ("cómo te cambio de lugar", "Ajustes"), ("cómo escribo un correo formal", ""), ("cómo te apago", "Trucos"),
                       ("por qué no me oyes", "Si no te oigo"), ("cómo cambio tu micrófono", "Si no te oigo"), ("cómo hago para que solo me hagas caso a mí", "Si no te oigo"),
                       ("cómo te muevo a la izquierda", "Ajustes"), ("cómo quito los avisos", "Trucos"), ("dónde guardas mis datos", "Lo que NUNCA"), ("cómo te actualizo", "Seguridad"),
                       ("cómo paso fotos del celular a la compu", "Del celular"), ("cómo uso el modo enfoque", "Modo enfoque"), ("cómo funciona un micrófono", ""), ("cómo cambio un número a binario", "")):
    ayuda = modulo_ventanas.ayuda_del_manual(recados.plano(pregunta))
    assert ayuda.startswith(hoja) if hoja else ayuda == "", (pregunta, ayuda[:40])
print("Recados, memoria y órdenes: bien", flush=True)

# ---------- lo que encontró prueba_al_azar.py ----------
import subprocess as programas
from islas import LectorRendimiento
abiertos, buscado = [], []
with patch.object(ia, "_programa_ollama", lambda: Path("ollama app.exe")), patch.object(ia, "ES_MAC", False), \
        patch.object(ia.QProcess, "startDetached", lambda *a: abiertos.append(a) or (True, 1)):
    ia._ollama_abierto[0] = -99.0
    assert ia.abrir_ollama() and ia.abrir_ollama() and len(abiertos) == 1, abiertos     # mientras arranca, no abre otra copia
with patch.object(ia.shutil, "which", lambda n: buscado.append(n)), patch.object(ia, "ES_WINDOWS", False), patch.object(ia, "ES_MAC", False):
    ia._en_el_path[0] = -99.0
    assert not any([ia.ollama_instalado() for _ in range(50)]) and len(buscado) == 1, len(buscado)     # sin Ollama se congelaba buscándolo
lector, ya_mide = LectorRendimiento(), threading.Event()
lector.datos.connect(lambda datos: ya_mide.set(), Qt.DirectConnection)
lector.start()
assert ya_mide.wait(15)
time.sleep(0.2)
lector.seguir, antes = False, time.monotonic()
assert lector.wait(2000) and time.monotonic() - antes < 0.5, time.monotonic() - antes     # apagar la isla congelaba a Brooh un segundo
print("Al apagar y sin Ollama: bien", flush=True)

# ---------- créditos y licencias: viajan con Brooh, y ninguna librería se queda sin la suya ----------
import juntar_licencias
from comun import CARPETA
licencias = CARPETA / "fuentes" / "licencias"
creditos, textos = (licencias / "creditos.txt").read_text(encoding="utf-8"), (licencias / "librerias.txt").read_text(encoding="utf-8")
assert "Open-Meteo.com" in creditos and "LGPL 3.0" in creditos
assert (licencias / "LGPL-3.0.txt").exists() and (licencias / "GPL-3.0.txt").exists()
for libreria in juntar_licencias.librerias():
    assert libreria in textos or libreria in juntar_licencias.CON_SU_TEXTO_APARTE, f"{libreria}: corre juntar_licencias.py"
print("Licencias: bien", flush=True)

# Ningún nombre sin definir: si está en el manejo de un error, solo se nota el día que algo falla
import builtins
import dis
import importlib
def sin_definir(codigo, espacio):
    for paso in dis.get_instructions(codigo):
        if paso.opname.startswith("LOAD_GLOBAL") and paso.argval not in espacio and not hasattr(builtins, paso.argval):
            yield codigo.co_name, paso.argval
    for otro in codigo.co_consts:
        if isinstance(otro, types.CodeType):
            yield from sin_definir(otro, espacio)
faltan = {}
for archivo in Path(__file__).parent.glob("*.py"):
    if not archivo.name.startswith(("prueba_", "main", "firmar", "juntar_", *(() if sys.platform == "win32" else ("microfono_original",)))):
        faltan[archivo.name] = set(sin_definir(compile(archivo.read_text(encoding="utf-8"), archivo.name, "exec"), vars(importlib.import_module(archivo.stem))))
assert len(faltan) > 40 and not any(faltan.values()), {k: v for k, v in faltan.items() if v}
# el registro cuenta qué pasó, nunca con qué archivo tuyo (los errores sí dicen cuál, para poder arreglarlo)
for archivo in Path(__file__).parent.glob("*.py"):
    chismes = [r.strip() for r in archivo.read_text(encoding="utf-8").splitlines() if "registro.info(" in r and re.search(r"\b(a|archivo|destino|pdf)\.name\b", r)]
    assert archivo.name.startswith("prueba_") or not chismes, (archivo.name, chismes)
print("Nombres: bien", flush=True)
sys.exit()                                                 # como sale Brooh: con os._exit, Windows a veces lo cierra mal
