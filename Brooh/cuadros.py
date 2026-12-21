"""Los cuadros de Brooh: preguntas, avisos y datos que te pide. Él se asoma por arriba y mira lo que haces.
Se usan con cuadro_texto(), cuadro_si_no() y cuadro_aviso(); para algo especial, con Cuadro directamente."""
from comun import *
from utilidades import *
from temas import *
from sistema import traer_brooh_al_frente
from dibujos import parpadeo_ciclico, pintar_ojos
from materiales import RADIO_BOTON_MATERIAL, RADIO_VENTANA
from ventanas import VentanaPintada, pintar_tarjeta
from PySide6.QtCore import QEasingCurve, QPropertyAnimation
from PySide6.QtWidgets import QCalendarWidget, QHBoxLayout, QLabel, QPushButton, QToolButton
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema

ORILLA, ASOMA = 22, 40             # espacio para la sombra, y cuánto sale Brooh por arriba


def rgba(color):
    return f"rgba({color.red()},{color.green()},{color.blue()},{color.alpha()})"


def redondo(maximo):
    """Qué tan redondas van las esquinas en este estilo."""
    propio = RADIO_BOTON_MATERIAL.get(MATERIAL_ACTUAL)
    return maximo if propio is None else min(maximo, propio)


class Boton(QPushButton):
    """Un botón de verdad, con teclado y todo, pintado como los de las ventanas de Brooh."""
    boton = VentanaPintada.boton

    def __init__(self, texto, principal):
        super().__init__(texto)
        self.principal, self.encima, self.presionado, self.rebote = principal, None, None, {}
        self.fuente, self.fuente_negrita = fuente("texto", 10), fuente("texto", 10, QFont.DemiBold)
        self.setFont(self.fuente_negrita)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumSize(max(96, self.fontMetrics().horizontalAdvance(texto) + 36), 40)

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        self.encima = "yo" if self.underMouse() else None
        self.presionado = "yo" if self.isDown() else None
        r = QRectF(self.rect()).adjusted(3, 3, -3, -4)
        self.boton(pintor, r, self.text(), "yo", self.principal)
        if self.hasFocus():                                  # dónde estás, si usas el teclado
            pintor.setBrush(Qt.NoBrush)
            pintor.setPen(QPen(con_transparencia(COLOR_LUZ, 170), 1.4))
            radio = redondo(r.height() / 2) + 2
            pintor.drawRoundedRect(r.adjusted(-2, -2, 2, 2), radio, radio)


class Calendario(QCalendarWidget):
    """El calendario de Qt, con los colores del estilo y el día elegido en una pastilla."""

    def __init__(self, dia):
        super().__init__()
        self.setSelectedDate(dia)
        self.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        self.setFont(fuente("texto", 10))
        self.setMinimumSize(300, 230)
        for nombre, flecha in (("prev", "‹"), ("next", "›")):
            boton = self.findChild(QToolButton, f"qt_calendar_{nombre}month")
            boton.setIcon(QIcon())
            boton.setText(flecha)
        texto, fondo = rgba(color_ventana("texto")), QColor(*fondo_ventanas()[0][:3]).name()
        self.setStyleSheet(f"* {{ background: transparent; color: {texto}; border: 0 }} QMenu, QSpinBox {{ background: {fondo} }}"
                           f"QToolButton {{ padding: 4px 10px; border-radius: {redondo(12)}px; font-weight: 600 }}"
                           f"QToolButton:hover {{ background: {rgba(color_ventana('vidrio', 34))} }}"
                           "QToolButton::menu-indicator { image: none }")
        letra = self.headerTextFormat()
        letra.setForeground(color_ventana("suave"))
        letra.setBackground(QColor(0, 0, 0, 0))
        self.setHeaderTextFormat(letra)
        for dia_de_descanso in (Qt.Saturday, Qt.Sunday):     # Qt los pone en rojo
            self.setWeekdayTextFormat(dia_de_descanso, letra)

    def paintCell(self, pintor, rect, dia):
        elegido, caja = dia == self.selectedDate(), QRectF(rect).adjusted(3, 2, -3, -2)
        radio = redondo(caja.height() / 2)
        pintor.save()
        pintor.setRenderHint(QPainter.Antialiasing)
        pintor.setPen(QPen(COLOR_LUZ, 1.2) if dia == QDate.currentDate() else Qt.NoPen)
        pintor.setBrush(COLOR_LUZ if elegido else Qt.NoBrush)
        pintor.drawRoundedRect(caja, radio, radio)
        de_este_mes = dia.month() == self.monthShown()
        pintor.setPen(COLOR_SOBRE_LUZ if elegido else color_ventana("texto" if de_este_mes else "tenue"))
        pintor.drawText(rect, Qt.AlignCenter, str(dia.day()))
        pintor.restore()


class Cuadro(QDialog):
    """botones: [(texto, lo que devuelve exec)]; el último es el principal. 0 es cancelar.
    padre: la ventana que lo pide; así Windows nunca lo deja detrás de ella.
    cosas: [(etiqueta, widget)] entre el texto y los botones. El tamaño sale solo de lo que lleve adentro."""

    def __init__(self, titulo, texto="", botones=(("Entendido", 1),), cosas=(), padre=None, animo="normal", obligatorio=False):
        super().__init__(padre, Qt.Dialog | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle(titulo)
        self.animo, self.obligatorio = animo, obligatorio
        self.sale, self.velocidad, self.mirada = 0.0, 0.0, QPointF()       # cuánto se asomó Brooh, y hacia dónde mira
        self.feliz = self.saliendo = False
        self.nacio, self.foto = time.monotonic(), None
        self.campos = [c for _, c in cosas if isinstance(c, QLineEdit)]

        orden = QVBoxLayout(self)
        orden.setContentsMargins(ORILLA + 26, ORILLA + ASOMA + 22, ORILLA + 26, ORILLA + 20)
        orden.setSpacing(6)
        ancho = 270
        for dice, letra, color in ((titulo, fuente("titulo", 14, QFont.Bold), "texto"), (texto, fuente("texto", 10), "suave")):
            if dice:
                rotulo = self.rotulo(dice, letra, color)
                rotulo.setAlignment(Qt.AlignCenter)
                orden.addWidget(rotulo)
                ancho = max(ancho, min(400, rotulo.fontMetrics().boundingRect(QRect(0, 0, 9999, 9999), 0, dice).width() + 12))
        orden.addSpacing(8)
        for dice, cosa in cosas:
            if dice:
                orden.addWidget(self.rotulo(dice, fuente("texto", 9), "suave"))
                cosa.setAccessibleName(dice)
            if isinstance(cosa, QLineEdit):
                self.vestir(cosa)
            orden.addWidget(cosa)
            ancho = max(ancho, cosa.minimumSizeHint().width(), cosa.minimumWidth())
        if cosas:
            orden.addSpacing(8)
        fila = QHBoxLayout()
        fila.setSpacing(8)
        inicial = None
        for i, (dice, valor) in enumerate(botones):
            boton = Boton(dice, i == len(botones) - 1)
            boton.clicked.connect(lambda _=False, v=valor: self.responder(v))
            fila.addWidget(boton, 1)
            if not self.campos and (boton.principal or (animo == "preocupado" and valor == 0)):
                inicial = inicial or boton                   # al borrar, Enter no borra: empieza en Cancelar
            if self.campos and boton.principal:
                inicial = boton
        orden.addLayout(fila)
        inicial.setDefault(True)
        inicial.setFocus()
        if self.campos:
            next((c for c in self.campos if not c.text()), self.campos[0]).setFocus()
            self.campos[0].selectAll()
        ancho = max(ancho, fila.minimumSize().width()) + 2 * (ORILLA + 26)
        self.setFixedSize(ancho, orden.totalHeightForWidth(ancho))
        self.reloj = QTimer(self)
        self.reloj.setTimerType(Qt.PreciseTimer)          # el reloj normal de Windows va de 15 en 15 ms: daba tirones
        self.reloj.timeout.connect(self.paso)

    def rotulo(self, texto, letra, color):
        rotulo = QLabel(re.sub(r"(\S{30})(?=\S)", "\\1\n", texto))        # una palabra larguísima, como una ruta, también se parte
        rotulo.setTextFormat(Qt.PlainText)
        rotulo.setWordWrap(True)
        rotulo.setFont(letra)
        rotulo.setStyleSheet(f"color: {rgba(color_ventana(color))}; background: transparent; font-size: {letra.pointSizeF()}pt")      # Brooh IA le pondría el suyo
        return rotulo

    def vestir(self, campo):
        campo.setFont(fuente("texto", 11))
        campo.setMinimumHeight(40)
        campo.setStyleSheet(f"QLineEdit {{ border: 1px solid {rgba(color_ventana('vidrio', 46))}; border-radius: {redondo(14):.0f}px;"
                            f"color: {rgba(color_ventana('texto'))}; background: {rgba(color_ventana('canal'))}; padding: 0 12px;"
                            f"selection-background-color: {COLOR_LUZ.name()}; selection-color: {COLOR_SOBRE_LUZ.name()} }}"
                            f"QLineEdit:focus {{ border: 1.5px solid {COLOR_LUZ.name()} }}")

    def tarjeta(self):
        return QRectF(self.rect()).adjusted(ORILLA, ORILLA + ASOMA, -ORILLA, -ORILLA)

    # ---------- entrar, negar con la cabeza y salir ----------
    def showEvent(self, evento):
        super().showEvent(evento)
        if evento.spontaneous():
            return
        traer_brooh_al_frente()
        padre = self.parentWidget()
        if padre is not None and padre.isVisible():
            centro, pantalla = padre.window().frameGeometry().center(), padre.screen()
        else:
            pantalla = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
            centro = pantalla.availableGeometry().center()
        area = pantalla.availableGeometry()
        lugar = QPoint(round(limitar(centro.x() - self.width() // 2, area.left(), max(area.left(), area.right() - self.width()))),
                       round(limitar(centro.y() - self.height() // 2, area.top(), max(area.top(), area.bottom() - self.height()))))
        self.animar("windowOpacity", 150, [(0, 0.0), (1, 1.0)])
        self.animar("pos", 320, [(0, lugar + QPoint(0, 22)), (1, lugar)], QEasingCurve.OutBack).finished.connect(self.al_frente)
        self.reloj.start(MS_POR_PASO)

    def al_frente(self):
        self.raise_()                                        # las ventanas de Brooh también van siempre arriba
        self.activateWindow()

    def animar(self, que, ms, puntos, curva=QEasingCurve.OutCubic):
        animacion = QPropertyAnimation(self, que.encode(), self)
        animacion.setDuration(ms)
        animacion.setEasingCurve(curva)
        for cuando, valor in puntos:
            animacion.setKeyValueAt(cuando, valor)
        animacion.start(QPropertyAnimation.DeleteWhenStopped)
        return animacion

    def responder(self, valor):
        if valor == 1 and self.obligatorio and (vacio := next((c for c in self.campos if not c.text().strip()), None)):
            vacio.setFocus()
            self.animo = "sorprendido"
            aqui = self.pos()
            self.animar("pos", 300, [(0, aqui), *((i / 6, aqui + QPoint(d, 0)) for i, d in enumerate((-9, 8, -6, 4, -2), 1)), (1, aqui)])
            return
        self.done(valor)

    def done(self, valor):
        if self.saliendo:
            return
        self.saliendo, self.feliz = True, valor == 1 and self.animo != "preocupado"
        if not self.isVisible():
            super().done(valor)
            return
        ms = 260 if self.feliz else 120                      # un instante para verlo sonreír
        self.animar("windowOpacity", ms, [(0, 1.0), (0.5, 1.0), (1, 0.0)]).finished.connect(lambda: QDialog.done(self, valor))

    # ---------- Brooh, asomado ----------
    def paso(self):
        self.sale, self.velocidad = resorte(self.sale, self.velocidad, 1.0, 0.05, 0.78, 0.0, 1.15)
        campo = next((c for c in self.campos if c.hasFocus()), None)
        punto = QPointF(campo.mapToGlobal(campo.cursorRect().center()) if campo else QCursor.pos())
        lejos = punto - QPointF(self.mapToGlobal(QPoint(self.width() // 2, ORILLA + ASOMA // 2)))
        meta = QPointF(limitar(lejos.x() / 26, -6, 6), limitar(lejos.y() / 40, -3, 3))
        self.mirada += (meta - self.mirada) * 0.18
        self.update(0, 0, self.width(), ORILLA + ASOMA + 2)  # solo él se mueve: lo demás no se vuelve a dibujar

    def paintEvent(self, evento):
        dpr, t = self.devicePixelRatioF(), self.tarjeta()
        if self.foto is None or self.foto.devicePixelRatio() != dpr:
            self.foto = QPixmap(self.size() * dpr)
            self.foto.setDevicePixelRatio(dpr)
            self.foto.fill(Qt.transparent)
            con_foto = QPainter(self.foto)
            con_foto.setRenderHint(QPainter.Antialiasing)
            pintar_tarjeta(con_foto, t, MATERIAL_ACTUAL != "camara")       # el visor del Analógico cruzaría el título
            con_foto.end()
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        cabeza = QRectF(t.center().x() - 52, t.top() - ASOMA * self.sale, 104, 70)
        arriba, abajo = datos_variante()["cuerpo"]
        cuerpo = QLinearGradient(cabeza.topLeft(), cabeza.bottomLeft())
        cuerpo.setColorAt(0, QColor(*arriba))
        cuerpo.setColorAt(1, QColor(*abajo))
        pintor.save()
        pintor.setClipRect(QRectF(0, 0, self.width(), t.top() + 1))         # lo de abajo queda detrás de la tarjeta
        pintor.setBrush(cuerpo)
        pintor.setPen(QPen(con_transparencia(COLOR_LUZ, 120), 1.2))
        pintor.drawRoundedRect(cabeza, 26, 26)
        secreto = any(c.hasFocus() and c.echoMode() == QLineEdit.Password for c in self.campos)      # tu contraseña no la mira
        pintar_ojos(pintor, QPointF(cabeza.center().x(), cabeza.top() + 19), 13, 17,
                    0.06 if secreto else parpadeo_ciclico(time.monotonic() - self.nacio, 3.4),
                    (self.mirada.x(), self.mirada.y()), self.feliz, self.animo)
        pintor.restore()
        pintor.drawPixmap(0, 0, self.foto)

    def mousePressEvent(self, evento):
        if evento.button() == Qt.LeftButton:
            self.windowHandle().startSystemMove()            # se arrastra desde cualquier parte vacía


# ---------- los tres de siempre ----------
def abrir_cuadro(cuadro):
    """Lo muestra, espera tu respuesta y lo tira: si no, se quedaría guardado en la ventana que lo pidió."""
    respuesta = cuadro.exec()
    cuadro.deleteLater()
    return respuesta


def cuadro_texto(titulo, texto="", valor="", si="Guardar", padre=None, obligatorio=True):
    """Pide un texto. None si cancelas."""
    campo = QLineEdit(valor)
    campo.setAccessibleName(titulo)
    aceptado = abrir_cuadro(Cuadro(titulo, texto, (("Cancelar", 0), (si, 1)), [("", campo)], padre, obligatorio=obligatorio))
    return campo.text().strip() if aceptado else None


def cuadro_si_no(titulo, texto, si="Sí", padre=None, peligro=False):
    """True si aceptas. peligro: algo se borra o se cierra, así que Enter cancela."""
    return abrir_cuadro(Cuadro(titulo, texto, (("Cancelar", 0), (si, 1)), padre=padre, animo="preocupado" if peligro else "curioso")) == 1


def cuadro_aviso(titulo, texto, padre=None):
    abrir_cuadro(Cuadro(titulo, texto, padre=padre))
