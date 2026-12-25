"""Brooh arriba de la pantalla: él, sus islas y lo que platica, en un solo objeto distinto en cada apariencia.
(Parte de Brooh; ver docs/arquitectura.md → «Brooh arriba».)

    laca    → una mesa de arcade: Brooh vive en su televisor, entre la palanca y los botones
    vidrio  → un control remoto acostado: Brooh está detrás del vidrio negro
    relieve → un reloj de pulsera acostado: cada isla es un eslabón
    tela    → un reloj de madera: la hora va en papel y la música, en la tela de una bocina
    abismo  → un farol de plata que cuelga de una cadena, entre medallas
    piedra  → un dintel tallado, con su nicho

Las piezas se dibujan una vez con diseño/generar_arriba.py y viven en Frames/arriba/. La barra corre por detrás de las islas y llega
hasta la última que se ve. Cada isla conserva su lugar y su tamaño (ventana_brooh.py); al abrirse crece con un marco del mismo
material. Al platicar crece la cara de Brooh y baja una placa; enrollado, la placa es una cápsula.

Arriba es una parte de la clase Brooh (ventana_brooh.py). Aquí las medidas son las de la ventana; la barra y las islas, las de las
islas (ESCALA_ISLAS)."""
from collections import namedtuple

from comun import *
from ajustes import *
from utilidades import *
from temas import *
from dibujos import *
from luces import pintar_luz_viva
from materiales import forma_redondeada
from piezas_lado import AIRE, FINO, PREFIJO, Armado, pieza, pintar_ojos_cerrados, vaiven
from salidas import lineal, pintar_placa_saliendo

registrar_tema(globals())          # recibe MATERIAL_ACTUAL y los colores cuando cambias de estilo

# Dormido y platicando: a qué altura está su cara y qué tan grande es su aparato. abajo: de su cara a la orilla de abajo;
# radio: el de su enjambre; ojo: el ancho de cada ojo cerrado (los tres, en la pieza sin encoger)
Cara = namedtuple("Cara", "y escala y_habla escala_habla abajo radio ojo")
CARAS = {"laca": Cara(21, 0.70, 30, 1.0, 30, 22, 9.4), "vidrio": Cara(21, 0.70, 29, 0.98, 29, 23.5, 9.4),
         "relieve": Cara(21, 0.68, 30, 0.96, 34, 23, 8.8), "tela": Cara(21, 0.70, 30, 0.98, 30, 19.6, 8.2),
         "abismo": Cara(25.5, 0.53, 36, 0.76, 43, 22, 10.6), "piedra": Cara(21, 0.70, 30, 1.0, 30, 21, 9.4)}
FILO = 3.5                          # lo que la barra y los marcos sobresalen de las islas
PANTALLAS = {"laca": (58, 49, 11), "piedra": (54, 47, 5)}      # las que no son redondas: ancho, alto y esquinas de su vidrio
PUNTAS = {"tela": 9, "piedra": 7}   # la barra, más allá de la última isla (si no, lo mismo que su filo)
REDONDO = {"laca": 8, "vidrio": 19, "relieve": 11, "tela": 8, "abismo": 18, "piedra": 5}         # las esquinas de una isla compacta
ABIERTA = {"laca": 12, "vidrio": 20, "relieve": 14, "tela": 12, "abismo": 17, "piedra": 5}       # y ya crecida
SUELTAS_SOLAS = ("relieve", "abismo")                         # sus islas ya traen su propio marco
TINTA, TINTA_SUAVE = QColor(58, 42, 30), QColor(120, 92, 68)  # sobre papel
FUNDE = 10                          # la punta de la barra se funde con lo demás en estas unidades
_PUNTAS_LISTAS = {}
_ENCOGIDAS = {}


# ---------------------------------------------------------------------------------------------------------
#  Las piezas
# ---------------------------------------------------------------------------------------------------------
class Plancha(Armado):
    """Donde se junta una pieza a la medida (ancho x alto), con aire para su sombra."""
    def __init__(self, ancho, alto):
        self.imagen = QImage(math.ceil((ancho + 2 * AIRE) * FINO), math.ceil((alto + 2 * AIRE) * FINO), QImage.Format_ARGB32_Premultiplied)
        self.imagen.fill(Qt.transparent)
        self.p = QPainter(self.imagen)
        self.p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.p.translate(AIRE * FINO, AIRE * FINO)
        self.prefijo = f"arriba/{PREFIJO[MATERIAL_ACTUAL]}_"

    def corta(self, nombre, ancho, alto):
        """La barra no se estira, para que no se note en la madera ni en la piedra: se corta, y su punta se funde con lo demás."""
        imagen, d = pieza(self.prefijo + nombre)
        (mx, my, mx1, _), corte = d.get("margen", (0, 0, 0, 0)), d.get("corte", (0, 0, 0, 0))
        if imagen.isNull() or not FUNDE + corte[0] + corte[2] < ancho < imagen.width() / FINO - mx - mx1:
            return self.estira(nombre, 0, 0, ancho, alto)
        punta = round((corte[2] + mx1 + FUNDE) * FINO)
        clave = self.prefijo + nombre
        if clave not in _PUNTAS_LISTAS:
            final = imagen.copy(imagen.width() - punta, 0, punta, imagen.height())
            p = QPainter(final)
            p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
            luz = QLinearGradient(0, 0, FUNDE * FINO, 0)
            luz.setColorAt(0, QColor(0, 0, 0, 0))
            luz.setColorAt(1, QColor(0, 0, 0))
            p.fillRect(final.rect(), luz)
            p.end()
            _PUNTAS_LISTAS[clave] = final
        x, y, donde = round(-mx * FINO), round(-my * FINO), round((ancho + mx1) * FINO) - punta
        self.p.drawPixmap(x, y, imagen, 0, 0, donde + FUNDE * FINO - x, imagen.height())
        self.p.setCompositionMode(QPainter.CompositionMode_Source)          # lo de en medio trae su sombra: que no se sume a la de la punta
        self.p.setClipRect(QRect(donde + FUNDE * FINO, y, punta, imagen.height()))
        self.p.drawPixmap(donde, y, imagen, imagen.width() - punta, 0, punta, imagen.height())
        self.p.setCompositionMode(QPainter.CompositionMode_SourceAtop)
        self.p.setClipRect(QRect(donde, y, FUNDE * FINO, imagen.height()))
        self.p.drawPixmap(donde, y, _PUNTAS_LISTAS[clave])
        self.p.setClipping(False)

    def tejida(self, _, ancho, alto):
        """La correa y la cadena: un dibujo que se repite, con sus dos puntas."""
        imagen, d = pieza(self.prefijo + "barra")
        if imagen.isNull():
            return
        y, paso = round(d["y"] * FINO), imagen.width()
        a, b = 0, math.ceil(ancho * FINO / paso) * paso                     # completo: así su punta embona
        self.p.drawTiledPixmap(QRect(a, y, b - a, imagen.height()), imagen)
        self.pon("punta", 0, 0)
        self.pon("hebilla", b / FINO, 0)


def encoge(nombre, rect):
    """Cuánto hay que encoger una pieza para que sus esquinas quepan en rect."""
    izquierda, arriba, derecha, abajo = pieza(f"arriba/{PREFIJO[MATERIAL_ACTUAL]}_{nombre}")[1].get("corte", (0, 0, 0, 0))
    return min(1.0, rect.width() / max(1.0, izquierda + derecha), rect.height() / max(1.0, arriba + abajo))


def pintar_pieza(pintor, nombre, rect, como="estira"):
    """Una pieza de tu apariencia a la medida de rect. Quieta se dibuja una vez y después solo se pega."""
    def armar(p):
        k = encoge(nombre, rect) if como == "estira" else 1.0
        ancho, alto = rect.width() / k, rect.height() / k
        plancha = Plancha(ancho, alto)
        if como == "estira":
            plancha.estira(nombre, 0, 0, ancho, alto)
        else:
            getattr(plancha, como)(nombre, ancho, alto)
        plancha.p.end()
        p.drawImage(QRectF(rect.left() - AIRE * k, rect.top() - AIRE * k, plancha.imagen.width() / FINO * k, plancha.imagen.height() / FINO * k),
                    plancha.imagen)
    if rect.width() > 3 and rect.height() > 3:
        dibujo_guardado(pintor, ("arriba", MATERIAL_ACTUAL, nombre), rect, AIRE, armar)


def pintar_fija(pintor, nombre, centro, escala=1.0, giro=0.0, pivote=0.0):
    """Una pieza que no se estira, con su origen en el centro. pivote: a qué altura sobre su origen gira."""
    nombre = f"arriba/{PREFIJO[MATERIAL_ACTUAL]}_{nombre}"
    imagen, d = pieza(nombre)
    if imagen.isNull():
        return
    ancho, alto = imagen.width() / FINO * escala, imagen.height() / FINO * escala
    fino = pintor.deviceTransform().m11() or 1.0
    medida = max(1, round(ancho * fino)), max(1, round(alto * fino))
    if medida[0] < imagen.width():                                          # se encoge una vez, con buen filtro
        clave = nombre, medida
        if clave not in _ENCOGIDAS:
            if len(_ENCOGIDAS) > 40:
                _ENCOGIDAS.clear()
            _ENCOGIDAS[clave] = imagen.scaled(*medida, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        imagen = _ENCOGIDAS[clave]
    pintor.save()
    pintor.translate(centro)
    if giro:
        pintor.translate(0, -pivote)
        pintor.rotate(giro)
        pintor.translate(0, pivote)
    pintor.drawPixmap(QRectF(d["x"] * escala, d["y"] * escala, ancho, alto), imagen, QRectF(imagen.rect()))
    pintor.restore()


def redondo_isla(rect, abierta=0.0):
    return min(rect.width() / 2, rect.height() / 2, mezclar(REDONDO[MATERIAL_ACTUAL], ABIERTA[MATERIAL_ACTUAL], abierta))


class Arriba:
    # ---------- la barra ----------
    def barras(self):
        """Los pedazos de barra que se ven, en las medidas de las islas: uno que cruza por detrás de Brooh o, si despierta, uno a
        cada lado. Llega hasta la última isla, y se acorta cuando se guardan."""
        centro, hueco = VENTANA_ANCHO / 2, TRAPECIO_ARRIBA / 2 + 4
        punta, y = PUNTAS.get(MATERIAL_ACTUAL, FILO), self.arriba_islas() - FILO
        partida, lados = self.apertura > 0.1, []
        for lado in (-1, 1):
            cerca, lejos = None, hueco
            for nombre, isla, k in self.islas_en_la_barra():
                if (isla.center().x() > centro) != (lado > 0):
                    continue
                a, b = sorted((abs(isla.left() - centro), abs(isla.right() - centro)))
                cerca, lejos = a if cerca is None else min(cerca, a), max(lejos, mezclar(hueco, b, k))
            lados.append((cerca, lejos))
        (cerca_i, izquierda), (cerca_d, derecha) = lados
        de = lambda x0, x1: QRectF(centro + x0, y, x1 - x0, TRAPECIO_ALTO + 2 * FILO)
        if not partida:
            return [de(-izquierda - punta, derecha + punta)]
        juntas = []
        if cerca_i is not None and izquierda > cerca_i + 20:
            juntas.append(de(-izquierda - punta, -cerca_i + punta))
        if cerca_d is not None and derecha > cerca_d + 20:
            juntas.append(de(cerca_d - punta, derecha + punta))
        return juntas

    def islas_en_la_barra(self):
        """(nombre, su lugar, cuánto ha salido) de lo que va sobre la barra: las islas y las alas de la música."""
        for nombre, (orden, visible, lugar, _) in self.ISLAS.items():
            k = suave(limitar(getattr(self, visible))) * (1 - limitar(self.plegado(orden)))
            if k > 0.01 and nombre not in self.islas_fuera and (not self.suelta(nombre) or self.enrollado_k < 0.5):
                yield nombre, getattr(self, lugar)(), k
        if self.alas > 0.01:
            for ala in self.alas_musica():
                yield "ala", ala, suave(self.alas)

    def piezas_barra(self):
        """Lo que ocupa la barra en la ventana, con sus puntas y su sombra."""
        self.midiendo_islas = True
        barras = self.barras()
        self.midiendo_islas = False
        punta = 30 if MATERIAL_ACTUAL in SUELTAS_SOLAS else 6
        return [self.encoger_islas().mapRect(b.adjusted(-punta, -4, punta, 16)).toAlignedRect() for b in barras]

    def piso_barra(self):
        """La orilla de abajo de su barra en la ventana."""
        return self.encoger_islas().map(QPointF(0, self.arriba_islas() + TRAPECIO_ALTO + FILO)).y()

    def pintar_barra_arriba(self, pintor):
        """La barra que junta a Brooh con sus islas. Con tu música, su orilla late con los bajos."""
        if self.guardado > 0.98 and self.apertura > 0.1:
            return
        como = "tejida" if MATERIAL_ACTUAL in SUELTAS_SOLAS else "corta"
        for barra in self.barras():
            pintar_pieza(pintor, "barra", barra, como)
            if como == "corta":
                self.pintar_latido_isla(pintor, barra, min(barra.height() / 2, ABIERTA[MATERIAL_ACTUAL] + 1))

    # ---------- una isla ----------
    def pintar_fondo_isla(self, pintor, visible, papel=False):
        """El cuerpo de una isla. Compacta va sobre la barra; al crecer (o si se queda sola) tiene su marco. Devuelve su forma."""
        abierta = suave(limitar((visible.height() - TRAPECIO_ALTO) / 16))
        marco = max(abierta, float(self.isla_sola and MATERIAL_ACTUAL not in SUELTAS_SOLAS))
        antes, grueso = pintor.opacity(), 2 if MATERIAL_ACTUAL in SUELTAS_SOLAS else 0
        if marco > 0.01:
            pintor.setOpacity(antes * marco)
            pintar_pieza(pintor, "marco", visible.adjusted(-FILO, -FILO, FILO, FILO))
        if abierta < 0.99 and MATERIAL_ACTUAL != "vidrio":
            pintor.setOpacity(antes * (1 - abierta))
            pintar_pieza(pintor, "carta" if papel and MATERIAL_ACTUAL == "tela" else "isla", visible.adjusted(-grueso, -grueso, grueso, grueso))
        pintor.setOpacity(antes)
        radio = redondo_isla(visible, abierta)
        forma = forma_redondeada(visible, radio)
        if marco > 0.5 or MATERIAL_ACTUAL in SUELTAS_SOLAS:                    # las demás laten con la barra
            self.pintar_latido_isla(pintor, visible, radio)
        pintar_luz_viva(pintor, visible, radio, self.tiempo, self.golpe)
        self.pintar_reflejo(pintor, forma, visible)
        return forma

    def tinta_isla(self, isla):
        """El color de las letras de la hora: en Analógico va en papel mientras está compacta."""
        if MATERIAL_ACTUAL != "tela":
            return COLOR_TEXTO
        return mezclar_color(TINTA, COLOR_TEXTO, suave(limitar((isla.height() - TRAPECIO_ALTO) / 16)))

    # ---------- Brooh ----------
    def cara_arriba(self):
        """(el centro de su cara, qué tan grande es su aparato, cuánto se mece)."""
        c, k, golpe = CARAS[MATERIAL_ACTUAL], suave(limitar(self.voz_viva)), self.mini * self.golpe
        escala, giro = mezclar(c.escala, c.escala_habla, k) * (1 + 0.035 * golpe), 0.0
        centro = QPointF(VENTANA_ANCHO / 2, mezclar(c.y, c.y_habla, k) + 0.8 * golpe)
        if MATERIAL_ACTUAL == "abismo":                                        # cuelga: se mece con la cadena
            giro = 1.6 * vaiven(self.tiempo, golpe) + 5 * limitar(self.rapidos) * math.sin(self.tiempo * 5) * (1 - k)
            centro += QPointF(-math.sin(math.radians(giro)) * 38 * escala, 0)
        return centro, escala, giro

    def pintar_cuerpo_dormido(self, pintor):
        """Su aparato y lo que tiene vivo: lo de adentro respira y se aviva con cada golpe de la música."""
        centro, escala, giro = self.cara_arriba()
        respira, golpe = 0.5 + 0.5 * math.sin(self.tiempo * 1.8), self.mini * self.golpe
        if MATERIAL_ACTUAL == "laca":
            self.pintar_controles(pintor, golpe)
        pintar_fija(pintor, "brooh", centro, escala, giro)
        radio = CARAS[MATERIAL_ACTUAL].radio * escala * 1.05
        vidrio = QPainterPath()
        if MATERIAL_ACTUAL in PANTALLAS:
            ancho, alto, esquina = (v * escala for v in PANTALLAS[MATERIAL_ACTUAL])
            vidrio.addRoundedRect(QRectF(centro.x() - ancho / 2, centro.y() - alto / 2, ancho, alto), esquina, esquina)
        else:
            vidrio.addEllipse(centro, radio, radio)
        luz = QRadialGradient(centro, radio)
        color = self.luz_musica() if self.mini > 0.5 else COLOR_LUZ
        luz.setColorAt(0, con_transparencia(color, int(255 * limitar(0.10 + 0.08 * respira + 0.34 * golpe))))
        luz.setColorAt(1, con_transparencia(color, 0))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(luz)
        pintor.drawPath(vidrio)
        if golpe > 0.03:                                                       # y su orilla late
            pintor.setBrush(Qt.NoBrush)
            pintor.setPen(QPen(con_transparencia(color, int(170 * limitar(golpe))), 1.3))
            pintor.drawPath(vidrio)
        forma = QPainterPath()
        forma.addEllipse(centro, radio * 1.18, radio * 1.18)
        self.pintar_reflejo(pintor, forma, forma.boundingRect())

    def pintar_controles(self, pintor, golpe):
        """Original: la palanca y los botones junto a su televisor. Se mueven con tu música y al acercarte."""
        antes, x = pintor.opacity(), VENTANA_ANCHO / 2
        pintor.setOpacity(antes * (1 - limitar(self.voz_viva * 2)))
        palanca = QPointF(x - 28, 28)
        pintar_fija(pintor, "base", palanca)
        juega = 17 * math.sin(self.tiempo * 7) * limitar(self.rapidos) * (1 - self.baila_k) + 24 * limitar(self.pose_ojos[0], -1, 1) * self.baila_k
        pintar_fija(pintor, "palanca", palanca, giro=juega + 3 * math.sin(self.tiempo * 0.9))
        for i, (nombre, donde) in enumerate((("amarillo", QPointF(x + 27, 14)), ("verde", QPointF(x + 29, 27)))):
            aprieta = golpe if self.bombos_paso % 2 == i else 0.0
            pintar_fija(pintor, nombre, donde + QPointF(0, 1.2 * aprieta))
            if aprieta > 0.05:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(QColor(255, 255, 255, int(120 * aprieta)))
                pintor.drawEllipse(donde, 5, 5)
        pintor.setOpacity(antes)

    def pintar_ojos_dormidos(self, pintor, opacidad):
        """Sus ojos cerrados. Con tu música bailan (PASOS_OJOS). En Abismo los entreabre cuando te acercas, para ver quién es."""
        asoma, opacidad = suave(limitar(self.rapidos)) if MATERIAL_ACTUAL == "abismo" else 0.0, opacidad * self.quedan_ojos()
        centro, ancho = self.lugar_ojos_dormido()
        if asoma < 0.99:
            pintor.setOpacity(mezclar(opacidad, self.quedan_ojos() * self.ojos_k, self.baila_k) * (1 - asoma))
            pintar_ojos_cerrados(pintor, centro, ancho, self.baila_k, self.pose_ojos, self.golpe, self.calidez_ojos)
        if asoma > 0.01:
            pintor.setOpacity(self.quedan_ojos() * self.ojos_k * asoma)
            pintar_ojos(pintor, centro, ancho, ancho * 1.45, 0.2 + 0.75 * asoma * self.apertura_ojos_ceja(), self.mirada(centro, 0.6))

    def ojos_arriba(self):
        """(centro, ancho de cada ojo) de sus ojos cerrados."""
        centro, escala, _ = self.cara_arriba()
        ancho = CARAS[MATERIAL_ACTUAL].ojo * escala
        return centro + QPointF(*self.pose_ojos[:2]) * ancho * self.baila_k, ancho        # con tu música bailan, igual que en un costado

    # ---------- la placa donde platica ----------
    def meta_placa(self):
        """(ancho, alto, desde dónde) que debe tener la placa con lo que hay que enseñar ahora."""
        enrollado, (texto_ancho, texto_alto) = self.enrollado_k > 0.5, self.medida_dicho()
        preguntas = 32 if self.dicho and self.por_decidir else 0
        if enrollado:                                                          # una cápsula: su cara, lo que se dice y los botones
            arriba = self.arriba_islas()
            if self.voz_on < 0.15:
                return 52.0, 17.0, arriba
            if any(self.suelta(n) and getattr(self, v) > 0.5 for n, (_, v, _, _) in self.ISLAS.items()):
                arriba += (self.piso_islas(True) - arriba) + 5                 # debajo de las islas que se quedaron
            return max(110 + texto_ancho, 196 if preguntas else 0), max(32.0, texto_alto + 15) + preguntas, arriba
        arriba, (fila, texto) = 16.0, self.filas_placa()
        ancho = max(132, texto_ancho + (76 if texto < fila + 9 else 30), 196 if preguntas else 0)
        abajo = max(fila + 15, texto + texto_alto + (11 if self.dicho else 8) if texto_alto else 0) + preguntas
        return ancho, abajo - arriba, arriba

    def piso_islas(self, sueltas=False):
        """Hasta dónde llegan las islas compactas (en «Mucho» son más altas): la placa se lee debajo. Las abiertas no cuentan."""
        alto = max([self.alto_isla(n) for n in ("musica", "hoy", "rend", "enf") if self.suelta(n) or not sueltas] or [TRAPECIO_ALTO])
        return self.arriba_islas() + TRAPECIO_ALTO / 2 * (1 - ESCALA_ISLAS) + (alto + FILO) * ESCALA_ISLAS

    def filas_placa(self):
        """(a qué altura van sus botones, a qué altura empieza lo que se dice)."""
        c, piso = CARAS[MATERIAL_ACTUAL], self.piso_islas()
        fila = piso + 14
        if not self.dicho and self.voz_viva < 0.5:                             # te sigue oyendo: el letrero va entre los botones
            return fila, max(fila - self.medida_dicho()[1] / 2 - 0.5, c.y + c.abajo * c.escala + 1)
        return fila, max(piso + 4, c.y_habla + c.abajo * c.escala_habla + 1)

    def rect_placa(self):
        """La placa como se ve ahora: crece y se encoge suave (animar_placa)."""
        ancho, alto, arriba = self.placa or self.meta_placa()
        return QRectF(VENTANA_ANCHO / 2 - ancho / 2, arriba, ancho, alto)

    def animar_placa(self, k):
        meta = self.meta_placa()
        if self.placa is None or self.voz_on < 0.1 and self.enrollado_k < 0.5:       # todavía no se ve: sale ya de su tamaño
            self.placa = list(meta)
        if self.dicho:                                                         # mientras habla solo crece: con cada frase no brinca
            meta = max(meta[0], self.placa[0]), max(meta[1], self.placa[1]), meta[2]
        self.placa = [m if abs(m - a) < 0.3 else a + (m - a) * k for a, m in zip(self.placa, meta)]

    def pintar_placa(self, pintor, opacidad):
        """El cuerpo de la placa, por detrás de la barra y de Brooh: sale de ahí como su material (salidas.py). Si hay una isla
        abierta, aparece por delante de ella."""
        sale = lineal(self.voz_on, 0.28, 1)
        if sale <= 0 or self.enrollado_k > 0.5:
            return
        placa, nombre = self.rect_placa(), "papel" if MATERIAL_ACTUAL == "tela" else "marco"
        pintor.save()
        pintor.setOpacity(opacidad * (sale if self.isla_abierta() else 1))
        if sale < 1 and not self.isla_abierta():
            foto = self.foto_placa(placa, lambda p: pintar_pieza(p, nombre, placa))
            pintar_placa_saliendo(pintor, foto, placa, self.piso_barra(), sale)
            pintor.restore()
            return
        if self.isla_abierta():                                                # sale por debajo de la barra
            pintor.setClipRect(QRectF(0, self.arriba_islas() + TRAPECIO_ALTO * ESCALA_ISLAS + FILO, VENTANA_ANCHO, VENTANA_ALTO), Qt.IntersectClip)
        pintar_pieza(pintor, nombre, placa)
        pintor.restore()

    def isla_abierta(self):
        return max(self.extension, self.ext_hoy, self.ext_rend, self.ext_enf) > 0.05

    def tintas_placa(self):
        """(letras de Brooh, letras tuyas) en la placa."""
        if MATERIAL_ACTUAL == "tela" and self.enrollado_k < 0.5:
            return TINTA, TINTA_SUAVE
        return QColor(255, 255, 255), QColor(185, 195, 211)

    def lugares_placa(self):
        """Dónde va cada cosa: (lo que se dice, {zona: su botón})."""
        placa, preguntas, lado = self.rect_placa(), 32 if self.dicho and self.por_decidir else 0, 9.0
        boton = lambda x, y: QRectF(x - lado, y - lado, 2 * lado, 2 * lado)
        if self.enrollado_k > 0.5:
            fila = placa.top() + (placa.height() - preguntas) / 2
            zonas = {"voz_quitar": boton(placa.right() - 17, fila), "voz_chat": boton(placa.right() - 39, fila)}
            texto = QRectF(placa.left() + 38, placa.top() + 5, placa.width() - 104, placa.height() - 10 - preguntas)
        else:
            fila, arriba = self.filas_placa()
            zonas = {"voz_quitar": boton(placa.left() + 19, fila), "voz_chat": boton(placa.right() - 19, fila)}
            orilla = 34 if arriba < fila + 9 else 13
            texto = QRectF(placa.left() + orilla, arriba, placa.width() - 2 * orilla, max(18.0, placa.bottom() - 9 - preguntas - arriba))
        if preguntas:
            ancho = (placa.width() - 30) / 2
            zonas["voz_no"] = QRectF(placa.left() + 12, placa.bottom() - 36, ancho, 25)
            zonas["voz_si"] = zonas["voz_no"].translated(ancho + 6, 0)
        return texto, zonas

    # ---------- enrollado ----------
    def rect_ceja_arriba(self):
        """Lo que se queda al enrollarse: una cejita con sus ojos. Al platicar se estira como cápsula."""
        return self.rect_placa() if self.voz_on > 0.02 else QRectF(VENTANA_ANCHO / 2 - 26, self.arriba_islas(), 52, 17)

    def pintar_cuerpo_ceja(self, pintor, caja):
        """Del material de tu apariencia. Al estirarse para platicar se vuelve como la placa: sus letras se leen mejor.
        Devuelve qué tan redondas quedaron sus esquinas."""
        antes, k = pintor.opacity(), suave(limitar((caja.width() - 52) / 48))
        for nombre, cuanto in (("ceja", 1 - k), ("marco", k)):
            if cuanto > 0.01:
                pintor.setOpacity(antes * cuanto)
                pintar_pieza(pintor, nombre, caja)
        pintor.setOpacity(antes)
        redonda = 3 if MATERIAL_ACTUAL == "piedra" else min(8.0, caja.height() / 2)
        return mezclar(redonda, (ABIERTA[MATERIAL_ACTUAL] + FILO) * encoge("marco", caja), k)
