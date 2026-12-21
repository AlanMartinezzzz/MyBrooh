"""La ventana de la Libreta: tus materias, sus hojas y la hoja abierta.
Lo que se guarda vive en libreta.py, y el papel donde escribes en hoja.py."""
import contextlib

from comun import *
from utilidades import *
from temas import *
from dibujos import pintar_icono
from libreta import COLORES_MATERIA, Libreta, cuando, leer_tarea, nombre_de_archivo, ruta_libre, sin_acentos
from hoja import FONDOS, GROSORES, TINTAS, Mesa
from materiales import pintar_pozo
from cuadros import Calendario, Cuadro, abrir_cuadro, cuadro_texto, redondo, rgba
from ventanas import VentanaPintada
from PySide6.QtCore import QMimeData
from PySide6.QtWidgets import QComboBox
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema

UTILES = [("escribir", "letra", "Escribir"), ("pluma", "pluma", "Pluma"), ("marcador", "marcador", "Marcador"), ("goma", "goma", "Goma"),
          ("lazo", "lazo", "Lazo")]
FORMATOS = [("titulo", "Título", 60), ("lista", "Lista", 52), ("pendiente", "Pendiente", 82), ("negrita", "Negrita", 68),
            ("subrayado", "Subrayado", 84)]
AYUDAS = {"listas": "Mostrar u ocultar tus listas  Ctrl+L", "deshacer": "Deshacer  Ctrl+Z", "rehacer": "Rehacer  Ctrl+Y",
          "fondo": "Cambiar el papel", "zoom": "Ver la hoja a lo ancho  Ctrl+0", "menos": "Alejar", "mas": "Acercar"}
VERDE, AMBAR = QColor("#5fc98f"), QColor("#e6a23c")
FILA_MATERIA, FILA_HOJA, FILA_TEMA = 38, 46, 30


class VentanaLibreta(VentanaPintada):
    ANCHO, ALTO, TITULO = 1120, 700, "Libreta"
    ZOOM_MAXIMO = 1.15                                       # más grande es más hoja, no letras más grandes
    leida = Signal(object, str)                              # (archivo, su texto): llega del hilo que lo leyó

    def __init__(self, brooh):
        super().__init__(brooh)
        self.libreta = Libreta()
        self.materias = []                                   # sus nombres, para no leer el disco en cada dibujo
        self.materia, self.hoja, self.sucia = "", None, False
        self.globo, self.cola = None, []                     # lo que dice Brooh abajo de la hoja, y las tareas por acomodar
        self.corrido = {"materias": 0.0, "hojas": 0.0}       # cuánto bajaste en cada lista
        self.soltando = self.insistio = False
        self.setAcceptDrops(True)
        self.mesa = Mesa(self)
        self.mesa.cambio.connect(self.al_cambiar)
        self.mesa.movida.connect(self.update)
        self.abre = {modo: float(modo == "escribir") for modo, *_ in UTILES}      # el útil en uso se abre y dice su nombre
        self.opciones_k, self.opciones_lado = 1.0, 1         # sus opciones, entrando por un lado al cambiar de útil
        self.con_listas, self.listas_k, self.fotos = True, 1.0, {}      # tus listas a la izquierda, y lo que se mueve al esconderlas
        self.busca = QLineEdit(self)
        self.busca.setPlaceholderText("Buscar en todo")
        self.busca.setAcceptDrops(False)
        self.busca.textChanged.connect(self.al_buscar)
        self.campos = [QComboBox(self), QComboBox(self)]     # materia y tema, al acomodar algo
        for campo, dice in zip(self.campos, ("Materia", "Tema")):
            campo.setEditable(True)
            campo.setInsertPolicy(QComboBox.NoInsert)
            campo.lineEdit().setPlaceholderText(dice)
            campo.lineEdit().returnPressed.connect(self.acomodar)
            campo.hide()
        self.campos[0].currentTextChanged.connect(self.ofrecer_temas)
        self.leida.connect(self.proponer)
        self.reloj_guardar = QTimer(self)                    # se guarda solo, cuando dejas de escribir un momento
        self.reloj_guardar.setSingleShot(True)
        self.reloj_guardar.setInterval(800)
        self.reloj_guardar.timeout.connect(self.guardar)
        QApplication.instance().aboutToQuit.connect(self.guardar)
        materias = self.libreta.materias()
        if self.libreta.hojas:                               # sigue donde te quedaste
            self.abrir(max(self.libreta.hojas, key=lambda h: h.ruta.stat().st_mtime))
        else:
            self.elegir_materia(materias[0] if materias else "")

    # ---------- dónde va cada cosa ----------
    def partes(self):
        t = self.tarjeta()
        arriba, abajo = t.top() + 58, t.bottom() - 16
        listas = suave(self.listas_k)
        a = t.left() - 430 * (1 - listas)                    # escondidas, tus listas quedan afuera por la izquierda
        boton = t.left() + 38 + QFontMetricsF(self.fuente_titulo).horizontalAdvance(self.TITULO)      # cada estilo tiene su letra
        x, barra = a + 446, mezclar(boton + 46, t.left() + 446, listas)
        alto_globo = 104 if self.globo else 0
        return {"listas": QRectF(boton, t.top() + 14, 28, 28),
                "materias": QRectF(a + 16, arriba, 184, abajo - arriba - 130),
                "nueva_materia": QRectF(a + 16, abajo - 122, 184, 30),
                "soltar": QRectF(a + 16, abajo - 82, 184, 82),
                "busca": QRectF(a + 216, arriba, 214, 32),
                "hojas": QRectF(a + 216, arriba + 40, 214, abajo - arriba - 82),
                "nueva": QRectF(a + 216, abajo - 34, 214, 34),
                "barra": QRectF(barra, t.top() + 11, t.right() - 88 - barra, 34),
                "opciones": QRectF(x, arriba - 2, t.right() - 16 - x, 30),
                "hoja": QRectF(x, arriba + 36, t.right() - 16 - x, abajo - arriba - 72 - alto_globo),
                "globo": QRectF(x, abajo - 30 - alto_globo, t.right() - 16 - x, alto_globo - 6),
                "pie": QRectF(x, abajo - 28, t.right() - 16 - x, 28)}

    def repartir(self):
        """Pone en su lugar lo que no está pintado: la hoja, el buscador y los dos campos."""
        self.materias = self.libreta.materias()
        if self.k < 0.995 or self.fotos:                     # mientras algo se mueve, solo se ve su dibujo
            for cosa in (self.mesa, self.busca, *self.campos):
                cosa.hide()
            return
        z, p = self.escala_ventana(), self.partes()
        g = p["globo"]
        lugares = [(self.mesa, p["hoja"]), (self.busca, p["busca"]),
                   *((c, QRectF(g.left() + 14 + i * 172, g.bottom() - 42, 164, 30)) for i, c in enumerate(self.campos))]
        texto, letra = color_ventana("texto"), QFont(self.fuente)
        letra.setPointSizeF(self.fuente.pointSizeF() * z)
        radio = redondo(15)
        estilo = (f"border: 1px solid {rgba(color_ventana('vidrio', 46))}; border-radius: {radio * z:.0f}px; color: {rgba(texto)};"
                  f"background: {rgba(color_ventana('canal'))}; padding: 0 {10 * z:.0f}px;")
        lista = QColor(*fondo_ventanas()[0][:3])
        for cosa, r in lugares:
            cosa.setGeometry(QRectF(r.x() * z, r.y() * z, r.width() * z, r.height() * z).toRect())
            if cosa is not self.mesa:
                cosa.setFont(letra)
                cosa.setStyleSheet(f"QLineEdit, QComboBox {{ {estilo} }} QComboBox QLineEdit {{ border: 0; background: transparent; padding: 0 }}"
                                   f"QComboBox::drop-down {{ border: 0; width: {20 * z:.0f}px }}"
                                   f"QAbstractItemView {{ background: {lista.name()}; color: {rgba(texto)};"
                                   f"selection-background-color: {COLOR_LUZ.name()}; selection-color: {COLOR_SOBRE_LUZ.name()} }}")
        self.mesa.fondo_mesa = mesa = lista.darker(112)
        self.mesa.setStyleSheet(
            f"QScrollBar {{ background: {mesa.name()}; width: {10 * z:.0f}px; height: {10 * z:.0f}px; margin: 0 }}"
            f"QScrollBar::handle {{ background: rgba(140,140,150,150); border-radius: {3 * z:.0f}px; margin: 2px; min-height: 30px; min-width: 30px }}"
            "QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0 }"
            "QScrollBar::add-page, QScrollBar::sub-page { background: transparent }")
        self.busca.setVisible(bool(self.libreta.hojas) and self.con_listas)
        self.mesa.setVisible(self.hoja is not None)
        for campo in self.campos:
            campo.setVisible(bool(self.globo and self.globo.get("que")))

    def paso(self):
        for modo, k in self.abre.items():
            meta = float(modo == self.mesa.modo)
            self.abre[modo] = meta if abs(meta - k) < 0.004 else k + (meta - k) * 0.2
        self.opciones_k += (1 - self.opciones_k) * 0.18
        if self.fotos:
            meta = float(self.con_listas)
            self.listas_k += (meta - self.listas_k) * 0.17
            if abs(meta - self.listas_k) < 0.004:
                self.listas_k, self.fotos = meta, {}
                self.repartir()
        super().paso()

    def animando(self):
        return super().animando() or bool(self.fotos) or self.opciones_k < 0.995 or any(0 < k < 1 for k in self.abre.values())

    def mostrar_listas(self):
        """Esconde tus listas para que la hoja use todo el ancho, o las regresa. Mientras, se mueven fotos: no se traba."""
        if self.fotos or self.k < 0.995:
            return
        self.fotos = {"hoja": self.mesa.grab()} if self.hoja else {"": None}
        if self.busca.isVisible():
            self.fotos["busca"] = self.busca.grab()
        self.con_listas = not self.con_listas
        self.repartir()

    def usar(self, modo):
        if modo != self.mesa.modo:
            orden = [m for m, *_ in UTILES]
            self.opciones_lado = 1 if orden.index(modo) > orden.index(self.mesa.modo) else -1
            self.opciones_k = 0.0
            self.mesa.usar(modo)

    # ---------- abrir, escribir, guardar ----------
    def abrir(self, hoja):
        self.guardar()
        self.hoja, self.materia = hoja, hoja.materia
        self.mesa.abrir(hoja, self.libreta.color(hoja.materia))
        self.sucia = False
        self.repartir()
        self.update()

    def elegir_materia(self, materia):
        self.guardar()
        self.busca.clear()
        self.corrido["hojas"] = 0.0
        hoja = next((h for h in self.libreta.hojas if h.materia == materia), None)
        self.materia = materia
        if hoja:
            self.abrir(hoja)
        else:
            self.hoja = None
            self.repartir()
            self.update()

    def al_cambiar(self):
        self.sucia = True
        self.reloj_guardar.start()

    def guardar(self):
        """Guarda la hoja abierta si cambió. False si no se pudo: sigue pendiente y se intenta otra vez."""
        self.reloj_guardar.stop()
        if not self.sucia or self.hoja is None:
            return True
        self.hoja.datos.update(self.mesa.datos())
        if self.libreta.guardar(self.hoja):
            self.sucia = self.insistio = False
            self.update()
            return True
        self.decir("No pude guardar", "Revisa el espacio de tu disco. Tu hoja sigue abierta.", ("guardar_ya", "Intentar otra vez"))
        return False

    def closeEvent(self, evento):
        if not self.guardar() and not self.insistio:         # la segunda vez sí se cierra: ya te avisé
            self.insistio = True
            evento.ignore()
            return
        super().closeEvent(evento)

    def al_buscar(self):
        self.corrido["hojas"] = 0.0
        self.update()

    def grupos(self):
        """[(tema, hojas)] de la materia. Al buscar, agrupa por materia lo encontrado en toda la libreta."""
        texto = self.busca.text().strip()
        if texto:
            halladas = self.libreta.buscar(texto)
            return [(m, hojas) for m in self.materias if (hojas := [h for h in halladas if h.materia == m])]
        suyas = [h for h in self.libreta.hojas if h.materia == self.materia]
        return [(t, [h for h in suyas if h.tema == t]) for t in sorted({h.tema for h in suyas}, key=sin_acentos)]

    # ---------- las listas ----------
    def filas_materias(self):
        zona = self.partes()["materias"]
        return [(m, QRectF(zona.left(), zona.top() + i * FILA_MATERIA - self.corrido["materias"], zona.width(), FILA_MATERIA - 4))
                for i, m in enumerate(self.materias)]

    def filas_hojas(self):
        """[(tema o hoja, rect)] de arriba a abajo."""
        zona, filas = self.partes()["hojas"], []
        y = zona.top() - self.corrido["hojas"]
        for tema, hojas in self.grupos():
            filas.append((tema, QRectF(zona.left(), y, zona.width(), FILA_TEMA)))
            y += FILA_TEMA
            for hoja in hojas:
                filas.append((hoja, QRectF(zona.left(), y, zona.width(), FILA_HOJA - 4)))
                y += FILA_HOJA
        return filas

    def wheelEvent(self, evento):
        punto, p = evento.position() / self.escala_ventana(), self.partes()
        for cual, filas in (("materias", self.filas_materias), ("hojas", self.filas_hojas)):
            if p[cual].contains(punto):
                hechas = filas()
                fondo = hechas[-1][1].bottom() + self.corrido[cual] if hechas else 0
                self.corrido[cual] = limitar(self.corrido[cual] - evento.angleDelta().y() * 0.6, 0, max(0, fondo - p[cual].bottom()))
                self.update()

    def zonas(self):
        zonas, p = super().zonas(), self.partes()
        zonas["listas"] = p["listas"]
        if not self.con_listas or self.fotos:
            return zonas | self.zonas_hoja(p)
        for i, (_, r) in enumerate(self.filas_materias()):
            if (r := r.intersected(p["materias"])).height() > 8:
                zonas[f"materia={i}"] = r
        for i, (_, r) in enumerate(self.filas_hojas()):
            if (r := r.intersected(p["hojas"])).height() > 8:
                zonas[f"fila={i}"] = r
        zonas["nueva_materia"], zonas["soltar"] = p["nueva_materia"], p["soltar"]
        if self.materia:
            zonas["nueva"] = p["nueva"]
        return zonas | self.zonas_hoja(p)

    def zonas_utiles(self, b):
        """Los útiles de la barra: el que está en uso es más ancho, porque lleva su nombre."""
        zonas, x, letra = {}, b.left() + 4, QFontMetricsF(self.fuente_negrita)
        for modo, _, nombre in UTILES:
            ancho = 36 + (letra.horizontalAdvance(nombre) + 8) * suave(self.abre[modo])
            zonas[f"modo={modo}"] = QRectF(x, b.top() + 3, ancho, b.height() - 6)
            x += ancho
        return zonas

    def zonas_opciones(self, o):
        """Lo que se puede cambiar del útil en uso, y a la derecha el papel y el zoom."""
        x, arriba, modo, mesa = o.right(), o.top() + 1, self.mesa.modo, self.mesa
        zonas = {}
        for zona, ancho in (("mas", 26), ("zoom", 50), ("menos", 26), ("fondo", 74)):
            zonas[zona] = QRectF(x - ancho, arriba, ancho, 28)
            x -= ancho + (10 if zona == "menos" else 2)
        x = o.left()
        if modo == "escribir":
            for formato, _, ancho in FORMATOS:
                zonas[f"formato={formato}"] = QRectF(x, arriba, ancho, 28)
                x += ancho + 8
        elif modo in ("pluma", "marcador") or mesa.elegidos:
            for color, _ in TINTAS["marcador" if modo == "marcador" else "pluma"]:
                zonas[f"tinta={color}"] = QRectF(x, arriba, 28, 28)
                x += 28
            x += 12
        if modo in GROSORES:
            for nivel in range(3):
                zonas[f"grosor={nivel}"] = QRectF(x + nivel * 34, arriba, 32, 28)
        elif mesa.elegidos:
            zonas["quitar_elegidos"] = QRectF(x, arriba, 70, 28)
        return zonas

    def zonas_hoja(self, p):
        zonas = {}
        if self.hoja is not None:
            b = p["barra"]
            zonas |= self.zonas_utiles(b) | self.zonas_opciones(p["opciones"])
            x = b.left() + 4 + sum(zonas[f"modo={modo}"].width() for modo, *_ in UTILES) + 14
            for i, zona in enumerate(("deshacer", "rehacer")):
                zonas[zona] = QRectF(x + i * 32, b.top() + 3, 28, 28)
            zonas["entregar"] = QRectF(b.right() - 130, b.top() + 2, 130, 30)
            pie, letra = p["pie"], QFontMetricsF(self.fuente_chica)
            x = pie.left()
            for zona, texto in (("mover", self.texto_lugar()), ("fecha", self.texto_fecha())):
                ancho = min(230, letra.horizontalAdvance(texto) + 34)
                zonas[zona] = QRectF(x, pie.top(), ancho, pie.height())
                x += ancho + 8
            if self.hoja.archivo:
                ancho = min(pie.right() - x, letra.horizontalAdvance(self.texto_archivo()) + 34)
                zonas["archivo"] = QRectF(pie.right() - ancho, pie.top(), ancho, pie.height())
        if self.globo:
            x = p["globo"].right() - 14
            for zona, texto in self.globo["botones"]:        # de derecha a izquierda: el principal va en la orilla
                ancho = QFontMetricsF(self.fuente_negrita).horizontalAdvance(texto) + 30
                zonas[zona] = QRectF(x - ancho, p["globo"].bottom() - 42, ancho, 30)
                x -= ancho + 8
        return zonas

    def texto_lugar(self):
        return f"{self.hoja.materia}, {self.hoja.tema}"

    def texto_fecha(self):
        return "Entregada" if self.hoja.datos.get("entregada") else cuando(self.hoja.datos.get("entrega")) or "Poner fecha"

    def texto_archivo(self):
        return ("Abrir " if self.hoja.archivo.is_file() else "No encuentro ") + self.hoja.archivo.name

    # ---------- tocar ----------
    def sonido_de(self, zona):
        return "tic" if "=" in zona else "clic"

    def ayuda_de(self, zona):
        cual, _, valor = zona.partition("=")
        if cual == "modo":
            i = [m for m, *_ in UTILES].index(valor)
            return f"{UTILES[i][2]}  Ctrl+{i + 1}"
        if cual == "tinta":
            return dict(TINTAS["pluma"] + TINTAS["marcador"]).get(valor, "")
        if cual == "grosor":
            return ("Fino", "Medio", "Grueso")[int(valor)]
        return AYUDAS.get(zona) or super().ayuda_de(zona)

    def al_tocar(self, zona, punto):
        if zona == "cerrar" and self.globo:                  # Esc o ✕: primero quita lo que está diciendo
            zona = "globo_no"
        cual, _, valor = zona.partition("=")
        if cual == "materia":
            self.elegir_materia(self.filas_materias()[int(valor)][0])
        elif cual == "fila":
            cosa = self.filas_hojas()[int(valor)][0]
            if not isinstance(cosa, str) and cosa is not self.hoja:
                self.abrir(cosa)
        elif cual == "modo":
            self.usar(valor)
        elif cual == "tinta":
            self.mesa.ajustar(tinta=valor)
        elif cual == "grosor":
            self.mesa.ajustar(grosor=int(valor))
        elif cual == "formato":
            self.mesa.poner_formato(valor)
        elif zona == "quitar_elegidos":
            self.mesa.cambiar_elegidos(None)
        elif zona in ("deshacer", "rehacer"):
            hacer = self.mesa.que_deshace()[zona]
            if hacer:
                hacer()
        elif zona == "zoom":
            self.mesa.escalar(1.0)
        elif zona in ("menos", "mas"):
            self.mesa.escalar(self.mesa.zoom * (1.2 if zona == "mas" else 1 / 1.2))
        elif zona == "listas":
            self.mostrar_listas()
        elif zona == "fondo":
            fondos = list(FONDOS)
            self.mesa.fondo = fondos[(fondos.index(self.mesa.fondo) + 1) % len(fondos)]
            self.mesa.scene().update()
            self.al_cambiar()
        elif zona == "nueva_materia":
            self.nueva_materia()
        elif zona == "nueva":
            self.hoja_nueva()
        elif zona == "soltar":
            self.brooh.dialogo_abierto = True
            rutas, _ = QFileDialog.getOpenFileNames(self, "Elige tus tareas", str(Path.home()))
            self.brooh.dialogo_abierto = False
            self.recibir(map(Path, rutas))
        elif zona == "archivo" and self.hoja.archivo.is_file():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.hoja.archivo)))
        elif zona == "mover":
            self.preguntar_lugar({"hoja": self.hoja}, "¿A dónde va esta hoja?", "Escribe un nombre nuevo si no está.",
                                 self.hoja.materia, self.hoja.tema)
        elif zona == "fecha":
            self.poner_fecha()
        elif zona == "entregar":
            self.preparar_entrega()
        elif zona == "acomodar":
            self.acomodar()
        elif zona == "guardar_ya":
            self.globo = None
            self.guardar()
        elif zona == "borrar_ya":
            self.borrar()
        elif zona == "carpeta":
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.hoja.ruta.parent)))
        elif zona == "repisa":
            self.a_la_repisa()
        elif zona == "globo_no":
            self.globo = None
            self.siguiente()
        else:
            super().al_tocar(zona, punto)
        self.repartir()
        self.update()

    def keyPressEvent(self, evento):
        con_ctrl, tecla = evento.modifiers() & ~Qt.KeypadModifier == Qt.ControlModifier, evento.key()
        if con_ctrl and tecla == Qt.Key_N and self.materia:
            self.hoja_nueva()
        elif con_ctrl and tecla == Qt.Key_F:
            if not self.con_listas:
                self.mostrar_listas()
            self.busca.setFocus()
        elif con_ctrl and tecla == Qt.Key_L:
            self.mostrar_listas()
        elif con_ctrl and self.hoja and Qt.Key_1 <= tecla <= Qt.Key_5:
            self.usar(UTILES[tecla - Qt.Key_1][0])
        else:
            super().keyPressEvent(evento)

    def menu_de(self, zona):
        """[(texto, qué hace)] del clic derecho."""
        cual, _, valor = (zona or "").partition("=")
        if cual == "materia":
            materia = self.filas_materias()[int(valor)][0]
            return [("Cambiar nombre", lambda: self.renombrar(self.libreta.carpeta / materia)),
                    ("Cambiar color", lambda: self.cambiar_color(materia)),
                    ("Borrar materia", lambda: self.pedir_borrar(materia))]
        if cual == "fila":
            cosa = self.filas_hojas()[int(valor)][0]
            if isinstance(cosa, str):
                return [] if self.busca.text().strip() else \
                    [("Hoja nueva aquí", lambda: self.hoja_nueva(cosa)),
                     ("Cambiar nombre", lambda: self.renombrar(self.libreta.carpeta / self.materia / cosa))]
            self.abrir(cosa)
            lista = cosa.datos.get("entregada")
            return [("Marcar sin entregar" if lista else "Marcar como entregada", lambda: self.marcar(not lista)),
                    ("Mover", lambda: self.al_tocar("mover", None)), ("Poner fecha", self.poner_fecha),
                    ("Borrar hoja", lambda: self.pedir_borrar(cosa))]
        return []

    def contextMenuEvent(self, evento):
        opciones = self.menu_de(self.zona_en(QPointF(evento.pos()) / self.escala_ventana()))
        if opciones:
            menu = QMenu(self)
            for texto, hacer in opciones:
                menu.addAction(texto, hacer)
            menu.exec(evento.globalPos())
            menu.deleteLater()

    # ---------- materias y hojas ----------
    def preguntar(self, titulo, texto="", valor="", si="Guardar"):
        self.brooh.dialogo_abierto = True
        respuesta = cuadro_texto(titulo, texto, valor, si, self)
        self.brooh.dialogo_abierto = False
        return respuesta or ""

    def nueva_materia(self):
        nombre = self.preguntar("¿Cómo se llama tu materia?", si="Crear")
        if nombre:
            self.guardar()
            try:
                materia, tema = self.libreta.lugar(nombre)
            except OSError:
                self.no_se_pudo()
                return
            self.elegir_materia(materia)
            if self.hoja is None:
                self.hoja_nueva(tema)

    def hoja_nueva(self, tema=""):
        self.guardar()
        self.busca.clear()
        tema = tema or (self.hoja.tema if self.hoja and self.hoja.materia == self.materia else "")
        try:
            hoja = self.libreta.nueva_hoja(self.materia, tema, fondo=self.mesa.fondo)
        except OSError:
            self.no_se_pudo()
            return
        self.abrir(hoja)
        self.usar("escribir")
        self.mesa.enfocar(self.mesa.titulo)

    def no_se_pudo(self):
        self.decir("No pude hacerlo", "Cierra ese archivo si está abierto en otro programa y prueba otra vez.")

    def renombrar(self, carpeta):
        nombre = self.preguntar("¿Cómo se llama ahora?", valor=carpeta.name)
        if not nombre or not self.guardar():
            return
        abierta = self.hoja.ruta.name if self.hoja else ""
        tema = self.hoja.tema if self.hoja else ""
        try:
            if not self.libreta.renombrar(carpeta, nombre):
                self.decir("Ya existe ese nombre", "Prueba con otro, o mueve las hojas una por una.")
                return
        except OSError:
            self.no_se_pudo()
            return
        nombre = nombre_de_archivo(nombre)
        de_materia = carpeta.parent == self.libreta.carpeta
        materia = nombre if de_materia and carpeta.name == self.materia else self.materia
        tema = tema if de_materia or tema != carpeta.name else nombre
        self.hoja = None                                     # la libreta se leyó otra vez: hay que abrir la hoja nueva, no la de antes
        hoja = next((h for h in self.libreta.hojas if (h.materia, h.tema, h.ruta.name) == (materia, tema, abierta)), None)
        self.abrir(hoja) if hoja else self.elegir_materia(materia)

    def cambiar_color(self, materia):
        ahora = self.libreta.color(materia)
        n = COLORES_MATERIA.index(ahora) if ahora in COLORES_MATERIA else -1
        self.libreta.pintar_materia(materia, COLORES_MATERIA[(n + 1) % len(COLORES_MATERIA)])
        self.mesa.color_materia = QColor(self.libreta.color(self.materia))
        self.mesa.viewport().update()

    def pedir_borrar(self, cosa):
        cuantas = sum(h.materia == cosa for h in self.libreta.hojas) if isinstance(cosa, str) else 0
        nombre = cosa if isinstance(cosa, str) else cosa.titulo or "Sin título"
        self.decir(f"¿Borro {nombre}?", (f"Con sus {cuantas} hojas. " if cuantas > 1 else "") + "La encuentras en la papelera.",
                   ("borrar_ya", "Borrar"), ("globo_no", "Cancelar"))
        self.globo["borrar"] = cosa

    def borrar(self):
        cosa, self.globo = self.globo["borrar"], None
        if self.hoja is not None and cosa in (self.hoja, self.hoja.materia):
            self.guardar()
        hecho = self.libreta.borrar_materia(cosa) if isinstance(cosa, str) else self.libreta.borrar(cosa)
        if not hecho:
            self.no_se_pudo()
            return
        self.hoja, self.sucia = None, False
        materias = self.libreta.materias()
        self.elegir_materia(self.materia if self.materia in materias else materias[0] if materias else "")

    def marcar(self, entregada):
        self.hoja.datos["entregada"] = entregada
        self.sucia = True
        self.guardar()

    def poner_fecha(self):
        dia = QDate.fromString(str(self.hoja.datos.get("entrega")), Qt.ISODate)
        dias = Calendario(dia if dia.isValid() else QDate.currentDate())
        cuadro = Cuadro("¿Para cuándo es?", botones=(("Quitar fecha", 2), ("Cancelar", 0), ("Guardar", 1)), cosas=[("", dias)], padre=self)
        dias.activated.connect(lambda _: cuadro.responder(1))
        self.brooh.dialogo_abierto = True
        respuesta = abrir_cuadro(cuadro)
        self.brooh.dialogo_abierto = False
        if respuesta:
            self.hoja.datos["entrega"] = dias.selectedDate().toString(Qt.ISODate) if respuesta == 1 else None
            self.marcar(False)

    # ---------- lo que dice Brooh abajo de la hoja ----------
    def decir(self, titulo, texto, *botones):
        self.globo = {"titulo": titulo, "texto": texto, "botones": botones or [("globo_no", "Entendido")]}
        self.repartir()
        self.update()

    def preguntar_lugar(self, que, titulo, texto, materia="", tema=""):
        """Pregunta materia y tema. que: {"ruta", "leido"} si es una tarea nueva, o {"hoja"} si solo se muda."""
        self.decir(titulo, texto, ("acomodar", "Guardar"), ("globo_no", "Cancelar"))
        self.globo["que"] = que
        self.campos[0].clear()
        self.campos[0].addItems(self.libreta.materias())
        self.campos[0].setCurrentText(materia)
        self.ofrecer_temas(materia)
        self.campos[1].setCurrentText(tema)
        self.repartir()
        if not materia:
            self.campos[0].setFocus()

    def ofrecer_temas(self, materia):
        escrito = self.campos[1].currentText()
        temas = self.libreta.temas(materia) if materia in self.libreta.materias() else []
        self.campos[1].clear()
        self.campos[1].addItems(temas)
        self.campos[1].setCurrentText(escrito if escrito in temas else "")

    # ---------- tareas que sueltas ----------
    def dragEnterEvent(self, evento):
        if any(u.isLocalFile() for u in evento.mimeData().urls()):
            evento.setDropAction(Qt.CopyAction)              # siempre una copia: el archivo tuyo no se toca
            evento.accept()
            self.soltando = True
            self.update()

    dragMoveEvent = dragEnterEvent

    def dragLeaveEvent(self, evento):
        self.soltando = False
        self.update()

    def dropEvent(self, evento):
        self.soltando = False
        evento.setDropAction(Qt.CopyAction)
        evento.accept()
        self.recibir(Path(u.toLocalFile()) for u in evento.mimeData().urls() if u.isLocalFile())

    def recibir(self, rutas):
        rutas = list(rutas)
        self.cola += [r for r in rutas if r.is_file()]
        if self.cola and not (self.globo and self.globo.get("que")):
            self.siguiente()
        elif rutas and not self.cola:
            self.decir("Eso no lo puedo guardar", "Suelta archivos, no carpetas.")

    def siguiente(self):
        """Lee la siguiente tarea de la fila en otro hilo: una larga no congela la ventana."""
        if not self.cola:
            return
        ruta = self.cola.pop(0)
        self.decir("Leyendo tu tarea", ruta.name, ("globo_no", "Cancelar"))
        self.globo["leyendo"] = ruta

        def leer():
            texto = leer_tarea(ruta)
            with contextlib.suppress(RuntimeError):          # cerraste la ventana mientras leía
                self.leida.emit(ruta, texto)
        threading.Thread(target=leer, daemon=True).start()

    def proponer(self, ruta, texto):
        if not self.globo or self.globo.get("leyendo") != ruta:
            return                                           # la cancelaste
        lugar, que = self.libreta.adivinar(ruta.name, texto), {"ruta": ruta, "leido": texto}
        if lugar:
            self.preguntar_lugar(que, f"Esto parece de {lugar[0]}", f"Guardo {ruta.name} en {lugar[1]}.", *lugar)
        else:
            self.preguntar_lugar(que, "¿De qué es?", f"{ruta.name}. La próxima vez me acuerdo.")

    def acomodar(self):
        if not self.globo or not self.globo.get("que"):
            return
        que, (materia, tema) = self.globo["que"], (c.currentText().strip() for c in self.campos)
        if not materia:
            self.campos[0].setFocus()
            return
        if not self.guardar():
            return
        try:
            if "hoja" in que:
                hoja = que["hoja"]
                self.libreta.mover(hoja, materia, tema)
            else:
                hoja = self.libreta.guardar_tarea(que["ruta"], materia, tema, que["leido"])
        except OSError:
            registro.exception("Libreta: no pude acomodar un archivo")
            self.no_se_pudo()
            return
        self.globo = None
        self.busca.clear()
        self.abrir(hoja)
        self.siguiente()

    # ---------- entregar ----------
    def preparar_entrega(self):
        """El PDF para enviar. Si no le escribiste nada encima, tu archivo ya está listo tal como es."""
        if not self.guardar():
            return
        hoja, suyo = self.hoja, self.hoja.archivo if self.hoja.archivo and self.hoja.archivo.is_file() else None
        if self.mesa.vacia() and suyo is None:
            self.decir("Esta hoja está vacía", "Escribe algo o suelta tu tarea y la preparo.")
            return
        lista = suyo
        if not self.mesa.vacia():
            lista = hoja.pdf or ruta_libre(hoja.ruta.parent, nombre_de_archivo(hoja.titulo) + " entrega", ".pdf")
            try:
                self.mesa.hacer_pdf(lista)
            except OSError:
                registro.exception("Libreta: no pude hacer el PDF")
                self.decir("No pude hacer el PDF", "Si lo tienes abierto, ciérralo y prueba otra vez.")
                return
            hoja.datos["pdf"] = lista.name
        self.marcar(True)
        self.decir("Lista para enviar", lista.name, ("repisa", "A la Repisa"), ("carpeta", "Ver carpeta"), ("globo_no", "Listo"))
        self.globo["lista"] = lista

    def a_la_repisa(self):
        datos = QMimeData()
        datos.setUrls([QUrl.fromLocalFile(str(self.globo["lista"]))])
        self.brooh.repisa.recibir(datos)
        self.decir("Está en la Repisa", "Arrástrala desde ahí a tu correo o a la página de tu escuela.")

    # ---------- dibujo ----------
    def pintar_contenido(self, pintor):
        p = self.partes()
        if self.con_listas or self.fotos:
            t = self.tarjeta()
            pintor.save()
            pintor.setClipRect(QRectF(t.left() + 2, t.top(), max(0, p["hoja"].left() - t.left() - 2), t.height()))
            self.pintar_materias(pintor, p)
            self.pintar_hojas(pintor, p)
            pintor.restore()
        for parte, foto in self.fotos.items():
            if foto is not None:
                pintor.setRenderHint(QPainter.SmoothPixmapTransform)
                pintor.drawPixmap(p[parte], foto, QRectF(foto.rect()))
        self.icono_redondo(pintor, "listas", "panel", self.con_listas)
        if self.hoja is None:
            self.pintar_vacia(pintor, p["hoja"])
        else:
            self.pintar_barra(pintor, p["barra"])
            self.pintar_opciones(pintor, p["opciones"])
            self.pintar_pie(pintor)
        if self.globo:
            self.pintar_globo(pintor, p["globo"])

    def texto(self, pintor, rect, texto, letra, color, lado=Qt.AlignLeft):
        pintor.setFont(letra)
        pintor.setPen(color)
        pintor.drawText(rect, lado | Qt.AlignVCenter, pintor.fontMetrics().elidedText(texto, Qt.ElideRight, int(rect.width())))

    def fila(self, pintor, rect, zona, elegida):
        if elegida or self.encima == zona:
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(color_ventana("vidrio", 34 if elegida else 16))
            radio = redondo(10)
            pintor.drawRoundedRect(rect, radio, radio)

    def pintar_materias(self, pintor, p):
        pintor.save()
        pintor.setClipRect(p["materias"], Qt.IntersectClip)
        for i, (materia, r) in enumerate(self.filas_materias()):
            self.fila(pintor, r, f"materia={i}", materia == self.materia)
            pintar_icono(pintor, "libreta", QPointF(r.left() + 18, r.center().y()), 0.95, QColor(self.libreta.color(materia)))
            self.texto(pintor, r.adjusted(36, 0, -34, 0), materia, self.fuente, color_ventana("texto"))
            self.texto(pintor, r.adjusted(0, 0, -12, 0), str(sum(h.materia == materia for h in self.libreta.hojas)), self.fuente_chica,
                       color_ventana("tenue"), Qt.AlignRight)
        pintor.restore()
        self.boton(pintor, p["nueva_materia"], "Nueva materia", "nueva_materia")
        r, viva = p["soltar"], self.soltando or self.encima == "soltar"
        radio = redondo(12)
        pintor.setBrush(con_transparencia(COLOR_LUZ, 40) if viva else Qt.NoBrush)
        pintor.setPen(QPen(COLOR_LUZ if viva else color_ventana("tenue"), 1.3, Qt.DashLine))
        pintor.drawRoundedRect(r.adjusted(1, 1, -1, -1), radio, radio)
        pintor.setFont(self.fuente_chica)
        pintor.setPen(color_ventana("texto" if viva else "suave"))
        pintor.drawText(r.adjusted(14, 6, -14, -6), Qt.AlignCenter | Qt.TextWordWrap, "Suelta aquí una tarea y la guardo en su lugar")

    def pintar_hojas(self, pintor, p):
        filas = self.filas_hojas()
        pintor.save()
        pintor.setClipRect(p["hojas"], Qt.IntersectClip)
        for i, (cosa, r) in enumerate(filas):
            if isinstance(cosa, str):
                self.texto(pintor, r.adjusted(10, 6, -10, 0), cosa, self.fuente_chica, color_ventana("tenue"))
                continue
            self.fila(pintor, r, f"fila={i}", cosa is self.hoja)
            self.texto(pintor, QRectF(r.left() + 10, r.top() + 3, r.width() - 20, 20), cosa.titulo or "Sin título", self.fuente_negrita,
                       color_ventana("texto"))
            color = VERDE if cosa.datos.get("entregada") else AMBAR if cuando(cosa.datos.get("entrega")) else color_ventana("suave")
            self.texto(pintor, QRectF(r.left() + 10, r.top() + 21, r.width() - 20, 18), cosa.abajo, self.fuente_chica, color)
        pintor.restore()
        if not filas and self.busca.text().strip():
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(p["hojas"].adjusted(10, 14, -10, 0), Qt.AlignTop | Qt.TextWordWrap, "No encontré nada con esa palabra.")
        if self.materia:
            self.boton(pintor, p["nueva"], "Hoja nueva", "nueva", principal=True)

    def pintar_vacia(self, pintor, r):
        titulo, texto = (("Aún no hay hojas aquí", "Toca Hoja nueva, o suelta una tarea.") if self.materia else
                         ("Tu libreta está vacía", "Crea tu primera materia, o suelta aquí una tarea."))
        centro = QRectF(r.left(), r.center().y() - 30, r.width(), 30)
        pintar_icono(pintor, "libreta", centro.center() - QPointF(0, 56), 3.4, COLOR_LUZ)
        self.texto(pintor, centro, titulo, self.fuente_titulo, color_ventana("texto"), Qt.AlignHCenter)
        self.texto(pintor, centro.translated(0, 30), texto, self.fuente, color_ventana("suave"), Qt.AlignHCenter)

    def icono_redondo(self, pintor, zona, icono, vivo=True):
        centro = self.zonas()[zona].center()
        color = QColor(self.boton_redondo(pintor, centro, zona, 14))
        color.setAlphaF(color.alphaF() * (1 if vivo else 0.35))
        pintar_icono(pintor, icono, centro, 0.82 + 0.16 * math.sin(self.rebote.get(zona, 0.0) * math.pi), color)

    def pintar_barra(self, pintor, b):
        zonas = self.zonas()
        celdas = [zonas[f"modo={modo}"] for modo, *_ in UTILES]
        canal = QRectF(b.left(), b.top(), celdas[-1].right() + 4 - b.left(), b.height())
        radio = redondo(canal.height() / 2)
        pintor.setPen(Qt.NoPen)
        if not pintar_pozo(pintor, canal, radio):
            pintor.setBrush(color_ventana("canal"))
            pintor.drawRoundedRect(canal, radio, radio)
        pesos = [self.abre[modo] for modo, *_ in UTILES]     # la píldora va del útil de antes al nuevo, según cuánto abrió cada uno
        entre = sum(pesos) or 1
        izquierda, derecha = (sum(k * borde for k, borde in zip(pesos, bordes)) / entre
                              for bordes in ([c.left() for c in celdas], [c.right() for c in celdas]))
        color_vivo = self.pildora(pintor, QRectF(izquierda, celdas[0].top(), derecha - izquierda, celdas[0].height()))
        for celda, (modo, icono, nombre) in zip(celdas, UTILES):
            zona, k = f"modo={modo}", suave(self.abre[modo])
            if self.encima == zona and k < 0.1:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(color_ventana("vidrio", 22))
                pintor.drawRoundedRect(celda.adjusted(2, 0, -2, 0), 13, 13)
            color = color_vivo if k > 0.5 else color_ventana("texto" if self.encima == zona else "suave")
            pintar_icono(pintor, icono, QPointF(celda.left() + 18, celda.center().y()),
                         0.86 + 0.2 * math.sin(self.rebote.get(zona, 0.0) * math.pi), color)
            if k > 0.05:
                pintor.save()
                pintor.setClipRect(celda, Qt.IntersectClip)
                pintor.setOpacity(pintor.opacity() * k)
                self.texto(pintor, QRectF(celda.left() + 34, celda.top(), 90, celda.height()), nombre, self.fuente_negrita, color)
                pintor.restore()
        for zona, puede in self.mesa.que_deshace().items():
            self.icono_redondo(pintor, zona, zona, bool(puede))
        self.boton(pintor, zonas["entregar"], "Preparar entrega", "entregar", principal=True)

    def pintar_opciones(self, pintor, o):
        """Lo que cambia según el útil: entra deslizándose desde el lado del útil que tocaste."""
        zonas, mesa, k = self.zonas_opciones(o), self.mesa, suave(limitar(self.opciones_k))
        pintor.save()
        pintor.setOpacity(k)
        pintor.translate((1 - k) * 26 * self.opciones_lado, 0)
        for formato, nombre, _ in FORMATOS:
            if f"formato={formato}" in zonas:
                self.boton(pintor, zonas[f"formato={formato}"], nombre, f"formato={formato}")
        for zona in [z for z in zonas if z.startswith("tinta=")]:
            c, color = zonas[zona].center(), zona[6:]
            puesta = mesa.modo != "lazo" and color == mesa.tinta
            radio = (8.5 if self.encima == zona else 7.5) * (1 + 0.25 * math.sin(self.rebote.get(zona, 0.0) * math.pi))
            pintor.setPen(QPen(color_ventana("vidrio", 90), 1))
            pintor.setBrush(QColor(color))
            pintor.drawEllipse(c, radio, radio)
            if puesta:
                pintor.setBrush(Qt.NoBrush)
                pintor.setPen(QPen(COLOR_LUZ, 1.8))
                pintor.drawEllipse(c, radio + 3.4, radio + 3.4)
        if mesa.modo in GROSORES:
            suyo = mesa.utiles[mesa.modo][1]
            caja = QRectF(zonas["grosor=0"])
            caja.translate(34 * self.hacia("grosor", float(suyo)), 0)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(con_transparencia(COLOR_LUZ, 60))
            pintor.drawRoundedRect(caja, redondo(10), redondo(10))
            for nivel, ancho in enumerate((2, 4, 7.5)):
                c, color = zonas[f"grosor={nivel}"].center(), color_ventana("texto" if nivel == suyo or self.encima == f"grosor={nivel}" else "suave")
                if mesa.modo == "goma":
                    pintor.setPen(QPen(color, 1.5))
                    pintor.setBrush(Qt.NoBrush)
                    pintor.drawEllipse(c, 2 + ancho, 2 + ancho)
                else:
                    pintor.setPen(QPen(color, ancho, Qt.SolidLine, Qt.RoundCap))
                    pintor.drawLine(c - QPointF(8, 0), c + QPointF(8, 0))
        elif mesa.modo == "lazo":
            if mesa.elegidos:
                self.boton(pintor, zonas["quitar_elegidos"], "Borrar", "quitar_elegidos")
            else:
                self.texto(pintor, o, "Encierra tus trazos para moverlos o cambiarles el color.", self.fuente_chica, color_ventana("suave"))
        pintor.restore()
        self.boton(pintor, zonas["fondo"], FONDOS[mesa.fondo], "fondo")
        for zona, texto in (("menos", "−"), ("zoom", f"{round(mesa.zoom * 100)} %"), ("mas", "+")):
            self.fila(pintor, zonas[zona], zona, False)
            self.texto(pintor, zonas[zona], texto, self.fuente_chica if zona == "zoom" else self.fuente_negrita,
                       color_ventana("texto" if self.encima == zona else "suave"), Qt.AlignHCenter)

    def pintar_pie(self, pintor):
        zonas = self.zonas()
        fecha = VERDE if self.hoja.datos.get("entregada") else AMBAR if self.hoja.datos.get("entrega") else None
        for zona, icono, texto, color in (("mover", "folder", self.texto_lugar(), None), ("fecha", "reloj", self.texto_fecha(), fecha),
                                          ("archivo", "doc", self.texto_archivo() if self.hoja.archivo else "", None)):
            if zona in zonas:
                r = zonas[zona]
                self.fila(pintor, r, zona, False)
                color = color or color_ventana("texto" if self.encima == zona else "suave")
                pintar_icono(pintor, icono, QPointF(r.left() + 14, r.center().y()), 0.75, color)
                self.texto(pintor, r.adjusted(27, 0, -4, 0), texto, self.fuente_chica, color)

    def pintar_globo(self, pintor, r):
        radio = redondo(14)
        pintor.setPen(Qt.NoPen)
        if not pintar_pozo(pintor, r, radio):
            pintor.setBrush(color_ventana("canal"))
            pintor.drawRoundedRect(r, radio, radio)
        self.texto(pintor, QRectF(r.left() + 16, r.top() + 10, r.width() - 32, 22), self.globo["titulo"], self.fuente_negrita,
                   color_ventana("texto"))
        self.texto(pintor, QRectF(r.left() + 16, r.top() + 30, r.width() - 32, 20), self.globo["texto"], self.fuente_chica,
                   color_ventana("suave"))
        zonas = self.zonas()
        for i, (zona, texto) in enumerate(self.globo["botones"]):
            self.boton(pintor, zonas[zona], texto, zona, principal=i == 0)
