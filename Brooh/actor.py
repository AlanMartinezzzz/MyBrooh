"""Brooh en persona: te saluda al abrir, viaja a la ventanilla que abres, regresa a casa y se despide.

La bienvenida y la despedida las da Brooh: su pantallita y sus puñitos (presentador.py). Por las ventanillas pasea el
personaje que elegiste (personajes.py).
Llega y se va por una puerta de su material, y a su lugar entra y sale hecho una luz. Sus islas viajan en una maleta (mudar_islas): al
irse, cada una se dobla en su lugar y baja como un cometa; al llegar, el cometa sube y ahí se desdobla. Los dibujos son de salidas.py.
Solo hay un Brooh: mientras está en una ventanilla (mini_brooh.py), su lugar de arriba se queda sin ojos.
Cada escena es un generador: cada «yield» es un cuadro, así se lee en orden, como un guion."""
from comun import *
from utilidades import *
from temas import *
from enfoque import trato
from bienvenida import colores_de_estilo
from presentador import Presentador, pintar_maleta, MALETA
from recorrido import letras_de, medida_dialogo, pintar_dialogo, LETRAS_SEG
from dibujos import _azar_fijo
from personajes import pintar_mini, personaje_elegido, transparente
from salidas import BLANCO, arco, cometa, en_arco, guardar_cuerpo, guardar_pieza, lineal, luz_de_salida, mota, pasa, pintar_puerta, tinte, tramo
from sistema import dejar_pasar_clics, siempre_visible_en_mac
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema

GRANDE = 1.15                        # el tamaño de Brooh al saludar
EN_CASA = 0.5                        # el del personaje en su lugar de arriba
DURA_NUBE = 0.6
VUELA, ENTRE_ISLAS = 0.9, 0.32        # lo que tarda una isla entre su lugar y la maleta, y cada cuánto sale otra
DOBLA, COMETA = 0.6, 0.45            # de ese tiempo: hasta dónde se dobla, y desde dónde es un cometa
HECHO_LUZ, POR_LA_PUERTA = 0.72, 1.7
BUSCA = 0.15                         # lo que tarda en meter el puñito por ella
SUENAN = 5                           # notas distintas para sus cosas: de la sexta en adelante repite la última (sonidos.py)
SONIDOS_MALETA = ("abre", "cierra", *(f"{que}{i + 1}" for que in ("saca", "mete") for i in range(SUENAN)))
PUESTO_LADO = 290                    # en un costado, a cuánto de la orilla se para a sacar sus cosas
LETRA = 1.5                          # cuánto se agranda su caja de diálogo


def pintar_puff(p, centro, k, tamano, luz):
    """Por donde sale y entra de su casa: un destello breve, hecho de lo mismo que su apariencia. k va de 0 a 1."""
    m, sale, queda = MATERIAL_ACTUAL, 1 - (1 - k) ** 3, (1 - k) ** 1.5
    punto = lambda giro, lejos: centro + QPointF(math.cos(giro), math.sin(giro)) * lejos * tamano
    p.setPen(Qt.NoPen)

    def aro(radio, grosor, color, alfa, corre=0.0):
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(transparente(color, alfa * queda), grosor * tamano))
        p.drawEllipse(centro + QPointF(corre, corre), radio * tamano, radio * tamano)
        p.setPen(Qt.NoPen)

    def mota(lugar, radio, color, alfa):
        brillo = QRadialGradient(lugar, radio * 3 * tamano)
        brillo.setColorAt(0, transparente(color, alfa))
        brillo.setColorAt(0.3, transparente(color, alfa * 0.45))
        brillo.setColorAt(1, transparente(color, 0))
        p.setBrush(brillo)
        p.drawEllipse(lugar, radio * 3 * tamano, radio * 3 * tamano)

    if m == "laca":                                      # Original: la tira de luz se abre y se apaga
        largo, alto = 46 * sale * tamano, 1.6 * tamano * (1 - k) + 0.4
        tira = QLinearGradient(centro.x() - largo, 0, centro.x() + largo, 0)
        for donde, alfa in ((0, 0), (0.5, 240), (1, 0)):
            tira.setColorAt(donde, transparente(luz, alfa * queda))
        p.setBrush(tira)
        p.drawRoundedRect(QRectF(centro.x() - largo, centro.y() - alto, 2 * largo, 2 * alto), alto, alto)
        mota(centro, 9 * (1 - k * 0.5), luz, 130 * queda)
    elif m == "vidrio":                                  # Estándar: una burbuja que crece y se deshace en gotitas
        aro(6 + 20 * sale, 1.3, "#dcebff", 210)
        for i in range(6):
            mota(punto(i * 1.047 + 0.4, 6 + 27 * sale), 1.1, "#dcebff", 200 * queda * limitar(k * 4))
    elif m == "relieve":                                 # Relieve: una onda en el material, con su luz y su sombra
        for atraso in (0.0, 0.25):
            if k > atraso:
                radio = 5 + 24 * (1 - (1 - (k - atraso) / (1 - atraso)) ** 2)
                aro(radio, 2.2, "#000000", 120, 0.8 * tamano)
                aro(radio, 1.2, "#ffffff", 110)
    elif m == "tela":                                    # Analógico: las ondas de una radio, a los dos lados
        p.setBrush(Qt.NoBrush)
        for i in range(3):
            aqui = limitar((k - i * 0.14) / 0.6)
            p.setPen(QPen(transparente("#ff9254", 230 * math.sin(math.pi * aqui)), 1.7 * tamano, Qt.SolidLine, Qt.RoundCap))
            radio = (8 + 7 * i + 3 * aqui) * tamano
            caja = QRectF(centro.x() - radio, centro.y() - radio, 2 * radio, 2 * radio)
            for hacia in (0, 180):
                p.drawArc(caja, (hacia - 38) * 16, 76 * 16)
        p.setPen(Qt.NoPen)
    elif m == "abismo":                                  # Abismo: motas de luz que suben girando
        for i in range(9):
            giro = i * 0.698 + 2.4 * k
            mota(punto(giro, (4 + 20 * sale) * (0.6 + 0.4 * _azar_fijo(i, 3))) - QPointF(0, 26 * k * k * tamano), 1.0 + 0.8 * _azar_fijo(i, 1),
                 "#c8dcff", 230 * queda)
    else:                                                # Ruinas: polvo de oro que se asienta
        for i in range(12):
            lejos, cae = (6 + 26 * _azar_fijo(i, 2)) * sale, 22 * k * k * (0.5 + _azar_fijo(i, 5))
            mota(punto(i * 0.524 - 0.3, lejos) + QPointF(0, cae * tamano), 0.7 + 0.7 * _azar_fijo(i, 1), "#e8bd5c", 235 * queda)


def rebote(x):
    """De 0 a 1, se pasa un poquito y regresa (para la tapa de la maleta)."""
    if x <= 0:
        return 0.0
    x = min(1.0, x) - 1
    return 1 + 2.7 * x ** 3 + 1.7 * x ** 2


class Actor(QWidget):
    """Una ventana transparente, del tamaño justo de cada escena. Solo repinta el pedacito donde está el personaje."""

    def __init__(self, brooh):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.NoDropShadowWindowHint
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        siempre_visible_en_mac(self, arriba=True)
        self.brooh = brooh
        self.pos, self.tam = QPointF(), 0.0       # en la pantalla, no en la ventana · 0 = no se ve
        self.pose = {}
        self.globo, self.escritas, self.k_globo = None, 0, 0.0      # lo que dice, letra por letra, y cuánto abre su caja
        self.nubes = []                           # [lugar, cuánto lleva (0 a 1), tamaño]
        self.puerta, self.puerta_tam = None, 1.0  # (su centro, cuánto abre, el destello que queda), y su tamaño
        self.luz = None                           # hecho luz: (su casa, a dónde va, cuánto ha salido de ella de 0 a 1, si regresa)
        self.guardando = False                    # las islas van a la maleta (True) o salen de ella
        self.escena = None
        self.t = self.dt = self.antes = 0.0
        self.prisa = False                        # un clic en él: se salta el saludo
        self.fuera = False                        # no está en casa: allá arriba no se ven sus ojos
        self.con = None                           # el MiniBrooh de la ventanilla a la que fue
        self.ocupado = False                      # es Brooh, que saluda, enseña o se despide: no acepta viajes
        self.cara, self.visible, self.claro = Presentador(), 1.0, 0.0     # claro: qué tanto es de luz
        self.maleta = None                        # (cuánto ha salido, cuánto abre la tapa, cómo se mece)
        self.vuelan = {}                          # isla: [su foto (salidas.Suelta), de su lugar (0) a la maleta (1)]
        self.lado = 1                             # -1: en la izquierda se ve en espejo, con la maleta hacia su orilla
        self.mudando = False                      # cambiaste su lugar en Ajustes y se está instalando
        self.se_va = False                        # se está despidiendo: su lugar se duerme
        self.enseña = False                       # ya saludó y espera su tarjeta del recorrido
        self.sucio = QRect()
        self.reloj = QTimer(self)
        self.reloj.setTimerType(Qt.PreciseTimer)
        self.reloj.timeout.connect(self.cuadro)

    # ---------- el motor ----------
    def empezar(self, escena, *lugares):
        """Pone una escena (y quita la que estaba). lugares: los puntos por donde va a pasar."""
        caja = QRectF(lugares[0], QSizeF(1, 1))
        for lugar in lugares[1:]:
            caja = caja.united(QRectF(lugar, QSizeF(1, 1)))
        self.setGeometry(caja.adjusted(-160, -160, 160, 160).toAlignedRect())
        self.escena, self.antes, self.prisa = escena, time.monotonic(), False
        self.show()
        self.raise_()
        self.reloj.start(8)
        self.update()

    def cuadro(self):
        ahora = time.monotonic()
        self.dt, self.antes = min(0.035, ahora - self.antes), ahora      # si la compu se atora, sigue donde iba: no brinca
        self.t += self.dt
        for nube in self.nubes:
            nube[1] += self.dt / DURA_NUBE
        self.nubes = [nube for nube in self.nubes if nube[1] < 1]
        escena = self.escena
        try:
            acabo = escena is not None and next(escena, "fin") == "fin"
        except Exception:
            registro.exception("Se cortó una escena de Brooh")
            acabo = True
            self.a_casa()
        if acabo and self.escena is escena:                # al terminar pudo empezar otra
            self.escena = None
        self.cara.vivir(self.dt)
        if self.escena is None and not self.nubes:
            self.reloj.stop()
            self.hide()
        zona = self.zona()
        self.update(zona.united(self.sucio))
        self.sucio = zona
        dejar_pasar_clics(self, math.dist(self.pos.toTuple(), QCursor.pos().toTuple()) > 40 * self.tam)     # solo él atrapa el clic, no lo que lo rodea

    def durante(self, segundos):
        pasado = 0.0
        while pasado < segundos and not self.prisa:
            yield pasado / segundos
            pasado += self.dt
        yield 1.0

    def sonar(self, nombre):
        if not self.brooh.config.get("no_molestar"):
            self.brooh.sonar(nombre)

    def puff(self, tamano):
        self.nubes.append([QPointF(self.pos), 0.0, tamano])

    # ---------- las escenas ----------
    def entrar(self, al_terminar, te_enseña=False):
        """Al abrir Brooh: llega con su maleta, saluda y se va a su casa. Con te_enseña no se va: sigue el recorrido (ir_a_enseñar)."""
        self.ocupado = self.fuera = True
        self.brooh.sonidos.preparar("hola", "adios", *SONIDOS_MALETA)       # los de irse también: así al cerrarlo no tarda
        self.cara, self.visible, self.lado = Presentador(), 0.0, self.lado_de_casa()
        casa = self.brooh.punto_ojos()
        self.pos, self.tam = self.en_medio(casa), 0.0
        self.empezar(self._entrar(al_terminar, te_enseña), *self.alrededor(self.pos), *self.junto_a(casa))

    def _entrar(self, al_terminar, te_enseña):
        yield from self.durante(0.12)
        yield from self.por_la_puerta(True, GRANDE)
        quien = trato(self.brooh.config)
        yield from self.saludar(f"¡Hola, {quien}!" if quien else "¡Hola!",
                                "Te enseño cómo funciono" if te_enseña else "Acomodo todo en un momento", "hola", 2.1)
        self.prisa = False
        self.brooh.llevar_islas(self.brooh.ISLAS)          # todavía las trae en la maleta
        self.brooh.setWindowOpacity(0)                     # su consola también: aparece cuando la saca (mudar_islas)
        self.brooh.show()
        yield from self.flotar(self.puesto, 0.62)
        yield from self.mudar_islas(False)
        dia = None if te_enseña else self.brooh.saludo_del_dia()        # el saludo del día, ya con todo en su lugar
        if dia:
            self.prisa = False
            yield from self.saludar(*dia, None, 1.6)
            self.prisa = False
        self.enseña = te_enseña
        if not te_enseña:
            yield from self.volver()
        al_terminar()

    def en_medio(self, casa):
        """El centro del escritorio, en la pantalla donde vive."""
        pantalla = (QGuiApplication.screenAt(casa.toPoint()) or QGuiApplication.primaryScreen()).availableGeometry()
        return QPointF(pantalla.center().x(), pantalla.top() + pantalla.height() * 0.46)

    def lado_de_casa(self):
        return -1 if self.brooh.lugar() == "izquierda" else 1

    def alrededor(self, lugar):
        """Los puntos para que quepa saludando ahí, con su caja de diálogo y el camino por donde llega o se va."""
        return lugar + QPointF(-260 * self.lado, -200), lugar + QPointF(520 * self.lado, 60)

    def puesto(self):
        """Dónde se para a sacar sus cosas: debajo de su lugar o, en un costado, al lado, hacia el centro."""
        casa = self.brooh.punto_casa()
        if not self.brooh.al_lado():
            return casa + QPointF(0, 150)
        area, orilla = self.brooh.area_lado(), self.brooh.x() + self.brooh.borde_lado()
        return QPointF(orilla - PUESTO_LADO * self.lado, limitar(casa.y(), area.top() + 160, area.bottom() - 160))

    def junto_a(self, casa):
        """Los puntos por donde vuelan las islas, para que quepan en la ventana."""
        if self.brooh.al_lado():
            area, orilla = self.brooh.area_lado(), self.brooh.x() + self.brooh.borde_lado()
            return QPointF(orilla, area.top() + 160), QPointF(orilla - (PUESTO_LADO + 40) * self.lado, area.bottom() - 160)
        return casa - QPointF(420, 0), casa + QPointF(420, 0)

    def mudar_islas(self, guardar):
        """Saca la maleta y mete sus islas una por una (guardar), o las saca y pone cada una en su lugar."""
        casa, self.guardando = self.brooh, guardar
        al_lado = casa.al_lado()
        lejos = lambda isla: casa.lugar_isla(isla).center() - casa.punto_casa()
        # se arma desde él hacia afuera, y se guarda al revés: su barra siempre llega hasta la última que queda
        nombres = sorted(casa.islas_a_la_vista(), key=lambda isla: abs(lejos(isla).y() if al_lado else lejos(isla).x()), reverse=guardar)
        if guardar:
            nombres.append("consola")                      # al final, el lugar donde viven sus ojos
        else:
            nombres.insert(0, "consola")                   # primero su consola: ahí viven sus ojos
            casa.llevar_islas(nombres)                     # las que apenas vienen saldrán solas
        self.cara.poner("lleva", mirar=(13, 5))
        abierta, sonaron = guardar, set()
        for k in self.durante(0.12 if guardar else 0.4):   # la tapa se abre de golpe y rebota; al irse ya salió con ella abierta
            self.maleta = 1.0, 1.0 if guardar else rebote(k * 1.6 - 0.6), 0.0
            if not abierta and self.maleta[1] > 0:
                abierta = True
                self.sonar("abre")
            yield
        busca = 0 if guardar else BUSCA
        total = busca + VUELA + ENTRE_ISLAS * (len(nombres) - 1) + 0.1 if nombres else 0
        for k in self.durante(total):
            for i, isla in enumerate(nombres):
                pasado = k * total - i * ENTRE_ISLAS
                if pasado <= 0:
                    continue
                pasado -= busca
                avance = limitar(pasado / VUELA)
                if isla not in sonaron and (avance == 1 if guardar else pasado >= 0):      # suena al salir de la maleta, o al caer en ella
                    sonaron.add(isla)
                    self.sonar(f"mete{min(len(nombres) - i, SUENAN)}" if guardar else f"saca{min(i + 1, SUENAN)}")
                if avance < 1:                             # manda la última que empezó
                    if avance > 0.6 if guardar else pasado < 0:
                        self.cara.poner("mete", feliz=guardar, mirar=(13, 8), giro=3)
                    else:                                  # la sigue con la mirada
                        hasta = casa.lugar_isla(isla).center() - self.pos
                        self.cara.poner("levanta", feliz=True, mirar=(limitar(hasta.x() / 14, -13, 13) * self.lado, limitar(hasta.y() / 22, -9, 9)),
                                        giro=limitar(hasta.x() / 60, -4, 4) * self.lado)
                if isla not in self.vuelan and pasado < VUELA + 0.07:
                    self.vuelan[isla] = [casa.foto_isla(isla), 0.0]
                    if guardar:
                        casa.llevar_islas(casa.islas_fuera | {isla})
                        if isla == "consola":
                            casa.setWindowOpacity(0)
                if isla in self.vuelan:
                    self.vuelan[isla][1] = avance if guardar else 1 - avance
                if avance == 1 and not guardar and isla in casa.islas_fuera:
                    casa.llevar_islas(casa.islas_fuera - {isla})
                    if isla == "consola":
                        casa.setWindowOpacity(1)
                if pasado >= VUELA + (0 if guardar else 0.07):         # al ponerla, espera a que se vea la de verdad
                    self.vuelan.pop(isla, None)
            yield
        self.vuelan = {}
        casa.setWindowOpacity(0 if guardar else 1)         # también si un clic se saltó la escena
        self.cara.poner("lleva", feliz=True, mirar=(13, 5))
        for k in self.durante(0.25):
            self.maleta = 1.0, 1 - suave(k), 0.0
            yield
        self.sonar("cierra")
        if not guardar:
            for k in self.durante(0.2):
                self.maleta = 1 - suave(k), 0.0, 0.0
                yield
            self.maleta = None

    def mudarse(self):
        """Cambiaste su lugar en Ajustes: va al nuevo con su maleta y ahí saca todo. Si lo cambias otra vez, empieza de nuevo."""
        if self.ocupado and not self.mudando:
            return
        tam = self.tam if self.claro < 0.01 else 0.0
        self.desde_casa()
        if self.mudando:                                   # iba a medias: sigue desde donde está
            self.tam = tam
        self.brooh.sonidos.preparar(*SONIDOS_MALETA)
        self.mudando, self.lado = True, self.lado_de_casa()
        self.maleta, self.vuelan = (1.0, 0.0, 0.0), {}
        self.brooh.llevar_islas(self.brooh.ISLAS)
        self.brooh.setWindowOpacity(0)
        self.empezar(self._mudarse(), self.pos, self.puesto(), *self.junto_a(self.brooh.punto_casa()))

    def _mudarse(self):
        yield from self.flotar(self.puesto, 0.62) if self.tam else self.hecho_luz(self.puesto, 0.62)
        yield from self.mudar_islas(False)
        yield from self.volver()

    def volver(self):
        """Brooh se mete en su lugar."""
        aqui = QPointF(self.pos)
        yield from self.hecho_luz(lambda: aqui, self.tam, regresa=True)
        self.ocupado = self.fuera = self.mudando = False
        self.tam = 0.0

    def a_casa(self):
        """Ya en su lugar y con sus islas, sin animación: algo falló a medio camino y no puede quedarse sin ojos."""
        self.ocupado = self.fuera = self.mudando = False
        self.tam, self.con, self.globo, self.luz, self.puerta, self.maleta, self.vuelan = 0.0, None, None, None, None, None, {}
        self.brooh.llevar_islas(set())
        self.brooh.setWindowOpacity(1)
        self.brooh.show()

    def ir_a_enseñar(self, recorrido):
        """Va a la tarjeta del recorrido y desde ahí sigue ella. Al cerrarla regresa a casa."""
        def llega():
            yield from (self.flotar if self.tam else self.hecho_luz)(recorrido.lugar_brooh, recorrido.BROOH)
            recorrido.recibir(self.cara)
            yield
            yield
            self.tam = 0.0

        def regresa():
            self.pos, self.tam, self.cara = recorrido.lugar_brooh(), recorrido.BROOH, recorrido.cara
            self.empezar(self.volver(), self.pos, self.brooh.punto_ojos())
        if not self.enseña:
            self.desde_casa()
        self.enseña = False
        recorrido.terminado.connect(regresa)
        self.empezar(llega(), self.pos, recorrido.lugar_brooh())

    def desde_casa(self):
        """Brooh sale de donde esté: de la ventanilla que visitaba o de su lugar de arriba."""
        if self.con is not None:
            self.con.soltar()
        if not self.fuera:
            self.pos = self.brooh.punto_ojos()
        self.con, self.nubes, self.cara, self.tam, self.lado = None, [], Presentador(), 0.0, 1
        self.luz, self.claro, self.visible = None, 0.0, 1.0
        self.ocupado = self.fuera = True

    def hecho_luz(self, lugar, tam, regresa=False):
        """Entre su casa y ese lugar() va hecho una luz: sale de sus ojos y ahí toma forma. Si regresa, al revés."""
        for k in self.durante(HECHO_LUZ):
            k = 1 - k if regresa else k
            self.pos = lugar()
            self.luz = self.brooh.punto_ojos(), QPointF(self.pos), k, regresa
            self.tam, self.claro = tam * pasa(tramo(k, 0.5, 1)), 1 - tramo(k, 0.6, 1)
            yield
        self.luz, self.claro = None, 0.0

    def flotar(self, hasta, tam):
        """Se desliza con calma hasta ahí, con los puñitos guardados o su maleta, y cambia de tamaño en el camino."""
        desde, tam_0 = QPointF(self.pos), self.tam
        lejos = hasta() - desde
        hacia = limitar(lejos.x() / 300, -1, 1), limitar(lejos.y() / 300, -1, 1)
        self.cara.poner("lleva" if self.maleta else "guardados", mirar=(10 * hacia[0] * self.lado, 9 * hacia[1]), giro=5 * hacia[0] * self.lado)
        yield from self.durante(0.12)                      # primero mira a dónde va
        for k in self.durante(limitar(math.hypot(lejos.x(), lejos.y()) / 900, 0.45, 0.75)):
            s = k * k * k * (k * (6 * k - 15) + 10)        # arranca y frena sin que se note
            self.pos, self.tam = desde + (hasta() - desde) * s, mezclar(tam_0, tam, s)
            if self.maleta:                                # la maleta se queda atrás y luego lo alcanza, como un péndulo
                self.maleta = *self.maleta[:2], hacia[0] * self.lado * (4 * math.sin(2 * math.pi * k) - 10 * math.sin(math.pi * k))
            yield

    def despedirse(self, al_terminar):
        """Al apagar Brooh: guarda sus islas y su consola en la maleta, dice adiós y se va con ella."""
        self.brooh.sonidos.preparar("adios", *SONIDOS_MALETA)
        self.desde_casa()
        self.lado, self.se_va = self.lado_de_casa(), True
        casa = self.brooh.punto_ojos()                     # en un costado no cabe junto a su casa: se despide en el centro
        piso = self.en_medio(casa) if self.brooh.al_lado() else QPointF(casa.x(), self.brooh.y() + 304)
        self.empezar(self._despedirse(piso, al_terminar), self.pos, *self.alrededor(piso), *self.junto_a(casa))

    def _despedirse(self, piso, al_terminar):
        self.maleta = 1.0, 1.0, 0.0
        yield from self.hecho_luz(lambda: piso, GRANDE * 0.85)
        yield from self.mudar_islas(True)
        yield from self.saludar("¡Hasta luego!", "Aquí te espero", "adios", 1.7)
        self.prisa = False
        yield from self.por_la_puerta(False, self.tam)
        al_terminar()

    def por_la_puerta(self, entra, tam):
        """Llega por una puerta de su material con su maleta, o se va por ella."""
        lugar, hacia, self.puerta_tam = QPointF(self.pos), QPointF(-8 * self.lado, 25) * tam, tam
        self.maleta = 1.0, 0.0, 0.0
        self.cara.poner("lleva", feliz=True, mirar=(0, 0))
        for k in self.durante(POR_LA_PUERTA):
            k = 1 - k if entra else k
            cruza = tramo(k, 0.34, 0.75)
            self.puerta = lugar + QPointF(6 * self.lado, -9) * tam, tramo(k, 0, 0.375) * (1 - tramo(k, 0.72, 0.97)), arco(lineal(k, 0.84, 1))
            self.pos = lugar + (self.puerta[0] + hacia - lugar) * cruza - QPointF(0, 7 * tam * abs(math.sin(3 * math.pi * cruza)) * (1 - cruza))
            self.maleta = 1.0, 0.0, 7 * math.sin(3 * math.pi * cruza) * (1 - cruza)
            self.tam, self.claro, self.visible = tam * mezclar(1, 0.36, cruza), 0.95 * tramo(cruza, 0.35, 1), 1 - tramo(cruza, 0.8, 1)
            yield
        self.puerta = None

    def ir_con(self, mini):
        """Lo manda a la ventanilla de ese MiniBrooh, o a casa (None). Se puede llamar en cada cuadro."""
        if mini is self.con or self.ocupado:
            return
        self.con = mini
        if not self.fuera:
            self.pos, self.tam, self.fuera = self.brooh.punto_ojos(), EN_CASA, True
        hasta, tam = (self.brooh.punto_ojos, EN_CASA) if mini is None else (mini.su_casa, mini.tamano())
        self.empezar(self._viajar(hasta, tam), self.pos, hasta())

    def viaja_a(self, ventana):
        """¿Va en camino a esa ventana?"""
        return self.con is not None and self.con.anfitriona is ventana and self.escena is not None

    def _viajar(self, hasta, tam):
        """De donde está a hasta() (se pregunta en cada cuadro: la ventanilla puede moverse mientras va)."""
        tam_0, desde, mini = self.tam, QPointF(self.pos), self.con
        for k in self.durante(0.05):                       # toma vuelo
            self.pose = {"aplasta": 0.22 * math.sin(math.pi * k / 2)}
            yield
        self.puff(1.0 if tam_0 <= EN_CASA else 1.4)
        quien = personaje_elegido(self.brooh.config)
        d = hasta() - desde
        for k in self.durante(limitar(math.hypot(d.x(), d.y()) / 1600, 0.32, 0.5)):
            s, fin = k * k * (3 - 2 * k), hasta()
            arco = QPointF((desde.x() + fin.x()) / 2, min(desde.y(), fin.y()) - 60)
            aire = math.sin(math.pi * k)
            self.pos = desde * (1 - s) ** 2 + arco * 2 * s * (1 - s) + fin * s ** 2
            self.tam = mezclar(tam_0, tam, s) + 0.5 * aire                                        # a medio salto se acerca a ti
            if quien == "fantasma":
                self.pos += QPointF(0, 9 * math.sin(k * 4 * math.pi) * aire)
            self.pose = {"aire": True, "feliz": True, "aplasta": -0.16 * aire, "voltea": limitar(d.x() / 60, -0.9, 0.9) * aire,
                         "motor": quien == "robot", "deshecho": aire if quien == "pixel" else 0.0,
                         "vuelta": s if quien in ("brooh", "ninja", "mochi") else 0.0}
            yield
        self.pose = {}
        if tam <= EN_CASA:
            self.puff(1.0)
            self.fuera = False
            self.tam = 0.0
        elif mini is not None and not self.ocupado:
            mini.llegar_de_viaje()
            self.puff(1.4)
            for _ in range(3):                             # la otra ventana tarda un par de cuadros en verse
                yield
            self.tam = 0.0                                 # desde aquí lo dibuja mini_brooh.py

    def saludar(self, titulo, detalle, sonido, segundos):
        """Lo dice en su caja de diálogo, letra por letra; su sonido suena al terminar."""
        self.globo, self.escritas = letras_de(f"*{titulo}*", detalle), 0
        segundos = max(segundos, 0.2 + len(self.globo) / LETRAS_SEG + 1.2)        # siempre alcanza a leerse completo
        for k in self.durante(segundos):
            ya = k * segundos
            escritas = int(limitar((ya - 0.2) * LETRAS_SEG, 0, len(self.globo)))
            if escritas != self.escritas:
                self.escritas = escritas
                if escritas == len(self.globo):
                    self.sonar(sonido)
            self.k_globo = suave(ya / 0.3) if ya < 0.3 else limitar((segundos - ya) / 0.2)
            if ya < segundos * 0.75:
                self.cara.poner("despide", feliz=ya > 0.3, giro=-3)
            else:
                self.cara.poner("lleva")
            yield
        self.globo, self.k_globo = None, 0.0

    def mousePressEvent(self, evento):
        self.prisa = True

    # ---------- dibujo ----------
    def caja_globo(self):
        medida = medida_dialogo(self.globo) * LETRA        # debajo de él y de su maleta
        return QRectF(self.pos + QPointF(-medida.width() / 2, 96 * self.tam + 8), medida)

    def rastro(self, desde, hasta, k):
        """Por dónde va un cometa, con su cola."""
        if not 0 < k < 1:
            return QRectF()
        puntos = QPolygonF([en_arco(desde, hasta, limitar(k + i * 0.05)) for i in range(-6, 7)])
        return puntos.boundingRect().adjusted(-16, -16, 16, 16)

    def boca(self):
        """La boca de su maleta."""
        return self.pos + QPointF(MALETA.x() * self.lado, MALETA.y() - 26) * self.tam

    def zona(self):
        r = (200 if self.maleta else 160 if self.ocupado else 40) * self.tam + 4
        zona = QRectF(self.pos.x() - r, self.pos.y() - r, 2 * r, 2 * r) if self.tam > 0 else QRectF()
        for lugar, _, tamano in self.nubes:
            r = 40 * tamano
            zona = zona.united(QRectF(lugar.x() - r, lugar.y() - r, 2 * r, 2 * r))
        for isla, (pieza, k) in self.vuelan.items():
            foto, casa = pieza.foto, QPointF(self.brooh.pos())
            doblada = QRectF(QPointF(min(foto.x, pieza.cara.x()) - 20, 0), QPointF(max(foto.x + foto.w, pieza.cara.x()) + 20, foto.y + foto.h + 34))
            zona = zona.united(self.brooh.a_lo_largo().mapRect(doblada).translated(casa))
            zona = zona.united(self.rastro(self.brooh.punto_casa(), self.boca(), lineal(k, COMETA, 1)))
        if self.luz:
            zona = zona.united(self.rastro(*self.luz[:2], lineal(self.luz[2], 0.04, 0.62))).united(QRectF(self.pos.x() - 80, self.pos.y() - 80, 160, 160))
        if self.puerta:
            medio = QPointF(205, 205) * self.puerta_tam    # con su resplandor
            zona = zona.united(QRectF(self.puerta[0] - medio, self.puerta[0] + medio))
        if self.globo:
            zona = zona.united(self.caja_globo())
        return zona.translated(-self.x(), -self.y()).toAlignedRect()

    def pintar_dobleces(self, p):
        """Las islas que se doblan (o se desdoblan) en su lugar. No pasan por encima de él: ahí se meten."""
        casa = self.brooh
        for isla, (pieza, k) in self.vuelan.items():
            foto, cara, k = pieza.foto, pieza.cara, lineal(k, 0, DOBLA)
            p.save()
            p.translate(QPointF(casa.pos()))
            p.setTransform(casa.a_lo_largo(), True)
            if isla == "consola":
                p.setClipRect(QRectF(foto.x - 60, 0, foto.w + 120, foto.y + foto.h + 60), Qt.IntersectClip)
                guardar_cuerpo(p, foto, k, cara.x(), cara.y())
            else:
                orilla = foto.x + foto.w if pieza.hacia > 0 else foto.x
                p.setClipRect(QRectF(QPointF(foto.x - 40 if pieza.hacia > 0 else orilla, 0),
                                     QPointF(orilla if pieza.hacia > 0 else foto.x + foto.w + 40, foto.y + foto.h + 60)), Qt.IntersectClip)
                guardar_pieza(p, foto, k, pieza.hacia, QPointF(orilla, cara.y()), pieza.grosor)
            p.restore()

    def pintar_equipaje(self, p, atras):
        """Su maleta: la tapa (atras) o el frente. Los cometas entran y salen por en medio."""
        sale, abre, mece = self.maleta
        traga = max((arco(lineal(k, 0.75, 1)) for _, k in self.vuelan.values()), default=0)
        p.save()
        p.translate(self.pos)
        p.scale(self.tam * self.lado, self.tam)
        p.translate(MALETA - QPointF(0, 44))               # cuelga del asa
        p.rotate(mece)
        p.translate(0, 44 + 32 * (1 - sale))
        p.scale(sale * (1 + 0.06 * traga), sale * (1 - 0.06 * traga))
        pintar_maleta(p, abre, atras, self.t)
        p.restore()
        if atras and self.vuelan:
            mota(p, self.boca().x(), self.boca().y(), 14 * self.tam, luz_de_salida(), 0.8 * traga)
            for _, k in self.vuelan.values():
                cometa(p, self.brooh.punto_casa(), self.boca(), lineal(k, COMETA, 1), luz_de_salida(), 1 if self.guardando else -1)

    def pintar_persona(self, p):
        """Él, con su maleta."""
        if self.maleta:
            self.pintar_equipaje(p, True)
            self.pintar_equipaje(p, False)
        p.save()
        p.translate(self.pos)
        p.scale(self.tam * self.lado, self.tam)
        self.cara.pintar(p)
        p.restore()

    def pintar_de_luz(self, p):
        """Igual, pero entre él y la luz: se pinta aparte para no aclarar lo de atrás."""
        r, puntos = 200 * self.tam + 4, self.devicePixelRatioF()
        lienzo = QPixmap((QSizeF(2 * r, 2 * r) * puntos).toSize())
        lienzo.fill(Qt.transparent)
        lienzo.setDevicePixelRatio(puntos)
        q = QPainter(lienzo)
        q.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        q.save()
        q.translate(QPointF(r, r) - self.pos)
        self.pintar_persona(q)
        q.restore()
        tinte(q, QRectF(0, 0, 2 * r + 1, 2 * r + 1), BLANCO, self.claro)
        q.end()
        p.save()
        p.setOpacity(self.visible)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawPixmap(self.pos - QPointF(r, r), lienzo)
        p.restore()

    def paintEvent(self, evento):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(-self.x(), -self.y())
        config = self.brooh.config
        colores = colores_de_estilo(config.get("estilo", "original"), config.get("tono", "claro"))
        self.pintar_dobleces(p)
        if self.puerta:
            lugar, abre, brilla = self.puerta
            p.save()
            p.translate(lugar)
            p.scale(self.puerta_tam, self.puerta_tam)
            pintar_puerta(p, abre, self.t)
            mota(p, 0, 0, 24, luz_de_salida(), brilla)
            p.restore()
        if self.luz:
            casa, lugar, k, regresa = self.luz
            cometa(p, casa, lugar, lineal(k, 0.04, 0.62), luz_de_salida(), -1 if regresa else 1)
            mota(p, lugar.x(), lugar.y(), 22, luz_de_salida(), arco(lineal(k, 0.42, 1)))
        if self.tam > 0.02 and self.ocupado:
            self.pintar_de_luz(p) if self.claro > 0.01 or self.visible < 1 else self.pintar_persona(p)
        elif self.tam > 0.02:
            p.save()
            p.translate(self.pos)
            p.scale(self.tam, self.tam)
            if personaje_elegido(config) == "fantasma" and self.pose.get("aire"):
                p.setOpacity(0.7)
            pintar_mini(p, personaje_elegido(config), colores, t=self.t, piso=not self.pose.get("aire"), **self.pose)
            p.restore()
        p.setPen(Qt.NoPen)
        for lugar, k, tamano in self.nubes:
            pintar_puff(p, lugar, k, tamano, colores[2])
        if self.globo and self.k_globo > 0.02:
            p.setRenderHint(QPainter.Antialiasing)
            self.pintar_globo(p)
        p.end()

    def pintar_globo(self, p):
        caja = self.caja_globo()
        p.translate(caja.center())
        p.scale(LETRA, LETRA * self.k_globo)               # se abre como una persiana
        caja = QRectF(-caja.width() / 2 / LETRA, -caja.height() / 2 / LETRA, caja.width() / LETRA, caja.height() / LETRA)
        pintar_dialogo(p, caja, self.globo, self.escritas)
