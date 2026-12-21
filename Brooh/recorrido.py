"""El recorrido, contado como en un juego retro: Brooh «consigue» cada herramienta, la levanta con sus puñitos
y te la explica en una caja de diálogo que se escribe letra por letra.

Las medidas son de una escena de 300 x 220 que se dibuja agrandada, nítida en cualquier pantalla. Para agregar un objeto: una línea en CAPITULOS (su demo vive en ayuda.py)."""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from dibujos import pintar_icono, pintar_ambiente, pintar_ojos
from ayuda import Demo
from presentador import Presentador
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema

ANCHO, ALTO = 300, 220             # lo que mide la escena
ESCENA, CAJA = QRectF(0, 0, ANCHO, 148), QRectF(0, 154, ANCHO, 66)
DEMO = QRectF(110, 34, 178, 100)
PISO, TAMANO = 130, 0.42           # dónde está el suelo, y el tamaño de Brooh
AL_CENTRO, A_UN_LADO = 150, 54     # Brooh: al conseguir algo, y al explicarlo
LETRAS_SEG, PAUSA = 34, 0.45       # letras por segundo, y cuánto se espera entre un renglón y otro
CELDA, RENGLON = 7, 14             # lo que ocupa cada letra
ORO = QColor("#ffd45e")            # las palabras importantes y el brillo de lo que consigues
# (demo, ícono, lo que consigues, para qué sirve). *Así* se pinta de dorado.
CAPITULOS = [
    ("despertar", "", "¡Hola! Soy *Brooh*.", "Pasa el mouse sobre mí y elige una herramienta."),
    ("islas", "nota", "¡Conseguiste las *Islas*!", "Música, hora y clima, siempre a mi lado."),
    ("pdf", "doc", "¡Conseguiste las *Herramientas PDF*!", "Suelta archivos sobre mí y elige qué hacer."),
    ("celular", "celular", "¡Conseguiste *Del celular*!", "Escanea mi código y manda fotos a tu compu."),
    ("captura", "tijera", "¡Conseguiste la *Captura*!", "Recorta la pantalla y copia o traduce su texto."),
    ("enfoque", "reloj", "¡Conseguiste el *Modo enfoque*!", "Elige los minutos. Yo alejo las distracciones."),
    ("libreta", "libreta", "¡Conseguiste la *Libreta*!", "Escribe apuntes y marca tus tareas."),
    ("ia", "chat", "¡Conseguiste los *Comandos*!", f"Presiona *{ATAJO_COMANDOS}* y pídeme algo."),
    ("ayuda", "?", "¡Conseguiste la *Ayuda*!", "¿Te perdiste? Toca el signo *?* y te enseño."),
]
PREGUNTA = "¿Entendiste todo?"
RESPUESTAS = ("Sí", "Otra vez")


def letras_de(*renglones, caben=int((CAJA.width() - 30) // CELDA)):
    """[(letra, ¿resaltada?, columna, renglón)], cortando por palabras para que quepan en la caja."""
    letras, fila = [], 0
    for renglon in renglones:
        columna, color = 0, False
        for palabra in renglon.split(" "):
            if columna and columna + len(palabra.replace("*", "")) > caben:
                columna, fila = 0, fila + 1
            for letra in palabra:
                if letra == "*":
                    color = not color
                    continue
                letras.append((letra, color, columna, fila))
                columna += 1
            columna += 1
        fila += 1
    return letras


# ---------- la caja de diálogo: la usan el recorrido, el saludo (actor.py) y lo que Brooh dice a diario (ventana_brooh.py) ----------
def fuente_retro():
    fuente = QFont("IBM Plex Mono")
    fuente.setPixelSize(11)
    fuente.setWeight(QFont.Medium)
    fuente.setHintingPreference(QFont.PreferNoHinting)     # letras lisas a cualquier tamaño
    return fuente


def medida_dialogo(letras):
    """Lo que mide la caja justa para ese texto."""
    return QSizeF((max(c for *_, c, _ in letras) + 1) * CELDA + 30, (letras[-1][3] + 1) * RENGLON + 16)


def pintar_marco(p, rect, color):
    """Un marco doble, como los de los cartuchos."""
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(240, 244, 252), 1))
    p.drawRoundedRect(rect.adjusted(1.5, 1.5, -1.5, -1.5), 5, 5)
    p.setPen(QPen(color, 1))
    p.drawRoundedRect(rect.adjusted(3.5, 3.5, -3.5, -3.5), 3, 3)


def pintar_dialogo(p, caja, letras, escritas):
    """La caja con las letras que lleva escritas y, mientras escribe, el cuadrito que va adelante."""
    blanco = QColor(244, 247, 255)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(11, 13, 24, 246))
    p.drawRoundedRect(caja.adjusted(1, 1, -1, -1), 6, 6)
    pintar_marco(p, caja, COLOR_LUZ)
    p.setFont(fuente_retro())
    lugar = lambda columna, fila: caja.topLeft() + QPointF(15 + columna * CELDA, 20 + fila * RENGLON)
    for letra, resaltada, columna, fila in letras[:escritas]:
        p.setPen(ORO if resaltada else blanco)
        p.drawText(lugar(columna, fila), letra)
    if escritas < len(letras):
        p.fillRect(QRectF(lugar(*letras[escritas][2:]) + QPointF(0, -8), QSizeF(CELDA - 1, 9)), blanco)


class Recorrido(QWidget):
    """La escena arriba y la caja de diálogo abajo. Un clic (o Enter) sigue, como en los juegos."""
    terminado = Signal()

    def __init__(self, sonar=lambda nombre: None):
        super().__init__(None, Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Recorrido por Brooh")
        self.setCursor(Qt.PointingHandCursor)
        self.setMouseTracking(True)
        self.sonar = sonar
        pantalla = QGuiApplication.primaryScreen()
        puntos = pantalla.devicePixelRatio()
        self.u = max(2, math.ceil(2 * puntos - 0.25)) / puntos                    # cuánto se agranda: píxeles enteros, para que las líneas salgan limpias
        self.BROOH = TAMANO * self.u
        self.setFixedSize(round(ANCHO * self.u), round(ALTO * self.u))
        self.move(pantalla.availableGeometry().center() - self.rect().center())
        self.fuente = fuente_retro()
        self.demo = Demo("despertar", round(DEMO.width() * self.u), round(DEMO.height() * self.u))
        self.demo.setParent(self)
        self.demo.move(round(DEMO.x() * self.u), round(DEMO.y() * self.u))
        self.demo.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.demo.hide()
        self.cara, self.t, self.x = Presentador(), 0.0, float(AL_CENTRO)
        self.iris, self.saliendo = 0.0, False              # el círculo que abre y cierra la escena
        self.elegida = 0                                   # la respuesta de la pregunta final
        self.antes = time.monotonic()
        self.reloj = QTimer(self)
        self.reloj.setTimerType(Qt.PreciseTimer)
        self.reloj.timeout.connect(self.cuadro)
        self.ir(0)

    # ---------- la historia ----------
    def ir(self, indice):
        """Un capítulo, o la pregunta final después del último."""
        self.indice = int(limitar(indice, 0, len(CAPITULOS)))
        self.escritas, self.espera, self.llevo, self.vuelo = 0, 0.0, 0.0, 0.0      # vuelo: del puñito a su lugar en la mochila
        self.explica = False
        self.demo.hide()
        if self.indice == len(CAPITULOS):
            self.letras, self.primer_renglon, self.elegida = letras_de(PREGUNTA), 0, 0
            self.sonar("tic")
            return
        demo, _, consigues, sirve = CAPITULOS[self.indice]
        self.letras, self.primer_renglon = letras_de(consigues, sirve), len(letras_de(consigues))
        self.demo.cambiar(demo)
        if self.indice and self.isVisible():
            self.sonar("objeto")

    def preguntando(self):
        return self.indice == len(CAPITULOS)

    def seguir(self):
        if self.saliendo:
            return
        if self.escritas < len(self.letras):               # primero termina de escribirse
            self.escritas = len(self.letras)
            self.explicar()
        elif not self.preguntando():
            self.ir(self.indice + 1)
        elif self.elegida == 0:
            self.sonar("hola")
            self.cerrar()
        else:
            self.sonar("clic")
            self.ir(0)

    def explicar(self):
        """Guarda lo que consiguió y pasa a enseñarte cómo se usa."""
        if not self.explica and not self.preguntando():
            self.explica = True
            self.demo.cambiar(self.demo.tipo)

    # ---------- entra y sale de escena (actor.py lo trae y lo lleva) ----------
    def lugar_brooh(self):
        return QPointF(self.pos()) + QPointF(self.x, PISO - 26) * self.u

    def recibir(self, cara):
        self.cara = cara
        self.antes = time.monotonic()
        self.reloj.start(16)
        self.show()
        self.raise_()
        self.activateWindow()

    def cerrar(self):
        self.saliendo = True
        self.demo.hide()

    def closeEvent(self, evento):
        super().closeEvent(evento)
        if self.reloj.isActive():
            self.reloj.stop()
            self.terminado.emit()

    # ---------- cada cuadro ----------
    def cuadro(self):
        ahora = time.monotonic()
        dt, self.antes = min(0.035, ahora - self.antes), ahora
        self.t += dt
        self.iris = limitar(self.iris + (-dt / 0.3 if self.saliendo else dt / 0.45))
        if self.saliendo and self.iris == 0:
            self.close()
            return
        if self.iris == 1:
            self.escribir(dt)
        self.llevo += dt
        self.vuelo = limitar(self.vuelo + (dt / 0.4 if self.explica else 0))
        self.x += ((A_UN_LADO if self.explica else AL_CENTRO) - self.x) * min(1, 9 * dt)
        hablando = self.escritas < len(self.letras)
        if self.preguntando():
            self.cara.poner("quieto", feliz=self.elegida == 0)
        elif self.explica:
            self.cara.poner("señala", mirar=(13, -3))
        elif self.indice:
            self.cara.poner("levanta", feliz=self.llevo > 0.35, mirar=(0, -9))
        else:
            self.cara.poner("saluda", feliz=self.llevo > 0.6, giro=-3)
        if hablando and self.explica:                      # cabecea mientras habla
            self.cara.metas["giro"] = 2.5 * math.sin(self.t * 9)
        self.cara.vivir(dt)
        self.demo.setVisible(self.explica and self.x < A_UN_LADO + 8 and not self.saliendo)
        self.update()

    def escribir(self, dt):
        if self.escritas >= len(self.letras):
            return
        self.espera += dt
        if self.escritas == self.primer_renglon and self.primer_renglon and not self.explica:       # entre lo que consigue y la explicación
            if self.espera < PAUSA + 0.55:
                return
            self.espera = 0.0
            self.explicar()
        nuevas = int(self.espera * LETRAS_SEG)
        if nuevas:
            self.espera -= nuevas / LETRAS_SEG
            tope = self.primer_renglon if not self.explica and self.primer_renglon else len(self.letras)
            self.escritas = min(tope, self.escritas + nuevas)
            if self.escritas % 2:
                self.sonar("letra")

    # ---------- mouse y teclado ----------
    def zona_saltar(self):
        return QRectF(ANCHO - 54, 6, 48, 16)

    def zona_respuesta(self, i):
        return QRectF(CAJA.left() + 22 + i * 60, CAJA.top() + 34, 50 + 30 * i, 16)

    def mouseMoveEvent(self, evento):
        punto = evento.position() / self.u
        if self.preguntando():
            for i in range(len(RESPUESTAS)):
                if self.zona_respuesta(i).contains(punto):
                    self.elegida = i

    def mousePressEvent(self, evento):
        punto = evento.position() / self.u
        if self.zona_saltar().contains(punto):
            self.cerrar()
        elif self.preguntando() and self.escritas == len(self.letras):
            for i in range(len(RESPUESTAS)):
                if self.zona_respuesta(i).contains(punto):
                    self.elegida = i
                    self.seguir()
                    return
        else:
            self.seguir()

    def keyPressEvent(self, evento):
        tecla = evento.key()
        if tecla == Qt.Key_Escape:
            self.cerrar()
        elif tecla in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.seguir()
        elif self.preguntando() and tecla in (Qt.Key_Left, Qt.Key_Right):
            self.elegida = 1 - self.elegida
            self.sonar("tic")
        elif tecla == Qt.Key_Right:
            self.seguir()
        elif tecla == Qt.Key_Left:
            self.ir(self.indice - 1)

    # ---------- dibujo ----------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        p.scale(self.u, self.u)
        if self.iris < 1:                                  # el círculo se abre desde Brooh
            circulo = QPainterPath()
            radio = 260 * self.iris ** 1.5
            circulo.addEllipse(QPointF(self.x, PISO - 26), radio, radio)
            p.setClipPath(circulo)
        self.pintar_escena(p)
        self.pintar_caja(p)
        if self.iris < 1:                                  # la escena se abre y se cierra, pero él no desaparece
            p.setClipping(False)
            self.pintar_brooh(p)
        p.end()

    def texto(self, p, x, y, texto, color):
        p.setFont(self.fuente)
        p.setPen(color)
        for i, letra in enumerate(texto):
            p.drawText(QPointF(x + i * CELDA, y), letra)

    def pintar_escena(self, p):
        arriba, abajo = datos_variante()["cuerpo"]
        lugar = ESCENA.adjusted(1, 1, -1, -1)
        forma = QPainterPath()
        forma.addRoundedRect(lugar, 6, 6)
        p.save()
        p.setClipPath(forma, Qt.IntersectClip)
        fondo = QLinearGradient(lugar.topLeft(), lugar.bottomLeft())
        fondo.setColorAt(0, QColor(*arriba[:3]))
        fondo.setColorAt(1, QColor(*abajo[:3]))
        p.fillRect(lugar, fondo)
        pintar_ambiente(p, lugar, self.t)                  # el lugar donde vive tu apariencia
        foco = QRadialGradient(QPointF(self.x, PISO - 30), 80)                   # una luz sobre él: no se pierde en lo oscuro
        foco.setColorAt(0, QColor(255, 255, 255, 80))
        foco.setColorAt(1, QColor(255, 255, 255, 0))
        p.fillRect(lugar, foco)
        self.pintar_piso(p, QColor(*arriba[:3]))
        p.restore()
        pintar_marco(p, ESCENA, COLOR_LUZ)
        self.pintar_mochila(p)
        self.texto(p, self.zona_saltar().left() + 4, 18, "Saltar", QColor(255, 255, 255, 150))
        if self.demo.isVisible():
            p.setBrush(QColor(10, 12, 18))
            p.setPen(QPen(QColor(240, 244, 252), 1))
            p.drawRoundedRect(DEMO.adjusted(-2.5, -2.5, 2.5, 2.5), 4, 4)
        p.setPen(Qt.NoPen)                                 # su sombra
        p.setBrush(QColor(0, 0, 0, 110))
        p.drawEllipse(QPointF(self.x, PISO + 4), 27, 3.5)
        capitulo = CAPITULOS[self.indice] if not self.preguntando() else None
        con_objeto = capitulo and capitulo[1] and self.vuelo < 1
        en_mano = QPointF(self.x, PISO - 70 + math.sin(self.t * 3))
        sale = suave(self.llevo / 0.35)
        if con_objeto and not self.vuelo:
            self.pintar_rayos(p, en_mano, sale)
        self.pintar_brooh(p)
        if con_objeto:
            k = suave(self.vuelo)
            donde = en_mano + (self.hueco(self.indice).center() - en_mano) * k
            self.pintar_objeto(p, capitulo[1], donde, mezclar(22 * sale, 12, k))

    def pintar_brooh(self, p):
        p.save()
        p.translate(self.x, PISO - 26)
        p.scale(TAMANO, TAMANO)
        self.cara.pintar(p)
        p.restore()

    def pintar_piso(self, p, color):
        """Losetas en dos tonos que se abren hacia ti."""
        p.setPen(Qt.NoPen)
        p.fillRect(QRectF(0, PISO - 9, ANCHO, ALTO), color.lighter(118))
        p.setBrush(color.lighter(150))
        filas = (PISO - 9, PISO - 4, PISO + 4, PISO + 18)
        ancho = lambda y: 14 + (y - PISO + 9) * 0.6        # lo que mide una loseta a esa altura
        for f, (y, abajo) in enumerate(zip(filas, filas[1:])):
            for i in range(-12 + f % 2, 12, 2):
                p.drawPolygon(QPolygonF([QPointF(AL_CENTRO + n * ancho(alto), alto)
                                         for n, alto in ((i, y), (i + 1, y), (i + 1, abajo), (i, abajo))]))
        p.fillRect(QRectF(0, PISO - 9, ANCHO, 0.5), QColor(255, 255, 255, 70))

    def hueco(self, i):
        return QRectF(13 + i * 18, 8, 16, 16)

    def pintar_mochila(self, p):
        """Lo que llevas conseguido: hace de barra de avance."""
        for i, (_, icono, _, _) in enumerate(CAPITULOS):
            caja, mio = self.hueco(i), i < self.indice or i == self.indice and (self.vuelo == 1 or not icono)
            p.setPen(QPen(COLOR_LUZ if i == self.indice else QColor(255, 255, 255, 150 if mio else 60), 1))
            p.setBrush(QColor(0, 0, 0, 130))
            p.drawRoundedRect(caja.adjusted(0.5, 0.5, -0.5, -0.5), 2, 2)
            if mio:
                self.pintar_objeto(p, icono, caja.center(), 12, fondo=False)

    def pintar_objeto(self, p, icono, centro, tamano, fondo=True):
        if tamano < 3:
            return
        if fondo:
            caja = QRectF(centro.x() - tamano / 2, centro.y() - tamano / 2, tamano, tamano)
            p.setPen(QPen(ORO, 1))
            p.setBrush(QColor(38, 34, 52))
            p.drawRoundedRect(caja, 4, 4)
            tamano *= 0.72
        if not icono:                                      # el primero es él mismo
            pintar_ojos(p, centro, 2.6, 6)
        elif icono == "?":
            self.texto(p, centro.x() - 3, centro.y() + 4, "?", QColor(255, 255, 255))
        else:
            p.save()
            p.translate(centro)
            p.scale(tamano / 26, tamano / 26)
            pintar_icono(p, icono, QPointF(0, 0), 1.25, QColor(255, 255, 255))
            p.restore()

    def pintar_rayos(self, p, centro, k):
        """La luz que gira detrás de lo que acaba de conseguir."""
        p.save()
        p.translate(centro)
        p.setPen(Qt.NoPen)
        for i in range(10):
            giro, largo = self.t * 0.7 + i * math.tau / 10, (34 + 5 * (i % 2)) * k
            rayo = QPolygonF([QPointF(0, 0)] + [QPointF(math.cos(giro + d) * largo, math.sin(giro + d) * largo) for d in (-0.13, 0.13)])
            p.setBrush(con_transparencia(ORO, 170 if i % 2 else 100))
            p.drawPolygon(rayo)
        p.setBrush(QColor(255, 255, 255))
        for i in range(6):                                 # chispitas
            fase = (self.t * 0.8 + i / 6) % 1
            giro, lado = i * 2.4, 2 * math.sin(math.pi * fase)
            p.drawRect(QRectF(math.cos(giro) * 36 * fase - lado / 2, math.sin(giro) * 26 * fase - lado / 2, lado, lado))
        p.restore()

    def pintar_caja(self, p):
        pintar_dialogo(p, CAJA, self.letras, self.escritas)
        blanco = QColor(244, 247, 255)
        if self.escritas < len(self.letras):
            return
        p.setPen(Qt.NoPen)
        p.setBrush(blanco)
        if not self.preguntando():                         # la flechita: puedes seguir
            x, y = CAJA.right() - 16, CAJA.bottom() - 14 + (int(self.t * 3) % 2)
            p.drawPolygon(QPolygonF([QPointF(x - 4, y), QPointF(x + 4, y), QPointF(x, y + 5)]))
            return
        for i, respuesta in enumerate(RESPUESTAS):
            zona, esta = self.zona_respuesta(i), i == self.elegida
            if esta:
                x, y = zona.left() - 6 + (int(self.t * 3) % 2), zona.center().y()
                p.setPen(Qt.NoPen)
                p.setBrush(ORO)
                p.drawPolygon(QPolygonF([QPointF(x, y - 4), QPointF(x + 5, y), QPointF(x, y + 4)]))
            self.texto(p, zona.left() + 4, zona.center().y() + 4, respuesta, blanco if esta else QColor(255, 255, 255, 140))
