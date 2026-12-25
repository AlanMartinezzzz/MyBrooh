"""Brooh platica desde su lugar, sin abrir el chat (se apaga en Ajustes → Brooh IA).
(Parte de Brooh; ver docs/arquitectura.md → «Brooh habla desde su lugar».)

Mientras espera, son sus ojos dentro de un aro de luz. Al hablarle se vuelven un enjambre de puntos que gira, y el aro, una corona
que sigue la voz. A su lado sale lo que se dice, una × para que deje de oír y un globito para ir al chat. Despierto es igual, pero
dentro de su pantalla: sale encima de lo que haya y al terminar se va.

Arriba crece su cara y baja una placa con todo eso; enrollado, la placa es una cápsula (arriba.py). Al llamarlo, sus ojos se
deshacen en puntos de luz que forman el enjambre; al despedirse, regresan.

Hablando es una parte de la clase Brooh (ventana_brooh.py). Qué hace en cada momento lo dice ChatIA.estado_brooh()."""
import textwrap

from PySide6.QtCore import QLineF

from comun import *
from ajustes import *
from utilidades import *
from temas import *
from dibujos import *
from dibujos import _azar_fijo
from arriba import CARAS, pintar_fija
from costado import DENTRO_ANCHO
from piezas_lado import MEDIDAS_PIEZA
from salidas import ADIOS, OYE, lineal, pintar_ola, tramo
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema

# Por apariencia: su luz y el radio de su pantalla en un costado
VOCES_LUZ = {"relieve": ("#ffc247", 29), "original": ("#8fb2ff", 23), "estandar": ("#7fb4ff", 25),
             "analogico": ("#ff9f57", 20.5), "abismo": ("#bdeeff", 22), "ruinas": ("#f5c566", 25)}
LUZ_GEMINI = "#9a8cff"                                 # hablas con Gemini y no con el de tu PC: se nota en su luz
LENTE = 20                                             # enrollado en un costado, al platicar crece hasta este radio
ESTADO_VOZ = {"escuchando": "oye", "pensando": "piensa", "curioso": "piensa", "hablando": "habla"}
ANCHO_DICHO = 176                                      # lo más ancho que se pone un renglón de lo que se dice
LETRAS_LEIDAS = 14                                     # por segundo, si lo lees porque no habla en voz alta


def _esfera(cuantos):
    """Puntos repartidos parejo en una esfera: (x, y, z, su propio ritmo)."""
    puntos = []
    for i in range(cuantos):
        y, a = 1 - 2 * (i + 0.5) / cuantos, i * 2.39996
        r = math.sqrt(1 - y * y)
        puntos.append((math.cos(a) * r, y, math.sin(a) * r, i * 2.3))
    return puntos


# Pocos y grandes: a su tamaño real, más puntos se juntan y parecen una mancha
GRANDE, CHICA = (_esfera(34), 32), (_esfera(20), 24)                 # (los puntos, cuántas rayitas)


def pintar_enjambre(pintor, centro, radio, color, k, amp, tiempo, baile=(0.0, 0.0, 0.0, 1.0), ojos=None, abierto=0.0):
    """Sus ojos dentro de un aro de luz. Al platicar se vuelven un enjambre que gira, y el aro, una corona que sigue la voz.
    k: cuánto hay de cada cosa (espera, oye, piensa, habla: de 0 a 1). amp: qué tan fuerte suena la voz.
    baile: x, y, giro y escala de sus ojos con tu música. ojos: (ancho, alto), o None para no dibujarlos.
    abierto: platicando, el aro se enciende completo: te oye sin que lo llames."""
    piensa, vivo, opacidad = k["piensa"], min(1.0, k["oye"] + k["habla"]), pintor.opacity()
    activo = min(1.0, vivo + piensa)
    puntos, rayas = GRANDE if radio > 16 else CHICA
    blanco = QColor(255, 255, 255)
    luz = mezclar_color(color, blanco, 0.75 * k["oye"])                 # te escucha: luz blanca; habla: la de su apariencia
    pintor.save()
    pintor.translate(centro)
    halo = QRadialGradient(QPointF(0, 0), radio)
    halo.setColorAt(0, con_transparencia(color, int(255 * limitar(0.10 + 0.34 * activo * (0.4 + 0.6 * amp)))))
    halo.setColorAt(1, con_transparencia(color, 0))
    pintor.setPen(Qt.NoPen)
    pintor.setBrush(halo)
    pintor.drawEllipse(QPointF(0, 0), radio, radio)
    pintor.setBrush(Qt.NoBrush)
    # el aro: una luz que da la vuelta despacio, y deprisa al pensar
    if vivo < 0.98:
        aro = QConicalGradient(QPointF(0, 0), -math.degrees(tiempo * mezclar(0.5, 5.0, piensa)) % 360)
        for lugar, fuerza in ((0.0, 1.0), (0.10, 0.62), (0.34, 0.20), (0.90, 0.16), (1.0, 1.0)):
            aro.setColorAt(lugar, con_transparencia(color, int(255 * max(fuerza, (0.68 + 0.14 * math.sin(tiempo * 2.4)) * abierto * (1 - piensa)))))
        pintor.setOpacity(opacidad * (1 - vivo) * mezclar(0.8, 1.0, max(piensa, abierto)))
        pintor.setPen(QPen(QBrush(aro), max(1.2, radio * mezclar(0.05, 0.075, piensa))))
        pintor.drawEllipse(QPointF(0, 0), radio * 0.93, radio * 0.93)
    # la corona: rayitas que crecen con la voz
    if vivo > 0.02:
        pintor.setOpacity(opacidad * vivo)
        pintor.setPen(QPen(luz, max(1.2, radio * 0.062), Qt.SolidLine, Qt.RoundCap))
        rayitas = []
        for i in range(rayas):
            voz = 0.5 + 0.5 * math.sin(i * 1.7 + tiempo * 9) * math.cos(i * 0.61 - tiempo * 6)
            a, dentro = i / rayas * math.tau, 0.95 - (0.04 + 0.30 * amp * voz) * vivo
            x, y = math.cos(a) * radio, math.sin(a) * radio
            rayitas.append(QLineF(x * 0.95, y * 0.95, x * dentro, y * dentro))
        pintor.drawLines(rayitas)
    if ojos is not None and activo < 0.98:                               # sus ojos, los de siempre
        bx, by, giro, escala = baile
        ancho, alto = ojos
        alto_ahora = max(1.6, alto * parpadeo_ciclico(tiempo, 4.3))
        pintor.save()
        pintor.translate(bx, by)
        pintor.rotate(giro)
        pintor.scale(escala * (1 - 0.35 * activo), escala * (1 - 0.35 * activo))
        pintor.setPen(Qt.NoPen)
        for lado in (-1, 1):
            for crece, brillo in ((1.5, 0.10), (1.22, 0.16), (1.0, 1.0)):       # un resplandor suave detrás
                ojo = QRectF(lado * ancho * 1.08 - ancho * crece / 2, -(alto_ahora + ancho * (crece - 1)) / 2, ancho * crece,
                             alto_ahora + ancho * (crece - 1))
                pintor.setOpacity(opacidad * (1 - activo) * brillo)
                pintor.setBrush(blanco if crece == 1.0 else color)
                pintor.drawPath(forma_mochi(ojo, curva=2.7))
        pintor.restore()
    if activo > 0.02:                                                    # y el enjambre, por capas: de atrás hacia adelante
        vuelta = tiempo * (0.6 + 2.6 * piensa)
        seno, coseno = math.sin(vuelta), math.cos(vuelta)
        corazon = QRadialGradient(QPointF(0, 0), radio * mezclar(0.4, 0.5 + 0.16 * amp * vivo, activo))
        for lugar, tono, fuerza in ((0.0, blanco, 0.95), (0.28, mezclar_color(color, blanco, 0.6), 0.62), (0.62, color, 0.24), (1.0, color, 0.0)):
            corazon.setColorAt(lugar, con_transparencia(tono, int(255 * fuerza * mezclar(0.55, 1.0, max(amp * vivo, 0.5 * piensa)))))
        pintor.setOpacity(opacidad * activo)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(corazon)
        pintor.drawEllipse(QPointF(0, 0), radio * 0.7, radio * 0.7)
        capas = [[] for _ in range(4)]
        for px, py, pz, fase in puntos:
            x, z = px * coseno + pz * seno, pz * coseno - px * seno
            r = radio * mezclar(0.30, 0.60 - 0.10 * piensa, activo) * (1 + vivo * amp * 0.22 * math.sin(fase + tiempo * 9))
            capas[min(3, int((z + 1) * 2))].append(QPointF(x * r, py * r))
        for i, juntos in enumerate(capas):
            pintor.setOpacity(opacidad * activo * (0.30, 0.5, 0.9, 1.0)[i])
            pintor.setPen(QPen(blanco if i == 3 else mezclar_color(color, blanco, 0.45) if i == 2 else color,
                               max(1.2, radio * (0.045, 0.06, 0.09, 0.125)[i]), Qt.SolidLine, Qt.RoundCap))
            pintor.drawPoints(juntos)
    pintor.setOpacity(opacidad)
    pintor.restore()


class Hablando:
    def preparar_voz(self):
        self.voz_on = self.voz_viva = self.voz_amp = self.voz_abierta = 0.0       # cuánto se ve, cuánto está platicando y qué tan fuerte suena
        self.voz_gemini = 0.0                                  # cuánto de su luz es la de Gemini
        self.voz_k = {"espera": 1.0, "oye": 0.0, "piensa": 0.0, "habla": 0.0}
        self.voz_vista = self.voz_platico = -99.0              # la última vez que te esperaba, y la última que platicaron
        self.dicho, self.por_leer = None, []                   # (de quién, texto, hasta cuándo) y lo que falta por enseñar
        self.por_decidir = None                                # (su tarjeta en el chat, hasta cuándo): espera tu Sí o tu No
        self.placa = None                                      # arriba: (ancho, alto, desde dónde) de la placa donde platica

    # ---------- lo que llega de Brooh IA ----------
    def conectar_voz(self):
        self.ia.chat.dice.connect(self.al_decir_ia)
        self.ia.chat.pregunta.connect(self.al_preguntar_ia)
        self.ia.chat.despedida.connect(self.al_despedirse_ia)
        self.ia.nucleo.todo_listo.connect(lambda: self.avisar_y_llevar("Brooh IA ya está lista. Dime «Oye Brooh»", self.abrir_ia))

    def al_despedirse_ia(self, apagar):
        if apagar:                                             # «ya no me escuches»: el micrófono queda a mano, para volver
            self.config["voz_a_mano"] = True
            guardar_config(self.config)

    def en_su_lugar(self):
        """¿Se puede platicar aquí mismo? Si Brooh no está a la vista, la plática va en el chat."""
        return self.isVisible() and (self.voz_on > 0.3 or self.ia is not None and self.ia.espera_llamada())

    def al_decir_ia(self, quien, texto):
        """Algo que se enseña escrito: lo que dijiste tú, o lo que dice Brooh cuando no usa la voz."""
        self.por_decidir = None
        trozos = textwrap.wrap(" ".join(re.sub(r"[*`#]", "", texto).split()), 100)
        self.dicho, self.por_leer = None, [(quien, t) for t in (trozos[:1] if quien == "tu" else trozos[:7])]
        self.siguiente_dicho()

    def al_preguntar_ia(self, tarjeta, titulo):
        self.al_decir_ia("brooh", f"{titulo}. ¿Lo hago?")
        self.dicho = ("brooh", f"{titulo}\n¿Lo hago?", 0)
        self.por_decidir = (tarjeta, time.monotonic() + 30)

    def siguiente_dicho(self):
        quien, texto = self.por_leer.pop(0)
        self.dicho = (quien, texto, time.monotonic() + 1.6 + len(texto) / LETRAS_LEIDAS)

    def animar_voz(self):
        """Un paso: qué está haciendo Brooh IA y qué se enseña."""
        ia, ahora = self.ia, time.monotonic()
        prendida = ia is not None and ia.espera_llamada()
        if not prendida and self.voz_on == 0:
            return
        estado, nivel = ia.chat.estado_brooh() if prendida else ("normal", 0.0)
        estado = ESTADO_VOZ.get(estado, "espera")
        if prendida and (estado != "espera" or self.dicho or ia.en_platica()):      # esperando su nombre tiene sus ojos de siempre
            self.voz_vista = ahora
        if prendida and not self.config.get("oye_avisado") and ia.oyendo_llamada():
            self.config["oye_avisado"] = True
            guardar_config(self.config)
            self.decir("Di *Oye Brooh* y platicamos. Se apaga en Ajustes, Brooh IA", segundos=10, importante=True)
        k = 1 - math.exp(-self.ms_paso * 0.009)
        meta = float(prendida and ahora - self.voz_vista < 1.5)            # al despedirse, vuelven sus ojos
        self.voz_on = acercar(self.voz_on, meta, self.pasaron / (OYE if meta else ADIOS))
        self.voz_abierta += ((1.0 if prendida and ia.en_platica() else 0.0) - self.voz_abierta) * k
        self.voz_gemini += ((1.0 if prendida and ia.chat.en_vivo() else 0.0) - self.voz_gemini) * k
        if estado != "espera" or self.dicho or prendida and ia.en_platica():        # al irse se queda de luz: así regresa a sus ojos
            for cual in self.voz_k:
                self.voz_k[cual] += ((cual == estado) - self.voz_k[cual]) * (k if self.voz_on > 0.05 else 1)
        meta = 1 - self.voz_k["espera"] if self.voz_on > 0.02 else 0.0
        self.voz_viva += (max(meta, 1.0 if self.dicho else 0.0) * self.voz_on - self.voz_viva) * k
        if self.voz_on in (0, 1):
            self._foto_placa = None
        if self.voz_on == 0:
            self.voz_viva = 0.0
        if not self.al_lado():
            self.animar_placa(k)
        self.voz_amp += (limitar(nivel if estado != "espera" else self.golpe * self.baila_k) - self.voz_amp) * (1 - math.exp(-self.ms_paso * 0.022))
        if self.por_decidir and ahora > self.por_decidir[1]:
            self.por_decidir = self.dicho = None               # no contestaste: la pregunta se queda en el chat
        if not prendida or ia.chat.a_la_vista():               # con el chat abierto, todo se lee ahí
            self.dicho, self.por_leer, self.por_decidir = None, [], None
            return
        if estado != "espera" or self.dicho:
            self.voz_platico = ahora
        frase = ia.frase_que_suena()
        if frase and not self.por_decidir:                     # sus palabras, al ritmo de su voz
            self.dicho, self.por_leer = ("brooh", frase, ahora + 1.4), []
        elif self.dicho and ahora > self.dicho[2] and estado != "piensa" and not self.por_decidir:
            self.dicho = None
            if self.por_leer:
                self.siguiente_dicho()

    # ---------- dónde va cada cosa ----------
    def lugar_voz(self):
        """(centro, radio, cuánto se ve su lente, la caja junto a la que van los botones)."""
        centro, ancho = self.lugar_ojos_dormido()
        enrollado = self.enrollado_k > 0.5
        if not self.al_lado():
            placa, viva = self.rect_placa(), suave(limitar(self.voz_viva))
            if enrollado:                                      # en la cápsula: a la izquierda de lo que se dice
                fila = (placa.height() - (32 if self.dicho and self.por_decidir else 0)) / 2
                return QPointF(mezclar(placa.center().x(), placa.left() + 20, limitar((placa.width() - 52) / 48)),
                               placa.top() + limitar(fila, 8, 24)), mezclar(7, 11.5, limitar((placa.height() - 17) / 15)), 0.0, placa
            c = CARAS[MATERIAL_ACTUAL]
            return self.cara_arriba()[0], c.radio * mezclar(c.escala, c.escala_habla, viva), 0.0, placa
        if not enrollado:                                      # sin su paso de baile: se mueven sus ojos, no la corona
            centro = centro - QPointF(*self.pose_ojos[:2]) * ancho * self.baila_k
            return centro, VOCES_LUZ.get(VARIANTE_ACTUAL, VOCES_LUZ["estandar"])[1], 0.0, self.rect_pastilla()
        grande = QPointF(self.borde_lado() + (LENTE + 5) * (1 if self.lugar() == "izquierda" else -1), centro.y())
        caja = QRectF(grande.x() - LENTE - 4, grande.y() - LENTE - 4, 2 * LENTE + 8, 2 * LENTE + 8)
        return mezclar(centro, grande, self.voz_viva), mezclar(9, LENTE, self.voz_viva), self.voz_viva, caja

    def medidas_voz(self):
        """Todo de una vez, que se usa en cada cuadro: (su lugar, la cajita con lo que se dice, los botones)."""
        if self.apertura > 0.5:
            return self._medidas_despierto()
        lugar = self.lugar_voz()
        if self.voz_on < 0.6 or self.apertura > 0.05 or self.oculto > 0.5:
            return lugar, None, {}
        if not self.al_lado():
            texto, zonas = self.lugares_placa()
            return lugar, texto if self.texto_dicho() else None, zonas
        dicho = self._caja_dicho(lugar[3]) if self.dicho else None
        return lugar, dicho, self._botones_voz(lugar[3], dicho)

    def platica_despierto(self):
        """Despierto, cuánto de su pantalla es la plática (de 0 a 1): sale encima de lo que haya y al terminar se va."""
        return suave(self.voz_viva * self.voz_on) if self.apertura > 0.5 else 0.0

    def _medidas_despierto(self):
        """Despierto platica dentro de su pantalla: el enjambre, lo que dice y sus botones. Lo de alrededor ni se mueve."""
        if self.al_lado():
            centro, texto = self.adentro(0, 0, DENTRO_ANCHO, 164).center(), self.adentro(4, 138, DENTRO_ANCHO - 4, DESPIERTO_LADO[1] - 16)
            quitar, chat = self.adentro(DENTRO_ANCHO - 20, 12, DENTRO_ANCHO, 32), self.adentro(0, 12, 20, 32)
        else:
            centro, texto = punto_en_pantalla(66, 65), rect_en_pantalla(124, CONTENIDO_Y - 2, PANTALLA_ANCHO - 40, BARRA_Y - 18)
            quitar = rect_en_pantalla(PANTALLA_ANCHO - 32, CONTENIDO_Y, PANTALLA_ANCHO - 12, CONTENIDO_Y + 20)
            chat = quitar.translated(0, 25)
        lugar = (centro, 42.0, 0.0, texto)
        if self.platica_despierto() < 0.5:
            return lugar, None, {}
        zonas = {"voz_quitar": quitar, "voz_chat": chat}
        if self.dicho and self.por_decidir:
            ancho = (texto.width() - 6) / 2
            zonas["voz_no"] = QRectF(texto.left(), texto.bottom() - 26, ancho, 26)
            zonas["voz_si"] = zonas["voz_no"].translated(ancho + 6, 0)
            texto = texto.adjusted(0, 0, 0, -32)
        return lugar, texto if self.dicho else None, zonas

    def rect_dicho(self):
        return self.medidas_voz()[1]

    def zonas_voz(self):
        return self.medidas_voz()[2] if self.voz_on > 0.02 else {}

    def _botones_voz(self, caja, dicho):
        """La × y el globito del chat, siempre en el mismo lugar; y Sí y No cuando te pregunta algo."""
        quitar = self.hacia_adentro(caja, 20, 20, caja.center().y() + 46, 4)
        chat = quitar.translated(24 if self.lugar() == "izquierda" else -24, 0)
        zonas = {"voz_quitar": quitar}
        if max(self.voz_viva, self.rapidos) > 0.5 or time.monotonic() - self.voz_platico < 12:
            zonas["voz_chat"] = chat
        if dicho is not None and self.por_decidir:
            ancho = (dicho.width() - 24) / 2
            zonas["voz_no"] = QRectF(dicho.left() + 9, dicho.bottom() - 33, ancho, 25)
            zonas["voz_si"] = zonas["voz_no"].translated(ancho + 6, 0)
        return zonas

    def letra_dicho(self):
        letra = QFont(FUENTE_UI)
        letra.setPixelSize(13 if self.apertura < 0.5 else 15 if self.al_lado() else 14)
        letra.setWeight(QFont.DemiBold)
        return letra

    def texto_dicho(self):
        """Lo que se lee: lo que se está diciendo o, arriba, que te sigue oyendo aunque no lo llames."""
        return self.dicho[1] if self.dicho else "Te escucho" if self.voz_abierta > 0.5 and self.voz_viva < 0.5 and not self.al_lado() else ""

    def medida_dicho(self):
        """(ancho, alto) de lo que se lee."""
        if not self.texto_dicho():
            return 0.0, 0.0
        a_lo_ancho = ANCHO_DICHO if self.al_lado() else ANCHO_DICHO + 60       # arriba hay menos lugar hacia abajo
        medida = QFontMetricsF(self.letra_dicho()).boundingRect(QRectF(0, 0, a_lo_ancho, 900), Qt.TextWordWrap, self.texto_dicho())
        return math.ceil(medida.width()) + 2.0, medida.height()

    def _caja_dicho(self, caja):
        """En un costado, la cajita con lo que se está diciendo."""
        ancho, alto = self.medida_dicho()
        ancho, alto = ancho + 23, alto + 15
        if self.por_decidir:
            ancho, alto = max(ancho, 150), alto + 32
        y = caja.center().y()
        dicho = self.hacia_adentro(caja, ancho, alto, min(y - alto / 2, y + 38 - alto), 6 + 32 * self.rapidos)     # deja lugar a los botones
        return dicho if self.enrollado_k > 0.5 else self.esquivar(dicho)

    def piezas_voz(self):
        """Lo que ocupa, para que reciba tus clics (y se vea)."""
        if self.voz_on < 0.02 or self.apertura > 0.05:            # despierto va dentro de su pantalla
            return []
        (centro, radio, lente, _), dicho, zonas = self.medidas_voz()
        piezas = [caja.adjusted(-3, -3, 3, 4) for caja in zonas.values()]
        if lente > 0.01:
            piezas.append(QRectF(centro.x() - radio - 9, centro.y() - radio - 9, 2 * radio + 18, 2 * radio + 20))
        if not self.al_lado():
            piezas.append(self.rect_placa().adjusted(-9, -6, 9, 14))
            piezas.append(QRectF(VENTANA_ANCHO / 2 - 48, 0, 96, centro.y() + radio * 2.2))      # su aparato, ya crecido
        elif dicho is not None:
            piezas.append(dicho.adjusted(-3, -3, 3, 5))
        if self.zona_bajo_mouse in self.NOMBRES_VOZ and self.zona_bajo_mouse in zonas:
            piezas.append(self.rect_nombre_voz(zonas).adjusted(-3, -2, 3, 4))
        return [pieza.toAlignedRect() for pieza in piezas]

    NOMBRES_VOZ = {"voz_quitar": "Terminar", "voz_chat": "Seguir en el chat"}

    def rect_nombre_voz(self, zonas):
        boton = zonas[self.zona_bajo_mouse]
        ancho = QFontMetricsF(self.fuente_negrita).horizontalAdvance(self.NOMBRES_VOZ[self.zona_bajo_mouse]) + 16
        return QRectF(boton.center().x() - ancho / 2, boton.bottom() + 4, ancho, 16)

    # ---------- dibujo ----------
    def pintar_vuelo(self, pintor, a, centro, radio, color):
        """Entre sus ojos dormidos y el enjambre: puntos de luz que salen de cada ojo, dan una vuelta y forman la esfera."""
        v, (sale, ojo) = self.voz_on, self.lugar_ojos_dormido()
        seno, coseno = math.sin(self.tiempo * 0.6), math.cos(self.tiempo * 0.6)
        pintor.setOpacity(a * tramo(v, 0.02, 0.15) * (1 - tramo(v, 0.8, 1)))
        pintor.setPen(Qt.NoPen)
        blanco = QColor(255, 255, 255)
        for i, (px, py, pz, _) in enumerate((GRANDE if radio > 16 else CHICA)[0]):
            tarda, abre = 0.3 * _azar_fijo(i, 1), 0.42 * _azar_fijo(i, 1)
            q = tramo(v, 0.06 + tarda, 0.5 + abre)
            x, z = px * coseno + pz * seno, pz * coseno - px * seno
            suyo = sale + QPointF((1 if i % 2 else -1) * 1.175 * ojo + (_azar_fijo(i, 2) - 0.5) * ojo, (_azar_fijo(i, 3) - 0.5) * 2)
            gira, vuelta = math.sin(math.pi * q) * radio * (0.55 + 0.7 * _azar_fijo(i, 4)), q * 5 + i
            lugar = mezclar(suyo, centro + QPointF(x, py) * radio * 0.6, q) + QPointF(math.cos(vuelta), 0.8 * math.sin(vuelta)) * gira
            grande = mezclar(1.0, radio * (0.03 + 0.03 * (z + 1)), q)
            pintor.setBrush(con_transparencia(color, 90))
            pintor.drawEllipse(lugar, grande * 2.2, grande * 2.2)
            pintor.setBrush(blanco if z > 0.1 or q < 0.9 else mezclar_color(color, blanco, 0.45))
            pintor.drawEllipse(lugar, grande, grande)

    def pintar_ola_voz(self, pintor, a):
        """Al llamarlo, una luz recorre la orilla de su barra (o de su columna) hacia los dos lados."""
        largo = self.a_lo_largo()
        if self.al_lado():
            barra = largo.inverted()[0].mapRect(self.rect_pieza_lado())
            barra.setBottom(MEDIDAS_PIEZA[MATERIAL_ACTUAL].dentro + MEDIDAS_PIEZA[MATERIAL_ACTUAL].isla + 9)       # su orilla de verdad, sin adornos
        else:
            barra = self.encoger_islas().mapRect(self.barras()[0])
        pintor.save()
        pintor.setOpacity(a)
        pintor.setTransform(largo, True)
        pintar_ola(pintor, self.voz_on, largo.inverted()[0].map(self.lugar_ojos_dormido()[0]).x(), barra.left() + 12, barra.right() - 12, barra.bottom() - 1)
        pintor.restore()

    def pintar_voz(self, pintor, sueño):
        despierto, v = self.apertura > 0.5, self.voz_on
        a = self.platica_despierto() * sueño if despierto else \
            sueño * (1 - limitar(self.apertura * 8)) * abs(2 * limitar(self.enrollado_k) - 1)
        if a < 0.01 or v <= 0:
            return
        # Su llegada: sus ojos vuelan (pintar_vuelo), se arma el enjambre y al final salen las letras y los botones
        de_luz = 1 - self.voz_k["espera"]
        enjambre, letras = (1.0, a) if despierto else (mezclar(lineal(v, 0.02, 0.2), tramo(v, 0.62, 1), de_luz), a * tramo(v, 0.72, 1))
        color = mezclar_color(QColor(VOCES_LUZ.get(VARIANTE_ACTUAL, VOCES_LUZ["estandar"])[0]), QColor(LUZ_GEMINI), self.voz_gemini)
        (centro, radio, lente, _), dicho, zonas = self.medidas_voz()
        pintor.save()
        pintor.setPen(Qt.NoPen)
        fondo = lente
        if VARIANTE_ACTUAL == "relieve" and self.enrollado_k < 0.5 and not despierto:       # tapa la escala de su dial
            fondo, radio_fondo = tramo(v, 0.05, 0.4), 31.5 if self.al_lado() else radio * 1.02
        else:
            radio_fondo = radio + 3
            pintor.setOpacity(a * lente)
            sombra = QRadialGradient(centro + QPointF(0, 2), radio + 8)
            sombra.setColorAt(0.7, QColor(0, 0, 0, 130))
            sombra.setColorAt(1, QColor(0, 0, 0, 0))
            pintor.setBrush(sombra)
            pintor.drawEllipse(centro + QPointF(0, 2), radio + 8, radio + 8)
        if fondo > 0.01:                                       # su lente, de vidrio oscuro
            pintor.setOpacity(a * limitar(fondo * 1.6))
            vidrio = QRadialGradient(centro, radio_fondo)
            vidrio.setColorAt(0, QColor(29, 30, 34))
            vidrio.setColorAt(1, QColor(8, 9, 11))
            pintor.setBrush(vidrio)
            if lente > 0.01:
                pintor.setPen(QPen(con_transparencia(color, 110), 1))
            pintor.drawEllipse(centro, radio_fondo, radio_fondo)
        if not despierto and v < 1:
            if self.enrollado_k < 0.5:
                self.pintar_ola_voz(pintor, a)
            if de_luz > 0.02:
                self.pintar_vuelo(pintor, a * de_luz, centro, radio, color)
        pintor.setOpacity(a * enjambre * max(self.ojos_k, self.voz_viva))
        x, y, giro, _, _, _, _, escala = self.pose_ojos
        ancho = radio * 0.3 * self.baila_k
        pintar_enjambre(pintor, centro, radio, color, self.voz_k, self.voz_amp, self.tiempo,
                        (x * ancho, y * ancho, giro * self.baila_k, mezclar(1, escala, self.baila_k)), (radio * 0.31, radio * 0.42), self.voz_abierta)
        a = letras
        if dicho is not None:
            self.pintar_dicho(pintor, dicho, a, color if self.al_lado() and not despierto else None)
        for zona, caja in zonas.items():
            encima = self.zona_bajo_mouse == zona
            if zona in ("voz_si", "voz_no"):
                pintor.setOpacity(a)
                pintor.setPen(Qt.NoPen)
                si, tinta = zona == "voz_si", QColor(255, 255, 255) if despierto or self.al_lado() else self.tintas_placa()[0]
                fondo = color if si else con_transparencia(tinta, 60 if encima else 34)
                pintor.setBrush(fondo.lighter(112) if encima and si else fondo)
                pintor.drawRoundedRect(caja, 8, 8)
                pintor.setPen(QColor(16, 18, 24) if si else tinta)
                pintor.setFont(self.letra_dicho())
                pintor.drawText(caja, Qt.AlignCenter, "Sí" if si else "No")
                continue
            if despierto or self.al_lado():
                pintor.setOpacity(a * (1.0 if encima else mezclar(0.72, 0.95, self.voz_viva)))
                pintor.setPen(QPen(con_transparencia(color, 160 if encima else 60), 1))
                pintor.setBrush(QColor(13, 17, 24, 236))
                pintor.drawEllipse(caja.adjusted(0.5, 0.5, -0.5, -0.5))
            else:                                              # arriba son botones de su material, y se hunden
                pintor.setOpacity(a)
                caja = caja.translated(0, 1 if encima and self.mouse_presionado else 0)
                pintar_fija(pintor, ("boton_x" if zona == "voz_quitar" else "boton_chat") if VARIANTE_ACTUAL == "original" else "boton", caja.center())
                if encima:
                    pintor.setPen(Qt.NoPen)
                    pintor.setBrush(QColor(255, 255, 255, 40))
                    pintor.drawEllipse(caja)
            pintor.setPen(QPen(QColor(255, 255, 255), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            pintor.setBrush(Qt.NoBrush)
            c = caja.center()
            if zona == "voz_quitar":
                pintor.drawLine(c + QPointF(-3, -3), c + QPointF(3, 3))
                pintor.drawLine(c + QPointF(3, -3), c + QPointF(-3, 3))
            else:
                pintor.drawRoundedRect(QRectF(c.x() - 4.5, c.y() - 4.2, 9, 6.8), 2, 2)
                pintor.drawLine(c + QPointF(-1.5, 2.8), c + QPointF(-2.6, 5))
        if self.zona_bajo_mouse in self.NOMBRES_VOZ and self.zona_bajo_mouse in zonas:
            self.pintar_etiqueta(pintor, self.NOMBRES_VOZ[self.zona_bajo_mouse], self.rect_nombre_voz(zonas).center(), a)
        pintor.restore()

    def pintar_dicho(self, pintor, caja, a, color):
        """color: el de su orilla; None = dentro de su pantalla o de su placa, sin cajita."""
        pintor.setOpacity(a)
        lado, donde, suyo, tuyo = Qt.AlignLeft, caja, QColor(255, 255, 255), QColor(185, 195, 211)
        if color is not None:
            pintor.setPen(QPen(con_transparencia(color, 46), 1))
            pintor.setBrush(QColor(13, 17, 24, 238))
            pintor.drawRoundedRect(caja.adjusted(0.5, 0.5, -0.5, -0.5), 11, 11)
            donde = caja.adjusted(12, 7, -11, -7 - (32 if self.por_decidir else 0))
        elif self.al_lado():
            lado = Qt.AlignHCenter
        alto = Qt.AlignTop if lado == Qt.AlignHCenter else Qt.AlignVCenter
        if self.apertura < 0.5 and not self.al_lado():
            (suyo, tuyo), (ancho, renglones) = self.tintas_placa(), self.medida_dicho()
            lado = lado if self.enrollado_k > 0.5 else Qt.AlignHCenter
            pintor.setOpacity(a * limitar(1 - max(ancho - caja.width() - 2, renglones - caja.height() - 2, 0) / 12))      # cuando ya cabe
        pintor.setPen(tuyo if self.dicho is None or self.dicho[0] == "tu" else suyo)      # lo tuyo, más suave
        pintor.setFont(self.letra_dicho())
        pintor.drawText(donde, Qt.TextWordWrap | lado | alto, self.texto_dicho())

    # ---------- lo que tocas ----------
    def accion_voz(self, zona):
        if zona == "voz_quitar":
            self.dicho, self.por_leer, self.por_decidir, self.voz_vista = None, [], None, -99.0
            self.ia.dejar_de_platicar()
        elif zona == "voz_chat":
            self.ia.al_chat()
        else:
            (tarjeta, _), self.por_decidir, self.dicho = self.por_decidir, None, None
            tarjeta.decidir.emit(zona == "voz_si")

    def volver_a_escuchar(self):
        if self.cargar_ia():
            self.ia.platicar_ya()
            self.decir("Te escucho, dime", segundos=4, importante=True)

    def micro_a_mano(self):
        """¿Va el micrófono entre sus botones rápidos? Para platicar sin llamarlo, o para que vuelva a oírte."""
        return (bool(self.config.get("voz_a_mano")) or self.ia is not None and self.ia.espera_llamada()) and self.voz_on < 0.02
