"""La bienvenida (primera vez y políticas) y la presentación al abrir Brooh.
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
import dibujos
from temas import _mezcla
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema


def pintar_ojos_con(pintor, centro, ancho, alto, ojo, brillo, **opciones):
    """pintar_ojos() con otros colores (para mostrar cómo se vería Brooh en cada estilo sin cambiarlo)."""
    # pintar_ojos() vive en dibujos.py y lee los colores de la «libreta» de ese archivo: se cambian ahí
    antes = dibujos.COLOR_OJO, dibujos.COLOR_BRILLO_OJOS
    dibujos.COLOR_OJO, dibujos.COLOR_BRILLO_OJOS = ojo, brillo
    try:
        pintar_ojos(pintor, centro, ancho, alto, **opciones)
    finally:
        dibujos.COLOR_OJO, dibujos.COLOR_BRILLO_OJOS = antes


def colores_de_estilo(estilo, tono="blanco", color_pastel="rosa"):
    """(cuerpo arriba, cuerpo abajo, ojo, brillo) de Brooh en un estilo, para las vistas previas."""
    if estilo == "pastel":                       # los mismos colores que usa cambios_pastel() para las islas
        c = COLORES_PASTEL_DICT.get(color_pastel, (226, 96, 156))
        return (_mezcla((255, 255, 255), c, 0.07), _mezcla((255, 255, 255), c, 0.16),
                QColor(*_mezcla(c, (30, 20, 40), 0.55)), None)
    if estilo == "formal" and tono == "blanco":
        return (246, 246, 247), (228, 228, 231), QColor(24, 24, 26), None
    if estilo == "formal":
        return (22, 22, 24), (8, 8, 9), QColor(244, 244, 246), QColor(170, 170, 176)
    return (30, 31, 38), (19, 20, 25), QColor(220, 235, 255), QColor(110, 170, 255)


class VentanaPoliticas(VentanaPintada):
    """La bienvenida (la primera vez): pasos cortos y animados para conocer a Brooh, elegir cómo se ve,
    entender qué hace con tus datos, qué permisos pedirá, si quieres Brooh IA, y aceptar las políticas.
    Si solo cambiaron las políticas (una versión nueva), muestra únicamente lo nuevo y el último paso."""
    ANCHO, ALTO, TITULO = 640, 500, ""
    PASOS_PRIMERA_VEZ = ["hola", "aspecto", "privacidad", "permisos", "ia", "politicas"]
    PASOS_ACTUALIZACION = ["novedades", "politicas"]

    def __init__(self, brooh, al_aceptar):
        super().__init__(brooh)
        self.al_aceptar = al_aceptar
        self.acepta = False
        self.quiere_ia = None                       # None = no eligió · True / False
        primera_vez = not brooh.config.get("politicas")
        self.pasos = self.PASOS_PRIMERA_VEZ if primera_vez else self.PASOS_ACTUALIZACION
        self.indice = 0
        self.k_paso = 1.0                           # 0 → 1: la animación al cambiar de paso
        self.direccion = 1
        self.t = 0.0
        self.mirada = QPointF(0, 0)
        self.fuente_grande = QFont(FUENTE_UI, 21, QFont.Bold)
        self.fuente_media = QFont(FUENTE_UI, 11)

    # ---------- pasos ----------
    @property
    def actual(self):
        return self.pasos[self.indice]

    def ir(self, cuanto):
        nuevo = max(0, min(len(self.pasos) - 1, self.indice + cuanto))
        if nuevo != self.indice:
            self.direccion = 1 if nuevo > self.indice else -1
            self.indice, self.k_paso = nuevo, 0.0

    def paso(self):
        super().paso()
        self.t += MS_POR_PASO / 1000
        self.k_paso += (1.0 - self.k_paso) * 0.16
        cursor = self.mapFromGlobal(QCursor.pos())
        centro = self.tarjeta().center()
        meta = QPointF(limitar((cursor.x() - centro.x()) / 60, -4, 4), limitar((cursor.y() - centro.y()) / 80, -3, 3))
        self.mirada += (meta - self.mirada) * 0.15

    def config(self):
        return self.brooh.config

    def cambiar_estilo(self, estilo=None, tono=None, color=None):
        """Brooh (y esta ventana) cambia de estilo al instante: lo ves antes de decidir."""
        config = self.config()
        if estilo:
            config["estilo"] = estilo
        if tono:
            config["formal_tono"] = tono
        if color:
            config["color_pastel"] = color
        estilo = config.get("estilo", "estandar")
        tema = TEMA_DE_ESTILO.get(estilo, "oscuro")
        if estilo == "formal" and config.get("formal_tono") == "negro":
            tema = "oscuro"
        config["tema"] = tema
        aplicar_tema(tema, estilo, config.get("color_pastel", "rosa"))

    # ---------- zonas (dónde se puede tocar) ----------
    def zonas(self):
        t = self.tarjeta()
        z = {"cerrar": QRectF(t.right() - 42, t.top() + 14, 26, 26)}
        abajo = t.bottom() - 54
        if self.indice > 0:
            z["atras"] = QRectF(t.left() + 24, abajo, 100, 36)
        z["siguiente"] = QRectF(t.right() - 204, abajo, 180, 36)
        paso = self.actual
        if paso == "aspecto":
            for i, (estilo, _) in enumerate(ESTILOS):
                z[f"estilo={estilo}"] = self.rect_estilo(i)
            config = self.config()
            if config.get("estilo") == "formal":
                for i, (tono, _) in enumerate(TONOS_FORMAL):
                    z[f"tono={tono}"] = QRectF(t.center().x() - 110 + i * 112, t.top() + 318, 108, 32)
            elif config.get("estilo") == "pastel":
                for i, (color, _, _) in enumerate(COLORES_PASTEL):
                    z[f"color={color}"] = QRectF(t.center().x() - 110 + i * 46 - 14, t.top() + 320, 28, 28)
        elif paso == "ia":
            z["ia=si"] = QRectF(t.left() + 60, t.top() + 316, (t.width() - 136) / 2, 56)
            z["ia=no"] = QRectF(t.center().x() + 8, t.top() + 316, (t.width() - 136) / 2, 56)
        elif paso == "politicas":
            z["leer"] = QRectF(t.left() + 60, t.top() + 300, 260, 24)
            z["casilla"] = QRectF(t.left() + 60, t.top() + 336, 360, 30)
        return z

    def rect_estilo(self, i):
        t = self.tarjeta()
        ancho = (t.width() - 48 - 2 * 14) / 3
        return QRectF(t.left() + 24 + i * (ancho + 14), t.top() + 120, ancho, 180)

    def al_tocar(self, zona, punto):
        if zona == "cerrar":
            QApplication.quit()
        elif zona == "atras":
            self.ir(-1)
        elif zona == "siguiente":
            if self.actual == "politicas":
                if self.acepta:
                    self.aceptar()
            elif self.actual != "ia" or self.quiere_ia is not None:
                self.ir(1)
        elif zona.startswith("estilo="):
            self.cambiar_estilo(estilo=zona.split("=")[1])
        elif zona.startswith("tono="):
            self.cambiar_estilo(tono=zona.split("=")[1])
        elif zona.startswith("color="):
            self.cambiar_estilo(color=zona.split("=")[1])
        elif zona.startswith("ia="):
            self.quiere_ia = zona == "ia=si"
            QTimer.singleShot(260, lambda: self.ir(1))
        elif zona == "leer":
            QDesktopServices.openUrl(QUrl(URL_POLITICAS))
        elif zona == "casilla":
            self.acepta = not self.acepta

    def keyPressEvent(self, evento):
        if evento.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Right):
            self.al_tocar("siguiente", QPointF())
        elif evento.key() == Qt.Key_Left and self.indice > 0:
            self.ir(-1)
        else:
            super().keyPressEvent(evento)

    def aceptar(self):
        config = self.config()
        config["politicas"] = POLITICAS_VERSION
        guardar_config(config)
        registro.info("Bienvenida: estilo %s, Brooh IA %s", config.get("estilo"), self.quiere_ia)
        self.close()
        self.al_aceptar()

    # ---------- dibujo ----------
    def texto_boton(self):
        if self.actual == "ia" and self.quiere_ia is None:
            return "Elige una opción"
        return {"hola": "Empezar", "politicas": "Aceptar y empezar"}.get(self.actual, "Siguiente")

    def pintar_contenido(self, pintor):
        t = self.tarjeta()
        # los puntitos del avance (arriba al centro)
        for i in range(len(self.pasos)):
            activo = i == self.indice
            ancho = 22 if activo else 7
            x = t.center().x() - (len(self.pasos) * 13 + 15) / 2 + sum(35 if j == self.indice else 13 for j in range(i))
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_LUZ if i <= self.indice else color_ventana("vidrio", 40))
            pintor.drawRoundedRect(QRectF(x, t.top() + 24, ancho, 7), 3.5, 3.5)
        # el contenido del paso entra deslizándose
        k = suave(limitar(self.k_paso))
        pintor.save()
        pintor.setOpacity(pintor.opacity() * k)
        pintor.translate(36 * (1 - k) * self.direccion, 0)
        getattr(self, "pintar_" + self.actual)(pintor, t)
        pintor.restore()
        # botones de abajo
        zonas = self.zonas()
        if "atras" in zonas:
            self.boton(pintor, zonas["atras"], "Atrás", "atras")
        listo = (self.actual != "politicas" or self.acepta) and (self.actual != "ia" or self.quiere_ia is not None)
        if listo:
            self.boton(pintor, zonas["siguiente"], self.texto_boton(), "siguiente", principal=True)
        else:
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(color_ventana("vidrio", 12))
            pintor.drawRoundedRect(zonas["siguiente"], 18, 18)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("tenue"))
            pintor.drawText(zonas["siguiente"], Qt.AlignCenter, self.texto_boton())

    def titulo(self, pintor, t, y, texto, subtitulo=""):
        pintor.setFont(self.fuente_grande)
        pintor.setPen(color_ventana("texto"))
        pintor.drawText(QRectF(t.left() + 24, y, t.width() - 48, 40), Qt.AlignCenter, texto)
        if subtitulo:
            pintor.setFont(self.fuente_media)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(t.left() + 50, y + 40, t.width() - 100, 44), Qt.AlignHCenter | Qt.TextWordWrap, subtitulo)

    def brooh_mini(self, pintor, centro, ancho, alto, colores=None, apertura=None, feliz=False):
        """Brooh dibujado: su pantalla de vidrio y sus ojos (que te siguen con la mirada)."""
        arriba, abajo, ojo, brillo = colores or colores_de_estilo(self.config().get("estilo", "estandar"),
                                                                  self.config().get("formal_tono", "blanco"),
                                                                  self.config().get("color_pastel", "rosa"))
        caja = QRectF(centro.x() - ancho / 2, centro.y() - alto / 2, ancho, alto)
        pintor.setPen(Qt.NoPen)
        for i in range(6, 0, -1):
            pintor.setBrush(QColor(0, 0, 0, 10))
            pintor.drawRoundedRect(caja.adjusted(-i * 0.6, i * 0.4, i * 0.6, i * 1.3), alto * 0.3 + i, alto * 0.3 + i)
        cuerpo = QLinearGradient(caja.topLeft(), caja.bottomLeft())
        cuerpo.setColorAt(0, QColor(*arriba))
        cuerpo.setColorAt(1, QColor(*abajo))
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(QColor(255, 255, 255, 26) if brillo is not None else QColor(0, 0, 0, 22), 1))
        pintor.drawRoundedRect(caja, alto * 0.3, alto * 0.3)
        if brillo is not None:                                  # la luz que respira detrás de los ojos
            luz = QRadialGradient(caja.center(), alto * 0.7)
            luz.setColorAt(0, con_transparencia(brillo, int(40 + 14 * math.sin(self.t * 1.6))))
            luz.setColorAt(1, con_transparencia(brillo, 0))
            pintor.setBrush(luz)
            pintor.setPen(Qt.NoPen)
            pintor.drawRoundedRect(caja, alto * 0.3, alto * 0.3)
        if apertura is None:                                    # parpadea cada ~4 s
            apertura = 0.1 if (self.t % 4.2) < 0.14 else 1.0
        escala = alto / 100
        pintar_ojos_con(pintor, caja.center(), 15 * escala * 1.6, 30 * escala * 1.6, ojo, brillo,
                        apertura=apertura, mirar=(self.mirada.x() * escala, self.mirada.y() * escala), feliz=feliz)

    def tarjetita(self, pintor, rect, encima=False, elegida=False):
        pintor.setPen(QPen(COLOR_LUZ, 1.6) if elegida else Qt.NoPen)
        pintor.setBrush(color_ventana("vidrio", 22 if encima or elegida else 10))
        pintor.drawRoundedRect(rect, 16, 16)

    def icono(self, pintor, nombre, centro, tamano=26):
        """Íconos de línea (sin emojis) para las tarjetas."""
        lapiz = QPen(COLOR_LUZ, 2)
        lapiz.setCapStyle(Qt.RoundCap)
        lapiz.setJoinStyle(Qt.RoundJoin)
        pintor.setPen(lapiz)
        pintor.setBrush(Qt.NoBrush)
        s = tamano / 2
        c = centro
        pintor.save()
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(COLOR_LUZ, 34))
        pintor.drawEllipse(c, s * 1.55, s * 1.55)
        pintor.restore()
        if nombre == "casa":
            pintor.drawPolyline(QPolygonF([c + QPointF(-s * 0.7, -s * 0.05), c + QPointF(0, -s * 0.7),
                                           c + QPointF(s * 0.7, -s * 0.05)]))
            pintor.drawRect(QRectF(c.x() - s * 0.5, c.y() - s * 0.1, s, s * 0.75))
        elif nombre == "mundo":
            pintor.drawEllipse(c, s * 0.7, s * 0.7)
            pintor.drawEllipse(c, s * 0.3, s * 0.7)
            pintor.drawLine(c + QPointF(-s * 0.7, 0), c + QPointF(s * 0.7, 0))
        elif nombre == "mano":
            pintor.drawRoundedRect(QRectF(c.x() - s * 0.75, c.y() - s * 0.32, s * 1.5, s * 0.64), s * 0.32, s * 0.32)
            pintor.setBrush(COLOR_LUZ)
            pintor.drawEllipse(c + QPointF(s * 0.43, 0), s * 0.22, s * 0.22)
        elif nombre == "candado":
            pintor.drawRoundedRect(QRectF(c.x() - s * 0.55, c.y() - s * 0.05, s * 1.1, s * 0.75), 3, 3)
            pintor.drawArc(QRectF(c.x() - s * 0.35, c.y() - s * 0.65, s * 0.7, s * 0.9), 0, 180 * 16)
        elif nombre == "pantalla":
            pintor.drawRoundedRect(QRectF(c.x() - s * 0.7, c.y() - s * 0.5, s * 1.4, s * 0.9), 3, 3)
            pintor.drawLine(c + QPointF(-s * 0.3, s * 0.65), c + QPointF(s * 0.3, s * 0.65))
        elif nombre == "micro":
            pintor.drawRoundedRect(QRectF(c.x() - s * 0.22, c.y() - s * 0.65, s * 0.44, s * 0.8), s * 0.22, s * 0.22)
            pintor.drawArc(QRectF(c.x() - s * 0.45, c.y() - s * 0.4, s * 0.9, s * 0.8), 180 * 16, 180 * 16)
            pintor.drawLine(c + QPointF(0, s * 0.4), c + QPointF(0, s * 0.65))
        elif nombre == "engrane":
            pintor.drawEllipse(c, s * 0.28, s * 0.28)
            for k in range(8):
                a = math.pi / 4 * k
                pintor.drawLine(c + QPointF(math.cos(a) * s * 0.45, math.sin(a) * s * 0.45),
                                c + QPointF(math.cos(a) * s * 0.68, math.sin(a) * s * 0.68))
        elif nombre == "escudo":
            forma = QPainterPath(c + QPointF(0, -s * 0.7))
            forma.lineTo(c + QPointF(s * 0.6, -s * 0.45))
            forma.quadTo(c + QPointF(s * 0.55, s * 0.4), c + QPointF(0, s * 0.72))
            forma.quadTo(c + QPointF(-s * 0.55, s * 0.4), c + QPointF(-s * 0.6, -s * 0.45))
            forma.closeSubpath()
            pintor.drawPath(forma)

    def fila_con_icono(self, pintor, rect, icono, titulo, texto):
        self.tarjetita(pintor, rect)
        self.icono(pintor, icono, QPointF(rect.left() + 34, rect.center().y()), 22)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(color_ventana("texto"))
        pintor.drawText(QRectF(rect.left() + 66, rect.top() + 8, rect.width() - 80, 20), Qt.AlignLeft | Qt.AlignVCenter, titulo)
        pintor.setFont(self.fuente_chica)
        pintor.setPen(color_ventana("suave"))
        pintor.drawText(QRectF(rect.left() + 66, rect.top() + 28, rect.width() - 80, rect.height() - 32),
                        Qt.AlignLeft | Qt.TextWordWrap, texto)

    # --- cada paso ---
    def pintar_hola(self, pintor, t):
        brinco = math.sin(self.t * 2.2) * 3
        self.brooh_mini(pintor, QPointF(t.center().x(), t.top() + 150 + brinco), 210, 112)
        self.titulo(pintor, t, t.top() + 232, "Hola, soy Brooh", "Vivo arriba de tu pantalla y te ayudo a enfocarte, "
                                                                 "organizarte y hacer más en menos tiempo.")
        chips = ["Modo enfoque", "Tareas", "PDF", "Captura", "Brooh IA"]
        pintor.setFont(self.fuente_chica)
        anchos = [pintor.fontMetrics().horizontalAdvance(c) + 26 for c in chips]
        x = t.center().x() - (sum(anchos) + 8 * (len(chips) - 1)) / 2
        for i, (chip, ancho) in enumerate(zip(chips, anchos)):
            aparece = suave(limitar((self.k_paso - 0.3 - i * 0.08) / 0.4)) if self.k_paso < 1 else 1
            caja = QRectF(x, t.top() + 336 + 6 * (1 - aparece), ancho, 26)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(con_transparencia(COLOR_LUZ, 40))
            pintor.drawRoundedRect(caja, 13, 13)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(caja, Qt.AlignCenter, chip)
            x += ancho + 8

    def pintar_aspecto(self, pintor, t):
        self.titulo(pintor, t, t.top() + 50, "¿Cómo quieres verme?")
        pintor.setFont(self.fuente_chica)
        pintor.setPen(color_ventana("suave"))
        pintor.drawText(QRectF(t.left(), t.top() + 88, t.width(), 20), Qt.AlignCenter, "Lo cambias cuando quieras en Ajustes → Apariencia")
        config = self.config()
        descripciones = {"formal": "Sobrio, para la oficina", "estandar": "El original, oscuro con azul",
                         "pastel": "Claro y en tu color"}
        for i, (estilo, nombre) in enumerate(ESTILOS):
            caja = self.rect_estilo(i)
            elegido = config.get("estilo", "estandar") == estilo
            self.tarjetita(pintor, caja, self.encima == f"estilo={estilo}", elegido)
            colores = colores_de_estilo(estilo, config.get("formal_tono", "blanco") if estilo == "formal" else "blanco",
                                        config.get("color_pastel", "rosa"))
            alza = -4 if elegido else 0
            self.brooh_mini(pintor, QPointF(caja.center().x(), caja.top() + 64 + alza), 118, 64, colores,
                            feliz=elegido and (self.t % 5) < 0.8)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(caja.left(), caja.top() + 112, caja.width(), 22), Qt.AlignCenter, nombre)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(caja.left() + 8, caja.top() + 134, caja.width() - 16, 36), Qt.AlignHCenter | Qt.TextWordWrap,
                            descripciones[estilo])
        zonas = self.zonas()
        if config.get("estilo") == "formal":
            for tono, nombre in TONOS_FORMAL:
                rect = zonas[f"tono={tono}"]
                elegido = config.get("formal_tono", "blanco") == tono
                self.boton(pintor, rect, nombre, f"tono={tono}", principal=elegido)
        elif config.get("estilo") == "pastel":
            for color, nombre, rgb in COLORES_PASTEL:
                rect = zonas[f"color={color}"]
                elegido = config.get("color_pastel", "rosa") == color
                r = 12 if elegido or self.encima == f"color={color}" else 10
                pintor.setPen(Qt.NoPen)
                esfera = QRadialGradient(rect.center() + QPointF(-3, -4), r * 1.6)
                esfera.setColorAt(0, QColor(*rgb).lighter(140))
                esfera.setColorAt(1, QColor(*rgb).darker(110))
                pintor.setBrush(esfera)
                pintor.drawEllipse(rect.center(), r, r)
                if elegido:
                    pintor.setPen(QPen(QColor(*rgb), 2))
                    pintor.setBrush(Qt.NoBrush)
                    pintor.drawEllipse(rect.center(), r + 4, r + 4)

    def pintar_privacidad(self, pintor, t):
        self.titulo(pintor, t, t.top() + 50, "Tu privacidad, primero", "Lo importante, en corto:")
        tarjetas = [("casa", "Todo en tu PC", "Tus temas, tareas y ajustes no salen de tu computadora."),
                    ("mundo", "Internet, lo mínimo", "Solo para el clima y, si tú quieres, la nube de la IA."),
                    ("mano", "Tú decides", "Lo opcional viene apagado. Lo que borra algo te pregunta.")]
        ancho = (t.width() - 48 - 2 * 14) / 3
        for i, (icono, titulo, texto) in enumerate(tarjetas):
            aparece = suave(limitar((self.k_paso - i * 0.12) / 0.6))
            caja = QRectF(t.left() + 24 + i * (ancho + 14), t.top() + 150 + 14 * (1 - aparece), ancho, 200)
            self.tarjetita(pintor, caja)
            self.icono(pintor, icono, QPointF(caja.center().x(), caja.top() + 52), 30)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(caja.left(), caja.top() + 96, caja.width(), 22), Qt.AlignCenter, titulo)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(caja.left() + 14, caja.top() + 122, caja.width() - 28, 70),
                            Qt.AlignHCenter | Qt.TextWordWrap, texto)

    def pintar_permisos(self, pintor, t):
        self.titulo(pintor, t, t.top() + 50, "Lo que te pedirá", "Solo cuando haga falta, y siempre lo puedes negar.")
        if ES_MAC:
            filas = [("engrane", "Automatización", "Para leer tu música y cuidar el modo enfoque."),
                     ("pantalla", "Grabación de pantalla", "Solo para la captura inteligente."),
                     ("micro", "Micrófono", "Solo si le hablas a Brooh IA. Tu voz no sale de tu Mac.")]
        else:
            filas = [("candado", "Nada especial en Windows", "Brooh no pide permisos de administrador."),
                     ("micro", "Micrófono", "Solo si le hablas a Brooh IA. Tu voz no sale de tu PC.")]
        filas.append(("escudo", "El escudo del modo enfoque", "Mira la ventana de adelante y cierra distracciones "
                                                             "(TikTok, juegos). Lo puedes apagar."))
        y = t.top() + 138
        for i, (icono, titulo, texto) in enumerate(filas):
            aparece = suave(limitar((self.k_paso - i * 0.1) / 0.6))
            self.fila_con_icono(pintor, QRectF(t.left() + 40 + 16 * (1 - aparece), y, t.width() - 80, 62), icono, titulo, texto)
            y += 72

    def pintar_ia(self, pintor, t):
        self.brooh_mini(pintor, QPointF(t.center().x(), t.top() + 108), 150, 80, feliz=self.quiere_ia is True)
        self.titulo(pintor, t, t.top() + 160, "Brooh IA (opcional)")
        puntos = ["Le hablas y te contesta con voz", "«Ábreme YouTube»: lo hace al instante",
                  "Piensa en tu PC: gratis y privado"]
        pintor.setFont(self.fuente)
        for i, texto in enumerate(puntos):
            y = t.top() + 212 + i * 28
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(COLOR_LUZ)
            pintor.drawEllipse(QPointF(t.center().x() - 150, y + 10), 3.5, 3.5)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(t.center().x() - 136, y, 330, 20), Qt.AlignLeft | Qt.AlignVCenter, texto)
        zonas = self.zonas()
        for zona, titulo, texto in (("ia=si", "Sí, quiero probarla", "Te guío en 3 pasos"),
                                    ("ia=no", "Ahora no", "La activas cuando quieras")):
            rect = zonas[zona]
            elegida = self.quiere_ia is (zona == "ia=si")
            self.tarjetita(pintor, rect, self.encima == zona, elegida)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(rect.left(), rect.top() + 8, rect.width(), 20), Qt.AlignCenter, titulo)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(rect.left(), rect.top() + 28, rect.width(), 18), Qt.AlignCenter, texto)

    def pintar_novedades(self, pintor, t):
        self.brooh_mini(pintor, QPointF(t.center().x(), t.top() + 120), 170, 90)
        self.titulo(pintor, t, t.top() + 184, "Brooh se actualizó", "Ahora trae Brooh IA: te escucha, te habla y hace "
                                                                    "cosas en tu PC. Es opcional y viene apagada.")
        for i, (icono, titulo) in enumerate((("micro", "Tu voz no sale de tu PC"), ("mano", "Pregunta antes de borrar"),
                                             ("mundo", "La nube, solo si tú quieres"))):
            centro = QPointF(t.center().x() + (i - 1) * 190, t.top() + 330)
            self.icono(pintor, icono, centro, 22)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(centro.x() - 90, centro.y() + 30, 180, 20), Qt.AlignCenter, titulo)

    def pintar_politicas(self, pintor, t):
        self.titulo(pintor, t, t.top() + 50, "Último paso", "Brooh es una beta: puede tener errores. Si encuentras "
                                                            "uno, cuéntanos en GitHub.")
        self.fila_con_icono(pintor, QRectF(t.left() + 40, t.top() + 168, t.width() - 80, 92), "candado",
                            "Nuestras políticas, en una frase",
                            "Tus datos se quedan en tu computadora, no vendemos nada ni mostramos anuncios, y todo lo "
                            "opcional (clima, nube, voz) lo decides tú.")
        zonas = self.zonas()
        pintor.setFont(self.fuente)
        pintor.setPen(COLOR_LUZ.lighter(115) if self.encima == "leer" else COLOR_LUZ)
        pintor.drawText(zonas["leer"], Qt.AlignLeft | Qt.AlignVCenter, "Leer las políticas completas ↗")
        casilla = zonas["casilla"]
        cuadro = QRectF(casilla.left(), casilla.center().y() - 10, 20, 20)
        pintor.setPen(QPen(COLOR_LUZ if self.acepta or self.encima == "casilla" else color_ventana("suave"), 1.5))
        pintor.setBrush(COLOR_LUZ if self.acepta else Qt.NoBrush)
        pintor.drawRoundedRect(cuadro, 6, 6)
        if self.acepta:
            lapiz = QPen(COLOR_SOBRE_LUZ, 2.2)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawPolyline(QPolygonF([cuadro.topLeft() + QPointF(5, 10), cuadro.topLeft() + QPointF(9, 14),
                                           cuadro.topLeft() + QPointF(15, 6)]))
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(color_ventana("texto"))
        pintor.drawText(QRectF(casilla.left() + 32, casilla.top(), casilla.width() - 32, casilla.height()),
                        Qt.AlignLeft | Qt.AlignVCenter, "Leí y acepto las políticas de Brooh")


class IntroBrooh(QWidget):
    """La presentación al abrir Brooh (~3 s): una tarjeta de vidrio aparece, los ojos de Brooh despiertan,
    se escribe su nombre, te saluda según la hora y la tarjeta vuela arriba, a donde vive Brooh.
    Un clic la salta. Al terminar llama a 'al_terminar'."""
    DURACION = 3.4
    ANCHO, ALTO = 460, 230

    def __init__(self, al_terminar, preparar=None):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        siempre_visible_en_mac(self)
        self.al_terminar = al_terminar
        self.preparar = preparar                      # arranque rápido: Brooh se construye MIENTRAS se ve la intro
        pantalla = QGuiApplication.primaryScreen().availableGeometry()
        self.setGeometry(pantalla)
        self.inicio = time.monotonic()
        self.salto = None
        self.acento = QColor(franja()[8])
        ahora = QTime.currentTime().hour()
        saludo = "Buenos días" if ahora < 12 else ("Buenas tardes" if ahora < 19 else "Buenas noches")
        nombre = ""
        try:
            import getpass
            usuario = getpass.getuser().split(".")[0].split()[0]
            nombre = usuario.capitalize() if usuario.isalpha() and len(usuario) <= 14 else ""
        except Exception:
            pass
        self.saludo = f"{saludo}{', ' + nombre if nombre else ''}"
        self.fecha = QLocale(QLocale.Spanish).toString(QDate.currentDate(), "dddd d 'de' MMMM").capitalize()
        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self.update)
        self.reloj.start(MS_POR_PASO)
        if preparar is not None:
            QTimer.singleShot(80, self.cargar)        # primero se ve la tarjeta; luego carga lo pesado

    def cargar(self):
        """Construye Brooh. En una compu lenta tarda más: ese tiempo NO cuenta para la animación
        (el reloj de la intro se "pausa"), así la presentación nunca se corta ni se salta."""
        antes = time.monotonic()
        try:
            self.preparar()
        finally:
            self.preparar = None
            self.inicio += time.monotonic() - antes

    def t(self):
        return time.monotonic() - self.inicio

    def mousePressEvent(self, evento):
        if self.salto is None and self.t() < self.DURACION - 0.8:
            self.salto = self.t()                     # salta directo a la salida

    def paintEvent(self, evento):
        t = self.t()
        if self.salto is not None:                    # al saltar: la salida empieza ya
            t = self.DURACION - 0.8 + (t - self.salto)
        if self.preparar is not None:                 # todavía cargando: espera antes de la salida
            t = min(t, self.DURACION - 0.81)
        if t >= self.DURACION:
            self.reloj.stop()
            self.hide()
            QTimer.singleShot(0, self.al_terminar)
            self.deleteLater()
            return
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        entra = suave(limitar(t / 0.5))
        sale = suave(limitar((t - (self.DURACION - 0.8)) / 0.8))
        # la tarjeta: aparece creciendo un poquito y al final vuela arriba (a donde vive Brooh) encogiéndose
        centro = QPointF(self.width() / 2, self.height() * 0.42)
        destino = QPointF(self.width() / 2, 30)
        c = QPointF(mezclar(centro.x(), destino.x(), sale), mezclar(centro.y(), destino.y(), sale))
        escala = mezclar(0.94, 1.0, entra) * mezclar(1.0, 0.18, sale)
        pintor.translate(c)
        pintor.scale(escala, escala)
        pintor.setOpacity(entra * (1 - sale * 0.85))
        tarjeta = QRectF(-self.ANCHO / 2, -self.ALTO / 2, self.ANCHO, self.ALTO)
        pintor.setPen(Qt.NoPen)
        for i in range(10, 0, -1):                    # sombra suave
            pintor.setBrush(QColor(0, 0, 0, 9))
            pintor.drawRoundedRect(tarjeta.adjusted(-i * 1.5, -i + 8, i * 1.5, i * 1.6 + 8), 30 + i, 30 + i)
        cuerpo = QLinearGradient(tarjeta.topLeft(), tarjeta.bottomLeft())
        cuerpo.setColorAt(0, QColor(34, 36, 45))
        cuerpo.setColorAt(1, QColor(16, 17, 22))
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(QColor(255, 255, 255, 20), 1))
        pintor.drawRoundedRect(tarjeta, 30, 30)
        pintor.setPen(QPen(QColor(255, 255, 255, 34), 1))
        pintor.drawLine(QPointF(tarjeta.left() + 34, tarjeta.top() + 1), QPointF(tarjeta.right() - 34, tarjeta.top() + 1))
        # la luz del color de la hora detrás de los ojos
        ojos = QPointF(0, -42)
        luz = QRadialGradient(ojos, 110)
        brillo = limitar((t - 0.3) / 0.6)
        luz.setColorAt(0, con_transparencia(self.acento, int(70 * brillo)))
        luz.setColorAt(1, con_transparencia(self.acento, 0))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(luz)
        pintor.drawEllipse(ojos, 110, 110)
        # los ojos despiertan (rayita -> abiertos), parpadean una vez y miran hacia el nombre
        apertura = suave(limitar((t - 0.35) / 0.45))
        if 1.75 < t < 1.92:
            apertura = 0.12
        mirar = (0, 2.5 * suave(limitar((t - 1.0) / 0.4)))
        pintar_ojos(pintor, ojos, 22, 30, max(0.08, apertura), mirar)
        # "Brooh": letra por letra, subiendo
        fuente = QFont(FUENTE_UI, 30, QFont.Bold)
        fuente.setLetterSpacing(QFont.AbsoluteSpacing, 1.5)
        pintor.setFont(fuente)
        metricas = QFontMetricsF(fuente)
        palabra = "Brooh"
        x = -metricas.horizontalAdvance(palabra) / 2
        for i, letra in enumerate(palabra):
            k = suave(limitar((t - 0.75 - i * 0.07) / 0.35))
            pintor.setOpacity(entra * (1 - sale * 0.85) * k)
            pintor.setPen(QColor(236, 238, 244))
            pintor.drawText(QPointF(x, 36 + 10 * (1 - k)), letra)
            x += metricas.horizontalAdvance(letra) + 1.5
        k = suave(limitar((t - 1.15) / 0.4))            # la pastillita de la versión
        pintor.setOpacity(entra * (1 - sale * 0.85) * k)
        pintor.setFont(QFont(FUENTE_UI, 7, QFont.Bold))
        etiqueta = QRectF(x + 8, 14, QFontMetricsF(QFont(FUENTE_UI, 7, QFont.Bold)).horizontalAdvance(NOMBRE_VERSION.upper()) + 12, 15)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(self.acento, 60))
        pintor.drawRoundedRect(etiqueta, 7.5, 7.5)
        pintor.setPen(self.acento.lighter(130))
        pintor.drawText(etiqueta, Qt.AlignCenter, NOMBRE_VERSION.upper())
        # saludo y fecha
        k = suave(limitar((t - 1.25) / 0.45))
        pintor.setOpacity(entra * (1 - sale * 0.85) * k)
        pintor.setFont(QFont(FUENTE_UI, 11))
        pintor.setPen(QColor(200, 204, 214))
        pintor.drawText(QRectF(-self.ANCHO / 2, 50, self.ANCHO, 22), Qt.AlignCenter, self.saludo)
        pintor.setFont(QFont(FUENTE_UI, 9))
        pintor.setPen(QColor(140, 146, 160))
        pintor.drawText(QRectF(-self.ANCHO / 2, 70, self.ANCHO, 18), Qt.AlignCenter, self.fecha)
        # la línea de carga: tus islas se preparan
        avance = suave(limitar((t - 0.9) / 1.6))
        riel = QRectF(-70, 96, 140, 3)
        pintor.setOpacity(entra * (1 - sale))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(255, 255, 255, 22))
        pintor.drawRoundedRect(riel, 1.5, 1.5)
        degradado = QLinearGradient(riel.topLeft(), riel.topRight())
        degradado.setColorAt(0, self.acento.darker(130))
        degradado.setColorAt(1, self.acento.lighter(120))
        pintor.setBrush(degradado)
        pintor.drawRoundedRect(QRectF(riel.left(), riel.top(), riel.width() * avance, 3), 1.5, 1.5)
        pintor.end()
