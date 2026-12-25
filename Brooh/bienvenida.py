"""La bienvenida (primera vez y políticas).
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


def colores_de_estilo(estilo, tono="claro"):
    """(cuerpo arriba, cuerpo abajo, ojo, brillo) de Brooh en un estilo, para las vistas previas.
    Salen de VARIANTES (temas.py): los mismos colores que usa el estilo de verdad."""
    datos = VARIANTES[variante_de(estilo, tono)]
    colores = dict(TEMAS[tema_de(estilo, tono)])
    colores.update(datos["colores"])
    arriba, abajo = datos["cuerpo"]
    brillo = QColor(*colores["brillo_ojos"]) if colores["brillo_ojos"] else None
    return arriba, abajo, QColor(*colores["ojo"]), brillo


class VentanaConTarjetas(VentanaPintada):
    """Lo que comparten la bienvenida y «Primeros pasos»: Brooh, que te sigue con la mirada, y sus tarjetas con ícono."""

    def __init__(self, brooh):
        super().__init__(brooh)
        self.t = 0.0
        self.mirada = QPointF(0, 0)
        self.fuente_grande = fuente("titulo", 21, QFont.Bold)
        self.fuente_media = QFont(FUENTE_UI, 11)

    def config(self):
        return self.brooh.config

    def paso(self):
        super().paso()
        self.t += MS_POR_PASO / 1000
        cursor = self.mapFromGlobal(QCursor.pos())
        centro = self.tarjeta_real().center()
        meta = QPointF(limitar((cursor.x() - centro.x()) / 60, -4, 4), limitar((cursor.y() - centro.y()) / 80, -3, 3))
        self.mirada += (meta - self.mirada) * 0.15

    def animando(self):
        return True                                    # aquí siempre se mueve algo

    def titulo(self, pintor, t, y, texto, subtitulo=""):
        pintor.setFont(self.fuente_grande)
        pintor.setPen(color_ventana("texto"))
        pintor.drawText(QRectF(t.left() + 24, y, t.width() - 48, 40), Qt.AlignCenter | Qt.TextDontClip, texto)
        if subtitulo:
            pintor.setFont(self.fuente_media)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(t.left() + 50, y + 40, t.width() - 100, 44), Qt.AlignHCenter | Qt.TextWordWrap, subtitulo)

    def brooh_mini(self, pintor, centro, ancho, alto, colores=None, apertura=None, feliz=False):
        """Brooh dibujado: su pantalla de vidrio y sus ojos (que te siguen con la mirada)."""
        arriba, abajo, ojo, brillo = colores or colores_de_estilo(estilo_valido(self.config().get("estilo")),
                                                                  self.config().get("tono", "claro"))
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
        if pintar_superficie(pintor, rect, RADIO_VENTANA.get(MATERIAL_ACTUAL, 16) * 0.7, "tarjeta") is not None:
            if elegida or encima:                              # el borde de luz encima del material
                pintor.setPen(QPen(con_transparencia(COLOR_LUZ, 255 if elegida else 90), 1.6))
                pintor.setBrush(Qt.NoBrush)
                radio = RADIO_VENTANA.get(MATERIAL_ACTUAL, 16) * 0.7
                pintor.drawRoundedRect(rect.adjusted(1, 1, -1, -1), radio, radio)
            return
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
        elif nombre == "sobre":
            pintor.drawRoundedRect(QRectF(c.x() - s * 0.7, c.y() - s * 0.48, s * 1.4, s * 0.96), 3, 3)
            pintor.drawPolyline(QPolygonF([c + QPointF(-s * 0.62, -s * 0.38), c + QPointF(0, s * 0.08),
                                           c + QPointF(s * 0.62, -s * 0.38)]))
        elif nombre == "escudo":
            forma = QPainterPath(c + QPointF(0, -s * 0.7))
            forma.lineTo(c + QPointF(s * 0.6, -s * 0.45))
            forma.quadTo(c + QPointF(s * 0.55, s * 0.4), c + QPointF(0, s * 0.72))
            forma.quadTo(c + QPointF(-s * 0.55, s * 0.4), c + QPointF(-s * 0.6, -s * 0.45))
            forma.closeSubpath()
            pintor.drawPath(forma)
        else:                                                  # los de la barra de Brooh
            pintar_icono(pintor, nombre, c, tamano / 24, COLOR_LUZ)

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

    def palomita(self, pintor, centro, elegida):
        pintor.setPen(QPen(COLOR_LUZ, 1.6))
        pintor.setBrush(COLOR_LUZ if elegida else Qt.NoBrush)
        pintor.drawEllipse(centro, 9, 9)
        if elegida:
            lapiz = QPen(COLOR_SOBRE_LUZ, 2)
            lapiz.setCapStyle(Qt.RoundCap)
            pintor.setPen(lapiz)
            pintor.drawPolyline(QPolygonF([centro + QPointF(-4, 0), centro + QPointF(-1, 3), centro + QPointF(4, -3)]))


class VentanaPoliticas(VentanaConTarjetas):
    """La bienvenida (la primera vez): pasos cortos y animados para conocer a Brooh, elegir cómo se ve,
    dónde vive, entender qué hace con tus datos, qué quieres dejar listo, y aceptar las políticas.
    Si solo cambiaron las políticas (una versión nueva), muestra únicamente lo nuevo y el último paso."""
    ANCHO, ALTO, TITULO = 640, 500, ""
    PASOS_PRIMERA_VEZ = ["hola", "aspecto", "lugar", "trato", "privacidad", "listo", "politicas"]
    LISTO = [("ia", "micro", "Brooh IA", "Dime «Oye Brooh» y te ayudo. Gratis y en tu PC."),
             ("correo", "sobre", "Tu Gmail", "Te aviso de lo importante.\nSolo lee."),
             ("agenda", "calendario", "Tus entregas", "Las de Classroom, Teams o tu plataforma.")]
    PASOS_ACTUALIZACION = ["novedades", "politicas"]

    def __init__(self, brooh, al_aceptar):
        super().__init__(brooh)
        self.al_aceptar = al_aceptar
        self.acepta = False
        self.elegidos = set()                       # lo que quiere dejar listo: sale primero en «Primeros pasos»
        primera_vez = not brooh.config.get("politicas")
        self.pasos = self.PASOS_PRIMERA_VEZ if primera_vez else self.PASOS_ACTUALIZACION
        self.indice = 0
        self.k_paso = 1.0                           # 0 → 1: la animación al cambiar de paso
        self.direccion = 1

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
        self.k_paso += (1.0 - self.k_paso) * 0.16

    def cambiar_estilo(self, estilo=None, tono=None):
        """Esta ventana cambia de estilo al instante: lo ves antes de decidir. (Brooh aún no está abierto,
        así que aquí no hace falta reiniciar: Brooh nace ya con el estilo elegido.)"""
        config = self.config()
        if estilo:
            config["estilo"] = estilo
        if tono:
            config["tono"] = tono
        aplicar_tema(estilo=config.get("estilo", "original"), tono=config.get("tono", "claro"))
        config["tema"] = TEMA_ACTUAL
        QApplication.setWindowIcon(icono_del_estilo())

    # ---------- zonas (dónde se puede tocar) ----------
    def zonas(self):
        t = self.tarjeta()
        z = super().zonas()
        abajo = t.bottom() - 54
        if self.indice > 0:
            z["atras"] = QRectF(t.left() + 24, abajo, 100, 36)
        z["siguiente"] = QRectF(t.right() - 204, abajo, 180, 36)
        paso = self.actual
        if paso == "aspecto":
            for i, (estilo, _) in enumerate(ESTILOS):
                z[f"estilo={estilo}"] = self.rect_estilo(i)
        elif paso == "trato":
            for i, (forma, _) in enumerate(TRATOS):
                z[f"trato={forma}"] = self.rect_trato(i)
        elif paso == "lugar":
            for i, (lugar, _) in enumerate(LUGARES):
                z[f"lugar={lugar}"] = self.rect_trato(i, 104, 132)
            for i, (forma, _) in enumerate(ISLAS_VISTA):
                z[f"islas={forma}"] = self.rect_islas(i)
        elif paso == "listo":
            for i, (nombre, *_) in enumerate(self.LISTO):
                z[f"listo={nombre}"] = self.rect_trato(i, 140, 190)
        elif paso == "politicas":
            z["leer"] = QRectF(t.left() + 60, t.top() + 300, 260, 24)
            z["casilla"] = QRectF(t.left() + 60, t.top() + 336, 360, 30)
        return z

    def rect_estilo(self, i):
        """Dos filas de tres."""
        t = self.tarjeta()
        ancho = (t.width() - 48 - 24) / 3
        return QRectF(t.left() + 24 + i % 3 * (ancho + 12), t.top() + 118 + i // 3 * 156, ancho, 146)

    def rect_trato(self, i, arriba=150, alto=150):
        """Tres en fila."""
        t = self.tarjeta()
        ancho = (t.width() - 48 - 24) / 3
        return QRectF(t.left() + 24 + i * (ancho + 12), t.top() + arriba, ancho, alto)

    def rect_islas(self, i):
        """Dos en fila."""
        t = self.tarjeta()
        ancho = (t.width() - 48 - 12) / 2
        return QRectF(t.left() + 24 + i * (ancho + 12), t.top() + 288, ancho, 88)

    def al_tocar(self, zona, punto):
        if zona == "cerrar":
            QApplication.quit()
        elif zona in ("ampliar", "fijar"):
            super().al_tocar(zona, punto)
        elif zona == "atras":
            self.ir(-1)
        elif zona == "siguiente":
            if self.actual == "politicas":
                if self.acepta:
                    self.aceptar()
            else:
                self.ir(1)
        elif zona.startswith("estilo="):
            self.cambiar_estilo(estilo=zona.split("=")[1])
        elif zona.startswith("tono="):
            self.cambiar_estilo(tono=zona.split("=")[1])
        elif zona.startswith("trato="):
            self.config()["trato"] = zona.split("=")[1]
        elif zona.startswith("islas="):
            self.config()["islas_vista"] = zona.split("=")[1]
        elif zona.startswith("lugar="):
            self.config()["lugar"] = zona.split("=")[1]
        elif zona.startswith("listo="):
            self.elegidos ^= {zona.split("=")[1]}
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
        if "listo" in self.pasos:
            config["pasos_elegidos"] = sorted(self.elegidos)
        guardar_config(config)
        actualizar_iconos_de_accesos(config)                   # Windows: los accesos directos con su ícono
        registro.info("Bienvenida: estilo %s, lugar %s, deja listo %s", config.get("estilo"), config.get("lugar"), sorted(self.elegidos))
        self.close()
        self.al_aceptar()

    # ---------- dibujo ----------
    def texto_boton(self):
        if self.actual == "listo" and not self.elegidos:
            return "Ahora no"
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
        if self.actual != "politicas" or self.acepta:
            self.boton(pintor, zonas["siguiente"], self.texto_boton(), "siguiente", principal=True)
        else:
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(color_ventana("vidrio", 12))
            pintor.drawRoundedRect(zonas["siguiente"], 18, 18)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("tenue"))
            pintor.drawText(zonas["siguiente"], Qt.AlignCenter, self.texto_boton())

    # --- cada paso ---
    def pintar_hola(self, pintor, t):
        brinco = math.sin(self.t * 2.2) * 3
        self.brooh_mini(pintor, QPointF(t.center().x(), t.top() + 150 + brinco), 210, 112)
        self.titulo(pintor, t, t.top() + 232, "Hola, soy Brooh", "Vivo en tu pantalla y te ayudo en tu día.")
        chips = ["Brooh IA", "Agenda", "Libreta", "PDF", "Modo enfoque", "Del celular"]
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
        pintor.drawText(QRectF(t.left(), t.top() + 88, t.width(), 20), Qt.AlignCenter, "Lo puedes cambiar después")
        config = self.config()
        descripciones = {"original": "Negro y azul, como una cocina moderna", "estandar": "Gris oscuro y cristal, el primero",
                         "relieve": "Negro mate en relieve, sobrio",
                         "analogico": "Tela, aluminio y cuero, como una radio", "abismo": "Azul noche, plata y motas de luz",
                         "ruinas": "Piedra, oro viejo y luciérnagas"}
        elegido_ahora = estilo_valido(config.get("estilo", "original"))
        for i, (estilo, nombre) in enumerate(ESTILOS):
            caja = self.rect_estilo(i)
            elegido = elegido_ahora == estilo
            self.tarjetita(pintor, caja, self.encima == f"estilo={estilo}", elegido)
            colores = colores_de_estilo(estilo, config.get("tono", "claro"))
            alza = -4 if elegido else 0
            self.brooh_mini(pintor, QPointF(caja.center().x(), caja.top() + 44 + alza), 96, 50, colores,
                            feliz=elegido and (self.t % 5) < 0.8)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(caja.left(), caja.top() + 80, caja.width(), 22), Qt.AlignCenter, nombre)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(caja.left() + 10, caja.top() + 102, caja.width() - 20, 40), Qt.AlignHCenter | Qt.TextWordWrap,
                            descripciones[estilo])

    def pintar_trato(self, pintor, t):
        self.titulo(pintor, t, t.top() + 50, "¿Cómo te llamo?", "Así te saludo cada día. Lo puedes cambiar en Ajustes.")
        nombre, elegido = nombre_de_usuario(), self.config().get("trato", "nombre")
        for i, (forma, etiqueta) in enumerate(TRATOS):
            caja = self.rect_trato(i)
            aparece = suave(limitar((self.k_paso - 0.3 - i * 0.1) / 0.4)) if self.k_paso < 1 else 1
            caja.translate(0, 10 * (1 - aparece))
            self.tarjetita(pintor, caja, self.encima == f"trato={forma}", elegido == forma)
            self.brooh_mini(pintor, QPointF(caja.center().x(), caja.top() + 44), 80, 42, feliz=elegido == forma and (self.t % 5) < 0.8)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(caja.left(), caja.top() + 78, caja.width(), 22), Qt.AlignCenter, etiqueta)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            ejemplo = trato({"trato": forma}, nombre)
            pintor.drawText(QRectF(caja.left() + 10, caja.top() + 102, caja.width() - 20, 40), Qt.AlignHCenter | Qt.TextWordWrap,
                            f"Buenos días, {ejemplo}" if ejemplo else "Buenos días")

    def pintar_privacidad(self, pintor, t):
        self.titulo(pintor, t, t.top() + 44, "Tu privacidad, primero", "Lo importante, en corto:")
        filas = [("casa", "Todo se queda en tu PC", "Uso internet para el clima, versiones nuevas y lo que conectes."),
                 ("micro", "El micrófono, solo si quieres", "Para hablarme o llamarme con «Oye Brooh». Lo puedes apagar."),
                 ("escudo", "El escudo del modo enfoque", "Cierra distracciones como TikTok. Lo puedes apagar."),
                 ("mano", "Tú decides", "Antes de borrar algo, te pregunto.")]
        if ES_MAC:
            filas[3] = ("pantalla", "Permisos de tu Mac", "Automatización para tu música, y grabar pantalla para la captura.")
        for i, (icono, titulo, texto) in enumerate(filas):
            aparece = suave(limitar((self.k_paso - i * 0.1) / 0.6))
            self.fila_con_icono(pintor, QRectF(t.left() + 40 + 16 * (1 - aparece), t.top() + 128 + i * 74, t.width() - 80, 62), icono, titulo, texto)

    def pintar_lugar(self, pintor, t):
        self.titulo(pintor, t, t.top() + 44, "¿Dónde vivo?")
        for i, (lugar, nombre) in enumerate(LUGARES):
            caja = self.rect_trato(i, 104, 132)
            elegido = self.config().get("lugar", "arriba") == lugar
            self.tarjetita(pintor, caja, self.encima == f"lugar={lugar}", elegido)
            self.mini_pantalla(pintor, QPointF(caja.center().x(), caja.top() + 54), lugar)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(caja.left(), caja.bottom() - 34, caja.width(), 22), Qt.AlignCenter, nombre)
        pintor.setFont(self.fuente)
        pintor.setPen(color_ventana("suave"))
        pintor.drawText(QRectF(t.left() + 24, t.top() + 252, t.width() - 48, 24), Qt.AlignCenter, "Mis islas llevan la hora, el clima, tu música y tu PC")
        textos = {"siempre": "Siempre a la vista", "al_acercar": "Al acercar el mouse"}
        for i, (forma, _) in enumerate(ISLAS_VISTA):
            caja = self.rect_islas(i)
            elegida = self.config().get("islas_vista", "siempre") == forma
            self.tarjetita(pintor, caja, self.encima == f"islas={forma}", elegida)
            self.mini_islas(pintor, QPointF(caja.center().x(), caja.top() + 32), forma)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(caja.left(), caja.bottom() - 30, caja.width(), 22), Qt.AlignCenter, textos[forma])
        pintor.setFont(self.fuente_chica)
        pintor.setPen(color_ventana("tenue"))
        pintor.drawText(QRectF(t.left() + 40, t.top() + 390, t.width() - 80, 20), Qt.AlignCenter, "Lo cambias cuando quieras en Ajustes.")

    def mini_pantalla(self, pintor, centro, lugar):
        """Tu pantalla en chiquito, con Brooh y sus islas en ese lugar."""
        caja = QRectF(centro.x() - 58, centro.y() - 36, 116, 72)
        pintor.setPen(QPen(color_ventana("vidrio", 60), 1.4))
        pintor.setBrush(color_ventana("vidrio", 10))
        pintor.drawRoundedRect(caja, 7, 7)
        de_lado = lugar != "arriba"
        x = caja.center().x() if not de_lado else caja.left() + 9 if lugar == "izquierda" else caja.right() - 9
        lugar_brooh = QPointF(x, caja.center().y() if de_lado else caja.top() + 9)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(COLOR_LUZ, 80))
        for lado in (-1, 1):                                          # las islas, a sus lados
            isla = lugar_brooh + (QPointF(0, 23 * lado) if de_lado else QPointF(27 * lado, 0))
            medida = QSizeF(9, 14) if de_lado else QSizeF(18, 7)
            pintor.drawRoundedRect(QRectF(isla - QPointF(medida.width() / 2, medida.height() / 2), medida), 3, 3)
        cuerpo = QSizeF(12, 26) if de_lado else QSizeF(30, 12)
        pintor.setBrush(COLOR_LUZ)
        pintor.drawRoundedRect(QRectF(lugar_brooh - QPointF(cuerpo.width() / 2, cuerpo.height() / 2), cuerpo), 5, 5)
        pintor.setBrush(COLOR_SOBRE_LUZ)
        cierra = 0.2 if (self.t % 4.2) < 0.14 else 1.0                # parpadea con el de arriba
        for lado in (-1, 1):
            pintor.drawEllipse(lugar_brooh + (QPointF(0, 5 * lado) if de_lado else QPointF(5 * lado, 0)), 1.7, 2.6 * cierra)

    def mini_islas(self, pintor, centro, forma):
        """El dibujito de cada tarjeta: la consola con sus islas, o sus rayitas y el mouse que las hace salir."""
        sale = 1.0 if forma == "siempre" else suave(limitar(math.sin(self.t * 1.6) * 1.4 + 0.4))   # salen y se esconden
        pintor.save()
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color_ventana("vidrio", 26))
        pintor.drawRoundedRect(QRectF(centro.x() - 22, centro.y() - 12, 44, 20), 7, 7)          # la consola
        for dx, ancho in ((-62, 34), (46, 30), (82, 22)):
            x = centro.x() + dx - (ancho / 2 if dx < 0 else 0) + (6 if dx < 0 else -6)
            alto = mezclar(3, 16, sale)
            pintor.setBrush(con_transparencia(COLOR_LUZ, int(mezclar(110, 60, sale))))
            pintor.drawRoundedRect(QRectF(x, centro.y() - 12, ancho, alto), min(5, alto / 2), min(5, alto / 2))
        if forma == "al_acercar":                                     # el mouse que sube a la orilla
            punta = QPointF(centro.x() + 30, centro.y() + 26 - 22 * sale)
            flecha = QPolygonF([punta, punta + QPointF(0, 13), punta + QPointF(3.5, 9.5), punta + QPointF(6.5, 14),
                                punta + QPointF(8.5, 13), punta + QPointF(5.5, 8.5), punta + QPointF(10, 8.5)])
            pintor.setPen(QPen(QColor(0, 0, 0, 120), 1))
            pintor.setBrush(QColor(255, 255, 255))
            pintor.drawPolygon(flecha)
        pintor.restore()

    def pintar_listo(self, pintor, t):
        self.titulo(pintor, t, t.top() + 50, "¿Qué dejamos listo?", "Elige lo que te sirva. Te guío al terminar.")
        for i, (nombre, icono, titulo, texto) in enumerate(self.LISTO):
            aparece = suave(limitar((self.k_paso - i * 0.12) / 0.6))
            caja = self.rect_trato(i, 140, 190).translated(0, 14 * (1 - aparece))
            elegida = nombre in self.elegidos
            self.tarjetita(pintor, caja, self.encima == f"listo={nombre}", elegida)
            self.icono(pintor, icono, QPointF(caja.center().x(), caja.top() + 54), 30)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(caja.left(), caja.top() + 98, caja.width(), 22), Qt.AlignCenter, titulo)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(caja.left() + 14, caja.top() + 124, caja.width() - 28, 56), Qt.AlignHCenter | Qt.TextWordWrap, texto)
            self.palomita(pintor, QPointF(caja.right() - 22, caja.top() + 22), elegida)
        pintor.setFont(self.fuente_chica)
        pintor.setPen(color_ventana("tenue"))
        pintor.drawText(QRectF(t.left() + 40, t.top() + 350, t.width() - 80, 40), Qt.AlignHCenter | Qt.TextWordWrap,
                        "Todavía no se descarga ni se conecta nada.")

    def pintar_novedades(self, pintor, t):
        self.titulo(pintor, t, t.top() + 44, "Brooh se actualizó", "Esto es lo nuevo:")
        filas = [("micro", "Dime «Oye Brooh»", "Platica conmigo sin tocar nada. Gratis y en tu PC."),
                 ("calendario", "Agenda y Libreta", "Tus apuntes, tareas y entregas. Te aviso antes."),
                 ("celular", "Del celular", "Manda fotos a tu PC escaneando un código."),
                 ("pantalla", "Vivo donde quieras", "Arriba o en un costado. Está en Ajustes, Apariencia.")]
        for i, (icono, titulo, texto) in enumerate(filas):
            aparece = suave(limitar((self.k_paso - i * 0.1) / 0.6))
            self.fila_con_icono(pintor, QRectF(t.left() + 40 + 16 * (1 - aparece), t.top() + 128 + i * 74, t.width() - 80, 62), icono, titulo, texto)

    def pintar_politicas(self, pintor, t):
        self.titulo(pintor, t, t.top() + 50, "Último paso", "Es una beta: si algo falla, cuéntanos.")
        self.fila_con_icono(pintor, QRectF(t.left() + 40, t.top() + 168, t.width() - 80, 92), "candado",
                            "Nuestras políticas, en una frase",
                            "Tus datos se quedan en tu computadora. Sin anuncios ni ventas. Lo opcional lo decides tú.")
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
