"""Lo que depende del sistema: ventanas en Mac y la sección 4 (iniciar con Windows / Mac).
(Parte de Brooh: antes vivía en main.py; ver docs/arquitectura.md.)"""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema


def siempre_visible_en_mac(ventana, arriba=False):
    """En Mac: las ventanas 'Tool' se esconden cuando usas otra app y macOS les dibuja una sombra (el
    'óvalo negro' de los bordes de luz). Brooh y sus islas deben quedarse, sin sombra y en TODOS los escritorios.
    arriba: solo para Brooh, sus islas y su personaje, que van encima hasta de la barra de menús. Las ventanillas no:
    taparían los cuadros de macOS (elegir un archivo, dar un permiso) y Brooh parecería trabado."""
    if ES_MAC:
        ventana.setAttribute(Qt.WA_MacAlwaysShowToolWindow, True)
        ventana.setWindowFlag(Qt.NoDropShadowWindowHint, True)
        QTimer.singleShot(0, ventana, lambda: en_todos_los_escritorios(ventana, arriba))


def ventana_de_mac(ventana):
    """La ventana de macOS (NSWindow) que está detrás de una de Qt. None si no hay: en Windows y en las pruebas sin pantalla."""
    if not ES_MAC or QGuiApplication.platformName() != "cocoa":
        return None
    try:
        import objc
        return objc.objc_object(c_void_p=int(ventana.winId())).window()
    except Exception as error:
        registro.info("Mac: no encontré la ventana (%s)", error)
        return None


def dejar_pasar_clics(ventana, pasan):
    """Mac: que los clics y lo que arrastras atraviesen la ventana (pasan) o que los reciba ella.
    En Windows lo transparente ya deja pasar los clics. macOS también lo hacía, pero desde Sonoma falla: la ventana
    transparente se queda con todos, y no se podía tocar nada debajo. Por eso Brooh lo dice él, según dónde está el mouse.
    Se compara en cada cuadro porque Qt lo cambia por su cuenta al mostrar la ventana."""
    mia = ventana_de_mac(ventana)
    if mia is not None and bool(mia.ignoresMouseEvents()) != pasan:
        mia.setIgnoresMouseEvents_(pasan)


def se_ve_en(ventana, punto):
    """¿Hay algo pintado en ese punto de la ventana? Se dibuja solo ese punto (de 2 a 6 ms). Es lo que Windows mira por su
    cuenta para saber de quién es un clic."""
    imagen = QImage(1, 1, QImage.Format_ARGB32_Premultiplied)
    imagen.fill(Qt.transparent)
    if ventana.rect().contains(punto):
        ventana.render(imagen, QPoint(), QRegion(QRect(punto, QSize(1, 1))), QWidget.DrawChildren)
    return imagen.pixelColor(0, 0).alpha() > 0


def encima_de_su_ventana(ventana, base):
    """Mac: el mini va justo encima de su ventanilla. Mientras la usas, un nivel más arriba, para que tus clics no lo
    escondan detrás; si estás en otra app, en el mismo nivel, para no quedarse solo encima de ella."""
    mia, suya = ventana_de_mac(ventana), ventana_de_mac(base)
    if mia is None or suya is None:
        return
    nivel = suya.level() + int(base.isActiveWindow())
    if mia.level() != nivel:
        mia.setLevel_(nivel)
        mia.orderWindow_relativeTo_(1, suya.windowNumber())           # 1 = encima de


def ventanas_de_mac():
    """Mac: [(pid, dónde está)] de las ventanas que se ven de otras apps, de adelante hacia atrás. Al instante y sin pedir permisos."""
    try:
        import Quartz
        lista = []
        for v in Quartz.CGWindowListCopyWindowInfo(1 | 16, 0) or []:             # 1 = las que se ven, 16 = sin el escritorio
            caja = v["kCGWindowBounds"]
            if v["kCGWindowLayer"] == 0 and v["kCGWindowOwnerPID"] != os.getpid() and v.get("kCGWindowAlpha", 1) > 0 \
                    and caja["Width"] > 60 and caja["Height"] > 60:
                lista.append((int(v["kCGWindowOwnerPID"]), QRect(int(caja["X"]), int(caja["Y"]), int(caja["Width"]), int(caja["Height"]))))
        return lista
    except Exception as error:
        registro.debug("Mac: no pude ver las ventanas (%s)", type(error).__name__)
        return []


_YA_PEDI_PANTALLA = False


def permiso_de_pantalla_mac():
    """Mac: para fotografiar la pantalla (Captura) macOS pide «Grabación de pantalla». La primera vez sale
    su ventana de permiso; devuelve True si ya está dado.
    Se pide UNA vez por sesión: macOS solo aplica el permiso al volver a abrir Brooh, así que pedirlo otra vez
    solo repetía su ventana sin arreglar nada.
    macOS le da el permiso a ESTA copia de Brooh: al actualizar, el interruptor sigue encendido pero ya no vale, y no
    vuelve a preguntar. Por eso cada copia nueva borra primero el permiso viejo."""
    global _YA_PEDI_PANTALLA
    try:
        import Quartz
        if Quartz.CGPreflightScreenCaptureAccess():
            return True
        if not _YA_PEDI_PANTALLA:
            _YA_PEDI_PANTALLA = True
            olvidar_permiso_viejo("ScreenCapture")
            Quartz.CGRequestScreenCaptureAccess()
        return False
    except Exception:
        return True                                   # sin el complemento: intentamos igual


def olvidar_permiso_viejo(cual):
    """Mac: borra el permiso que tenía la copia anterior de Brooh, una sola vez por copia. Solo toca el de Brooh."""
    if not getattr(sys, "frozen", False):
        return
    marca, copia = CARPETA_DATOS / f"permiso_{cual}.txt", str(Path(sys.executable).stat().st_mtime_ns)
    try:
        if marca.exists() and marca.read_text(encoding="utf-8") == copia:
            return
        subprocess.run(["tccutil", "reset", cual, "com.brooh.app"], capture_output=True, timeout=5)
        marca.write_text(copia, encoding="utf-8")
    except (OSError, subprocess.SubprocessError) as error:
        registro.info("Mac: no pude borrar el permiso viejo (%s)", type(error).__name__)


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


def traer_brooh_al_frente(ventana=None):
    """Mac: Brooh vive sin ícono en el Dock; para que un cuadro (ej. la ciudad del clima) salga al frente
    hay que activar la app primero. Con ventana, la pone delante de las demás aunque macOS no quiera activar a Brooh."""
    if not ES_MAC:
        return
    try:
        from AppKit import NSApp
        NSApp.activateIgnoringOtherApps_(True)
        mia = ventana_de_mac(ventana) if ventana is not None else None
        if mia is not None:
            mia.orderFrontRegardless()
    except Exception:
        pass


def en_todos_los_escritorios(ventana, arriba=False):
    """Mac: que la ventana aparezca en todos los escritorios (Spaces) y sobre apps en pantalla completa."""
    nsventana = ventana_de_mac(ventana)
    if nsventana is None:
        return
    try:
        # 1 = en todos los escritorios, 16 = fija (no se mueve con Mission Control), 256 = sobre pantalla completa
        nsventana.setCollectionBehavior_(1 | 16 | 256)
        if arriba:
            nsventana.setLevel_(25)                  # NSStatusWindowLevel: encima de la barra de menús (24)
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
    - Mac: no se cambia. El ícono se guardaría dentro de Brooh.app: eso rompe su firma, y macOS le quita sus permisos."""
    try:
        variante = variante_de(estilo_valido(config.get("estilo")), config.get("tono", "claro"))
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
