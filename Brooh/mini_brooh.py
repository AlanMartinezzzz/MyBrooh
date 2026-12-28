"""El mini Brooh que vive en las ventanillas: pasea por todo el borde, se cuelga de un hilo de luz,
lo puedes agarrar con el mouse, y siempre vuelve a su lugar.

Es una ventana transparente que acompaña a otra (la «anfitriona»): así ninguna ventanilla tiene que saber
que él existe. Lo transparente deja pasar los clics; solo el mini se puede tocar (en Mac hay que pedirlo: ver convivir).
Si lo jalas más lejos que su ventana, lo dibuja el Lienzo, que mide toda la pantalla."""
from comun import *
from utilidades import *
from dibujos import curva_parpadeo
from bienvenida import colores_de_estilo
from personajes import pintar_mini, personaje_elegido, piel_de, transparente, ANCHO, CUADRITO, METAL, PISO, ROJO
from sistema import dejar_pasar_clics, encima_de_su_ventana, siempre_visible_en_mac
from shiboken6 import isValid

MARGEN = 120                         # espacio alrededor de la anfitriona para colgarse y moverse
RADIO = 22                           # las esquinas de las ventanillas
CASA = 0.74                          # su lugar: casi al final del borde de arriba
PASO_SEG = 62                        # px por segundo al caminar (cada personaje tiene su ritmo: ritmo())
SE_CUELGAN = ("brooh", "arana", "mochi")     # los demás no usan hilo: viajan por el aire a su manera
RAPIDO = 2000                        # lo más rápido que regresa por su hilo, en px por segundo
GESTOS = {"salta": 0.6, "gira": 0.85, "mira": 1.8, "saluda": 1.1, "duerme": 5.0}      # lo que hace parado, y cuántos segundos
VIAJE_SEG = {"arana": 75, "fantasma": 90, "ninja": 420, "robot": 130}    # px por segundo en su habilidad
TOCABLE = 25                         # hasta dónde se deja agarrar, en px desde su centro
MS_CUADRO, MS_FLUIDO = 33, 12        # quieto gasta poco; en el aire o en tu mano va a todo


class Lienzo(QWidget):
    """Toda la pantalla, transparente y sin tocar los clics: aquí se dibuja el mini cuando se sale de su ventana."""

    def __init__(self, mini):
        super().__init__(mini, Qt.Tool | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint
                         | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        siempre_visible_en_mac(self)
        self.mini = mini
        self.setGeometry(mini.pantalla())
        self.show()

    def paintEvent(self, evento):
        p = QPainter(self)
        p.translate(self.mini.pos_ventana() - self.geometry().topLeft())
        self.mini.pintar(p)
        p.end()


class MiniBrooh(QWidget):
    fila = []                                    # los que tienen su ventana abierta, en orden: solo se ve el primero

    def __init__(self, anfitriona, brooh):
        super().__init__(anfitriona, Qt.Tool | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        siempre_visible_en_mac(self)
        self.setCursor(Qt.OpenHandCursor)
        self.anfitriona, self.brooh, self.config = anfitriona, brooh, brooh.config
        self.lado = 1                            # hacia dónde camina: 1 = en el sentido del reloj
        self.estado = "casa"                     # casa · camina · pausa · cuelga · viaja · agarrado
        self.lugar = None                        # px recorridos por el borde (None = todavía no se acomoda)
        self.meta = 0.0
        self.espera = 2.5                        # segundos para la siguiente idea
        self.pos, self.giro = QPointF(), 0.0     # dónde se ve (camina suave hacia donde toca)
        self.vel = QPointF()
        self.hilo = self.hilo_meta = 0.0         # largo del hilo cuando cuelga, y hasta dónde va a bajar
        self.viaje, self.k_viaje, self.destino = "", 0.0, 0.0      # quién viaja, cuánto lleva (0 a 1) y a qué lugar del borde
        self.salida = self.amarre = QPointF()    # de dónde sale y dónde amarró su seda
        self.agarre = QPointF()
        self.gesto, self.k_gesto = "", 0.0       # lo que hace mientras está parado (0 a 1)
        self.voltea = 0.0                        # hacia dónde da la cara: -1 izquierda · 1 derecha
        self.aplasta = self.vel_aplasta = 0.0    # se achata al caer y rebota
        self.polvo = []                          # nubecitas al aterrizar: [lugar, velocidad, vida de 1 a 0]
        self.t = self.fase = 0.0
        self.parpadeo, self.sig_parpadeo = 0.0, 2.0
        self.feliz = 0.0
        self.mirar = QPointF()
        self.antes = time.monotonic()
        self.sucio = QRect()
        self.lienzo, self.k_lienzo = None, 0     # k_lienzo: 0 a 3 cuadros. En medio dibujan los dos, para que no parpadee
        self.reloj = QTimer(self)
        self.reloj.setTimerType(Qt.PreciseTimer)
        self.reloj.timeout.connect(self.cuadro)
        anfitriona.installEventFilter(self)
        self.revisar()

    # ---------- acompañar a la anfitriona ----------
    def eventFilter(self, objeto, evento):
        if not isValid(self.anfitriona):              # la están borrando: ya no hay a quién acompañar
            return False
        if evento.type() in (QEvent.Move, QEvent.Resize, QEvent.Show, QEvent.Hide, QEvent.WindowStateChange):
            self.revisar()
        return False

    def caja(self):
        """La tarjeta de la anfitriona (sin su sombra), en coordenadas de esta ventana."""
        a = self.anfitriona
        if hasattr(a, "tarjeta"):
            rect = QRectF(getattr(a, "tarjeta_real", a.tarjeta)())
        else:
            m = a.margen()
            rect = QRectF(a.rect()).adjusted(m, m, -m, -m)
        return rect.translated(MARGEN, MARGEN)

    def puede_estar(self):
        """Maximizada no: ahí no hay borde libre y taparía los botones."""
        a = self.anfitriona
        return (self.config.get("mini_brooh", True) and a.isVisible() and not a.isMinimized()
                and not a.isMaximized() and not getattr(a, "maximizada", False) and not getattr(a, "cerrando", False))

    def revisar(self):
        """¿A quién le toca verse? Solo a uno: al de la primera ventana que abriste. Si esa se cierra, sigue la otra.
        Brooh es uno solo: viaja de su casa a esa ventanilla, y de regreso cuando no queda ninguna (actor.py)."""
        fila = MiniBrooh.fila = [m for m in MiniBrooh.fila if isValid(m) and isValid(m.anfitriona) and m.puede_estar()]
        if self not in fila and self.puede_estar():
            fila.append(self)
        if self not in fila[:1]:
            self.reloj.stop()
            self.soltar()
        if fila:
            fila[0].acomodar()
        else:
            self.brooh.actor.ir_con(None)

    def acomodar(self):
        self.setGeometry(self.anfitriona.geometry().adjusted(-MARGEN, -MARGEN, MARGEN, MARGEN))
        if self.lienzo:
            self.lienzo.update()
        if not self.reloj.isActive():
            self.reloj.start(MS_CUADRO)
        if not self.isVisible():
            self.brooh.actor.ir_con(self)

    def su_casa(self):
        """El punto de la pantalla donde se para al llegar."""
        camino, casa = self.camino()
        return QPointF(self.geometry().topLeft()) + self.en_camino(camino, casa)[0] - QPointF(0, PISO * self.tamano())

    def llegar_de_viaje(self):
        if self not in MiniBrooh.fila[:1] or not self.puede_estar():
            return
        self.lugar, self.estado, self.espera, self.feliz = None, "casa", 2.5, 1.0
        self.antes = time.monotonic()
        self.paso(0.0)
        self.aterrizar()
        self.show()
        self.convivir()
        self.brooh.subir_cuadro()                # Windows sube la ventanilla con él, y tapaba la pregunta abierta

    def soltar(self):
        """Se va de esta ventanilla: el actor sigue desde donde estaba."""
        if self.isVisible():
            self.brooh.actor.pos = QPointF(self.geometry().topLeft()) + self.pos
            self.brooh.actor.tam = self.tamano()
            self.hide()
            self.quitar_lienzo()

    # ---------- el lienzo: cuando se sale de su ventana ----------
    def pantalla(self):
        return (self.anfitriona.screen() or QGuiApplication.primaryScreen()).availableGeometry()

    def pos_ventana(self):
        return self.geometry().topLeft()

    def dentro(self, punto):
        """Ese punto, sin salirse de la pantalla."""
        orilla = ANCHO * self.tamano()
        libre = QRectF(self.pantalla().translated(-self.pos_ventana())).adjusted(orilla, orilla, -orilla, -orilla)
        return QPointF(limitar(punto.x(), libre.left(), libre.right()), limitar(punto.y(), libre.top(), libre.bottom()))

    def quitar_lienzo(self):
        if self.lienzo:
            self.lienzo.hide()
            self.lienzo.deleteLater()
        self.lienzo, self.k_lienzo = None, 0

    def repintar(self):
        """Solo se repinta el pedacito donde está, aquí o en el lienzo."""
        zona = self.zona_dibujo()
        sucio, self.sucio = zona.united(self.sucio), zona
        if self.estado == "agarrado" or not self.rect().contains(zona):
            self.k_lienzo = min(3, self.k_lienzo + 1)
            self.lienzo = self.lienzo or Lienzo(self)
        elif self.k_lienzo:
            self.k_lienzo -= 1
            if not self.k_lienzo:
                self.quitar_lienzo()
        self.update(sucio)
        if self.lienzo:
            self.lienzo.update(sucio.translated(self.pos_ventana() - self.lienzo.geometry().topLeft()))

    # ---------- el camino: el borde de la ventanilla, en el sentido del reloj ----------
    def camino(self):
        rect = self.caja()
        pantalla = self.anfitriona.screen()
        if pantalla is not None:                  # pegada a la orilla del monitor: camina un poco más adentro
            alto = 34 * self.tamano()
            libre = QRectF(pantalla.availableGeometry()).adjusted(alto, alto, -alto, -alto)
            rect = rect.intersected(libre.translated(-self.x(), -self.y())) or rect
        r = RADIO
        c = QPainterPath(QPointF(rect.left() + r, rect.top()))
        c.lineTo(rect.right() - r, rect.top())
        c.arcTo(QRectF(rect.right() - 2 * r, rect.top(), 2 * r, 2 * r), 90, -90)
        c.lineTo(rect.right(), rect.bottom() - r)
        c.arcTo(QRectF(rect.right() - 2 * r, rect.bottom() - 2 * r, 2 * r, 2 * r), 0, -90)
        c.lineTo(rect.left() + r, rect.bottom())
        c.arcTo(QRectF(rect.left(), rect.bottom() - 2 * r, 2 * r, 2 * r), 270, -90)
        c.lineTo(rect.left(), rect.top() + r)
        c.arcTo(QRectF(rect.left(), rect.top(), 2 * r, 2 * r), 180, -90)
        return c, (rect.width() - 2 * r) * CASA

    def en_camino(self, camino, lugar):
        """(punto del borde, giro en grados para que sus pies toquen el borde)."""
        parte = camino.percentAtLength(lugar % camino.length())
        return camino.pointAtPercent(parte), -camino.angleAtPercent(parte)

    # ---------- qué hace en cada momento ----------
    def cuadro(self):
        if not self.puede_estar():
            self.revisar()
            return
        ahora = time.monotonic()
        dt, self.antes = min(0.05, ahora - self.antes), ahora
        if not self.isVisible():
            self.brooh.actor.ir_con(self)             # por si estaba ocupado saludando cuando se abrió la ventanilla
            return
        self.paso(dt)
        self.convivir()
        self.repintar()
        ms = MS_CUADRO if self.estado in ("casa", "pausa") and not self.k_lienzo else MS_FLUIDO
        if self.reloj.interval() != ms:
            self.reloj.setInterval(ms)

    def paso(self, dt):
        self.t += dt
        self.feliz = max(0.0, self.feliz - dt)
        self.parpadeo = max(0.0, self.parpadeo - dt)
        if self.t > self.sig_parpadeo:
            self.parpadeo, self.sig_parpadeo = 0.28, self.t + random.uniform(2.2, 5.5)
        camino, casa = self.camino()
        largo = camino.length()
        nuevo = self.lugar is None
        if nuevo:
            self.lugar = casa
        self.animar(dt)
        if self.estado in ("casa", "pausa"):
            if not (self.estado == "casa" and self.pose_baile()):      # bailando no se va a pasear
                self.espera -= dt
            if self.estado == "casa":
                self.lugar = casa                      # si cambias el tamaño de la ventanilla, su lugar se mueve con ella
            if self.espera <= 0:
                self.decidir(casa, largo)
        elif self.estado == "camina":
            if self.brooh.baile():                     # empezó la música: deja el paseo y va directo a su lugar
                self.meta = self.lugar + (casa - self.lugar + largo / 2) % largo - largo / 2
            falta = self.meta - self.lugar
            avance = min(abs(falta), self.ritmo() * dt)
            self.lugar += math.copysign(avance, falta)
            self.lado = 1 if falta >= 0 else -1
            self.fase += avance * 0.42
            if abs(falta) - avance < 0.5:
                self.llegar(casa, largo)
        borde, angulo = self.en_camino(camino, self.lugar)
        if self.estado == "agarrado":
            meta_giro = limitar(self.vel.x() * 0.05, -35, 35)
            self.vel *= max(0.0, 1 - 6 * dt)
        elif self.estado == "cuelga":
            self.espera -= dt
            if self.espera <= 0:
                self.hilo -= 85 * dt                   # sube por su hilo
                self.fase += 85 * dt * 0.2
            elif self.hilo < self.hilo_meta:
                self.hilo = min(self.hilo_meta, self.hilo + 55 * dt)          # la araña suelta su seda poco a poco
            equilibrio = borde + QPointF(0, max(0.0, self.hilo))
            tira = equilibrio - self.pos
            freno = 2.4 if math.hypot(tira.x(), tira.y()) < MARGEN else 7         # de lejos vuelve rápido, sin pasarse de largo
            self.vel += (tira * 42 - self.vel * freno) * dt                       # péndulo con resorte
            self.vel *= min(1.0, RAPIDO / max(1.0, math.hypot(self.vel.x(), self.vel.y())))       # que se alcance a ver
            self.pos = self.dentro(self.pos + self.vel * dt)
            meta_giro = 180 - limitar((self.pos.x() - borde.x()) * 0.5, -40, 40)  # cuelga de cabeza, de sus patitas
            if self.hilo <= 0:                         # llegó al borde: se para y regresa a su lugar
                self.vel_aplasta = 3.0
                self.ir_a(casa, largo)
        elif self.estado == "viaja":
            meta_giro = self.viajar_un_paso(camino, dt)
            if self.k_viaje >= 1:
                self.lugar = self.destino
                self.llegar(casa, largo)
                self.aterrizar()
        else:
            rad = math.radians(angulo)
            centro = borde + QPointF(math.sin(rad), -math.cos(rad)) * PISO * self.tamano()
            self.pos = centro if nuevo else self.pos + (centro - self.pos) * min(1.0, 14 * dt)
            meta_giro = angulo
        if nuevo:
            self.giro = meta_giro
        self.giro += ((meta_giro - self.giro + 180) % 360 - 180) * min(1.0, 10 * dt)   # por el lado más corto
        self.mirar_mouse(dt)

    def pose_baile(self):
        """Si suena música y está en su casa, baila según el estilo de la canción (Brooh.baile()). Cada paso cae en el
        bombo: b vale 1 en el golpe y se apaga; n cuenta los bombos para alternar de lado.
        tranquila: se mece · urbana: dobla las rodillas en cada golpe · pop: saltitos de lado a lado ·
        electronica: rebota rápido y cada 8 golpes da una vuelta."""
        estilo = self.brooh.baile() if self.estado == "casa" else None
        if not estilo:
            return None
        b, n = self.brooh.bombo, self.brooh.bombos_vistos
        lado = 1 if n % 2 else -1
        salto = math.sin(math.pi * (1 - b)) if b > 0.03 else 0.0          # sube y baja mientras el golpe se apaga
        if estilo == "urbana":
            return {"sube": 0.0, "aplasta": 0.22 * b, "voltea": 0.6 * lado, "vuelta": 0.0}
        if estilo == "pop":
            return {"sube": 8 * salto, "aplasta": 0.15 * b * b, "voltea": 0.7 * lado, "vuelta": 0.0}
        if estilo == "electronica":
            return {"sube": 4 * salto, "aplasta": 0.14 * b, "voltea": 0.3 * lado,
                    "vuelta": suave(1 - b) if n % 8 == 0 and b > 0.03 else 0.0}
        return {"sube": 1.5 * abs(math.sin(self.t * 2.2)), "aplasta": 0.08 * math.sin(self.t * 4.4),
                "voltea": 0.85 * math.sin(self.t * 2.2), "vuelta": 0.0}

    def tamano(self):
        return TAMANOS_MINI.get(self.config.get("mini_tamano"), TAMANOS_MINI["normal"])

    def animar(self, dt):
        """Lo que le da vida: gestos, voltear la cara, rebotar como gelatina y las nubecitas."""
        if self.estado not in ("casa", "pausa"):
            self.gesto = ""
        elif self.gesto:
            antes, self.k_gesto = self.k_gesto, self.k_gesto + dt / GESTOS[self.gesto]
            if self.gesto == "salta" and antes < 0.85 <= self.k_gesto:
                self.vel_aplasta = 4.0
            if self.k_gesto >= 1:
                self.gesto = ""
        elif random.random() < 0.45 * dt and not self.pose_baile():
            opciones = [g for g in GESTOS if GESTOS[g] < self.espera]       # solo lo que alcanza a terminar
            if opciones:
                self.gesto, self.k_gesto = random.choice(opciones), 0.0
        if self.estado == "camina":
            meta = 0.9 * self.lado
        elif self.estado == "viaja":                   # lado está en la pantalla; si va de cabeza, es al revés
            meta = 0.9 * self.lado * (1 if math.cos(math.radians(self.giro)) >= 0 else -1)
        elif self.gesto == "mira":
            meta = math.sin(self.k_gesto * 2 * math.pi)
        elif self.pose_baile():
            meta = self.pose_baile()["voltea"]
        else:
            meta = limitar(self.mirar.x() * 0.28, -0.7, 0.7)
        self.voltea += (meta - self.voltea) * min(1.0, 9 * dt)
        self.vel_aplasta += (-self.aplasta * 260 - self.vel_aplasta * 11) * dt
        self.aplasta = limitar(self.aplasta + self.vel_aplasta * dt, -0.25, 0.35)
        for nube in self.polvo:
            nube[0], nube[2] = nube[0] + nube[1] * dt, nube[2] - dt * 1.8
        self.polvo = [nube for nube in self.polvo if nube[2] > 0]

    def aterrizar(self):
        self.vel_aplasta = 5.0
        borde, angulo = self.en_camino(self.camino()[0], self.lugar)
        rad = math.radians(angulo)
        for i in range(8):
            x, y = (i - 3.5) * 16, -random.uniform(6, 26)                 # a los lados y un poco hacia arriba del borde
            self.polvo.append([QPointF(borde), QPointF(x * math.cos(rad) - y * math.sin(rad), x * math.sin(rad) + y * math.cos(rad)),
                               random.uniform(0.6, 1.0)])

    def personaje(self):
        return personaje_elegido(self.config)

    def ritmo(self):
        """Qué tan rápido va en este momento, en px por segundo: así trepa cada quien."""
        quien = self.personaje()
        if quien == "pixel":                           # a saltitos, como en un juego viejo
            return 186 if self.t % 0.21 < 0.07 else 0.0
        if quien == "mochi":                           # como oruga: se encoge, se estira y avanza
            return 10 + 95 * abs(math.sin(self.fase * 0.8))
        return {"ninja": 130, "fantasma": 46}.get(quien, PASO_SEG)

    def llegar(self, casa, largo):
        en_casa = abs((self.lugar - casa + largo / 2) % largo - largo / 2) < 2
        self.estado = "casa" if en_casa else "pausa"
        self.espera = random.uniform(5, 12) if en_casa else random.uniform(0.8, 2)

    def habilidad(self, largo):
        """Lo que solo ese personaje sabe hacer."""
        quien = self.personaje()
        if quien in SE_CUELGAN and (quien != "arana" or random.random() < 0.5):       # la araña sabe las dos cosas
            self.colgarse(random.uniform(45, 85), random.uniform(2, 4))
        else:
            self.viajar(self.lugar + largo * random.uniform(0.25, 0.75))

    def viajar(self, destino, tope=5):
        self.tope_viaje = tope                         # lo más que puede tardar, en segundos
        self.estado, self.viaje, self.k_viaje, self.destino = "viaja", self.personaje(), 0.0, destino
        self.salida, self.amarre = QPointF(self.pos), self.en_camino(self.camino()[0], self.lugar)[0]

    def viajar_un_paso(self, camino, dt):
        """Avanza por el aire hasta su destino. Devuelve hacia dónde debe girar."""
        fin, angulo = self.en_camino(camino, self.destino)
        rad = math.radians(angulo)
        llegada = fin + QPointF(math.sin(rad), -math.cos(rad)) * PISO * self.tamano()
        d = llegada - self.salida
        distancia = math.hypot(d.x(), d.y())
        dura = 0.9 if self.viaje == "pixel" else limitar(distancia / VIAJE_SEG.get(self.viaje, 90), 0.6, self.tope_viaje)
        self.k_viaje = k = min(1.0, self.k_viaje + dt / dura)
        self.lado = 1 if d.x() >= 0 else -1
        suave_k = k * k * (3 - 2 * k)                  # arranca y frena despacio
        giro = limitar(d.x() * 0.08, -22, 22) * math.sin(math.pi * k)                  # se inclina hacia donde va
        if self.viaje == "pixel":                      # desaparece aquí, aparece allá
            if k < 0.5:
                return self.giro
            self.pos, self.giro = llegada, angulo
            return angulo
        if self.viaje == "arana":                      # camina de cabeza por la seda que lanzó
            seda = fin - self.amarre
            inclina = math.degrees(math.atan2(seda.y(), seda.x()))
            inclina = inclina - 180 if inclina > 90 else inclina + 180 if inclina <= -90 else inclina
            rad = math.radians(inclina)
            meta = self.amarre + seda * limitar((k - 0.15) / 0.85) + QPointF(-math.sin(rad), math.cos(rad)) * 14 * self.tamano()
            self.pos += (meta - self.pos) * min(1.0, 12 * dt)
            self.fase += 75 * dt * 0.42
            return 180 + inclina
        if self.viaje == "ninja":                      # primero vuela el gancho; luego la cuerda lo jala
            self.pos = self.salida + d * limitar((k - 0.3) / 0.7) ** 2
            return giro * 1.4
        if self.viaje == "robot":                      # despega, hace un arco y aterriza
            control = (self.salida + llegada) / 2 - QPointF(0, 75)
            punto = self.salida * (1 - suave_k) ** 2 + control * 2 * suave_k * (1 - suave_k) + llegada * suave_k ** 2
        else:                                          # el fantasma va ondeando
            lado = QPointF(-d.y(), d.x()) / max(1.0, distancia)
            punto = self.salida + d * suave_k + lado * 14 * math.sin(k * 4 * math.pi) * math.sin(math.pi * k)
        self.pos = self.dentro(punto)
        return giro if k < 0.85 else angulo

    def ir_a(self, meta, largo):
        """Camina hacia ahí por el lado más corto del borde."""
        self.meta = self.lugar + (meta - self.lugar + largo / 2) % largo - largo / 2
        self.estado = "camina"

    def decidir(self, casa, largo):
        if self.estado != "casa" and self.brooh.baile():   # empezó la música: regresa a su lugar a bailar
            self.ir_a(casa, largo)
            return
        if self.estado == "casa":
            if random.random() < 0.3:                  # la vuelta completa a la ventanilla
                self.meta, self.estado = casa + largo * random.choice((-1, 1)), "camina"
            else:
                self.ir_a(random.uniform(0, largo), largo)
        elif random.random() < 0.6:
            self.habilidad(largo)
        else:
            self.ir_a(casa, largo)

    def colgarse(self, hilo, segundos):
        self.estado, self.hilo, self.hilo_meta, self.espera = "cuelga", hilo, hilo, segundos
        self.vel = QPointF(random.choice((-70, 70)), 0)
        if self.personaje() == "arana":
            self.hilo, self.espera = 2.0, segundos + hilo / 55
        elif self.personaje() == "mochi":              # se deja caer: rebota como liga
            self.vel = QPointF(random.choice((-25, 25)), 420)

    def mirar_mouse(self, dt):
        d = QPointF(self.mapFromGlobal(QCursor.pos())) - self.pos
        rad = math.radians(-self.giro)                 # la mirada también gira si está de cabeza
        d = QPointF(d.x() * math.cos(rad) - d.y() * math.sin(rad), d.x() * math.sin(rad) + d.y() * math.cos(rad))
        meta = d * (2.4 / max(60.0, math.hypot(d.x(), d.y())))
        self.mirar += (meta - self.mirar) * min(1.0, 8 * dt)

    # ---------- agarrarlo ----------
    def convivir(self):
        """Mac: solo recibe el mouse cuando está encima del muñequito (o ya lo traes en la mano). Su ventana es más grande
        que la ventanilla: si recibiera todo, no se podría tocar ni cerrar nada, ni soltar archivos."""
        d = QPointF(self.mapFromGlobal(QCursor.pos())) - self.pos
        dejar_pasar_clics(self, self.estado != "agarrado" and math.hypot(d.x(), d.y()) > TOCABLE * self.tamano())
        encima_de_su_ventana(self, self.anfitriona)

    def mousePressEvent(self, evento):
        if evento.button() == Qt.LeftButton and self.lugar is not None:
            self.estado, self.vel = "agarrado", QPointF()
            self.agarre = self.pos - evento.position()
            self.setCursor(Qt.ClosedHandCursor)
            self.reloj.setInterval(MS_FLUIDO)

    def mouseMoveEvent(self, evento):
        if self.estado != "agarrado":
            return
        punto = self.dentro(evento.position() + self.agarre)
        self.vel = self.vel * 0.6 + (punto - self.pos) * 12
        self.pos = punto

    def mouseReleaseEvent(self, evento):
        if self.estado != "agarrado":
            return
        self.setCursor(Qt.OpenHandCursor)
        self.feliz = 1.4
        camino, casa = self.camino()
        borde, _ = self.en_camino(camino, self.lugar)
        d = self.pos - borde
        if math.hypot(d.x(), d.y()) < 32 * self.tamano():              # solo lo tocaste: enseña su habilidad
            self.habilidad(camino.length())
            return
        if self.personaje() not in SE_CUELGAN:         # sin hilo: vuelve a su lugar a su manera
            self.viajar(casa, 1.6)
            return
        self.hilo = self.hilo_meta = limitar(math.hypot(d.x(), d.y()), 40, MARGEN - 22 * self.tamano())
        self.estado, self.espera = "cuelga", 2.2
        self.vel = QPointF(limitar(self.vel.x(), -900, 900), limitar(self.vel.y(), -900, 900))

    # ---------- dibujo ----------
    def zona_dibujo(self):
        r = 38 * self.tamano()                         # caben las cintas del ninja y sus saltos
        zona = QRectF(self.pos.x() - r, self.pos.y() - r, 2 * r, 2 * r)
        for lugar, _, _ in self.polvo:
            zona = zona.united(QRectF(lugar.x() - 8, lugar.y() - 8, 16, 16))
        o = 14 * self.tamano()
        for punto in self.linea() or ():
            zona = zona.united(QRectF(punto.x(), punto.y(), 0, 0).adjusted(-o, -o, o, o))
        return zona.toAlignedRect()

    def linea(self):
        """Las dos puntas de su hilo, seda, chicle o cuerda. None si ahora no usa."""
        if self.estado == "viaja" and self.viaje in ("arana", "ninja"):
            fin, _ = self.en_camino(self.camino()[0], self.destino)
            desde = self.amarre if self.viaje == "arana" else self.pos
            lanza = limitar(self.k_viaje / (0.15 if self.viaje == "arana" else 0.3))             # sale volando hasta allá
            return desde + (fin - desde) * lanza, desde
        if self.estado in ("cuelga", "agarrado") and (self.personaje() in SE_CUELGAN or self.estado == "cuelga"):
            return self.en_camino(self.camino()[0], self.lugar)[0], self.pos
        return None

    def paintEvent(self, evento):
        if self.lugar is not None and self.k_lienzo < 3:
            p = QPainter(self)
            self.pintar(p)
            p.end()

    def pintar(self, p):
        p.setRenderHint(QPainter.Antialiasing)
        arriba, abajo, ojo, brillo = colores_de_estilo(self.config.get("estilo", "original"), self.config.get("tono", "claro"))
        puntas = self.linea()
        if puntas:
            flojo = QPointF(-self.vel.x() * 0.03, 0) if self.estado != "viaja" else QPointF()
            pintar_linea(p, self.viaje if self.estado == "viaja" else self.personaje(), *puntas, flojo, QColor(ojo), piel_de("mochi", ojo),
                         self.tamano())
        p.setPen(Qt.NoPen)
        for lugar, _, vida in self.polvo:
            p.fillRect(QRectF(lugar.x(), lugar.y(), 2 + 2 * vida, 2 + 2 * vida), transparente(ojo, 170 * vida))
        p.translate(self.pos)
        p.scale(self.tamano(), self.tamano())
        p.setBrush(QColor(0, 0, 0, 1))                 # casi invisible: hace más fácil atinarle con el mouse
        p.drawEllipse(QPointF(), TOCABLE, TOCABLE)
        p.rotate(self.giro)
        viaja, k = self.viaje if self.estado == "viaja" else "", self.k_viaje
        if viaja == "fantasma":                        # a la mitad del camino se transparenta
            p.setOpacity(1 - 0.45 * math.sin(math.pi * k))
        apertura = curva_parpadeo(1 - self.parpadeo / 0.28) if self.parpadeo > 0 else 1.0
        g, en_piso = self.k_gesto, self.estado in ("casa", "pausa", "camina")
        sube = 15 * math.sin(math.pi * limitar((g - 0.15) / 0.7)) if self.gesto == "salta" else \
            5 * abs(math.sin(g * 3 * math.pi)) if self.gesto == "saluda" else 0.0
        aplasta = self.aplasta + (0.2 * math.sin(math.pi * limitar(g / 0.2)) if self.gesto == "salta" else 0.0)          # toma vuelo
        if self.gesto == "duerme":
            apertura, aplasta = 0.06, aplasta + 0.08 + 0.04 * math.sin(self.t * 2.2)
            for i in range(3):                         # z z z
                k_z = (self.t * 0.5 + i / 3) % 1
                c_z = transparente(ojo, 230 * math.sin(math.pi * limitar(g)) * math.sin(math.pi * k_z))
                x, y = 12 + 9 * k_z + 2 * math.sin(self.t * 3 + i), -10 - 18 * k_z
                for fila, corre, ancho in ((0, 0, 3), (1, 1, 1), (2, 0, 3)):
                    p.fillRect(QRectF(x + corre * 1.6, y + fila * 1.6, ancho * 1.6, 1.6), c_z)
        baile = self.pose_baile() if not self.gesto else None
        if baile:
            sube, aplasta = sube + baile["sube"], aplasta + baile["aplasta"]
        pintar_mini(p, self.personaje(), (arriba, abajo, ojo, brillo), t=self.t, fase=self.fase,
                    camina=self.estado == "camina" or viaja == "arana" or (self.estado == "cuelga" and self.espera <= 0),
                    aire=self.estado == "agarrado", motor=viaja == "robot", voltea=self.voltea,
                    vuelta=suave(g) if self.gesto == "gira" else baile["vuelta"] if baile else 0.0,
                    aplasta=aplasta, sube=sube, piso=en_piso,
                    deshecho=1 - abs(2 * k - 1) if viaja == "pixel" else 0.0,
                    apertura=apertura, feliz=self.feliz > 0 or self.gesto in ("salta", "saluda") or bool(baile),
                    mirar=(self.mirar.x(), self.mirar.y()))


def pintar_linea(p, personaje, borde, cuerpo, flojo, luz, masa, f=1.0):
    """Lo que lo sostiene, de «borde» a «cuerpo»: luz (Brooh), seda (araña), chicle (mochi) o cuerda con gancho (ninja).
    Va de cuadrito en cuadrito, como los personajes."""
    q = CUADRITO * f
    p.setRenderHint(QPainter.Antialiasing, False)      # sin rayitas entre un cuadrito y otro

    def cuadrito(x, y, color, ancho=1):
        p.fillRect(QRectF((round(x / q) - ancho // 2) * q, round(y / q) * q, ancho * q, q), color)

    hilo = QPainterPath(borde)
    hilo.quadTo((borde + cuerpo) / 2 + flojo, cuerpo)
    largo = hilo.length()
    cuantos = max(1, int(largo / q))
    color = {"arana": QColor(235, 238, 245), "ninja": ROJO, "mochi": masa}.get(personaje, luz)
    for i in range(cuantos + 1):
        punto = hilo.pointAtPercent(i / cuantos)
        if personaje == "mochi":                       # gordo en las puntas y flaco en medio; más largo = más flaco
            orilla = abs(2 * i / cuantos - 1) ** 3
            cuadrito(punto.x(), punto.y(), color, 1 + 2 * round(limitar(60 / max(1.0, largo)) + 2 * orilla))
        elif personaje in ("arana", "ninja") or i % 2 == 0:                # la luz de Brooh es punteada
            cuadrito(punto.x(), punto.y(), color)
    if personaje == "arana":                           # una telita donde se pega
        for x, y in ((-1, -1), (1, -1), (-1, 1), (1, 1), (-2, 0), (2, 0), (0, -2), (0, 2)):
            cuadrito(borde.x() + x * q, borde.y() + y * q, color)
    elif personaje == "ninja":                         # el gancho
        for x, y in ((-2, 0), (-1, 1), (0, 1), (1, 1), (2, 0)):
            cuadrito(borde.x() + x * q, borde.y() + y * q, METAL)
