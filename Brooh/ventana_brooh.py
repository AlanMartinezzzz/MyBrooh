"""Sección 7: la ventana de Brooh (clase Brooh).
(Parte de Brooh: antes vivía en main.py; ver docs/arquitectura.md.)"""
import functools
import gc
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
from cuadros import Cuadro, cuadro_aviso, cuadro_si_no, cuadro_texto
from bienvenida import *
from ventanilla import *
from materiales import *
from actualizaciones import HiloActualizacion, HiloInstalar, carpeta_instalada, lanzar_cambio, se_puede_actualizar
from ayuda import GloboAyuda, PANTALLA_A_DEMO
from recorrido import Recorrido, letras_de, medida_dialogo, pintar_dialogo, LETRAS_SEG
from seguridad import abrir_enlace_seguro
from actor import Actor
from mini_brooh import MiniBrooh
from shiboken6 import delete as destruir
from celular import VentanaCelular
from correo import Correo
import despertar
from costado import Costado, DENTRO_ANCHO
from comandos import Comandos
from ventana_libreta import VentanaLibreta
from herramientas_pdf import _HILOS_VIVOS
from islas import _FOCOS
from temas import _mezcla
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema


# ------------------------------------------------------------------
#  7. LA VENTANA DE BROOH
# ------------------------------------------------------------------
CAPITULO_DE_PANTALLA = {"pdf": "Herramientas PDF", "enfoque": "Modo enfoque", "captura": "Captura inteligente",
                        "correo": "Correo", "islas": "Las islas", "opciones": "Ajustes"}


def a_escala_de_islas(medir):
    """Las islas se miden en grande y se ven a ESCALA_ISLAS. Al dibujarlas, el pintor ya va encogido (encoger_islas) y
    esto devuelve la medida grande; a los demás (el mouse, la máscara) les da el lugar que ocupan en la ventana."""
    @functools.wraps(medir)
    def medida(self):
        if self.midiendo_islas:
            return medir(self)
        self.midiendo_islas = True
        try:
            grande = medir(self)
        finally:
            self.midiendo_islas = False
        ver = self.encoger_islas().mapRect
        if isinstance(grande, dict):
            return {zona: ver(caja) for zona, caja in grande.items()}
        return tuple(map(ver, grande)) if isinstance(grande, tuple) else ver(grande)
    return medida


class Brooh(Costado, QWidget):
    """
    La ventana de Brooh. Tiene tres modos:
    - DORMIDO:    un trapecio pequeño pegado arriba de la pantalla.
    - DESPIERTO:  una pantalla con sus ojos y una barra de botones.
    - VENTANILLA: al darle archivos se transforma en una ventana para trabajar (clase Ventanilla, sección 8).
    La variable que manda es self.apertura: 0 = dormido, 1 = despierto (y todo lo de en medio es la animación).
    """

    # ======================================================
    #  7.1 Arranque
    # ======================================================
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        siempre_visible_en_mac(self)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        siempre_visible_en_mac(self)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setFixedSize(VENTANA_ANCHO, VENTANA_ALTO)

        self.config = cargar_config()
        self.inicio_con_windows = inicio_automatico_activo()

        # Fuentes (se crean una sola vez para no gastar tiempo al dibujar)
        self.fuente_texto = fuente("texto", 8)            # las letras del estilo (temas.py → fuente())
        self.fuente_negrita = fuente("texto", 8, QFont.DemiBold)
        self.fuente_titulo = fuente("titulo", 9, QFont.Bold)
        self.fuente_z = [QFont(FUENTE_UI, 9, QFont.Bold), QFont(FUENTE_UI, 12, QFont.Bold)]

        # Las imágenes de Brooh de cada estilo se cargan la primera vez que se usan (ver imagenes_del_estilo)
        carpeta_img = CARPETA / "frames"
        self.imagenes = {}
        if self.config["tema"] not in TEMAS:
            self.config["tema"] = "oscuro"
        self.cambiar_tema_pendiente = False    # el tema cambia justo cuando Brooh cierra los ojos
        self.usar_tema(self.config["tema"])
        # La silueta sirve para que los clics fuera de la pantalla pasen a las ventanas de abajo
        silueta = QImage(str(carpeta_img / "despierto_silueta.png"))
        if not silueta.isNull():
            silueta = silueta.scaled(LIENZO_ANCHO, LIENZO_ALTO)
            self.region_despierto = QRegion(QBitmap.fromImage(silueta.createAlphaMask())).translated(int(LIENZO_X), 0)
        else:
            self.region_despierto = QRegion(int(LIENZO_X), 0, LIENZO_ANCHO, LIENZO_ALTO)

        # --- Animación ---
        self.tiempo = 0.0                  # segundos desde que abrió Brooh (para respirar, flotar, etc.)
        self.ms_paso = MS_POR_PASO         # cada cuánto corre paso_de_animacion(); dormido y quieto, más lento
        self.movian = []                   # los valores de SE_MUEVEN en el paso anterior
        self.pasos = 0                     # cuántas veces ha corrido paso_de_animacion()
        self.apertura = 0.0                # 0 = dormido ... 1 = despierto
        self.velocidad_apertura = 0.0      # qué tan rápido cambia la apertura (para el efecto resorte)
        self.abierto = False               # ¿debería estar despierto ahora?
        self.ms_para_dormir = 0            # cuenta regresiva antes de dormirse
        self.ms_mantener_abierto = 0       # tiempo extra despierto (por ejemplo, tras terminar un PDF)
        self.abierto_por_clic = False      # para el modo "despertar con clic"
        self.cuadro_parpadeo = None        # None = ojos abiertos; 0..3 = parpadeando
        self.ms_en_cuadro = 0
        self.ms_para_parpadear = random.randint(*MS_ENTRE_PARPADEOS)
        self.doble_parpadeo = False        # a veces parpadea dos veces seguidas (se ve más vivo)
        self.mirada_x = self.mirada_y = 0.0            # hacia dónde miran (de -1 a 1), con resorte
        self.vel_mirada_x = self.vel_mirada_y = 0.0
        self.vistazo = (0.0, 0.0)          # una miradita a un lado cuando no mueves el mouse
        self.ms_para_vistazo = 2500
        self._mascara_actual = None

        # --- Qué se ve en la pantalla ---
        self.pantalla = "inicio"           # inicio, pdf, opciones, pronto, aviso
        self.aviso = ("", "")              # mensaje corto: (título, detalle)
        self.ms_aviso = 0
        self.herramienta_pronto = None     # la herramienta "próximamente" que se está mostrando
        self.zona_bajo_mouse = None        # qué botón/zona tiene el mouse encima
        self.brillo = {}                   # zona -> 0..1, qué tan iluminado está un botón (animado)
        self.sacudida = {}                 # zona -> 0..1, botones que se sacuden ("todavía no")

        # --- Herramientas PDF (el trabajo de verdad se hace en la ventanilla, sección 8) ---
        self.carpeta_ultimo_pdf = None     # la carpeta del último archivo creado
        self.ventanilla = None                 # Brooh en modo ventanilla (si está abierta)
        QTimer.singleShot(1500, lambda: self.encender_musica(self.config["musica"]))
        # --- Tu música (Spotify...) en Brooh dormido y despierto ---
        self.musica = {"disponible": None}     # lo que está sonando (lo llena LectorMusica)
        self.musica_hora = time.monotonic()
        self.portada_musica = None
        self.ultima_vez_sonando = 0.0
        self.islas_fuera = set()               # las que Brooh trae en la mano o en su maleta (actor.py)
        self.midiendo_islas = False            # dibujando o midiendo las islas, en su tamaño grande
        self.alas = 0.0                        # dormido: las alitas de música (0 = escondidas, 1 = afuera)
        self.panel_musica = 0.0                # despierto: el panel de música junto a los ojos
        self.volumen = VolumenMusica()
        self.nivel_volumen, self.silenciado = None, False
        self.ms_leer_volumen = 0
        self.lector_musica = None
        self.ventana_libreta = None
        self.ventana_celular = None
        self.ventana_ajustes = None
        self.saliendo = False                  # Brooh se está cerrando: ya no se encienden lectores nuevos
        QApplication.instance().aboutToQuit.connect(self.marcar_salida)   # (va primero: antes que los apagados)
        self.en_pantalla_completa = False      # hay un video/juego en pantalla completa en el monitor de Brooh
        self.ventana_arriba = False            # una ventana (Chrome, Word...) usa la parte de arriba donde van las islas
        self.revelar_hasta = 0.0               # modo discretas: las islas se ven hasta esta hora (mouse arriba)
        self.rayitas = 0.0                     # 0 = islas normales; 1 = guardadas en rayitas
        # --- Botones rápidos junto al mando (▴ enrollar, islas, no molestar) ---
        self.rapidos = 0.0                     # 0 = escondidos, 1 = afuera (salen al acercar el mouse)
        self.enrollado_k = 1.0 if self.config.get("enrollado") else 0.0   # animación de enrollarse (con resorte)
        self.vel_enrollado = 0.0
        self.sonidos = Sonidos(self.config)
        self.actor = Actor(self)               # él en persona: saluda, viaja a las ventanillas y se despide
        self.ojos_k = 1.0                      # sus ojos aquí arriba: 0 = anda fuera, 1 = en casa
        self.lugares_ojos = {}                 # imagen: (dónde están sus ojos cerrados, su ancho)
        self.ojos_titulo = 0.0                 # 0 = en medio de la pantalla, 1 = chiquitos junto al título
        self.pantalla_vista, self.entrada_k, self.entrada_lado = "inicio", 1.0, 1      # el contenido de cada pantalla entra deslizándose
        self.marca_x, self.marca_vel, self.marca_k = 0.0, 0.0, 0.0      # la rayita de luz bajo la herramienta abierta
        self.guardado = 0.0                    # islas guardadas: 0 = abajo, 1 = enrolladas arriba (con resorte)
        self.vel_guardado = 0.0
        # --- Modo enfoque ---
        self.enfoque = leer_enfoque()               # lo que has hecho en modo enfoque (memoria por tema)
        self.enfoque_minutos = 60                   # duración elegida en la pantalla "¿Qué vas a hacer?"
        self.cierre_enfoque = None                  # al terminar una sesión: {tema, clave, minutos} para "¿en qué te quedaste?"
        self.sesion = None                          # la sesión de enfoque que está corriendo (vive aquí, con tus islas)
        self.aviso_distraccion = None               # la tarjeta "TikTok no es Cálculo" (se crea la primera vez)
        self.anillo_visto, self.ms_luz = 0.0, 0
        self.ms_guino, self.rebote, self.perillas = 0, {}, {}   # guiño, rebote de los botones, interruptores
        self.vis_iniciar, self.reproducir_al_abrir = 0.0, 0.0   # isla "Abrir Spotify" (cuando cierras la música)
        self.anchos_vistos = {}                     # el ancho de cada isla (se anima al cambiar de vista)
        self.altos_vistos = {}
        self.isla_vista, self.ms_vista = None, 0    # la barrita − Poco/Normal/Mucho + bajo la isla del mouse
        self.vis_enf, self.ext_enf, self.enf_abierta, self.ms_cerrar_enf = 0.0, 0.0, False, 0   # la isla de enfoque
        self.tema_borrado, self.ms_deshacer = None, 0       # por si borraste un tema sin querer
        self.ms_feliz = 0                      # Brooh feliz un ratito
        self.hada_ms = -1                      # la hadita que distrae a Brooh (-1 = no está)
        self.ms_quieto, self.pos_quieto, self.ms_sin_hada = 0, None, 0
        self.campo_enfoque = CampoTarea(self)       # "¿Qué vas a hacer?" y "¿En qué te quedaste?"
        self.campo_enfoque.hide()
        self.campo_enfoque.setMaxLength(90)
        self.campo_enfoque.returnPressed.connect(self.enter_en_enfoque)
        self.campo_enfoque.cancelar.connect(self.salir_de_enfoque)
        self.campo_enfoque.textChanged.connect(self.al_escribir_enfoque)
        # --- Captura inteligente ---
        self.recorte = None
        # --- Brooh IA (vive en brooh_ia.py; se carga la primera vez que la abres) ---
        self.ia = None
        self.atajo_ia = self.comandos = None
        QTimer.singleShot(4000, self.preparar_atajo_ia)
        self.correo = Correo(self)
        self.copiados = []                     # portapapeles con memoria (solo mientras Brooh está abierto)
        self.desde_copiado = 0
        self.ms_recopiado, self.recopiado = 0, None
        QGuiApplication.clipboard().dataChanged.connect(self.al_copiar)
        # --- Progreso y vida de Brooh ---
        self.progreso = leer_json(ARCHIVO_PROGRESO, {"enfoque": {}, "hechas": {}, "xp": 0})
        self.panel_tablero = 0.0               # el tablero al despertar (0..1)
        self.burbuja = None                    # lo que Brooh está diciendo: {"texto", "desde", "hasta"}
        self.ultima_burbuja = 0.0
        self.confeti = []                      # papelitos de colores (cuando terminas algo)
        self.respirar_desde = 0.0              # pantalla "Respira conmigo"
        self.ms_animo = 90 * 60 * 1000         # cada hora y media, si hay pendientes, Brooh te anima un poquito
        self.ms_charla = random.randint(6, 12) * 60 * 1000     # de vez en cuando dice algo, para sentirse vivo
        QTimer.singleShot(4500, lambda: self.actor.ocupado or self.saludar())     # si entra con su maleta, lo dice él al terminar
        QTimer.singleShot(15000, lambda: self.buscar_actualizacion(manual=False))
        self.oculto = 0.0                      # 0 = se ve; 1 = escondido (por la pantalla completa)
        self.golpe = 0.0                       # "Al ritmo": qué tan fuerte está sonando (0 a 1, suavizado)
        self.bombo, self.bombos_vistos = 0.0, 0    # cada bombo de la canción: 1 y se apaga (las ondas de los bordes)
        self.lector_bajos = None               # escucha los bajos de tus bocinas (bajos.py)
        self.hora_golpe = 0.0
        self.mini = 0.0                        # "Al ritmo" dormido: la isla de música a la izquierda (0 a 1)
        self.isla_musica_abierta = False       # la isla de música: compacta (False) o extendida (True)
        self.extension = 0.0                   # animación de compacta (0) a extendida (1)
        self.ms_cerrar_isla = 0                # se cierra sola si quitas el mouse un ratito
        self.fuente_isla = fuente("texto", 11, QFont.DemiBold)
        # --- Isla Hoy (hora, fecha y clima) ---
        self.vis_hoy = 0.0                     # 0 = escondida, 1 = afuera
        self.hoy_abierta = False
        self.ext_hoy = 0.0                     # compacta (0) -> extendida (1)
        self.ms_cerrar_hoy = 0
        self.clima = {}
        self.lector_clima = None
        self.fuente_hoy = fuente("texto", 9, QFont.DemiBold)
        self.fuente_reloj = fuente("numero", 20, QFont.DemiBold)
        formato = QLocale.system().timeFormat(QLocale.ShortFormat)
        self.doce_horas = "a" in formato.lower()                     # tu Windows usa AM/PM
        QTimer.singleShot(1800, lambda: self.encender_hoy(self.config["hoy"]))
        # --- Isla Rendimiento y Modo juego ---
        self.vis_rend = 0.0
        self.rend_abierta = False
        self.ext_rend = 0.0
        self.ms_cerrar_rend = 0
        self.rendimiento = {}
        self.lector_rendimiento = None
        self.lector_fps = None
        self.barra_juego = None
        self.descarga_pm = None
        QTimer.singleShot(2100, lambda: self.encender_rendimiento(self.config["rendimiento"] or self.config["modo_juego"]))
        QTimer.singleShot(2400, lambda: self.encender_juego(self.config["modo_juego"], preguntar=False))
        self.lenta_seguidas, self.aviso_lenta, self.minutos_pc = 0, -AVISO_LENTA_CADA, 0
        self.reloj_pc = QTimer(self, interval=60_000)          # cada minuto: ¿tu PC va lenta?
        self.reloj_pc.timeout.connect(self.vigilar_pc)
        self.reloj_pc.start()
        self.ms_volumen_abierto = 0            # "Al ritmo": el volumen se abre al pasar por la bocina
        self.arrastrando_archivos = False
        self.punto_arrastre = QPointF()        # dónde va lo que arrastras (para saber en qué mitad está)
        self.dialogo_abierto = False

        # --- Mouse ---
        self.mouse_presionado = False
        self.zona_presionada = None
        self.punto_presionado = QPointF().toPoint()
        self.posicion_al_presionar = self.pos()
        self.moviendo_ventana = False

        self.aplicar_posicion()
        self.actualizar_mascara()
        self.crear_bandeja()

        self.hora_cuadro = 0.0                            # cuándo se dibujó por última vez
        self.reloj = QTimer(self)
        self.reloj.setTimerType(Qt.PreciseTimer)          # el reloj normal de Windows va de 15 en 15 ms: daba tirones
        self.reloj.timeout.connect(self.paso_de_animacion)
        self.reloj.start(self.ms_paso)
        # Python limpia la memoria en el hilo que sea, y borrar una ventana fuera del principal cierra el programa de golpe:
        # aquí solo limpia este hilo, cada 30 segundos (tarda unos 28 ms)
        gc.disable()
        self.reloj_memoria = QTimer(self)
        self.reloj_memoria.timeout.connect(gc.collect)
        self.reloj_memoria.start(30_000)
        registro.info("Brooh listo%s", " (modo depuración)" if MODO_DEPURACION else "")

    # ======================================================
    #  7.2 Bandeja del sistema (el ícono junto al reloj)
    # ======================================================
    def crear_bandeja(self):
        self.bandeja = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        icono = icono_del_estilo()          # el logo del estilo elegido (diseño/generar_icono.py)
        self.bandeja = QSystemTrayIcon(icono, self)
        self.bandeja.setToolTip(f"Brooh {NOMBRE_VERSION}")
        self.menu_bandeja = QMenu()
        self.menu_bandeja.addAction("Mostrar / ocultar Brooh", self.alternar_visible)
        self.menu_bandeja.addAction("Ver el recorrido", self.ver_recorrido)
        self.menu_bandeja.addAction("Salir", lambda: self.accion("salir"))
        self.bandeja.setContextMenu(self.menu_bandeja)
        self.bandeja.activated.connect(self.al_clic_bandeja)
        self.bandeja.show()

    def al_clic_bandeja(self, motivo):
        if motivo == QSystemTrayIcon.Trigger:
            self.alternar_visible()

    def alternar_visible(self):
        if self.ventanilla is not None:        # si Brooh está en modo ventanilla, la muestra
            self.ventanilla.mostrar()
            return
        if self.isVisible():
            self.ocultar_en_bandeja()
        else:
            self.aplicar_posicion()
            self.show()
            self.reloj.start(self.ms_paso)

    def ocultar_en_bandeja(self):
        if self.bandeja is None:
            return   # sin bandeja no se puede ocultar (así nunca lo pierdes)
        self.hide()
        self.reloj.stop()
        self.bandeja.showMessage("Brooh", f"Sigo aquí, {DONDE_ESTA_EL_ICONO}.",
                                 QSystemTrayIcon.Information, 3000)

    # ======================================================
    #  7.3 Posición en la pantalla
    # ======================================================
    def lugar(self):
        lugar = self.config.get("lugar", "arriba")
        return lugar if lugar in ("izquierda", "derecha") else "arriba"

    def al_lado(self):
        return self.lugar() != "arriba"

    def area_lado(self):
        """Lo que queda libre del monitor: sin la barra de tareas ni el Dock, aunque estén en ese costado."""
        return QGuiApplication.primaryScreen().availableGeometry()

    def aplicar_posicion(self):
        if self.al_lado():
            self.aplicar_posicion_lado()
            return
        self.setFixedSize(VENTANA_ANCHO, VENTANA_ALTO)
        monitor = QGuiApplication.primaryScreen().geometry()
        if self.config["mover_libre"] and self.config["posicion"]:
            x = int(self.config["posicion"][0] - VENTANA_ANCHO // 2)
            y = int(self.config["posicion"][1])
        else:
            x = monitor.center().x() - VENTANA_ANCHO // 2
            y = arriba_de_la_pantalla() + self.margen_superior()
        self.mover_dentro_de_pantalla(x, y)

    def mover_dentro_de_pantalla(self, x, y):
        todo = QGuiApplication.primaryScreen().virtualGeometry()
        # los lados transparentes de la ventana pueden salirse de la pantalla (así Brooh llega hasta la orilla)
        x = min(max(x, todo.left() - int(LIENZO_X)), todo.right() - VENTANA_ANCHO + 1 + int(LIENZO_X))
        y = min(max(y, todo.top()), todo.bottom() - VENTANA_ALTO + 1)
        self.posicion_deseada = QPoint(x, y)          # dónde DEBE estar (Mac a veces la empuja; ver paso_de_animacion)
        self.move(x, y)

    def centrar(self):
        self.config["posicion"] = None
        guardar_config(self.config)
        monitor = QGuiApplication.primaryScreen().geometry()
        self.mover_dentro_de_pantalla(monitor.center().x() - VENTANA_ANCHO // 2, arriba_de_la_pantalla() + self.margen_superior())

    def flota(self):
        """En Original todo Brooh flota: baja la ventana entera. En las demás cuelga de la orilla y solo flotan sus islas."""
        return MATERIAL_ACTUAL == "laca"

    def margen_superior(self):
        return MARGEN_SUPERIOR + (SEPARACION if self.flota() else 0)

    def arriba_islas(self):
        return 0 if self.flota() else SEPARACION

    # ======================================================
    #  7.3b Tema claro / oscuro
    # ======================================================
    def usar_tema(self, nombre=None):
        """Cambia colores e imágenes al estilo elegido (con la calidez de la hora). El estilo decide si es claro u
        oscuro, así que 'nombre' ya no importa (se deja para no romper a quien lo llame)."""
        estilo = estilo_valido(self.config.get("estilo", "original"))
        self.config["estilo"] = estilo
        aplicar_tema(estilo=estilo, tono=self.config.get("tono", "claro"))
        nombre = self.config["tema"] = TEMA_ACTUAL
        self.luz_brooh = self.luz_actual()
        if self.config.get("brooh_calido", True):
            aplicar_calidez(nombre, self.luz_brooh[9])
        self.preparar_imagenes()
        self.update()

    def luz_actual(self):
        """La franja de luz que se usa ahora: la de la sesión (fija), la que elegiste, o la de la hora."""
        sesion = getattr(self, "sesion", None)
        if sesion is not None:
            return franja(sesion.luz)
        eleccion = self.config.get("luz_enfoque", "auto")
        return franja(None if eleccion == "auto" else eleccion)

    def preparar_imagenes(self):
        """Nitidez: las imágenes se reducen UNA vez al tamaño exacto de tu pantalla (con buen filtro), así se
        dibujan pixel por pixel en vez de estirarse en cada cuadro. De noche, sus ojitos se tiñen cálidos."""
        tema = self.config["tema"]
        dpr = max(1.0, self.devicePixelRatioF())
        self._dpr_imagenes = dpr
        calidez = self.luz_brooh[9] if (tema == "oscuro" and self.config.get("brooh_calido", True)) else 0.0

        def ajustar(imagen, ancho, alto, tinte=0.0):
            if imagen.isNull():
                return imagen
            nueva = imagen.scaled(int(round(ancho * dpr)), int(round(alto * dpr)), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            if tinte > 0:
                pintor = QPainter(nueva)
                pintor.setCompositionMode(QPainter.CompositionMode_SourceAtop)
                pintor.fillRect(nueva.rect(), QColor(255, 172, 112, int(150 * tinte)))
                pintor.end()
            nueva.setDevicePixelRatio(dpr)
            return nueva
        imagenes = self.imagenes_del_estilo()
        self.img_dormido = ajustar(imagenes["dormido"], 120, 54)
        self.img_dormido_ojos = ajustar(imagenes["dormido_ojos"], 120, 54, calidez)
        self.img_dormido_vivo = ajustar(imagenes["dormido_vivo"], 120, 54 * max(1, imagenes["dormido_vivo"].height() // 108))
        self.img_despierto = ajustar(imagenes["despierto"], LIENZO_ANCHO, LIENZO_ALTO)
        self.img_lado = ajustar(imagenes["lado"], LADO_ANCHO, LADO_ALTO)            # su aparato del costado
        self.img_lado_ojos = ajustar(imagenes["lado_ojos"], LADO_ANCHO, LADO_ALTO, calidez)
        self.img_lado_vivo = ajustar(imagenes["lado_vivo"], LADO_ANCHO, LADO_ALTO)
        self.img_lado_despierto = ajustar(imagenes["lado_despierto"], *LIENZO_LADO)

    def imagenes_del_estilo(self):
        """Las 3 imágenes de Brooh del estilo actual (cada estilo tiene las suyas, hechas con los scripts de
        diseño/). Si falta alguna, usa la de Estándar para que Brooh nunca se quede sin cuerpo."""
        if VARIANTE_ACTUAL not in self.imagenes:
            carpeta_img = CARPETA / "frames"
            sufijo = datos_variante()["sufijo"]
            imagenes = {}
            for nombre, archivo in (("dormido", "dormido_base"), ("dormido_ojos", "dormido_ojos"),
                                    ("despierto", "despierto_base"), ("lado", "lado_base"), ("lado_ojos", "lado_ojos"),
                                    ("lado_despierto", "lado_despierto")):
                img = QPixmap(str(carpeta_img / f"{archivo}{sufijo}.png"))
                if img.isNull() and sufijo:
                    registro.warning("No encontré %s%s.png; uso la de Estándar", archivo, sufijo)
                    img = QPixmap(str(carpeta_img / f"{archivo}.png"))
                if img.isNull():
                    registro.warning("No encontré la imagen '%s' en %s", nombre, carpeta_img)
                imagenes[nombre] = img
            vivo = carpeta_img / f"dormido_vivo{sufijo}.png"       # lo que se mueve o alumbra (Estándar no tiene)
            imagenes["dormido_vivo"] = QPixmap(str(vivo)) if vivo.exists() else QPixmap()
            vivo = carpeta_img / f"lado_vivo{sufijo}.png"
            imagenes["lado_vivo"] = QPixmap(str(vivo)) if vivo.exists() else QPixmap()
            self.imagenes[VARIANTE_ACTUAL] = imagenes
        return self.imagenes[VARIANTE_ACTUAL]

    def revisar_luz(self):
        """Cada minuto: si cambió la franja (y no hay sesión a medias), Brooh cambia su calidez."""
        nueva = self.luz_actual()
        if nueva[0] != self.luz_brooh[0] and self.apertura < 0.05:
            self.usar_tema(self.config["tema"])

    # ======================================================
    #  7.4 Tamaño visible y máscara
    # ======================================================
    def empuje_islas(self):
        """Con Brooh despierto su pantalla es más ancha que el trapecio: las islas se hacen a un lado
        (sin desaparecer) para no quedar debajo."""
        abierto, junto = limitar(self.apertura), TRAPECIO_ARRIBA / 2 + 8
        empuje = max(0.0, (despertar.medida(self.apertura)[0] - TRAPECIO_ARRIBA) / 2 + 6) * suave(abierto)
        return (junto + empuje) / ESCALA_ISLAS - junto           # ya encogidas, quedan a la misma distancia de Brooh

    def encoger_islas(self):
        """De la medida grande de las islas a su lugar en la ventana: se encogen hacia el centro, a la mitad de Brooh."""
        if self.al_lado():                                       # en un costado ya se miden a su tamaño
            return QTransform()
        centro, medio = VENTANA_ANCHO / 2, self.arriba_islas() + TRAPECIO_ALTO / 2
        return QTransform.fromTranslate(-centro, -medio) * QTransform.fromScale(ESCALA_ISLAS, ESCALA_ISLAS) \
            * QTransform.fromTranslate(centro, medio)

    def cajon(self):
        """En un costado Brooh no crece: sale de la orilla como un cajón. Cuántos píxeles de la pantalla ya salieron."""
        return DESPIERTO_LADO[0] * suave(limitar(self.apertura))

    def rect_visible(self):
        """El rectángulo (en la pantalla del monitor) que ocupa Brooh ahora mismo."""
        if self.al_lado():                         # lo que ya salió del cajón
            fuera, caja = max(1, round(self.cajon())), self.rect_despierto().toRect()
            x = caja.left() if self.lugar() == "izquierda" else caja.left() + caja.width() - fuera
            return QRect(self.x() + x, self.y() + caja.top(), fuera, caja.height())
        ancho, alto = map(int, despertar.medida(self.apertura))
        return QRect(self.x() + (VENTANA_ANCHO - ancho) // 2, self.y(), ancho, alto)

    def actualizar_mascara(self):
        """La máscara decide dónde la ventana recibe clics; lo de afuera pasa a las ventanas de abajo.
        Dormido: el mando + las islas que estén afuera (se recalcula mientras crecen)."""
        piezas = []
        if self.oculto > 0.95:                     # escondido por la pantalla completa: los clics pasan
            if self._mascara_actual != "oculto":
                self.setMask(QRegion(0, 0, 1, 1))
                self._mascara_actual = "oculto"
            return
        if self.apertura < 0.02 and self.enrollado_k > 0.5:  # enrollado: solo la cejita
            m = 8 if self.musica_sonando() else 0        # con música: lugar para su onda
            piezas.append(self.rect_ceja().adjusted(-3 - m, -self.arriba_islas(), 3 + m, 4 + m).toAlignedRect())   # con su sombra
            if self.rect_pista() is not None:
                piezas.append(self.rect_pista().adjusted(-6, -4, 6, 6).toAlignedRect())
            piezas += self.piezas_islas()                  # las que se quedan aunque esté enrollado
            if self.rect_burbuja() is not None:
                piezas.append(self.rect_burbuja().adjusted(-4, -8, 4, 4).toAlignedRect())
            if self.correo.rect_aviso() is not None:
                piezas.append(self.correo.rect_aviso().toAlignedRect())
            forma = ("enrollado",) + tuple(p.getRect() for p in piezas)
        elif self.apertura < 0.02:
            ancho, alto = TAMANO_DORMIDO
            if self.al_lado():
                piezas.append(self.rect_pastilla().adjusted(-14, -16, 14, 4).toAlignedRect())   # con su sombra y sus z
            else:
                piezas.append(QRect(int(VENTANA_ANCHO / 2 - ancho / 2), 0, ancho, alto))
            if self.rapidos > 0.02 and self.al_lado():
                piezas += [caja.adjusted(-4, -16, 4, 5).toAlignedRect() for caja in self.zonas_rapidos().values()]
                if self.zona_bajo_mouse in dict(self.RAPIDOS):
                    piezas.append(self.rect_nombre_rapido().adjusted(-2, -2, 2, 3).toAlignedRect())
            elif self.rapidos > 0.02:                      # los botones rápidos (y su nombre al pasar)
                piezas.append(QRect(int(VENTANA_ANCHO / 2 - 48), 38, 96, 36))
                if self.zona_bajo_mouse in dict(self.RAPIDOS):
                    piezas.append(QRect(int(VENTANA_ANCHO / 2 - 130), 70, 260, 24))
            if self.alas > 0.02:
                piezas += [self.con_su_sombra(ala) for ala in self.alas_musica()]
            piezas += self.piezas_islas()
            nombre = self.rect_nombre_isla()
            if nombre is not None:
                piezas.append(nombre.toAlignedRect())
            if self.barra_vista_visible():
                piezas.append(self.rect_barra_vista().adjusted(-2, -6, 2, 4).toAlignedRect())
            if self.rect_pista() is not None:              # la primera vez: dónde vive y cómo despertarlo
                piezas.append(self.rect_pista().adjusted(-6, -4, 6, 6).toAlignedRect())
            burbuja = self.rect_burbuja()
            if burbuja is not None:                        # lo que Brooh está diciendo
                piezas.append(burbuja.adjusted(-4, -8, 4, 4).toAlignedRect())
            if self.correo.rect_aviso() is not None:       # tu personaje trae un correo
                piezas.append(self.correo.rect_aviso().toAlignedRect())
            if self.confeti:
                piezas.append(self.rect_pastilla().adjusted(-200, -140, 200, 200).toAlignedRect() if self.al_lado() else
                              QRect(int(VENTANA_ANCHO / 2 - 200), 0, 400, VENTANA_ALTO))
            if self.rayitas > 0.02:                        # las rayitas reciben el mouse (para sacar las islas)
                piezas += [caja.adjusted(0, 0, 0, 4).toAlignedRect() for _, caja in self.rects_rayitas()]
            forma = ("dormido",) + tuple(pieza.getRect() for pieza in piezas)
        elif self.al_lado():                               # despierto en un costado: su pantalla y lo que dice junto a ella
            piezas += self.piezas_islas() + [self.rect_lienzo_lado().toAlignedRect()]
            if self.apertura < 0.4:
                piezas.append(self.rect_pastilla().adjusted(-14, -16, 14, 4).toAlignedRect())
            if self.rect_burbuja() is not None:
                piezas.append(self.rect_burbuja().adjusted(-4, -8, 4, 4).toAlignedRect())
            forma = ("costado",) + tuple(p.getRect() for p in piezas)
        elif self.apertura > 0.97 and abs(self.velocidad_apertura) < 0.01:
            islas = self.piezas_islas()
            forma = ("despierto",) + tuple(p.getRect() for p in islas)
        else:
            islas = self.piezas_islas()
            forma = ("animando",) + tuple(p.getRect() for p in islas)
        if forma == self._mascara_actual:
            return
        if piezas:
            region = QRegion()
            for pieza in piezas:
                region = region.united(QRegion(pieza))
            self.setMask(region)
        elif forma[0] == "despierto":
            region = QRegion(int(LIENZO_X), 0, LIENZO_ANCHO, LIENZO_ALTO) if self.flota() else QRegion(self.region_despierto)
            for pieza in islas:
                region = region.united(QRegion(pieza))
            self.setMask(region)
        else:
            region = QRegion(int(LIENZO_X), 0, LIENZO_ANCHO, VENTANA_ALTO)
            for pieza in islas:
                region = region.united(QRegion(pieza))
            self.setMask(region)
        self._mascara_actual = forma

    def con_su_sombra(self, isla):
        """Lo que ocupa una isla con la sombra (o la luz) que la hace flotar."""
        return isla.adjusted(-7, -7, 7, 11).toAlignedRect()

    def suelta(self, nombre):
        """¿Esta isla se queda a la vista aunque Brooh esté enrollado? (Ajustes → Personalizar islas)"""
        return bool(self.config.get("enrollado")) and \
            ("musica" if nombre == "iniciar" else nombre) in self.config.get("islas_sueltas", [])

    def piezas_islas(self):
        """Los rectángulos de las islas que se ven, para la máscara."""
        if self.guardado > 0.6 or (self.al_lado() and self.apertura > 0.3):   # en un costado, despierto no están
            return []
        piezas = []
        for nombre, (_, visible, rect, _) in self.ISLAS.items():
            if self.enrollado_k > 0.5 and not self.suelta(nombre):
                continue
            if getattr(self, visible) > 0.02 and nombre not in self.islas_fuera:
                piezas.append(self.con_su_sombra(getattr(self, rect)()))
        return piezas

    def mouse_sobre_trapecio(self, punto):
        """¿El mouse está encima del trapecio donde duerme Brooh? Usa la forma real, no un rectángulo."""
        if self.al_lado():                    # en un costado: su pastilla, y la orilla de la pantalla junto a ella
            orilla = (-12, 0, 0, 0) if self.lugar() == "izquierda" else (0, 0, 12, 0)
            return self.rect_pastilla().adjusted(*orilla).translated(self.x(), self.y()).contains(QPointF(punto))
        centro_x = self.x() + VENTANA_ANCHO / 2
        arriba = self.y() - 2 - self.margen_superior()        # también el borde de la pantalla: ahí es fácil llegar
        abajo = self.y() + TRAPECIO_ALTO
        ancho_abajo = TRAPECIO_ABAJO if VARIANTE_ACTUAL == "estandar" else TRAPECIO_ARRIBA   # solo el clásico es un trapecio
        forma = QPolygonF([
            QPointF(centro_x - TRAPECIO_ARRIBA / 2, arriba), QPointF(centro_x + TRAPECIO_ARRIBA / 2, arriba),
            QPointF(centro_x + ancho_abajo / 2, abajo), QPointF(centro_x - ancho_abajo / 2, abajo),
        ])
        return forma.containsPoint(QPointF(punto), Qt.OddEvenFill)

    # ======================================================
    #  7.5 El reloj: se ejecuta cada MS_POR_PASO milisegundos
    # ======================================================
    SE_MUEVEN = ("apertura", "alas", "mini", "vis_iniciar", "vis_hoy", "ext_hoy", "vis_enf", "ext_enf", "vis_rend", "ext_rend",
                 "extension", "guardado", "enrollado_k", "rayitas", "rapidos", "oculto", "golpe", "ojos_k", "bombo")

    def cada(self, pasos, desfase=0):
        """¿Toca en este paso? (a paso lento se salta de 3 en 3: no hay que perderse el número exacto)"""
        return (self.pasos - desfase) % pasos < self.ms_paso // MS_POR_PASO

    def elegir_paso(self):
        """Dormido y sin nada que se mueva: el reloj va 3 veces más lento para gastar menos."""
        antes = self.movian
        self.movian = [getattr(self, nombre) for nombre in self.SE_MUEVEN] + list(self.anchos_vistos.values())
        mouse = self.mapFromGlobal(QCursor.pos())
        if self.rect().adjusted(-200, -200, 200, 200).contains(mouse) if self.al_lado() else \
                abs(mouse.x() - VENTANA_ANCHO / 2) < 700 and mouse.y() < 500:   # cerca: el reflejo lo sigue sin saltos
            self.movian += [mouse.x(), mouse.y()]
        quieto = (not self.abierto and len(antes) == len(self.movian) and all(abs(a - b) < 0.001 for a, b in zip(antes, self.movian))
                  and self.sesion is None and self.burbuja is None and self.correo.escena is None and self.zona_bajo_mouse is None
                  and not (self.confeti or self.rebote or self.mouse_presionado or self.config.get("enrollado") or self.musica_sonando()))
        ms = MS_POR_PASO * 3 if quieto else MS_POR_PASO
        if ms != self.ms_paso:
            self.ms_paso = ms
            self.reloj.setInterval(ms)

    def paso_de_animacion(self):
        self.tiempo += self.ms_paso / 1000
        self.pasos += self.ms_paso // MS_POR_PASO

        # 1) ¿El mouse está encima?
        mouse = QCursor.pos()
        if self.apertura > 0.5:
            margen_arriba = 6 if self.config["mover_libre"] else 14
            mouse_encima = self.rect_visible().adjusted(-12, -margen_arriba, 12, 10).contains(mouse)
        else:
            mouse_encima = self.mouse_sobre_trapecio(mouse) or self.mouse_sobre_alas(mouse)   # dormido: trapecio o alitas

        # 1b) ¿Estás viendo algo en pantalla completa en este monitor? Brooh se hace a un lado (cada ~0.5 s)
        if self.cada(40):
            completa = ventana_en_pantalla_completa()
            centro = QPoint(self.x() + self.width() // 2, self.y() + 10)
            self.en_pantalla_completa = completa is not None and completa[1].contains(centro)
        if self.cada(40, 20):                   # (desfasado del de pantalla completa, para repartir el trabajo)
            self.ventana_arriba = ventana_ocupa_zona(self.zona_islas().translated(self.x(), self.y()))
        # 1c) Mac: la ventana de Brooh mide 1400 de ancho y sus lados se salen de la pantalla. Cuando Brooh se
        #     activa (por ejemplo, al abrir una ventana suya), macOS la empuja para que "quepa" y las islas saltaban.
        #     Si se movió sola, vuelve a su lugar.
        if ES_MAC and self.cada(10, 5) and not self.moviendo_ventana:
            deseada = getattr(self, "posicion_deseada", None)
            if deseada is not None and self.pos() != deseada:
                registro.info("Mac: la ventana se movió sola de %s a %s; la regreso", deseada.toTuple(), self.pos().toTuple())
                self.move(deseada) if self.al_lado() else self.mover_dentro_de_pantalla(deseada.x(), deseada.y())
        guardadas = self.islas_guardadas(mouse)
        # Botones rápidos: salen al acercar el mouse al mando (y Brooh dormido y desenrollado)
        punto = QPointF(mouse) - QPointF(self.x(), self.y())
        cerca = (self.rect_pastilla().adjusted(-40, 0, 40, 0).contains(punto) if self.al_lado() else
                 math.hypot(punto.x() - VENTANA_ANCHO / 2, punto.y() - 24) < 120 and punto.y() < 100) or \
            any(c.adjusted(-6, -6, 6, 6).contains(punto) for c in self.zonas_rapidos().values())
        meta = 1.0 if cerca and self.apertura < 0.05 and not self.config.get("enrollado") and self.oculto < 0.5 \
            and self.correo.escena is None else 0.0        # ahí mismo sale el sobre del correo
        self.rapidos += (meta - self.rapidos) * (0.22 if meta else 0.14)
        meta = 1.0 if self.config.get("enrollado") and not self.arrastrando_archivos else 0.0
        self.enrollado_k, self.vel_enrollado = resorte(self.enrollado_k, self.vel_enrollado, meta)
        en_rayitas = guardadas and not self.config.get("enrollado") and \
            (self.config.get("islas_arriba") == "discretas" or self.config.get("islas_guardadas")
             or self.config.get("islas_vista") == "al_acercar")
        self.rayitas += ((1.0 if en_rayitas else 0.0) - self.rayitas) * 0.16
        # Las islas suben enrollándose (y bajan desenrollándose con rebote), en cascada: música, Hoy, Rendimiento
        self.guardado, self.vel_guardado = resorte(self.guardado, self.vel_guardado, 1.0 if guardadas else 0.0)
        if self.guardado > 0.5:
            self.isla_musica_abierta = self.hoy_abierta = self.rend_abierta = False
        if self.en_pantalla_completa and not (self.arrastrando_archivos or self.dialogo_abierto):
            mouse_encima = False                       # no se despierta encima de tu video o juego
        meta_oculto = 1.0 if self.en_pantalla_completa and self.apertura < 0.05 else 0.0
        if abs(meta_oculto - self.oculto) > 0.001:
            self.oculto += (meta_oculto - self.oculto) * 0.18
            if abs(meta_oculto - self.oculto) < 0.01:
                self.oculto = meta_oculto
            self.setWindowOpacity(1.0 - suave(self.oculto))

        if self.sesion is not None:
            self.revisar_sesion()
        self.animar_aviso()
        self.ms_luz -= self.ms_paso
        if self.ms_luz <= 0:
            self.ms_luz = 60000
            self.revisar_luz()
        meta_anillo = self.sesion.restante() / max(1, self.sesion.duracion) if self.sesion else (1.0 if self.pantalla == "enfoque" else 0.0)
        self.anillo_visto += (meta_anillo - self.anillo_visto) * 0.08
        escribiendo = self.pantalla == "enfoque_fin"          # empezar ya no pide escribir: solo el tiempo
        if escribiendo and self.apertura > 0.97:
            y = 36 if self.pantalla == "enfoque" else 55
            x = 102 if self.pantalla == "enfoque" else MARGEN + 8
            caja = (self.adentro(8, 119, DENTRO_ANCHO - 8, 139) if self.al_lado() else
                    rect_en_pantalla(x, y + 1, PANTALLA_ANCHO - MARGEN - 8, y + 21)).toRect()
            if self.campo_enfoque.geometry() != caja:
                self.campo_enfoque.setGeometry(caja)
                self.campo_enfoque.setStyleSheet(
                    "QLineEdit { background: transparent; border: none; color: %s; font-family: 'Segoe UI'; font-size: 9pt;"
                    " selection-background-color: %s; }" % (COLOR_TEXTO.name(), COLOR_LUZ.name()))
            if not self.campo_enfoque.isVisible():
                self.campo_enfoque.show()
        elif not self.campo_enfoque.isHidden() and (not escribiendo or self.apertura < 0.5):
            self.campo_enfoque.hide()
            self.campo_enfoque.clearFocus()
        if self.ms_feliz > 0:
            self.ms_feliz -= self.ms_paso
        self.animar_hada()
        self.animar_mirada()
        if self.ms_guino > 0:
            self.ms_guino -= self.ms_paso
        self.revisar_mouse_encima()
        self.revisar_globo_ayuda()
        self.animar_vistas()
        for zona in list(self.rebote):                   # el "pop" después de un clic
            self.rebote[zona] *= 0.86
            if self.rebote[zona] < 0.02:
                del self.rebote[zona]
        if self.ms_recopiado > 0:
            self.ms_recopiado -= self.ms_paso

        # 2) ¿Debe estar despierto?
        ocupado = self.arrastrando_archivos or self.dialogo_abierto or self.pantalla in ("respirar", "enfoque_fin") \
            or (self.pantalla == "enfoque" and self.sesion is None)
        if self.config.get("enrollado") and not self.arrastrando_archivos:
            mouse_encima = False                       # enrollado: solo despierta si tocas sus ojitos
        if self.config["abrir_al_pasar"] and not self.config.get("no_molestar"):
            quiere_abrir = mouse_encima
        else:                                          # (No molestar: igual que "despertar con clic")
            quiere_abrir = mouse_encima and self.abierto_por_clic
        if quiere_abrir or ocupado:
            self.ms_para_dormir = MS_ANTES_DE_DORMIR
        else:
            self.ms_para_dormir -= self.ms_paso
            if self.ms_mantener_abierto > 0:
                self.ms_mantener_abierto -= self.ms_paso
        estaba_abierto = self.abierto
        self.abierto = quiere_abrir or ocupado or self.ms_para_dormir > 0 or self.ms_mantener_abierto > 0
        if self.abierto != estaba_abierto:
            registro.debug("Brooh %s", "despierta" if self.abierto else "se duerme")
            if self.abierto and quiere_abrir and self.config.get("pista_despertar"):
                self.config["pista_despertar"] = False
                guardar_config(self.config)
                self.decir("¡Así se hace! Elige una herramienta", segundos=4, importante=True)
                self.lanzar_confeti(cantidad=18)
            elif self.abierto and quiere_abrir and random.random() < 0.2:
                self.decir(frase("hola"), segundos=2)    # a veces te saluda al despertar
        if not self.abierto:
            self.abierto_por_clic = False

        # 3) Efecto resorte: la apertura persigue su objetivo, al ritmo de su material (despertar.py)
        objetivo = 1.0 if self.abierto else 0.0
        jalon, freno = despertar.resorte_de(self.abierto)
        self.velocidad_apertura += (objetivo - self.apertura) * jalon   # qué tan fuerte jala el resorte
        self.velocidad_apertura *= freno                                 # freno (si es muy alto, rebota más)
        self.apertura += self.velocidad_apertura
        animando = abs(self.velocidad_apertura) > 0.002 or abs(objetivo - self.apertura) > 0.002
        self.actualizar_mascara()

        # 4) Botones: se iluminan suave al pasar el mouse, y las sacudidas se calman
        for zona, *_ in BARRA:
            meta = 1.0 if self.zona_bajo_mouse == zona else 0.0
            self.brillo[zona] = self.brillo.get(zona, 0.0) + (meta - self.brillo.get(zona, 0.0)) * 0.25
        for zona in list(self.sacudida):
            self.sacudida[zona] = max(0.0, self.sacudida[zona] - 0.03)

        # 5) Los avisos cortos desaparecen solos
        if self.ms_aviso > 0:
            self.ms_aviso -= self.ms_paso
            if self.ms_aviso <= 0 and self.pantalla == "aviso":
                self.pantalla = "inicio"

        # 5b) Tu música: las alitas (dormido) y el panel (despierto) salen y se esconden suave
        self.alas += ((1.0 if self.musica_sonando() and not self.al_ritmo() and not self.al_lado() else 0.0) - self.alas) * 0.12
        self.actualizar_golpe()
        self.bombo = 0.0 if self.bombo < 0.01 else self.bombo * 0.9 ** (self.ms_paso / MS_POR_PASO)   # la onda se apaga suave
        self.mini += ((1.0 if self.isla_dormido_visible(mouse) else 0.0) - self.mini) * 0.14
        self.vis_iniciar += ((1.0 if self.isla_iniciar_visible() else 0.0) - self.vis_iniciar) * 0.14
        if self.mini < 0.5 or self.apertura > 0.05:
            self.isla_musica_abierta = False
        if self.isla_musica_abierta:
            dentro = self.rect_isla_dormido().adjusted(-10, -12, 10, 12).translated(self.x(), self.y()).contains(QPointF(mouse))
            self.ms_cerrar_isla = 2500 if (dentro or self.mouse_presionado) else self.ms_cerrar_isla - self.ms_paso
            if self.ms_cerrar_isla <= 0:
                self.isla_musica_abierta = False
        # isla Hoy: sale cuando está encendida; se extiende y se encoge igual que la de música
        self.vis_hoy += ((1.0 if self.config["hoy"] else 0.0) - self.vis_hoy) * 0.14
        if self.vis_hoy < 0.5 or self.apertura > 0.05:
            self.hoy_abierta = False
        if self.hoy_abierta:
            dentro = self.rect_isla_hoy().adjusted(-10, -12, 10, 12).translated(self.x(), self.y()).contains(QPointF(mouse))
            self.ms_cerrar_hoy = 2500 if (dentro or self.mouse_presionado) else self.ms_cerrar_hoy - self.ms_paso
            if self.ms_cerrar_hoy <= 0:
                self.hoy_abierta = False
        meta_hoy = 1.0 if self.hoy_abierta else 0.0
        self.ext_hoy += (meta_hoy - self.ext_hoy) * 0.16
        if abs(meta_hoy - self.ext_hoy) < 0.002:
            self.ext_hoy = meta_hoy
        # isla de enfoque: sale mientras corre una sesión; se extiende y se encoge igual que Hoy
        self.vis_enf += ((1.0 if self.sesion is not None else 0.0) - self.vis_enf) * 0.14
        if self.vis_enf < 0.5 or self.apertura > 0.05:
            self.enf_abierta = False
        if self.enf_abierta:
            dentro = self.rect_isla_enf().adjusted(-10, -12, 10, 12).translated(self.x(), self.y()).contains(QPointF(mouse))
            self.ms_cerrar_enf = 2500 if (dentro or self.mouse_presionado) else self.ms_cerrar_enf - self.ms_paso
            if self.ms_cerrar_enf <= 0:
                self.enf_abierta = False
        meta_enf = 1.0 if self.enf_abierta else 0.0
        self.ext_enf += (meta_enf - self.ext_enf) * 0.16
        if abs(meta_enf - self.ext_enf) < 0.002:
            self.ext_enf = meta_enf
        if self.ms_deshacer > 0:
            self.ms_deshacer -= self.ms_paso
            if self.ms_deshacer <= 0:
                self.tema_borrado = None
        # isla Rendimiento
        self.vis_rend += ((1.0 if self.config["rendimiento"] else 0.0) - self.vis_rend) * 0.14
        if self.vis_rend < 0.5 or self.apertura > 0.05:
            self.rend_abierta = False
        if self.rend_abierta:
            dentro = self.rect_isla_rend().adjusted(-10, -12, 10, 12).translated(self.x(), self.y()).contains(QPointF(mouse))
            self.ms_cerrar_rend = 2500 if (dentro or self.mouse_presionado) else self.ms_cerrar_rend - self.ms_paso
            if self.ms_cerrar_rend <= 0:
                self.rend_abierta = False
        meta_rend = 1.0 if self.rend_abierta else 0.0
        self.ext_rend += (meta_rend - self.ext_rend) * 0.16
        if abs(meta_rend - self.ext_rend) < 0.002:
            self.ext_rend = meta_rend
        meta = 1.0 if self.isla_musica_abierta else 0.0
        self.extension += (meta - self.extension) * 0.16     # suave, como un resorte sin rebote
        if abs(meta - self.extension) < 0.002:
            self.extension = meta
        if self.zona_bajo_mouse in ("mus_mute", "mus_vol", "mus_vol_menos", "mus_vol_mas") or \
                (self.mouse_presionado and self.zona_presionada == "mus_vol"):
            self.ms_volumen_abierto = 1500
        elif self.ms_volumen_abierto > 0:
            self.ms_volumen_abierto -= self.ms_paso
        self.panel_musica += ((1.0 if self.musica_visible() else 0.0) - self.panel_musica) * 0.15
        self.panel_tablero += ((1.0 if self.tablero_visible() else 0.0) - self.panel_tablero) * 0.15
        self.mover_confeti()
        if self.burbuja is not None and time.monotonic() > self.burbuja["hasta"]:
            self.burbuja = None
        if self.pantalla == "respirar" and self.fase_respirar() is None and \
                time.monotonic() - self.respirar_desde > 63:
            self.pantalla = "enfoque" if self.sesion is not None else "inicio"   # terminó el minuto (y 3 s de "¡bien hecho!")
        self.ms_animo -= self.ms_paso
        if self.ms_animo <= 0:                            # de vez en cuando, un empujoncito (si hay pendientes)
            self.ms_animo = 90 * 60 * 1000
            ultimo = self.ultimos_temas(1)
            if self.enfoque_hoy() == 0 and 8 <= QTime.currentTime().hour() < 22:
                if ultimo:
                    self.decir(frase("animo", t=ultimo[0]["nombre"]), segundos=6)
                else:
                    self.decir(frase("animo_libre"), segundos=6)
        self.ms_charla -= self.ms_paso
        if self.ms_charla <= 0:                           # platica un poquito (decir() respeta No molestar y «Brooh habla»)
            self.ms_charla = random.randint(6, 12) * 60 * 1000
            self.decir(frase_de_charla(QTime.currentTime().hour(), self.musica_sonando()), segundos=4)
        if self.apertura > 0.9 and self.panel_musica > 0.5:
            self.ms_leer_volumen -= self.ms_paso
            if self.ms_leer_volumen <= 0 and not (self.mouse_presionado and self.zona_presionada == "mus_vol"):
                self.ms_leer_volumen = 1000
                nivel, silenciado = self.volumen.leer(self.musica.get("app", ""))
                if nivel is not None:
                    self.nivel_volumen, self.silenciado = nivel, silenciado

        # 6) Al dormirse del todo, regresa a los ojos
        if not self.abierto and self.apertura < 0.02:
            self.pantalla = "inicio"

        self.animar_ojos()

        # 7) Parpadeo (solo despierto)
        if self.apertura > 0.5:
            if self.cuadro_parpadeo is None:
                self.ms_para_parpadear -= self.ms_paso
                if self.ms_para_parpadear <= 0:
                    self.cuadro_parpadeo, self.ms_en_cuadro = 0, 0
            else:
                if self.cambiar_tema_pendiente and APERTURA_OJOS_AL_PARPADEAR[self.cuadro_parpadeo] < 0.2:
                    self.usar_tema(self.config["tema"])          # ojos cerrados: ¡ahora!
                    self.cambiar_tema_pendiente = False
                self.ms_en_cuadro += self.ms_paso
                if self.ms_en_cuadro >= MS_POR_CUADRO_PARPADEO:
                    self.ms_en_cuadro = 0
                    self.cuadro_parpadeo += 1
                    if self.cuadro_parpadeo >= len(APERTURA_OJOS_AL_PARPADEAR):
                        self.cuadro_parpadeo = None
                        self.ms_para_parpadear = random.randint(*MS_ENTRE_PARPADEOS)
                        if not self.doble_parpadeo and random.random() < 0.18:
                            self.ms_para_parpadear = 120          # ...y otra vez, rapidito
                        self.doble_parpadeo = self.ms_para_parpadear == 120
        else:
            self.cuadro_parpadeo = None
            if self.cambiar_tema_pendiente:                      # dormido: cambia sin parpadear
                self.usar_tema(self.config["tema"])
                self.cambiar_tema_pendiente = False

        # 8) Dormido y quieto: se redibuja poco para no gastar batería
        if animando or self.abierto or self.cada(3) or self.confeti or self.burbuja is not None \
                or self.correo.escena:
            self.update()
        self.elegir_paso()

    # ======================================================
    #  7.6 Dibujo general
    # ======================================================
    def showEvent(self, evento):
        super().showEvent(evento)
        en_todos_los_escritorios(self)               # Mac: en todos los escritorios (Spaces)

    def paintEvent(self, event):
        self.hora_cuadro = time.monotonic()
        if abs(self.devicePixelRatioF() - getattr(self, "_dpr_imagenes", 0)) > 0.01:   # cambiaste de monitor o de escala
            self.preparar_imagenes()
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)

        # sueño: 1 = dormido en su trapecio, 0 = despierto. Cambia rápido al empezar a despertar.
        sueño = 1 - limitar(self.apertura * 3)
        if self.oculto > 0.98:                      # escondido mientras ves algo en pantalla completa
            pintor.end()
            return

        if sueño < 0.99 and self.al_lado():         # en un costado: sale de la orilla como un cajón, parada
            pintor.save()
            self.pintar_despierto_lado(pintor, sueño)
            pintor.restore()
        elif sueño < 0.99:
            pintor.save()
            # La pantalla se arma desde arriba al centro (donde está el trapecio), con las piezas de su material
            aparece = limitar(self.apertura * 10)        # enseguida: su aparato se desvanece encima, sin que se vea lo de atrás
            pintor.setOpacity(aparece)
            pantalla, (ancho, alto) = QRectF(PANTALLA_X, 0, PANTALLA_ANCHO, PANTALLA_ALTO), despertar.medida(self.apertura)
            despertar.pintar_cuerpo(pintor, self.img_despierto, self.apertura, pantalla, QRectF(LIENZO_X, 0, LIENZO_ANCHO, LIENZO_ALTO))
            sale = 0 if self.flota() else 30             # colgado de la orilla: lo redondo de arriba queda afuera
            visible = QRectF(pantalla.center().x() - ancho / 2, -sale, ancho, alto + sale)
            forma, completa = QPainterPath(), QPainterPath()
            forma.addRoundedRect(visible, min(30.0, alto / 2), min(30.0, alto / 2))
            completa.addRoundedRect(pantalla.adjusted(0, -sale, 0, 0), 30, 30)
            entera = ancho > PANTALLA_ANCHO - 0.5 and alto > PANTALLA_ALTO - 0.5
            if not entera:
                luz_de_abajo(pintor, visible, 30)
                pintor.save()
                pintor.setClipPath(forma, Qt.IntersectClip)
            # Textura de vidrio encima (grano, reflejo, orillas y la luz que respira detrás de los ojos)
            luz = self.centro_ojos_inicio() if self.pantalla == "inicio" else None
            if not pintar_capa_pantalla(pintor, completa, pantalla, self.tiempo, luz):
                pintar_vidrio(pintor, completa, pantalla, self.tiempo, luz)
            pintar_senal(pintor, pantalla, completa, detras=True, fuerza=self.fuerza_senal())
            if not entera:
                despertar.pintar_acento(pintor, pantalla, self.apertura)
            detalles = limitar((self.apertura - 0.55) / 0.35)   # los detalles aparecen al final
            if detalles > 0.01:
                pintor.save()
                pintor.translate(0, round(alto - PANTALLA_ALTO))        # la barra baja con la orilla
                self.pintar_barra(pintor, detalles)
                pintor.restore()
                pintor.setOpacity(detalles)
                self.pintar_pantalla(pintor)
                pintar_senal(pintor, pantalla, completa)
            if not entera:
                pintor.restore()
            pintor.setOpacity(aparece)
            self.pintar_reflejo(pintor, forma, visible, 0.6)   # el vidrio, encima
            self.pintar_onda(pintor, visible, 30)
            pintor.restore()

        if sueño <= 0.01 and limitar(self.enrollado_k) < 0.99 and not self.al_lado():   # despierto: las islas siguen ahí, a los lados
            pintor.save()
            self.pintar_islas(pintor)
            pintor.restore()
            pintor.setOpacity(1)
        if sueño > 0.01:
            e = limitar(self.enrollado_k)
            if e < 0.99:                                 # al enrollarse, todo se va hacia arriba
                pintor.save()
                estira = min(1.0, self.enrollado_k)      # negativo = se pasó al bajar: se estira y rebota
                if abs(estira) > 0.001 and self.al_lado():  # en un costado: hacia la orilla
                    pintor.translate(self.borde_lado(), 0)
                    pintor.scale(1 - estira, 1)
                    pintor.translate(-self.borde_lado(), 0)
                elif abs(estira) > 0.001:
                    pintor.scale(1, 1 - estira)
                self.pintar_dormido(pintor, sueño)
                if self.config.get("no_molestar"):
                    self.pintar_luna_no_molestar(pintor, sueño)
                self.pintar_nombre_isla(pintor, sueño)
                self.pintar_barra_vista(pintor, sueño)
                pintor.restore()
                pintor.setOpacity(1)
            if self.config.get("enrollado"):             # las que eliges que se queden, sin enrollarse
                self.pintar_islas(pintor, sueltas=True)
            if 0.02 < e < 0.98:
                self.pintar_rodillo(pintor, sueño, e)
            self.pintar_rapidos(pintor, sueño * (1 - e))
            if e > 0.01:
                self.pintar_ceja(pintor, sueño, e)
        if self.ojos_de_viaje():
            pintor.setOpacity(1)
            self.pintar_ojos_de_viaje(pintor)
        if self.oculto < 0.5:
            pintor.setOpacity(1)
            if not self.correo.pintar_aviso(pintor):
                self.pintar_burbuja(pintor)             # lo que dice Brooh (dormido o despierto)
            self.pintar_pista(pintor)
            self.pintar_confeti(pintor)                 # ¡celebración!
        if MOSTRAR_ZONAS:
            self.pintar_depuracion(pintor)
        pintor.end()

    def fuerza_senal(self):
        """Las señales del fondo se ven completas en el inicio y tenues donde hay texto encima."""
        return 1 - 0.65 * limitar(max(self.ojos_titulo, self.panel_musica, self.panel_tablero))

    def pintar_dormido(self, pintor, sueño):
        """Brooh dormido en su trapecio: imagen fija + ojos que 'respiran' + sus z."""
        if self.img_dormido.isNull():
            return
        self.pintar_rayitas(pintor, sueño)             # islas guardadas (si una ventana usa la parte de arriba)
        self.pintar_islas(pintor, sueltas=False)
        self.pintar_alas(pintor, sueño)                # tu música: las alitas van detrás del trapecio
        if self.al_lado():
            self.pintar_dormido_lado(pintor, sueño)
            return
        if self.mini > 0.01:
            self.pintar_dormido_al_ritmo(pintor, sueño)
            return
        destino = QRectF(VENTANA_ANCHO / 2 - 60, 0, 120, 54)     # 120 x 54 = tamaño de la imagen en pantalla
        pintor.setOpacity(sueño)
        self.pintar_onda(pintor, destino.adjusted(4, -20, -4, 0), 14)
        self.pintar_cuerpo_dormido(pintor, destino)
        self.pintar_ojos_y_z(pintor, sueño, destino)

    # ---------- Brooh en un costado (Ajustes → General → Lugar de Brooh) ----------
    def borde_lado(self):
        """La x de la orilla de la pantalla dentro de la ventana (ahí toca el lado de afuera de Brooh despierto)."""
        return 0 if self.lugar() == "izquierda" else ANCHO_LADO

    def pintar_dormido_lado(self, pintor, sueño):
        """Brooh dormido en el costado: el aparato hermano del de arriba (diseño/generar_lado.py). Cada estilo hace algo
        distinto: el agarre de Original se separa al acercarte, la perilla de Relieve sube y baja con tu música y las luces de
        los demás respiran. Al despertar se va con la orilla del cajón que se abre."""
        if self.img_lado.isNull():
            return
        izquierda = self.lugar() == "izquierda"
        respira, golpe = math.sin(self.tiempo * 1.8), self.golpe if self.musica_sonando() else 0.0
        caja = self.rect_pastilla()
        pintor.save()
        pintor.translate(self.cajon() * (1 if izquierda else -1), 0)          # sale empujado por el cajón
        pintor.setOpacity(sueño)
        self.pintar_onda(pintor, caja.adjusted(-30, 0, 0, 0) if izquierda else caja.adjusted(0, 0, 30, 0), 14)
        pintor.save()
        pintor.translate(self.borde_lado(), caja.center().y() - LADO_ALTO / 2)
        if not izquierda:                                                     # la imagen es la de la orilla izquierda
            pintor.scale(-1, 1)
        destino = QRectF(0, 0, LADO_ANCHO, LADO_ALTO)
        pintor.drawPixmap(destino, self.img_lado, QRectF(self.img_lado.rect()))
        vivo = self.img_lado_vivo
        if not vivo.isNull():
            antes = pintor.opacity()
            if VARIANTE_ACTUAL == "original":            # el agarre azul se separa: al acercarte, al despertar y con la música
                pintor.drawPixmap(destino.translated(3 * limitar(max(self.rapidos, self.apertura * 3, 0.6 * golpe)), 0), vivo, QRectF(vivo.rect()))
            elif VARIANTE_ACTUAL == "relieve":          # la perilla del fader: respira despacio, con música sigue el golpe
                nivel = 0.75 * limitar(self.golpe) + 0.1 if golpe else 0.12 * respira
                pintor.drawPixmap(destino.translated(0, -24 * nivel), vivo, QRectF(vivo.rect()))
            elif VARIANTE_ACTUAL == "analogico":
                self.pintar_perilla(pintor, destino, vivo, QPointF(21, 90), golpe)
            else:
                pintor.setOpacity(antes * limitar(0.5 + 0.3 * respira + 0.6 * golpe))
                pintor.drawPixmap(destino, vivo, QRectF(vivo.rect()))
            pintor.setOpacity(antes)
        ancho, abajo, radio = {"original": (33, 117.5, 5), "abismo": (39, 125.5, 9), "ruinas": (36, 119.5, 4),
                               "analogico": (38, 123.5, 14), "relieve": (38, 123.5, 9)}.get(VARIANTE_ACTUAL, (42.5, 123.5, 16))
        fuera = 17 if VARIANTE_ACTUAL == "estandar" else 0         # su luz sigue la curva: la de la orilla queda fuera de la pantalla
        luz_de_abajo(pintor, QRectF(-fuera, 0, ancho + fuera, abajo), radio, 0.4 + 0.25 * respira + 1.1 * golpe, self.luz_musica() if golpe else None)
        if self.ojos_k > 0.01:
            antes = pintor.opacity()
            pintor.setOpacity(antes * self.ojos_k * self.quedan_ojos() * (0.55 + 0.45 * (0.5 + 0.5 * respira)))
            pintor.drawPixmap(destino, self.img_lado_ojos, QRectF(self.img_lado_ojos.rect()))
            pintor.setOpacity(antes)
        pintor.restore()
        # sus z salen de la esquina de arriba, hacia el centro de la pantalla
        pintor.setOpacity(sueño * self.ojos_k)
        hacia = 1 if izquierda else -1
        filo = caja.right() if izquierda else caja.left()
        for i, (dx, dy) in enumerate(((1, 16), (7, 7))):        # pegadas a su esquina
            alfa = int(255 * (0.35 + 0.45 * (0.5 + 0.5 * math.sin(self.tiempo * 2 + i))))
            pintor.setPen(con_transparencia(COLOR_Z, alfa))
            pintor.setFont(self.fuente_z[i])
            pintor.drawText(QPointF(filo + hacia * dx - (0 if izquierda else 7), caja.top() + dy), "z")
        pintor.restore()

    def pintar_cuerpo_dormido(self, pintor, destino):
        """Su aparato y lo que tiene vivo. En Original los lados de la consola se separan (al acercarte, al despertar y con
        cada golpe de la música) y su tira de luz respira. En las demás respiran sus luces: faros, glifos, foco..."""
        respira, golpe, vivo = math.sin(self.tiempo * 1.8), self.mini * self.golpe, self.img_dormido_vivo
        if self.flota() and not vivo.isNull():
            abre = 3 * limitar(max(self.rapidos, self.apertura * 3, 0.6 * golpe)) + \
                (despertar.medida(self.apertura)[0] - despertar.DORMIDO_ANCHO) / 2       # al despertar se van con las orillas
            mitad, w, h = destino.width() / 2, vivo.width() / 2, vivo.height()
            for lado in (0, 1):
                pintor.drawPixmap(QRectF(destino.left() + lado * mitad + (2 * lado - 1) * abre, destino.top(), mitad, destino.height()),
                                  vivo, QRectF(lado * w, 0, w, h))
        if VARIANTE_ACTUAL == "abismo" and not vivo.isNull():
            self.pintar_bicho(pintor, destino, golpe)
            self.pintar_brillo(pintor, destino)
            self.pintar_luz_dormido(pintor, respira, golpe)
            return
        pintor.drawPixmap(destino, self.img_dormido, QRectF(self.img_dormido.rect()))
        self.pintar_brillo(pintor, destino)
        if not self.flota() and not vivo.isNull():
            if VARIANTE_ACTUAL == "analogico":
                self.pintar_perilla(pintor, destino, vivo, QPointF(96, 20), golpe)
            else:
                antes = pintor.opacity()
                pintor.setOpacity(antes * limitar(0.5 + 0.3 * respira + 0.6 * golpe))
                pintor.drawPixmap(destino, vivo, QRectF(vivo.rect()))
                pintor.setOpacity(antes)
        self.pintar_luz_dormido(pintor, respira, golpe)

    def pintar_perilla(self, pintor, destino, vivo, centro, golpe):
        """Analógico: la marca de la perilla de su radio. Busca emisora despacio, gira si te acercas o al despertar y salta
        con los bajos. centro: el de la perilla, medido desde la esquina de su imagen."""
        pintor.save()
        pintor.translate(destino.topLeft() + centro)
        pintor.rotate(12 * math.sin(self.tiempo * 0.6) + 45 * golpe + 50 * limitar(max(self.rapidos, self.apertura * 3)))
        pintor.drawPixmap(QRectF(-centro.x(), -centro.y(), destino.width(), destino.height()), vivo, QRectF(vivo.rect()))
        pintor.restore()

    def pintar_luz_dormido(self, pintor, respira, golpe):
        """La lucecita de abajo de su aparato: respira despacio y se aviva con cada golpe de la música."""
        ancho, abajo, radio = {"original": (59, TRAPECIO_ALTO, 5), "relieve": (100, 38, 16), "analogico": (100, 38, 14),
                               "abismo": (72, 34, 24), "ruinas": (84, 38, 6)}.get(VARIANTE_ACTUAL, (78, 38, 9))
        luz_de_abajo(pintor, QRectF(VENTANA_ANCHO / 2 - ancho / 2, 0, ancho, abajo), radio, 0.4 + 0.25 * respira + 1.1 * golpe,
                     self.luz_musica() if self.mini > 0.5 else None)

    def luz_del_mouse(self, pintor, rect):
        """La luz sobre el material: una franja diagonal que corre por la pieza siguiendo a tu mouse, como en la laca, el
        vidrio o el metal de verdad. Devuelve (franja, opacidad): lejos apenas se nota; al acercarte se aviva un poco."""
        mouse = pintor.worldTransform().inverted()[0].map(QPointF(self.mapFromGlobal(QCursor.pos())))   # en sus medidas
        cerca = limitar(1 - math.hypot(mouse.x() - rect.center().x(), mouse.y() - rect.center().y()) / 420)
        centro = rect.left() + rect.width() * (limitar((mouse.x() - rect.left()) / rect.width(), -0.4, 1.4) if cerca > 0 else 0.15)
        ancho = 0.16 * max(rect.width(), 120)                                    # en las islas chiquitas, igual de ancha
        franja = QLinearGradient(centro - ancho, rect.top(), centro + ancho, rect.bottom())
        for parada, alfa in ((0, 0), (0.3, 0.12), (0.47, 0.8), (0.5, 1.0), (0.53, 0.8), (0.7, 0.12), (1, 0)):
            franja.setColorAt(parada, QColor(255, 255, 255, int(255 * alfa)))
        mate = {"piedra": 0.55, "tela": 0.7}.get(MATERIAL_ACTUAL, 1.0)      # la piedra y la tela brillan menos
        return franja, mate * (0.05 + 0.2 * suave(cerca))

    def pintar_reflejo(self, pintor, forma, rect, fuerza=1.0):
        """El reflejo sobre una pieza dibujada (islas, la pantalla despierta): solo dentro de su forma."""
        franja, opacidad = self.luz_del_mouse(pintor, rect)
        pintor.save()
        pintor.setClipPath(forma, Qt.IntersectClip)
        pintor.setOpacity(pintor.opacity() * opacidad * fuerza)
        pintor.setCompositionMode(QPainter.CompositionMode_Screen)
        pintor.fillRect(rect, franja)
        pintor.restore()

    def pintar_brillo(self, pintor, destino):
        """El reflejo sobre Brooh dormido, que es una imagen: la franja se recorta con su silueta."""
        imagen = self.img_dormido
        if imagen.isNull():
            return
        franja, opacidad = self.luz_del_mouse(pintor, destino)
        capa = QPixmap(imagen.size())
        capa.setDevicePixelRatio(imagen.devicePixelRatio())       # con zoom de pantalla, la capa mide lo mismo que él
        capa.fill(Qt.transparent)
        p = QPainter(capa)
        p.drawPixmap(0, 0, imagen)                                 # su silueta: el brillo no se sale del cuerpo
        p.setCompositionMode(QPainter.CompositionMode_SourceIn)
        p.translate(-destino.topLeft())                            # la franja está en las medidas de la ventana
        p.fillRect(destino, franja)
        p.resetTransform()
        p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
        p.drawPixmap(0, 0, imagen)                                 # otra vez: la sombra (medio transparente) no brilla
        p.end()
        antes, modo = pintor.opacity(), pintor.compositionMode()
        pintor.setOpacity(antes * opacidad)
        pintor.setCompositionMode(QPainter.CompositionMode_Screen)
        pintor.drawPixmap(destino, capa, QRectF(capa.rect()))
        pintor.setCompositionMode(modo)
        pintor.setOpacity(antes)

    def pintar_bicho(self, pintor, destino, golpe):
        """Abismo: el bicho bolita. Dormido respira dentro de su caparazón y una luz le recorre la orilla. Al acercarte (o al
        despertar) sube la visera y separa las placas; con música las abre en cada golpe y mueve antenas y patas."""
        vivo, t = self.img_dormido_vivo, self.tiempo
        w, h = vivo.width(), vivo.height() / 5               # 5 piezas, una debajo de otra (ver bicho() en generar_dormido.py)
        abre = max(suave(limitar(self.rapidos)), limitar(self.apertura * 3), 0.6 * golpe, 0.08 + 0.08 * math.sin(t * 1.8))

        def pieza(fila, dy=0.0, desde=0.0, hasta=1.0):      # desde y hasta: qué parte del ancho se dibuja
            pintor.drawPixmap(QRectF(destino.left() + desde * 120, destino.top() + dy, (hasta - desde) * 120, 53), vivo,
                              QRectF(desde * w, fila * h, (hasta - desde) * w, h * 53 / 54))
        sacudida = 3.5 * max(0.0, math.sin(t * 0.9)) ** 12 * math.sin(t * 22)      # dormido, un temblorcito cada 7 s
        for lado in (-1, 1):
            pintor.save()
            hombro = QPointF(destino.center().x() + lado * 35, 12)
            pintor.translate(hombro)
            pintor.rotate(lado * (2.5 * math.sin(t * 1.3 + lado) + sacudida - 7 * abre) + 6 * golpe * math.sin(t * 9))
            pintor.translate(-hombro)
            pieza(0, 0, *((0, 0.5) if lado < 0 else (0.5, 1)))
            pintor.restore()
        pintor.drawPixmap(destino, self.img_dormido, QRectF(self.img_dormido.rect()))
        pieza(1, 4.2 * abre)
        pieza(2, 1.8 * abre)
        antes = pintor.opacity()
        for i, (desde, hasta) in enumerate(((0.36, 0.5), (0.28, 0.36), (0.1, 0.28))):   # tres pares de luces, del centro hacia afuera
            pintor.setOpacity(antes * limitar(0.3 + 0.7 * max(0.0, math.sin(t * 1.8 - i * 0.9)) + 0.6 * golpe + 0.4 * self.rapidos))
            pieza(3, 1.8 * abre, desde, hasta)
            pieza(3, 1.8 * abre, 1 - hasta, 1 - desde)
        pintor.setOpacity(antes)
        pieza(4, -5 * abre)

    def pintar_ojos_dormidos(self, pintor, destino, opacidad, dy=0.0):
        """Sus ojos cerrados. El bicho de Abismo los entreabre cuando te acercas, para ver quién es."""
        asoma, opacidad = suave(limitar(self.rapidos)) if VARIANTE_ACTUAL == "abismo" else 0.0, opacidad * self.quedan_ojos()
        if asoma < 0.99:
            pintor.setOpacity(opacidad * (1 - asoma))
            pintor.drawPixmap(destino.translated(0, dy), self.img_dormido_ojos, QRectF(self.img_dormido_ojos.rect()))
        if asoma > 0.01:
            pintor.setOpacity(self.quedan_ojos() * self.ojos_k * asoma)
            centro = QPointF(destino.center().x(), 17 + dy)
            pintar_ojos(pintor, centro, 6, 8.5, 0.2 + 0.75 * asoma * self.apertura_ojos_ceja(), self.mirada(centro, 0.6))

    def quedan_ojos(self):
        """Cuánto se ven sus ojos dormidos: al empezar a despertar se vuelven los que viajan."""
        if self.al_lado():                    # ahí su aparato se va con el cajón: el relevo es de una vez
            return 0.0 if self.ojos_de_viaje() else 1.0
        return 1 - limitar(self.apertura * 8)

    def ojos_de_viaje(self):
        """¿Sus ojos van entre su lugar de dormir y la pantalla? Nunca se apagan: viajan y se abren en el camino."""
        return 0.005 < self.apertura < 0.985

    def lugar_ojos_dormido(self):
        """(centro, ancho de cada ojo) de sus ojos cerrados."""
        if self.enrollado_k > 0.5:
            return self.rect_ceja().center(), 5.5
        lado = self.al_lado()
        imagen = self.img_lado_ojos if lado else self.img_dormido_ojos
        if imagen.isNull():
            return QPointF(self.rect_pastilla().center()) if lado else QPointF(VENTANA_ANCHO / 2, 20), 6
        if imagen.cacheKey() not in self.lugares_ojos:            # su lugar está en la imagen: cada aparato los tiene donde van
            caja, dpr = QRegion(imagen.mask()).boundingRect(), imagen.devicePixelRatio()
            self.lugares_ojos[imagen.cacheKey()] = QPointF(caja.x() + caja.width() / 2, caja.y() + caja.height() / 2) / dpr, \
                limitar((caja.width() / dpr - 13) / 3.35, 4, 11)        # 13: su resplandor
        centro, ancho = self.lugares_ojos[imagen.cacheKey()]
        if not lado:
            return centro + QPointF(VENTANA_ANCHO / 2 - 60, 0), ancho
        x = centro.x() if self.lugar() == "izquierda" else -centro.x()       # la imagen es la de la orilla izquierda
        return QPointF(self.borde_lado() + x, self.rect_pastilla().center().y() - LADO_ALTO / 2 + centro.y()), ancho

    def pintar_ojos_de_viaje(self, pintor):
        a = limitar(self.apertura)
        desde, chico = self.lugar_ojos_dormido()
        hasta, ancho, alto, mirar = self.ojos_despiertos()
        k = despertar.tramo(a, 0, 0.9)
        entreabiertos = 1.0 if self.enrollado_k > 0.5 else 0.75 * suave(limitar(self.rapidos)) if VARIANTE_ACTUAL == "abismo" else 0.0
        parpados = mezclar(entreabiertos, self.apertura_ojos(), despertar.tramo(a, 0.2, 0.85))
        centro = mezclar(desde, hasta, k)
        if not self.al_lado():                # no se salen de lo que ya bajó de la pantalla
            centro.setY(min(centro.y(), max(desde.y(), 0.55 * despertar.medida(a)[1])))
        pintor.setOpacity(1.0 if self.al_lado() else limitar(a * 10))
        self.dibujar_ojos(pintor, centro, mezclar(chico, ancho, k), mezclar(chico * 1.3, alto, k), parpados,
                          (mirar[0] * k, mirar[1] * k))

    def lugares_z(self):
        """Por dónde suben sus z y sus notas en cada aparato: donde no tapan los ojos ni los controles."""
        return {"original": ((14, 13), (20, 6)), "relieve": ((12, 11), (20, 5)), "analogico": ((-37, 28), (-33, 17)),
                "abismo": ((13, 11), (19, 4.5)), "ruinas": ((11, 15), (16, 9))}.get(VARIANTE_ACTUAL, ((27, 16), (34, 9)))

    # nombre: (orden al enrollarse, cuánto se ve, su lugar, quién la dibuja)
    ISLAS = {"hoy": (1, "vis_hoy", "rect_isla_hoy", "pintar_isla_hoy"), "rend": (2, "vis_rend", "rect_isla_rend", "pintar_isla_rend"),
             "enf": (3, "vis_enf", "rect_isla_enf", "pintar_isla_enf"),
             "iniciar": (0, "vis_iniciar", "rect_isla_iniciar", "pintar_isla_iniciar"),
             "musica": (0, "mini", "rect_isla_dormido", "pintar_isla_dormido")}

    def islas_a_la_vista(self):
        """Las que están afuera y completas."""
        if not self.isVisible() or max(self.guardado, self.enrollado_k, self.oculto) > 0.3 or (self.al_lado() and self.apertura > 0.3):
            return []
        return [n for n, (_, visible, _, _) in self.ISLAS.items() if getattr(self, visible) > 0.9]

    def lugar_isla(self, nombre):
        """Lo que ocupa en la pantalla, con su sombra. «consola» es donde están sus ojos, dormida o abierta."""
        if nombre == "consola" and self.al_lado() and self.apertura < 0.5:
            return self.rect_pastilla().adjusted(-14, -16, 14, 4).translated(self.pos())
        if nombre == "consola":
            return QRectF(self.rect_visible().adjusted(-12, 0, 12, 14))
        return QRectF(self.con_su_sombra(getattr(self, self.ISLAS[nombre][2])()).translated(self.pos()))

    def foto_isla(self, nombre):
        """Una isla sola, para que Brooh se la lleve."""
        if nombre == "consola":
            return self.grab(self.lugar_isla(nombre).toRect().translated(-self.pos()))
        lugar, puntos = self.lugar_isla(nombre), self.devicePixelRatioF()
        foto = QPixmap((lugar.size() * puntos).toSize())
        foto.setDevicePixelRatio(puntos)
        foto.fill(Qt.transparent)
        pintor = QPainter(foto)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        pintor.translate(QPointF(self.pos()) - lugar.topLeft())
        pintor.setTransform(self.encoger_islas(), True)
        self.midiendo_islas = True
        getattr(self, self.ISLAS[nombre][3])(pintor, 1.0)
        self.midiendo_islas = False
        pintor.end()
        return foto

    def llevar_islas(self, nombres):
        """Las que trae Brooh no se ven en su lugar ni estorban al mouse."""
        self.islas_fuera = set(nombres)
        self.actualizar_mascara()
        self.update()

    def pintar_islas(self, pintor, sueltas=None):
        """Todas las islas (siempre visibles: dormido o despierto; solo se van si las enrollas o guardas).
        sueltas=False: sin las que no se enrollan (esas se pintan aparte, fuera del enrollado); True: solo esas."""
        self.midiendo_islas = True
        sigue = 1 - suave(limitar(self.apertura * 3)) if self.al_lado() else 1.0     # en un costado, al despertar se van a la orilla
        for nombre, (orden, visible, _, pintar) in self.ISLAS.items():
            if sueltas is not None and self.suelta(nombre) != sueltas:
                continue
            if getattr(self, visible) > 0.01 and nombre not in self.islas_fuera and sigue > 0.01:
                pintor.save()
                self.enrollar_isla(pintor, orden)
                pintor.translate((1 - sigue) * (-70 if self.lugar() == "izquierda" else 70), 0)
                getattr(self, pintar)(pintor, suave(self.mini) if nombre == "musica" else sigue)
                pintor.restore()
        self.midiendo_islas = False
        pintor.setOpacity(1)

    def pintar_ojos_y_z(self, pintor, sueño, destino):
        sueño *= self.ojos_k
        respira = 0.5 + 0.5 * math.sin(self.tiempo * 1.8)      # va de 0 a 1 y de regreso, despacito
        self.pintar_ojos_dormidos(pintor, destino, sueño * (0.55 + 0.45 * respira))

        pintor.setOpacity(sueño * (1 - limitar(self.rapidos) if VARIANTE_ACTUAL == "abismo" else 1))   # si abre los ojos, ya no hay z
        centro_x = VENTANA_ANCHO / 2
        for i, (dx, dy) in enumerate(self.lugares_z()):
            alfa = int(255 * (0.35 + 0.45 * (0.5 + 0.5 * math.sin(self.tiempo * 2 + i))))
            pintor.setPen(con_transparencia(COLOR_Z, alfa))
            pintor.setFont(self.fuente_z[i])
            pintor.drawText(QPointF(centro_x + dx, dy + 4), "z")
        pintor.setOpacity(1)

    def pintar_alas(self, pintor, sueño):
        """Dormido con música: a la izquierda la portada girando como disco + la canción; a la derecha un ecualizador."""
        cuanto = suave(self.alas) * sueño
        if cuanto < 0.01:
            return
        self.midiendo_islas = True
        izquierda, derecha = self.alas_musica()
        self.midiendo_islas = False
        fondo = COLOR_ISLA_ARRIBA
        pintor.save()
        pintor.setTransform(self.encoger_islas(), True)
        for ala, lado in ((izquierda, -1), (derecha, 1)):
            ancho = ala.width() * cuanto
            visible = QRectF(ala.right() - ancho if lado < 0 else ala.left(), ala.top(), ancho, ala.height())
            forma = self.pintar_fondo_isla(pintor, visible)
            pintor.save()
            pintor.setClipPath(forma)
            pintor.setOpacity(limitar((cuanto - 0.4) / 0.6))
            if lado < 0:                               # portada girando + nombre de la canción
                disco = QPointF(ala.left() + 18, ala.center().y())
                pintor.save()
                pintor.translate(disco)
                pintor.rotate(self.tiempo * 40 % 360)
                circulo = QPainterPath()
                circulo.addEllipse(QPointF(0, 0), 10, 10)
                pintor.setClipPath(circulo, Qt.IntersectClip)
                if self.portada_musica is not None:
                    pintor.drawImage(QRectF(-10, -10, 20, 20), self.portada_musica)
                else:
                    pintor.fillRect(QRectF(-10, -10, 20, 20), COLOR_LUZ)
                pintor.restore()
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(fondo)
                pintor.drawEllipse(disco, 2.5, 2.5)                       # el hoyito del disco
                pintor.setFont(self.fuente_texto)
                pintor.setPen(COLOR_TEXTO)
                ancho_texto = int(ala.width() - 44)
                pintor.drawText(QRectF(ala.left() + 34, ala.top(), ancho_texto, ala.height()), Qt.AlignVCenter | Qt.AlignLeft,
                                pintor.fontMetrics().elidedText(self.musica.get("titulo", ""), Qt.ElideRight, ancho_texto))
            else:                                      # ecualizador que baila con la música
                for k in range(5):
                    altura = 4 + 11 * (0.5 + 0.5 * math.sin(self.tiempo * (5.5 + k * 0.7) + k * 1.3))
                    x = ala.left() + 14 + k * 7
                    pintor.setPen(Qt.NoPen)
                    pintor.setBrush(COLOR_LUZ)
                    pintor.drawRoundedRect(QRectF(x, ala.center().y() + 7 - altura, 4, altura), 2, 2)
            pintor.restore()
        pintor.restore()

    def pintar_dormido_al_ritmo(self, pintor, sueño):
        """Dormido con música: Brooh sigue dormido en su mando (ojos cerraditos que se mecen con el ritmo y
        notitas en vez de z) y a su izquierda la isla de música."""
        k = suave(self.mini)
        pintor.save()
        pintor.setOpacity(sueño)
        destino = QRectF(VENTANA_ANCHO / 2 - 60, 0, 120, 54)
        self.pintar_cuerpo_dormido(pintor, destino)
        # los ojos cerraditos: se mecen con cada golpe (y respiran un poquito, como siempre)
        respira = 0.5 + 0.5 * math.sin(self.tiempo * 1.8)
        self.pintar_ojos_dormidos(pintor, destino, sueño * self.ojos_k * (0.6 + 0.25 * respira + 0.15 * self.golpe), -2.5 * self.golpe * k)
        # notitas que suben en vez de las z (sueña con tu canción)
        pintor.setOpacity(sueño)
        centro_x = VENTANA_ANCHO / 2
        color = self.luz_musica()
        for i, (dx, dy) in enumerate(self.lugares_z()):
            fase = (self.tiempo * 0.6 + i * 0.5) % 1.0
            alfa = int(255 * k * math.sin(fase * math.pi) * 0.8)
            pintor.setPen(con_transparencia(color, alfa))
            pintor.setFont(self.fuente_z[i])
            pintor.drawText(QPointF(centro_x + dx + 2 * math.sin(fase * 6), dy + 6 - fase * 6), "♪")
        pintor.restore()

    def pintar_isla_dormido(self, pintor, k):
        """La isla de música: compacta (portada, canción, ecualizador) o extendida (todo para controlarla).
        Al tocarla crece suave; el contenido de un tamaño se desvanece y aparece el del otro."""
        if self.al_lado():
            self.pintar_isla_lado("musica", pintor, 1 - suave(limitar(self.apertura * 3)))
            return
        isla = self.rect_isla_dormido()
        visible = QRectF(isla.right() - isla.width() * k, isla.top(), isla.width() * k, isla.height())
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
        acento = self.luz_musica()
        forma = self.pintar_fondo_isla(pintor, visible)
        if k < 0.35:
            return
        pintor.save()
        pintor.setClipPath(forma)
        base = pintor.opacity() * limitar((k - 0.35) / 0.65)
        e = suave(self.extension)
        # --- compacta ---
        if e < 0.6 and self.vista("musica") == "mucho":
            pintor.setOpacity(base * (1 - e / 0.6))
            self.pintar_mucho_musica(pintor, isla, acento, tenue)
        elif e < 0.6:
            pintor.setOpacity(base * (1 - e / 0.6))
            arte = QRectF(isla.left() + 10, isla.top() + 6, 26, 26)
            self.pintar_portada(pintor, arte, 7)
            x0, x1 = arte.right() + 9, isla.right() - 44
            ancho = int(x1 - x0)
            if self.vista("musica") == "mucho" and self.musica.get("duracion", 0) > 0:   # Mucho: progreso abajo
                riel = QRectF(x0, isla.bottom() - 6, x1 - x0 + 30, 2)
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(tenue(26))
                pintor.drawRoundedRect(riel, 1, 1)
                pintor.setBrush(acento)
                avance = limitar(self.posicion_musica() / max(1.0, self.musica.get("duracion", 1.0)))
                pintor.drawRoundedRect(QRectF(riel.left(), riel.top(), riel.width() * avance, 2), 1, 1)
            if ancho < 36:                                   # Poco: solo portada y ecualizador
                ancho = 0
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(x0, isla.top() + 4, ancho, 15), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(self.musica.get("titulo", ""), Qt.ElideRight, ancho))
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(x0, isla.top() + 18, ancho, 14), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(self.musica.get("artista", ""), Qt.ElideRight, ancho))
            self.pintar_ecualizador(pintor, QPointF(isla.right() - 38, isla.top() + 19), acento, 1.0)
        # --- extendida ---
        if e > 0.4:
            pintor.setOpacity(base * limitar((e - 0.4) / 0.6))
            arte = QRectF(isla.left() + 16, isla.top() + 14, 58, 58)
            self.pintar_portada(pintor, arte, 12)
            x0, x1 = arte.right() + 12, isla.right() - 52
            ancho = int(x1 - x0)
            pintor.setFont(self.fuente_isla)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(x0, isla.top() + 22, ancho, 20), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(self.musica.get("titulo", ""), Qt.ElideRight, ancho))
            pintor.setFont(self.fuente_texto)
            if self.zona_bajo_mouse == "mus_app":
                pintor.setPen(acento)
                texto = f"Abrir en {nombre_de_app(self.musica.get('app'))}  ↗"
            else:
                pintor.setPen(COLOR_TEXTO_SUAVE)
                texto = self.musica.get("artista", "")
            pintor.drawText(QRectF(x0, isla.top() + 42, ancho, 15), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(texto, Qt.ElideRight, ancho))
            self.pintar_ecualizador(pintor, QPointF(isla.right() - 34, isla.top() + 40), acento, 1.25)
            # progreso: 1:42 ━━━━●──── -2:19
            duracion = self.musica.get("duracion", 0.0)
            posicion = self.posicion_musica()
            y = isla.top() + 94
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            if duracion > 0:
                pintor.drawText(QRectF(isla.left() + 12, y - 8, 36, 16), Qt.AlignRight | Qt.AlignVCenter, formato_tiempo(posicion))
                pintor.drawText(QRectF(isla.right() - 48, y - 8, 40, 16), Qt.AlignLeft | Qt.AlignVCenter,
                                "-" + formato_tiempo(max(0.0, duracion - posicion)))
            else:
                pintor.drawText(QRectF(isla.left(), y - 8, isla.width(), 16), Qt.AlignCenter, "En vivo")
            riel = QRectF(isla.left() + 54, y - 2, isla.width() - 108, 4)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(tenue(24))
            if duracion > 0:
                pintor.drawRoundedRect(riel, 2, 2)
            if duracion > 0:
                lleno = riel.width() * posicion / duracion
                pintor.setBrush(acento)
                pintor.drawRoundedRect(QRectF(riel.left(), riel.top(), lleno, 4), 2, 2)
                pintor.setBrush(COLOR_TEXTO)
                radio = 6 if self.zona_bajo_mouse == "mus_progreso" else 4.5     # se agranda: "puedes tocarme"
                pintor.drawEllipse(QPointF(riel.left() + lleno, riel.center().y()), radio, radio)
            # controles y volumen
            zonas = self.zonas_isla_dormido()
            if zonas:
                for zona, dibujo in (("mus_ant", "anterior"), ("mus_pausa", "pausa" if self.musica.get("sonando") else "play"),
                                     ("mus_sig", "siguiente")):
                    caja = zonas[zona]
                    encima = self.zona_bajo_mouse == zona
                    pintor.setPen(Qt.NoPen)
                    pintor.setBrush(tenue(26 if encima else 14) if zona != "mus_pausa" else tenue(34 if encima else 22))
                    pintor.drawEllipse(caja.center(), caja.width() / 2, caja.height() / 2)
                    pintor.save()
                    pintor.translate(caja.center())
                    escala = 1.5 if zona == "mus_pausa" else 1.15
                    pintor.scale(escala, escala)
                    self.pintar_control_musica(pintor, QRectF(-8, -8, 16, 16), dibujo, True, False, tenue)
                    pintor.restore()
                color = COLOR_TEXTO if self.zona_bajo_mouse in ("mus_mute", "mus_vol") else COLOR_TEXTO_SUAVE
                nivel = 0.0 if self.silenciado else (self.nivel_volumen if self.nivel_volumen is not None else 0.5)
                self.pintar_bocina(pintor, zonas["mus_mute"].center(), color, self.silenciado or nivel == 0)
                if "mus_vol" in zonas:
                    riel = zonas["mus_vol"]
                    linea = QRectF(riel.left(), riel.center().y() - 2, riel.width(), 4)
                    pintor.setPen(Qt.NoPen)
                    pintor.setBrush(tenue(24))
                    pintor.drawRoundedRect(linea, 2, 2)
                    pintor.setBrush(acento)
                    pintor.drawRoundedRect(QRectF(linea.left(), linea.top(), linea.width() * nivel, 4), 2, 2)
                    pintor.setBrush(COLOR_TEXTO)
                    pintor.drawEllipse(QPointF(linea.left() + linea.width() * nivel, linea.center().y()), 5, 5)
                else:
                    for zona, texto in (("mus_vol_menos", "−"), ("mus_vol_mas", "+")):
                        pintor.setFont(self.fuente_negrita)
                        pintor.setPen(COLOR_TEXTO if self.zona_bajo_mouse == zona else COLOR_TEXTO_SUAVE)
                        pintor.drawText(zonas[zona], Qt.AlignCenter, texto)
        pintor.restore()

    NOMBRES_ISLAS = {"isla_abrir": ("Tu música", "rect_isla_dormido"),
                     "hoy_abrir": ("Tu semana y el clima", "rect_isla_hoy"),
                     "rend_abrir": ("Rendimiento", "rect_isla_rend"),
                     "enf_abrir": ("Modo enfoque", "rect_isla_enf"),
                     "mus_iniciar": ("Abrir tu música", "rect_isla_iniciar"),
}

    def rect_nombre_isla(self):
        """Dónde va el nombre de la isla que tienes bajo el mouse (o None)."""
        nombre = self.NOMBRES_ISLAS.get(self.zona_bajo_mouse)
        if nombre is None or self.apertura > 0.05 or self.guardado > 0.3 or self.barra_vista_visible():
            return None
        isla = getattr(self, nombre[1])()
        if self.al_lado():                                   # en un costado: a su lado
            return self.rect_etiqueta_lado(isla, nombre[0])
        return QRectF(isla.center().x() - 120, isla.bottom() + 4, 240, 20)

    def pintar_nombre_isla(self, pintor, sueño):
        caja = self.rect_nombre_isla()
        if caja is not None:
            self.pintar_etiqueta(pintor, self.NOMBRES_ISLAS[self.zona_bajo_mouse][0], caja.center(), sueño)
            pintor.setOpacity(1)

    def pintar_fondo_isla(self, pintor, visible):
        """El 'cuerpo' de una isla: una pastilla que flota, del mismo material que el mando. Devuelve su forma."""
        radio = radio_isla(visible)
        forma = pintar_superficie(pintor, visible, radio, "isla")
        if forma is not None:                          # un estilo con su propio material
            self.pintar_reflejo(pintor, forma, visible)
            self.pintar_latido_isla(pintor, visible)
            return forma
        forma = forma_redondeada(visible, radio)
        claro = self.config["tema"] == "claro"
        pintor.setPen(Qt.NoPen)
        for capa in range(4):                          # sombra en capas: se ve flotando, sin manchas
            pintor.setBrush(QColor(0, 0, 0, 11 - capa * 2 if claro else 20 - capa * 4))
            pintor.drawPath(forma_redondeada(visible.adjusted(-capa, 1 - capa, capa, 1 + capa * 1.8), radio + capa))
        fondo = QLinearGradient(visible.topLeft(), visible.bottomLeft())
        fondo.setColorAt(0, COLOR_ISLA_ARRIBA)
        fondo.setColorAt(1, COLOR_ISLA_ABAJO)
        pintor.setBrush(fondo)
        pintor.setPen(QPen(QColor(0, 0, 0, 14) if claro else QColor(255, 255, 255, 14), 1))
        pintor.drawPath(forma)
        pintor.setBrush(Qt.NoBrush)                    # Estándar: un filo de vidrio esmerilado por dentro
        pintor.setPen(QPen(QColor(255, 255, 255, 60 if claro else 22), 1))
        pintor.drawPath(forma_redondeada(visible.adjusted(1.5, 1.5, -1.5, -1.5), max(2.0, radio - 1.5)))
        self.pintar_reflejo(pintor, forma, visible)
        luz_de_abajo(pintor, visible, radio)
        self.pintar_latido_isla(pintor, visible)
        return forma

    def pintar_onda(self, pintor, borde, radio):
        """Con cada bombo, una onda de luz sale del borde y se desvanece al alejarse: como el parche de un tambor."""
        if self.bombo < 0.03 or borde.width() < 30:
            return
        lejos = suave(1 - self.bombo)                 # 0 recién pegó, 1 ya se fue
        color = self.luz_musica()
        pintor.save()
        pintor.setBrush(Qt.NoBrush)
        for atraso, fuerza in ((0.0, 0.55),):                     # suave: se siente, no deslumbra
            k = limitar((lejos - atraso) / (1 - atraso))
            if 0 < k < 1 or atraso == 0:
                d, vida = 1 + 4 * k, fuerza * (1 - k) ** 1.5
                for grosor, alfa in ((5 * (1 - k) + 2, 40), (0.8 + 1.2 * (1 - k), 170)):   # brillo ancho y línea fina
                    pintor.setPen(QPen(con_transparencia(color, int(alfa * vida)), grosor))
                    pintor.drawRoundedRect(borde.adjusted(-d, -d, d, d), radio + d, radio + d)
        pintor.restore()

    def pintar_latido_isla(self, pintor, visible):
        """Con tu canción, el borde de cada isla late con los bajos (del color de tu apariencia), y con cada bombo
        sale una onda de él."""
        self.pintar_onda(pintor, visible, radio_isla(visible))
        if self.golpe < 0.03 or visible.width() < 30:
            return
        color = self.luz_musica()
        luz_de_abajo(pintor, visible, radio_isla(visible), 0.3 + 1.3 * self.golpe, color)   # late su lucecita de abajo
        if self.flota():
            return
        pintor.save()                                   # y en las demás, todo el borde late con los bajos, como el parche de un tambor
        pintor.setBrush(Qt.NoBrush)
        pintor.setPen(QPen(con_transparencia(color, int(25 + 140 * limitar(self.golpe))), 1.2))
        pintor.drawPath(forma_redondeada(visible.adjusted(0.6, 0.6, -0.6, -0.6), max(2.0, radio_isla(visible) - 0.6)))
        pintor.restore()

    def pintar_isla_hoy(self, pintor, sueño):
        """Isla Hoy. Compacta: 11:41 AM | ☁ 24°. Extendida: hora grande, ciudad, fecha, la semana con hoy
        marcado y el clima de las próximas horas."""
        if self.al_lado():
            self.pintar_isla_lado("hoy", pintor, sueño)
            return
        k = suave(self.vis_hoy)
        if k < 0.01:
            return
        claro = self.config["tema"] == "claro"
        isla = self.rect_isla_hoy()
        pintor.save()
        pintor.setOpacity(sueño)
        visible = QRectF(isla.left(), isla.top(), isla.width() * k, isla.height())
        forma = self.pintar_fondo_isla(pintor, visible)
        if k < 0.35:
            pintor.restore()
            return
        pintor.setClipPath(forma)
        base = sueño * limitar((k - 0.35) / 0.65)
        e = suave(self.ext_hoy)
        ahora = QTime.currentTime()
        if self.doce_horas:
            hora_texto, sufijo = f"{(ahora.hour() + 11) % 12 + 1}:{ahora.minute():02d}", ("AM" if ahora.hour() < 12 else "PM")
        else:
            hora_texto, sufijo = f"{ahora.hour()}:{ahora.minute():02d}", ""
        clima = self.clima
        tipo, descripcion = tipo_de_clima(clima.get("codigo"), clima.get("es_dia", True)) if clima.get("ok") else ("nube", "")
        temp = f"{round(clima['temp'])}°" if clima.get("ok") else "--°"
        # --- compacta: 11:41 AM | ☁ 24° ---
        if e < 0.6 and self.vista("hoy") == "mucho":   # Mucho: hora grande, fecha completa y el clima con máx/mín
            pintor.setOpacity(base * (1 - e / 0.6))
            self.pintar_mucho_hoy(pintor, isla, hora_texto, sufijo, tipo, temp, claro)
        elif e < 0.6 and self.vista("hoy") == "poco":    # Poco: solo la hora
            pintor.setOpacity(base * (1 - e / 0.6))
            pintor.setFont(self.fuente_hoy)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(isla.left(), isla.top(), isla.width(), TRAPECIO_ALTO), Qt.AlignCenter, hora_texto)
        elif e < 0.6:
            pintor.setOpacity(base * (1 - e / 0.6))
            pintor.setFont(self.fuente_hoy)
            medida = pintor.fontMetrics()
            texto_hora = f"{hora_texto} {sufijo}".strip()
            if self.vista("hoy") == "mucho":                 # Mucho: también el día ("mar 1")
                texto_hora += "  ·  " + QLocale(QLocale.Spanish).toString(QDate.currentDate(), "ddd d").replace(".", "")
            ancho_total = medida.horizontalAdvance(texto_hora) + 21 + 22 + medida.horizontalAdvance(temp)
            x = isla.left() + (isla.width() - ancho_total) / 2
            y = isla.top() + TRAPECIO_ALTO / 2
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(x, isla.top(), 200, TRAPECIO_ALTO), Qt.AlignLeft | Qt.AlignVCenter, texto_hora)
            x += medida.horizontalAdvance(texto_hora) + 10
            pintor.setPen(QPen(QColor(0, 0, 0, 30) if claro else QColor(255, 255, 255, 30), 1))
            pintor.drawLine(QPointF(x, y - 7), QPointF(x, y + 7))
            x += 11
            pintar_clima(pintor, tipo, QPointF(x + 9, y), 17, claro)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(x + 21, isla.top(), 60, TRAPECIO_ALTO), Qt.AlignLeft | Qt.AlignVCenter, temp)
        # --- extendida ---
        if e > 0.4:
            pintor.setOpacity(base * limitar((e - 0.4) / 0.6))
            izquierda, derecha = isla.left() + 16, isla.right() - 16
            pintor.setFont(self.fuente_reloj)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(izquierda, isla.top() + 6, 140, 32), Qt.AlignLeft | Qt.AlignVCenter, hora_texto)
            if sufijo:
                ancho_hora = pintor.fontMetrics().horizontalAdvance(hora_texto)
                pintor.setFont(self.fuente_hoy)
                pintor.setPen(COLOR_TEXTO_SUAVE)
                pintor.drawText(QRectF(izquierda + ancho_hora + 4, isla.top() + 14, 30, 22), Qt.AlignLeft | Qt.AlignVCenter, sufijo)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            ciudad = clima.get("ciudad") or (self.config.get("ciudad_clima") or ciudad_de_mi_zona())
            encima = self.zona_bajo_mouse == "hoy_ciudad"
            fuente = QFont(self.fuente_texto)
            fuente.setUnderline(encima)
            pintor.setFont(fuente)
            pintor.setPen(COLOR_TEXTO if encima else COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(derecha - 120, isla.top() + 12, 120, 16), Qt.AlignRight | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(ciudad, Qt.ElideRight, 104) + "  ✎")
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            hoy = QDate.currentDate()
            fecha = QLocale(QLocale.Spanish).toString(hoy, "dddd d 'de' MMMM")
            pintor.drawText(QRectF(izquierda, isla.top() + 38, 230, 15), Qt.AlignLeft | Qt.AlignVCenter, fecha)
            # la semana: L M M J V S D con hoy en un circulito
            lunes = hoy.addDays(1 - hoy.dayOfWeek())
            paso = (derecha - izquierda) / 7
            for i, letra in enumerate("LMMJVSD"):
                dia = lunes.addDays(i)
                cx = izquierda + paso * (i + 0.5)
                es_hoy = dia == hoy
                pintor.setFont(self.fuente_texto)
                pintor.setPen(COLOR_LUZ if es_hoy else COLOR_TEXTO_GRIS)
                pintor.drawText(QRectF(cx - 12, isla.top() + 58, 24, 13), Qt.AlignCenter, letra)
                if es_hoy:
                    pintor.setPen(Qt.NoPen)
                    pintor.setBrush(COLOR_LUZ)
                    pintor.drawEllipse(QPointF(cx, isla.top() + 82), 10, 10)
                pintor.setFont(self.fuente_hoy if es_hoy else self.fuente_texto)
                pintor.setPen(COLOR_SOBRE_LUZ if es_hoy else COLOR_TEXTO)
                pintor.drawText(QRectF(cx - 12, isla.top() + 74, 24, 16), Qt.AlignCenter, str(dia.day()))
            pintor.setPen(QPen(QColor(0, 0, 0, 22) if claro else QColor(255, 255, 255, 18), 1))
            pintor.drawLine(QPointF(izquierda, isla.top() + 102), QPointF(derecha, isla.top() + 102))
            # el clima: ahora y las próximas horas
            if clima.get("ok"):
                columnas = [("Ahora", clima["temp"], clima["codigo"], clima["es_dia"])]
                columnas += [(hora_corta(h["hora"], self.doce_horas), h["temp"], h["codigo"], h["es_dia"]) for h in clima["horas"]]
                paso = (derecha - izquierda) / len(columnas)
                for i, (etiqueta, grados, codigo, es_dia) in enumerate(columnas):
                    cx = izquierda + paso * (i + 0.5)
                    pintor.setFont(self.fuente_texto)
                    pintor.setPen(COLOR_TEXTO_GRIS)
                    pintor.drawText(QRectF(cx - 30, isla.top() + 108, 60, 13), Qt.AlignCenter, etiqueta)
                    pintar_clima(pintor, tipo_de_clima(codigo, es_dia)[0], QPointF(cx, isla.top() + 134), 22, claro)
                    pintor.setFont(self.fuente_hoy)
                    pintor.setPen(COLOR_TEXTO)
                    pintor.drawText(QRectF(cx - 30, isla.top() + 148, 60, 16), Qt.AlignCenter, f"{round(grados)}°")
            else:
                pintor.setFont(self.fuente_texto)
                pintor.setPen(COLOR_TEXTO_SUAVE)
                aviso = clima.get("error") or "Buscando el clima"
                if clima.get("error", "").startswith("No encontré"):
                    aviso += "\nToca la ciudad para cambiarla."
                elif clima.get("error"):
                    aviso += "\nLo intento en un rato."
                pintor.drawText(QRectF(izquierda, isla.top() + 108, derecha - izquierda, 56), Qt.AlignCenter | Qt.TextWordWrap, aviso)
        pintor.restore()

    def pintar_isla_rend(self, pintor, sueño):
        """Isla Rendimiento. Compacta: anillito de CPU + % + lucecita de estado que late. Extendida: tres medidores
        de vidrio (CPU, GPU, RAM) y pastillas con la red y el disco."""
        if self.al_lado():
            self.pintar_isla_lado("rend", pintor, sueño)
            return
        k = suave(self.vis_rend)
        if k < 0.01:
            return
        claro = self.config["tema"] == "claro"
        isla = self.rect_isla_rend()
        pintor.save()
        pintor.setOpacity(sueño)
        forma = self.pintar_fondo_isla(pintor, QRectF(isla.left(), isla.top(), isla.width() * k, isla.height()))
        if k < 0.35:
            pintor.restore()
            return
        pintor.setClipPath(forma)
        base = sueño * limitar((k - 0.35) / 0.65)
        e = suave(self.ext_rend)
        r = self.rendimiento
        cpu = r.get("cpu")
        carga = max(cpu or 0, r.get("ram") or 0)
        estado = QColor(76, 196, 106) if carga < 70 else QColor(240, 190, 70) if carga < 90 else QColor(235, 90, 80)
        # --- compacta "Mucho": CPU, GPU y RAM con sus barritas ---
        if e < 0.6 and self.vista("rend") == "mucho":
            pintor.setOpacity(base * (1 - e / 0.6))
            self.pintar_mucho_rend(pintor, isla, r, claro)
        # --- compacta: un anillito de vidrio con tu CPU ---
        elif e < 0.6:
            pintor.setOpacity(base * (1 - e / 0.6))
            centro_y = isla.top() + TRAPECIO_ALTO / 2
            centro = QPointF(isla.left() + 22, centro_y)
            pintor.setPen(QPen(QColor(255, 255, 255, 22) if not claro else QColor(0, 0, 0, 22), 2.6))
            pintor.setBrush(Qt.NoBrush)
            pintor.drawEllipse(centro, 8, 8)
            lapiz = QPen(COLORES_RENDIMIENTO["cpu"], 2.6)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawArc(QRectF(centro.x() - 8, centro.y() - 8, 16, 16), 90 * 16, -int(360 * 16 * limitar((cpu or 0) / 100)))
            pintor.setFont(self.fuente_hoy)
            pintor.setPen(COLOR_TEXTO)
            if self.vista("rend") != "poco":                  # Poco: solo el anillito y la luz
                pintor.drawText(QRectF(isla.left() + 36, isla.top(), 44, TRAPECIO_ALTO), Qt.AlignLeft | Qt.AlignVCenter,
                                "--%" if cpu is None else f"{round(cpu)}%")
            late = 0.5 + 0.5 * math.sin(self.tiempo * (2 if carga < 70 else 5))   # late más rápido si va pesado
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(con_transparencia(estado, int(50 * late)))
            pintor.drawEllipse(QPointF(isla.right() - 18, centro_y), 6.5, 6.5)
            pintor.setBrush(estado)
            pintor.drawEllipse(QPointF(isla.right() - 18, centro_y), 3.5, 3.5)
        # --- extendida ---
        if e > 0.4:
            pintor.setOpacity(base * limitar((e - 0.4) / 0.6))
            pintor.setFont(self.fuente_hoy)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(isla.left() + 14, isla.top() + 6, 200, 20), Qt.AlignLeft | Qt.AlignVCenter, "Rendimiento")
            if self.config["modo_juego"] and self.barra_juego is not None and self.barra_juego.datos.get("juego"):
                pintor.setFont(self.fuente_texto)
                pintor.setPen(COLOR_TEXTO_SUAVE)
                pintor.drawText(QRectF(isla.right() - 150, isla.top() + 6, 136, 20), Qt.AlignRight | Qt.AlignVCenter,
                                "" + self.barra_juego.datos["juego"])

            def mbps(valor):
                return "--" if valor is None else (f"{valor:.1f}" if valor < 100 else f"{round(valor)}")
            # tres medidores de vidrio: CPU, GPU y RAM (como el reloj del modo enfoque)
            ram_detalle = "" if r.get("ram_usada") is None else f"{r['ram_usada']:.1f}/{r['ram_total']:.0f} GB"
            medidores = [("cpu", "CPU", cpu, ""), ("gpu", "GPU", r.get("gpu"), ""), ("ram", "RAM", r.get("ram"), ram_detalle)]
            paso = (isla.width() - 28) / 3
            for i, (clave, nombre, valor, detalle) in enumerate(medidores):
                centro = QPointF(isla.left() + 14 + paso * (i + 0.5), isla.top() + 66)
                self.pintar_anillo_3d(pintor, centro, 23, limitar((valor or 0) / 100), COLORES_RENDIMIENTO[clave], True,
                                      "--" if valor is None else f"{round(valor)}%", "", aura=False)
                pintor.setFont(self.fuente_texto)
                pintor.setPen(COLOR_TEXTO_SUAVE)
                pintor.drawText(QRectF(centro.x() - paso / 2, isla.top() + 96, paso, 14), Qt.AlignCenter,
                                nombre + (f" · {detalle}" if detalle else ""))
            # abajo: red y disco en pastillas de vidrio
            pastillas = [("bajada", f"↓ {mbps(r.get('bajada'))} Mbps", None), ("subida", f"↑ {mbps(r.get('subida'))} Mbps", None),
                         ("disco", "Disco " + ("--" if r.get("disco") is None else f"{round(r['disco'])}%"), r.get("disco"))]
            ancho = (isla.width() - 28 - 12) / 3
            for i, (clave, texto, porcentaje) in enumerate(pastillas):
                caja = QRectF(isla.left() + 14 + i * (ancho + 6), isla.top() + 120, ancho, 24)
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(QColor(0, 0, 0, 50) if not claro else QColor(0, 0, 0, 12))
                pintor.drawRoundedRect(caja.translated(0, 1), 12, 12)
                vidrio = QLinearGradient(caja.topLeft(), caja.bottomLeft())
                vidrio.setColorAt(0, QColor(255, 255, 255, 24) if not claro else QColor(255, 255, 255, 200))
                vidrio.setColorAt(1, QColor(255, 255, 255, 8) if not claro else QColor(240, 242, 246, 200))
                pintor.setBrush(vidrio)
                pintor.drawRoundedRect(caja, 12, 12)
                if porcentaje is not None:                     # el disco se "llena" por dentro
                    pintor.setBrush(con_transparencia(COLORES_RENDIMIENTO[clave], 70))
                    relleno = QPainterPath()
                    relleno.addRoundedRect(caja, 12, 12)
                    pintor.save()
                    pintor.setClipPath(relleno)
                    pintor.drawRect(QRectF(caja.left(), caja.top(), caja.width() * limitar(porcentaje / 100), caja.height()))
                    pintor.restore()
                pintor.setFont(self.fuente_texto)
                pintor.setPen(COLORES_RENDIMIENTO[clave].lighter(115) if not claro else COLOR_TEXTO)
                pintor.drawText(caja, Qt.AlignCenter, texto)
        pintor.restore()

    def luz_musica(self):
        """El color de la música: el de tu apariencia (dorado en Ruinas, ámbar en Analógico...). En Relieve claro la luz es
        blanca y no se vería: ahí va el color del texto."""
        return QColor(COLOR_TEXTO) if COLOR_LUZ.lightness() > 230 and self.config["tema"] == "claro" else QColor(COLOR_LUZ)

    def pintar_ecualizador(self, pintor, centro, color, escala):
        """Una bocinita: el cono empuja con los bajos y, con cada bombo, suelta una ondita. Sin música, descansa."""
        sonando = bool(self.musica.get("sonando"))
        empuje = suave(limitar(self.golpe)) if sonando else 0.0
        borde = 6.5 * escala
        pintor.save()
        pintor.setBrush(Qt.NoBrush)
        pintor.setPen(QPen(con_transparencia(color, 110 if sonando else 60), 1.1 * escala))
        pintor.drawEllipse(centro, borde, borde)                           # el aro de la bocina
        if sonando and self.bombo > 0.03:                                  # la ondita del bombo, que se va y se apaga
            lejos = suave(1 - self.bombo)
            radio = borde + 5 * escala * lejos
            pintor.setPen(QPen(con_transparencia(color, int(120 * (1 - lejos))), 1.0 * escala))
            pintor.drawEllipse(centro, radio, radio)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(color, 70 + int(120 * empuje) if sonando else 70))
        cono = (2.6 + 2.2 * empuje) * escala
        pintor.drawEllipse(centro, cono, cono)                             # el cono, que sale con cada bajo
        pintor.setBrush(con_transparencia(color, 235 if sonando else 120))
        pintor.drawEllipse(centro, 1.3 * escala, 1.3 * escala)             # su tapita
        pintor.restore()

    def pintar_musica_ritmo(self, pintor):
        """Despierto 'Al ritmo': portada grande, canción, artista, ⏮ ⏯ ⏭, progreso con tiempos y el volumen parado."""
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)   # sombrita según el tema
        tarjeta = self.rect_tarjeta_musica()
        zonas = self.zonas_musica()
        # portada
        arte = QRectF(tarjeta.left() + 6, tarjeta.top() + 6, 66, 66)
        self.pintar_portada(pintor, arte, 10)
        # canción y artista
        x = arte.right() + 10
        ancho = int(tarjeta.right() - x - 4)
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x, tarjeta.top() + 8, ancho, 18), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(self.musica.get("titulo", ""), Qt.ElideRight, ancho))
        pintor.setFont(self.fuente_texto)
        if self.zona_bajo_mouse in ("mus_app", "mus_app_t"):
            pintor.setPen(COLOR_LUZ)
            texto = f"Abrir en {nombre_de_app(self.musica.get('app'))}  ↗"
        else:
            pintor.setPen(COLOR_TEXTO_SUAVE)
            texto = self.musica.get("artista", "")
        pintor.drawText(QRectF(x, tarjeta.top() + 26, ancho, 15), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(texto, Qt.ElideRight, ancho))
        for zona, dibujo in (("mus_ant", "anterior"), ("mus_pausa", "pausa" if self.musica.get("sonando") else "play"),
                             ("mus_sig", "siguiente")):
            self.pintar_control_musica(pintor, zonas[zona], dibujo, self.zona_bajo_mouse == zona, zona == "mus_pausa", tenue)
        # progreso con tiempos (como en tu foto)
        duracion = self.musica.get("duracion", 0.0)
        barra = QRectF(arte.left(), tarjeta.bottom() - 18, tarjeta.right() - 4 - arte.left(), 3)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(tenue(28))
        pintor.drawRoundedRect(barra, 1.5, 1.5)
        if duracion > 0:
            pintor.setBrush(COLOR_TEXTO)
            pintor.drawRoundedRect(QRectF(barra.left(), barra.top(), barra.width() * self.posicion_musica() / duracion, 3), 1.5, 1.5)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            tiempos = QRectF(barra.left(), barra.bottom() + 1, barra.width(), 13)
            pintor.drawText(tiempos, Qt.AlignLeft | Qt.AlignVCenter, formato_tiempo(self.posicion_musica()))
            pintor.drawText(tiempos, Qt.AlignRight | Qt.AlignVCenter, formato_tiempo(duracion))
        # una rayita que separa la música de Brooh
        pintor.setPen(QPen(tenue(18), 1))
        pintor.drawLine(punto_en_pantalla(236, 24), punto_en_pantalla(236, 94))
    def pintar_portada(self, pintor, arte, radio):
        """La portada de la canción con esquinas redondas (o un degradado si la app no manda portada)."""
        forma = QPainterPath()
        forma.addRoundedRect(arte, radio, radio)
        pintor.save()
        pintor.setClipPath(forma, Qt.IntersectClip)
        if self.portada_musica is not None:
            pintor.drawImage(arte, self.portada_musica)
        else:
            degradado = QLinearGradient(arte.topLeft(), arte.bottomRight())
            degradado.setColorAt(0, QColor(255, 140, 90))
            degradado.setColorAt(1, QColor(150, 60, 160))
            pintor.fillRect(arte, degradado)
        pintor.restore()
        pintor.setPen(QPen(QColor(255, 255, 255, 22), 1))
        pintor.setBrush(Qt.NoBrush)
        pintor.drawRoundedRect(arte.adjusted(0.5, 0.5, -0.5, -0.5), radio, radio)

    def pintar_panel_musica(self, pintor):
        """Despierto con música: portada, canción, ⏮ ⏯ ⏭, progreso y volumen (junto a los ojos)."""
        caja = self.rect_panel_musica()
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)   # sombrita según el tema
        pintor.setPen(QPen(tenue(16), 1))
        pintor.setBrush(tenue(9))
        pintor.drawRoundedRect(caja, 14, 14)
        arte = QRectF(caja.left() + 8, caja.top() + 8, 40, 40)
        forma = QPainterPath()
        forma.addRoundedRect(arte, 8, 8)
        pintor.save()
        pintor.setClipPath(forma, Qt.IntersectClip)
        if self.portada_musica is not None:
            pintor.drawImage(arte, self.portada_musica)
        else:
            degradado = QLinearGradient(arte.topLeft(), arte.bottomRight())
            degradado.setColorAt(0, QColor(255, 140, 90))
            degradado.setColorAt(1, QColor(150, 60, 160))
            pintor.fillRect(arte, degradado)
        pintor.restore()
        x = arte.right() + 8
        ancho = int(caja.right() - x - 8)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x, caja.top() + 7, ancho, 14), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(self.musica.get("titulo", ""), Qt.ElideRight, ancho))
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(x, caja.top() + 20, ancho, 13), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(self.musica.get("artista", ""), Qt.ElideRight, ancho))
        zonas = self.zonas_musica()
        for zona, dibujo in (("mus_ant", "anterior"), ("mus_pausa", "pausa" if self.musica.get("sonando") else "play"),
                             ("mus_sig", "siguiente")):
            self.pintar_control_musica(pintor, zonas[zona], dibujo, self.zona_bajo_mouse == zona, zona == "mus_pausa", tenue)
        duracion = self.musica.get("duracion", 0.0)
        barra = QRectF(caja.left() + 10, caja.top() + 61, caja.width() - 20, 3)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(tenue(28))
        pintor.drawRoundedRect(barra, 1.5, 1.5)
        if duracion > 0:
            pintor.setBrush(COLOR_TEXTO)
            pintor.drawRoundedRect(QRectF(barra.left(), barra.top(), barra.width() * self.posicion_musica() / duracion, 3), 1.5, 1.5)
        self.pintar_volumen(pintor, zonas, tenue)

    def pintar_volumen(self, pintor, zonas, tenue):
        """Volumen: 🔈 y la barrita (o − / + si no se puede leer el volumen de la app)."""
        mute = zonas["mus_mute"]
        color = COLOR_TEXTO if self.zona_bajo_mouse == "mus_mute" else COLOR_TEXTO_SUAVE
        self.pintar_bocina(pintor, mute.center(), color, self.silenciado or self.nivel_volumen == 0)
        if "mus_vol" in zonas:
            riel = zonas["mus_vol"]
            nivel = 0.0 if self.silenciado else (self.nivel_volumen if self.nivel_volumen is not None else 0.5)
            linea = QRectF(riel.left(), riel.center().y() - 2, riel.width(), 4)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(tenue(28))
            pintor.drawRoundedRect(linea, 2, 2)
            pintor.setBrush(COLOR_LUZ)
            pintor.drawRoundedRect(QRectF(linea.left(), linea.top(), linea.width() * nivel, 4), 2, 2)
            encima = self.zona_bajo_mouse == "mus_vol" or (self.mouse_presionado and self.zona_presionada == "mus_vol")
            pintor.setBrush(COLOR_TEXTO)
            pintor.drawEllipse(QPointF(linea.left() + linea.width() * nivel, linea.center().y()), 6 if encima else 5, 6 if encima else 5)
        else:
            for zona, texto in (("mus_vol_menos", "−"), ("mus_vol_mas", "+")):
                caja_boton = zonas[zona]
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_BOTON_ENCIMA if self.zona_bajo_mouse == zona else tenue(18))
                pintor.drawRoundedRect(caja_boton, 9, 9)
                pintor.setFont(self.fuente_negrita)
                pintor.setPen(COLOR_TEXTO)
                pintor.drawText(caja_boton, Qt.AlignCenter, texto)

    def pintar_control_musica(self, pintor, rect, dibujo, encima, principal, tenue):
        pintor.setPen(Qt.NoPen)
        if principal or encima:
            pintor.setBrush(tenue(36 if principal else 22))
            pintor.drawEllipse(rect.center(), 11, 11)
        color = COLOR_TEXTO if encima or principal else COLOR_TEXTO_SUAVE
        pintor.setBrush(color)
        lapiz = QPen(color, 1.6)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        c = rect.center()
        if dibujo == "pausa":
            pintor.drawLine(c + QPointF(-2.5, -4), c + QPointF(-2.5, 4))
            pintor.drawLine(c + QPointF(2.5, -4), c + QPointF(2.5, 4))
        elif dibujo == "play":
            pintor.drawPolygon(QPolygonF([c + QPointF(-2.5, -4.5), c + QPointF(4.5, 0), c + QPointF(-2.5, 4.5)]))
        else:
            lado = 1 if dibujo == "siguiente" else -1
            pintor.drawPolygon(QPolygonF([c + QPointF(-3.5 * lado, -4), c + QPointF(2 * lado, 0), c + QPointF(-3.5 * lado, 4)]))
            pintor.drawLine(c + QPointF(4 * lado, -4), c + QPointF(4 * lado, 4))

    def pintar_bocina(self, pintor, c, color, silencio):
        lapiz = QPen(color, 1.4)
        lapiz.setCapStyle(Qt.RoundCap)
        lapiz.setJoinStyle(Qt.RoundJoin)
        pintor.setPen(lapiz)
        pintor.setBrush(color)
        pintor.drawPolygon(QPolygonF([c + QPointF(-6, -2), c + QPointF(-3, -2), c + QPointF(1, -5.5),
                                      c + QPointF(1, 5.5), c + QPointF(-3, 2), c + QPointF(-6, 2)]))
        pintor.setBrush(Qt.NoBrush)
        if silencio:
            pintor.drawLine(c + QPointF(3.5, -3), c + QPointF(8, 3))
            pintor.drawLine(c + QPointF(3.5, 3), c + QPointF(8, -3))
        else:
            pintor.drawArc(QRectF(c.x() - 3, c.y() - 4, 8, 8), -50 * 16, 100 * 16)
            pintor.drawArc(QRectF(c.x() - 4, c.y() - 7, 14, 14), -50 * 16, 100 * 16)

    # ======================================================
    #  7.7 La barra de botones
    # ======================================================
    def pintar_barra(self, pintor, opacidad):
        # Fondo de la barra: una cápsula un poco más clara
        fondo = self.rect_barra_lado() if self.al_lado() else rect_en_pantalla(BARRA_FONDO[0], BARRA_Y - 17, BARRA_FONDO[1], BARRA_Y + 17)
        claro = self.config["tema"] == "claro"
        if pintar_superficie(pintor, fondo, 17, "barra") is not None:   # un estilo con su propio material
            self.pintar_botones_barra(pintor, opacidad)
            self.pintar_nombres_barra(pintor, opacidad)
            return
        pintor.setPen(Qt.NoPen)                          # cápsula de vidrio: sombra, cuerpo y filo de luz arriba
        pintor.setBrush(QColor(0, 0, 0, 30 if not claro else 14))
        pintor.drawRoundedRect(fondo.translated(0, 1.6), 17, 17)
        cuerpo = QLinearGradient(fondo.topLeft(), fondo.bottomLeft())
        cuerpo.setColorAt(0, COLOR_BARRA_FONDO.lighter(125 if not claro else 103))
        cuerpo.setColorAt(1, COLOR_BARRA_FONDO.darker(110 if not claro else 103))
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(COLOR_BARRA_BORDE, 1))
        pintor.drawRoundedRect(fondo, 17, 17)
        pintor.setPen(QPen(QColor(255, 255, 255, 22 if not claro else 120), 0.8))
        pintor.drawLine(QPointF(fondo.left() + 16, fondo.top() + 0.8), QPointF(fondo.right() - 16, fondo.top() + 0.8))
        if self.golpe > 0.03:                            # la barra late con tu canción
            pintor.setPen(QPen(con_transparencia(self.luz_musica(), int(90 * self.golpe)), 1.2))
            pintor.setBrush(Qt.NoBrush)
            pintor.drawRoundedRect(fondo.adjusted(-1, -1, 1, 1), 18, 18)
        pintor.setPen(QPen(COLOR_LINEA, 1))
        pintor.drawLine(self.punto_barra(BARRA_SEPARADOR_X, -9), self.punto_barra(BARRA_SEPARADOR_X, 9))

        self.pintar_botones_barra(pintor, opacidad)
        self.pintar_nombres_barra(pintor, opacidad)

    def pintar_nombres_barra(self, pintor, opacidad):
        if self.marca_k > 0.02:                          # la rayita corre a la herramienta abierta, y se estira al ir rápido
            largo = (7 + min(16, abs(self.marca_vel) * 2.2)) * self.marca_k
            centro = self.punto_barra(self.marca_x, 15.2)
            pintor.setOpacity(opacidad * self.marca_k)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_LUZ)
            ancho, alto = (1.1, largo) if self.al_lado() else (largo, 1.1)
            pintor.drawRoundedRect(QRectF(centro.x() - ancho, centro.y() - alto, ancho * 2, alto * 2), 1.1, 1.1)
            pintor.setOpacity(opacidad)
        # El nombre del botón aparece arriba al pasar el mouse (solo si no tapa el contenido)
        if self.pantalla not in ("inicio", "aviso") or self.al_lado():     # en un costado va encima de todo: costado.py
            return
        for zona, _, x, nombre in BARRA:
            brillo = self.brillo.get(zona, 0.0)
            if brillo > 0.05 and self.zona_bajo_mouse == zona:
                if zona == "enfoque" and self.sesion is not None:
                    nombre = f"{self.sesion.tema} · faltan {self.sesion.texto_tiempo()}"
                self.pintar_etiqueta(pintor, nombre, punto_en_pantalla(x, BARRA_Y - 22 - 6 * brillo), opacidad * brillo,
                                     "" if zona == "enfoque" and self.sesion is not None else EN_CORTO.get(zona, ""))

    def herramienta(self, zona):
        return next((h for h in INVENTARIO if h["id"] == zona), None)

    def boton_activo(self, zona):
        """¿Este botón corresponde a lo que se ve ahora en la pantalla?"""
        return ((zona == "pdf" and self.pantalla == "pdf")
                or (zona in ("captura", "correo") and self.pantalla == zona)
                or (zona == "celular" and getattr(self, "ventana_celular", None) is not None and self.ventana_celular.isVisible())
                or (zona == "enfoque" and self.pantalla in ("enfoque", "enfoque_fin"))
                or (zona == "ia" and self.ia is not None and self.ia.isVisible())
                or (zona == "libreta" and self.ventana_libreta is not None and self.ventana_libreta.isVisible())
                or (self.pantalla == "pronto" and self.herramienta_pronto is not None
                    and self.herramienta_pronto["id"] == zona))

    def pintar_botones_barra(self, pintor, opacidad):
        """Al despertar aparecen uno tras otro, del centro hacia las orillas."""
        for zona, icono, x, _ in BARRA:
            self.pintar_boton_barra(pintor, zona, icono, x, opacidad * limitar(2 * opacidad - abs(x - PANTALLA_ANCHO / 2) / 150))

    def pintar_boton_barra(self, pintor, zona, icono, x, opacidad):
        brillo = self.brillo.get(zona, 0.0)
        sacude = math.sin(self.sacudida.get(zona, 0.0) * 45) * 4 * self.sacudida.get(zona, 0.0)
        presionado = self.mouse_presionado and self.zona_presionada == zona and self.zona_bajo_mouse == zona
        centro = self.punto_barra(x + sacude, 1.2 if presionado else -1.6 * brillo)
        pop = self.rebote.get(zona, 0.0)
        radio = RADIO_BOTON * (1 + 0.07 * brillo + 0.14 * math.sin(pop * math.pi) * pop - (0.06 if presionado else 0)
                               + 0.03 * self.golpe)        # crece con el mouse, se hunde al presionar, hace "pop"
        activo = self.boton_activo(zona)
        herramienta = self.herramienta(zona)
        disponible = herramienta is None or herramienta.get("listo", False)
        tamano = 0.9 * (1 + 0.1 * brillo + 0.22 * math.sin(pop * math.pi) * pop)       # el dibujo brinca un poquito más que su botón

        pintor.setOpacity(opacidad)
        pintor.setPen(Qt.NoPen)
        caja = QRectF(centro.x() - radio, centro.y() - radio, radio * 2, radio * 2)
        color_material = pintar_boton_material(pintor, caja, encima=brillo > 0.5, presionado=presionado, activo=activo,
                                               redondo=True)
        if color_material is not None:                       # un estilo con su propio material
            color = COLOR_ROJO if zona == "salir" and not activo else color_material
            pintor.setOpacity(opacidad * (1.0 if disponible else 0.4))
            self.dibujar_icono(pintor, icono, centro, tamano, color)
            pintor.setOpacity(opacidad)
            return
        dibujo_guardado(pintor, ("boton_barra", activo, presionado, round(brillo, 2)), caja, 14,
                        lambda p: self.pintar_esfera(p, centro, radio, brillo, activo, presionado))
        if activo:
            color = COLOR_LUZ
        elif zona == "salir":
            color = COLOR_ROJO
        else:
            color = self.mezclar_color(COLOR_TEXTO_SUAVE, COLOR_TEXTO, brillo)
        pintor.setOpacity(opacidad * (1.0 if disponible else 0.4))
        self.dibujar_icono(pintor, icono, centro, tamano, color)
        pintor.setOpacity(opacidad)

    def pintar_esfera(self, pintor, centro, radio, brillo, activo, presionado):
        """Estándar: el cuerpo redondo de un botón de la barra."""
        pintor.setPen(Qt.NoPen)
        if activo:                                           # presionado: aro de luz azul
            luz = QRadialGradient(centro, radio * 1.7)
            luz.setColorAt(0.5, con_transparencia(COLOR_LUZ, 90))
            luz.setColorAt(1.0, con_transparencia(COLOR_LUZ, 0))
            pintor.setBrush(luz)
            pintor.drawEllipse(centro, radio * 1.7, radio * 1.7)
            pintor.setBrush(COLOR_ACTIVO_FONDO)
            pintor.setPen(QPen(COLOR_LUZ, 1.3))
        else:
            if not presionado:                               # sombrita debajo: el botón "flota"
                pintor.setBrush(QColor(0, 0, 0, 45))
                pintor.drawEllipse(centro + QPointF(0, 1.3), radio, radio)
            base = self.mezclar_color(COLOR_BOTON, COLOR_BOTON_ENCIMA, brillo)
            esfera = QRadialGradient(centro + QPointF(-radio * 0.35, -radio * 0.45), radio * 1.5)
            esfera.setColorAt(0, base.lighter(135 if not presionado else 105))
            esfera.setColorAt(1, base.darker(112 if not presionado else 130))
            pintor.setBrush(esfera)
            pintor.setPen(QPen(QColor(255, 255, 255, 16), 0.8))
        pintor.drawEllipse(centro, radio, radio)

    def pintar_etiqueta(self, pintor, texto, centro, opacidad, detalle=""):
        """Cápsula con texto (el nombre que aparece al pasar el mouse) y, si hay, lo que hace en letra suave."""
        pintor.setOpacity(opacidad)
        pintor.setFont(self.fuente_negrita)
        desde, hasta = self.limites_etiqueta()
        texto = pintor.fontMetrics().elidedText(texto, Qt.ElideRight, int(hasta - desde - 16))
        ancho_nombre = pintor.fontMetrics().horizontalAdvance(texto)
        ancho = ancho_nombre + 16 + (QFontMetricsF(self.fuente_texto).horizontalAdvance(detalle) + 8 if detalle else 0)
        izquierda = limitar(centro.x() - ancho / 2, desde, hasta - ancho)          # no se sale
        caja = QRectF(izquierda, centro.y() - 8, ancho, 16)
        pintor.setPen(Qt.NoPen)                               # sombrita: flota encima de lo que haya detrás
        pintor.setBrush(QColor(0, 0, 0, 90))
        pintor.drawRoundedRect(caja.translated(0, 1.5), 8, 8)
        pintor.setPen(QPen(COLOR_ETIQUETA_BORDE, 1))
        fondo = QColor(COLOR_ETIQUETA_FONDO)
        fondo.setAlpha(250)                                   # sólida: el texto de atrás no se cuela
        pintor.setBrush(fondo)
        pintor.drawRoundedRect(caja, 8, 8)
        pintor.setPen(COLOR_TEXTO)
        if not detalle:
            pintor.drawText(caja, Qt.AlignCenter, texto)
            return
        pintor.drawText(caja.adjusted(8, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, texto)
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(caja.adjusted(16 + ancho_nombre, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, detalle)

    @staticmethod
    def mezclar_color(desde, hasta, cuanto):
        return QColor(int(mezclar(desde.red(), hasta.red(), cuanto)),
                      int(mezclar(desde.green(), hasta.green(), cuanto)),
                      int(mezclar(desde.blue(), hasta.blue(), cuanto)))

    def dibujar_icono(self, pintor, tipo, centro, tamano, color):
        pintar_icono(pintor, tipo, centro, tamano, color)     # (está en la sección 6b, la usan Brooh y la ventanilla)

    def dibujar_ojos(self, pintor, centro, ancho, alto, apertura=1.0, mirar=(0.0, 0.0)):
        if self.ojos_k < 0.01:
            return
        apertura *= self.ojos_k
        expresion = "curioso" if self.arrastrando_archivos else ("sorprendido" if self.pantalla == "aviso" else "normal")
        if expresion == "normal" and self.sesion is not None and self.sesion.aviso is not None:
            expresion = "preocupado"                 # te fuiste a YouTube: Brooh se preocupa
        if expresion == "normal" and self.ms_guino > 0:
            expresion = "guino"                      # ¡listo! (guardaste, empezaste, deshiciste)
        if expresion == "normal" and self.zona_bajo_mouse in ("e_empezar", "c_recortar", "soltar"):
            expresion = "emocionado"                 # vas a empezar algo
        if expresion == "normal" and self.sesion is not None and self.sesion.pausa is None and self.pantalla == "enfoque":
            expresion = "enfocado"
        if expresion == "normal" and self.musica_sonando() and self.pantalla == "inicio":
            expresion = "disfrutando"                # suena tu canción
        pintar_ojos(pintor, centro, ancho, alto, apertura, mirar, feliz=self.ms_feliz > 0, expresion=expresion)

    def apertura_ojos(self):
        """1 = abiertos. Al parpadear sigue curva_parpadeo (cierra, se queda un instante y abre con rebotito);
        los cuadros de APERTURA_OJOS_AL_PARPADEAR solo marcan el tiempo."""
        if self.cuadro_parpadeo is None:
            return 1.0
        total = len(APERTURA_OJOS_AL_PARPADEAR) * MS_POR_CUADRO_PARPADEO
        return curva_parpadeo(limitar((self.cuadro_parpadeo * MS_POR_CUADRO_PARPADEO + self.ms_en_cuadro) / total))

    # ---------- la hadita: cuando Brooh está libre, algo lo distrae ----------
    DURACION_HADA = 7000
    CAMINO_HADA = [(-82, -30), (-82, -30), (74, -24), (62, 20), (-70, 18), (0, -64)]

    def animar_hada(self):
        pos = QCursor.pos()
        if pos != self.pos_quieto:
            self.pos_quieto, self.ms_quieto = pos, 0
        else:
            self.ms_quieto += self.ms_paso
        self.ms_sin_hada += self.ms_paso
        if self.hada_ms >= 0:
            self.hada_ms += self.ms_paso
            if self.hada_ms >= self.DURACION_HADA or self.pantalla != "inicio" or self.apertura < 0.5:
                feliz = self.hada_ms >= self.DURACION_HADA
                self.hada_ms, self.ms_sin_hada = -1, 0
                if feliz:
                    self.ms_feliz = 1400                 # se acuerda de ti y te sonríe
        elif (self.pantalla == "inicio" and self.apertura > 0.9 and self.sesion is None
              and self.ms_quieto > 6000 and self.ms_sin_hada > 40000 and not self.config.get("no_molestar")):
            self.hada_ms = 0

    def pos_hada(self, centro):
        puntos = self.CAMINO_HADA
        t = limitar(self.hada_ms / self.DURACION_HADA, 0.0, 1.0) * (len(puntos) - 1)
        i = min(int(t), len(puntos) - 2)
        f = suave(t - i)
        x = mezclar(puntos[i][0], puntos[i + 1][0], f)
        y = mezclar(puntos[i][1], puntos[i + 1][1], f) + 3 * math.sin(self.tiempo * 6)   # flota
        return QPointF(centro.x() + x, centro.y() + y)

    def opacidad_hada(self):
        aparece = limitar(self.hada_ms / 400, 0.0, 1.0)
        se_va = limitar((self.DURACION_HADA - self.hada_ms) / 900, 0.0, 1.0)
        return min(aparece, se_va)

    def animar_mirada(self):
        """La mirada persigue al mouse con un resorte (llega, se pasa un pelito y se acomoda, como gelatina).
        Si no mueves el mouse un rato, de vez en cuando echa una miradita a un lado y regresa."""
        centro = self.centro_ojos_inicio()
        mouse = self.mapFromGlobal(QCursor.pos())
        meta_x = limitar((mouse.x() - centro.x()) / 180, -1.0, 1.0)
        meta_y = limitar((mouse.y() - centro.y()) / 140, -1.0, 1.0)
        self.ms_para_vistazo -= self.ms_paso
        if self.ms_quieto < 2500 or self.hada_ms >= 0:
            self.vistazo = (0.0, 0.0)
        elif self.ms_para_vistazo <= 0:
            mirando = self.vistazo != (0.0, 0.0)
            self.vistazo = (0.0, 0.0) if mirando else random.choice([(-0.7, 0.0), (0.7, 0.0), (0.0, -0.5), (0.5, 0.35)])
            self.ms_para_vistazo = random.randint(1800, 4200) if mirando else random.randint(500, 900)
        meta_x = limitar(meta_x + self.vistazo[0], -1.0, 1.0)
        meta_y = limitar(meta_y + self.vistazo[1], -1.0, 1.0)
        self.mirada_x, self.vel_mirada_x = resorte(self.mirada_x, self.vel_mirada_x, meta_x, 0.12, 0.72, -1.2, 1.2)
        self.mirada_y, self.vel_mirada_y = resorte(self.mirada_y, self.vel_mirada_y, meta_y, 0.12, 0.72, -1.2, 1.2)

    def mirada(self, centro, fuerza):
        """Hacia dónde miran los ojos: hacia el mouse, un poquito (con el resorte de animar_mirada)."""
        return self.mirada_x * 3 * fuerza, self.mirada_y * 2 * fuerza

    # ======================================================
    #  7.8 Lo que se ve dentro de la pantalla
    # ======================================================
    def ojos_despiertos(self):
        """(centro, ancho, alto, hacia dónde miran) de sus ojos en la pantalla: grandes en el inicio, chiquitos junto al título."""
        centro, titulo, k, tamano = self.centro_ojos_inicio(), self.centro_ojos_titulo(), suave(self.ojos_titulo), 1.0
        mirar = self.mirada(centro, 1.0)
        if self.pantalla != "inicio":
            mirar = self.mirada(titulo, mezclar(1.0, 0.3, k))
        else:
            tamano = mezclar(1.0, 0.85, suave(self.panel_musica))     # con música, los ojos se hacen un poquito
            if self.al_ritmo():
                tamano = mezclar(1.0, 0.78, suave(self.panel_musica)) * (1.0 + 0.06 * self.golpe)   # ...y "laten"
            if self.hada_ms >= 0:                      # se distrae: sigue a la hadita con la mirada
                hada = self.pos_hada(centro)
                mirar = (limitar((hada.x() - centro.x()) / 80, -1.0, 1.0) * 5,
                         limitar((hada.y() - centro.y()) / 50, -1.0, 1.0) * 3.5)
        return mezclar(centro, titulo, k), mezclar(26 * tamano, 7, k), mezclar(34 * tamano, 9, k), mirar

    def pintar_pantalla(self, pintor):
        opacidad = pintor.opacity()
        ojos_abiertos = self.apertura_ojos()
        if self.pantalla != self.pantalla_vista:
            lugar = {zona: i for i, (zona, *_) in enumerate(BARRA)}
            self.entrada_lado = -1 if lugar.get(self.pantalla, 9) < lugar.get(self.pantalla_vista, -1) else 1
            self.pantalla_vista, self.entrada_k = self.pantalla, 0.0

        if self.pantalla == "inicio":
            if not self.ojos_de_viaje():
                centro, ancho, alto, mirar = self.ojos_despiertos()
                self.dibujar_ojos(pintor, centro, ancho, alto, ojos_abiertos, mirar)
            if self.hada_ms >= 0:
                pintar_hada(pintor, self.pos_hada(self.centro_ojos_inicio()), self.tiempo, self.opacidad_hada())
            if self.al_lado():
                self.pintar_inicio_lado(pintor)
            elif self.panel_musica > 0.01:
                pintor.setOpacity(opacidad * suave(self.panel_musica))
                if self.al_ritmo():
                    self.pintar_musica_ritmo(pintor)
                else:
                    self.pintar_panel_musica(pintor)
                pintor.setOpacity(opacidad)
            elif self.panel_tablero > 0.01:                # sin música: tu día de un vistazo
                pintor.setOpacity(opacidad * suave(self.panel_tablero))
                self.pintar_tablero(pintor)
                pintor.setOpacity(opacidad)
            return

        # Encabezado: ojitos chiquitos + título + botón ✕ para regresar
        if not self.ojos_de_viaje():
            centro, ancho, alto, mirar = self.ojos_despiertos()
            self.dibujar_ojos(pintor, centro, ancho, alto, ojos_abiertos, mirar)
        titulos = {"pdf": "¿Dónde lo dejo?" if self.arrastrando_archivos else "Herramientas PDF", "islas": "Islas",
                   "respirar": "Respira conmigo",
                   "enfoque": "Modo enfoque", "enfoque_fin": "¡Sesión terminada!",
                   "captura": "Captura inteligente", "correo": "Correo",
                   "pronto": (self.herramienta_pronto or {}).get("nombre", ""), "aviso": ""}
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(COLOR_TEXTO)
        otra = next((n for z, _, _, n in BARRA if z == self.zona_bajo_mouse and not self.boton_activo(z)), None)
        if otra is not None:                                    # el mouse sobre otro botón: el título dice a dónde vas
            pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(self.adentro(0, 40, DENTRO_ANCHO, 60) if self.al_lado() else
                        rect_en_pantalla(MARGEN + 30, CONTENIDO_Y, PANTALLA_ANCHO - 40, CONTENIDO_Y + 18),
                        Qt.AlignVCenter | Qt.AlignLeft, otra or titulos.get(self.pantalla, ""))
        cerrar = self.zonas()["volver"]
        if self.zona_bajo_mouse == "volver":
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_BOTON_ENCIMA)
            pintor.drawEllipse(cerrar.center(), 9, 9)
        self.dibujar_icono(pintor, "close", cerrar.center(), 1.0,
                           COLOR_TEXTO if self.zona_bajo_mouse == "volver" else COLOR_TEXTO_GRIS)
        ayuda = self.zonas().get("ayuda")
        if ayuda is not None:                                   # discreto, igual que la ✕: gris y se aclara al pasar
            encima = self.zona_bajo_mouse == "ayuda"
            if encima:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_BOTON_ENCIMA)
                pintor.drawEllipse(ayuda.center(), 9, 9)
            pintor.setPen(COLOR_TEXTO if encima else COLOR_TEXTO_GRIS)
            pintor.setFont(self.fuente_negrita)
            pintor.drawText(ayuda, Qt.AlignCenter, "?")
        if self.entrada_k > 0.99:
            self.pintar_cuerpo(pintor)
            return
        # Recién abierta: su contenido entra desde el lado de su botón. Va en una imagen aparte para que todo aparezca parejo
        k, z = suave(self.entrada_k), pintor.deviceTransform().m11()
        hoja = self.adentro(-6, 62, DENTRO_ANCHO + 8, DESPIERTO_LADO[1] - 6) if self.al_lado() else rect_en_pantalla(0, 0, PANTALLA_ANCHO, BARRA_Y - 17)
        corre = (1 - k) * 34 * self.entrada_lado
        dx, dy = (0, corre) if self.al_lado() else (corre, 0)       # con la barra parada, entra desde arriba o desde abajo
        foto = QPixmap(math.ceil(hoja.width() * z), math.ceil(hoja.height() * z))
        foto.fill(Qt.transparent)
        en_foto = QPainter(foto)
        en_foto.setRenderHints(pintor.renderHints())
        en_foto.scale(z, z)
        en_foto.translate(-hoja.topLeft())
        self.pintar_cuerpo(en_foto)
        en_foto.end()
        pintor.save()
        pintor.setClipRect(hoja, Qt.IntersectClip)
        pintor.setOpacity(opacidad * k)
        pintor.drawPixmap(QRectF(hoja.x() + dx, hoja.y() + dy, foto.width() / z, foto.height() / z), foto, QRectF(foto.rect()))
        pintor.restore()

    def pintar_cuerpo(self, pintor):
        """Lo de cada herramienta, debajo de su título."""
        opacidad = pintor.opacity()
        if self.pantalla == "pdf" and self.arrastrando_archivos:
            self.pintar_mitades(pintor, self.donde_soltar())
        elif self.pantalla == "pdf":
            self.pintar_pantalla_pdf(pintor)
        elif self.pantalla == "correo":
            self.correo.pintar(pintor)
        elif self.pantalla == "islas":
            self.pintar_pantalla_islas(pintor)
        elif self.pantalla == "captura":
            self.pintar_pantalla_captura(pintor)
        elif self.pantalla == "respirar":
            self.pintar_respirar(pintor)
        elif self.pantalla == "enfoque" and self.sesion is not None:
            self.pintar_enfoque_vivo(pintor)
        elif self.pantalla == "enfoque":
            self.pintar_pantalla_enfoque(pintor)
        elif self.pantalla == "enfoque_fin":
            self.pintar_enfoque_fin(pintor)
        elif self.pantalla == "pronto":
            self.pintar_pantalla_pronto(pintor)
        elif self.pantalla == "aviso":
            pintor.setFont(self.fuente_titulo)
            pintor.setPen(COLOR_TEXTO)
            lado = self.al_lado()
            pintor.drawText(self.adentro(0, 110, DENTRO_ANCHO, 170) if lado else rect_en_pantalla(0, 44, PANTALLA_ANCHO, 62),
                            Qt.AlignHCenter | Qt.AlignBottom | Qt.TextWordWrap if lado else Qt.AlignCenter, self.aviso[0])
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(self.adentro(0, 176, DENTRO_ANCHO, 260) if lado else rect_en_pantalla(0, 62, PANTALLA_ANCHO, 78),
                            Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap if lado else Qt.AlignCenter, self.aviso[1])
        pintor.setOpacity(opacidad)

    # ---------- Pantalla: Convertir a PDF ----------
    def rect_soltar(self):
        return self.cuerpo_lado() if self.al_lado() else rect_en_pantalla(MARGEN, 36, PANTALLA_ANCHO - MARGEN, BARRA_Y - 24)

    def pintar_pantalla_pdf(self, pintor):
        """La pantalla chica de PDF solo recibe archivos: el trabajo se hace en la ventanilla."""
        zona = self.rect_soltar()
        encima = self.zona_bajo_mouse == "soltar"
        vivo = self.arrastrando_archivos or encima
        pozo = QLinearGradient(zona.topLeft(), zona.bottomLeft())           # hundido: oscuro arriba, más claro abajo
        pozo.setColorAt(0, QColor(0, 0, 0, 70))
        pozo.setColorAt(1, con_transparencia(COLOR_LUZ, 40) if self.arrastrando_archivos else QColor(255, 255, 255, 8))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(pozo)
        pintor.drawRoundedRect(zona, 12, 12)
        if vivo:                                                           # luz que respira en la orilla
            aura = 0.5 + 0.5 * math.sin(self.tiempo * 3)
            pintor.setPen(QPen(con_transparencia(COLOR_LUZ, int(60 + 80 * aura)), 2.4))
            pintor.setBrush(Qt.NoBrush)
            pintor.drawRoundedRect(zona.adjusted(-1, -1, 1, 1), 13, 13)
        lapiz = QPen(COLOR_LUZ if vivo else COLOR_LINEA, 1.2)
        lapiz.setStyle(Qt.DashLine)
        lapiz.setDashOffset(-self.tiempo * 6 if vivo else 0)               # la línea punteada "camina"
        pintor.setPen(lapiz)
        pintor.setBrush(Qt.NoBrush)
        pintor.drawRoundedRect(zona.adjusted(3, 3, -3, -3), 10, 10)
        if self.arrastrando_archivos:
            primera, segunda = "Suéltalos aquí ✦", "y elige qué hacer"
        elif self.ventanilla is not None:
            primera, segunda = "Tu ventanilla sigue abierta", "Haz clic para volver a ella"
        else:
            primera, segunda = "Arrastra tus archivos aquí", "o haz clic para elegirlos"
        flota = math.sin(self.tiempo * 2.2) * (2.5 if vivo else 1.2)          # el ícono flota (con su sombrita)
        y = zona.top() + (zona.height() - 70) / 2                             # en un costado es alta: va en medio
        icono = QPointF(zona.center().x(), y + 17 + flota - (2 if vivo else 0))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 50))
        pintor.drawEllipse(QPointF(icono.x(), y + 29), 9 - flota * 0.6, 2)
        self.dibujar_icono(pintor, "doc", icono, 1.1, COLOR_LUZ if vivo else COLOR_TEXTO_GRIS)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(zona.left(), y + 30, zona.width(), 16), Qt.AlignCenter, primera)
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(zona.left(), y + 46, zona.width(), 14), Qt.AlignCenter, segunda)

    def filas_islas(self):
        return [("t_musica", "Música", self.config["musica"]),
                ("t_hoy", "Hoy: hora, fecha y clima", self.config["hoy"]),
                ("t_rendimiento", "Rendimiento: CPU, GPU, RAM", self.config["rendimiento"]),
                ("t_juego", "Modo juego: FPS al jugar", self.config["modo_juego"])]

    def rect_fila(self, i):
        if self.al_lado():
            return self.adentro(0, 84 + i * 24, DENTRO_ANCHO, 106 + i * 24)
        return rect_en_pantalla(MARGEN - 4, 44 + i * 16, 206, 60 + i * 16)     # 4 filas caben arriba de la barra

    def rect_vista(self, i):
        if self.al_lado():
            return self.adentro(0, 212, DENTRO_ANCHO, 234)
        return rect_en_pantalla(230, 45 + i * 16, PANTALLA_ANCHO - MARGEN, 59 + i * 16)     # 4 botones arriba de la barra

    def pintar_filas(self, pintor, filas):
        """Filas de opciones: texto + interruptor (o › si la fila abre otra pantalla)."""
        for i, (zona, texto, activo) in enumerate(filas):
            fila = self.rect_fila(i)
            if self.zona_bajo_mouse == zona:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_RESALTE)
                pintor.drawRoundedRect(fila, 7, 7)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(fila.adjusted(6, 0, -34, 0), Qt.AlignVCenter | Qt.AlignLeft, texto.split(":")[0] if self.al_lado() else texto)
            if activo is None:                         # abre otra pantalla
                pintor.setFont(self.fuente_titulo)
                pintor.setPen(COLOR_TEXTO_SUAVE)
                pintor.drawText(QRectF(fila.right() - 24, fila.top(), 18, fila.height()), Qt.AlignCenter, "›")
                continue
            self.pintar_interruptor(pintor, QRectF(fila.right() - 30, fila.center().y() - 6.5, 24, 13), activo, zona)

    def pintar_interruptor(self, pintor, pista, activo, zona):
        """Interruptor 3D: canal hundido que se llena de luz y una perilla-esfera que se desliza con rebote."""
        k = self.perillas.get(zona, 1.0 if activo else 0.0)
        k += ((1.0 if activo else 0.0) - k) * 0.3                   # se desliza (no salta)
        self.perillas[zona] = k
        if pintar_interruptor_material(pintor, pista, k > 0.5):    # un estilo con su propio material
            return
        pintor.save()
        pintor.setPen(Qt.NoPen)
        canal = QLinearGradient(pista.topLeft(), pista.bottomLeft())
        apagado = COLOR_INTERRUPTOR_APAGADO
        canal.setColorAt(0, self.mezclar_color(apagado.darker(125), COLOR_LUZ.darker(125), k))
        canal.setColorAt(1, self.mezclar_color(apagado.lighter(110), COLOR_LUZ.lighter(105), k))
        pintor.setBrush(canal)
        pintor.drawRoundedRect(pista, 6.5, 6.5)
        pintor.setPen(QPen(QColor(0, 0, 0, 70), 0.8))                 # sombra interior arriba (hundido)
        pintor.drawLine(QPointF(pista.left() + 5, pista.top() + 1), QPointF(pista.right() - 5, pista.top() + 1))
        x = mezclar(pista.left() + 6.5, pista.right() - 6.5, k)
        centro = QPointF(x, pista.center().y())
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 60))
        pintor.drawEllipse(centro + QPointF(0, 1.1), 5.4, 5.4)
        esfera = QRadialGradient(centro + QPointF(-1.6, -2), 7)
        esfera.setColorAt(0, QColor(255, 255, 255))
        esfera.setColorAt(1, COLOR_PERILLA.darker(115))
        pintor.setBrush(esfera)
        pintor.drawEllipse(centro, 5.2, 5.2)
        pintor.restore()

    # ---------- Pantalla: Islas ----------
    def pintar_pantalla_islas(self, pintor):
        a = self.adentro if self.al_lado() else rect_en_pantalla
        titulo, otro, explica = ((2, 68, 180, 82), (2, 194, 180, 208), (2, 242, 180, 332)) if self.al_lado() else \
            ((MARGEN + 2, 32, 200, 44), (232, 32, PANTALLA_ANCHO, 44), (230, 64, PANTALLA_ANCHO - MARGEN, 108))
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(a(*titulo), Qt.AlignVCenter | Qt.AlignLeft, "JUNTO A BROOH DORMIDO")
        self.pintar_filas(pintor, self.filas_islas())
        pintor.setPen(QPen(COLOR_LINEA, 1))
        raya = self.adentro(2, 187, 178, 187) if self.al_lado() else rect_en_pantalla(218, 36, 218, 108)
        pintor.drawLine(raya.topLeft(), raya.bottomRight())
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(a(*otro), Qt.AlignVCenter | Qt.AlignLeft, "CON PESTAÑAS")
        modo = self.config.get("islas_arriba", "siempre")
        _, nombre, explicacion = next(m for m in MODOS_ISLAS_ARRIBA if m[0] == modo)
        caja = self.rect_vista(0)
        self.pintar_boton_relieve(pintor, caja, "", self.zona_bajo_mouse == "modo_islas", zona="modo_islas")
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(caja.adjusted(10, 0, -8, 0), Qt.AlignVCenter | Qt.AlignLeft, nombre)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(caja.adjusted(10, 0, -8, 0), Qt.AlignVCenter | Qt.AlignRight, "▸")
        pintor.drawText(a(*explica), Qt.AlignLeft | Qt.TextWordWrap, explicacion)

    # ---------- Pantalla: Próximamente ----------
    def pintar_pantalla_pronto(self, pintor):
        herramienta = self.herramienta_pronto or {}
        a = self.adentro if self.al_lado() else rect_en_pantalla
        donde, texto, pie = ((0, 124, 180, 154), (0, 166, 180, 210), (50, 222, 130, 238)) if self.al_lado() else \
            ((0, 37, PANTALLA_ANCHO, 67), (0, 69, PANTALLA_ANCHO, 82), (PANTALLA_ANCHO / 2 - 40, 86, PANTALLA_ANCHO / 2 + 40, 100))
        centro = a(*donde).center()
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_BOTON)
        pintor.drawEllipse(centro, 15, 15)
        self.dibujar_icono(pintor, herramienta.get("icono", "doc"), centro, 1.1, COLOR_TEXTO_SUAVE)
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(a(*texto), Qt.AlignCenter | (Qt.TextWordWrap if self.al_lado() else 0), herramienta.get("descripcion", ""))
        etiqueta = a(*pie)
        pintor.setBrush(con_transparencia(COLOR_LUZ, 34))
        pintor.drawRoundedRect(etiqueta, 7, 7)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_LUZ)
        pintor.drawText(etiqueta, Qt.AlignCenter, "Próximamente")

    # ======================================================
    #  7.9 Ver zonas (BROOH_ZONAS=1): dibuja las zonas clicables y el estado
    # ======================================================
    def pintar_depuracion(self, pintor):
        pintor.setOpacity(1)
        pintor.setFont(QFont("Consolas", 7))
        if self.apertura > 0.9:
            for zona, caja in self.zonas().items():
                pintor.setPen(QPen(QColor(255, 80, 80, 170), 1, Qt.DotLine))
                pintor.setBrush(Qt.NoBrush)
                pintor.drawRect(caja)
                pintor.setPen(QColor(255, 120, 120))
                pintor.drawText(caja.topLeft() + QPointF(1, 8), zona)
            estado = (f"apertura={self.apertura:.2f}  pantalla={self.pantalla}  "
                      f"mouse={self.zona_bajo_mouse}  ventanilla={'sí' if self.ventanilla else 'no'}")
            pintor.setPen(QColor(255, 220, 90))
            pintor.drawText(punto_en_pantalla(MARGEN, PANTALLA_ALTO - 4), estado)
        else:
            centro_x = VENTANA_ANCHO / 2
            pintor.setPen(QPen(QColor(255, 80, 80, 200), 1, Qt.DotLine))
            pintor.setBrush(Qt.NoBrush)
            pintor.drawPolygon(QPolygonF([
                QPointF(centro_x - TRAPECIO_ARRIBA / 2, 0), QPointF(centro_x + TRAPECIO_ARRIBA / 2, 0),
                QPointF(centro_x + TRAPECIO_ABAJO / 2, TRAPECIO_ALTO), QPointF(centro_x - TRAPECIO_ABAJO / 2, TRAPECIO_ALTO)]))

    # ======================================================
    #  7.10 Zonas donde se puede hacer clic
    # ======================================================
    def zonas(self):
        """Todas las zonas clicables que se ven ahora: {nombre: rectángulo en la ventana}."""
        resultado = {}
        for zona, _, x, _ in BARRA:
            r = RADIO_BOTON + 3
            centro = self.punto_barra(x, 0)
            resultado[zona] = QRectF(centro.x() - r, centro.y() - r, 2 * r, 2 * r)
        if self.pantalla != "inicio":
            a, derecha = (self.adentro, DENTRO_ANCHO) if self.al_lado() else (rect_en_pantalla, PANTALLA_ANCHO - MARGEN)
            resultado["volver"] = a(derecha - 18, CONTENIDO_Y, derecha, CONTENIDO_Y + 18)
            if self.pantalla in PANTALLA_A_DEMO:             # el «?» de ayuda, pequeñito junto a la ✕
                resultado["ayuda"] = a(derecha - 40, CONTENIDO_Y, derecha - 22, CONTENIDO_Y + 18)
        if self.pantalla == "pdf":
            resultado["soltar"] = self.rect_soltar()
        elif self.pantalla == "inicio" and self.panel_musica > 0.9:
            resultado.update(self.zonas_musica())
        elif self.pantalla == "inicio" and self.panel_tablero > 0.9:
            resultado.update(self.zonas_tablero())
        if self.pantalla == "captura":
            resultado.update(self.zonas_captura())
        if self.pantalla == "correo":
            resultado.update(self.correo.zonas())
        if self.pantalla == "enfoque":
            resultado.update(self.zonas_enfoque_vivo() if self.sesion is not None else self.zonas_enfoque())
        if self.pantalla == "enfoque_fin":
            resultado.update(self.zonas_enfoque_fin())
        if self.pantalla == "islas":
            for i, (zona, _, _) in enumerate(self.filas_islas()):
                resultado[zona] = self.rect_fila(i)
            resultado["modo_islas"] = self.rect_vista(0)
        return resultado

    def zona_en(self, punto):
        """¿Qué zona hay en este punto de la ventana? None si ninguna."""
        burbuja = self.rect_burbuja()
        if burbuja is not None and self.burbuja.get("al_tocar") and burbuja.contains(QPointF(punto)):
            return "burbuja"                                        # una burbuja que se puede tocar
        if self.apertura < 0.9:
            aviso = self.correo.rect_aviso()
            if aviso is not None and aviso.contains(QPointF(punto)):     # el sobre que trae tu personaje
                return "co_aviso"
            enrollado = self.apertura < 0.05 and self.enrollado_k > 0.5
            if enrollado:                                           # enrollado: la cejita con sus ojos
                if self.rect_ceja().adjusted(0, -self.arriba_islas(), 0, 0).contains(QPointF(punto)):
                    return "r_mostrar"
                if not self.config.get("islas_sueltas"):
                    return None
            ve = lambda isla: not enrollado or self.suelta(isla)    # enrollado: solo las islas que se quedan
            if self.apertura < 0.05 and self.rapidos > 0.6:         # los botones rápidos junto al mando
                for zona, caja in self.zonas_rapidos().items():
                    if caja.contains(QPointF(punto)):
                        return zona
            if self.guardado > 0.3:                                 # islas enrolladas: no reciben clics
                return None
            if self.apertura < 0.05 and self.barra_vista_visible() and not enrollado:     # − / + bajo la isla
                for zona, caja in self.zonas_barra_vista().items():
                    if caja.contains(QPointF(punto)):
                        return zona
            if self.apertura < 0.05 and self.vis_iniciar > 0.9 and ve("iniciar") and self.rect_isla_iniciar().contains(QPointF(punto)):
                return "mus_iniciar"                                 # "Abrir Spotify"
            if self.apertura < 0.05 and self.mini > 0.9 and ve("musica"):   # dormido con su isla de música
                for zona, caja in self.zonas_isla_dormido().items():
                    if caja.contains(QPointF(punto)):
                        return zona
            if self.apertura < 0.05 and self.vis_hoy > 0.9 and ve("hoy"):   # dormido con su isla Hoy
                for zona, caja in self.zonas_isla_hoy().items():
                    if caja.contains(QPointF(punto)):
                        return zona
            if self.apertura < 0.05 and self.vis_rend > 0.9 and ve("rend"):     # dormido con su isla Rendimiento
                for zona, caja in self.zonas_isla_rend().items():
                    if caja.contains(QPointF(punto)):
                        return zona
            if self.apertura < 0.05 and self.vis_enf > 0.9 and ve("enf"):   # dormido con tu sesión de enfoque
                for zona, caja in self.zonas_isla_enf().items():
                    if caja.contains(QPointF(punto)):
                        return zona
            return None
        for zona, caja in self.zonas().items():
            if caja.contains(QPointF(punto)):
                return zona
        return None

    # ======================================================
    #  7.11 Qué hace cada botón
    # ======================================================
    def avisar(self, titulo, detalle, ms=MS_AVISO):
        """Muestra un mensaje corto en la pantalla y luego regresa a los ojos."""
        self.aviso = (titulo, detalle)
        self.pantalla = "aviso"
        self.ms_aviso = ms
        self.ms_mantener_abierto = max(self.ms_mantener_abierto, ms)

    def sonar(self, nombre):
        self.sonidos.sonar(nombre)

    def sonido_de(self, zona):
        """Los botones no suenan: solo encender algo."""
        interruptores = {"t_hoy": "hoy",
                         "t_musica": "musica", "t_rendimiento": "rendimiento", "t_juego": "modo_juego"}
        return "encender" if zona in interruptores and not self.config.get(interruptores[zona]) else None

    def accion(self, zona):
        registro.debug("Clic en: %s", zona)
        if zona == "burbuja":
            al_tocar, self.burbuja = self.burbuja.get("al_tocar"), None
            if al_tocar:
                al_tocar()
            return
        self.sonar(self.sonido_de(zona))
        self.rebote[zona] = 1.0                          # el botón hace "pop" al soltarlo
        herramienta = self.herramienta(zona)
        if herramienta is not None:
            if herramienta["id"] == "pdf" and self.ventanilla is not None:
                self.ventanilla.mostrar()               # ya hay una ventanilla: volver a ella
            elif herramienta["id"] == "enfoque":
                if self.pantalla == "enfoque":
                    self.salir_de_enfoque()
                elif self.sesion is not None:              # ya hay una sesión: verla
                    self.pantalla, self.anillo_visto = "enfoque", 0.0
                else:
                    self.abrir_enfoque()
            elif herramienta["id"] == "ia":
                self.abrir_ia()
            elif herramienta["id"] == "libreta":
                self.abrir_libreta()
            elif herramienta["id"] == "celular":
                self.abrir_celular()
            elif herramienta.get("listo"):
                self.pantalla = "inicio" if self.pantalla == herramienta["id"] else herramienta["id"]
            else:                                   # bloqueada: se sacude y la pantalla dice "Próximamente"
                self.sacudida[zona] = 1.0
                self.herramienta_pronto = herramienta
                self.pantalla = "pronto"
        elif zona == "todo":
            self.los_comandos().abrir()
        elif zona == "opciones":
            self.abrir_ajustes()
        elif zona == "ayuda":
            self.esconder_globo_ayuda()
            self.abrir_manual(CAPITULO_DE_PANTALLA.get(self.pantalla))
        elif zona == "volver":
            self.cierre_enfoque = None
            self.pantalla = "inicio"
        elif zona.startswith(("dur_", "e_", "tema_", "f_")):
            self.accion_enfoque(zona)
        elif zona.startswith("v_"):
            self.accion_sesion(zona)
        elif zona == "salir":
            if self.ventanilla is not None and self.ventanilla.trabajando():     # apagar ahora dejaría el PDF a medias
                self.ventanilla.mostrar()
                self.ventanilla.cerrar()                               # no se cierra: ahí mismo te pide esperar
                return
            self.terminar_sesion(completa=False, en_silencio=True)     # lo que llevabas se guarda
            registro.info("Salir")
            salir = QApplication.exit                  # quit() le pregunta a cada ventana, y la de Brooh IA solo se esconde
            if not self.config.get("intro", True) or self.actor.ocupado or self.en_pantalla_completa:     # otro clic: ya
                salir()
            else:
                self.actor.despedirse(salir)
                QTimer.singleShot(9000, salir)         # pase lo que pase, se apaga

        # --- Herramientas PDF: recibir archivos (o volver a la ventanilla) ---
        elif zona == "soltar":
            if self.ventanilla is not None:
                self.ventanilla.mostrar()
            else:
                QTimer.singleShot(0, self.elegir_archivos)

        # --- Opciones ---
        elif zona == "isla_abrir":
            self.isla_musica_abierta, self.ms_cerrar_isla = True, 2500
            self.hoy_abierta = self.rend_abierta = self.enf_abierta = False   # una isla extendida a la vez
        elif zona == "hoy_abrir":
            self.hoy_abierta, self.ms_cerrar_hoy = True, 2500
            self.isla_musica_abierta = self.rend_abierta = self.enf_abierta = False
        elif zona == "rend_abrir":
            self.rend_abierta, self.ms_cerrar_rend = True, 2500
            self.isla_musica_abierta = self.hoy_abierta = self.enf_abierta = False
        elif zona == "mus_iniciar":
            self.iniciar_musica()
        elif zona.startswith("vis_"):
            _, isla, nivel = zona.split("_")
            self.cambiar_vista(isla, nivel=int(nivel))
        elif zona == "enf_abrir":
            self.enf_abierta, self.ms_cerrar_enf = True, 2500
            self.isla_musica_abierta = self.hoy_abierta = self.rend_abierta = False
        elif zona == "enf_cerrar":
            self.enf_abierta = False
        elif zona.startswith("enf_"):
            self.accion_sesion("v_" + zona[4:])
        elif zona == "rend_cerrar":
            self.rend_abierta = False
        elif zona == "t_rendimiento":
            self.config["rendimiento"] = not self.config["rendimiento"]
            guardar_config(self.config)
            self.encender_rendimiento(self.config["rendimiento"] or self.config["modo_juego"])
        elif zona == "t_juego":
            self.config["modo_juego"] = not self.config["modo_juego"]
            guardar_config(self.config)
            self.encender_juego(self.config["modo_juego"])
        elif zona == "hoy_cerrar":
            self.hoy_abierta = False
        elif zona == "hoy_ciudad":
            self.cambiar_ciudad()
        elif zona.startswith("c_"):
            self.accion_captura(zona)
        elif zona.startswith("co_"):
            self.correo.accion(zona)
        elif zona == "md_abrir":
            self.abrir_enfoque()
        elif zona.startswith("md_tema_"):
            tema = self.enfoque["temas"].get(zona[8:])
            if self.sesion is not None:
                self.pantalla, self.anillo_visto = "enfoque", 0.0
            elif tema is not None:                         # ▶ seguir con ese tema (misma duración que la última vez)
                self.empezar_enfoque(tema["nombre"], int(tema.get("plan", 60)))
        elif zona == "md_respirar":
            self.pantalla, self.respirar_desde = "respirar", time.monotonic()
        elif zona == "r_enrollar":
            self.config["enrollado"] = True
            guardar_config(self.config)
            self.isla_musica_abierta = self.hoy_abierta = self.rend_abierta = False
        elif zona == "r_mostrar":
            self.config["enrollado"] = False
            guardar_config(self.config)
        elif zona == "r_islas":
            self.config["islas_guardadas"] = not self.config.get("islas_guardadas")
            guardar_config(self.config)
            self.isla_musica_abierta = self.hoy_abierta = self.rend_abierta = False
        elif zona == "r_nomolestar":
            self.config["no_molestar"] = not self.config.get("no_molestar")
            guardar_config(self.config)
        elif zona == "modo_islas":                   # Discretas → Siempre visibles → Escondidas → ...
            modos = [m[0] for m in MODOS_ISLAS_ARRIBA]
            actual = self.config.get("islas_arriba", "siempre")
            self.config["islas_arriba"] = modos[(modos.index(actual) + 1) % len(modos)] if actual in modos else modos[0]
            guardar_config(self.config)
        elif zona == "t_hoy":
            self.config["hoy"] = not self.config["hoy"]
            guardar_config(self.config)
            self.encender_hoy(self.config["hoy"])
        elif zona == "isla_cerrar":
            self.isla_musica_abierta = False
        elif zona == "t_musica":
            self.config["musica"] = not self.config["musica"]
            guardar_config(self.config)
            self.encender_musica(self.config["musica"])
        elif zona in ("mus_ant", "mus_pausa", "mus_sig") and self.lector_musica is not None:
            self.lector_musica.ordenes.put({"mus_ant": "anterior", "mus_pausa": "pausa", "mus_sig": "siguiente"}[zona])
            if zona == "mus_pausa":                  # se ve al momento, y no "rebota" mientras la app confirma
                self.musica["posicion"], self.musica_hora = self.posicion_musica(), time.monotonic()
                self.musica["sonando"] = not self.musica.get("sonando")
                self.sonando_forzado, self.forzado_hasta = self.musica["sonando"], time.monotonic() + 2.5
                self.ultima_vez_sonando = time.monotonic()
        elif zona == "mus_progreso" and self.lector_musica is not None:
            zonas = self.zonas_isla_dormido() if self.apertura < 0.5 else self.zonas_musica()
            barra = zonas.get("mus_progreso")
            punto = getattr(self, "punto_soltado", None)
            if barra is not None and punto is not None:
                segundos = limitar((punto.x() - barra.left()) / barra.width()) * self.musica.get("duracion", 0.0)
                self.lector_musica.ordenes.put(("posicion", segundos))
                self.musica["posicion"], self.musica_hora = segundos, time.monotonic()   # se ve al instante
        elif zona.startswith("mus_app"):
            abrir_app_de_musica(self.musica.get("app", ""))
        elif zona == "mus_mute":
            if self.volumen.disponible:
                self.silenciado = not self.silenciado
                self.volumen.silenciar(self.musica.get("app", ""), self.silenciado)
            else:
                VolumenMusica.tecla("silencio")
        elif zona in ("mus_vol_menos", "mus_vol_mas"):
            self.cambiar_volumen(0.06 if zona == "mus_vol_mas" else -0.06)

    # ======================================================
    #  7.12 Mouse
    # ======================================================
    def mousePressEvent(self, evento):
        if evento.button() != Qt.LeftButton:
            return
        self.mouse_presionado = True
        self.moviendo_ventana = False
        self.punto_presionado = evento.globalPosition().toPoint()
        self.posicion_al_presionar = self.pos()
        if self.al_lado():
            self.altura_al_presionar = self.y() + self.rect_pastilla().center().y()
        self.zona_presionada = self.zona_en(evento.position())
        if self.zona_presionada == "mus_vol":
            self.poner_volumen_desde(evento.position())

    def mouseMoveEvent(self, evento):
        if self.abierto and time.monotonic() - self.hora_cuadro > 0.006:
            self.repaint()                       # lo que acompaña a tu mouse va pegado a él: no espera al reloj, hasta 160 veces por segundo
        if self.mouse_presionado and self.zona_presionada == "mus_vol":    # arrastrando el volumen
            self.poner_volumen_desde(evento.position())
            return
        if self.mouse_presionado and (evento.buttons() & Qt.LeftButton):
            distancia = evento.globalPosition().toPoint() - self.punto_presionado
            if (not self.moviendo_ventana and (self.config["mover_libre"] or self.al_lado()) and self.zona_presionada is None
                    and distancia.manhattanLength() > 5):
                self.moviendo_ventana = True
                self.setCursor(Qt.ClosedHandCursor)
            if self.moviendo_ventana and self.al_lado():         # en un costado: solo sube o baja por la orilla
                self.config["altura_lado"] = self.altura_al_presionar + distancia.y()
                self.aplicar_posicion()
            elif self.moviendo_ventana:
                self.mover_dentro_de_pantalla(self.posicion_al_presionar.x() + distancia.x(),
                                              self.posicion_al_presionar.y() + distancia.y())
            return
        zona = self.zona_en(evento.position())
        self.zona_bajo_mouse = zona
        if zona:
            self.setCursor(Qt.PointingHandCursor)
        elif self.config["mover_libre"] or self.al_lado():
            self.setCursor(Qt.OpenHandCursor)    # la manito de "agárrame"
        else:
            self.setCursor(Qt.ArrowCursor)

    def mouseReleaseEvent(self, evento):
        if evento.button() != Qt.LeftButton or not self.mouse_presionado:
            return
        self.punto_soltado = evento.position()
        self.mouse_presionado = False
        if self.moviendo_ventana:
            self.moviendo_ventana = False
            if self.al_lado():                                 # la altura donde quedó (ya dentro de la pantalla)
                self.config["altura_lado"] = self.y() + self.centro_lado
            else:
                self.config["posicion"] = [self.x() + VENTANA_ANCHO // 2, self.y()]
            guardar_config(self.config)
            self.setCursor(Qt.OpenHandCursor)
            return
        zona = self.zona_en(evento.position())
        if self.zona_presionada == "mus_vol":
            self.zona_presionada = None
            return
        if self.zona_presionada and zona == self.zona_presionada:
            self.accion(self.zona_presionada)
        elif self.zona_presionada is None and self.apertura < 0.5:
            self.abierto_por_clic = True      # modo "despertar con clic"

    def leaveEvent(self, evento):
        self.zona_bajo_mouse = None

    def revisar_mouse_encima(self):
        """En Mac, cuando usas otra app, Brooh no recibe 'el mouse se movió'. Por eso lo revisa él mismo:
        así los nombres de las herramientas y los botones se iluminan siempre."""
        if self.mouse_presionado or not self.isVisible():
            return
        self.ms_revisar_mouse = getattr(self, "ms_revisar_mouse", 0) - self.ms_paso
        if self.ms_revisar_mouse > 0:
            return
        self.ms_revisar_mouse = 36
        punto = self.mapFromGlobal(QCursor.pos())
        if not self.rect().contains(punto):
            if self.zona_bajo_mouse is not None and not self.underMouse():
                self.zona_bajo_mouse = None
            return
        zona = self.zona_en(QPointF(punto))
        if zona != self.zona_bajo_mouse:
            self.zona_bajo_mouse = zona

    # ======================================================
    #  7.13 Arrastrar y soltar archivos encima de Brooh
    # ======================================================
    def archivos_validos(self, datos):
        rutas = []
        for url in datos.urls():
            ruta = Path(url.toLocalFile())
            if tipo_de_archivo(ruta) and not ruta.name.startswith("~$"):   # ~$ = archivos temporales de Office
                rutas.append(ruta)
        return rutas

    def dragEnterEvent(self, evento):
        datos = evento.mimeData()
        if evento.source() is self or not any(u.isLocalFile() for u in datos.urls()):   # solo archivos
            return
        self.recibir_copia(evento)
        self.arrastrando_archivos = True
        self.pantalla = "pdf"                            # «¿Dónde lo dejo?»: Libreta o PDF
        self.punto_arrastre = evento.position()

    def mitades(self):
        """Al soltar un archivo eliges dónde: la Libreta (como tarea) a la izquierda o PDF a la derecha."""
        todo = self.rect_soltar()
        if self.al_lado():                               # en un costado: la Libreta arriba y PDF abajo
            alto = (todo.height() - 8) / 2
            return tuple(QRectF(todo.left(), todo.top() + i * (alto + 8), todo.width(), alto) for i in range(2))
        ancho = (todo.width() - 8) / 2
        return tuple(QRectF(todo.left() + i * (ancho + 8), todo.top(), ancho, todo.height()) for i in range(2))

    def pintar_mitades(self, pintor, donde):
        """donde: el lugar encendido, «libreta» o «pdf»."""
        for zona, (nombre, icono, primera, segunda) in zip(self.mitades(), (("libreta", "libreta", "Libreta", "como tarea"),
                                                                            ("pdf", "doc", "PDF", "convertir y unir"))):
            self.pintar_hueco(pintor, zona, icono, donde == nombre, primera, segunda)

    def pintar_hueco(self, pintor, zona, icono, vivo, primera, segunda):
        """Un lugar donde soltar cosas (se enciende cuando traes algo encima)."""
        pintor.setPen(QPen(COLOR_LUZ if vivo else COLOR_LINEA, 1.2, Qt.DashLine))
        pintor.setBrush(con_transparencia(COLOR_LUZ, 40 if vivo else 0))
        pintor.drawRoundedRect(zona.adjusted(1, 1, -1, -1), 12, 12)
        y = zona.top() + (zona.height() - 70) / 2
        pintar_icono(pintor, icono, QPointF(zona.center().x(), y + 17), 1.1, COLOR_LUZ if vivo else COLOR_TEXTO_GRIS)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(zona.left(), y + 30, zona.width(), 16), Qt.AlignCenter, primera)
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(zona.left(), y + 46, zona.width(), 14), Qt.AlignCenter, segunda)

    def donde_soltar(self):
        """¿En qué lugar está lo que arrastras: «libreta» o «pdf»? Se calcula al momento: aunque no muevas el
        mouse mientras Brooh se abre, el lugar que ves encendido es el que recibe el archivo."""
        if self.apertura <= 0.9:
            return "pdf"
        return next((n for n, r in zip(("libreta", "pdf"), self.mitades()) if r.contains(self.punto_arrastre)), "pdf")

    @staticmethod
    def recibir_copia(evento):
        """Siempre «copiar»: si aceptáramos «mover», la otra app borraría el texto o el archivo original."""
        evento.setDropAction(Qt.CopyAction)
        evento.accept()

    def dragMoveEvent(self, evento):
        self.recibir_copia(evento)
        self.punto_arrastre = evento.position()

    def dragLeaveEvent(self, evento):
        self.arrastrando_archivos = False

    def dropEvent(self, evento):
        self.arrastrando_archivos = False
        self.recibir_copia(evento)
        self.punto_arrastre = evento.position()
        archivos, donde = self.archivos_validos(evento.mimeData()), self.donde_soltar()
        if archivos and donde == "pdf":
            self.agregar_archivos(archivos)
        elif archivos and donde == "libreta":
            self.abrir_libreta()                         # la Libreta lo lee y pregunta de qué materia es
            self.ventana_libreta.recibir(archivos)
        else:                                            # lo que no sirve para PDF: a la Libreta, que guarda cualquier archivo
            rutas = [Path(u.toLocalFile()) for u in evento.mimeData().urls() if u.isLocalFile()]
            self.abrir_libreta()
            self.ventana_libreta.recibir(rutas)

    # ======================================================
    #  7.14 Convertir a PDF: elegir, convertir, terminar
    # ======================================================
    def elegir_archivos(self):
        self.dialogo_abierto = True
        filtro = "Documentos, imágenes y PDF (" + " ".join("*" + e for e in sorted(FORMATOS_ACEPTADOS)) + ")"
        rutas, _ = QFileDialog.getOpenFileNames(None, "Elige tus archivos", str(Path.home()), filtro)
        self.dialogo_abierto = False
        archivos = [Path(r) for r in rutas if not Path(r).name.startswith("~$")]
        if archivos:
            self.agregar_archivos(archivos)

    def elegir_carpeta(self):
        self.dialogo_abierto = True
        inicio = self.config["carpeta_pdf"] or str(Path.home())
        carpeta = QFileDialog.getExistingDirectory(None, "¿Dónde guardo los PDF?", inicio)
        self.dialogo_abierto = False
        if carpeta:
            self.config["carpeta_pdf"] = carpeta
            guardar_config(self.config)
            registro.info("Carpeta para los PDF: %s", carpeta)

    def agregar_archivos(self, archivos):
        """Con archivos, Brooh se transforma en ventanilla (o se los pasa a la que ya está abierta)."""
        registro.info("Archivos: %s", [a.name for a in archivos])
        if self.ventanilla is not None:
            self.ventanilla.agregar(archivos)
            self.ventanilla.mostrar()
            return
        self.ventanilla = Ventanilla(self, archivos, self.rect_visible())
        MiniBrooh(self.ventanilla, self)
        self.ventanilla.show()
        self.ventanilla.activateWindow()
        self.esconderse()                      # la pantallita se va: ahora Brooh es la ventanilla

    def ojos_en_tu_pantalla(self):
        """(centro en el monitor, ancho, alto) de sus ojos: de ahí salen los de la ventanilla y ahí regresan."""
        centro, ancho, alto, _ = self.ojos_despiertos()
        return QPointF(self.pos()) + centro, ancho, alto

    # ---------- Brooh en persona (actor.py) ----------
    def punto_ojos(self):
        """En qué punto de tu pantalla están sus ojos: de ahí sale de viaje y ahí regresa."""
        v = self.ventanilla
        if v is not None and v.isVisible() and not v.isMinimized() and not v.cerrando:
            return QPointF(v.mapToGlobal(v.posicion_ojos()))
        dormido = self.rect_pastilla().center() if self.al_lado() else QPointF(VENTANA_ANCHO / 2, 22)
        centro = self.centro_ojos_inicio() if self.apertura > 0.5 and self.pantalla == "inicio" else dormido
        return QPointF(self.pos()) + centro

    def animar_ojos(self):
        """Se cierran cuando él sale de viaje y se abren al regresar; y van del centro al título de cada pantalla."""
        self.ojos_k = limitar(self.ojos_k + (-self.ms_paso / 110 if self.actor.fuera else self.ms_paso / 220))
        self.ojos_titulo += ((0.0 if self.pantalla == "inicio" else 1.0) - self.ojos_titulo) * 0.16
        self.entrada_k += (1.0 - self.entrada_k) * 0.15
        meta = next((x for zona, _, x, _ in BARRA if zona == self.zona_de_pantalla()), None)
        self.marca_k += ((0.0 if meta is None else 1.0) - self.marca_k) * 0.2
        if meta is not None:
            if self.marca_k < 0.25 and not self.marca_vel:       # estaba apagada: nace en su lugar
                self.marca_x = meta
            self.marca_vel = (self.marca_vel + (meta - self.marca_x) * 0.16) * 0.6
            self.marca_x += self.marca_vel
        else:
            self.marca_vel = 0.0

    def zona_de_pantalla(self):
        """A qué botón de la barra pertenece lo que se ve."""
        return {"enfoque_fin": "enfoque", "respirar": "enfoque", "pronto": (self.herramienta_pronto or {}).get("id")}.get(self.pantalla, self.pantalla)

    def esconderse(self):
        self.pantalla = "inicio"
        self.hide()
        self.reloj.stop()

    def reaparecer(self, poco_a_poco=True):
        """Vuelve arriba (al cerrar o minimizar la ventanilla, o después de una captura), apareciendo suave."""
        if self.recorte is not None and self.recorte.isVisible():  # estás recortando la pantalla
            return
        self.pantalla = "inicio"
        self.aplicar_posicion()
        if poco_a_poco:
            self.oculto = 0.97                        # el mismo desvanecido de cuando sales de la pantalla completa
            self.setWindowOpacity(1 - suave(self.oculto))
        self.show()
        self.raise_()                                 # por encima de los bordes azules del modo enfoque
        self.reloj.start(self.ms_paso)

    def al_cerrar_ventanilla(self):
        """La ventanilla se encogió de regreso: Brooh vuelve a su lugar."""
        self.ventanilla = None
        self.reaparecer(poco_a_poco=False)            # la ventanilla ya se encogió hasta aquí: el relevo no se nota

    # ---------- tu música ----------
    def encender_musica(self, activar):
        """Empieza (o deja) de escuchar qué suena en tus apps de música."""
        if activar and self.saliendo:
            return
        if activar and self.lector_musica is None:
            self.lector_musica = LectorMusica()
            _HILOS_VIVOS.append(self.lector_musica)
            lector = self.lector_musica
            lector.finished.connect(lambda: _HILOS_VIVOS.remove(lector) if lector in _HILOS_VIVOS else None)
            lector.cambio.connect(self.al_cambiar_musica)
            QApplication.instance().aboutToQuit.connect(self.apagar_musica)
            lector.start()
            if os.name == "nt" and self.lector_bajos is None:     # los bajos de verdad (en Mac, el pulso de siempre)
                try:
                    from bajos import LectorBajos              # usa numpy: si falta, sigue el medidor de volumen
                    self.lector_bajos = LectorBajos()
                    _HILOS_VIVOS.append(self.lector_bajos)
                    self.lector_bajos.start()
                except ImportError as error:
                    registro.info("Bajos no disponibles: %s", error)
        elif not activar:
            self.apagar_musica()
            self.musica = {"disponible": None}

    def apagar_musica(self):
        if self.lector_bajos is not None:
            self.lector_bajos.seguir = False
            self.lector_bajos.wait(1500)
            if self.lector_bajos in _HILOS_VIVOS:
                _HILOS_VIVOS.remove(self.lector_bajos)
            self.lector_bajos = None
        if self.lector_musica is not None:
            self.lector_musica.seguir = False
            self.lector_musica.wait(1500)
            self.lector_musica = None

    def al_cambiar_musica(self, datos):
        if datos.get("hay") and time.monotonic() < getattr(self, "forzado_hasta", 0):
            if datos.get("sonando") != self.sonando_forzado:  # la app todavía no se entera de tu clic: no rebotar
                datos = dict(datos, sonando=self.sonando_forzado, posicion=self.posicion_musica())
            else:
                self.forzado_hasta = 0                         # ya coincide: listo
        if datos.get("portada") != self.musica.get("portada"):
            imagen = QImage.fromData(datos["portada"]) if datos.get("portada") else QImage()
            self.portada_musica = None if imagen.isNull() else imagen
        self.musica, self.musica_hora = datos, time.monotonic()
        if datos.get("sonando"):
            self.ultima_vez_sonando = time.monotonic()
        app = datos.get("app") or ""
        if datos.get("hay") and app and es_app_de_musica(app) and self.config.get("ultima_app_musica") != app:
            self.config["ultima_app_musica"] = app           # para ofrecerte abrirla cuando la cierres
            guardar_config(self.config)
        if self.reproducir_al_abrir and datos.get("hay") and self.lector_musica is not None:
            if time.monotonic() < self.reproducir_al_abrir and not datos.get("sonando"):
                self.lector_musica.ordenes.put("pausa")      # se abrió: ¡play! (sin que tengas que ir a Spotify)
            self.reproducir_al_abrir = 0.0

    def isla_iniciar_visible(self):
        """La isla de música no desaparece: si cerraste tu app de música, se queda como 'Abrir Spotify'."""
        if not (self.config["musica"] and self.al_ritmo() and self.config.get("ultima_app_musica")):
            return False
        return self.mini < 0.5 and not self.isla_dormido_visible(QPointF(-99999, -99999))

    @a_escala_de_islas
    def rect_isla_iniciar(self):
        if self.al_lado():
            return self.riel()["musica"]
        derecha = VENTANA_ANCHO / 2 - TRAPECIO_ARRIBA / 2 - 8 - self.empuje_islas()
        return QRectF(derecha - 196, self.arriba_islas(), 196, TRAPECIO_ALTO)

    def iniciar_musica(self):
        app = self.config.get("ultima_app_musica") or ""
        nombre = nombre_de_app(app)
        if self.musica.get("hay") and self.lector_musica is not None:   # está abierta pero en pausa: play
            self.lector_musica.ordenes.put("pausa")
            self.musica["sonando"] = True
            return
        if abrir_app_de_musica(app):
            self.reproducir_al_abrir = time.monotonic() + 25
            self.decir(f"Abriendo {nombre}", segundos=3, importante=True)
        else:
            self.decir(f"No pude abrir {nombre}", segundos=3, importante=True)

    def pintar_isla_iniciar(self, pintor, sueño):
        """'Abrir Spotify': logo de la app, su nombre y un botón ▶ de vidrio. Un toque y suena."""
        k = suave(self.vis_iniciar)
        if k < 0.01:
            return
        isla = self.rect_isla_iniciar()
        app = self.config.get("ultima_app_musica") or ""
        nombre = nombre_de_app(app)
        verde = QColor(30, 215, 96) if "spotify" in app.lower() else COLOR_LUZ
        pintor.save()
        pintor.setOpacity(sueño)
        visible = QRectF(isla.right() - isla.width() * k, isla.top(), isla.width() * k, isla.height())
        if self.lugar() == "izquierda":                                      # sale desde su orilla
            visible.moveLeft(isla.left())
        forma = self.pintar_fondo_isla(pintor, visible)
        if k < 0.35:
            pintor.restore()
            return
        pintor.setClipPath(forma)
        pintor.setOpacity(sueño * limitar((k - 0.35) / 0.65))
        encima = self.zona_bajo_mouse == "mus_iniciar"
        if self.al_lado():
            self.pintar_iniciar_lado(pintor, isla, verde, encima)
            pintor.restore()
            return
        centro = QPointF(isla.left() + 22, isla.center().y())               # el logo: círculo con 3 ondas
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(verde)
        pintor.drawEllipse(centro, 10, 10)
        lapiz = QPen(QColor(18, 18, 18), 1.6)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        for i, (ancho, y) in enumerate(((11, -3.2), (9, 0.3), (7, 3.4))):
            camino = QPainterPath(QPointF(centro.x() - ancho / 2, centro.y() + y))
            camino.quadTo(QPointF(centro.x(), centro.y() + y - 2.2), QPointF(centro.x() + ancho / 2, centro.y() + y + 0.8))
            pintor.drawPath(camino)
        x0 = isla.left() + 40
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x0, isla.top() + 4, 120, 16), Qt.AlignLeft | Qt.AlignVCenter,
                        f"Abrir {nombre}" if not self.musica.get("hay") else (self.musica.get("titulo") or nombre))
        pintor.setFont(self.fuente_texto)
        pintor.setPen(verde if encima else COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(x0, isla.top() + 18, 120, 14), Qt.AlignLeft | Qt.AlignVCenter,
                        "Toca para escuchar" if not self.musica.get("hay") else "En pausa · toca ▶")
        boton = QPointF(isla.right() - 21, isla.center().y())                # ▶ de vidrio que respira
        respira = 0.5 + 0.5 * math.sin(self.tiempo * 2)
        presionado = self.mouse_presionado and self.zona_presionada == "mus_iniciar" and encima
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(verde, int(30 + 40 * respira)))
        pintor.drawEllipse(boton, 13, 13)
        if not presionado:
            pintor.setBrush(QColor(0, 0, 0, 70))
            pintor.drawEllipse(boton + QPointF(0, 1.3), 10, 10)
        else:
            boton = boton + QPointF(0, 1)
        esfera = QRadialGradient(boton + QPointF(-3, -4), 14)
        esfera.setColorAt(0, verde.lighter(130))
        esfera.setColorAt(1, verde.darker(125))
        pintor.setBrush(esfera)
        pintor.drawEllipse(boton, 10, 10)
        pintor.setBrush(QColor(18, 18, 18))
        pintor.drawPolygon(QPolygonF([boton + QPointF(-3, -4.5), boton + QPointF(-3, 4.5), boton + QPointF(4.5, 0)]))
        pintor.restore()

    def posicion_musica(self):
        posicion = self.musica.get("posicion", 0.0)
        if self.musica.get("sonando"):
            posicion += time.monotonic() - self.musica_hora
        return limitar(posicion, 0, max(0.0, self.musica.get("duracion", 0.0)))

    def al_ritmo(self):
        return self.config.get("estilo_musica") == "ritmo"

    def musica_sonando(self):
        """Dormido: las alitas solo salen mientras suena una canción."""
        return bool(self.config["musica"] and self.musica.get("hay") and self.musica.get("sonando"))

    def baile(self):
        """Qué baila el personaje con lo que suena: tranquila, urbana, pop o electronica (bajos.py). None sin música.
        Sin el oído de los bajos (Mac, sin numpy), se mece tranquilo."""
        if not self.musica_sonando():
            return None
        nuevo = self.lector_bajos.oido.baile()[0] if self.lector_bajos is not None and self.lector_bajos.funciona \
            else "tranquila"
        ahora = time.monotonic()
        actual, desde = getattr(self, "estilo_baile", (nuevo, 0.0))
        if nuevo == actual or ahora - desde > 3:          # cambia de baile solo si el nuevo dura 3 s
            self.estilo_baile = (nuevo, ahora)                 # desde: la última vez que se oyó este estilo
            return nuevo
        return actual

    def actualizar_golpe(self):
        """Qué tan fuerte suena la canción ahorita (0 a 1). Lo llaman Brooh y la ventanilla; corre máx. cada 30 ms."""
        ahora = time.monotonic()
        if ahora - self.hora_golpe < 0.03:
            return
        self.hora_golpe = ahora
        oido = self.lector_bajos.oido if self.lector_bajos is not None and self.lector_bajos.funciona else None
        if self.musica_sonando():                         # (en los dos estilos: Brooh sigue el ritmo en todos lados)
            if oido is not None:                           # los bajos de verdad: Brooh late con el bombo, no con la voz
                pico = oido.bajo
                if oido.bombos != self.bombos_vistos:
                    self.bombos_vistos, self.bombo = oido.bombos, 1.0
            else:
                pico = self.volumen.pico(self.musica.get("app", ""))
                if pico is not None and pico > self.golpe + 0.25:        # sin bajos: un salto fuerte cuenta como bombo
                    self.bombo = 1.0
            if pico is None:                   # sin medidor: un pulso a 120 golpes por minuto
                pico = max(0.0, math.sin(ahora * math.pi * 2)) ** 3
            # sube rápido con cada golpe y baja despacito (así se ve "bailar" y no temblar)
            self.golpe = pico if pico > self.golpe else self.golpe * 0.82 + pico * 0.18
        else:
            self.golpe *= 0.8

    # ---------- isla Hoy ----------
    def encender_hoy(self, activar):
        if activar and self.saliendo:
            return
        if activar and self.lector_clima is None:
            self.lector_clima = LectorClima(self.config.get("ciudad_clima") or ciudad_de_mi_zona())
            _HILOS_VIVOS.append(self.lector_clima)
            lector = self.lector_clima
            lector.finished.connect(lambda: _HILOS_VIVOS.remove(lector) if lector in _HILOS_VIVOS else None)
            lector.listo.connect(self.al_llegar_clima)
            QApplication.instance().aboutToQuit.connect(self.apagar_hoy)
            lector.start()
        elif not activar:
            self.apagar_hoy()

    def apagar_hoy(self):
        if self.lector_clima is not None:
            self.lector_clima.seguir = False
            if not self.lector_clima.wait(1500):           # estaba esperando a internet: no lo esperamos más
                self.lector_clima.listo.disconnect()
            self.lector_clima = None

    def al_llegar_clima(self, datos):
        if datos.get("ok") or not self.clima.get("ok"):      # si falla, nos quedamos con el último clima bueno
            self.clima = datos

    @a_escala_de_islas
    def rect_isla_hoy(self):
        """La isla Hoy, a la derecha del mando. Compacta 138 x 38; extendida 264 x 172."""
        k = suave(self.ext_hoy)
        ancho, alto = mezclar(self.ancho_isla("hoy"), 264, k), mezclar(self.alto_isla("hoy"), 172, k)
        if self.al_lado():
            return self.riel()["hoy"]
        izquierda = VENTANA_ANCHO / 2 + TRAPECIO_ARRIBA / 2 + 8 + 62 * suave(self.alas) + self.empuje_islas()
        return QRectF(izquierda, self.arriba_islas(), ancho, alto)

    @a_escala_de_islas
    def zonas_isla_hoy(self):
        if self.al_lado():
            return self.zonas_isla_lado("hoy")
        isla = self.rect_isla_hoy()
        if self.ext_hoy < 0.05:
            return {"hoy_abrir": isla}
        if self.ext_hoy > 0.95:                       # el nombre de la ciudad se puede tocar para cambiarla
            return {"hoy_ciudad": QRectF(isla.right() - 136, isla.top() + 8, 122, 24), "hoy_cerrar": isla}
        return {}

    def cambiar_ciudad(self):
        actual = self.config.get("ciudad_clima") or ""
        self.dialogo_abierto = True
        texto = cuadro_texto("¿De qué ciudad quieres el clima?", "Déjalo vacío para usar la de tu zona horaria.",
                             actual or ciudad_de_mi_zona(), padre=self.ventana_ajustes, obligatorio=False)
        self.dialogo_abierto = False
        if texto is None:
            return
        self.config["ciudad_clima"] = None if not texto or texto == ciudad_de_mi_zona() else texto
        guardar_config(self.config)
        self.clima = {}                               # "Buscando el clima"
        self.apagar_hoy()
        self.encender_hoy(self.config["hoy"])

    def marcar_salida(self):
        self.saliendo = True

    # ---------- isla Rendimiento ----------
    def encender_rendimiento(self, activar):
        if activar and self.saliendo:
            return
        if activar and self.lector_rendimiento is None:
            self.lector_rendimiento = LectorRendimiento()
            _HILOS_VIVOS.append(self.lector_rendimiento)
            lector = self.lector_rendimiento
            lector.finished.connect(lambda: _HILOS_VIVOS.remove(lector) if lector in _HILOS_VIVOS else None)
            lector.datos.connect(self.al_llegar_rendimiento)
            QApplication.instance().aboutToQuit.connect(self.apagar_rendimiento)
            lector.start()
        elif not activar:
            self.apagar_rendimiento()

    def apagar_rendimiento(self):
        if self.lector_rendimiento is not None:
            self.lector_rendimiento.seguir = False
            self.lector_rendimiento.wait(2000)
            self.lector_rendimiento = None

    def al_llegar_rendimiento(self, datos):
        if datos.get("ok"):
            self.rendimiento = datos

    @a_escala_de_islas
    def rect_isla_rend(self):
        """La isla Rendimiento, a la derecha de la isla Hoy. Compacta 100 x 38; extendida 292 x 176."""
        k = suave(self.ext_rend)
        ancho, alto = mezclar(self.ancho_isla("rend"), 292, k), mezclar(self.alto_isla("rend"), 176, k)
        if self.al_lado():
            return self.riel()["rend"]
        hoy = self.rect_isla_hoy()
        izquierda = hoy.left() + (hoy.width() + 8) * suave(self.vis_hoy)
        return QRectF(izquierda, self.arriba_islas(), ancho, alto)

    @a_escala_de_islas
    def zonas_isla_rend(self):
        if self.al_lado():
            return self.zonas_isla_lado("rend")
        if self.ext_rend < 0.05:
            return {"rend_abrir": self.rect_isla_rend()}
        if self.ext_rend > 0.95:
            return {"rend_cerrar": self.rect_isla_rend()}
        return {}

    # ---------- Modo juego ----------
    def encender_juego(self, activar, preguntar=True):
        """Prende o apaga la barra de FPS. Al prenderla revisa (y si dejas, resuelve) lo que hace falta:
        PresentMon descargado y el permiso de Windows para medir FPS."""
        if activar and self.saliendo:
            return
        if not activar:
            if self.lector_fps is not None:
                self.lector_fps.seguir = False
                self.lector_fps.wait(4000)
                self.lector_fps = None
            if self.barra_juego is not None:
                self.barra_juego.close()
                self.barra_juego = None
            if not self.saliendo:
                self.encender_rendimiento(self.config["rendimiento"])
            return
        if preguntar and ruta_presentmon() is None:
            self.dialogo_abierto = True
            respuesta = cuadro_si_no(
                "¿Descargo PresentMon?",
                "Es un programa gratis de Intel para medir los FPS. Viene de su página oficial y pesa 2 MB.", "Descargar",
                self.ventana_ajustes)
            self.dialogo_abierto = False
            if respuesta:
                self.descarga_pm = DescargaPresentMon()
                _HILOS_VIVOS.append(self.descarga_pm)
                self.descarga_pm.terminado.connect(self.al_descargar_presentmon)
                self.descarga_pm.start()
                self.avisar("Modo juego", "Descargando PresentMon")
        elif preguntar and not tengo_permiso_fps():
            self.preguntar_permiso_fps()
        self.encender_rendimiento(True)               # la barra también muestra CPU, GPU y RAM
        if self.lector_fps is None:
            self.barra_juego = BarraJuego(self)
            self.lector_fps = LectorFPS()
            _HILOS_VIVOS.append(self.lector_fps)
            lector = self.lector_fps
            lector.finished.connect(lambda: _HILOS_VIVOS.remove(lector) if lector in _HILOS_VIVOS else None)
            lector.fps.connect(self.barra_juego.al_llegar)
            lector.fps.connect(self.avisar_si_falta_algo_fps)
            QApplication.instance().aboutToQuit.connect(lambda: self.encender_juego(False))
            lector.start()

    def avisar_si_falta_algo_fps(self, datos):
        """La barra de FPS no se puede tocar (los clics la atraviesan), así que si falta algo para medir FPS,
        Brooh lo explica UNA vez por sesión con una notificación de Windows."""
        estado = datos.get("estado")
        if estado not in ("sin_permiso", "sin_presentmon") or getattr(self, "ya_avise_fps", False) \
                or self.config.get("no_molestar"):
            return
        self.ya_avise_fps = True
        if estado == "sin_presentmon":
            texto = "Falta PresentMon. Apaga y prende Modo juego en Ajustes → Islas."
        else:
            texto = ("Falta un permiso de Windows. Si ya lo diste, cierra sesión y vuelve a entrar. Si no, apaga y prende Modo juego.")
        try:
            self.bandeja.showMessage("Modo juego", texto, QSystemTrayIcon.Information, 9000)
        except Exception as error:
            registro.info("No pude avisar en la bandeja: %s", error)

    def al_descargar_presentmon(self, ruta, error):
        if error:
            registro.info("No pude descargar PresentMon: %s", error)
            self.avisar("Modo juego", "No pude descargar PresentMon")
            return
        registro.info("PresentMon descargado en %s", ruta)
        if not tengo_permiso_fps():
            self.preguntar_permiso_fps()
        else:
            self.avisar("Modo juego", "¡Listo! Abre un juego")

    def preguntar_permiso_fps(self):
        self.dialogo_abierto = True
        respuesta = cuadro_si_no("¿Activo el permiso para los FPS?",
                                 "Windows lo pide para medirlos. Es una sola vez y te pedirá confirmar.", "Activar", self.ventana_ajustes)
        self.dialogo_abierto = False
        if respuesta and pedir_permiso_fps():
            self.dialogo_abierto = True
            cuadro_aviso("¡Listo!", "Reinicia tu compu para que funcione.", self.ventana_ajustes)
            self.dialogo_abierto = False

    # ---------- islas discretas (cuando una ventana usa la parte de arriba) ----------
    def zona_islas(self):
        """Toda la franja de arriba donde pueden ir las islas (en la ventana de Brooh), aunque estén guardadas."""
        if self.al_lado():                             # en un costado: todo el riel
            lugares = list(self.riel().values()) + [caja for _, caja in self.rects_rayitas()]
            return functools.reduce(QRectF.united, lugares).toAlignedRect()
        izquierda = VENTANA_ANCHO / 2 - TRAPECIO_ARRIBA / 2 - 8 - 196 * ESCALA_ISLAS
        derecha = VENTANA_ANCHO / 2 + TRAPECIO_ARRIBA / 2 + 8 + (138 + 8 + 100) * ESCALA_ISLAS
        return QRect(int(izquierda), 0, int(derecha - izquierda), self.arriba_islas() + TRAPECIO_ALTO + 4)

    def islas_guardadas(self, mouse):
        """¿Las islas deben guardarse ahorita? Solo si una ventana usa la parte de arriba y el modo no es 'siempre'.
        En modo 'discretas', llevar el mouse al borde de arriba (o a una isla abierta) las saca un ratito."""
        if self.config.get("enrollado"):
            return False          # enrollado: las islas NO se apagan (se correrían); suben junto con Brooh
        modo = self.config.get("islas_arriba", "siempre")
        if self.config.get("islas_guardadas") or self.config.get("islas_vista") == "al_acercar":
            modo = "discretas"                             # el botón rápido (o «Al acercar el mouse») las guarda en rayitas
        elif modo == "siempre" or not self.ventana_arriba:
            return False
        if self.apertura > 0.05:
            return False
        if modo == "escondidas":
            return True
        punto = QPointF(mouse) - QPointF(self.x(), self.y())
        orilla = QRectF(self.zona_islas()).adjusted(0, -4 - self.margen_superior(), 0, 0)
        orilla.setBottom(10)                               # la franjita de arriba donde están las rayitas
        if self.al_lado():                                 # en un costado: la franjita de la orilla
            orilla = QRectF(self.zona_islas())
            if self.lugar() == "izquierda":
                orilla.setLeft(self.borde_lado() - 4); orilla.setRight(self.borde_lado() + 12)
            else:
                orilla.setLeft(self.borde_lado() - 12); orilla.setRight(self.borde_lado() + 4)
        revelada = time.monotonic() < self.revelar_hasta
        islas = [self.rect_isla_dormido(), self.rect_isla_hoy(), self.rect_isla_rend()]
        if orilla.contains(punto) or (revelada and any(r.adjusted(-12, -12, 12, 14).contains(punto) for r in islas)) \
                or self.isla_musica_abierta or self.hoy_abierta or self.rend_abierta or self.mouse_presionado:
            self.revelar_hasta = time.monotonic() + 0.7      # se quedan mientras estés ahí (y un poquito más)
        return time.monotonic() >= self.revelar_hasta

    # ---------- Progreso ----------

    def registrar(self, tipo, cantidad=1):
        """Suma al progreso de hoy: minutos de enfoque (para la racha y el nivel)."""
        nivel_antes = self.nivel()
        dia = hoy_iso()
        racha_antes = calcular_racha(self.progreso)
        self.progreso.setdefault(tipo, {})[dia] = self.progreso.setdefault(tipo, {}).get(dia, 0) + cantidad
        self.progreso["xp"] = self.progreso.get("xp", 0) + (cantidad if tipo == "enfoque" else 10 * cantidad)
        escribir_json(ARCHIVO_PROGRESO, self.progreso)
        racha = calcular_racha(self.progreso)
        if self.nivel() > nivel_antes:
            self.decir(frase("nivel", n=self.nivel()), segundos=5, importante=True)
            self.lanzar_confeti(None, 50)
        elif racha > racha_antes and racha >= 2:
            self.decir(f"¡Racha de {racha} días!", segundos=5, importante=True)

    def nivel(self):
        return 1 + int(self.progreso.get("xp", 0)) // XP_POR_NIVEL

    def enfoque_hoy(self):
        return int(self.progreso.get("enfoque", {}).get(hoy_iso(), 0))

    # ---------- Brooh habla (burbujitas) ----------
    def decir(self, texto, segundos=4.0, importante=False):
        """Una burbujita con lo que piensa Brooh. Las que no pediste no salen seguido ni con No molestar."""
        ahora = time.monotonic()
        if not importante and (not self.config.get("habla", True) or self.config.get("no_molestar")
                               or ahora - self.ultima_burbuja < 25 or self.en_pantalla_completa):
            return
        letras = [letra for letra in letras_de(texto) if letra[3] < 3]             # tres renglones, como mucho
        self.burbuja = {"texto": texto, "letras": letras, "desde": ahora, "hasta": ahora + segundos + len(letras) / LETRAS_SEG}
        self.ultima_burbuja = ahora

    def vigilar_pc(self, medida=None, novedad=None):
        """Cada minuto mide memoria y procesador (cuesta milisegundos). Si van al 90 % o más 3 minutos seguidos,
        Brooh avisa con una burbuja que abre el doctor. Cada 30 minutos mira además el disco y lo que se abre solo
        al prender. Un aviso cada 30 minutos como mucho, y nunca si estás ocupado.
        novedad: (% libre del disco, programas de inicio) para las pruebas; si no, se mide."""
        if not self.config.get("avisar_pc_lenta", True):
            return
        if medida is None:
            import psutil
            medida = (psutil.virtual_memory().percent, psutil.cpu_percent(None))
        self.lenta_seguidas = self.lenta_seguidas + 1 if max(medida) >= 90 else 0
        self.minutos_pc += 1
        aviso, claves = None, None
        if self.lenta_seguidas >= 3:
            aviso = ("Tu PC va lenta. Toca aquí y la reviso", "mi pc va lenta")
        elif novedad is not None or self.minutos_pc % 30 == 0:
            import brooh_acciones
            if novedad is None:
                disco = shutil.disk_usage(Path.home())
                novedad = (disco.free * 100 / disco.total, brooh_acciones.programas_de_inicio())
            libre, inicio = novedad
            claves = [p["clave"] for p in inicio if p.get("activo", True)]
            aviso = brooh_acciones.aviso_de_pc(libre, inicio, self.config.get("inicio_conocido"))
            if aviso is None:                          # nada nuevo (o la 1.ª vez): solo aprende la lista
                self.recordar_inicio(claves)
        ahora = time.monotonic()
        if (aviso is None or ahora - self.aviso_lenta < AVISO_LENTA_CADA or self.config.get("no_molestar")
                or self.sesion is not None or self.en_pantalla_completa or not self.isVisible()):
            return                                     # ocupado: el aviso de inicio se repite en 30 minutos
        self.aviso_lenta = ahora
        if claves is not None:
            self.recordar_inicio(claves)
        registro.info("Aviso de la PC: %s (memoria %d %%, procesador %d %%)", aviso[0], *map(round, medida))
        self.decir(aviso[0], segundos=12, importante=True)
        self.burbuja["al_tocar"] = lambda orden=aviso[1]: self.abrir_ia(orden, enviar=True)

    def recordar_inicio(self, claves):
        if claves != self.config.get("inicio_conocido"):
            self.config["inicio_conocido"] = claves
            guardar_config(self.config)

    def saludar(self):
        """Una vez al día, al abrir Brooh: saludo + racha."""
        dia = self.saludo_del_dia()
        if dia:
            self.decir(". ".join(dia), segundos=6, importante=True)

    def saludo_del_dia(self):
        """(título, detalle) del saludo de hoy, o None si ya te saludó. Te llama como elegiste (trato)."""
        if self.progreso.get("saludo") == hoy_iso():
            return None
        self.progreso["saludo"] = hoy_iso()
        escribir_json(ARCHIVO_PROGRESO, self.progreso)
        racha = calcular_racha(self.progreso)
        quien = trato(self.config)
        titulo = saludo_del_momento().strip("¡!") + (f", {quien}" if quien else "")
        if self.ultimos_temas(1) and self.ultimos_temas(1)[0].get("ultima") == hoy_iso(-1):
            t = self.ultimos_temas(1)[0]
            return titulo, f"Ayer: {t['nombre']} {texto_duracion(t.get('ultimos_min', 0))}. Listo para seguir"
        if racha >= 2:
            return titulo, f"{racha} días seguidos. Todo listo"
        return titulo, "Todo listo para empezar"

    def rect_burbuja(self):
        if self.burbuja is None:
            return None
        medida = medida_dialogo(self.burbuja["letras"])
        ancho = medida.width()
        if self.apertura < 0.05 and self.al_lado():          # dormido en un costado: a su lado
            return self.junto_a_pastilla(medida.width(), medida.height())
        if self.apertura < 0.05:                             # dormido: debajo del mando
            arriba = 22 if self.enrollado_k > 0.5 else 50
            return QRectF(QPointF(VENTANA_ANCHO / 2 - ancho / 2, arriba), medida)
        if self.al_lado():                                   # despierto en un costado: junto a su pantalla
            caja = self.rect_despierto()
            return self.hacia_adentro(caja, ancho, medida.height(), caja.top() + 16) if self.pantalla == "inicio" else None
        if self.pantalla == "inicio":                        # despierto: arriba de los ojos
            ojos = self.centro_ojos_inicio()
            x = limitar(ojos.x() - ancho / 2, PANTALLA_X + 10, PANTALLA_X + PANTALLA_ANCHO - ancho - 10)
            return QRectF(QPointF(x, max(3, CONTENIDO_Y + 32 - medida.height())), medida)      # crece hacia arriba: no le tapa los ojos
        return None

    # ---------- la pista de la primera vez ----------
    def texto_pista(self):
        if self.config.get("enrollado"):
            return "Toca mis ojitos"
        if self.config["abrir_al_pasar"] and not self.config.get("no_molestar"):
            return "Acerca el mouse aquí"
        return "Haz clic aquí"

    def rect_pista(self):
        """Al terminar el recorrido, debajo de Brooh dormido: una flechita y cómo despertarlo. Se queda hasta la primera
        vez que lo despiertas tú (para alguien nuevo, Brooh dormido parece que desapareció)."""
        if not self.config.get("pista_despertar") or self.apertura > 0.05 or self.burbuja is not None or self.oculto > 0.5 \
                or self.correo.escena is not None:
            return None
        medida = medida_dialogo(letras_de(self.texto_pista()))
        arriba = self.rect_ceja().bottom() + 4 if self.enrollado_k > 0.5 else TAMANO_DORMIDO[1] + 4
        if self.al_lado():                                   # en un costado: a su lado, con la flecha hacia él
            return self.junto_a_pastilla(medida.width() + 22, medida.height()) if self.rapidos < 0.3 else None
        return QRectF(VENTANA_ANCHO / 2 - medida.width() / 2, arriba, medida.width(), medida.height() + 22)

    def pintar_pista(self, pintor):
        caja = self.rect_pista()
        if caja is None:
            return
        late = 0.5 + 0.5 * math.sin(self.tiempo * 3.4)
        luz, x, y = self.luz_musica(), caja.center().x(), caja.top() + 4 + 4 * late      # la flecha sube y baja
        pintor.save()
        for ancho, alfa in ((9, 50 + 50 * late), (2.6, 255)):         # un halo y la flecha
            lapiz = QPen(con_transparencia(luz, int(alfa)), ancho, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            pintor.setPen(lapiz)
            if self.al_lado():                                        # en un costado apunta a la orilla
                hacia, medio = (1 if self.lugar() == "izquierda" else -1), caja.center().y()
                punta = (caja.left() if hacia > 0 else caja.right()) + hacia * (4 + 4 * late)
                pintor.drawPolyline(QPolygonF([QPointF(punta + 9 * hacia, medio - 9), QPointF(punta, medio), QPointF(punta + 9 * hacia, medio + 9)]))
            else:
                pintor.drawPolyline(QPolygonF([QPointF(x - 9, y + 9), QPointF(x, y), QPointF(x + 9, y + 9)]))
        letras = letras_de(self.texto_pista())
        texto = caja.adjusted(0, 22, 0, 0)
        if self.al_lado():
            texto = caja.adjusted(22, 0, 0, 0) if self.lugar() == "izquierda" else caja.adjusted(0, 0, -22, 0)
        pintar_dialogo(pintor, texto, letras, len(letras))
        pintor.restore()

    def pintar_burbuja(self, pintor):
        caja = self.rect_burbuja()
        if caja is None or self.rapidos > 0.3:
            return
        if self.apertura < 0.05 and max(self.extension, self.ext_hoy, self.ext_rend, self.ext_enf) > 0.3:
            return                                           # hay una isla abierta: no la tapa
        ahora = time.monotonic()
        aparece = limitar((ahora - self.burbuja["desde"]) / 0.35)
        se_va = limitar((self.burbuja["hasta"] - ahora) / 0.3)
        k = min(aparece, se_va)
        rebote = 1 + 0.12 * math.sin(aparece * math.pi) * (1 - aparece * 0.5)    # sale con un saltito
        pintor.save()
        pintor.setOpacity(k)
        centro = caja.center()
        pintor.translate(centro)
        pintor.scale(mezclar(0.6, 1.0, suave(aparece)) * rebote, mezclar(0.6, 1.0, suave(aparece)) * rebote)
        pintor.translate(-centro)
        pintar_dialogo(pintor, caja, self.burbuja["letras"], max(0, int((ahora - self.burbuja["desde"] - 0.2) * LETRAS_SEG)))
        pintor.restore()

    # ---------- confeti ----------
    def lanzar_confeti(self, origen=None, cantidad=36):
        """Papelitos de colores que salen disparados y caen girando."""
        if origen is None:
            origen = QPointF(VENTANA_ANCHO / 2, 30 if self.apertura < 0.5 else 60)
            if self.al_lado():
                origen = self.rect_pastilla().center() if self.apertura < 0.5 else self.rect_despierto().center()
        colores = [QColor(79, 179, 230), QColor(240, 150, 90), QColor(110, 200, 120), QColor(240, 200, 80),
                   QColor(240, 110, 140), QColor(190, 120, 230)]
        for _ in range(cantidad):
            angulo = random.uniform(-math.pi * 0.95, -math.pi * 0.05)          # hacia arriba, abanico
            fuerza = random.uniform(2.2, 5.2)
            self.confeti.append({"x": origen.x(), "y": origen.y(), "vx": math.cos(angulo) * fuerza,
                                 "vy": math.sin(angulo) * fuerza, "giro": random.uniform(0, 360),
                                 "vg": random.uniform(-12, 12), "color": random.choice(colores),
                                 "vida": random.uniform(1.1, 1.8), "nace": time.monotonic(),
                                 "ancho": random.uniform(3, 5.5), "alto": random.uniform(5, 8)})

    def mover_confeti(self):
        ahora = time.monotonic()
        vivos = []
        for p in self.confeti:
            p["vy"] += 0.16                                  # gravedad
            p["vx"] *= 0.985                                 # el aire los frena un poquito
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["giro"] += p["vg"]
            if ahora - p["nace"] < p["vida"] and p["y"] < self.height() + 10:
                vivos.append(p)
        self.confeti = vivos

    def pintar_confeti(self, pintor):
        if not self.confeti:
            return
        ahora = time.monotonic()
        pintor.save()
        pintor.setPen(Qt.NoPen)
        for p in self.confeti:
            edad = (ahora - p["nace"]) / p["vida"]
            pintor.setOpacity(1 - max(0.0, edad - 0.7) / 0.3)
            pintor.save()
            pintor.translate(p["x"], p["y"])
            pintor.rotate(p["giro"])
            pintor.scale(1, abs(math.cos(math.radians(p["giro"] * 2))) * 0.8 + 0.2)   # como si girara en 3D
            pintor.setBrush(p["color"])
            pintor.drawRoundedRect(QRectF(-p["ancho"] / 2, -p["alto"] / 2, p["ancho"], p["alto"]), 1, 1)
            pintor.restore()
        pintor.restore()

    # ---------- tablero al despertar ----------
    def tablero_visible(self):
        return bool(self.config.get("tablero", True) and self.pantalla == "inicio" and not self.musica_visible())

    def zonas_tablero(self):
        caja = self.rect_panel_musica()
        if self.al_lado():
            zonas = {"md_abrir": QRectF(caja.left() + 8, caja.top() + 36, caja.width() - 16, 16)}
            for i, tema in enumerate(self.ultimos_temas(self.temas_a_la_vista())):
                zonas[f"md_tema_{tema['clave']}"] = QRectF(caja.left() + 5, caja.top() + 58 + i * 28, caja.width() - 10, 25)
            zonas["md_respirar"] = QRectF(caja.left() + 10, caja.bottom() - 34, caja.width() - 20, 24)
            return zonas
        zonas = {"md_abrir": QRectF(caja.left() + 8, caja.top() + 26, caja.width() - 16, 13)}
        for i, tema in enumerate(self.ultimos_temas(2)):
            zonas[f"md_tema_{tema['clave']}"] = QRectF(caja.left() + 5, caja.top() + 40 + i * 18, caja.width() - 10, 17)
        zonas["md_respirar"] = QRectF(caja.right() - 80, caja.bottom() - 20, 74, 16)
        return zonas

    def pintar_tablero(self, pintor):
        """Tu día de un vistazo: racha, enfoque de hoy, "Seguir con…" (lo último que hiciste), nivel y respirar."""
        caja = self.rect_panel_musica()
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
        pintor.setPen(QPen(tenue(16), 1))
        pintor.setBrush(tenue(9))
        pintor.drawRoundedRect(caja, 14, 14)
        racha = calcular_racha(self.progreso)
        x = caja.left() + 7
        pintor.setFont(self.fuente_texto)
        for texto in (f"Racha: {racha} {'día' if racha == 1 else 'días'}", f"Hoy: {self.enfoque_hoy()} min"):
            ancho = QFontMetricsF(self.fuente_texto).horizontalAdvance(texto) + 12
            pastilla = QRectF(x, caja.top() + 6, ancho, 16)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(tenue(14))
            pintor.drawRoundedRect(pastilla, 8, 8)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(pastilla, Qt.AlignCenter, texto)
            x += ancho + 4
        zonas = self.zonas_tablero()
        temas = self.ultimos_temas(self.temas_a_la_vista())
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_LUZ if self.zona_bajo_mouse == "md_abrir" else COLOR_TEXTO_GRIS)
        pintor.drawText(zonas["md_abrir"], Qt.AlignLeft | Qt.AlignVCenter, "SEGUIR CON  ›" if temas else "MODO ENFOQUE  ›")
        if not temas:
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(caja.left() + 9, zonas["md_abrir"].bottom() + 2, caja.width() - 18, 32), Qt.AlignLeft | Qt.TextWordWrap,
                            "¿Qué vas a hacer hoy?")
        for tema in temas:
            fila = zonas[f"md_tema_{tema['clave']}"]
            encima = self.zona_bajo_mouse == f"md_tema_{tema['clave']}"
            if encima:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(tenue(14))
                pintor.drawRoundedRect(fila, 6, 6)
            pintor.setPen(Qt.NoPen)                          # ▶ (tócalo y empiezas otra vez)
            pintor.setBrush(COLOR_LUZ if encima else con_transparencia(COLOR_LUZ, 150))
            c = QPointF(fila.left() + 9, fila.center().y())
            pintor.drawPolygon(QPolygonF([c + QPointF(-3, -4.5), c + QPointF(-3, 4.5), c + QPointF(4.5, 0)]))
            cuando = hace_cuanto(tema.get("ultima"))
            pintor.setFont(self.fuente_texto)
            ancho_cuando = QFontMetricsF(self.fuente_texto).horizontalAdvance(cuando) + 4
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(fila.adjusted(0, 0, -5, 0), Qt.AlignRight | Qt.AlignVCenter, cuando)
            texto = tema["nombre"] + (f" · {tema['quedaste']}" if tema.get("quedaste") else "")
            pintor.setPen(COLOR_TEXTO)
            ancho = int(fila.width() - 20 - ancho_cuando - 8)
            pintor.drawText(QRectF(fila.left() + 18, fila.top(), ancho, fila.height()), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(texto, Qt.ElideRight, ancho))
        # abajo: tu nivel (con su barrita) y respirar
        nivel = self.nivel()
        avance = (self.progreso.get("xp", 0) % XP_POR_NIVEL) / XP_POR_NIVEL
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        abajo = QRectF(caja.left() + 9, caja.bottom() - (60 if self.al_lado() else 20), 60, 16)
        pintor.drawText(abajo, Qt.AlignLeft | Qt.AlignVCenter, f"Nivel {nivel}")
        riel = QRectF(abajo.right() + 2, abajo.center().y() - 1.5, caja.right() - abajo.right() - 14 if self.al_lado() else 40, 3)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(tenue(26))
        pintor.drawRoundedRect(riel, 1.5, 1.5)
        pintor.setBrush(QColor(240, 200, 80))
        pintor.drawRoundedRect(QRectF(riel.left(), riel.top(), riel.width() * avance, 3), 1.5, 1.5)
        boton = zonas["md_respirar"]
        pintor.setBrush(tenue(30) if self.zona_bajo_mouse == "md_respirar" else tenue(14))
        pintor.drawRoundedRect(boton, 8, 8)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(boton, Qt.AlignCenter, "Respirar")

    # ---------- Modo enfoque (le dices qué vas a hacer; Brooh recuerda y te cuida) ----------
    def ultimos_temas(self, cuantos=3):
        temas = [dict(t, clave=c) for c, t in self.enfoque.get("temas", {}).items()]
        return sorted(temas, key=lambda t: t.get("ultima", ""), reverse=True)[:cuantos]

    def abrir_enfoque(self, texto=""):
        """Empezar es fácil: solo eliges cuánto tiempo (se recuerda el de la última vez)."""
        self.pantalla = "enfoque"
        self.anillo_visto = 0.0
        self.campo_enfoque.setText(texto)
        self.campo_enfoque.hide()
        ultima = self.enfoque["temas"].get(clave_tema("Enfoque"), {}).get("plan")
        if ultima and not texto:
            self.enfoque_minutos = int(ultima)

    def enfocar_campo(self):
        self.activateWindow()                         # para poder escribir (Brooh casi nunca toma el teclado)
        self.campo_enfoque.show()
        self.campo_enfoque.setFocus()

    def salir_de_enfoque(self):
        self.campo_enfoque.hide()
        self.campo_enfoque.clearFocus()
        if self.pantalla == "enfoque_fin":
            self.cierre_enfoque = None
        self.pantalla = "inicio"

    def al_escribir_enfoque(self, texto):
        if self.pantalla == "enfoque":
            minutos = entender_enfoque(texto)[1]
            if minutos:                               # escribiste "1 hora" / "30 min": se marca solo
                self.enfoque_minutos = minutos

    def enter_en_enfoque(self):
        if self.pantalla == "enfoque":
            self.accion_enfoque("e_empezar")
        elif self.pantalla == "enfoque_fin":
            self.accion_enfoque("f_guardar")

    def empezar_enfoque(self, nombre, minutos):
        clave = clave_tema(nombre)
        conocido = self.enfoque["temas"].get(clave)
        if conocido is not None:
            nombre = conocido["nombre"]               # se queda como lo escribiste la primera vez
        self.enfoque["temas"].setdefault(clave, {"nombre": nombre, "minutos": 0})["plan"] = minutos
        escribir_json(ARCHIVO_ENFOQUE, self.enfoque)
        self.campo_enfoque.hide()
        self.campo_enfoque.clearFocus()
        luz = self.luz_actual()[0]
        self.sesion = SesionEnfoque(nombre, clave, minutos, luz)
        self.sesion.focos = [VentanaFoco(pantalla) for pantalla in QGuiApplication.screens()]
        self.raise_()                                   # Brooh y sus islas, encima de los bordes de luz
        self.pantalla, self.anillo_visto = "enfoque", 0.0
        self.ms_mantener_abierto = 2500                  # un momento despierto para ver el anillo llenarse
        self.ms_guino = 700
        recuerdo = f"Seguías en: {conocido['quedaste']}" if conocido and conocido.get("quedaste") else ""
        animo = "¡A concentrarnos!" if nombre == "Enfoque" else f"¡A darle con {nombre}!"
        self.decir(recuerdo or ("Solo 5 min: ¡empieza!" if minutos <= 5 else animo),
                   segundos=4, importante=True)
        registro.info("Modo enfoque: %s (%d min, luz %s)", nombre, minutos, luz)

    def terminar_sesion(self, completa=True, en_silencio=False):
        """Se acabó el tiempo (o la terminaste): se guarda lo que hiciste y Brooh pregunta en qué te quedaste."""
        if completa and not en_silencio:
            self.sonar("exito")
        sesion = self.sesion
        if sesion is None:
            return
        self.sesion = None
        sesion.aviso = None
        minutos = sesion.minutos_hechos()
        for foco in sesion.focos:
            foco.quitar()
        if minutos > 0:
            self.registrar("enfoque", minutos)
            self.al_terminar_enfoque(sesion.tema, sesion.clave, minutos)
        self.revisar_luz()
        if en_silencio or self.cierre_enfoque is None:
            if self.pantalla == "enfoque":
                self.pantalla = "inicio"
            return
        if completa:
            self.ms_feliz = 2500                          # ojos ^ ^ de orgullo
            tocar_alarma(str(QSettings("Brooh", "Pomodoro").value("alarma", "campanita")))
            self.lanzar_confeti(None, 45)
            if getattr(self, "bandeja", None) is not None:
                self.bandeja.showMessage("Brooh", f"¡{texto_duracion(minutos)} de {sesion.tema}!", QSystemTrayIcon.Information, 5000)
        self.pantalla = "enfoque_fin"
        tema = self.enfoque["temas"].get(self.cierre_enfoque["clave"], {})
        self.campo_enfoque.setText(tema.get("quedaste", ""))
        self.campo_enfoque.selectAll()
        self.campo_enfoque.setPlaceholderText("¿En qué te quedaste?")
        self.ms_mantener_abierto = 4000
        QTimer.singleShot(500, self.enfocar_campo)

    def revisar_sesion(self):
        """Cada paso: el reloj, las pausas del cuerpo, si te distrajiste, la pantalla completa y los bordes de luz."""
        sesion = self.sesion
        corriendo = sesion.pausa is None
        if corriendo and sesion.restante() <= 0:
            self.terminar_sesion(True)
            return
        if corriendo and sesion.hecho() >= sesion.proxima_pausa:
            sesion.proxima_pausa += MINUTOS_ENTRE_PAUSAS * 60
            if sesion.restante() > 60:                    # al final no: ya casi terminas
                texto = PAUSAS_CUIDADO[sesion.indice_pausa % len(PAUSAS_CUIDADO)]
                respirar = sesion.indice_pausa % len(PAUSAS_CUIDADO) == 0
                sesion.indice_pausa += 1
                self.decir(texto, segundos=7, importante=True)
                if respirar and not sesion.hay_completa and self.recorte is None:
                    # Respirar de verdad: Brooh despierta y guía la respiración un minuto (sus ojos se inflan)
                    self.pantalla, self.respirar_desde = "respirar", time.monotonic()
                if getattr(self, "bandeja", None) is not None and not self.config.get("no_molestar"):
                    self.bandeja.showMessage("Brooh", texto, QSystemTrayIcon.Information, 4000)
                deseada = self.config.get("luz_enfoque", "auto")
                deseada = franja(None if deseada == "auto" else deseada)[0]
                if deseada != sesion.luz:                  # cambió la hora: la luz cambia AHORA (en la pausa), despacio
                    sesion.luz_anterior, sesion.luz, sesion.mezcla = sesion.luz, deseada, 0.0
        sesion.ms_mirar -= self.ms_paso
        if sesion.ms_mirar <= 0:
            sesion.ms_mirar = 1000
            sesion.hay_completa = ventana_en_pantalla_completa() is not None
            self.revisar_distraccion(corriendo)
        # Luz: mezcla suave (60 s) entre franjas y aparece/desaparece con la pausa o la pantalla completa
        if sesion.mezcla < 1.0:
            sesion.mezcla = min(1.0, sesion.mezcla + self.ms_paso / 60000)
        antes, ahora_f = franja(sesion.luz_anterior), franja(sesion.luz)
        color = mezclar_color(QColor(antes[5]), QColor(ahora_f[5]), suave(sesion.mezcla))
        multiplicador = dict((c, m) for c, _, m in INTENSIDADES).get(self.config.get("intensidad_enfoque", "media"), 1.0)
        intensidad = mezclar(antes[6], ahora_f[6], suave(sesion.mezcla)) * multiplicador
        if sesion.aviso is not None:                     # advertencia: la luz de las orillas late
            intensidad *= 1.35 + 0.25 * math.sin(self.tiempo * 4)
        meta = 1.0 if corriendo and not sesion.hay_completa and self.config.get("pantalla_foco", True) else 0.0
        if abs(meta - sesion.foco) > 0.002:
            sesion.foco += (meta - sesion.foco) * 0.04
            if abs(meta - sesion.foco) < 0.01:
                sesion.foco = meta
        for foco in sesion.focos:
            foco.poner_luz(color, intensidad)
            foco.poner_opacidad(sesion.foco)

    def revisar_distraccion(self, corriendo):
        """Cada segundo: ¿lo que tienes adelante es entretenimiento? 5 s -> advertencia -> 15 s -> se cierra.
        La cuenta es de TU distracción, no de una pestaña: si saltas de un video a otro, no vuelve a empezar."""
        sesion = self.sesion
        ventana, titulo, programa = ventana_adelante() if corriendo else (0, "", "")
        if programa == "brooh":                          # estás tocando a Brooh (o su advertencia): no cuenta
            return
        tipo, sitio, video = self.clasificar_adelante(titulo, programa, sesion)
        ahora = time.monotonic()
        if tipo == "ok":
            if sesion.aviso is not None:                 # te saliste (y no regresaste en 2 s): ¡bien!
                if ahora - sesion.aviso.get("visto", ahora) > 2:
                    sesion.aviso, sesion.distraido_desde = None, None
                    self.decir("¡Eso! De vuelta a lo tuyo", segundos=2.5, importante=True)
            else:
                sesion.distraido_desde = None
            return
        if sesion.aviso is not None:                     # sigue distraído (esta pestaña u otra): la cuenta sigue
            sesion.aviso.update(ventana=ventana, titulo=titulo, programa=programa, sitio=sitio, video=video,
                                tipo=tipo, visto=ahora)
            if ahora >= sesion.aviso["hasta"] and self.config.get("cerrar_distracciones", True):
                self.cerrar_aviso_ahora()
            return
        if sesion.distraido_desde is None:
            sesion.distraido_desde = ahora
        if ahora - sesion.distraido_desde < SEGUNDOS_ANTES_DE_AVISAR:
            return
        repetido = ahora - sesion.ultimo_aviso.get("todo", -1e9) < 120
        segundos = SEGUNDOS_DE_AVISO_REPETIDO if repetido else SEGUNDOS_DE_AVISO
        sesion.ultimo_aviso["todo"] = ahora
        sesion.aviso = {"ventana": ventana, "titulo": titulo, "programa": programa, "sitio": sitio, "video": video,
                        "hasta": ahora + segundos, "tipo": tipo, "visto": ahora}
        encabezado = "Este video no parece de estudio" if tipo == "duda" else f"{sitio} no es {sesion.tema}"
        if self.config.get("cerrar_distracciones", True):
            detalle = ("Ya te avisé: " if repetido else "") + ("lo cierro en {s} s si sigues aquí" if es_navegador(programa)
                                                               else "lo minimizo en {s} s")
        else:
            detalle = "Tú decides. ¿Volvemos a lo tuyo?"
        if self.aviso_distraccion is None:
            self.aviso_distraccion = AvisoDistraccion(self)
        self.aviso_distraccion.mostrar(encabezado, detalle, segundos)
        registro.info("Distracción: %s (%s)", sitio, tipo)

    def clasificar_adelante(self, titulo, programa, sesion):
        titulo = titulo_fijo(titulo)
        tipo, sitio, video = clasificar_ventana(titulo, programa) if (titulo or programa) else ("ok", "", "")
        if tipo == "ok" and sesion.hay_completa and not es_navegador(programa):   # un juego en pantalla completa
            juego = juego_en_pantalla()
            if juego:
                tipo, sitio = "distrae", juego.rsplit(".", 1)[0].capitalize()
        if (video or titulo) in sesion.permitidos:
            tipo = "ok"
        return tipo, sitio, video

    def cerrar_aviso_ahora(self):
        sesion = self.sesion
        aviso = sesion.aviso if sesion is not None else None
        if aviso is None:
            return
        sesion.aviso, sesion.distraido_desde = None, None
        ventana, titulo, programa = ventana_adelante()          # lo que está adelante JUSTO AHORA
        tipo = self.clasificar_adelante(titulo, programa, sesion)[0]
        if tipo == "ok" or programa == "brooh":
            return                                               # ya te fuiste: no cierro nada
        if cerrar_distraccion(ventana, titulo, programa):
            sesion.cerradas += 1
            sesion.distraido_desde = time.monotonic() - SEGUNDOS_ANTES_DE_AVISAR   # si sigue otro video: aviso corto
            accion = "Cerré" if es_navegador(programa) else "Minimicé"
            self.decir(f"{accion} {aviso['sitio']}. ¡De vuelta a {sesion.tema}!", segundos=4, importante=True)
            registro.info("Distracción cerrada: %s", aviso["sitio"])

    def respuesta_aviso(self, zona):
        """Los botones de la advertencia."""
        sesion = self.sesion
        if sesion is None or sesion.aviso is None:
            return
        if zona == "cerrar_ya":
            self.cerrar_aviso_ahora()
        elif zona == "permitir":                                 # solo esa página o ese video, no todo el sitio
            sesion.permitidos.add(sesion.aviso["video"] or titulo_fijo(sesion.aviso["titulo"]))
            sesion.aviso, sesion.distraido_desde = None, None
            self.decir("Ok, confío en ti", segundos=2.5, importante=True)

    def animar_aviso(self):
        """La tarjeta de advertencia aparece y se va suave."""
        tarjeta = self.aviso_distraccion
        if tarjeta is None:
            return
        meta = 1.0 if self.sesion is not None and self.sesion.aviso is not None else 0.0
        if abs(meta - tarjeta.k) > 0.01 or meta > 0:
            tarjeta.k += (meta - tarjeta.k) * 0.2
            tarjeta.update()
        if meta == 0 and tarjeta.k < 0.02 and tarjeta.isVisible():
            tarjeta.hide()

    def accion_sesion(self, zona):
        sesion = self.sesion
        if zona == "v_islas":
            if self.apertura < 0.5:                       # desde la isla dormida: despierta en la pantalla del enfoque
                self.enf_abierta = False
                self.abierto_por_clic, self.ms_mantener_abierto = True, 2000
                self.pantalla, self.anillo_visto = "enfoque", 0.0
            else:
                self.pantalla = "islas"
        elif zona == "v_luz":
            claves = ["auto"] + [f[0] for f in FRANJAS]
            actual = self.config.get("luz_enfoque", "auto")
            self.config["luz_enfoque"] = claves[(claves.index(actual) + 1) % len(claves) if actual in claves else 0]
            guardar_config(self.config)
            if sesion is not None:                        # lo eliges tú: cambia ya (despacio)
                nueva = self.luz_actual_elegida()
                if nueva != sesion.luz:
                    sesion.luz_anterior, sesion.luz, sesion.mezcla = sesion.luz, nueva, 0.0
            self.usar_tema(self.config["tema"])
        elif zona == "v_lado":                           # la isla de enfoque: junto a la música o junto a Hoy
            self.config["lado_enfoque"] = "derecha" if self.config.get("lado_enfoque", "izquierda") == "izquierda" else "izquierda"
            guardar_config(self.config)
        elif zona == "v_escudo":                         # cerrar distracciones: sí / no (solo avisar)
            self.config["cerrar_distracciones"] = not self.config.get("cerrar_distracciones", True)
            guardar_config(self.config)
            self.decir("Cerraré las distracciones" if self.config["cerrar_distracciones"] else "Solo te avisaré",
                       segundos=2.5, importante=True)
        elif zona == "v_intensidad":
            claves = [c for c, _, _ in INTENSIDADES]
            actual = self.config.get("intensidad_enfoque", "media")
            self.config["intensidad_enfoque"] = claves[(claves.index(actual) + 1) % len(claves) if actual in claves else 1]
            guardar_config(self.config)
        elif sesion is None:
            return
        elif zona == "v_pausa":
            sesion.alternar_pausa()
        elif zona == "v_mas":
            sesion.sumar(5)
            self.decir("+5 min. ¡Tú puedes!", segundos=2.5, importante=True)
        elif zona == "v_terminar":
            self.terminar_sesion(completa=False)

    def luz_actual_elegida(self):
        eleccion = self.config.get("luz_enfoque", "auto")
        return franja(None if eleccion == "auto" else eleccion)[0]

    def accion_enfoque(self, zona):
        if zona in ("e_menos", "e_mas"):                   # − / +: pasos cómodos (5, 10, 15 ... 3 horas)
            actual = self.enfoque_minutos
            if zona == "e_mas":
                self.enfoque_minutos = next((m for m in PASOS_MINUTOS if m > actual), PASOS_MINUTOS[-1])
            else:
                self.enfoque_minutos = next((m for m in reversed(PASOS_MINUTOS) if m < actual), PASOS_MINUTOS[0])
            return
        if zona.startswith("dur_"):
            self.enfoque_minutos = int(zona[4:])
            nombre = entender_enfoque(self.campo_enfoque.text())[0]
            if entender_enfoque(self.campo_enfoque.text())[1]:   # escribiste "1 hora": el chip manda
                self.campo_enfoque.setText(nombre)
            self.anillo_visto = 0.0
        elif zona.startswith("tema_x_"):                     # borrar un tema (con "Deshacer" unos segundos)
            clave = zona[7:]
            tema = self.enfoque["temas"].pop(clave, None)
            if tema is not None:
                sesiones = [x for x in self.enfoque.get("sesiones", []) if x.get("clave") == clave]
                self.enfoque["sesiones"] = [x for x in self.enfoque.get("sesiones", []) if x.get("clave") != clave]
                escribir_json(ARCHIVO_ENFOQUE, self.enfoque)
                self.tema_borrado, self.ms_deshacer = (clave, tema, sesiones), 6000
                registro.info("Tema borrado: %s", tema.get("nombre"))
        elif zona == "e_deshacer" and self.tema_borrado is not None:
            clave, tema, sesiones = self.tema_borrado
            self.enfoque["temas"][clave] = tema
            self.enfoque["sesiones"] = sorted(self.enfoque.get("sesiones", []) + sesiones, key=lambda x: x.get("fecha", ""))
            escribir_json(ARCHIVO_ENFOQUE, self.enfoque)
            self.tema_borrado, self.ms_deshacer = None, 0
            self.ms_guino = 700
        elif zona.startswith("tema_"):
            tema = self.enfoque["temas"].get(zona[5:])
            if tema is not None:
                self.campo_enfoque.setText(tema["nombre"])
                self.enfoque_minutos = int(tema.get("plan", self.enfoque_minutos))
                self.enfocar_campo()
        elif zona == "e_empezar" and self.sesion is None:
            nombre, minutos = entender_enfoque(self.campo_enfoque.text())
            self.empezar_enfoque(nombre or "Enfoque", minutos or self.enfoque_minutos)
        elif zona in ("f_guardar", "f_saltar") and self.cierre_enfoque is not None:
            texto = self.campo_enfoque.text().strip()
            tema = self.enfoque["temas"].get(self.cierre_enfoque["clave"])
            if zona == "f_guardar" and texto and tema is not None:
                tema["quedaste"] = texto
                escribir_json(ARCHIVO_ENFOQUE, self.enfoque)
                self.decir("¡Anotado!", segundos=3, importante=True)
                self.ms_guino = 800
            self.cierre_enfoque = None
            self.salir_de_enfoque()

    def al_terminar_enfoque(self, nombre, clave, minutos):
        """La isla avisa cuánto estuviste. Se guarda en la memoria del tema y en las sesiones de la semana."""
        if minutos < 1:
            return
        tema = self.enfoque["temas"].setdefault(clave, {"nombre": nombre, "minutos": 0})
        tema["minutos"] = int(tema.get("minutos", 0)) + minutos
        tema["ultima"], tema["ultimos_min"] = hoy_iso(), minutos
        self.enfoque["sesiones"] = (self.enfoque.get("sesiones", []) + [{"clave": clave, "fecha": hoy_iso(), "min": minutos}])[-500:]
        escribir_json(ARCHIVO_ENFOQUE, self.enfoque)
        self.cierre_enfoque = {"nombre": tema["nombre"], "clave": clave, "minutos": minutos}

    def resumen_semana(self):
        """'Matemática 3 h 20 · Inglés 1 h' (los últimos 7 días)."""
        desde = hoy_iso(-6)
        suma = {}
        for sesion in self.enfoque.get("sesiones", []):
            if sesion.get("fecha", "") >= desde:
                suma[sesion["clave"]] = suma.get(sesion["clave"], 0) + int(sesion.get("min", 0))
        partes = sorted(suma.items(), key=lambda x: -x[1])[:3]
        return " · ".join(f"{self.enfoque['temas'].get(c, {}).get('nombre', c)} {texto_duracion(m)}" for c, m in partes)

    def zonas_enfoque(self):
        if self.al_lado():
            return self.zonas_enfoque_lado()
        zonas = {"e_menos": rect_en_pantalla(16, 60, 42, 86), "e_mas": rect_en_pantalla(146, 60, 172, 86)}
        for i, minutos in enumerate(MINUTOS_RAPIDOS):
            zonas[f"dur_{minutos}"] = rect_en_pantalla(192 + i * 53, 56, 240 + i * 53, 74)
        zonas["e_empezar"] = rect_en_pantalla(192, 81, PANTALLA_ANCHO - MARGEN, 106)
        return zonas

    def pintar_caja_texto(self, pintor, y, tenue):
        caja = self.adentro(0, 118, DENTRO_ANCHO, 140) if self.al_lado() else rect_en_pantalla(MARGEN, y, PANTALLA_ANCHO - MARGEN, y + 22)
        pintor.setPen(QPen(COLOR_LUZ, 1.2))
        pintor.setBrush(tenue(10))
        pintor.drawRoundedRect(caja, 9, 9)

    def pintar_chip(self, pintor, rect, texto, elegido, encima, tenue):
        if encima and self.mouse_presionado:
            rect = rect.translated(0, 1)
        pintor.setPen(Qt.NoPen)
        color = pintar_boton_material(pintor, rect, RADIO_BOTON_MATERIAL.get(MATERIAL_ACTUAL) or 8, encima,
                                      principal=elegido)
        if color is None:
            pintor.setBrush(COLOR_LUZ if elegido else (tenue(30) if encima else tenue(14)))
            pintor.drawRoundedRect(rect, 8, 8)
        pintor.setFont(self.fuente_texto)
        pintor.setPen(color or (COLOR_SOBRE_LUZ if elegido else COLOR_TEXTO))
        pintor.drawText(rect, Qt.AlignCenter, pintor.fontMetrics().elidedText(texto, Qt.ElideRight, int(rect.width() - 8)))

    def pintar_boton_luz(self, pintor, rect, texto, zona):
        """Botón principal de vidrio de color: sombra, brillo arriba; se hunde al presionarlo."""
        presionado = self.mouse_presionado and self.zona_presionada == zona and self.zona_bajo_mouse == zona
        pintor.setPen(Qt.NoPen)
        color = pintar_boton_material(pintor, rect.translated(0, 1.2) if presionado else rect,
                                      RADIO_BOTON_MATERIAL.get(MATERIAL_ACTUAL) or 9, self.zona_bajo_mouse == zona,
                                      presionado, principal=True)
        if color is not None:                                # un estilo con su propio material
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color)
            pintor.drawText(rect.translated(0, 1.2) if presionado else rect, Qt.AlignCenter, texto)
            return
        if presionado:
            rect = rect.translated(0, 1.2)
        else:
            pintor.setBrush(QColor(0, 0, 0, 70))
            pintor.drawRoundedRect(rect.translated(0, 1.4), 9, 9)
        color = COLOR_LUZ_ENCIMA if self.zona_bajo_mouse == zona else COLOR_LUZ
        relieve = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        relieve.setColorAt(0, color.lighter(112))
        relieve.setColorAt(1, color.darker(118 if not presionado else 135))
        pintor.setBrush(relieve)
        pintor.drawRoundedRect(rect, 9, 9)
        pintor.setPen(QPen(QColor(255, 255, 255, 80), 0.8))
        pintor.drawLine(QPointF(rect.left() + 8, rect.top() + 0.7), QPointF(rect.right() - 8, rect.top() + 0.7))
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_SOBRE_LUZ)
        pintor.drawText(rect, Qt.AlignCenter, texto)

    def pintar_pantalla_enfoque(self, pintor):
        """Empezar: solo «¿cuánto tiempo?». Un reloj de vidrio con − y +, tres tiempos rápidos y Empezar."""
        zonas = self.zonas_enfoque()
        luz = self.luz_actual()
        acento = acento_de_luz(luz)
        minutos = self.enfoque_minutos
        horas, resto = divmod(minutos, 60)
        grande = f"{horas}:{resto:02d}" if horas else str(minutos)
        lado = self.al_lado()
        centro, radio = (self.adentro(0, 92, DENTRO_ANCHO, 192).center(), 46) if lado else (punto_en_pantalla(94, 73), 31)
        self.pintar_anillo_3d(pintor, centro, radio, limitar(self.anillo_visto * minutos / 120 + 0.02),
                              acento, True, grande, "horas" if horas else "min")
        for zona, signo in (("e_menos", "−"), ("e_mas", "+")):
            self.pintar_boton_redondo(pintor, zonas[zona], {"−": "menos", "+": "mas"}[signo], zona, acento)
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(self.adentro(0, 64, DENTRO_ANCHO, 84) if lado else rect_en_pantalla(192, 31, PANTALLA_ANCHO - MARGEN, 57),
                        Qt.AlignLeft | Qt.AlignVCenter, "¿Cuánto tiempo?")
        pintor.setFont(self.fuente_texto)
        for m in MINUTOS_RAPIDOS:
            zona = f"dur_{m}"
            rect = zonas[zona]
            elegido = m == minutos
            pintor.setPen(Qt.NoPen)
            if elegido:
                pintor.setBrush(QColor(0, 0, 0, 70))
                pintor.drawRoundedRect(rect.translated(0, 1.2), 9, 9)
                relieve = QLinearGradient(rect.topLeft(), rect.bottomLeft())
                relieve.setColorAt(0, acento.lighter(115))
                relieve.setColorAt(1, acento.darker(120))
                pintor.setBrush(relieve)
            else:
                pintor.setBrush(QColor(255, 255, 255, 30 if self.zona_bajo_mouse == zona else 14)
                                if self.config["tema"] != "claro" else QColor(0, 0, 0, 22 if self.zona_bajo_mouse == zona else 10))
            pintor.drawRoundedRect(rect, 9, 9)
            pintor.setFont(self.fuente_negrita if elegido else self.fuente_texto)
            pintor.setPen(COLOR_SOBRE_LUZ if elegido else COLOR_TEXTO_SUAVE)
            pintor.drawText(rect, Qt.AlignCenter, f"{m // 60} h" if m % 60 == 0 else f"{m} min")
        boton = zonas["e_empezar"]                          # Empezar: grande, con brillo del color de la hora
        encima = self.zona_bajo_mouse == "e_empezar"
        presionado = encima and self.mouse_presionado and self.zona_presionada == "e_empezar"
        aura = 0.5 + 0.5 * math.sin(self.tiempo * 1.6)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(acento, int(30 + 34 * aura)))
        pintor.drawRoundedRect(boton.adjusted(-3, -2, 3, 3), 15, 15)
        if presionado:
            boton = boton.translated(0, 1.3)
        else:
            pintor.setBrush(QColor(0, 0, 0, 90))
            pintor.drawRoundedRect(boton.translated(0, 1.8), 13, 13)
        relieve = QLinearGradient(boton.topLeft(), boton.bottomLeft())
        relieve.setColorAt(0, acento.lighter(125 if encima else 112))
        relieve.setColorAt(1, acento.darker(125))
        pintor.setBrush(relieve)
        pintor.drawRoundedRect(boton, 13, 13)
        pintor.setPen(QPen(QColor(255, 255, 255, 110), 0.9))
        pintor.drawLine(QPointF(boton.left() + 12, boton.top() + 0.8), QPointF(boton.right() - 12, boton.top() + 0.8))
        pintor.setFont(QFont(FUENTE_UI, 10, QFont.Bold))
        pintor.setPen(COLOR_SOBRE_LUZ)
        pintor.drawText(boton, Qt.AlignCenter, "▶  Empezar")

    def pintar_boton_redondo(self, pintor, rect, texto, zona, acento, principal=False):
        """Botón-esfera 3D: sombra, cuerpo con reflejo arriba, se hunde al presionarlo y hace pop."""
        encima = self.zona_bajo_mouse == zona
        presionado = encima and self.mouse_presionado and self.zona_presionada == zona
        pop = self.rebote.get(zona, 0.0)
        radio = min(rect.width(), rect.height()) / 2 * (1 + 0.1 * math.sin(pop * math.pi) * pop - (0.05 if presionado else 0))
        centro = rect.center() + QPointF(0, 1.2 if presionado else 0)
        color_material = pintar_boton_material(pintor, QRectF(centro.x() - radio, centro.y() - radio, radio * 2, radio * 2),
                                               encima=encima, presionado=presionado, principal=principal, redondo=True)
        if color_material is not None:                       # un estilo con su propio material
            if texto in ("prev", "next", "play", "pause", "stop", "menos", "mas"):
                dibujar_simbolo(pintor, texto, centro, radio, color_material)
            else:
                pintor.save()
                pintor.setFont(fuente("texto", max(7, int(radio * 0.62)), QFont.Bold))
                pintor.setPen(color_material)
                pintor.drawText(QRectF(centro.x() - radio, centro.y() - radio, radio * 2, radio * 2), Qt.AlignCenter, texto)
                pintor.restore()
            return
        pintor.save()
        pintor.setPen(Qt.NoPen)
        if encima:
            halo = QRadialGradient(centro, radio * 1.6)
            halo.setColorAt(0.6, con_transparencia(acento, 70))
            halo.setColorAt(1, con_transparencia(acento, 0))
            pintor.setBrush(halo)
            pintor.drawEllipse(centro, radio * 1.6, radio * 1.6)
        if not presionado:
            pintor.setBrush(QColor(0, 0, 0, 90))
            pintor.drawEllipse(centro + QPointF(0, 1.8), radio, radio)
        esfera = QRadialGradient(centro + QPointF(-radio * 0.35, -radio * 0.45), radio * 1.5)
        if principal:
            esfera.setColorAt(0, acento.lighter(135))
            esfera.setColorAt(1, acento.darker(135))
        else:
            claro = self.config["tema"] == "claro"
            esfera.setColorAt(0, QColor(255, 255, 255) if claro else COLOR_BOTON_ENCIMA.lighter(170))
            esfera.setColorAt(1, QColor(214, 218, 228) if claro else COLOR_BOTON.darker(110))
        pintor.setBrush(esfera)
        pintor.drawEllipse(centro, radio, radio)
        brillo = QRadialGradient(centro + QPointF(0, -radio * 0.5), radio * 0.7)
        brillo.setColorAt(0, QColor(255, 255, 255, 70))
        brillo.setColorAt(1, QColor(255, 255, 255, 0))
        pintor.setBrush(brillo)
        pintor.drawEllipse(centro + QPointF(0, -radio * 0.45), radio * 0.7, radio * 0.45)
        color = COLOR_SOBRE_LUZ if principal else (acento if encima else COLOR_TEXTO)
        if texto in ("prev", "next", "play", "pause", "stop", "menos", "mas"):
            dibujar_simbolo(pintor, texto, centro, radio, color)
        else:
            pintor.setFont(QFont(FUENTE_UI, max(7, int(radio * 0.62)), QFont.Bold))
            pintor.setPen(color)
            pintor.drawText(QRectF(centro.x() - radio, centro.y() - radio, radio * 2, radio * 2), Qt.AlignCenter, texto)
        pintor.restore()

    def zonas_enfoque_fin(self):
        if self.al_lado():
            return {"f_guardar": self.adentro(0, 152, DENTRO_ANCHO, 178), "f_saltar": self.adentro(0, 184, DENTRO_ANCHO, 206)}
        return {"f_saltar": rect_en_pantalla(PANTALLA_ANCHO - MARGEN - 140, 84, PANTALLA_ANCHO - MARGEN - 78, 102),
                "f_guardar": rect_en_pantalla(PANTALLA_ANCHO - MARGEN - 72, 84, PANTALLA_ANCHO - MARGEN, 102)}

    def pintar_enfoque_fin(self, pintor):
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
        cierre = self.cierre_enfoque or {"nombre": "", "minutos": 0}
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_VERDE)
        lado = self.al_lado()
        pintor.drawText(self.adentro(0, 64, DENTRO_ANCHO, 114) if lado else rect_en_pantalla(MARGEN + 2, 34, PANTALLA_ANCHO - MARGEN, 52),
                        Qt.AlignLeft | Qt.AlignVCenter | (Qt.TextWordWrap if lado else 0),
                        f"✓ {texto_duracion(cierre['minutos'])} de {cierre['nombre']}. ¿En qué te quedaste?")
        self.pintar_caja_texto(pintor, 55, tenue)
        zonas = self.zonas_enfoque_fin()
        self.pintar_chip(pintor, zonas["f_saltar"], "Saltar", False, self.zona_bajo_mouse == "f_saltar", tenue)
        self.pintar_boton_luz(pintor, zonas["f_guardar"], "Guardar", "f_guardar")
        semana = self.resumen_semana()
        if semana:
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            if lado:
                pintor.drawText(self.adentro(0, 220, DENTRO_ANCHO, 332), Qt.AlignLeft | Qt.TextWordWrap, "Semana\n" + semana.replace(" · ", "\n"))
                return
            caja = rect_en_pantalla(MARGEN + 2, 84, PANTALLA_ANCHO - MARGEN - 146, 102)
            pintor.drawText(caja, Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText("Semana: " + semana, Qt.ElideRight, int(caja.width())))

    def buscar_actualizacion(self, manual=False):
        """Mira si hay una versión nueva. Solo avisa: nunca descarga ni instala nada solo."""
        if getattr(self, "hilo_actualizacion", None) is not None and self.hilo_actualizacion.isRunning():
            return
        if not manual:
            if not self.config.get("avisar_actualizaciones", True) or self.config.get("ultima_revision") == hoy_iso():
                return
        self.hilo_actualizacion = HiloActualizacion()
        self.hilo_actualizacion.resultado.connect(lambda e, u, t, ok: self._actualizacion_lista(e, u, t, ok, manual))
        self.hilo_actualizacion.start()

    def _actualizacion_lista(self, etiqueta, enlace, titulo, salio_bien, manual):
        if salio_bien and not manual:
            self.config["ultima_revision"] = hoy_iso()
            guardar_config(self.config)
        if etiqueta:
            self.version_nueva, self.etiqueta_nueva = titulo, etiqueta
            self._avisar_version(titulo, manual)
        if self.ventana_ajustes is not None:
            self.ventana_ajustes.update()        # quita «Buscando» y muestra la versión nueva
        elif manual:
            self.decir("Ya tienes la última versión." if salio_bien
                       else "No pude revisar. ¿Hay internet?", segundos=6.0, importante=True)

    def _avisar_version(self, titulo, manual):
        """Si estás en No molestar o en pantalla completa (un juego, un video), espera 10 minutos y vuelve a intentar."""
        if not manual and (self.config.get("no_molestar") or self.en_pantalla_completa):
            QTimer.singleShot(10 * 60 * 1000, lambda: self._avisar_version(titulo, False))
            return
        puede = se_puede_actualizar()
        if manual:
            donde = "Dale a Actualizar" if puede else "Dale a Descargar"
        else:
            donde = ("Actualízala" if puede else "Descárgala") + " en Ajustes → Acerca de Brooh"
        self.decir(f"Hay versión nueva: {titulo}. {donde}.", segundos=9.0, importante=True)

    def actualizar_brooh(self):
        """Un clic: baja la versión nueva, comprueba la firma de Alan y Brooh se cambia solo."""
        if getattr(self, "hilo_instalar", None) is not None and self.hilo_instalar.isRunning():
            return
        if self.ventanilla is not None and self.ventanilla.trabajando():          # cerrar ahora dejaría el PDF a medias
            self.decir("Espera a que termine el PDF.", segundos=5.0, importante=True)
            return
        if not cuadro_si_no("Actualizar Brooh", "Brooh se cierra un momento y vuelve solo. Tus cosas se quedan.",
                            si="Actualizar", padre=self.ventana_ajustes):
            return
        self.hilo_instalar = HiloInstalar(self.etiqueta_nueva, carpeta_instalada())
        self.hilo_instalar.avance.connect(self._avance_actualizar)
        self.hilo_instalar.terminado.connect(self._cambiar_version)
        self._avance_actualizar("Empezando")
        self.hilo_instalar.start()

    def _avance_actualizar(self, texto):
        self.avance_actualizar = texto
        if self.ventana_ajustes is not None:
            self.ventana_ajustes.update()

    def _cambiar_version(self, nueva, motivo):
        if nueva:
            try:
                lanzar_cambio(nueva, carpeta_instalada())
                registro.info("Actualizando a %s", self.etiqueta_nueva)
                self.terminar_sesion(completa=False, en_silencio=True)     # lo que llevabas se guarda
                QApplication.exit()
                return
            except OSError:
                registro.exception("No pude lanzar el cambio de versión")
                motivo = "algo falló"
        self.fallo_actualizar = True                     # la fila vuelve a Descargar: la página siempre funciona
        self._avance_actualizar("")
        self.decir(f"No pude actualizar: {motivo}. Usa Descargar.", segundos=8.0, importante=True)

    def abrir_novedades(self):
        abrir_enlace_seguro(URL_PAGINA_DESCARGA)

    def estrenar_ventana(self, nombre, clase):
        """Crea la ventana si no está abierta. La anterior se destruye aquí, en orden: ella y su personaje se apuntan
        uno al otro, y si lo hacía el recolector de Python, a veces cerraba Brooh de golpe."""
        vieja = getattr(self, nombre, None)
        if vieja is not None and vieja.isVisible():
            return
        setattr(self, nombre, clase(self))
        MiniBrooh(getattr(self, nombre), self)
        if vieja is not None:
            QTimer.singleShot(0, lambda: destruir(vieja))         # al terminar este clic, que pudo empezar en ella

    @property
    def dialogo_abierto(self):
        """Hay un cuadro de pregunta abierto: Brooh no se duerme ni se esconde."""
        return self._dialogo_abierto

    @dialogo_abierto.setter
    def dialogo_abierto(self, abierto):
        self._dialogo_abierto = abierto
        if abierto:                                          # se abre enseguida y espera tu respuesta: hay que subirlo mientras tanto
            QTimer.singleShot(30, self.subir_cuadro)

    def subir_cuadro(self):
        """Pone encima el cuadro abierto. Las ventanas de Brooh van siempre arriba y lo tapaban: parecía que Brooh se trababa."""
        cuadro = QApplication.activeModalWidget()
        if isinstance(cuadro, Cuadro):
            cuadro.al_frente()
        elif self._dialogo_abierto and os.name == "nt" and not subir_cuadro_de_windows():
            QTimer.singleShot(200, self.subir_cuadro)        # tarda en salir

    def abrir_libreta(self):
        self.estrenar_ventana("ventana_libreta", VentanaLibreta)
        self.ventana_libreta.mostrar()

    def abrir_celular(self):
        self.estrenar_ventana("ventana_celular", VentanaCelular)
        self.ventana_celular.mostrar()

    def abrir_manual(self, capitulo=None):
        self.estrenar_ventana("ventana_manual", VentanaManual)
        self.ventana_manual.mostrar()
        if capitulo:
            numero = next((n for n, (titulo, _) in enumerate(self.ventana_manual.paginas) if titulo == capitulo), None)
            if numero is not None:
                self.ventana_manual.ir(numero // 2)

    # ---------- ayuda: el «?» con demo y recorrido ----------
    def revisar_globo_ayuda(self):
        encima = self.zona_bajo_mouse == "ayuda" and self.apertura > 0.9
        # La demo sale solo si dejas el mouse quieto encima medio segundo: pasar de largo no la abre
        self.ms_sobre_ayuda = getattr(self, "ms_sobre_ayuda", 0) + self.ms_paso if encima else 0
        globo = getattr(self, "globo_ayuda", None)
        if encima and self.ms_sobre_ayuda >= 500 and (globo is None or not globo.isVisible()):
            if globo is None:
                self.globo_ayuda = globo = GloboAyuda()
            caja = self.zonas().get("ayuda")
            if caja is not None:
                globo.mostrar(PANTALLA_A_DEMO.get(self.pantalla, "ayuda"), self.mapToGlobal(caja.bottomLeft().toPoint()))
        elif not encima and globo is not None and globo.isVisible():
            globo.hide()

    def esconder_globo_ayuda(self):
        if getattr(self, "globo_ayuda", None) is not None:
            self.globo_ayuda.hide()

    def ver_recorrido(self, al_terminar=None):
        """El recorrido de bienvenida (la primera vez, o desde el Manual / el ícono de la bandeja)."""
        if getattr(self, "recorrido", None) is not None and self.recorrido.isVisible():
            self.recorrido.raise_()
            return
        if self.actor.ocupado and not self.actor.enseña:   # está saludando o va en camino
            return
        self.sonidos.preparar("objeto")
        self.recorrido = Recorrido(self.actor.sonar)

        def listo():
            self.config["recorrido_visto"] = True
            self.config["pista_despertar"] = True              # la pista se queda hasta que lo despiertes tú
            guardar_config(self.config)
            self.ms_mantener_abierto = max(self.ms_mantener_abierto, 6000)
            self.decir("Aquí vivo. Cuando me necesites, " + self.texto_pista().lower(), segundos=5, importante=True)
            if al_terminar is not None:
                QTimer.singleShot(400, al_terminar)
        self.recorrido.terminado.connect(listo)
        self.actor.ir_a_enseñar(self.recorrido)            # él mismo te lo da

    # ---------- Ajustes (la ventana ordenada) ----------
    def abrir_ajustes(self):
        self.estrenar_ventana("ventana_ajustes", VentanaAjustes)
        self.ventana_ajustes.mostrar()

    def abrir_apariencia(self):
        """Abre Ajustes directo en Apariencia (donde se elige el estilo)."""
        registro.info("Abro Ajustes → Apariencia (estilo %s)", ESTILO_ACTUAL)
        self.abrir_ajustes()
        self.ventana_ajustes.seccion = "apariencia"
        self.ventana_ajustes.cambio_seccion = 0.0
        self.ventana_ajustes.update()

    def abrir_ajustes_correo(self):
        self.abrir_ajustes()
        self.ventana_ajustes.seccion, self.ventana_ajustes.cambio_seccion = "correo", 0.0

    def ocupado_para_reiniciar(self):
        """Lo que un reinicio perdería (no se guarda hasta terminar): tu sesión de enfoque o PDF a medio hacer.
        Devuelve qué es ("" si nada)."""
        if self.sesion is not None or self.pantalla in ("enfoque_fin", "respirar"):
            return "tu sesión de enfoque"
        if self.ventanilla is not None and self.ventanilla.trabajando():
            return "tus PDF"
        return ""

    def cambiar_estilo_reiniciando(self, desde_reloj=False):
        """Un estilo cambia TODO (imágenes, ícono, colores de cada ventana), así que Brooh se reinicia solo: es
        más seguro que repintar cada ventana abierta. El nuevo Brooh abre Ajustes → Apariencia para seguir probando.
        Si estás a media sesión de enfoque o con PDF, el estilo ya quedó guardado y espera a que termines."""
        nombre = dict(ESTILOS).get(estilo_valido(self.config.get("estilo")), "")
        reloj = getattr(self, "reloj_estilo_pendiente", None)
        if variante_de(self.config.get("estilo"), self.config.get("tono")) == VARIANTE_ACTUAL:
            if reloj is not None:                              # regresaste al estilo que ya traigo: nada que hacer
                reloj.stop()
                self.reloj_estilo_pendiente = None
                registro.info("Estilo pendiente cancelado: volviste a %s", nombre)
            return
        ocupado = self.ocupado_para_reiniciar()
        if ocupado:
            if not desde_reloj:
                registro.info("Estilo nuevo: %s; espero a que termine %s para reiniciar", nombre, ocupado)
                self.decir(f"Me lo pongo al terminar {ocupado}", segundos=5, importante=True)
                # (burbuja y no avisar(): avisar cambia la pantalla y te sacaría del enfoque)
            if reloj is None:                                  # revisa cada 2 s si ya terminaste
                self.reloj_estilo_pendiente = QTimer(self)
                self.reloj_estilo_pendiente.timeout.connect(lambda: self.cambiar_estilo_reiniciando(desde_reloj=True))
                self.reloj_estilo_pendiente.start(2000)
            return
        if reloj is not None:
            reloj.stop()
            self.reloj_estilo_pendiente = None
        registro.info("Estilo nuevo: %s (tono %s); reinicio Brooh", nombre, self.config.get("tono"))
        if getattr(self, "ventana_ajustes", None) is not None:
            self.ventana_ajustes.setEnabled(False)               # que no se toque nada mientras se cierra
        self.avisar(f"Estilo {nombre}", "Me reinicio para ponérmelo")
        actualizar_iconos_de_accesos(self.config)
        QTimer.singleShot(900, lambda: reiniciar_brooh([ARGUMENTO_APARIENCIA]))

    def aplicar_ajuste(self, clave, valor):
        """Cambia un ajuste desde la ventana de Ajustes y hace lo que ese ajuste necesita."""
        c = self.config
        if clave == "iniciar":
            if poner_inicio_automatico(bool(valor)):
                self.inicio_con_windows = bool(valor)
            return
        if clave == "tema":                                   # (ya no hay botón de tema: lo decide el estilo)
            self.abrir_apariencia()
            return
        if clave == "trato":
            c[clave] = valor
            guardar_config(c)
            return
        if clave == "volumen_sonidos":
            c[clave] = valor
            guardar_config(c)
            self.sonar("encender")                            # así lo escuchas al elegirlo
            return
        if clave in ("estilo", "tono"):
            if c.get(clave) == valor:
                return
            c[clave] = valor
            guardar_config(c)
            self.cambiar_estilo_reiniciando()
            return
        if clave == "manual":
            self.abrir_manual()
            return
        if clave == "comando":                                # Ajustes → Comandos: tocaste uno de la lista
            self.los_comandos().hacer(valor)
            return
        if clave == "teclas":
            self.abrir_manual("Teclas")
            return
        if clave == "buscar_actualizacion":
            self.buscar_actualizacion(manual=True)
            return
        if clave == "actualizar_ya":
            self.actualizar_brooh()
            return
        if clave == "ver_novedades":
            self.abrir_novedades()
            return
        if clave == "ciudad":
            self.cambiar_ciudad()
            return
        if clave == "correo_conectar":
            self.correo.pedir_cuenta()
            return
        if clave == "correo_revisar":
            self.correo.accion("co_revisar")
            return
        if clave == "correo_desconectar":
            self.correo.desconectar()
            return
        if clave == "carpeta_pdf":
            self.dialogo_abierto = True
            carpeta = QFileDialog.getExistingDirectory(self.ventana_ajustes, "¿Dónde guardo tus PDF?", c.get("carpeta_pdf") or str(Path.home()))
            self.dialogo_abierto = False
            c["carpeta_pdf"] = carpeta or None
        elif clave.startswith("vista_"):
            c.setdefault("vista_islas", {})[clave[6:]] = valor
        elif clave.startswith("suelta_"):
            sueltas = [i for i in c.get("islas_sueltas", []) if i != clave[7:]]
            c["islas_sueltas"] = sueltas + [clave[7:]] if valor == "queda" else sueltas
        else:
            c[clave] = valor
        guardar_config(c)
        if clave == "musica":
            self.encender_musica(valor)
        elif clave == "atajo_comandos":
            self.preparar_atajo_ia()
        elif clave == "hoy":
            self.encender_hoy(valor)
        elif clave == "rendimiento":
            self.encender_rendimiento(valor or c["modo_juego"])
        elif clave == "modo_juego":
            self.encender_juego(valor)
        elif clave in ("fps_alto", "fps_lado") and self.barra_juego is not None:
            self.barra_juego.colocar()                          # la barra de FPS se mueve al momento
        elif clave == "lugar":                                  # arriba o en un costado: cambia al momento
            self.aplicar_posicion()
            self.actualizar_mascara()
        elif clave == "mover_libre":
            self.aplicar_posicion()
        elif clave == "mini_brooh":                           # aparece o se va ya, en todas las ventanillas abiertas
            for ventana in QApplication.topLevelWidgets():
                if isinstance(ventana, MiniBrooh):
                    ventana.revisar()
        elif clave in ("luz_enfoque", "brooh_calido"):
            if self.sesion is not None and clave == "luz_enfoque":     # cambia ya (despacio)
                nueva = self.luz_actual_elegida()
                if nueva != self.sesion.luz:
                    self.sesion.luz_anterior, self.sesion.luz, self.sesion.mezcla = self.sesion.luz, nueva, 0.0
            self.usar_tema(c["tema"])

    # ---------- vistas de las islas (Poco / Normal / Mucho) ----------
    def vista(self, isla):
        vista = self.config.get("vista_islas", {}).get(isla, "normal")
        vista = vista if vista in VISTAS_ISLA else "normal"
        if self.al_lado():                                # en un costado: la que elegiste, si caben todas
            return VISTAS_ISLA[self.niveles_lado()[isla]]
        if vista == "mucho" and self.apertura > 0.3:     # despierto: a los lados no cabe "Mucho" (vuelve al dormir)
            return "normal"
        return vista

    def meta_ancho(self, isla):
        return (self.medidas_vista(isla) if self.al_lado() else (ANCHOS_ISLA[isla][VISTAS_ISLA.index(self.vista(isla))],))[0]

    def ancho_isla(self, isla):
        """El ancho compacto de la isla (animado: al cambiar de vista crece o se encoge suave)."""
        return self.anchos_vistos[isla] if isla in self.anchos_vistos else self.meta_ancho(isla)

    def alto_isla(self, isla):
        if isla in self.altos_vistos:
            return self.altos_vistos[isla]
        return self.medidas_vista(isla)[1] if self.al_lado() else ALTOS_ISLA[isla][VISTAS_ISLA.index(self.vista(isla))]

    def animar_vistas(self):
        for isla, altos in ALTOS_ISLA.items():
            meta = self.medidas_vista(isla)[1] if self.al_lado() else altos[VISTAS_ISLA.index(self.vista(isla))]
            actual = self.altos_vistos.get(isla, meta)
            self.altos_vistos[isla] = meta if abs(meta - actual) < 0.3 else actual + (meta - actual) * 0.2
        for isla in ANCHOS_ISLA:
            meta = self.meta_ancho(isla)
            actual = self.anchos_vistos.get(isla, meta)
            self.anchos_vistos[isla] = meta if abs(meta - actual) < 0.3 else actual + (meta - actual) * 0.2
        zona = self.zona_bajo_mouse or ""
        isla = ZONA_A_ISLA.get(zona) or (zona.split("_")[1] if zona.startswith("vis_") else None)
        if isla and self.apertura < 0.05:
            self.isla_vista, self.ms_vista = isla, 900          # se queda un momento para que llegues a los botones
        elif self.ms_vista > 0:
            self.ms_vista -= self.ms_paso
            if self.ms_vista <= 0:
                self.isla_vista = None

    def rect_isla_por_nombre(self, isla):
        return {"musica": self.rect_isla_dormido, "hoy": self.rect_isla_hoy, "rend": self.rect_isla_rend,
                "enf": self.rect_isla_enf}[isla]()

    def barra_vista_visible(self):
        isla = self.isla_vista
        if isla is None or self.apertura > 0.05 or self.guardado > 0.3:
            return False
        extendida = {"musica": self.extension, "hoy": self.ext_hoy, "rend": self.ext_rend, "enf": self.ext_enf}[isla]
        visible = {"musica": self.mini, "hoy": self.vis_hoy, "rend": self.vis_rend, "enf": self.vis_enf}[isla]
        return extendida < 0.05 and visible > 0.9

    def rect_barra_vista(self):
        """La barrita va debajo de la isla, crece HACIA AFUERA (lejos del mando) y nunca tapa los botoncitos
        de debajo de Brooh."""
        if self.al_lado():
            return self.rect_vistas_lado()
        isla = self.rect_isla_por_nombre(self.isla_vista)
        ancho, alto = 132.0, 24.0
        centro = VENTANA_ANCHO / 2
        rapidos = QRectF(centro - 46, 40, 96, 30)                     # los 3 botoncitos de debajo del mando
        if isla.center().x() < centro:
            izquierda = min(isla.left(), rapidos.left() - 8 - ancho)
        else:
            izquierda = max(isla.right() - ancho, rapidos.right() + 8)
        izquierda = limitar(izquierda, 4, VENTANA_ANCHO - ancho - 4)
        caja = QRectF(izquierda, isla.bottom() + 6, ancho, alto)
        # Si otra isla (más alta) está debajo de donde cae la barrita, bájala para que no se encimen
        visibles = {"musica": self.mini, "hoy": self.vis_hoy, "rend": self.vis_rend, "enf": self.vis_enf}
        for _ in range(4):
            choque = [self.rect_isla_por_nombre(otra) for otra, vis in visibles.items()
                      if otra != self.isla_vista and vis > 0.1
                      and self.rect_isla_por_nombre(otra).adjusted(-4, -4, 4, 4).intersects(caja)]
            if not choque:
                break
            caja.moveTop(max(r.bottom() for r in choque) + 6)
        if caja.bottom() > VENTANA_ALTO - 2:                   # nunca fuera de la ventana
            caja.moveTop(VENTANA_ALTO - 2 - alto)
        return caja

    def zonas_barra_vista(self):
        caja = self.rect_barra_vista()
        if self.al_lado():
            return {f"vis_{self.isla_vista}_{i}": QRectF(caja.left() + 3, caja.top() + 3 + i * 24, caja.width() - 6, 24) for i in range(3)}
        ancho = (caja.width() - 40) / 3
        return {f"vis_{self.isla_vista}_{i}": QRectF(caja.left() + 37 + i * ancho, caja.top() + 3, ancho - 2, caja.height() - 6)
                for i in range(3)}

    def cambiar_vista(self, isla, paso=None, nivel=None):
        actual = VISTAS_ISLA.index(self.vista(isla))
        nueva = int(limitar(actual + paso if nivel is None else nivel, 0, len(VISTAS_ISLA) - 1))
        self.ultima_vista = isla                          # en un costado, si no caben todas, esta se queda como la pides
        if nueva != actual or self.al_lado():
            self.config.setdefault("vista_islas", {})[isla] = VISTAS_ISLA[nueva]
            guardar_config(self.config)

    def pintar_barra_vista(self, pintor, sueño):
        """Bajo la isla del mouse: «Hoy  [▪] [▪▪] [▪▪▪]». Cada botón dice cuánto muestra la isla."""
        if not self.barra_vista_visible():
            return
        if self.al_lado():
            self.pintar_vistas_lado(pintor, sueño)
            return
        caja = self.rect_barra_vista()
        isla = self.isla_vista
        nivel = VISTAS_ISLA.index(self.vista(isla))
        claro = self.config["tema"] == "claro"
        pintor.save()
        pintor.setOpacity(sueño)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 70))
        pintor.drawRoundedRect(caja.translated(0, 1.6), 12, 12)
        cuerpo = QLinearGradient(caja.topLeft(), caja.bottomLeft())
        cuerpo.setColorAt(0, COLOR_BOTON_ENCIMA.lighter(112 if not claro else 100))
        cuerpo.setColorAt(1, COLOR_BARRA_FONDO)
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(COLOR_BARRA_BORDE, 1))
        pintor.drawRoundedRect(caja, 12, 12)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(caja.left() + 8, caja.top(), 30, caja.height()), Qt.AlignLeft | Qt.AlignVCenter,
                        {"musica": "♪", "hoy": "☼", "rend": "◔", "enf": "◷"}[isla])
        canal = QRectF(caja.left() + 35, caja.top() + 2, caja.width() - 37, caja.height() - 4)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 60 if not claro else 16))
        pintor.drawRoundedRect(canal, canal.height() / 2, canal.height() / 2)
        for i, (zona, rect) in enumerate(self.zonas_barra_vista().items()):
            elegido = i == nivel
            encima = self.zona_bajo_mouse == zona
            if elegido:                                              # el elegido "sale" del canal con luz
                pintor.setBrush(QColor(0, 0, 0, 70))
                pintor.drawRoundedRect(rect.translated(0, 1), rect.height() / 2, rect.height() / 2)
                relieve = QLinearGradient(rect.topLeft(), rect.bottomLeft())
                relieve.setColorAt(0, COLOR_LUZ.lighter(115))
                relieve.setColorAt(1, COLOR_LUZ.darker(122))
                pintor.setBrush(relieve)
                pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
            elif encima:
                pintor.setBrush(QColor(255, 255, 255, 26) if not claro else QColor(0, 0, 0, 16))
                pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
            color = COLOR_SOBRE_LUZ if elegido else (COLOR_TEXTO if encima else COLOR_TEXTO_GRIS)
            pintor.setBrush(color)                                    # rayitas: 1, 2 o 3 = cuánto se ve
            for k in range(i + 1):
                alto = 4 + k * 2.2
                pintor.drawRoundedRect(QRectF(rect.center().x() - (i + 1) * 2.6 + k * 5.2, rect.center().y() + 4 - alto,
                                              3.2, alto), 1.2, 1.2)
        pintor.restore()

    # ---------- Vista "Mucho" de cada isla (más alta: se ve todo) ----------

    def zonas_volumen_mucho(self, isla):
        """La isla grande de música trae su volumen a la vista, abajo a la derecha (antes solo con la rueda o abriéndola)."""
        y = isla.bottom() - 14
        zonas = {"mus_mute": QRectF(isla.right() - 94, y - 9, 18, 18)}
        riel = QRectF(isla.right() - 72, y - 8, 58, 16)
        if self.volumen.disponible:
            zonas["mus_vol"] = riel
        else:
            zonas["mus_vol_menos"] = QRectF(riel.left(), riel.top(), riel.width() / 2 - 2, riel.height())
            zonas["mus_vol_mas"] = QRectF(riel.center().x() + 2, riel.top(), riel.width() / 2 - 2, riel.height())
        return zonas

    def botones_mucho_musica(self, isla):
        y = isla.top() + 22
        return [("mus_ant", QRectF(isla.right() - 84, y - 9, 18, 18)), ("mus_pausa", QRectF(isla.right() - 60, y - 12, 24, 24)),
                ("mus_sig", QRectF(isla.right() - 30, y - 9, 18, 18))]

    def pintar_mucho_musica(self, pintor, isla, acento, tenue):
        arte = QRectF(isla.left() + 10, isla.top() + 9, 46, 46)
        self.pintar_portada(pintor, arte, 18)                    # tan redonda como la esquina de su isla
        x0, x1 = arte.right() + 10, isla.right() - 94
        ancho = int(x1 - x0)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x0, isla.top() + 8, ancho, 15), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(self.musica.get("titulo", ""), Qt.ElideRight, ancho))
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(x0, isla.top() + 22, ancho, 14), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(self.musica.get("artista", ""), Qt.ElideRight, ancho))
        sonando = self.musica.get("sonando")
        for zona, rect in self.botones_mucho_musica(isla):
            texto = {"mus_ant": "prev", "mus_sig": "next", "mus_pausa": "pause" if sonando else "play"}[zona]
            self.pintar_boton_redondo(pintor, rect, texto, zona, acento, principal=zona == "mus_pausa")
        duracion = self.musica.get("duracion", 0.0)
        riel = QRectF(x0 + 30, isla.bottom() - 15, isla.right() - 134 - x0 - 30, 3)   # a la derecha va el volumen
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(tenue(28))
        pintor.drawRoundedRect(riel, 1.5, 1.5)
        if duracion > 0:
            posicion = self.posicion_musica()
            avance = limitar(posicion / max(1.0, duracion))
            pintor.setBrush(acento)
            pintor.drawRoundedRect(QRectF(riel.left(), riel.top(), riel.width() * avance, 3), 1.5, 1.5)
            pintor.drawEllipse(QPointF(riel.left() + riel.width() * avance, riel.center().y()), 3, 3)
            pintor.setFont(QFont(FUENTE_UI, 7))
            pintor.setPen(COLOR_TEXTO_GRIS)
            minuto = lambda seg: f"{int(seg) // 60}:{int(seg) % 60:02d}"
            pintor.drawText(QRectF(x0, riel.center().y() - 6, 28, 12), Qt.AlignLeft | Qt.AlignVCenter, minuto(posicion))
            pintor.drawText(QRectF(riel.right() + 4, riel.center().y() - 6, 30, 12), Qt.AlignLeft | Qt.AlignVCenter, minuto(duracion))
        else:
            self.pintar_ecualizador(pintor, QPointF(riel.left() + 18, riel.top() - 2), acento, 0.8)
        self.pintar_volumen(pintor, self.zonas_volumen_mucho(isla), tenue)

    def pintar_mucho_hoy(self, pintor, isla, hora_texto, sufijo, tipo, temp, claro):
        pintor.setFont(QFont(FUENTE_UI, 17, QFont.Bold))
        pintor.setPen(COLOR_TEXTO)
        medida = pintor.fontMetrics()
        pintor.drawText(QRectF(isla.left() + 14, isla.top() + 6, 140, 30), Qt.AlignLeft | Qt.AlignVCenter, hora_texto)
        if sufijo:
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(isla.left() + 18 + medida.horizontalAdvance(hora_texto), isla.top() + 12, 30, 20),
                            Qt.AlignLeft | Qt.AlignVCenter, sufijo)
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        fecha = QLocale(QLocale.Spanish).toString(QDate.currentDate(), "dddd d 'de' MMM").replace(".", "")
        pintor.drawText(QRectF(isla.left() + 15, isla.top() + 36, isla.width() - 90, 16), Qt.AlignLeft | Qt.AlignVCenter,
                        fecha.capitalize())
        x = isla.right() - 74
        pintor.setPen(QPen(QColor(0, 0, 0, 26) if claro else QColor(255, 255, 255, 26), 1))
        pintor.drawLine(QPointF(x - 6, isla.top() + 12), QPointF(x - 6, isla.bottom() - 12))
        pintar_clima(pintor, tipo, QPointF(x + 14, isla.top() + 21), 22, claro)
        pintor.setFont(QFont(FUENTE_UI, 12, QFont.Bold))
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x + 28, isla.top() + 8, 44, 26), Qt.AlignLeft | Qt.AlignVCenter, temp)
        clima = self.clima
        if clima.get("ok") and clima.get("max") is not None:
            pintor.setFont(QFont(FUENTE_UI, 7))
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(x, isla.top() + 36, 72, 16), Qt.AlignCenter,
                            f"↑{round(clima['max'])}°  ↓{round(clima['min'])}°")

    def pintar_mucho_rend(self, pintor, isla, r, claro):
        filas = (("cpu", "CPU", r.get("cpu")), ("gpu", "GPU", r.get("gpu")), ("ram", "RAM", r.get("ram")))
        for i, (clave, nombre, valor) in enumerate(filas):
            y = isla.top() + 13 + i * 16
            pintor.setFont(QFont(FUENTE_UI, 7, QFont.DemiBold))
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(isla.left() + 18, y - 7, 30, 14), Qt.AlignLeft | Qt.AlignVCenter, nombre)
            canal = QRectF(isla.left() + 48, y - 3, isla.width() - 104, 6)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(0, 0, 0, 22) if claro else QColor(0, 0, 0, 90))
            pintor.drawRoundedRect(canal, 3, 3)
            if valor is not None:
                lleno = QRectF(canal.left(), canal.top(), max(6.0, canal.width() * limitar(valor / 100)), canal.height())
                relleno = QLinearGradient(lleno.topLeft(), lleno.bottomLeft())
                relleno.setColorAt(0, COLORES_RENDIMIENTO[clave].lighter(125))
                relleno.setColorAt(1, COLORES_RENDIMIENTO[clave].darker(110))
                pintor.setBrush(relleno)
                pintor.drawRoundedRect(lleno, 3, 3)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(isla.right() - 52, y - 8, 36, 16), Qt.AlignRight | Qt.AlignVCenter,
                            "--" if valor is None else f"{round(valor)}%")

    def botones_mucho_enf(self, isla):
        y = isla.center().y()
        return [("enf_pausa", QRectF(isla.right() - 70, y - 14, 28, 28)), ("enf_mas", QRectF(isla.right() - 36, y - 11, 22, 22))]

    def pintar_mucho_enf(self, pintor, isla, sesion, acento, corriendo, progreso):
        centro = QPointF(isla.left() + 32, isla.center().y())
        pintor.setPen(QPen(QColor(255, 255, 255, 26) if self.config["tema"] != "claro" else QColor(0, 0, 0, 22), 4))
        pintor.setBrush(Qt.NoBrush)
        pintor.drawEllipse(centro, 20, 20)
        lapiz = QPen(acento if corriendo else COLOR_TEXTO_GRIS, 4)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        pintor.drawArc(QRectF(centro.x() - 20, centro.y() - 20, 40, 40), 90 * 16, int(360 * 16 * progreso))
        pintor.setFont(QFont(FUENTE_UI, 8, QFont.Bold))
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(centro.x() - 20, centro.y() - 20, 40, 40), Qt.AlignCenter, f"{int(round(progreso * 100))}%")
        x = isla.left() + 62
        pintor.setFont(QFont(FUENTE_UI, 16, QFont.Bold))
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(x, isla.top() + 6, isla.right() - 80 - x, 28), Qt.AlignLeft | Qt.AlignVCenter, sesion.texto_tiempo())
        pintor.setFont(self.fuente_texto)
        pintor.setPen(acento if corriendo else COLOR_TEXTO_SUAVE)
        linea = sesion.texto_proxima() if corriendo else "En pausa"
        pintor.drawText(QRectF(x, isla.top() + 34, isla.right() - 80 - x, 16), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(linea, Qt.ElideRight, int(isla.right() - 80 - x)))
        for zona, rect in self.botones_mucho_enf(isla):
            texto = ("pause" if corriendo else "play") if zona == "enf_pausa" else "+5"
            self.pintar_boton_redondo(pintor, rect, texto, zona, acento, principal=zona == "enf_pausa")

    # ---------- isla de enfoque (dormido) ----------
    @a_escala_de_islas
    def rect_isla_enf(self):
        """La isla de tu sesión. Compacta 176 x 38; extendida 252 x 150. A la izquierda de la música
        (o del mando) o a la derecha de Hoy y Rendimiento, como elijas con ⇄."""
        k = suave(self.ext_enf)
        ancho, alto = mezclar(self.ancho_isla("enf"), 252, k), mezclar(self.alto_isla("enf"), 150, k)
        if self.al_lado():
            return self.riel()["enf"]
        centro, arriba = VENTANA_ANCHO / 2, self.arriba_islas()
        empuje = self.empuje_islas()
        orilla = centro + (centro - 4) / ESCALA_ISLAS     # hasta dónde caben, en la medida grande
        if self.config.get("lado_enfoque", "izquierda") == "derecha":
            izquierda = centro + TRAPECIO_ARRIBA / 2 + 8 + 62 * suave(self.alas) + empuje
            izquierda += (self.rect_isla_hoy().width() + 8) * suave(self.vis_hoy)
            izquierda += (self.rect_isla_rend().width() + 8) * suave(self.vis_rend)
            izquierda = min(izquierda, orilla - ancho)
            return QRectF(izquierda, arriba, ancho, alto)
        derecha = centro - TRAPECIO_ARRIBA / 2 - 8 - 136 * suave(self.alas) * (1 - suave(self.mini)) - empuje
        derecha -= (self.rect_isla_dormido().width() + 8) * suave(self.mini)
        derecha -= 204 * suave(self.vis_iniciar) * (1 - suave(self.mini))
        if derecha - ancho < VENTANA_ANCHO - orilla:                          # no cabe a la izquierda (Brooh despierto y vistas grandes):
            izquierda = centro + TRAPECIO_ARRIBA / 2 + 8 + empuje   # se pasa al otro lado, después de Hoy y Rendimiento
            izquierda += (self.rect_isla_hoy().width() + 8) * suave(self.vis_hoy)
            izquierda += (self.rect_isla_rend().width() + 8) * suave(self.vis_rend)
            return QRectF(min(izquierda, orilla - ancho), arriba, ancho, alto)
        return QRectF(derecha - ancho, arriba, ancho, alto)

    @a_escala_de_islas
    def zonas_isla_enf(self):
        if self.al_lado():
            return self.zonas_isla_lado("enf")
        isla = self.rect_isla_enf()
        if self.ext_enf < 0.05 and self.vista("enf") == "mucho" and self.alto_isla("enf") > 56:
            zonas = dict(self.botones_mucho_enf(isla))
            zonas["enf_abrir"] = isla
            return zonas
        if self.ext_enf < 0.05:
            return {"enf_abrir": isla}
        if self.ext_enf < 0.95:
            return {}
        x, y = isla.left() + 92, isla.top() + 68
        zonas = {"enf_pausa": QRectF(x, y, 50, 18), "enf_mas": QRectF(x + 54, y, 46, 18),
                 "enf_terminar": QRectF(x + 104, y, 46, 18),

                 "enf_islas": QRectF(isla.left() + 92, isla.top() + 116, 150, 18)}
        zonas["enf_cerrar"] = QRectF(isla.left(), isla.top(), isla.width(), 60)
        return zonas

    def pintar_isla_enf(self, pintor, sueño):
        """Compacta: anillito + tema + tiempo. Extendida: reloj de vidrio, la próxima pausa y sus botones."""
        if self.al_lado():
            self.pintar_isla_lado("enf", pintor, sueño)
            return
        k = suave(self.vis_enf)
        sesion = self.sesion
        if k < 0.01 or sesion is None:
            return
        isla = self.rect_isla_enf()
        pintor.save()
        pintor.setOpacity(sueño)
        derecha_fija = self.config.get("lado_enfoque", "izquierda") != "derecha"
        ancho = isla.width() * k                         # sale estirándose desde el lado de Brooh
        visible = QRectF(isla.right() - ancho if derecha_fija else isla.left(), isla.top(), ancho, isla.height())
        forma = self.pintar_fondo_isla(pintor, visible)
        if k < 0.35:
            pintor.restore()
            return
        pintor.setClipPath(forma)
        base = sueño * limitar((k - 0.35) / 0.65)
        e = suave(self.ext_enf)
        luz = franja(sesion.luz)
        acento = acento_de_luz(luz)
        corriendo = sesion.pausa is None
        progreso = sesion.restante() / max(1, sesion.duracion)
        if corriendo:                                     # una luz del color de la hora que respira en la orilla
            aura = 0.5 + 0.5 * math.sin(self.tiempo * 1.1)
            pintor.setOpacity(base * (0.25 + 0.25 * aura))
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(acento)
            pintor.drawRoundedRect(QRectF(isla.center().x() - 20, isla.bottom() - 3, 40, 2), 1, 1)
        if e < 0.6 and self.vista("enf") == "mucho":     # --- Mucho: el cronómetro completo ---
            pintor.setOpacity(base * (1 - e / 0.6))
            self.pintar_mucho_enf(pintor, isla, sesion, acento, corriendo, progreso)
        elif e < 0.6:                                       # --- compacta ---
            pintor.setOpacity(base * (1 - e / 0.6))
            centro = QPointF(isla.left() + 20, isla.top() + TRAPECIO_ALTO / 2)
            pintor.setPen(QPen(QColor(255, 255, 255, 26), 2.6))
            pintor.setBrush(Qt.NoBrush)
            pintor.drawEllipse(centro, 7, 7)
            lapiz = QPen(acento if corriendo else COLOR_TEXTO_GRIS, 2.6)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawArc(QRectF(centro.x() - 7, centro.y() - 7, 14, 14), 90 * 16, int(360 * 16 * progreso))
            tiempo = ("‖ " if not corriendo else "") + sesion.texto_tiempo()
            pintor.setFont(self.fuente_hoy)
            ancho_tiempo = pintor.fontMetrics().horizontalAdvance(tiempo)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(isla.left(), isla.top(), isla.width() - 15, TRAPECIO_ALTO), Qt.AlignRight | Qt.AlignVCenter, tiempo)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            espacio = int(isla.width() - 36 - ancho_tiempo - 21)
            if self.vista("enf") == "mucho" and corriendo:    # Mucho: el tema y abajo la próxima pausa
                pintor.drawText(QRectF(isla.left() + 32, isla.top() + 3, espacio, 15), Qt.AlignLeft | Qt.AlignVCenter,
                                pintor.fontMetrics().elidedText(sesion.tema, Qt.ElideRight, espacio))
                pintor.setPen(acento)
                pintor.drawText(QRectF(isla.left() + 32, isla.top() + 17, espacio, 14), Qt.AlignLeft | Qt.AlignVCenter,
                                pintor.fontMetrics().elidedText(sesion.texto_proxima(), Qt.ElideRight, espacio))
            elif espacio > 30:                                # Poco: solo el anillito y el tiempo
                pintor.drawText(QRectF(isla.left() + 34, isla.top(), espacio, TRAPECIO_ALTO), Qt.AlignLeft | Qt.AlignVCenter,
                                pintor.fontMetrics().elidedText(sesion.tema, Qt.ElideRight, espacio))
        if e > 0.4:                                       # --- extendida ---
            pintor.setOpacity(base * limitar((e - 0.4) / 0.6))
            self.pintar_anillo_3d(pintor, QPointF(isla.left() + 48, isla.top() + 62), 30, progreso, acento, corriendo,
                                  sesion.texto_tiempo(), "en pausa" if not corriendo else "")
            x = isla.left() + 92
            pintor.setFont(self.fuente_titulo)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(x, isla.top() + 14, isla.right() - x - 10, 20), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(sesion.tema, Qt.ElideRight, int(isla.right() - x - 10)))
            pintor.setFont(self.fuente_texto)
            pintor.setPen(acento if corriendo else COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(x, isla.top() + 36, isla.right() - x - 10, 16), Qt.AlignLeft | Qt.AlignVCenter,
                            sesion.texto_proxima() if corriendo else "Toca ▶ para seguir")
            textos = {"enf_pausa": "‖ Pausa" if corriendo else "▶ Seguir", "enf_mas": "+5 min", "enf_terminar": "■ Fin",
                      "enf_islas": "Ver en grande  ›"}
            zonas = self.zonas_isla_enf()
            for zona, texto in textos.items():
                if zona not in zonas:
                    continue
                self.pintar_boton_relieve(pintor, zonas[zona], texto, self.zona_bajo_mouse == zona,
                                          principal=zona in ("enf_pausa", "enf_mas"), zona=zona)
        pintor.restore()

    def pintar_boton_relieve(self, pintor, rect, texto, encima, principal=False, zona=None):
        """Un botoncito con relieve: luz arriba, sombra abajo. Al presionarlo se hunde y al soltarlo hace "pop"."""
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
        presionado = zona is not None and self.mouse_presionado and self.zona_presionada == zona and encima
        pop = self.rebote.get(zona, 0.0) if zona else 0.0
        pintor.save()
        if presionado or pop > 0.02:
            c = rect.center()
            escala = 0.95 if presionado else 1 + 0.08 * math.sin(pop * math.pi) * pop
            pintor.translate(c.x(), c.y() + (1.2 if presionado else 0))
            pintor.scale(escala, escala)
            pintor.translate(-c.x(), -c.y())
        pintor.setPen(Qt.NoPen)
        if not presionado:
            pintor.setBrush(QColor(0, 0, 0, 60))
            pintor.drawRoundedRect(rect.translated(0, 1.2), 8, 8)
        relieve = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        relieve.setColorAt(0, tenue(40 if encima else 26))
        relieve.setColorAt(1, tenue(16 if encima else 8))
        pintor.setBrush(relieve)
        pintor.drawRoundedRect(rect, 8, 8)
        pintor.setPen(QPen(tenue(30), 0.8))
        pintor.drawLine(QPointF(rect.left() + 6, rect.top() + 0.6), QPointF(rect.right() - 6, rect.top() + 0.6))
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO if encima or principal else COLOR_TEXTO_SUAVE)
        pintor.drawText(rect, Qt.AlignCenter, pintor.fontMetrics().elidedText(texto, Qt.ElideRight, int(rect.width() - 4)))
        pintor.restore()

    # ---------- Modo enfoque: dibujo en 3D ----------
    def pintar_anillo_3d(self, pintor, centro, radio, progreso, acento, corriendo, texto, subtexto="", aura=True):
        """Un reloj que parece una pieza de vidrio: sombra, bisel, cara interior con reflejo y un arco de luz."""
        pintor.save()
        pintor.setPen(Qt.NoPen)
        for i in range(6, 0, -1):                          # sombra suave debajo
            pintor.setBrush(QColor(0, 0, 0, 14))
            pintor.drawEllipse(centro + QPointF(0, 3 + i * 0.6), radio + 4 + i, radio + 2 + i)
        if corriendo and aura:                             # aura que respira (muy lenta: no distrae)
            aura = 0.5 + 0.5 * math.sin(self.tiempo * 1.1)
            halo = QRadialGradient(centro, radio + 16)
            halo.setColorAt(0.62, con_transparencia(acento, 0))
            halo.setColorAt(0.80, con_transparencia(acento, int(26 + 26 * aura)))
            halo.setColorAt(1.0, con_transparencia(acento, 0))
            pintor.setBrush(halo)
            pintor.drawEllipse(centro, radio + 16, radio + 16)
        claro, dial = self.config["tema"] == "claro", MATERIAL_ACTUAL == "tela"     # Analógico: el dial de una radio
        cuerpo = QRadialGradient(centro + QPointF(-radio * 0.35, -radio * 0.45), radio * 1.6)
        cuerpo.setColorAt(0, QColor(255, 255, 255) if claro else ALUMINIO if dial else QColor(58, 64, 80))
        cuerpo.setColorAt(1, COLOR_ISLA_ABAJO.darker(108) if claro else ALUMINIO_OSCURO if dial else QColor(20, 22, 29))
        pintor.setBrush(cuerpo)
        pintor.drawEllipse(centro, radio + 5, radio + 5)
        bisel = QLinearGradient(centro + QPointF(0, -radio - 5), centro + QPointF(0, radio + 5))
        bisel.setColorAt(0, QColor(255, 255, 255, 55))
        bisel.setColorAt(0.5, QColor(255, 255, 255, 8))
        bisel.setColorAt(1, QColor(0, 0, 0, 90))
        pintor.setPen(QPen(QBrush(bisel), 1.2))
        pintor.setBrush(Qt.NoBrush)
        pintor.drawEllipse(centro, radio + 5, radio + 5)
        anillo = QRectF(centro.x() - radio, centro.y() - radio, 2 * radio, 2 * radio)
        pintor.setPen(QPen(QColor(0, 0, 0, 34 if claro else 225 if dial else 110), 7))       # canal hundido del anillo
        pintor.drawEllipse(anillo)
        pintor.setPen(QPen(QColor(255, 255, 255, 16), 5))
        pintor.drawEllipse(anillo.translated(0, 0.6))
        color = acento if corriendo else QColor(140, 146, 160)
        if progreso > 0.002:
            degradado = QConicalGradient(centro, 90)
            degradado.setColorAt(0.0, color.lighter(118))
            degradado.setColorAt(1.0, color.darker(150))
            if corriendo and aura:                         # brillo detrás del arco
                lapiz = QPen(con_transparencia(color, 50), 11)
                lapiz.setCapStyle(Qt.RoundCap)
                pintor.setPen(lapiz)
                pintor.drawArc(anillo, 90 * 16, int(360 * 16 * progreso))
            lapiz = QPen(QBrush(degradado), 5.5)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawArc(anillo, 90 * 16, int(360 * 16 * progreso))
            angulo = math.radians(90 + 360 * progreso)     # la puntita del arco brilla
            punta = centro + QPointF(radio * math.cos(angulo), -radio * math.sin(angulo))
            brillo = QRadialGradient(punta, 7)
            brillo.setColorAt(0, QColor(255, 255, 255, 230))
            brillo.setColorAt(0.35, con_transparencia(color.lighter(130), 200))
            brillo.setColorAt(1, con_transparencia(color, 0))
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(brillo)
            pintor.drawEllipse(punta, 7, 7)
        cara = QRadialGradient(centro + QPointF(0, -radio * 0.5), radio)
        cara.setColorAt(0, QColor(255, 255, 255) if claro else QColor(60, 56, 53) if dial else QColor(42, 46, 58))
        cara.setColorAt(1, COLOR_ISLA_ARRIBA if claro else QColor(30, 28, 27) if dial else QColor(24, 26, 33))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(cara)
        pintor.drawEllipse(centro, radio - 7, radio - 7)
        reflejo = QPainterPath()                           # reflejo de vidrio arriba
        reflejo.addEllipse(QRectF(centro.x() - (radio - 12), centro.y() - (radio - 9), 2 * (radio - 12), radio - 6))
        brillo_cara = QLinearGradient(centro + QPointF(0, -radio), centro)
        brillo_cara.setColorAt(0, QColor(255, 255, 255, 30))
        brillo_cara.setColorAt(1, QColor(255, 255, 255, 0))
        pintor.setBrush(brillo_cara)
        pintor.drawPath(reflejo)
        fuente = QFont(self.fuente_titulo)
        fuente.setPointSizeF(radio * (0.41 if len(texto) <= 5 else 0.31))     # "1:37:12" también cabe
        fuente.setBold(True)
        sobra = QFontMetricsF(fuente).horizontalAdvance(texto) / (2 * (radio - 7))
        if sobra > 1:                                      # letras anchas (Ruinas): que no toquen el anillo
            fuente.setPointSizeF(fuente.pointSizeF() / sobra)
        pintor.setFont(fuente)
        pintor.setPen(COLOR_TEXTO)
        arriba = 15 if subtexto else 11                    # con "en pausa" debajo, los números suben un poco
        alto = max(20.0, 0.8 * radio)                      # en un anillo grande las letras no caben en 20
        pintor.drawText(QRectF(centro.x() - radio, centro.y() - arriba + 10 - alto / 2, 2 * radio, alto), Qt.AlignCenter, texto)
        if subtexto:
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(centro.x() - radio, centro.y() + 5, 2 * radio, 14), Qt.AlignCenter, subtexto)
        pintor.restore()

    def zonas_enfoque_vivo(self):
        if self.al_lado():
            return self.zonas_vivo_lado()
        return {"v_pausa": rect_en_pantalla(178, 60, 210, 92), "v_mas": rect_en_pantalla(234, 64, 258, 88),
                "v_terminar": rect_en_pantalla(286, 64, 310, 88)}

    def pintar_enfoque_vivo(self, pintor):
        """La sesión en grande y sencilla: el reloj de vidrio y tres botones redondos (pausa, +5, terminar)."""
        sesion = self.sesion
        acento = acento_de_luz(franja(sesion.luz))
        corriendo = sesion.pausa is None
        lado = self.al_lado()
        centro, radio = (self.adentro(0, 78, DENTRO_ANCHO, 190).center(), 52) if lado else (punto_en_pantalla(94, 73), 31)
        self.pintar_anillo_3d(pintor, centro, radio, limitar(self.anillo_visto), acento, corriendo,
                              sesion.texto_tiempo(), "en pausa" if not corriendo else "quedan")
        pintor.setFont(self.fuente_texto)
        pintor.setPen(acento if corriendo else COLOR_TEXTO_SUAVE)
        linea = sesion.texto_proxima() if corriendo else "En pausa · sin prisa"
        pintor.drawText(self.adentro(0, 206, DENTRO_ANCHO, 224) if lado else rect_en_pantalla(146, 38, PANTALLA_ANCHO - MARGEN, 54), Qt.AlignCenter,
                        pintor.fontMetrics().elidedText(linea, Qt.ElideRight, 170))
        zonas = self.zonas_enfoque_vivo()
        self.pintar_boton_redondo(pintor, zonas["v_pausa"], "pause" if corriendo else "play", "v_pausa", acento, principal=True)
        self.pintar_boton_redondo(pintor, zonas["v_mas"], "+5", "v_mas", acento)
        self.pintar_boton_redondo(pintor, zonas["v_terminar"], "stop", "v_terminar", acento)
        pintor.setFont(QFont(FUENTE_UI, 7))
        pintor.setPen(COLOR_TEXTO_GRIS)
        for zona, texto in (("v_pausa", "Pausa" if corriendo else "Seguir"), ("v_mas", "+5 min"), ("v_terminar", "Terminar")):
            r = zonas[zona]
            pintor.drawText(QRectF(r.center().x() - 30, r.center().y() + (27 if lado else 19), 60, 12), Qt.AlignCenter, texto)

    # Respira conmigo: 4 s inhalar, 2 s sostener, 6 s exhalar (12 s por ciclo, 5 ciclos = 1 minuto)
    CICLO_RESPIRAR = [("Inhala", 4), ("Sostén", 2), ("Exhala", 6)]

    def fase_respirar(self):
        """(texto, cuánto están inflados los ojos 0..1, segundos que faltan) o None al terminar."""
        pasado = time.monotonic() - self.respirar_desde
        if pasado >= 60:
            return None
        en_ciclo = pasado % 12
        for texto, duracion in self.CICLO_RESPIRAR:
            if en_ciclo < duracion:
                t = en_ciclo / duracion
                inflado = {"Inhala": suave(t), "Sostén": 1.0, "Exhala": 1 - suave(t)}[texto]
                return texto, inflado, 60 - pasado
            en_ciclo -= duracion
        return "Exhala", 0.0, 60 - pasado

    def pintar_respirar(self, pintor):
        fase, lado = self.fase_respirar(), self.al_lado()
        baja = lambda y: self.adentro(0, y, DENTRO_ANCHO, y + 24)
        if fase is None:
            pintor.setFont(self.fuente_titulo)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(baja(160) if lado else rect_en_pantalla(0, 50, PANTALLA_ANCHO, 74), Qt.AlignCenter, "¡Bien hecho!")
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(baja(184) if lado else rect_en_pantalla(0, 74, PANTALLA_ANCHO, 92), Qt.AlignCenter, "¡Listo! Ya puedes seguir.")
            return
        texto, inflado, falta = fase
        centro = baja(150).center() if lado else punto_en_pantalla(PANTALLA_ANCHO / 2, 62)
        escala = mezclar(0.7, 1.25, inflado) * (1.4 if lado else 1)
        luz = QRadialGradient(centro, 60 * escala)                    # una luz suave que crece y se encoge
        luz.setColorAt(0, con_transparencia(COLOR_LUZ, int(70 * inflado + 20)))
        luz.setColorAt(1, con_transparencia(COLOR_LUZ, 0))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(luz)
        pintor.drawEllipse(centro, 60 * escala, 60 * escala)
        pintar_ojos(pintor, centro, 20 * escala, 26 * escala, mezclar(0.35, 1.0, inflado), (0, 0))
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(baja(236) if lado else rect_en_pantalla(0, 92, PANTALLA_ANCHO, 108), Qt.AlignCenter, texto)
        pintor.setFont(self.fuente_texto)
        pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(baja(260) if lado else rect_en_pantalla(PANTALLA_ANCHO - 70, 36, PANTALLA_ANCHO - MARGEN, 50),
                        Qt.AlignCenter if lado else Qt.AlignRight | Qt.AlignVCenter, f"{int(falta)} s")

    # ---------- Captura inteligente ----------
    def iniciar_recorte(self):
        """Brooh se hace a un lado, se toma la foto de la pantalla y aparece el recorte."""
        if self.recorte is not None:
            return
        if ES_MAC and not permiso_de_pantalla_mac():
            self.decir("Necesito permiso para ver tu pantalla. Actívalo en Ajustes del Sistema → Privacidad y seguridad → "
                       "Grabación de pantalla, y ábreme otra vez. ¿Ya estaba activado? Quítame con «−» e inténtalo de nuevo.",
                       segundos=14, importante=True)
            return
        self.pantalla = "inicio"
        self.esconderse()
        QTimer.singleShot(260, self.tomar_foto)

    def tomar_foto(self):
        pantalla = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        for foco in list(_FOCOS):                   # los bordes azules del modo enfoque no salen en la foto
            foco.hide()
        foto = pantalla.grabWindow(0)
        for foco in list(_FOCOS):
            if foco.opacidad > 0.01:
                foco.show()
        self.recorte = RecorteDePantalla(self, foto, pantalla.geometry())
        self.recorte.show()
        self.recorte.activateWindow()
        self.recorte.setFocus()

    def al_copiar(self):
        """Portapapeles con memoria: guarda lo último que copiaste (textos e imágenes), solo en memoria."""
        try:
            datos = QGuiApplication.clipboard().mimeData()
            if datos is None:
                return
            if datos.hasImage():
                imagen = QGuiApplication.clipboard().image()
                if imagen.isNull():
                    return
                nuevo = {"tipo": "imagen", "imagen": imagen, "texto": f"Imagen {imagen.width()} × {imagen.height()}"}
            elif datos.hasText() and datos.text().strip():
                texto = datos.text().strip()
                self.copiados = [c for c in self.copiados if c.get("texto") != texto or c["tipo"] != "texto"]
                nuevo = {"tipo": "texto", "texto": texto}
            else:
                return
            nuevo["hora"] = time.monotonic()
            self.copiados.insert(0, nuevo)
            del self.copiados[15:]
        except Exception as error:
            registro.debug("Portapapeles: %s", error)

    @property
    def POR_PAGINA_COPIADOS(self):
        return 6 if self.al_lado() else 3                         # parada caben más

    def zonas_captura(self):
        if not self.copiados:
            self.ver_historial = False
        if self.al_lado():
            return self.zonas_captura_lado()
        if getattr(self, "ver_historial", False):                 # el historial, en su propia vista
            zonas = {"c_volver": rect_en_pantalla(MARGEN, 34, MARGEN + 62, 48),
                     "c_borrar": rect_en_pantalla(PANTALLA_ANCHO - MARGEN - 50, 34, PANTALLA_ANCHO - MARGEN, 48)}
            for i, copiado in enumerate(self.copiados[self.desde_copiado:self.desde_copiado + self.POR_PAGINA_COPIADOS]):
                zonas[f"c_item_{self.desde_copiado + i}"] = rect_en_pantalla(MARGEN, 53 + i * 19, PANTALLA_ANCHO - MARGEN - 6, 70 + i * 19)
            return zonas
        zonas = {"c_recortar": rect_en_pantalla(MARGEN, 34, PANTALLA_ANCHO - MARGEN, 92)}
        if self.copiados:
            zonas["c_historial"] = rect_en_pantalla(PANTALLA_ANCHO - MARGEN - 96, 95, PANTALLA_ANCHO - MARGEN, 109)
        return zonas

    def accion_captura(self, zona):
        if zona == "c_historial":
            self.ver_historial, self.desde_copiado = True, 0
        elif zona == "c_volver":
            self.ver_historial = False
        elif zona == "c_recortar":
            self.iniciar_recorte()
        elif zona == "c_borrar":
            self.copiados.clear()
            self.desde_copiado = 0
        elif zona.startswith("c_item_"):
            i = int(zona[7:])
            if i < len(self.copiados):
                copiado = self.copiados[i]
                if copiado["tipo"] == "imagen":
                    QGuiApplication.clipboard().setImage(copiado["imagen"])
                else:
                    QGuiApplication.clipboard().setText(copiado["texto"])
                self.recopiado, self.ms_recopiado = copiado.get("texto"), 1300

    def pintar_pantalla_captura(self, pintor):
        """Lo importante es recortar: una tarjeta grande. Lo que copiaste vive aparte (🕘 Copiado ›)."""
        if getattr(self, "ver_historial", False) and self.copiados:
            self.pintar_historial_copiado(pintor)
            return
        claro = self.config["tema"] == "claro"
        zonas = self.zonas_captura()
        boton = zonas["c_recortar"]
        encima = self.zona_bajo_mouse == "c_recortar"
        presionado = self.mouse_presionado and self.zona_presionada == "c_recortar" and encima
        pop = self.rebote.get("c_recortar", 0.0)
        pintor.save()
        c = boton.center()
        escala = 0.985 if presionado else 1 + 0.03 * math.sin(pop * math.pi) * pop
        pintor.translate(c.x(), c.y() + (1.4 if presionado else 0))
        pintor.scale(escala, escala)
        pintor.translate(-c.x(), -c.y())
        pintor.setPen(Qt.NoPen)
        if encima and not presionado:
            halo = QRadialGradient(c, boton.width() * 0.6)
            halo.setColorAt(0, con_transparencia(COLOR_LUZ, 60))
            halo.setColorAt(1, con_transparencia(COLOR_LUZ, 0))
            pintor.setBrush(halo)
            pintor.drawRoundedRect(boton.adjusted(-6, -5, 6, 7), 22, 22)
        if not presionado:
            pintor.setBrush(QColor(0, 0, 0, 90 if not claro else 40))
            pintor.drawRoundedRect(boton.translated(0, 2), 16, 16)
        cuerpo = QLinearGradient(boton.topLeft(), boton.bottomLeft())
        cuerpo.setColorAt(0, (COLOR_LUZ_ENCIMA if encima else COLOR_LUZ).lighter(110))
        cuerpo.setColorAt(1, COLOR_LUZ.darker(130 if presionado else 120))
        pintor.setBrush(cuerpo)
        pintor.drawRoundedRect(boton, 16, 16)
        pintor.setPen(QPen(QColor(255, 255, 255, 110), 0.9))
        pintor.drawLine(QPointF(boton.left() + 16, boton.top() + 0.8), QPointF(boton.right() - 16, boton.top() + 0.8))
        # la mini pantalla con su marco de selección (izquierda)
        mini = QRectF(boton.left() + 10, boton.top() + 9, 104, boton.height() - 18)
        centro_t, izquierda = QPointF(mini.right() + 26, boton.top() + 19), Qt.AlignLeft | Qt.AlignVCenter
        renglones = [QRectF(centro_t.x() + 18, boton.top() + 9, boton.right() - centro_t.x() - 26, 20),
                     QRectF(mini.right() + 12, boton.top() + 31, boton.right() - mini.right() - 22, 13),
                     QRectF(mini.right() + 12, boton.top() + 44, boton.right() - mini.right() - 22, 11)]
        if self.al_lado():                                       # en un costado, todo hacia abajo y centrado
            (mini, centro_t, *renglones), izquierda = self.partes_recortar(boton), Qt.AlignCenter
        pintor.setPen(Qt.NoPen)
        hundida = QLinearGradient(mini.topLeft(), mini.bottomLeft())
        hundida.setColorAt(0, QColor(8, 12, 24, 200))
        hundida.setColorAt(1, QColor(18, 26, 46, 170))
        pintor.setBrush(hundida)
        pintor.drawRoundedRect(mini, 9, 9)
        for k, ancho in enumerate((0.7, 0.45, 0.6, 0.5)):
            pintor.setBrush(QColor(255, 255, 255, 26))
            pintor.drawRoundedRect(QRectF(mini.left() + 8, mini.top() + 7 + k * 8, (mini.width() - 16) * ancho, 3.2), 1.6, 1.6)
        abre = 0.5 + 0.5 * math.sin(self.tiempo * (3.2 if encima else 1.6))
        marco = mini.adjusted(16 - 6 * abre, 8 - 3 * abre, -16 + 6 * abre, -8 + 3 * abre)
        pintor.setBrush(QColor(255, 255, 255, 30))
        pintor.drawRect(marco)
        lapiz = QPen(QColor(255, 255, 255, 230), 1.1)
        lapiz.setDashPattern([3, 3])
        lapiz.setDashOffset(-self.tiempo * (16 if encima else 7))
        pintor.setPen(lapiz)
        pintor.drawRect(marco)
        esquina = QPen(QColor(255, 255, 255), 2.0)
        esquina.setCapStyle(Qt.RoundCap)
        pintor.setPen(esquina)
        for x, y, dx, dy in ((marco.left(), marco.top(), 1, 1), (marco.right(), marco.top(), -1, 1),
                             (marco.left(), marco.bottom(), 1, -1), (marco.right(), marco.bottom(), -1, -1)):
            pintor.drawLine(QPointF(x, y), QPointF(x + 6 * dx, y))
            pintor.drawLine(QPointF(x, y), QPointF(x, y + 6 * dy))
        # tijera en su esfera + textos (derecha)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 70))
        pintor.drawEllipse(centro_t + QPointF(0, 1.4), 12, 12)
        esfera = QRadialGradient(centro_t + QPointF(-3, -4), 16)
        esfera.setColorAt(0, QColor(255, 255, 255))
        esfera.setColorAt(1, QColor(222, 230, 245))
        pintor.setBrush(esfera)
        pintor.drawEllipse(centro_t, 12, 12)
        pintor.save()
        pintor.translate(centro_t)
        pintor.rotate(math.sin(self.tiempo * 9) * 12 if encima else -20)
        pintar_icono(pintor, "tijera", QPointF(0, 0), 0.72, COLOR_LUZ.darker(150))
        pintor.restore()
        pintor.setFont(QFont(FUENTE_UI, 10, QFont.Bold))
        pintor.setPen(COLOR_SOBRE_LUZ)
        pintor.drawText(renglones[0], izquierda, "Recortar pantalla")
        pintor.setFont(self.fuente_texto)
        pintor.setPen(con_transparencia(COLOR_SOBRE_LUZ, 200))
        pintor.drawText(renglones[1], izquierda, "Arrastra sobre lo que quieras")
        pintor.setFont(QFont(FUENTE_UI, 7))
        pintor.setPen(con_transparencia(COLOR_SOBRE_LUZ, 170))
        pintor.drawText(renglones[2], izquierda, "Texto · Imagen · PDF")
        pintor.restore()
        if "c_historial" in zonas:                               # chiquito, abajo a la derecha
            caja = zonas["c_historial"]
            encima_h = self.zona_bajo_mouse == "c_historial"
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(con_transparencia(COLOR_LUZ, 60) if encima_h else (QColor(255, 255, 255, 14) if not claro else QColor(0, 0, 0, 12)))
            pintor.drawRoundedRect(caja, caja.height() / 2, caja.height() / 2)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO if encima_h else COLOR_TEXTO_SUAVE)
            pintor.drawText(caja, Qt.AlignCenter, f"Copiado  ·  {len(self.copiados)}  ›")

    def pintar_historial_copiado(self, pintor):
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
        zonas = self.zonas_captura()
        for zona, texto, rojo in (("c_volver", "‹ Volver", False), ("c_borrar", "Borrar", True)):
            caja = zonas[zona]
            encima = self.zona_bajo_mouse == zona
            pintor.setPen(Qt.NoPen)
            pintor.setBrush((con_transparencia(COLOR_ROJO, 60) if rojo else con_transparencia(COLOR_LUZ, 60)) if encima else tenue(14))
            pintor.drawRoundedRect(caja, caja.height() / 2, caja.height() / 2)
            pintor.setFont(self.fuente_texto)
            pintor.setPen((COLOR_ROJO if rojo else COLOR_TEXTO) if encima else COLOR_TEXTO_SUAVE)
            pintor.drawText(caja, Qt.AlignCenter, texto)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO_GRIS)
        lado = self.al_lado()
        pintor.drawText(self.adentro(0, 84, DENTRO_ANCHO, 100) if lado else rect_en_pantalla(MARGEN + 70, 34, PANTALLA_ANCHO - MARGEN - 56, 48),
                        Qt.AlignCenter, "COPIADO HACE POCO")
        ahora = time.monotonic()
        for zona, caja in zonas.items():
            if not zona.startswith("c_item_"):
                continue
            copiado = self.copiados[int(zona[7:])]
            encima = self.zona_bajo_mouse == zona
            recien = self.ms_recopiado > 0 and self.recopiado == copiado.get("texto")
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(tenue(26 if encima else 10))
            pintor.drawRoundedRect(caja, 8, 8)
            icono = QRectF(caja.left() + 4, caja.top() + 3, caja.height() - 6, caja.height() - 6)
            if copiado["tipo"] == "imagen":
                pintor.drawImage(icono, copiado["imagen"].scaled(24, 24, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation))
            else:
                pintor.setBrush(con_transparencia(COLOR_LUZ, 120))
                pintor.drawRoundedRect(icono, 3, 3)
            minutos = int((ahora - copiado["hora"]) / 60)
            derecha = "✓ Copiado" if recien else ("Copiar" if encima else ("ahora" if minutos < 1 else f"{minutos} min"))
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_VERDE if recien else (COLOR_LUZ if encima else COLOR_TEXTO_GRIS))
            arriba, abajo = (caja.adjusted(0, 3, 0, -caja.height() / 2), caja.adjusted(0, caja.height() / 2, 0, -3)) if lado else (caja, caja)
            pintor.drawText(abajo.adjusted(icono.width() + 11, 0, -8, 0), Qt.AlignVCenter | (Qt.AlignLeft if lado else Qt.AlignRight), derecha)
            ancho = int(caja.width() - icono.width() - (20 if lado else 80))
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(icono.right() + 7, arriba.top(), ancho, arriba.height()), Qt.AlignVCenter | Qt.AlignLeft,
                            pintor.fontMetrics().elidedText(" ".join(copiado["texto"].split()), Qt.ElideRight, ancho))
        if len(self.copiados) > self.POR_PAGINA_COPIADOS:
            pintor.setPen(Qt.NoPen)
            for k in range(len(self.copiados) - self.POR_PAGINA_COPIADOS + 1):
                pintor.setBrush(COLOR_LUZ if k == self.desde_copiado else tenue(45))
                punto = self.adentro(DENTRO_ANCHO + 4, 110 + k * 6, DENTRO_ANCHO + 4, 110 + k * 6).topLeft() if lado else \
                    punto_en_pantalla(PANTALLA_ANCHO - MARGEN + 2, 60 + k * 6)
                pintor.drawEllipse(punto, 1.6, 1.6)

    # ---------- Brooh IA (el código está en brooh_ia.py) ----------
    def colores_ia(self):
        """Los colores del estilo actual, para que la ventana de la IA (y la cara de Brooh en ella) combine con Brooh."""
        cuerpo = datos_variante()["cuerpo"]                     # el cuerpo de Brooh: igual que en su estilo
        return {"claro": ventana_clara(), "acento": QColor(COLOR_LUZ), "fondo": fondo_ventanas(),
                "ojo": QColor(COLOR_OJO), "brillo_ojos": QColor(COLOR_BRILLO_OJOS) if COLOR_BRILLO_OJOS else None,
                "cuerpo": cuerpo, "material": MATERIAL_ACTUAL,
                "letras": {"titulo": FUENTE_TITULO, "numero": FUENTE_NUMERO} if MATERIAL_ACTUAL != "vidrio" else {}}

    def abrir_ia(self, texto=None, escuchar=False, enviar=False):
        """Abre (o cierra) Brooh IA. La primera vez carga brooh_ia.py; si aún no la activaste, sale el asistente.
        escuchar=True: abre y empieza a escuchar el micrófono (el atajo para hablar)."""
        if not self.cargar_ia():
            return
        self.ia.aplicar_colores(self.colores_ia())
        self.ia.abrir(texto, escuchar, enviar)

    def cargar_ia(self):
        """Carga Brooh IA sin abrir su ventana (la primera vez lee brooh_ia.py). True si quedó lista.
        La usa abrir_ia() y también «Traducir» de la captura, que traduce sin abrir el chat."""
        if self.ia is None:
            try:
                import brooh_ia
                self.ia = brooh_ia.BroohIA(self.colores_ia(), FUENTE_UI, self.preparar_atajo_ia, siempre_visible_en_mac,
                                           herramientas=self.herramienta_desde_ia)
                MiniBrooh(self.ia.chat, self)
            except Exception:
                registro.exception("No pude abrir Brooh IA")
                self.avisar("Brooh IA", "No pude abrirla. Mira brooh.log")
                return False
        return True

    def herramienta_desde_ia(self, datos):
        """Brooh IA pide usar una herramienta («empieza el modo enfoque de 45 minutos», «toma una captura»)."""
        cual = datos.get("cual")
        if cual == "enfoque":
            if self.sesion is None:
                self.empezar_enfoque(datos.get("nombre") or "Enfoque", int(datos.get("minutos") or 25))
            else:
                self.pantalla, self.anillo_visto = "enfoque", 0.0
                self.ms_mantener_abierto = max(self.ms_mantener_abierto, 3000)
        elif cual == "captura":
            QTimer.singleShot(350, self.iniciar_recorte)       # un momento para que la ventana de la IA no salga en la foto
        elif cual == "pdf":
            if self.ventanilla is not None:
                self.ventanilla.mostrar()
            else:
                self.pantalla = "pdf"
                self.ms_mantener_abierto = max(self.ms_mantener_abierto, 6000)

    def los_comandos(self):
        """Los comandos rápidos (comandos.py). Se crean la primera vez que los usas."""
        if self.comandos is None:
            self.comandos = Comandos(self)
        return self.comandos

    def preparar_atajo_ia(self, encender=None):
        """Ctrl + Shift + Espacio abre los comandos desde cualquier app (Windows y Mac), y Ctrl + Alt + Espacio
        (Mac: Option + Shift + Espacio) abre Brooh IA escuchando, solo si le dijiste que sí.
        Si apagas los comandos en Ajustes, la primera tecla abre Brooh IA; sin Brooh IA, no registra nada."""
        try:
            import brooh_ia
            if encender is None:
                encender = brooh_ia.ia_activada()
            if self.atajo_ia is not None:
                self.atajo_ia.quitar()
                self.atajo_ia = None
            rapidos = self.config.get("atajo_comandos", True)
            if rapidos or encender:
                self.atajo_ia = brooh_ia.AtajoGlobal(lambda: self.los_comandos().abrir() if rapidos else self.abrir_ia(),
                                                     (lambda: self.abrir_ia(escuchar=True)) if encender else None)
        except Exception:
            registro.exception("No pude preparar el atajo de Brooh IA")

    # ---------- botones rápidos junto al mando ----------
    RAPIDOS = [("r_enrollar", "Enrollar"),
               ("r_islas", "Guardar islas"),
               ("r_nomolestar", "No molestar")]

    def zonas_rapidos(self):
        """Los 3 botoncitos, en fila justo debajo del mando (a los lados están las islas)."""
        if self.al_lado():                                       # en un costado: en columna junto a Brooh
            caja = self.junto_a_pastilla(24, len(self.RAPIDOS) * 28 - 4)
            return {zona: QRectF(caja.left(), caja.top() + i * 28, 24, 24) for i, (zona, _) in enumerate(self.RAPIDOS)}
        centro = VENTANA_ANCHO / 2
        return {zona: QRectF(centro - 40 + i * 28, 44, 24, 24) for i, (zona, _) in enumerate(self.RAPIDOS)}

    def nombre_rapido(self, zona):
        if zona == "r_islas":
            return "Mostrar islas" if self.config.get("islas_guardadas") else "Guardar islas"
        if zona == "r_nomolestar":
            return "Quitar No molestar" if self.config.get("no_molestar") else "No molestar"
        return dict(self.RAPIDOS).get(zona, "")

    def rect_ceja(self):
        """Enrollado: la cejita de arriba donde se asoman los ojos. Flota debajo de la orilla, como las islas."""
        if self.al_lado():                                   # en un costado: parada en la orilla
            x = self.borde_lado() if self.lugar() == "izquierda" else self.borde_lado() - 22
            return QRectF(x, self.rect_pastilla().center().y() - 26, 22, 52)
        return QRectF(VENTANA_ANCHO / 2 - 26, self.arriba_islas(), 52, 17)

    def pintar_rapidos(self, pintor, opacidad):
        """Los botoncitos salen de debajo del mando uno tras otro, con un rebotito; al apretarlos se hunden."""
        if self.rapidos < 0.01 or opacidad < 0.01:
            return
        claro = self.config["tema"] == "claro"
        pintor.save()
        for i, (zona, caja) in enumerate(self.zonas_rapidos().items()):
            k = limitar(self.rapidos * 1.5 - i * 0.22)          # uno tras otro
            if k <= 0:
                continue
            rebote = 1 + 0.18 * math.sin(k * math.pi) * (1 - k)  # se pasa un poquito y regresa
            escala = mezclar(0.4, 1.0, suave(k)) * rebote
            apretado = self.mouse_presionado and self.zona_presionada == zona and self.zona_bajo_mouse == zona
            encima = self.zona_bajo_mouse == zona
            activo = (zona == "r_islas" and self.config.get("islas_guardadas")) or \
                     (zona == "r_nomolestar" and self.config.get("no_molestar"))
            centro = caja.center() + QPointF(0, (1 - suave(k)) * -14 + (2 if apretado else 0))
            radio = 12 * escala
            pintor.setOpacity(opacidad * suave(k))
            pintor.setPen(Qt.NoPen)
            if not apretado:                                     # la "base" del botón (como de verdad)
                pintor.setBrush(QColor(0, 0, 0, 70 if not claro else 40))
                pintor.drawEllipse(centro + QPointF(0, 2), radio, radio)
            fondo = QLinearGradient(centro - QPointF(0, radio), centro + QPointF(0, radio))
            fondo.setColorAt(0, COLOR_ISLA_ARRIBA.lighter(112 if encima else 104) if not claro else COLOR_ISLA_ARRIBA)
            fondo.setColorAt(1, QColor(214, 218, 225) if claro else QColor(24, 25, 31))
            pintor.setBrush(fondo)
            pintor.setPen(QPen(COLOR_LUZ, 1.4) if activo else QPen(QColor(255, 255, 255, 18) if not claro else QColor(0, 0, 0, 18), 1))
            pintor.drawEllipse(centro, radio, radio)
            color = COLOR_LUZ if activo else (COLOR_TEXTO if encima else COLOR_TEXTO_SUAVE)
            lapiz = QPen(color, 1.6)
            lapiz.setCapStyle(Qt.RoundCap)
            lapiz.setJoinStyle(Qt.RoundJoin)
            pintor.setPen(lapiz)
            pintor.setBrush(Qt.NoBrush)
            s = escala
            if zona == "r_enrollar":                             # ▴ chevron
                pintor.drawPolyline(QPolygonF([centro + QPointF(-4.5 * s, 2.5 * s), centro + QPointF(0, -2 * s),
                                               centro + QPointF(4.5 * s, 2.5 * s)]))
            elif zona == "r_islas":                              # 3 islitas (o 3 rayitas si están guardadas)
                alto = 1.2 if self.config.get("islas_guardadas") else 4.5
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(color)
                for dx, ancho in ((-5.5, 4), (0, 3), (5.5, 4)):
                    pintor.drawRoundedRect(QRectF(centro.x() + (dx - ancho / 2) * s, centro.y() - 3.5 * s, ancho * s, alto * s * 1.2), 1, 1)
                pintor.setPen(lapiz)
                pintor.drawLine(centro + QPointF(-7 * s, -4.5 * s), centro + QPointF(7 * s, -4.5 * s))
            else:                                                # 🌙 lunita
                luna = QPainterPath()
                luna.addEllipse(centro, 5 * s, 5 * s)
                mordida = QPainterPath()
                mordida.addEllipse(centro + QPointF(2.8 * s, -2.4 * s), 4.3 * s, 4.3 * s)
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(color)
                pintor.drawPath(luna.subtracted(mordida))
        pintor.restore()
        if self.zona_bajo_mouse in dict(self.RAPIDOS) and self.rapidos > 0.8:
            caja = self.zonas_rapidos()[self.zona_bajo_mouse]
            lugar = self.rect_nombre_rapido().center() if self.al_lado() else QPointF(caja.center().x(), 82)
            self.pintar_etiqueta(pintor, self.nombre_rapido(self.zona_bajo_mouse), lugar, opacidad)
            pintor.setOpacity(1)

    def pintar_luna_no_molestar(self, pintor, sueño):
        """No molestar: una lunita sobre el mando."""
        pintor.save()
        pintor.setOpacity(sueño * 0.9)
        luna = QPainterPath()
        x, y = {"original": (-20, 10), "relieve": (-20, 5.5), "analogico": (0, 10.5), "abismo": (-17, 4.5), "ruinas": (1, 4)}.get(VARIANTE_ACTUAL, (-36, 9))
        centro = QPointF(VENTANA_ANCHO / 2 + x, y)
        if self.al_lado():                             # en un costado: arriba de sus ojos
            centro = QPointF(self.rect_pastilla().center().x(), self.rect_pastilla().top() + 14)
        luna.addEllipse(centro, 4, 4)
        mordida = QPainterPath()
        mordida.addEllipse(centro + QPointF(2.2, -2), 3.5, 3.5)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_LUZ)
        pintor.drawPath(luna.subtracted(mordida))
        pintor.restore()

    def pintar_ceja(self, pintor, opacidad, e):
        """Enrollado: una cejita flotando arriba y los ojos de Brooh asomándose (te miran)."""
        caja = self.rect_ceja()
        pintor.save()
        pintor.setOpacity(opacidad * limitar((e - 0.35) / 0.65))
        forma = forma_redondeada(caja, 8.5)
        claro = self.config["tema"] == "claro"
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 45 if not claro else 25))
        pintor.drawPath(forma.translated(0, 1.5))
        fondo = QLinearGradient(caja.topLeft(), caja.bottomLeft())
        fondo.setColorAt(0, COLOR_ISLA_ARRIBA)
        fondo.setColorAt(1, QColor(214, 218, 225) if claro else QColor(22, 23, 28))
        pintor.setBrush(fondo)
        pintor.drawPath(forma)
        sonando = self.musica_sonando()
        luz_de_abajo(pintor, caja, min(caja.width(), caja.height()) / 2, 0.5 + (0.8 * self.golpe if sonando else 0),
                     self.luz_musica() if sonando else None)
        if sonando:                                    # la música se siente en el borde: un filo que late con los bajos
            pintor.setBrush(Qt.NoBrush)
            pintor.setPen(QPen(con_transparencia(self.luz_musica(), int(35 + 150 * limitar(self.golpe))), 1.2))
            pintor.drawPath(forma_redondeada(caja.adjusted(0.6, 0.6, -0.6, -0.6), 8))
            self.pintar_onda(pintor, caja, 8.5)
        # los ojos bajan desde adentro (como asomándose) y miran hacia el mouse
        asomo = suave(limitar((e - 0.5) / 0.5))
        encima = self.zona_bajo_mouse == "r_mostrar"
        centro = QPointF(caja.center().x(), caja.top() + mezclar(-4, 8, asomo) + (1 if encima else 0))
        if self.al_lado():                             # en un costado se asoman desde la orilla
            dentro = mezclar(-4, 11, asomo)
            centro = QPointF(caja.left() + dentro if self.lugar() == "izquierda" else caja.right() - dentro, caja.center().y())
        ojos = self.mirada(centro, 0.5)
        if self.ojos_k > 0.01 and self.quedan_ojos() > 0:
            pintar_ojos(pintor, centro, 5.5, 7 if encima else 6, self.apertura_ojos_ceja() * self.ojos_k, ojos)
        pintor.restore()

    def pintar_rodillo(self, pintor, opacidad, e):
        """Mientras Brooh se enrolla (o desenrolla): un rodillo con brillo de cilindro en la orilla de abajo,
        como el de una persiana. Va de lado a lado de lo que se está enrollando."""
        if self.al_lado():                                 # en un costado se enrolla hacia la orilla, sin rodillo
            return
        izquierda = VENTANA_ANCHO / 2 - TRAPECIO_ARRIBA / 2
        derecha = VENTANA_ANCHO / 2 + TRAPECIO_ARRIBA / 2
        for nombre, (_, visible, rect, _) in self.ISLAS.items():
            if getattr(self, visible) > 0.05 and nombre not in self.islas_fuera:
                isla = getattr(self, rect)()
                izquierda, derecha = min(izquierda, isla.left()), max(derecha, isla.right())
        y = 48 * (1 - e)                                   # la orilla de abajo va subiendo
        alto = 8
        rodillo = QRectF(izquierda + 6, y - alto / 2, derecha - izquierda - 12, alto)
        claro = self.config["tema"] == "claro"
        brillo = QLinearGradient(rodillo.topLeft(), rodillo.bottomLeft())   # luz arriba, sombra abajo = cilindro
        brillo.setColorAt(0.0, QColor(150, 155, 168) if claro else QColor(70, 73, 86))
        brillo.setColorAt(0.35, QColor(250, 251, 253) if claro else QColor(120, 125, 142))
        brillo.setColorAt(1.0, QColor(170, 175, 186) if claro else QColor(24, 25, 30))
        pintor.save()
        pintor.setOpacity(opacidad * math.sin(math.pi * e) ** 0.6)   # aparece al empezar y se va al terminar
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 50))
        pintor.drawRoundedRect(rodillo.translated(0, 2), alto / 2, alto / 2)
        pintor.setBrush(brillo)
        pintor.drawRoundedRect(rodillo, alto / 2, alto / 2)
        pintor.restore()

    def apertura_ojos_ceja(self):
        """Enrollado también parpadea de vez en cuando (sigue vivo ahí arriba)."""
        fase = (self.tiempo % 4.2) / 4.2
        return 0.15 if fase > 0.965 else 1.0

    def plegado(self, orden):
        """Cuánto está enrollada la isla número 'orden' (0 música, 1 Hoy, 2 Rendimiento, 3 enfoque): van en cascada.
        Puede ser un poquito negativo (al bajar se estira y rebota)."""
        g = self.guardado
        if g <= 0:
            return g
        return limitar(g * 1.45 - orden * 0.15)

    def enrollar_isla(self, pintor, orden):
        """Aplica el enrollado vertical (desde arriba) y el tamaño de las islas antes de dibujar una."""
        g = self.plegado(orden)
        if abs(g) > 0.001 and self.al_lado():           # en un costado se guardan hacia la orilla
            pintor.translate(self.borde_lado(), 0)
            pintor.scale(max(0.0, 1 - g), 1)
            pintor.translate(-self.borde_lado(), 0)
        elif abs(g) > 0.001:
            pintor.scale(1, max(0.0, 1 - g))
        pintor.setTransform(self.encoger_islas(), True)

    def rects_rayitas(self):
        """Dónde van las rayitas (una por cada isla prendida) cuando las islas están guardadas."""
        ancho = lambda isla: self.ancho_isla(isla) * ESCALA_ISLAS
        rayitas, y = [], self.arriba_islas() / 2            # flotan igual que sus islas, más cerca de la orilla
        if self.config["musica"] and self.al_ritmo() and self.musica.get("hay") and self.musica.get("sonando"):
            isla = self.rect_isla_dormido()
            rayitas.append(("musica", QRectF(isla.left() + 30, y, isla.width() - 30, 6)))
        elif self.isla_iniciar_visible():
            isla = self.rect_isla_iniciar()
            rayitas.append(("musica", QRectF(isla.left() + 30, y, isla.width() - 30, 6)))
        hoy = VENTANA_ANCHO / 2 + TRAPECIO_ARRIBA / 2 + 8
        if self.config["hoy"]:
            rayitas.append(("hoy", QRectF(hoy, y, ancho("hoy"), 6)))
            hoy += ancho("hoy") + 8 * ESCALA_ISLAS
        if self.config["rendimiento"]:
            rayitas.append(("rend", QRectF(hoy, y, ancho("rend"), 6)))
            hoy += ancho("rend") + 8 * ESCALA_ISLAS
        if self.sesion is not None:                    # la isla de enfoque también se guarda en una rayita
            if self.config.get("lado_enfoque", "izquierda") == "derecha":
                rayitas.append(("enfoque", QRectF(hoy, y, ancho("enf"), 6)))
            else:
                derecha = VENTANA_ANCHO / 2 - TRAPECIO_ARRIBA / 2 - 8 - (204 * ESCALA_ISLAS if rayitas and rayitas[0][0] == "musica" else 0)
                rayitas.append(("enfoque", QRectF(derecha - ancho("enf"), y, ancho("enf"), 6)))
        return self.rayitas_lado([nombre for nombre, _ in rayitas]) if self.al_lado() else rayitas

    def pintar_rayitas(self, pintor, sueño):
        """Las islas guardadas: rayitas finas arriba, con una lucecita del color de cada isla."""
        k = suave(self.rayitas) * sueño
        if k < 0.01:
            return
        claro = self.config["tema"] == "claro"
        r = self.rendimiento
        carga = max(r.get("cpu") or 0, r.get("ram") or 0)
        colores = {"musica": self.luz_musica(), "hoy": QColor(79, 179, 230),
                   "rend": QColor(76, 196, 106) if carga < 70 else QColor(240, 190, 70) if carga < 90 else QColor(235, 90, 80),
                   "enfoque": acento_de_luz(franja(self.sesion.luz)) if self.sesion is not None else COLOR_LUZ}
        pintor.save()
        pintor.setOpacity(k)
        for nombre, caja in self.rects_rayitas():
            parada = caja.height() > caja.width()                     # en un costado van paradas
            if parada:
                alto = caja.height() * mezclar(0.4, 1.0, k)
                caja = QRectF(caja.left(), caja.center().y() - alto / 2, caja.width(), alto)
            else:
                ancho = caja.width() * mezclar(0.4, 1.0, k)           # salen estirándose desde su centro
                caja = QRectF(caja.center().x() - ancho / 2, caja.top(), ancho, caja.height())
            forma = forma_redondeada(caja, 3)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(0, 0, 0, 30))
            pintor.drawPath(forma.translated(0, 1))
            pintor.setBrush(QColor(225, 228, 234) if claro else QColor(26, 27, 33))
            pintor.drawPath(forma)
            luz = colores[nombre]
            if nombre == "musica":                                     # la lucecita late con la canción
                luz = QColor(luz)
                luz.setAlphaF(0.55 + 0.45 * self.golpe)
            pintor.setBrush(luz)
            ancho, alto = (2, 18) if parada else (18, 2)
            pintor.drawRoundedRect(QRectF(caja.center().x() - ancho / 2, caja.center().y() - alto / 2, ancho, alto), 1, 1)
        pintor.restore()

    def isla_dormido_visible(self, mouse):
        """Dormido 'Al ritmo': la isla de música sale mientras suena (y unos segundos después de pausar,
        o mientras tengas el mouse encima, para que puedas darle play otra vez)."""
        if not (self.config["musica"] and self.al_ritmo() and self.musica.get("hay")):
            return False
        encima = self.mini > 0.5 and self.rect_isla_dormido().translated(self.x(), self.y()).contains(QPointF(mouse))
        return bool(self.musica.get("sonando") or time.monotonic() - self.ultima_vez_sonando < 8 or encima)

    @a_escala_de_islas
    def rect_isla_dormido(self):
        """La isla de música de Brooh dormido, a la izquierda del mando (con un espacito entre los dos).
        Compacta: 196 x 38 (portada, canción, ecualizador). Extendida: 312 x 170 (todo para controlarla)."""
        k = suave(self.extension)
        ancho, alto = mezclar(self.ancho_isla("musica"), 312, k), mezclar(self.alto_isla("musica"), 170, k)
        if self.al_lado():
            return self.riel()["musica"]
        derecha = VENTANA_ANCHO / 2 - TRAPECIO_ARRIBA / 2 - 8 - self.empuje_islas()
        return QRectF(derecha - ancho, self.arriba_islas(), ancho, alto)

    @a_escala_de_islas
    def zonas_isla_dormido(self):
        if self.al_lado():
            return self.zonas_isla_lado("musica")
        isla = self.rect_isla_dormido()
        if self.extension < 0.05 and self.vista("musica") == "mucho" and self.alto_isla("musica") > 58:
            zonas = dict(self.botones_mucho_musica(isla))
            zonas.update(self.zonas_volumen_mucho(isla))
            zonas["isla_abrir"] = isla                              # al final: lo de adentro gana
            return zonas
        if self.extension < 0.95:
            return {"isla_abrir": isla} if self.extension < 0.05 else {}
        zonas = {"mus_app": QRectF(isla.left() + 14, isla.top() + 12, isla.width() - 76, 62),   # la canción: abre Spotify
                 "isla_cerrar": QRectF(isla.left(), isla.top(), isla.width(), 76)}   # tocar arriba la encoge
        if self.musica.get("duracion", 0.0) > 0:                                     # la barra: adelantar/atrasar
            zonas["mus_progreso"] = QRectF(isla.left() + 50, isla.top() + 84, isla.width() - 100, 20)
        centro_y = isla.top() + 132
        zonas["mus_ant"] = QRectF(isla.left() + 18, centro_y - 15, 30, 30)
        zonas["mus_pausa"] = QRectF(isla.left() + 56, centro_y - 19, 38, 38)
        zonas["mus_sig"] = QRectF(isla.left() + 102, centro_y - 15, 30, 30)
        zonas["mus_mute"] = QRectF(isla.right() - 118, centro_y - 11, 22, 22)
        riel = QRectF(isla.right() - 92, centro_y - 8, 74, 16)
        if self.volumen.disponible:
            zonas["mus_vol"] = riel
        else:
            zonas["mus_vol_menos"] = QRectF(riel.left(), riel.top(), riel.width() / 2, riel.height())
            zonas["mus_vol_mas"] = QRectF(riel.center().x(), riel.top(), riel.width() / 2, riel.height())
        return zonas

    def brinco(self):
        """'Al ritmo': cuánto suben los ojos ahorita (en píxeles)."""
        if not (self.al_ritmo() and self.musica_sonando()):
            return 0.0
        return -4.0 * self.golpe

    def musica_visible(self):
        """Despierto: el panel se queda un rato aunque pauses (para que puedas darle play otra vez)."""
        reciente = time.monotonic() - self.ultima_vez_sonando < 120
        return bool(self.config["musica"] and self.musica.get("hay") and (self.musica.get("sonando") or reciente))

    def centro_ojos_titulo(self):
        return self.adentro(0, 14, 24, 34).center() if self.al_lado() else punto_en_pantalla(MARGEN + 12, CONTENIDO_Y + 9)

    def centro_ojos_inicio(self):
        """Los ojos en la pantalla de inicio: en medio, o a la izquierda si está el panel de música o el tablero.
        'Al ritmo': con música se van a la derecha (la música va a la izquierda) y brincan con ella."""
        if self.al_lado():                                   # en un costado: en medio, y suben si hay algo debajo
            k = suave(max(self.panel_musica, self.panel_tablero))
            return self.adentro(0, 0, DENTRO_ANCHO, 2 * mezclar(174, 44, k)).center() + QPointF(0, self.brinco() * k)
        y = (CONTENIDO_Y + BARRA_Y - 18) / 2 + 2
        if self.al_ritmo() and self.panel_musica >= self.panel_tablero:
            k = suave(self.panel_musica)
            return punto_en_pantalla(mezclar(PANTALLA_ANCHO / 2, 279, k), mezclar(y, 58, k) + self.brinco())
        x = mezclar(PANTALLA_ANCHO / 2, 82, suave(max(self.panel_musica, self.panel_tablero)))
        return punto_en_pantalla(x, y)

    def rect_musica_ritmo(self):
        """Despierto 'Al ritmo': la tarjeta de música (izquierda) + la barra de volumen (derecha)."""
        return self.rect_panel_musica() if self.al_lado() else rect_en_pantalla(10, 10, PANTALLA_ANCHO - 8, 108)

    def rect_tarjeta_musica(self):
        return rect_en_pantalla(12, 12, 226, 106)

    def rect_panel_musica(self):
        return self.adentro(0, 76, DENTRO_ANCHO, 334) if self.al_lado() else rect_en_pantalla(150, CONTENIDO_Y, PANTALLA_ANCHO - 12, BARRA_Y - 22)

    @a_escala_de_islas
    def alas_musica(self):
        """Los rectángulos de las alitas de Brooh dormido (completas): izquierda y derecha."""
        centro, y = VENTANA_ANCHO / 2, self.arriba_islas()
        return (QRectF(centro - TRAPECIO_ARRIBA / 2 - 8 - 128, y, 128, TRAPECIO_ALTO),
                QRectF(centro + TRAPECIO_ARRIBA / 2 + 8, y, 54, TRAPECIO_ALTO))

    def mouse_sobre_alas(self, punto):
        if self.alas < 0.3:
            return False
        return any(ala.translated(self.x(), self.y()).contains(QPointF(punto)) for ala in self.alas_musica())

    def zonas_musica(self):
        if self.al_lado():
            return self.zonas_musica_grande(self.rect_panel_musica())
        if self.al_ritmo():
            tarjeta = self.rect_tarjeta_musica()
            x = tarjeta.left() + 82
            zonas = {"mus_ant": QRectF(x - 2, tarjeta.top() + 46, 24, 24),
                     "mus_pausa": QRectF(x + 26, tarjeta.top() + 44, 28, 28),
                     "mus_sig": QRectF(x + 58, tarjeta.top() + 46, 24, 24),
                     "mus_app": QRectF(tarjeta.left() + 6, tarjeta.top() + 6, 66, 66),          # la portada
                     "mus_app_t": QRectF(x - 6, tarjeta.top() + 6, tarjeta.right() - x + 2, 36)}   # la canción
            if self.musica.get("duracion", 0.0) > 0:
                zonas["mus_progreso"] = QRectF(tarjeta.left() + 4, tarjeta.bottom() - 26, tarjeta.width() - 6, 14)
            return zonas                                            # (el volumen está en la isla de música)
        caja = self.rect_panel_musica()
        arte_derecha = caja.left() + 52
        zonas = {nombre: QRectF(arte_derecha + 4 + k * 30, caja.top() + 33, 26, 22)
                 for k, nombre in enumerate(("mus_ant", "mus_pausa", "mus_sig"))}
        zonas["mus_app"] = QRectF(caja.left() + 8, caja.top() + 8, 40, 40)
        zonas["mus_app_t"] = QRectF(arte_derecha, caja.top() + 6, caja.width() - 60, 26)
        if self.musica.get("duracion", 0.0) > 0:
            zonas["mus_progreso"] = QRectF(caja.left() + 8, caja.top() + 55, caja.width() - 16, 12)
        fila = caja.top() + 78
        zonas["mus_mute"] = QRectF(caja.left() + 6, fila - 10, 22, 20)
        if self.volumen.disponible:
            zonas["mus_vol"] = QRectF(caja.left() + 32, fila - 8, caja.width() - 44, 16)
        else:
            zonas["mus_vol_menos"] = QRectF(caja.left() + 34, fila - 10, 24, 20)
            zonas["mus_vol_mas"] = QRectF(caja.left() + 62, fila - 10, 24, 20)
        return zonas

    def poner_volumen_desde(self, punto):
        zonas = self.zonas_isla_dormido() if self.apertura < 0.5 else self.zonas_musica()
        barra = zonas.get("mus_vol")
        if barra is None:
            return
        if barra.height() > barra.width():           # barra parada: arriba = más fuerte
            self.nivel_volumen = limitar((barra.bottom() - punto.y()) / barra.height())
        else:
            self.nivel_volumen = limitar((punto.x() - barra.left()) / barra.width())
        self.silenciado = False
        self.volumen.poner(self.musica.get("app", ""), self.nivel_volumen)

    def cambiar_volumen(self, cuanto):
        if self.volumen.disponible:
            actual = self.nivel_volumen if self.nivel_volumen is not None else 0.5
            self.nivel_volumen = limitar(actual + cuanto)
            self.silenciado = False
            self.volumen.poner(self.musica.get("app", ""), self.nivel_volumen)
        else:
            VolumenMusica.tecla("mas" if cuanto > 0 else "menos")

    def wheelEvent(self, evento):
        """La rueda del mouse encima del panel de música sube o baja el volumen."""
        if self.pantalla == "enfoque" and self.sesion is None and self.apertura > 0.9:
            self.accion_enfoque("e_mas" if evento.angleDelta().y() > 0 else "e_menos")
            return
        if self.pantalla == "captura" and self.apertura > 0.9 and getattr(self, "ver_historial", False):
            self.desde_copiado = int(limitar(self.desde_copiado + (1 if evento.angleDelta().y() < 0 else -1),
                                             0, max(0, len(self.copiados) - self.POR_PAGINA_COPIADOS)))
            return
        if self.pantalla == "correo" and self.apertura > 0.9:
            self.correo.rueda(1 if evento.angleDelta().y() < 0 else -1)
            return
        if self.apertura < 0.05 and self.mini > 0.9 and self.rect_isla_dormido().contains(evento.position()):
            self.ms_volumen_abierto = 2500                 # dormido: la rueda sobre la isla también
            self.cambiar_volumen(0.05 if evento.angleDelta().y() > 0 else -0.05)
            return
        caja = self.rect_musica_ritmo() if self.al_ritmo() else self.rect_panel_musica()
        if self.pantalla == "inicio" and self.panel_musica > 0.5 and caja.contains(evento.position()):
            self.ms_volumen_abierto = 2500
            self.cambiar_volumen(0.05 if evento.angleDelta().y() > 0 else -0.05)

    def carpeta_de_salida(self, archivo):
        """La carpeta elegida por el usuario, o la del archivo original."""
        carpeta = Path(self.config["carpeta_pdf"]) if self.config["carpeta_pdf"] else None
        if carpeta is not None and not carpeta.exists():
            registro.warning("La carpeta %s ya no existe; guardo junto al original", carpeta)
            carpeta = None
        return carpeta or archivo.parent
