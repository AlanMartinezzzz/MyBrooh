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
        QTimer.singleShot(0, ventana, lambda: en_todos_los_escritorios(ventana))


_YA_PEDI_PANTALLA = False


def permiso_de_pantalla_mac():
    """Mac: para fotografiar la pantalla (Captura) macOS pide «Grabación de pantalla». La primera vez sale
    su ventana de permiso; devuelve True si ya está dado.
    Se pide UNA vez por sesión: macOS solo aplica el permiso al volver a abrir Brooh, así que pedirlo otra vez
    solo repetía su ventana sin arreglar nada."""
    global _YA_PEDI_PANTALLA
    try:
        import Quartz
        if Quartz.CGPreflightScreenCaptureAccess():
            return True
        if not _YA_PEDI_PANTALLA:
            _YA_PEDI_PANTALLA = True
            Quartz.CGRequestScreenCaptureAccess()
        return False
    except Exception:
        return True                                   # sin el complemento: intentamos igual


def nadie_en_la_pc(minutos=10):
    """¿La PC está bloqueada, o llevas un rato sin tocarla? Entonces Brooh suelta el micrófono de «Oye Brooh»: nadie más le
    habla por ti, y la PC puede dormirse (Windows no la duerme mientras algo use el micrófono)."""
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class Ultimo(ctypes.Structure):
                _fields_ = [("tamano", wintypes.UINT), ("cuando", wintypes.DWORD)]
            ultimo = Ultimo(ctypes.sizeof(Ultimo), 0)
            ctypes.windll.user32.GetLastInputInfo(ctypes.byref(ultimo))
            if ((ctypes.windll.kernel32.GetTickCount() - ultimo.cuando) & 0xFFFFFFFF) > minutos * 60_000:
                return True
            datos, tamano = ctypes.POINTER(wintypes.LONG)(), wintypes.DWORD()
            wts, SESION_ACTUAL, INFO_EX = ctypes.windll.wtsapi32, wintypes.DWORD(-1), 25
            if not wts.WTSQuerySessionInformationW(None, SESION_ACTUAL, INFO_EX, ctypes.byref(datos), ctypes.byref(tamano)):
                return False
            bloqueada = datos[4] == 0                 # SessionFlags: 0 bloqueada, 1 abierta
            wts.WTSFreeMemory(datos)
            return bloqueada
        if ES_MAC:
            import Quartz
            sesion = Quartz.CGSessionCopyCurrentDictionary() or {}
            return bool(sesion.get("CGSSessionScreenIsLocked")) or \
                Quartz.CGEventSourceSecondsSinceLastEventType(0, 0xFFFFFFFF) > minutos * 60
    except Exception:
        registro.exception("No pude saber si hay alguien en la PC")
        return True                                   # ante la duda, el micrófono se queda cerrado
    return False


def subir_cuadro_de_windows():
    """Pone encima de todo el cuadro de elegir archivos que abrió Brooh: no es de Qt y su clase es «#32770».
    False si todavía no aparece."""
    import ctypes
    from ctypes import wintypes
    u, subidos = ctypes.WinDLL("user32"), []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def revisar(ventana, _):
        proceso, clase = wintypes.DWORD(), ctypes.create_unicode_buffer(16)
        u.GetWindowThreadProcessId(wintypes.HWND(ventana), ctypes.byref(proceso))
        u.GetClassNameW(wintypes.HWND(ventana), clase, 16)
        if proceso.value == os.getpid() and clase.value == "#32770" and u.IsWindowVisible(wintypes.HWND(ventana)):
            SIN_MOVER, SIN_TAMANO, ENCIMA_DE_TODO = 2, 1, wintypes.HWND(-1)
            u.SetWindowPos(wintypes.HWND(ventana), ENCIMA_DE_TODO, 0, 0, 0, 0, SIN_MOVER | SIN_TAMANO)
            subidos.append(ventana)
        return True
    u.EnumWindows(revisar, 0)
    return bool(subidos)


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
    if not ES_MAC or QGuiApplication.platformName() != "cocoa":      # sin pantalla de verdad (en las pruebas), winId no es una ventana de Mac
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


def tomar_candado(segundos=0):
    """Un solo Brooh a la vez: dos se borrarían los datos uno al otro. Devuelve el archivo del candado (se suelta solo
    cuando Brooh se cierra, aunque sea de golpe) o None si ya hay otro Brooh. segundos: cuánto esperar a que termine."""
    candado = open(CARPETA_DATOS / "brooh.lock", "a")
    limite = time.monotonic() + segundos
    while True:
        try:
            if sys.platform == "win32":
                import msvcrt
                msvcrt.locking(candado.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(candado, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return candado
        except OSError:
            if time.monotonic() >= limite:
                candado.close()
                return None
            time.sleep(0.2)


ARGUMENTO_REINICIO = "--reinicio"                    # Brooh se reinició solo: el nuevo espera a que el viejo termine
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


def en_tu_carpeta_de_usuario():
    """¿Brooh usa tu carpeta de usuario real? Las pruebas usan una de mentira y no deben tocar tus accesos directos."""
    import ctypes
    carpeta = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, 0x0028, None, 0, carpeta)      # 0x0028 = CSIDL_PROFILE
    return Path(carpeta.value).resolve() == Path.home().resolve()


def actualizar_iconos_de_accesos(config):
    """El ícono de Brooh fuera de Brooh toma el del estilo.
    - Windows: los accesos directos Brooh.lnk del Escritorio y de Inicio que abren un Brooh.exe (también si lo pruebas
      con probar.bat: el estilo se guarda en la misma carpeta). El ícono se copia a ~/.brooh/iconos (no cambia al
      actualizar Brooh) y luego se avisa al Explorador para que lo vuelva a dibujar (si no, enseña el viejo).
      Nunca crea ni borra accesos. Lo hace PowerShell en segundo plano (no traba).
    - Mac: el ícono de Brooh.app en el Finder, el Launchpad y el Dock (solo la app instalada)."""
    try:
        variante = variante_de(estilo_valido(config.get("estilo")), config.get("tono", "claro"))
        if ES_MAC:
            if getattr(sys, "frozen", False):
                from AppKit import NSImage, NSWorkspace
                app = Path(sys.executable).parents[2]                      # Brooh.app/Contents/MacOS/Brooh
                imagen = NSImage.alloc().initWithContentsOfFile_(str(ruta_icono("png", variante)))
                NSWorkspace.sharedWorkspace().setIcon_forFile_options_(imagen, str(app), 0)
            return
        if sys.platform != "win32" or not en_tu_carpeta_de_usuario():
            return
        icono = ""                                          # Estándar: el mismo ícono del .exe
        if VARIANTES[variante]["sufijo"]:
            origen = ruta_icono("ico", variante)
            destino = CARPETA_DATOS / "iconos" / origen.name
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(origen, destino)
            icono = f"{destino},0"
        # Las rutas van en variables de entorno (no dentro del comando): así un apóstrofo en tu nombre de usuario
        # no rompe nada
        comando = ("$w = New-Object -ComObject WScript.Shell; "
                   "foreach ($d in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))) {"
                   " $r = Join-Path $d 'Brooh.lnk'; if (Test-Path -LiteralPath $r) { $l = $w.CreateShortcut($r);"
                   " $i = if ($env:BROOH_ICONO) { $env:BROOH_ICONO } else { $l.TargetPath + ',0' };"
                   " if ([IO.Path]::GetFileName($l.TargetPath) -eq 'Brooh.exe' -and $l.IconLocation -ne $i) {"
                   " $l.IconLocation = $i; $l.Save() } } }")
        entorno = dict(os.environ, BROOH_ICONO=icono)
        proceso = subprocess.Popen(["powershell", "-NoProfile", "-NonInteractive", "-Command", comando], env=entorno,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        def avisar_al_explorador():
            proceso.wait()
            import ctypes
            ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x0000, None, None)   # SHCNE_ASSOCCHANGED: redibuja íconos
        threading.Thread(target=avisar_al_explorador, daemon=True).start()
    except Exception:
        registro.exception("No pude cambiar el ícono de los accesos directos")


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
