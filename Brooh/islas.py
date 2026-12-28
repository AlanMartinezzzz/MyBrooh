"""Sección 9: las islas (música, clima, rendimiento, modo juego).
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
from enfoque import *
from materiales import *          # cómo se pinta cada pieza en cada estilo
from herramientas_pdf import _HILOS_VIVOS
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema


# ------------------------------------------------------------------
#  9. LA ISLA DE ESTUDIO (Pomodoro + música)
# ------------------------------------------------------------------
CARPETA_ALARMAS = Path(tempfile.gettempdir()) / "brooh_alarmas"


from seguridad import aps, ps_comilla, coincide_sha256

from medios import modulos_de_medios


APPS_DE_MUSICA = {        # parte del nombre de la app en Windows -> parte del nombre de su programa (para el volumen)
    "spotify": "spotify", "zunemusic": "media.player", "applemusic": "applemusic", "itunes": "itunes",
    "amazonmusic": "amazon music", "deezer": "deezer", "tidal": "tidal", "musicbee": "musicbee",
    "aimp": "aimp", "foobar": "foobar", "winamp": "winamp", "qobuz": "qobuz",
}


def nombre_de_app(app):
    """'Spotify.exe' -> 'Spotify' (para decir "Abrir en Spotify")."""
    app = (app or "").lower()
    for clave, nombre in (("spotify", "Spotify"), ("zunemusic", "Reproductor multimedia"), ("applemusic", "Apple Music"),
                          ("itunes", "iTunes"), ("amazonmusic", "Amazon Music"), ("deezer", "Deezer"),
                          ("tidal", "Tidal"), ("musicbee", "MusicBee"), ("aimp", "AIMP"), ("foobar", "foobar2000"),
                          ("winamp", "Winamp"), ("qobuz", "Qobuz"), ("music", "Música")):
        if clave in app:
            return nombre
    return "la app de música"


def abrir_app_de_musica(app):
    """Trae al frente la app que está sonando (Spotify, Reproductor multimedia...)."""
    app = app or ""
    if ES_MAC:                                              # en Mac: "open -a Spotify" (o Música)
        try:
            subprocess.Popen(["open", "-a", "Music" if "applemusic" in app.lower() else (app or "Spotify")])
            return True
        except Exception:
            return False
    try:
        if "spotify" in app.lower():                         # Spotify entiende "spotify:" y se pone al frente
            QDesktopServices.openUrl(QUrl("spotify:"))
            return True
        if "!" in app:                                       # apps de la Tienda: "Paquete!App"
            subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + app])
            return True
        if sys.platform == "win32":                         # programa normal: buscamos su ventana y la traemos
            import ctypes
            import psutil
            user32 = ctypes.windll.user32
            ids = {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == app.lower()}
            encontrada = []

            def revisar(ventana, _):
                pid = ctypes.c_ulong()
                user32.GetWindowThreadProcessId(ventana, ctypes.byref(pid))
                if pid.value in ids and user32.IsWindowVisible(ventana) and user32.GetWindowTextLengthW(ventana):
                    encontrada.append(ventana)
                    return False
                return True
            user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(revisar), 0)
            if encontrada:
                user32.ShowWindow(encontrada[0], 9)          # 9 = restaurar si estaba minimizada
                user32.SetForegroundWindow(encontrada[0])
                return True
    except Exception as error:
        registro.info("No pude abrir la app de música %s: %s", app, error)
    return False


def es_app_de_musica(app):
    """Solo apps de música (Spotify, Reproductor multimedia...). Navegadores (YouTube, videos) no cuentan."""
    app = (app or "").lower()
    return any(clave in app for clave in APPS_DE_MUSICA)


_VOLUMEN_MAC = {"nivel": None}        # Mac: lo lee y lo pone el hilo de la música (LectorMusicaMac); la ventana solo mira y apunta aquí


class VolumenMusica:
    """El volumen SOLO de la app de música (no el de toda la computadora), con el mezclador de Windows (pycaw).
    Si pycaw no está instalado, 'disponible' es False y se usan las teclas de volumen de Windows."""

    def __init__(self):
        self.disponible = False
        self.antes_de_silenciar = {}
        if ES_MAC:                           # Mac: Spotify y Música tienen su propio volumen (AppleScript)
            self.disponible = True
            return
        if sys.platform == "win32":
            try:
                from pycaw.pycaw import AudioUtilities
                self.utilidades = AudioUtilities
                self.disponible = True
            except Exception as error:
                registro.info("Volumen por app no disponible (falta pycaw): %s", error)

    def controles(self, app):
        """Los controles de volumen de las sesiones de audio de esa app."""
        clave = next((APPS_DE_MUSICA[c] for c in APPS_DE_MUSICA if c in (app or "").lower()), None)
        if not self.disponible or clave is None:
            return []
        try:
            return [sesion.SimpleAudioVolume for sesion in self.utilidades.GetAllSessions()
                    if sesion.Process is not None and clave in sesion.Process.name().lower()]
        except Exception as error:
            registro.debug("Volumen: %s", error)
            return []

    def pico(self, app):
        """Qué tan fuerte suena la app AHORITA (0 a 1): el medidor que ves en el mezclador de Windows.
        Con esto Brooh se mueve con los golpes de la canción. None si no se puede saber."""
        if not self.disponible:
            return None
        ahora = time.monotonic()
        if ahora - getattr(self, "hora_medidores", -99) > 10:     # buscar las sesiones cuesta: cada 10 s
            self.hora_medidores, self.medidores = ahora, []
            try:
                from pycaw.pycaw import IAudioMeterInformation
                clave = next((APPS_DE_MUSICA[c] for c in APPS_DE_MUSICA if c in (app or "").lower()), None)
                for sesion in self.utilidades.GetAllSessions():
                    if clave and sesion.Process is not None and clave in sesion.Process.name().lower():
                        self.medidores.append(sesion._ctl.QueryInterface(IAudioMeterInformation))
            except Exception as error:
                registro.debug("Medidor de sonido: %s", error)
        try:
            return max((float(m.GetPeakValue()) for m in self.medidores), default=None)
        except Exception:
            self.hora_medidores = -99
            return None

    @staticmethod
    def app_mac(app):
        return "Music" if "applemusic" in (app or "").lower() else ("Spotify" if "spotify" in (app or "").lower() else None)

    def leer(self, app):
        """(volumen de 0 a 1, silenciado) o (None, False) si no se puede saber."""
        if ES_MAC:
            nivel = _VOLUMEN_MAC["nivel"]
            return nivel, nivel == 0 and app in self.antes_de_silenciar
        controles = self.controles(app)
        if not controles:
            return None, False
        try:
            return float(controles[0].GetMasterVolume()), bool(controles[0].GetMute())
        except Exception:
            return None, False

    def pedir_mac(self, app, valor):
        """Lo apunta para el hilo de la música. Al arrastrar la barra solo cuenta el último: no se hace fila."""
        if self.app_mac(app):
            _VOLUMEN_MAC["pedido"] = (self.app_mac(app), limitar(valor))
            _VOLUMEN_MAC["nivel"] = limitar(valor)

    def poner(self, app, valor):
        if ES_MAC:
            self.antes_de_silenciar.pop(app, None)
            self.pedir_mac(app, valor)
            return
        for control in self.controles(app):
            try:
                control.SetMasterVolume(float(limitar(valor)), None)
                if valor > 0:
                    control.SetMute(0, None)
            except Exception as error:
                registro.debug("No pude cambiar el volumen: %s", error)

    def silenciar(self, app, silencio):
        if ES_MAC:                           # Spotify no tiene "silencio": se baja a 0 y se recuerda el nivel
            if silencio:
                self.antes_de_silenciar[app] = self.leer(app)[0] or 0.5
            self.pedir_mac(app, 0 if silencio else self.antes_de_silenciar.pop(app, 0.5))
            return
        for control in self.controles(app):
            try:
                control.SetMute(1 if silencio else 0, None)
            except Exception as error:
                registro.debug("No pude silenciar: %s", error)

    @staticmethod
    def tecla(cual):
        """Sin pycaw: las teclas de volumen de Windows (cambian el volumen de toda la computadora)."""
        if ES_MAC:
            orden = {"menos": "set volume output volume ((output volume of (get volume settings)) - 6)",
                     "mas": "set volume output volume ((output volume of (get volume settings)) + 6)",
                     "silencio": "set volume output muted (not (output muted of (get volume settings)))"}[cual]
            applescript(orden)
            return
        try:
            import ctypes
            codigo = {"menos": 0xAE, "mas": 0xAF, "silencio": 0xAD}[cual]
            ctypes.windll.user32.keybd_event(codigo, 0, 0, 0)
            ctypes.windll.user32.keybd_event(codigo, 0, 2, 0)
        except Exception as error:
            registro.debug("Tecla de volumen: %s", error)


# ---------- Isla Hoy: el clima ----------
CLIMA_CADA_MINUTOS = 20                 # cada cuánto pregunta el clima (Open-Meteo pide no exagerar)


def tipo_de_clima(codigo, es_dia=True):
    """Código del clima (WMO, el que usan los servicios del clima) -> (dibujo, texto en español)."""
    codigo = int(codigo or 0)
    if codigo == 0:
        return ("sol" if es_dia else "luna"), "Despejado"
    if codigo in (1, 2):
        return ("sol_nube" if es_dia else "luna_nube"), "Algo nublado"
    if codigo == 3:
        return "nube", "Nublado"
    if codigo in (45, 48):
        return "niebla", "Niebla"
    if 51 <= codigo <= 57:
        return "llovizna", "Llovizna"
    if 61 <= codigo <= 67 or 80 <= codigo <= 82:
        return "lluvia", "Lluvia"
    if 71 <= codigo <= 77 or codigo in (85, 86):
        return "nieve", "Nieve"
    if codigo >= 95:
        return "tormenta", "Tormenta"
    return "nube", "Nublado"


def pintar_clima(pintor, tipo, centro, tamano, claro=False):
    """Dibuja el icono del clima con figuras (se ve nítido a cualquier tamaño, sin imágenes)."""
    s = tamano / 24                                        # todo está pensado para 24 px
    c = QPointF(centro)
    amarillo, luna = QColor(255, 196, 61), (QColor(110, 128, 200) if claro else QColor(196, 208, 255))
    nube = QColor(120, 132, 152) if claro else QColor(214, 222, 236)
    azul = QColor(80, 165, 255)
    pintor.save()
    pintor.setRenderHint(QPainter.Antialiasing)

    def sol(centro_sol, radio):
        pintor.setPen(QPen(amarillo, 1.8 * s, Qt.SolidLine, Qt.RoundCap))
        for i in range(8):
            angulo = math.radians(i * 45)
            a = centro_sol + QPointF(math.cos(angulo), math.sin(angulo)) * (radio + 2.5 * s)
            b = centro_sol + QPointF(math.cos(angulo), math.sin(angulo)) * (radio + 5 * s)
            pintor.drawLine(a, b)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(amarillo)
        pintor.drawEllipse(centro_sol, radio, radio)

    def lunita(centro_luna, radio):
        forma = QPainterPath()
        forma.addEllipse(centro_luna, radio, radio)
        mordida = QPainterPath()
        mordida.addEllipse(centro_luna + QPointF(radio * 0.55, -radio * 0.45), radio * 0.85, radio * 0.85)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(luna)
        pintor.drawPath(forma.subtracted(mordida))

    def nubecita(centro_nube, escala=1.0, color=None):
        k = s * escala
        forma = QPainterPath()
        forma.addRoundedRect(QRectF(centro_nube.x() - 9 * k, centro_nube.y() - 1 * k, 18 * k, 8 * k), 4 * k, 4 * k)
        forma.addEllipse(centro_nube + QPointF(-3.5 * k, -1 * k), 5 * k, 5 * k)
        forma.addEllipse(centro_nube + QPointF(3 * k, -2.5 * k), 6 * k, 6 * k)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color or nube)
        pintor.drawPath(forma.simplified())

    if tipo == "sol":
        sol(c, 5.5 * s)
    elif tipo == "luna":
        lunita(c, 7 * s)
    elif tipo in ("sol_nube", "luna_nube"):
        if tipo == "sol_nube":
            sol(c + QPointF(-3.5 * s, -3.5 * s), 4.5 * s)
        else:
            lunita(c + QPointF(-3.5 * s, -4 * s), 5.5 * s)
        nubecita(c + QPointF(2 * s, 3 * s), 0.85)
    elif tipo == "niebla":
        pintor.setPen(QPen(nube, 2 * s, Qt.SolidLine, Qt.RoundCap))
        for i, ancho in enumerate((16, 12, 16)):
            y = c.y() - 5 * s + i * 5 * s
            pintor.drawLine(QPointF(c.x() - ancho / 2 * s, y), QPointF(c.x() + ancho / 2 * s, y))
    else:
        nubecita(c + QPointF(0, -3 * s))
        if tipo in ("llovizna", "lluvia"):
            pintor.setPen(QPen(azul, 1.7 * s, Qt.SolidLine, Qt.RoundCap))
            gotas = 3 if tipo == "lluvia" else 2
            for i in range(gotas):
                x = c.x() + (i - (gotas - 1) / 2) * 5 * s
                pintor.drawLine(QPointF(x, c.y() + 6 * s), QPointF(x - 1.5 * s, c.y() + 10 * s))
        elif tipo == "nieve":
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(235, 242, 255) if not claro else QColor(150, 170, 200))
            for i in range(3):
                pintor.drawEllipse(QPointF(c.x() + (i - 1) * 5 * s, c.y() + 8 * s), 1.4 * s, 1.4 * s)
        elif tipo == "tormenta":
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(amarillo)
            pintor.drawPolygon(QPolygonF([c + QPointF(1 * s, 3 * s), c + QPointF(-3 * s, 9 * s), c + QPointF(0, 9 * s),
                                          c + QPointF(-1.5 * s, 13 * s), c + QPointF(4 * s, 6.5 * s), c + QPointF(1 * s, 6.5 * s),
                                          c + QPointF(3 * s, 3 * s)]))
    pintor.restore()


def ciudad_de_mi_zona():
    """La ciudad de tu zona horaria de Windows: 'America/Guatemala' -> 'Guatemala'."""
    try:
        zona = bytes(QTimeZone.systemTimeZoneId()).decode()
        return zona.split("/")[-1].replace("_", " ") or "Guatemala"
    except Exception:
        return "Guatemala"


def hora_corta(hora, doce_horas):
    """15 -> '3 PM' (o '15:00' si tu Windows usa 24 horas)."""
    if not doce_horas:
        return f"{hora}:00"
    return f"{(hora + 11) % 12 + 1} {'AM' if hora < 12 else 'PM'}"


class LectorClima(QThread):
    """Pregunta el clima a Open-Meteo (gratis y sin cuenta) cada 20 minutos. Funciona en segundo plano para
    que Brooh nunca se trabe esperando a internet."""
    listo = Signal(dict)

    def __init__(self, ciudad):
        super().__init__()
        self.ciudad = ciudad
        self.seguir = True
        self.lugar = None                  # (latitud, longitud, nombre) cuando ya encontró la ciudad

    def pedir(self, url):
        import urllib.request
        solicitud = urllib.request.Request(url, headers={"User-Agent": "Brooh/1.0"})
        with urllib.request.urlopen(solicitud, timeout=10) as respuesta:
            return json.loads(respuesta.read().decode("utf-8"))

    def consultar(self):
        from urllib.parse import quote
        if self.lugar is None:
            busqueda = self.pedir("https://geocoding-api.open-meteo.com/v1/search?count=1&language=es&name="
                                  + quote(self.ciudad))
            primero = (busqueda.get("results") or [None])[0]
            if not primero:
                return {"ok": False, "error": f"No encontré la ciudad «{self.ciudad}»"}
            self.lugar = (primero["latitude"], primero["longitude"], primero.get("name", self.ciudad))
        latitud, longitud, nombre = self.lugar
        datos = self.pedir(
            f"https://api.open-meteo.com/v1/forecast?latitude={latitud}&longitude={longitud}"
            "&current=temperature_2m,weather_code,is_day&hourly=temperature_2m,weather_code,is_day"
            "&daily=temperature_2m_max,temperature_2m_min&timezone=auto&forecast_days=2")
        actual, horas = datos["current"], datos["hourly"]
        ahora = actual["time"][:13]                                   # "2026-12-01T12"
        inicio = next((i for i, t in enumerate(horas["time"]) if t.startswith(ahora)), 0)
        siguientes = []
        for salto in (3, 6, 9):
            i = inicio + salto
            if i < len(horas["time"]):
                siguientes.append({"hora": int(horas["time"][i][11:13]), "temp": horas["temperature_2m"][i],
                                   "codigo": horas["weather_code"][i], "es_dia": bool(horas["is_day"][i])})
        return {"ok": True, "ciudad": nombre, "temp": actual["temperature_2m"], "codigo": actual["weather_code"],
                "es_dia": bool(actual["is_day"]), "max": datos["daily"]["temperature_2m_max"][0],
                "min": datos["daily"]["temperature_2m_min"][0], "horas": siguientes}

    def run(self):
        while self.seguir:
            try:
                resultado = self.consultar()
            except Exception as error:
                registro.info("Clima: no pude consultarlo (%s)", error)
                resultado = {"ok": False, "error": "Sin conexión"}
            self.listo.emit(resultado)
            if resultado.get("ok"):
                espera = CLIMA_CADA_MINUTOS * 60
            elif resultado.get("error", "").startswith("No encontré"):
                espera = 6 * 3600                     # la ciudad no existe: esperar a que la cambies
            else:
                espera = 120                          # sin internet: reintenta en 2 min
            for _ in range(espera * 10):                  # de a poquito: al apagarlo, Brooh espera a que termine
                if not self.seguir:
                    return
                self.msleep(100)


# ---------- Isla Rendimiento ----------
COLORES_RENDIMIENTO = {"cpu": QColor(79, 179, 230), "ram": QColor(230, 177, 58), "gpu": QColor(229, 83, 75),
                       "bajada": QColor(93, 202, 165), "subida": QColor(93, 202, 165), "disco": QColor(110, 150, 245)}


class LectorRendimiento(QThread):
    """Cada segundo mide CPU, RAM, disco, red (psutil) y GPU (contadores de Windows). En segundo plano."""
    datos = Signal(dict)

    def __init__(self):
        super().__init__()
        self.seguir = True

    def abrir_gpu(self):
        """El % de la tarjeta de video: Windows lo cuenta por 'motor' (3D, video...). Sumamos los motores 3D.
        AddEnglishCounter funciona aunque tu Windows esté en español."""
        try:
            import win32pdh
            consulta = win32pdh.OpenQuery()
            contador = win32pdh.AddEnglishCounter(consulta, r"\GPU Engine(*)\Utilization Percentage")
            win32pdh.CollectQueryData(consulta)
            return win32pdh, consulta, contador
        except Exception as error:
            registro.info("GPU: no hay contadores (%s)", error)
            return None

    def leer_gpu(self, gpu):
        if gpu is None:
            return None
        if gpu == "mac":                      # Mac: el chip dice cuánto usa su GPU (sin permisos especiales)
            try:
                salida = subprocess.run(["ioreg", "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator"],
                                        capture_output=True, text=True, timeout=2).stdout
                encontrado = re.search(r'"Device Utilization %"\s*=\s*(\d+)', salida)
                return float(encontrado.group(1)) if encontrado else None
            except Exception:
                return None
        win32pdh, consulta, contador = gpu
        try:
            win32pdh.CollectQueryData(consulta)
            valores = win32pdh.GetFormattedCounterArray(contador, win32pdh.PDH_FMT_DOUBLE)
            return min(100.0, sum(v for nombre, v in valores.items() if "engtype_3d" in nombre.lower()))
        except Exception:
            return None                       # a veces el primer dato no está listo; el siguiente sí

    def run(self):
        try:
            import psutil
        except ImportError:
            self.datos.emit({"ok": False, "error": "Falta psutil"})
            return
        gpu = self.abrir_gpu() if sys.platform == "win32" else ("mac" if ES_MAC else None)
        psutil.cpu_percent(None)
        red_antes, hora_antes = psutil.net_io_counters(), time.monotonic()
        disco = str(Path.home()) if ES_MAC else Path.home().anchor or "/"        # en Mac, «/» es solo el sistema: tus archivos viven en otro volumen
        while self.seguir:
            for _ in range(10):                           # un segundo, de a poquito: si no, apagarla congelaba a Brooh
                if self.seguir:
                    self.msleep(100)
            if not self.seguir:
                break
            try:
                ram = psutil.virtual_memory()
                red, hora = psutil.net_io_counters(), time.monotonic()
                segundos = max(0.2, hora - hora_antes)
                self.datos.emit({
                    "ok": True, "cpu": psutil.cpu_percent(None), "gpu": self.leer_gpu(gpu),
                    "ram_usada": ram.used / 1024 ** 3, "ram_total": ram.total / 1024 ** 3, "ram": ram.percent,
                    "disco": psutil.disk_usage(disco).percent,
                    "bajada": (red.bytes_recv - red_antes.bytes_recv) * 8 / 1e6 / segundos,   # megabits por segundo
                    "subida": (red.bytes_sent - red_antes.bytes_sent) * 8 / 1e6 / segundos})
                red_antes, hora_antes = red, hora
            except Exception as error:
                registro.debug("Rendimiento: %s", error)


# ---------- Modo juego: FPS con PresentMon ----------
CARPETA_PRESENTMON = CARPETA_DATOS / "PresentMon"
NO_SON_JUEGOS = {"explorer.exe", "brooh.exe", "python.exe", "pythonw.exe", "chrome.exe", "msedge.exe",
                 "firefox.exe", "opera.exe", "opera_gx.exe", "brave.exe", "vivaldi.exe", "applicationframehost.exe",
                 "searchhost.exe", "shellexperiencehost.exe", "startmenuexperiencehost.exe", "lockapp.exe",
                 # reproductores, presentaciones y llamadas: pantalla completa pero NO son juegos
                 "vlc.exe", "wmplayer.exe", "mpc-hc.exe", "mpc-hc64.exe", "mpv.exe", "potplayermini.exe",
                 "potplayermini64.exe", "potplayer64.exe", "video.ui.exe", "microsoft.media.player.exe", "netflix.exe",
                 "powerpnt.exe", "acrord32.exe", "acrobat.exe", "zoom.exe", "teams.exe", "ms-teams.exe",
                 "discord.exe", "spotify.exe", "obs64.exe"}


def ruta_presentmon():
    """Dónde está PresentMon: junto a Brooh (carpeta 'herramientas') o el que Brooh descargó."""
    for carpeta in (Path(__file__).resolve().parent / "herramientas", CARPETA_PRESENTMON):
        if carpeta.exists():
            for archivo in sorted(carpeta.glob("PresentMon*.exe"), reverse=True):
                return archivo
    return None


def tengo_permiso_fps():
    """Medir FPS usa el 'rastreo de eventos' de Windows: hay que ser administrador o estar en el grupo
    'Usuarios del registro de rendimiento' (S-1-5-32-559)."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        if ctypes.windll.shell32.IsUserAnAdmin():
            return True
        salida = subprocess.run(["whoami", "/groups", "/fo", "csv", "/nh"], capture_output=True, text=True, errors="replace",
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=10).stdout
        return "S-1-5-32-559" in salida
    except Exception:
        return False


def pedir_permiso_fps():
    """Una sola vez: te agrega al grupo 'Usuarios del registro de rendimiento' (Windows pide confirmar).
    Después hay que cerrar sesión y volver a entrar."""
    import ctypes
    usuario = f"{os.environ.get('USERDOMAIN', '')}\\{os.environ.get('USERNAME', '')}".strip("\\")
    comando = f"-NoProfile -WindowStyle Hidden -Command \"Add-LocalGroupMember -SID 'S-1-5-32-559' -Member '{ps_comilla(usuario)}'\""
    resultado = ctypes.windll.shell32.ShellExecuteW(None, "runas", "powershell.exe", comando, None, 0)
    return resultado > 32                     # > 32 = Windows lo aceptó (dijiste que sí)


class DescargaPresentMon(QThread):
    """Descarga PresentMon (gratis, de Intel) desde su página oficial en GitHub a ~/.brooh/PresentMon."""
    terminado = Signal(str, str)              # (ruta, error)

    def run(self):
        import urllib.request
        try:
            solicitud = urllib.request.Request("https://api.github.com/repos/GameTechDev/PresentMon/releases/latest",
                                               headers={"User-Agent": "Brooh/1.0", "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(solicitud, timeout=15) as respuesta:
                version = json.loads(respuesta.read().decode("utf-8"))
            archivo = next((a for a in version.get("assets", []) if a["name"].lower().startswith("presentmon")
                            and a["name"].lower().endswith("x64.exe")), None)
            if archivo is None:
                self.terminado.emit("", "No encontré PresentMon en la página oficial")
                return
            CARPETA_PRESENTMON.mkdir(parents=True, exist_ok=True)
            destino = CARPETA_PRESENTMON / archivo["name"]
            temporal = destino.with_suffix(".descargando")
            with urllib.request.urlopen(archivo["browser_download_url"], timeout=60) as respuesta, open(temporal, "wb") as salida:
                shutil.copyfileobj(respuesta, salida)
            huella = str(archivo.get("digest") or "").lower().removeprefix("sha256:")
            if len(huella) != 64 or not coincide_sha256(temporal, huella):
                temporal.unlink(missing_ok=True)          # no coincide con lo que GitHub publicó: no se usa
                self.terminado.emit("", "La descarga no era segura. No la usé.")
                return
            temporal.replace(destino)
            self.terminado.emit(str(destino), "")
        except Exception as error:
            self.terminado.emit("", str(error))


def ventana_en_pantalla_completa():
    """¿La ventana de adelante tapa TODO su monitor (video, juego, presentación)?
    Devuelve (id del programa, rectángulo del monitor) o None. El escritorio no cuenta."""
    if ES_MAC:
        return pantalla_completa_mac()
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        ventana = user32.GetForegroundWindow()
        if not ventana:
            return None
        clase = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(ventana, clase, 64)
        if clase.value in ("Progman", "WorkerW", "Shell_TrayWnd"):
            return None
        rect = wintypes.RECT()
        user32.GetWindowRect(ventana, ctypes.byref(rect))

        class INFO_MONITOR(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                        ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]
        info = INFO_MONITOR()
        info.cbSize = ctypes.sizeof(INFO_MONITOR)
        user32.GetMonitorInfoW(user32.MonitorFromWindow(ventana, 2), ctypes.byref(info))
        m = info.rcMonitor
        if not (rect.left <= m.left and rect.top <= m.top and rect.right >= m.right and rect.bottom >= m.bottom):
            return None
        # Una ventana maximizada normal tiene barra de título; un video, juego o presentación en pantalla completa no.
        # (Así no se confunde cuando la barra de tareas se oculta sola y lo maximizado tapa todo el monitor.)
        WS_CAPTION = 0x00C00000
        estilo = user32.GetWindowLongW(ventana, -16)            # -16 = GWL_STYLE
        if estilo & WS_CAPTION == WS_CAPTION:
            return None
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(ventana, ctypes.byref(pid))
        if pid.value == os.getpid():                    # una ventana de Brooh no cuenta
            return None
        return pid.value, QRect(m.left, m.top, m.right - m.left, m.bottom - m.top)
    except Exception:
        return None


def pantalla_completa_mac():
    """Lo mismo en Mac. Se miran todas las ventanas de la app de adelante: en pantalla completa, la barra de Safari va en otra."""
    ventanas = ventanas_de_mac()
    for pid, r in ventanas:
        if pid != ventanas[0][0]:
            continue
        for m in (p.geometry() for p in QApplication.screens()):
            if r.left() > m.left() or r.right() < m.right() or r.bottom() < m.bottom():
                continue
            if r.top() <= m.top() or r.top() - m.top() <= 40 and menus_escondidos_mac():     # con muesca, el video empieza debajo de ella
                return pid, m
    return None


def menus_escondidos_mac():
    """¿La app de adelante escondió la barra de menús? Una ventana agrandada la deja a la vista; una en pantalla completa, no."""
    try:
        from AppKit import NSApplication
        return bool(NSApplication.sharedApplication().currentSystemPresentationOptions() & (8 | 1024))    # 8 = sin barra, 1024 = pantalla completa
    except Exception:
        return False


MODOS_ISLAS_ARRIBA = [("siempre", "Siempre visibles", "Siempre se ven."),
                      ("discretas", "Discretas", "Se hacen rayitas."),
                      ("escondidas", "Escondidas", "Se ocultan.")]


def ventana_ocupa_zona(zona):
    """¿La ventana de adelante (Chrome, Word...) tiene su parte de arriba dentro de 'zona' (en la pantalla)?
    Se usa para guardar las islas y no tapar pestañas ni barras de título."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        ventana = user32.GetForegroundWindow()
        if not ventana or user32.IsIconic(ventana) or not user32.IsWindowVisible(ventana):
            return False
        clase = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(ventana, clase, 64)
        if clase.value in ("Progman", "WorkerW", "Shell_TrayWnd"):
            return False
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(ventana, ctypes.byref(pid))
        if pid.value == os.getpid():                       # las ventanas de Brooh no cuentan
            return False
        rect = wintypes.RECT()
        # El borde "real" (sin la sombra invisible que Windows 10/11 agrega alrededor de las ventanas)
        if ctypes.windll.dwmapi.DwmGetWindowAttribute(ventana, 9, ctypes.byref(rect), ctypes.sizeof(rect)) != 0:
            user32.GetWindowRect(ventana, ctypes.byref(rect))
        return QRect(rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top).intersects(zona)
    except Exception:
        return False


def juego_en_pantalla(con_pid=False):
    """¿Hay un juego en pantalla completa? Devuelve el nombre del programa (ej. 'valorant.exe') o None.
    con_pid: (nombre, número de proceso); PresentMon a veces no sabe el nombre ('<unknown>') pero el número sí.
    Juego = la ventana de adelante tapa todo el monitor y no es el escritorio, un navegador ni un reproductor."""
    if sys.platform != "win32":
        return None
    completa = ventana_en_pantalla_completa()
    if completa is None:
        return None
    try:
        import psutil
        nombre = psutil.Process(completa[0]).name()
        if nombre.lower() in NO_SON_JUEGOS:
            return None
        return (nombre, completa[0]) if con_pid else nombre
    except Exception:
        return None


def programa_adelante():
    """El nombre del programa de la ventana de adelante (para el registro), o ''."""
    try:
        import ctypes, psutil
        from ctypes import wintypes
        pid = wintypes.DWORD()
        ctypes.windll.user32.GetWindowThreadProcessId(ctypes.windll.user32.GetForegroundWindow(), ctypes.byref(pid))
        return psutil.Process(pid.value).name()
    except Exception:
        return ""


def nunca_activar(ventana):
    """Windows: que la ventana nunca se pueda activar (WS_EX_NOACTIVATE + WS_EX_TOOLWINDOW). Un juego en pantalla completa
    exclusiva se minimiza si otra ventana le quita el primer plano; así la barra de FPS no puede hacerlo."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        user32, ventana_id = ctypes.windll.user32, int(ventana.winId())
        user32.SetWindowLongW(ventana_id, -20, user32.GetWindowLongW(ventana_id, -20) | 0x08000000 | 0x00000080)
    except Exception as error:
        registro.info("Modo juego: no pude quitarle el foco a la barra: %s", error)


def subir_sin_activar(ventana):
    """Encima de todo SIN quitarle el teclado al juego (raise_() de Qt lo activaba y Brooh perdía el juego)."""
    if sys.platform != "win32":
        ventana.raise_()
        return
    import ctypes
    ctypes.windll.user32.SetWindowPos(int(ventana.winId()), -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)  # TOPMOST; NOSIZE|NOMOVE|NOACTIVATE


class LectorFPS(QThread):
    """Modo juego: cuando hay un juego en pantalla completa, corre PresentMon y cuenta sus cuadros por segundo."""
    fps = Signal(dict)

    def __init__(self):
        super().__init__()
        self.seguir = True
        self.proceso = None
        self.tiempos = {}                      # número de proceso -> [(hora, ms entre cuadros), ...]
        self.candado = threading.Lock()

    def leer_salida(self, proceso):
        """Lee lo que escribe PresentMon (una fila CSV por cada cuadro del juego)."""
        columnas = None
        for linea in proceso.stdout:
            partes = linea.strip().split(",")
            if columnas is None:
                if "ProcessID" in partes and "MsBetweenPresents" in partes:
                    columnas = (partes.index("ProcessID"), partes.index("MsBetweenPresents"))
                continue
            try:
                programa, ms = int(partes[columnas[0]]), float(partes[columnas[1]])   # por número: el nombre puede ser '<unknown>'
            except (ValueError, IndexError):
                continue
            with self.candado:
                lista = self.tiempos.setdefault(programa, [])
                lista.append((time.monotonic(), ms))
                if len(lista) > 2000:
                    del lista[:1000]

    def arrancar(self, ruta):
        if self.proceso is not None and self.proceso.poll() is None:
            return
        self.proceso = subprocess.Popen(
            [str(ruta), "--output_stdout", "--session_name", "BroohFPS", "--stop_existing_session",
             "--no_track_display", "--no_track_input", "--no_track_gpu"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        threading.Thread(target=self.leer_salida, args=(self.proceso,), daemon=True).start()

    def detener(self):
        if self.proceso is not None:
            try:
                self.proceso.terminate()
                self.proceso.wait(3)
            except Exception:
                pass
            self.proceso = None
        with self.candado:
            self.tiempos.clear()

    def run(self):
        permiso, juego, pid, sin_verlo = None, None, None, 0
        while self.seguir:
            visto = juego_en_pantalla(con_pid=True)
            if visto:
                (juego, pid), sin_verlo = visto, 0
            elif juego and sin_verlo < 6:           # 3 s de gracia: un aviso o un alt+tab no apagan PresentMon
                sin_verlo += 1
                if sin_verlo == 1:
                    registro.info("Modo juego: adelante quedó %s", programa_adelante() or "otra ventana")
            else:
                juego = None
            datos = {"juego": juego, "fps": None, "estado": "ok"}
            if juego:
                if permiso is None:
                    permiso = tengo_permiso_fps()     # abre otro programa: solo una vez por partida
                ruta = ruta_presentmon()
                if ruta is None:
                    datos["estado"] = "sin_presentmon"
                elif not permiso:
                    datos["estado"] = "sin_permiso"
                else:
                    try:
                        self.arrancar(ruta)
                    except Exception as error:
                        registro.info("PresentMon no arrancó: %s", error)
                        datos["estado"] = "error"
                    ahora = time.monotonic()
                    with self.candado:
                        recientes = [ms for hora, ms in self.tiempos.get(pid, []) if ahora - hora < 1.0]
                    if recientes:
                        datos["fps"] = 1000.0 / (sum(recientes) / len(recientes))
            else:
                self.detener()                  # sin juego, PresentMon descansa
                permiso = None
            self.fps.emit(datos)
            for _ in range(5):
                if not self.seguir:
                    break
                self.msleep(100)
        self.detener()


def nombre_de_juego(programa):
    """«RocketLeague.exe» → «Rocket League»."""
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", Path(programa).stem).replace("_", " ").strip() or programa


def pantalla_exclusiva():
    """¿Hay un juego en pantalla completa exclusiva? Ahí Windows manda la imagen del juego directo al monitor y ninguna
    ventana se ve encima. Lo dice el mismo Windows (SHQueryUserNotificationState: 3 = Direct3D en pantalla completa)."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        estado = ctypes.c_int(0)
        return ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(estado)) == 0 and estado.value == 3
    except Exception:
        return False


class Partida:
    """Lo que dejó una partida: sus FPS (sin los primeros 5 s, que son de carga) y si se jugó en pantalla completa
    exclusiva. Si sales menos de 20 s (a Discord, por ejemplo) y vuelves, sigue siendo la misma partida."""
    CARGA, VUELTA, MINIMO = 5, 20, 20                     # segundos de carga · segundos para volver · muestras para resumir

    def __init__(self, juego, ahora):
        self.juego, self.desde, self.fps, self.exclusiva, self.fin = juego, ahora, [], False, None

    def anotar(self, fps, ahora):
        if fps is not None and ahora - self.desde >= self.CARGA:
            self.fps.append(fps)

    def resumen(self):
        """«Rocket League: 142 FPS de promedio, bajó hasta 96». Lo más bajo es el 5 % peor, no un tirón suelto."""
        if len(self.fps) < self.MINIMO:
            return None
        orden = sorted(self.fps)
        return (f"{nombre_de_juego(self.juego)}: {round(sum(orden) / len(orden))} FPS de promedio, "
                f"bajó hasta {round(orden[len(orden) // 20])}")


class BarraJuego(QWidget):
    """Los FPS en la esquina mientras juegas: una línea delgada con las letras y el borde de tu apariencia. El fondo casi
    no se ve y las letras llevan orilla oscura, así se leen sobre cualquier juego. Los clics la atraviesan."""
    ALTO, AIRE, ORILLA = 24, 12, 4                     # AIRE: entre dato y dato · ORILLA: alrededor de la línea

    def __init__(self, brooh):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.brooh = brooh
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        siempre_visible_en_mac(self, arriba=True)
        nunca_activar(self)
        self.datos = {}
        self.visible = 0.0
        self.revisar_en = None                         # para el registro: ¿el juego siguió adelante al salir la barra?
        self.partida = None
        self.letras = {"fps": fuente("numero", 12, QFont.Bold), "valor": fuente("numero", 9.5, QFont.DemiBold),
                       "nombre": fuente("etiqueta", 6.5, QFont.DemiBold)}
        self.al_llegar({})
        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self.paso)
        self.reloj.start(33)

    def al_llegar(self, datos):
        """Los números nuevos (dos veces por segundo). Solo se destaca lo que va mal: pocos FPS o algo casi al tope."""
        if datos.get("juego") != self.datos.get("juego"):
            registro.info("Modo juego: %s (%s)", datos.get("juego") or "sin juego", datos.get("estado"))
        self.seguir_partida(datos.get("juego"), datos.get("fps"), time.monotonic())
        self.datos = datos
        fps, falta = datos.get("fps"), {"sin_permiso": "Falta permiso", "sin_presentmon": "Falta PresentMon"}
        color = COLOR_TEXTO if fps is None else COLOR_VERDE if fps >= 60 else QColor(240, 190, 70) if fps >= 30 else COLOR_ROJO
        self.partes = [("fps", "—" if fps is None else f"{round(fps)}", falta.get(datos.get("estado"), "FPS"), color)]
        rendimiento = self.brooh.rendimiento if self.brooh is not None else {}
        for clave in ("cpu", "gpu", "ram"):
            valor = rendimiento.get(clave)
            self.partes.append(("valor", "—" if valor is None else f"{round(valor)}%", clave.upper(),
                                COLOR_ROJO if (valor or 0) >= 90 else COLOR_TEXTO))
        ancho = sum(sum(self.anchos(*parte[:3])) for parte in self.partes) + self.AIRE * (len(self.partes) + 1)
        self.setFixedSize(math.ceil(ancho) + 2 * self.ORILLA, self.ALTO + 2 * self.ORILLA)
        self.colocar()
        self.update()

    def seguir_partida(self, juego, fps, ahora):
        """Junta los FPS de la partida. Al salir del juego espera un poco por si regresas; si abres otro, cierra la de antes."""
        p = self.partida
        if p is not None and juego and juego != p.juego:
            self.terminar_partida()
            p = None
        if juego and p is None:
            p = self.partida = Partida(juego, ahora)
        if p is None:
            return
        if juego:
            p.fin = None
            p.anotar(fps, ahora)
        elif p.fin is None:
            p.fin = ahora + Partida.VUELTA

    def terminar_partida(self):
        """Al dejar el juego: el resumen y, si jugabas en pantalla completa exclusiva, por qué no veías la barra
        (una sola vez por juego)."""
        p, self.partida = self.partida, None
        if p is None or self.brooh is None:
            return
        resumen = p.resumen()
        registro.info("Modo juego: partida terminada (%s, exclusiva: %s)", resumen or "sin datos", p.exclusiva)
        avisados = self.brooh.config.setdefault("fps_avisados", [])
        aviso = p.exclusiva and p.juego not in avisados
        if aviso:
            avisados.append(p.juego)
            guardar_config(self.brooh.config)
        if resumen:
            QTimer.singleShot(1500, lambda: self.brooh.decir(resumen, 6, importante=True))
        if aviso:
            QTimer.singleShot(8500 if resumen else 1500, lambda: self.brooh.decir(
                "En pantalla completa no puedo mostrar los FPS. Pon el juego en Sin bordes", 7, importante=True))

    def colocar(self):
        """En la esquina (o al centro) que elegiste en Ajustes → Islas → Barra de FPS."""
        c = self.brooh.config if self.brooh is not None else {}
        pantalla = QGuiApplication.primaryScreen().geometry()
        x = {"izquierda": pantalla.left() + 4, "derecha": pantalla.right() + 1 - self.width() - 4,
             "centro": pantalla.center().x() - self.width() // 2}.get(c.get("fps_lado"), pantalla.left() + 4)
        y = pantalla.bottom() + 1 - self.height() - 4 if c.get("fps_alto") == "abajo" else pantalla.top() + 4
        self.move(x, y)

    def anchos(self, letra, valor, nombre):
        """Lo que ocupan el número y su nombre. Se aparta lugar para tres cifras de las más anchas: así la línea no baila."""
        mide = QFontMetricsF(self.letras[letra]).horizontalAdvance
        cifra = max(map(mide, "0123456789"))               # en algunas letras el 2 o el 4 son más anchos que el 0
        return (max(mide(valor), 3 * cifra if letra == "fps" else 2 * cifra + mide("%")) + 4,
                QFontMetricsF(self.letras["nombre"]).horizontalAdvance(nombre))

    def paso(self):
        meta = 1.0 if self.datos.get("juego") else 0.0
        self.pasos = getattr(self, "pasos", 0) + 1
        p = self.partida
        if p is not None and self.pasos % 30 == 0:
            if p.fin is not None and time.monotonic() >= p.fin:      # no regresaste al juego
                self.terminar_partida()
            elif p.fin is None and pantalla_exclusiva():
                p.exclusiva = True
        if meta and self.pasos % 30 == 0:
            subir_sin_activar(self)             # el juego también se pone encima de todo: cada segundo vuelve a subir
        if meta and not self.isVisible():
            registro.info("Modo juego: barra a la vista; adelante está %s", programa_adelante() or "nadie")
            self.revisar_en = self.pasos + 45
        if self.revisar_en == self.pasos:              # 1.5 s después: si el juego se fue, aquí se ve por qué
            registro.info("Modo juego: 1.5 s después, adelante está %s", programa_adelante() or "nadie")
        if abs(meta - self.visible) < 0.01:
            return
        self.visible += (meta - self.visible) * 0.15
        self.setVisible(self.visible > 0.01)
        self.update()

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        ver = suave(limitar(self.visible))
        caja = QRectF(self.rect()).adjusted(self.ORILLA, self.ORILLA, -self.ORILLA, -self.ORILLA)
        radio = min(RADIO_ISLA[MATERIAL_ACTUAL], self.ALTO / 2)
        pintor.setOpacity(ver)
        pintor.setBrush(con_transparencia(COLOR_BARRA_FONDO, 115))
        pintor.setPen(QPen(COLOR_BARRA_BORDE, 1))
        pintor.drawRoundedRect(caja, radio, radio)
        x = caja.left() + self.AIRE
        for i, (letra, valor, nombre, color) in enumerate(self.partes):
            if i:
                self.separador(pintor, QPointF(x - self.AIRE / 2, caja.center().y()))
            ancho_valor, ancho_nombre = self.anchos(letra, valor, nombre)
            base = caja.center().y() + QFontMetricsF(self.letras[letra]).capHeight() / 2
            pegado = x + ancho_valor - 4 - QFontMetricsF(self.letras[letra]).horizontalAdvance(valor)        # junto a su nombre
            self.texto(pintor, pegado, base, self.letras[letra], valor, color, 2.4)
            self.texto(pintor, x + ancho_valor, base, self.letras["nombre"], nombre, COLOR_TEXTO, 1.6)
            x += ancho_valor + ancho_nombre + self.AIRE
        pintor.end()

    def texto(self, pintor, x, y, letra, texto, color, orilla):
        camino = QPainterPath()
        camino.addText(QPointF(x, y), letra, texto)
        pintor.strokePath(camino, QPen(QColor(0, 0, 0, 170), orilla, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        pintor.fillPath(camino, color)

    def separador(self, pintor, centro):
        """Entre dato y dato, un detalle de la apariencia: raya de aluminio, rombo de plata, hojita o un punto."""
        if MATERIAL_ACTUAL == "tela":
            pintor.setPen(QPen(con_transparencia(ALUMINIO, 150), 1))
            pintor.drawLine(centro - QPointF(0, 5), centro + QPointF(0, 5))
        elif MATERIAL_ACTUAL == "abismo":
            rombo(pintor, centro, 2.2, PLATA)
        elif MATERIAL_ACTUAL == "piedra":
            hoja(pintor, centro, 7, -60, MUSGO)
        else:
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(con_transparencia(COLOR_TEXTO, 130))
            pintor.drawEllipse(centro, 1.3, 1.3)


def formato_tiempo(segundos):
    """125 -> '2:05'"""
    segundos = max(0, int(segundos))
    return f"{segundos // 60}:{segundos % 60:02d}"


def a_segundos(tiempo):
    """Windows da los tiempos como timedelta (o en 'ticks' de 100 nanosegundos)."""
    if hasattr(tiempo, "total_seconds"):
        return tiempo.total_seconds()
    return getattr(tiempo, "duration", 0) / 10_000_000


def crear_alarma(nombre):
    """Crea el sonido (un .wav) la primera vez y lo guarda. Cada nota es una suma de ondas que se apagan solas.
    campanita: dos campanadas brillantes · marimba: notas que suben · digital: bip-bip claro ·
    suave: un acorde tranquilo. Todas se repiten dos veces para que se escuchen bien."""
    import wave
    import struct
    ruta = CARPETA_ALARMAS / f"{nombre}.wav"
    if ruta.exists():
        return ruta
    CARPETA_ALARMAS.mkdir(parents=True, exist_ok=True)
    muestras_por_segundo = 44100
    # (empieza en segundo, frecuencia, cuánto dura, timbre)
    do, mi, sol, do_alto, mi_alto = 523.25, 659.25, 783.99, 1046.5, 1318.5
    notas = {
        "campanita": [(0.0, mi_alto, 1.6, "campana"), (0.32, do_alto, 1.8, "campana"),
                      (1.3, mi_alto, 1.6, "campana"), (1.62, do_alto, 2.0, "campana")],
        "marimba": [(t + r, f, 0.6, "marimba") for r in (0.0, 1.1) for t, f in ((0.0, do), (0.14, mi), (0.28, sol), (0.42, do_alto))],
        "digital": [(r + k * 0.2, 1760, 0.11, "bip") for r in (0.0, 0.95) for k in range(4)],
        "suave": [(0.0, do / 2, 2.6, "suave"), (0.05, mi / 2, 2.6, "suave"), (0.1, sol / 2, 2.6, "suave"),
                  (1.4, do, 2.2, "suave"), (1.45, mi, 2.2, "suave"), (1.5, sol, 2.2, "suave")],
    }[nombre]
    duracion = max(inicio + largo for inicio, _, largo, _ in notas) + 0.2
    sonido = [0.0] * int(duracion * muestras_por_segundo)
    timbres = {                                     # (armónicos y su fuerza, qué tan rápido se apaga)
        "campana": ([(1, 1.0), (2.76, 0.35), (5.4, 0.15)], 2.6),
        "marimba": ([(1, 1.0), (4, 0.25), (10, 0.05)], 6.0),
        "bip": ([(1, 1.0), (2, 0.2)], 0.0),
        "suave": ([(1, 1.0), (2, 0.3), (3, 0.1)], 1.4),
    }
    for inicio, frecuencia, largo, timbre in notas:
        armonicos, apagado = timbres[timbre]
        primera = int(inicio * muestras_por_segundo)
        for n in range(int(largo * muestras_por_segundo)):
            t = n / muestras_por_segundo
            entrada = min(1.0, t / (0.06 if timbre == "suave" else 0.004))     # empieza sin "clic"
            volumen = entrada * (math.exp(-apagado * t) if apagado else (1.0 if t < largo - 0.01 else 0.0))
            valor = sum(fuerza * math.sin(2 * math.pi * frecuencia * multiplo * t) for multiplo, fuerza in armonicos)
            if primera + n < len(sonido):
                sonido[primera + n] += valor * volumen
    pico = max(abs(v) for v in sonido) or 1.0
    with wave.open(str(ruta), "wb") as archivo:
        archivo.setnchannels(1)
        archivo.setsampwidth(2)
        archivo.setframerate(muestras_por_segundo)
        archivo.writeframes(b"".join(struct.pack("<h", int(32767 * 0.7 * v / pico)) for v in sonido))
    return ruta


def tocar_alarma(nombre):
    """Toca la alarma elegida (sin trabar a Brooh). Si no se puede, el 'bip' de siempre."""
    if nombre == "ninguna":
        return
    try:
        ruta = crear_alarma(nombre)
        import winsound
        winsound.PlaySound(str(ruta), winsound.SND_FILENAME | winsound.SND_ASYNC)
    except Exception as error:
        registro.debug("No pude tocar la alarma %s: %s", nombre, error)
        QApplication.beep()


class LectorMusica(QThread):
    """Cada segundo pregunta a Windows qué está sonando en una app de MÚSICA (Spotify, Reproductor multimedia...;
    nada de videos del navegador): título, artista, portada, si está sonando y por dónde va.
    También le manda ⏮ ⏯ ⏭. No necesita tu cuenta de Spotify."""
    cambio = Signal(dict)

    def __init__(self):
        super().__init__()
        self.ordenes = queue.Queue()                  # "anterior", "pausa", "siguiente" o ("posicion", segundos)
        self.seguir = True

    def run(self):
        modulos = modulos_de_medios() if sys.platform == "win32" else None
        if modulos is None:
            self.cambio.emit({"disponible": False})
            return
        import asyncio
        try:
            asyncio.run(self.vigilar(*modulos))
        except Exception:
            registro.exception("El lector de música se detuvo")
            self.cambio.emit({"disponible": False})

    async def vigilar(self, control, flujos):
        import asyncio
        gestor = await control.GlobalSystemMediaTransportControlsSessionManager.request_async()
        ultimo_titulo, portada = None, None
        while self.seguir:
            datos = {"disponible": True, "hay": False}
            sesion = None
            try:                                         # solo apps de música; primero la que está sonando
                musica = [m for m in gestor.get_sessions() if es_app_de_musica(m.source_app_user_model_id)]
                musica.sort(key=lambda m: int(m.get_playback_info().playback_status) != 4)
                sesion = musica[0] if musica else None
            except Exception as error:
                registro.debug("Sesiones de música: %s", error)
            try:
                while not self.ordenes.empty():
                    orden = self.ordenes.get_nowait()
                    if sesion is None:
                        continue
                    if isinstance(orden, tuple) and orden[0] == "posicion":   # adelantar / atrasar la canción
                        await sesion.try_change_playback_position_async(int(orden[1] * 10_000_000))   # en "ticks" de 100 ns
                    else:
                        await {"anterior": sesion.try_skip_previous_async, "pausa": sesion.try_toggle_play_pause_async,
                               "siguiente": sesion.try_skip_next_async}[orden]()
                if sesion is not None:
                    propiedades = await sesion.try_get_media_properties_async()
                    titulo = propiedades.title or ""
                    if titulo != ultimo_titulo:              # la portada solo se pide al cambiar de canción
                        ultimo_titulo, portada = titulo, await self.leer_portada(propiedades, flujos)
                    linea = sesion.get_timeline_properties()
                    datos.update(hay=bool(titulo), titulo=titulo, artista=propiedades.artist or "",
                                 app=sesion.source_app_user_model_id or "", portada=portada,
                                 sonando=int(sesion.get_playback_info().playback_status) == 4,   # 4 = sonando
                                 posicion=a_segundos(linea.position), duracion=a_segundos(linea.end_time))
            except Exception as error:
                registro.debug("Música: %s", error)
            self.cambio.emit(datos)
            for _ in range(10):                              # espera 1 s, pero atiende las órdenes al momento
                if not self.seguir or not self.ordenes.empty():
                    break
                await asyncio.sleep(0.1)

    async def leer_portada(self, propiedades, flujos):
        try:
            if propiedades.thumbnail is None:
                return None
            flujo = await propiedades.thumbnail.open_read_async()
            tamano = int(flujo.size)
            leido = await flujo.read_async(flujos.Buffer(tamano), tamano, flujos.InputStreamOptions.READ_AHEAD)
            return bytes(memoryview(leido))
        except Exception as error:
            registro.debug("No pude leer la portada: %s", error)
            return None


_FOCOS = []                                     # las ventanas de bordes azules abiertas ahora


class VentanaFoco(QWidget):
    """Un brillo azul suave en las orillas de un monitor mientras estás en modo enfoque.
    No tapa nada: es transparente al mouse (los clics pasan) y no sale en capturas de pantalla."""

    def __init__(self, pantalla):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        siempre_visible_en_mac(self, arriba=True)
        self.setGeometry(pantalla.geometry())
        self.color, self.intensidad = QColor(91, 155, 224), 0.5
        self.opacidad = 0.0
        self.setWindowOpacity(0.0)
        _FOCOS.append(self)
        if sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.user32.SetWindowDisplayAffinity(int(self.winId()), 0x11)   # fuera de capturas
            except Exception:
                pass

    def poner_opacidad(self, valor):
        if abs(valor - self.opacidad) < 0.004:
            return
        self.opacidad = valor
        if valor <= 0.01:
            self.hide()
        else:
            if not self.isVisible():
                self.show()
            self.setWindowOpacity(valor)

    def poner_luz(self, color, intensidad):
        if color != self.color or abs(intensidad - self.intensidad) > 0.005:
            self.color, self.intensidad = QColor(color), intensidad
            self.update()

    def quitar(self):
        if self in _FOCOS:
            _FOCOS.remove(self)
        self.close()
        self.deleteLater()

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        pintor.translate(w / 2, h / 2)
        pintor.scale(w / 2, h / 2)                   # un círculo de radio 1 = un óvalo del tamaño del monitor
        degradado = QRadialGradient(QPointF(0, 0), 1.42)
        maximo = int(255 * limitar(self.intensidad, 0, 0.7))           # el centro (≈56 %) siempre queda limpio
        degradado.setColorAt(0.0, con_transparencia(self.color, 0))
        degradado.setColorAt(0.56, con_transparencia(self.color, 0))
        degradado.setColorAt(0.72, con_transparencia(self.color, int(maximo * 0.45)))
        degradado.setColorAt(1.0, con_transparencia(self.color.darker(115), maximo))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(degradado)
        pintor.drawRect(QRectF(-1, -1, 2, 2))


class LectorMusicaMac(QThread):
    """Mac: cada segundo pregunta a Spotify (o a la app Música) qué suena, con AppleScript.
    Mismas señales y órdenes que el de Windows, así el resto de Brooh no cambia."""
    cambio = Signal(dict)
    SCRIPT = {
        "Spotify": ('if application "Spotify" is running then tell application "Spotify" to return (player state as text) '
                    '& "|~|" & name of current track & "|~|" & artist of current track & "|~|" & player position & "|~|" '
                    '& (duration of current track) / 1000 & "|~|" & sound volume & "|~|" & artwork url of current track'),
        "AppleMusic": ('if application "Music" is running then tell application "Music" to return (player state as text) '
                       '& "|~|" & name of current track & "|~|" & artist of current track & "|~|" & player position & "|~|" '
                       '& duration of current track & "|~|" & sound volume & "|~|"'),
    }
    ORDENES = {"anterior": "previous track", "pausa": "playpause", "siguiente": "next track"}

    def __init__(self):
        super().__init__()
        self.ordenes = queue.Queue()
        self.seguir = True
        self.portadas = {}
        self.app = None                                  # la que sonaba la última vez que miró

    @staticmethod
    def numero(texto):
        """AppleScript puede contestar «missing value» (una radio no tiene duración) y pone coma decimal en español."""
        try:
            return float(texto.replace(",", "."))
        except ValueError:
            return 0.0

    def portada(self, url):
        if not url or url in self.portadas:
            return self.portadas.get(url)
        try:
            import urllib.request
            self.portadas[url] = urllib.request.urlopen(url, timeout=4).read()
        except Exception:
            self.portadas[url] = None
        return self.portadas[url]

    def mirar(self):
        """Qué suena, y a qué volumen."""
        datos, nivel = {"disponible": True, "hay": False}, None
        for app, script in self.SCRIPT.items():
            partes = applescript(script).split("|~|")
            if len(partes) < 7 or not partes[1]:
                continue
            estado, titulo, artista, posicion, duracion, volumen, portada = partes[:7]
            datos = {"disponible": True, "hay": True, "app": app, "titulo": titulo, "artista": artista,
                     "sonando": estado.strip().lower() == "playing",
                     "posicion": self.numero(posicion), "duracion": self.numero(duracion), "portada": self.portada(portada.strip())}
            nivel = limitar(self.numero(volumen) / 100)
            if datos["sonando"]:
                break
        self.app = datos.get("app")
        if "pedido" not in _VOLUMEN_MAC:                 # si lo acabas de mover, vale el tuyo
            _VOLUMEN_MAC["nivel"] = nivel
        return datos

    def atender(self):
        """Lo que tocaste desde la última vez: pausa, adelantar la canción, volumen."""
        nombre = "Music" if self.app == "AppleMusic" else "Spotify"
        while not self.ordenes.empty():
            orden = self.ordenes.get_nowait()
            if self.app is None:
                continue
            if isinstance(orden, tuple) and orden[0] == "posicion":
                applescript(f'tell application "{nombre}" to set player position to {orden[1]:.1f}')
            elif orden in self.ORDENES:
                applescript(f'tell application "{nombre}" to {self.ORDENES[orden]}')
        pedido = _VOLUMEN_MAC.pop("pedido", None)
        if pedido is not None:
            applescript(f'tell application "{pedido[0]}" to set sound volume to {round(pedido[1] * 100)}')

    def run(self):
        while self.seguir:
            try:
                self.atender()
                self.cambio.emit(self.mirar())
            except Exception as error:                   # un dato raro no apaga la música hasta reiniciar
                registro.info("Música: no pude leerla (%s)", type(error).__name__)
            for _ in range(10):
                if not self.seguir or not self.ordenes.empty() or "pedido" in _VOLUMEN_MAC:
                    break
                time.sleep(0.1)


if ES_MAC:
    LectorMusica = LectorMusicaMac               # en Mac la música se lee con AppleScript
