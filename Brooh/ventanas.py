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
import recados
from comandos import COMANDOS, INTERRUPTORES, icono_comando
from actualizaciones import se_puede_actualizar
from estirar import BordesParaEstirar, pintar_agarradera
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema


# ==================================================================
#  VENTANAS DE BROOH: Ajustes y Políticas (mismo estilo de vidrio 3D)
# ==================================================================
ESCALAS = [("pequeno", "Pequeño", 0.85), ("estandar", "Estándar", 1.0), ("grande", "Grande", 1.25), ("ultra", "Ultra", 1.5)]
POLITICAS_VERSION = "2026-12-24"                 # Brooh instala Ollama si dices que sí, y cierra sin preguntar (se piden otra vez)
URL_POLITICAS = "https://github.com/AlanMartinezzzz/MyBrooh/blob/main/docs/politicas.md"
URL_REPORTAR = "https://github.com/AlanMartinezzzz/MyBrooh/issues/new"
URL_PAGINA_DESCARGA = "https://alanmartinezzzz.github.io/MyBrooh/#descargar"
URL_SEGURIDAD = "https://github.com/AlanMartinezzzz/MyBrooh/blob/main/SECURITY.md"


def factor_de_escala(clave):
    return next((f for c, _, f in ESCALAS if c == clave), 1.0)


ARGUMENTO_APARIENCIA = "--abrir-apariencia"   # al reiniciar por un estilo nuevo: abre Ajustes → Apariencia


def reiniciar_brooh(extra=()):
    """Cierra Brooh y lo vuelve a abrir (para aplicar el tamaño o el estilo nuevo).
    extra: argumentos para el Brooh nuevo (por ejemplo ARGUMENTO_APARIENCIA)."""
    # Los de un solo uso no se heredan: el Brooh nuevo no debe esperar al escritorio ni reabrir Ajustes otra vez
    argumentos = [a for a in sys.argv[1:] if a not in (ARGUMENTO_INICIO_WINDOWS, ARGUMENTO_APARIENCIA, ARGUMENTO_REINICIO)]
    argumentos += [ARGUMENTO_REINICIO, *extra]
    if getattr(sys, "frozen", False):
        QProcess.startDetached(sys.executable, argumentos)
    else:
        QProcess.startDetached(sys.executable, [str(ARCHIVO_PRINCIPAL)] + argumentos)
    QApplication.exit()                                # no quit(): una ventana abierta podría impedirlo


def pintar_vidrio_ventana(pintor, t):
    """Estándar: el cuerpo de vidrio de una ventana, con su sombra."""
    pintor.setPen(Qt.NoPen)
    for i in range(12, 0, -1):                           # sombra suave (ventana que flota)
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


def pintar_tarjeta(pintor, t, ambiente=True):
    """El cuerpo de una ventana de Brooh con el material y el ambiente de su estilo. La usan las ventanas y los cuadros."""
    pintor.setPen(Qt.NoPen)
    radio = RADIO_VENTANA.get(MATERIAL_ACTUAL, 22)
    if pintar_superficie(pintor, t, radio, "ventana") is None:   # Estándar: el vidrio de siempre
        dibujo_guardado(pintor, "tarjeta", t, 26, lambda p: pintar_vidrio_ventana(p, t))
    forma = QPainterPath()                              # el lugar donde vive el estilo, detrás de todo el texto
    forma.addRoundedRect(t, radio, radio)
    if ambiente:
        pintar_ambiente(pintor, t, time.monotonic(), forma)


class VentanaPintada(QWidget):
    """Base de las ventanas de Brooh: tarjeta de vidrio con sombra, encabezado para arrastrarla, ✕ para cerrar,
    y botones que se iluminan, se hunden al presionarlos y hacen "pop" al soltarlos.
    Se estira desde cualquier orilla: todo su contenido crece igual, y la próxima vez se abre del mismo tamaño.
    El botón junto a la ✕, F11 o doble clic arriba la amplían a toda la pantalla. La chincheta la deja encima de todo
    o la vuelve una ventana normal, con su lugar en la barra de tareas; cada ventana recuerda cómo la dejaste."""
    ANCHO, ALTO, TITULO = 600, 420, ""
    FIJADA = True                                     # cómo se abre la primera vez: encima de todo, o como una ventana normal
    ZOOM_MAXIMO = None                                # con un número, sus letras no crecen más que eso: el resto es espacio para trabajar

    def __init__(self, brooh):
        self.fijada = brooh.config.get("fijadas", {}).get(type(self).__name__, self.FIJADA) is not False
        super().__init__(None, self.banderas())
        self.setWindowTitle(f"{self.TITULO} - Brooh" if self.TITULO and "Brooh" not in self.TITULO else self.TITULO or "Brooh")   # lo que dice la barra de tareas
        self.setAttribute(Qt.WA_TranslucentBackground)
        siempre_visible_en_mac(self)
        self.setMouseTracking(True)
        self.brooh = brooh
        self.reloj_tamano = QTimer(self)                  # guarda el tamaño cuando terminas de estirar
        self.reloj_tamano.setSingleShot(True)
        self.reloj_tamano.timeout.connect(self.guardar_tamano)
        self.normal = QSize(self.ANCHO + 40, self.ALTO + 40)
        self.setMinimumSize(self.normal * 0.85)
        self.resize(tamano_guardado(brooh.config, type(self).__name__) or self.normal)
        self.vuelo, self.de_antes = None, None        # cuando cambia de tamaño sola, y dónde estaba antes de ampliarse
        self.orillas = BordesParaEstirar(self, self.tarjeta_real)
        self.encima = self.presionado = None
        self.arrastre = None
        self.rebote = {}
        self.resortes = {}                             # {control: [dónde va su marca, su velocidad, a dónde va]}
        self.k, self.foto = 0.0, None                  # animación de entrada, y su dibujo mientras dura
        self.dibujos = 0
        self.fuente = fuente("texto", 10)                 # las letras del estilo (temas.py → fuente())
        self.fuente_chica = fuente("texto", 9)
        self.fuente_negrita = fuente("texto", 10, QFont.DemiBold)
        self.fuente_titulo = fuente("titulo", 14, QFont.Bold)
        self.reloj = QTimer(self)
        self.reloj.setTimerType(Qt.PreciseTimer)          # el reloj normal de Windows va de 15 en 15 ms: daba tirones
        self.reloj.timeout.connect(self.paso)
        self.reloj.start(MS_POR_PASO)

    def tarjeta(self):
        """La tarjeta en las medidas del dibujo: las de siempre, aunque la ventana esté más grande o más chica."""
        z, m = self.escala_ventana(), self.medida()
        if self.ZOOM_MAXIMO and self.esta_amplia():          # a toda la pantalla no hay sombra que cuidar: llega a las orillas
            return QRectF(6, 2, m.width() / z - 12, m.height() / z - 8)
        return QRectF(20, 16, m.width() / z - 40, m.height() / z - 40)

    def medida(self):
        """Para qué tamaño se acomoda: el suyo, o al que va volando."""
        return self.vuelo[3].size() if self.vuelo else self.size()

    def escala_ventana(self):
        m = self.medida()
        return min(m.width() / self.normal.width(), m.height() / self.normal.height(), self.ZOOM_MAXIMO or 99)

    def tarjeta_real(self):
        """La tarjeta en píxeles de la ventana."""
        t, z = self.tarjeta(), self.escala_ventana()
        real = QRectF(t.x() * z, t.y() * z, t.width() * z, t.height() * z)
        if self.vuelo is None:
            return real
        ahora, m = self.lugar_en_vuelo(), self.medida()
        return QTransform.fromTranslate(ahora.x(), ahora.y()).scale(ahora.width() / m.width(), ahora.height() / m.height()).mapRect(real)

    def resizeEvent(self, evento):
        self.reloj_tamano.start(700)
        self.repartir()

    def repartir(self):
        """Cada ventana pone aquí en su lugar lo que no está pintado, como un campo de texto."""

    # --- ampliarse ---
    def lugar_amplio(self, pantalla=None):
        """Lo más grande que cabe sin tapar a Brooh, que vive arriba. Las de contenido fijo crecen sin deformarse."""
        area = (pantalla or self.screen()).availableGeometry().adjusted(0, SEPARACION + TRAPECIO_ALTO + 6, 0, 0)
        lugar = QRect(QPoint(), (area.size() if self.ZOOM_MAXIMO else self.normal.scaled(area.size(), Qt.KeepAspectRatio))
                      .expandedTo(self.minimumSize()))
        lugar.moveCenter(area.center())
        return lugar

    def esta_amplia(self):
        return self.medida() == self.lugar_amplio().size()

    def ampliar(self):
        """A toda la pantalla, y otra vez para volver a como estaba."""
        if self.vuelo is not None:
            return
        if not self.esta_amplia():
            self.de_antes = self.geometry()
            self.volar(self.lugar_amplio())
            return
        normal = QRect(QPoint(), self.normal)
        normal.moveCenter(self.screen().availableGeometry().center())
        self.volar(self.de_antes or normal)

    def volar(self, hasta):
        """Lleva la ventana a ese lugar: la foto de como estaba se estira mientras aparece la de como queda.
        Entre las dos solo se mueven fotos, así no importa cuánto tenga adentro."""
        desde, antes = self.geometry(), self.grab()
        todo = desde.united(hasta)                           # mientras vuela, la ventana cubre los dos lugares
        self.vuelo = (antes, *(QRectF(g.translated(-todo.topLeft())) for g in (desde, hasta)), hasta)
        self.k, self.foto = 1.0, None
        self.setGeometry(todo)
        self.repartir()
        self.foto = self.grab(QRect(QPoint(), hasta.size()))
        self.k = 0.0
        self.repartir()

    def lugar_en_vuelo(self):
        _, a, b, _ = self.vuelo
        k = suave(limitar(self.k))
        return QRectF(mezclar(a.x(), b.x(), k), mezclar(a.y(), b.y(), k),
                      mezclar(a.width(), b.width(), k), mezclar(a.height(), b.height(), k))

    def guardar_tamano(self):
        guardar_tamano(self.brooh.config, type(self).__name__, self.size())

    def mostrar(self):
        pantalla = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        area, amplia = pantalla.availableGeometry(), self.lugar_amplio(pantalla)
        self.resize(self.size().boundedTo(area.size()))
        self.move(area.center().x() - self.width() // 2, area.center().y() - self.height() // 2)
        if self.size() == amplia.size():                     # la cerraste ampliada: así se abre
            self.move(amplia.topLeft())
        self.k = 0.0
        self.repartir()
        self.tomar_foto()                                 # lo pesado va antes: al mostrarse sale Brooh, y su viaje no se traba
        self.show()
        self.reloj_tamano.stop()                          # solo se recuerda el tamaño que le das tú, no el recorte de una pantalla chica
        self.raise_()
        self.activateWindow()
        traer_brooh_al_frente(self)

    def paso(self):
        if self.k < 0.995:
            self.k += (1.0 - self.k) * (0.16 if self.vuelo else 0.22)
            if self.k >= 0.995:
                self.llegar()
        for zona in list(self.rebote):
            self.rebote[zona] *= 0.86
            if self.rebote[zona] < 0.02:
                del self.rebote[zona]
        for resorte in self.resortes.values():
            x, v, meta = resorte
            v = (v + (meta - x) * 0.16) * 0.6
            resorte[:2] = (meta, 0.0) if abs(meta - x) + abs(v) < 0.002 else (x + v, v)
        self.dibujos += 1
        if self.dibujos % 4 == 0 or self.animando():        # quieta se dibuja menos veces: gasta mucho menos procesador
            self.update()

    def llegar(self):
        """Terminó de entrar, o de volar a su tamaño nuevo: lo que no está pintado vuelve a su lugar."""
        if self.vuelo:
            hasta, self.vuelo = self.vuelo[3], None
            self.setGeometry(hasta)
            self.orillas.acomodar()
        self.k = 1.0
        self.repartir()
        self.update()

    def animando(self):
        return self.k < 0.995 or bool(self.rebote) or self.presionado is not None or getattr(self.brooh, "bombo", 0) > 0.03 or \
            any(v or x != meta for x, v, meta in self.resortes.values())

    def zonas(self):
        t = self.tarjeta()
        return {"cerrar": QRectF(t.right() - 42, t.top() + 14, 26, 26), "ampliar": QRectF(t.right() - 74, t.top() + 14, 26, 26),
                "fijar": QRectF(t.right() - 106, t.top() + 14, 26, 26)}

    def zona_en(self, punto):
        return next((z for z, r in self.zonas().items() if r.contains(punto)), None)

    def mousePressEvent(self, evento):
        if evento.button() != Qt.LeftButton or self.vuelo:
            return
        punto = evento.position() / self.escala_ventana()
        self.presionado = self.zona_en(punto)
        if self.presionado is None and punto.y() < self.tarjeta().top() + 52:
            self.arrastre = evento.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, evento):
        if self.arrastre is not None:
            self.move(evento.globalPosition().toPoint() - self.arrastre)
            return
        encima = self.zona_en(evento.position() / self.escala_ventana())
        if encima != self.encima:
            self.encima = encima
            self.setToolTip(self.ayuda_de(encima or ""))
            self.update()
        self.setCursor(Qt.PointingHandCursor if self.encima else Qt.ArrowCursor)

    def mouseReleaseEvent(self, evento):
        if self.arrastre is not None:
            self.arrastre = None
            return
        punto = evento.position() / self.escala_ventana()
        zona = self.zona_en(punto)
        if zona and zona == self.presionado:
            self.rebote[zona] = 1.0
            self.brooh.sonar(self.sonido_de(zona))
            self.al_tocar(zona, punto)
        self.presionado = None

    def mouseDoubleClickEvent(self, evento):
        """Doble clic arriba: lo mismo que el botón de ampliar."""
        punto = evento.position() / self.escala_ventana()
        if self.zona_en(punto) is not None or punto.y() > self.tarjeta().top() + 52:
            self.mousePressEvent(evento)                  # dos clics rápidos en un botón cuentan como dos
            return
        self.ampliar()

    def keyPressEvent(self, evento):
        if evento.key() == Qt.Key_Escape:
            self.al_tocar("cerrar", QPointF())
        elif evento.key() == Qt.Key_F11:
            self.ampliar()

    def ayuda_de(self, zona):
        """Lo que se lee al dejar el mouse encima de un botón que solo tiene dibujo."""
        if zona == "fijar":
            return "Dejar de estar encima de todo" if self.fijada else "Dejar encima de todo"
        return ("Regresar" if self.esta_amplia() else "Ampliar") if zona == "ampliar" else ""

    def hacia(self, cual, meta):
        """Dónde va ahora la marca de un control que se desliza hasta su opción elegida, con un rebote chiquito al llegar."""
        resorte = self.resortes.setdefault(cual, [meta, 0.0, meta])
        resorte[2] = meta
        return resorte[0]

    def sonido_de(self, zona):
        """Tocar no suena; encender algo sí (ver Ajustes)."""

    def al_tocar(self, zona, punto):
        if zona == "cerrar":
            self.close()
        elif zona == "ampliar":
            self.ampliar()
        elif zona == "fijar":
            self.fijar()

    def banderas(self):
        """Fijada: encima de todo y sin lugar en la barra de tareas. Suelta: una ventana normal."""
        return Qt.FramelessWindowHint | (Qt.WindowStaysOnTopHint | Qt.Tool if self.fijada else Qt.Window)

    def fijar(self):
        self.fijada = not self.fijada
        self.brooh.config.setdefault("fijadas", {})[type(self).__name__] = self.fijada
        guardar_config(self.brooh.config)
        donde = self.geometry()
        self.setWindowFlags(self.banderas())                 # cambiar las banderas la esconde: se vuelve a mostrar igual
        siempre_visible_en_mac(self)
        self.setGeometry(donde)
        self.show()
        self.raise_()
        self.activateWindow()

    # --- dibujo común ---
    def paintEvent(self, evento):
        pintor = QPainter(self)
        if self.vuelo and (self.foto or self.k < 0.995):
            ahora = self.lugar_en_vuelo()
            nueva = limitar(suave(limitar(self.k)) * 2.5)                            # la de antes se va pronto: mover una sola foto es fluido
            for foto, cuanto in ((self.vuelo[0], (1 - nueva) * 4), (self.foto, nueva)):
                if cuanto > 0:
                    pintor.setOpacity(limitar(cuanto))
                    pintor.drawPixmap(ahora, foto, QRectF(foto.rect()))
            return
        sirve = self.foto is not None and self.foto.size() == self.size() * self.devicePixelRatioF()
        if self.k >= 0.995 and not (sirve and self.espera_a_brooh()):
            self.foto = None
            self.pintar(pintor)
            return
        if not sirve:                                        # al abrirse se dibuja una sola vez; crecer esa foto es fluido
            self.tomar_foto()
        k = suave(limitar(self.k))
        pintor.setRenderHint(QPainter.SmoothPixmapTransform)
        pintor.setOpacity(k)
        c = self.tarjeta_real().center()
        pintor.translate(c)
        pintor.scale(0.96 + 0.04 * k, 0.96 + 0.04 * k)
        pintor.translate(-c)
        pintor.drawPixmap(0, 0, self.foto)

    def tomar_foto(self):
        dpr = self.devicePixelRatioF()
        self.foto = QPixmap(self.size() * dpr)
        self.foto.setDevicePixelRatio(dpr)
        self.foto.fill(Qt.transparent)
        con_foto = QPainter(self.foto)
        with guardar_de_una():
            self.pintar(con_foto)
        con_foto.end()

    def espera_a_brooh(self):
        """Ya se abrió, pero su personaje viene en camino: sigue en foto hasta que llegue, salvo que la toques.
        Dibujarla entera le quitaba cuadros al viaje."""
        actor = getattr(self.brooh, "actor", None)
        return actor is not None and actor.viaja_a(self) and self.encima is None and not self.animando()

    def pintar(self, pintor):
        self.memoria = {}                                    # lo calculado una vez sirve para todo el cuadro
        try:
            self.pintar_todo(pintor)
        finally:
            self.memoria = None

    def recordar(self, clave, calcular):
        """Mientras se dibuja un cuadro, calcula una sola vez (zonas, partes...). Fuera del dibujo siempre calcula: algo pudo cambiar."""
        memoria = getattr(self, "memoria", None)
        if memoria is None:
            return calcular()
        if clave not in memoria:
            memoria[clave] = calcular()
        return memoria[clave]

    def pintar_todo(self, pintor):
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        pintor.scale(self.escala_ventana(), self.escala_ventana())
        t = self.tarjeta()
        pintar_tarjeta(pintor, t)
        if hasattr(self.brooh, "pintar_onda"):            # con tu música, el bombo también se siente aquí
            self.brooh.pintar_onda(pintor, t, RADIO_VENTANA.get(MATERIAL_ACTUAL, 22))
        pintor.setFont(self.fuente_titulo)
        pintor.setPen(color_ventana("texto"))
        pintor.drawText(QRectF(t.left() + 24, t.top() + 12, 400, 30), Qt.AlignLeft | Qt.AlignVCenter, self.TITULO)
        zonas, a = self.zonas(), 4.5
        rayas = {"cerrar": [[(-4, -4), (4, 4)], [(-4, 4), (4, -4)]],
                 "ampliar": [[(0.9, -a), (0.9, -0.9), (a, -0.9)], [(-0.9, a), (-0.9, 0.9), (-a, 0.9)]] if self.esta_amplia() else
                            [[(0.5, -a), (a, -a), (a, -0.5)], [(-0.5, a), (-a, a), (-a, 0.5)]]}
        for zona in rayas.keys() & zonas.keys():
            centro = zonas[zona].center()
            color = self.boton_redondo(pintor, centro, zona)
            pintor.setPen(QPen(color, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            pintor.setBrush(Qt.NoBrush)
            for raya in rayas[zona]:
                pintor.drawPolyline(QPolygonF([centro + QPointF(*p) for p in raya]))
        if "fijar" in zonas:
            centro = zonas["fijar"].center()
            color = QColor(self.boton_redondo(pintor, centro, "fijar"))
            if not self.fijada:
                color.setAlphaF(color.alphaF() * 0.6)
            pintar_icono(pintor, "chincheta" if self.fijada else "chincheta_suelta", centro,
                         0.78 + 0.16 * math.sin(self.rebote.get("fijar", 0.0) * math.pi), color)
        self.pintar_contenido(pintor)
        pintar_agarradera(pintor, t, color_ventana("tenue"))

    def pintar_contenido(self, pintor):
        pass

    def boton_redondo(self, pintor, centro, zona, radio=13):
        """El cuerpo de un botón con puro dibujo. Devuelve de qué color va lo que lleva encima."""
        pintor.setPen(Qt.NoPen)
        color = pintar_boton_material(pintor, QRectF(centro.x() - radio, centro.y() - radio, radio * 2, radio * 2),
                                      encima=self.encima == zona, redondo=True)
        if color is None:
            pintor.setBrush(color_ventana("vidrio", 30 if self.encima == zona else 12))
            pintor.drawEllipse(centro, radio, radio)
        return color or color_ventana("texto")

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

    def pildora(self, pintor, celda):
        """El fondo de la opción elegida. Devuelve de qué color va su texto."""
        color = pintar_opcion_elegida(pintor, celda)
        if color is not None:
            return color
        radio = celda.height() / 2
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(0, 0, 0, 60))
        pintor.drawRoundedRect(celda.translated(0, 1), radio, radio)
        relieve = QLinearGradient(celda.topLeft(), celda.bottomLeft())
        relieve.setColorAt(0, COLOR_LUZ.lighter(112))
        relieve.setColorAt(1, COLOR_LUZ.darker(120))
        pintor.setBrush(relieve)
        pintor.drawRoundedRect(celda, radio, radio)
        return COLOR_SOBRE_LUZ

    def segmentos(self, pintor, rect, opciones, elegida, prefijo):
        """Un control con canal hundido; la opción elegida "sale" con luz, y la luz se desliza de una a otra."""
        pintor.setPen(Qt.NoPen)
        radio = RADIO_BOTON_MATERIAL.get(MATERIAL_ACTUAL, rect.height() / 2) or rect.height() / 2
        if not pintar_pozo(pintor, rect, min(radio, rect.height() / 2)):
            pintor.setBrush(color_ventana("canal"))
            pintor.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
        ancho = rect.width() / len(opciones)
        cual, color_elegida = next((i for i, (valor, _) in enumerate(opciones) if valor == elegida), None), None
        if cual is not None:
            va = limitar(self.hacia(prefijo, float(cual)), 0, len(opciones) - 1)
            color_elegida = self.pildora(pintor, QRectF(rect.left() + va * ancho + 2, rect.top() + 2, ancho - 4, rect.height() - 4))
        pintor.setPen(Qt.NoPen)
        for i, (valor, texto) in enumerate(opciones):
            celda = QRectF(rect.left() + i * ancho + 2, rect.top() + 2, ancho - 4, rect.height() - 4)
            zona = f"{prefijo}={valor}"
            if valor != elegida and self.encima == zona:
                pintor.setBrush(color_ventana("vidrio", 22))
                pintor.drawRoundedRect(celda, celda.height() / 2, celda.height() / 2)
            pintor.setFont(self.fuente_negrita if valor == elegida else self.fuente_chica)
            if pintor.fontMetrics().horizontalAdvance(texto) > celda.width() - 6:   # no cabe (p. ej. «Analógico»)
                chica = QFont(self.fuente_chica)
                chica.setBold(valor == elegida)
                if (sobra := QFontMetricsF(chica).horizontalAdvance(texto) / (celda.width() - 8)) > 1:   # «Madrugada»
                    chica.setStretch(int(100 / sobra))
                pintor.setFont(chica)
            pintor.setPen(color_elegida if valor == elegida and abs(va - i) < 0.5 else color_ventana("texto" if valor == elegida else "suave"))
            pintor.drawText(celda, Qt.AlignCenter, texto)
            pintor.setPen(Qt.NoPen)


# ---------- El manual: un librito con todo lo que Brooh hace (y lo que usa de tu compu, y por qué) ----------
# Cada página: (título, [párrafos]). Un párrafo que empieza con "• " es una viñeta; con "» " es un subtítulo.
GUIA_CORREO = "Conectar tu Gmail"                 # la hoja del Manual con los pasos y sus botones
ENLACES_CORREO = {"correo_pasos": "https://myaccount.google.com/signinoptions/two-step-verification",
                  "correo_claves": "https://myaccount.google.com/apppasswords"}
BOTONES_GUIA = {"correo_pasos": "1. Verificar", "correo_claves": "2. Crear", "correo_conectar": "3. Pegar"}
PAGINAS_MANUAL = [
    ("Hola, soy Brooh", [
        "Vivo arriba de tu pantalla, o en un costado si lo eliges en Ajustes, Apariencia.",
        "• Pasa el mouse por encima y despierto.",
        "• Abajo está mi barra con todo lo que sé hacer.",
        "• Aléjate y me vuelvo a dormir.",
        "» Este manual",
        "Pasa las hojas con las flechas. Esc lo cierra.",
        "» ¿Por dónde empiezo?",
        "Toca Primeros pasos, abajo: una lista corta que te lleva a cada herramienta.",
    ]),
    ("Las islas", [
        "Tarjetitas a mis lados:",
        "• Música: la canción y sus controles.",
        "• Hoy: hora, fecha y clima.",
        "• Rendimiento: cómo va tu compu.",
        "• Enfoque: el tiempo de tu sesión.",
        "» Ver más o menos",
        "Pasa el mouse por una isla y elige su tamaño abajo. Se apagan en Ajustes → Islas.",
    ]),
    ("Herramientas PDF", [
        "Arrastra tus archivos sobre mí y elige qué hacer.",
        "• Convierte Word, Excel, PowerPoint e imágenes.",
        "• Une, separa, ordena, gira o firma.",
        "• Ponle contraseña o hazlo más ligero.",
        "» Tus archivos",
        "Nunca cambio el original: guardo uno nuevo.",
    ]),
    ("Modo enfoque", [
        "Elige los minutos y toca Empezar.",
        "• La orilla de tu pantalla se ilumina.",
        "• Cada 15 minutos te recuerdo descansar.",
        "• Puedes pausar o sumar 5 minutos.",
        "» El escudo",
        "Si abres TikTok o un juego, te aviso. Si sigues, cierro esa pestaña o minimizo el juego. "
        "Se apaga en Ajustes → Modo enfoque.",
    ]),
    ("Captura inteligente", [
        "Toca la tijera y arrastra sobre lo que quieras.",
        f"• Copia el texto y pégalo con {TECLA} + V.",
        "• Tradúcelo entre inglés y español.",
        "• Guarda la imagen o hazla PDF.",
        "» Copiado hace poco",
        "Toca una línea para copiarla otra vez. Se borra al cerrarme.",
    ]),
    ("Del celular", [
        "Manda fotos y archivos de tu celular a esta compu.",
        "• Toca el celular de mi barra y escanea el código con tu cámara.",
        "• Elige fotos o archivos en tu celular. Llegan al instante.",
        "• Arrástralos a otra app, únelos en un PDF o mándalos a la Libreta.",
        "» Seguro",
        "Va por tu propia red, sin internet. El código cambia cada vez y me apago a los 10 minutos sin uso.",
    ]),
    ("Correo", [
        "Te enseño solo lo importante de tu Gmail, sin spam ni promociones.",
        "• Conéctalo con los pasos de la hoja siguiente.",
        "• Si llega algo, tu personaje te trae el sobre. Tócalo y se abre.",
        "• La ✕ lo quita de aquí, no de tu Gmail.",
        "» Tu correo es tuyo",
        "Solo leo quién escribe, el asunto y la hora. Nunca borro, muevo ni respondo.",
    ]),
    (GUIA_CORREO, [                              # va en hoja izquierda: «Si Gmail no conecta» queda a su lado
        "Son 5 minutos, una sola vez. Los botones están aquí abajo y en Ajustes → Correo.",
        "» 1. Verificación en dos pasos",
        "Actívala con tu teléfono. ¿Ya la tienes? Pasa al 2.",
        "» 2. Contraseña de aplicación",
        "Ponle de nombre Brooh y copia las 16 letras. Google no las repite.",
        "» 3. Pégala en Brooh",
        "Escribe tu correo y pega las 16 letras.",
    ]),
    ("Si Gmail no conecta", [
        "• «No está disponible»: falta el paso 1, o tu cuenta de escuela o trabajo no lo permite.",
        "• «No aceptó esa contraseña»: usa el mismo correo donde la creaste.",
        "• Dejó de funcionar: crea otra contraseña de 16 letras.",
        "• No sale nada: no tienes importantes sin leer de esta semana.",
        "» Cuida esas 16 letras",
        "Abren todo tu correo: no se las des a nadie.",
        "» Para quitarlo",
        "Desconecta en Ajustes → Correo y borra «Brooh» en la página del paso 2.",
    ]),
    ("Libreta", [
        "Tus apuntes y tareas, por materia y tema.",
        "• Escribe con el teclado, o dibuja con mouse o lápiz.",
        "• Deja quieta la pluma: la figura sale perfecta.",
        "• Suelta una tarea: adivino su materia y la guardo.",
        "• Si es PDF o foto, escribe encima.",
        "• Ponle fecha y te aviso un día antes.",
        "• Preparar entrega te da el PDF para enviar.",
        "• Clic derecho en tus listas: más opciones.",
        "» Tus archivos",
        "Guardo una copia en Documentos, Brooh, Libreta. El tuyo no lo toco.",
    ]),
    ("Agenda", [
        "Tus fechas en un calendario. Ábrela desde la Libreta o con los comandos rápidos.",
        "• Toca un día para ver qué tienes.",
        "• Toca una tarea y abro su hoja.",
        "• Junto Classroom, Teams, Moodle, Canvas y Blackboard.",
        "• Si sale una tarea nueva, te aviso.",
        "» Para conectar",
        "Toca Conectar, elige tu plataforma y pega el enlace de su calendario.",
    ]),
    ("Brooh IA", [
        f"Toca mi botón, di «Oye Brooh» o usa {ATAJO_IA_HABLAR}. Con «adiós» dejo de oírte.",
        "• Pídeme cosas: «Ábreme YouTube».",
        "• «Avísame en 10 minutos», «anota el ensayo para el lunes» o «¿qué tengo mañana?».",
        "• Pienso en tu PC, gratis. La nube es opcional.",
        "• Antes de borrar o cerrar algo, te pregunto.",
        "» Memoria",
        "Cuéntame de ti y me acuerdo. Lo ves y lo borras en «Lo que sé de ti».",
    ]),
    ("Qué puedes decirme", [
        "Dilo como te salga. Estos son ejemplos:",
        "• «Pausa el video», «súbele», «volumen al 30».",
        "• «Pon Spotify», «la siguiente», «¿qué canción es?».",
        "• «Abre Word», «cierra el navegador», «quita el enfoque».",
        "• «¿Por qué va lenta mi compu?»",
        "• «Explícame las derivadas», «cuéntame un chiste».",
        "» Si me equivoco",
        "Di «no, espera» y me callo. Luego dímelo otra vez.",
    ]),
    ("Si no te oigo", [
        "• Di «Oye Brooh» de corrido y espera a que te mire.",
        "• Elige tu micrófono en Ajustes → Brooh IA → Voz.",
        "• Con audífonos te oigo mejor si hay un video.",
        "• Si activaste «Solo mi voz», enséñamela otra vez donde sueles estar.",
        "» ¿Contesto a otros?",
        "Activa «Solo mi voz» en ese mismo lugar.",
        "» ¿Y si no puedes hablar?",
        f"{ATAJO_COMANDOS} hace lo mismo, escrito.",
    ]),
    ("Comandos rápidos", [
        f"{ATAJO_COMANDOS} los abre desde cualquier app.",
        "• Escribe un par de letras y Enter.",
        "• También entiendo «abre YouTube» o «volumen al 30».",
        "• Si no es un comando, se lo pregunto a Brooh IA.",
        "• Esc, o un clic afuera, los quita.",
        "» ¿No abre?",
        "Otro programa usa esa tecla. Están completos en Ajustes → Comandos.",
    ]),
    ("Teclas", [
        "» En toda la computadora",
        f"• {ATAJO_COMANDOS}: comandos",
        f"• {ATAJO_IA_HABLAR}: hablarme",
        "» En las ventanas",
        "• F11 amplía y Esc cierra",
        "» En la Libreta",
        f"• {TECLA} + 1 a 5: elegir herramienta",
        f"• {TECLA} + Z, {TECLA} + Y: deshacer y rehacer",
        f"• {TECLA} + B, {TECLA} + U: negrita y subrayado",
        "» En Brooh IA",
        f"• {TECLA} + N: conversación nueva",
        f"• {TECLA} + M: micrófono",
    ]),
    ("Ajustes", [
        "Cámbiame a tu gusto:",
        "• Estilo: seis para elegir.",
        "• Tamaño: más grande o más chico, de Pequeño a Ultra.",
        "• Lugar: arriba, a la izquierda o a la derecha.",
        "• Personaje: siete, cada uno con su habilidad. Agárralo y estíralo por tu pantalla.",
        "• Sonidos, islas y avisos.",
    ]),
    ("Lo que uso de tu compu", [
        "• La ventana de adelante: solo en el modo enfoque, para ver si te distrae.",
        "• Tu música: para mostrarla, pausarla y cambiar el volumen.",
        "• CPU, GPU, memoria y red: solo los números.",
        "• La pantalla: solo cuando tocas Recortar.",
        "• Lo que copias: para «Copiado». No se guarda.",
        "• Internet: clima, versiones nuevas y lo que conectes.",
        "• Tus archivos: solo los que me das.",
        "» Permisos",
        "Automatización, Grabación de pantalla, Micrófono y Archivos. Se cambian en Ajustes del Sistema." if ES_MAC else
        "Solo el micrófono: para hablarme y para oír «Oye Brooh». Se apaga en Ajustes → Brooh IA.",
    ]),
    ("Lo que NUNCA hago", [
        "• No subo tus datos: no tengo servidores.",
        "• No grabo tu pantalla ni lo que escribes.",
        "• No reviso tus archivos por mi cuenta.",
        "• No vendo nada ni pongo anuncios.",
        "• No instalo nada solo.",
        "» Tus datos",
        "Viven en la carpeta .brooh, y tu libreta en Documentos. Ábrela en Ajustes → Privacidad; si la borras, empiezo de cero.",
    ]),
    ("Seguridad", [
        "• Descárgame solo de mi página de GitHub.",
        "• Lee los botones de Brooh IA antes de tocarlos.",
        "• Un documento nunca me da órdenes.",
        "• Reviso todo lo que descargo.",
        "» Actualizaciones",
        "Una vez al día miro si hay versión nueva y te aviso. También puedes buscarla en Ajustes → Acerca de Brooh.",
        "» Reportar un fallo",
        "GitHub → Security → Report a vulnerability.",
    ]),
    ("Trucos y ayuda", [
        "• La ✕ de una pantalla me duerme.",
        "• La luna, debajo de mí, quita los avisos.",
        "• La flechita me enrolla.",
        "• F11 amplía una ventana.",
        f"• ¿Me perdiste? Estoy {DONDE_ESTA_EL_ICONO}.",
        "• Para cerrarme del todo: clic derecho en ese ícono y Salir.",
        "» ¿Algo falló?",
        "Cuéntame en Ajustes → Acerca de Brooh → Reportar. ¡Gracias por usarme!",
    ]),
]


_PIDE_AYUDA = re.compile(r"\b(?:como|donde|para que|por que no|que es (?:la|el)|no (?:me |te |se )?(?:deja|conecta|jala|funciona|abre|sale|aparece)|how|where)\b")
_DE_BROOH = re.compile(r"\b(?:brooh|te (?:cambio|muevo|hago|quito|apago|cierro|configuro|actualizo|pongo)|islas?|libreta|agenda|gmail|mi correo|modo enfoque|captura inteligente|del celular|"
                       r"comandos rapidos|manual|personaje)\b")


# Dudas que no usan las palabras de su hoja
_SU_HOJA = [(re.compile(p), hoja) for p, hoja in (
    (r"\bme (?:oyes?|escuchas?|entiendes?|contestas?|respondes?|hagas caso|haces caso)\b|\b(?:tu|cambio (?:el|de|tu)) microfono\b|solo (?:a )?mi voz", "Si no te oigo"),
    (r"\bte (?:muevo|cambio|pongo|hago)\b|\bpersonaje\b", "Ajustes"),
    (r"\b(?:quito|apago|callo|silencio) (?:los|tus) avisos\b", "Trucos y ayuda"),
    (r"\bmis datos\b", "Lo que NUNCA hago"),
    (r"\bte actualizo\b|\bactualizo (?:a )?brooh\b", "Seguridad"))]


def ayuda_del_manual(dicho):
    """La hoja del Manual que contesta «¿cómo conecto mi correo?», o "". Sin ella, el cerebro se inventa los pasos.
    Pesan más las palabras que salen en pocas hojas, y las del título."""
    if not _PIDE_AYUDA.search(dicho):
        return ""
    for patron, hoja in _SU_HOJA:
        if patron.search(dicho):
            return f"{hoja}: " + " ".join(dict(PAGINAS_MANUAL)[hoja])[:700]
    if not _DE_BROOH.search(dicho):
        return ""
    hojas = [(recados.raices(titulo), recados.raices(" ".join(lineas)), titulo, lineas) for titulo, lineas in PAGINAS_MANUAL]
    busca = recados.raices(re.sub(r"te (?:apago|cierro)", "salir cerrarme", dicho.replace("correo", "correo gmail"))) - {"brooh"}
    puntos = [sum((3 if r in t else 1) / sum(r in a | b for a, b, *_ in hojas) for r in busca if r in t | l) for t, l, *_ in hojas]
    mejor = max(range(len(hojas)), key=lambda i: puntos[i])
    return f"{hojas[mejor][2]}: " + " ".join(hojas[mejor][3])[:700] if puntos[mejor] >= 0.5 else ""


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

    def animando(self):
        return super().animando() or self.giro < 1.0 or self.abre < 0.995

    def pliegos(self):
        return (len(self.paginas) + 1) // 2

    def libro(self):
        t = self.tarjeta()
        return QRectF(t.left() + 22, t.top() + 54, t.width() - 44, t.height() - 104)

    def renglon_indice(self):
        """Con más capítulos, los renglones del índice van más juntos: así siempre caben."""
        return min(23, (self.libro().height() - 94) / (len(self.paginas) - 1))

    def zonas(self):
        zonas = super().zonas()
        t, libro = self.tarjeta(), self.libro()
        zonas["atras"] = QRectF(t.center().x() - 90, t.bottom() - 42, 34, 30)
        zonas["adelante"] = QRectF(t.center().x() + 56, t.bottom() - 42, 34, 30)
        zonas["recorrido"] = QRectF(t.right() - 182, t.bottom() - 42, 160, 30)
        zonas["pasos"] = QRectF(t.left() + 22, t.bottom() - 42, 160, 30)
        if self.pliego == 0:                                      # índice: cada capítulo es tocable
            paso = self.renglon_indice()
            for n in range(1, len(self.paginas)):
                zonas[f"ir={n}"] = QRectF(libro.left() + 26, libro.top() + 64 + (n - 1) * paso, libro.width() / 2 - 52, paso)
        if self.paginas[self.pliego * 2][0] == GUIA_CORREO:
            ancho = (libro.width() / 2 - 62) / 3
            for n, zona in enumerate(BOTONES_GUIA):
                zonas[zona] = QRectF(libro.left() + 28 + n * ancho, libro.bottom() - 62, ancho - 6, 30)
        return zonas

    def ir(self, pliego):
        pliego = int(limitar(pliego, 0, self.pliegos() - 1))
        if pliego != self.pliego:
            self.direccion = 1 if pliego > self.pliego else -1
            self.anterior = self.pliego
            self.pliego, self.giro = pliego, 0.0

    def al_tocar(self, zona, punto):
        if zona in ("cerrar", "ampliar", "fijar"):
            super().al_tocar(zona, punto)
        elif zona == "atras":
            self.ir(self.pliego - 1)
        elif zona == "adelante":
            self.ir(self.pliego + 1)
        elif zona.startswith("ir="):
            self.ir(int(zona[3:]) // 2)
        elif zona in ENLACES_CORREO:
            QDesktopServices.openUrl(QUrl(ENLACES_CORREO[zona]))
        elif zona == "correo_conectar":
            self.brooh.abrir_ajustes_correo()                     # ahí se ve si Gmail aceptó la contraseña
            self.brooh.aplicar_ajuste("correo_conectar", None)
        elif zona == "recorrido":
            self.close()
            self.brooh.ver_recorrido()
        elif zona == "pasos":
            self.close()
            self.brooh.abrir_primeros_pasos()

    def keyPressEvent(self, evento):
        if evento.key() in (Qt.Key_Right, Qt.Key_PageDown, Qt.Key_Space):
            self.ir(self.pliego + 1)
        elif evento.key() in (Qt.Key_Left, Qt.Key_PageUp):
            self.ir(self.pliego - 1)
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
                fila = QRectF(texto.left() - 6, caja.top() + 64 + (n - 1) * self.renglon_indice(), texto.width() + 12, self.renglon_indice())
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
        return y                                                  # hasta dónde llegó el texto

    def pintar_boton_abajo(self, pintor, zona, texto):
        caja = self.zonas()[zona]
        pintor.save()
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(COLOR_LUZ, 70 if self.encima == zona else 40))
        pintor.drawRoundedRect(caja, caja.height() / 2, caja.height() / 2)
        pintor.setPen(color_ventana("texto"))
        pintor.setFont(QFont(FUENTE_UI, 9, QFont.DemiBold))
        pintor.drawText(caja, Qt.AlignCenter, texto)
        pintor.restore()

    def pintar_contenido(self, pintor):
        self.pintar_boton_abajo(pintor, "recorrido", "▶  Ver el recorrido")
        self.pintar_boton_abajo(pintor, "pasos", "Primeros pasos")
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
        if not volteando:
            for zona, texto in BOTONES_GUIA.items():
                if zona in zonas:
                    self.boton(pintor, zonas[zona], texto, zona, principal=True)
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
        fila = next((f for f in self.filas() if f[1] == zona), None)
        return "encender" if fila is not None and fila[0] == "interruptor" and not fila[4] else None

    """Todos los ajustes de Brooh en un solo lugar, ordenados por secciones."""
    ANCHO, ALTO, TITULO = 760, 608, "Ajustes"
    SECCIONES = [("general", "◎", "General"), ("ia", "✦", "Brooh IA"), ("comandos", "chat", "Comandos"), ("apariencia", "◐", "Apariencia"), ("islas", "▭", "Islas"),
                 ("vistas", "▤", "Personalizar islas"), ("enfoque", "◷", "Modo enfoque"), ("pdf", "▣", "PDF"), ("correo", "sobre", "Correo"),
                 ("privacidad", "◈", "Privacidad"), ("acerca", "ℹ", "Acerca de Brooh")]

    def __init__(self, brooh):
        super().__init__(brooh)
        self.seccion = "general"
        self.cambio_seccion = 1.0
        self.escala_al_abrir = brooh.config.get("escala", "estandar")
        self.panel_ia = None                              # los ajustes de Brooh IA: controles de verdad, no pintados

    def paso(self):
        antes = self.cambio_seccion
        self.cambio_seccion += (1.0 - self.cambio_seccion) * 0.25
        if antes < 0.995 <= self.cambio_seccion:
            self.repartir()
        super().paso()

    def con_ia(self):
        return self.seccion == "ia" and self.brooh.ia is not None and self.brooh.ia.nucleo.activada

    def repartir(self, *_):
        """Los ajustes de Brooh IA van debajo de su interruptor. Mientras algo se mueve no se ven: se mueve el dibujo."""
        se_ve = self.k >= 0.995 and self.cambio_seccion >= 0.995 and self.vuelo is None and self.con_ia()
        if se_ve and self.panel_ia is None:
            self.panel_ia = self.brooh.ia.ajustes_para(self)
            self.brooh.ia.nucleo.activacion.connect(self.repartir)      # con lambda, le seguía llegando a una ventana ya cerrada
        if self.panel_ia is None:
            return
        if se_ve:
            t, z = self.tarjeta(), self.escala_ventana()
            caja = QRectF(t.left() + 214, t.top() + 114, t.width() - 236, t.height() - 134)
            self.panel_ia.setGeometry(QRectF(caja.x() * z, caja.y() * z, caja.width() * z, caja.height() * z).toRect())
            if self.panel_ia.isHidden():
                self.panel_ia.setStyleSheet(self.brooh.ia.estilo_para(self.brooh.colores_ia()))
        self.panel_ia.setVisible(se_ve)

    def animando(self):
        return super().animando() or self.cambio_seccion < 0.995 or (self.encima or "").startswith("mini_personaje=")

    def filas(self):
        b, c = self.brooh, self.brooh.config
        mac = ES_MAC
        vista = lambda isla: c.get("vista_islas", {}).get(isla, "normal")
        tres = [("poco", "Poco"), ("normal", "Normal"), ("mucho", "Mucho")]
        if self.seccion == "general":
            return [("interruptor", "iniciar", "Iniciar con tu Mac" if mac else "Iniciar con Windows",
                     "", b.inicio_con_windows),
                    ("interruptor", "abrir_al_pasar", "Despertar al pasar el mouse", "Apagado, despierta con un clic",
                     c["abrir_al_pasar"]),
                    ("interruptor", "mover_libre", "Mover a Brooh libremente", "Arrástralo a donde quieras",
                     c["mover_libre"]),
                    ("interruptor", "no_molestar", "No molestar", "Sin avisos", c.get("no_molestar")),
                    ("interruptor", "habla", "Brooh habla", "Platica, te anima y te recuerda cosas", c.get("habla", True)),
                    ("interruptor", "sonidos", "Sonidos", "Al terminar algo, en un aviso y al encender", c.get("sonidos", True)),
                    ("segmentos", "volumen_sonidos", "Volumen de los sonidos", "Cada apariencia tiene los suyos",
                     c.get("volumen_sonidos", "medio"), [("bajo", "Bajo"), ("medio", "Medio"), ("alto", "Alto")]),
                    ("interruptor", "intro", "Saludo de Brooh", "Al abrir y al salir", c.get("intro", True)),
                    ("segmentos", "trato", "Cómo te llamo", "Al saludarte", c.get("trato", "nombre"), TRATOS),
                    ("boton", "manual", "Manual de Brooh", "Todo lo que puedo hacer", "Abrir"),
                    ("segmentos", "video", "Videos de ayuda", "Paso a paso, menos de un minuto", "", [("gmail", "Tu Gmail"), ("nube", "La nube")])]
        if self.seccion == "ia":
            if not self.con_ia():
                return [("boton", "ia_activar", "Brooh IA", "Te ayuda con tareas, textos y dudas, gratis y en tu PC", "Activar")]
            from brooh_voz import oido_listo
            return [("interruptor", "oye_brooh", "«Oye Brooh»", "Llámalo cuando quieras" if oido_listo() else "Primero descarga su oído, en Voz",
                     b.ia.nucleo.ajustes.get("oye_brooh"))]
        if self.seccion == "apariencia":
            filas = [("segmentos", "estilo", "Estilo", "Reinicia Brooh",
                      estilo_valido(c.get("estilo", "original")), ESTILOS)]
            filas += [

                     ("segmentos", "escala", "Tamaño de Brooh", "Para leer mejor",
                      c.get("escala", "estandar"), [(cl, n) for cl, n, _ in ESCALAS]),
                     ("segmentos", "lugar", "Lugar de Brooh", "Arriba o en un costado", c.get("lugar", "arriba"), LUGARES),
                     ("interruptor", "brooh_calido", "Luz cálida de noche", "Ojos más suaves para descansar",
                      c.get("brooh_calido", True)),
                     ("interruptor", "mini_brooh", "Mini Brooh", "Pasea por las ventanillas",
                      c.get("mini_brooh", True))]
            if c.get("escala", "estandar") != self.escala_al_abrir:
                filas.append(("boton", "reiniciar", "Aplicar el tamaño nuevo", "Tarda un segundo",
                              "Reiniciar Brooh"))
            if c.get("mini_brooh", True):
                filas.append(("segmentos", "mini_tamano", "Tamaño del mini Brooh", "",
                              c.get("mini_tamano", "normal"), [(cl, cl.capitalize()) for cl in TAMANOS_MINI]))
                elegido = c.get("mini_personaje", "brooh")
                visto = self.encima.split("=")[1] if (self.encima or "").startswith("mini_personaje=") else elegido
                filas.append(("personajes", "mini_personaje", dict(PERSONAJES_MINI).get(visto, "Brooh"),
                              HABILIDADES_MINI.get(visto, ""), elegido,
                              PERSONAJES_MINI))
            return filas
        if self.seccion == "comandos":
            ocupada = c.get("atajo_comandos", True) and b.atajo_ia is not None and not b.atajo_ia.principal
            return [("interruptor", "atajo_comandos", "Abrirlos desde cualquier app",
                     "Otro programa usa esa tecla" if ocupada else ATAJO_COMANDOS, c.get("atajo_comandos", True)),
                    ("boton", "teclas", "Todas las teclas", "De la Libreta, Brooh IA y más", "Ver"),
                    ("comandos", "comando", "", "", None, COMANDOS)]
        if self.seccion == "islas":
            filas = [("segmentos", "estilo_musica", "Estilo de música", "",
                      c["estilo_musica"], [("ritmo", "Al ritmo"), ("clasica", "Clásica")]),
                     ("interruptor", "musica", "Isla de música", "Spotify, Apple Music, YouTube", c["musica"]),
                     ("interruptor", "hoy", "Isla Hoy", "Hora, fecha y clima", c["hoy"]),
                     ("interruptor", "rendimiento", "Isla Rendimiento", "CPU, GPU, RAM, red y disco", c["rendimiento"]),
                     ("interruptor", "avisar_pc_lenta", "Avisarme de mi PC", "Si va lenta, se llena el disco o algo se abre solo",
                      c.get("avisar_pc_lenta", True)),
                     ("interruptor", "avisar_entregas", "Avisarme de mis entregas", "Nuevas, un día antes y el mismo día",
                      c.get("avisar_entregas", True)),
                     ("segmentos", "islas_vista", "Cuándo se ven", "Al acercar: salen al llevar el mouse arriba",
                      c.get("islas_vista", "siempre"), ISLAS_VISTA),
                     ("segmentos", "islas_arriba", "Con ventanas arriba", "Si una ventana ocupa su lugar",
                      c.get("islas_arriba", "siempre"), [("siempre", "Se ven"), ("discretas", "Rayitas"), ("escondidas", "Ocultas")]),
                     ("boton", "ciudad", "Ciudad del clima", c.get("ciudad_clima") or ciudad_de_mi_zona(), "Cambiar")]
            if not mac:
                filas.append(("interruptor", "modo_juego", "Modo juego", "Cuadros por segundo al jugar", c["modo_juego"]))
                if c["modo_juego"]:
                    filas += [("segmentos", "fps_alto", "Barra de FPS", "En el juego usa pantalla sin bordes",
                               c.get("fps_alto", "arriba"), [("arriba", "Arriba"), ("abajo", "Abajo")]),
                              ("segmentos", "fps_lado", "Lado de la barra", "", c.get("fps_lado", "izquierda"),
                               [("izquierda", "Izquierda"), ("centro", "Centro"), ("derecha", "Derecha")])]
            return filas
        if self.seccion == "vistas":
            islas = (("musica", "Música", "Portada · canción · progreso"), ("hoy", "Hoy", "Hora · clima · día"),
                     ("rend", "Rendimiento", "Anillo · CPU · GPU y RAM"), ("enf", "Enfoque", "Tiempo · tema · próxima pausa"))
            sueltas = c.get("islas_sueltas", [])
            return ([("segmentos", f"vista_{isla}", nombre, desc, vista(isla), tres) for isla, nombre, desc in islas] +
                    [("texto", "", "Con Brooh enrollado", "Elige cuáles se quedan a la vista")] +
                    [("segmentos", f"suelta_{isla}", nombre, "", "queda" if isla in sueltas else "enrolla",
                      [("enrolla", "Se enrolla"), ("queda", "Se queda")]) for isla, nombre, _ in islas])
        if self.seccion == "enfoque":
            luces = [("auto", "Auto")] + [(f[0], f[1]) for f in FRANJAS[1:] + FRANJAS[:1]]
            return [("segmentos", "luz_enfoque", "Luz de la pantalla", "Auto o la que prefieras",
                     c.get("luz_enfoque", "auto"), luces),
                    ("segmentos", "intensidad_enfoque", "Intensidad de la luz", "",
                     c.get("intensidad_enfoque", "media"), [(cl, n) for cl, n, _ in INTENSIDADES]),
                    ("interruptor", "pantalla_foco", "Bordes de luz", "En las orillas de la pantalla",
                     c.get("pantalla_foco", True)),
                    ("interruptor", "cerrar_distracciones", "Cerrar distracciones", "Como TikTok, Shorts o juegos",
                     c.get("cerrar_distracciones", True)),
                    ("segmentos", "lado_enfoque", "Lugar de la isla", "",
                     c.get("lado_enfoque", "izquierda"), [("izquierda", "Izquierda"), ("derecha", "Derecha")])]
        if self.seccion == "pdf":
            return [("texto", "", "Unir PDF", "Arrastra varios archivos a Brooh"),
                    ("boton", "carpeta_pdf", "Dónde guardar los PDF", c.get("carpeta_pdf") or "Junto al archivo original", "Elegir")]
        if self.seccion == "correo":
            correo = b.correo
            solo_leo = ("texto", "", "Solo leo", "Nunca borro ni respondo")
            if correo.conectado:
                return [("boton", "correo_revisar", correo.cuenta, correo.texto_de_abajo(), "Revisar ahora"),
                        solo_leo,
                        ("texto", "", "Qué te enseño", "Lo importante sin leer, de esta semana"),
                        ("texto", "", "Cuándo te aviso", "Cada 5 minutos"),
                        ("boton", "correo_conectar", "Cambiar de cuenta", "O pegar una contraseña nueva", "Cambiar"),
                        ("boton", "correo_desconectar", "Desconectar", "Borro tu contraseña de aquí", "Desconectar"),
                        ("boton", "correo_claves", "Anular la contraseña", "Bórrala también en Google", "Abrir Google")]
            return [("texto", "", "Tus correos importantes, sin spam ni promociones", correo.estado or "Conecta tu Gmail en 3 pasos"),
                    ("boton", "correo_guia", "¿No sabes cómo? Mira la guía", "Son unos 5 minutos", "Ver la guía"),
                    ("boton", "video=gmail", "O míralo en video", "Dura menos de un minuto", "Ver el video"),
                    ("boton", "correo_pasos", "1. Activa la verificación en 2 pasos", "", "Abrir Google"),
                    ("boton", "correo_claves", "2. Crea una contraseña de aplicación", "Ponle de nombre Brooh", "Abrir Google"),
                    ("boton", "correo_conectar", "3. Pégala aquí", "Se guarda con candado", "Conectar"),
                    solo_leo,
                    ("texto", "", "Ojo", "Esas 16 letras abren tu correo: no las compartas")]
        if self.seccion == "privacidad":
            return [("texto", "", "Tus datos se quedan en tu computadora",
                     "Viven en la carpeta .brooh"),
                    ("texto", "", "Internet", "Para el clima, versiones nuevas y lo que conectes"),
                    ("boton", "carpeta_datos", "Mi carpeta de datos", str(CARPETA_DATOS), "Abrir"),
                    ("boton", "politicas", "Políticas de Brooh", "Privacidad y términos de uso", "Leer")]
        hilo = getattr(b, "hilo_actualizacion", None)
        nueva = getattr(b, "version_nueva", None)
        un_clic = nueva and se_puede_actualizar() and not getattr(b, "fallo_actualizar", False)
        versiones = ([("boton", "actualizar_ya", "Hay una versión nueva", getattr(b, "avance_actualizar", "") or nueva,
                       "Actualizar")] if un_clic else
                     [("boton", "ver_novedades", "Hay una versión nueva", nueva, "Descargar")] if nueva else
                     [("boton", "buscar_actualizacion", "Buscar actualizaciones",
                       "Buscando" if hilo is not None and hilo.isRunning() else "", "Buscar"),
                      ("boton", "ver_novedades", "Página de Brooh", "Descárgalo y mira lo nuevo", "Abrir")])
        return [("texto", "", f"Brooh {NOMBRE_VERSION}", f"Versión {VERSION} · hecho por Alan Martínez"),
                ("texto", "", "Es una beta", "Si algo falla, cuéntanos"),
                ("interruptor", "avisar_actualizaciones", "Avisarme de versiones nuevas",
                 "Solo aviso, no instalo nada", c.get("avisar_actualizaciones", True)),
                *versiones,
                ("boton", "seguridad", "Seguridad de Brooh", "Cómo cuidamos tu computadora", "Leer"),
                ("boton", "creditos", "Créditos y licencias", "Lo que hace posible a Brooh", "Leer"),
                ("boton", "reportar", "Reportar un problema", "Abre un reporte en GitHub", "Reportar")]

    def personajes(self, pintor, fila):
        """Cada quien dibujado de verdad: voltean a ver el mouse, y camina el que tienes debajo."""
        from bienvenida import colores_de_estilo           # aquí y no arriba: esos archivos importan a este
        from personajes import pintar_mini
        c, zonas, ahora = self.brooh.config, self.zonas(), time.monotonic()
        colores = colores_de_estilo(c.get("estilo", "original"), c.get("tono", "claro"))
        mouse = self.mapFromGlobal(QCursor.pos()).x() / self.escala_ventana()
        for clave, nombre in fila[5]:
            zona = f"{fila[1]}={clave}"
            celda, encima = zonas[zona].adjusted(1, 0, -1, 0), self.encima == zona
            if clave == fila[4] or encima:
                pintor.setPen(QPen(COLOR_LUZ, 1.6) if clave == fila[4] else Qt.NoPen)
                pintor.setBrush(color_ventana("vidrio", 26))
                pintor.drawRoundedRect(celda, 14, 14)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("texto" if clave == fila[4] or encima else "suave"))
            pintor.drawText(celda.adjusted(0, 0, 0, -6), Qt.AlignHCenter | Qt.AlignBottom, nombre)
            pintor.save()
            pintor.translate(celda.center() - QPointF(0, 8))
            pintor.scale(1.3, 1.3)
            pintar_mini(pintor, clave, colores, t=ahora, fase=ahora * 8, camina=encima,
                        voltea=limitar((mouse - celda.center().x()) / 160, -0.8, 0.8))
            pintor.restore()

    def comandos(self, pintor, fila):
        """Todos los comandos, tocables: nombre a la izquierda; a la derecha su tecla, o si está encendido."""
        zonas, c = self.zonas(), self.brooh.config
        for clave, icono, nombre, _ in fila[5]:
            celda = zonas[f"comando={clave}"].adjusted(2, 1, -2, -1)
            encima = self.encima == f"comando={clave}"
            if encima:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(con_transparencia(COLOR_LUZ, 40))
                pintor.drawRoundedRect(celda, 12, 12)
            icono_comando(pintor, icono, QPointF(celda.left() + 18, celda.center().y()), COLOR_LUZ if encima else color_ventana("suave"))
            pintor.setFont(self.fuente)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(celda.adjusted(38, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, nombre)
            if clave in INTERRUPTORES:
                activo = bool(c.get(INTERRUPTORES[clave]))
                pintor.setPen(Qt.NoPen if activo else QPen(color_ventana("tenue"), 1.2))
                pintor.setBrush(COLOR_LUZ if activo else Qt.NoBrush)
                pintor.drawEllipse(QPointF(celda.right() - 14, celda.center().y()), 4, 4)

    def rect_seccion(self, i):
        t = self.tarjeta()
        return QRectF(t.left() + 14, t.top() + 60 + i * 42, 176, 36)

    def rect_fila(self, i, fila):
        t = self.tarjeta()
        return QRectF(t.left() + 214, t.top() + 58 + i * 48, t.width() - 236, {"personajes": 148, "comandos": t.height() - 176}.get(fila[0], 43))

    def control(self, fila, i):
        caja = self.rect_fila(i, fila)
        tipo = fila[0]
        if tipo == "interruptor":
            return QRectF(caja.right() - 44, caja.center().y() - 11, 40, 22)
        if tipo == "segmentos":
            ancho = min(378.0 if len(fila[5]) > 5 else 340.0, 74.0 * len(fila[5]))     # los 6 estilos: 63 cada uno
            return QRectF(caja.right() - ancho, caja.center().y() - 15, ancho, 30)
        if tipo == "personajes":
            return caja.adjusted(6, 44, -6, -6)
        if tipo == "comandos":
            return caja.adjusted(6, 6, -6, -6)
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
            if fila[0] == "comandos":                        # dos columnas
                alto = control.height() / math.ceil(len(fila[5]) / 2)
                for j, (clave, *_) in enumerate(fila[5]):
                    zonas[f"comando={clave}"] = QRectF(control.left() + j % 2 * control.width() / 2, control.top() + j // 2 * alto,
                                                       control.width() / 2, alto)
            elif fila[0] in ("segmentos", "colores", "personajes"):
                ancho = control.width() / len(fila[5])
                for j, (valor, _) in enumerate(fila[5]):
                    zonas[f"{fila[1]}={valor}"] = QRectF(control.left() + j * ancho, control.top(), ancho, control.height())
            else:
                zonas[fila[1]] = control
        return zonas

    def al_tocar(self, zona, punto):
        if zona in ("cerrar", "ampliar", "fijar"):
            super().al_tocar(zona, punto)
        elif zona.startswith("sec="):
            if zona[4:] != self.seccion:
                self.seccion, self.cambio_seccion = zona[4:], 0.0
                if self.seccion == "ia":
                    self.brooh.cargar_ia()
                self.repartir()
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
        elif zona == "creditos":
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(CARPETA / "fuentes" / "licencias" / "creditos.txt")))
        elif zona == "correo_guia":
            self.brooh.abrir_manual(GUIA_CORREO)
        elif zona in ENLACES_CORREO:
            QDesktopServices.openUrl(QUrl(ENLACES_CORREO[zona]))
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
            if len(icono) > 1:                          # la letra ✉ sale como emoji de colores: este va dibujado
                pintar_icono(pintor, icono, QPointF(caja.left() + 28, caja.center().y()), 0.75, pintor.pen().color())
            else:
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
            caja = self.rect_fila(i, fila)
            control = self.control(fila, i)
            ancho_texto = (control.left() - caja.left() - 14) if control and fila[0] not in ("personajes", "comandos") else caja.width() - 28
            pintor.setPen(Qt.NoPen)
            if not pintar_fila_material(pintor, caja):
                pintor.setBrush(color_ventana("vidrio", 7))
                pintor.drawRoundedRect(caja, 14, 14)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            # sin explicación abajo, el nombre va centrado a lo alto
            pintor.drawText(QRectF(caja.left() + 14, caja.top() + (4 if fila[3] else 12), ancho_texto, 18), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(fila[2], Qt.ElideRight, int(ancho_texto)))
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(caja.left() + 14, caja.top() + 21, ancho_texto, 18), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(str(fila[3]), Qt.ElideRight, int(ancho_texto)))
            if fila[0] == "interruptor":
                self.interruptor(pintor, control, bool(fila[4]), fila[1])
            elif fila[0] == "segmentos":
                self.segmentos(pintor, control, fila[5], fila[4], fila[1])
            elif fila[0] == "personajes":
                self.personajes(pintor, fila)
            elif fila[0] == "comandos":
                self.comandos(pintor, fila)
            elif fila[0] == "boton":
                self.boton(pintor, control, fila[4], fila[1], principal=fila[1] in ("reiniciar", "correo_guia"))
        pintor.restore()
