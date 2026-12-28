"""Lo que suena o se ve en tu computadora, venga de donde venga: Spotify, YouTube en el navegador, Netflix, el reproductor…
Windows ya sabe qué hay (es el cuadrito que sale al subir el volumen) y Brooh se lo pregunta. Nada de esto se guarda."""
import ctypes
import json
import logging
import os
import sys
import threading
from pathlib import Path

registro = logging.getLogger("brooh")
SONANDO = 4                                                # así llama Windows a «reproduciendo»
_pausadas = []                                             # lo que Brooh puso en pausa cada vez: «sigue» le da play a lo último, y no a otra cosa
NOMBRES = (("chrome", "Chrome"), ("msedge", "Edge"), ("firefox", "Firefox"), ("308046b0af4a39cb", "Firefox"), ("opera", "Opera"),
           ("brave", "Brave"), ("spotify", "Spotify"), ("zunemusic", "el reproductor de Windows"), ("vlc", "VLC"),
           ("netflix", "Netflix"), ("disney", "Disney+"), ("primevideo", "Prime Video"), ("tiktok", "TikTok"))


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


def nombre_del_programa(app):
    return next((nombre for clave, nombre in NOMBRES if clave in (app or "").lower()), "")


async def _sesiones():
    """[(sesión, app, ¿suena?)], primero lo que suena y, entre eso, lo último que usaste."""
    gestor = await modulos_de_medios()[0].GlobalSystemMediaTransportControlsSessionManager.request_async()
    actual = gestor.get_current_session()
    actual = actual.source_app_user_model_id if actual is not None else None
    todas = [(s, s.source_app_user_model_id or "", int(s.get_playback_info().playback_status) == SONANDO) for s in gestor.get_sessions()]
    return sorted(todas, key=lambda s: (not s[2], s[1] != actual))


async def _mirar():
    hay = []
    for sesion, app, suena in await _sesiones():
        try:
            datos = await sesion.try_get_media_properties_async()
        except Exception as error:                         # se cerró justo ahora
            registro.debug("Medios: %s", type(error).__name__)
            continue
        if datos.title:
            hay.append({"titulo": datos.title, "autor": datos.artist or "", "app": app, "sonando": suena})
    return hay


async def _mandar(que, video=False):
    """video: pidió «el video», así que Spotify no cuenta."""
    todas = await _sesiones()
    if not todas:
        return None
    if video:
        todas = [s for s in todas if nombre_del_programa(s[1]) != "Spotify"] or todas
    suenan = [s for s in todas if s[2]]
    # Spotify a veces le dice a Windows que suena aunque esté callado: si creyéramos eso, «sigue» nunca le daría play a tu video
    paradas = next((estas for tanda in reversed(_pausadas) if (estas := [s for s in todas if s[1] in tanda and not s[2]])), [])
    if que == "alternar":
        ya_pausado = bool(paradas) and all(s[1] in _pausadas[-1] for s in suenan)
        que = "seguir" if ya_pausado or not suenan else "pausa"
    if que == "pausa":                                     # todo lo que suene, no solo lo primero
        if not suenan:
            return "nada"
        listas = [app for sesion, app, _ in suenan if await sesion.try_pause_async()]
        if listas:
            _pausadas[:] = [*_pausadas[-4:], set(listas)]
        return "bien" if len(listas) == len(suenan) else "mal"
    if que == "seguir":
        if suenan and not paradas:
            return "ya"
        elegidas = paradas or todas[:1]
        for tanda in _pausadas:
            tanda.difference_update(s[1] for s in elegidas)
        return "bien" if any([await s[0].try_play_async() for s in elegidas]) else "mal"
    sesion = todas[0][0]
    return "bien" if await (sesion.try_skip_next_async() if que == "siguiente" else sesion.try_skip_previous_async()) else "mal"


def _aparte(tarea, si_falla, limite=3):
    """En su propio hilo y con límite: Windows contesta en milisegundos, pero nunca debe trabar a Brooh."""
    sale = [si_falla]

    def correr():
        try:
            import asyncio                                 # aquí y no arriba: tarda, y al abrir Brooh no hace falta
            sale[0] = asyncio.run(tarea())
        except Exception as error:
            registro.info("Medios: %s", type(error).__name__)
    hilo = threading.Thread(target=correr, daemon=True)
    hilo.start()
    hilo.join(limite)
    return sale[0]


def que_hay():
    """[{titulo, autor, app, sonando}] de todo lo que tiene música o video abierto. Primero lo que suena."""
    if sys.platform != "win32" or modulos_de_medios() is None:
        return []
    return _aparte(_mirar, [], limite=1)


def controlar(que, video=False):
    """que: «pausa», «seguir», «alternar», «siguiente» o «anterior». Devuelve «bien», «mal», «nada» (no suena nada), «ya»
    (ya estaba sonando) o None si Windows no ve ningún reproductor: entonces toca usar la tecla del teclado."""
    if sys.platform != "win32" or modulos_de_medios() is None:
        return None
    return _aparte(lambda: _mandar(que, video), "mal")


def salida_de_sonido():
    """El volumen general de Windows (de 0 a 1, sin tocar teclas), o None si no se puede."""
    try:
        import comtypes
        comtypes.CoInitialize()                            # cada hilo lo pide por su cuenta
        from pycaw.pycaw import AudioUtilities
        return AudioUtilities.GetSpeakers().EndpointVolume
    except Exception as error:
        registro.info("Volumen: %s", type(error).__name__)
        return None


# ---------- bajarle a lo demás mientras Brooh te oye ----------
BAJA = False                                               # main.py lo prende: así una prueba nunca toca tu volumen
BAJITO = 0.1                                               # a cuánto lo deja: se sigue oyendo, pero no te tapa
ANTES = Path.home() / ".brooh" / "volumen_de_antes.json"   # si Brooh se cierra de golpe, al abrirlo regresa cada volumen
_candado, _debe = threading.Lock(), [False]


def bajar_lo_demas(si, espera=False):
    """Mientras te escucha, tus videos y tu música suenan más bajito; al terminar, todo vuelve a como estaba."""
    if not BAJA or sys.platform != "win32" or (si == _debe[0] and not espera):
        return
    _debe[0] = si
    hilo = threading.Thread(target=_mezclar, daemon=True)
    hilo.start()
    if espera:                                             # Brooh se está cerrando
        hilo.join(2)


def _sesiones_de_sonido():
    import comtypes
    comtypes.CoInitialize()
    from pycaw.pycaw import AudioUtilities
    return [(s.Identifier, int(s.State) == 1, s.SimpleAudioVolume) for s in AudioUtilities.GetAllSessions()
            if s.ProcessId not in (0, os.getpid())]


def _mezclar():
    with _candado:
        try:
            antes = leer_volumenes()
            visto = set()
            for quien, suena, volumen in _sesiones_de_sonido():
                ahora = volumen.GetMasterVolume()
                if _debe[0] and suena:
                    # shortcut: dos ventanas del mismo programa con volúmenes distintos quedan iguales; separarlas si alguien lo nota
                    if quien not in antes or abs(ahora - antes[quien] * BAJITO) >= 0.01:      # (si ya estaba bajito por Brooh, vale el que tenía)
                        antes[quien] = ahora
                        _anotar(antes)                                         # primero se anota y luego se baja
                    volumen.SetMasterVolume(antes[quien] * BAJITO, None)
                elif not _debe[0] and quien in antes:
                    visto.add(quien)
                    if abs(ahora - antes[quien] * BAJITO) < 0.01:              # si lo moviste tú, se queda como lo dejaste
                        volumen.SetMasterVolume(antes[quien], None)
            if not _debe[0] and ANTES.exists():
                faltan = {q: v for q, v in antes.items() if q not in visto}    # cerraste ese programa: se arregla cuando vuelva a sonar
                _anotar(faltan) if faltan else ANTES.unlink()
        except Exception as error:
            registro.info("Volumen: no pude cambiar el de los demás: %s", type(error).__name__)


def _anotar(volumenes):
    otro = ANTES.with_suffix(".tmp")                       # entero o nada: a medias se perdería cómo estaban
    otro.write_text(json.dumps(volumenes), encoding="utf-8")
    otro.replace(ANTES)


def empezar():
    """Lo llama main.py. Si la vez pasada Brooh se cerró de golpe con los volúmenes bajos, los regresa."""
    global BAJA
    BAJA = True
    if ANTES.exists():
        threading.Thread(target=_mezclar, daemon=True).start()


def leer_volumenes():
    try:
        datos = json.loads(ANTES.read_text(encoding="utf-8"))
        return {str(q): min(1.0, max(0.0, float(v))) for q, v in datos.items()}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def ventana_al_frente():
    """(título, programa) de la ventana que estás usando. Si es de Brooh, la que está justo detrás."""
    if sys.platform == "darwin":
        from enfoque import ventana_adelante_mac
        return ventana_adelante_mac(detras=True, espera=0.6)[1:]
    if sys.platform != "win32":
        return "", ""
    try:
        import psutil
        from ctypes import wintypes
        user32 = ctypes.WinDLL("user32")
        user32.GetForegroundWindow.restype = user32.GetWindow.restype = wintypes.HWND
        user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
        for funcion in (user32.IsWindowVisible, user32.IsIconic, user32.GetWindowTextLengthW):
            funcion.argtypes = [wintypes.HWND]
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        ventana = user32.GetForegroundWindow()
        for _ in range(400):
            if not ventana:
                break
            pid, largo = wintypes.DWORD(), user32.GetWindowTextLengthW(ventana)
            user32.GetWindowThreadProcessId(ventana, ctypes.byref(pid))
            if pid.value != os.getpid() and largo and user32.IsWindowVisible(ventana) and not user32.IsIconic(ventana):
                programa = psutil.Process(pid.value).name().lower()
                if programa in ("explorer.exe", "textinputhost.exe", "applicationframehost.exe", "systemsettings.exe"):
                    return "", ""                          # el escritorio
                texto = ctypes.create_unicode_buffer(largo + 1)
                user32.GetWindowTextW(ventana, texto, largo + 1)
                return texto.value, programa
            ventana = user32.GetWindow(ventana, 2)         # 2 = la que sigue detrás
    except Exception as error:
        registro.debug("Ventana: %s", type(error).__name__)
    return "", ""


def corto(texto, largo=70):
    texto = " ".join(str(texto).split())
    return texto if len(texto) <= largo else texto[:largo].rsplit(" ", 1)[0] + "…"


def que_estas_viendo():
    """La respuesta a «¿qué estoy viendo?»."""
    hay = que_hay()
    if hay:
        esto = hay[0]
        donde = nombre_del_programa(esto["app"])
        dice = f"«{corto(esto['titulo'])}»" + (f", de {corto(esto['autor'], 40)}" if esto["autor"] else "") + (f", en {donde}" if donde else "")
        return f"Tienes puesto {dice}." if esto["sonando"] else f"Tienes en pausa {dice}."
    titulo = ventana_al_frente()[0]
    if titulo:
        return f"No hay videos ni música. Al frente tienes «{corto(titulo)}»."
    return "No veo ningún video ni música en tu computadora."
