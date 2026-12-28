"""Brooh IA — cosas que Brooh hace en tu computadora.

Partes:
   1. Entender la orden     «ábreme YouTube» -> una Accion (sin IA: es instantáneo y funciona sin cerebro)
   2. Hacerla               webs, apps, carpetas, volumen, música, bloquear la PC
   3. Tu PC por dentro      memoria (RAM), disco y qué programas usan más memoria
   4. Limpieza              temporales, papelera y archivos viejos de Brooh (siempre con tu permiso)

Regla de seguridad: abrir, cambiar el volumen y cerrar algo que dijiste claro se hace al instante; cerrar es como tocar su X,
nunca a la fuerza. Lo que BORRA, APAGA o no se entendió bien devuelve permiso=True y la ventana pregunta antes con un botón.
"""
import ctypes
import json
import logging
import os
import functools
import re
import subprocess
import sys
import tempfile
import time
from fractions import Fraction
import unicodedata
import urllib.parse
import webbrowser
from collections import namedtuple
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path

registro = logging.getLogger("brooh")
ES_WINDOWS, ES_MAC = sys.platform == "win32", sys.platform == "darwin"
SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


# ======================================================================
#  1. ENTENDER LA ORDEN
# ======================================================================
import medios
from seguridad import aps, direccion_segura


@dataclass
class Accion:
    tipo: str                    # web, app, carpeta, buscar, volumen, musica, herramienta, hora, limpieza, bloquear…
    titulo: str                  # lo que verás en el botón: «Abrir YouTube»
    hecho: str                   # lo que dirá Brooh al terminar: «Listo, abrí YouTube»
    datos: dict = field(default_factory=dict)
    permiso: bool = False        # True = no se deshace, o no es seguro que sea eso: hay que preguntarte antes


SITIOS = {   # nombre que dices -> (nombre bonito, dirección)
    "youtube": ("YouTube", "https://www.youtube.com"), "google": ("Google", "https://www.google.com"),
    "gmail": ("Gmail", "https://mail.google.com"), "correo de google": ("Gmail", "https://mail.google.com"),
    "outlook": ("Outlook", "https://outlook.live.com"), "hotmail": ("Outlook", "https://outlook.live.com"),
    "whatsapp": ("WhatsApp Web", "https://web.whatsapp.com"), "whatsapp web": ("WhatsApp Web", "https://web.whatsapp.com"), "netflix": ("Netflix", "https://www.netflix.com"),
    "facebook": ("Facebook", "https://www.facebook.com"), "instagram": ("Instagram", "https://www.instagram.com"),
    "tiktok": ("TikTok", "https://www.tiktok.com"), "twitter": ("X", "https://x.com"), "x": ("X", "https://x.com"),
    "maps": ("Google Maps", "https://maps.google.com"), "mapas": ("Google Maps", "https://maps.google.com"),
    "google maps": ("Google Maps", "https://maps.google.com"),
    "traductor": ("el traductor", "https://translate.google.com"), "drive": ("Google Drive", "https://drive.google.com"),
    "google drive": ("Google Drive", "https://drive.google.com"),
    "calendario": ("Google Calendar", "https://calendar.google.com"),
    "classroom": ("Classroom", "https://classroom.google.com"), "amazon": ("Amazon", "https://www.amazon.com"),
    "mercado libre": ("Mercado Libre", "https://www.mercadolibre.com"),
    "mercadolibre": ("Mercado Libre", "https://www.mercadolibre.com"),
    "github": ("GitHub", "https://github.com"), "wikipedia": ("Wikipedia", "https://es.wikipedia.org"),
    "canva": ("Canva", "https://www.canva.com"), "pinterest": ("Pinterest", "https://www.pinterest.com"),
    "twitch": ("Twitch", "https://www.twitch.tv"), "reddit": ("Reddit", "https://www.reddit.com"),
    "linkedin": ("LinkedIn", "https://www.linkedin.com"), "spotify web": ("Spotify", "https://open.spotify.com"),
    "youtube music": ("YouTube Music", "https://music.youtube.com"), "chatgpt": ("ChatGPT", "https://chatgpt.com"),
    "gemini": ("Gemini", "https://gemini.google.com"), "claude": ("Claude", "https://claude.ai"),
    "docs": ("Google Docs", "https://docs.google.com"), "google docs": ("Google Docs", "https://docs.google.com"),
    "disney plus": ("Disney+", "https://www.disneyplus.com"), "disney": ("Disney+", "https://www.disneyplus.com"),
    "prime video": ("Prime Video", "https://www.primevideo.com"), "hbo": ("Max", "https://www.max.com"), "crunchyroll": ("Crunchyroll", "https://www.crunchyroll.com"),
    "teams web": ("Teams", "https://teams.microsoft.com"), "office": ("Office", "https://www.office.com"),
    "navegador": ("tu navegador", "https://www.google.com"),
}

# Apps conocidas: nombre que dices -> (nombre bonito, Windows, Mac). Windows: comando o enlace «ms-…:».
APPS = {
    "calculadora": ("la calculadora", "calc", "Calculator"),
    "bloc de notas": ("el Bloc de notas", "notepad", "TextEdit"), "notas": ("Notas", "notepad", "Notes"),
    "explorador": ("el Explorador", "explorer", "Finder"), "archivos": ("tus archivos", "explorer", "Finder"),
    "finder": ("el Finder", "explorer", "Finder"),
    "configuracion": ("la Configuración", "ms-settings:", "System Settings"),
    "ajustes del sistema": ("los Ajustes del sistema", "ms-settings:", "System Settings"),
    "paint": ("Paint", "mspaint", "Preview"), "word": ("Word", "winword", "Microsoft Word"),
    "excel": ("Excel", "excel", "Microsoft Excel"), "powerpoint": ("PowerPoint", "powerpnt", "Microsoft PowerPoint"),
    "chrome": ("Chrome", "chrome", "Google Chrome"), "google chrome": ("Chrome", "chrome", "Google Chrome"),
    "edge": ("Edge", "msedge", "Microsoft Edge"), "safari": ("Safari", "msedge", "Safari"),
    "firefox": ("Firefox", "firefox", "Firefox"),
    "terminal": ("la terminal", "wt", "Terminal"), "consola": ("la terminal", "wt", "Terminal"),
    "administrador de tareas": ("el Administrador de tareas", "taskmgr", "Activity Monitor"),
    "monitor de actividad": ("el Monitor de actividad", "taskmgr", "Activity Monitor"),
    "camara": ("la cámara", "microsoft.windows.camera:", "Photo Booth"),
    "reloj": ("el reloj", "ms-clock:", "Clock"), "alarmas": ("las alarmas", "ms-clock:", "Clock"),
    "fotos": ("Fotos", "ms-photos:", "Photos"), "tienda": ("la tienda", "ms-windows-store:", "App Store"),
    "calendario de windows": ("el calendario", "outlookcal:", "Calendar"),
    "spotify": ("Spotify", "spotify:", "Spotify"), "musica": ("la música", "spotify:", "Music"),
    "visual studio code": ("VS Code", "code", "Visual Studio Code"), "vscode": ("VS Code", "code", "Visual Studio Code"),
}

# Como les decimos: «abre el whats»
APODOS = {"whats": "whatsapp", "wasap": "whatsapp", "guasap": "whatsapp", "wats": "whatsapp", "face": "facebook", "feis": "facebook", "insta": "instagram", "ig": "instagram",
          "yt": "youtube", "tele": "telegram", "calcu": "calculadora", "internet": "navegador", "buscador": "navegador", "vs code": "visual studio code", "power point": "powerpoint",
          "papelera de reciclaje": "papelera"}

CARPETAS = {   # nombre que dices -> (nombre bonito, carpeta)
    "descargas": ("tus Descargas", "Downloads"), "documentos": ("tus Documentos", "Documents"),
    "escritorio": ("el Escritorio", "Desktop"), "imagenes": ("tus Imágenes", "Pictures"),
    "fotos de mi pc": ("tus Imágenes", "Pictures"), "musica de mi pc": ("tu Música", "Music"),
    "videos": ("tus Videos", "Videos" if not ES_MAC else "Movies"), "mi carpeta": ("tu carpeta personal", ""),
}

# Al hablar, Whisper escribe «Brooh» como «Bro», «Bru» o «Brou»: todas se toman como su nombre
CORTESIAS = re.compile(r"^((oye|hey|ey|hola)[ ,]+)?((brooh|broh|bro|brou|bru|bruh)\b)?[ ,]*(por favor|porfa|porfavor)?[ ,]*"
                       r"((me )?(puedes|podrias|quieres|quisieras|te pido que|necesito que|quiero que)( tu)? )?")
DETERMINANTES = re.compile(r"^(el|la|los|las|un|una|a|al|mi|mis|me|en|de)\s+")


def normalizar(texto):
    """«¡Ábreme YouTube, por favor!» -> «abreme youtube». Sin acentos, sin signos, en minúsculas."""
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = re.sub(r"[¿?¡!,;:\"'()«»]", " ", texto)
    texto = " ".join(texto.replace(" por favor", "").replace(" porfa", "").split()).strip(" .")
    return CORTESIAS.sub("", texto).strip()


def quitar_determinantes(texto):
    anterior = None
    while anterior != texto:
        anterior, texto = texto, DETERMINANTES.sub("", texto)
    return texto.strip(" .")


UNIDADES = {"una": 1, "uno": 1, "un": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8,
            "nueve": 9}
DECENAS = {"treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90}
PALABRAS_NUMERO = {**UNIDADES, **DECENAS, "cero": 0, "diez": 10, "quince": 15, "veinte": 20, "veinticinco": 25, "cien": 100}
# Un número con cifras («1.5») o con palabras («cuarenta y cinco»)
NUMERO = (rf"(?:\d+(?:[.,]\d+)?|(?:{'|'.join(DECENAS)}) y (?:{'|'.join(UNIDADES)})|(?:{'|'.join(PALABRAS_NUMERO)}))\b")
MINUTOS = r"(?:m|min|mins|minutos?)\b"


def _valor(numero):
    numero = numero.lower()
    if numero[0].isdigit():
        return float(numero.replace(",", "."))
    return sum(PALABRAS_NUMERO[p] for p in numero.split() if p != "y")


def sacar_duracion(texto):
    """«Física 1 hora y 30 minutos» -> (90, «Física»). Si no dice cuánto tiempo: (None, el mismo texto)."""
    patrones = [
        (r"\btres cuartos de hora\b", lambda m: 45), (r"\bmedia\s+hora\b", lambda m: 30),
        (rf"\b(?:({NUMERO})\s+)?horas?\s+y\s+(media|cuarto)\b",
         lambda m: _valor(m[1] or "una") * 60 + (30 if m[2].lower() == "media" else 15)),
        (rf"\b({NUMERO[:-2]})\s*(?:h|hrs?|horas?)\b(?:(?:\s+y)?\s+({NUMERO})\s*{MINUTOS}|\s+y\s+(\d+)$)?",
         lambda m: _valor(m[1]) * 60 + _valor(m[2] or m[3] or "cero")),
        (rf"\b({NUMERO[:-2]})\s*{MINUTOS}", lambda m: _valor(m[1]))]
    for patron, minutos in patrones:
        encontrado = re.search(patron, texto.strip(), re.IGNORECASE)
        if encontrado:
            texto = texto.strip()
            return round(minutos(encontrado)), (texto[:encontrado.start()] + texto[encontrado.end():]).strip()
    return None, texto


VERBO_ABRIR = r"(abre(me|le|lo|la)?|abrir|abri|inicia(me)?|ejecuta|lanza|entra(me)? a|ve a|vamos a|ir a|llevame a|muestrame|ensename)"
# Para el volumen y la limpieza, la frase tiene que EMPEZAR como una orden: «¿cómo calculo el volumen de un cubo?» es
# una pregunta y va a la IA.
ORDEN_VOLUMEN = (r"((el|la|mas|menos|sin|quiero|necesito) )*(pon|sub|baj|aument|disminu|reduc|silenci|mute|desmute|quit|regres|"
                 r"dej|cambi|ajust|volumen\b|sonido\b|audio\b|bocinas\b)")
NIVEL_VOLUMEN = rf"(?<!\w)({NUMERO})\s*(%|por ciento)?( (de|en) (la|mi|el) (pc|compu|computadora|laptop|mac|musica))?$"
ORDEN_LIMPIEZA = (r"((ayudame a|quiero|necesito|hay que|vamos a) )?(libera|limpia|borra|vacia|optimiza|acelera)(r|me|le)? "
                  r"((un|poco|algo|mas|de|del|en|el|la|los|las|mi|tu|esta|archivos|memoria|toda|todos) )*"
                  r"(memoria|ram|cache|temporales|basura|pc|computadora|compu|espacio|disco|almacenamiento|papelera)\b")
EQUIPO = re.compile(r"\b(pc|computadora|compu|laptop|maquina|windows|mac)\b")
AJUSTES_DEL_SISTEMA = {    # lo que dices -> (Windows, Mac). Solo estas: nunca una dirección escrita por alguien
    "wifi": ("network-wifi", "com.apple.wifi-settings-extension"), "internet": ("network", "com.apple.Network-Settings.extension"),
    "red": ("network", "com.apple.Network-Settings.extension"), "bluetooth": ("bluetooth", "com.apple.BluetoothSettings"),
    "pantalla": ("display", "com.apple.Displays-Settings.extension"), "sonido": ("sound", "com.apple.Sound-Settings.extension"),
    "actualizaciones": ("windowsupdate", "com.apple.Software-Update-Settings.extension"),
    "almacenamiento": ("storagesense", "com.apple.settings.Storage"), "disco": ("storagesense", "com.apple.settings.Storage"),
    "inicio": ("startupapps", "com.apple.LoginItems-Settings.extension"),
    "energia": ("powersleep", "com.apple.Battery-Settings.extension"), "bateria": ("batterysaver", "com.apple.Battery-Settings.extension"),
    "notificaciones": ("notifications", "com.apple.Notifications-Settings.extension"),
    "privacidad": ("privacy", "com.apple.settings.PrivacySecurity.extension"),
    "programas": ("appsfeatures", "com.apple.settings.Storage"), "apps": ("appsfeatures", "com.apple.settings.Storage"),
    "fondo de pantalla": ("personalization-background", "com.apple.Wallpaper-Settings.extension"),
    "mouse": ("mousetouchpad", "com.apple.Mouse-Settings.extension"), "teclado": ("typing", "com.apple.Keyboard-Settings.extension"),
    "fecha y hora": ("dateandtime", "com.apple.Date-Time-Settings.extension"),
}
VERBO_JUGAR = (r"((quiero|vamos a|voy a|hay que) (jugar|abrir|entrar)( a)?|juega(me)?( a)?|jugar( a)?|"
               r"(da|dale|haz|hazle)( un)?( doble)? cli(c|ck)( a| en)?|(pica|presiona|toca)(le)? (a|en|el icono de))")
PLATICA = re.compile(r"(ve|vamos|ir|entra(me)?|llevame|quiero|voy|hay que|jugar|juega|muestrame|ensename|toca|presiona|pica)\b")   # también se dicen platicando
VERBO_QUERER = (r"((quiero|necesito|ocupo)( (usar|ver|abrir|entrar a|escribir en))?|pon(me)?|saca(me)?|dame|usa(r)?|donde (esta|tengo))")
COMUNES = {"notas", "fotos", "musica", "reloj", "alarmas", "tienda", "archivos", "videos", "imagenes", "documentos", "servicios", "familia", "camara",
           "ayuda", "obtener ayuda", "asistencia rapida", "mapas", "calendario", "correo", "introduccion", "ejecutar", "el tiempo", "tiempo", "lupa"}   # también son palabras de todos los días
DESCRITO = re.compile(r"\b(lo de|(juego|programa|app|aplicacion|cosa) (de|para|que|donde|con))\b")      # «el juego de los carritos»: lo adivina el cerebro
MULETILLAS = re.compile(r"^((eh+|este|bueno|a ver|mira|ok|okay|pues|entonces|ahora|oye)\s+)+(?=(me )?(abr|cierr|pon|juega|quiero|necesito))")
VERBO_BUSCAR = r"(busca(me|r)?|googlea|investiga|encuentra(me)?)"


# Lo que Brooh trae dentro: (clave en comandos.py, título, qué dice al abrirla: cómo se usa, cómo lo puedes pedir)
_FOTOS = r"\b(fotos?|fotografias?|imagen(es)?|archivos?|videos?)\b"
_PASAR = r"\b(mand|envi|pas|sub|transf|compart|met|pon|copi|traer|traeme|jal)[a-z]*\b"
_ABRIR = r"\b(abr|muestr|ensen|mostr|entra|lleva|usar|saca)[a-z]*\b|\bver\b"
_SOLO = r"(quiero (ver |abrir |usar )?|ver )?((el|la|mi|tu|mis|los|las) )?"
HERRAMIENTAS_HABLADAS = [
    ("pdf", "Herramientas PDF", "Arrastra aquí tus archivos o haz clic para elegirlos. Luego los conviertes, los unes o los firmas.",
     rf"(?=.*\bpdfs?\b)(?!.*\b(resum|explic|lee|dice|busca)[a-z]*)(?=.*(\b(abr|herramienta|convi?er|un[aei]|junt|divid|separ|rot|gir|"
     rf"proteg|comprim|firm|hac|haz|orden|quit)[a-z]*\b|{_PASAR}))"),
    ("celular", "Del celular", "Escanea el código con la cámara de tu celular, en el mismo wifi, y toca «Elegir fotos o archivos».",
     rf"(?=.*({_PASAR}|\babr[a-z]*\b))(?=.*({_FOTOS}|\babr[a-z]*\b))(?=.*\b(del|desde|de|mi|el) ((mi|el) )?(celular|cel|telefono|iphone)\b)"
     rf"|(?=.*{_PASAR})(?=.*{_FOTOS}).*\b(a|en|para) (la |mi |esta )?(compu|computadora|pc|laptop)\b"),
    ("libreta", "Libreta", "Aquí está tu Libreta. A la izquierda eliges la materia, y dentro tienes Tareas y Apuntes.",
     rf"(?=.*\b(libreta|apuntes)\b)(?=.*({_ABRIR}|\b(tom|escrib|hac|anot)[a-z]*\b))|{_SOLO}(libreta|apuntes)$|(quiero |voy a )?(tomar|escribir) (un |unos )?apuntes?\b"),
    ("agenda", "Agenda", "Aquí está tu Agenda. A la izquierda ves el mes y a la derecha lo que sigue.",
     rf"(?=.*\b(agenda|entregas)\b)(?=.*({_ABRIR}|\b(que|cuales|cuando)\b))|{_SOLO}(agenda|entregas)$"
     rf"|que ((tareas|entregas) (tengo|hay)( pendientes?| que (entregar|hacer))?|tengo (pendiente|que entregar))( (para )?(hoy|manana|esta semana))?$"),
    ("correo", "Correo", "Aquí ves solo lo importante de tu Gmail. Si no lo has conectado, se hace en Ajustes, Correo.",
     rf"(abre(me)?|muestrame|ensename|revisa(me)?|checa(me)?|ver|quiero ver) (el |mi |mis |los )?correos?$|{_SOLO}correos?( importantes?)?$"
     rf"|(tengo|hay|me llego|llego) (algun |algo |un )?(correos?|importante en mi correo)( nuevos?| importantes?)?$"),
    ("md_respirar", "Respirar", "Vamos con calma. Respira junto con mis ojos.",
     rf"(quiero |ayudame a |vamos a |necesito )?(respirar|calmarme|relajarme)( un (poco|momento|rato))?$|(haz |pon )?(un |el )?ejercicio de respiracion$"),
    ("manual", "Manual", "Aquí está mi Manual, con todo lo que puedo hacer.", rf"(?=.*{_ABRIR}).*\b(el|tu) manual\b|{_SOLO}manual( de brooh)?$"),
    ("opciones", "Ajustes de Brooh", "Aquí están mis ajustes.",
     rf"({_ABRIR}) (tus|los|mis) (ajustes|opciones)( de brooh)?$|({_ABRIR}) (ajustes|opciones|configuracion|la configuracion|los ajustes) de brooh$"),
    ("todo", "Comandos", "Aquí está todo lo que puedo hacer. Escribe o toca lo que quieras.", rf"({_ABRIR}) (los |tus )?(comandos|herramientas)$"),
]
HERRAMIENTAS_HABLADAS = [(*h[:3], re.compile(h[3])) for h in HERRAMIENTAS_HABLADAS]
# Lo que se prende y se apaga en Brooh: (clave de su ajuste, título, cómo lo dices para prenderlo, cómo para apagarlo)
_SI, _NO = r"(pon|activa|prende|enciende|muestra|saca|ensena)(r|me|le|te)?( el| la)?( modo)?", \
           r"(quita|desactiva|apaga|esconde|guarda|oculta)(r|me|le|te)?( el| la)?( modo)?"
_ISLA = r"isla( de| del)?( la| el)?"
INTERRUPTORES_HABLADOS = [
    ("no_molestar", "No molestar", rf"{_SI} no molestar|no me molestes|no molestar|dejame trabajar", rf"{_NO} no molestar|ya puedes (molestar|avisar)(me)?|(ya )?avisame otra vez"),
    ("enrollado", "Enrollar a Brooh", r"(enrollate|escondete|quitate|hazte chiquito|guardate)( un rato)?", r"(desenrollate|sal|sal de ahi|aparece|regresa brooh)"),
    ("islas_guardadas", "Guardar islas", r"(guarda|esconde|quita|oculta) (las|tus) islas", r"(muestra|saca|ensena|pon|regresa)(me)? (las|tus) islas"),
    ("musica", "Isla de música", rf"{_SI} {_ISLA} musica", rf"{_NO} {_ISLA} musica"),
    ("hoy", "Isla Hoy", rf"{_SI} {_ISLA} (hoy|clima|hora)", rf"{_NO} {_ISLA} (hoy|clima|hora)"),
    ("rendimiento", "Isla Rendimiento", rf"{_SI} {_ISLA} rendimiento", rf"{_NO} {_ISLA} rendimiento"),
    ("modo_juego", "Modo juego", rf"{_SI} (juego|(los )?fps)", rf"{_NO} ((?<=modo )juego|(los )?fps)"),
    ("sonidos", "Sonidos de Brooh", r"(pon|activa|prende) tus sonidos", r"(quita|apaga|desactiva) tus sonidos"),
    ("mini_brooh", "Mini Brooh", rf"{_SI}( al)? mini ?brooh", rf"{_NO}( al)? mini ?brooh"),
]
_PREGUNTA = re.compile(r"(que (es|son|significa)|para que|por que|quien|cuanto|explica|dime que es|cual es)\b")


def _de_brooh(t):
    """¿Pides algo que Brooh trae dentro? Una herramienta (y cómo se usa), un ajuste, su lugar o su apariencia."""
    if _PREGUNTA.match(t):
        return None
    for clave, titulo, encender, apagar in INTERRUPTORES_HABLADOS:
        for valor, patron in ((True, encender), (False, apagar)):
            if re.fullmatch(patron, t):
                return Accion("herramienta", titulo, "Listo.", {"cual": "ajuste", "clave": clave, "valor": valor})
    lugar = re.fullmatch(r"(ponte|vete|muevete|pasate|cambiate|quedate)( a| en| hacia| al)?( la| el| lado)*( parte de)? (?P<l>arriba|izquierd[ao]|derech[ao])", t)
    if lugar:
        lado = {"i": "izquierda", "d": "derecha", "a": "arriba"}[lugar["l"][0]]
        return Accion("herramienta", f"Mover a Brooh a la {lado}" if lado != "arriba" else "Mover a Brooh arriba", "Voy para allá.",
                      {"cual": "ajuste", "clave": "lugar", "valor": lado})
    estilo = re.fullmatch(r"(ponte|cambia(te)?|usa|pon)( a| al| el| la| en)*( estilo| apariencia)( de| a)? "
                          r"(?P<e>original|estandar|relieve|analogico|abismo|ruinas)", t)
    if estilo:
        return Accion("herramienta", f"Cambiar a {estilo['e'].capitalize()} y reiniciar a Brooh", "Me cambio y vuelvo.",
                      {"cual": "ajuste", "clave": "estilo", "valor": estilo["e"]}, permiso=True)
    if re.fullmatch(r"(cierrate|apagate|sal de brooh|cierra brooh|apaga brooh)", t):
        return Accion("herramienta", "Cerrar Brooh", "Hasta luego.", {"cual": "comando", "clave": "salir"}, permiso=True)
    for clave, titulo, explica, patron in HERRAMIENTAS_HABLADAS:
        if patron.match(t):
            return Accion("herramienta", titulo, explica, {"cual": "comando", "clave": clave})
    return None


# Cerrar. Con «cierra» siempre es cerrar; con «quita», «apaga» o «termina», solo si lo que sigue es algo que se cierra
_YA = r"(?:(?:ya|me|quiero|ahora) )*"
FIN_ENFOQUE = re.compile(_YA + r"(?:(?:quit|cierr|cerr|termin|acab|finaliz|apag|desactiv|cancel|det[ei]n|sal|sac)[a-z]*|para(?:r|me|le)?|no quiero)(?: (?:ya|mas|de|del|estar en|seguir en|con|el|la|mi|este|esta))*"
                         r"(?: (?:modo|sesion|temporizador|reloj|tiempo)(?: de| del)?(?: modo)?)? (?:enfoque|pomodoro|concentracion|enfocarme|concentrarme)(?: (?:ya|ahora|ahorita|por hoy))*")
CERRAR = re.compile(_YA + r"(?:(?P<cierra>cierr(?:a|as|e|es)|cerrar)|(?:quit|apag|mat|termin)(?:a|as|ar|e|es)|apagu(?:e|es)|finalizar?|det[ei]n(?:er|ga|gas)?|desactivar?"
                    r"|(?:sal|salir|salga|saca|sacar|saque|saques)(?=(?:me|te|se)? de\b)|no quiero (?:ver|usar|estar en)(?: mas)?)(?:me|te|se|le)? (?P<que>.+)")
SOBRA_AL_CERRAR = re.compile(r"^(?:(?:ya|el|la|los|las|un|una|mi|mis|tu|tus|a|al|de|del) )+|^(?:(?:ventana|pagina|pestana|app|aplicacion|programa|juego|sitio)(?: web)?(?: de| del)? )(?=\w)"
                             r"|(?: (?:ya|ahora|ahorita|rapido|de una vez|que esta abiert[oa]|que (?:tengo|dejaste|deje) abiert[oa]))+$")
AL_FRENTE = re.compile(r"(?:(?P<ventana>esto|(?:(?:la|esta|esa) )?(?:ventana|app|aplicacion)|(?:el|este|ese) programa|lo que (?:tengo|esta) (?:abierto|al frente|enfrente|en la pantalla))"
                       r"|(?P<pestana>(?:(?:la|esta|esa) )?(?:pestana|pagina)|(?:el|este|ese) video)|(?P<juego>(?:el|este|ese|mi) (?:video)?juego))(?: (?:ya|ahora|ahorita|que tengo abiert[oa]|que esta abiert[oa]))*")
DE_BROOH = {"libreta": "libreta", "apuntes": "libreta", "agenda": "agenda", "ajustes": "ajustes", "ajustes de brooh": "ajustes", "opciones": "ajustes", "opciones de brooh": "ajustes",
            "manual": "manual", "chat": "chat", "chat de brooh": "chat", "brooh ia": "chat", "herramientas": "herramientas", "herramientas pdf": "herramientas"}
CORTA_LO_QUE_HACE = ("terminal", "consola")       # cerrarla detiene lo que esté corriendo dentro, y no avisa


def _de_cerrar(t):
    """«Quita el enfoque», «cierra Discord», «cierra esta pestaña», «cierra la libreta». None: no es para cerrar nada."""
    if FIN_ENFOQUE.fullmatch(t):
        return Accion("herramienta", "Terminar el enfoque", "", {"cual": "fin_enfoque"})
    pide = CERRAR.fullmatch(t)
    if pide is None:
        return None
    que, seguro = pide["que"], pide["cierra"] is not None
    if frente := AL_FRENTE.fullmatch(que):
        cual = {"ventana": "ventana", "pestana": "pestaña", "juego": "juego"}[frente.lastgroup]
        return Accion("cerrar", "Cerrar lo que tienes al frente" if cual != "pestaña" else "Cerrar la pestaña", f"Listo, cerré esa {'pestaña' if cual == 'pestaña' else 'ventana'}.",
                      {"frente": cual}, permiso=cual == "juego")
    anterior = None
    while anterior != que:
        anterior, que = que, SOBRA_AL_CERRAR.sub("", que)
    que = {"correo": "gmail"}.get(que, APODOS.get(que, que))
    if que in DE_BROOH:
        return Accion("herramienta", "Cerrar " + {"libreta": "la Libreta", "agenda": "la Agenda", "ajustes": "mis ajustes", "manual": "el Manual", "chat": "el chat",
                                                 "herramientas": "las herramientas PDF"}[DE_BROOH[que]], "", {"cual": "cerrar_mio", "que": DE_BROOH[que]})
    if re.match(r"tod[oa]s?\b|sesion\b|ventanas?\b|brooh\b", que) or len(que.split()) > 5:
        return None
    tuyas, duda = {normalizar(n) for n in (*_APPS["nombres"], *_APPS["tuyas"])}, False
    conocida = que in APPS or que in SITIOS or que in tuyas or CONOCIDAS.fullmatch(que) is not None
    if not conocida:
        nombre, puntos = adivinar(que)
        if puntos >= (PARECIDO_DUDA if seguro else PARECIDO_SEGURO):         # «cierra el blog de notas»; si se parece poco, pregunta si era esa
            que, duda = normalizar(nombre), puntos < PARECIDO_SEGURO
        elif not seguro or len(que.split()) > 3:
            return None
    if not seguro and (que in COMUNES or que in CARPETAS):                   # «quita las notas», «detén la descarga»
        return None
    nombre = _como_se_llama(que)
    return Accion("cerrar", f"Cerrar {nombre}", f"Listo, cerré {nombre}.", {"nombre": que, **({"suelto": True} if not conocida and not duda and que == pide["que"] else {})},
                  permiso=duda or que in CORTA_LO_QUE_HACE)


def _como_se_llama(que):
    """Un nombre ya sin mayúsculas ni acentos, como se escribe de verdad."""
    if que == "navegador":
        return "el navegador"
    suyo = next((n for n in (*_APPS["tuyas"], *_APPS["nombres"]) if normalizar(n) == que), None)
    return suyo or (APPS.get(que) or SITIOS.get(que) or CARPETAS.get(que) or (nombre_bonito(que),))[0]


def _de_musica(t):
    """«Pon música», «pon la canción X», «pon X en Spotify». Sin decir dónde, va a Spotify si lo tienes y si no a YouTube."""
    if re.fullmatch(r"(pon(me|le)?|toca(me)?|reproduce|quiero (oir|escuchar)|abre|dale a)( algo de| un poco de| la| mi| una)? (musica|cancion|rola)", t):
        return Accion("herramienta", "Poner música", "Va, ahí va tu música.", {"cual": "musica"})
    pide = re.fullmatch(r"(pon(me)?|reproduce|toca(me)?|busca(me)?|quiero (oir|escuchar))( a)? (?P<que>.+?) en spotify", t) or \
        re.fullmatch(r"(pon(me)?|toca(me)?|quiero (oir|escuchar))( la| el| una| un| mi)? (cancion|rola|album|disco|playlist|lista|musica|algo)"
                     r"( de| del)? (?P<que>.+)", t) or \
        re.fullmatch(r"(reproduce|quiero (oir|escuchar)( a)?) (?P<que>.+)", t)
    if pide is None or re.search(r"\b(youtube|video|netflix)\b", t):
        return None
    que = quitar_determinantes(pide["que"])
    return Accion("musica", f"Poner «{que}»", f"Listo, busqué «{que}». Toca la primera y suena.", {"buscar": que}) if que else None


# Lo que puede estar sonando, después del verbo: «pausa EL VIDEO», «ponle pausa A TODO», «pausa LO QUE ESTOY VIENDO»
LO_QUE_SUENA = (r"(al? |en |del? )?(todo( lo que \w+( \w+)?)?|eso|esto|(el |la |l |los |las |este |esta |ese |esa |mi )?(musica|cancion|rola|video|videos|pelicula|peli|serie|"
                r"capitulo|episodio|anime|podcast|stream|directo|transmision|youtube|netflix|spotify|twitch|disney|tiktok)( de (youtube|netflix|spotify|twitch|tiktok))?|"
                r"(el|la|lo) de (youtube|netflix|spotify|twitch|tiktok)|lo que (sea|suena|esta (sonando|puesto)|(estoy|ando) (viendo|oyendo|escuchando|mirando)))")
_ANTES = r"(?:(?:y|ya|si|ok|okay|bueno|pues|listo|entonces|ahora|ahorita) )*"                       # «ahora sí, continúa el video»
_LUEGO = r"(?: (?:ya|ahora|ahorita|otra vez|de nuevo|donde (?:iba|estaba|se quedo)))*"
PAUSAR = re.compile(rf"{_ANTES}(?:pausa(?:la|lo|le|r|rlo|rla)?|pon(?:le|lo|la|er|erle)?(?: en)? pausa|deten(?:lo|la|er)?|para(?:lo|la|le)?)(?: {LO_QUE_SUENA})?{_LUEGO}"
                    r"|(?:quita|apaga|calla) (?:la|el) (?:musica|cancion|video)")
SEGUIR = re.compile(rf"(?!.*(?:\bque sigue\b|\b(?:sigas|continues)$)){_ANTES}(?:(?:que|haz que|quiero que|quiero|vuelve a) )?"
                    r"(?:(?:reanud|despaus|continu)(?:a|e|ar|alo|ala|en|es)|(?:pro)?sig(?:a|as|an|ue|uele)|(?:pro)?seguir|reproduc(?:e|ir|elo|ela)|reproduzca"
                    r"|(?:dale |pon(?:le)? )?play|(?:dale|ponle)(?: a| en)? (?:continuar|seguir|reproducir)|pon(?:lo|la)? a reproducir|quita(?:le|r)?(?: la)? pausa)"
                    rf"(?: (?:viendo|oyendo|escuchando|reproduciendo))?(?: (?:con )?{LO_QUE_SUENA})?{_LUEGO}"
                    rf"|{_ANTES}quita(?:lo|la)?(?: {LO_QUE_SUENA})? de(?: la)? pausa|{_ANTES}ya no (?:lo |la )?pauses(?: {LO_QUE_SUENA})?"
                    rf"|{_ANTES}(?:(?:vuelve a poner|inicia|corre|activa) (?:el|la|ese|este|mi) (?:video|pelicula|peli|serie|capitulo|episodio)"
                    r"|pon (?:el|la|ese|este|mi) (?:video|pelicula|peli|serie|capitulo|episodio) (?:otra vez|de nuevo))")
ES_VIDEO = re.compile(r"\b(?:videos?|pelicula|peli|serie|capitulo|episodio|anime|stream|directo|transmision|youtube|netflix|twitch|disney|tiktok)\b")


# En inglés: cada frase se vuelve la orden en español que Brooh ya sabe hacer
COSAS_INGLES = {"calculator": "calculadora", "notepad": "bloc de notas", "settings": "configuracion", "downloads": "descargas", "documents": "documentos",
                "desktop": "escritorio", "pictures": "imagenes", "file explorer": "explorador", "files": "archivos", "camera": "camara", "clock": "reloj",
                "photos": "fotos", "store": "tienda", "task manager": "administrador de tareas", "notebook": "la libreta", "notes": "la libreta",
                "browser": "navegador", "web browser": "navegador", "this": "esto", "window": "esta ventana", "this window": "esta ventana",
                "tab": "la pestana", "this tab": "la pestana", "calendar": "la agenda", "planner": "la agenda", "email": "mi correo", "mail": "mi correo", "pdf tools": "herramientas pdf"}
ADORNOS_INGLES = re.compile(r"^(?:(?:(?:can|could|would) you|please|hey|ok|okay|i want(?: you)? to|i d like(?: you)? to|let s) )+|(?: (?:please|for me|now|right now))+$")
INGLES = [(re.compile(patron), orden) for patron, orden in (
    (r"(?:open|launch)(?: up)?(?: the| my| a)? (?P<que>.+?)(?: app)?", lambda m: "abre " + COSAS_INGLES.get(m["que"], m["que"])),
    (r"play(?: me)?(?: some| the| my)? (?:music|something|songs?)", "pon musica"),
    (r"play (?P<que>.+) on youtube", lambda m: f"pon {m['que']} en youtube"),
    (r"(?:play )?(?:the )?(?:next|skip)(?: this| the)?(?: song| track| one)?", "siguiente cancion"),
    (r"(?:play |go back to )?(?:the )?(?:previous|last) (?:song|track|one)", "cancion anterior"),
    (r"play(?: the song| the game)? (?P<que>.+?)(?: on spotify)?",
     lambda m: ("abre " if any(_parecido(n, m["que"]) for n in _APPS["nombres"]) else "pon la cancion ") + m["que"]),
    (r"(?:play )?(?:the )?(?:next|skip)(?: this| the)? (?:video|episode)", "siguiente video"),
    (r"(?:pause|stop)(?: the| this| my)?(?: music| song| video| movie| show| episode| everything| all| it| youtube| netflix)?", "pausa"),
    (r"(?:resume|unpause|continue|keep playing)(?: the| this| my)?(?: music| song| video| movie| show| episode| it| playing)?|(?:hit |press )?play(?: it| the video)?", "sigue"),
    (r"what(?: am i|s| is)(?: this)? (?:watching|playing|video)(?: is this)?|what video is this", "que estoy viendo"),
    (r"(?:turn (?:it|the volume|the music|the sound|up)(?: the volume| the music)?(?: up)?|volume up|(?:raise|increase) the volume|louder)", "sube el volumen"),
    (r"(?:turn (?:down the (?:volume|music|sound)|(?:it|the volume|the music|the sound) down)|volume down|(?:lower|decrease|reduce) the volume|quieter)", "baja el volumen"),
    (r"mute(?: it| the (?:sound|computer|music|video))?", "silencio"),
    (r"unmute(?: it| the (?:sound|computer|music|video))?", "regresa el sonido"),
    (r"(?:set|put|turn)(?: the)? (?P<que>volume|brightness)(?: up| down)? (?:to|at) (?P<n>\d+)(?: ?%| percent)?",
     lambda m: f"pon el {'volumen' if m['que'] == 'volume' else 'brillo'} al {m['n']}"),
    (r"(?:turn up|raise|increase)(?: the)? (?:screen )?brightness|(?:turn(?: the)? )?brightness up", "sube el brillo"),
    (r"(?:turn down|lower|decrease|reduce)(?: the)? (?:screen )?brightness|(?:turn(?: the)? )?brightness down", "baja el brillo"),
    (r"take (?:a |another )?(?:screenshot|screen shot|screen capture)", "toma una captura"),
    (r"what time is it|what s the time", "que hora es"),
    (r"what day is (?:it|today)(?: today)?|what s (?:the date|today s date)(?: today)?", "que dia es hoy"),
    (r"(?:start|begin|turn on)(?: a| the| my)?(?: (?P<n>\d+) minutes?)? (?:focus|pomodoro|study)(?: mode| session| timer)?(?: for)?(?: (?P<n2>\d+) minutes?)?",
     lambda m: f"empieza el modo enfoque de {m['n'] or m['n2'] or 25} minutos"),
    (r"(?:turn on|enable|activate|switch to|use|put on)(?: the)? (?P<que>dark|light) mode", lambda m: f"pon el modo {'oscuro' if m['que'] == 'dark' else 'claro'}"),
    (r"(?:stop|end|finish|quit|exit|cancel|close|turn off)(?: the| my)? (?:focus|pomodoro)(?: mode| session| timer)?", "termina el enfoque"),
    (r"(?:close|quit|exit)(?: the| my)? (?P<que>.+)", lambda m: "cierra " + COSAS_INGLES.get(m["que"], m["que"])),
    (r"(?:search(?: for)?|google|look up) (?P<que>.+)", lambda m: "busca " + m["que"]),
    (r"(?:send|transfer|pass|get|move)(?: a| some| my| the)? (?:photos?|pictures?|files?) (?:from|to) (?:my |the )?(?:phone|computer|pc|laptop).*", "quiero mandar una foto a la computadora"),
    (r"(?:convert|turn|make|change)(?: a| an| my| this| these| the| some)? (?:images?|photos?|pictures?|files?|documents?) (?:in)?to (?:a )?pdf", "quiero pasar una imagen a pdf"),
    (r"lock (?:the|my) (?:computer|pc|screen|laptop)", "bloquea la computadora"),
    (r"do not disturb|don t disturb me", "no me molestes"))]


def del_ingles(t):
    """«open my downloads» → «abre descargas». None si no es una orden en inglés."""
    t = ADORNOS_INGLES.sub("", t)
    for patron, orden in INGLES:
        if m := patron.fullmatch(t):
            return orden(m) if callable(orden) else orden
    return None


_N = r"\d+(?:[.,]\d+)*"
CUENTA = re.compile(rf"[¿\s]*(?:(?:oye|dime|a ver|calcula|cu[aá]nto (?:es|da|son)|what(?:'s| is)|how much is),? )?({_N}(?: ?(?:por|x|×|\*|m[aá]s|\+|menos|-|−|entre|dividido entre|/|÷"
                    rf"|times|plus|minus|divided by) ?{_N}){{1,5}})\s*[?.=!]*", re.I)
PORCENTAJE = re.compile(rf"[¿\s]*(?:(?:dime|calcula|cu[aá]nto es|what(?:'s| is)),? )?(?:el )?({_N}) ?(?:%|por ciento|percent) (?:de|of) ({_N})\s*[?.!]*", re.I)


@functools.lru_cache(maxsize=1)
def _numeros_en_palabras():
    from brooh_voz import en_palabras                      # ya sabe escribirlos: aquí se leen al revés
    valores = {normalizar(en_palabras(n)): str(n) for n in range(1001)}
    return valores, re.compile(r"\b(?:" + "|".join(sorted(valores, key=len, reverse=True)) + r")\b")


def cuenta(texto):
    """«cuánto es 17 por 24» → "408". None si no es una cuenta sencilla: esas las piensa el cerebro. Aquí es al instante."""
    def numero(n):                                         # «1,250» son miles; «3,5» y «3.5», decimales
        return re.sub(r",(?=\d{3}(?:\D|$))", "", n).replace(",", ".")
    if re.match(r"[¿\s]*(?:cu[aá]nto|calcula)\b", texto, re.I) and not re.search(r"\d", texto):      # «cuánto es ocho por siete»
        valores, patron = _numeros_en_palabras()
        texto = patron.sub(lambda m: valores[m[0]], normalizar(texto))
    if m := PORCENTAJE.fullmatch(texto):
        partes = [numero(m[1]), "/", "100", "*", numero(m[2])]
    elif m := CUENTA.fullmatch(texto):
        signos = {"por": "*", "x": "*", "×": "*", "*": "*", "times": "*", "+": "+", "plus": "+", "-": "-", "−": "-", "menos": "-", "minus": "-"}
        partes = [numero(p) if p[0].isdigit() else signos.get(p.lower(), "+" if p.lower().startswith("m") else "/")
                  for p in re.findall(rf"{_N}|[^\d\s][^\d]*?(?=\s*\d)", m[1])]
    else:
        return None
    if "-" in partes and " " not in m[1]:                  # «5-3»: puede ser un marcador, una fecha o un rango
        return None
    try:
        total = Fraction(partes[0])                        # primero × y ÷, luego + y −; con fracciones, 0.1 + 0.2 da 0.3
        suma, signo = Fraction(0), 1
        for op, n in zip(partes[1::2], map(Fraction, partes[2::2])):
            if op in "+-":
                suma, total, signo = suma + signo * total, n, 1 if op == "+" else -1
            else:
                total = total * n if op == "*" else total / n
        return f"{float(suma + signo * total):,.4f}".rstrip("0").rstrip(".")
    except (ValueError, ZeroDivisionError, OverflowError):
        return None


def entender(texto):
    """Lo que escribiste o dijiste, en español o en inglés, como una Accion; None si no es una orden."""
    if resultado := cuenta(texto.strip()):
        return Accion("hora", "Hacer la cuenta", ("It's " if re.search("what|much|times|plus|minus|divided|percent", texto, re.I) else "Da ") + resultado + ".")
    traducida = del_ingles(normalizar(texto))
    accion = _entender(traducida or texto)
    if traducida and accion is not None:
        if accion.tipo == "hora":
            accion.hecho = f"It's {time.strftime('%H:%M')}." if traducida == "que hora es" else f"It's {EN_DIAS[time.localtime().tm_wday]}, {time.strftime('%d/%m')}."
        elif accion.tipo in ("web", "app", "carpeta"):
            accion.hecho = f"Done, opening {accion.titulo.removeprefix('Abrir ')}."
        elif accion.tipo in ("volumen", "musica", "brillo", "tema", "cerrar", "bloquear"):
            accion.hecho = "Done."
    return accion


EN_DIAS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def _entender(texto):
    """Lee lo que escribiste o dijiste y, si es una orden que Brooh sabe hacer, devuelve una Accion.
    Si no, devuelve None (y la pregunta va al cerebro de la IA)."""
    t = MULETILLAS.sub("", normalizar(texto))
    if not t or len(t) > 160:
        return None
    import recados                                        # (usa los números de este archivo: por eso se importa aquí)
    if (dias := recados.cuenta_de_dias(texto)) is not None:
        return Accion("hora", "Contar los días", dias)
    if (pedido := recados.recado(texto) or recados.pregunta_pendientes(texto)) is not None:
        titulo = {"aviso": "Avisarte", "tarea": "Anotar en tu Agenda", "falta": "Anotar", "pendientes": "Ver tus pendientes"}[pedido["cual"]]
        return Accion("herramienta", titulo, "", pedido)
    for cual, titulo, patron in CONSULTAS:
        if patron.fullmatch(t):
            return Accion("herramienta", titulo, "", {"cual": cual})
    if re.fullmatch(r"(cuanta (bateria|pila|carga) (me |le |te )?(queda|tengo|tiene|hay)|como (va|esta|ando de) (la |mi )?(bateria|pila))( a la (compu|laptop))?", t):
        return Accion("hora", "Ver la batería", bateria())
    apagar = re.fullmatch(r"(?P<que>apaga(r|me)?|reinicia(r|me)?|suspende(r|me)?|duerme|hiberna(r)?)( la| mi| el| tu)? (pc|compu|computadora|laptop|equipo|maquina)( ya| ahora)?", t)
    if apagar:
        que = {"a": "apagar", "r": "reiniciar"}.get(apagar["que"][0], "suspender")
        return Accion("apagar", f"{que.capitalize()} la computadora", {"apagar": "La apago. Hasta luego.", "reiniciar": "La reinicio. Ya vuelvo.", "suspender": "A dormir."}[que],
                      {"que": que}, permiso=True)
    if re.fullmatch(r"(minimiza|baja|esconde|quita)( todas?)?( las| todo)?( ventanas?)?", t) and re.search(r"todo|ventanas", t):
        return Accion("escritorio", "Minimizar todo", "Listo, todo abajo.")

    # --- la hora y la fecha (respuesta instantánea) ---
    if re.fullmatch(r"(que hora es|que horas son|dime la hora|la hora)", t):
        return Accion("hora", "Decir la hora", f"Son las {time.strftime('%H:%M')}.")
    if re.fullmatch(r"(que (dia|fecha) es( hoy)?|a que (dia|fecha) estamos( hoy)?|la fecha( de hoy)?|que dia es hoy)", t):
        return Accion("hora", "Decir la fecha", "Hoy es " + fecha_bonita() + ".")

    # --- música y videos: pausa, sigue, siguiente, anterior ---
    video = {"video": True} if ES_VIDEO.search(t) else {}                    # dijiste «el video»: la música no se toca
    if t == "pausa o sigue":
        return Accion("musica", "Pausar o seguir", "Listo.", {"tecla": "alternar"})
    if PAUSAR.fullmatch(t) and not re.search(r"\bpara (eso|esto|lo que sea)$", t):
        return Accion("musica", "Poner pausa", "Listo, en pausa.", {"tecla": "pausa", **video})
    if SEGUIR.fullmatch(t):
        return Accion("musica", "Seguir con lo que tenías", "Listo, ahí sigue.", {"tecla": "seguir", **video})
    if re.fullmatch(r"(pon |pasa al? |cambia al? )?(la |el )?(siguiente|proxim[ao])( cancion| rola| video| capitulo| episodio)?|salta(la|lo)?( cancion| (este |el )?video)?|"
                    r"cambia(la|le)?( (de|la|a la) (cancion|musica|rola))?|cambia (de|el) video|(pon(me)? )?otr[ao] (cancion|rola|video)|quita esta (cancion|rola)", t):
        return Accion("musica", "Pasar al siguiente", "Listo, el siguiente." if re.search(r"video|capitulo|episodio", t) else "Listo, la siguiente.", {"tecla": "siguiente", **video})
    if re.fullmatch(r"(pon |regresa al? )?(la |el )?(anterior|(cancion|video|capitulo|episodio) anterior)|regresa(la|lo)?( la cancion| el video)?", t):
        return Accion("musica", "Volver al anterior", "Listo, el anterior." if re.search(r"video|capitulo|episodio", t) else "Listo, la anterior.", {"tecla": "anterior", **video})

    # --- volumen ---
    if re.fullmatch(rf"(desmutea(lo|la)?|quita(le)?( el)? (silencio|mute)|(regresa|pon|devuelve)(le|me)? el (sonido|audio))( {LO_QUE_SUENA})?", t):
        return Accion("volumen", "Regresar el sonido", "Listo, ya suena.", {"cambio": "con_sonido"})
    silencio = re.fullmatch(r"(silencio|silencia(lo)?|mute|mutea|(pon(la|lo)? )?en silencio|"
                            r"silencia (la |el )?(pc|compu|computadora|laptop|equipo|mac))", t) or \
        re.fullmatch(rf"(silencia|mutea|callalo|callala|quita(le)?( el)? (sonido|audio|volumen))(lo|la)?( {LO_QUE_SUENA})?", t)
    if silencio or (re.match(ORDEN_VOLUMEN, t) and re.search(r"\b(volumen|sonido|bocinas|audio)\b", t)):
        nivel = re.search(NIVEL_VOLUMEN, t)
        if silencio or re.search(r"\b(silencia|mute|mutea|quita el sonido|sin sonido)\b", t):
            return Accion("volumen", "Silenciar", "Listo, en silencio.", {"cambio": "silencio"})
        if nivel and re.search(r"\b(al|a|en|pon)\b", t):
            nivel = max(0, min(100, round(_valor(nivel[1]))))
            return Accion("volumen", f"Volumen al {nivel} %", f"Listo, volumen al {nivel} %.", {"nivel": nivel})
        if re.search(r"\b(sube|subele|subir|mas|aumenta|aumentar|alto|fuerte)\b", t):
            return Accion("volumen", "Subir el volumen", "Listo, más fuerte.", {"cambio": "mas"})
        if re.search(r"\b(baja|bajale|bajar|menos|disminuye|disminuir|bajito|bajo)\b", t):
            return Accion("volumen", "Bajar el volumen", "Listo, más bajito.", {"cambio": "menos"})

    if re.fullmatch(r"(casi )?no (se |te )?(oye|escucha|oigo|escucho)( casi)?( nada| bien)?|(se oye|esta|suena)( muy| bien)? (bajito|quedito|bajo)( el volumen| la musica)?", t):
        return Accion("volumen", "Subir el volumen", "Listo, más fuerte.", {"cambio": "mas"})
    if re.fullmatch(r"(se oye|esta|suena)( muy| bien| demasiado)? (fuerte|alto|recio)( el volumen| la musica)?", t):
        return Accion("volumen", "Bajar el volumen", "Listo, más bajito.", {"cambio": "menos"})
    if re.fullmatch(r"(me (duelen|arden|cansan|lastima|molesta)( mucho)?( los ojos| la vista)? (con |por )?)(tanta |tanto |la |el )(luz|brillo)( de la pantalla)?", t):
        return Accion("brillo", "Cambiar el brillo", "Listo, cambié el brillo.", {"nivel": None, "cambio": "menos"})
    if re.search(r"\b(pantalla|brillo)\b", t) and (luz := re.fullmatch(r"(la pantalla |el brillo )?(se ve |esta |anda )(muy |bien |demasiado )?((?P<mas>oscur[oa]|apagad[oa]|bajit[oa]|baj[oa])|brillante|clar[oa]|alt[oa]|fuerte)( la pantalla| el brillo)?", t)):
        return Accion("brillo", "Cambiar el brillo", "Listo, cambié el brillo.", {"nivel": None, "cambio": "mas" if luz["mas"] else "menos"})
    encontrado = re.fullmatch(r"(?P<mas>sube|subele|mas)|(baja|bajale|menos)", re.sub(rf"( (tantito|poquito|un (poco|poquito|tantito)|mas))?( al? {LO_QUE_SUENA}| la musica)?( (tantito|poquito|un (poco|poquito|tantito)|mas))?$", "", t)) or \
        re.fullmatch(r"(?P<mas>mas (fuerte|alto|volumen))|(mas (bajito|bajo|quedito)|menos volumen)", t)
    if encontrado:
        return Accion("volumen", "Subir el volumen", "Listo, más fuerte.", {"cambio": "mas"}) if encontrado["mas"] else \
            Accion("volumen", "Bajar el volumen", "Listo, más bajito.", {"cambio": "menos"})
    if (pedido := _de_musica(t)) is not None:
        return pedido

    # --- herramientas de Brooh ---
    if re.search(r"\b(captura|screenshot|recorta(r)? (la )?pantalla|recorte)\b", t) and \
            re.search(r"\b(toma|haz|hazme|saca|captura|recorta|quiero|screenshot)\b", t):
        return Accion("herramienta", "Captura de pantalla", "Arrastra sobre lo que quieras recortar y suelta.", {"cual": "captura"})
    if re.fullmatch(r"(quiero |ayudame a )?(copia|saca|extrae)(r|me)? (el )?texto de (la|mi|una|esta) (pantalla|imagen|foto)", t):
        return Accion("herramienta", "Captura de pantalla", "Arrastra sobre el texto y elige copiarlo.", {"cual": "captura"})
    if FIN_ENFOQUE.fullmatch(t):
        return _de_cerrar(t)
    if re.search(r"\b(enfoque|enfocarme|concentrarme|pomodoro)\b", t) and \
            re.search(r"\b(empieza|inicia|activa|pon|modo|quiero|ayudame a|vamos a|comienza|arranca)\b", t) and \
            not re.search(r"\b(musica|cancion|video|youtube|spotify)\b|^(como|que|por que|para que|cuando|cuant[oa]|cual|quien)\b"
                          r"|\b(quit|cierr|termin|apag|desactiv|cancel)\w*( el| la| mi)?( modo| sesion( de)?)? (enfoque|pomodoro)\b", t):
        sueltos = re.search(r"\d+", t)                                      # «enfoque 45», sin decir «minutos»
        minutos = sacar_duracion(texto)[0] or int(sueltos[0] if sueltos else 25)
        minutos = max(5, min(240, minutos))
        return Accion("herramienta", f"Modo enfoque {minutos} min", f"Listo: {minutos} minutos de enfoque. ¡Tú puedes!",
                      {"cual": "enfoque", "minutos": minutos})
    minutos, resto = sacar_duracion(t)                                      # «me distraigo mucho, ayúdame a estudiar media hora»
    if minutos and re.fullmatch(r"(.*\b)?(ayudame a|quiero|voy a|vamos a|necesito) (estudiar|concentrarme|enfocarme)( por| durante| unos| unas)?", resto):
        minutos = max(5, min(240, minutos))
        return Accion("herramienta", f"Modo enfoque {minutos} min", f"Listo: {minutos} minutos de enfoque. ¡Tú puedes!", {"cual": "enfoque", "minutos": minutos})
    if re.fullmatch(r"(.*\b)?(sacame|saca|pasame|dame|necesito|ocupo|quiero)( usar| abrir)? (la|una) calculadora", t):
        return _entender("abre la calculadora")
    if (pedido := _de_brooh(t)) is not None:
        return pedido

    # --- el doctor: qué hace lenta tu PC (ve todo y te propone un arreglo por cosa) ---
    if (re.search(r"\b(lenta|lento|trabada|trabado|traba|congela|pesada)\b", t) and EQUIPO.search(t)) or \
            re.fullmatch(r"(revisa|analiza|diagnostica|optimiza|acelera|mejora|arregla)(r|me|le)? (mi |la |el |tu )?"
                         r"(pc|computadora|compu|laptop|maquina|rendimiento|sistema)( por favor)?", t) or \
            re.search(r"\b(que|cuales) programas (se abren|arrancan|inician)\b", t) or \
            (re.search(r"\b(revisa(r|me)?|checa(r|me)?|chequea(r)?|analiza(r)?|diagnostica(r)?|optimiza(r)?|que tiene)\b", t)
             and re.search(r"\b(mi|la|tu|esta) (pc|computadora|compu|laptop|maquina|equipo)\b", t)
             and not re.search(r"\b(archivo|documento|codigo|texto|correo|tarea)\b", t)):
        return Accion("doctor", "Revisar qué hace lenta tu PC", "Revisé tu PC. Esto es lo que la hace lenta:")
    encontrado = re.fullmatch(r"(quita|quitar|quitale|saca|desactiva|deshabilita)(r|le)? (a |el |la )?(?P<que>.+?) "
                              r"(del|de) (inicio|arranque)", t)
    if encontrado:
        que = encontrado.group("que")
        return Accion("inicio", f"Quitar {nombre_bonito(que)} del inicio", f"Listo, {nombre_bonito(que)} ya no se abrirá solo al prender tu PC.",
                      {"nombre": que}, permiso=True)
    if (pedido := _de_cerrar(t)) is not None:
        return pedido
    if re.search(r"\bbrillo\b", t):
        nivel = re.search(r"\d+", t)
        cambio = ("menos" if re.search(r"\b(baja|bajale|bajar|menos|disminuye|oscurece)\b", t) else
                  "mas" if re.search(r"\b(sube|subele|subir|mas|aumenta)\b", t) else None)
        if nivel or cambio:
            return Accion("brillo", "Cambiar el brillo", "Listo, cambié el brillo.",
                          {"nivel": int(nivel.group()) if nivel else None, "cambio": cambio})
    encontrado = re.search(r"\b(modo|tema) (oscuro|nocturno|noche|claro)\b", t)
    if encontrado and re.search(r"\b(pon|ponme|activa|cambia|usa|quiero|quita|desactiva)\b", t):
        oscuro = (encontrado.group(2) != "claro") != bool(re.search(r"\b(quita|desactiva)\b", t))
        return Accion("tema", "Poner el modo oscuro" if oscuro else "Poner el modo claro",
                      "Listo, puse el modo oscuro." if oscuro else "Listo, puse el modo claro.", {"oscuro": oscuro})
    encontrado = re.fullmatch(VERBO_ABRIR + r"( los| las| la| el)? (ajustes|configuracion|opciones) (de |del )?(la |el |los |las )?"
                              r"(?P<que>.+)", t)
    if encontrado and encontrado.group("que") in AJUSTES_DEL_SISTEMA:
        que = encontrado.group("que")
        return Accion("ajustes", f"Abrir ajustes de {que}", f"Listo, abrí los ajustes de {que}.", {"que": que})

    # --- memoria y limpieza (abre el panel: ahí ves cuánto se libera y decides) ---
    if re.match(ORDEN_LIMPIEZA, t):
        return Accion("limpieza", "Revisar memoria y limpieza", "Esto es lo que se puede liberar.")
    if re.fullmatch(r"(mi (pc|computadora|compu) (va|esta|anda) (muy )?(lenta|lento|trabada)|como (va|esta) mi "
                    r"(pc|computadora|compu|memoria|ram)|cuanta (ram|memoria) (tengo|uso|queda)|cuanto espacio (tengo|me queda))", t):
        return Accion("limpieza", "Revisar memoria y limpieza", "Así va tu PC.")

    # --- bloquear ---
    if re.fullmatch(r"(bloquea|bloquear) (la )?(pc|computadora|compu|pantalla|sesion|mac)", t):
        return Accion("bloquear", "Bloquear la PC", "Listo, bloqueé tu PC.")

    # --- YouTube: «pon X en YouTube» ---
    encontrado = re.fullmatch(r"(pon(me)?|reproduce|busca(me)?|quiero ver|quiero escuchar|ponme a)\s+(.+?)\s+en\s+youtube", t)
    if encontrado:
        que = encontrado.group(4).strip()
        return Accion("web", f"Buscar «{que}» en YouTube", f"Listo, busqué «{que}» en YouTube.",
                      {"url": "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(que)})

    encontrado = re.fullmatch(VERBO_BUSCAR + r"( videos?( de)?)? en youtube (?P<que>.+)|(pon(me)?|busca(me)?|quiero ver)( un| unos)? videos? (de|sobre) (?P<que2>.+)", t)
    if encontrado:
        que = encontrado["que"] or encontrado["que2"]
        return Accion("web", f"Buscar «{que}» en YouTube", f"Listo, busqué «{que}» en YouTube.",
                      {"url": "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(que)})
    encontrado = re.fullmatch(r"(quiero|vamos a|voy a|pon(me)?|quisiera)( ver)? .{0,40}\ben (?P<que>netflix|disney|disney plus|prime video|hbo|twitch|crunchyroll)", t)
    if encontrado:
        return accion_abrir(encontrado["que"])

    # --- buscar en internet ---
    encontrado = re.fullmatch(VERBO_BUSCAR + r"\s+(?P<que>.+?)(\s+en\s+(google|internet|la web|la red))?", t)
    if encontrado and not re.search(r"\ben (mis|mi|el|este|esta|los) (documento|archivo|texto|pdf)", t):
        que = quitar_determinantes(encontrado.group("que"))
        if que:
            return Accion("web", f"Buscar «{que}» en Google", f"Listo, busqué «{que}».",
                          {"url": "https://www.google.com/search?q=" + urllib.parse.quote_plus(que)})

    # --- abrir: webs, carpetas y apps ---
    encontrado = re.fullmatch(VERBO_JUGAR + r"\s+(.+)", t) or re.fullmatch(VERBO_ABRIR + r"\s+(.+)", t) or re.fullmatch(r"(pon(me)?)\s+(youtube|netflix|spotify)", t)
    if encontrado:
        que = quitar_determinantes(encontrado.groups()[-1])
        que = quitar_determinantes(re.sub(r"^(pagina|sitio|web|app|aplicacion|programa|carpeta|juego|videojuego|icono)( de)?\s+", "", que))
        platica = PLATICA.match(t)
        juego = re.match(VERBO_JUGAR, t) and adivinar(que)[0] in _APPS["tuyas"]
        accion = accion_abrir(que, PARECIDO_SEGURO if (platica and not juego) or DESCRITO.search(t) else PARECIDO_NOMBRE)
        if platica and accion and (que == "tienda" or accion.datos.get("duda") or (que in _APPS["carpetas"] and "carpeta" not in t)) and (_APPS["nombres"] or not re.search(r"\bjue?g", t)):
            return None                                # «vamos a comer», «vamos a la universidad», «quiero jugar fútbol»: no es una app tuya
        return accion
    encontrado = re.fullmatch(VERBO_QUERER + r"\s+(?P<que>.+)", t)             # «quiero el bloc de notas», sin decir «abre»
    if encontrado:
        que = quitar_determinantes(encontrado["que"])
        nombre, puntos = adivinar(que) if len(que) > 3 and que not in COMUNES and len(que.split()) <= 5 else ("", 0)
        if puntos >= PARECIDO_SEGURO and (" " in que or nombre in _APPS["tuyas"] or nombre in APPS or nombre in SITIOS):      # «necesito café» no es McAfee
            return accion_abrir(que, PARECIDO_SEGURO)
    return None


# Lo que contesta Brooh, no el cerebro: (qué, título, cómo se pregunta)
CONSULTAS = [(cual, titulo, re.compile(patron)) for cual, titulo, patron in (
    ("clima", "Ver el clima", r"(que|como|cual)( tal)?( es| esta| hace)?( el)? (clima|tiempo hace|temperatura)( hace| esta| hay)?( (de )?(hoy|afuera|ahorita))?|(va a|esta) (llover|lloviendo|llover hoy)( hoy)?|(hace|hara|va a hacer) (mucho )?(frio|calor)( hoy| afuera)?|cuantos grados (hace|hay|estamos)( hoy)?"),
    ("cancion", "Ver qué suena", r"(que|cual)( es la)? (cancion|rola|musica|tema)( es| suena| esta)*( esta| esa| sonando| la que suena)?|como se llama (esta|la|esa) (cancion|rola)|que (esta sonando|suena)|quien canta( esto| esta)?"),
    ("viendo", "Ver qué tienes puesto", r"(sabes )?(que|cual)( (video|pelicula|serie|cosa))?( es)?( (el |la |lo )?que)? (estoy|ando) (viendo|mirando)( ahorita| ahora)?|(que|cual) (video|pelicula|serie) (es|estoy viendo)( est[ea]| es[ea])?|como se llama (este|el|ese|esta|la|esa) (video|pelicula|serie)( que estoy viendo)?|de quien es (este|el|ese) video|que (tengo|hay) puesto"),
    ("avisos", "Ver tus avisos", r"(que|cuales|cuantos|cuantas)( son)?( mis)? (avisos|alarmas|recordatorios|temporizadores)( (tengo|hay|puse|son))?|cuanto (le )?(falta|queda) (al|para el|para la|a la) (temporizador|alarma|aviso)"),
    ("sin_avisos", "Quitar tus avisos", r"(quita|cancela|borra|apaga|elimina|para)(me|r)?( todos| todas)?( mis| los| las| el| la)? (avisos?|alarmas?|recordatorios?|temporizador(es)?)"))]


def bateria():
    import psutil
    carga = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
    if carga is None:
        return "Esta computadora no tiene batería."
    quedan = f" Alcanza para unas {round(carga.secsleft / 3600, 1):g} horas." if not carga.power_plugged and 600 < carga.secsleft < 86400 else ""
    return f"Tienes {round(carga.percent)} % de batería" + (", y está cargando." if carga.power_plugged else ".") + quedan


JUNTOS = re.compile(r"\s*,?\s+(?:y luego|y despues|y después|y tambien|y también|luego|despues|después|y|e)\s+|\s*,\s+", re.I)


def entender_todo(texto):
    """Dos o tres órdenes en una frase: «sube el volumen y pon música». Solo si entendió todas; si no, la frase va entera."""
    partes = [p for p in JUNTOS.split(texto) if p.strip()]
    unica = entender(texto)
    entera = unica is not None and (unica.tipo in ("web", "musica", "hora") or unica.datos.get("cual") in ("tarea", "aviso"))      # «busca ropa y zapatos» es una sola
    if 1 < len(partes) < 4 and len(texto) < 160 and not entera:
        sitio = re.fullmatch(VERBO_ABRIR + r" (?:el |la )?(youtube|spotify)", normalizar(partes[0]))
        if sitio and len(partes) == 2 and (que := re.fullmatch(r"(?:pon|ponme|busca|buscame|reproduce) (?:algo de |la cancion |musica de )?(.+)", normalizar(partes[1]))):
            return [a for a in (entender(f"pon {que[1]} en {sitio.groups()[-1]}"),) if a]      # «abre YouTube y pon lofi»
        verbo = re.match(r"(abre(?:me)?|cierra(?:me)?|quita(?:me)?) ", normalizar(partes[0]))
        hechas = []
        for i, parte in enumerate(partes):
            accion = entender(parte)
            if verbo and i and (accion is None or accion.datos.get("duda")):                     # «abre Word y Excel»
                accion = entender(f"{verbo[1]} {parte}")
            if accion is None or accion.datos.get("duda") or accion.datos.get("suelto") or accion.datos.get("cual") == "falta":
                break
            hechas.append(accion)
        else:
            return hechas
    return [unica] if unica is not None else []


# ---------- despedirse ----------
# Todas las formas de decir adiós, en español y en inglés (ya sin acentos ni signos: «that's all» llega como «that s all»).
# Son tres listas: lo que siempre es un adiós, lo que solo lo es si no dijiste nada más, y lo que puede ir alrededor.
_ADIOS_CLARO = (r"adios(?:ito)?|bye(?: ?bye)*|cha(?:o|u)(?: cha(?:o|u))*|cha(?:ito|ucito)|ciao|ba[iy]? ?ba[iy]|good ?bye"
                r"|hasta (?:luego|pronto|la (?:vista|proxima))")
_DIA = r"lunes|martes|miercoles|jueves|viernes|sabado|domingo|proxima|otra|noche|tarde|semana|semana que viene|clase"
_CUANDO = (rf"luego|despues|pronto|manana|al rat(?:o|ito)|mas (?:tarde|al rato|tardecito)|otro dia|en (?:un rato|la (?:noche|tarde|manana)|clase)"
           rf"|(?:el|la) (?:{_DIA})")
_ADONDE = r"dormir|descansar|acostar|comer|cenar|desayunar|trabajar|estudiar|banar(?:me)?|(?:mi |la )?(?:clases?|escuela|uni|universidad|casa|cama|trabajo)"
_NO_ME_OIGAS = (r"(?:no (?:me )?|deja(?:me)? de |para de )(?:escuches|oigas|escuchar(?:me)?|oir(?:me)?)|apaga (?:el|tu) (?:microfono|micro)"
                r"|stop listening|turn off (?:the|your) mic(?:rophone)?")
_RELLENO = (r"ok|okay|okey|bueno|pues|listo|perfecto|genial|vale|va|sale|orale|ya|no|muchas|mil|muchisimas|gracias|amigo|compa|carnal|wey|guey|entonces|y|eh"
            r"|brooh|broh|bro|bruh?|broo|bruno|gemini|geminis|mio|por (?:todo|tu ayuda|la ayuda)|un abrazo|abrazos|besos|saludos"
            r"|well|alright|all right|thanks|thank you|so much|very much|buddy|now|so")
_ADIOS = "|".join((
    rf"{_ADIOS_CLARO}|gracias|bai|(?:con )?(?:eso )?(?:es|seria|era|fue) todo|con eso (?:tengo|basta)|nada mas",
    rf"hasta (?:{_CUANDO}|aqui|otra|nunca|el rato)|(?:hasta aqui )?(?:lo dejamos|dejemoslo|la dejamos) (?:aqui|asi|por hoy)",
    rf"(?:ahi |aqui )?nos (?:vemos|hablamos|oimos|leemos|olemos|vidrios|wachamos|estamos viendo)|ahi te ves|te cuidas|cuidate(?: mucho)?",
    rf"te (?:veo|hablo|busco|llamo|digo|marco|aviso) (?:{_CUANDO})|(?:hablamos|platicamos|seguimos)(?: platicando| hablando)? (?:{_CUANDO})",
    rf"(?:{_CUANDO}) (?:hablamos|platicamos|seguimos|nos vemos|te (?:hablo|llamo|digo|marco|busco|veo))(?: platicando| hablando)?|al rat(?:o|ito)",
    r"buenas noches|(?:que )?descans(?:a|es)|que (?:te vaya (?:muy )?bien|estes bien|duermas bien|suenes bonito)",
    r"(?:(?:que )?(?:tengas?|pases?)|ten|pasa) (?:(?:un|una|muy|buen|buena|bonit[oa]|lind[oa]|excelente) )+(?:dia|tarde|noche|fin de semana|descanso)|feliz (?:dia|tarde|noche)",
    rf"(?:me|ya me) (?:despido|retiro|fui)|me voy (?:a ir|yendo)|(?:me voy|me tengo que ir|tengo que irme|voy)(?: ?(?:a|al) (?:{_ADONDE}))|me voy|me tengo que ir|tengo que irme",
    r"ya (?:termine|acabe|terminamos|acabamos|estuvo)|(?:terminamos|acabamos) por hoy",
    r"(?:que )?(?:ya )?te (?:puedes ir|vayas)|(?:puedes )?(?:irte|retirarte|descansar|dormir(?:te)?)|retirate|ve(?:te)?(?: a (?:dormir|descansar))|vete|largate|sacate|fuera|duermete|a dormir",
    r"callate|dejame(?: solo| sola| en paz)?|(?:termina|cierra|acaba|corta|finaliza) (?:la|esta|nuestra) (?:platica|conversacion|llamada|charla)|cuelga(?:le|me)?",
    r"ya no (?:te necesito|te ocupo)|no (?:necesito|quiero|ocupo) (?:nada(?: mas)?|mas(?: nada)?)",
    r"good ?night|see (?:you|ya)|farewell|so long|talk(?: to you)? (?:later|soon|tomorrow)|catch you later|take care|later|have a (?:good|nice|great) (?:one|day|night|evening|weekend)",
    r"that s (?:all|it)|that is all|that will be all|nothing else|i m (?:done|leaving|off)|(?:i )?(?:have to|gotta|got to|should) go|you can go|go away|go to sleep|shut up|peace out",
    _NO_ME_OIGAS))
_COLA = rf"por (?:ahora|hoy)|de momento|mas|mucho|un rato|platicando|{_CUANDO}|later|soon|tomorrow|then|for (?:now|today)"
_DESPEDIDAS = re.compile(rf"(?:(?:{_RELLENO}) )*(?:{_ADIOS})(?: (?:{_RELLENO}|{_COLA}|{_ADIOS}))*")
_SOLO_GRACIAS = re.compile(rf"(?:(?:{_RELLENO}) ?)+")
# Con un adiós claro no importa lo demás («adiós, Brunito lindo»), salvo que cuentes, preguntes o pidas algo
_EMPIEZA_ADIOS = re.compile(rf"(?:a dios|(?:(?:{_RELLENO}|si|yes) )*(?:{_ADIOS_CLARO}))\b(?! (?:al?|de|en|se|es|is)\b(?! tod))")
_TERMINA_ADIOS = re.compile(rf"\b(?:{_ADIOS_CLARO})(?: (?:{_RELLENO}|{_COLA}))*$")
_NO_ES_ADIOS = re.compile(r"\b(?:(?<!tengo )que(?! (?:tengas|pases|te|descanses|estes|duermas|suenes|sigas)\b)|como|cual|cuando|cuant[oa]s?|donde|quien|dime|di|dig\w+|dij\w+|dice\w*|decir\w*"
                          r"|expli\w+|escrib\w+|traduc\w+|signific\w+|llama|busca\w*|cancion|correo|mensaje|recuerda\w*|anota\w*|vivir|viviendo|vida|mori\w*|muert\w*|matar\w*|suicid\w*|puedo mas|siempre|mundo|die|kill|alive|what|how|why|say|said|translate|song)\b")
_TE_DIJE = re.compile(r"^(?:(?:que )?(?:ya )?te (?:dije|digo|estoy diciendo) (?:que )?|que (?=ya |adios))")      # «ya te dije que adiós»


def despedida(texto):
    """¿Se está despidiendo? «apaga» si además pide que no lo oigas, «gracias» si solo dio las gracias, «adiós» lo demás, o None.
    Solo frases cortas: nadie se despide con un párrafo, y en uno largo hay miles de formas de partirlo y se trabaría buscando."""
    dicho = _TE_DIJE.sub("", " ".join(re.sub(r"[.…\-]", " ", normalizar(texto)).split()))      # «That's all. Thank you.»
    largo = len(dicho.split())
    if largo <= 10 and _DESPEDIDAS.fullmatch(dicho):
        return "apaga" if re.search(rf"\b(?:{_NO_ME_OIGAS})\b", dicho) else "gracias" if _SOLO_GRACIAS.fullmatch(dicho) else "adiós"
    if largo <= 14 and (_EMPIEZA_ADIOS.match(dicho) or _TERMINA_ADIOS.search(dicho)) and not _NO_ES_ADIOS.search(dicho) and entender(texto) is None:
        return "adiós"
    return None


# ---------- lo que oyó Whisper ----------
# Whisper escribe sonidos: «ábreme YouTube» le puede quedar «Arre medio tuve». Se compara cómo SUENA con lo que Brooh sabe hacer.
ORDENES_HABLADAS = ("pon pausa", "pausa la musica", "pausa el video", "pausa todo", "que estoy viendo", "siguiente cancion", "cancion anterior", "sube el volumen", "baja el volumen",
                    "silencio", "sube el brillo", "baja el brillo", "que hora es", "que dia es hoy", "toma una captura",
                    "modo enfoque", "empieza un enfoque", "activa el modo oscuro", "activa el modo claro",
                    "bloquea la computadora", "abre herramientas pdf", "pon musica", "abre la libreta", "abre la agenda", "abre mi correo",
                    "no me molestes", "muestra la isla del clima", "muestra la isla de musica", "cambia la cancion",
                    "quiero mandar una foto a la computadora", "quiero pasar una imagen a pdf")
PISTA_OIDO = ("Oye Brooh, ábreme YouTube. Abre Spotify, WhatsApp, Netflix, Discord, Classroom, Gmail, Word, Twitch, Chrome, TikTok e "
              "Instagram. Pon pausa. Siguiente canción. Canción anterior. Sube el volumen. Baja el brillo. Abre mis descargas. "
              "Toma una captura. ¿Qué hora es? Modo enfoque. Pon música. Quiero mandar una foto a la computadora. Pasa una imagen a PDF. "
              "Abre la Libreta. Abre la Agenda.")      # sin «abre la calculadora»: con ruido la inventaba
SONIDOS_IGUALES = [(r"qu(?=[ei])|c(?=[aouklrt]|$)|q", "k"), (r"c(?=[ei])|z", "s"), (r"ch", "x"), (r"h", ""), (r"v|w", "b"),
                   (r"ll|y", "i"), (r"g(?=[ei])", "j"), (r"ph", "f"), (r"(.)\1+", r"\1")]
PARECIDO_ORDEN, PARECIDO_NOMBRE = 0.76, 0.77        # medidos con voces reales: más bajo inventa órdenes, más alto se le escapan
PARECIDO_SEGURO, PARECIDO_DUDA = 0.85, 0.62         # sin decir «abre» tiene que ser casi igual; con «abre» y poco parecido, pregunta si era eso
# Los nombres en inglés, como los dice alguien en español: «Steam» suena «estim»; «Word», «guord»; «Chrome», «crom»
DICHO_EN_ESPANOL = [(r"igh", "ai"), (r"ee|ea", "i"), (r"oo", "u"), (r"ow(?=[nd])|ou", "au"), (r"\bwh?", "gu"), (r"tsa", "sa"), (r"ch(?=[rl])", "c"),
                    (r"sh", "ch"), (r"th", "t"), (r"all", "ol"), (r"paper", "peiper"), (r"\bs(?=[^aeiouy\s])", "es"), (r"a(?=[^aeiou\s]e\b)", "ei"), (r"i(?=[^aeiou\s]e\b)", "ai"),
                    (r"(?<=[^aeiou\s])e\b", ""), (r"dge?\b", "ch")]
SOBRA_EN_NOMBRE = re.compile(r"\b(microsoft|launcher|player|client|games?|app|for windows|new|classic|ia)\b|\(.*?\)|\b[\d.]+\b")
NO_SON_APPS = re.compile(r"uninstall|desinstal|documentation|manuals?\b|module docs|release notes|readme|faqs|website|localization|skin format|samples", re.I)
BLOC = re.compile(r"\b(?:blo(?:c|g|ck?|k|que|gs)|plo[ck]) (?:de )?(?:las )?notas?\b", re.I)      # Whisper casi siempre escribe «blog de notas»
LE_QUEDO_MAL = [(re.compile(r"\b(s[uú]be|b[aá]ja)l[ao] (?:el|al) (?=brillo|volumen)", re.I), r"\1le al "), (re.compile(r"\by pone m[uú]sica\b", re.I), "y ponme música")]
SUENA_A_ABRE = re.compile(r"^(h?a[bv]r\w{0,4}|h?able\w?|ambre|arre|agrio|aire|sobre)\s+(?=\w)")


def _suena(texto):
    """«ábreme you tube» y «abreme yutube» suenan casi igual: sin espacios y con una sola letra por sonido."""
    texto = re.sub(r"[^a-z0-9]", "", normalizar(texto))
    for patron, letra in SONIDOS_IGUALES:
        texto = re.sub(patron, letra, texto)
    return texto


def _mas_parecido(texto, opciones, minimo):
    """La opción que mejor suena como el texto, o None si ninguna llega al mínimo."""
    suena = _suena(texto)
    puntos, mejor = max(((SequenceMatcher(None, suena, _suena(o), autojunk=False).ratio(), o) for o in opciones), default=(0, None))
    return mejor if puntos >= minimo else None


def _abre(nombre):
    bonito = SITIOS.get(nombre, APPS.get(nombre, ("",)))[0]        # «youtube» se escribe «YouTube»
    return "Abre " + (bonito if normalizar(bonito) == nombre else nombre_bonito(nombre))


@functools.lru_cache(4096)
def _formas(nombre):
    """Las maneras en que alguien puede decir un nombre: completo, sin lo que sobra («Microsoft», «Launcher»), y cada una como suena en español."""
    normal = normalizar(_sin_marcas(nombre))
    corto = " ".join(SOBRA_EN_NOMBRE.sub(" ", normal).split())
    formas = set()
    for forma in {normal, corto} - {""}:
        ingles = forma
        for patron, letras in DICHO_EN_ESPANOL:
            ingles = re.sub(patron, letras, ingles)
        formas |= {(_suena(forma), len(forma.split()), _suena(" ".join(forma.split()[:1])), _suena(" ".join(forma.split()[:2]))),
                   (_suena(ingles), len(forma.split()), _suena(" ".join(ingles.split()[:1])), _suena(" ".join(ingles.split()[:2])))}
    return formas


def adivinar(que, instaladas=None):
    """Lo que dijiste → (el nombre que mejor suena igual, qué tanto de 0 a 1), entre tus apps, juegos, carpetas y páginas."""
    nombres = [*_APPS["tuyas"], *APPS, *SITIOS, *CARPETAS, *_APPS["carpetas"], *(_APPS["nombres"] if instaladas is None else instaladas)]
    dicho, palabras = _suena(que), len(que.split())
    mejor, puntos = "", 0.0
    if len(dicho) < 3:
        return mejor, puntos
    for nombre in nombres:
        if len(nombre) < 3 or NO_SON_APPS.search(nombre):
            continue
        for entero, largo, una, dos in _formas(nombre):
            opciones = [(entero, 0.0)]
            if palabras < largo and palabras < 3:                                # «visual estudio» es Visual Studio Code
                parte = una if palabras == 1 else dos
                opciones.append((parte, 0.05 if parte == dicho else 0.15))       # solo el principio: tiene que sonar casi igual
            for suena, menos in opciones:
                if len(suena) < 3 or 2 * min(len(suena), len(dicho)) / (len(suena) + len(dicho)) - menos <= puntos:
                    continue                                                     # por largo ya no puede ganar
                igual = SequenceMatcher(None, dicho, suena, autojunk=False).ratio() - menos
                if igual > puntos:
                    mejor, puntos = nombre, igual
    return mejor, puntos


def _limpio(que):
    """«el bloc de notas para hacer mi tarea» → «bloc de notas»."""
    que = quitar_determinantes(que)
    return re.sub(r"(\s+(ahora|ahorita|rapido|otra vez|de nuevo|nuevo|(de|en) (mi|la|el) (pc|compu|computadora|laptop|escritorio)))+$", "",
                  re.sub(r"\s+(para|porque|que|porfis|brooh)\b.*$", "", que)).strip()


def corregir_oido(texto, instaladas=()):
    """Lo que escribió su oído → la orden que quisiste decir. Si no se parece a ninguna, lo devuelve igual.
    Nunca corrige hacia algo que cierre o borre."""
    texto = BLOC.sub("bloc de notas", texto)
    for mal, bien in LE_QUEDO_MAL:
        texto = mal.sub(bien, texto)
    accion = entender(texto)
    dicho = normalizar(texto)
    if accion is not None and "oido" in accion.datos:
        return _abre(accion.datos["oido"])
    if accion is not None and (accion.tipo != "app" or accion.datos.get("windows")):
        return texto
    if re.match(r"(que|como|cual|cuando|quien|por que|para que|explica|hazme|dime)\b", dicho):
        return texto                                                             # una pregunta que nombra una app no es abrirla
    if accion is None and re.match(r"con (?!musica (?!(?:(?:para|de) )?\w+$))", dicho) and entender("pon" + dicho[3:]) is not None:
        return re.sub(r"^\W*con\b", "Pon", texto, flags=re.I)                    # «Pon» suena igual; «con música de fondo estudio mejor» es plática
    if accion is None and (casi := SUENA_A_ABRE.match(dicho)):                   # «hable Discord»: el nombre se entendió, el verbo no
        nombre, puntos = adivinar(_limpio(dicho[casi.end():]), instaladas)
        if puntos >= PARECIDO_SEGURO:
            return _abre(nombre)
    if len(dicho.split()) > 7:
        return texto
    nombres = [*SITIOS, *CARPETAS, *APPS, *(normalizar(i) for i in instaladas)]
    abrir = re.match(VERBO_ABRIR + r"\s+", dicho)
    abrir = abrir or re.match(VERBO_JUGAR + r"\s+", dicho)
    if abrir:
        if accion is None:
            return texto                                                         # «vamos a la universidad»: está platicando
        nombre, puntos = adivinar(_limpio(dicho[abrir.end():]), instaladas)
        return _abre(nombre) if puntos >= (PARECIDO_SEGURO if PLATICA.match(dicho) else PARECIDO_NOMBRE) else texto          # dijo «abre»: nunca se cambia por otra clase de orden
    abreme = {f"{verbo} {n}": n for verbo in ("abre", "abreme") for n in nombres if len(n) > 4}
    orden = _mas_parecido(dicho, [*ORDENES_HABLADAS, *abreme], PARECIDO_ORDEN)
    if orden is None:
        return texto
    return _abre(abreme[orden]) if orden in abreme else orden.capitalize()


_APPS = {"cuando": -9999.0, "nombres": [], "tuyas": [], "carpetas": {}}       # tuyas: los íconos de tu escritorio y tus juegos


def _escritorios():
    """Tu escritorio. Con OneDrive, Windows lo cambia de lugar."""
    onedrive = Path(os.environ.get("OneDrive") or Path.home() / "OneDrive")
    return [c for c in (Path.home() / "Desktop", onedrive / "Desktop", onedrive / "Escritorio") if c.is_dir()]


def _tus_apps():
    """Las que alguien pediría abrir: tu escritorio, tus juegos y los programas conocidos."""
    apps = [n for n in _APPS["tuyas"] if n != "Brooh"] + [n for n in _APPS["nombres"] if CONOCIDAS.search(n) and not NO_SON_APPS.search(n)]
    return [*dict.fromkeys(apps + ["Bloc de notas", "Paint", "Calculadora"])][:45]


def que_hay_para_abrir():
    """Para el cerebro de tu PC, cuando no se sabe a qué app te refieres."""
    return (f"(No reconocí ese nombre. En esta computadora hay: {', '.join(_tus_apps())}. Piensa cuál es la que describe y contesta en una sola "
            "frase corta que la abres, con su nombre exacto. Si ninguna sirve para eso, di que no la encuentras y no nombres otras.)")


def conoce_tus_apps():
    return bool(_APPS["nombres"])


def app_mencionada(texto):
    """La primera de tus apps que nombra el cerebro, o None."""
    donde = [(m.start(), -len(n), n) for n in _tus_apps() if (m := re.search(rf"(?<!\w){re.escape(n)}(?!\w)", texto, re.I))]
    return min(donde)[2] if donde else None


def pista_oido():
    """Las palabras que Whisper debe esperar: las órdenes de Brooh y los nombres de tu escritorio."""
    tuyas = [n for n in _APPS["tuyas"] if len(n) < 25][:12]
    return (f"Abre {', '.join(tuyas)}. " if tuyas else "") + PISTA_OIDO


def _dentro_de(carpeta):
    """Lo que hay en esa carpeta. En Mac el Escritorio pide permiso: si dijiste que no, es como si estuviera vacía."""
    try:
        return list(carpeta.iterdir())
    except OSError:
        return []


CARPETAS_DE_APPS_MAC = (Path("/Applications"), Path("/Applications/Utilities"), Path("/System/Applications"), Path("/System/Applications/Utilities"),
                        Path.home() / "Applications")


def apps_instaladas():
    """Los nombres de tus apps, para reconocerlos cuando los dices. Buscarlas tarda unos 3 segundos: se recuerdan 10 minutos."""
    if time.monotonic() - _APPS["cuando"] > 600:
        try:
            juegos, escritorios = _juegos() if ES_WINDOWS else [], _escritorios()
            _APPS["tuyas"] = sorted({_sin_marcas(r.stem) for c in escritorios for r in _dentro_de(c) if r.suffix.lower() in ES_APP} | {_sin_marcas(n) for n, _ in juegos})
            _APPS["carpetas"] = {normalizar(r.name): r for c in reversed(escritorios) for r in _dentro_de(c) if r.is_dir() and not r.name.startswith(".") and normalizar(r.name)}
            _APPS["nombres"] = sorted({_sin_marcas(n) for n in {ruta.stem for ruta in _accesos_windows()} | {n for n, _ in _apps_de_la_tienda()}
                                      | {n for n, _ in juegos}} if ES_WINDOWS else
                                      {app.stem for c in CARPETAS_DE_APPS_MAC for app in _dentro_de(c) if app.suffix == ".app"})
        except OSError:
            pass                                   # se queda con las que ya sabía
        _APPS["cuando"] = time.monotonic()
    return _APPS["nombres"]


def fecha_bonita():
    dias = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
             "noviembre", "diciembre"]
    hoy = time.localtime()
    return f"{dias[hoy.tm_wday]} {hoy.tm_mday} de {meses[hoy.tm_mon - 1]}"


def accion_abrir(que, minimo=PARECIDO_NOMBRE):
    """La acción de abrir eso. Si no está con ese nombre, abre lo que mejor suene igual; si se parece poco, pregunta; si nada
    se parece, datos["duda"] avisa que no se sabe qué es."""
    if not que:
        return None
    que = APODOS.get(que, que)
    instaladas = {normalizar(n) for n in _APPS["nombres"]}
    if not instaladas:
        minimo = max(minimo, PARECIDO_SEGURO)            # aún no conoce tus apps: «Discord» le parecería VS Code
    if que in SITIOS and not (que in instaladas and que not in APPS):       # WhatsApp instalado gana a su página
        nombre, url = SITIOS[que]
        return Accion("web", f"Abrir {nombre}", f"Listo, abrí {nombre}.", {"url": url})
    if que in CARPETAS:
        nombre, carpeta = CARPETAS[que]
        return Accion("carpeta", f"Abrir {nombre}", f"Listo, abrí {nombre}.", {"ruta": str(Path.home() / carpeta)})
    if re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+(/\S*)?", que):              # «abre wikipedia.org»
        return Accion("web", f"Abrir {que}", f"Listo, abrí {que}.", {"url": "https://" + que})
    if que in _APPS["carpetas"]:
        carpeta = _APPS["carpetas"][que]
        return Accion("carpeta", f"Abrir {carpeta.name}", f"Listo, abrí {carpeta.name}.", {"ruta": str(carpeta)})
    if que in APPS:
        nombre, windows, mac = APPS[que]
        return Accion("app", f"Abrir {nombre}", f"Listo, abrí {nombre}.", {"nombre": que, "windows": windows, "mac": mac})
    sin_espacios = que.replace(" ", "")
    for clave, (nombre, url) in SITIOS.items():                             # «abre you tube»
        if clave.replace(" ", "") == sin_espacios and que not in instaladas:
            return Accion("web", f"Abrir {nombre}", f"Listo, abrí {nombre}.", {"url": url})
    if que not in instaladas and len(que) <= 80:
        corto = _limpio(que)
        nombre, puntos = adivinar(corto) if len(corto.split()) <= 5 else ("", 0)
        if nombre and puntos >= (PARECIDO_DUDA if minimo == PARECIDO_NOMBRE else minimo):
            accion = accion_abrir(normalizar(nombre))
            if accion is not None and not accion.datos.get("duda"):
                accion.datos["oido"], accion.permiso = nombre, puntos < minimo
                if accion.permiso:
                    del accion.datos["oido"]                                # no es seguro: se queda escrito lo que oyó
                return accion
    if len(que) > 40 or len(que.split()) > 5 or re.search(r"[\\/]|\.(exe|bat|cmd|ps1|vbs|lnk|msi)\b", que):
        return None                                                         # una frase o una ruta, no el nombre de una app
    nombre = next((n for n in _APPS["nombres"] if normalizar(n) == que), que.title())
    return Accion("app", f"Abrir {nombre}", f"Listo, abrí {nombre}.", {"nombre": que, **({} if que in instaladas else {"duda": True})})


# ======================================================================
#  2. HACERLA (todo esto corre en un hilo aparte: puede tardar un segundo)
# ======================================================================
def hacer(accion):
    """Hace la acción. Devuelve (salió_bien, mensaje). Si no salió, nunca dice «Listo»."""
    bien, mensaje = _hacer(accion)
    return bien, mensaje if bien or mensaje != accion.hecho else "No pude hacerlo esta vez."


def _hacer(accion):
    """Las de tipo 'herramienta', 'limpieza' y 'hora' las
    resuelve la ventana (necesitan a Brooh), no aquí."""
    try:
        if accion.tipo == "web":
            return abrir_direccion(accion.datos["url"]), accion.hecho
        if accion.tipo == "carpeta":
            ruta = Path(accion.datos["ruta"])
            if not ruta.exists():
                return False, "No encontré esa carpeta en tu PC."
            return abrir_direccion(str(ruta)), accion.hecho
        if accion.tipo == "app":
            ok = abrir_app(accion.datos)
            if not ok and accion.datos.get("duda"):                         # escrito, sin haber buscado antes tus apps
                nombre, puntos = adivinar(accion.datos["nombre"], apps_instaladas())
                if puntos >= PARECIDO_NOMBRE:
                    return abrir_app({"nombre": normalizar(nombre)}), f"Listo, abrí {nombre}."
            return ok, accion.hecho if ok else (f"No encontré «{accion.datos['nombre']}» en tu PC. "
                                                "Si es una página, dime «busca» y su nombre, y la busco en internet.")
        if accion.tipo == "volumen":
            return cambiar_volumen(**accion.datos), accion.hecho
        if accion.tipo == "musica":
            if "buscar" in accion.datos:
                return buscar_musica(accion.datos["buscar"]), accion.hecho
            return controlar_lo_que_suena(accion.datos["tecla"], accion.hecho, accion.datos.get("video", False))
        if accion.tipo == "bloquear":
            return bloquear_pc(), accion.hecho
        if accion.tipo == "apagar":
            return apagar_pc(accion.datos["que"]), accion.hecho
        if accion.tipo == "escritorio":
            return minimizar_todo(), accion.hecho
        if accion.tipo == "cerrar":
            fallo = cerrar(accion.datos, accion.titulo.removeprefix("Cerrar "))
            return fallo is None, fallo or accion.hecho
        if accion.tipo == "inicio":
            clave = accion.datos.get("clave") or next((p["clave"] for p in programas_de_inicio()
                                                       if parecido(accion.datos["nombre"], p["nombre"], p["clave"])), None)
            if clave is None:
                return False, f"«{accion.datos['nombre']}» no está entre los programas que se abren solos."
            return quitar_del_inicio(clave), accion.hecho + " Si lo extrañas, actívalo en el Administrador de tareas."
        if accion.tipo == "brillo":
            return cambiar_brillo(**accion.datos)
        if accion.tipo == "tema":
            return poner_modo_oscuro(accion.datos["oscuro"]), accion.hecho
        if accion.tipo == "ajustes":
            return abrir_ajustes(accion.datos["que"]), accion.hecho
    except Exception:
        registro.exception("Acción %s", accion.tipo)
    return False, "No pude hacerlo esta vez."


EXTENSIONES_PROGRAMAS = (".exe", ".bat", ".cmd", ".com", ".ps1", ".psm1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".wsh",
                         ".lnk", ".url", ".msi", ".msp", ".scr", ".hta", ".pif", ".reg", ".cpl", ".jar", ".app", ".command",
                         ".sh", ".appref-ms", ".library-ms", ".search-ms", ".settingcontent-ms",
                         # las de Mac: abrirlos ejecuta órdenes, instala algo o lleva a otro lado
                         ".terminal", ".tool", ".workflow", ".action", ".scpt", ".scptd", ".applescript", ".shortcut", ".pkg", ".mpkg", ".dmg",
                         ".mobileconfig", ".prefpane", ".saver", ".webloc", ".inetloc", ".fileloc", ".ftploc")


def apagar_pc(que):
    """Sin forzar: si tienes algo sin guardar, tu programa puede detenerlo y preguntarte."""
    if ES_WINDOWS:
        if que == "suspender":
            return bool(ctypes.windll.powrprof.SetSuspendState(0, 0, 0))
        # con espera (/t mayor que 0) Windows cierra todo a la fuerza y se pierde lo que no guardaste
        return subprocess.run(["shutdown", "/s" if que == "apagar" else "/r", "/t", "0"], creationflags=SIN_VENTANA).returncode == 0
    if ES_MAC:
        orden = {"apagar": "shut down", "reiniciar": "restart", "suspender": "sleep"}[que]
        return _applescript(f'tell application "System Events" to {orden}')
    return False


def minimizar_todo():
    if ES_WINDOWS:
        for tecla, sube in ((0x5B, 0), (0x44, 0), (0x44, 2), (0x5B, 2)):          # Windows + D
            ctypes.windll.user32.keybd_event(tecla, 0, sube, 0)
        return True
    return ES_MAC and _applescript('tell application "System Events" to key code 103')


def abrir_direccion(direccion):
    """Abre un enlace web, una carpeta o un documento. Nunca un programa ni un script, aunque exista en tu PC."""
    if not direccion_segura(direccion):
        ruta = str(direccion)
        if not os.path.exists(ruta) or ruta.lower().rstrip(". ").endswith(EXTENSIONES_PROGRAMAS):
            return False                               # solo enlaces web, carpetas y documentos que existen
    if ES_WINDOWS:
        os.startfile(direccion)                       # el programa que Windows tenga para eso (navegador, Explorador…)
        return True
    if ES_MAC:
        return subprocess.run(["open", direccion], timeout=10).returncode == 0
    return webbrowser.open(direccion)


CONOCIDAS = re.compile(r"adobe|audacity|blender|brave|canva|capcut|chrome|clipchamp|discord|edge|epic|excel|firefox|gimp|geforce|league|minecraft|notion|obs\b|"
                       r"obsidian|onenote|opera|outlook|photoshop|powerpoint|premiere|riot|roblox|rockstar|skype|spotify|steam$|teams|telegram|to do|"
                       r"valorant|visual studio|vlc|wallpaper|whatsapp|word$|xbox|zoom|recorte|grabadora|sticky|notas", re.I)
ES_APP = (".lnk", ".url", ".appref-ms", ".exe")         # los .exe, solo si están a la vista en tu escritorio


def _sin_marcas(nombre):
    return re.sub(r"[®™©\u200e\u200f]", "", nombre).strip()      # WhatsApp trae una marca invisible


def _parecido(nombre, buscado):
    """0 = nada que ver · 3 = igual. Compara sin acentos, mayúsculas ni marcas: «Rocket League®»."""
    nombre = normalizar(_sin_marcas(nombre))
    if nombre == buscado:
        return 3
    if nombre.startswith(buscado):
        return 2
    if f" {buscado}" in f" {nombre}":
        return 1
    return 0


def _accesos_windows():
    """Los accesos directos del menú Inicio y del Escritorio (ahí están casi todas las apps instaladas)."""
    menu = [Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
            Path(os.environ.get("PROGRAMDATA", "C:/ProgramData")) / "Microsoft/Windows/Start Menu/Programs"]
    escritorio = [*_escritorios(), Path(os.environ.get("PUBLIC", "C:/Users/Public")) / "Desktop"]
    for carpeta, donde in [(c, "*") for c in escritorio] + [(c, "**/*") for c in menu] + [(c, "*/*") for c in escritorio]:
        if carpeta.is_dir():
            for ruta in carpeta.glob(donde):
                if ruta.suffix.lower() in (ES_APP if donde == "*" else ES_APP[:2]) and not re.search(r"uninstall|desinstal", ruta.stem, re.I):
                    yield ruta


def _apps_de_la_tienda():
    """[(nombre, identificador)]: las apps de la Microsoft Store (WhatsApp, Spotify…) no tienen acceso directo: se las pide a Windows."""
    try:
        salida = subprocess.run(["powershell", "-NoProfile", "-Command",
                                 "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
                                 "Get-StartApps | ForEach-Object { $_.Name + '|' + $_.AppID }"],
                                capture_output=True, encoding="utf-8", errors="replace", timeout=8,      # un acento la rompía
                                creationflags=SIN_VENTANA).stdout
    except Exception:
        return []
    return [tuple(parte.strip() for parte in linea.rsplit("|", 1)) for linea in salida.splitlines() if "|" in linea]


def _juegos():
    """[(nombre, dirección)] de tus juegos de Steam y Epic, aunque no tengan ícono en el Escritorio. Se abren con su tienda."""
    salen = []
    steam = Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)")) / "Steam/steamapps"
    epic = Path(os.environ.get("PROGRAMDATA", "C:/ProgramData")) / "Epic/EpicGamesLauncher/Data/Manifests"
    try:
        lista = (steam / "libraryfolders.vdf").read_text(encoding="utf-8", errors="replace") if steam.is_dir() else ""
        for carpeta in {steam, *(Path(r.replace("\\\\", "\\")) / "steamapps" for r in re.findall(r'"path"\s+"([^"]+)"', lista))}:
            for ficha in carpeta.glob("appmanifest_*.acf"):
                nombre = re.search(r'"name"\s+"([^"]+)"', ficha.read_text(encoding="utf-8", errors="replace"))
                if nombre and "Redistributable" not in nombre[1]:
                    salen.append((nombre[1], f"steam://rungameid/{int(ficha.stem.rsplit('_', 1)[1])}"))
        for ficha in epic.glob("*.item"):
            datos = json.loads(ficha.read_text(encoding="utf-8"))
            partes = [datos.get(c, "") for c in ("CatalogNamespace", "CatalogItemId", "AppName")]
            if all(re.fullmatch(r"\w+", p) for p in partes):
                salen.append((datos.get("DisplayName", ""), "com.epicgames.launcher://apps/" + "%3A".join(partes) + "?action=launch&silent=true"))
    except (OSError, ValueError):
        registro.exception("Acciones: no pude leer la lista de juegos")
    return salen


def _el_mas_parecido(opciones, buscado):
    """De [(nombre, algo)], el «algo» del que más se parece a lo que dijiste."""
    puntos, mejor = max(((_parecido(nombre, buscado), algo) for nombre, algo in opciones), key=lambda o: o[0], default=(0, None))
    return mejor if puntos else None


def abrir_app(datos):
    buscado = datos["nombre"]
    if ES_WINDOWS:
        if datos.get("windows"):
            try:
                os.startfile(datos["windows"])
                return True
            except OSError:
                pass                                   # no está en el PATH: se busca en el menú Inicio
        mejor, puntos = None, 0
        for acceso in _accesos_windows():
            p = _parecido(acceso.stem, buscado)
            if p > puntos:
                mejor, puntos = acceso, p
                if p == 3:
                    break
        if mejor is not None:
            os.startfile(str(mejor))
            return True
        juego = _el_mas_parecido(_juegos(), buscado)
        if juego:
            os.startfile(juego)
            return True
        identificador = _el_mas_parecido(_apps_de_la_tienda(), buscado)
        if identificador:
            subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{identificador}"], creationflags=SIN_VENTANA)
            return True
        return False
    if ES_MAC:
        if datos.get("mac") and subprocess.run(["open", "-a", datos["mac"]], capture_output=True, timeout=10).returncode == 0:
            return True
        mejor, puntos = None, 0
        for carpeta in (Path("/Applications"), Path("/System/Applications"), Path("/System/Applications/Utilities"),
                        Path.home() / "Applications"):
            if carpeta.is_dir():
                for app in carpeta.glob("*.app"):
                    p = _parecido(app.stem, buscado)
                    if p > puntos:
                        mejor, puntos = app, p
        if mejor is not None:
            return subprocess.run(["open", str(mejor)], timeout=10).returncode == 0
    return False


def _tecla(codigo, veces=1):
    for _ in range(veces):
        ctypes.windll.user32.keybd_event(codigo, 0, 0, 0)
        ctypes.windll.user32.keybd_event(codigo, 0, 2, 0)


def _applescript(orden):
    return subprocess.run(["osascript", "-e", orden], capture_output=True, timeout=10).returncode == 0


def cambiar_volumen(cambio=None, nivel=None):
    """El volumen de toda la computadora. Windows: el control de verdad y, si falla, las teclas (cada toque = 2 %). Mac: AppleScript."""
    nivel = None if nivel is None else max(0, min(100, int(nivel)))
    if ES_MAC:
        if nivel is not None:
            return _applescript(f"set volume output volume {nivel}")
        orden = {"mas": "set volume output volume ((output volume of (get volume settings)) + 10)",
                 "menos": "set volume output volume ((output volume of (get volume settings)) - 10)",
                 "silencio": "set volume output muted true", "con_sonido": "set volume output muted false"}[cambio]
        return _applescript(orden)
    if ES_WINDOWS:
        salida = medios.salida_de_sonido()
        if salida is not None:                         # exacto y sin que salte el volumen a cero de camino
            if cambio in ("silencio", "con_sonido"):
                salida.SetMute(int(cambio == "silencio"), None)
                return True
            if nivel is None:
                nivel = round(salida.GetMasterVolumeLevelScalar() * 100) + (10 if cambio == "mas" else -10)
            salida.SetMasterVolumeLevelScalar(max(0, min(100, nivel)) / 100, None)
            if cambio == "mas" or cambio is None and nivel > 0:
                salida.SetMute(0, None)
            return True
        SUBIR, BAJAR, SILENCIO = 0xAF, 0xAE, 0xAD
        if nivel is not None:
            _tecla(BAJAR, 50)                          # hasta 0 …
            _tecla(SUBIR, round(nivel / 2))            # … y de ahí al nivel (cada toque sube 2 %)
        elif cambio in ("silencio", "con_sonido"):
            _tecla(SILENCIO)
        else:
            _tecla(SUBIR if cambio == "mas" else BAJAR, 5)
        return True
    return False


def buscar_musica(que):
    """La busca en Spotify si lo tienes; si no, en YouTube."""
    if ES_WINDOWS:
        import winreg
        try:
            winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "spotify"))
            os.startfile("spotify:search:" + urllib.parse.quote(que, safe=""))
            return True
        except OSError:
            pass
    return abrir_direccion("https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(que))


def controlar_lo_que_suena(cual, hecho, video=False):
    """Pausa, sigue, siguiente o anterior, en lo que sea que suene: Spotify, un video del navegador, una película…"""
    como_quedo = medios.controlar(cual, video)
    if como_quedo is None:                             # ningún reproductor le avisa a Windows (o es Mac): la tecla del teclado
        return tecla_musica(cual), hecho
    return como_quedo in ("bien", "ya", "nada"), {"bien": hecho, "ya": "Ya está sonando.", "nada": "No hay nada sonando."}.get(
        como_quedo, "Ese programa no me dejó hacerlo.")


def tecla_musica(cual):
    """Las teclas de música del teclado: funcionan con casi cualquier reproductor, pero «pausa» y «sigue» son la misma."""
    if ES_WINDOWS:
        _tecla({"siguiente": 0xB0, "anterior": 0xB1}.get(cual, 0xB3))
        return True
    if ES_MAC:
        orden = {"pausa": "pause", "seguir": "play", "alternar": "playpause", "siguiente": "next track", "anterior": "previous track"}[cual]
        app = _app_de_musica_mac()
        return app is not None and _applescript(f'tell application "{app}" to {orden}')
    return False


def _app_de_musica_mac():
    """La que está sonando; si ninguna suena, la que está abierta. None si no hay ninguna abierta."""
    abiertas = []
    for app in ("Spotify", "Music"):
        estado = subprocess.run(["osascript", "-e", f'if application "{app}" is running then tell application "{app}" to return player state as text'],
                                capture_output=True, text=True, timeout=10).stdout.strip().lower()
        if estado == "playing":
            return app
        if estado:
            abiertas.append(app)
    return abiertas[0] if abiertas else None


# ---------- lo nuevo de «Mi PC»: brillo, modo oscuro, ajustes y el doctor ----------
def _powershell(orden):
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", orden], capture_output=True,
                          text=True, errors="replace", timeout=20, creationflags=SIN_VENTANA)


def cambiar_brillo(nivel=None, cambio=None):
    """Solo pantallas de laptop: los monitores de escritorio se ajustan con sus propios botones."""
    if not ES_WINDOWS:
        return False, "Desde aquí no puedo cambiar el brillo en esta computadora. Usa las teclas de brillo."
    nuevo = (f"{max(0, min(100, int(nivel)))}" if nivel is not None else
             f"[math]::Max(0,[math]::Min(100,$b{'+' if cambio == 'mas' else '-'}20))")
    salida = _powershell("$b=(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness).CurrentBrightness; "
                         f"$n={nuevo}; (Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods)"
                         ".WmiSetBrightness(0,$n) | Out-Null; $n")
    if salida.returncode != 0 or not salida.stdout.strip().isdigit():
        return False, "Tu pantalla no deja cambiar el brillo desde aquí. Usa los botones del monitor."
    return True, f"Listo, el brillo quedó en {salida.stdout.strip()} %."


def poner_modo_oscuro(oscuro):
    """El modo oscuro de todo el sistema (Windows o Mac). Se deshace pidiendo el modo claro."""
    if ES_MAC:
        return _applescript('tell application "System Events" to tell appearance preferences to set dark mode to '
                            + ("true" if oscuro else "false"))
    if ES_WINDOWS:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
                            0, winreg.KEY_SET_VALUE) as llave:
            for nombre in ("AppsUseLightTheme", "SystemUsesLightTheme"):
                winreg.SetValueEx(llave, nombre, 0, winreg.REG_DWORD, 0 if oscuro else 1)
        return True
    return False


def abrir_ajustes(que):
    windows, mac = AJUSTES_DEL_SISTEMA[que]
    if ES_WINDOWS:
        os.startfile(f"ms-settings:{windows}")
        return True
    if ES_MAC:
        return subprocess.run(["open", f"x-apple.systempreferences:{mac}"], timeout=10).returncode == 0
    return False


def parecido(lo_que_dijiste, *nombres):
    """¿«discord» es Discord? ¿«edge» es MicrosoftEdgeAutoLaunch_…? Compara sin mayúsculas, acentos ni espacios."""
    dicho = normalizar(lo_que_dijiste).replace(" ", "")
    return len(dicho) >= 3 and any(dicho in normalizar(n).replace(" ", "") for n in nombres)


def programas_abiertos(*datos):
    """(proceso, su nombre) de lo que se puede cerrar; lo del sistema nunca.
    En Mac el nombre es el de su app: VS Code corre como «Electron», y si a macOS le dices un nombre que no es de una app, se queda
    preguntando dónde está. Lo que no vive en una app es de macOS."""
    import psutil
    for proceso in psutil.process_iter(["name", *datos] + ["exe"] * ES_MAC):
        nombre = (proceso.info["name"] or "").strip()
        if ES_MAC:
            app, es_app, _ = (proceso.info["exe"] or "").partition(".app/")
            nombre = Path(app).name if es_app and "/System/Library/" not in app else ""
        if nombre and nombre.lower() not in SISTEMA:
            yield proceso, nombre


def procesos_de(nombre):
    """Los procesos abiertos de un programa por su nombre («cierra discord»)."""
    procesos = set()
    dicho, (_, archivo, app) = normalizar(nombre).replace(" ", ""), APPS.get(normalizar(nombre), ("", "", ""))           # «visual studio code» corre como Code.exe
    exactos = set()
    for _, real in programas_abiertos():
        if real.lower() == (app.lower() if ES_MAC else f"{archivo}.exe") or dicho in (normalizar(n).replace(" ", "") for n in (re.sub(r"\.exe$", "", real, flags=re.I), nombre_bonito(real))):
            exactos.add(real)
        elif len(dicho) >= 4 and any(normalizar(n).replace(" ", "").startswith(dicho) for n in (real, nombre_bonito(real))):
            procesos.add(real)
    return sorted(exactos or procesos)                                       # Call of Duty es cod.exe: que no se lleve a VS Code


LLAVE_INICIO = r"Software\Microsoft\Windows\CurrentVersion\Run"
LLAVE_APROBADOS = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
SE_PUEDEN_QUITAR = ("steam", "epic", "riot", "discord", "spotify", "onedrive", "edge", "roblox", "wallpaper", "opera",
                    "teams", "skype", "zoom", "whatsapp", "telegram", "dropbox", "googledrive", "battle.net", "ubisoft",
                    "eadesktop", "origin", "itunes", "adobe", "ccleaner", "chrome", "brave", "firefox", "notion", "slack")


def programas_de_inicio():
    """Los programas TUYOS que se abren solos al prender (Windows). Los del sistema y de los drivers no se tocan.
    Cada uno: {"clave", "nombre", "activo", "se_puede"}; se_puede = es de los que no hacen falta al arrancar."""
    if not ES_WINDOWS:
        return []
    import winreg
    lista = []
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, LLAVE_INICIO) as llave:
            i = 0
            while True:
                try:
                    clave = winreg.EnumValue(llave, i)[0]
                except OSError:
                    break
                i += 1
                if clave.lower() != "brooh":
                    nombre = nombre_bonito(re.sub(r"^Microsoft|AutoLaunch.*$| Stable$", "", clave))
                    lista.append({"clave": clave, "nombre": nombre, "activo": _en_el_inicio(clave),
                                  "se_puede": any(p in clave.lower().replace(" ", "") for p in SE_PUEDEN_QUITAR)})
    except OSError:
        pass
    return lista


def _en_el_inicio(clave):
    """Windows guarda si está activo como un número: par = se abre, impar = desactivado (como en el Administrador de tareas)."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, LLAVE_APROBADOS) as llave:
            return winreg.QueryValueEx(llave, clave)[0][0] % 2 == 0
    except (OSError, IndexError, TypeError):
        return True


def quitar_del_inicio(clave):
    """Igual que «Deshabilitar» en el Administrador de tareas: no borra nada y se puede volver a activar ahí."""
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, LLAVE_APROBADOS, 0, winreg.KEY_SET_VALUE) as llave:
        winreg.SetValueEx(llave, clave, 0, winreg.REG_BINARY, bytes([3]) + bytes(11))
    return not _en_el_inicio(clave)


def aviso_de_pc(libre, inicio, conocido):
    """Lo que Brooh vigila cada 30 minutos además de la memoria: el disco y lo que se abre solo al prender.
    libre: % libre del disco; inicio: programas_de_inicio(); conocido: las claves de la vez pasada (None = 1.ª vez).
    Devuelve (lo que dice la burbuja, la orden al tocarla) o None."""
    if libre < 10:
        return "Tu disco está casi lleno. Toca aquí y lo libero", "libera espacio del disco"
    nuevos = [p for p in inicio if p.get("activo", True) and conocido is not None and p["clave"] not in conocido]
    if nuevos:
        return f"{nuevos[0]['nombre'][:24]} ahora se abre solo al prender. Toca aquí", "revisa mi pc"
    return None


def doctor_pc():
    """¿Qué hace lenta tu PC? Mira memoria, procesador, inicio, disco y días sin reiniciar. Devuelve
    {"pc": estado_pc(), "hallazgos": [...]}, lo más grave primero. Cada hallazgo: titulo, porque, grave y
    accion (el arreglo, o None si es un consejo). Nada se hace aquí: tú tocas el botón de cada uno."""
    import psutil
    pc = estado_pc(4)
    hallazgos = []
    procesos = list(programas_abiertos())
    for p, _ in procesos:
        try:
            p.cpu_percent(None)                        # la primera medida siempre da 0: se mide dos veces
        except Exception:
            pass
    time.sleep(1)
    uso = {}
    for p, suyo in procesos:
        try:
            nombre = nombre_bonito(suyo.split(" Helper")[0])
            uso.setdefault(nombre, [0, set()])
            uso[nombre][0] += p.cpu_percent(None) / max(1, psutil.cpu_count())
            uso[nombre][1].add(suyo)
        except Exception:
            pass
    for nombre, (porcentaje, nombres) in sorted(uso.items(), key=lambda x: -x[1][0])[:2]:
        if porcentaje >= 25:
            hallazgos.append({"grave": porcentaje >= 50, "titulo": f"{nombre} usa el {round(porcentaje)} % del procesador",
                              "porque": "Mientras trabaja así, todo lo demás va más lento. Si no lo estás usando, ciérralo.",
                              "accion": Accion("cerrar", f"Cerrar {nombre}", f"Listo, le pedí a {nombre} que se cerrara.",
                                               {"procesos": sorted(nombres)}, permiso=True)})
    if pc["ram_pct"] >= 75:
        for programa in [p for p in pc["programas"] if p["bytes"] >= 400 * 1024 ** 2][:3]:
            if any(programa["nombre"] in h["titulo"] for h in hallazgos):
                continue
            hallazgos.append({"grave": pc["ram_pct"] >= 85,
                              "titulo": f"{programa['nombre']} usa {texto_tamano(programa['bytes'])} de memoria",
                              "porque": f"La memoria está al {round(pc['ram_pct'])} %. Cerrarlo la libera; si tiene algo "
                                        "sin guardar, él te pregunta.",
                              "accion": Accion("cerrar", f"Cerrar {programa['nombre']}",
                                               f"Listo, le pedí a {programa['nombre']} que se cerrara.",
                                               {"procesos": programa["procesos"]}, permiso=True)})
    for programa in [p for p in programas_de_inicio() if p["activo"] and p["se_puede"]][:5]:
        hallazgos.append({"grave": False, "titulo": f"{programa['nombre']} se abre solo al prender",
                          "porque": "Hace que tu PC tarde más en arrancar. Lo puedes abrir tú cuando lo uses.",
                          "accion": Accion("inicio", f"Quitar {programa['nombre']} del inicio",
                                           f"Listo, {programa['nombre']} ya no se abrirá solo.",
                                           {"clave": programa["clave"]}, permiso=True)})
    libre = pc["disco_libre"] / max(1, pc["disco_total"])
    if libre < 0.15:
        hallazgos.append({"grave": libre < 0.08, "titulo": f"Al disco le quedan {texto_tamano(pc['disco_libre'])} libres",
                          "porque": "Con el disco casi lleno, todo va más lento. Libera temporales y la papelera.",
                          "accion": Accion("limpieza", "Ver qué se puede liberar", "Esto es lo que se puede liberar.")})
    dias = int((time.time() - psutil.boot_time()) / 86400)
    if dias >= 7:
        hallazgos.append({"grave": False, "titulo": f"Tu PC lleva {dias} días sin reiniciarse",
                          "porque": "Reiniciar limpia la memoria y termina las actualizaciones. Guarda tu trabajo y "
                                    "reinicia cuando puedas.", "accion": None})
    hallazgos.sort(key=lambda h: not h["grave"])
    return {"pc": pc, "hallazgos": hallazgos}


def bloquear_pc():
    if ES_WINDOWS:
        return bool(ctypes.windll.user32.LockWorkStation())
    if ES_MAC:
        try:                                           # lo mismo que Control + Cmd + Q. Apagar la pantalla solo bloquea si así lo tienes en Ajustes
            if ctypes.CDLL("/System/Library/PrivateFrameworks/login.framework/Versions/Current/login").SACLockScreenImmediate() == 0:
                return True
        except (OSError, AttributeError) as error:
            registro.info("Mac: no pude bloquear directo (%s); apago la pantalla", type(error).__name__)
        return subprocess.run(["pmset", "displaysleepnow"], timeout=10).returncode == 0
    return False


# ======================================================================
#  3. TU PC POR DENTRO (memoria, disco y programas)
# ======================================================================
SISTEMA = {"system", "registry", "memory compression", "memcompression", "msedgewebview2.exe", "system idle process", "secure system", "vmmem", "csrss.exe",
           "smss.exe", "wininit.exe", "services.exe", "lsass.exe", "svchost.exe", "dwm.exe", "fontdrvhost.exe",
           "kernel_task", "launchd", "windowserver", "winlogon.exe", "lsaiso.exe", "msmpeng.exe", "searchindexer.exe",
           "audiodg.exe", "spoolsv.exe", "explorer.exe", "finder", "ollama.exe", "ollama", "ollama app.exe",
           "ollama_llama_server.exe", "ollama_llama_server", "python.exe", "pythonw.exe", "brooh.exe", "brooh", "python"}


def nombre_bonito(proceso):
    nombre = re.sub(r"\.exe$|^microsoft ", "", proceso, flags=re.I)
    conocidos = {"chrome": "Chrome", "msedge": "Edge", "firefox": "Firefox", "spotify": "Spotify", "discord": "Discord",
                 "code": "VS Code", "teams": "Teams", "ms-teams": "Teams", "winword": "Word", "excel": "Excel",
                 "powerpnt": "PowerPoint", "steam": "Steam", "steamwebhelper": "Steam", "whatsapp": "WhatsApp",
                 "obs64": "OBS", "zoom": "Zoom", "slack": "Slack", "notion": "Notion", "opera": "Opera", "brave": "Brave",
                 "google chrome helper": "Chrome", "google chrome": "Chrome", "safari": "Safari", "visual studio code": "VS Code", "zoom.us": "Zoom",
                 "msedgewebview2": "Apps web (WebView2)", "wallpaperengine": "Wallpaper Engine",
                 "epicgameslauncher": "Epic Games", "riotclient": "Riot Client", "onedrive": "OneDrive",
                 "robloxplayerbeta": "Roblox", "edge": "Edge", "notepad": "Bloc de notas", "calculatorapp": "Calculadora"}
    return conocidos.get(nombre.lower(), nombre[:1].upper() + nombre[1:])


def estado_pc(cuantos=6):
    """RAM, disco y los programas que más memoria usan (sumando todas sus ventanas/procesos)."""
    import psutil
    ram = psutil.virtual_memory()
    disco = psutil.disk_usage(str(Path.home() if ES_MAC else Path.home().anchor or "/"))      # en Mac, «/» es solo el sistema
    grupos = {}
    for proceso, nombre in programas_abiertos("memory_info"):
        memoria = proceso.info["memory_info"].rss if proceso.info["memory_info"] else 0
        clave = nombre_bonito(nombre.split(" Helper")[0])
        grupo = grupos.setdefault(clave, {"nombre": clave, "bytes": 0, "procesos": set()})
        grupo["bytes"] += memoria
        grupo["procesos"].add(nombre)
    programas = sorted(grupos.values(), key=lambda g: g["bytes"], reverse=True)[:cuantos]
    for programa in programas:
        programa["procesos"] = sorted(programa["procesos"])
    return {"ram_total": ram.total, "ram_usada": ram.total - ram.available, "ram_pct": ram.percent,
            "disco_total": disco.total, "disco_libre": disco.free, "disco_pct": disco.percent, "programas": programas}


def como_va_tu_pc():
    """Lo que de verdad pasa en tu PC, para que el cerebro no invente. Tarda más de un segundo: fuera del hilo de la ventana."""
    pc = estado_pc(4)
    usan = ", ".join(f"{p['nombre']} {texto_tamano(p['bytes'])}" for p in pc["programas"])
    return (f"[Datos de este momento, los únicos que tienes de esta computadora: la memoria va al {round(pc['ram_pct'])} %; lo que más usa es {usan}. "
            "No ves pestañas ni ventanas. No has cerrado ni revisado nada: un programa se cierra solo si la persona te lo pide.]")


Ventana = namedtuple("Ventana", "id titulo programa clase minimizada", defaults=(False,))
DE_WINDOWS = {"calculadora": "calculatorapp.exe", "configuracion": "systemsettings.exe", "ajustes del sistema": "systemsettings.exe", "fotos": "photos.exe", "reloj": "time.exe",
              "alarmas": "time.exe", "camara": "windowscamera.exe", "tienda": "winstore.app.exe", "terminal": "windowsterminal.exe", "consola": "windowsterminal.exe"}
SEGUNDOS_PARA_CERRARSE = 4                    # Word tarda un poco; si sigue ahí, es que te está preguntando algo


@functools.lru_cache(maxsize=1)
def _user32():
    from ctypes import wintypes
    u, v = ctypes.WinDLL("user32", use_last_error=True), wintypes.HWND
    for funcion, recibe in ((u.IsWindow, [v]), (u.IsWindowVisible, [v]), (u.IsIconic, [v]), (u.GetWindowTextLengthW, [v]), (u.GetWindowTextW, [v, wintypes.LPWSTR, ctypes.c_int]),
                            (u.GetClassNameW, [v, wintypes.LPWSTR, ctypes.c_int]), (u.GetWindowThreadProcessId, [v, ctypes.POINTER(wintypes.DWORD)]), (u.GetWindowLongW, [v, ctypes.c_int]),
                            (u.FindWindowExW, [v, v, wintypes.LPCWSTR, wintypes.LPCWSTR]), (u.PostMessageW, [v, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]),
                            (u.SendMessageTimeoutW, [v, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM, wintypes.UINT, wintypes.UINT, ctypes.c_void_p])):
        funcion.argtypes = recibe
    u.FindWindowExW.restype = v
    return u


def _titulo(ventana):
    largo = _user32().GetWindowTextLengthW(ventana)
    texto = ctypes.create_unicode_buffer(largo + 1)
    _user32().GetWindowTextW(ventana, texto, largo + 1)
    return texto.value


def _sigue_ahi(ventana):
    """¿Se ve todavía? Una app de Windows cerrada deja a veces su ventana, pero escondida."""
    escondida = ctypes.c_int()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(ctypes.c_void_p(ventana), 14, ctypes.byref(escondida), 4)
    return bool(_user32().IsWindow(ventana) and _user32().IsWindowVisible(ventana)) and not escondida.value


def ventanas_abiertas():
    """Las ventanas de tus programas, de la de adelante a la de atrás. Nunca las de Brooh, el escritorio ni la barra de tareas."""
    import psutil
    from ctypes import wintypes
    u, manijas = _user32(), []
    cada_una = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(lambda v, _: manijas.append(v) or True)
    u.EnumWindows(cada_una, 0)
    abiertas = []
    for v in manijas:
        if not _sigue_ahi(v) or not (titulo := _titulo(v)) or u.GetWindowLongW(v, -20) & 0x80:      # 0x80 = ventanita flotante, no un programa
            continue
        clase, pid, duena = ctypes.create_unicode_buffer(80), wintypes.DWORD(), v
        u.GetClassNameW(v, clase, 80)
        if clase.value == "ApplicationFrameWindow":                                # las apps de Windows viven dentro de un marco que no es suyo
            duena = u.FindWindowExW(v, None, "Windows.UI.Core.CoreWindow", None) or v
        u.GetWindowThreadProcessId(duena, ctypes.byref(pid))
        try:
            programa = psutil.Process(pid.value).name().lower()
        except psutil.Error:
            continue
        if pid.value != os.getpid() and clase.value != "Windows.UI.Core.CoreWindow" and (programa not in SISTEMA or clase.value == "CabinetWClass"):
            abiertas.append(Ventana(v, titulo, programa, clase.value, bool(u.IsIconic(v))))
    return abiertas


def _pedir_cierre(ventanas):
    """Les pide que se cierren, como si tocaras su X. Nunca a la fuerza: si hay algo sin guardar, te lo pregunta cada una."""
    u, protegida = _user32(), False
    for v in ventanas:
        protegida |= not u.PostMessageW(v.id, 0x0010, 0, 0) and ctypes.get_last_error() == 5       # 0x0010 = WM_CLOSE; 5 = no te dejan
    fin = time.monotonic() + (0 if protegida else SEGUNDOS_PARA_CERRARSE)
    while (quedan := any(_sigue_ahi(v.id) for v in ventanas)) and time.monotonic() < fin:
        time.sleep(0.08)
    return "protegida" if protegida else "pregunta" if quedan else "cerradas"


def _cerrar_pestana(ventana):
    """Solo la pestaña que se ve, sin traer el navegador al frente ni tocar tu teclado: es la tecla «cerrar» de algunos teclados."""
    _user32().SendMessageTimeoutW(ventana.id, 0x0319, ventana.id, 31 << 16, 2, 2000, ctypes.byref(ctypes.c_size_t()))      # 0x0319 = WM_APPCOMMAND, 31 = cerrar
    fin = time.monotonic() + 2
    while time.monotonic() < fin:
        if not _sigue_ahi(ventana.id) or _titulo(ventana.id) != ventana.titulo:
            return True
        time.sleep(0.08)
    return False


def _es_la_pagina(titulo, que):
    """¿Ese título es DE la página («Gatos - YouTube - Brave») o solo la nombra («Cómo usar YouTube en clase - Brave»)?"""
    from enfoque import nombra_sitio, titulo_fijo
    partes = [normalizar(p) for p in re.split(r"\s+[-—–|·•/]\s+", titulo_fijo(titulo))]
    nombres = {que, normalizar(SITIOS[que][0])}
    return any(p in nombres for p in partes) or (len(partes) > 1 and len(partes[-2].split()) <= 4 and any(nombra_sitio(partes[-2], n) for n in nombres))


def _es_suya(ventana, que, procesos):
    if ventana.programa in procesos or ventana.programa == DE_WINDOWS.get(que) or normalizar(ventana.titulo) == que:
        return True
    if ventana.clase == "CabinetWClass":                        # «cierra el explorador», «cierra la carpeta descargas»
        return que in ("explorador", "archivos", "finder", "explorador de archivos") or normalizar(ventana.titulo).startswith(que)
    return False


def cerrar(datos, nombre):
    """Cierra lo que pediste. Devuelve None si se cerró de verdad, o qué pasó."""
    from enfoque import NAVEGADORES
    que, frente = normalizar(datos.get("nombre", "")), datos.get("frente")
    if ES_MAC:
        return _cerrar_en_mac(que, frente, datos.get("procesos"), nombre)
    ventanas = ventanas_abiertas()
    navegadores = [v for v in ventanas if v.programa in NAVEGADORES]
    if frente:
        suyas = [v for v in (navegadores if frente == "pestaña" else ventanas) if not v.minimizada][:1]
        if not suyas:
            return "No veo nada abierto al frente."
        if suyas[0].programa == DE_WINDOWS["terminal"]:
            return "Al frente hay una terminal y puede estar trabajando. Ciérrala con su X."
    else:
        procesos = [p.lower() for p in datos.get("procesos") or ([v.programa for v in navegadores[:1]] if que == "navegador" else procesos_de(que))]
        suyas = [v for v in ventanas if _es_suya(v, que, procesos)]
    pestana = suyas[0] if frente == "pestaña" else None
    if not suyas and que in SITIOS:
        pestana = next((v for v in navegadores if _es_la_pagina(v.titulo, que)), None)
    if pestana is not None:
        return None if _cerrar_pestana(pestana) else "No pude cerrar esa pestaña. Ciérrala con Ctrl + W."
    if suyas:
        return {"cerradas": None, "protegida": f"No pude cerrar {nombre}. Windows lo protege: ciérralo con su X.",
                "pregunta": f"Quise cerrar {nombre}, pero sigue ahí. Quizá tiene algo sin guardar."}[_pedir_cierre(suyas)]
    if procesos:                                                # sin ventana: vive junto al reloj
        return None if _cerrar_procesos(procesos) else f"{nombre[:1].upper()}{nombre[1:]} sigue trabajando junto al reloj. Ahí lo puedes cerrar del todo."
    if que in SITIOS and que != "navegador" and navegadores:
        return f"No veo {nombre} al frente. Pon esa pestaña adelante y dímelo otra vez."
    return f"No veo {nombre} entre lo que tienes abierto."


def _cerrar_en_mac(que, frente, procesos, nombre):
    from enfoque import NAVEGADORES_MAC, ventana_adelante_mac
    app, titulo, _ = ventana_adelante_mac(detras=True, espera=3)       # al hablar con Brooh, lo de adelante es Brooh: vale lo de atrás
    tipo = NAVEGADORES_MAC.get(str(app).lower())
    if frente or (que in SITIOS and que != "navegador" and tipo and _es_la_pagina(titulo, que)):
        if app and (tipo in (None, "otro") or frente == "ventana"):       # Cmd + W: pide el permiso de Accesibilidad
            bien = _applescript(f'tell application "{aps(app)}" to activate\ndelay 0.3\n'
                                'tell application "System Events" to keystroke "w" using command down')
        else:
            bien = bool(app) and _applescript(f'tell application "{aps(app)}" to close {"active" if tipo == "chrome" else "current"} tab of front window')
        return None if bien else "No pude cerrarlo. Ciérralo con Cmd + W."
    if que == "navegador":
        procesos = [app] if tipo else [p for n in NAVEGADORES_MAC for p in procesos_de(n)][:1]
    procesos = procesos or procesos_de(que)
    if not procesos:
        return f"No veo {nombre} entre lo que tienes abierto."
    return None if _cerrar_procesos(procesos) else f"No pude cerrar {nombre}. Ciérralo con Cmd + Q."


def cerrar_programa(procesos):
    """El botón «Cerrar» del panel de memoria. True si de verdad se cerró."""
    if ES_WINDOWS:
        suyos = {p.lower() for p in procesos}
        if suyas := [v for v in ventanas_abiertas() if v.programa in suyos]:
            return _pedir_cierre(suyas) == "cerradas"
    return _cerrar_procesos(procesos)


def _cerrar_procesos(procesos):
    """Sin ventanas a la vista: se lo pide Windows o macOS al programa. Tampoco es a la fuerza."""
    cerrados = 0
    for proceso in procesos:
        try:
            if ES_WINDOWS:
                cerrados += subprocess.run(["taskkill", "/IM", proceso], capture_output=True, timeout=10,
                                           creationflags=SIN_VENTANA).returncode == 0
            elif ES_MAC:
                cerrados += _applescript(f'tell application "{aps(proceso)}" to quit')
        except Exception:
            registro.exception("Cerrar %s", proceso)
    if ES_WINDOWS and cerrados:                             # Windows dice que sí aunque el programa no haga caso
        import psutil
        fin, suyos = time.monotonic() + 2, {p.lower() for p in procesos}
        while (viven := any((p.info["name"] or "").lower() in suyos for p in psutil.process_iter(["name"]))) and time.monotonic() < fin:
            time.sleep(0.2)
        return not viven
    return cerrados > 0


def texto_tamano(n):
    if n is None:
        return "—"
    for unidad, tamano in (("GB", 1024 ** 3), ("MB", 1024 ** 2), ("KB", 1024)):
        if n >= tamano:
            return f"{n / tamano:.1f} {unidad}".replace(".0 ", " ")
    return f"{n} B"


# ======================================================================
#  4. LIMPIEZA (se mide primero; se borra solo si tú tocas el botón)
# ======================================================================
UN_DIA = 24 * 3600
CARPETA_BROOH = Path.home() / ".brooh"


def _archivos_viejos(carpeta, edad=UN_DIA, tope=150_000):
    """Archivos de 'carpeta' que nadie tocó en más de 'edad' segundos (los nuevos pueden estar en uso)."""
    limite = time.time() - edad
    vistos = 0
    for raiz, carpetas, archivos in os.walk(carpeta, onerror=lambda e: None):
        for archivo in archivos:
            vistos += 1
            if vistos > tope:
                return
            ruta = os.path.join(raiz, archivo)
            try:
                datos = os.lstat(ruta)
                if datos.st_mtime < limite:
                    yield ruta, datos.st_size
            except OSError:
                continue


def _medir(carpeta, edad=UN_DIA):
    total = cuantos = 0
    for _, tamano in _archivos_viejos(carpeta, edad):
        total += tamano
        cuantos += 1
    return total, cuantos


class _InfoPapelera(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("i64Size", ctypes.c_int64), ("i64NumItems", ctypes.c_int64)]


def medir_papelera():
    if ES_WINDOWS:
        info = _InfoPapelera()
        info.cbSize = ctypes.sizeof(info)
        if ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info)) == 0:
            return info.i64Size, info.i64NumItems
        return None, 0
    if ES_MAC:
        try:
            os.listdir(Path.home() / ".Trash")         # macOS no deja verla sin permiso, y _medir lo tomaría por una papelera vacía
        except OSError:
            return None, 0
        return _medir(Path.home() / ".Trash", edad=0)
    return None, 0


def archivos_de_brooh():
    """Lo que Brooh puede borrar de sí mismo: registros viejos y audios de voz que ya se dijeron."""
    rutas = list(CARPETA_BROOH.glob("brooh.log.*")) + list((CARPETA_BROOH / "voz" / "audios").glob("*.wav"))
    return [r for r in rutas if r.is_file()]


def medir_limpieza():
    temporales = _medir(tempfile.gettempdir())
    brooh = archivos_de_brooh()
    return {"temporales": temporales, "papelera": medir_papelera(),
            "brooh": (sum(r.stat().st_size for r in brooh), len(brooh))}


def borrar_temporales():
    """Borra de la carpeta temporal lo que tenga más de un día. Lo que esté en uso se salta (no pasa nada)."""
    liberado = 0
    carpeta = tempfile.gettempdir()
    for ruta, tamano in list(_archivos_viejos(carpeta)):
        try:
            os.remove(ruta)
            liberado += tamano
        except OSError:
            continue
    for raiz, carpetas, archivos in os.walk(carpeta, topdown=False, onerror=lambda e: None):
        if raiz != carpeta and not carpetas and not archivos:
            try:
                os.rmdir(raiz)                         # carpetas que quedaron vacías
            except OSError:
                pass
    return liberado


def vaciar_papelera():
    if ES_WINDOWS:
        SIN_PREGUNTAR, SIN_BARRA, SIN_SONIDO = 0x1, 0x2, 0x4
        resultado = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, SIN_PREGUNTAR | SIN_BARRA | SIN_SONIDO)
        return resultado in (0, -2147418113)           # 0 = listo · E_UNEXPECTED = ya estaba vacía
    if ES_MAC:
        return _applescript('tell application "Finder" to empty trash')
    return False


def borrar_archivos_de_brooh():
    liberado = 0
    for ruta in archivos_de_brooh():
        try:
            liberado += ruta.stat().st_size
            ruta.unlink()
        except OSError:
            continue
    return liberado
