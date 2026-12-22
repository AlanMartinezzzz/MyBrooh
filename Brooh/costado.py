"""Brooh en un costado (Ajustes → Apariencia → Lugar de Brooh: Izquierda o Derecha): aquí todo es vertical.
(Parte de Brooh; ver docs/arquitectura.md → «Brooh en un costado».)

Dormido es un riel junto a la orilla: arriba de Brooh la música y a veces tu sesión, abajo Hoy y Rendimiento (lo mismo
que en la parte superior va a su izquierda y a su derecha). Las islas crecen hacia abajo, no hacia el centro de la pantalla.
Despierto, la barra de botones va parada en la orilla y cada herramienta se acomoda a su lado, de arriba a abajo.

Costado es una parte de la clase Brooh (ventana_brooh.py): sus medidas ya son las de la ventana, sin ESCALA_ISLAS."""
import despertar
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from sistema import *
from dibujos import *
from enfoque import *
from islas import *
from materiales import *
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema

HUECO = 6                                              # entre una pieza del riel y la siguiente
DENTRO_X, DENTRO_ANCHO = 50, 180                       # lo de cada herramienta: a un lado de la barra parada
# Cada isla en Poco, Normal y Mucho: (ancho, alto). Crecen casi solo en alto, para no tapar lo que tienes abierto
MEDIDAS_LADO = {"musica": ((46, 46), (54, 108), (64, 206)), "hoy": ((46, 46), (54, 102), (64, 164)),
                "rend": ((46, 46), (54, 76), (64, 126)), "enf": ((46, 60), (54, 88), (64, 164))}
ABIERTAS_LADO = {"musica": (184, 262), "hoy": (184, 258), "rend": (184, 246), "enf": (184, 188)}   # al tocarlas
INICIAR_LADO = (46, 78)                                # «Abrir Spotify»: el logo y, debajo, ▶
NOMBRES_VISTA = ("Poco", "Normal", "Mucho")


def en_renglones(texto, ancho, medida, cuantos=2):
    """Parte un título en renglones que quepan. Lo que sobra termina en puntos suspensivos."""
    renglones, actual = [], ""
    palabras = texto.split()
    for i, palabra in enumerate(palabras):
        junto = f"{actual} {palabra}".strip()
        if not actual or medida.horizontalAdvance(junto) <= ancho:
            actual = junto
            continue
        renglones.append(actual)
        actual = palabra
        if len(renglones) == cuantos - 1:
            actual = " ".join(palabras[i:])
            break
    renglones.append(actual)
    return "\n".join(medida.elidedText(r, Qt.ElideRight, int(ancho)) for r in renglones[:cuantos])


class Costado:
    # ======================================================
    #  Dónde va cada cosa
    # ======================================================
    centro_lado = ALTO_LADO / 2                        # a qué altura de la ventana duerme Brooh
    ultima_vista = None                                # la última isla a la que le cambiaste la vista

    def aplicar_posicion_lado(self):
        """La ventana va pegada a la orilla y tan alta como quepa; Brooh queda en ella a la altura que elegiste."""
        area = self.area_lado()
        self.setFixedSize(ANCHO_LADO, min(ALTO_LADO, area.height()))
        margen = self.ALTO_PASTILLA / 2 + 4
        centro = limitar(self.config.get("altura_lado") or area.center().y(), area.top() + margen, area.bottom() + 1 - margen)
        y = limitar(int(centro - self.height() / 2), area.top(), area.bottom() + 1 - self.height())
        self.centro_lado = centro - y
        self.posicion_deseada = QPoint(area.left() if self.lugar() == "izquierda" else area.right() + 1 - ANCHO_LADO, y)
        self.move(self.posicion_deseada)

    def visible_lado(self, nombre):
        """Cuánto se ve una isla, de 0 a 1 (en el lugar de la música también va «Abrir Spotify»)."""
        if nombre == "musica":
            return max(self.mini, self.vis_iniciar)
        return getattr(self, "vis_" + nombre)

    def abierta_lado(self, nombre):
        return suave({"musica": self.extension, "hoy": self.ext_hoy, "rend": self.ext_rend, "enf": self.ext_enf}[nombre])

    def islas_del_lado(self):
        """(las de arriba de Brooh, las de abajo), en orden."""
        if self.config.get("lado_enfoque", "izquierda") == "derecha":
            return ("musica",), ("hoy", "rend", "enf")
        return ("enf", "musica"), ("hoy", "rend")

    def niveles_lado(self):
        """La vista (0, 1 o 2) con la que se muestra cada isla. Son las que elegiste; si todas juntas no caben en tu pantalla,
        se achican las otras y la última que cambiaste se queda como la pediste."""
        elegidas = self.config.get("vista_islas", {})
        niveles = {n: VISTAS_ISLA.index(elegidas[n]) if elegidas.get(n) in VISTAS_ISLA else 1 for n in MEDIDAS_LADO}
        cabe = self.height() - 8 - self.ALTO_PASTILLA
        abiertas = {"musica": self.isla_musica_abierta, "hoy": self.hoy_abierta, "rend": self.rend_abierta, "enf": self.enf_abierta}
        a_la_vista = [n for n in MEDIDAS_LADO if self.visible_lado(n) > 0.01]

        def ocupan():
            return sum((ABIERTAS_LADO[n] if abiertas[n] else MEDIDAS_LADO[n][niveles[n]])[1] + HUECO for n in a_la_vista)
        while ocupan() > cabe:
            pueden = [n for n in a_la_vista if niveles[n] > 0 and not abiertas[n]]
            if not pueden:
                break
            niveles[max(pueden, key=lambda n: (n != self.ultima_vista, niveles[n], MEDIDAS_LADO[n][niveles[n]][1]))] -= 1
        return niveles

    ALTO_PASTILLA = 116

    def medidas_vista(self, nombre):
        """(ancho, alto) de la isla en la vista que le toca."""
        return MEDIDAS_LADO[nombre][self.niveles_lado()[nombre]]

    def medida_isla_lado(self, nombre):
        k = self.abierta_lado(nombre)
        ancho, alto = (mezclar(ahora, meta, k) for ahora, meta in zip((self.ancho_isla(nombre), self.alto_isla(nombre)), ABIERTAS_LADO[nombre]))
        if nombre == "musica" and self.vis_iniciar > 0.01:        # «Abrir Spotify» y tu canción comparten lugar
            k = self.vis_iniciar / (self.vis_iniciar + self.mini)
            ancho, alto = mezclar(ancho, INICIAR_LADO[0], k), mezclar(alto, INICIAR_LADO[1], k)
        return ancho, alto

    def riel(self):
        """El lugar de Brooh dormido y de cada isla, en una sola columna: nunca se enciman, porque cada una empieza donde
        termina la anterior. Si no caben a esa altura, el riel entero sube o baja lo necesario."""
        arriba, abajo = self.islas_del_lado()
        medidas = {n: self.medida_isla_lado(n) for n in arriba + abajo}
        ocupa = {n: (medidas[n][1] + HUECO) * suave(limitar(self.visible_lado(n))) for n in medidas}
        y = self.centro_lado - self.ALTO_PASTILLA / 2 - sum(ocupa[n] for n in arriba)
        total = self.ALTO_PASTILLA + sum(ocupa.values())
        y = max(4, min(y, self.height() - 4 - total))
        lugares = {}
        for nombre in arriba + ("brooh",) + abajo:
            ancho, alto = (42, self.ALTO_PASTILLA) if nombre == "brooh" else medidas[nombre]
            separa = 0 if nombre == "brooh" else 4             # Brooh sale de la orilla; las islas flotan junto a ella
            x = self.borde_lado() + separa if self.lugar() == "izquierda" else self.borde_lado() - separa - ancho
            if nombre in arriba:                               # el hueco va del lado de Brooh
                y += ocupa[nombre]
                lugares[nombre] = QRectF(x, y - HUECO - alto, ancho, alto)
            elif nombre == "brooh":
                lugares[nombre] = QRectF(x, y, ancho, alto)
                y += alto
            else:
                lugares[nombre] = QRectF(x, y + HUECO, ancho, alto)
                y += ocupa[nombre]
        return lugares

    def rect_pastilla(self):
        """Brooh dormido en un costado: lo que se ve de su aparato, 42 x 116, plano en la orilla."""
        return self.riel()["brooh"]

    def junto_a_pastilla(self, ancho, alto):
        """Lo que va al lado de Brooh dormido, hacia el centro: su burbuja, los botones rápidos y el correo."""
        return self.esquivar(self.hacia_adentro(self.rect_pastilla(), ancho, alto, separa=14))      # 14: el mando de Original sobresale

    def esquivar(self, caja, *otras):
        """Si la caja cae encima de una isla (o de otras cosas), la recorre hacia el centro hasta que queda libre."""
        estorban = [r for n, r in self.riel().items() if n != "brooh" and self.visible_lado(n) > 0.1] + list(otras)
        if self.guardado > 0.5 or self.enrollado_k > 0.5:
            estorban = list(otras)
        for otra in sorted(estorban, key=QRectF.width):
            if otra.intersects(caja):
                caja = self.hacia_adentro(otra, caja.width(), caja.height(), caja.top(), HUECO)
        return caja

    def rayitas_lado(self, nombres):
        """Las islas guardadas: una rayita parada en la orilla por cada una, arriba o abajo de Brooh como sus islas."""
        pastilla, arriba = self.rect_pastilla(), self.islas_del_lado()[0]
        x, sube, baja, rayitas = self.borde_lado() + (2 if self.lugar() == "izquierda" else -8), pastilla.top(), pastilla.bottom(), []
        for nombre in nombres:
            if ("enf" if nombre == "enfoque" else nombre) in arriba:
                sube -= 34
                rayitas.append((nombre, QRectF(x, sube, 6, 28)))
            else:
                rayitas.append((nombre, QRectF(x, baja + 6, 6, 28)))
                baja += 34
        return rayitas

    def rect_etiqueta_lado(self, caja, texto):
        """El nombre de algo, a su lado."""
        return self.hacia_adentro(caja, QFontMetricsF(self.fuente_negrita).horizontalAdvance(texto) + 16, 20)

    def rect_nombre_rapido(self):
        return self.rect_etiqueta_lado(self.zonas_rapidos()[self.zona_bajo_mouse], self.nombre_rapido(self.zona_bajo_mouse))

    def limites_etiqueta(self):
        """Entre qué x puede ir el nombre de un botón: dentro de la pantalla y, en un costado, junto a la barra parada."""
        if not self.al_lado():
            return PANTALLA_X + 6, PANTALLA_X + PANTALLA_ANCHO - 6
        if self.apertura < 0.05:
            return 2, self.width() - 2
        barra, caja = self.rect_barra_lado(), self.rect_despierto()
        return (barra.right() + 6, caja.right() - 8) if self.lugar() == "izquierda" else (caja.left() + 8, barra.left() - 6)

    def punto_barra(self, x, fuera):
        """Un punto de la barra de botones. x: a lo largo; fuera: cuánto hacia la orilla de la pantalla. En un costado la barra
        va parada, con los mismos botones en el mismo orden."""
        if not self.al_lado():
            return punto_en_pantalla(x, BARRA_Y + fuera)
        barra = self.rect_barra_lado()
        return QPointF(barra.center().x() - fuera if self.lugar() == "izquierda" else barra.center().x() + fuera,
                       barra.top() + x - BARRA_FONDO[0])

    def rect_lienzo_lado(self):
        """La pantalla parada con su sombra."""
        caja = self.rect_despierto()
        x = 0 if self.lugar() == "izquierda" else self.borde_lado() - LIENZO_LADO[0]
        return QRectF(x, caja.top() - LIENZO_LADO_Y, *LIENZO_LADO)

    def rect_despierto(self):
        """La pantalla parada, dentro de la ventana: a la altura de Brooh dormido, sin salirse."""
        ancho, alto = DESPIERTO_LADO
        y = limitar(self.rect_pastilla().center().y() - alto / 2, 4, max(4, self.height() - alto - 4))
        x = self.borde_lado() if self.lugar() == "izquierda" else self.borde_lado() - ancho
        return QRectF(x, round(y), ancho, alto)

    def adentro(self, x0, y0, x1, y1):
        """Un rectángulo donde va lo de cada herramienta: x de 0 a DENTRO_ANCHO, y desde arriba de la pantalla."""
        caja = self.rect_despierto()
        x = caja.left() + (DENTRO_X if self.lugar() == "izquierda" else 10)
        return QRectF(x + x0, caja.top() + y0, x1 - x0, y1 - y0)

    def cuerpo_lado(self):
        """Lo que queda para la herramienta debajo de su título."""
        return self.adentro(0, 66, DENTRO_ANCHO, DESPIERTO_LADO[1] - 14)

    def rect_barra_lado(self):
        caja = self.rect_despierto()
        x = caja.left() + 8 if self.lugar() == "izquierda" else caja.right() - 42
        return QRectF(x, caja.top() + 14, 34, 320)

    def hacia_adentro(self, caja, ancho, alto, y=None, separa=8):
        """Una caja al lado de otra, hacia el centro de la pantalla."""
        x = caja.right() + separa if self.lugar() == "izquierda" else caja.left() - separa - ancho
        y = caja.center().y() - alto / 2 if y is None else y
        return QRectF(x, limitar(y, 2, max(2, self.height() - alto - 2)), ancho, alto)

    # ======================================================
    #  Islas: Poco, Normal y Mucho
    # ======================================================
    PINTAR_LADO = {"musica": ("musica_chica", "musica_grande"), "hoy": ("hoy_chica", "hoy_grande"),
                   "rend": ("rend_chica", "rend_grande"), "enf": ("enf_chica", "enf_grande")}

    def pintar_isla_lado(self, nombre, pintor, sueño):
        """Una isla parada: sale desde la orilla y, al tocarla, lo compacto se desvanece y aparece lo completo."""
        k = suave(limitar(self.mini if nombre == "musica" else self.visible_lado(nombre)))
        if k < 0.01 or (nombre == "enf" and self.sesion is None):
            return
        isla = self.riel()[nombre]
        ancho = isla.width() * k
        visible = QRectF(isla.left() if self.lugar() == "izquierda" else isla.right() - ancho, isla.top(), ancho, isla.height())
        pintor.save()
        pintor.setOpacity(sueño)
        forma = self.pintar_fondo_isla(pintor, visible)
        if k > 0.35:
            pintor.setClipPath(forma, Qt.IntersectClip)
            claro = self.config["tema"] == "claro"
            tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
            base, e = sueño * limitar((k - 0.35) / 0.65), self.abierta_lado(nombre)
            chica, grande = (getattr(self, "pintar_" + parte) for parte in self.PINTAR_LADO[nombre])
            if e < 0.6:
                pintor.setOpacity(base * (1 - e / 0.6))
                compacta = QRectF(isla.left() if self.lugar() == "izquierda" else isla.right() - self.ancho_isla(nombre), isla.top(),
                                  self.ancho_isla(nombre), isla.height())
                chica(pintor, compacta, VISTAS_ISLA.index(self.vista(nombre)), tenue)
            if e > 0.4:
                pintor.setOpacity(base * limitar((e - 0.4) / 0.6))
                grande(pintor, isla, tenue)
        pintor.restore()

    def texto_centrado(self, pintor, isla, y, alto, texto, letra, color, margen=3, renglones=1):
        """Un texto en medio de la isla. Si es largo termina en puntos suspensivos; un número se achica para caber entero."""
        ancho = isla.width() - 2 * margen
        medida = QFontMetricsF(letra)
        if renglones > 1:
            texto = en_renglones(texto, ancho, medida, renglones)
        elif medida.horizontalAdvance(texto) > ancho:
            if texto[:1].isdigit():
                letra = QFont(letra)
                letra.setPointSizeF(letra.pointSizeF() * ancho / medida.horizontalAdvance(texto))
            else:
                texto = medida.elidedText(texto, Qt.ElideRight, ancho)
        pintor.setFont(letra)
        pintor.setPen(color)
        pintor.drawText(QRectF(isla.left(), isla.top() + y, isla.width(), alto), Qt.AlignCenter, texto)

    def raya_lado(self, pintor, isla, y, tenue):
        pintor.setPen(QPen(tenue(28), 1))
        pintor.drawLine(QPointF(isla.center().x() - 11, isla.top() + y), QPointF(isla.center().x() + 11, isla.top() + y))

    def aro_lado(self, pintor, centro, radio, avance, color, tenue, grosor=3.0):
        pintor.setBrush(Qt.NoBrush)
        pintor.setPen(QPen(tenue(28), grosor))
        pintor.drawEllipse(centro, radio, radio)
        pintor.setPen(QPen(color, grosor, Qt.SolidLine, Qt.RoundCap))
        pintor.drawArc(QRectF(centro.x() - radio, centro.y() - radio, radio * 2, radio * 2), 90 * 16, -int(360 * 16 * limitar(avance)))

    # ---------- música ----------
    def avance_musica(self):
        duracion = self.musica.get("duracion", 0.0)
        return limitar(self.posicion_musica() / duracion) if duracion > 0 else None

    def zonas_musica_chica(self, isla):
        """En Mucho: ⏮ ⏯ ⏭ parados y, a su lado, el volumen como un fader."""
        x, y = isla.left() + 19, isla.top()
        zonas = {"mus_ant": QRectF(x - 10, y + 114, 20, 20), "mus_pausa": QRectF(x - 13, y + 138, 26, 26),
                 "mus_sig": QRectF(x - 10, y + 168, 20, 20)}
        riel = QRectF(isla.left() + 37, y + 114, 18, 54)
        if self.volumen.disponible:
            zonas["mus_vol"] = riel
        else:
            zonas["mus_vol_mas"] = QRectF(riel.left(), riel.top(), 18, 25)
            zonas["mus_vol_menos"] = QRectF(riel.left(), riel.top() + 28, 18, 25)
        zonas["mus_mute"] = QRectF(riel.left(), y + 172, 18, 18)
        return zonas

    def pintar_volumen_parado(self, pintor, zonas, tenue, acento):
        silencio = self.silenciado or self.nivel_volumen == 0
        self.pintar_bocina(pintor, zonas["mus_mute"].center(), COLOR_TEXTO if self.zona_bajo_mouse == "mus_mute" else COLOR_TEXTO_SUAVE,
                           silencio)
        if "mus_vol" not in zonas:
            pintor.setFont(self.fuente_negrita)
            for zona, signo in (("mus_vol_mas", "+"), ("mus_vol_menos", "−")):
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(tenue(36 if self.zona_bajo_mouse == zona else 16))
                pintor.drawRoundedRect(zonas[zona], 8, 8)
                pintor.setPen(COLOR_TEXTO)
                pintor.drawText(zonas[zona], Qt.AlignCenter, signo)
            return
        riel = zonas["mus_vol"]
        nivel = 0.0 if self.silenciado else (self.nivel_volumen if self.nivel_volumen is not None else 0.5)
        linea = QRectF(riel.center().x() - 2, riel.top(), 4, riel.height())
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(tenue(30))
        pintor.drawRoundedRect(linea, 2, 2)
        y = linea.bottom() - linea.height() * nivel
        pintor.setBrush(acento)
        pintor.drawRoundedRect(QRectF(linea.left(), y, 4, linea.bottom() - y), 2, 2)
        encima = self.zona_bajo_mouse == "mus_vol" or (self.mouse_presionado and self.zona_presionada == "mus_vol")
        pintor.setBrush(COLOR_TEXTO)                             # la perilla, atravesada como la de una consola de sonido
        pintor.drawRoundedRect(QRectF(linea.center().x() - 7, y - 3, 14, 7 if encima else 6), 3, 3)

    def pintar_musica_chica(self, pintor, isla, nivel, tenue):
        acento = self.luz_musica()
        lado = isla.width() - 12
        self.pintar_portada(pintor, QRectF(isla.left() + 6, isla.top() + 6, lado, lado), max(6, radio_isla(isla) - 6))
        if nivel == 0:
            return
        y = lado + 9
        self.texto_centrado(pintor, isla, y, 25, self.musica.get("titulo", ""), fuente("texto", 7, QFont.DemiBold), COLOR_TEXTO, renglones=2)
        if nivel == 1:
            self.pintar_ecualizador(pintor, QPointF(isla.center().x(), isla.top() + 91), acento, 1.0)
            return
        self.texto_centrado(pintor, isla, y + 25, 12, self.musica.get("artista", ""), fuente("texto", 6.5), COLOR_TEXTO_SUAVE)
        avance = self.avance_musica()
        if avance is not None:
            riel = QRectF(isla.left() + 8, isla.top() + 103, isla.width() - 16, 3)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(tenue(28))
            pintor.drawRoundedRect(riel, 1.5, 1.5)
            pintor.setBrush(acento)
            pintor.drawRoundedRect(QRectF(riel.left(), riel.top(), riel.width() * avance, 3), 1.5, 1.5)
        zonas = self.zonas_musica_chica(isla)
        for zona, signo in (("mus_ant", "prev"), ("mus_pausa", "pause" if self.musica.get("sonando") else "play"), ("mus_sig", "next")):
            self.pintar_boton_redondo(pintor, zonas[zona], signo, zona, acento, principal=zona == "mus_pausa")
        self.pintar_volumen_parado(pintor, zonas, tenue, acento)

    def zonas_musica_grande(self, caja):
        """La música completa, de arriba a abajo. Sirve para la isla abierta y para la pantalla despierta."""
        c, y = caja.center().x(), caja.top()
        zonas = {"mus_app": QRectF(c - 47, y + 14, 94, 94), "mus_app_t": QRectF(caja.left() + 10, y + 112, caja.width() - 20, 34)}
        if self.musica.get("duracion", 0.0) > 0:
            zonas["mus_progreso"] = QRectF(caja.left() + 14, y + 150, caja.width() - 28, 16)
        zonas.update(mus_ant=QRectF(c - 58, y + 187, 30, 30), mus_pausa=QRectF(c - 19, y + 183, 38, 38), mus_sig=QRectF(c + 28, y + 187, 30, 30),
                     mus_mute=QRectF(caja.left() + 14, y + 229, 22, 20))
        riel = QRectF(caja.left() + 44, y + 231, caja.width() - 62, 16)
        if self.volumen.disponible:
            zonas["mus_vol"] = riel
        else:
            zonas["mus_vol_menos"] = QRectF(riel.left(), riel.top(), riel.width() / 2 - 3, riel.height())
            zonas["mus_vol_mas"] = QRectF(riel.center().x() + 3, riel.top(), riel.width() / 2 - 3, riel.height())
        return zonas

    def pintar_musica_grande(self, pintor, caja, tenue):
        zonas, acento = self.zonas_musica_grande(caja), self.luz_musica()
        self.pintar_portada(pintor, zonas["mus_app"], 16)
        self.texto_centrado(pintor, caja, 112, 18, self.musica.get("titulo", ""), self.fuente_titulo, COLOR_TEXTO, 12)
        abre = self.zona_bajo_mouse in ("mus_app", "mus_app_t")
        self.texto_centrado(pintor, caja, 130, 15, f"Abrir en {nombre_de_app(self.musica.get('app'))}  ↗" if abre else self.musica.get("artista", ""),
                            self.fuente_texto, acento if abre else COLOR_TEXTO_SUAVE, 12)
        avance = self.avance_musica()
        if avance is None:
            self.texto_centrado(pintor, caja, 154, 16, "En vivo", self.fuente_texto, COLOR_TEXTO_SUAVE)
        else:
            riel = QRectF(zonas["mus_progreso"].left(), zonas["mus_progreso"].center().y() - 2, zonas["mus_progreso"].width(), 4)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(tenue(28))
            pintor.drawRoundedRect(riel, 2, 2)
            pintor.setBrush(acento)
            pintor.drawRoundedRect(QRectF(riel.left(), riel.top(), riel.width() * avance, 4), 2, 2)
            pintor.setBrush(COLOR_TEXTO)
            radio = 6 if self.zona_bajo_mouse == "mus_progreso" else 4.5
            pintor.drawEllipse(QPointF(riel.left() + riel.width() * avance, riel.center().y()), radio, radio)
            tiempos = QRectF(riel.left(), riel.bottom() + 5, riel.width(), 12)
            pintor.setFont(fuente("texto", 7))
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(tiempos, Qt.AlignLeft | Qt.AlignVCenter, formato_tiempo(self.posicion_musica()))
            pintor.drawText(tiempos, Qt.AlignRight | Qt.AlignVCenter, formato_tiempo(self.musica["duracion"]))
        for zona, signo in (("mus_ant", "prev"), ("mus_pausa", "pause" if self.musica.get("sonando") else "play"), ("mus_sig", "next")):
            self.pintar_boton_redondo(pintor, zonas[zona], signo, zona, acento, principal=zona == "mus_pausa")
        self.pintar_volumen(pintor, zonas, tenue)

    def pintar_iniciar_lado(self, pintor, isla, verde, encima):
        """«Abrir Spotify» parado: el logo arriba y ▶ abajo."""
        centro = QPointF(isla.center().x(), isla.top() + 21)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(verde)
        pintor.drawEllipse(centro, 11, 11)
        pintor.setPen(QPen(QColor(18, 18, 18), 1.6, Qt.SolidLine, Qt.RoundCap))
        for ancho, y in ((11, -3.2), (9, 0.3), (7, 3.4)):
            camino = QPainterPath(QPointF(centro.x() - ancho / 2, centro.y() + y))
            camino.quadTo(QPointF(centro.x(), centro.y() + y - 2.2), QPointF(centro.x() + ancho / 2, centro.y() + y + 0.8))
            pintor.drawPath(camino)
        self.pintar_boton_redondo(pintor, QRectF(centro.x() - 13, isla.top() + 41, 26, 26), "play", "mus_iniciar", verde, principal=True)

    # ---------- Hoy ----------
    def hora_partida(self):
        """(hora, minutos, AM o PM): en el costado los minutos van debajo de la hora."""
        ahora = QTime.currentTime()
        if self.doce_horas:
            return str((ahora.hour() + 11) % 12 + 1), f"{ahora.minute():02d}", "AM" if ahora.hour() < 12 else "PM"
        return f"{ahora.hour():02d}", f"{ahora.minute():02d}", ""

    def clima_de_ahora(self):
        c = self.clima
        if not c.get("ok"):
            return "nube", "--°"
        return tipo_de_clima(c.get("codigo"), c.get("es_dia", True))[0], f"{round(c['temp'])}°"

    def pintar_hoy_chica(self, pintor, isla, nivel, tenue):
        hora, minutos, sufijo = self.hora_partida()
        letra = fuente("numero", (13, 14, 18)[nivel], QFont.Bold)
        alto, y = (17, 18, 24)[nivel], (6, 8, 8)[nivel]
        self.texto_centrado(pintor, isla, y, alto, hora, letra, COLOR_TEXTO)
        self.texto_centrado(pintor, isla, y + alto, alto, minutos, letra, self.luz_musica())     # del color de tu apariencia
        if nivel == 0:
            return
        tipo, temp = self.clima_de_ahora()
        claro = self.config["tema"] == "claro"
        if nivel == 1:
            self.raya_lado(pintor, isla, 51, tenue)
            pintar_clima(pintor, tipo, QPointF(isla.center().x(), isla.top() + 66), 19, claro)
            self.texto_centrado(pintor, isla, 77, 16, temp, self.fuente_hoy, COLOR_TEXTO)
            return
        fecha = QLocale(QLocale.Spanish).toString(QDate.currentDate(), "ddd d").replace(".", "")
        self.texto_centrado(pintor, isla, 57, 13, f"{sufijo} {fecha}".strip() if len(sufijo + fecha) < 9 else fecha,
                            fuente("texto", 7), COLOR_TEXTO_SUAVE)
        self.raya_lado(pintor, isla, 76, tenue)
        pintar_clima(pintor, tipo, QPointF(isla.center().x(), isla.top() + 94), 24, claro)
        self.texto_centrado(pintor, isla, 108, 20, temp, fuente("numero", 12, QFont.Bold), COLOR_TEXTO)
        c = self.clima
        if c.get("ok") and c.get("max") is not None:
            self.texto_centrado(pintor, isla, 128, 12, f"↑ {round(c['max'])}°", fuente("texto", 7), COLOR_TEXTO_SUAVE)
            self.texto_centrado(pintor, isla, 140, 12, f"↓ {round(c['min'])}°", fuente("texto", 7), COLOR_TEXTO_SUAVE)

    def pintar_hoy_grande(self, pintor, isla, tenue):
        """La hora, la fecha, tu ciudad, la semana y el clima de las próximas horas en renglones."""
        hora, minutos, sufijo = self.hora_partida()
        claro, hoy = self.config["tema"] == "claro", QDate.currentDate()
        self.texto_centrado(pintor, isla, 8, 32, f"{int(hora)}:{minutos}" + (f" {sufijo}" if sufijo else ""), self.fuente_reloj, COLOR_TEXTO, 12)
        self.texto_centrado(pintor, isla, 40, 15, QLocale(QLocale.Spanish).toString(hoy, "dddd d 'de' MMMM").capitalize(),
                            self.fuente_texto, COLOR_TEXTO_SUAVE, 10)
        ciudad = self.clima.get("ciudad") or self.config.get("ciudad_clima") or ciudad_de_mi_zona()
        encima = self.zona_bajo_mouse == "hoy_ciudad"
        letra = QFont(self.fuente_texto)
        letra.setUnderline(encima)
        self.texto_centrado(pintor, isla, 55, 16, QFontMetricsF(letra).elidedText(ciudad, Qt.ElideRight, 130) + "  ✎", letra,
                            COLOR_TEXTO if encima else COLOR_TEXTO_SUAVE, 8)
        izquierda, derecha = isla.left() + 12, isla.right() - 12
        lunes, paso = hoy.addDays(1 - hoy.dayOfWeek()), (derecha - izquierda) / 7
        for i, letra_dia in enumerate("LMMJVSD"):
            dia, cx = lunes.addDays(i), izquierda + paso * (i + 0.5)
            es_hoy = dia == hoy
            pintor.setFont(fuente("texto", 7))
            pintor.setPen(COLOR_LUZ if es_hoy else COLOR_TEXTO_GRIS)
            pintor.drawText(QRectF(cx - 11, isla.top() + 78, 22, 12), Qt.AlignCenter, letra_dia)
            if es_hoy:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_LUZ)
                pintor.drawEllipse(QPointF(cx, isla.top() + 101), 9.5, 9.5)
            pintor.setFont(self.fuente_negrita if es_hoy else self.fuente_texto)
            pintor.setPen(COLOR_SOBRE_LUZ if es_hoy else COLOR_TEXTO)
            pintor.drawText(QRectF(cx - 11, isla.top() + 93, 22, 16), Qt.AlignCenter, str(dia.day()))
        pintor.setPen(QPen(tenue(24), 1))
        pintor.drawLine(QPointF(izquierda, isla.top() + 119), QPointF(derecha, isla.top() + 119))
        c = self.clima
        if not c.get("ok"):
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            aviso = c.get("error") or "Buscando el clima"
            if c.get("error"):
                aviso += "\nToca la ciudad para cambiarla." if c["error"].startswith("No encontré") else "\nLo intento en un rato."
            pintor.drawText(QRectF(izquierda, isla.top() + 126, derecha - izquierda, 100), Qt.AlignCenter | Qt.TextWordWrap, aviso)
            return
        filas = [("Ahora", c["temp"], c["codigo"], c["es_dia"])]
        filas += [(hora_corta(h["hora"], self.doce_horas), h["temp"], h["codigo"], h["es_dia"]) for h in c["horas"]]
        filas = filas[:5]
        alto = 128 / len(filas)
        for i, (cuando, grados, codigo, es_dia) in enumerate(filas):
            fila = QRectF(izquierda + 6, isla.top() + 123 + i * alto, derecha - izquierda - 12, alto)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(fila, Qt.AlignLeft | Qt.AlignVCenter, cuando)
            pintar_clima(pintor, tipo_de_clima(codigo, es_dia)[0], fila.center(), 20, claro)
            pintor.setFont(self.fuente_hoy)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(fila, Qt.AlignRight | Qt.AlignVCenter, f"{round(grados)}°")

    # ---------- Rendimiento ----------
    def estado_pc(self):
        carga = max(self.rendimiento.get("cpu") or 0, self.rendimiento.get("ram") or 0)
        return carga, QColor(76, 196, 106) if carga < 70 else QColor(240, 190, 70) if carga < 90 else QColor(235, 90, 80)

    def pintar_rend_chica(self, pintor, isla, nivel, tenue):
        r, (carga, estado) = self.rendimiento, self.estado_pc()
        cpu = r.get("cpu")
        if nivel < 2:                                            # un anillo con tu procesador, del color de cómo va tu PC
            radio = (14, 17)[nivel]
            centro = QPointF(isla.center().x(), isla.top() + (23 if nivel == 0 else 28))
            self.aro_lado(pintor, centro, radio, (cpu or 0) / 100, estado, tenue)
            numero = "--" if cpu is None else str(round(cpu))
            self.texto_centrado(pintor, isla, centro.y() - isla.top() - 9, 18, numero, fuente("numero", (8, 9.5)[nivel], QFont.Bold), COLOR_TEXTO, 10)
            if nivel == 1:
                self.texto_centrado(pintor, isla, 53, 14, "CPU %", fuente("texto", 7), COLOR_TEXTO_SUAVE)
            return
        paso, letra = (isla.width() - 10) / 3, fuente("texto", 6)       # tres barras paradas, como un vúmetro
        letra.setPointSizeF(6 * min(1.0, (paso - 3) / QFontMetricsF(letra).horizontalAdvance("RAM")))   # letras anchas (Ruinas): sin tocarse
        for i, clave in enumerate(("cpu", "gpu", "ram")):
            valor, cx = r.get(clave), isla.left() + 5 + paso * (i + 0.5)
            canal = QRectF(cx - 5, isla.top() + 27, 10, 72)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(tenue(20))
            pintor.drawRoundedRect(canal, 5, 5)
            if valor is not None:
                lleno = max(10.0, canal.height() * limitar(valor / 100))
                color = QLinearGradient(canal.topLeft(), canal.bottomLeft())
                color.setColorAt(0, COLORES_RENDIMIENTO[clave].lighter(125))
                color.setColorAt(1, COLORES_RENDIMIENTO[clave].darker(110))
                pintor.setBrush(color)
                pintor.drawRoundedRect(QRectF(canal.left(), canal.bottom() - lleno, 10, lleno), 5, 5)
            pintor.setFont(fuente("numero", 7, QFont.Bold))
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(cx - paso / 2, isla.top() + 11, paso, 13), Qt.AlignCenter, "--" if valor is None else str(round(valor)))
            pintor.setFont(letra)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(cx - paso / 2 - 2, isla.top() + 102, paso + 4, 12), Qt.AlignCenter, clave.upper())

    def pintar_rend_grande(self, pintor, isla, tenue):
        r = self.rendimiento
        self.texto_centrado(pintor, isla, 8, 18, "Rendimiento", self.fuente_hoy, COLOR_TEXTO, 12)
        ram = "" if r.get("ram_usada") is None else f"{r['ram_usada']:.1f} de {r['ram_total']:.0f} GB"
        for i, (clave, nombre, detalle) in enumerate((("cpu", "CPU", "Procesador"), ("gpu", "GPU", "Gráficos"), ("ram", "RAM", ram or "Memoria"))):
            y, valor = 52 + i * 46, r.get(clave)
            self.aro_lado(pintor, QPointF(isla.left() + 34, isla.top() + y), 17, (valor or 0) / 100, COLORES_RENDIMIENTO[clave], tenue, 4)
            pintor.setFont(fuente("numero", 8.5, QFont.Bold))
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(QRectF(isla.left() + 14, isla.top() + y - 9, 40, 18), Qt.AlignCenter, "--" if valor is None else str(round(valor)))
            pintor.setFont(self.fuente_negrita)
            pintor.drawText(QRectF(isla.left() + 64, isla.top() + y - 15, 110, 15), Qt.AlignLeft | Qt.AlignVCenter, nombre)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(QRectF(isla.left() + 64, isla.top() + y, 110, 14), Qt.AlignLeft | Qt.AlignVCenter, detalle)
        pintor.setPen(QPen(tenue(24), 1))
        pintor.drawLine(QPointF(isla.left() + 14, isla.top() + 174), QPointF(isla.right() - 14, isla.top() + 174))
        velocidad = lambda v: "--" if v is None else f"{v:.1f} Mbps" if v < 100 else f"{round(v)} Mbps"
        for i, (nombre, valor) in enumerate((("↓ Bajada", velocidad(r.get("bajada"))), ("↑ Subida", velocidad(r.get("subida"))),
                                             ("Disco", "--" if r.get("disco") is None else f"{round(r['disco'])}%"))):
            fila = QRectF(isla.left() + 16, isla.top() + 179 + i * 19, isla.width() - 32, 19)
            pintor.setFont(self.fuente_texto)
            pintor.setPen(COLOR_TEXTO_SUAVE)
            pintor.drawText(fila, Qt.AlignLeft | Qt.AlignVCenter, nombre)
            pintor.setPen(COLOR_TEXTO)
            pintor.drawText(fila, Qt.AlignRight | Qt.AlignVCenter, valor)

    # ---------- enfoque ----------
    def zonas_enf_chica(self, isla):
        c = isla.center().x()
        return {"enf_pausa": QRectF(c - 14, isla.top() + 94, 28, 28), "enf_mas": QRectF(c - 11, isla.top() + 129, 22, 22)}

    def zonas_enf_grande(self, isla):
        x, ancho, y = isla.left() + 14, (isla.width() - 34) / 2, isla.top()
        return {"enf_pausa": QRectF(x, y + 128, ancho, 20), "enf_mas": QRectF(x + ancho + 6, y + 128, ancho, 20),
                "enf_terminar": QRectF(x, y + 153, ancho, 20), "enf_islas": QRectF(x + ancho + 6, y + 153, ancho, 20),
                "enf_cerrar": QRectF(isla.left(), y, isla.width(), 122)}

    def pintar_enf_chica(self, pintor, isla, nivel, tenue):
        s = self.sesion
        corriendo, acento = s.pausa is None, acento_de_luz(franja(s.luz))
        avance, color = s.restante() / max(1, s.duracion), acento if s.pausa is None else COLOR_TEXTO_GRIS
        radio = (11, 14, 20)[nivel]
        centro = QPointF(isla.center().x(), isla.top() + (20, 25, 30)[nivel])
        self.aro_lado(pintor, centro, radio, avance, color, tenue, (2.6, 3, 4)[nivel])
        if not corriendo:                                        # en pausa: ‖ adentro del anillo
            dibujar_simbolo(pintor, "pause", centro, radio * 0.9, COLOR_TEXTO_SUAVE)
        elif nivel == 2:
            self.texto_centrado(pintor, isla, centro.y() - isla.top() - 9, 18, f"{int(round(avance * 100))}%", fuente("texto", 7.5, QFont.Bold), COLOR_TEXTO_SUAVE, 14)
        self.texto_centrado(pintor, isla, (36, 46, 56)[nivel], 16, s.texto_tiempo(), fuente("numero", (8, 9, 11)[nivel], QFont.Bold), COLOR_TEXTO)
        if nivel > 0:
            self.texto_centrado(pintor, isla, (62, 73)[nivel - 1], 14, s.tema, fuente("texto", 7), COLOR_TEXTO_SUAVE, 5)
        if nivel == 2:
            for zona, caja in self.zonas_enf_chica(isla).items():
                signo = ("pause" if corriendo else "play") if zona == "enf_pausa" else "+5"
                self.pintar_boton_redondo(pintor, caja, signo, zona, acento, principal=zona == "enf_pausa")

    def pintar_enf_grande(self, pintor, isla, tenue):
        s = self.sesion
        corriendo, acento = s.pausa is None, acento_de_luz(franja(s.luz))
        self.pintar_anillo_3d(pintor, QPointF(isla.center().x(), isla.top() + 48), 32, s.restante() / max(1, s.duracion), acento, corriendo,
                              s.texto_tiempo(), "" if corriendo else "en pausa")
        self.texto_centrado(pintor, isla, 90, 17, s.tema, self.fuente_titulo, COLOR_TEXTO, 12)
        self.texto_centrado(pintor, isla, 107, 15, s.texto_proxima() if corriendo else "Toca ▶ para seguir", self.fuente_texto,
                            acento if corriendo else COLOR_TEXTO_SUAVE, 10)
        textos = {"enf_pausa": "‖ Pausa" if corriendo else "▶ Seguir", "enf_mas": "+5 min", "enf_terminar": "■ Fin", "enf_islas": "En grande ›"}
        zonas = self.zonas_enf_grande(isla)
        for zona, texto in textos.items():
            self.pintar_boton_relieve(pintor, zonas[zona], texto, self.zona_bajo_mouse == zona, principal=zona in ("enf_pausa", "enf_mas"), zona=zona)

    def zonas_isla_lado(self, nombre):
        """Lo que se puede tocar en una isla parada (los mismos nombres que en la parte superior)."""
        isla, e = self.riel()[nombre], {"musica": self.extension, "hoy": self.ext_hoy, "rend": self.ext_rend, "enf": self.ext_enf}[nombre]
        abrir = {"musica": "isla_abrir", "hoy": "hoy_abrir", "rend": "rend_abrir", "enf": "enf_abrir"}[nombre]
        if e < 0.05:
            zonas = {}
            if self.vista(nombre) == "mucho" and abs(self.alto_isla(nombre) - MEDIDAS_LADO[nombre][2][1]) < 2:
                zonas = {"musica": self.zonas_musica_chica, "enf": self.zonas_enf_chica}.get(nombre, lambda _: {})(isla)
            return {**zonas, abrir: isla}                        # la isla al final: lo de adentro gana
        if e < 0.95:
            return {}
        if nombre == "musica":
            return {**self.zonas_musica_grande(isla), "isla_cerrar": isla}
        if nombre == "hoy":
            return {"hoy_ciudad": QRectF(isla.left() + 14, isla.top() + 53, isla.width() - 28, 20), "hoy_cerrar": isla}
        return {"rend_cerrar": isla} if nombre == "rend" else self.zonas_enf_grande(isla)

    # ---------- el selector de vistas, parado ----------
    def rect_vistas_lado(self):
        """Al lado de la isla del mouse, hacia el centro. Se alinea lejos de Brooh para no taparle sus botones, y si junto
        a él hay una isla abierta se pone después de ella."""
        isla, (ancho, alto) = self.riel()[self.isla_vista], (60.0, 78.0)
        de_arriba = self.isla_vista in self.islas_del_lado()[0]
        caja = self.hacia_adentro(isla, ancho, alto, isla.bottom() - alto if de_arriba else isla.top(), 10)
        return self.esquivar(caja, self.hacia_adentro(self.rect_pastilla(), 24, 80, separa=14))

    def pintar_vistas_lado(self, pintor, sueño):
        """Poco, Normal y Mucho, uno debajo del otro."""
        caja, nivel = self.rect_vistas_lado(), VISTAS_ISLA.index(self.vista(self.isla_vista))
        claro = self.config["tema"] == "claro"
        pintor.save()
        pintor.setOpacity(sueño)
        if pintar_superficie(pintor, caja, 13, "barra") is None or MATERIAL_ACTUAL == "laca":
            pintor.setPen(QPen(COLOR_BARRA_BORDE, 1))
            cuerpo = QLinearGradient(caja.topLeft(), caja.bottomLeft())
            cuerpo.setColorAt(0, COLOR_BOTON_ENCIMA.lighter(112 if not claro else 100))
            cuerpo.setColorAt(1, COLOR_BARRA_FONDO)
            pintor.setBrush(cuerpo)
            pintor.drawRoundedRect(caja, 13, 13)
        for i, (zona, rect) in enumerate(self.zonas_barra_vista().items()):
            encima = self.zona_bajo_mouse == zona
            pintor.setPen(Qt.NoPen)
            if i == nivel:
                luz = QLinearGradient(rect.topLeft(), rect.bottomLeft())
                luz.setColorAt(0, COLOR_LUZ.lighter(112))
                luz.setColorAt(1, COLOR_LUZ.darker(118))
                pintor.setBrush(luz)
                pintor.drawRoundedRect(rect, 10, 10)
            elif encima:
                pintor.setBrush(QColor(0, 0, 0, 18) if claro else QColor(255, 255, 255, 28))
                pintor.drawRoundedRect(rect, 10, 10)
            pintor.setFont(self.fuente_negrita if i == nivel else self.fuente_texto)
            pintor.setPen(COLOR_SOBRE_LUZ if i == nivel else COLOR_TEXTO if encima else COLOR_TEXTO_SUAVE)
            pintor.drawText(rect, Qt.AlignCenter, NOMBRES_VISTA[i])
        pintor.restore()

    # ======================================================
    #  Despierto: la pantalla parada
    # ======================================================
    def pintar_despierto_lado(self, pintor, sueño):
        """Sale de la orilla como un cajón, con su barra de botones parada."""
        izquierda, caja = self.lugar() == "izquierda", self.rect_despierto()
        fuera = self.cajon()
        lienzo_ancho, lienzo_alto = LIENZO_LADO
        # Lo que todavía está detrás de la orilla no se ve
        pintor.setClipRect(QRectF(caja.left() if izquierda else caja.right() - fuera - 28, caja.top() - LIENZO_LADO_Y, fuera + 28, lienzo_alto))
        pintor.translate((fuera - caja.width()) * (1 if izquierda else -1), 0)
        pintor.setOpacity(limitar(self.apertura * 10))
        if not self.img_lado_despierto.isNull():
            pintor.save()
            pintor.translate(self.borde_lado(), caja.top() - LIENZO_LADO_Y)
            pintor.scale(1 if izquierda else -1, 1)              # la imagen es la de la orilla izquierda
            pintor.drawPixmap(QRectF(0, 0, lienzo_ancho, lienzo_alto), self.img_lado_despierto, QRectF(self.img_lado_despierto.rect()))
            pintor.restore()
        orilla = 0 if self.flota() else 30                       # redonda, y plana del lado de la orilla
        entera = caja.adjusted(-orilla, 0, 0, 0) if izquierda else caja.adjusted(0, 0, orilla, 0)
        forma = QPainterPath()
        forma.addRoundedRect(entera, 30, 30)
        luz = self.centro_ojos_inicio() if self.pantalla == "inicio" else None
        if not pintar_capa_pantalla(pintor, forma, entera, self.tiempo, luz, colgada=False):
            pintar_vidrio(pintor, forma, entera, self.tiempo, luz)
        pintar_senal(pintor, entera, forma, detras=True, fuerza=self.fuerza_senal())
        if self.apertura < 0.985:
            pintor.save()
            pintor.setClipPath(forma, Qt.IntersectClip)
            pintor.setOpacity(1 - sueño)
            despertar.pintar_acento(pintor, caja, self.apertura)
            pintor.restore()
        detalles = limitar((self.apertura - 0.55) / 0.35)
        if detalles > 0.01:
            pintor.save()
            pintor.setClipPath(forma, Qt.IntersectClip)
            pintor.setOpacity(detalles)
            self.pintar_barra(pintor, detalles)
            pintor.setOpacity(detalles)
            self.pintar_pantalla(pintor)
            self.pintar_nombre_boton_lado(pintor, detalles)
            pintar_senal(pintor, entera, forma)
            pintor.restore()
        pintor.setOpacity(1 - sueño)
        self.pintar_reflejo(pintor, forma, entera, 0.6)
        self.pintar_onda(pintor, entera, 30)

    def pintar_nombre_boton_lado(self, pintor, opacidad):
        """El nombre del botón bajo el mouse, junto a la barra y encima de lo que haya."""
        boton = next(((x, nombre) for zona, _, x, nombre in BARRA if zona == self.zona_bajo_mouse), None)
        brillo = self.brillo.get(self.zona_bajo_mouse, 0.0)
        if boton is None or brillo < 0.05 or self.pantalla not in ("inicio", "aviso"):
            return
        nombre = f"{self.sesion.tema} · faltan {self.sesion.texto_tiempo()}" if self.zona_bajo_mouse == "enfoque" and self.sesion is not None else boton[1]
        self.pintar_etiqueta(pintor, nombre, self.punto_barra(boton[0], 0), opacidad * brillo)

    def pintar_inicio_lado(self, pintor):
        """Los ojos arriba y, debajo, tu música o tu día."""
        opacidad = pintor.opacity()
        claro = self.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
        if self.panel_musica > 0.01:
            pintor.setOpacity(opacidad * suave(self.panel_musica))
            self.pintar_musica_grande(pintor, self.rect_panel_musica(), tenue)
        elif self.panel_tablero > 0.01:
            pintor.setOpacity(opacidad * suave(self.panel_tablero))
            self.pintar_tablero(pintor)
        pintor.setOpacity(opacidad)

    def temas_a_la_vista(self):
        return 4 if self.al_lado() else 2                      # parada caben más

    # ---------- enfoque ----------
    def zonas_enfoque_lado(self):
        zonas = {"e_menos": self.adentro(2, 129, 28, 155), "e_mas": self.adentro(152, 129, 178, 155)}
        for i, minutos in enumerate(MINUTOS_RAPIDOS):
            zonas[f"dur_{minutos}"] = self.adentro(20, 206 + i * 28, 160, 230 + i * 28)
        zonas["e_empezar"] = self.adentro(4, 300, 176, 330)
        return zonas

    def zonas_vivo_lado(self):
        return {"v_pausa": self.adentro(68, 238, 112, 282), "v_mas": self.adentro(16, 244, 48, 276), "v_terminar": self.adentro(132, 244, 164, 276)}

    # ---------- captura ----------
    def zonas_captura_lado(self):
        if getattr(self, "ver_historial", False):
            zonas = {"c_volver": self.adentro(0, 64, 62, 80), "c_borrar": self.adentro(126, 64, 180, 80)}
            for i in range(self.desde_copiado, min(len(self.copiados), self.desde_copiado + self.POR_PAGINA_COPIADOS)):
                y = 102 + (i - self.desde_copiado) * 38
                zonas[f"c_item_{i}"] = self.adentro(0, y, DENTRO_ANCHO, y + 34)
            return zonas
        zonas = {"c_recortar": self.adentro(0, 68, DENTRO_ANCHO, 262)}
        if self.copiados:
            zonas["c_historial"] = self.adentro(30, 278, 150, 300)
        return zonas

    def partes_recortar(self, boton):
        """Dónde va cada parte de la tarjeta de recortar: (mini pantalla, tijera, título, qué hace, formatos)."""
        ancho = boton.width()
        renglon = lambda y, alto: QRectF(boton.left() + 6, boton.top() + y, ancho - 12, alto)
        return (QRectF(boton.left() + 14, boton.top() + 14, ancho - 28, 84), QPointF(boton.center().x(), boton.top() + 116),
                renglon(134, 20), renglon(154, 15), renglon(169, 13))
