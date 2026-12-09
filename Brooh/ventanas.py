"""Las ventanas de vidrio de Brooh: la base (VentanaPintada), el Manual y los Ajustes.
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
from materiales import *
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema


# ==================================================================
#  VENTANAS DE BROOH: Ajustes y Políticas (mismo estilo de vidrio 3D)
# ==================================================================
ESCALAS = [("pequeno", "Pequeño", 0.85), ("estandar", "Estándar", 1.0), ("grande", "Grande", 1.25), ("ultra", "Ultra", 1.5)]
POLITICAS_VERSION = "2026-12-08"                 # avisos de versión nueva (se piden otra vez)
URL_POLITICAS = "https://github.com/AlanMartinezzzz/MyBrooh/blob/main/docs/politicas.md"
URL_REPORTAR = "https://github.com/AlanMartinezzzz/MyBrooh/issues/new"
URL_VERSIONES_WEB = "https://github.com/AlanMartinezzzz/MyBrooh/releases"
URL_SEGURIDAD = "https://github.com/AlanMartinezzzz/MyBrooh/blob/main/SECURITY.md"


def factor_de_escala(clave):
    return next((f for c, _, f in ESCALAS if c == clave), 1.0)


ARGUMENTO_APARIENCIA = "--abrir-apariencia"   # al reiniciar por un estilo nuevo: abre Ajustes → Apariencia


def reiniciar_brooh(extra=()):
    """Cierra Brooh y lo vuelve a abrir (para aplicar el tamaño o el estilo nuevo).
    extra: argumentos para el Brooh nuevo (por ejemplo ARGUMENTO_APARIENCIA)."""
    # Los de un solo uso no se heredan: el Brooh nuevo no debe esperar al escritorio ni reabrir Ajustes otra vez
    argumentos = [a for a in sys.argv[1:] if a not in (ARGUMENTO_INICIO_WINDOWS, ARGUMENTO_APARIENCIA)] + list(extra)
    if getattr(sys, "frozen", False):
        QProcess.startDetached(sys.executable, argumentos)
    else:
        QProcess.startDetached(sys.executable, [str(ARCHIVO_PRINCIPAL)] + argumentos)
    QApplication.quit()


class VentanaPintada(QWidget):
    """Base de las ventanas de Brooh: tarjeta de vidrio con sombra, encabezado para arrastrarla, ✕ para cerrar,
    y botones que se iluminan, se hunden al presionarlos y hacen "pop" al soltarlos."""
    ANCHO, ALTO, TITULO = 600, 420, ""

    def __init__(self, brooh):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        siempre_visible_en_mac(self)
        self.setMouseTracking(True)
        self.brooh = brooh
        self.setFixedSize(self.ANCHO + 40, self.ALTO + 40)
        self.encima = self.presionado = None
        self.arrastre = None
        self.rebote = {}
        self.k = 0.0                                   # animación de entrada
        self.fuente = fuente("texto", 10)                 # las letras del estilo (temas.py → fuente())
        self.fuente_chica = fuente("texto", 9)
        self.fuente_negrita = fuente("texto", 10, QFont.DemiBold)
        self.fuente_titulo = fuente("titulo", 14, QFont.Bold)
        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self.paso)
        self.reloj.start(MS_POR_PASO)

    def tarjeta(self):
        return QRectF(20, 16, self.ANCHO, self.ALTO)

    def mostrar(self):
        pantalla = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        area = pantalla.availableGeometry()
        self.move(area.center().x() - self.width() // 2, area.center().y() - self.height() // 2)
        self.k = 0.0
        self.show()
        self.raise_()
        self.activateWindow()
        traer_brooh_al_frente()

    def paso(self):
        self.k += (1.0 - self.k) * 0.22
        for zona in list(self.rebote):
            self.rebote[zona] *= 0.86
            if self.rebote[zona] < 0.02:
                del self.rebote[zona]
        self.update()

    def zonas(self):
        t = self.tarjeta()
        return {"cerrar": QRectF(t.right() - 42, t.top() + 14, 26, 26)}

    def zona_en(self, punto):
        return next((z for z, r in self.zonas().items() if r.contains(punto)), None)

    def mousePressEvent(self, evento):
        if evento.button() != Qt.LeftButton:
            return
        self.presionado = self.zona_en(evento.position())
        if self.presionado is None and evento.position().y() < self.tarjeta().top() + 52:
            self.arrastre = evento.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, evento):
        if self.arrastre is not None:
            self.move(evento.globalPosition().toPoint() - self.arrastre)
            return
        self.encima = self.zona_en(evento.position())
        self.setCursor(Qt.PointingHandCursor if self.encima else Qt.ArrowCursor)

    def mouseReleaseEvent(self, evento):
        if self.arrastre is not None:
            self.arrastre = None
            return
        zona = self.zona_en(evento.position())
        if zona and zona == self.presionado:
            self.rebote[zona] = 1.0
            self.brooh.sonar(self.sonido_de(zona))
            self.al_tocar(zona, evento.position())
        self.presionado = None

    def keyPressEvent(self, evento):
        if evento.key() == Qt.Key_Escape:
            self.al_tocar("cerrar", QPointF())

    def sonido_de(self, zona):
        return "tic" if zona.startswith("sec=") or "=" in zona else "clic"

    def al_tocar(self, zona, punto):
        if zona == "cerrar":
            self.close()

    # --- dibujo común ---
    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        t = self.tarjeta()
        k = suave(limitar(self.k))
        pintor.setOpacity(k)
        c = t.center()
        pintor.translate(c)
        pintor.scale(0.96 + 0.04 * k, 0.96 + 0.04 * k)
        pintor.translate(-c)
        pintor.setPen(Qt.NoPen)
        radio = RADIO_VENTANA.get(MATERIAL_ACTUAL, 22)
        if pintar_superficie(pintor, t, radio, "ventana") is None:   # Estándar: el vidrio de siempre
            for i in range(12, 0, -1):                       # sombra suave (ventana que flota)
                pintor.setBrush(QColor(0, 0, 0, 7))
                pintor.drawRoundedRect(t.adjusted(-i, -i + 6, i, i + 8), 22 + i, 22 + i)
            arriba, abajo = fondo_ventanas()
            cuerpo = QLinearGradient(t.topLeft(), t.bottomLeft())
            cuerpo.setColorAt(0, QColor(*arriba))
            cuerpo.setColorAt(1, QColor(*abajo))
            pintor.setBrush(cuerpo)
            pintor.setPen(QPen(color_ventana("vidrio", 22), 1))
            pintor.drawRoundedRect(t, 22, 22)
            pintor.setPen(QPen(color_ventana("vidrio", 34), 1))
            pintor.drawLine(QPointF(t.left() + 28, t.top() + 1), QPointF(t.right() - 28, t.top() + 1))
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(color_ventana("texto"))
        pintor.drawText(QRectF(t.left() + 24, t.top() + 12, 400, 30), Qt.AlignLeft | Qt.AlignVCenter, self.TITULO)
        cerrar = self.zonas()["cerrar"]
        pintor.setPen(Qt.NoPen)
        color_x = pintar_boton_material(pintor, QRectF(cerrar.center().x() - 13, cerrar.center().y() - 13, 26, 26),
                                        encima=self.encima == "cerrar", redondo=True)
        if color_x is None:
            pintor.setBrush(color_ventana("vidrio", 30 if self.encima == "cerrar" else 12))
            pintor.drawEllipse(cerrar.center(), 13, 13)
        lapiz = QPen(color_x or color_ventana("texto"), 1.6)
        lapiz.setCapStyle(Qt.RoundCap)
        pintor.setPen(lapiz)
        for dx, dy in ((-4, -4), (-4, 4)):
            pintor.drawLine(cerrar.center() + QPointF(dx, dy), cerrar.center() - QPointF(dx, dy))
        forma = QPainterPath()                              # Abismo y Ruinas: motas o luciérnagas en el fondo
        forma.addRoundedRect(t, radio, radio)
        pintar_ambiente(pintor, t, time.monotonic(), forma)
        self.pintar_contenido(pintor)

    def pintar_contenido(self, pintor):
        pass

    def boton(self, pintor, rect, texto, zona, principal=False, color=None):
        """Botón con relieve: se ilumina, se hunde al presionarlo y hace pop al soltarlo."""
        encima = self.encima == zona
        presionado = encima and self.presionado == zona
        pop = self.rebote.get(zona, 0.0)
        pintor.save()
        c = rect.center()
        escala = 0.96 if presionado else 1 + 0.07 * math.sin(pop * math.pi) * pop
        pintor.translate(c.x(), c.y() + (1.2 if presionado else 0))
        pintor.scale(escala, escala)
        pintor.translate(-c.x(), -c.y())
        pintor.setPen(Qt.NoPen)
        color_texto = None if color else pintar_boton_material(pintor, rect, RADIO_BOTON_MATERIAL.get(MATERIAL_ACTUAL),
                                                               encima, presionado, principal=principal)
        if color_texto is not None:                      # un estilo con su propio material (Relieve, Analógico...)
            pintor.setFont(self.fuente_negrita if principal else self.fuente)
            pintor.setPen(color_texto)
            pintor.drawText(rect, Qt.AlignCenter, texto)
            pintor.restore()
            return
        if not presionado:
            pintor.setBrush(QColor(0, 0, 0, 70))
            pintor.drawRoundedRect(rect.translated(0, 1.4), rect.height() / 2, rect.height() / 2)
        base = color or (COLOR_LUZ if principal else color_ventana("vidrio", 30))
        relieve = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        if principal or color:
            relieve.setColorAt(0, base.lighter(118 if encima else 108))
            relieve.setColorAt(1, base.darker(122))
        else:
            relieve.setColorAt(0, color_ventana("vidrio", 44 if encima else 30))
            relieve.setColorAt(1, color_ventana("vidrio", 14))
        pintor.setBrush(relieve)
        pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
        pintor.setPen(QPen(color_ventana("vidrio", 70 if (principal or color) else 30), 0.8))
        pintor.drawLine(QPointF(rect.left() + rect.height() / 2, rect.top() + 0.8),
                        QPointF(rect.right() - rect.height() / 2, rect.top() + 0.8))
        pintor.setFont(self.fuente_negrita if principal else self.fuente)
        pintor.setPen(COLOR_SOBRE_LUZ if (principal or color) else color_ventana("texto"))
        pintor.drawText(rect, Qt.AlignCenter, texto)
        pintor.restore()

    def interruptor(self, pintor, rect, activo, zona):
        """El mismo interruptor 3D de Brooh, dibujado más grande (se hizo para 24×13)."""
        pintor.save()
        pintor.translate(rect.topLeft())
        pintor.scale(rect.width() / 24, rect.height() / 13)
        self.brooh.pintar_interruptor(pintor, QRectF(0, 0, 24, 13), activo, "aj_" + zona)
        pintor.restore()

    def segmentos(self, pintor, rect, opciones, elegida, prefijo):
        """Un control con canal hundido; la opción elegida "sale" con luz."""
        pintor.setPen(Qt.NoPen)
        radio = RADIO_BOTON_MATERIAL.get(MATERIAL_ACTUAL, rect.height() / 2) or rect.height() / 2
        if not pintar_pozo(pintor, rect, min(radio, rect.height() / 2)):
            pintor.setBrush(color_ventana("canal"))
            pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
        ancho = rect.width() / len(opciones)
        for i, (valor, texto) in enumerate(opciones):
            celda = QRectF(rect.left() + i * ancho + 2, rect.top() + 2, ancho - 4, rect.height() - 4)
            zona = f"{prefijo}={valor}"
            color_elegida = pintar_opcion_elegida(pintor, celda) if valor == elegida else None
            if color_elegida is not None:
                pass
            elif valor == elegida:
                pintor.setBrush(QColor(0, 0, 0, 60))
                pintor.drawRoundedRect(celda.translated(0, 1), celda.height() / 2, celda.height() / 2)
                relieve = QLinearGradient(celda.topLeft(), celda.bottomLeft())
                relieve.setColorAt(0, COLOR_LUZ.lighter(112))
                relieve.setColorAt(1, COLOR_LUZ.darker(120))
                pintor.setBrush(relieve)
                pintor.drawRoundedRect(celda, celda.height() / 2, celda.height() / 2)
            elif self.encima == zona:
                pintor.setBrush(color_ventana("vidrio", 22))
                pintor.drawRoundedRect(celda, celda.height() / 2, celda.height() / 2)
            pintor.setFont(self.fuente_negrita if valor == elegida else self.fuente_chica)
            if pintor.fontMetrics().horizontalAdvance(texto) > celda.width() - 6:   # no cabe (p. ej. «Analógico»)
                chica = QFont(self.fuente_chica)
                chica.setBold(valor == elegida)
                pintor.setFont(chica)
            pintor.setPen(color_elegida or (COLOR_SOBRE_LUZ if valor == elegida else color_ventana("suave")))
            pintor.drawText(celda, Qt.AlignCenter, texto)
            pintor.setPen(Qt.NoPen)


# ---------- El manual: un librito con todo lo que Brooh hace (y lo que usa de tu compu, y por qué) ----------
# Cada página: (título, [párrafos]). Un párrafo que empieza con "• " es una viñeta; con "» " es un subtítulo.
PAGINAS_MANUAL = [
    ("Hola, soy Brooh", [
        "Vivo arriba, en el centro de tu pantalla. Cuando duermo soy un pequeño trapecio con ojitos; "
        "a mis lados están mis islas (música, hoy, rendimiento y enfoque).",
        "» Para despertarme",
        "• Pasa el mouse por encima (o haz clic, si así lo elegiste en Ajustes).",
        "• Al despertar ves mi pantalla y abajo mi barra: PDF, enfoque, captura, IA, ajustes y apagar.",
        "• Me vuelvo a dormir solo cuando te alejas.",
        "» Este manual",
        "Usa las flechas ‹ › (o las del teclado) para pasar las hojas. Esc lo cierra.",
    ]),
    ("Las islas", [
        "Son tarjetitas junto a mí que te muestran cosas útiles sin abrir nada.",
        "• Música: la canción, controles y volumen (Spotify, Apple Music, YouTube…).",
        "• Hoy: la hora, la fecha y el clima de tu ciudad.",
        "• Rendimiento: cuánto trabaja tu compu (CPU, GPU, memoria y red).",
        "• Enfoque: aparece cuando estás en una sesión de concentración.",
        "» Ver más o menos",
        "Pasa el mouse por una isla: abajo sale una barrita con 3 botones (▪ ▪▪ ▪▪▪). "
        "El primero muestra lo mínimo y el último lo más completo: la isla crece y lo muestra todo.",
        "Toca la isla para extenderla. Enciéndelas o apágalas en Ajustes → Islas.",
    ]),
    ("Herramientas PDF", [
        "Dame archivos y te muestro solo lo que sirve para ellos.",
        "• Arrástralos sobre mí, o toca el botón PDF de mi barra y elígelos.",
        "• Convertir a PDF: Word, Excel, PowerPoint, texto e imágenes (sin instalar nada más).",
        "• Unir, separar, quitar u ordenar páginas, girar, hacerlo más ligero, pasarlo a imágenes, "
        "ponerle o quitarle contraseña, y firmar.",
        "• Primero ves el documento como para leer. Puedes cambiar a «Hojas» para verlas todas.",
        "» Tus archivos",
        "Nunca cambio el original: guardo uno nuevo junto a él (o donde elijas en Ajustes → PDF).",
    ]),
    ("Modo enfoque", [
        "Para concentrarte: solo eliges cuánto tiempo y tocas Empezar.",
        "• Usa − y +, la rueda del mouse o un tiempo rápido (25 min, 45 min, 1 h).",
        "• Las orillas de tu pantalla se iluminan con la luz de la hora.",
        "• Cada 15 minutos te cuido: respirar (te guío un minuto), tomar agua o estirarte.",
        "• Pausa, +5 min o Terminar desde la isla o desde mi pantalla.",
        "» El escudo",
        "Si abres TikTok, Shorts, reels o un juego durante la sesión, primero te aviso; si sigues ahí, "
        "cierro esa pestaña o minimizo el juego. Nunca cierro programas ni borro nada. "
        "Se apaga en Ajustes → Modo enfoque.",
    ]),
    ("Captura inteligente", [
        "Toca la tijera y la tarjeta Recortar. Me hago a un lado y arrastras sobre lo que quieras.",
        f"• Copiar texto: leo las letras de la imagen y las pegas donde quieras ({TECLA} + V).",
        "• Traducir: leo el texto y Brooh IA lo traduce (inglés ↔ español) y te explica las palabras difíciles.",
        "• Copiar imagen, guardarla o llevarla a PDF.",
        "• Esc cancela.",
        "» Copiado hace poco",
        "Abajo, «Copiado» guarda lo último que copiaste. Toca una línea para copiarla otra vez. "
        "Solo vive en la memoria: se borra al cerrarme.",
    ]),
    ("Brooh IA", [
        f"Toca el globo de chat de mi barra o presiona {ATAJO_IA}. Para hablarme: {ATAJO_IA_HABLAR}.",
        "• Es opcional: la primera vez te pregunto. Si dices que no, no descargo nada.",
        "• «Ábreme YouTube», «sube el volumen»: lo hago al instante. Si algo borra o cierra, te pregunto antes.",
        "• Pienso en tu PC con Ollama (gratis y privado). La nube (Gemini) es opcional y siempre te aviso.",
        "• Te escucho y te respondo con voz; tu voz no sale de tu PC. Cada respuesta dice LOCAL o NUBE.",
        "» Memoria",
        "Escribe «recuerda que …». En «Lo que sé de ti» ves, editas, exportas o borras todo; vive solo en tu PC.",
    ]),
    ("Maestro Brooh", [
        "Inglés en modo gamer: misiones, vidas, combo, XP y un jefe final.",
        "• Ábrelo desde Brooh IA (a la izquierda), el ícono de la bandeja o diciendo «quiero aprender inglés».",
        "• Elige tu clase: General o Ingeniería en Sistemas. Cambia los ejemplos y las palabras.",
        "• Cada misión: observa, descubre la regla (A B X Y), confirma y practica.",
        "• El jefe final es una conversación en inglés con la IA local (Ollama).",
        "» Sin IA también funciona",
        "Las lecciones vienen dentro de Brooh y la voz en inglés es la de tu sistema. La IA solo revisa tus frases "
        "libres y hace de jefe.",
    ]),
    ("Ajustes", [
        "Todo está ordenado en una ventana: General, Apariencia (estilo y tamaño), Islas, "
        "Vista de islas, Modo enfoque, PDF, Privacidad y Acerca de. También eliges el tipo de sonido.",
        "• Estilos: Estándar, Relieve, Analógico, Abismo y Ruinas. Cambian todo.",
        "• Tamaño: Pequeño, Estándar, Grande o Ultra, para leer mejor.",
    ]),
    ("Lo que uso de tu compu (1/2)", [
        "Quiero que te sientas seguro. Esto es todo lo que le pido a tu computadora y por qué:",
        "• Título de la ventana de adelante — solo durante el modo enfoque, para saber si es una distracción. "
        "No lo guardo ni lo envío.",
        "• Tu música (control de medios) — para mostrar la canción y que puedas pausar o cambiarla.",
        "• Volumen de la app de música — para subirlo o bajarlo desde la isla.",
        "• Uso de CPU, GPU, memoria y red — solo números, para la isla Rendimiento.",
        "• La pantalla — solo en el momento en que tú tocas Recortar.",
    ]),
    ("Lo que uso de tu compu (2/2)", [
        "• El portapapeles — para «Copiado». Solo en memoria.",
        "• Internet — para el clima (Open-Meteo, solo el nombre de tu ciudad) y, si pones tu clave, la nube de Brooh IA.",
        "• Iniciar con tu compu — solo si lo activas en Ajustes → General.",
        "• Tus archivos — solo los que tú me das para convertir o editar.",
        "» Permisos en Mac" if ES_MAC else "» Permisos en Windows",
        "Automatización (música y cerrar pestañas que distraen), Grabación de pantalla (solo para Captura) y "
        "Micrófono (solo si le hablas a Brooh IA). Se dan o se quitan en Ajustes del Sistema → Privacidad y "
        "seguridad." if ES_MAC else "En Windows no pido permisos de administrador. El micrófono se permite en "
        "Configuración → Privacidad y seguridad → Micrófono.",
    ]),
    ("Lo que NUNCA hago", [
        "• No tengo cuentas ni servidores: no subo tus datos a ningún lado.",
        "• No grabo tu pantalla ni lo que escribes.",
        "• No abro ni reviso tus archivos por mi cuenta.",
        "• No vendo ni comparto nada: no hay publicidad.",
        "• No cierro programas ni borro tu trabajo.",
        "• No instalo nada solo: las actualizaciones solo te las aviso.",
        "» Tus datos",
        "Viven en la carpeta .brooh de tu usuario. Ábrela en Ajustes → Privacidad; si la borras, "
        "empiezo de cero.",
    ]),
    ("Seguridad", [
        "• Descarga Brooh solo de su página oficial en GitHub.",
        "• Las acciones de Brooh IA solo pasan si tocas su botón. Revísalo antes.",
        "• Un documento o página no puede darle órdenes a Brooh: para él es solo texto.",
        "• Solo abro enlaces web normales (https). Nada de archivos ni programas raros.",
        "• Lo que descargo (voz, oído, PresentMon) lo reviso con su huella SHA-256.",
        "» Actualizaciones",
        "Una vez al día miro si hay versión nueva y te aviso. Nunca instalo nada solo. "
        "Ajustes → Acerca de Brooh: apagar el aviso, buscar ahora o abrir las novedades.",
        "» Reportar un fallo",
        "De forma privada, en GitHub → Security → Report a vulnerability.",
    ]),
    ("Trucos y ayuda", [
        "• Clic en la ✕ de una pantalla: me duermo.",
        "• No molestar (debajo de mí): no despierto solo ni mando avisos.",
        "• ▴ Enrollar: me escondo arriba y dejo solo una cejita.",
        f"• Si me pierdes: clic en mi ícono {DONDE_ESTA_EL_ICONO}.",
        "» ¿Algo falló?",
        "Cuéntanos en GitHub (Ajustes → Acerca de Brooh → Reportar). Es una beta: tu reporte me ayuda "
        "a mejorar para todos. ¡Gracias por usarme!",
    ]),
]


class VentanaManual(VentanaPintada):
    """El manual de Brooh como un libro: se abre con una animación, dos hojas a la vez y las hojas
    se doblan al pasar página (‹ › o las flechas del teclado). La primera hoja es el índice."""
    ANCHO, ALTO, TITULO = 780, 500, "Manual de Brooh"

    def __init__(self, brooh):
        super().__init__(brooh)
        self.paginas = [("Índice", [])] + PAGINAS_MANUAL
        self.pliego = 0                     # qué par de hojas se ve (0 = índice + bienvenida)
        self.giro = 1.0                     # 0..1 la hoja que se está doblando
        self.direccion = 1
        self.abre = 0.0                     # el libro abriéndose

    def mostrar(self):
        self.abre = 0.0
        super().mostrar()

    def paso(self):
        self.abre += (1.0 - self.abre) * 0.12
        if self.giro < 1.0:
            self.giro = min(1.0, self.giro + 0.075)
        super().paso()

    def pliegos(self):
        return (len(self.paginas) + 1) // 2

    def libro(self):
        t = self.tarjeta()
        return QRectF(t.left() + 22, t.top() + 54, t.width() - 44, t.height() - 104)

    def zonas(self):
        zonas = super().zonas()
        t, libro = self.tarjeta(), self.libro()
        zonas["atras"] = QRectF(t.center().x() - 90, t.bottom() - 42, 34, 30)
        zonas["adelante"] = QRectF(t.center().x() + 56, t.bottom() - 42, 34, 30)
        zonas["recorrido"] = QRectF(t.right() - 182, t.bottom() - 42, 160, 30)
        if self.pliego == 0:                                      # índice: cada capítulo es tocable
            for n in range(1, len(self.paginas)):
                zonas[f"ir={n}"] = QRectF(libro.left() + 26, libro.top() + 64 + (n - 1) * 23, libro.width() / 2 - 52, 21)
        return zonas

    def ir(self, pliego):
        pliego = int(limitar(pliego, 0, self.pliegos() - 1))
        if pliego != self.pliego:
            self.direccion = 1 if pliego > self.pliego else -1
            self.anterior = self.pliego
            self.pliego, self.giro = pliego, 0.0

    def al_tocar(self, zona, punto):
        if zona == "cerrar":
            self.close()
        elif zona == "atras":
            self.ir(self.pliego - 1)
        elif zona == "adelante":
            self.ir(self.pliego + 1)
        elif zona.startswith("ir="):
            self.ir(int(zona[3:]) // 2)
        elif zona == "recorrido":
            self.close()
            self.brooh.ver_recorrido()

    def sonido_de(self, zona):
        return "tic"

    def keyPressEvent(self, evento):
        if evento.key() in (Qt.Key_Right, Qt.Key_PageDown, Qt.Key_Space):
            self.ir(self.pliego + 1)
            self.brooh.sonar("tic")
        elif evento.key() in (Qt.Key_Left, Qt.Key_PageUp):
            self.ir(self.pliego - 1)
            self.brooh.sonar("tic")
        else:
            super().keyPressEvent(evento)

    def wheelEvent(self, evento):
        self.ir(self.pliego + (1 if evento.angleDelta().y() < 0 else -1))

    # --- dibujo ---
    def pintar_hoja(self, pintor, caja, numero, izquierda):
        """Una hoja de papel con su sombra hacia el lomo y el texto de la página 'numero'."""
        pintor.save()
        pintor.setPen(Qt.NoPen)
        papel = QLinearGradient(caja.topLeft(), caja.topRight())
        crema, sombra = (QColor(*color) for color in datos_variante()["papel"])     # el papel de cada estilo
        papel.setColorAt(0, sombra if not izquierda else crema)
        papel.setColorAt(0.08 if not izquierda else 0.92, crema)
        papel.setColorAt(1, crema if not izquierda else sombra)
        pintor.setBrush(papel)
        radio = 10
        ruta = QPainterPath()
        ruta.addRoundedRect(caja, radio, radio)
        pintor.drawPath(ruta)
        if numero >= len(self.paginas):
            pintor.restore()
            return
        titulo, parrafos = self.paginas[numero]
        texto = caja.adjusted(28 if izquierda else 34, 22, -(34 if izquierda else 28), -34)
        tinta, suave = QColor(38, 36, 44), QColor(104, 100, 112)
        acento = QColor(COLOR_LUZ)
        if self.brooh.config["tema"] != "claro":            # en papel claro, el acento de un estilo oscuro se oscurece
            acento = acento.darker(135)
        pintor.setFont(QFont(FUENTE_UI, 14, QFont.Bold))
        pintor.setPen(tinta)
        pintor.drawText(QRectF(texto.left(), texto.top(), texto.width(), 26), Qt.AlignLeft | Qt.AlignVCenter, titulo)
        pintor.setBrush(acento)
        pintor.setPen(Qt.NoPen)
        pintor.drawRoundedRect(QRectF(texto.left(), texto.top() + 30, 36, 3), 1.5, 1.5)
        y = texto.top() + 44
        if numero == 0:                                           # el índice
            pintor.setFont(QFont(FUENTE_UI, 10))
            for n in range(1, len(self.paginas)):
                fila = QRectF(texto.left() - 6, caja.top() + 64 + (n - 1) * 23, texto.width() + 12, 21)
                if self.encima == f"ir={n}":
                    pintor.setBrush(con_transparencia(acento, 40))
                    pintor.setPen(Qt.NoPen)
                    pintor.drawRoundedRect(fila, 8, 8)
                pintor.setPen(tinta)
                pintor.drawText(fila.adjusted(8, 0, -40, 0), Qt.AlignLeft | Qt.AlignVCenter, self.paginas[n][0])
                pintor.setPen(suave)
                pintor.drawText(fila.adjusted(0, 0, -8, 0), Qt.AlignRight | Qt.AlignVCenter, str(n + 1))
        for parrafo in parrafos:
            if parrafo.startswith("» "):
                y += 6
                pintor.setFont(QFont(FUENTE_UI, 10, QFont.Bold))
                pintor.setPen(acento)
                pintor.drawText(QRectF(texto.left(), y, texto.width(), 18), Qt.AlignLeft | Qt.AlignVCenter, parrafo[2:])
                y += 21
                continue
            viñeta = parrafo.startswith("• ")
            cuerpo = parrafo[2:] if viñeta else parrafo
            pintor.setFont(QFont(FUENTE_UI, 9))
            margen = 14 if viñeta else 0
            caja_texto = pintor.fontMetrics().boundingRect(QRect(0, 0, int(texto.width() - margen), 1000),
                                                           Qt.TextWordWrap, cuerpo)
            if viñeta:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(acento)
                pintor.drawEllipse(QPointF(texto.left() + 4, y + 8), 2.4, 2.4)
            pintor.setPen(tinta if viñeta else suave.darker(115))
            pintor.drawText(QRectF(texto.left() + margen, y, texto.width() - margen, caja_texto.height() + 2),
                            Qt.AlignLeft | Qt.TextWordWrap, cuerpo)
            y += caja_texto.height() + 6
        pintor.setFont(QFont(FUENTE_UI, 8))
        pintor.setPen(suave)
        pintor.drawText(QRectF(caja.left(), caja.bottom() - 26, caja.width(), 16), Qt.AlignCenter, str(numero + 1))
        pintor.restore()

    def pintar_boton_recorrido(self, pintor):
        caja = self.zonas()["recorrido"]
        pintor.save()
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(COLOR_LUZ, 70 if self.encima == "recorrido" else 40))
        pintor.drawRoundedRect(caja, caja.height() / 2, caja.height() / 2)
        pintor.setPen(color_ventana("texto"))
        pintor.setFont(QFont(FUENTE_UI, 9, QFont.DemiBold))
        pintor.drawText(caja, Qt.AlignCenter, "▶  Ver el recorrido")
        pintor.restore()

    def pintar_contenido(self, pintor):
        self.pintar_boton_recorrido(pintor)
        libro = self.libro()
        abre = suave(limitar(self.abre))
        mitad = libro.width() / 2
        izq = QRectF(libro.left(), libro.top(), mitad, libro.height())
        der = QRectF(libro.center().x(), libro.top(), mitad, libro.height())
        pintor.setPen(Qt.NoPen)                                   # sombra del libro y la tapa
        pintor.setBrush(QColor(0, 0, 0, 90))
        pintor.drawRoundedRect(libro.adjusted(-6, 2, 6, 10), 16, 16)
        tapa = QLinearGradient(libro.topLeft(), libro.bottomLeft())
        tapa.setColorAt(0, COLOR_LUZ.darker(150))
        tapa.setColorAt(1, COLOR_LUZ.darker(230))
        pintor.setBrush(tapa)
        pintor.drawRoundedRect(libro.adjusted(-6, -4, 6, 6), 14, 14)
        base = self.pliego * 2
        viejo = getattr(self, "anterior", self.pliego) * 2
        volteando = self.giro < 1.0
        # debajo: mientras se voltea una hoja, del lado que se levanta se ve aún la página vieja
        izquierda = viejo if (volteando and self.direccion > 0) else base
        derecha = viejo + 1 if (volteando and self.direccion < 0) else base + 1
        self.pintar_hoja(pintor, der, derecha, False)
        pintor.save()
        pintor.translate(libro.center().x(), 0)
        pintor.scale(max(0.001, abre), 1)                         # al abrir, la hoja izquierda sale del lomo
        pintor.translate(-libro.center().x(), 0)
        self.pintar_hoja(pintor, izq, izquierda, True)
        pintor.restore()
        # la hoja que se dobla al pasar página
        if volteando:
            g = suave(self.giro)
            pintor.save()
            pintor.translate(libro.center().x(), 0)
            if self.direccion > 0:                                # adelante: la derecha vieja se dobla hacia la izquierda
                if g < 0.5:
                    pintor.scale(1 - 2 * g, 1)
                    pintor.translate(-libro.center().x(), 0)
                    self.pintar_hoja(pintor, der, viejo + 1, False)
                else:
                    pintor.scale(-(1 - 2 * g), 1)
                    pintor.translate(-libro.center().x(), 0)
                    self.pintar_hoja(pintor, izq, base, True)
            else:                                                 # atrás: la izquierda vieja se dobla a la derecha
                if g < 0.5:
                    pintor.scale(1 - 2 * g, 1)
                    pintor.translate(-libro.center().x(), 0)
                    self.pintar_hoja(pintor, izq, viejo, True)
                else:
                    pintor.scale(-(1 - 2 * g), 1)
                    pintor.translate(-libro.center().x(), 0)
                    self.pintar_hoja(pintor, der, base + 1, False)
            pintor.restore()
        lomo = QLinearGradient(QPointF(libro.center().x() - 10, 0), QPointF(libro.center().x() + 10, 0))
        lomo.setColorAt(0, QColor(0, 0, 0, 0))
        lomo.setColorAt(0.5, QColor(0, 0, 0, 55))
        lomo.setColorAt(1, QColor(0, 0, 0, 0))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(lomo)
        pintor.drawRect(QRectF(libro.center().x() - 10, libro.top(), 20, libro.height()))
        # flechas y "3 / 6"
        zonas = self.zonas()
        for zona, flecha, activa in (("atras", "‹", self.pliego > 0), ("adelante", "›", self.pliego < self.pliegos() - 1)):
            if activa:
                self.boton(pintor, zonas[zona], flecha, zona, principal=zona == "adelante")
        t = self.tarjeta()
        pintor.setFont(self.fuente)
        pintor.setPen(color_ventana("suave"))
        pintor.drawText(QRectF(t.center().x() - 50, t.bottom() - 42, 100, 30), Qt.AlignCenter,
                        f"{self.pliego + 1} / {self.pliegos()}")


class VentanaAjustes(VentanaPintada):
    def sonido_de(self, zona):
        if zona.startswith(("sonido_estilo=", "volumen_sonidos=")):
            return None                                   # suena el nuevo, después de cambiarlo (vista previa)
        fila = next((f for f in self.filas() if f[1] == zona), None)
        if fila is not None and fila[0] == "interruptor":
            return "apagar" if fila[4] else "encender"
        return super().sonido_de(zona)

    """Todos los ajustes de Brooh en un solo lugar, ordenados por secciones."""
    ANCHO, ALTO, TITULO = 720, 560, "Ajustes"
    SECCIONES = [("general", "◎", "General"), ("apariencia", "◐", "Apariencia"), ("islas", "▭", "Islas"),
                 ("vistas", "▤", "Vista de islas"), ("enfoque", "◷", "Modo enfoque"), ("pdf", "▣", "PDF"),
                 ("privacidad", "◈", "Privacidad"), ("acerca", "ℹ", "Acerca de Brooh")]

    def __init__(self, brooh):
        super().__init__(brooh)
        self.seccion = "general"
        self.cambio_seccion = 1.0
        self.escala_al_abrir = brooh.config.get("escala", "estandar")

    def paso(self):
        self.cambio_seccion += (1.0 - self.cambio_seccion) * 0.25
        super().paso()

    def filas(self):
        b, c = self.brooh, self.brooh.config
        mac = ES_MAC
        vista = lambda isla: c.get("vista_islas", {}).get(isla, "normal")
        tres = [("poco", "Poco"), ("normal", "Normal"), ("mucho", "Mucho")]
        if self.seccion == "general":
            return [("interruptor", "iniciar", "Iniciar con tu Mac" if mac else "Iniciar con Windows",
                     "Brooh se abre solo al encender tu computadora", b.inicio_con_windows),
                    ("interruptor", "abrir_al_pasar", "Despertar al pasar el mouse", "Si lo apagas, Brooh despierta con un clic",
                     c["abrir_al_pasar"]),
                    ("interruptor", "mover_libre", "Mover a Brooh libremente", "Arrástralo a cualquier parte de la pantalla",
                     c["mover_libre"]),
                    ("interruptor", "no_molestar", "No molestar", "No despierta solo ni manda avisos", c.get("no_molestar")),
                    ("interruptor", "habla", "Brooh habla", "Burbujitas con ánimo y recordatorios", c.get("habla", True)),
                    ("interruptor", "sonidos", "Sonidos", "Un sonidito suave al tocar botones", c.get("sonidos", True)),
                    ("segmentos", "sonido_estilo", "Tipo de sonido", "Tócalos para oírlos", c.get("sonido_estilo", "suave"),
                     PAQUETES_SONIDO),
                    ("segmentos", "volumen_sonidos", "Volumen de los sonidos", "Qué tan fuerte suenan",
                     c.get("volumen_sonidos", "medio"), [("bajo", "Bajo"), ("medio", "Medio"), ("alto", "Alto")]),
                    ("interruptor", "intro", "Pantalla de inicio", "La presentación al abrir Brooh", c.get("intro", True)),
                    ("boton", "manual", "Manual de Brooh", "Todo lo que puede hacer y qué usa de tu compu", "Abrir")]
        if self.seccion == "apariencia":
            filas = [("segmentos", "estilo", "Estilo", "Cambia todo (se reinicia)",
                      estilo_valido(c.get("estilo", "estandar")), ESTILOS)]
            filas += [

                     ("segmentos", "escala", "Tamaño de Brooh", "Para leer mejor (al reiniciar)",
                      c.get("escala", "estandar"), [(cl, n) for cl, n, _ in ESCALAS]),
                     ("interruptor", "brooh_calido", "Luz cálida de noche", "Los ojos de Brooh se vuelven cálidos de noche",
                      c.get("brooh_calido", True))]
            if c.get("escala", "estandar") != self.escala_al_abrir:
                filas.append(("boton", "reiniciar", "Aplicar el tamaño nuevo", "Brooh se cierra y se abre en un segundo",
                              "Reiniciar Brooh"))
            return filas
        if self.seccion == "islas":
            filas = [("segmentos", "estilo_musica", "Estilo de música", "Islas al ritmo o alitas clásicas",
                      c["estilo_musica"], [("ritmo", "Al ritmo"), ("clasica", "Clásica")]),
                     ("interruptor", "musica", "Isla de música", "Spotify, Apple Music, YouTube…", c["musica"]),
                     ("interruptor", "hoy", "Isla Hoy", "Hora, fecha y clima", c["hoy"]),
                     ("interruptor", "rendimiento", "Isla Rendimiento", "CPU, GPU, RAM, red y disco", c["rendimiento"]),
                     ("segmentos", "islas_arriba", "Con ventanas arriba", "Qué hacen las islas si una ventana ocupa la parte de arriba",
                      c.get("islas_arriba", "siempre"), [("siempre", "Se ven"), ("discretas", "Rayitas"), ("escondidas", "Ocultas")]),
                     ("boton", "ciudad", "Ciudad del clima", c.get("ciudad_clima") or ciudad_de_mi_zona(), "Cambiar")]
            if not mac:
                filas.append(("interruptor", "modo_juego", "Modo juego", "Cuadros por segundo al jugar", c["modo_juego"]))
            return filas
        if self.seccion == "vistas":
            return [("segmentos", f"vista_{isla}", nombre, desc, vista(isla), tres)
                    for isla, nombre, desc in (("musica", "Música", "Portada · canción · progreso"),
                                               ("hoy", "Hoy", "Hora · clima · día"),
                                               ("rend", "Rendimiento", "CPU · CPU, GPU y RAM"),
                                               ("enf", "Enfoque", "Tiempo · tema · próxima pausa"))]
        if self.seccion == "enfoque":
            luces = [("auto", "Auto")] + [(f[0], f[1][:4] + ".") if len(f[1]) > 6 else (f[0], f[1]) for f in FRANJAS[1:]] + [("madrugada", "Madr.")]
            return [("segmentos", "luz_enfoque", "Luz de la pantalla", "Auto o la que prefieras",
                     c.get("luz_enfoque", "auto"), luces),
                    ("segmentos", "intensidad_enfoque", "Intensidad de la luz", "Qué tan fuertes son los bordes",
                     c.get("intensidad_enfoque", "media"), [(cl, n) for cl, n, _ in INTENSIDADES]),
                    ("interruptor", "pantalla_foco", "Bordes de luz", "Ilumina las orillas de la pantalla al concentrarte",
                     c.get("pantalla_foco", True)),
                    ("interruptor", "cerrar_distracciones", "Cerrar distracciones", "Si sigues en TikTok, Shorts o juegos, Brooh los cierra",
                     c.get("cerrar_distracciones", True)),
                    ("segmentos", "lado_enfoque", "Lugar de la isla", "Junto a la música o junto a Hoy",
                     c.get("lado_enfoque", "izquierda"), [("izquierda", "Izquierda"), ("derecha", "Derecha")])]
        if self.seccion == "pdf":
            return [("texto", "", "Unir PDF", "Arrastra varios archivos a Brooh: ahí mismo eliges si se juntan en uno"),
                    ("boton", "carpeta_pdf", "Dónde guardar los PDF", c.get("carpeta_pdf") or "Junto al archivo original", "Elegir")]
        if self.seccion == "privacidad":
            return [("texto", "", "Tus datos se quedan en tu computadora",
                     "Temas, progreso y ajustes viven en la carpeta .brooh de tu usuario. Brooh no los sube a ningún lado."),
                    ("texto", "", "Internet", "Para el clima (Open-Meteo), avisarte de versiones nuevas (GitHub) y, solo si pones tu clave, la nube de Brooh IA."),
                    ("boton", "carpeta_datos", "Mi carpeta de datos", str(CARPETA_DATOS), "Abrir"),
                    ("boton", "politicas", "Políticas de Brooh", "Privacidad y términos de uso", "Leer")]
        return [("texto", "", f"Brooh {NOMBRE_VERSION}", f"Versión {VERSION} · hecho por Alan Martínez"),
                ("texto", "", "Es una beta", "Si algo falla, cuéntanos: así Brooh mejora para todos."),
                ("interruptor", "avisar_actualizaciones", "Avisarme de versiones nuevas",
                 "Mira una vez al día la página oficial. Nunca instala nada solo", c.get("avisar_actualizaciones", True)),
                ("boton", "buscar_actualizacion", "Buscar actualizaciones", "Revisa ahora mismo si hay una versión nueva", "Buscar"),
                ("boton", "ver_novedades", "Ver versiones y novedades", "Abre la página oficial de Brooh en GitHub", "Abrir"),
                ("boton", "seguridad", "Seguridad de Brooh", "Cómo cuidamos tu computadora y cómo reportar un fallo", "Leer"),
                ("boton", "reportar", "Reportar un problema", "Abre un reporte en GitHub", "Reportar")]

    def rect_seccion(self, i):
        t = self.tarjeta()
        return QRectF(t.left() + 14, t.top() + 60 + i * 42, 176, 36)

    def rect_fila(self, i):
        t = self.tarjeta()
        return QRectF(t.left() + 214, t.top() + 58 + i * 48, t.width() - 236, 43)

    def control(self, fila, i):
        caja = self.rect_fila(i)
        tipo = fila[0]
        if tipo == "interruptor":
            return QRectF(caja.right() - 44, caja.center().y() - 11, 40, 22)
        if tipo == "segmentos":
            ancho = min(340.0, 74.0 * len(fila[5]))           # 5 estilos: 68 cada uno
            return QRectF(caja.right() - ancho, caja.center().y() - 15, ancho, 30)
        if tipo == "boton":
            return QRectF(caja.right() - 124, caja.center().y() - 15, 124, 30)
        return None

    def zonas(self):
        zonas = super().zonas()
        for i, (clave, _, _) in enumerate(self.SECCIONES):
            zonas[f"sec={clave}"] = self.rect_seccion(i)
        for i, fila in enumerate(self.filas()):
            control = self.control(fila, i)
            if control is None:
                continue
            if fila[0] in ("segmentos", "colores"):
                ancho = control.width() / len(fila[5])
                for j, (valor, _) in enumerate(fila[5]):
                    zonas[f"{fila[1]}={valor}"] = QRectF(control.left() + j * ancho, control.top(), ancho, control.height())
            else:
                zonas[fila[1]] = control
        return zonas

    def al_tocar(self, zona, punto):
        if zona == "cerrar":
            self.close()
        elif zona.startswith("sec="):
            if zona[4:] != self.seccion:
                self.seccion, self.cambio_seccion = zona[4:], 0.0
        elif "=" in zona:
            clave, valor = zona.split("=", 1)
            self.brooh.aplicar_ajuste(clave, valor)
        elif zona == "reiniciar":
            reiniciar_brooh()
        elif zona == "politicas":
            QDesktopServices.openUrl(QUrl(URL_POLITICAS))
        elif zona == "reportar":
            QDesktopServices.openUrl(QUrl(URL_REPORTAR))
        elif zona == "seguridad":
            QDesktopServices.openUrl(QUrl(URL_SEGURIDAD))
        elif zona == "carpeta_datos":
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(CARPETA_DATOS)))
        else:
            fila = next((f for f in self.filas() if f[1] == zona), None)
            if fila is not None and fila[0] == "interruptor":
                self.brooh.aplicar_ajuste(zona, not fila[4])
            elif fila is not None:
                self.brooh.aplicar_ajuste(zona, None)        # botones: ciudad, carpeta_pdf

    def pintar_contenido(self, pintor):
        t = self.tarjeta()
        if not pintar_separador_material(pintor, QPointF(t.left() + 200, t.top() + 60), QPointF(t.left() + 200, t.bottom() - 22)):
            pintor.setPen(QPen(color_ventana("vidrio", 16), 1))            # separador
            pintor.drawLine(QPointF(t.left() + 200, t.top() + 56), QPointF(t.left() + 200, t.bottom() - 18))
        for i, (clave, icono, nombre) in enumerate(self.SECCIONES):
            caja = self.rect_seccion(i)
            elegida = clave == self.seccion
            pintor.setPen(Qt.NoPen)
            color_menu = pintar_eleccion_menu(pintor, caja) if elegida else None
            if color_menu is not None:
                pass
            elif elegida:
                pintor.setBrush(QColor(0, 0, 0, 60))
                pintor.drawRoundedRect(caja.translated(0, 1.2), 12, 12)
                relieve = QLinearGradient(caja.topLeft(), caja.bottomLeft())
                relieve.setColorAt(0, color_ventana("vidrio", 34))
                relieve.setColorAt(1, color_ventana("vidrio", 14))
                pintor.setBrush(relieve)
                pintor.drawRoundedRect(caja, 12, 12)
                pintor.setBrush(COLOR_LUZ)
                pintor.drawRoundedRect(QRectF(caja.left() + 4, caja.top() + 9, 3, caja.height() - 18), 1.5, 1.5)
            elif self.encima == f"sec={clave}":
                pintor.setBrush(color_ventana("vidrio", 14))
                pintor.drawRoundedRect(caja, 12, 12)
            pintor.setFont(self.fuente)
            pintor.setPen(color_menu or (color_ventana("texto") if elegida else color_ventana("suave")))
            pintor.drawText(QRectF(caja.left() + 16, caja.top(), 24, caja.height()), Qt.AlignCenter, icono)
            pintor.setFont(self.fuente_negrita if elegida else self.fuente)
            pintor.drawText(QRectF(caja.left() + 44, caja.top(), caja.width() - 48, caja.height()), Qt.AlignLeft | Qt.AlignVCenter, nombre)
        pintor.setFont(self.fuente_chica)
        pintor.setPen(color_ventana("tenue"))
        pintor.drawText(QRectF(t.left() + 24, t.bottom() - 34, 170, 20), Qt.AlignLeft | Qt.AlignVCenter, f"Brooh {NOMBRE_VERSION}")
        # filas de la sección (aparecen deslizándose un poco)
        entra = suave(limitar(self.cambio_seccion))
        pintor.save()
        pintor.setOpacity(pintor.opacity() * entra)
        pintor.translate(14 * (1 - entra), 0)
        for i, fila in enumerate(self.filas()):
            caja = self.rect_fila(i)
            control = self.control(fila, i)
            ancho_texto = (control.left() - caja.left() - 14) if control else caja.width()
            pintor.setPen(Qt.NoPen)
            if not pintar_fila_material(pintor, caja):
                pintor.setBrush(color_ventana("vidrio", 7))
                pintor.drawRoundedRect(caja, 14, 14)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(caja.left() + 14, caja.top() + 4, ancho_texto, 18), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(fila[2], Qt.ElideRight, int(ancho_texto)))
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(caja.left() + 14, caja.top() + 21, ancho_texto, 18), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(str(fila[3]), Qt.ElideRight, int(ancho_texto)))
            if fila[0] == "interruptor":
                self.interruptor(pintor, control, bool(fila[4]), fila[1])
            elif fila[0] == "segmentos":
                self.segmentos(pintor, control, fila[5], fila[4], fila[1])
            elif fila[0] == "boton":
                self.boton(pintor, control, fila[4], fila[1], principal=fila[1] == "reiniciar")
        pintor.restore()
