"""Revisa lo más delicado (privacidad, PDF, ajustes, órdenes y distracciones) sin tocar tu ~/.brooh:
python prueba_basica.py"""
import json
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts")
(casa / ".brooh").mkdir()
from main import *
import brooh_ia as ia
import config as modulo_config
import enfoque
import herramientas_pdf as hp
import ventanas as modulo_ventanas
from brooh_acciones import entender, sacar_duracion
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
memoria = SimpleNamespace(perfil={}, recuerdos=["mi pin es 1234", "me gusta el mate"], documentos_de_la_conversacion=list)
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
assert entender("cierra discord").permiso and entender("quita steam del inicio").permiso         # cerrar y quitar preguntan
assert entender("quita el modo oscuro").datos == {"oscuro": False}
ejemplos = {"nombre": "Discord", "nivel": 40, "direccion": "bajar", "activar": False, "accion": "siguiente",
            "seccion": "wifi", "que": "Spotify", "minutos": 45}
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
cerrar, abrir, hora = entender("cierra discord"), entender("abre youtube"), entender("que hora es")
assert ia.hay_que_preguntar(cerrar) and not ia.hay_que_preguntar(abrir)                          # «Solo lo que cierra o cambia»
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
                       conectar_oido=lambda: None, respuesta_actual="")
chat.toca_hablar = lambda: ia.ChatIA.toca_hablar(chat)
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
                       pintar_trozos=lambda: None, hilo=SimpleNamespace(encontrado=[], cortada=False, parar=True, respaldo=False),
                       mensaje_actual=burbuja, boton_reintentar=SimpleNamespace(show=lambda: notas.append("reintentar")),
                       ofrecer_acciones=lambda _: None, cerebro="local", nucleo=SimpleNamespace(avisar_lentitud=lambda _: None))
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
assert ia.leer_json(ia.ARCHIVO_RECUERDOS, 0) == enfoque.leer_json(progreso, 0) == ["uno"]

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

# ---------- la voz que se descarga ----------
import brooh_voz
(casa / "alterado.zip").write_bytes(b"esto no es Piper")
try:
    brooh_voz.HiloDescargaVoz("voz")._bajar((casa / "alterado.zip").as_uri(), casa / "piper.zip", "")
    raise AssertionError("aceptó un programa de voz alterado")
except ValueError as error:
    assert "SHA-256" in str(error) and not list(casa.glob("piper.zip*"))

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
    "quita el sonido": "Silenciar o regresar el sonido", "silencio": "Silenciar o regresar el sonido",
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
for frase in ("pon pausa", "para la música", "pausa", "pausa el video"):
    assert entender(frase).datos == {"tecla": "play"}, frase
def oye(volumenes):
    oido = SimpleNamespace(piso=None)
    return [brooh_voz.Oido.hay_voz(oido, v) for v in volumenes]
assert oye([2000, 1800, 300, 2200])[0]                                        # hablas desde el primer instante: te oye
assert any(oye([60, 55, 300, 280])) and not any(oye([200, 210, 190, 205] * 5))   # micro bajito sí; el puro ventilador no
import numpy
voz = numpy.concatenate([numpy.zeros(16000), 0.05 * numpy.sin(numpy.arange(16000) * 0.1), numpy.zeros(16000)]).astype(numpy.float32)
lista = brooh_voz.preparar_audio(voz)
assert 15000 < len(lista) < 30000 and 0.8 < abs(lista).max() <= 0.91          # sin silencios y a buen volumen
assert not len(brooh_voz.preparar_audio(numpy.zeros(0, numpy.float32))) and not brooh_voz.preparar_audio(numpy.zeros(9000, numpy.float32)).any()
antes = brooh_voz.OIDOS, brooh_voz.oido_disponible
brooh_voz.OIDOS, brooh_voz.oido_disponible = {que: Path(tempfile.mkdtemp()) for que in antes[0]}, lambda: True
for que in (None, "oido", "oido_preciso"):                                    # con los dos, usa el preciso; a medias, ninguno
    for archivo in brooh_voz.WHISPER_ARCHIVOS if que else ():
        assert brooh_voz.carpeta_oido() != brooh_voz.OIDOS[que], "usa un oído a medio descargar"
        (brooh_voz.OIDOS[que] / archivo).touch()
    assert brooh_voz.carpeta_oido() == brooh_voz.OIDOS.get(que), que
brooh_voz.OIDOS, brooh_voz.oido_disponible = antes
assert {f"{carpeta.name}/model.bin" for carpeta in brooh_voz.OIDOS.values()} <= set(brooh_voz.HUELLAS)      # ninguno sin verificar

import despertar
import sonidos
instrumentos = set()
for estilo, _ in ESTILOS:
    aplicar_tema(estilo=estilo)
    a = v = 0.0
    for paso in range(60):                                                     # despierta en menos de 0.7 s y sin rebote
        jalon, freno = despertar.resorte_de(True)
        v = (v + (1 - a) * jalon) * freno
        a += v
        assert a < 1.011, (estilo, "rebota", a)
    assert a > 0.99, (estilo, "tarda", a)
    pasos = [despertar.medida(i / 100) for i in range(101)]
    assert all(x[0] <= y[0] + 0.01 and x[1] <= y[1] + 0.01 for x, y in zip(pasos, pasos[1:])), (estilo, "se encoge al abrir")
    assert pasos[-1] == (PANTALLA_ANCHO, PANTALLA_ALTO), (estilo, pasos[-1])
    recetas = sonidos._recetas(sonidos.MATERIAL_ACTUAL)
    for nombre in ("encender", "aviso", "listo", "exito", "hola", "adios", "objeto"):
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
os._exit(0)
