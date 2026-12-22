"""
BROOH - tu compañero de escritorio.

ÍNDICE (busca el título con Ctrl+F Para que no me pierda como programador):
    1. AJUSTES ............. tamaños, colores, formatos (lo que puedes cambiar)
    2. UTILIDADES .......... funciones pequeñas de matemáticas y posiciones
    3. CONFIGURACIÓN ....... guardar y cargar las preferencias del usuario
    4. INICIAR CON WINDOWS . registro de Windows
    5. REGISTRO Y DEPURACIÓN  archivo brooh.log y modo depuración
    6. HERRAMIENTAS PDF .... convertir, unir, dividir, rotar, imágenes y contraseña
    7. LA VENTANA DE BROOH . clase Brooh: animación, dibujo, botones, mouse
    8. LA VENTANILLA ....... 3er modo de Brooh: opciones a la izquierda, resultado a la derecha
    9. ISLA DE ESTUDIO ..... Pomodoro + música (Spotify) pegado arriba; se enrolla como persiana

MODO DEPURACIÓN: abre Brooh con probar.bat (o con la variable BROOH_DEPURAR=1).
    - Muestra en la consola (la ventana negra) todo lo que pasa. Brooh se ve normal.
    - Para ver además las zonas clicables marcadas en rojo: BROOH_ZONAS=1 (ver probar.bat).
    - Todo queda guardado en C:\\Users\\<tú>\\.brooh\\brooh.log
"""

# ARCHIVOS (Beta v3: main.py se dividió; cada uno importa a los de arriba, nunca al revés):
#   comun.py               Lo que usan todos los archivos de Brooh: las librerías de Python y de Qt, y la carpeta del programa.
#   ajustes.py             Sección 1: tamaños, tiempos, versión, archivos de datos, formatos y el inventario de herramientas.
#   utilidades.py          Secciones 2 y 5: matemáticas pequeñas, posiciones de la pantalla y la barra, y el registro (brooh.log).
#   temas.py               Los colores de Brooh: temas, estilos, aplicar_tema(), color_ventana() y la calidez de la noche.
#   sistema.py             Lo que depende del sistema: ventanas en Mac y la sección 4 (iniciar con Windows / Mac).
#   config.py              Sección 3: cargar y guardar la configuración (~/.brooh/config.json).
#   herramientas_pdf.py    Sección 6: convertir, unir, dividir, rotar, firmar, aligerar PDF y el hilo de trabajo.
#   dibujos.py             Sección 6b: dibujos compartidos (íconos, ojos de Brooh, vidrio).
#   sonidos.py             Los sonidos de Brooh (clics hechos con matemáticas).
#   captura.py             Captura inteligente: recortar la pantalla y leer su texto (OCR).
#   enfoque.py             Modo enfoque (luz por hora, sesión, distracciones) y tu progreso.
#   islas.py               Sección 9: las islas (música, clima, rendimiento, modo juego).
#   ventanas.py            Las ventanas de vidrio de Brooh: la base (VentanaPintada), el Manual y los Ajustes.
#   bienvenida.py          La bienvenida (primera vez y políticas).
#   ventanilla.py          Sección 8: la ventanilla, el 3er modo de Brooh.
#   ventana_brooh.py       Sección 7: la ventana de Brooh (clase Brooh).
#   presentador.py         La pantallita de Brooh con sus puñitos: saluda, se despide y da el recorrido.
#   recorrido.py           El recorrido contado como un juego retro.
#   actor.py               Brooh en persona: saluda al entrar, viaja a las ventanillas y se despide.
#   main.py                arranque: bienvenida, saludo y Brooh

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
from islas import *
from ventanas import *
from cuadros import cuadro_aviso
from bienvenida import *
from ventanilla import *
from ventana_brooh import *
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema


# ------------------------------------------------------------------
#  ARRANQUE
# ------------------------------------------------------------------


if __name__ == "__main__":
    preparar_registro()
    print("Iniciando Brooh" + ("  [modo depuración]" if MODO_DEPURACION else ""))
    candado = tomar_candado(30 if ARGUMENTO_REINICIO in sys.argv else 0)     # se suelta solo al cerrarse Brooh
    if candado is None:
        registro.info("Ya hay un Brooh abierto: este se cierra")
        if ARGUMENTO_INICIO_WINDOWS not in sys.argv:
            app = QApplication(sys.argv)
            cargar_fuentes()
            config_inicial = cargar_config()
            aplicar_tema(estilo=config_inicial.get("estilo"), tono=config_inicial.get("tono"))
            cuadro_aviso("Ya estoy abierto", "¿No me ves? Toca mi ícono " + ("en la barra de menús." if ES_MAC else "junto al reloj."))
        sys.exit()
    if ARGUMENTO_INICIO_WINDOWS in sys.argv:   # lo abrió Windows al encender: esperar a que el escritorio esté listo
        esperar_escritorio()
    if inicio_automatico_activo():             # actualiza el comando guardado (los viejos no esperaban)
        poner_inicio_automatico(True)
    config_inicial = cargar_config()
    if config_inicial.get("escala", "estandar") != "estandar":   # tamaño de Brooh: se fija ANTES de crear la app
        os.environ["QT_SCALE_FACTOR"] = str(factor_de_escala(config_inicial["escala"]))
    if os.name == "nt":                       # la barra de tareas muestra a Brooh como Brooh, no como «python»
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Brooh.Brooh")
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)   # sigue vivo aunque cierres el selector de archivos
    cargar_fuentes()                           # las letras de los estilos (fuentes/)
    aplicar_tema(estilo=config_inicial.get("estilo"), tono=config_inicial.get("tono"))   # el estilo desde la intro
    calentar_letras()                          # para que la primera ventana no se congele buscando un símbolo
    app.setWindowIcon(icono_del_estilo())      # el ícono del estilo en todas las ventanas (también en Mac)
    actualizar_iconos_de_accesos(config_inicial)   # Windows: los accesos directos con el ícono del estilo
    reinicio_de_estilo = ARGUMENTO_APARIENCIA in sys.argv   # se reinició por un estilo nuevo (sin intro, a Ajustes)
    if ES_MAC:                                 # en Mac: sin ícono en el Dock (vive arriba, como en Windows)
        try:
            from AppKit import NSApp, NSApplicationActivationPolicyAccessory
            NSApp.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
        except Exception:
            pass
    vivo = {}                                  # aquí queda Brooh cuando termina de construirse

    def ofrecer_ia(espera=1800):
        quiere_ia = getattr(vivo.get("politicas"), "quiere_ia", False)   # en la bienvenida dijo «Sí» a Brooh IA
        gmail = "gmail" in getattr(vivo.get("politicas"), "google", ())  # y eligió conectar su Gmail

        def conectar():                                                # primero Gmail (espera tu respuesta), luego la IA
            if gmail:
                vivo["brooh"].correo.pedir_cuenta()
            if quiere_ia:
                vivo["brooh"].abrir_ia()
        if not vivo["brooh"].config.get("recorrido_visto"):            # la primera vez: el recorrido (y luego la IA)
            recorrer = lambda: vivo["brooh"].ver_recorrido(conectar if quiere_ia or gmail else None)
            QTimer.singleShot(espera, recorrer) if espera else recorrer()
        elif quiere_ia or gmail:
            QTimer.singleShot(2200, conectar)
        if reinicio_de_estilo:
            QTimer.singleShot(500, vivo["brooh"].abrir_apariencia)

    def arrancar():
        vivo["brooh"] = brooh = Brooh()
        if config_inicial.get("intro", True) and not reinicio_de_estilo and ventana_en_pantalla_completa() is None \
                and not brooh.al_lado():                       # en un costado aparece ya en su lugar, sin la maleta
            if brooh.config.get("recorrido_visto"):
                brooh.actor.entrar(ofrecer_ia)  # saluda y se va a su casa
            else:                              # la primera vez: saluda y de ahí mismo te enseña a usarlo
                brooh.actor.entrar(lambda: ofrecer_ia(0), te_enseña=True)
        else:
            brooh.show()
            ofrecer_ia()

    if config_inicial.get("politicas") != POLITICAS_VERSION:    # la primera vez: aceptar las políticas (una sola vez)
        from types import SimpleNamespace
        sonidos = Sonidos(config_inicial)
        vivo["politicas"] = VentanaPoliticas(SimpleNamespace(config=config_inicial, pintar_interruptor=None,
                                                             sonar=sonidos.sonar), arrancar)
        vivo["politicas"].mostrar()
    else:
        arrancar()
    sys.exit(app.exec())
