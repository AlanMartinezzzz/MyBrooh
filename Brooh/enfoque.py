"""Modo enfoque (luz por hora, sesión, distracciones) y tu progreso.
(Parte de Brooh: antes vivía en main.py; ver docs/arquitectura.md.)"""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from sistema import *
from config import *
from herramientas_pdf import *
from dibujos import *
from sonidos import *
from captura import *
import getpass
from seguridad import aps
from brooh_acciones import sacar_duracion
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema


ARCHIVO_PROGRESO = CARPETA_DATOS / "progreso.json"    # minutos de enfoque y tareas hechas por día (racha y nivel)
XP_POR_NIVEL = 300                                    # 1 minuto de enfoque = 1 punto; 1 tarea hecha = 10


ARCHIVO_ENFOQUE = CARPETA_DATOS / "enfoque.json"     # memoria del modo enfoque: temas y sesiones
MINUTOS_RAPIDOS = [25, 45, 60]                        # los 3 tiempos de un toque en la pantalla de enfoque
PASOS_MINUTOS = [5, 10, 15, 20, 25, 30, 40, 45, 50, 60, 75, 90, 105, 120, 150, 180]
MINUTOS_ENTRE_PAUSAS = 15                             # cada cuánto Brooh te cuida (respirar, agua, estirarte)
PAUSAS_CUIDADO = ["Respira hondo 3 veces conmigo", "Toma un poco de agua", "Levántate y estírate un momento"]


# La luz del modo enfoque según la hora: (clave, nombre, desde hh, mm, símbolo, color de la viñeta,
#  intensidad (0-1 en las esquinas), temperatura, acento del anillo, calidez de Brooh 0-1)
FRANJAS = [
    ("madrugada", "Madrugada", 0, 0, "", "#A8603E", 0.24, "2200 K", "#D69A78", 0.40),
    ("manana", "Mañana", 6, 0, "", "#5B9BE0", 0.50, "6000 K", "#7DB6FF", 0.00),
    ("tarde", "Tarde", 12, 0, "", "#4C9FB8", 0.44, "5000 K", "#6CC7CF", 0.05),
    ("atardecer", "Atardecer", 17, 30, "", "#E0965E", 0.40, "4000 K", "#F2AE76", 0.15),
    ("noche", "Noche", 20, 0, "", "#C47A48", 0.32, "3000 K", "#E8A97A", 0.28),
]
INTENSIDADES = [("suave", "Suave", 0.6), ("media", "Media", 1.0), ("fuerte", "Fuerte", 1.35)]


def franja(clave=None):
    """La franja de luz por su clave, o la que toca ahora según el reloj de Windows."""
    if clave:
        for f in FRANJAS:
            if f[0] == clave:
                return f
    ahora = QTime.currentTime()
    minutos = ahora.hour() * 60 + ahora.minute()
    actual = FRANJAS[0]
    for f in FRANJAS:
        if f[2] * 60 + f[3] <= minutos:
            actual = f
    return actual


class SesionEnfoque:
    """Una sesión del modo enfoque: tema, reloj, pausas del cuerpo, distracciones y la luz que se usa."""

    def __init__(self, tema, clave, minutos, luz):
        self.tema, self.clave, self.minutos = tema, clave, minutos
        self.duracion = minutos * 60
        self.fin = time.monotonic() + self.duracion
        self.pausa = None                                   # en pausa: los segundos que faltaban
        self.proxima_pausa, self.indice_pausa = MINUTOS_ENTRE_PAUSAS * 60, 0
        self.ms_mirar, self.distraido_desde, self.ultima_distraccion = 0, None, -1e9
        self.hay_completa = False
        self.aviso = None                      # la advertencia activa: {ventana, titulo, programa, sitio, hasta}
        self.permitidos = set()                # lo que dijiste que es para estudiar (el video o el título de esa página)
        self.ultimo_aviso = {}                 # sitio -> cuándo avisé (si regresas pronto, el aviso es corto)
        self.cerradas = 0                      # cuántas distracciones cerró Brooh en esta sesión
        self.luz, self.luz_anterior, self.mezcla = luz, luz, 1.0   # la luz no cambia a media sesión (solo en pausas)
        self.focos, self.foco = [], 0.0

    def restante(self):
        return self.pausa if self.pausa is not None else max(0.0, self.fin - time.monotonic())

    def hecho(self):
        return self.duracion - self.restante()

    def minutos_hechos(self):
        return int(round(self.hecho() / 60))

    def alternar_pausa(self):
        if self.pausa is None:
            self.pausa = self.restante()
        else:
            self.fin, self.pausa = time.monotonic() + self.pausa, None

    def sumar(self, minutos):
        self.duracion += minutos * 60
        if self.pausa is not None:
            self.pausa += minutos * 60
        else:
            self.fin += minutos * 60

    def texto_tiempo(self):
        segundos = int(round(self.restante()))
        horas, resto = divmod(segundos, 3600)
        return f"{horas}:{resto // 60:02d}:{resto % 60:02d}" if horas else f"{resto // 60:02d}:{resto % 60:02d}"

    def texto_proxima(self):
        falta = (self.proxima_pausa - self.hecho()) / 60
        if self.restante() - falta * 60 <= 60:
            return "Ya casi terminas"
        return f"{['Respirar', 'Agua', 'Estirarte'][self.indice_pausa % 3]} en {max(1, math.ceil(falta))} min"


ENTRETENIMIENTO = {"tiktok": "TikTok", "instagram": "Instagram", "netflix": "Netflix", "twitch": "Twitch",
                   "facebook": "Facebook", "reddit": "Reddit", "disney+": "Disney+", "prime video": "Prime Video",
                   "twitter": "X", " / x": "X", "kick.com": "Kick", "pinterest": "Pinterest",
                   "9gag": "9GAG", "crunchyroll": "Crunchyroll", "hbo max": "Max", "star+": "Star+", "snapchat": "Snapchat",
                   "roblox": "Roblox", "poki": "Poki", "friv": "Friv", "crazygames": "CrazyGames", "miniclip": "Miniclip",
                   "y8 ": "Y8", "kongregate": "Kongregate", "itch.io": "itch.io", "on steam": "Steam",
                   "welcome to steam": "Steam", "steam community": "Steam", "epic games store": "Epic Games",
                   "cuevana": "Cuevana",
                   "pelisplus": "PelisPlus", "pornhub": "Sitio para adultos", "xvideos": "Sitio para adultos",
                   "onlyfans": "OnlyFans", "kwai": "Kwai", "likee": "Likee", "• threads": "Threads",
                   "now.gg": "now.gg", "geforce now": "GeForce NOW", "xbox cloud": "Xbox Cloud", "chess.com": "Chess.com",
                   "lichess": "Lichess", "coolmath": "Coolmath Games", "kizi": "Kizi", "1v1.lol": "1v1.LOL",
                   "krunker": "Krunker", "agar.io": "Agar.io", "slither.io": "Slither.io", "geometry dash": "Geometry Dash",
                   "paper.io": "Paper.io", "diep.io": "Diep.io", "hole.io": "Hole.io", "surviv.io": "Surviv.io",
                   "wormate.io": "Wormate.io", "skribbl.io": "Skribbl.io", "gartic": "Gartic", "pelisplushd": "PelisPlus",
                   "subway surfers": "Subway Surfers", "minecraft classic": "Minecraft"}
SITIOS_DE_VIDEO = ("youtube", "vimeo", "dailymotion")       # aquí se revisa video por video (estricto)
# Lo que SIEMPRE es entretenimiento, aunque el título diga "tutorial" (ej. "tutorial de Fortnite")
PALABRAS_DE_OCIO = ("fortnite", "minecraft", "roblox", "gta", "free fire", "freefire", "valorant", "league of legends",
                    "lol", "fifa", "ea fc", "call of duty", "warzone", "rocket league", "among us", "clash royale",
                    "clash of clans", "brawl stars", "pokemon", "pokémon", "zelda", "mario", "genshin", "apex", "overwatch",
                    "counter strike", "cs2", "csgo", "dota", "pubg", "fall guys", "five nights", "fnaf", "sims",
                    "gameplay", "speedrun", "let's play", "lets play", "videojuego", "gamer", "gaming",
                    "meme", "memes", "reacción", "reaccion", "reaccionando", "reacting", "broma", "prank",
                    "funny", "chistoso", "chistosos", "gracioso", "graciosos", "humor", "comedia", "compilation",
                    "recopilación", "recopilacion", "clips", "highlights", "mejores momentos", "trailer",
                    "tráiler", "teaser", "vlog", "asmr", "challenge", "reto", "official video", "video oficial",
                    "official music", "music video", "lyric", "lyrics", "live stream", "karaoke",
                    "#shorts", "#short", "shorts", "reels", "tiktok", "episodio", "episode", "temporada", "season",
                    "película", "pelicula", "full movie", "novela", "anime", "goles", "resumen del partido",
                    "nba", "boxeo", "ufc", "wwe", "chisme", "farándula", "farandula", "drama", "storytime", "unboxing",
                    "mukbang", "top 10", "top 5", "curiosidades", "misterios", "terror", "creepypasta", "mrbeast")
# Señales claras de estudio o trabajo (sin una de estas, un video es "random" y se cierra)
PALABRAS_DE_ESTUDIO = ("tutorial", "curso", "clase", "lección", "leccion", "lecture", "course", "aprende", "learn",
                       "cómo hacer", "como hacer", "cómo usar", "como usar", "cómo resolver", "como resolver",
                       "how to", "paso a paso", "explicación", "explicacion", "explicado", "explained", "ejercicio",
                       "ejercicios", "resuelto", "resueltos", "problema resuelto", "examen", "parcial", "repaso",
                       "introducción a", "introduccion a", "fundamentos", "teoría", "teoria", "conceptos", "guía",
                       "guia", "universidad", "bachillerato", "khan academy", "crash course", "conferencia", "seminario",
                       "webinar", "masterclass", "documental educativo", "teorema", "fórmula", "formula", "demostración",
                       "demostracion", "método", "metodo", "práctica", "practica", "laboratorio", "taller", "workshop",
                       # materias y herramientas de estudiantes, ingenieros y administradores
                       "matemática", "matematica", "cálculo", "calculo", "álgebra", "algebra", "derivada", "derivadas",
                       "integral", "integrales", "límite", "limites", "ecuación", "ecuaciones", "trigonometría",
                       "geometría", "estadística", "estadistica", "probabilidad", "física", "fisica", "química",
                       "quimica", "biología", "biologia", "programación", "programacion", "python", "java ", "javascript",
                       "c++", "c#", "sql", "base de datos", "algoritmo", "estructura de datos", "redes", "electrónica",
                       "circuito", "circuitos", "termodinámica", "mecánica", "estática", "dinámica", "resistencia de materiales",
                       "autocad", "solidworks", "matlab", "excel", "word", "powerpoint", "power bi", "contabilidad",
                       "finanzas", "economía", "economia", "administración", "administracion", "marketing", "costos",
                       "presupuesto", "inglés", "ingles", "gramática", "redacción", "ensayo", "investigación", "tesis",
                       "apa", "historia de", "filosofía", "psicología", "derecho", "medicina", "anatomía")
NAVEGADORES = ("chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "opera_gx.exe", "vivaldi.exe",
               "arc.exe", "iexplore.exe",
               "google chrome", "microsoft edge", "brave browser", "vivaldi", "opera", "arc", "safari", "firefox")   # Mac
JUEGOS_PROGRAMAS = {"steam.exe": "Steam", "epicgameslauncher.exe": "Epic Games", "robloxplayerbeta.exe": "Roblox",
                    "minecraft.exe": "Minecraft", "javaw.exe": "Minecraft", "riotclientservices.exe": "Riot",
                    "leagueclient.exe": "League of Legends", "valorant.exe": "Valorant", "fortniteclient-win64-shipping.exe":
                    "Fortnite", "battle.net.exe": "Battle.net", "eadesktop.exe": "EA", "rocketleague.exe": "Rocket League",
                    "genshinimpact.exe": "Genshin Impact", "tiktok.exe": "TikTok", "instagram.exe": "Instagram",
                    "netflix.exe": "Netflix",
                    "steam": "Steam", "steam_osx": "Steam", "roblox": "Roblox", "robloxplayer": "Roblox",
                    "minecraft": "Minecraft", "league of legends": "League of Legends", "tiktok": "TikTok"}   # Mac
SEGUNDOS_ANTES_DE_AVISAR = 5          # en una distracción: Brooh espera 5 s (pudo ser un clic sin querer)
SEGUNDOS_DE_AVISO = 15                # ...avisa, y si sigues ahí 15 s más, la cierra
SEGUNDOS_DE_AVISO_REPETIDO = 6        # si regresas a lo mismo en menos de 2 min, el aviso es más corto


PALABRAS_JUEGO_WEB = ("juego", "juegos", "jugar", "game", "games", "gaming", "unblocked", "minijuegos", "play free",
                      "free online", "online game", ".io")
CARPETAS_DE_JUEGOS = ("\\steamapps\\", "\\epic games\\", "\\riot games\\", "\\roblox\\", "\\gog galaxy\\games",
                      "\\xboxgames\\", "\\ea games\\", "\\ubisoft game launcher\\games", "\\minecraft")


def es_navegador(programa):
    return programa in NAVEGADORES


def tiene_palabra(texto, palabras):
    """¿Alguna palabra está en el texto? Se buscan con espacios alrededor (así 'mario' no salta en 'mariposa')."""
    texto = " " + " ".join(re.sub(r"[|·,.:;!?¡¿()\[\]\-—_/\"']+", " ", texto.lower()).split()) + " "
    return any((" " + p.strip() + " ") in texto if not p.startswith(("#", "c+", "c#")) else p in texto for p in palabras)


def nombra_sitio(texto, sitio):
    """¿El título nombra ese sitio como palabra completa? («friv» no salta en «frivolidad»; «cuevana3» sí es Cuevana)."""
    return re.search(rf"(?<!\w){re.escape(sitio.strip())}(?![^\W\d_])", texto) is not None


def titulo_fijo(titulo):
    """El título sin lo que cambia solo: los avisos nuevos «(2) » y, en Edge, «y 3 páginas más»."""
    return re.sub(r"^\(\d+\+?\)\s*| (?:y \d+ páginas? más|and \d+ more pages?)\b", "", titulo)


def clasificar_ventana(titulo, programa=""):
    """¿Lo que tienes adelante ayuda o distrae? Modo ESTRICTO: solo vemos el TÍTULO de la ventana.
    - Redes, streaming y juegos: siempre distraen.
    - Videos (YouTube...): distraen si tienen algo de ocio; ayudan SOLO si se ve claro que son de estudio
      o trabajo; si no se sabe (algo 'random'), cuentan como distracción ('duda').
    Devuelve ('ok' | 'distrae' | 'duda', nombre del sitio, título del video)."""
    if programa in JUEGOS_PROGRAMAS:
        return "distrae", JUEGOS_PROGRAMAS[programa], ""
    if programa.startswith("juego::"):                          # un juego instalado (Steam, Epic, App Store…)
        return "distrae", programa[7:], ""
    texto = titulo.lower()
    if programa in NAVEGADORES or not programa:
        for clave, nombre in ENTRETENIMIENTO.items():
            if nombra_sitio(texto, clave):
                return "distrae", nombre, ""
    sitio = next((v for v in SITIOS_DE_VIDEO if v in texto), None)
    if sitio is None and (programa in NAVEGADORES or not programa) and titulo:   # juegos en la web
        if tiene_palabra(titulo, PALABRAS_JUEGO_WEB) and not tiene_palabra(titulo, PALABRAS_DE_ESTUDIO):
            return "distrae", "un juego en línea", ""
    if sitio is None or (programa and programa not in NAVEGADORES):
        return "ok", "", ""
    nombre = {"youtube": "YouTube", "vimeo": "Vimeo", "dailymotion": "Dailymotion"}[sitio]
    encontrado = re.search(r"^(.*?)\s[-—|]\s*(YouTube|Vimeo|Dailymotion)\b", titulo, re.IGNORECASE)
    video = encontrado.group(1).strip() if encontrado else ""
    if not video or video.lower() in ("youtube", "inicio", "home"):   # la página de inicio: puro entretenimiento
        return "distrae", nombre, ""
    if tiene_palabra(video, PALABRAS_DE_OCIO):
        return "distrae", "Shorts" if "short" in video.lower() else nombre, video
    if tiene_palabra(video, PALABRAS_DE_ESTUDIO):
        return "ok", nombre, video
    return "duda", nombre, video


def ventana_adelante():
    """(identificador, título, programa) de la ventana que estás usando."""
    if ES_MAC:
        return ventana_adelante_mac()
    if sys.platform != "win32":
        return 0, "", ""
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        ventana = user32.GetForegroundWindow()
        largo = user32.GetWindowTextLengthW(ventana)
        texto = ctypes.create_unicode_buffer(largo + 1)
        user32.GetWindowTextW(ventana, texto, largo + 1)
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(ventana, ctypes.byref(pid))
        if pid.value == os.getpid():
            return ventana, "", "brooh"
        try:
            import psutil
            proceso = psutil.Process(pid.value)
            programa = proceso.name().lower()
            ruta = (proceso.exe() or "").lower()
            if any(carpeta in ruta for carpeta in CARPETAS_DE_JUEGOS):   # Steam, Epic, Riot, Roblox, Xbox…
                programa = "juego::" + proceso.name().rsplit(".", 1)[0].capitalize()
        except Exception:
            programa = ""
        return ventana, texto.value, programa
    except Exception:
        return 0, "", ""


def cerrar_distraccion(ventana, titulo_esperado, programa):
    """Cierra SOLO la pestaña de adelante (Ctrl+W) si esa ventana sigue al frente mostrando lo mismo.
    Si es una app (no un navegador), la minimiza: nunca cierra programas ni pierde tu trabajo."""
    if ES_MAC:
        return cerrar_distraccion_mac(ventana)
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        user32 = ctypes.windll.user32
        if programa not in NAVEGADORES:
            user32.ShowWindow(ventana, 6)                       # 6 = minimizar
            return True
        if user32.GetForegroundWindow() != ventana:            # cambiaste de ventana justo ahora: no hago nada
            return False
        titulo_ahora = ventana_adelante()[1]                    # cambiaste a una pestaña buena: no la cierro
        if clasificar_ventana(titulo_ahora, programa)[0] == "ok":
            return False
        for tecla in (0x10, 0x12, 0x5B):                       # suelta Shift, Alt y Windows por si los tenías
            user32.keybd_event(tecla, 0, 2, 0)
        user32.keybd_event(0x11, 0, 0, 0)                      # Ctrl
        user32.keybd_event(0x57, 0, 0, 0)                      # W
        user32.keybd_event(0x57, 0, 2, 0)
        user32.keybd_event(0x11, 0, 2, 0)
        return True
    except Exception:
        registro.exception("No pude cerrar la distracción")
        return False


class AvisoDistraccion(QWidget):
    """La advertencia: Brooh preocupado, 'TikTok no es Cálculo', una cuenta regresiva y dos botones.
    Aparece arriba (debajo de Brooh) sin quitarte el teclado."""
    ANCHO, ALTO = 372, 78

    def __init__(self, brooh):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        siempre_visible_en_mac(self, arriba=True)
        self.setMouseTracking(True)
        self.brooh = brooh
        self.setFixedSize(self.ANCHO + 24, self.ALTO + 24)
        self.titulo, self.detalle, self.k, self.encima = "", "", 0.0, None
        self.desde, self.hasta = 0.0, 1.0
        self.fuente = QFont(FUENTE_UI, 9)
        self.fuente_negrita = QFont(FUENTE_UI, 10, QFont.DemiBold)

    def colocar(self):
        caja = self.brooh.geometry()
        self.move(caja.center().x() - self.width() // 2, caja.top() + 58)

    def mostrar(self, titulo, detalle, segundos):
        self.titulo, self.detalle = titulo, detalle
        self.desde, self.hasta = time.monotonic(), time.monotonic() + segundos
        self.colocar()
        self.show()
        self.raise_()

    def tarjeta(self):
        return QRectF(12, 8, self.ANCHO, self.ALTO)

    def botones(self):
        t = self.tarjeta()
        return {"cerrar_ya": QRectF(t.right() - 226, t.bottom() - 30, 96, 22),
                "permitir": QRectF(t.right() - 124, t.bottom() - 30, 114, 22)}

    def mouseMoveEvent(self, evento):
        self.encima = next((z for z, r in self.botones().items() if r.contains(evento.position())), None)
        self.setCursor(Qt.PointingHandCursor if self.encima else Qt.ArrowCursor)
        self.update()

    def mouseReleaseEvent(self, evento):
        zona = next((z for z, r in self.botones().items() if r.contains(evento.position())), None)
        if zona:
            self.brooh.respuesta_aviso(zona)

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        t = self.tarjeta()
        pintor.setOpacity(self.k)
        pintor.setPen(Qt.NoPen)
        for i in range(5, 0, -1):
            pintor.setBrush(QColor(0, 0, 0, 14))
            pintor.drawRoundedRect(t.adjusted(-i, -i + 3, i, i + 3), 18 + i, 18 + i)
        cuerpo = QLinearGradient(t.topLeft(), t.bottomLeft())
        cuerpo.setColorAt(0, QColor(40, 34, 32))
        cuerpo.setColorAt(1, QColor(22, 20, 22))
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(QColor(240, 150, 90, 120), 1))
        pintor.drawRoundedRect(t, 18, 18)
        falta = limitar((self.hasta - time.monotonic()) / max(0.1, self.hasta - self.desde))
        centro = QPointF(t.left() + 34, t.center().y())          # Brooh preocupado dentro de su cuenta regresiva
        pintor.setPen(QPen(QColor(255, 255, 255, 25), 3))
        pintor.setBrush(QColor(16, 15, 18))
        pintor.drawEllipse(centro, 22, 22)
        lapiz = QPen(QColor(240, 150, 90), 3)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        pintor.drawArc(QRectF(centro.x() - 22, centro.y() - 22, 44, 44), 90 * 16, int(360 * 16 * falta))
        pintar_ojos(pintor, centro + QPointF(0, 1), 7, 11, 1.0, (0, 0.3), expresion="preocupado")   # (dibuja los dos)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(QColor(244, 236, 226))
        pintor.drawText(QRectF(t.left() + 66, t.top() + 8, t.width() - 76, 20), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(self.titulo, Qt.ElideRight, int(t.width() - 76)))
        pintor.setFont(self.fuente)
        pintor.setPen(QColor(200, 186, 172))
        segundos = max(0, math.ceil(self.hasta - time.monotonic()))
        pintor.drawText(QRectF(t.left() + 66, t.top() + 27, t.width() - 76, 16), Qt.AlignLeft | Qt.AlignVCenter,
                        self.detalle.format(s=segundos))
        for zona, texto in (("cerrar_ya", "Ciérrala ya"), ("permitir", "Sí es de estudio")):
            r = self.botones()[zona]
            encima = self.encima == zona
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(0, 0, 0, 70))
            pintor.drawRoundedRect(r.translated(0, 1.2), 10, 10)
            relieve = QLinearGradient(r.topLeft(), r.bottomLeft())
            if zona == "cerrar_ya":
                relieve.setColorAt(0, QColor(250, 170, 110) if encima else QColor(240, 155, 95))
                relieve.setColorAt(1, QColor(200, 110, 60))
            else:
                relieve.setColorAt(0, QColor(255, 255, 255, 46 if encima else 30))
                relieve.setColorAt(1, QColor(255, 255, 255, 14))
            pintor.setBrush(relieve)
            pintor.drawRoundedRect(r, 10, 10)
            pintor.setPen(QColor(30, 20, 14) if zona == "cerrar_ya" else QColor(236, 228, 218))
            pintor.drawText(r, Qt.AlignCenter, texto)


VISTAS_ISLA = ["poco", "normal", "mucho"]
ANCHOS_ISLA = {"musica": (110, 196, 370), "hoy": (78, 138, 220), "rend": (58, 100, 212), "enf": (112, 176, 250)}
ALTOS_ISLA = {"musica": (38, 38, 64), "hoy": (38, 38, 62), "rend": (38, 38, 62), "enf": (38, 38, 62)}   # 38: lo mismo que
# Brooh dormido (TRAPECIO_ALTO), así quedan todas en fila. En «Mucho» son más altas
ZONA_A_ISLA = {"isla_abrir": "musica", "hoy_abrir": "hoy", "rend_abrir": "rend", "enf_abrir": "enf"}


def leer_enfoque():
    datos = leer_json(ARCHIVO_ENFOQUE, {})
    if not isinstance(datos, dict):
        datos = {}
    datos.setdefault("temas", {})
    datos.setdefault("sesiones", [])
    return datos


def entender_enfoque(texto):
    """'Estudiar matemática 1 hora' -> ('Matemática', 60). Saca la duración y el verbo del principio."""
    texto = " ".join(texto.split())
    minutos, texto = sacar_duracion(texto)
    if minutos is not None:
        minutos = int(limitar(minutos, 1, 240))
    texto = re.sub(r"\s+(por|durante|unos|unas)$", "", texto, flags=re.IGNORECASE).strip(" ,.-")
    texto = re.sub(r"^(voy a |quiero |necesito )?(estudiar|repasar|hacer|trabajar en|leer|practicar|terminar|avanzar)\s+",
                   "", texto, flags=re.IGNORECASE).strip()
    texto = re.sub(r"^(el|la|los|las|mi|mis)\s+", "", texto, flags=re.IGNORECASE).strip()
    nombre = texto[:1].upper() + texto[1:] if texto else ""
    return nombre, minutos


def clave_tema(nombre):
    """'Matemática' y 'matematica' son lo mismo."""
    import unicodedata
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", nombre.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", sin_tildes).strip("_") or "enfoque"


def texto_duracion(minutos):
    minutos = int(minutos)
    if minutos < 60:
        return f"{minutos} min"
    horas, resto = divmod(minutos, 60)
    return f"{horas} h {resto:02d}" if resto else f"{horas} {'hora' if horas == 1 else 'horas'}"


def hace_cuanto(fecha):
    if not fecha:
        return ""
    dias = QDate.fromString(fecha, "yyyy-MM-dd").daysTo(QDate.currentDate())
    return "hoy" if dias <= 0 else ("ayer" if dias == 1 else f"hace {dias} días")


def hoy_iso(dias=0):
    return QDate.currentDate().addDays(dias).toString("yyyy-MM-dd")


def calcular_racha(progreso):
    """Días seguidos (hasta hoy, o hasta ayer si hoy aún no haces nada) con enfoque o con alguna tarea hecha."""
    def activo(dia):
        return progreso.get("enfoque", {}).get(dia, 0) > 0 or progreso.get("hechas", {}).get(dia, 0) > 0
    dias, desde = 0, 0 if activo(hoy_iso()) else -1
    while activo(hoy_iso(desde - dias)):
        dias += 1
    return dias


FRASES = {                                            # lo que dice Brooh (se escoge una al azar)
    "animo": ["¿Le damos un rato a {t}?", "Un pasito hoy con {t}", "¿Y si empiezas solo 5 min de {t}?"],
    "animo_libre": ["¿Qué vas a hacer hoy?", "¿Y si empiezas solo 5 minutos?"],
    "nivel": ["¡Subiste a nivel {n}!"],
    # charla: de vez en cuando, solo para sentirse acompañado (Ajustes → Brooh habla)
    "charla": ["Aquí ando, por si me ocupas", "¿Tomaste agua hoy?", "Estira la espalda un ratito", "Me gusta este escritorio",
               "Parpadea, tus ojos lo agradecen", "Si algo se atora, aquí estoy", "Ordena una cosita y listo",
               "Respira hondo. Ya", "Vas bien, en serio", "Esa pestaña lleva ahí desde ayer, ¿verdad?",
               "Guarda tu trabajo. Yo sé por qué lo digo", "El PDF no se va a leer solo. Ya le pregunté",
               "¿Trabajo en equipo o trabajo tuyo con nombres?", "Cinco minutos y luego el celular"],
    "charla_mañana": ["¿Ya desayunaste?", "Buen día para empezar algo", "Un café y a darle", "¿Clase temprano? Mis respetos"],
    "charla_noche": ["Ya es tarde. No te desveles", "¿Último pendiente y a dormir?", "La noche está tranquila", "Mañana tú te lo vas a agradecer", "A esta hora las ideas salen raras"],
    "charla_musica": ["Buena canción esta", "Esta me hace bailar", "Súbele tantito", "Ese ritmo me gusta"],
    "hola": ["¡Hola!", "¿Qué hacemos?", "Aquí estoy", "¡Ey! ¿Qué ocupas?"],
}


def frase_de_charla(hora, musica=False):
    """Una frase para platicar: según la hora y si suena música."""
    tipos = ["charla"] + (["charla_musica"] * 2 if musica else [])
    tipos += ["charla_mañana"] if 6 <= hora < 11 else ["charla_noche"] if hora >= 23 or hora < 4 else []
    return frase(random.choice(tipos))


def frase(tipo, **datos):
    return random.choice(FRASES[tipo]).format(**datos)


TRATOS = [("señor", "Señor"), ("señora", "Señora"), ("nombre", "Nombre")]
LUGARES = [("arriba", "Arriba"), ("izquierda", "Izquierda"), ("derecha", "Derecha")]       # dónde vive Brooh
ISLAS_VISTA = [("siempre", "Siempre"), ("al_acercar", "Al acercar")]   # cuándo se ven tus islas arriba


def nombre_de_usuario():
    try:
        usuario = getpass.getuser().split(".")[0].split()[0]
    except Exception:                                  # sin nombre de usuario: saluda igual
        return ""
    return usuario.capitalize() if usuario.isalpha() and len(usuario) <= 14 else ""


def trato(config, nombre=None):
    """Cómo te llama Brooh: «señor Alan», «señora Alan» o «Alan» (lo eliges en la bienvenida y en Ajustes)."""
    nombre = nombre_de_usuario() if nombre is None else nombre
    forma = config.get("trato", "nombre")
    return f"{forma} {nombre}".strip() if forma in ("señor", "señora") else nombre


def saludo_del_momento():
    hora = QTime.currentTime().hour()
    return "¡Buenos días!" if hora < 12 else ("¡Buenas tardes!" if hora < 19 else "¡Buenas noches!")


class CampoTarea(QLineEdit):
    """La cajita para escribir. Esc = cancelar."""
    cancelar = Signal()

    def keyPressEvent(self, evento):
        if evento.key() == Qt.Key_Escape:
            self.cancelar.emit()
            return
        super().keyPressEvent(evento)


def applescript(codigo, espera=2.0):
    """Corre un AppleScript (solo Mac) y devuelve lo que contesta ('' si falla).
    La primera vez macOS pide permiso de 'Automatización' para Brooh: hay que aceptarlo."""
    if not ES_MAC:
        return ""
    try:
        return subprocess.run(["osascript", "-e", codigo], capture_output=True, text=True, timeout=espera).stdout.strip()
    except Exception:
        return ""


NAVEGADORES_MAC = {"google chrome": "chrome", "microsoft edge": "chrome", "brave browser": "chrome", "vivaldi": "chrome",
                   "opera": "chrome", "arc": "chrome", "safari": "safari", "firefox": "otro"}


_JUEGOS_MAC = {}


def es_juego_mac(app, carpeta):
    """¿Esa app de Mac es un juego? Lo dice su propia ficha (Info.plist): categoría «games»."""
    if app in _JUEGOS_MAC:
        return _JUEGOS_MAC[app]
    juego = False
    try:
        import plistlib
        with open(Path(carpeta) / "Contents" / "Info.plist", "rb") as archivo:
            ficha = plistlib.load(archivo)
        juego = "games" in str(ficha.get("LSApplicationCategoryType", "")).lower()
    except Exception:
        pass
    _JUEGOS_MAC[app] = juego or app.lower() in JUEGOS_PROGRAMAS
    return _JUEGOS_MAC[app]


def app_adelante_mac(detras=False):
    """(pid, nombre, carpeta) de la app que estás usando: al instante y sin pedir permisos.
    detras: si es Brooh, la que está justo atrás."""
    try:
        from AppKit import NSRunningApplication, NSWorkspace
        app = NSWorkspace.sharedWorkspace().frontmostApplication()
        if detras and (app is None or app.processIdentifier() == os.getpid()):
            app = NSRunningApplication.runningApplicationWithProcessIdentifier_(next((v[0] for v in ventanas_de_mac()), 0))
        if app is None:
            return 0, "", ""
        carpeta = str(app.bundleURL().path()) if app.bundleURL() is not None else ""
        return int(app.processIdentifier()), Path(carpeta).stem or str(app.localizedName() or ""), carpeta
    except Exception as error:
        registro.debug("Mac: no supe qué app está adelante (%s)", type(error).__name__)
        return 0, "", ""


def titulo_mac(pid, app):
    """El título de su pestaña o de su ventana. Puede tardar: la primera vez macOS te pregunta si das permiso."""
    tipo = NAVEGADORES_MAC.get(app.lower())
    if tipo == "chrome":
        return applescript(f'tell application "{aps(app)}" to get title of active tab of front window', 15)
    if tipo == "safari":
        return applescript('tell application "Safari" to get name of current tab of front window', 15)
    return applescript(f'tell application "System Events" to tell (first application process whose unix id is {pid}) '
                       'to get name of front window', 15)


_TITULO_MAC = {"pid": 0, "titulo": "", "cuando": -99.0, "hilo": None}       # el último que se leyó


def ventana_adelante_mac(detras=False, espera=0.0):
    """Mac: (app, título de la pestaña o ventana, app en minúsculas). El título se lee en otro hilo y aquí se da el último:
    esperarlo congelaba a Brooh. espera: cuántos segundos sí puede esperar quien pregunta una sola vez."""
    pid, app, carpeta = app_adelante_mac(detras)
    if not app:
        return 0, "", ""
    if pid == os.getpid():
        return app, "", "brooh"
    if es_juego_mac(app, carpeta):
        return app, app, "juego::" + app
    leido = _TITULO_MAC
    if leido["hilo"] is None or not leido["hilo"].is_alive():
        def leer():
            titulo = titulo_mac(pid, app)
            leido.update(pid=pid, titulo=titulo, cuando=time.monotonic())
        leido["hilo"] = threading.Thread(target=leer, daemon=True)
        leido["hilo"].start()
    leido["hilo"].join(espera)
    titulo = leido["titulo"] if leido["pid"] == pid and time.monotonic() - leido["cuando"] < 5 else ""
    return app, (f"{titulo} - {app}" if titulo else app), app.lower()


def cerrar_distraccion_mac(app):
    """Cierra la pestaña de adelante o esconde la app. En otro hilo, que lee el título justo antes: si cambiaste a algo bueno, no cierra nada."""
    def cerrar():
        pid, ahora, carpeta = app_adelante_mac()
        if ahora != app:
            return
        juego, tipo = es_juego_mac(app, carpeta), NAVEGADORES_MAC.get(app.lower())
        if not juego and clasificar_ventana(f"{titulo_mac(pid, app)} - {app}", app.lower())[0] == "ok":
            return
        if tipo == "chrome":
            applescript(f'tell application "{aps(app)}" to close active tab of front window')
        elif tipo == "safari":
            applescript('tell application "Safari" to close current tab of front window')
        elif tipo == "otro":                                     # Firefox: Cmd+W (pide permiso de Accesibilidad)
            applescript('tell application "System Events" to keystroke "w" using command down')
        else:                                                    # una app: se esconde (no se cierra)
            from AppKit import NSRunningApplication
            suya = NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
            if suya is not None:
                suya.hide()
    threading.Thread(target=cerrar, daemon=True).start()
    return True
