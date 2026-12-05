"""Lo que depende del sistema: ventanas en Mac y la sección 4 (iniciar con Windows / Mac).
(Parte de Brooh: antes vivía en main.py; ver docs/arquitectura.md.)"""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema


def siempre_visible_en_mac(ventana):
    """En Mac: las ventanas 'Tool' se esconden cuando usas otra app y macOS les dibuja una sombra (el
    'óvalo negro' de los bordes de luz). Brooh y sus islas deben quedarse, sin sombra y en TODOS los escritorios."""
    if ES_MAC:
        ventana.setAttribute(Qt.WA_MacAlwaysShowToolWindow, True)
        ventana.setWindowFlag(Qt.NoDropShadowWindowHint, True)
        QTimer.singleShot(0, lambda: en_todos_los_escritorios(ventana))


def permiso_de_pantalla_mac():
    """Mac: para fotografiar la pantalla (Captura) macOS pide «Grabación de pantalla». La primera vez sale
    su ventana de permiso; devuelve True si ya está dado."""
    try:
        import Quartz
        if Quartz.CGPreflightScreenCaptureAccess():
            return True
        Quartz.CGRequestScreenCaptureAccess()
        return False
    except Exception:
        return True                                   # sin el complemento: intentamos igual


def traer_brooh_al_frente():
    """Mac: Brooh vive sin ícono en el Dock; para que un cuadro (ej. la ciudad del clima) salga al frente
    hay que activar la app primero."""
    if not ES_MAC:
        return
    try:
        from AppKit import NSApp
        NSApp.activateIgnoringOtherApps_(True)
    except Exception:
        pass


def en_todos_los_escritorios(ventana):
    """Mac: que la ventana aparezca en todos los escritorios (Spaces) y sobre apps en pantalla completa."""
    if not ES_MAC:
        return
    try:
        import objc
        from AppKit import NSStatusWindowLevel
        vista = objc.objc_object(c_void_p=int(ventana.winId()))
        nsventana = vista.window()
        # 1 = en todos los escritorios, 16 = fija (no se mueve con Mission Control), 256 = sobre pantalla completa
        nsventana.setCollectionBehavior_(1 | 16 | 256)
        nsventana.setLevel_(NSStatusWindowLevel)
        nsventana.setHasShadow_(False)
    except Exception as error:
        registro.info("Mac: no pude poner la ventana en todos los escritorios (%s)", error)


def arriba_de_la_pantalla(pantalla=None):
    """Dónde empieza la pantalla arriba. En Mac, debajo de la barra de menús (ahí no se puede dibujar)."""
    pantalla = pantalla or QGuiApplication.primaryScreen()
    return (pantalla.availableGeometry() if ES_MAC else pantalla.geometry()).top()


#  4. INICIAR CON WINDOWS
# ------------------------------------------------------------------
CLAVE_REGISTRO_INICIO = r"Software\Microsoft\Windows\CurrentVersion\Run"
NOMBRE_INICIO = "Brooh"          # nombre en el registro de Windows (inicio automático)
NOMBRE_INICIO_VIEJO = "Broo"


ARGUMENTO_INICIO_WINDOWS = "--al-iniciar-windows"   # así Brooh sabe que lo abrió Windows al encender


def comando_para_iniciar():
    """El comando que Windows ejecutará al encender la computadora."""
    if getattr(sys, "frozen", False):          # si es el .exe
        return f'"{sys.executable}" {ARGUMENTO_INICIO_WINDOWS}'
    python = Path(sys.executable)
    pythonw = python.with_name("pythonw.exe")  # pythonw = sin ventana negra de consola
    if pythonw.exists():
        python = pythonw
    return f'"{python}" "{ARCHIVO_PRINCIPAL}" {ARGUMENTO_INICIO_WINDOWS}'


def esperar_escritorio(segundos_maximos=90):
    """Al encender la computadora, Brooh arranca antes de que el escritorio esté listo. Si crea sus ventanas
    transparentes en ese momento, lo transparente sale NEGRO. Por eso espera a que existan la barra de tareas
    y el 'pintor de transparencias' de Windows (DWM), y unos segundos más por si acaso."""
    if sys.platform != "win32":
        return
    import ctypes
    inicio = time.time()
    while time.time() - inicio < segundos_maximos:
        barra_lista = bool(ctypes.windll.user32.FindWindowW("Shell_TrayWnd", None))
        transparencias = ctypes.c_int(0)
        try:
            ctypes.windll.dwmapi.DwmIsCompositionEnabled(ctypes.byref(transparencias))
        except (OSError, AttributeError):
            transparencias.value = 1
        if barra_lista and transparencias.value:
            break
        time.sleep(1)
    time.sleep(4)
    registro.info("Escritorio listo después de %.0f s", time.time() - inicio)


AGENTE_MAC = Path.home() / "Library" / "LaunchAgents" / "com.brooh.app.plist"   # "Iniciar con tu Mac"


def inicio_automatico_activo():
    if ES_MAC:
        return AGENTE_MAC.exists()
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_REGISTRO_INICIO) as clave:
            winreg.QueryValueEx(clave, NOMBRE_INICIO)
        return True
    except OSError:
        pass
    # ¿Estaba activado con el nombre viejo? Lo pasamos al nombre nuevo.
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_REGISTRO_INICIO) as clave:
            winreg.QueryValueEx(clave, NOMBRE_INICIO_VIEJO)
        return poner_inicio_automatico(True)
    except OSError:
        return False


def poner_inicio_automatico(activar):
    if ES_MAC:                                  # en Mac: un "LaunchAgent" (lo que usa macOS para abrir apps al entrar)
        try:
            if not activar:
                AGENTE_MAC.unlink(missing_ok=True)
                return True
            if getattr(sys, "frozen", False):
                programa = [sys.executable]
            else:
                programa = [sys.executable, str(ARCHIVO_PRINCIPAL)]
            argumentos = "".join(f"<string>{a}</string>" for a in programa)
            AGENTE_MAC.parent.mkdir(parents=True, exist_ok=True)
            AGENTE_MAC.write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                  '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                                  '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0"><dict>'
                                  '<key>Label</key><string>com.brooh.app</string>'
                                  f'<key>ProgramArguments</key><array>{argumentos}</array>'
                                  '<key>RunAtLoad</key><true/></dict></plist>\n', encoding="utf-8")
            return True
        except Exception:
            registro.exception("No pude cambiar el inicio automático en Mac")
            return False
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_REGISTRO_INICIO, 0, winreg.KEY_SET_VALUE) as clave:
            try:
                winreg.DeleteValue(clave, NOMBRE_INICIO_VIEJO)    # limpiar el nombre viejo
            except FileNotFoundError:
                pass
            if activar:
                winreg.SetValueEx(clave, NOMBRE_INICIO, 0, winreg.REG_SZ, comando_para_iniciar())
            else:
                try:
                    winreg.DeleteValue(clave, NOMBRE_INICIO)
                except FileNotFoundError:
                    pass
        registro.info("Iniciar con Windows: %s", "activado" if activar else "desactivado")
        return True
    except OSError:
        registro.exception("No pude cambiar el inicio automático")
        return False
