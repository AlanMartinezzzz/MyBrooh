"""La hoja de la Libreta: escribes con el teclado, dibujas encima con la pluma, y sale en PDF.

Todo vive en las medidas del papel (una carta de 810 × 1050) y la vista solo lo agranda o lo achica: por eso tu letra queda
en el mismo lugar aunque cambies el tamaño de la ventana, y el PDF sale idéntico.
Si la hoja es una tarea en PDF o una foto, primero van sus páginas y después el papel para tus apuntes."""
from comun import *
from utilidades import *
from temas import *
from PySide6.QtCore import QBuffer
from PySide6.QtGui import (QImageReader, QKeySequence, QNativeGestureEvent, QPainterPathStroker, QPointingDevice, QTabletEvent,
                           QTextBlockFormat, QTextCharFormat, QTextCursor)
from PySide6.QtWidgets import QFrame, QGraphicsItem, QGraphicsScene, QGraphicsTextItem, QGraphicsView, QStyle
registrar_tema(globals())

ANCHO, ALTO, RENGLON = 810, 1050, 30                # una hoja carta; sus renglones caben justos: ninguno se parte entre páginas
LADO = 70                                           # margen del texto
TIRA = 90                                           # arriba de una tarea: el lugar del título (no sale en el PDF)
PAPEL, LINEA, NEGRO = QColor("#faf7f0"), QColor("#dcd6c8"), "#23262f"
TINTAS = {"pluma": [(NEGRO, "Negro"), ("#2f6fe4", "Azul"), ("#d8453a", "Rojo"), ("#2f9e62", "Verde"), ("#8a4fd0", "Morado"),
                    ("#e8842c", "Naranja")],
          "marcador": [("#ffd23e", "Amarillo"), ("#7ddc6b", "Verde"), ("#ff8fc0", "Rosa"), ("#6cc5ff", "Celeste"),
                       ("#ffae57", "Naranja"), ("#c5a3ff", "Lila")]}
GROSORES = {"pluma": (0.55, 1.0, 1.9), "marcador": (10.0, 17.0, 28.0), "goma": (7, 13, 26)}      # fino, medio y grueso
FONDOS = {"raya": "Raya", "cuadro": "Cuadro", "punto": "Puntos", "blanco": "Blanco"}
FOTOS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".gif"}
ANCHO_COMODO = 1080                                 # en una ventana grande la hoja no pasa de aquí: se lee mejor y queda mesa a los lados
MARCAS = {"#": "titulo", "-": "lista", "*": "lista", "[]": "pendiente"}          # al empezar un renglón, con un espacio
VINETA, PENDIENTE, HECHO = "•  ", "☐  ", "☑  "
RESALTE = QColor(255, 222, 80, 150)                 # el marcador amarillo de Resaltar, debajo de las letras
ESTILOS = {"negrita", "subrayado", "cursiva", "tachado", "resaltar"}     # se ponen a lo elegido; el resto, al renglón


# ------------------------------------------------------------------
#  Las páginas: tu tarea, o papel en blanco
# ------------------------------------------------------------------
class Pagina(QGraphicsItem):
    """Una página. foto(ancho) da su imagen si es de una tarea; sin eso, es papel con su fondo."""

    def __init__(self, mesa, arriba, alto, foto=None, tira=False):
        super().__init__()
        self.mesa, self.alto, self.foto, self.tira = mesa, alto, foto, tira
        self.hecha = None                           # (ancho, imagen)
        self.setPos(0, arriba)
        self.setFlag(QGraphicsItem.ItemUsesExtendedStyleOption)          # que Qt diga qué pedazo hay que pintar

    def boundingRect(self):
        return QRectF(0, 0, ANCHO, self.alto)

    def paint(self, pintor, opcion, _=None):
        rect = self.boundingRect()
        if self.foto is not None:
            a_pdf = isinstance(pintor.device(), QPdfWriter)
            ancho = 1700 if a_pdf else round(ANCHO * pintor.worldTransform().m11() * pintor.device().devicePixelRatioF())
            imagen = self.hecha[1] if self.hecha and self.hecha[0] == ancho else self.foto(ancho)
            if not a_pdf:
                self.hecha = (ancho, imagen)
                self.mesa.recordar(self)
            pintor.setRenderHint(QPainter.SmoothPixmapTransform)
            pintor.fillRect(rect, Qt.white)
            pintor.drawImage(rect, imagen)
            return
        pintor.fillRect(rect, PAPEL)
        if self.tira:
            return
        fondo, v = self.mesa.fondo, opcion.exposedRect
        pintor.setPen(QPen(LINEA, 1))
        if fondo in ("raya", "cuadro"):
            for y in range(RENGLON * (4 if fondo == "raya" else 1), int(self.alto), RENGLON):
                if v.top() - 1 <= y <= v.bottom() + 1:
                    pintor.drawLine(QPointF(0, y), QPointF(ANCHO, y))
        if fondo == "cuadro":
            for x in range(RENGLON, ANCHO, RENGLON):
                pintor.drawLine(QPointF(x, max(0, v.top())), QPointF(x, min(self.alto, v.bottom())))
        elif fondo == "punto":
            pintor.setPen(QPen(LINEA.darker(115), 2.6, Qt.SolidLine, Qt.RoundCap))
            pintor.drawPoints([QPointF(x, y) for y in range(RENGLON, int(self.alto), RENGLON) if v.top() - 2 <= y <= v.bottom() + 2
                               for x in range(RENGLON, ANCHO, RENGLON)])


def paginas_de(ruta):
    """[(alto, foto)] de una tarea en PDF o de una foto. Vacía si no se puede mostrar: entonces se abre con su programa."""
    extension = ruta.suffix.lower() if ruta else ""
    if extension == ".pdf":
        from PySide6.QtPdf import QPdfDocument
        documento = QPdfDocument()
        memoria = QBuffer(documento)                                    # desde la memoria: así el archivo queda libre para moverlo
        memoria.setData(ruta.read_bytes())
        memoria.open(QBuffer.ReadOnly)
        documento.load(memoria)
        if documento.status() != QPdfDocument.Status.Ready:             # con contraseña o dañado
            return []

        def foto(i, alto):
            return lambda ancho: documento.render(i, QSize(ancho, round(ancho * alto / ANCHO)))
        altos = [ANCHO * t.height() / max(1, t.width()) for t in map(documento.pagePointSize, range(documento.pageCount()))]
        return [(alto, foto(i, alto)) for i, alto in enumerate(altos)]
    if extension in FOTOS:
        lector = QImageReader(str(ruta))
        lector.setAutoTransform(True)                                   # las del celular vienen giradas
        imagen = lector.read()
        if not imagen.isNull():
            if imagen.width() > 2400:
                imagen = imagen.scaledToWidth(2400, Qt.SmoothTransformation)
            return [(ANCHO * imagen.height() / imagen.width(), lambda _: imagen)]
    return []


# ------------------------------------------------------------------
#  Lo que escribes y lo que dibujas
# ------------------------------------------------------------------
def archivos_copiados():
    """Los archivos que copiaste en el Explorador o el Finder, o [] si lo copiado son letras."""
    return [Path(u.toLocalFile()) for u in QGuiApplication.clipboard().mimeData().urls() if u.isLocalFile()]


def resaltado(forma):
    return forma.background().style() != Qt.NoBrush


class Letras(QGraphicsTextItem):
    """Un texto que se puede editar. Guarda solo letras, títulos y estilos (negrita, cursiva, subrayado, tachado, resaltado):
    lo que pegas toma el estilo de la hoja."""

    def __init__(self, mesa, letra, ancho, renglon, parrafos, al_terminar=None, vacio=""):
        super().__init__()
        self.mesa, self.renglon, self.al_terminar = mesa, renglon, al_terminar      # al_terminar: qué hace Enter (solo el título)
        self.vacio = vacio                                   # lo que se lee en gris mientras está vacío
        self.setFont(letra)
        self.setDefaultTextColor(QColor(NEGRO))
        self.document().setDocumentMargin(0)
        self.setTextWidth(ancho)
        self.setTextInteractionFlags(Qt.TextEditorInteraction)
        self.setAcceptDrops(False)
        self.setZValue(1)
        cursor = QTextCursor(self.document())
        formato = QTextBlockFormat()
        formato.setLineHeight(renglon, QTextBlockFormat.FixedHeight.value)
        cursor.setBlockFormat(formato)
        for n, parrafo in enumerate(parrafos):
            if n:
                cursor.insertBlock(formato)
            for letras, estilo in parrafo:
                cursor.insertText(letras, self.formato("n" in estilo, "s" in estilo, "t" in estilo, "c" in estilo, "x" in estilo,
                                                       "r" in estilo))
        self.document().clearUndoRedoStacks()

    def formato(self, negrita=False, subrayado=False, titulo=False, cursiva=False, tachado=False, resaltado=False):
        f = QTextCharFormat()
        f.setFontWeight(QFont.Bold if negrita or self.font().bold() else QFont.Normal)
        f.setFontUnderline(subrayado)
        f.setFontItalic(cursiva)
        f.setFontStrikeOut(tachado)
        if resaltado:
            f.setBackground(RESALTE)
        f.setProperty(QTextCharFormat.FontPixelSize, 24 if titulo else self.font().pixelSize())
        return f

    def parrafos(self):
        salida, bloque = [], self.document().begin()
        while bloque.isValid():
            pedazos, paso = [], bloque.begin()
            while not paso.atEnd():
                f = paso.fragment()
                forma = f.charFormat()
                estilo = "n" * (forma.fontWeight() >= QFont.DemiBold) + "s" * forma.fontUnderline() + "t" * self.es_titulo(forma) + \
                    "c" * forma.fontItalic() + "x" * forma.fontStrikeOut() + "r" * resaltado(forma)
                pedazos.append([f.text(), estilo])
                paso += 1
            salida.append(pedazos)
            bloque = bloque.next()
        return salida if self.toPlainText().strip() else []

    def es_titulo(self, forma):
        return not self.al_terminar and forma.font().pixelSize() > self.font().pixelSize()

    def poner_formato(self, cual):
        """Los estilos (negrita, cursiva...), a lo elegido. Título, lista y pendiente, al renglón entero; otra vez, lo quita."""
        cursor = self.textCursor()
        ahora = cursor.charFormat()
        if cual in ESTILOS:
            cambio = QTextCharFormat()
            if cual == "negrita":
                cambio.setFontWeight(QFont.Normal if ahora.fontWeight() >= QFont.DemiBold else QFont.Bold)
            elif cual == "subrayado":
                cambio.setFontUnderline(not ahora.fontUnderline())
            elif cual == "cursiva":
                cambio.setFontItalic(not ahora.fontItalic())
            elif cual == "tachado":
                cambio.setFontStrikeOut(not ahora.fontStrikeOut())
            else:
                cambio.setBackground(QBrush(Qt.NoBrush) if resaltado(ahora) else QBrush(RESALTE))
            cursor.mergeCharFormat(cambio)
        elif cual == "titulo":
            poner = not self.es_titulo(ahora)
            renglon = QTextCursor(cursor)
            renglon.select(QTextCursor.BlockUnderCursor)
            renglon.setCharFormat(self.formato(poner, titulo=poner))
            cursor.setCharFormat(self.formato(poner, titulo=poner))
        else:
            marca, texto = VINETA if cual == "lista" else PENDIENTE, cursor.block().text()
            tenia = next((m for m in (VINETA, PENDIENTE, HECHO) if texto.startswith(m)), "")
            self.cambiar_marca(cursor.block(), len(tenia), "" if tenia == marca or (tenia == HECHO and marca == PENDIENTE) else marca)
            return
        self.setTextCursor(cursor)

    def cambiar_marca(self, bloque, sobran, marca):
        """Cambia las primeras letras de un renglón. El cursor se queda donde estaba, entre las mismas letras."""
        cursor = QTextCursor(bloque)
        cursor.beginEditBlock()
        cursor.movePosition(QTextCursor.Right, QTextCursor.KeepAnchor, sobran)
        cursor.insertText(marca, self.formato())
        cursor.endEditBlock()

    def con_marca(self, evento, cursor):
        """Lo que se hace solo al escribir: «# », «- » y «[] » al empezar un renglón, y las listas que siguen con Enter."""
        bloque, aqui = cursor.block(), cursor.positionInBlock()
        texto = bloque.text()
        if evento.text() == " " and texto[:aqui] in MARCAS:
            cual = MARCAS[texto[:aqui]]
            self.cambiar_marca(bloque, aqui, "")
            self.poner_formato(cual)
            return True
        if evento.key() not in (Qt.Key_Return, Qt.Key_Enter) or evento.modifiers() & Qt.ShiftModifier:
            return False
        marca = next((m for m in (VINETA, PENDIENTE, HECHO) if texto.startswith(m)), "")
        if marca and not texto[len(marca):].strip():         # un renglón vacío de la lista: aquí termina
            self.cambiar_marca(bloque, len(texto), "")
            return True
        if (marca and aqui >= len(marca)) or self.es_titulo(cursor.charFormat()):
            cursor.insertBlock(bloque.blockFormat(), self.formato())
            cursor.insertText(PENDIENTE if marca == HECHO else marca, self.formato())
            self.setTextCursor(cursor)
            return True
        return False

    def mousePressEvent(self, evento):
        """Tocar un cuadrito lo marca."""
        donde = self.document().documentLayout().hitTest(evento.pos(), Qt.ExactHit)
        if donde >= 0:
            bloque = self.document().findBlock(donde)
            for marca, otra in ((PENDIENTE, HECHO), (HECHO, PENDIENTE)):
                if bloque.text().startswith(marca) and donde - bloque.position() < 2:
                    self.cambiar_marca(bloque, len(marca), otra)
                    evento.accept()
                    return
        super().mousePressEvent(evento)

    def keyPressEvent(self, evento):
        cursor = self.textCursor()
        if evento.key() == Qt.Key_Escape:
            self.clearFocus()
            return
        if self.al_terminar and evento.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Tab, Qt.Key_Down):
            self.al_terminar()
            return
        archivos = archivos_copiados() if evento.matches(QKeySequence.Paste) else []
        if archivos:                                         # copiaste archivos (no letras): entran como tareas
            self.mesa.archivos.emit(archivos)
        elif evento.matches(QKeySequence.Paste):
            texto = QGuiApplication.clipboard().text()
            cursor.insertText(" ".join(texto.split()) if self.al_terminar else texto)
            self.setTextCursor(cursor)
        elif atajo := next((c for tecla, c in ((QKeySequence.Bold, "negrita"), (QKeySequence.Italic, "cursiva"),
                                             (QKeySequence.Underline, "subrayado")) if evento.matches(tecla)), None):
            if not self.al_terminar:
                self.poner_formato(atajo)
        elif self.al_terminar or cursor.hasSelection() or not self.con_marca(evento, cursor):
            super().keyPressEvent(evento)
        self.mesa.seguir_cursor(self)

    def contextMenuEvent(self, evento):
        evento.ignore()

    def focusOutEvent(self, evento):
        cursor = self.textCursor()
        cursor.clearSelection()
        self.setTextCursor(cursor)
        super().focusOutEvent(evento)
        self.mesa.al_soltar(self)

    def boundingRect(self):
        """Siempre cabe la pista entera: si no, al escribir quedaría pintada su segunda línea."""
        caja = super().boundingRect()
        caja.setHeight(max(caja.height(), (self.vacio.count("\n") + 1) * self.renglon if self.vacio else 0))
        return caja

    def paint(self, pintor, opcion, widget=None):
        opcion.state &= ~QStyle.State_HasFocus               # sin el recuadro de puntitos
        super().paint(pintor, opcion, widget)
        if self.vacio and self.document().isEmpty():          # vacío: dice qué va aquí, en gris
            pintor.setFont(self.font())
            pintor.setPen(QColor(0, 0, 0, 80))
            for n, renglon in enumerate(self.vacio.split("\n")):     # cada línea de la pista en su renglón
                pintor.drawText(QRectF(0, n * self.renglon, self.textWidth(), self.renglon), Qt.AlignLeft | Qt.AlignVCenter, renglon)


def contorno(puntos):
    """El contorno de una raya que engorda y adelgaza, listo para rellenar de una vez. Pasa por los puntos medios: curva
    suave, sin picos."""
    forma, lapiz = QPainterPath(), QPainterPathStroker()
    forma.setFillRule(Qt.WindingFill)
    lapiz.setCapStyle(Qt.RoundCap)
    lapiz.setJoinStyle(Qt.RoundJoin)
    x, y, grosor = puntos[0]
    if len(puntos) == 1:
        forma.addEllipse(QPointF(x, y), grosor / 2, grosor / 2)
        return forma
    tramo, ancho = QPainterPath(QPointF(x, y)), round(grosor * 2.5)      # los pedazos seguidos del mismo grosor van juntos
    for (x, y, grosor), (bx, by, _) in zip(puntos, puntos[1:]):
        if round(grosor * 2.5) != ancho:
            if tramo.elementCount() > 1:
                lapiz.setWidth(ancho / 2.5)
                forma.addPath(lapiz.createStroke(tramo))
            tramo, ancho = QPainterPath(tramo.currentPosition()), round(grosor * 2.5)
        tramo.quadTo(x, y, (x + bx) / 2, (y + by) / 2)
    tramo.lineTo(bx, by)
    lapiz.setWidth(ancho / 2.5)
    forma.addPath(lapiz.createStroke(tramo))
    return forma


def sin_de_mas(puntos, aire):
    """Deja solo las esquinas de una raya (Ramer, Douglas y Peucker): lo que se aparta menos de aire, sobra."""
    (ax, ay), (bx, by) = puntos[0], puntos[-1]
    largo = math.hypot(bx - ax, by - ay)
    lejos = [abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / largo if largo else math.hypot(x - ax, y - ay) for x, y in puntos]
    i = max(range(len(puntos)), key=lejos.__getitem__)
    if lejos[i] <= aire:
        return [puntos[0], puntos[-1]]
    return sin_de_mas(puntos[:i + 1], aire)[:-1] + sin_de_mas(puntos[i:], aire)


def figura(puntos):
    """Lo que quisiste dibujar: una línea, un círculo, un triángulo o un cuadro perfectos. None si es otra cosa."""
    p = [(x, y) for x, y, _ in puntos]
    largo = sum(math.dist(a, b) for a, b in zip(p, p[1:]))
    (ax, ay), (bx, by) = p[0], p[-1]
    cuerda = math.hypot(bx - ax, by - ay)
    if largo < 24:
        return None
    if cuerda > 0.9 * largo:
        if abs(by - ay) < 0.07 * cuerda:                     # casi derecha: derecha
            by = ay
        elif abs(bx - ax) < 0.07 * cuerda:
            bx = ax
        return [(ax, ay), (bx, by)]
    izq, der, arr, aba = min(x for x, _ in p), max(x for x, _ in p), min(y for _, y in p), max(y for _, y in p)
    cx, cy, a, b = (izq + der) / 2, (arr + aba) / 2, (der - izq) / 2, (aba - arr) / 2
    if cuerda > 0.25 * largo or min(a, b) < 6:               # quedó abierta
        return None
    if sum(abs(math.hypot((x - cx) / a, (y - cy) / b) - 1) for x, y in p) / len(p) < 0.09:
        if abs(a - b) < 0.15 * max(a, b):
            a = b = (a + b) / 2
        return [(cx + a * math.cos(k * math.pi / 32), cy + b * math.sin(k * math.pi / 32)) for k in range(65)]
    lejos = max(range(len(p)), key=lambda i: math.dist(p[0], p[i]))      # cerrada: se parte en dos por la punta más lejana
    aire = 0.12 * math.hypot(a, b) * 2
    esquinas = sin_de_mas(p[:lejos + 1], aire)[:-1] + sin_de_mas(p[lejos:], aire)[:-1]
    if len(esquinas) == 4 and all(min(abs(x - izq), abs(x - der)) < 0.3 * a and min(abs(y - arr), abs(y - aba)) < 0.3 * b
                                  for x, y in esquinas):
        esquinas = [(izq, arr), (der, arr), (der, aba), (izq, aba)]
    return esquinas + esquinas[:1] if len(esquinas) in (3, 4) else None


class Trazo(QGraphicsItem):
    """Una raya de pluma (gruesa donde aprietas) o de marcador. Se guarda como «x y grosor x y grosor»."""

    def __init__(self, color, marca=False, puntos=()):
        super().__init__()
        self.color, self.marca = color, marca
        self.puntos = list(puntos)
        self.forma, self.escrito = None, None                # su contorno y su texto para guardar: se calculan una vez
        self.fijos = 0                                       # mientras lo dibujas: hasta qué punto ya está en la forma
        self.caja = self.caja_de(self.puntos)
        self.setZValue(0.5 if marca else 2)                  # el marcador, debajo de las letras: se siguen leyendo
        self.setAcceptedMouseButtons(Qt.NoButton)            # los clics llegan al texto de abajo

    @staticmethod
    def caja_de(puntos):
        if not puntos:
            return QRectF()
        xs, ys, aire = [p[0] for p in puntos], [p[1] for p in puntos], max(p[2] for p in puntos) / 2 + 1
        return QRectF(QPointF(min(xs), min(ys)), QPointF(max(xs), max(ys))).adjusted(-aire, -aire, aire, aire)

    def agregar(self, x, y, grosor):
        """Un punto más, mientras lo dibujas. Solo se vuelve a pintar el pedacito nuevo: no se traba por larga que sea la raya."""
        self.puntos.append((x, y, grosor))
        self.escrito = None
        if self.forma is None:
            self.forma = QPainterPath()
            self.forma.setFillRule(Qt.WindingFill)
        if len(self.puntos) - self.fijos > 24:
            self.forma.addPath(contorno(self.puntos[self.fijos:]))
            self.fijos = len(self.puntos) - 1
        nuevo = self.caja_de(self.puntos[-3:])
        if not self.caja.contains(nuevo):
            self.prepareGeometryChange()
            self.caja = self.caja.united(nuevo)
        self.update(nuevo)

    def terminar(self, puntos=None):
        """Ya soltaste la pluma (o salió una figura: esos puntos)."""
        self.prepareGeometryChange()
        self.puntos = puntos or self.puntos
        self.forma, self.escrito, self.fijos, self.caja = None, None, 0, self.caja_de(self.puntos)
        self.update()

    def copia(self, dx=0.0, dy=0.0, color=None):
        return Trazo(color or self.color, self.marca, [(x + dx, y + dy, g) for x, y, g in self.puntos])

    def boundingRect(self):
        return self.caja

    def paint(self, pintor, opcion, _=None):
        if not self.puntos:
            return
        if self.forma is None:
            self.forma, self.fijos = contorno(self.puntos), len(self.puntos)
        forma = self.forma
        if self.fijos < len(self.puntos):                    # la punta, que todavía se mueve
            forma = QPainterPath(forma)
            forma.addPath(contorno(self.puntos[self.fijos:]))
        color = QColor(self.color)
        if self.marca:
            color.setAlphaF(0.38)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color)
        pintor.drawPath(forma)

    def toca(self, p, goma):
        aire = goma + self.puntos[0][2] / 2
        if not self.caja.adjusted(-aire, -aire, aire, aire).contains(p):
            return False
        for a, b in zip(self.puntos, self.puntos[1:] or self.puntos):        # la distancia a cada pedacito, no solo a sus puntas
            dx, dy = b[0] - a[0], b[1] - a[1]
            k = limitar(((p.x() - a[0]) * dx + (p.y() - a[1]) * dy) / ((dx * dx + dy * dy) or 1))
            if math.hypot(a[0] + k * dx - p.x(), a[1] + k * dy - p.y()) < aire:
                return True
        return False

    def datos(self):
        if self.escrito is None:
            self.escrito = {"color": self.color, "marca": self.marca, "p": " ".join(f"{n:.1f}" for p in self.puntos for n in p)}
        return self.escrito

    @classmethod
    def de(cls, datos):
        """El trazo guardado, o None si está dañado."""
        try:
            n = [float(x) for x in datos["p"].split()]
            if not n or len(n) % 3 or not all(map(math.isfinite, n)) or not QColor(datos["color"]).isValid():
                return None
            return cls(datos["color"], bool(datos.get("marca")), zip(n[::3], n[1::3], n[2::3]))
        except (AttributeError, KeyError, TypeError, ValueError):
            return None


# ------------------------------------------------------------------
#  La mesa: la hoja abierta
# ------------------------------------------------------------------
class Mesa(QGraphicsView):
    cambio = Signal()                                        # escribiste, dibujaste o borraste
    archivos = Signal(object)                            # pegaste archivos con Ctrl+V: [rutas]
    movida = Signal()                                        # cambió lo que se ve sin tocar la hoja: el zoom, la herramienta, lo elegido

    def __init__(self, padre=None):
        super().__init__(padre)
        self.setScene(QGraphicsScene(self))
        self.setFrameShape(QFrame.NoFrame)
        self.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)            # siempre: si apareciera y se fuera, la hoja cambiaría de ancho
        self.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        self.setAcceptDrops(False)                           # los archivos los recibe la ventana
        self.viewport().setAcceptDrops(False)
        self.modo, self.fondo, self.zoom = "escribir", "raya", 1.0
        self.utiles = {"pluma": [NEGRO, 1], "marcador": [TINTAS["marcador"][0][0], 1], "goma": ["", 1]}   # cada uno recuerda su tinta y su grosor
        self.color_materia = QColor("#5b8def")
        self.titulo = self.cuerpo = None
        self.paginas, self.cajas, self.trazos, self.recientes = [], [], [], []
        self.apuntes = 0
        self.trazo, self.borrando = None, False
        self.atras, self.adelante = [], []                   # la tinta como estaba, para deshacer y rehacer
        self.lazo, self.elegidos, self.agarre = None, [], None      # lo que encierras, lo que quedó adentro, y desde dónde lo mueves
        self.mano = None                                     # con la rueda presionada: desde dónde arrastras la hoja
        self.fuerza, self.ultimo, self.antes = 0.5, (QPointF(), 0), None      # el mouse no siente presión: la imita su velocidad
        self.fondo_mesa = QColor("#2a2d35")
        self.recta = None                                    # de dónde sale la línea derecha que estás estirando
        self.quieto = QTimer(self)                           # dejar la pluma quieta un momento: la figura sale perfecta
        self.quieto.setSingleShot(True)
        self.quieto.setInterval(480)
        self.quieto.timeout.connect(self.enderezar)
        self.hormigas = QTimer(self)                         # la orilla de lo elegido camina
        self.hormigas.setInterval(60)
        self.hormigas.timeout.connect(self.viewport().update)
        self.cargando = False

    @property
    def tinta(self):
        return self.utiles["marcador" if self.modo == "marcador" else "pluma"][0]

    # ---------- abrir y guardar ----------
    def abrir(self, hoja, color):
        self.cargando = True
        self.scene().clear()
        self.cajas, self.trazos, self.recientes, self.atras, self.adelante, self.trazo = [], [], [], [], [], None
        self.elegir([])
        self.color_materia = QColor(color)
        datos = hoja.datos
        self.fondo = datos.get("fondo") if datos.get("fondo") in FONDOS else "raya"
        y, self.paginas, tarea = 0, [], paginas_de(hoja.archivo if hoja.archivo and hoja.archivo.is_file() else None)
        if tarea:
            self.poner(Pagina(self, 0, TIRA, tira=True))
            y = TIRA
            for alto, foto in tarea:
                self.poner(Pagina(self, y, alto, foto))
                y += alto
        self.apuntes = y                                     # desde aquí es papel para escribir
        self.titulo = self.poner(Letras(self, self.letra(30, QFont.Bold), ANCHO - 2 * LADO, 38,
                                        [[[hoja.titulo, ""]]], self.enfocar, "Escribe aquí el título"))
        self.titulo.setPos(LADO, 26 if tarea else 56)
        pista = ("Y aquí lo que estudias" if hoja.tipo == "apunte" else "Y aquí lo que necesitas para tu tarea") + \
            "\n¿Tienes lápiz o tableta? Toca Pluma arriba y escribe a mano"
        self.cuerpo = self.poner(Letras(self, self.letra(18), ANCHO - 2 * LADO, RENGLON, datos.get("texto", []), vacio=pista))
        self.cuerpo.setPos(LADO, y + (RENGLON if tarea else 4 * RENGLON) + 3)      # +3: las letras se apoyan en el renglón
        for caja in datos.get("cajas", []):
            self.poner_caja(caja.get("x", LADO), caja.get("y", TIRA), caja["texto"])
        for trazo in filter(None, map(Trazo.de, datos.get("tinta", []))):
            self.trazos.append(self.poner(trazo))
        self.usar(self.modo)
        self.cargando = False
        self.crecer()
        self.verticalScrollBar().setValue(0)

    def poner(self, cosa):
        self.scene().addItem(cosa)
        if isinstance(cosa, Pagina):
            self.paginas.append(cosa)
        elif isinstance(cosa, Letras):
            cosa.document().contentsChanged.connect(self.avisar)
        return cosa

    def poner_caja(self, x, y, parrafos):
        """Texto encima de una tarea."""
        caja = self.poner(Letras(self, self.letra(17), max(60, ANCHO - 12 - x), 24, parrafos))
        caja.setPos(x, y)
        self.cajas.append(caja)
        return caja

    @staticmethod
    def letra(alto, peso=QFont.Normal):
        """Siempre la misma, sin importar el estilo: si cambiara, el texto se movería debajo de lo que subrayaste."""
        f = QFont(FUENTE_SISTEMA)
        f.setPixelSize(alto)
        f.setWeight(peso)
        return sin_ligaduras(f)

    def datos(self):
        """Lo que hay en la hoja, listo para guardar."""
        return {"titulo": " ".join(self.titulo.toPlainText().split()), "texto": self.cuerpo.parrafos(), "fondo": self.fondo,
                "cajas": [{"x": round(c.x(), 1), "y": round(c.y(), 1), "texto": c.parrafos()} for c in self.cajas if c.parrafos()],
                "tinta": [t.datos() for t in self.trazos]}

    def avisar(self):
        if not self.cargando:
            self.crecer()
            self.cambio.emit()

    def vacia(self):
        return not (self.cuerpo.parrafos() or self.trazos or any(c.parrafos() for c in self.cajas))

    # ---------- páginas ----------
    def fin(self):
        """Hasta dónde llega lo escrito."""
        texto = self.cuerpo.y() + self.cuerpo.boundingRect().height() if self.cuerpo.parrafos() else 0
        return max([texto] + [t.caja.bottom() for t in self.trazos])

    def crecer(self):
        """Siempre hay papel debajo de lo último que escribiste."""
        while True:
            ultima = self.paginas[-1] if self.paginas else None
            abajo = ultima.y() + ultima.alto if ultima else 0
            if ultima and not ultima.foto and not ultima.tira and abajo - 3 * RENGLON >= self.fin():
                break
            self.poner(Pagina(self, abajo, ALTO))
        self.scene().setSceneRect(0, 0, ANCHO, abajo)

    def recordar(self, pagina):
        """Solo las últimas 5 páginas de una tarea guardan su imagen: un PDF de 300 no llena la memoria."""
        self.recientes = [p for p in self.recientes if p is not pagina] + [pagina]
        for vieja in self.recientes[:-5]:
            vieja.hecha = None
        self.recientes = self.recientes[-5:]

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        self.escalar(self.zoom)

    def escalar(self, zoom, punto=None):
        """zoom 1 = la hoja a lo ancho (sin pasar de ANCHO_COMODO). punto: el lugar de la vista que no se mueve."""
        punto = QPointF(punto) if punto is not None else QPointF(self.viewport().width() / 2, 0)
        fijo, self.zoom = self.en_papel(punto), limitar(zoom, 0.5, 4.0)
        z = min(self.viewport().width(), ANCHO_COMODO) / ANCHO * self.zoom
        self.resetTransform()
        self.scale(z, z)
        corre = QPointF(self.mapFromScene(fijo)) - punto
        self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() + round(corre.x()))
        self.verticalScrollBar().setValue(self.verticalScrollBar().value() + round(corre.y()))
        self.poner_cursor()
        self.movida.emit()

    def wheelEvent(self, evento):
        if evento.modifiers() & Qt.ControlModifier:
            self.escalar(self.zoom * 1.0015 ** evento.angleDelta().y(), evento.position())
        else:
            super().wheelEvent(evento)

    def drawBackground(self, pintor, rect):
        """La mesa, alrededor de la hoja: la sombra del papel y nada más."""
        pintor.fillRect(rect, self.fondo_mesa)
        if rect.left() < 0 or rect.right() > ANCHO:
            pintor.setPen(Qt.NoPen)
            for i in range(1, 7):
                pintor.setBrush(QColor(0, 0, 0, 14))
                pintor.drawRect(self.sceneRect().adjusted(-i, 0, i, 0))

    def drawForeground(self, pintor, rect):
        """El lomo, del color de la materia, y la separación entre páginas. Solo en pantalla: el PDF no los lleva."""
        if isinstance(pintor.device(), QPdfWriter):
            return
        pintor.fillRect(QRectF(0, rect.top(), 7, rect.height()), self.color_materia)
        pintor.setPen(QPen(QColor(0, 0, 0, 60), 1, Qt.DashLine))
        for pagina in self.paginas[1:]:
            pintor.drawLine(QPointF(7, pagina.y()), QPointF(ANCHO, pagina.y()))
        if self.lazo or self.elegidos:
            lapiz = QPen(QColor("#2f6fe4"), 1.6 / self.transform().m11(), Qt.CustomDashLine, Qt.RoundCap, Qt.RoundJoin)
            lapiz.setDashPattern([4, 4])
            lapiz.setDashOffset(-time.monotonic() * 14 % 8)
            pintor.setPen(lapiz)
            pintor.setBrush(QColor(47, 111, 228, 18))
            if self.lazo:
                pintor.drawPolygon(QPolygonF(self.lazo))
            else:
                pintor.drawRoundedRect(self.caja_elegida(), 8, 8)

    # ---------- escribir ----------
    def usar(self, modo):
        if modo != self.modo:
            self.elegir([])
        self.modo = modo
        if modo != "escribir":
            self.scene().setFocusItem(None)
        self.poner_cursor()
        self.movida.emit()

    def ajustar(self, tinta=None, grosor=None):
        """Otra tinta u otro grosor para el útil que tienes en la mano. Con algo elegido, lo pinta de esa tinta."""
        if self.elegidos:
            self.cambiar_elegidos(lambda t: t.copia(color=tinta))
        elif self.modo in self.utiles:
            suyo = self.utiles[self.modo]
            suyo[0], suyo[1] = tinta or suyo[0], suyo[1] if grosor is None else grosor
            self.poner_cursor()
        self.movida.emit()

    def poner_cursor(self):
        """La pluma y el marcador enseñan su punta; la goma, hasta dónde borra."""
        if self.modo in self.utiles:
            color, nivel = self.utiles[self.modo]
            mide = {"pluma": 2.6, "marcador": 1, "goma": 2}[self.modo] * GROSORES[self.modo][nivel] * self.transform().m11()
            mide = limitar(mide, 4, 120)
            imagen = QPixmap(round(mide) + 4, round(mide) + 4)
            imagen.fill(Qt.transparent)
            pintor = QPainter(imagen)
            pintor.setRenderHint(QPainter.Antialiasing)
            pintor.setPen(QPen(QColor(60, 60, 70, 170) if self.modo == "goma" else QColor(255, 255, 255, 200), 1.2))
            pintor.setBrush(QColor(255, 255, 255, 90) if self.modo == "goma" else QColor(color))
            pintor.drawEllipse(QRectF(1.5, 1.5, mide, mide))
            pintor.end()
            cursor = QCursor(imagen)
        else:
            cursor = QCursor(Qt.IBeamCursor if self.modo == "escribir" else Qt.CrossCursor)
        self.viewport().setCursor(cursor)
        for letras in [self.titulo, self.cuerpo, *self.cajas]:
            if letras is not None:
                letras.setCursor(cursor)

    def escribiendo(self):
        """El texto donde estás escribiendo; si no estabas en ninguno (o en el título), el cuerpo de la hoja."""
        letras = self.scene().focusItem()
        if not isinstance(letras, Letras) or letras.al_terminar:
            letras = self.cuerpo
            self.enfocar()
        return letras

    def poner_formato(self, cual):
        """Título, lista, pendiente o un estilo donde estás escribiendo."""
        self.escribiendo().poner_formato(cual)

    def insertar(self, texto):
        """Escribe ese texto donde está el cursor (por ejemplo la fecha de hoy)."""
        letras = self.escribiendo()
        cursor = letras.textCursor()
        cursor.insertText(texto)
        letras.setTextCursor(cursor)
        self.seguir_cursor(letras)

    def enfocar(self, letras=None):
        letras = letras or self.cuerpo
        self.setFocus()
        letras.setFocus(Qt.OtherFocusReason)
        cursor = letras.textCursor()
        cursor.movePosition(QTextCursor.End)
        letras.setTextCursor(cursor)
        self.seguir_cursor(letras)

    def seguir_cursor(self, letras):
        """Que siempre se vea el renglón donde escribes."""
        cursor = letras.textCursor()
        linea = cursor.block().layout().lineForTextPosition(cursor.positionInBlock())
        y = letras.y() + letras.document().documentLayout().blockBoundingRect(cursor.block()).y() + (linea.y() if linea.isValid() else 0)
        self.ensureVisible(QRectF(LADO, y, 10, letras.renglon), 0, 24)

    def al_soltar(self, letras):
        """Un texto que se quedó vacío encima de la tarea desaparece."""
        if letras in self.cajas and not letras.parrafos() and not self.cargando:
            self.cajas.remove(letras)
            letras.hide()                                    # se borra de verdad al cambiar de hoja: aquí Qt todavía la está usando

    def tocar_para_escribir(self, p):
        """Clic donde no hay texto: en la tarea empieza uno ahí mismo; en el papel sigue el apunte."""
        if self.apuntes and TIRA <= p.y() < self.apuntes:
            self.enfocar(self.poner_caja(limitar(p.x() - 2, 8, ANCHO - 80), p.y() - 12, []))
        else:
            self.enfocar(self.titulo if p.y() < TIRA else self.cuerpo)

    def keyPressEvent(self, evento):
        escribiendo = self.modo == "escribir" and self.scene().focusItem() is not None       # dibujando, el teclado no escribe
        if evento.modifiers() & Qt.ControlModifier and evento.key() in (Qt.Key_Plus, Qt.Key_Equal, Qt.Key_Minus, Qt.Key_0):
            self.escalar(1.0 if evento.key() == Qt.Key_0 else self.zoom * (1 / 1.2 if evento.key() == Qt.Key_Minus else 1.2))
        elif not escribiendo and evento.matches(QKeySequence.Undo):
            self.deshacer()
        elif not escribiendo and (evento.matches(QKeySequence.Redo) or (evento.modifiers(), evento.key()) == (Qt.ControlModifier, Qt.Key_Y)):
            self.rehacer()
        elif self.elegidos and evento.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            self.cambiar_elegidos(None)
        elif self.elegidos and evento.key() == Qt.Key_Escape:
            self.elegir([])
        elif not escribiendo and (evento.text() or evento.key() == Qt.Key_Escape):
            evento.ignore()                                  # Esc, Ctrl+N y Ctrl+F son de la ventana
        else:
            super().keyPressEvent(evento)

    # ---------- dibujar ----------
    def en_papel(self, punto):
        return self.viewportTransform().inverted()[0].map(QPointF(punto))

    def empezar(self, p, fuerza, goma=False):
        self.terminar()
        self.setFocus()
        self.scene().setFocusItem(None)                      # después: al recibir el foco, Qt se lo devuelve al último texto
        if self.modo == "lazo" and not goma:
            if self.elegidos and self.caja_elegida().contains(p):
                self.agarre = p
            else:
                self.elegir([])
                self.lazo = [p]
            return
        self.borrando = goma or self.modo == "goma"
        self.recordar_tinta()
        if not self.borrando:
            self.trazo = self.poner(Trazo(self.tinta, self.modo == "marcador"))
            self.trazos.append(self.trazo)
        self.antes = None
        self.seguir(p, fuerza)

    def seguir(self, p, fuerza):
        if self.borrando:
            goma = GROSORES["goma"][self.utiles["goma"][1]]
            for trazo in [t for t in self.trazos if t.toca(p, goma)]:
                self.trazos.remove(trazo)
                self.scene().removeItem(trazo)
        elif self.lazo is not None:
            self.lazo.append(p)
            self.viewport().update()
        elif self.agarre is not None:
            for trazo in self.elegidos:
                trazo.setPos(p - self.agarre)
            self.viewport().update()
        elif self.trazo is not None:
            p = QPointF(limitar(p.x(), 0, ANCHO), limitar(p.y(), 0, self.sceneRect().height()))
            ultimo = self.trazo.puntos[-1] if self.trazo.puntos else None
            if self.recta is not None:                       # ya es una línea derecha: ahora la estiras
                self.trazo.terminar([(*figura([self.recta, (p.x(), p.y(), 0)])[k], self.recta[2]) for k in (0, 1)]
                                    if math.dist(self.recta[:2], (p.x(), p.y())) > 24 else None)
                return
            if ultimo is None or math.hypot(p.x() - ultimo[0], p.y() - ultimo[1]) > 0.7:
                nivel = GROSORES[self.modo if self.trazo.marca else "pluma"][self.utiles["marcador" if self.trazo.marca else "pluma"][1]]
                self.trazo.agregar(p.x(), p.y(), nivel if self.trazo.marca else round((1 + limitar(fuerza) * 3.2) * nivel, 1))
            if self.antes is None or math.hypot(p.x() - self.antes.x(), p.y() - self.antes.y()) > 3:
                self.antes = p
                self.quieto.start()

    def enderezar(self):
        """Dejaste la pluma quieta al final de una raya: si parece una figura, sale perfecta."""
        puntos = figura(self.trazo.puntos) if self.trazo is not None and len(self.trazo.puntos) > 1 and self.recta is None else None
        if puntos:
            grosor = round(sum(p[2] for p in self.trazo.puntos) / len(self.trazo.puntos), 1)
            self.trazo.terminar([(x, y, grosor) for x, y in puntos])
            self.recta = self.trazo.puntos[0] if len(puntos) == 2 else None
            if self.recta is None:
                self.terminar()                              # lo demás ya no se estira: lo que sigas moviendo no cuenta

    def terminar(self):
        self.quieto.stop()
        if self.lazo is not None:
            adentro, self.lazo = QPolygonF(self.lazo), None
            self.elegir([t for t in self.trazos if t.caja.intersects(adentro.boundingRect()) and
                         sum(adentro.containsPoint(QPointF(x, y), Qt.OddEvenFill) for x, y, _ in t.puntos) * 2 > len(t.puntos)])
            return
        if self.agarre is not None:
            corre, self.agarre = self.elegidos[0].pos(), None
            if not corre.isNull():
                self.cambiar_elegidos(lambda t: t.copia(corre.x(), corre.y()))
            return
        if self.trazo is None and not self.borrando:
            return
        if self.trazo is not None:
            self.trazo.terminar()
        self.trazo, self.borrando, self.recta = None, False, None
        if self.atras[-1] == self.trazos:                    # la goma no tocó nada
            self.atras.pop()
            return
        self.avisar()
        self.movida.emit()

    def recordar_tinta(self):
        self.atras = [*self.atras[-59:], list(self.trazos)]
        self.adelante = []

    def volver_a(self, tinta):
        """Deja en la hoja solo esos trazos."""
        for trazo in [t for t in self.trazos if t not in tinta]:
            self.scene().removeItem(trazo)
        for trazo in [t for t in tinta if t not in self.trazos]:
            trazo.setPos(0, 0)
            self.scene().addItem(trazo)
        self.trazos = list(tinta)
        self.avisar()
        self.movida.emit()

    def deshacer(self):
        if self.atras and self.trazo is None and not self.borrando:
            self.elegir([])
            self.adelante.append(list(self.trazos))
            self.volver_a(self.atras.pop())

    def rehacer(self):
        if self.adelante and self.trazo is None and not self.borrando:
            self.elegir([])
            self.atras.append(list(self.trazos))
            self.volver_a(self.adelante.pop())

    def que_deshace(self):
        """{"deshacer": función o None, "rehacer": función o None}. Los apuntes donde escribes tienen su propia historia;
        si no estás escribiendo, es la de la tinta."""
        letras = self.scene().focusItem() if self.modo == "escribir" else None
        if isinstance(letras, Letras):
            papel = letras.document()
            return {"deshacer": papel.isUndoAvailable() and papel.undo, "rehacer": papel.isRedoAvailable() and papel.redo}
        return {"deshacer": self.atras and self.deshacer, "rehacer": self.adelante and self.rehacer}

    # ---------- lo que eliges con el lazo ----------
    def elegir(self, trazos):
        self.lazo, self.agarre, self.elegidos = None, None, trazos
        self.hormigas.start() if trazos else self.hormigas.stop()
        self.viewport().update()
        self.movida.emit()

    def caja_elegida(self):
        caja = QRectF()
        for trazo in self.elegidos:
            caja = caja.united(trazo.sceneBoundingRect())
        return caja.adjusted(-8, -8, 8, 8)

    def cambiar_elegidos(self, como):
        """Pone en su lugar una copia cambiada de cada trazo elegido (así se puede deshacer). Sin como, los borra."""
        self.recordar_tinta()
        nuevos = {trazo: como(trazo) for trazo in self.elegidos} if como else {}
        tinta = [nuevos.get(t, t) for t in self.trazos if como or t not in self.elegidos]
        self.volver_a(tinta)
        self.elegir(list(nuevos.values()))

    def viewportEvent(self, evento):
        """El lápiz de una tableta: con su presión, y su goma de atrás borra."""
        if isinstance(evento, QTabletEvent) and self.modo != "escribir":
            p, goma = self.en_papel(evento.position()), evento.pointerType() == QPointingDevice.PointerType.Eraser
            if evento.type() == QEvent.TabletPress:
                self.empezar(p, evento.pressure(), goma)
            elif evento.type() == QEvent.TabletMove and evento.buttons():
                self.seguir(p, evento.pressure())
            elif evento.type() == QEvent.TabletRelease:
                self.terminar()
            evento.accept()                                  # así Qt no lo repite como si fuera el mouse
            return True
        if isinstance(evento, QNativeGestureEvent) and evento.gestureType() == Qt.ZoomNativeGesture:      # pellizcar, en Mac
            self.escalar(self.zoom * (1 + evento.value()), evento.position())
            return True
        return super().viewportEvent(evento)

    def fuerza_del_mouse(self, evento):
        """Despacio aprieta más, rápido menos: la raya queda viva, como de pluma."""
        ahora = evento.position(), evento.timestamp()
        (antes, hace), self.ultimo = self.ultimo, ahora
        rapidez = math.hypot(*(ahora[0] - antes).toTuple()) / max(1, ahora[1] - hace)      # píxeles por milisegundo
        self.fuerza += (limitar(0.72 - 0.22 * rapidez, 0.22, 0.72) - self.fuerza) * 0.25
        return self.fuerza

    def mousePressEvent(self, evento):
        if evento.button() == Qt.MiddleButton:
            self.mano = evento.position()
            self.viewport().setCursor(Qt.ClosedHandCursor)
            return
        if evento.button() != Qt.LeftButton:
            return
        p = self.en_papel(evento.position())
        if self.modo != "escribir":
            self.fuerza, self.ultimo = 0.5, (evento.position(), evento.timestamp())
            self.empezar(p, 0.5)
        elif isinstance(self.itemAt(evento.position().toPoint()), Letras):
            super().mousePressEvent(evento)
        else:
            self.tocar_para_escribir(p)

    def mouseMoveEvent(self, evento):
        if self.mano is not None:
            corre, self.mano = self.mano - evento.position(), evento.position()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() + round(corre.x()))
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() + round(corre.y()))
        elif self.modo == "escribir":
            super().mouseMoveEvent(evento)
        elif evento.buttons() & Qt.LeftButton:
            self.seguir(self.en_papel(evento.position()), self.fuerza_del_mouse(evento))

    def mouseReleaseEvent(self, evento):
        if evento.button() == Qt.MiddleButton:
            self.mano = None
            self.poner_cursor()
        elif self.modo == "escribir":
            super().mouseReleaseEvent(evento)
        elif evento.button() == Qt.LeftButton:
            self.terminar()

    def mouseDoubleClickEvent(self, evento):
        if self.modo == "escribir":
            super().mouseDoubleClickEvent(evento)
        else:
            self.mousePressEvent(evento)                     # dos puntos seguidos, como los de una ü

    # ---------- entregar ----------
    def hacer_pdf(self, ruta):
        """La hoja en PDF: tu tarea con lo que le escribiste encima, y tus apuntes. El papel que sobra no va."""
        self.scene().setFocusItem(None)
        self.elegir([])
        de_verdad = [p for p in self.paginas if not p.tira]
        salen = [p for p in de_verdad if p.foto or p.y() < self.fin()] or de_verdad[:1]
        temporal = ruta.with_suffix(".tmp")
        escritor, pintor = QPdfWriter(str(temporal)), QPainter()
        escritor.setCreator("Brooh")
        escritor.setTitle(" ".join(self.titulo.toPlainText().split()))
        escritor.setResolution(200)
        try:
            for n, pagina in enumerate(salen):
                medida = QPageSize(QSizeF(612, 612 * pagina.alto / ANCHO), QPageSize.Point, "", QPageSize.ExactMatch)
                escritor.setPageLayout(QPageLayout(medida, QPageLayout.Portrait, QMarginsF()))
                if not (escritor.newPage() if n else pintor.begin(escritor)):
                    raise OSError("no se puede escribir ahí")
                pintor.setRenderHint(QPainter.Antialiasing)
                self.scene().render(pintor, QRectF(0, 0, escritor.width(), escritor.height()), pagina.sceneBoundingRect(),
                                    Qt.IgnoreAspectRatio)
            if not pintor.end():
                raise OSError("no se pudo terminar el PDF")
            temporal.replace(ruta)
        finally:
            if pintor.isActive():
                pintor.end()
            temporal.unlink(missing_ok=True)
