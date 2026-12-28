"""Sección 8: la ventanilla, el 3er modo de Brooh.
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
from islas import *
from ventanas import *
from bienvenida import *
from estirar import cursor_para, empezar_a_estirar, pintar_agarradera
from herramientas_pdf import _HILOS_VIVOS, _VISTAS_PREVIAS
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema


# ------------------------------------------------------------------
#  8. LA VENTANILLA (el 3er modo de Brooh: dormido -> despierto -> ventanilla)
# ------------------------------------------------------------------
VENTANILLA_TAMANO = (980, 700)                  # tamaño al abrirse (sin la sombra)
VENTANILLA_MINIMO = (800, 660)                  # lo más chiquita que se puede hacer
VENTANILLA_SOMBRA = 18                          # margen transparente alrededor para la sombra
VENTANILLA_RADIO = 22
IZQUIERDA_ANCHO = 270                           # columna de opciones
ENCABEZADO_ALTO = 66
BORDE_PARA_ESTIRAR = 7                          # px del borde donde el mouse estira la ventanilla
SEGUNDOS_POR_PAGINA = 0.2                       # al trabajar, la vista marca las páginas una por una
SEGUNDOS_MAXIMOS_VISTA = 2.4                    # ...pero sin tardar más que esto en total
MS_PARA_NOMBRE = 450                            # cuánto esperar con el mouse encima para mostrar el nombre
ZOOM_PASOS = (0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0)   # pasos claros (Ctrl + rueda, - / + y el menú)
ZOOM_TODA = 0                                   # "Hoja completa" (modo lectura): cada hoja cabe entera en la vista
ANCHO_HOJA_100 = 190                            # modo hojas: a 100% cada hoja mide esto de ancho
HUECO_HOJAS, HUECO_LECTURA = 16, 18             # espacio entre hojas
COLORES_FIRMA = {"negro": (20, 22, 30), "azul": (25, 60, 165)}
MODOS_FIRMA = [("dibujar", "Dibujar"), ("escribir", "Escribir"), ("imagen", "Pegar")]
MS_DIBUJO_POR_PASO = 12                         # tiempo máximo dibujando páginas nuevas en cada cuadro
OPCIONES_ZOOM = [("toda", "Hoja completa"), ("ancho", "Ajustar al ancho")] + [(str(p), f"{round(p * 100)}%") for p in ZOOM_PASOS]
CALIDAD_MAXIMA = 2400                           # px del lado más largo de una página dibujada con mucho zoom
MAXIMO_MINIATURAS_GRANDES = 16                  # páginas en alta calidad guardadas en memoria (las viejas se olvidan)
SEGUNDOS_PARA_SUENO = 25                        # sin mover el mouse, a Brooh le da sueño
ACCIONES_VENTANILLA = [                         # (zona, ícono, nombre, qué hace) - nombres que todos entiendan
    ("firma", "firma", "Firmar", "Dibuja, escribe o pega"),
    ("dividir", "dividir", "Separar páginas", "Saca las que quieras"),
    ("quitar", "basura", "Quitar páginas", "Borra las que no quieras"),
    ("ordenar", "ordenar", "Ordenar páginas", "Arrástralas para cambiar el orden"),
    ("rotar", "reset", "Girar páginas", "Endereza tus páginas"),
    ("ligero", "ligero", "Hacer más ligero", "Que pese menos"),
    ("imagenes", "imagen", "Convertir en imágenes", "Cada página en una foto"),
    ("contrasena", "candado", "Contraseña", "Que nadie más lo abra"),
]
SE_ELIGEN_PAGINAS = ("dividir", "quitar", "rotar")       # en estas acciones se tocan páginas para elegirlas
NIVELES_TEXTO = {
    "poco": ("Un poco", "Se ve igual"),
    "equilibrado": ("Equilibrado", "Se ve bien"),
    "maximo": ("Al máximo", "Menos detalle"),
}
INSIGNIAS = {                                   # etiqueta de color para cada tipo de archivo
    "word": ("W", (60, 120, 220)),
    "powerpoint": ("P", (210, 90, 50)),
    "excel": ("X", (40, 150, 80)),
    "imagen": ("IMG", (220, 140, 50)),
    "pdf": ("PDF", (215, 65, 65)),
}


def modo_de_archivos(archivos):
    """Brooh adivina qué quieres hacer: 'vacio', 'un_pdf', 'unir_pdfs' o 'convertir'."""
    if not archivos:
        return "vacio"
    tipos = {tipo_de_archivo(a) for a in archivos}
    if tipos == {"pdf"}:
        return "un_pdf" if len(archivos) == 1 else "unir_pdfs"
    return "convertir"


class Ventanilla(QWidget):
    """
    Brooh convertido en ventanilla para trabajar con archivos.
    Izquierda: las opciones (se despliegan al elegirlas). Derecha: cómo va quedando el resultado.
    Es una ventana de verdad: se minimiza, maximiza, mueve y estira, y aparece en la barra de tareas.
    Pasos (self.paso): 'editar' -> 'trabajando' -> 'listo' o 'error'.
    """

    def __init__(self, brooh, archivos, desde):
        super().__init__()
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint | Qt.WindowMinMaxButtonsHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.setWindowTitle("Brooh")
        self.setWindowIcon(icono_del_estilo())
        self.setMinimumSize(VENTANILLA_MINIMO[0] + 2 * VENTANILLA_SOMBRA, VENTANILLA_MINIMO[1] + 2 * VENTANILLA_SOMBRA)

        self.brooh = brooh
        self.desde = QRectF(desde)            # de dónde sale (la pantalla de Brooh, en el monitor)
        monitor = QGuiApplication.primaryScreen().availableGeometry()
        ancho, alto = (tamano_guardado(brooh.config, "ventanilla") or QSize(*VENTANILLA_TAMANO)).toTuple()
        ancho = min(ancho, monitor.width() - 40) + 2 * VENTANILLA_SOMBRA
        alto = min(alto, monitor.height() - 40) + 2 * VENTANILLA_SOMBRA
        self.setGeometry(monitor.center().x() - ancho // 2, monitor.top() + max(0, (monitor.height() - alto) // 4),ancho, alto)
        self.maximizada = False
        self.estiron = None
        self.geometria_normal = self.geometry()
        self.tamano_al_abrir = self.size()

        # Archivos y lo que se quiere hacer
        self.archivos = []
        self.modo = "vacio"
        self.paginas, self.protegido, self.peso = 0, False, 0
        self.accion = None
        self.marcadas = {accion: set() for accion in SE_ELIGEN_PAGINAS}   # páginas tocadas en cada acción
        self.ultima_tocada = None             # para Shift+clic (elegir varias seguidas)
        self.con_shift = False
        self.cada_una = False                 # separar: cada página en su propio PDF
        self.angulos = {}                     # girar: {página: grados elegidos}
        self.angulos_mostrados, self.velocidades = {}, {}
        self.orden = []                       # ordenar: el nuevo orden de las páginas
        self.arrastre = None                  # ordenar: la página que vas arrastrando
        self.posiciones = {}                  # ordenar: dónde se ve cada página (se mueven suave)
        self.nivel = "equilibrado"            # más ligero: poco, equilibrado o maximo
        self.firma_modo = "dibujar"           # firmar: dibujar, escribir o imagen (pegada / elegida)
        self.firma_trazos = []                # dibujar: listas de puntos (de 0 a 1 dentro del cuadro)
        self.firma_pegada = None              # imagen: la firma pegada o elegida (ya sin fondo blanco)
        self.firma_color = "azul"
        self.firma_lugar = None               # (página, QRectF de 0 a 1 dentro de la página)
        self.firma_arrastre = None            # moviendo o estirando la firma sobre la página
        self.dibujando = False
        self.ultimo_clic = QPointF()
        self.cache_firma = (None, None)
        self.campo_firma = QLineEdit(self)    # escribir: tu nombre (se ve con letra de firma)
        self.campo_firma.setPlaceholderText("Escribe tu nombre")
        self.campo_firma.textChanged.connect(self.update)
        self.campo_firma.hide()
        self.rueda_paginas = 0                # modo lectura: la rueda pasa de hoja en hoja
        self.ver_clave = False

        # Trabajo
        self.paso = "editar"
        self.hilo = None
        self.texto_trabajo, self.progreso, self.nombre_actual = "", (0, 1), ""
        self.creados, self.mensaje = [], ""
        self.hilo_vista = None                # convierte en secreto para la vista previa de Word, Excel...
        self.vista_pendiente = False          # llegaron más archivos mientras preparaba: preparar otra vez
        self.empezar_al_terminar_vista = False   # le diste Convertir antes de que terminara la vista previa
        self.documentos_vista = {}            # ruta -> QPdfDocument de su vista previa
        self.en_trabajo = []                  # qué páginas (o archivos) se están trabajando, en orden
        self.avance_visual = 0.0              # cuántas ya se marcaron como listas en la vista
        self.resultado_pendiente = None       # el hilo ya terminó; esperamos a que la vista llegue al final

        # Animación y mouse
        self.tiempo = 0.0
        self.ojos_desde = brooh.ojos_en_tu_pantalla()
        self.pasos = 0
        self.crece = 0.0                      # 0 = todavía es la pantallita de Brooh, 1 = ventanilla completa
        self.cerrando = False
        self.cerrada = False
        self.ms_vista = 0                     # cuánto lleva la vista actual (para que las páginas aparezcan)
        self.ms_listo = 0
        self.ms_curioso = 1200                # al llegar archivos, Brooh pone cara de curioso
        self.ms_quieto = 0                    # sin mover el mouse (para el sueño)
        self.desplazamiento, self.desplazamiento_mostrado = 0.0, 0.0
        self.alto_contenido = 0.0
        # Vista: "hojas" (cuadrícula) o "lectura" (una debajo de otra), cada una con su zoom (se recuerdan)
        self.ajustes = QSettings("Brooh", "Ventanilla")
        self.vista = self.ajustes.value("vista", "hojas")
        if self.vista not in ("hojas", "lectura"):
            self.vista = "hojas"
        self.zooms = {}
        for modo in ("hojas", "lectura"):
            try:
                valor = float(self.ajustes.value(f"zoom_{modo}", 1.0))
            except (TypeError, ValueError):
                valor = 1.0
            self.zooms[modo] = valor if valor == ZOOM_TODA or ZOOM_PASOS[0] <= valor <= ZOOM_PASOS[-1] else 1.0
        self.zoom_visto = self.zooms[self.vista] or 1.0   # el que se ve: se acerca suave al elegido
        self.ancla_zoom = None                    # al hacer zoom, lo que está bajo el mouse se queda quieto
        self.menu_zoom = False                    # el menú del % abierto
        self.desplazamiento_x, self.desplazamiento_x_mostrado = 0.0, 0.0
        self.ancho_contenido = 0.0
        self.rueda_acumulada = 0                  # trackpads mandan pasitos chicos: se juntan hasta 1 paso
        self.proporciones = {}                    # alto / ancho de cada hoja (se pregunta una sola vez)
        self.inicio_dibujo = 0.0                  # para no pasar MS_DIBUJO_POR_PASO dibujando páginas
        self.zona_bajo_mouse, self.zona_presionada = None, None
        self.ms_encima = 0                    # cuánto lleva el mouse sobre la misma zona (para mostrar su nombre)
        self.arrastrando_archivos = False
        self.aviso, self.ms_aviso = "", 0
        
        # zoom para las paginas
        self.config = QSettings("Brooh", "Ventanilla")
        self.zoom = float(self.config.value("zoom", 1.2)) # que sea el 1.2 el predeterminado 
        self.zoom = max(0.6, min(2.5, self.zoom))
        self.zoom_mostrado = self.zoom

        # Miniaturas (se dibujan solo cuando se ven, y se guardan)
        self.documento = None                 # el PDF que se está viendo
        self.documento_resultado = None       # el PDF que salió (para verlo al terminar)
        self.miniaturas = {}
        self.dibujadas_en_este_paso = 0

        self.campos = []
        for _ in range(2):
            campo = QLineEdit(self)
            campo.setEchoMode(QLineEdit.Password)
            campo.textChanged.connect(self.update)
            campo.returnPressed.connect(lambda: self.accion_zona("principal"))
            campo.hide()
            self.campos.append(campo)
        self.tema_de_campos = None

        self.fuente = QFont(FUENTE_UI, 9)
        self.fuente_chica = QFont(FUENTE_UI, 8)
        self.fuente_negrita = QFont(FUENTE_UI, 9, QFont.DemiBold)
        self.fuente_etiqueta = fuente("etiqueta", 7, QFont.Bold)
        self.fuente_titulo = fuente("titulo", 12, QFont.Bold)
        self.fuente_grande = QFont(FUENTE_UI, 11)

        self.agregar(archivos)
        self.reloj = QTimer(self)
        self.reloj.setTimerType(Qt.PreciseTimer)          # el reloj normal de Windows va de 15 en 15 ms: daba tirones
        self.reloj.timeout.connect(self.paso_de_animacion)
        self.reloj.start(MS_POR_PASO)
        registro.info("Ventanilla abierta (%s)", self.modo)
        


    # ==================================================
    #  8.1 Archivos
    # ==================================================
    def agregar(self, nuevos):
        if self.trabajando():
            return
        if self.paso in ("listo", "error"):          # empezar de nuevo con los archivos nuevos
            self.archivos = []
            self.paso = "editar"
        for archivo in nuevos:
            if archivo not in self.archivos:
                self.archivos.append(archivo)
        self.ms_curioso = 1200
        self.al_cambiar_archivos()

    def al_cambiar_archivos(self):
        self.modo = modo_de_archivos(self.archivos)
        self.accion = None
        self.limpiar_cambios()
        self.desplazamiento = 0
        self.documento = None
        self.miniaturas = {}
        self.ms_vista = 0
        if self.modo == "un_pdf":
            self.paginas, self.protegido = info_pdf(self.archivos[0])
            self.peso = self.archivos[0].stat().st_size if self.archivos[0].is_file() else 0     # lo borraste con la ventanilla abierta
            if self.protegido:
                self.accion = "contrasena"            # con contraseña solo se puede quitársela
            else:
                self.documento = self.abrir_pdf(self.archivos[0])
            self.orden = list(range(self.paginas))
        self.pedir_vistas_previas()
        self.elegir_vista_inicial()
        registro.info("Ventanilla: %s (%s)", [a.suffix for a in self.archivos], self.modo)

    def elegir_vista_inicial(self):
        """Muchas páginas: modo lectura con la hoja completa (una a la vez, bajando con la rueda).
        Pocas: modo hojas (se ven todas)."""
        que, fuente, cantidad = self.lo_que_se_ve()
        cantidad = cantidad if que == "paginas" else len(fuente)
        # Siempre empieza en "lectura" (como un lector de PDF): la hoja completa, una debajo de otra.
        # "Hojas" (ver todas de un vistazo) sigue a un clic.
        self.vista, self.zooms["lectura"] = "lectura", ZOOM_TODA
        self.zoom_visto = self.zoom_real()
        self.desplazamiento = self.desplazamiento_mostrado = 0.0
        self.desplazamiento_x = self.desplazamiento_x_mostrado = 0.0

    def limpiar_cambios(self):
        """Olvida lo que elegiste (páginas, giros, orden, contraseña). Se usa al cambiar de archivo o al terminar."""
        self.marcadas = {accion: set() for accion in SE_ELIGEN_PAGINAS}
        self.ultima_tocada = None
        self.cada_una = False
        self.angulos = {}
        self.orden = list(range(self.paginas))
        self.arrastre = None
        self.firma_lugar = None
        for campo in self.campos:
            campo.clear()

    def abrir_pdf(self, ruta):
        try:
            from PySide6.QtPdf import QPdfDocument
            documento = QPdfDocument(self)
            documento.load(str(ruta))
            return documento if documento.pageCount() > 0 else None
        except Exception:
            registro.exception("No pude abrir %s para verlo", ruta)
            return None

    def trabajando(self):
        return (self.hilo is not None and self.hilo.isRunning()) or self.empezar_al_terminar_vista

    # ---------- vista previa real de Word, Excel y PowerPoint ----------
    def pedir_vistas_previas(self):
        """Los documentos que todavía no tienen vista previa se convierten en segundo plano."""
        faltan = [a for a in self.archivos if tipo_de_archivo(a) in TIPOS_CON_VISTA and clave_vista(a) not in _VISTAS_PREVIAS]
        if not faltan:
            return
        if self.hilo_vista is not None and self.hilo_vista.isRunning():
            self.vista_pendiente = True                # al terminar el que va, se piden los que falten
            return
        hilo = HiloTrabajo(preparar_vistas, faltan, {a: clave_vista(a) for a in faltan})
        _HILOS_VIVOS.append(hilo)                      # vive aunque cierres la ventanilla (no truena)
        hilo.finished.connect(lambda: _HILOS_VIVOS.remove(hilo) if hilo in _HILOS_VIVOS else None)
        hilo.termino.connect(self.al_terminar_vistas)
        self.hilo_vista = hilo
        hilo.start()
        registro.info("Preparando %d vistas previas", len(faltan))

    def al_terminar_vistas(self, creados, errores):
        self.miniaturas = {c: v for c, v in self.miniaturas.items() if v is not None}
        self.ms_vista = 0
        if self.vista_pendiente:
            self.vista_pendiente = False
            self.pedir_vistas_previas()
        elif self.modo == "convertir" and len(self.archivos) == 1 and self.paso == "editar":
            self.elegir_vista_inicial()                # ya se sabe cuántas páginas tiene el documento
        if self.empezar_al_terminar_vista:             # ya habías dado Convertir: ahora sí
            self.empezar_al_terminar_vista = False
            self.paso = "editar"
            self.empezar()

    def estado_vista(self, ruta):
        """'lista', 'preparando', 'sin' (no se pudo) o None (no le hace falta: imagen o PDF)."""
        if tipo_de_archivo(ruta) not in TIPOS_CON_VISTA:
            return None
        clave = clave_vista(ruta)
        if clave not in _VISTAS_PREVIAS:
            return "preparando"
        return "lista" if _VISTAS_PREVIAS[clave] else "sin"

    def documento_vista(self, ruta):
        """El PDF de la vista previa de un documento (o None si todavía no está)."""
        if self.estado_vista(ruta) != "lista":
            return None
        clave = str(ruta)
        if clave not in self.documentos_vista:
            self.documentos_vista[clave] = self.abrir_pdf(_VISTAS_PREVIAS[clave_vista(ruta)])
        return self.documentos_vista[clave]

    def ya_convertidos(self):
        return {a: _VISTAS_PREVIAS[clave_vista(a)] for a in self.archivos if self.estado_vista(a) == "lista"}

    def unir(self):
        if self.modo == "unir_pdfs":
            return True
        forzado = any(tipo_de_archivo(a) == "pdf" for a in self.archivos)
        return self.modo == "convertir" and len(self.archivos) >= 2 and (self.brooh.config["unir_pdf"] or forzado)

    def carpeta_destino(self):
        """La carpeta que elegiste, o None = la misma carpeta que el archivo."""
        carpeta = self.brooh.config["carpeta_pdf"]
        return Path(carpeta) if carpeta and Path(carpeta).exists() else None

    def nombre_carpeta(self):
        carpeta = self.carpeta_destino() or (self.archivos[0].parent if self.archivos else None)
        return (carpeta.name or str(carpeta)) if carpeta else ""

    def elegidas(self):
        """Las páginas tocadas en la acción actual."""
        return self.marcadas.get(self.accion, set())

    def paginas_giradas(self):
        return {i: a % 360 for i, a in self.angulos.items() if a % 360}

    def orden_cambio(self):
        return self.orden != list(range(self.paginas))
        
    def cambiar_zoom(self, delta):  # delta es cuánto sube o baja
            nuevo = round(max(0.6, min(2.5, self.zoom + delta)), 2)
            if nuevo != self.zoom:
                self.zoom = nuevo
                self.config.setValue("zoom", self.zoom)
                self.update()
        

    # ==================================================
    #  8.2 Miniaturas
    # ==================================================
    def puede_dibujar(self):
        """Dibujar páginas es lento: en cada cuadro dibujamos las que quepan en MS_DIBUJO_POR_PASO (mínimo 1)."""
        self.dibujadas_en_este_paso += 1
        return self.dibujadas_en_este_paso <= 1 or (time.perf_counter() - self.inicio_dibujo) * 1000 < MS_DIBUJO_POR_PASO

    def miniatura_pagina(self, documento, i, lado=0):
        """La página i dibujada con la nitidez que pide su tamaño en pantalla (también con mucho zoom)."""
        necesario = lado * 0.68 * self.devicePixelRatioF()
        calidad = 300
        while calidad < necesario and calidad < CALIDAD_MAXIMA:
            calidad = min(CALIDAD_MAXIMA, calidad * 2)
        clave = (id(documento), i, calidad)
        if clave in self.miniaturas:
            return self.miniaturas[clave]
        if documento is None or i >= documento.pageCount() or not self.puede_dibujar():
            otras = sorted((c[2] for c in self.miniaturas if isinstance(c, tuple) and c[:2] == (id(documento), i)),
                        key=lambda q: abs(q - calidad))
            return self.miniaturas[(id(documento), i, otras[0])] if otras else None   # mientras tanto, la más parecida
        tamano = documento.pagePointSize(i)
        escala = calidad / max(tamano.width(), tamano.height(), 1)
        pagina = documento.render(i, QSize(max(1, int(tamano.width() * escala)), max(1, int(tamano.height() * escala))))
        imagen = QImage(pagina.size(), QImage.Format_RGB32)
        imagen.fill(QColor("white"))
        pintor = QPainter(imagen)
        pintor.drawImage(0, 0, pagina)
        pintor.end()
        if calidad > 900:                              # las grandes pesan: solo guardamos las últimas
            grandes = [c for c in self.miniaturas if isinstance(c, tuple) and c[2] > 900]
            for vieja in grandes[:max(0, len(grandes) - MAXIMO_MINIATURAS_GRANDES + 1)]:
                del self.miniaturas[vieja]
        self.miniaturas[clave] = imagen
        return imagen

    def miniatura_archivo(self, ruta, lado=0):
        """Imagen -> la foto; PDF -> su primera página; Word, Excel, PowerPoint -> la primera página de su vista previa."""
        tipo = "imagen" if ruta.suffix.lower() == ".png" else tipo_de_archivo(ruta)
        if tipo in TIPOS_CON_VISTA:                    # documentos: de su vista previa (si ya está)
            documento = self.documento_vista(ruta)
            return self.miniatura_pagina(documento, 0, lado) if documento is not None else None
        clave = str(ruta)
        if clave in self.miniaturas:
            return self.miniaturas[clave]
        if not self.puede_dibujar():
            return None
        imagen = None
        if tipo == "imagen":
            foto = abrir_imagen(ruta)
            if not foto.isNull():
                imagen = foto.scaled(300, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        elif tipo == "pdf":
            documento = self.abrir_pdf(ruta)
            if documento is not None:
                imagen = self.miniatura_pagina(documento, 0)
                self.miniaturas.pop((id(documento), 0, 300), None)
        self.miniaturas[clave] = imagen
        return imagen

    # ==================================================
    #  8.3 Medidas (todo depende del tamaño: se puede estirar)
    # ==================================================
    def tarjeta(self):
        margen = 0 if self.maximizada else VENTANILLA_SOMBRA
        return QRectF(self.rect()).adjusted(margen, margen, -margen, -margen)

    def forma_tarjeta(self, rect=None, radio=None):
        rect = rect or self.tarjeta()
        radio = (0 if self.maximizada else VENTANILLA_RADIO) if radio is None else radio
        forma = QPainterPath()
        forma.addRoundedRect(rect, radio, radio)
        return forma

    def rect_izquierda(self):
        c = self.tarjeta()
        return QRectF(c.left() + 18, c.top() + ENCABEZADO_ALTO + 12, IZQUIERDA_ANCHO, c.height() - ENCABEZADO_ALTO - 30)

    def rect_vista(self):
        c, izquierda = self.tarjeta(), self.rect_izquierda()
        return QRectF(izquierda.right() + 18, izquierda.top(), c.right() - 18 - izquierda.right() - 18, izquierda.height())

    def botones_ventana(self):
        c = self.tarjeta()
        y = c.top() + 30
        return {"min": QPointF(c.right() - 104, y), "max": QPointF(c.right() - 68, y), "cerrar": QPointF(c.right() - 32, y)}

    def con_resultado_abajo(self):
        """Separar (eligiendo páginas): abajo de la vista se ve el PDF que va a salir."""
        return self.modo == "un_pdf" and self.accion == "dividir" and not self.cada_una and self.paso != "listo"

    def area_paginas(self):
        area = self.rect_vista().adjusted(16, 40, -22, -60)
        if self.con_resultado_abajo():
            area.setBottom(area.bottom() - min(130, area.height() * 0.3))
        return area

    def proporcion(self, fuente, i):
        """Alto / ancho de la hoja i. fuente = un QPdfDocument (páginas) o una lista de rutas (archivos)."""
        if isinstance(fuente, list):
            imagen = self.miniatura_archivo(fuente[i]) if i < len(fuente) else None
            return imagen.height() / max(1, imagen.width()) if imagen is not None else 1.414
        if fuente is None:
            return 1.414
        clave = (id(fuente), i)
        if clave not in self.proporciones:
            tamano = fuente.pagePointSize(i)
            self.proporciones[clave] = tamano.height() / max(1.0, tamano.width()) if tamano.width() > 0 else 1.414
        return self.proporciones[clave]

    def zoom_real(self):
        """El zoom elegido como número ('Hoja completa' = el tamaño en que la primera hoja cabe entera)."""
        zoom = self.zooms[self.vista]
        if zoom != ZOOM_TODA:
            return zoom
        area = self.area_paginas()
        _, fuente, _ = self.lo_que_se_ve()
        alto_hoja = self.proporcion(fuente, 0) * (area.width() - 16)
        return limitar((area.height() - 16) / max(1.0, alto_hoja), 0.1, 1.0)

    def lugares(self, area, cantidad, fuente=None, desplazado=True):
        """[(posición, rectángulo de la hoja)] con la forma real de cada hoja.
        Hojas: cuadrícula; el zoom cambia el tamaño (a 100% miden ANCHO_HOJA_100) y caben las columnas que entren.
        Lectura: una debajo de otra; 100% = del ancho de la vista. Si no cabe, se recorre con la rueda."""
        if cantidad <= 0:
            self.alto_contenido = self.ancho_contenido = 0.0
            return []
        dx = self.desplazamiento_x_mostrado if desplazado else 0.0
        dy = self.desplazamiento_mostrado if desplazado else 0.0
        medidas = []                                    # (ancho, alto, y dentro del contenido)
        if self.vista == "lectura":
            margen = 8
            ancho_util = max(50.0, area.width() - 2 * margen)
            toda = self.zooms["lectura"] == ZOOM_TODA
            meta = self.zoom_real()
            y = margen
            for i in range(cantidad):
                proporcion = self.proporcion(fuente, i)
                ancho = ancho_util * self.zoom_visto
                if toda:                                # cada hoja cabe entera (aunque sean de distinto tamaño)
                    cabe = min(ancho_util, (area.height() - 2 * margen) / proporcion)
                    ancho = cabe * self.zoom_visto / max(meta, 0.01)
                medidas.append((ancho, ancho * proporcion, y))
                y += ancho * proporcion + HUECO_LECTURA
            alto_total = y - HUECO_LECTURA + margen
            ancho_total = max(m[0] for m in medidas) + 2 * margen
            centro_x = area.center().x() if ancho_total <= area.width() else area.left() + ancho_total / 2 - dx
            y0 = area.top() + max(0.0, (area.height() - alto_total) / 2) - dy
            resultado = [(i, QRectF(centro_x - a / 2, y0 + yy, a, h)) for i, (a, h, yy) in enumerate(medidas)]
        else:
            etiqueta = 22
            ancho = ANCHO_HOJA_100 * self.zoom_visto
            columnas = max(1, min(cantidad, int((area.width() + HUECO_HOJAS) // (ancho + HUECO_HOJAS))))
            ancho_total = columnas * ancho + (columnas - 1) * HUECO_HOJAS
            x0 = area.center().x() - ancho_total / 2 if ancho_total <= area.width() else area.left() - dx
            resultado, y = [], 0.0
            for inicio in range(0, cantidad, columnas):
                fila = range(inicio, min(cantidad, inicio + columnas))
                altos = {i: ancho * self.proporcion(fuente, i) for i in fila}
                alto_fila = max(altos.values())
                for columna, i in enumerate(fila):
                    x = x0 + columna * (ancho + HUECO_HOJAS)
                    medidas.append((i, QRectF(x, y + (alto_fila - altos[i]) / 2, ancho, altos[i])))
                y += alto_fila + etiqueta + HUECO_HOJAS
            alto_total = y - HUECO_HOJAS
            y0 = area.top() + max(0.0, (area.height() - alto_total) / 2) - dy
            resultado = [(i, rect.translated(0, y0)) for i, rect in medidas]
        self.alto_contenido, self.ancho_contenido = alto_total, ancho_total
        return resultado

    def muestra_zoom(self):
        """La barrita de zoom sale cuando la vista enseña páginas o archivos."""
        return (self.crece >= 1 and not self.cerrando and self.modo != "vacio"
                and not (self.modo == "un_pdf" and self.accion == "contrasena" and self.paso != "listo"))

    def rect_barra_zoom(self):
        vista = self.rect_vista()
        return QRectF(vista.right() - 12 - 240, vista.top() + 8, 240, 28)

    def zonas_zoom(self):
        barra = self.rect_barra_zoom()
        x, y, h = barra.left(), barra.top(), barra.height()
        return {"vista_hojas": QRectF(x + 6, y, 28, h), "vista_lectura": QRectF(x + 36, y, 28, h),
                "zoom_menos": QRectF(x + 72, y, 28, h), "zoom_menu": QRectF(x + 102, y, 104, h),
                "zoom_mas": QRectF(barra.right() - 32, y, 28, h)}

    def rect_menu_zoom(self):
        boton = self.zonas_zoom()["zoom_menu"]
        return QRectF(boton.left() - 20, boton.bottom() + 6, 150, len(OPCIONES_ZOOM) * 27 + 10)

    def zonas_menu_zoom(self):
        menu = self.rect_menu_zoom()
        return {f"zoom_op_{clave}": QRectF(menu.left() + 5, menu.top() + 5 + k * 27, menu.width() - 10, 26)
                for k, (clave, _) in enumerate(OPCIONES_ZOOM)}

    def texto_zoom(self):
        zoom = self.zooms[self.vista]
        if zoom == ZOOM_TODA:
            return "Completa"
        return f"{round(self.zoom_visto * 100)}%"

    def opcion_zoom_actual(self):
        zoom = self.zooms[self.vista]
        if zoom == ZOOM_TODA:
            return "toda"
        return "ancho" if self.vista == "lectura" and zoom == 1.0 else str(zoom)

    def zoom_siguiente(self, direccion, desde=None):
        """El paso de ZOOM_PASOS que sigue (direccion = 1 acercar, -1 alejar)."""
        actual = self.zoom_real() if desde is None else desde
        if direccion > 0:
            return next((p for p in ZOOM_PASOS if p > actual + 0.01), ZOOM_PASOS[-1])
        return next((p for p in reversed(ZOOM_PASOS) if p < actual - 0.01), ZOOM_PASOS[0])

    def cambiar_zoom(self, nuevo, ancla=None, vista=None):
        """Cambia el zoom (y la vista, si se pide) y lo recuerda. Lo que está bajo 'ancla' (el mouse) se queda quieto."""
        vista = vista or self.vista
        if nuevo == self.zooms[vista] and vista == self.vista:
            return
        area = self.area_paginas()
        punto = ancla if ancla is not None and area.contains(ancla) else QPointF(area.center().x(), area.top() + 40)
        que, fuente, cantidad = self.lo_que_se_ve()
        cantidad = cantidad if que == "paginas" else len(fuente)
        lugares = self.lugares(area, cantidad, fuente)
        if lugares:                                    # la hoja que está bajo el punto (o la más cercana)
            i, rect = min(lugares, key=lambda lugar: 0 if lugar[1].contains(punto) else (lugar[1].center() - punto).manhattanLength())
            fx = limitar((punto.x() - rect.left()) / max(1.0, rect.width()), 0, 1)
            fy = limitar((punto.y() - rect.top()) / max(1.0, rect.height()), 0, 1)
            if vista != self.vista:                    # cambio de vista: esa hoja queda arriba, completa
                fx, fy, punto = 0.5, 0.0, QPointF(area.center().x(), area.top() + 10)
            self.ancla_zoom = (i, fx, fy, punto)
        if vista != self.vista:
            self.vista = vista
            self.ajustes.setValue("vista", vista)
            self.zoom_visto = nuevo or self.zoom_visto
            self.ms_vista = 0
        self.zooms[vista] = nuevo
        self.ajustes.setValue(f"zoom_{vista}", nuevo)

    def seguir_ancla(self):
        """Mientras el zoom se anima, mueve la vista para que la hoja bajo el mouse no se escape."""
        i, fx, fy, punto = self.ancla_zoom
        que, fuente, cantidad = self.lo_que_se_ve()
        cantidad = cantidad if que == "paginas" else len(fuente)
        area = self.area_paginas()
        lugares = self.lugares(area, cantidad, fuente, desplazado=False)
        if i >= len(lugares):
            self.ancla_zoom = None
            return
        rect = lugares[i][1]
        self.desplazamiento = self.desplazamiento_mostrado = rect.top() + fy * rect.height() - punto.y()
        if self.ancho_contenido > area.width():
            self.desplazamiento_x = self.desplazamiento_x_mostrado = rect.left() + fx * rect.width() - punto.x()
        self.limitar_desplazamiento()
        self.desplazamiento_mostrado, self.desplazamiento_x_mostrado = self.desplazamiento, self.desplazamiento_x

    def limitar_desplazamiento(self):
        area = self.area_paginas()
        self.desplazamiento = limitar(self.desplazamiento, 0, max(0.0, self.alto_contenido - area.height()))
        self.desplazamiento_x = limitar(self.desplazamiento_x, 0, max(0.0, self.ancho_contenido - area.width()))

    def pintar_barra_zoom(self, pintor):
        """Barrita flotante: ▦ hojas · ▯ lectura | − · 100% ▾ · +   (el % abre el menú de tamaños)."""
        if not self.muestra_zoom():
            return
        barra = self.rect_barra_zoom()
        pintor.save()
        pintor.setPen(QPen(COLOR_LINEA, 1))
        pintor.setBrush(con_transparencia(COLOR_VENTANILLA_FONDO, 230))
        pintor.drawRoundedRect(barra, barra.height() / 2, barra.height() / 2)
        pintor.drawLine(QPointF(barra.left() + 68, barra.top() + 7), QPointF(barra.left() + 68, barra.bottom() - 7))
        zonas = self.zonas_zoom()
        for zona, rect in zonas.items():
            encima = self.zona_bajo_mouse == zona or (zona == "zoom_menu" and self.menu_zoom)
            activa = zona == f"vista_{self.vista}"
            limite = (zona == "zoom_menos" and self.zoom_real() <= ZOOM_PASOS[0] + 0.01) or \
                     (zona == "zoom_mas" and self.zoom_real() >= ZOOM_PASOS[-1] - 0.01)
            if (encima or activa) and not limite:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(con_transparencia(COLOR_LUZ, 60) if activa else COLOR_BOTON_ENCIMA)
                pintor.drawRoundedRect(rect.adjusted(2, 3, -2, -3), 9, 9)
            color = COLOR_TEXTO_GRIS if limite else (COLOR_LUZ if activa else (COLOR_TEXTO if encima else COLOR_TEXTO_SUAVE))
            lapiz = QPen(color, 1.5)
            lapiz.setCapStyle(Qt.RoundCap)
            lapiz.setJoinStyle(Qt.RoundJoin)
            pintor.setPen(lapiz)
            pintor.setBrush(Qt.NoBrush)
            c = rect.center()
            if zona == "vista_hojas":                   # cuadrícula de 4
                for dx in (-3.2, 3.2):
                    for dy in (-3.2, 3.2):
                        pintor.drawRoundedRect(QRectF(c.x() + dx - 2.4, c.y() + dy - 2.4, 4.8, 4.8), 1, 1)
            elif zona == "vista_lectura":               # una hoja con renglones
                pintor.drawRoundedRect(QRectF(c.x() - 4.5, c.y() - 6, 9, 12), 1.5, 1.5)
                for dy in (-2.5, 0.5, 3.5):
                    pintor.drawLine(QPointF(c.x() - 2.2, c.y() + dy), QPointF(c.x() + 2.2, c.y() + dy))
            elif zona == "zoom_menu":
                pintor.setFont(self.fuente_negrita)
                pintor.setPen(COLOR_LUZ if encima else COLOR_TEXTO)
                pintor.drawText(rect.adjusted(0, 0, -14, 0), Qt.AlignCenter, self.texto_zoom())
                pintor.setPen(lapiz)
                flecha = QPointF(rect.right() - 14, c.y())
                pintor.drawPolyline([flecha + QPointF(-3, -1.5), flecha + QPointF(0, 1.5), flecha + QPointF(3, -1.5)])
            else:
                pintor.drawLine(c + QPointF(-4.5, 0), c + QPointF(4.5, 0))
                if zona == "zoom_mas":
                    pintor.drawLine(c + QPointF(0, -4.5), c + QPointF(0, 4.5))
        pintor.restore()

    def pintar_menu_zoom(self, pintor):
        """El menú del % (se dibuja encima de todo)."""
        if not (self.menu_zoom and self.muestra_zoom()):
            return
        menu = self.rect_menu_zoom()
        pintor.save()
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 70))
        pintor.drawRoundedRect(menu.translated(0, 4), 12, 12)
        pintor.setPen(QPen(COLOR_LINEA, 1))
        pintor.setBrush(COLOR_VENTANILLA_FONDO)
        pintor.drawRoundedRect(menu, 12, 12)
        actual = self.opcion_zoom_actual()
        for (clave, texto), (zona, rect) in zip(OPCIONES_ZOOM, self.zonas_menu_zoom().items()):
            elegida, encima = clave == actual, self.zona_bajo_mouse == zona
            if elegida or encima:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(con_transparencia(COLOR_LUZ, 60) if elegida else COLOR_BOTON_ENCIMA)
                pintor.drawRoundedRect(rect, 8, 8)
            pintor.setFont(self.fuente_negrita if elegida else self.fuente)
            pintor.setPen(COLOR_LUZ if elegida else COLOR_TEXTO)
            pintor.drawText(rect.adjusted(12, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, texto)
            if clave == "ancho":                        # separador después de las dos opciones de "ajustar"
                pintor.setPen(QPen(COLOR_LINEA, 1))
                pintor.drawLine(QPointF(rect.left() + 6, rect.bottom() + 0.5), QPointF(rect.right() - 6, rect.bottom() + 0.5))
        pintor.restore()

    def lo_que_se_ve(self):
        """Qué muestra la vista: ('paginas', documento, cantidad) o ('archivos', [rutas], None)."""
        if self.paso == "listo" and self.creados:
            if len(self.creados) == 1 and self.documento_resultado is not None:
                return "paginas", self.documento_resultado, self.documento_resultado.pageCount()
            return "archivos", self.creados, None
        if self.modo == "un_pdf":
            return "paginas", self.documento, max(1, self.paginas)
        if self.modo == "convertir" and len(self.archivos) == 1:     # un solo documento: todas sus páginas de verdad
            documento = self.documento_vista(self.archivos[0])
            if documento is not None:
                return "paginas", documento, documento.pageCount()
        return "archivos", self.archivos, None

    def orden_en_vista(self):
        """Ordenar: el orden que se ve ahora (si vas arrastrando una página, ya se ve en su nuevo lugar)."""
        orden = list(self.orden)
        if self.arrastre and self.arrastre["empezo"]:
            orden.remove(self.arrastre["pagina"])
            orden.insert(self.arrastre["hacia"], self.arrastre["pagina"])
        return orden

    def paginas_en_vista(self):
        """[(página, rectángulo)] de lo que se ve, ya en el orden correcto."""
        que, fuente, cantidad = self.lo_que_se_ve()
        if que != "paginas":
            return []
        lugares = self.lugares(self.area_paginas(), cantidad, fuente)
        if self.modo == "un_pdf" and self.accion == "ordenar" and self.paso != "listo":
            orden = self.orden_en_vista()
            return [(orden[i], rect) for i, rect in lugares if i < len(orden)]
        return lugares

    # ==================================================
    #  8.4 La columna izquierda (opciones)
    # ==================================================
    def elementos(self):
        """Todo lo de la izquierda como lista (tipo, zona, rect, datos): sirve para dibujar Y para los clics."""
        izquierda = self.rect_izquierda()
        x, w, y = izquierda.left(), izquierda.width(), izquierda.top()
        editar = self.paso != "trabajando"
        lista = []

        def poner(tipo, zona, rect, **datos):
            lista.append((tipo, zona if editar else None, rect, datos))

        if self.modo == "vacio":
            poner("grande", None, QRectF(x, y + 30, w, 80), texto="Suelta aquí tus archivos")
            poner("pista", None, QRectF(x, y + 112, w, 40), texto="Word, PowerPoint, Excel, imágenes o PDF")
        elif self.modo == "un_pdf":
            poner("etiqueta", None, QRectF(x + 4, y, w, 14), texto="¿QUÉ QUIERES HACER?")
            y += 20
            for clave, icono, nombre, descripcion in ACCIONES_VENTANILLA:
                bloqueada = self.protegido and clave != "contrasena"
                activa = clave == self.accion
                if clave == "contrasena":
                    nombre = "Quitar contraseña" if self.protegido else "Poner contraseña"
                alto = 50 if activa else 34
                poner("accion", None if bloqueada else f"acc_{clave}", QRectF(x, y, w, alto),
                      icono=icono, nombre=nombre, descripcion=descripcion, activa=activa, bloqueada=bloqueada)
                y += alto + 2
                if activa and self.paso != "listo":     # al terminar se esconden (tocar la acción los vuelve a abrir)
                    y = self.controles(poner, x, y + 6, w) + 4
            if self.protegido:
                poner("pista", None, QRectF(x + 4, y + 4, w, 34), texto="Tiene contraseña:\nquítasela primero")
        else:
            unir = self.unir()
            poner("etiqueta", None, QRectF(x + 4, y, w, 14),
                  texto=f"ARCHIVOS  {len(self.archivos)}" + ("  ·  EN ESTE ORDEN" if unir and len(self.archivos) > 1 else ""))
            y += 22
            con_interruptor = self.modo == "convertir" and len(self.archivos) >= 2
            espacio = izquierda.bottom() - 120 - (50 if con_interruptor else 0) - (34 if editar else 0) - y
            caben = max(1, int(espacio // 40))
            mostrar = self.archivos if len(self.archivos) <= caben else self.archivos[:caben - 1]
            flechas = editar and self.paso == "editar" and unir and len(self.archivos) > 1
            for i, ruta in enumerate(mostrar):
                poner("archivo", None, QRectF(x, y, w, 36), indice=i, ruta=ruta, numero=unir and len(self.archivos) > 1,
                      espacio_derecha=78 if flechas else 30)
                if flechas:
                    if i > 0:
                        poner("flecha", f"subir_{i}", QRectF(x + w - 78, y + 6, 24, 24), icono="arriba")
                    if i < len(self.archivos) - 1:
                        poner("flecha", f"bajar_{i}", QRectF(x + w - 54, y + 6, 24, 24), icono="abajo")
                if editar and self.paso == "editar":
                    poner("quitar", f"quitar_{i}", QRectF(x + w - 28, y + 6, 24, 24))
                y += 40
            if len(mostrar) < len(self.archivos):
                poner("pista", None, QRectF(x + 14, y, w, 18), texto=f"y {len(self.archivos) - len(mostrar)} más")
                y += 24
            if editar:
                poner("enlace", "agregar", QRectF(x + 12, y, 120, 26), texto="+ Agregar más")
                y += 34
            if con_interruptor:
                poner("linea", None, QRectF(x + 8, y, w - 16, 1))
                forzado = any(tipo_de_archivo(a) == "pdf" for a in self.archivos)
                poner("interruptor", None if forzado else "unir", QRectF(x, y + 8, w, 36), texto="Unir en un solo PDF",
                      encendido=self.unir(), detalle="Hay PDF: se unen todos" if forzado else "")

        # --- Abajo: carpeta y botones ---
        abajo = izquierda.bottom()
        boton = QRectF(x, abajo - 38, w, 38)
        if self.modo == "vacio":
            poner("boton", "agregar", boton, texto="Elegir archivos", principal=True, habilitado=True)
            return lista
        if self.paso == "listo":
            poner("estado", None, QRectF(x, abajo - 118, w, 40), bien=True, titulo="¡Listo! Lo guardé", detalle=self.mensaje)
            un_pdf_nuevo = len(self.creados) == 1 and self.creados[0].suffix.lower() == ".pdf"
            if un_pdf_nuevo:
                poner("enlace", "seguir", QRectF(x + 4, abajo - 70, 150, 22), texto="Seguir con este PDF →")
            poner("enlace", "otro", QRectF(x + w - 92, abajo - 70, 92, 22), texto="Otro archivo", derecha=True)
            mitad = (w - 8) / 2
            poner("boton", "abrir_carpeta", QRectF(x, abajo - 38, mitad, 38), texto="Abrir carpeta", principal=False, habilitado=True)
            poner("boton", "abrir_archivo", QRectF(x + mitad + 8, abajo - 38, mitad, 38),
                  texto="Abrir PDF" if un_pdf_nuevo else "Ver archivos", principal=True, habilitado=True)
            return lista
        if self.paso == "error":
            poner("estado", None, QRectF(x, abajo - 118, w, 40), bien=False, titulo="No se pudo", detalle=self.mensaje)
        poner("carpeta", None, QRectF(x, abajo - 66, w, 20), texto=f"Guardar en: {self.nombre_carpeta()}")
        if self.carpeta_destino():
            poner("enlace", "carpeta_original", QRectF(x + w - 20, abajo - 68, 20, 22), texto="↺")
        poner("enlace", "carpeta", QRectF(x + w - (78 if self.carpeta_destino() else 56), abajo - 68, 56, 22), texto="Cambiar")
        if self.paso == "trabajando":
            total = max(1, len(self.en_trabajo))
            actual = min(total, int(self.avance_visual) + 1)
            lista.append(("boton", None, boton, dict(texto=f"{self.texto_trabajo} {actual} de {total}", principal=True,
                                                    habilitado=True, progreso=self.avance_visual / total)))
        else:
            texto = "Reintentar" if self.paso == "error" else self.texto_boton()
            poner("boton", "principal", boton, texto=texto, principal=True, habilitado=self.se_puede_empezar())
        return lista

    def enlaces_seleccion(self, poner, x, y, w, todas=True):
        """'Todas · Ninguna' para elegir páginas rápido, y la ayuda de Shift+clic."""
        if todas:
            poner("enlace", "todas", QRectF(x + 14, y, 50, 20), texto="Todas")
        poner("enlace", "ninguna", QRectF(x + (70 if todas else 14), y, 64, 20), texto="Ninguna")
        poner("pista", None, QRectF(x + w - 128, y + 3, 128, 18), texto="Shift+clic: varias", color=COLOR_TEXTO_GRIS)
        return y + 24

    def controles(self, poner, x, y, w):
        """Los controles de la acción elegida (se despliegan debajo de ella)."""
        elegidas = self.elegidas()
        if self.accion == "rotar":
            ancho = (w - 24 - 12) / 3
            for k, (zona, texto) in enumerate((("izquierda", "⟲ Izquierda"), ("derecha", "⟳ Derecha"), ("medio", "180°"))):
                poner("pildora", zona, QRectF(x + 12 + k * (ancho + 6), y, ancho, 30), texto=texto, activo=False)
            y += 36
            if elegidas:
                poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto=f"Giras solo: {texto_de_paginas(elegidas)}", color=COLOR_LUZ)
            else:
                poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto="Se giran todas o las que toques →")
            y = self.enlaces_seleccion(poner, x, y + 20, w)
            if self.paginas_giradas():
                poner("enlace", "restablecer", QRectF(x + 14, y, 120, 20), texto="↺ Restablecer")
                y += 22
            return y
        if self.accion == "firma":
            return self.controles_firma(poner, x, y, w)
        if self.accion == "dividir":
            ancho = (w - 24 - 6) / 2
            poner("pildora", "elegir", QRectF(x + 12, y, ancho, 30), texto="Elegir páginas", activo=not self.cada_una)
            poner("pildora", "cada_una", QRectF(x + 18 + ancho, y, ancho, 30), texto="Todas separadas", activo=self.cada_una)
            y += 36
            if self.cada_una:
                poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto=f"Un PDF por página: {self.paginas} en total")
                return y + 22
            texto = f"{len(elegidas)} elegidas · {texto_de_paginas(elegidas)}" if elegidas else "Toca las páginas que quieres →"
            poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto=texto, color=COLOR_LUZ if elegidas else None)
            return self.enlaces_seleccion(poner, x, y + 20, w)
        if self.accion == "quitar":
            if elegidas:
                quedan = self.paginas - len(elegidas)
                texto = f"Se quitan: {texto_de_paginas(elegidas)} · quedan {quedan}"
                poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto=texto, color=COLOR_ROJO)
            else:
                poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto="Toca las páginas que quieres quitar →")
            poner("pista", None, QRectF(x + 14, y + 18, w - 14, 18), texto="Tu PDF original no se toca", color=COLOR_TEXTO_GRIS)
            return self.enlaces_seleccion(poner, x, y + 40, w, todas=False)
        if self.accion == "ordenar":
            poner("pildora", "invertir", QRectF(x + 12, y, 130, 30), texto="⇅ Invertir orden", activo=False)
            if self.orden_cambio():
                poner("enlace", "restablecer", QRectF(x + 152, y + 5, 110, 20), texto="↺ Restablecer")
            poner("pista", None, QRectF(x + 14, y + 38, w - 14, 18), texto="Arrastra las páginas a su nuevo lugar →")
            return y + 60
        if self.accion == "ligero":
            ancho = (w - 24 - 12) / 3
            for k, nivel in enumerate(NIVELES_TEXTO):
                poner("pildora", f"nivel_{nivel}", QRectF(x + 12 + k * (ancho + 6), y, ancho, 30),
                      texto=NIVELES_TEXTO[nivel][0], activo=self.nivel == nivel)
            poner("pista", None, QRectF(x + 14, y + 36, w - 14, 18), texto=NIVELES_TEXTO[self.nivel][1])
            poner("pista", None, QRectF(x + 14, y + 54, w - 14, 18), texto=f"Ahora pesa {tamano_legible(self.peso)}",
                  color=COLOR_TEXTO_GRIS)
            return y + 76
        if self.accion == "imagenes":
            poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto="Se guardan en una carpeta nueva")
            return y + 24
        if self.accion == "contrasena":
            titulos = ["Contraseña actual"] if self.protegido else ["Nueva contraseña", "Repítela"]
            for i, titulo in enumerate(titulos):
                poner("titulo_campo", None, QRectF(x + 14, y, w, 16), texto=titulo)
                poner("campo", None, QRectF(x + 12, y + 18, w - 24 - 38, 34), indice=i)
                if i == 0:
                    poner("ver_clave", "ver_clave", QRectF(x + w - 46, y + 20, 32, 30))
                y += 60
            aviso, color = self.aviso_contrasena()
            if aviso:
                poner("pista", None, QRectF(x + 14, y - 2, w - 14, 18), texto=aviso, color=color)
            elif not self.protegido:
                poner("pista", None, QRectF(x + 14, y - 2, w - 14, 18), texto="Si la olvidas, no se abre",
                      color=COLOR_TEXTO_GRIS)
            return y + 20
        return y

    def controles_firma(self, poner, x, y, w):
        ancho = (w - 24 - 12) / 3
        for k, (modo, texto) in enumerate(MODOS_FIRMA):
            poner("pildora", f"firma_modo_{modo}", QRectF(x + 12 + k * (ancho + 6), y, ancho, 30), texto=texto,
                  activo=self.firma_modo == modo)
        y += 38
        cuadro = QRectF(x + 12, y, w - 24, 84)
        if self.firma_modo == "dibujar":
            poner("firma_pad", "firma_pad", cuadro)
        elif self.firma_modo == "escribir":
            poner("campo_firma", None, QRectF(cuadro.left(), cuadro.top(), cuadro.width(), 32))
            poner("firma_vista", None, QRectF(cuadro.left(), cuadro.top() + 38, cuadro.width(), 46))
        else:
            mitad = (cuadro.width() - 6) / 2
            poner("pildora", "firma_pegar", QRectF(cuadro.left(), cuadro.top(), mitad, 28), texto=f"Pegar  {TECLA} + V", activo=False)
            poner("pildora", "firma_archivo", QRectF(cuadro.left() + mitad + 6, cuadro.top(), mitad, 28), texto="Elegir imagen", activo=False)
            poner("firma_vista", None, QRectF(cuadro.left(), cuadro.top() + 34, cuadro.width(), 50))
        y = cuadro.bottom() + 8
        if self.firma_modo != "imagen":
            for k, nombre in enumerate(COLORES_FIRMA):
                poner("color_firma", f"firma_color_{nombre}", QRectF(x + 14 + k * 26, y, 22, 22), color=nombre)
        if self.firma_imagen() is not None:
            poner("enlace", "firma_borrar", QRectF(x + w - 70, y, 58, 22), texto="Borrar", derecha=True)
        y += 28
        if self.firma_imagen() is None:
            pista = {"dibujar": "Firma en el cuadro blanco", "escribir": "Escribe tu nombre arriba",
                     "imagen": "Copia una foto de tu firma y pégala"}[self.firma_modo]
        elif self.firma_lugar is None:
            pista = "Ahora toca la página donde va →"
        else:
            pista = "Arrástrala · la esquina la agranda"
        poner("pista", None, QRectF(x + 14, y, w - 14, 18), texto=pista,
              color=COLOR_LUZ if self.firma_imagen() is not None else None)
        return y + 24

    def firma_imagen(self):
        """La firma lista para ponerla (QImage con fondo transparente) o None si todavía no hay."""
        color = QColor(*COLORES_FIRMA[self.firma_color])
        clave = (self.firma_modo, self.firma_color, len(self.firma_trazos), sum(len(t) for t in self.firma_trazos),
                 self.campo_firma.text(), id(self.firma_pegada))
        if self.cache_firma[0] == clave:
            return self.cache_firma[1]
        imagen = None
        if self.firma_modo == "dibujar" and any(len(t) > 1 for t in self.firma_trazos):
            lienzo_w, lienzo_h, grosor = 900, 300, 9
            puntos = [p for trazo in self.firma_trazos for p in trazo]
            izquierda = max(0, min(p.x() for p in puntos) * lienzo_w - grosor)
            arriba = max(0, min(p.y() for p in puntos) * lienzo_h - grosor)
            derecha = min(lienzo_w, max(p.x() for p in puntos) * lienzo_w + grosor)
            abajo = min(lienzo_h, max(p.y() for p in puntos) * lienzo_h + grosor)
            imagen = QImage(int(derecha - izquierda) + 1, int(abajo - arriba) + 1, QImage.Format_ARGB32)
            imagen.fill(Qt.transparent)
            pintor = QPainter(imagen)
            pintor.setRenderHint(QPainter.Antialiasing)
            lapiz = QPen(color, grosor)
            lapiz.setCapStyle(Qt.RoundCap)
            lapiz.setJoinStyle(Qt.RoundJoin)
            pintor.setPen(lapiz)
            for trazo in self.firma_trazos:
                if len(trazo) > 1:
                    camino = QPainterPath(QPointF(trazo[0].x() * lienzo_w - izquierda, trazo[0].y() * lienzo_h - arriba))
                    for p in trazo[1:]:
                        camino.lineTo(QPointF(p.x() * lienzo_w - izquierda, p.y() * lienzo_h - arriba))
                    pintor.drawPath(camino)
            pintor.end()
        elif self.firma_modo == "escribir" and self.campo_firma.text().strip():
            letra = QFont("Segoe Script", 64)
            letra.setStyleHint(QFont.Cursive)
            letra.setItalic(True)
            medidas = QFontMetricsF(letra)
            texto = self.campo_firma.text().strip()
            imagen = QImage(int(medidas.horizontalAdvance(texto) + 40), int(medidas.height() + 20), QImage.Format_ARGB32)
            imagen.fill(Qt.transparent)
            pintor = QPainter(imagen)
            pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
            pintor.setFont(letra)
            pintor.setPen(color)
            pintor.drawText(QRectF(0, 0, imagen.width(), imagen.height()), Qt.AlignCenter, texto)
            pintor.end()
        elif self.firma_modo == "imagen":
            imagen = self.firma_pegada
        self.cache_firma = (clave, imagen)
        return imagen

    def usar_imagen_de_firma(self, imagen):
        limpia = quitar_fondo_blanco(imagen) if imagen is not None and not imagen.isNull() else None
        if limpia is None:
            self.aviso, self.ms_aviso = "No vi una firma en esa imagen", 2500
            return
        self.firma_modo, self.firma_pegada = "imagen", limpia
        self.volver_a_editar()

    def pegar_firma(self):
        imagen = QGuiApplication.clipboard().image()
        if imagen.isNull():
            self.aviso, self.ms_aviso = "Primero copia la foto de tu firma", 2500
            return
        self.usar_imagen_de_firma(imagen)

    def elegir_imagen_de_firma(self):
        ruta, _ = QFileDialog.getOpenFileName(self, "Elige la imagen de tu firma", str(Path.home()),
                                              "Imágenes (*.png *.jpg *.jpeg *.bmp *.webp)")
        if ruta:
            self.usar_imagen_de_firma(abrir_imagen(ruta))

    def colocar_firma(self, pagina, punto):
        """Pone la firma en la página tocada, centrada donde hiciste clic."""
        imagen = self.firma_imagen()
        rect = next((r for p, r in self.paginas_en_vista() if p == pagina), None)
        if imagen is None or rect is None:
            self.aviso, self.ms_aviso = "Primero haz tu firma", 2000
            return
        ancho = 0.3
        alto = ancho * rect.width() * imagen.height() / max(1, imagen.width()) / rect.height()
        cx = (punto.x() - rect.left()) / rect.width()
        cy = (punto.y() - rect.top()) / rect.height()
        self.firma_lugar = (pagina, QRectF(limitar(cx - ancho / 2, 0, 1 - ancho), limitar(cy - alto / 2, 0, 1 - alto), ancho, alto))

    def lugar_firma(self):
        """(página, QRectF de 0 a 1) con la altura que pide la forma de la firma (así nunca se deforma)."""
        imagen = self.firma_imagen()
        if self.firma_lugar is None or imagen is None:
            return None
        pagina, lugar = self.firma_lugar
        proporcion = self.proporcion(self.documento, pagina) if self.documento is not None else 1.414
        alto = min(1.0, lugar.width() * imagen.height() / max(1, imagen.width()) / proporcion)
        return pagina, QRectF(lugar.left(), limitar(lugar.top(), 0, 1 - alto), lugar.width(), alto)

    def rect_firma_en_vista(self):
        """Dónde se ve la firma ahora (en la ventana), o None."""
        if self.lugar_firma() is None:
            return None
        pagina, lugar = self.lugar_firma()
        rect = next((r for p, r in self.paginas_en_vista() if p == pagina), None)
        if rect is None:
            return None
        return QRectF(rect.left() + lugar.left() * rect.width(), rect.top() + lugar.top() * rect.height(),
                      lugar.width() * rect.width(), lugar.height() * rect.height())

    def aviso_contrasena(self):
        if self.protegido or not self.campos[0].text():
            return "", None
        clave, repetida = self.campos[0].text(), self.campos[1].text()
        if len(clave) < 4:
            return "Muy corta: usa 4 caracteres o más", COLOR_ROJO
        if repetida and repetida != clave:
            return "No son iguales", COLOR_ROJO
        if len(clave) < 8:
            return f"Aceptable · {len(clave)} caracteres", COLOR_TEXTO_SUAVE
        return f"✓ Segura · {len(clave)} caracteres", COLOR_VERDE

    def texto_boton(self):
        n = len(self.archivos)
        if self.modo == "unir_pdfs":
            return f"Unir {n} PDF"
        if self.modo == "convertir":
            return f"Convertir y unir {n}" if self.unir() else f"Convertir {n} archivo{'s' if n != 1 else ''}"
        k = len(self.elegidas())
        if self.accion == "rotar":
            girados = len(self.paginas_giradas())
            return f"Guardar {girados} girada{'s' if girados != 1 else ''}" if girados else "Guardar PDF"
        if self.accion == "dividir":
            if self.cada_una:
                return f"Separar en {self.paginas} PDF"
            return f"Sacar {k} página{'s' if k != 1 else ''}" if k else "Sacar páginas"
        if self.accion == "quitar":
            return f"Quitar {k} página{'s' if k != 1 else ''}" if k else "Quitar páginas"
        if self.accion == "firma":
            if self.firma_imagen() is None:
                return "Haz tu firma"
            return "Firmar PDF" if self.firma_lugar else "Toca dónde va"
        if self.accion == "ordenar":
            return "Guardar nuevo orden"
        if self.accion == "ligero":
            return "Hacer más ligero"
        if self.accion == "imagenes":
            return "Crear imágenes"
        if self.accion == "contrasena":
            return "Quitar contraseña" if self.protegido else "Proteger PDF"
        return "Elige qué hacer"

    def se_puede_empezar(self):
        if self.modo != "un_pdf":
            return bool(self.archivos)
        k = len(self.elegidas())
        if self.accion == "rotar":
            return bool(self.paginas_giradas())
        if self.accion == "dividir":
            return self.cada_una or k > 0
        if self.accion == "quitar":
            return 0 < k < self.paginas                 # no se pueden quitar todas
        if self.accion == "ordenar":
            return self.orden_cambio()
        if self.accion == "firma":
            return self.firma_imagen() is not None and self.firma_lugar is not None
        if self.accion in ("ligero", "imagenes"):
            return True
        if self.accion == "contrasena":
            if not self.campos[0].text():
                return False
            return self.protegido or (len(self.campos[0].text()) >= 4 and self.campos[0].text() == self.campos[1].text())
        return False

    # ==================================================
    #  8.5 Zonas, nombres y clics
    # ==================================================
    def zonas(self):
        zonas = {nombre: QRectF(centro.x() - 15, centro.y() - 15, 30, 30) for nombre, centro in self.botones_ventana().items()}
        if self.crece < 1 or self.cerrando:
            return zonas
        for _, zona, rect, _ in self.elementos():
            if zona:
                zonas[zona] = rect
        firma = self.rect_firma_en_vista() if self.accion == "firma" and self.paso == "editar" else None
        if firma is not None:                          # la firma va antes que la página (para poder moverla)
            zonas["firma_esquina"] = QRectF(firma.right() - 9, firma.bottom() - 9, 18, 18)
            zonas["firma_objeto"] = firma
        se_tocan = self.accion in SE_ELIGEN_PAGINAS + ("ordenar", "firma") and not (self.accion == "dividir" and self.cada_una)
        if self.modo == "un_pdf" and self.paso != "trabajando" and se_tocan and not (self.paso == "listo" and self.creados):
            area = self.area_paginas()
            for pagina, rect in self.paginas_en_vista():
                caja = rect.adjusted(-4, -4, 4, 4)
                if area.intersects(caja):
                    zonas[f"pagina_{pagina}"] = caja
        if self.modo == "vacio":
            zonas["agregar_vista"] = self.rect_vista()
        if self.muestra_zoom():
            zonas.update(self.zonas_zoom())
            if self.menu_zoom:                          # el menú abierto va primero; clic afuera lo cierra
                zonas = {**self.zonas_menu_zoom(), **zonas, "zoom_fuera": self.tarjeta()}
        return zonas

    def zona_en(self, punto):
        for zona, rect in self.zonas().items():
            if rect.contains(QPointF(punto)):
                return zona
        return None

    def nombre_de_zona(self, zona):
        """El nombre que aparece al dejar el mouse encima (para que todo se entienda)."""
        nombres = {"min": "Minimizar", "max": "Restaurar" if self.maximizada else "Maximizar", "cerrar": "Cerrar",
                    "carpeta_original": "Volver a la carpeta del archivo", "carpeta": "Elegir otra carpeta",
                    "ver_clave": "Ocultar la contraseña" if self.ver_clave else "Mostrar la contraseña",                    
                    "zoom_menos": f"Alejar con {TECLA} + rueda", "zoom_mas": f"Acercar con {TECLA} + rueda",
                    "vista_hojas": "Ver todas las hojas", "vista_lectura": "Vista para leer",
                    "zoom_menu": "Elegir tamaño", "firma_esquina": "Cambiar el tamaño",
                    "firma_objeto": "Arrastra para moverla", "firma_color_negro": "Tinta negra", "firma_color_azul": "Tinta azul"}
        if zona in nombres:
            return nombres[zona]
        if zona.startswith("acc_") and zona != f"acc_{self.accion}":
            return next((d for c, _, _, d in ACCIONES_VENTANILLA if c == zona[4:]), None)
        for inicio, texto in (("quitar_", "Quitar de la lista"), ("subir_", "Subir"), ("bajar_", "Bajar")):
            if zona.startswith(inicio):
                return texto
        return None

    def accion_zona(self, zona):
        registro.debug("Ventanilla, clic en: %s", zona)
        if zona == "cerrar":
            self.cerrar()
        elif zona == "min":
            self.showMinimized()
        elif zona == "max":
            self.alternar_maximizar()
        elif zona == "zoom_menos":
            self.cambiar_zoom(self.zoom_siguiente(-1))
        elif zona == "zoom_mas":
            self.cambiar_zoom(self.zoom_siguiente(1))
        elif zona == "zoom_menu":
            self.menu_zoom = not self.menu_zoom
        elif zona in ("vista_hojas", "vista_lectura"):
            modo = zona[6:]
            self.cambiar_zoom(self.zooms[modo], vista=modo)
        elif zona.startswith("zoom_op_"):
            self.menu_zoom = False
            clave = zona[8:]
            if clave == "toda":
                self.cambiar_zoom(ZOOM_TODA, vista="lectura")
            elif clave == "ancho":
                self.cambiar_zoom(1.0, vista="lectura")
            else:
                self.cambiar_zoom(float(clave))
        elif zona == "zoom_fuera":
            self.menu_zoom = False
        elif zona.startswith("firma_modo_"):
            self.firma_modo = zona[11:]
            if self.firma_modo == "escribir":
                QTimer.singleShot(0, self.campo_firma.setFocus)
        elif zona.startswith("firma_color_"):
            self.firma_color = zona[12:]
        elif zona == "firma_borrar":
            self.firma_trazos, self.firma_pegada, self.firma_lugar = [], None, None
            self.campo_firma.clear()
        elif zona == "firma_pegar":
            self.pegar_firma()
        elif zona == "firma_archivo":
            QTimer.singleShot(0, self.elegir_imagen_de_firma)
        elif zona == "acc_firma":
            self.volver_a_editar()
            self.accion, self.ms_vista = "firma", 0
            self.cambiar_zoom(ZOOM_TODA, vista="lectura")      # firmar se ve mejor con la hoja completa
        elif zona.startswith("acc_"):
            self.volver_a_editar()
            nueva = zona[4:]
            if nueva != self.accion:
                self.ms_vista = 0
                self.desplazamiento = 0
            self.accion = nueva
            if nueva == "contrasena":
                QTimer.singleShot(0, self.campos[0].setFocus)
        elif zona in ("izquierda", "derecha", "medio"):
            self.volver_a_editar()
            cuanto = {"izquierda": -90, "derecha": 90, "medio": 180}[zona]
            for i in (self.elegidas() or range(self.paginas)):     # las elegidas, o todas si no elegiste
                self.angulos[i] = self.angulos.get(i, 0) + cuanto
        elif zona == "restablecer":
            if self.accion == "rotar":
                self.angulos = {}
            else:
                self.orden = list(range(self.paginas))
        elif zona == "invertir":
            self.orden.reverse()
        elif zona == "todas":
            self.marcadas[self.accion] = set(range(self.paginas))
        elif zona == "ninguna":
            self.marcadas[self.accion] = set()
        elif zona in ("elegir", "cada_una"):
            self.cada_una = zona == "cada_una"
        elif zona.startswith("nivel_"):
            self.nivel = zona[6:]
        elif zona == "ver_clave":
            self.ver_clave = not self.ver_clave
            for campo in self.campos:
                campo.setEchoMode(QLineEdit.Normal if self.ver_clave else QLineEdit.Password)
        elif zona.startswith("pagina_"):
            self.tocar_pagina(int(zona.split("_")[1]))
        elif zona.startswith(("subir_", "bajar_")):
            i = int(zona.split("_")[1])
            j = i - 1 if zona.startswith("subir_") else i + 1
            self.archivos[i], self.archivos[j] = self.archivos[j], self.archivos[i]
        elif zona.startswith("quitar_"):
            del self.archivos[int(zona.split("_")[1])]
            self.al_cambiar_archivos()
        elif zona in ("agregar", "agregar_vista"):
            QTimer.singleShot(0, self.brooh.elegir_archivos)      # Brooh nos los manda de regreso con agregar()
        elif zona == "otro":
            self.archivos, self.paso = [], "editar"
            self.al_cambiar_archivos()
            QTimer.singleShot(0, self.brooh.elegir_archivos)
        elif zona == "seguir" and self.creados:
            self.archivos, self.paso = [self.creados[0]], "editar"
            self.al_cambiar_archivos()
        elif zona == "unir":
            self.brooh.config["unir_pdf"] = not self.brooh.config["unir_pdf"]
            guardar_config(self.brooh.config)
        elif zona == "carpeta":
            QTimer.singleShot(0, self.brooh.elegir_carpeta)
        elif zona == "carpeta_original":
            self.brooh.config["carpeta_pdf"] = None
            guardar_config(self.brooh.config)
        elif zona == "abrir_carpeta" and self.creados:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.creados[0].parent)))
        elif zona == "abrir_archivo" and self.creados:
            destino = self.creados[0] if len(self.creados) == 1 else self.creados[0].parent
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(destino)))
        elif zona == "principal" and self.se_puede_empezar() and not self.trabajando():
            self.empezar()

    def tocar_pagina(self, pagina):
        """Elegir o soltar una página. Con Shift elige todas las de en medio. Firmar: pone la firma ahí."""
        if self.accion == "firma":
            self.volver_a_editar()
            self.colocar_firma(pagina, self.ultimo_clic)
            return
        if self.accion not in SE_ELIGEN_PAGINAS:
            return
        self.volver_a_editar()
        marcadas = self.marcadas[self.accion]
        if self.con_shift and self.ultima_tocada is not None:
            desde, hasta = sorted((self.ultima_tocada, pagina))
            marcadas |= set(range(desde, hasta + 1))
        else:
            marcadas ^= {pagina}                              # ^= : si estaba la quita, si no la agrega
        self.ultima_tocada = pagina

    def volver_a_editar(self):
        """Después de '¡Listo!', tocar algo empieza de nuevo sobre el archivo que tienes (sin lo de antes)."""
        if self.paso in ("listo", "error"):
            if self.paso == "listo":
                self.limpiar_cambios()
            self.paso = "editar"
            self.ms_vista = 0

    # ==================================================
    #  8.6 Hacer el trabajo
    # ==================================================
    def empezar(self):
        if self.modo == "un_pdf":
            pdf = self.archivos[0]
            carpeta = self.brooh.carpeta_de_salida(pdf)
            elegidas = self.elegidas()
            trabajos = {
                "rotar": ("Girando", rotar_pdf, pdf, self.paginas_giradas(), carpeta),
                "dividir": ("Separando" if self.cada_una else "Sacando", dividir_pdf, pdf,
                            "" if self.cada_una else texto_de_paginas(elegidas), carpeta),
                "quitar": ("Quitando", quitar_paginas, pdf, set(elegidas), carpeta),
                "ordenar": ("Ordenando", ordenar_paginas, pdf, list(self.orden), carpeta),
                "ligero": ("Aligerando", aligerar_pdf, pdf, self.nivel, carpeta),
                "firma": ("Firmando", firmar_pdf, pdf, self.guardar_imagen_firma(), *self.lugar_para_pdf(), carpeta),
                "imagenes": ("Creando imagen", pdf_a_imagenes, pdf, carpeta),
                "contrasena": ("Quitando la contraseña" if self.protegido else "Protegiendo", cambiar_contrasena,
                               pdf, self.campos[0].text(), carpeta),
            }
            trabajo = trabajos[self.accion]
        else:
            if self.hilo_vista is not None and self.hilo_vista.isRunning():    # termina la vista previa y sigue solo
                self.empezar_al_terminar_vista = True
                self.paso, self.texto_trabajo = "trabajando", "Convirtiendo"
                self.en_trabajo, self.avance_visual, self.resultado_pendiente = self.que_se_trabaja(), 0.0, None
                self.progreso = (1, max(1, len(self.archivos)))
                return
            trabajo = ("Uniendo" if self.modo == "unir_pdfs" else "Convirtiendo", convertir_varios,
                       list(self.archivos), self.carpeta_destino(), self.unir(), self.ya_convertidos())
        texto, funcion, *argumentos = trabajo
        registro.info("Ventanilla, empiezo: %s", texto)
        self.paso, self.texto_trabajo = "trabajando", texto
        self.en_trabajo = self.que_se_trabaja()
        self.avance_visual, self.resultado_pendiente = 0.0, None
        self.progreso = (1, max(1, self.paginas if self.modo == "un_pdf" else len(self.archivos)))
        self.nombre_actual = self.archivos[0].name
        self.hilo = HiloTrabajo(funcion, *argumentos)
        self.hilo.avanzo.connect(self.al_avanzar)
        self.hilo.termino.connect(self.al_terminar)
        self.hilo.start()

    def guardar_imagen_firma(self):
        """La firma se guarda como PNG temporal para dársela al hilo de trabajo."""
        if self.accion != "firma" or self.firma_imagen() is None:
            return None
        ruta = Path(tempfile.gettempdir()) / "brooh_firma.png"
        self.firma_imagen().save(str(ruta))
        return ruta

    def lugar_para_pdf(self):
        if self.lugar_firma() is None:
            return 0, (0, 0, 0, 0)
        pagina, lugar = self.lugar_firma()
        return pagina, (lugar.left(), lugar.top(), lugar.width(), lugar.height())

    def que_se_trabaja(self):
        """Las páginas (o archivos) que la vista va a ir marcando mientras trabaja."""
        if self.modo != "un_pdf":
            return list(range(len(self.archivos)))
        if self.accion == "rotar":
            return sorted(self.paginas_giradas())
        if self.accion in ("quitar",) or (self.accion == "dividir" and not self.cada_una):
            return sorted(self.elegidas())
        if self.accion == "ordenar":
            return list(self.orden)
        if self.accion == "firma" and self.firma_lugar:
            return [self.firma_lugar[0]]
        return list(range(self.paginas))

    def al_avanzar(self, nombre, numero, total):
        self.nombre_actual, self.progreso = nombre, (numero, total)

    def al_terminar(self, creados, errores):
        """El hilo terminó. Si salió bien, esperamos a que la vista marque todas las páginas (da confianza)."""
        if creados and not errores:
            self.resultado_pendiente = (creados, errores)
        else:
            self.terminar_trabajo(creados, errores)

    def avanzar_vista(self, segundos):
        total = len(self.en_trabajo)
        if self.resultado_pendiente is not None:
            meta = total
        else:
            actual, de = self.progreso
            meta = total * (actual - 1) / max(de, 1)
        velocidad = max(1 / SEGUNDOS_POR_PAGINA, total / SEGUNDOS_MAXIMOS_VISTA)
        self.avance_visual = min(meta, self.avance_visual + velocidad * segundos)
        if self.resultado_pendiente is not None and self.avance_visual >= total:
            creados, errores = self.resultado_pendiente
            self.resultado_pendiente = None
            self.terminar_trabajo(creados, errores)

    def estado_en_trabajo(self, i):
        """Mientras trabaja: 'listo', 'ahora', 'espera' o None (esa página no se toca)."""
        if i not in self.en_trabajo:
            return None
        posicion = self.en_trabajo.index(i)
        hechas = int(self.avance_visual)
        return "listo" if posicion < hechas else ("ahora" if posicion == hechas else "espera")

    def terminar_trabajo(self, creados, errores):
        self.creados = creados
        self.documento_resultado = None
        if creados and not errores:
            self.paso = "listo"
            self.brooh.sonar("listo")
            self.mensaje = creados[0].name if len(creados) == 1 else f"{len(creados)} archivos en «{creados[0].parent.name}»"
            if self.modo == "un_pdf" and self.accion == "ligero":
                antes, despues = self.peso, creados[0].stat().st_size
                self.mensaje = f"Pesaba {tamano_legible(antes)} → ahora {tamano_legible(despues)}, un {100 - despues * 100 // max(antes, 1)}% menos"
            protegido_nuevo = self.modo == "un_pdf" and self.accion == "contrasena" and not self.protegido
            if len(creados) == 1 and creados[0].suffix.lower() == ".pdf" and not protegido_nuevo:
                self.documento_resultado = self.abrir_pdf(creados[0])
        else:
            self.paso = "error"
            self.mensaje = (f"{len(creados)} listos, {len(errores)} con error" if creados
                            else (errores[0] if errores else "No se pudo"))
            self.ms_curioso = 0
        if creados:
            self.brooh.carpeta_ultimo_pdf = creados[0].parent
        self.ms_listo = self.ms_vista = 0
        self.desplazamiento = 0
        registro.info("Ventanilla, terminé: %d creados, %d errores", len(creados), len(errores))

    def estado_archivo(self, i):
        """En la lista de archivos: 'espera', 'ahora', 'listo' o 'error'."""
        if self.paso == "trabajando":
            return self.estado_en_trabajo(i) or "espera"
        if self.paso == "listo":
            return "listo"
        if self.paso == "error":
            return "error"
        return "espera"

    # ==================================================
    #  8.7 Ventana: mostrar, cerrar, maximizar, mover y estirar
    # ==================================================
    def mostrar(self):
        if self.isMinimized():
            self.showNormal()
        self.raise_()
        self.activateWindow()
        traer_brooh_al_frente(self)

    def alternar_maximizar(self):
        if self.maximizada:
            self.maximizada = False
            self.setGeometry(self.geometria_normal)
        else:
            self.geometria_normal = self.geometry()
            self.maximizada = True
            self.setGeometry((self.screen() or QGuiApplication.primaryScreen()).availableGeometry())

    def maximizar_desde_windows(self):
        normal = self.normalGeometry()                # el tamaño de antes (para cuando la restaures)
        self.setWindowState(Qt.WindowNoState)
        if not self.maximizada:
            if normal.isValid() and normal.width() > 0:
                self.geometria_normal = normal
            self.maximizada = True
            self.setGeometry((self.screen() or QGuiApplication.primaryScreen()).availableGeometry())

    def cerrar(self):
        if self.trabajando():
            self.aviso, self.ms_aviso = "Espera, todavía estoy trabajando", 2000
            return
        if self.isMinimized():
            self.showNormal()
        self.cerrando = True
        for campo in self.campos:
            campo.hide()

    def terminar_de_cerrar(self):
        self.cerrada = True
        normal = self.geometria_normal if self.maximizada else self.geometry()           # la próxima vez se abre igual
        if normal.size() != self.tamano_al_abrir:         # la estiraste tú (no la recortó una pantalla chica)
            guardar_tamano(self.brooh.config, "ventanilla", normal.size() - QSize(2 * VENTANILLA_SOMBRA, 2 * VENTANILLA_SOMBRA))
        self.reloj.stop()
        registro.info("Ventanilla cerrada")
        self.brooh.al_cerrar_ventanilla()
        self.close()

    def closeEvent(self, evento):
        if self.cerrada:
            super().closeEvent(evento)
            return
        evento.ignore()                               # Alt+F4 o cerrar desde la barra de tareas: con animación
        self.cerrar()

    def changeEvent(self, evento):
        """Minimizada: Brooh vuelve a aparecer arriba (para que no parezca que se cerró).
        Si Windows la maximiza por su cuenta (arrastrarla arriba o Win + ↑), usamos nuestro maximizar."""
        if evento.type() == QEvent.WindowStateChange and not self.cerrada and self.windowState() & Qt.WindowMaximized:
            QTimer.singleShot(0, self.maximizar_desde_windows)
        if evento.type() == QEvent.WindowStateChange and not self.cerrada:
            if self.isMinimized():
                self.brooh.reaparecer()
            elif not self.cerrando:
                self.brooh.esconderse()
        super().changeEvent(evento)

    def bordes_en(self, punto):
        """Qué bordes toca el mouse (para estirar la ventanilla)."""
        if self.maximizada:
            return None
        c, m = self.tarjeta(), BORDE_PARA_ESTIRAR
        x, y = punto.x(), punto.y()
        if not c.adjusted(-m, -m, m, m).contains(punto) or c.adjusted(m, m, -m, -m).contains(punto):
            return None
        bordes = []
        if x < c.left() + m:
            bordes.append(Qt.LeftEdge)
        if x > c.right() - m:
            bordes.append(Qt.RightEdge)
        if y < c.top() + m:
            bordes.append(Qt.TopEdge)
        if y > c.bottom() - m:
            bordes.append(Qt.BottomEdge)
        if not bordes:
            return None
        juntos = bordes[0]
        for borde in bordes[1:]:
            juntos = juntos | borde
        return juntos

    def en_encabezado(self, punto):
        c = self.tarjeta()
        return c.contains(punto) and punto.y() < c.top() + ENCABEZADO_ALTO

    def mouseMoveEvent(self, evento):
        punto = evento.position()
        self.ms_quieto = 0
        if self.estiron is not None:                      # en Mac la ventanilla se estira aquí
            self.estiron.mover(evento.globalPosition().toPoint())
            return
        if self.dibujando:                                # firmar: dibujando en el cuadro blanco
            cuadro = next((r for t, _, r, _ in self.elementos() if t == "firma_pad"), None)
            if cuadro is not None and self.firma_trazos:
                self.firma_trazos[-1].append(QPointF(limitar((punto.x() - cuadro.left()) / cuadro.width(), 0, 1),
                                                     limitar((punto.y() - cuadro.top()) / cuadro.height(), 0, 1)))
            return
        if self.firma_arrastre is not None:               # firmar: moviendo o estirando la firma
            self.mover_firma(punto)
            return
        if self.arrastre is not None:                     # ordenar: llevando una página
            self.arrastre["punto"] = punto
            if not self.arrastre["empezo"] and (punto - self.arrastre["inicio"]).manhattanLength() > 6:
                self.arrastre["empezo"] = True
            if self.arrastre["empezo"]:
                self.arrastre["hacia"] = self.lugar_mas_cercano(punto)
                self.setCursor(Qt.ClosedHandCursor)
            return
        bordes = self.bordes_en(punto)
        zona = None if bordes else self.zona_en(punto)
        if zona != self.zona_bajo_mouse:
            self.ms_encima = 0
        self.zona_bajo_mouse = zona
        if bordes:
            self.setCursor(cursor_para(bordes))
        elif zona == "firma_esquina":
            self.setCursor(Qt.SizeFDiagCursor)
        elif zona == "firma_objeto" or (zona and zona.startswith("pagina_") and self.accion == "ordenar"):
            self.setCursor(Qt.OpenHandCursor)
        elif zona == "firma_pad":
            self.setCursor(Qt.CrossCursor)
        else:
            self.setCursor(Qt.PointingHandCursor if zona else Qt.ArrowCursor)

    def mover_firma(self, punto):
        pagina, inicial = self.firma_arrastre["lugar"]
        rect = next((r for p, r in self.paginas_en_vista() if p == pagina), None)
        if rect is None:
            return
        dx = (punto.x() - self.firma_arrastre["inicio"].x()) / rect.width()
        dy = (punto.y() - self.firma_arrastre["inicio"].y()) / rect.height()
        nuevo = QRectF(inicial)
        if self.firma_arrastre["tipo"] == "esquina":       # estirar sin deformar (misma proporción)
            ancho = limitar(inicial.width() + dx, 0.05, 1 - inicial.left())
            alto = ancho * inicial.height() / inicial.width()
            if inicial.top() + alto > 1:
                alto = 1 - inicial.top()
                ancho = alto * inicial.width() / inicial.height()
            nuevo.setSize(QSizeF(ancho, alto))
        else:
            nuevo.moveTo(limitar(inicial.left() + dx, 0, 1 - inicial.width()), limitar(inicial.top() + dy, 0, 1 - inicial.height()))
        self.firma_lugar = (pagina, nuevo)

    def lugar_mas_cercano(self, punto):
        lugares = self.lugares(self.area_paginas(), self.paginas, self.documento)
        return min(lugares, key=lambda lugar: (lugar[1].center() - punto).manhattanLength())[0]

    def mousePressEvent(self, evento):
        if evento.button() != Qt.LeftButton:
            return
        punto = evento.position()
        bordes = self.bordes_en(punto)
        if bordes:
            self.estiron = empezar_a_estirar(self, bordes, evento.globalPosition().toPoint())
            return
        self.zona_presionada = self.zona_en(punto)
        if self.zona_presionada == "firma_pad":                 # empezar un trazo de la firma
            self.dibujando = True
            self.firma_trazos.append([])
            self.volver_a_editar()
            self.mouseMoveEvent(evento)
            return
        if self.zona_presionada in ("firma_objeto", "firma_esquina"):
            self.firma_arrastre = dict(tipo="esquina" if self.zona_presionada == "firma_esquina" else "mover",
                                       inicio=punto, lugar=(self.lugar_firma()[0], QRectF(self.lugar_firma()[1])))
            self.setCursor(Qt.ClosedHandCursor if self.zona_presionada == "firma_objeto" else Qt.SizeFDiagCursor)
            return
        if self.zona_presionada and self.zona_presionada.startswith("pagina_") and self.accion == "ordenar":
            pagina = int(self.zona_presionada.split("_")[1])
            self.arrastre = dict(pagina=pagina, inicio=punto, punto=punto, empezo=False, hacia=self.orden.index(pagina))
            self.volver_a_editar()
            return
        if self.zona_presionada is None and self.en_encabezado(punto):
            if self.maximizada:                        # al arrastrar una ventanilla maximizada, se restaura
                proporcion = punto.x() / max(1, self.width())
                self.maximizada = False
                global_ = evento.globalPosition()
                normal = self.geometria_normal
                self.setGeometry(int(global_.x() - normal.width() * proporcion), int(global_.y() - VENTANILLA_SOMBRA - 20),
                                normal.width(), normal.height())
            self.windowHandle().startSystemMove()

    def mouseReleaseEvent(self, evento):
        if self.estiron is not None:
            self.estiron = None
            return
        if self.dibujando or self.firma_arrastre is not None:
            self.dibujando, self.firma_arrastre, self.zona_presionada = False, None, None
            return
        self.ultimo_clic = evento.position()
        if self.arrastre is not None:
            if self.arrastre["empezo"]:
                self.orden = self.orden_en_vista()
            self.arrastre = None
            self.zona_presionada = None
            self.setCursor(Qt.OpenHandCursor)
            return
        zona = self.zona_en(evento.position())
        self.con_shift = bool(evento.modifiers() & Qt.ShiftModifier)
        if zona and zona == self.zona_presionada:
            self.accion_zona(zona)
        self.con_shift = False
        self.zona_presionada = None

    def mouseDoubleClickEvent(self, evento):
        if self.en_encabezado(evento.position()) and self.zona_en(evento.position()) is None:
            self.alternar_maximizar()

    def leaveEvent(self, evento):
        self.zona_bajo_mouse = None

    def wheelEvent(self, evento):
        """Rueda: bajar/subir. Shift + rueda: de lado. Ctrl + rueda: zoom por pasos (lo de bajo el mouse se queda quieto)."""
        if not self.rect_vista().contains(evento.position()):
            return
        self.menu_zoom = False
        delta = evento.angleDelta().y() or evento.angleDelta().x()
        if evento.modifiers() & Qt.ControlModifier:
            self.rueda_acumulada += delta
            pasos = int(self.rueda_acumulada / 120)
            if pasos:
                self.rueda_acumulada -= pasos * 120
                nuevo = self.zoom_real()
                for _ in range(abs(pasos)):                # varios pasos de la rueda de golpe
                    nuevo = self.zoom_siguiente(1 if pasos > 0 else -1, nuevo)
                self.cambiar_zoom(nuevo, evento.position())
            return
        self.ancla_zoom = None
        if self.vista == "lectura" and self.zooms["lectura"] == ZOOM_TODA and not evento.modifiers() & Qt.ShiftModifier:
            self.rueda_paginas += delta                    # hoja completa: la rueda pasa de hoja en hoja
            pasos = int(self.rueda_paginas / 120)
            if pasos:
                self.rueda_paginas -= pasos * 120
                self.ir_a_pagina(self.pagina_actual() - pasos)
            return
        paso = -90 if delta > 0 else 90
        if evento.modifiers() & Qt.ShiftModifier or evento.angleDelta().y() == 0:
            self.desplazamiento_x += paso
        else:
            self.desplazamiento += paso
        self.limitar_desplazamiento()

    def pagina_actual(self):
        """La posición de la hoja que está en medio de la vista."""
        que, fuente, cantidad = self.lo_que_se_ve()
        cantidad = cantidad if que == "paginas" else len(fuente)
        area = self.area_paginas()
        lugares = self.lugares(area, cantidad, fuente, desplazado=False)
        if not lugares:
            return 0
        medio = area.center().y() + self.desplazamiento
        return min(lugares, key=lambda lugar: abs(lugar[1].center().y() - medio))[0]

    def ir_a_pagina(self, posicion):
        """Lleva la vista (suave) a esa hoja, centrada."""
        que, fuente, cantidad = self.lo_que_se_ve()
        cantidad = cantidad if que == "paginas" else len(fuente)
        area = self.area_paginas()
        lugares = self.lugares(area, cantidad, fuente, desplazado=False)
        if not lugares:
            return
        rect = lugares[int(limitar(posicion, 0, len(lugares) - 1))][1]
        self.desplazamiento = rect.center().y() - area.center().y()
        self.limitar_desplazamiento()

    def keyPressEvent(self, evento):
        """Esc: primero cierra el menú o cancela lo que estás haciendo; si no hay nada, cierra.
        Ctrl + / Ctrl - : zoom por pasos.  Ctrl 0: 100%."""
        if evento.modifiers() & Qt.ControlModifier and evento.key() in (Qt.Key_Plus, Qt.Key_Equal, Qt.Key_Minus, Qt.Key_0):
            if evento.key() == Qt.Key_0:
                self.cambiar_zoom(1.0)
            else:
                self.cambiar_zoom(self.zoom_siguiente(-1 if evento.key() == Qt.Key_Minus else 1))
            return
        if evento.key() == Qt.Key_V and evento.modifiers() & Qt.ControlModifier and self.accion == "firma" \
                and not self.campo_firma.hasFocus():
            self.pegar_firma()
            return
        if self.vista == "lectura" and evento.key() in (Qt.Key_Down, Qt.Key_PageDown, Qt.Key_Space, Qt.Key_Up,
                                                        Qt.Key_PageUp, Qt.Key_Home, Qt.Key_End) and not self.campo_firma.hasFocus():
            saltos = {Qt.Key_Down: 1, Qt.Key_PageDown: 1, Qt.Key_Space: 1, Qt.Key_Up: -1, Qt.Key_PageUp: -1}
            if evento.key() == Qt.Key_Home:
                self.ir_a_pagina(0)
            elif evento.key() == Qt.Key_End:
                self.ir_a_pagina(10 ** 6)
            else:
                self.ir_a_pagina(self.pagina_actual() + saltos[evento.key()])
            return
        if evento.key() != Qt.Key_Escape:
            return super().keyPressEvent(evento)
        if self.menu_zoom:
            self.menu_zoom = False
        elif self.arrastre is not None:
            self.arrastre = None
        elif self.accion in SE_ELIGEN_PAGINAS and self.elegidas():
            self.marcadas[self.accion] = set()
        else:
            self.cerrar()

    def dragEnterEvent(self, evento):
        if evento.mimeData().hasUrls() and not self.trabajando():
            evento.acceptProposedAction()
            self.arrastrando_archivos = True

    def dragLeaveEvent(self, evento):
        self.arrastrando_archivos = False

    def dropEvent(self, evento):
        self.arrastrando_archivos = False
        archivos = self.brooh.archivos_validos(evento.mimeData())
        if archivos:
            evento.acceptProposedAction()
            self.agregar(archivos)
        else:
            self.aviso, self.ms_aviso = "No puedo usar ese archivo", 2500
            self.ms_curioso = 0

    # ==================================================
    #  8.8 Animación y cara de Brooh
    # ==================================================
    def paso_de_animacion(self):
        if self.cerrada:                              # ya se cerró: no hay nada que animar
            return
        segundos = MS_POR_PASO / 1000
        self.tiempo += segundos
        self.dibujadas_en_este_paso = 0
        self.brooh.animar_ojos()
        if self.paso == "trabajando":
            self.avanzar_vista(segundos)
        if self.cerrando:
            self.crece = max(0.0, self.crece - MS_POR_PASO / 300)
            if self.crece == 0:
                self.terminar_de_cerrar()
                return
        else:
            self.crece = min(1.0, self.crece + MS_POR_PASO / 450)
        for nombre in ("ms_vista", "ms_listo", "ms_encima", "ms_quieto"):
            setattr(self, nombre, getattr(self, nombre) + MS_POR_PASO)
        self.ms_aviso = max(0, self.ms_aviso - MS_POR_PASO)
        self.ms_curioso = max(0, self.ms_curioso - MS_POR_PASO)
        # Girar: resorte para que cada página gire con un rebote
        for i in set(self.angulos) | set(self.angulos_mostrados):
            meta, actual = self.angulos.get(i, 0), self.angulos_mostrados.get(i, 0.0)
            velocidad = (self.velocidades.get(i, 0.0) + (meta - actual) * 0.12) * 0.74
            self.velocidades[i], self.angulos_mostrados[i] = velocidad, actual + velocidad
        # Zoom: el que se ve se acerca suave al elegido (y lo de bajo el mouse se queda quieto)
        meta = self.zoom_real()
        self.zoom_visto += (meta - self.zoom_visto) * 0.25
        if abs(meta - self.zoom_visto) < 0.002:
            self.zoom_visto = meta
        if self.ancla_zoom is not None:
            self.seguir_ancla()
            if self.zoom_visto == meta:
                self.ancla_zoom = None
        self.limitar_desplazamiento()
        self.desplazamiento_mostrado += (self.desplazamiento - self.desplazamiento_mostrado) * 0.25
        self.desplazamiento_x_mostrado += (self.desplazamiento_x - self.desplazamiento_x_mostrado) * 0.25
        self.colocar_campos()
        self.pasos += 1
        if self.crece < 1 or self.cerrando or self.pasos % 4 == 0 or not self.brooh.actor.viaja_a(self):
            self.update()                             # mientras Brooh viene en camino se dibuja menos: así su viaje no se traba

    def colocar_campos(self):
        """Los campos de contraseña son de verdad (QLineEdit): se ponen donde dice elementos()."""
        if self.tema_de_campos != COLOR_LUZ.name() + COLOR_BOTON.name():
            self.tema_de_campos = COLOR_LUZ.name() + COLOR_BOTON.name()
            for campo in self.campos:
                campo.setStyleSheet(
                    f"QLineEdit {{ background: {COLOR_BOTON.name()}; color: {COLOR_TEXTO.name()};"
                    f" border: 1px solid {COLOR_LINEA.name()}; border-radius: 9px; padding: 0 12px; font: 12pt 'Segoe UI'; }}"
                    f" QLineEdit:focus {{ border: 1.5px solid {COLOR_LUZ.name()}; }}")
        visibles = {}
        if self.crece >= 1 and not self.cerrando and self.modo == "un_pdf" and self.accion == "contrasena" \
                and self.paso in ("editar", "error"):
            visibles = {datos["indice"]: rect for tipo, _, rect, datos in self.elementos() if tipo == "campo"}
        for i, campo in enumerate(self.campos):
            if i in visibles:
                campo.setGeometry(visibles[i].toRect())
                campo.show()
            else:
                campo.hide()
        self.campo_firma.setStyleSheet(self.campos[0].styleSheet())
        lugar = None
        if self.crece >= 1 and not self.cerrando and self.modo == "un_pdf" and self.accion == "firma" \
                and self.firma_modo == "escribir" and self.paso in ("editar", "error", "listo"):
            lugar = next((r for t, _, r, _ in self.elementos() if t == "campo_firma"), None)
        if lugar is not None:
            self.campo_firma.setGeometry(lugar.toRect())
            self.campo_firma.show()
        else:
            self.campo_firma.hide()

    def apertura_ojos(self):
        return parpadeo_ciclico(self.tiempo, 4.2)

    def expresion(self):
        """La cara de Brooh según lo que pasa."""
        if self.paso == "error" and self.ms_listo < 1500 or self.ms_aviso and not self.ms_curioso:
            return "sorprendido"
        if self.paso == "trabajando":
            return "concentrado"
        if self.ms_curioso:
            return "curioso"
        if self.ms_quieto > SEGUNDOS_PARA_SUENO * 1000:
            return "sueno"
        return "normal"

    def mirada(self):
        if self.paso == "trabajando":
            return (3.0, 3.0)                          # mira la vista, donde está pasando todo
        giro = max(self.velocidades.values(), key=abs, default=0.0)
        if self.accion == "rotar" and abs(giro) > 0.3:
            return (limitar(giro, -4, 4), 0.0)
        mouse = self.mapFromGlobal(QCursor.pos())
        ojos = self.posicion_ojos()
        return (limitar((mouse.x() - ojos.x()) / 200, -1, 1) * 3, limitar((mouse.y() - ojos.y()) / 200, -1, 1) * 2)

    def posicion_ojos(self):
        c = self.tarjeta()
        return QPointF(c.left() + 42, c.top() + 34)

    # ==================================================
    #  8.9 Dibujo
    # ==================================================
    def paintEvent(self, evento):
        self.inicio_dibujo = time.perf_counter()
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
        tarjeta = self.tarjeta()
        k = suave(self.crece)
        desde = self.desde.translated(-self.x(), -self.y())
        rect = QRectF(mezclar(desde.left(), tarjeta.left(), k), mezclar(desde.top(), tarjeta.top(), k),
                    mezclar(desde.width(), tarjeta.width(), k), mezclar(desde.height(), tarjeta.height(), k))
        radio = mezclar(22, 0 if self.maximizada else VENTANILLA_RADIO, k)
        forma = self.forma_tarjeta(rect, radio)

        # Sombra, fondo y textura de vidrio (es Brooh: el mismo vidrio que su pantalla)
        pintor.setPen(Qt.NoPen)
        if not self.maximizada:
            capas = VENTANILLA_SOMBRA // 2
            salto = 1 if self.crece >= 1 else 4                    # mientras crece no se puede guardar: menos capas y más oscuras, se ve igual

            def sombra(p):
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(0, 0, 0, int(10 * salto * k)))
                for i in range(capas, 0, -salto):
                    p.drawRoundedRect(rect.adjusted(-i, -i + 5, i, i + 5), radio + i, radio + i)
            if salto > 1:
                sombra(pintor)
            else:
                dibujo_guardado(pintor, ("sombra de ventanilla", radio), rect, capas + 6, sombra)
        degradado = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        degradado.setColorAt(0, COLOR_VENTANILLA_FONDO.lighter(112))
        degradado.setColorAt(1, COLOR_VENTANILLA_FONDO)
        pintor.setBrush(degradado)
        pintor.drawPath(forma)
        ojos_chicos = self.posicion_ojos()
        ojos_grandes, ancho_ojos, alto_ojos = self.ojos_desde
        centro_ojos = mezclar(ojos_grandes - QPointF(self.pos()), ojos_chicos, k)
        if not pintar_capa_pantalla(pintor, forma, rect, self.tiempo, centro_ojos):
            pintar_vidrio(pintor, forma, rect, self.tiempo, centro_ojos)
        pintor.setBrush(Qt.NoBrush)
        pintor.setPen(QPen(QColor(255, 255, 255, 20), 1.2))
        pintor.drawPath(forma.translated(0, 1))
        pintor.setPen(QPen(COLOR_BARRA_BORDE, 1))
        pintor.drawPath(forma)

        # Los ojos de Brooh: empiezan donde los tenía él y se van al encabezado (y bailan con tu música)
        self.brooh.actualizar_golpe()
        centro_ojos += QPointF(0, self.brooh.brinco() * mezclar(1.0, 0.5, k))
        if self.brooh.ojos_k > 0.01:                       # si salió a pasear por el borde, aquí no están
            pintar_ojos(pintor, centro_ojos, mezclar(ancho_ojos, 11, k), mezclar(alto_ojos, 16, k), self.apertura_ojos() * self.brooh.ojos_k,
                        self.mirada(), feliz=self.paso == "listo" and self.ms_listo < 2600, expresion=self.expresion())

        contenido = limitar((k - 0.6) / 0.4, 0, 1)
        if contenido > 0:
            pintor.setOpacity(contenido)
            pintor.setClipPath(forma)
            self.pintar_encabezado(pintor)
            self.pintar_izquierda(pintor)
            self.pintar_vista(pintor)
            self.pintar_menu_zoom(pintor)
            self.pintar_nombre_de_zona(pintor)
            if self.arrastrando_archivos:
                self.pintar_soltar(pintor)
            if not self.maximizada:
                pintar_agarradera(pintor, tarjeta, con_transparencia(COLOR_TEXTO_GRIS, 130))
        pintor.end()

    def pintar_encabezado(self, pintor):
        c = self.tarjeta()
        if self.modo == "un_pdf":
            titulo = self.archivos[0].name
            if self.protegido:
                detalle = "PDF con contraseña"
            else:
                detalle = f"{self.paginas} página{'s' if self.paginas != 1 else ''}  ·  {tamano_legible(self.peso)}"
        elif self.modo == "convertir":
            titulo, detalle = "Convertir a PDF", f"{len(self.archivos)} archivo{'s' if len(self.archivos) != 1 else ''}"
        elif self.modo == "unir_pdfs":
            titulo, detalle = "Unir PDF", f"{len(self.archivos)} archivos  ·  usa ↑ ↓ para el orden"
        else:
            titulo, detalle = "Herramientas PDF", "Dame un archivo"
        if self.ms_aviso:
            detalle = self.aviso
        izquierda = c.left() + mezclar(26, 72, suave(self.brooh.ojos_k))            # el título ocupa el lugar de los ojos
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QPointF(izquierda, c.top() + 31),
                        pintor.fontMetrics().elidedText(titulo, Qt.ElideMiddle, int(c.width() - 230)))
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_ROJO if self.ms_aviso else COLOR_TEXTO_SUAVE)
        pintor.drawText(QPointF(izquierda, c.top() + 49), detalle)
        for nombre, centro in self.botones_ventana().items():
            encima = self.zona_bajo_mouse == nombre
            if encima:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(con_transparencia(COLOR_ROJO, 200) if nombre == "cerrar" else COLOR_BOTON_ENCIMA)
                pintor.drawEllipse(centro, 14, 14)
            color = QColor("white") if encima and nombre == "cerrar" else (COLOR_TEXTO if encima else COLOR_TEXTO_GRIS)
            lapiz = QPen(color, 1.4)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.setBrush(Qt.NoBrush)
            if nombre == "min":
                pintor.drawLine(centro + QPointF(-5, 0), centro + QPointF(5, 0))
            elif nombre == "max":
                if self.maximizada:
                    pintor.drawRect(QRectF(centro.x() - 5, centro.y() - 3, 8, 8))
                    pintor.drawPolyline([centro + QPointF(-3, -3), centro + QPointF(-3, -5), centro + QPointF(5, -5),
                                        centro + QPointF(5, 3), centro + QPointF(3, 3)])
                else:
                    pintor.drawRoundedRect(QRectF(centro.x() - 5, centro.y() - 5, 10, 10), 1.5, 1.5)
            else:
                pintor.drawLine(centro + QPointF(-4.5, -4.5), centro + QPointF(4.5, 4.5))
                pintor.drawLine(centro + QPointF(-4.5, 4.5), centro + QPointF(4.5, -4.5))
        pintor.setPen(QPen(COLOR_LINEA, 1))
        pintor.drawLine(QPointF(c.left() + 18, c.top() + ENCABEZADO_ALTO), QPointF(c.right() - 18, c.top() + ENCABEZADO_ALTO))

    def pintar_nombre_de_zona(self, pintor):
        """El nombre de lo que tienes debajo del mouse (aparece si lo dejas quieto un momento)."""
        zona = self.zona_bajo_mouse
        if not zona or self.ms_encima < MS_PARA_NOMBRE:
            return
        texto = self.nombre_de_zona(zona)
        rect = self.zonas().get(zona)
        if not texto or rect is None:
            return
        pintor.save()
        pintor.setOpacity(suave((self.ms_encima - MS_PARA_NOMBRE) / 150))
        pintor.setFont(self.fuente_chica)
        ancho = pintor.fontMetrics().horizontalAdvance(texto) + 18
        c = self.tarjeta()
        x = limitar(rect.center().x() - ancho / 2, c.left() + 8, c.right() - ancho - 8)
        y = rect.bottom() + 6 if rect.bottom() + 32 < c.bottom() else rect.top() - 30
        caja = QRectF(x, y, ancho, 24)
        pintor.setPen(QPen(COLOR_ETIQUETA_BORDE, 1))
        pintor.setBrush(COLOR_ETIQUETA_FONDO)
        pintor.drawRoundedRect(caja, 12, 12)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(caja, Qt.AlignCenter, texto)
        pintor.restore()

    def pintar_izquierda(self, pintor):
        for tipo, zona, rect, datos in self.elementos():
            encima = zona is not None and zona == self.zona_bajo_mouse
            if tipo == "etiqueta":
                pintor.setFont(self.fuente_etiqueta)
                pintor.setPen(COLOR_TEXTO_GRIS)
                pintor.drawText(rect, Qt.AlignLeft | Qt.AlignVCenter, datos["texto"])
            elif tipo == "grande":
                pintor.setFont(self.fuente_grande)
                pintor.setPen(COLOR_TEXTO)
                pintor.drawText(rect, Qt.AlignLeft | Qt.AlignVCenter, datos["texto"])
            elif tipo in ("pista", "titulo_campo"):
                pintor.setFont(self.fuente_chica)
                pintor.setPen(datos.get("color") or COLOR_TEXTO_SUAVE)
                pintor.drawText(rect, Qt.AlignLeft | Qt.AlignTop, datos["texto"])
            elif tipo == "accion":
                self.pintar_accion(pintor, rect, datos, encima)
            elif tipo == "pildora":
                pintor.setPen(Qt.NoPen)
                if datos["activo"]:
                    pintor.setBrush(con_transparencia(COLOR_LUZ, 60))
                else:
                    pintor.setBrush(COLOR_BOTON_ENCIMA if encima else COLOR_BOTON)
                pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
                pintor.setFont(self.fuente_negrita)
                pintor.setPen(COLOR_LUZ if datos["activo"] else COLOR_TEXTO)
                pintor.drawText(rect, Qt.AlignCenter, datos["texto"])
            elif tipo == "archivo":
                self.pintar_fila_archivo(pintor, rect, datos)
            elif tipo == "quitar":
                pintar_icono(pintor, "close", rect.center(), 0.9, COLOR_ROJO if encima else COLOR_TEXTO_GRIS)
            elif tipo == "flecha":
                if encima:
                    pintor.setPen(Qt.NoPen)
                    pintor.setBrush(COLOR_BOTON_ENCIMA)
                    pintor.drawEllipse(rect.center(), 11, 11)
                pintar_icono(pintor, datos["icono"], rect.center(), 0.9, COLOR_TEXTO if encima else COLOR_TEXTO_GRIS)
            elif tipo == "firma_pad":
                self.pintar_cuadro_firma(pintor, rect, encima)
            elif tipo == "firma_vista":
                pintor.setPen(QPen(COLOR_LINEA, 1, Qt.DashLine))
                pintor.setBrush(QColor(255, 255, 255))
                pintor.drawRoundedRect(rect, 9, 9)
                imagen = self.firma_imagen()
                if imagen is not None:
                    caja = rect.adjusted(10, 6, -10, -6)
                    escala = min(caja.width() / imagen.width(), caja.height() / imagen.height())
                    tam = QSizeF(imagen.width() * escala, imagen.height() * escala)
                    pintor.drawImage(QRectF(caja.center() - QPointF(tam.width() / 2, tam.height() / 2), tam), imagen)
            elif tipo == "color_firma":
                elegido = self.firma_color == datos["color"]
                pintor.setPen(QPen(COLOR_LUZ, 2) if elegido else QPen(COLOR_LINEA, 1))
                pintor.setBrush(QColor(*COLORES_FIRMA[datos["color"]]))
                pintor.drawEllipse(rect.center(), 8 if elegido else 7, 8 if elegido else 7)
            elif tipo == "ver_clave":
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_BOTON_ENCIMA if encima else COLOR_BOTON)
                pintor.drawRoundedRect(rect, 9, 9)
                pintar_icono(pintor, "ojo_no" if self.ver_clave else "ojo", rect.center(), 1.0,
                            COLOR_LUZ if self.ver_clave else COLOR_TEXTO_SUAVE)
            elif tipo == "enlace":
                pintor.setFont(self.fuente_negrita)
                pintor.setPen(COLOR_LUZ_ENCIMA if encima else COLOR_LUZ)
                alineado = Qt.AlignRight if datos.get("derecha") else Qt.AlignLeft
                pintor.drawText(rect, alineado | Qt.AlignVCenter, datos["texto"])
            elif tipo == "linea":
                pintor.setPen(QPen(COLOR_LINEA, 1))
                pintor.drawLine(rect.topLeft(), rect.topRight())
            elif tipo == "interruptor":
                pintor.setFont(self.fuente)
                pintor.setPen(COLOR_TEXTO)
                pintor.drawText(QPointF(rect.left() + 14, rect.top() + 16), datos["texto"])
                if datos["detalle"]:
                    pintor.setFont(self.fuente_chica)
                    pintor.setPen(COLOR_TEXTO_SUAVE)
                    pintor.drawText(QPointF(rect.left() + 14, rect.top() + 31), datos["detalle"])
                centro = QPointF(rect.right() - 28, rect.top() + 13)
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_LUZ if datos["encendido"] else COLOR_INTERRUPTOR_APAGADO)
                pintor.drawRoundedRect(QRectF(centro.x() - 17, centro.y() - 10, 34, 20), 10, 10)
                pintor.setBrush(COLOR_PERILLA)
                pintor.drawEllipse(QPointF(centro.x() + (7 if datos["encendido"] else -7), centro.y()), 7.5, 7.5)
            elif tipo == "carpeta":
                pintar_icono(pintor, "folder", QPointF(rect.left() + 12, rect.center().y()), 0.9, COLOR_TEXTO_SUAVE)
                pintor.setFont(self.fuente_chica)
                pintor.setPen(COLOR_TEXTO_SUAVE)
                pintor.drawText(QRectF(rect.left() + 28, rect.top(), rect.width() - 110, rect.height()), Qt.AlignLeft | Qt.AlignVCenter,
                                pintor.fontMetrics().elidedText(datos["texto"], Qt.ElideMiddle, int(rect.width() - 110)))
            elif tipo == "estado":
                self.pintar_estado(pintor, rect, datos)
            elif tipo == "boton":
                self.pintar_boton(pintor, rect, datos, encima)

    def pintar_cuadro_firma(self, pintor, rect, encima):
        """El cuadro blanco donde se firma con el mouse."""
        pintor.save()
        pintor.setPen(QPen(COLOR_LUZ if encima or self.dibujando else COLOR_LINEA, 1.5))
        pintor.setBrush(QColor(255, 255, 255))
        pintor.drawRoundedRect(rect, 10, 10)
        linea = rect.bottom() - rect.height() * 0.25
        pintor.setPen(QPen(QColor(200, 204, 212), 1, Qt.DashLine))
        pintor.drawLine(QPointF(rect.left() + 14, linea), QPointF(rect.right() - 14, linea))
        if not self.firma_trazos:
            pintor.setFont(self.fuente_chica)
            pintor.setPen(QColor(150, 155, 165))
            pintor.drawText(rect.adjusted(0, 0, 0, -rect.height() * 0.3), Qt.AlignCenter, "Firma aquí con el mouse")
        lapiz = QPen(QColor(*COLORES_FIRMA[self.firma_color]), 2.2)
        lapiz.setCapStyle(Qt.RoundCap)
        lapiz.setJoinStyle(Qt.RoundJoin)
        pintor.setPen(lapiz)
        pintor.setClipRect(rect)
        for trazo in self.firma_trazos:
            if len(trazo) > 1:
                camino = QPainterPath(QPointF(rect.left() + trazo[0].x() * rect.width(), rect.top() + trazo[0].y() * rect.height()))
                for p in trazo[1:]:
                    camino.lineTo(QPointF(rect.left() + p.x() * rect.width(), rect.top() + p.y() * rect.height()))
                pintor.drawPath(camino)
        pintor.restore()

    def pintar_firma_en_pagina(self, pintor, area):
        """La firma encima de su página, con su marco para moverla y la esquina para el tamaño."""
        if self.accion != "firma" or self.modo != "un_pdf" or (self.paso == "listo" and self.creados):
            return
        rect = self.rect_firma_en_vista()
        imagen = self.firma_imagen()
        if rect is None or imagen is None:
            return
        pintor.save()
        pintor.setClipRect(area.adjusted(-4, -4, 4, 4), Qt.IntersectClip)
        pintor.drawImage(rect, imagen)
        if self.paso == "editar":
            encima = self.zona_bajo_mouse in ("firma_objeto", "firma_esquina") or self.firma_arrastre is not None
            pintor.setPen(QPen(COLOR_LUZ, 1.5 if encima else 1, Qt.DashLine))
            pintor.setBrush(con_transparencia(COLOR_LUZ, 22 if encima else 0))
            pintor.drawRoundedRect(rect.adjusted(-4, -4, 4, 4), 6, 6)
            pintor.setPen(QPen(QColor("white"), 1.5))
            pintor.setBrush(COLOR_LUZ)
            pintor.drawEllipse(QPointF(rect.right() + 4, rect.bottom() + 4), 6, 6)
        pintor.restore()

    def pintar_accion(self, pintor, rect, datos, encima):
        pintor.save()
        if datos["bloqueada"]:
            pintor.setOpacity(pintor.opacity() * 0.35)
        if datos["activa"] or encima:
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(con_transparencia(COLOR_LUZ, 40) if datos["activa"] else COLOR_BOTON)
            pintor.drawRoundedRect(rect, 10, 10)
        if datos["activa"]:
            pintor.setBrush(COLOR_LUZ)
            pintor.drawRoundedRect(QRectF(rect.left(), rect.top() + 10, 3, rect.height() - 20), 1.5, 1.5)
        icono_y = rect.top() + 17
        pintar_icono(pintor, datos["icono"], QPointF(rect.left() + 22, icono_y), 1.0,
                    COLOR_LUZ if datos["activa"] else COLOR_TEXTO_SUAVE)
        pintor.setFont(self.fuente_negrita if datos["activa"] else self.fuente)
        pintor.setPen(COLOR_TEXTO if datos["activa"] or encima else COLOR_TEXTO_SUAVE)
        pintor.drawText(QPointF(rect.left() + 42, rect.top() + 21), datos["nombre"])
        if datos["activa"]:
            pintor.setFont(self.fuente_chica)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QPointF(rect.left() + 42, rect.top() + 38),
                            pintor.fontMetrics().elidedText(datos["descripcion"], Qt.ElideRight, int(rect.width() - 48)))
        pintor.restore()

    def pintar_insignia(self, pintor, rect, tipo):
        letras, color = INSIGNIAS.get(tipo, ("?", (120, 120, 130)))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(*color))
        pintor.drawRoundedRect(rect, 5, 5)
        pintor.setFont(self.fuente_etiqueta)
        pintor.setPen(QColor("white"))
        pintor.drawText(rect, Qt.AlignCenter, letras)

    def pintar_fila_archivo(self, pintor, rect, datos):
        estado = self.estado_archivo(datos["indice"])
        if estado == "ahora":
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(con_transparencia(COLOR_LUZ, 30))
            pintor.drawRoundedRect(rect, 10, 10)
        x = rect.left() + 8
        if datos["numero"]:
            pintor.setFont(self.fuente_etiqueta)
            pintor.setPen(COLOR_TEXTO_GRIS)
            pintor.drawText(QRectF(x - 4, rect.top(), 14, rect.height()), Qt.AlignCenter, str(datos["indice"] + 1))
            x += 14
        self.pintar_insignia(pintor, QRectF(x, rect.top() + 8, 30, 20), tipo_de_archivo(datos["ruta"]))
        derecha_libre = datos["espacio_derecha"] + 6
        pintor.setFont(self.fuente)
        pintor.setPen(COLOR_TEXTO)
        ancho = int(rect.right() - derecha_libre - (x + 40))
        pintor.drawText(QRectF(x + 40, rect.top(), ancho, rect.height()), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(datos["ruta"].name, Qt.ElideMiddle, ancho))
        derecha = QPointF(rect.right() - 16, rect.center().y())
        if estado == "listo":
            lapiz = QPen(COLOR_VERDE, 2)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawLine(derecha + QPointF(-5, 0), derecha + QPointF(-1, 4))
            pintor.drawLine(derecha + QPointF(-1, 4), derecha + QPointF(5, -4))
        elif estado == "ahora":
            lapiz = QPen(COLOR_LUZ, 2)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.setBrush(Qt.NoBrush)
            pintor.drawArc(QRectF(derecha.x() - 7, derecha.y() - 7, 14, 14), int(-self.tiempo * 360 * 16) % (360 * 16), 260 * 16)
        elif estado == "error":
            pintar_icono(pintor, "close", derecha, 0.8, COLOR_ROJO)

    def pintar_estado(self, pintor, rect, datos):
        color = COLOR_VERDE if datos["bien"] else COLOR_ROJO
        pop = suave(self.ms_listo / 350) if datos["bien"] else 1.0
        marca = QPointF(rect.left() + 16, rect.top() + 18)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(color, 50))
        pintor.drawEllipse(marca, 14 * pop, 14 * pop)
        lapiz = QPen(color, 2.4)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        if datos["bien"]:
            pintor.drawLine(marca + QPointF(-6, 0), marca + QPointF(-2, 4))
            pintor.drawLine(marca + QPointF(-2, 4), marca + QPointF(6, -5))
        else:
            pintor.drawLine(marca + QPointF(-5, -5), marca + QPointF(5, 5))
            pintor.drawLine(marca + QPointF(-5, 5), marca + QPointF(5, -5))
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QPointF(rect.left() + 40, rect.top() + 14), datos["titulo"])
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QPointF(rect.left() + 40, rect.top() + 30),
                        pintor.fontMetrics().elidedText(datos["detalle"], Qt.ElideMiddle, int(rect.width() - 44)))

    def pintar_boton(self, pintor, rect, datos, encima):
        pintor.save()
        pintor.setOpacity(pintor.opacity() * (1.0 if datos["habilitado"] else 0.4))
        pintor.setPen(Qt.NoPen)
        if datos["principal"]:
            pintor.setBrush(COLOR_LUZ_ENCIMA if encima else COLOR_LUZ)
        else:
            pintor.setBrush(COLOR_BOTON_ENCIMA if encima else COLOR_BOTON)
        pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
        if "progreso" in datos:                        # trabajando: el botón se llena como barra
            forma = QPainterPath()
            forma.addRoundedRect(rect, rect.height() / 2, rect.height() / 2)
            pintor.setClipPath(forma, Qt.IntersectClip)
            pintor.setBrush(QColor(255, 255, 255, 70))
            pintor.drawRect(QRectF(rect.left(), rect.top(), rect.width() * datos["progreso"], rect.height()))
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_SOBRE_LUZ if datos["principal"] else COLOR_TEXTO)
        pintor.drawText(rect, Qt.AlignCenter, datos["texto"])
        pintor.restore()

    # ---------- la vista (derecha) ----------
    def titulo_y_pie(self):
        """(título de la vista, nombre del resultado, detalle, color del ícono)"""
        donde = f"en «{self.nombre_carpeta()}»" if self.archivos else ""
        if self.paso == "listo":
            return "RESULTADO", self.mensaje, f"Guardado {donde}", COLOR_VERDE
        if self.paso == "error":
            return "NO SE PUDO", self.mensaje, "Revisa brooh.log para más detalle", COLOR_ROJO
        if self.paso == "trabajando":
            titulo = self.titulo_y_pie_editar(donde)[0]
            if self.modo == "un_pdf" and self.en_trabajo:
                actual = min(len(self.en_trabajo), int(self.avance_visual) + 1)
                pagina = self.en_trabajo[actual - 1] + 1
                return titulo, f"{self.texto_trabajo} la página {pagina}", f"{actual} de {len(self.en_trabajo)}", COLOR_LUZ
            return titulo, f"{self.texto_trabajo}", f"«{self.nombre_actual}»", COLOR_LUZ
        return self.titulo_y_pie_editar(donde)

    def titulo_y_pie_editar(self, donde):
        if self.modo == "vacio":
            return "VISTA PREVIA", "Todavía no hay archivos", "Suéltalos aquí", COLOR_TEXTO_GRIS
        if self.modo != "un_pdf":
            n = len(self.archivos)
            preparando = sum(self.estado_vista(a) == "preparando" for a in self.archivos)
            if preparando:
                donde = f"Preparando la vista previa {preparando}  ·  {donde}"
            if self.unir():
                return "ASÍ QUEDARÁ  ·  1 PDF", f"{self.archivos[0].stem} (unido).pdf", f"{n} archivos en este orden  ·  {donde}", COLOR_LUZ
            return f"ASÍ QUEDARÁ  ·  {n} PDF", f"{n} PDF nuevo{'s' if n != 1 else ''}", f"Uno por archivo  ·  {donde}", COLOR_LUZ
        nombre = self.archivos[0].stem
        elegidas = self.elegidas()
        if self.accion == "rotar":
            girados = len(self.paginas_giradas())
            if not girados:
                return "ASÍ QUEDARÁ", "Usa ⟲ ⟳ a la izquierda para girar", donde, COLOR_TEXTO_GRIS
            return "ASÍ QUEDARÁ", f"{nombre} (rotado).pdf", f"{girados} de {self.paginas} páginas giradas  ·  {donde}", COLOR_LUZ
        if self.accion == "dividir":
            if self.cada_una:
                return "ASÍ QUEDARÁ", f"{self.paginas} PDF, uno por página", f"en la carpeta «{nombre} (páginas)»", COLOR_LUZ
            if elegidas:
                return "ELIGE LAS PÁGINAS", f"{nombre} (páginas {texto_de_paginas(elegidas)}).pdf", f"{len(elegidas)} páginas  ·  {donde}", COLOR_LUZ
            return "ELIGE LAS PÁGINAS", "Toca las que quieres sacar", donde, COLOR_TEXTO_GRIS
        if self.accion == "quitar":
            if elegidas:
                quedan = self.paginas - len(elegidas)
                return "ELIGE LAS QUE SOBRAN", f"{nombre} (sin páginas {texto_de_paginas(elegidas)}).pdf", \
                    f"Quedan {quedan} página{'s' if quedan != 1 else ''}  ·  {donde}", COLOR_LUZ
            return "ELIGE LAS QUE SOBRAN", "Toca las que quieres quitar", donde, COLOR_TEXTO_GRIS
        if self.accion == "ordenar":
            if self.orden_cambio():
                return "ARRASTRA PARA ORDENAR", f"{nombre} (ordenado).pdf", f"{self.paginas} páginas en el nuevo orden  ·  {donde}", COLOR_LUZ
            return "ARRASTRA PARA ORDENAR", "Arrastra las páginas", donde, COLOR_TEXTO_GRIS
        if self.accion == "firma":
            if self.firma_lugar:
                return "ASÍ QUEDARÁ", f"{nombre} (firmado).pdf", f"Firma en la página {self.firma_lugar[0] + 1}  ·  {donde}", COLOR_LUZ
            if self.firma_imagen() is not None:
                return "TOCA DÓNDE VA TU FIRMA", "Toca dónde va", donde, COLOR_TEXTO_GRIS
            return "ASÍ QUEDARÁ", "Primero haz tu firma", donde, COLOR_TEXTO_GRIS
        if self.accion == "ligero":
            return "ASÍ QUEDARÁ", f"{nombre} (ligero).pdf", f"{NIVELES_TEXTO[self.nivel][1]}  ·  {donde}", COLOR_LUZ
        if self.accion == "imagenes":
            return "ASÍ QUEDARÁ", f"{self.paginas} imágenes PNG", f"en la carpeta «{nombre} (imágenes)»", COLOR_LUZ
        if self.accion == "contrasena":
            if self.protegido:
                return "ASÍ QUEDARÁ", f"{nombre} (sin contraseña).pdf", f"Se abrirá sin clave  ·  {donde}", COLOR_LUZ
            return "ASÍ QUEDARÁ", f"{nombre} (protegido).pdf", "Pedirá la clave al abrir", COLOR_LUZ
        return "VISTA PREVIA", self.archivos[0].name, "Elige qué hacer", COLOR_TEXTO_GRIS

    def pintar_vista(self, pintor):
        vista = self.rect_vista()
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_VENTANILLA_PANEL)
        pintor.drawRoundedRect(vista, 18, 18)
        titulo, nombre, detalle, color = self.titulo_y_pie()
        pintor.setFont(self.fuente_etiqueta)
        pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(QPointF(vista.left() + 18, vista.top() + 24), titulo)

        area = self.area_paginas()
        pintor.save()
        pintor.setClipRect(area.adjusted(-12, -4, 12, 2 if (self.con_resultado_abajo() or self.ancho_contenido > area.width()) else 12),Qt.IntersectClip)
        if self.modo == "vacio":
            self.pintar_vista_vacia(pintor, area)
        elif self.modo == "un_pdf" and self.accion == "contrasena" and self.paso != "listo":
            self.pintar_vista_contrasena(pintor, area)
        else:
            que, fuente, _ = self.lo_que_se_ve()
            if que == "paginas":
                self.pintar_paginas(pintor, area, fuente)
            else:
                self.pintar_archivos(pintor, area, fuente)
        pintor.restore()
        self.pintar_barra_lateral(pintor, area, vista)
        self.pintar_firma_en_pagina(pintor, area)
        self.pintar_barra_zoom(pintor)
        self.pintar_numero_de_pagina(pintor, area)
        if self.con_resultado_abajo():
            self.pintar_resultado_dividir(pintor, QRectF(area.left(), area.bottom() + 8, area.width(), 122))

        # Pie: el archivo que va a salir (o que salió)
        y = vista.bottom() - 46
        if self.paso == "trabajando":
            avance = self.avance_visual / max(1, len(self.en_trabajo))
            barra = QRectF(vista.left() + 18, y - 12, vista.width() - 36, 4)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_LINEA)
            pintor.drawRoundedRect(barra, 2, 2)
            pintor.setBrush(COLOR_LUZ)
            pintor.drawRoundedRect(QRectF(barra.left(), barra.top(), barra.width() * avance, 4), 2, 2)
        else:
            pintor.setPen(QPen(COLOR_LINEA, 1))
            pintor.drawLine(QPointF(vista.left() + 16, y - 10), QPointF(vista.right() - 16, y - 10))
        pintar_icono(pintor, "doc", QPointF(vista.left() + 30, y + 14), 1.0, color)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        ancho = int(vista.width() - 70)
        pintor.drawText(QPointF(vista.left() + 50, y + 12), pintor.fontMetrics().elidedText(nombre, Qt.ElideMiddle, ancho))
        pintor.setFont(self.fuente_chica)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QPointF(vista.left() + 50, y + 28), pintor.fontMetrics().elidedText(detalle, Qt.ElideMiddle, ancho))

    def pintar_barra_lateral(self, pintor, area, vista):
        """Si no cabe todo: barritas (abajo y/o a la derecha) y, en modo hojas, 'Páginas 1–12 de 80' arriba."""
        sobra_alto = self.alto_contenido > area.height() + 2
        sobra_ancho = self.ancho_contenido > area.width() + 2
        if not (sobra_alto or sobra_ancho):
            return
        que, fuente, cantidad = self.lo_que_se_ve()
        cantidad = cantidad if que == "paginas" else len(fuente)
        if self.vista == "hojas":
            visibles = [i for i, rect in self.lugares(area, cantidad, fuente) if rect.intersects(area)]
            if visibles:
                pintor.setFont(self.fuente_etiqueta)
                pintor.setPen(COLOR_TEXTO_GRIS)
                texto = f"{min(visibles) + 1}–{max(visibles) + 1} DE {cantidad}"
                derecha = self.rect_barra_zoom().left() - 10 if self.muestra_zoom() else vista.right() - 18
                pintor.drawText(QRectF(vista.left(), vista.top() + 12, derecha - vista.left(), 16), Qt.AlignRight | Qt.AlignVCenter, texto)
        pintor.setPen(Qt.NoPen)
        if sobra_alto:
            riel = QRectF(area.right() + 10, area.top(), 4, area.height())
            maximo = max(1.0, self.alto_contenido - area.height())
            alto = max(24.0, riel.height() * area.height() / self.alto_contenido)
            y = riel.top() + (riel.height() - alto) * limitar(self.desplazamiento_mostrado / maximo, 0, 1)
            pintor.setBrush(COLOR_LINEA)
            pintor.drawRoundedRect(riel, 2, 2)
            pintor.setBrush(COLOR_TEXTO_GRIS)
            pintor.drawRoundedRect(QRectF(riel.left(), y, 4, alto), 2, 2)
        if sobra_ancho:
            riel = QRectF(area.left(), area.bottom() + 3, area.width(), 4)
            maximo = max(1.0, self.ancho_contenido - area.width())
            ancho = max(24.0, riel.width() * area.width() / self.ancho_contenido)
            x = riel.left() + (riel.width() - ancho) * limitar(self.desplazamiento_x_mostrado / maximo, 0, 1)
            pintor.setBrush(COLOR_LINEA)
            pintor.drawRoundedRect(riel, 2, 2)
            pintor.setBrush(COLOR_TEXTO_GRIS)
            pintor.drawRoundedRect(QRectF(x, riel.top(), ancho, 4), 2, 2)

    def pintar_numero_de_pagina(self, pintor, area):
        """Modo lectura: 'Página 3 de 926' flotando abajo (la hoja que está en medio de la vista)."""
        que, fuente, cantidad = self.lo_que_se_ve()
        if self.vista != "lectura" or que != "paginas" or not cantidad or self.crece < 1:
            return
        medio = area.center().y()
        lugares = self.lugares(area, cantidad, fuente)
        actual = min(lugares, key=lambda lugar: 0 if lugar[1].top() <= medio <= lugar[1].bottom()
                     else min(abs(lugar[1].top() - medio), abs(lugar[1].bottom() - medio)))[0]
        texto = f"Página {actual + 1} de {cantidad}"
        pintor.save()
        pintor.setFont(self.fuente_negrita)
        ancho = pintor.fontMetrics().horizontalAdvance(texto) + 28
        pastilla = QRectF(area.center().x() - ancho / 2, area.bottom() - 34, ancho, 26)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(20, 22, 28, 215))
        pintor.drawRoundedRect(pastilla, 13, 13)
        pintor.setPen(QColor("white"))
        pintor.drawText(pastilla, Qt.AlignCenter, texto)
        pintor.restore()

    def aparece(self, i):
        """Las páginas aparecen una por una (0 -> 1)."""
        return suave((self.ms_vista / 1000 - 0.04 * min(i, 12)) / 0.3)

    def pintar_paginas(self, pintor, area, documento):
        es_el_pdf = self.modo == "un_pdf" and not (self.paso == "listo" and self.creados)
        accion = self.accion if es_el_pdf else None
        eligiendo = self.paso == "editar" and (accion in ("rotar", "quitar") or (accion == "dividir" and not self.cada_una))
        marcadas = self.elegidas() if accion in SE_ELIGEN_PAGINAS else set()
        lugares = self.paginas_en_vista()
        arrastrada = self.arrastre["pagina"] if (self.arrastre and self.arrastre["empezo"]) else None
        for posicion, (pagina, rect) in enumerate(lugares):
            if accion == "ordenar":                     # en ordenar las páginas se deslizan a su lugar
                anterior = self.posiciones.get(pagina, rect.topLeft())
                rect = QRectF(anterior + (rect.topLeft() - anterior) * 0.3, rect.size())
                self.posiciones[pagina] = rect.topLeft()
            if pagina == arrastrada:
                continue
            if not rect.adjusted(-20, -20, 20, 40).intersects(area):   # fuera de la vista: no se dibuja
                continue
            elegida = (pagina in marcadas) if eligiendo else None
            opacidad = 0.45 if (accion == "dividir" and eligiendo and marcadas and not elegida) else 1.0
            insignia, listo, resalte, tachada = None, False, False, False
            if self.paso == "editar" and accion == "imagenes":
                insignia = "PNG"
            elif self.paso == "editar" and accion == "dividir" and self.cada_una:
                insignia = f"PDF {pagina + 1}"
            elif accion == "ordenar" and pagina != posicion and self.paso != "listo":
                insignia = f"{posicion + 1}º"
            if accion == "quitar" and pagina in marcadas:
                tachada = True
                elegida = None
            if self.paso == "trabajando" and es_el_pdf:   # la vista enseña qué página se está trabajando
                estado = self.estado_en_trabajo(pagina)
                if estado is None:
                    opacidad = 0.3
                elif estado == "listo":
                    listo = accion != "quitar"
                    if accion == "quitar":
                        opacidad = 0.12                      # las quitadas se van desvaneciendo
                elif estado == "ahora":
                    resalte = True
                else:
                    opacidad = 0.55
            angulo = self.angulos_mostrados.get(pagina, 0.0) if accion == "rotar" else 0.0
            a = self.aparece(posicion)
            lado = max(rect.width(), rect.height()) / 0.68
            etiqueta = None if self.vista == "lectura" else (f"Página {pagina + 1}" if rect.width() >= 80 else str(pagina + 1))
            self.pintar_hoja(pintor, rect.center(), lado,
                             self.miniatura_pagina(documento, pagina, lado) if documento is not None else None,
                             angulo, a * opacidad, elegida, self.zona_bajo_mouse == f"pagina_{pagina}" or resalte,
                             insignia, etiqueta, candado=documento is None and self.protegido,
                             listo=listo, resalte=resalte, tachada=tachada,
                             rect=rect.translated(0, (1 - a) * 14 - (5 if elegida else 0)))
        if arrastrada is not None:                        # la que llevas con el mouse, encima de todo
            rect = next((r for p, r in lugares if p == arrastrada), QRectF(0, 0, 120, 160))
            rect = QRectF(self.arrastre["punto"] - QPointF(rect.width() / 2, rect.height() / 2), rect.size())
            lado = max(rect.width(), rect.height()) / 0.68
            pintor.save()
            pintor.translate(self.arrastre["punto"])
            pintor.scale(1.08, 1.08)
            pintor.translate(-self.arrastre["punto"])
            self.pintar_hoja(pintor, rect.center(), lado, self.miniatura_pagina(documento, arrastrada, lado),
                             -3, 0.95, None, True, None, None, rect=rect)
            pintor.restore()

    def pintar_archivos(self, pintor, area, rutas):
        unir = rutas is self.archivos and self.unir() and len(rutas) > 1
        for i, rect in self.lugares(area, len(rutas), rutas):
            if not rect.adjusted(-20, -20, 20, 40).intersects(area):
                continue
            lado = max(rect.width(), rect.height()) / 0.68
            ruta = rutas[i]
            estado = self.estado_archivo(i) if rutas is self.archivos else "listo"
            opacidad = self.aparece(i) * (0.4 if estado == "espera" and self.paso == "trabajando" else 1.0)
            if estado == "ahora":
                opacidad *= 0.7 + 0.3 * math.sin(self.tiempo * 6)
            tipo = "imagen" if ruta.suffix.lower() == ".png" else tipo_de_archivo(ruta)
            letras, color = INSIGNIAS.get(tipo, ("", (90, 90, 100)))
            etiqueta = ruta.name
            vista = self.estado_vista(ruta) if rutas is self.archivos else None
            if vista == "preparando":                  # mientras se prepara: la hoja respira
                opacidad *= 0.55 + 0.25 * math.sin(self.tiempo * 4)
                etiqueta = "Preparando vista previa"
            elif vista == "lista" and self.documento_vista(ruta) is not None:
                paginas = self.documento_vista(ruta).pageCount()
                etiqueta = f"{ruta.name}  ·  {paginas} pág{'s' if paginas != 1 else ''}"
            self.pintar_hoja(pintor, rect.center(), lado, self.miniatura_archivo(ruta, lado), 0, opacidad, None, False,
                            letras if rutas is self.archivos else None, (f"{i + 1}. " if unir else "") + etiqueta,
                            listo=estado == "listo" and self.paso == "trabajando", color_insignia=color,
                            resalte=estado == "ahora", rect=rect)

    def pintar_hoja(self, pintor, centro, lado, imagen, angulo=0, opacidad=1.0, elegida=None, encima=False,
                    insignia=None, etiqueta=None, candado=False, listo=False, color_insignia=None, resalte=False, tachada=False,
                    rect=None):
        """Una página (o archivo). Con 'rect': justo en ese rectángulo (con su forma real).
        Sin 'rect': dentro de un cuadro de 'lado' x 'lado'."""
        if rect is not None:
            centro, ancho, alto, subir = rect.center(), rect.width(), rect.height(), 0.0
            if angulo:                                  # girando: se encoge lo justo para caber en su lugar
                coseno, seno = abs(math.cos(math.radians(angulo))), abs(math.sin(math.radians(angulo)))
                cabe = min(1.0, ancho / (ancho * coseno + alto * seno), alto / (ancho * seno + alto * coseno))
                ancho, alto = ancho * cabe, alto * cabe
        else:
            caja = lado * 0.68
            proporcion = imagen.height() / max(1, imagen.width()) if imagen is not None else 1.35
            alto, ancho = (caja, caja / proporcion) if proporcion >= 1 else (caja * proporcion, caja)
            subir = lado * 0.06
        pintor.save()
        pintor.setOpacity(pintor.opacity() * opacidad * (0.55 if tachada else 1.0))
        pintor.translate(centro + QPointF(0, -subir))
        if encima:
            pintor.scale(1.04, 1.04)
        pintor.rotate(angulo)
        hoja = QRectF(-ancho / 2, -alto / 2, ancho, alto)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 60))
        pintor.drawRoundedRect(hoja.translated(0, 3), 4, 4)
        forma = QPainterPath()
        forma.addRoundedRect(hoja, 4, 4)
        if imagen is not None:
            pintor.save()
            pintor.setClipPath(forma, Qt.IntersectClip)
            pintor.drawImage(hoja, imagen)
            pintor.restore()
        elif candado:
            pintor.setBrush(COLOR_BOTON)
            pintor.drawPath(forma)
            pintar_icono(pintor, "candado", QPointF(0, 0), 2.0, COLOR_TEXTO_GRIS)
        else:                                          # hoja en blanco con renglones (Word, Excel... o cargando)
            pintor.setBrush(QColor(255, 255, 255))
            pintor.drawPath(forma)
            margen = ancho * 0.14
            pintor.setBrush(QColor(205, 209, 216))
            renglon = hoja.top() + margen
            for k in range(8):
                if renglon > hoja.bottom() - margen:
                    break
                largo = (ancho - 2 * margen) * (0.5 if k == 0 else (0.65 if k % 4 == 3 else 1.0))
                pintor.drawRoundedRect(QRectF(hoja.left() + margen, renglon, largo, alto * 0.03), 1, 1)
                renglon += alto * 0.09
        if elegida is not None:
            pintor.setBrush(Qt.NoBrush)
            pintor.setPen(QPen(COLOR_LUZ if elegida else con_transparencia(COLOR_TEXTO_GRIS, 90), 2.4 if elegida else 1))
            pintor.drawRoundedRect(hoja.adjusted(-4, -4, 4, 4), 7, 7)
            marca = QPointF(hoja.right() - 2, hoja.top() + 2)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_LUZ if elegida else COLOR_BOTON_ENCIMA)
            pintor.drawEllipse(marca, 9, 9)
            if elegida:
                lapiz = QPen(COLOR_SOBRE_LUZ, 2)
                lapiz.setCapStyle(Qt.RoundCap)
                pintor.setPen(lapiz)
                pintor.drawLine(marca + QPointF(-4, 0), marca + QPointF(-1, 3))
                pintor.drawLine(marca + QPointF(-1, 3), marca + QPointF(4, -3))
        if tachada:                                    # quitar: marco rojo y una X grande
            pintor.setBrush(con_transparencia(COLOR_ROJO, 40))
            pintor.setPen(QPen(COLOR_ROJO, 2.4))
            pintor.drawRoundedRect(hoja.adjusted(-4, -4, 4, 4), 7, 7)
            lapiz = QPen(COLOR_ROJO, max(3.0, ancho * 0.05))
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            d = min(ancho, alto) * 0.25
            pintor.drawLine(QPointF(-d, -d), QPointF(d, d))
            pintor.drawLine(QPointF(-d, d), QPointF(d, -d))
        if resalte:                                     # la página que se está trabajando ahora
            pintor.setBrush(Qt.NoBrush)
            pintor.setPen(QPen(con_transparencia(COLOR_LUZ, int(150 + 100 * math.sin(self.tiempo * 9))), 3))
            pintor.drawRoundedRect(hoja.adjusted(-5, -5, 5, 5), 8, 8)
        if insignia:
            pintor.setFont(self.fuente_etiqueta)
            ancho_insignia = pintor.fontMetrics().horizontalAdvance(insignia) + 12
            rect = QRectF(hoja.right() - ancho_insignia + 6, hoja.bottom() - 14, ancho_insignia, 18)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(QColor(*color_insignia) if color_insignia else COLOR_LUZ)
            pintor.drawRoundedRect(rect, 6, 6)
            pintor.setPen(QColor("white") if color_insignia else COLOR_SOBRE_LUZ)
            pintor.drawText(rect, Qt.AlignCenter, insignia)
        if listo:
            marca = QPointF(hoja.right() - 2, hoja.top() + 2)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_VERDE)
            pintor.drawEllipse(marca, 9, 9)
            lapiz = QPen(QColor("white"), 2)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawLine(marca + QPointF(-4, 0), marca + QPointF(-1, 3))
            pintor.drawLine(marca + QPointF(-1, 3), marca + QPointF(4, -3))
        pintor.restore()
        if etiqueta:
            pintor.save()
            pintor.setOpacity(pintor.opacity() * opacidad)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(COLOR_ROJO if tachada else COLOR_TEXTO_SUAVE)
            if rect is not None:
                debajo = QRectF(rect.left() - 12, rect.bottom() + 4, rect.width() + 24, 16)
            else:
                debajo = QRectF(centro.x() - lado / 2 + 4, centro.y() + lado * 0.32, lado - 8, 16)
            texto = "Se quita" if tachada else etiqueta
            pintor.drawText(debajo, Qt.AlignCenter, pintor.fontMetrics().elidedText(texto, Qt.ElideMiddle, int(debajo.width())))
            pintor.restore()

    def pintar_resultado_dividir(self, pintor, rect):
        pintor.setFont(self.fuente_etiqueta)
        pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(QPointF(rect.left() + 2, rect.top() + 8), "RESULTADO")
        centro = QPointF(rect.center().x(), rect.top() + 66)
        elegidas = sorted(self.elegidas())
        if not elegidas:
            pintor.setFont(self.fuente_chica)
            pintor.drawText(QRectF(rect.left(), rect.top() + 20, rect.width(), 90), Qt.AlignCenter, "Aquí aparecerá tu PDF nuevo")
            return
        muestra = elegidas[-3:]
        for k, i in enumerate(muestra):
            desfase = (k - (len(muestra) - 1) / 2)
            self.pintar_hoja(pintor, centro + QPointF(desfase * 14, desfase * -3), 120,
                             self.miniatura_pagina(self.documento, i, 120), desfase * 5)
        insignia = QRectF(centro.x() + 30, centro.y() - 46, 0, 20)
        pintor.setFont(self.fuente_etiqueta)
        texto = texto_de_paginas(elegidas)
        insignia.setWidth(pintor.fontMetrics().horizontalAdvance(texto) + 18)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_LUZ)
        pintor.drawRoundedRect(insignia, 10, 10)
        pintor.setPen(COLOR_SOBRE_LUZ)
        pintor.drawText(insignia, Qt.AlignCenter, texto)

    def pintar_vista_contrasena(self, pintor, area):
        centro = area.center()
        lado = min(area.width(), area.height()) * 0.95
        self.pintar_hoja(pintor, centro, lado, self.miniatura_pagina(self.documento, 0, lado) if self.documento else None,
                        -3, self.aparece(0), candado=self.protegido)
        candado = centro + QPointF(lado * 0.2, lado * 0.16)
        latido = 1 + 0.04 * math.sin(self.tiempo * 3)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(COLOR_LUZ, 55))
        pintor.drawEllipse(candado, 40 * latido, 40 * latido)
        pintor.setBrush(COLOR_LUZ)
        pintor.drawRoundedRect(QRectF(candado.x() - 20, candado.y() - 6, 40, 32), 7, 7)
        lapiz = QPen(COLOR_LUZ, 6)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        pintor.setBrush(Qt.NoBrush)
        abierto = 9 if self.protegido else 0           # quitar contraseña: el candado se ve abierto
        pintor.drawArc(QRectF(candado.x() - 13 + abierto, candado.y() - 26 - abierto, 26, 34), 0, 180 * 16)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_SOBRE_LUZ)
        pintor.drawEllipse(candado + QPointF(0, 8), 4, 4)

    def pintar_vista_vacia(self, pintor, area):
        zona = area.adjusted(10, 10, -10, -10)
        encima = self.zona_bajo_mouse == "agregar_vista"
        pintor.setPen(QPen(COLOR_LUZ if encima else COLOR_LINEA, 1.5, Qt.DashLine))
        pintor.setBrush(con_transparencia(COLOR_LUZ, 18) if encima else Qt.NoBrush)
        pintor.drawRoundedRect(zona, 16, 16)
        pintar_icono(pintor, "doc", zona.center() + QPointF(0, -16), 2.2, COLOR_LUZ if encima else COLOR_TEXTO_GRIS)
        pintor.setFont(self.fuente)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(zona.left(), zona.center().y() + 14, zona.width(), 20), Qt.AlignCenter, "Suelta tus archivos o haz clic")

    def pintar_soltar(self, pintor):
        c = self.tarjeta().adjusted(10, 10, -10, -10)
        pintor.setPen(QPen(COLOR_LUZ, 2, Qt.DashLine))
        pintor.setBrush(con_transparencia(COLOR_VENTANILLA_FONDO, 220))
        pintor.drawRoundedRect(c, 18, 18)
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(COLOR_LUZ)
        pintor.drawText(c, Qt.AlignCenter, "Suéltalos y los agrego")
