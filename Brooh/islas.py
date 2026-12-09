"""Sección 9: las islas (música, clima, rendimiento, modo juego) y la isla de estudio (Pomodoro).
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
RITMOS = {"clasico": (25, 5), "largo": (50, 10), "cinco": (5, 1)}   # minutos de enfoque y de descanso ("cinco" = Solo 5 minutos)
DESCANSO_LARGO = 15                             # cada SESIONES_POR_RONDA sesiones, un descanso más largo
SESIONES_POR_RONDA = 4
SESIONES_MINIMO, SESIONES_MAXIMO = 1, 8         # cuántas sesiones de estudio (tú eliges); al final, "¡Terminaste!"
ALARMAS = [("campanita", "Campanita"), ("marimba", "Marimba"), ("digital", "Digital"),
           ("suave", "Suave"), ("ninguna", "Sin sonido")]
CARPETA_ALARMAS = Path(tempfile.gettempdir()) / "brooh_alarmas"
DISENOS_ISLA = [("estandar", "Música · Brooh · Reloj"), ("invertido", "Reloj · Brooh · Música"),
                ("solo_reloj", "Solo el reloj")]
ISLA_ANCHO = {"estandar": 520, "invertido": 520, "solo_reloj": 340}
ISLA_ALTO = 146
ISLA_ELEGIR = (440, 204)                        # la pantalla para elegir ritmo, sesiones y alarma
ISLA_PERSIANA = (300, 30)                       # enrollada: una barrita delgada arriba que no estorba
MARGEN_ISLA = 22                                # transparencia alrededor para la sombra
SEGUNDOS_AVISO = 8                              # al terminar un periodo se abre y avisa (y luego se vuelve a enrollar)
COLOR_FASE = {"enfoque": "LUZ", "descanso": "VERDE", "largo": "VERDE"}
NOMBRE_FASE = {"enfoque": "ENFOQUE", "descanso": "DESCANSO", "largo": "DESCANSO LARGO"}


from seguridad import aps, ps_comilla, coincide_sha256

def modulos_de_medios():
    """El control de medios de Windows (el panel de música de Windows). None si no está instalado.
    Se instala con: pip install winrt-Windows.Media.Control winrt-Windows.Storage.Streams winrt-Windows.Foundation"""
    import importlib
    for paquete in ("winrt", "winsdk"):
        try:
            return (importlib.import_module(f"{paquete}.windows.media.control"),
                    importlib.import_module(f"{paquete}.windows.storage.streams"))
        except ImportError:
            continue
    return None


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
            nombre = self.app_mac(app)
            texto = applescript(f'tell application "{aps(nombre)}" to sound volume') if nombre else ""
            try:
                valor = int(float(texto)) / 100
                return valor, valor == 0 and app in self.antes_de_silenciar
            except ValueError:
                return None, False
        controles = self.controles(app)
        if not controles:
            return None, False
        try:
            return float(controles[0].GetMasterVolume()), bool(controles[0].GetMute())
        except Exception:
            return None, False

    def poner(self, app, valor):
        if ES_MAC:
            nombre = self.app_mac(app)
            if nombre:
                applescript(f'tell application "{aps(nombre)}" to set sound volume to {int(limitar(valor) * 100)}')
                self.antes_de_silenciar.pop(app, None)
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
            nombre = self.app_mac(app)
            if not nombre:
                return
            if silencio:
                actual = self.leer(app)[0]
                self.antes_de_silenciar[app] = actual if actual else 0.5
                applescript(f'tell application "{aps(nombre)}" to set sound volume to 0')
            else:
                nivel = self.antes_de_silenciar.pop(app, 0.5)
                applescript(f'tell application "{aps(nombre)}" to set sound volume to {int(nivel * 100)}')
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
            for _ in range(espera * 2):
                if not self.seguir:
                    return
                self.msleep(500)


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
        disco = Path.home().anchor or "/"
        while self.seguir:
            self.msleep(1000)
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


def pintar_icono_hw(pintor, tipo, centro, color, tamano=14):
    """Iconitos de la isla Rendimiento (chip, memoria, tarjeta de video, flechas de red, disco), dibujados."""
    s = tamano / 14
    c = QPointF(centro)
    pintor.save()
    lapiz = QPen(color, 1.4 * s)
    lapiz.setCapStyle(Qt.RoundCap)
    lapiz.setJoinStyle(Qt.RoundJoin)
    pintor.setPen(lapiz)
    pintor.setBrush(Qt.NoBrush)
    if tipo == "cpu":
        pintor.drawRoundedRect(QRectF(c.x() - 4.5 * s, c.y() - 4.5 * s, 9 * s, 9 * s), 1.5 * s, 1.5 * s)
        pintor.drawRect(QRectF(c.x() - 1.8 * s, c.y() - 1.8 * s, 3.6 * s, 3.6 * s))
        for k in (-2, 0, 2):
            for a, b in (((k, -4.5), (k, -6.5)), ((k, 4.5), (k, 6.5)), ((-4.5, k), (-6.5, k)), ((4.5, k), (6.5, k))):
                pintor.drawLine(c + QPointF(a[0] * s, a[1] * s), c + QPointF(b[0] * s, b[1] * s))
    elif tipo == "ram":
        pintor.drawRoundedRect(QRectF(c.x() - 6.5 * s, c.y() - 3.5 * s, 13 * s, 6 * s), 1 * s, 1 * s)
        for k in (-4, -1.3, 1.3, 4):
            pintor.drawLine(c + QPointF(k * s, 2.5 * s), c + QPointF(k * s, 4.5 * s))
    elif tipo == "gpu":
        pintor.drawRoundedRect(QRectF(c.x() - 6.5 * s, c.y() - 4 * s, 13 * s, 8 * s), 1.5 * s, 1.5 * s)
        pintor.drawEllipse(c + QPointF(1.5 * s, 0), 2.2 * s, 2.2 * s)
        pintor.drawLine(c + QPointF(-4 * s, -1.5 * s), c + QPointF(-2.5 * s, -1.5 * s))
        pintor.drawLine(c + QPointF(-4 * s, 1.5 * s), c + QPointF(-2.5 * s, 1.5 * s))
    elif tipo in ("bajada", "subida"):
        signo = 1 if tipo == "bajada" else -1
        pintor.drawLine(c + QPointF(0, -5.5 * s * signo), c + QPointF(0, 5.5 * s * signo))
        pintor.drawLine(c + QPointF(-4 * s, 1.5 * s * signo), c + QPointF(0, 5.5 * s * signo))
        pintor.drawLine(c + QPointF(4 * s, 1.5 * s * signo), c + QPointF(0, 5.5 * s * signo))
    elif tipo == "disco":
        for k in (-3.5, 0, 3.5):
            pintor.drawEllipse(QRectF(c.x() - 5.5 * s, c.y() + k * s - 1.8 * s, 11 * s, 3.6 * s))
    pintor.restore()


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
        salida = subprocess.run(["whoami", "/groups", "/fo", "csv", "/nh"], capture_output=True, text=True,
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
                self.terminado.emit("", "La descarga no pasó la revisión de seguridad (SHA-256). No la usé.")
                return
            temporal.replace(destino)
            self.terminado.emit(str(destino), "")
        except Exception as error:
            self.terminado.emit("", str(error))


def ventana_en_pantalla_completa():
    """¿La ventana de adelante tapa TODO su monitor (video, juego, presentación)?
    Devuelve (id del programa, rectángulo del monitor) o None. El escritorio no cuenta."""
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


MODOS_ISLAS_ARRIBA = [("siempre", "Siempre visibles", "Las islas siempre están, aunque haya ventanas arriba."),
                      ("discretas", "Discretas", "Se guardan en rayitas; lleva el mouse arriba para verlas."),
                      ("escondidas", "Escondidas", "Desaparecen mientras esa ventana esté adelante.")]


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


def juego_en_pantalla():
    """¿Hay un juego en pantalla completa? Devuelve el nombre del programa (ej. 'valorant.exe') o None.
    Juego = la ventana de adelante tapa todo el monitor y no es el escritorio, un navegador ni un reproductor."""
    if sys.platform != "win32":
        return None
    completa = ventana_en_pantalla_completa()
    if completa is None:
        return None
    try:
        import psutil
        nombre = psutil.Process(completa[0]).name()
        return None if nombre.lower() in NO_SON_JUEGOS else nombre
    except Exception:
        return None


class LectorFPS(QThread):
    """Modo juego: cuando hay un juego en pantalla completa, corre PresentMon y cuenta sus cuadros por segundo."""
    fps = Signal(dict)

    def __init__(self):
        super().__init__()
        self.seguir = True
        self.proceso = None
        self.tiempos = {}                      # programa -> [(hora, ms entre cuadros), ...]
        self.candado = threading.Lock()

    def leer_salida(self, proceso):
        """Lee lo que escribe PresentMon (una fila CSV por cada cuadro del juego)."""
        columnas = None
        for linea in proceso.stdout:
            partes = linea.strip().split(",")
            if columnas is None:
                if "Application" in partes and "MsBetweenPresents" in partes:
                    columnas = (partes.index("Application"), partes.index("MsBetweenPresents"))
                continue
            try:
                programa, ms = partes[columnas[0]].lower(), float(partes[columnas[1]])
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
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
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
        while self.seguir:
            juego = juego_en_pantalla()
            datos = {"juego": juego, "fps": None, "estado": "ok"}
            if juego:
                ruta = ruta_presentmon()
                if ruta is None:
                    datos["estado"] = "sin_presentmon"
                elif not tengo_permiso_fps():
                    datos["estado"] = "sin_permiso"
                else:
                    try:
                        self.arrancar(ruta)
                    except Exception as error:
                        registro.info("PresentMon no arrancó: %s", error)
                        datos["estado"] = "error"
                    ahora = time.monotonic()
                    with self.candado:
                        recientes = [ms for hora, ms in self.tiempos.get(juego.lower(), []) if ahora - hora < 1.0]
                    if recientes:
                        datos["fps"] = 1000.0 / (sum(recientes) / len(recientes))
            else:
                self.detener()                  # sin juego, PresentMon descansa
            self.fps.emit(datos)
            for _ in range(5):
                if not self.seguir:
                    break
                self.msleep(100)
        self.detener()


class BarraJuego(QWidget):
    """La barra de FPS en la esquina mientras juegas. Los clics la atraviesan (no estorba al juego)."""
    ANCHO, ALTO = 372, 58

    def __init__(self, brooh):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.brooh = brooh
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        siempre_visible_en_mac(self)
        self.setFixedSize(self.ANCHO + 16, self.ALTO + 16)
        self.datos = {}
        self.visible = 0.0
        self.fuente_chica = QFont(FUENTE_UI, 7)
        self.fuente_valor = QFont(FUENTE_UI, 10, QFont.DemiBold)
        self.fuente_fps = fuente("numero", 15, QFont.Bold)
        pantalla = QGuiApplication.primaryScreen().geometry()
        self.move(pantalla.left() + 8, pantalla.top() + 8)
        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self.paso)
        self.reloj.start(33)

    def al_llegar(self, datos):
        self.datos = datos

    def paso(self):
        meta = 1.0 if self.datos.get("juego") else 0.0
        self.visible += (meta - self.visible) * 0.15
        if self.visible > 0.01 and not self.isVisible():
            self.show()
        elif self.visible <= 0.01 and self.isVisible():
            self.hide()
        if self.isVisible():
            self.update()

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        pintor.setOpacity(suave(self.visible))
        caja = QRectF(8, 8, self.ANCHO, self.ALTO)
        forma = QPainterPath()
        forma.addRoundedRect(caja, 18, 18)
        for capa in range(3):
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(0, 0, 0, 30 - capa * 9))
            pintor.drawPath(forma.translated(0, 1.5 + capa * 1.5))
        fondo = QLinearGradient(caja.topLeft(), caja.bottomLeft())
        fondo.setColorAt(0, QColor(30, 31, 38, 240))
        fondo.setColorAt(1, QColor(19, 20, 25, 240))
        pintor.setBrush(fondo)
        pintor.setPen(QPen(QColor(255, 255, 255, 16), 1))
        pintor.drawPath(forma)
        rendimiento = self.brooh.rendimiento if self.brooh is not None else {}
        fps = self.datos.get("fps")
        estado = self.datos.get("estado")
        if fps is not None:
            texto_fps, color_fps = f"{round(fps)}", (QColor(93, 202, 120) if fps >= 60 else QColor(240, 190, 70) if fps >= 30 else QColor(235, 90, 80))
        else:
            texto_fps = "—"
            color_fps = QColor(235, 238, 245)
        tarjetas = [("FPS", texto_fps, None, color_fps)]
        for clave, nombre in (("cpu", "CPU"), ("gpu", "GPU"), ("ram", "RAM")):
            valor = rendimiento.get(clave)
            tarjetas.append((nombre, "—" if valor is None else f"{round(valor)}%", valor, COLORES_RENDIMIENTO[clave]))
        x = caja.left() + 7
        anchos = [96, 82, 82, 82]
        for (nombre, valor, porcentaje, color), ancho in zip(tarjetas, anchos):
            tarjeta = QRectF(x, caja.top() + 7, ancho, caja.height() - 14)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(255, 255, 255, 12))
            pintor.drawRoundedRect(tarjeta, 11, 11)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(QColor(150, 156, 170))
            pintor.drawText(QRectF(tarjeta.left() + 9, tarjeta.top() + 4, ancho - 12, 12), Qt.AlignLeft | Qt.AlignVCenter, nombre)
            pintor.setFont(self.fuente_fps if nombre == "FPS" else self.fuente_valor)
            pintor.setPen(color if nombre == "FPS" else QColor(235, 238, 245))
            pintor.drawText(QRectF(tarjeta.left() + 9, tarjeta.top() + 15, ancho - 12, 20), Qt.AlignLeft | Qt.AlignVCenter, valor)
            if nombre == "FPS" and fps is None and estado in ("sin_presentmon", "sin_permiso"):
                pintor.setFont(self.fuente_chica)
                pintor.setPen(QColor(150, 156, 170))
                pintor.drawText(QRectF(tarjeta.left() + 34, tarjeta.top() + 15, ancho - 38, 20), Qt.AlignLeft | Qt.AlignVCenter,
                                "falta permiso" if estado == "sin_permiso" else "falta PresentMon")
            if porcentaje is not None:
                riel = QRectF(tarjeta.left() + 9, tarjeta.bottom() - 7, ancho - 18, 3)
                pintor.setBrush(QColor(255, 255, 255, 22))
                pintor.drawRoundedRect(riel, 1.5, 1.5)
                pintor.setBrush(color)
                pintor.drawRoundedRect(QRectF(riel.left(), riel.top(), riel.width() * limitar(porcentaje / 100), 3), 1.5, 1.5)
            x += ancho + 6
        pintor.end()


def color_de_portada(imagen):
    """El color 'con más vida' de una portada (para pintar la isla de música con él). None si no hay portada."""
    if imagen is None or imagen.isNull():
        return None
    chica = imagen.scaled(16, 16, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    mejor, puntos = None, -1.0
    for y in range(16):
        for x in range(16):
            c = chica.pixelColor(x, y)
            puntos_c = c.hsvSaturationF() * 0.7 + c.valueF() * 0.3        # colorido y no muy oscuro
            if puntos_c > puntos:
                mejor, puntos = c, puntos_c
    color = QColor.fromHsvF(max(0.0, mejor.hsvHueF()), min(0.85, max(0.45, mejor.hsvSaturationF())),
                            max(0.80, mejor.valueF()))
    return color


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
        siempre_visible_en_mac(self)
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
                    '& "|" & name of current track & "|" & artist of current track & "|" & player position & "|" '
                    '& (duration of current track) / 1000 & "|" & artwork url of current track'),
        "AppleMusic": ('if application "Music" is running then tell application "Music" to return (player state as text) '
                       '& "|" & name of current track & "|" & artist of current track & "|" & player position & "|" '
                       '& duration of current track & "|"'),
    }
    ORDENES = {"anterior": "previous track", "pausa": "playpause", "siguiente": "next track"}

    def __init__(self):
        super().__init__()
        self.ordenes = queue.Queue()
        self.seguir = True
        self.portadas = {}

    def portada(self, url):
        if not url or url in self.portadas:
            return self.portadas.get(url)
        try:
            import urllib.request
            self.portadas[url] = urllib.request.urlopen(url, timeout=4).read()
        except Exception:
            self.portadas[url] = None
        return self.portadas[url]

    def run(self):
        while self.seguir:
            datos = {"disponible": True, "hay": False}
            for app, script in self.SCRIPT.items():
                partes = applescript(script).split("|")
                if len(partes) < 5 or not partes[1]:
                    continue
                estado, titulo, artista, posicion, duracion = partes[:5]
                datos = {"disponible": True, "hay": True, "app": app, "titulo": titulo, "artista": artista,
                         "sonando": estado.strip().lower() == "playing",
                         "posicion": float(posicion.replace(",", ".") or 0), "duracion": float(duracion.replace(",", ".") or 0),
                         "portada": self.portada(partes[5].strip()) if len(partes) > 5 else None}
                if datos["sonando"]:
                    break
            while not self.ordenes.empty():
                orden = self.ordenes.get_nowait()
                if not datos.get("hay"):
                    continue
                nombre = "Music" if datos["app"] == "AppleMusic" else "Spotify"
                if isinstance(orden, tuple) and orden[0] == "posicion":
                    applescript(f'tell application "{nombre}" to set player position to {orden[1]:.1f}')
                elif orden in self.ORDENES:
                    applescript(f'tell application "{nombre}" to {self.ORDENES[orden]}')
            self.cambio.emit(datos)
            for _ in range(10):
                if not self.seguir:
                    break
                time.sleep(0.1)


class IslaPomodoro(QWidget):
    """
    Brooh convertido en isla de estudio, pegado arriba de la pantalla:
    música (izquierda) · ojos de Brooh (en medio) · reloj Pomodoro (derecha). No se duerme mientras estudias.
    Se puede enrollar como persiana (una barrita delgada) y, al terminar cada periodo, se abre sola y avisa.
    Pasos: 'elegir' (el ritmo) -> 'corriendo'.  Fases: 'enfoque', 'descanso', 'largo'.
    """

    def __init__(self, brooh, desde):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        siempre_visible_en_mac(self)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setMouseTracking(True)
        self.brooh = brooh
        self.ajustes = QSettings("Brooh", "Pomodoro")
        self.ritmo = self.ajustes.value("ritmo", "clasico")
        try:
            self.personal = [int(self.ajustes.value("enfoque", 30)), int(self.ajustes.value("descanso", 5))]
        except (TypeError, ValueError):
            self.personal = [30, 5]
        self.diseno = self.ajustes.value("diseno", "estandar")
        if self.diseno not in ISLA_ANCHO:
            self.diseno = "estandar"
        try:
            self.sesiones = int(limitar(int(self.ajustes.value("sesiones", 4)), SESIONES_MINIMO, SESIONES_MAXIMO))
        except (TypeError, ValueError):
            self.sesiones = 4
        self.alarma = self.ajustes.value("alarma", "campanita")
        if self.alarma not in dict(ALARMAS):
            self.alarma = "campanita"

        # Pomodoro
        self.paso = "elegir"
        self.fase = "enfoque"
        self.sesion = 1
        self.fin = 0.0                                # cuándo termina la fase (time.monotonic)
        self.pausa = None                             # en pausa: los segundos que faltaban
        self.duracion_fase = 1
        self.enrollada = False
        self.reenrollar = False                       # se abrió sola para avisar: luego se vuelve a enrollar
        self.aviso, self.ms_aviso = "", 0
        self.ms_confirmar_cierre = 0

        # Modo enfoque (cuando le dices a Brooh qué vas a hacer)
        self.tema, self.clave_tema, self.minutos_sesion = None, None, 0
        self.proxima_pausa, self.indice_pausa = MINUTOS_ENTRE_PAUSAS * 60, 0
        self.ms_mirar, self.distraido_desde, self.ultima_distraccion = 0, None, -1e9
        self.focos, self.foco, self.hay_completa = [], 0.0, False
        self.ms_auto_cerrar, self.registrado = 0, False

        # Música
        self.musica = {"disponible": None}            # None = todavía no sé
        self.musica_hora = time.monotonic()
        self.portada = None

        # Animación y mouse
        self.tiempo = 0.0
        self.cerrando = False
        self.desde = QSizeF(desde.width(), desde.height())
        self.ancho_visto, self.alto_visto = float(desde.width()), float(desde.height())
        self.zona_bajo_mouse, self.zona_presionada = None, None
        self.ultima_mascara = None

        self.fuente = QFont(FUENTE_UI, 9)
        self.fuente_chica = QFont(FUENTE_UI, 8)
        self.fuente_negrita = QFont(FUENTE_UI, 9, QFont.DemiBold)
        self.fuente_etiqueta = QFont(FUENTE_UI, 7, QFont.Bold)
        self.fuente_reloj = fuente("numero", 15, QFont.Bold)
        self.fuente_reloj_chica = fuente("numero", 11, QFont.Bold)
        self.fuente_titulo = fuente("titulo", 11, QFont.Bold)

        ancho = max(ISLA_ANCHO.values()) + 2 * MARGEN_ISLA
        alto = max(ISLA_ALTO, ISLA_ELEGIR[1], int(desde.height())) + MARGEN_ISLA
        monitor = QGuiApplication.primaryScreen().geometry()
        self.setFixedSize(ancho, alto)
        self.move(monitor.center().x() - ancho // 2, monitor.top())

        self.lector = LectorMusica()
        _HILOS_VIVOS.append(self.lector)               # sigue vivo hasta terminar aunque cierres la isla
        lector = self.lector
        self.lector.finished.connect(lambda: _HILOS_VIVOS.remove(lector) if lector in _HILOS_VIVOS else None)
        self.lector.cambio.connect(self.al_cambiar_musica)
        self.lector.start()

        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self.paso_de_animacion)
        self.reloj.start(MS_POR_PASO)
        registro.info("Isla de estudio abierta")

    # ==================================================
    #  9.1 El Pomodoro
    # ==================================================
    def duraciones(self):
        """(enfoque, descanso) en segundos según el ritmo elegido."""
        if self.tema:                                  # modo enfoque: una sola sesión del largo que dijiste
            return self.minutos_sesion * 60, 5 * 60
        enfoque, descanso = RITMOS.get(self.ritmo, self.personal)
        return enfoque * 60, descanso * 60

    def empezar(self):
        if self.ritmo == "cinco":                      # "Solo 5 minutos" no cambia tus ajustes guardados
            self.paso, self.sesion = "corriendo", 1
            self.iniciar_fase("enfoque")
            return
        self.ajustes.setValue("ritmo", self.ritmo)
        self.ajustes.setValue("enfoque", self.personal[0])
        self.ajustes.setValue("descanso", self.personal[1])
        self.ajustes.setValue("sesiones", self.sesiones)
        self.ajustes.setValue("alarma", self.alarma)
        self.paso, self.sesion = "corriendo", 1
        self.iniciar_fase("enfoque")
        registro.info("Pomodoro: empieza (%s)", self.ritmo)

    def empezar_sesion(self, tema, clave, minutos, recuerdo=""):
        """Modo enfoque: 'Matemática' por 60 min, con pausas del cuerpo y los bordes azules."""
        self.tema, self.clave_tema, self.minutos_sesion = tema, clave, minutos
        self.sesiones, self.sesion, self.paso = 1, 1, "corriendo"
        self.proxima_pausa, self.indice_pausa = MINUTOS_ENTRE_PAUSAS * 60, 0
        self.ms_auto_cerrar, self.registrado = 0, False
        self.iniciar_fase("enfoque")
        if not self.focos:
            self.focos = [VentanaFoco(pantalla) for pantalla in QGuiApplication.screens()]
        self.aviso = recuerdo or ("Solo 5 min: ¡empezar es lo más difícil!" if minutos <= 5 else f"¡A darle con {tema}!")
        self.ms_aviso = 4000

    def minutos_hechos(self):
        if self.paso == "terminado":
            return round(self.duracion_fase / 60)
        if self.paso == "corriendo" and self.fase == "enfoque":
            return round((self.duracion_fase - self.restante()) / 60)
        return 0

    def cuidar(self, texto):
        """Una pausa del cuerpo o una pregunta: en la isla si la ves; si estás con Brooh, en su burbuja."""
        if self.isVisible():
            self.aviso, self.ms_aviso = texto, SEGUNDOS_AVISO * 1000
            if self.enrollada:
                self.enrollada, self.reenrollar = False, True
        else:
            self.brooh.decir(texto, segundos=6, importante=True)
        if getattr(self.brooh, "bandeja", None) is not None and not self.brooh.config.get("no_molestar"):
            self.brooh.bandeja.showMessage("Brooh", texto, QSystemTrayIcon.Information, 4000)

    def revisar_enfoque(self):
        """Cada paso: ¿toca una pausa del cuerpo? ¿te distrajiste? ¿hay algo en pantalla completa?"""
        corriendo = self.paso == "corriendo" and self.fase == "enfoque" and self.pausa is None
        if corriendo:
            hecho = self.duracion_fase - self.restante()
            if hecho >= self.proxima_pausa:
                self.proxima_pausa += MINUTOS_ENTRE_PAUSAS * 60
                if self.restante() > 60:               # al final no: ya casi terminas
                    self.cuidar(PAUSAS_CUIDADO[self.indice_pausa % len(PAUSAS_CUIDADO)])
                    self.indice_pausa += 1
        self.ms_mirar -= MS_POR_PASO
        if self.ms_mirar <= 0:
            self.ms_mirar = 1000
            self.hay_completa = ventana_en_pantalla_completa() is not None
            titulo = titulo_ventana_adelante().lower() if corriendo else ""
            if any(palabra in titulo for palabra in DISTRACCIONES):
                ahora = time.monotonic()
                if self.distraido_desde is None:
                    self.distraido_desde = ahora
                elif ahora - self.distraido_desde > 30 and ahora - self.ultima_distraccion > 600:
                    self.ultima_distraccion = ahora
                    self.cuidar(f"¿Sigues con {self.tema}?")
            else:
                self.distraido_desde = None
        # los bordes azules: solo mientras te enfocas (no en pausa, ni con un video o juego en pantalla completa)
        meta = 1.0 if corriendo and not self.hay_completa and self.brooh.config.get("pantalla_foco", True) else 0.0
        if abs(meta - self.foco) > 0.002:
            self.foco += (meta - self.foco) * 0.05
            if abs(meta - self.foco) < 0.01:
                self.foco = meta
            for foco in self.focos:
                foco.poner_opacidad(self.foco)
            if meta > 0 and self.isVisible():
                self.raise_()                          # la isla siempre encima de los bordes

    def quitar_focos(self):
        for foco in self.focos:
            foco.quitar()
        self.focos = []

    def iniciar_fase(self, fase):
        enfoque, descanso = self.duraciones()
        self.fase = fase
        self.duracion_fase = {"enfoque": enfoque, "descanso": descanso, "largo": DESCANSO_LARGO * 60}[fase]
        self.fin = time.monotonic() + self.duracion_fase
        self.pausa = None

    def restante(self):
        return self.pausa if self.pausa is not None else max(0.0, self.fin - time.monotonic())

    def alternar_pausa(self):
        if self.pausa is None:
            self.pausa = self.restante()
        else:
            self.fin, self.pausa = time.monotonic() + self.pausa, None

    def siguiente_fase(self, avisar=True):
        estudiado = 0
        if self.fase == "enfoque":                     # lo estudiado suma a tu día (racha y nivel) y a la tarea
            estudiado = round((self.duracion_fase - self.restante()) / 60)
            if estudiado > 0:
                self.brooh.registrar("enfoque", estudiado)
            if getattr(self, "tarea_id", None):
                self.brooh.sumar_minutos_tarea(self.tarea_id, estudiado)
        if self.fase == "enfoque" and self.tema:      # modo enfoque: terminó tu sesión
            self.paso, self.pausa = "terminado", 0.0
            self.brooh.al_terminar_enfoque(self.tema, self.clave_tema, estudiado)
            self.registrado = True
            self.avisar(f"¡{texto_duracion(estudiado)} de {self.tema}!")
            self.brooh.lanzar_confeti(None, 25)
            self.ms_auto_cerrar = 4500                 # y Brooh te pregunta en qué te quedaste
            return
        if self.fase == "enfoque":
            if self.sesion >= self.sesiones:           # era la última: ¡terminaste!
                self.paso, self.pausa = "terminado", 0.0
                registro.info("Pomodoro: terminado (%d sesiones)", self.sesiones)
                minutos = self.sesiones * self.duraciones()[0] // 60
                self.avisar("¡Terminaste!",
                            f"¡Terminaste! {self.sesiones} {'sesión' if self.sesiones == 1 else 'sesiones'} · {minutos} min de estudio")
                return
            nueva = "largo" if self.sesion % SESIONES_POR_RONDA == 0 else "descanso"
            mensaje = "¡Bien hecho! Hora de descansar" if nueva == "descanso" else "¡Muy bien! Descanso largo"
        else:
            self.sesion += 1
            nueva, mensaje = "enfoque", "¡De vuelta al estudio!"
        self.iniciar_fase(nueva)
        registro.info("Pomodoro: %s (sesión %d de %d)", nueva, self.sesion, self.sesiones)
        if avisar:
            self.avisar(mensaje)

    def avisar(self, mensaje, en_bandeja=None):
        """Al terminar un periodo: se abre (si estaba enrollada), suena y lo dice también en la bandeja."""
        self.aviso, self.ms_aviso = mensaje, SEGUNDOS_AVISO * 1000
        if not self.isVisible() and not self.cerrando:      # estabas con Brooh: la isla regresa a avisarte
            if self.brooh.ventanilla is None:
                self.mostrar()
        if self.enrollada:
            self.enrollada, self.reenrollar = False, self.paso != "terminado"
        tocar_alarma(self.alarma)
        if getattr(self.brooh, "bandeja", None) is not None:
            self.brooh.bandeja.showMessage("Brooh", en_bandeja or mensaje, QSystemTrayIcon.Information, 4000)

    def texto_tiempo(self, segundos=None):
        segundos = int(round(self.restante() if segundos is None else segundos))
        horas, resto = divmod(segundos, 3600)
        return f"{horas}:{resto // 60:02d}:{resto % 60:02d}" if horas else f"{resto // 60:02d}:{resto % 60:02d}"

    # ==================================================
    #  9.2 La música
    # ==================================================
    def al_cambiar_musica(self, datos):
        if datos.get("portada") != self.musica.get("portada"):
            imagen = QImage.fromData(datos["portada"]) if datos.get("portada") else QImage()
            self.portada = None if imagen.isNull() else imagen
        self.musica, self.musica_hora = datos, time.monotonic()

    def posicion_musica(self):
        """Por dónde va la canción (Windows la avisa de vez en cuando; en medio la calculamos nosotros)."""
        posicion = self.musica.get("posicion", 0.0)
        if self.musica.get("sonando"):
            posicion += time.monotonic() - self.musica_hora
        return limitar(posicion, 0, max(0.0, self.musica.get("duracion", 0.0)))

    def nombre_app(self):
        app = self.musica.get("app", "").lower()
        for clave, nombre in (("spotify", "Spotify"), ("zunemusic", "Reproductor"), ("applemusic", "Apple Music"),
                              ("itunes", "iTunes"), ("amazonmusic", "Amazon Music"), ("deezer", "Deezer"),
                              ("tidal", "Tidal"), ("music", "Música")):
            if clave in app:
                return nombre
        return ""

    # ==================================================
    #  9.3 Medidas
    # ==================================================
    def tamano_meta(self):
        if self.cerrando:
            return self.desde.width(), self.desde.height()
        if self.enrollada:
            return ISLA_PERSIANA
        if self.paso == "elegir":
            return ISLA_ELEGIR
        return ISLA_ANCHO[self.diseno], ISLA_ALTO

    def forma(self):
        """El rectángulo de la isla (pegado arriba, centrado)."""
        return QRectF((self.width() - self.ancho_visto) / 2, 0, self.ancho_visto, self.alto_visto)

    def camino(self, r):
        radio = min(26.0, r.height() / 2.2)
        camino = QPainterPath()
        camino.moveTo(r.topLeft())
        camino.lineTo(r.topRight())
        camino.lineTo(r.right(), r.bottom() - radio)
        camino.quadTo(r.bottomRight(), QPointF(r.right() - radio, r.bottom()))
        camino.lineTo(r.left() + radio, r.bottom())
        camino.quadTo(r.bottomLeft(), QPointF(r.left(), r.bottom() - radio))
        camino.closeSubpath()
        return camino

    def tarjetas(self):
        """(tarjeta de la música o None, tarjeta del reloj, centro de los ojos) según el diseño."""
        r = self.forma()
        izquierda = QRectF(r.left() + 14, 12, 180, 100)
        derecha = QRectF(r.right() - 194, 12, 180, 100)
        if self.diseno == "invertido":
            return derecha, izquierda, QPointF(r.center().x(), 56)
        if self.diseno == "solo_reloj":
            return None, derecha, QPointF((r.left() + derecha.left()) / 2, 56)
        return izquierda, derecha, QPointF(r.center().x(), 56)

    def zonas(self, para_clic=True):
        r = self.forma()
        zonas = {}
        if para_clic and self.contenido() < 0.6:          # mientras cambia de tamaño no se puede hacer clic
            return zonas
        if self.enrollada:
            return {"desenrollar": r}
        if self.paso == "elegir":
            ancho = (r.width() - 40 - 16) / 3
            for k, clave in enumerate(("clasico", "largo", "personal")):
                zonas[f"ritmo_{clave}"] = QRectF(r.left() + 20 + k * (ancho + 8), 54, ancho, 42)
            columnas = (r.left() + 34, r.center().x() + 12)
            if self.ritmo == "personal":
                for nombre, x in zip(("enfoque", "descanso"), columnas):
                    zonas[f"{nombre}_menos"] = QRectF(x + 70, 104, 22, 20)
                    zonas[f"{nombre}_mas"] = QRectF(x + 124, 104, 22, 20)
            zonas["sesiones_menos"] = QRectF(columnas[0] + 70, 134, 22, 20)
            zonas["sesiones_mas"] = QRectF(columnas[0] + 124, 134, 22, 20)
            zonas["alarma_ant"] = QRectF(columnas[1] + 50, 134, 22, 20)
            zonas["alarma_sig"] = QRectF(columnas[1] + 150, 134, 22, 20)
            zonas["alarma_probar"] = QRectF(columnas[1] + 178, 134, 24, 20)
            zonas["empezar"] = QRectF(r.center().x() - 70, r.bottom() - 34, 140, 26)
            zonas["cerrar"] = QRectF(r.right() - 34, 8, 24, 24)
            return zonas
        musica, reloj, _ = self.tarjetas()
        if musica is not None and self.musica.get("hay"):
            fila = musica.top() + 58
            x0 = musica.left() + 76
            for k, nombre in enumerate(("m_anterior", "m_pausa", "m_siguiente")):
                zonas[nombre] = QRectF(x0 + k * 34 - 14, fila - 13, 28, 26)
            zonas["m_app"] = QRectF(musica.left() + 10, musica.top() + 10, musica.width() - 20, 36)   # abre Spotify
            if self.musica.get("duracion", 0.0) > 0:
                zonas["m_progreso"] = QRectF(musica.left() + 10, musica.bottom() - 30, musica.width() - 20, 16)
        botones = ("t_otra", "t_parar") if self.paso == "terminado" else ("t_pausa", "t_saltar", "t_parar")
        for k, nombre in enumerate(botones):
            zonas[nombre] = QRectF(reloj.left() + 92 + k * 28, reloj.bottom() - 32, 24, 22)
        centro = r.center().x()
        for k, nombre in enumerate(("diseno", "enrollar", "volver_brooh", "cerrar")):
            zonas[nombre] = QRectF(centro + (k - 1.5) * 30 - 12, r.bottom() - 32, 24, 24)
        return zonas

    def zona_en(self, punto):
        for zona, rect in self.zonas().items():
            if rect.contains(QPointF(punto)):
                return zona
        return None

    def contenido(self):
        """Qué tan visible está el contenido (mientras la isla cambia de tamaño, se desvanece)."""
        meta_ancho, meta_alto = self.tamano_meta()
        diferencia = abs(self.ancho_visto - meta_ancho) + abs(self.alto_visto - meta_alto)
        return 0.0 if self.cerrando else limitar(1 - diferencia / 50)

    # ==================================================
    #  9.4 Clics y mouse
    # ==================================================
    def accion_zona(self, zona):
        registro.debug("Isla, clic en: %s", zona)
        if zona == "desenrollar":
            self.enrollada, self.reenrollar = False, False
        elif zona == "enrollar":
            self.enrollada = True
        elif zona.startswith("ritmo_"):
            self.ritmo = zona[6:]
        elif zona in ("sesiones_menos", "sesiones_mas"):
            self.sesiones = int(limitar(self.sesiones + (1 if zona.endswith("mas") else -1), SESIONES_MINIMO, SESIONES_MAXIMO))
        elif zona.endswith(("_menos", "_mas")):
            nombre, signo = zona.rsplit("_", 1)
            i, paso, minimo, maximo = (0, 5, 5, 120) if nombre == "enfoque" else (1, 1, 1, 30)
            self.personal[i] = int(limitar(self.personal[i] + (paso if signo == "mas" else -paso), minimo, maximo))
        elif zona in ("alarma_ant", "alarma_sig"):
            claves = [c for c, _ in ALARMAS]
            self.alarma = claves[(claves.index(self.alarma) + (1 if zona == "alarma_sig" else -1)) % len(claves)]
            tocar_alarma(self.alarma)                  # al cambiarla, suena para que la conozcas
        elif zona == "alarma_probar":
            tocar_alarma(self.alarma)
        elif zona == "t_otra":
            if self.tema:                              # otra sesión igual
                self.empezar_sesion(self.tema, self.clave_tema, self.minutos_sesion)
            else:
                self.empezar()
        elif zona == "empezar":
            self.empezar()
        elif zona == "t_pausa":
            self.alternar_pausa()
        elif zona == "t_saltar":
            self.siguiente_fase(avisar=False)
        elif zona == "t_parar" and self.tema:          # modo enfoque: terminar aquí (se guarda lo que hiciste)
            self.cerrar()
        elif zona == "t_parar":
            self.paso = "elegir"
            if self.ritmo == "cinco":                  # volver a tu ritmo de siempre
                self.ritmo = str(self.ajustes.value("ritmo", "clasico"))
        elif zona == "diseno":
            claves = [c for c, _ in DISENOS_ISLA]
            self.diseno = claves[(claves.index(self.diseno) + 1) % len(claves)]
            self.ajustes.setValue("diseno", self.diseno)
            self.aviso, self.ms_aviso = dict(DISENOS_ISLA)[self.diseno], 1500
        elif zona == "m_progreso":
            barra = self.zonas(False).get("m_progreso")
            punto = getattr(self, "punto_soltado", None)
            if barra is not None and punto is not None:
                segundos = limitar((punto.x() - barra.left()) / barra.width()) * self.musica.get("duracion", 0.0)
                self.lector.ordenes.put(("posicion", segundos))
                self.musica["posicion"], self.musica_hora = segundos, time.monotonic()
        elif zona == "m_app":
            abrir_app_de_musica(self.musica.get("app", ""))
        elif zona == "volver_brooh":
            self.esconder_para_brooh()
        elif zona in ("m_anterior", "m_pausa", "m_siguiente"):
            self.lector.ordenes.put({"m_anterior": "anterior", "m_pausa": "pausa", "m_siguiente": "siguiente"}[zona])
            if zona == "m_pausa":                    # se ve al instante (Windows lo confirma en un momento)
                self.musica["sonando"] = not self.musica.get("sonando")
                self.musica["posicion"], self.musica_hora = self.posicion_musica(), time.monotonic()
        elif zona == "cerrar":
            if self.paso == "corriendo" and not self.ms_confirmar_cierre:
                self.ms_confirmar_cierre = 3000
                self.aviso, self.ms_aviso = "Toca ✕ otra vez para terminar", 3000
            else:
                self.cerrar()

    def mouseMoveEvent(self, evento):
        self.zona_bajo_mouse = self.zona_en(evento.position())
        self.setCursor(Qt.PointingHandCursor if self.zona_bajo_mouse else Qt.ArrowCursor)

    def mousePressEvent(self, evento):
        if evento.button() == Qt.LeftButton:
            self.zona_presionada = self.zona_en(evento.position())

    def mouseReleaseEvent(self, evento):
        zona = self.zona_en(evento.position())
        self.punto_soltado = evento.position()
        if zona and zona == self.zona_presionada:
            self.accion_zona(zona)
        self.zona_presionada = None

    def leaveEvent(self, evento):
        self.zona_bajo_mouse = None

    def mostrar(self):
        self.enrollada = False
        self.show()
        self.raise_()
        self.brooh.esconderse()                    # Brooh vuelve a ser la isla

    def esconder_para_brooh(self):
        """'Volver a Brooh': la isla se esconde (el Pomodoro y la música siguen) y Brooh regresa para que uses
        sus herramientas. El botón ⏱ de Brooh (o el aviso al terminar el periodo) te trae de vuelta."""
        self.hide()
        self.brooh.reaparecer()

    def cerrar(self):
        self.cerrando = True
        self.enrollada = False

    def terminar_de_cerrar(self):
        if self.tema and not self.registrado:          # cerraste antes de tiempo: igual cuenta lo que hiciste
            minutos = self.minutos_hechos()
            if minutos > 0:
                self.brooh.registrar("enfoque", minutos)
                self.brooh.al_terminar_enfoque(self.tema, self.clave_tema, minutos)
            self.registrado = True
        self.quitar_focos()
        self.reloj.stop()
        self.lector.seguir = False
        registro.info("Isla de estudio cerrada")
        self.brooh.al_cerrar_isla()
        self.close()

    # ==================================================
    #  9.5 Animación
    # ==================================================
    def paso_de_animacion(self):
        self.tiempo += MS_POR_PASO / 1000
        meta_ancho, meta_alto = self.tamano_meta()
        self.ancho_visto += (meta_ancho - self.ancho_visto) * 0.22
        self.alto_visto += (meta_alto - self.alto_visto) * 0.22
        if self.cerrando and abs(self.ancho_visto - meta_ancho) + abs(self.alto_visto - meta_alto) < 2:
            self.terminar_de_cerrar()
            return
        if self.paso == "corriendo" and self.pausa is None and self.restante() <= 0:
            self.siguiente_fase()
        self.ms_aviso = max(0, self.ms_aviso - MS_POR_PASO)
        self.ms_confirmar_cierre = max(0, self.ms_confirmar_cierre - MS_POR_PASO)
        if self.reenrollar and not self.ms_aviso and not self.underMouse():
            self.enrollada, self.reenrollar = True, False
        if self.tema:
            self.revisar_enfoque()
        if self.ms_auto_cerrar > 0:
            self.ms_auto_cerrar -= MS_POR_PASO
            if self.ms_auto_cerrar <= 0 and not self.cerrando:
                self.cerrar()
        mascara = self.forma().toAlignedRect().adjusted(0, 0, 0, 2)
        if mascara != self.ultima_mascara:            # solo la isla recibe clics; lo de afuera pasa a tus ventanas
            self.setMask(QRegion(mascara))
            self.ultima_mascara = mascara
        self.update()

    def expresion(self):
        if self.ms_aviso > (SEGUNDOS_AVISO - 1.5) * 1000:
            return "sorprendido"
        if self.paso == "corriendo" and self.fase == "enfoque" and self.pausa is None:
            return "concentrado"
        return "normal"

    # ==================================================
    #  9.6 Dibujo
    # ==================================================
    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
        r = self.forma()
        camino = self.camino(r)
        pintor.setPen(Qt.NoPen)
        for i in range(12, 0, -2):
            pintor.setBrush(QColor(0, 0, 0, 12))
            pintor.drawPath(camino.translated(0, i * 0.6))
        degradado = QLinearGradient(r.topLeft(), r.bottomLeft())
        degradado.setColorAt(0, COLOR_VENTANILLA_FONDO.lighter(115))
        degradado.setColorAt(1, COLOR_VENTANILLA_FONDO)
        pintor.setBrush(degradado)
        pintor.drawPath(camino)
        _, _, ojos = self.tarjetas()
        if not pintar_capa_pantalla(pintor, camino, r, self.tiempo, ojos if not self.enrollada else None):
            pintar_vidrio(pintor, camino, r, self.tiempo, ojos if not self.enrollada else None)
        pintor.setBrush(Qt.NoBrush)
        pintor.setPen(QPen(QColor(255, 255, 255, 20), 1.2))
        pintor.drawPath(camino.translated(0, 1))

        contenido = self.contenido()
        pintor.setClipPath(camino)
        if self.cerrando or contenido < 1:            # transformándose: los ojos grandes en medio, como Brooh
            pintor.setOpacity(1 - contenido)
            pintar_ojos(pintor, QPointF(r.center().x(), min(r.height() * 0.42, 66)), 26 * min(1, r.height() / 156),
                        34 * min(1, r.height() / 156), self.apertura(), self.mirada(QPointF(r.center().x(), 60)))
        if contenido > 0:
            pintor.setOpacity(contenido)
            if self.enrollada:
                self.pintar_persiana(pintor, r)
            elif self.paso == "elegir":
                self.pintar_elegir(pintor, r)
            else:
                self.pintar_estudio(pintor, r)
        pintor.end()

    def apertura(self):
        return 0.12 if (self.tiempo % 4.6) > 4.45 else 1.0

    def mirada(self, centro):
        mouse = self.mapFromGlobal(QCursor.pos())
        return (limitar((mouse.x() - centro.x()) / 220, -1, 1) * 3, limitar((mouse.y() - centro.y()) / 160, -1, 1) * 2)

    def boton(self, pintor, zona, rect, dibujo, principal=False):
        """Un botón redondo con un dibujo sencillo (pausa, play, saltar, parar, cerrar, enrollar...)."""
        encima = self.zona_bajo_mouse == zona
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_LUZ if principal else (COLOR_BOTON_ENCIMA if encima else QColor(255, 255, 255, 18)))
        pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
        color = COLOR_SOBRE_LUZ if principal else (COLOR_TEXTO if encima else COLOR_TEXTO_SUAVE)
        lapiz = QPen(color, 1.6)
        lapiz.setCapStyle(Qt.RoundCap)
        lapiz.setJoinStyle(Qt.RoundJoin)
        pintor.setPen(lapiz)
        pintor.setBrush(color)
        c = rect.center()
        if dibujo == "pausa":
            pintor.drawLine(c + QPointF(-2.5, -4), c + QPointF(-2.5, 4))
            pintor.drawLine(c + QPointF(2.5, -4), c + QPointF(2.5, 4))
        elif dibujo == "play":
            pintor.drawPolygon(QPolygonF([c + QPointF(-3, -4.5), c + QPointF(4.5, 0), c + QPointF(-3, 4.5)]))
        elif dibujo in ("saltar", "anterior"):
            lado = 1 if dibujo == "saltar" else -1
            pintor.drawPolygon(QPolygonF([c + QPointF(-4 * lado, -4), c + QPointF(2 * lado, 0), c + QPointF(-4 * lado, 4)]))
            pintor.drawLine(c + QPointF(4 * lado, -4), c + QPointF(4 * lado, 4))
        elif dibujo == "parar":
            pintor.drawRoundedRect(QRectF(c.x() - 3.5, c.y() - 3.5, 7, 7), 1.2, 1.2)
        elif dibujo == "cerrar":
            pintor.drawLine(c + QPointF(-3.5, -3.5), c + QPointF(3.5, 3.5))
            pintor.drawLine(c + QPointF(-3.5, 3.5), c + QPointF(3.5, -3.5))
        elif dibujo == "enrollar":
            pintor.setBrush(Qt.NoBrush)
            pintor.drawPolyline([c + QPointF(-4, 2), c + QPointF(0, -2), c + QPointF(4, 2)])
        elif dibujo == "brooh":                      # un mandito: "volver a Brooh"
            pintor.setBrush(Qt.NoBrush)
            mandito = QPainterPath()
            mandito.moveTo(c + QPointF(-5.5, -3.5))
            mandito.lineTo(c + QPointF(5.5, -3.5))
            mandito.lineTo(c + QPointF(4, 3.5))
            mandito.lineTo(c + QPointF(-4, 3.5))
            mandito.closeSubpath()
            pintor.drawPath(mandito)
            pintor.setBrush(color)
            pintor.setPen(Qt.NoPen)
            pintor.drawEllipse(c + QPointF(-2, -0.5), 0.9, 0.9)
            pintor.drawEllipse(c + QPointF(2, -0.5), 0.9, 0.9)
        elif dibujo == "diseno":
            pintor.setBrush(Qt.NoBrush)
            pintor.drawLine(c + QPointF(-4.5, -2), c + QPointF(4.5, -2))
            pintor.drawPolyline([c + QPointF(2.5, -4), c + QPointF(4.5, -2), c + QPointF(2.5, 0)])
            pintor.drawLine(c + QPointF(4.5, 2.5), c + QPointF(-4.5, 2.5))
            pintor.drawPolyline([c + QPointF(-2.5, 0.5), c + QPointF(-4.5, 2.5), c + QPointF(-2.5, 4.5)])

    def tarjeta(self, pintor, caja):
        pintor.setPen(QPen(QColor(255, 255, 255, 18), 1))
        pintor.setBrush(QColor(255, 255, 255, 10))
        pintor.drawRoundedRect(caja, 16, 16)

    def pintar_estudio(self, pintor, r):
        musica, reloj, ojos = self.tarjetas()
        feliz = (self.fase != "enfoque" or self.paso == "terminado") and self.ms_aviso < (SEGUNDOS_AVISO - 1.5) * 1000
        pintar_ojos(pintor, ojos, 20, 28, self.apertura(), self.mirada(ojos), feliz=feliz, expresion=self.expresion())
        if musica is not None:
            self.pintar_musica(pintor, musica)
        self.pintar_reloj(pintor, reloj)
        for zona, dibujo in (("diseno", "diseno"), ("enrollar", "enrollar"), ("volver_brooh", "brooh"), ("cerrar", "cerrar")):
            self.boton(pintor, zona, self.zonas(False)[zona], dibujo)
        ayudas = {"diseno": "Cambiar el diseño", "enrollar": "Enrollar (no estorba)",
                  "volver_brooh": "Volver a Brooh (el reloj sigue)", "cerrar": "Terminar",
                  "m_app": "Abrir la app de música", "m_progreso": "Adelantar o atrasar la canción"}
        texto = self.aviso if self.ms_aviso else ayudas.get(self.zona_bajo_mouse, "")
        if texto:
            pintor.setFont(self.fuente_negrita if self.ms_aviso else self.fuente_chica)
            pintor.setPen(COLOR_LUZ if self.ms_aviso else COLOR_TEXTO_SUAVE)
            cajas = [c for c in (musica, reloj) if c is not None]
            izquierda = max([c.right() for c in cajas if c.center().x() < ojos.x()], default=r.left())
            derecha = min([c.left() for c in cajas if c.center().x() > ojos.x()], default=r.right())
            ancho = derecha - izquierda
            pintor.drawText(QRectF(ojos.x() - ancho / 2 + 4, ojos.y() + 22, ancho - 8, 34),
                            Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, texto)

    def pintar_musica(self, pintor, caja):
        self.tarjeta(pintor, caja)
        disponible, hay = self.musica.get("disponible"), self.musica.get("hay")
        if not hay:
            nota = QPointF(caja.left() + 30, caja.center().y())
            lapiz = QPen(COLOR_TEXTO_GRIS, 1.8)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.setBrush(Qt.NoBrush)
            pintor.drawLine(nota + QPointF(5, -16), nota + QPointF(5, 6))
            pintor.drawLine(nota + QPointF(5, -16), nota + QPointF(14, -12))
            pintor.drawEllipse(nota + QPointF(0, 7), 5, 4)
            if disponible is False:
                titulo, detalle = "Música no disponible", "Falta un complemento:\nabre Brooh con probar.bat"
            elif disponible is None:
                titulo, detalle = "Buscando música…", ""
            else:
                titulo, detalle = "Sin música", "Abre Spotify y pon algo\npara estudiar"   # (solo apps de música)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(caja.left() + 52, caja.top() + 26, caja.width() - 60, 18), Qt.AlignLeft, titulo)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(caja.left() + 52, caja.top() + 46, caja.width() - 60, 34), Qt.AlignLeft, detalle)
            return
        arte = QRectF(caja.left() + 12, caja.top() + 12, 50, 50)
        forma = QPainterPath()
        forma.addRoundedRect(arte, 10, 10)
        pintor.save()
        pintor.setClipPath(forma, Qt.IntersectClip)
        if self.portada is not None:
            pintor.drawImage(arte, self.portada)
        else:                                          # sin portada: un cuadro de color con una nota
            degradado = QLinearGradient(arte.topLeft(), arte.bottomRight())
            degradado.setColorAt(0, QColor(255, 140, 90))
            degradado.setColorAt(1, QColor(150, 60, 160))
            pintor.fillRect(arte, degradado)
        pintor.restore()
        x = arte.right() + 10
        ancho = int(caja.right() - x - 10)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x, caja.top() + 12, ancho, 18), Qt.AlignLeft,
                        pintor.fontMetrics().elidedText(self.musica.get("titulo", ""), Qt.ElideRight, ancho))
        detalle = " · ".join(t for t in (self.musica.get("artista", ""), self.nombre_app()) if t)
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        if self.zona_bajo_mouse == "m_app":
            detalle = f"Abrir en {nombre_de_app(self.musica.get('app'))}  ↗"
            pintor.setPen(COLOR_LUZ)
        pintor.drawText(QRectF(x, caja.top() + 30, ancho, 16), Qt.AlignLeft,
                        pintor.fontMetrics().elidedText(detalle, Qt.ElideRight, ancho))
        zonas = self.zonas(False)
        for zona, dibujo in (("m_anterior", "anterior"), ("m_pausa", "pausa" if self.musica.get("sonando") else "play"),
                             ("m_siguiente", "saltar")):
            if zona in zonas:
                self.boton(pintor, zona, zonas[zona], dibujo)
        duracion = self.musica.get("duracion", 0.0)
        if duracion > 0:
            barra = QRectF(caja.left() + 14, caja.bottom() - 22, caja.width() - 28, 3.5)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(255, 255, 255, 30))
            pintor.drawRoundedRect(barra, 2, 2)
            pintor.setBrush(QColor(240, 240, 245))
            pintor.drawRoundedRect(QRectF(barra.left(), barra.top(), barra.width() * self.posicion_musica() / duracion, 3.5), 2, 2)
            pintor.setFont(self.fuente_etiqueta)
            pintor.setPen(COLOR_TEXTO_GRIS)
            pintor.drawText(QRectF(barra.left(), barra.bottom() + 3, 60, 12), Qt.AlignLeft, self.texto_tiempo(self.posicion_musica()))
            pintor.drawText(QRectF(barra.right() - 60, barra.bottom() + 3, 60, 12), Qt.AlignRight, self.texto_tiempo(duracion))

    def pintar_reloj(self, pintor, caja):
        self.tarjeta(pintor, caja)
        color = COLOR_VERDE if self.paso == "terminado" else globals()["COLOR_" + COLOR_FASE[self.fase]]
        centro, radio = QPointF(caja.left() + 48, caja.center().y()), 34
        anillo = QRectF(centro.x() - radio, centro.y() - radio, 2 * radio, 2 * radio)
        pintor.setBrush(Qt.NoBrush)
        pintor.setPen(QPen(QColor(255, 255, 255, 25), 5.5))
        pintor.drawEllipse(anillo)
        lapiz = QPen(color if self.pausa is None or self.paso == "terminado" else COLOR_TEXTO_GRIS, 5.5)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        falta = 1.0 if self.paso == "terminado" else self.restante() / max(1, self.duracion_fase)
        pintor.drawArc(anillo, 90 * 16, int(360 * 16 * falta))          # el anillo se va vaciando
        if self.paso == "terminado":                    # una palomita en vez del tiempo
            lapiz = QPen(COLOR_VERDE, 4)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawLine(centro + QPointF(-11, 0), centro + QPointF(-3, 8))
            pintor.drawLine(centro + QPointF(-3, 8), centro + QPointF(12, -9))
        else:
            texto = self.texto_tiempo()
            pintor.setFont(self.fuente_reloj if len(texto) <= 5 else self.fuente_reloj_chica)   # "1:00:00" cabe
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(anillo, Qt.AlignCenter, texto)
        x = caja.left() + 92
        pintor.setFont(self.fuente_etiqueta)
        pintor.setPen(color)
        terminado = self.paso == "terminado"
        pintor.drawText(QRectF(x, caja.top() + 16, caja.right() - x - 6, 14), Qt.AlignLeft,
                        "¡TERMINASTE!" if terminado else ("EN PAUSA" if self.pausa is not None else
                                                          (self.tema.upper()[:22] if self.tema else NOMBRE_FASE[self.fase])))
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        linea = f"{self.sesiones} de {self.sesiones} sesiones" if terminado else f"Sesión {self.sesion} de {self.sesiones}"
        if self.tema:                                   # modo enfoque: cuándo te toca la próxima pausa
            falta = (self.proxima_pausa - (self.duracion_fase - self.restante())) / 60
            proxima = PAUSAS_CUIDADO[self.indice_pausa % len(PAUSAS_CUIDADO)].split()[0]
            linea = ("¡Lo lograste!" if terminado else
                     (f"{proxima} en {max(1, math.ceil(falta))} min" if self.restante() - falta * 60 > 60
                      else "Ya casi terminas"))
        if getattr(self, "tarea_texto", None):          # estudiando para una tarea: se ve cuál
            linea += f" · {self.tarea_texto}"
        pintor.drawText(QRectF(x, caja.top() + 31, caja.right() - x - 6, 14), Qt.AlignLeft,
                        pintor.fontMetrics().elidedText(linea, Qt.ElideRight, int(caja.right() - x - 6)))
        hechas = self.sesiones if terminado else self.sesion - 1 + (0 if self.fase == "enfoque" else 1)
        separacion = min(13.0, (caja.right() - x - 14) / max(1, self.sesiones))
        for k in range(self.sesiones):
            pintor.setPen(Qt.NoPen)
            actual = k == self.sesion - 1 and self.fase == "enfoque" and not terminado
            pintor.setBrush(color if k < hechas else (con_transparencia(color, 110) if actual else QColor(255, 255, 255, 30)))
            pintor.drawEllipse(QPointF(x + 5 + k * separacion, caja.top() + 55), 3.6, 3.6)
        zonas = self.zonas(False)
        botones = ((("t_otra", "play"), ("t_parar", "parar")) if terminado else
                   (("t_pausa", "pausa" if self.pausa is None else "play"), ("t_saltar", "saltar"), ("t_parar", "parar")))
        for zona, dibujo in botones:
            self.boton(pintor, zona, zonas[zona], dibujo)

    def pintar_elegir(self, pintor, r):
        pintar_ojos(pintor, QPointF(r.center().x(), 20), 8, 11, self.apertura(), self.mirada(QPointF(r.center().x(), 20)))
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(r.left(), 30, r.width(), 20), Qt.AlignCenter, "¿Cuánto quieres estudiar?")
        zonas = self.zonas(False)
        opciones = {"clasico": ("25 / 5", "Clásico"), "largo": ("50 / 10", "Largo"),
                    "personal": (f"{self.personal[0]} / {self.personal[1]}", "A tu gusto")}
        for clave, (grande, chico) in opciones.items():
            caja = zonas[f"ritmo_{clave}"]
            elegido, encima = self.ritmo == clave, self.zona_bajo_mouse == f"ritmo_{clave}"
            pintor.setPen(QPen(COLOR_LUZ, 1.4) if elegido else Qt.NoPen)
            pintor.setBrush(con_transparencia(COLOR_LUZ, 45) if elegido else (COLOR_BOTON_ENCIMA if encima else QColor(255, 255, 255, 16)))
            pintor.drawRoundedRect(caja, 12, 12)
            pintor.setFont(self.fuente_titulo)
            pintor.setPen(COLOR_LUZ if elegido else COLOR_TEXTO)
            pintor.drawText(QRectF(caja.left(), caja.top() + 3, caja.width(), 20), Qt.AlignCenter, grande)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(caja.left(), caja.top() + 23, caja.width(), 16), Qt.AlignCenter, chico)
        columnas = (r.left() + 34, r.center().x() + 12)
        if self.ritmo == "personal":                  # Enfoque − 30 +   Descanso − 5 +
            for nombre, i, x in (("enfoque", 0, columnas[0]), ("descanso", 1, columnas[1])):
                self.pintar_ajuste(pintor, zonas, nombre, nombre.capitalize(), f"{self.personal[i]} min", x, 104)
        else:
            enfoque, descanso = RITMOS[self.ritmo]
            pintor.setFont(self.fuente_chica)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(r.left(), 104, r.width(), 20), Qt.AlignCenter,
                            f"{enfoque} min de estudio · {descanso} de descanso")
        self.pintar_ajuste(pintor, zonas, "sesiones", "Sesiones", str(self.sesiones), columnas[0], 134)
        x = columnas[1]                                # Alarma  ◂ Campanita ▸  ▶
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(x, 134, 50, 20), Qt.AlignLeft | Qt.AlignVCenter, "Alarma")
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x + 72, 134, 78, 20), Qt.AlignCenter, dict(ALARMAS)[self.alarma])
        for zona, dibujo in (("alarma_ant", "anterior_flecha"), ("alarma_sig", "siguiente_flecha"), ("alarma_probar", "play")):
            caja = zonas[zona]
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_BOTON_ENCIMA if self.zona_bajo_mouse == zona else QColor(255, 255, 255, 20))
            pintor.drawRoundedRect(caja, 8, 8)
            lapiz = QPen(COLOR_LUZ if zona == "alarma_probar" else COLOR_TEXTO, 1.6)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            c = caja.center()
            if dibujo == "play":
                pintor.setBrush(COLOR_LUZ)
                pintor.drawPolygon(QPolygonF([c + QPointF(-3, -4.5), c + QPointF(4.5, 0), c + QPointF(-3, 4.5)]))
            else:
                lado = -1 if dibujo == "anterior_flecha" else 1
                pintor.drawPolyline([c + QPointF(-2 * lado, -4), c + QPointF(2 * lado, 0), c + QPointF(-2 * lado, 4)])
        caja = zonas["empezar"]
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_LUZ_ENCIMA if self.zona_bajo_mouse == "empezar" else COLOR_LUZ)
        pintor.drawRoundedRect(caja, 12, 12)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_SOBRE_LUZ)
        pintor.drawText(caja, Qt.AlignCenter, "Empezar")
        self.boton(pintor, "cerrar", zonas["cerrar"], "cerrar")

    def pintar_ajuste(self, pintor, zonas, nombre, etiqueta, valor, x, y):
        """Una fila 'Etiqueta  −  valor  +'."""
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(x, y, 68, 20), Qt.AlignLeft | Qt.AlignVCenter, etiqueta)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x + 92, y, 32, 20), Qt.AlignCenter, valor.split()[0])
        for signo in ("menos", "mas"):
            caja = zonas[f"{nombre}_{signo}"]
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_BOTON_ENCIMA if self.zona_bajo_mouse == f"{nombre}_{signo}" else QColor(255, 255, 255, 20))
            pintor.drawRoundedRect(caja, 8, 8)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(caja, Qt.AlignCenter, "−" if signo == "menos" else "+")

    def pintar_persiana(self, pintor, r):
        """Enrollada: ojitos · 18:42 · ENFOQUE · ♪ canción, y una línea de progreso abajo."""
        color = globals()["COLOR_" + COLOR_FASE[self.fase]] if self.paso == "corriendo" else COLOR_LUZ
        pintar_ojos(pintor, QPointF(r.left() + 24, r.center().y() - 1), 4.5, 7, self.apertura(), (0, 0),
                    feliz=self.paso == "corriendo" and self.fase != "enfoque")
        x = r.left() + 44
        if self.paso == "terminado":
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(COLOR_VERDE)
            pintor.drawText(QRectF(x, r.top(), 160, r.height() - 2), Qt.AlignLeft | Qt.AlignVCenter, "✓ ¡Terminaste!")
            x += 110
        if self.paso == "corriendo":
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(COLOR_TEXTO)
            tiempo = ("‖ " if self.pausa is not None else "") + self.texto_tiempo()
            pintor.drawText(QRectF(x, r.top(), 70, r.height() - 2), Qt.AlignLeft | Qt.AlignVCenter, tiempo)
            x += pintor.fontMetrics().horizontalAdvance(tiempo) + 8
            pintor.setFont(self.fuente_etiqueta)
            pintor.setPen(color)
            nombre = self.tema.upper()[:16] if self.tema else NOMBRE_FASE[self.fase].split()[0]
            pintor.drawText(QRectF(x, r.top(), 90, r.height() - 2), Qt.AlignLeft | Qt.AlignVCenter, nombre)
            x += pintor.fontMetrics().horizontalAdvance(nombre) + 10
        if self.musica.get("hay") and self.diseno != "solo_reloj":
            pintor.setFont(self.fuente_chica)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            cancion = "♪ " + " — ".join(t for t in (self.musica.get("titulo"), self.musica.get("artista")) if t)
            pintor.drawText(QRectF(x, r.top(), r.right() - x - 14, r.height() - 2), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(cancion, Qt.ElideRight, int(r.right() - x - 14)))
        if self.paso == "corriendo":
            hecho = 1 - self.restante() / max(1, self.duracion_fase)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(color)
            pintor.drawRoundedRect(QRectF(r.left() + 14, r.bottom() - 4, (r.width() - 28) * hecho, 2.5), 1.2, 1.2)


if ES_MAC:
    LectorMusica = LectorMusicaMac               # en Mac la música se lee con AppleScript
