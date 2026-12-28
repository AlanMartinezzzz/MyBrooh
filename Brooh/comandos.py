"""Los comandos rápidos: todo lo que hace Brooh, a una tecla. Ctrl + Shift + Espacio (o el botón de los cuatro cuadritos)
abre una cápsula debajo de él. Vacía, enseña las herramientas en fichas grandes con cómo va cada una, y lo que te sirve
ahora según lo que copiaste. Escribes dos letras, Enter, y se va. La misma lista sale en Ajustes → Comandos."""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from sistema import siempre_visible_en_mac, traer_brooh_al_frente
from dibujos import dibujar_simbolo, pintar_icono
from materiales import forma_redondeada, pintar_superficie
from brooh_acciones import entender, hacer, normalizar
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema

# (clave, ícono, nombre, otras palabras con las que se encuentra). La clave es una zona de Brooh.accion();
# «di:» es una orden de brooh_acciones, como si la escribieras; las demás están en Comandos.hacer.
COMANDOS = [(h["id"], h["icono"], h["nombre"], h["descripcion"]) for h in INVENTARIO if h.get("listo")] + [
    ("hablar", "micro", "Hablarle a Brooh", "voz micrófono escuchar"),
    ("md_respirar", "ligero", "Respirar", "calma pausa descanso"),
    ("di:pausa o sigue", "play", "Pausar o seguir", "música canción video play"),
    ("di:anterior", "prev", "Canción anterior", "música regresar"),
    ("di:siguiente", "next", "Canción siguiente", "música saltar próxima"),
    ("di:baja el volumen", "menos", "Bajar volumen", "sonido audio"),
    ("di:sube el volumen", "mas", "Subir volumen", "sonido audio"),
    ("di:silencio", "altavoz", "Silenciar", "sonido volumen audio mute"),
    ("r_nomolestar", "luna", "No molestar", "avisos silencio"),
    ("r_islas", "ojo", "Guardar islas", "esconder mostrar"),
    ("r_enrollar", "arriba", "Enrollar a Brooh", "esconder mostrar ojitos"),
    ("t_musica", "nota", "Isla de música", "spotify mostrar"),
    ("t_hoy", "sol", "Isla Hoy", "hora clima fecha mostrar"),
    ("t_rendimiento", "pulso", "Isla Rendimiento", "cpu ram gpu mostrar"),
    ("di:bloquea la pc", "candado", "Bloquear pantalla", "computadora pc sesión"),
    ("opciones", "gear", "Ajustes", "configuración opciones"),
    ("agenda", "calendario", "Agenda", "calendario tareas entregas fechas classroom teams moodle canvas"),
    ("manual", "doc", "Manual", "ayuda guía cómo"),
    ("pasos", "check", "Primeros pasos", "ayuda empezar nuevo tutorial aprender"),
    ("salir", "power", "Salir de Brooh", "cerrar apagar"),
]
INTERRUPTORES = {"r_nomolestar": "no_molestar", "r_islas": "islas_guardadas", "r_enrollar": "enrollado", "t_musica": "musica",
                 "t_hoy": "hoy", "t_rendimiento": "rendimiento"}
TECLAS_DE_COMANDO = {"hablar": ATAJO_IA_HABLAR}
ORILLA, ANCHO, CAMPO, FILA, A_LA_VISTA = 26, 540, 52, 40, 7
# Las fichas de la cápsula vacía: (clave, nombre corto). Cuatro por renglón.
FICHAS = [("pdf", "PDF"), ("enfoque", "Enfoque"), ("captura", "Captura"), ("celular", "Del celular"), ("libreta", "Libreta"),
          ("correo", "Correo"), ("ia", "Brooh IA"), ("hablar", "Hablar")]
COLUMNAS, FICHA_ALTO, ENTRE = 4, 74, 6
RENGLONES_CON_FICHAS = 3                                   # debajo de las fichas se ven tres renglones más
ALTO_FICHAS = 2 * (FICHA_ALTO + ENTRE)


def icono_comando(pintor, tipo, centro, color):
    if tipo in ("play", "prev", "next", "mas", "menos"):
        dibujar_simbolo(pintor, tipo, centro, 12, color)
    else:
        pintar_icono(pintor, tipo, centro, 0.8, color)


def buscar(texto):
    """Los comandos con todas esas palabras, aunque estén a medias. Primero los que las llevan en el nombre."""
    pedidas = normalizar(texto).split()
    salen = []
    for comando in COMANDOS:
        nombre, todas = normalizar(comando[2]).split(), normalizar(f"{comando[2]} {comando[3]}").split()
        if all(any(p.startswith(pedida) for p in todas) for pedida in pedidas):
            salen.append((not all(any(p.startswith(pedida) for p in nombre) for pedida in pedidas), comando))
    return [c for _, c in sorted(salen, key=lambda s: s[0])]


class Comandos(QWidget):
    """La cápsula: nace del tamaño de Brooh, debajo de él, y crece. Se va con Esc, al elegir o al tocar otra cosa."""
    terminado = Signal(bool, str)

    def __init__(self, brooh):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Comandos de Brooh")
        siempre_visible_en_mac(self)
        self.setMouseTracking(True)
        self.setFixedSize(ANCHO + 2 * ORILLA, CAMPO + max(FILA * A_LA_VISTA, ALTO_FICHAS + FILA * RENGLONES_CON_FICHAS) + 14 + 2 * ORILLA)
        self.brooh = brooh
        self.filas, self.elegida, self.primera = [], 0, 0           # [(ícono, texto, lo de la derecha, qué hace)]
        self.fichas = 0                                             # cuántas de las primeras filas se ven como fichas
        self.k = self.vk = 0.0
        self.alto, self.valto = CAMPO, 0.0
        self.campo = QLineEdit(self)
        self.campo.setMaxLength(2000)
        self.campo.setAccessibleName("Escribe un comando")
        self.campo.setFont(fuente("texto", 12))
        texto = color_ventana("texto")
        self.campo.setStyleSheet(f"QLineEdit {{ background: transparent; border: 0; color: {texto.name()};"
                                 f"selection-background-color: {COLOR_LUZ.name()}; selection-color: {COLOR_SOBRE_LUZ.name()} }}")
        self.campo.textChanged.connect(self.llenar)
        self.campo.installEventFilter(self)
        self.terminado.connect(lambda bien, mensaje: bien or brooh.avisar("No pude", mensaje))
        self.reloj = QTimer(self)                                   # solo corre mientras algo se mueve
        self.reloj.setTimerType(Qt.PreciseTimer)          # el reloj normal de Windows va de 15 en 15 ms: daba tirones
        self.reloj.timeout.connect(self.paso)

    # ---------- abrir y cerrar ----------
    def abrir(self):
        """El atajo la abre y también la cierra."""
        if self.isVisible():
            self.close()
            return
        self.brooh.hecho("comandos")
        pantalla = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        area = pantalla.availableGeometry()
        self.move(area.center().x() - self.width() // 2, area.top() + SEPARACION + TRAPECIO_ALTO + 8 - ORILLA)
        self.campo.clear()
        self.llenar()
        self.k = self.vk = self.valto = 0.0
        self.alto = CAMPO
        self.acomodar()
        self.show()
        self.raise_()
        self.activateWindow()
        traer_brooh_al_frente(self)
        self.campo.setFocus()
        self.reloj.start(MS_POR_PASO)

    def changeEvent(self, evento):
        if evento.type() == QEvent.ActivationChange and not self.isActiveWindow():      # tocaste otra cosa: no estorba
            self.close()
        super().changeEvent(evento)

    def closeEvent(self, evento):
        self.reloj.stop()
        super().closeEvent(evento)

    # ---------- qué se ofrece ----------
    def llenar(self):
        texto = self.campo.text().strip()
        filas = [(icono, nombre, self.estado(clave), lambda c=clave: self.hacer(c)) for clave, icono, nombre, _ in buscar(texto)]
        self.fichas = 0
        if not texto:                                               # vacía: las herramientas en grande, y lo que sirve ahora
            cortos = dict(FICHAS)
            fichas = [(icono, cortos[clave], self.como_va(clave), lambda c=clave: self.hacer(c))
                      for clave, icono, _, _ in COMANDOS if clave in cortos]
            resto = [(icono, nombre, self.estado(clave), lambda c=clave: self.hacer(c))
                     for clave, icono, nombre, _ in COMANDOS if clave not in cortos]
            filas, self.fichas = fichas + self.sugerencias() + resto, len(fichas)
        if texto:
            orden = entender(texto)
            if orden is not None and orden.tipo == "hora":
                filas.insert(0, ("reloj", orden.hecho, "", lambda: None))
            elif orden is not None:
                # «abre youtube» va primero; «abre la libreta» ya es un comando de Brooh
                filas.insert(0 if not filas else 1, ("play", orden.titulo, "", lambda: self.ordenar(orden, texto)))
            filas.append(("chat", f"Preguntarle a Brooh IA: {texto}", "", lambda: self.brooh.abrir_ia(texto, enviar=True)))
        self.filas, self.elegida, self.primera = filas, 0, 0
        self.reloj.start(MS_POR_PASO)
        self.update()

    def como_va(self, clave):
        """Lo que dice una ficha: cómo va esa herramienta ahora, o qué hace."""
        b = self.brooh
        correos = len(b.correo.correos)
        ahora = {"pdf": "Tu ventanilla sigue abierta" if b.ventanilla is not None else "",
                 "enfoque": f"Faltan {b.sesion.texto_tiempo()}" if b.sesion is not None else "",
                 "correo": ("Conecta tu Gmail" if not b.correo.conectado else
                            f"{correos} {'importante' if correos == 1 else 'importantes'}" if correos else ""),
                 }.get(clave)
        if clave == "ia":
            import brooh_ia                                         # (ya cargada si Brooh IA está en uso)
            ahora = "Actívala en un paso" if not brooh_ia.ia_activada() else "Pregúntale algo"
        return ahora or EN_CORTO.get(clave, "")

    def sugerencias(self):
        """Lo que te sirve ahora: según lo que copiaste y lo último que hiciste. Solo mira qué tipo de cosa copiaste,
        no la lee hasta que la eliges."""
        b, datos = self.brooh, QGuiApplication.clipboard().mimeData()
        salen = []
        archivos = [Path(u.toLocalFile()) for u in datos.urls() if u.isLocalFile()] if datos is not None else []
        para_pdf = [a for a in archivos if a.suffix.lower() in FORMATOS_ACEPTADOS]
        if para_pdf:
            salen.append(("doc", f"Abrir en PDF {'el archivo' if len(para_pdf) == 1 else 'los archivos'} que copiaste",
                          lambda: b.agregar_archivos(para_pdf)))
        elif datos is not None and datos.hasText() and not archivos:
            salen.append(("chat", "Resumir lo que copiaste", lambda: b.abrir_ia("Resume lo que copié", enviar=True)))
        tema = b.ultimos_temas(1)
        if b.sesion is None and tema:
            salen.insert(0, ("reloj", f"Seguir con {tema[0]['nombre']}", lambda: self.hacer(f"md_tema_{tema[0]['clave']}")))
        return [(icono, texto, "Ahora", que) for icono, texto, que in salen[:2]]

    def estado(self, clave):
        if clave in INTERRUPTORES:
            return "Sí" if self.brooh.config.get(INTERRUPTORES[clave]) else "No"
        return TECLAS_DE_COMANDO.get(clave, "")

    # ---------- hacerlo ----------
    def hacer(self, clave):
        b = self.brooh
        if clave.startswith("di:"):
            self.ordenar(entender(clave[3:]), clave[3:])
        elif clave == "hablar":
            b.abrir_ia(escuchar=True)
        elif clave == "manual":
            b.abrir_manual()
        elif clave == "pasos":
            b.abrir_primeros_pasos()
        elif clave == "captura":
            b.iniciar_recorte()                                     # directo a recortar, sin pasar por su pantalla
        elif clave == "r_enrollar" and b.config.get("enrollado"):
            b.accion("r_mostrar")
        else:
            if clave in ("pdf", "correo"):                # su botón las abre y las cierra; aquí siempre se abren
                b.pantalla = "inicio"
            b.accion(clave)
            if clave in ("pdf", "enfoque", "correo") or clave.startswith("md_tema_"):     # se ven dentro de Brooh
                b.ms_mantener_abierto = max(b.ms_mantener_abierto, 6000)

    def ordenar(self, orden, texto):
        if orden.datos.get("cual") == "falta":                      # no dijiste cuándo: te lo pregunta en su chat
            self.brooh.abrir_ia(texto, enviar=True)
        elif orden.tipo == "herramienta":
            if respuesta := self.brooh.herramienta_desde_ia(orden.datos):       # «qué tengo para mañana» se contesta con palabras
                self.brooh.decir(respuesta, segundos=10, importante=True)
        elif orden.tipo == "limpieza" or orden.permiso:             # eso se decide viendo los detalles, en su chat
            self.brooh.abrir_ia(texto, enviar=True)
        else:                                                       # aparte: buscar una app tarda
            threading.Thread(target=lambda: self.terminado.emit(*hacer(orden)), daemon=True).start()

    def ejecutar(self, i):
        if 0 <= i < len(self.filas):
            que = self.filas[i][3]
            self.close()
            QTimer.singleShot(0, que)                               # ya sin la cápsula: la app de antes vuelve a estar adelante

    # ---------- teclado y mouse ----------
    def eventFilter(self, campo, evento):
        if evento.type() != QEvent.KeyPress:
            return False
        tecla = evento.key()
        if tecla == Qt.Key_Escape:
            self.close()
        elif tecla in (Qt.Key_Return, Qt.Key_Enter):
            self.ejecutar(self.elegida)
        elif tecla in (Qt.Key_Left, Qt.Key_Right) and self.elegida < self.fichas:
            self.mover(1 if tecla == Qt.Key_Right else -1)
        elif tecla in (Qt.Key_Down, Qt.Key_Up) and self.fichas and self.elegida < self.fichas + (tecla == Qt.Key_Up):
            self.saltar_renglon(1 if tecla == Qt.Key_Down else -1)
        elif tecla in (Qt.Key_Down, Qt.Key_Tab, Qt.Key_Up, Qt.Key_Backtab):
            self.mover(1 if tecla in (Qt.Key_Down, Qt.Key_Tab) else -1)
        else:
            return False
        return True

    def a_la_vista(self):
        return RENGLONES_CON_FICHAS if self.fichas else A_LA_VISTA

    def mover(self, cuanto):
        if self.filas:
            self.elegida = (self.elegida + cuanto) % len(self.filas)
            self.seguir_elegida()

    def saltar_renglon(self, lado):
        """Arriba y abajo entre las fichas: de una a la de abajo; de la última fila de fichas, a los renglones."""
        i = self.elegida
        if lado > 0:
            i = i + COLUMNAS if i + COLUMNAS < self.fichas else self.fichas
        else:
            i = i - COLUMNAS if COLUMNAS <= i < self.fichas else max(0, self.fichas - COLUMNAS) if i == self.fichas else i
        self.elegida = min(i, len(self.filas) - 1)
        self.seguir_elegida()

    def seguir_elegida(self):
        if self.elegida >= self.fichas:                              # los renglones se recorren; las fichas no se mueven
            r = self.elegida - self.fichas
            self.primera = int(limitar(self.primera, r - self.a_la_vista() + 1, r))
        self.update()

    def caja(self, i):
        """Dónde se ve la fila i: una ficha o un renglón (None si quedó fuera de la vista)."""
        p = self.pastilla()
        arriba = p.top() + CAMPO + 4
        if i < self.fichas:
            ancho = (p.width() - 20 - ENTRE * (COLUMNAS - 1)) / COLUMNAS
            return QRectF(p.left() + 10 + (i % COLUMNAS) * (ancho + ENTRE), arriba + (i // COLUMNAS) * (FICHA_ALTO + ENTRE),
                          ancho, FICHA_ALTO)
        r = i - self.fichas - self.primera
        if not 0 <= r < self.a_la_vista():
            return None
        return QRectF(p.left() + 10, arriba + (ALTO_FICHAS if self.fichas else 0) + r * FILA, p.width() - 20, FILA - 2)

    def fila_en(self, punto):
        if not self.pastilla().contains(punto):
            return None
        return next((i for i in range(len(self.filas)) if (c := self.caja(i)) is not None and c.contains(punto)), None)

    def mouseMoveEvent(self, evento):
        i = self.fila_en(evento.position())
        self.setCursor(Qt.ArrowCursor if i is None else Qt.PointingHandCursor)
        if i is not None and i != self.elegida:
            self.elegida = i
            self.update()

    def mouseReleaseEvent(self, evento):
        i = self.fila_en(evento.position())
        if i is not None:
            self.ejecutar(i)
        elif not self.pastilla().contains(evento.position()):
            self.close()

    def wheelEvent(self, evento):
        pasos = -1 if evento.angleDelta().y() > 0 else 1
        renglones, vista = len(self.filas) - self.fichas, self.a_la_vista()
        self.primera = int(limitar(self.primera + pasos, 0, max(0, renglones - vista)))
        if self.elegida >= self.fichas:
            self.elegida = self.fichas + int(limitar(self.elegida - self.fichas, self.primera, self.primera + vista - 1))
        self.update()

    # ---------- dibujo ----------
    def alto_final(self):
        renglones = min(len(self.filas) - self.fichas, self.a_la_vista())
        return CAMPO + ((ALTO_FICHAS if self.fichas else 0) + FILA * renglones + 14 if self.filas else 0)

    def paso(self):
        self.k, self.vk = resorte(self.k, self.vk, 1.0, 0.16, 0.66, 0.0, 1.04)
        self.alto, self.valto = resorte(self.alto, self.valto, self.alto_final(), 0.16, 0.66, CAMPO, self.height() - 2 * ORILLA)
        if self.k == 1.0 and self.alto == self.alto_final():
            self.reloj.stop()
        self.acomodar()
        self.update()

    def pastilla(self):
        ancho = mezclar(TRAPECIO_ARRIBA, ANCHO, self.k)
        return QRectF((self.width() - ancho) / 2, ORILLA, ancho, self.alto)

    def acomodar(self):
        p = self.pastilla()                                         # el campo crece con ella: puedes escribir desde el primer instante
        self.campo.setGeometry(round(p.left()) + 48, ORILLA + 8, max(10, round(p.width()) - 72), CAMPO - 16)

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        pintor.setOpacity(limitar(self.k * 3))
        p = self.pastilla()
        radio = CAMPO / 2
        if pintar_superficie(pintor, p, radio, "isla") is None:     # Estándar
            for capa in range(8, 0, -1):
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(QColor(0, 0, 0, 9))
                pintor.drawPath(forma_redondeada(p.adjusted(-capa, 4 - capa, capa, 4 + capa), radio + capa))
            pintor.setPen(QPen(color_ventana("vidrio", 26), 1))
            pintor.setBrush(QColor(*fondo_ventanas()[0]))
            pintor.drawPath(forma_redondeada(p, radio))
        pintor.setClipPath(forma_redondeada(p, radio))
        centro = QPointF(p.left() + 28, p.top() + CAMPO / 2)
        pintor.setPen(QPen(COLOR_LUZ, 1.8, Qt.SolidLine, Qt.RoundCap))             # una lupa
        pintor.setBrush(Qt.NoBrush)
        pintor.drawEllipse(centro - QPointF(1, 1), 5.5, 5.5)
        pintor.drawLine(centro + QPointF(3.2, 3.2), centro + QPointF(7, 7))
        if not self.campo.text():
            pintor.setFont(self.campo.font())
            pintor.setPen(color_ventana("tenue"))
            pintor.drawText(QRectF(self.campo.geometry()).adjusted(4, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, "¿Qué hacemos?")
        letra, chica = fuente("texto", 10.5), fuente("texto", 9)
        for i in range(self.fichas):
            self.pintar_ficha(pintor, self.caja(i), *self.filas[i][:3], i == self.elegida)
        renglones = range(self.fichas + self.primera, min(len(self.filas), self.fichas + self.primera + self.a_la_vista()))
        for i in renglones:
            icono, texto, derecha, _ = self.filas[i]
            caja = self.caja(i)
            elegida = i == self.elegida
            if derecha == "Ahora":                                  # lo que sirve ahora: con un fondito de su color
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(con_transparencia(COLOR_LUZ, 16))
                pintor.drawRoundedRect(caja, caja.height() / 2, caja.height() / 2)
            if elegida:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(con_transparencia(COLOR_LUZ, 44))
                pintor.drawRoundedRect(caja, caja.height() / 2, caja.height() / 2)
            icono_comando(pintor, icono, QPointF(caja.left() + 20, caja.center().y()), COLOR_LUZ if elegida else color_ventana("suave"))
            pintor.setFont(chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(caja.adjusted(0, 0, -16, 0), Qt.AlignVCenter | Qt.AlignRight, derecha)
            ancho = int(caja.width() - 60 - pintor.fontMetrics().horizontalAdvance(derecha) - 12)
            pintor.setFont(letra)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(caja.left() + 42, caja.top(), ancho, caja.height()), Qt.AlignVCenter | Qt.AlignLeft,
                            pintor.fontMetrics().elidedText(texto, Qt.ElideRight, ancho))
        renglones, vista = len(self.filas) - self.fichas, self.a_la_vista()
        if renglones > vista:                                       # cuánto falta por ver
            riel, arriba = FILA * vista, p.top() + CAMPO + 4 + (ALTO_FICHAS if self.fichas else 0)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(color_ventana("vidrio", 60))
            pintor.drawRoundedRect(QRectF(p.right() - 7, arriba + riel * self.primera / renglones, 3,
                                          riel * vista / renglones - 4), 1.5, 1.5)

    def pintar_ficha(self, pintor, caja, icono, nombre, como_va, elegida):
        """Una herramienta en grande: su ícono en un círculo, su nombre y cómo va."""
        if caja.bottom() > self.pastilla().bottom():                # todavía está creciendo
            return
        pintor.setPen(QPen(con_transparencia(COLOR_LUZ, 120) if elegida else color_ventana("vidrio", 22), 1))
        pintor.setBrush(con_transparencia(COLOR_LUZ, 40) if elegida else color_ventana("vidrio", 10))
        pintor.drawRoundedRect(caja, 14, 14)
        circulo = QPointF(caja.left() + 22, caja.top() + 22)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(COLOR_LUZ if elegida else con_transparencia(COLOR_LUZ, 46))
        pintor.drawEllipse(circulo, 13, 13)
        icono_comando(pintor, icono, circulo, COLOR_SOBRE_LUZ if elegida else COLOR_LUZ)
        texto = caja.adjusted(10, 40, -8, 0)
        pintor.setFont(fuente("negrita", 10))
        pintor.setPen(color_ventana("texto"))
        pintor.drawText(QRectF(texto.left(), texto.top(), texto.width(), 15), Qt.AlignLeft | Qt.AlignVCenter, nombre)
        pintor.setFont(fuente("texto", 8.5))
        pintor.setPen(color_ventana("suave"))
        pintor.drawText(QRectF(texto.left(), texto.top() + 15, texto.width(), 15), Qt.AlignLeft | Qt.AlignVCenter,
                        pintor.fontMetrics().elidedText(como_va, Qt.ElideRight, int(texto.width())))
