"""Brooh IA — cosas que Brooh hace en tu computadora.

Partes:
   1. Entender la orden     «ábreme YouTube» -> una Accion (sin IA: es instantáneo y funciona sin cerebro)
   2. Hacerla               webs, apps, carpetas, volumen, música, bloquear la PC
   3. Tu PC por dentro      memoria (RAM), disco y qué programas usan más memoria
   4. Limpieza              temporales, papelera y archivos viejos de Brooh (siempre con tu permiso)

Regla de seguridad: lo que solo ABRE o CAMBIA EL VOLUMEN se hace al instante. Lo que BORRA o CIERRA algo
devuelve permiso=True y la ventana pregunta antes con un botón.
"""
import ctypes
import logging
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.parse
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path

registro = logging.getLogger("brooh")
ES_WINDOWS, ES_MAC = sys.platform == "win32", sys.platform == "darwin"
SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


# ======================================================================
#  1. ENTENDER LA ORDEN
# ======================================================================
from seguridad import aps, direccion_segura


@dataclass
class Accion:
    tipo: str                    # web, app, carpeta, buscar, volumen, musica, herramienta, hora, limpieza, bloquear…
    titulo: str                  # lo que verás en el botón: «Abrir YouTube»
    hecho: str                   # lo que dirá Brooh al terminar: «Listo, abrí YouTube»
    datos: dict = field(default_factory=dict)
    permiso: bool = False        # True = borra o cierra algo: hay que preguntarte antes


SITIOS = {   # nombre que dices -> (nombre bonito, dirección)
    "youtube": ("YouTube", "https://www.youtube.com"), "google": ("Google", "https://www.google.com"),
    "gmail": ("Gmail", "https://mail.google.com"), "correo de google": ("Gmail", "https://mail.google.com"),
    "outlook": ("Outlook", "https://outlook.live.com"), "hotmail": ("Outlook", "https://outlook.live.com"),
    "whatsapp": ("WhatsApp Web", "https://web.whatsapp.com"), "netflix": ("Netflix", "https://www.netflix.com"),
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
    "teams web": ("Teams", "https://teams.microsoft.com"), "office": ("Office", "https://www.office.com"),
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


def _numero(texto):
    palabras = {"cero": 0, "diez": 10, "veinte": 20, "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60,
                "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100, "una": 1, "un": 1, "uno": 1, "dos": 2,
                "tres": 3, "cinco": 5, "quince": 15, "veinticinco": 25, "media": 30}
    encontrado = re.search(r"\d+", texto)
    if encontrado:
        return int(encontrado.group())
    for palabra, valor in palabras.items():
        if re.search(rf"\b{palabra}\b", texto):
            return valor
    return None


VERBO_ABRIR = r"(abre(me|le|lo|la)?|abrir|abri|inicia(me)?|ejecuta|lanza|entra(me)? a|ve a|vamos a|ir a|llevame a|muestrame|ensename)"
VERBO_BUSCAR = r"(busca(me|r)?|googlea|investiga|encuentra(me)?)"


def entender(texto):
    """Lee lo que escribiste o dijiste y, si es una orden que Brooh sabe hacer, devuelve una Accion.
    Si no, devuelve None (y la pregunta va al cerebro de la IA)."""
    t = normalizar(texto)
    if not t or len(t) > 160:
        return None

    # --- la hora y la fecha (respuesta instantánea) ---
    if re.fullmatch(r"(que hora es|que horas son|dime la hora|la hora)", t):
        return Accion("hora", "Decir la hora", f"Son las {time.strftime('%H:%M')}.")
    if re.fullmatch(r"(que (dia|fecha) es( hoy)?|a que (dia|fecha) estamos( hoy)?|la fecha( de hoy)?|que dia es hoy)", t):
        return Accion("hora", "Decir la fecha", "Hoy es " + fecha_bonita() + ".")

    # --- música: pausa, siguiente, anterior ---
    if re.fullmatch(r"(pausa|pausa(la)?|pon pausa|deten|para) (la )?(musica|cancion|video)?|pausa|reanuda(la)?( la musica)?"
                    r"|(dale )?play|pon play|continua( la musica)?|sigue( la musica)?", t):
        return Accion("musica", "Pausar o seguir la música", "Listo.", {"tecla": "play"})
    if re.fullmatch(r"(pon |pasa a |cambia a )?(la )?(siguiente|proxima)( cancion| rola)?|salta(la)?( cancion)?|"
                    r"cambia(la| de cancion)", t):
        return Accion("musica", "Siguiente canción", "Listo, la siguiente.", {"tecla": "siguiente"})
    if re.fullmatch(r"(pon |regresa a )?(la )?(anterior|cancion anterior)|regresa(la)?( la cancion)?", t):
        return Accion("musica", "Canción anterior", "Listo, la anterior.", {"tecla": "anterior"})

    # --- volumen ---
    silencio = re.fullmatch(r"(silencio|silencia(lo)?|mute|mutea|desmutea|(pon(la|lo)? )?en silencio|"
                            r"silencia (la |el )?(pc|compu|computadora|laptop|equipo|mac))", t)
    if re.search(r"\b(volumen|sonido|bocinas|audio)\b", t) or silencio:
        nivel = _numero(t)
        if silencio or re.search(r"\b(silencia|mute|mutea|quita el sonido|sin sonido|desmutea|regresa el sonido)\b", t):
            return Accion("volumen", "Silenciar o regresar el sonido", "Listo.", {"cambio": "silencio"})
        if nivel is not None and re.search(r"\b(al|a|en|pon)\b", t):
            nivel = max(0, min(100, nivel))
            return Accion("volumen", f"Volumen al {nivel} %", f"Listo, volumen al {nivel} %.", {"nivel": nivel})
        if re.search(r"\b(sube|subele|subir|mas|aumenta|aumentar|alto|fuerte)\b", t):
            return Accion("volumen", "Subir el volumen", "Listo, más fuerte.", {"cambio": "mas"})
        if re.search(r"\b(baja|bajale|bajar|menos|disminuye|disminuir|bajito|bajo)\b", t):
            return Accion("volumen", "Bajar el volumen", "Listo, más bajito.", {"cambio": "menos"})

    # --- herramientas de Brooh ---
    if re.search(r"\bmaestro brooh\b", t) or re.fullmatch(r"(quiero )?(aprender|estudiar|practicar) ingles", t.strip()):
        return Accion("herramienta", "Maestro Brooh", "¡Vamos a jugar en inglés!", {"cual": "maestro"})
    if re.search(r"\b(captura|screenshot|recorta(r)? (la )?pantalla|recorte)\b", t) and \
            re.search(r"\b(toma|haz|hazme|saca|captura|recorta|quiero|screenshot)\b", t):
        return Accion("herramienta", "Captura de pantalla", "Recorta lo que quieras.", {"cual": "captura"})
    if re.search(r"\b(enfoque|enfocarme|concentrarme|pomodoro)\b", t) and \
            re.search(r"\b(empieza|inicia|activa|pon|modo|quiero|ayudame a|vamos a|comienza|arranca)\b", t) and \
            not re.search(r"\b(musica|cancion|video|youtube|spotify)\b", t):
        minutos = _numero(t)
        if minutos and re.search(r"\bhoras?\b", t):
            minutos *= 60
        minutos = max(5, min(240, minutos or 25))
        return Accion("herramienta", f"Modo enfoque {minutos} min", f"Listo: {minutos} minutos de enfoque. ¡Tú puedes!",
                      {"cual": "enfoque", "minutos": minutos})
    if re.search(r"\bpdf\b", t) and re.search(r"\b(abre|herramientas?|convierte|convertir|une|unir|divide|dividir|"
                                              r"rota|protege|comprime|junta)\b", t):
        return Accion("herramienta", "Herramientas PDF", "Aquí están tus herramientas PDF.", {"cual": "pdf"})

    # --- memoria y limpieza (abre el panel: ahí ves cuánto se libera y decides) ---
    if re.search(r"\b(libera|liberar|limpia|limpiar|borra|borrar|vacia|vaciar|optimiza|acelera)\b", t) and \
            re.search(r"\b(memoria|ram|cache|temporales|basura|pc|computadora|compu|espacio|disco|almacenamiento|"
                      r"papelera)\b", t):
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

    # --- buscar en internet ---
    encontrado = re.fullmatch(VERBO_BUSCAR + r"\s+(?P<que>.+?)(\s+en\s+(google|internet|la web|la red))?", t)
    if encontrado and not re.search(r"\ben (mis|mi|el|este|esta|los) (documento|archivo|texto|pdf)", t):
        que = quitar_determinantes(encontrado.group("que"))
        if que:
            return Accion("web", f"Buscar «{que}» en Google", f"Listo, busqué «{que}».",
                          {"url": "https://www.google.com/search?q=" + urllib.parse.quote_plus(que)})

    # --- abrir: webs, carpetas y apps ---
    encontrado = re.fullmatch(VERBO_ABRIR + r"\s+(.+)", t) or re.fullmatch(r"(pon(me)?)\s+(youtube|netflix|spotify)", t)
    if encontrado:
        que = quitar_determinantes(encontrado.groups()[-1])
        que = re.sub(r"^(pagina|sitio|web|app|aplicacion|programa|carpeta)( de)?\s+", "", que).strip()
        return accion_abrir(que)
    return None


def fecha_bonita():
    dias = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
             "noviembre", "diciembre"]
    hoy = time.localtime()
    return f"{dias[hoy.tm_wday]} {hoy.tm_mday} de {meses[hoy.tm_mon - 1]}"


def accion_abrir(que):
    if not que:
        return None
    if que in SITIOS:
        nombre, url = SITIOS[que]
        return Accion("web", f"Abrir {nombre}", f"Listo, abrí {nombre}.", {"url": url})
    if que in CARPETAS:
        nombre, carpeta = CARPETAS[que]
        return Accion("carpeta", f"Abrir {nombre}", f"Listo, abrí {nombre}.", {"ruta": str(Path.home() / carpeta)})
    if re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+(/\S*)?", que):              # «abre wikipedia.org»
        return Accion("web", f"Abrir {que}", f"Listo, abrí {que}.", {"url": "https://" + que})
    if que in APPS:
        nombre, windows, mac = APPS[que]
        return Accion("app", f"Abrir {nombre}", f"Listo, abrí {nombre}.", {"nombre": que, "windows": windows, "mac": mac})
    sin_espacios = que.replace(" ", "")
    for clave, (nombre, url) in SITIOS.items():                             # «abre you tube»
        if clave.replace(" ", "") == sin_espacios:
            return Accion("web", f"Abrir {nombre}", f"Listo, abrí {nombre}.", {"url": url})
    if len(que) > 40 or len(que.split()) > 5:                               # parece una frase, no una app
        return None
    return Accion("app", f"Abrir {que.title()}", f"Listo, abrí {que.title()}.", {"nombre": que})


# ======================================================================
#  2. HACERLA (todo esto corre en un hilo aparte: puede tardar un segundo)
# ======================================================================
def hacer(accion):
    """Hace la acción. Devuelve (salió_bien, mensaje). Las de tipo 'herramienta', 'limpieza' y 'hora' las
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
            return ok, accion.hecho if ok else (f"No encontré «{accion.datos['nombre']}» en tu PC. "
                                                "Si es una página, dime «busca …» y la busco en internet.")
        if accion.tipo == "volumen":
            return cambiar_volumen(**accion.datos), accion.hecho
        if accion.tipo == "musica":
            return tecla_musica(accion.datos["tecla"]), accion.hecho
        if accion.tipo == "bloquear":
            return bloquear_pc(), accion.hecho
    except Exception:
        registro.exception("Acción %s", accion.tipo)
    return False, "No pude hacerlo esta vez."


def abrir_direccion(direccion):
    if not direccion_segura(direccion) and not os.path.exists(str(direccion)):
        return False                                   # solo enlaces web o rutas que existen
    if ES_WINDOWS:
        os.startfile(direccion)                       # el programa que Windows tenga para eso (navegador, Explorador…)
        return True
    if ES_MAC:
        return subprocess.run(["open", direccion], timeout=10).returncode == 0
    return webbrowser.open(direccion)


def _parecido(nombre, buscado):
    """0 = nada que ver · 3 = igual. Compara sin acentos ni mayúsculas."""
    nombre = normalizar(nombre)
    if nombre == buscado:
        return 3
    if nombre.startswith(buscado):
        return 2
    if f" {buscado}" in f" {nombre}":
        return 1
    return 0


def _accesos_windows():
    """Los accesos directos del menú Inicio y del Escritorio (ahí están casi todas las apps instaladas)."""
    carpetas = [Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
                Path(os.environ.get("PROGRAMDATA", "C:/ProgramData")) / "Microsoft/Windows/Start Menu/Programs",
                Path.home() / "Desktop", Path(os.environ.get("PUBLIC", "C:/Users/Public")) / "Desktop"]
    for carpeta in carpetas:
        if carpeta.is_dir():
            for ruta in carpeta.rglob("*"):
                if ruta.suffix.lower() in (".lnk", ".url") and not re.search(r"uninstall|desinstal", ruta.stem, re.I):
                    yield ruta


def _apps_de_la_tienda(buscado):
    """Las apps de la Microsoft Store (WhatsApp, Spotify…) no tienen acceso directo: se las pide a Windows."""
    try:
        salida = subprocess.run(["powershell", "-NoProfile", "-Command",
                                 "Get-StartApps | ForEach-Object { $_.Name + '|' + $_.AppID }"],
                                capture_output=True, text=True, timeout=8, creationflags=SIN_VENTANA).stdout
    except Exception:
        return None
    mejor, puntos = None, 0
    for linea in salida.splitlines():
        if "|" in linea:
            nombre, identificador = linea.rsplit("|", 1)
            p = _parecido(nombre, buscado)
            if p > puntos:
                mejor, puntos = identificador.strip(), p
    return mejor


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
        identificador = _apps_de_la_tienda(buscado)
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
    """El volumen de toda la computadora. Windows: las teclas de volumen (cada toque = 2 %). Mac: AppleScript."""
    nivel = None if nivel is None else max(0, min(100, int(nivel)))
    if ES_MAC:
        if nivel is not None:
            return _applescript(f"set volume output volume {nivel}")
        orden = {"mas": "set volume output volume ((output volume of (get volume settings)) + 10)",
                 "menos": "set volume output volume ((output volume of (get volume settings)) - 10)",
                 "silencio": "set volume output muted (not (output muted of (get volume settings)))"}[cambio]
        return _applescript(orden)
    if ES_WINDOWS:
        SUBIR, BAJAR, SILENCIO = 0xAF, 0xAE, 0xAD
        if nivel is not None:
            _tecla(BAJAR, 50)                          # hasta 0 …
            _tecla(SUBIR, round(nivel / 2))            # … y de ahí al nivel (cada toque sube 2 %)
        elif cambio == "silencio":
            _tecla(SILENCIO)
        else:
            _tecla(SUBIR if cambio == "mas" else BAJAR, 5)
        return True
    return False


def tecla_musica(cual):
    """Las teclas de música del teclado: funcionan con Spotify, YouTube en el navegador, etc."""
    if ES_WINDOWS:
        _tecla({"play": 0xB3, "siguiente": 0xB0, "anterior": 0xB1}[cual])
        return True
    if ES_MAC:
        orden = {"play": "playpause", "siguiente": "next track", "anterior": "previous track"}[cual]
        for app in ("Spotify", "Music"):
            if _applescript(f'if application "{aps(app)}" is running then tell application "{aps(app)}" to {orden}'):
                return True
    return False


def bloquear_pc():
    if ES_WINDOWS:
        return bool(ctypes.windll.user32.LockWorkStation())
    if ES_MAC:
        return subprocess.run(["pmset", "displaysleepnow"], timeout=10).returncode == 0
    return False


# ======================================================================
#  3. TU PC POR DENTRO (memoria, disco y programas)
# ======================================================================
SISTEMA = {"system", "registry", "memory compression", "system idle process", "secure system", "vmmem", "csrss.exe",
           "smss.exe", "wininit.exe", "services.exe", "lsass.exe", "svchost.exe", "dwm.exe", "fontdrvhost.exe",
           "kernel_task", "launchd", "windowserver", "winlogon.exe", "lsaiso.exe", "msmpeng.exe", "searchindexer.exe",
           "audiodg.exe", "spoolsv.exe", "explorer.exe", "finder", "ollama.exe", "ollama", "ollama app.exe",
           "ollama_llama_server.exe", "ollama_llama_server", "python.exe", "pythonw.exe", "brooh.exe", "brooh", "python"}


def nombre_bonito(proceso):
    nombre = re.sub(r"\.exe$", "", proceso, flags=re.I)
    conocidos = {"chrome": "Chrome", "msedge": "Edge", "firefox": "Firefox", "spotify": "Spotify", "discord": "Discord",
                 "code": "VS Code", "teams": "Teams", "ms-teams": "Teams", "winword": "Word", "excel": "Excel",
                 "powerpnt": "PowerPoint", "steam": "Steam", "steamwebhelper": "Steam", "whatsapp": "WhatsApp",
                 "obs64": "OBS", "zoom": "Zoom", "slack": "Slack", "notion": "Notion", "opera": "Opera", "brave": "Brave",
                 "google chrome helper": "Chrome", "google chrome": "Chrome", "safari": "Safari",
                 "msedgewebview2": "Apps web (WebView2)"}
    return conocidos.get(nombre.lower(), nombre[:1].upper() + nombre[1:])


def estado_pc(cuantos=6):
    """RAM, disco y los programas que más memoria usan (sumando todas sus ventanas/procesos)."""
    import psutil
    ram = psutil.virtual_memory()
    disco = psutil.disk_usage(str(Path.home().anchor or "/"))
    grupos = {}
    for proceso in psutil.process_iter(["name", "memory_info"]):
        try:
            nombre = (proceso.info["name"] or "").strip()
            memoria = proceso.info["memory_info"].rss if proceso.info["memory_info"] else 0
        except Exception:
            continue
        if not nombre or nombre.lower() in SISTEMA:
            continue
        clave = nombre_bonito(nombre.split(" Helper")[0])
        grupo = grupos.setdefault(clave, {"nombre": clave, "bytes": 0, "procesos": set()})
        grupo["bytes"] += memoria
        grupo["procesos"].add(nombre)
    programas = sorted(grupos.values(), key=lambda g: g["bytes"], reverse=True)[:cuantos]
    for programa in programas:
        programa["procesos"] = sorted(programa["procesos"])
    return {"ram_total": ram.total, "ram_usada": ram.total - ram.available, "ram_pct": ram.percent,
            "disco_total": disco.total, "disco_libre": disco.free, "disco_pct": disco.percent, "programas": programas}


def cerrar_programa(procesos):
    """Le PIDE al programa que se cierre (como darle a la X): si tiene algo sin guardar, te pregunta él."""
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
            return _medir(Path.home() / ".Trash", edad=0)
        except Exception:
            return None, 0                             # macOS puede pedir permiso para mirar la papelera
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
