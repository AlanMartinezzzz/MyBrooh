"""La ventana de la Agenda: el mes con tus tareas y las fechas de tus plataformas, y al lado lo que sigue.
Los calendarios se leen en agenda.py, y las hojas en libreta.py."""
from datetime import date

from comun import *
from utilidades import *
from temas import *
from dibujos import pintar_icono
from agenda import GUIAS, enlace_de_calendario, juntar
from libreta import Libreta, cuando
from cuadros import Calendario, Cuadro, abrir_cuadro, cuadro_si_no, cuadro_texto, redondo
from ventanas import VentanaPintada
from PySide6.QtWidgets import QCompleter
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")
DIAS = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")
VERDE, AMBAR = QColor("#5fc98f"), QColor("#e6a23c")
FILA, FILA_CALENDARIO, FICHA = 50, 46, 17                  # lo que mide cada pendiente, cada calendario y cada título del mes
MATERIA_SUELTA = "Mis tareas"                              # si no dices de qué materia es


class VentanaAgenda(VentanaPintada):
    ANCHO, ALTO, TITULO = 1040, 660, "Agenda"
    ZOOM_MAXIMO = 1.25

    def __init__(self, brooh):
        super().__init__(brooh)
        self.agenda = brooh.agenda
        hoy = QDate.currentDate()
        self.mes = QDate(hoy.year(), hoy.month(), 1)
        self.dia = None                                      # el día que tocaste, o None: lo que sigue
        self.lado = "lista"                                  # lo de la derecha: "lista", "calendarios" o el nombre de una guía
        self.corrido = 0.0
        self.libreta, self.pendientes = None, []
        self.agenda.cambio.connect(self.al_cambiar_agenda)
        self.recargar()

    # ---------- lo que se ve ----------
    def recargar(self):
        """Con la Libreta abierta usa sus mismas hojas: así ninguna pisa lo que guarda la otra."""
        v = self.brooh.ventana_libreta
        self.libreta = v.libreta if v is not None and v.isVisible() else Libreta()
        self.pendientes = juntar(self.libreta.hojas, self.agenda.eventos(), set(self.agenda.hechos))
        for p in self.pendientes:                            # tu profesor cambió la fecha: la hoja se entera
            if p.hoja and p.evento and p.hoja.datos.get("agenda_dia") != p.evento["dia"]:
                p.hoja.datos["entrega"] = p.hoja.datos["agenda_dia"] = p.evento["dia"]
                self.guardar_hoja(p.hoja)
        self.update()

    def guardar_hoja(self, hoja):
        self.libreta.guardar(hoja)
        v = self.brooh.ventana_libreta
        if v is not None and v.isVisible():                  # su lista también cambia
            v.repartir()
            v.update()

    def al_cambiar_agenda(self):
        if self.isVisible():                                 # cerrada no lee nada: al abrirse otra vez se recarga
            self.recargar()

    def changeEvent(self, evento):
        if evento.type() == QEvent.ActivationChange and self.isActiveWindow():       # quizá cambiaste algo en la Libreta
            self.recargar()
        super().changeEvent(evento)

    def lista(self):
        """Lo de ese día, o lo que falta desde hoy. Lo atrasado solo si es de tu Libreta: lo demás quizá ya lo entregaste."""
        if self.dia:
            return [p for p in self.pendientes if p.dia == self.dia]
        hoy = date.today().isoformat()
        return [p for p in self.pendientes if not p.hecha and (p.dia >= hoy or p.evento is None)]

    def color_de(self, p):
        return QColor(p.color or self.libreta.color(p.materia))

    def ir_a(self, dia):
        """Abre ese día, en su mes."""
        fecha = QDate.fromString(dia, Qt.ISODate)
        self.mes, self.dia, self.lado, self.corrido = QDate(fecha.year(), fecha.month(), 1), dia, "lista", 0.0
        self.update()

    # ---------- dónde va cada cosa ----------
    def partes(self):
        return self.recordar("partes", self.calcular_partes)

    def calcular_partes(self):
        t = self.tarjeta()
        lado = QRectF(t.right() - 312, t.top() + 58, 292, t.height() - 78)
        return {"mes": QRectF(t.left() + 20, t.top() + 58, lado.left() - t.left() - 40, t.height() - 78), "lado": lado,
                "filas": lado.adjusted(0, 36, 0, -46), "pie": QRectF(lado.left(), lado.bottom() - 34, lado.width(), 34)}

    def celdas(self):
        """[(QDate, rect)] de las seis semanas que se ven."""
        r = self.partes()["mes"].adjusted(0, 24, 0, 0)
        primero = QLocale.system().firstDayOfWeek().value
        desde = self.mes.addDays(-((self.mes.dayOfWeek() - primero) % 7))
        ancho, alto = r.width() / 7, r.height() / 6
        return [(desde.addDays(i), QRectF(r.left() + i % 7 * ancho, r.top() + i // 7 * alto, ancho, alto)) for i in range(42)]

    def renglones(self):
        """Los de la derecha: [(zona, cosa, rect)]."""
        f = self.partes()["filas"]
        if self.lado == "lista":
            return [(f"fila={i}", p, QRectF(f.left(), f.top() + i * FILA - self.corrido, f.width(), FILA - 6)) for i, p in enumerate(self.lista())]
        if self.lado != "calendarios":
            return []
        salen = [(f"calendario={i}", c, QRectF(f.left(), f.top() + i * FILA_CALENDARIO - self.corrido, f.width(), FILA_CALENDARIO - 6))
                 for i, c in enumerate(self.agenda.calendarios)]
        y = f.top() + len(salen) * FILA_CALENDARIO + 30 - self.corrido
        ancho = (f.width() - 8) / 2
        return salen + [(f"guia={nombre}", nombre, QRectF(f.left() + i % 2 * (ancho + 8), y + i // 2 * 42, ancho, 34))
                        for i, (nombre, *_) in enumerate(GUIAS)]

    def zonas(self):
        return self.recordar("zonas", self.calcular_zonas)

    def calcular_zonas(self):
        zonas, p = super().zonas(), self.partes()
        t, pie = self.tarjeta(), p["pie"]
        x, y = t.left() + 40 + QFontMetricsF(self.fuente_titulo).horizontalAdvance(self.TITULO), t.top() + 14      # cada estilo tiene su letra
        zonas |= {"antes": QRectF(x, y, 26, 26), "despues": QRectF(x + 32, y, 26, 26),
                  "hoy": QRectF(p["mes"].right() - 64, y, 64, 26)}
        for dia, r in self.celdas():
            zonas[f"dia={dia.toString(Qt.ISODate)}"] = r
        for zona, cosa, r in self.renglones():
            visible = r.intersected(p["filas"])
            if visible.height() < 10:
                continue
            if zona.startswith("fila="):                     # el círculo va antes que su renglón: está encima
                zonas[f"hecha={zona[5:]}"] = QRectF(r.left(), r.top(), 34, r.height()).intersected(p["filas"])
                zonas[zona] = visible.adjusted(34, 0, 0, 0)
            elif zona.startswith("calendario="):
                zonas[f"quitar={zona[11:]}"] = QRectF(r.right() - 32, r.top(), 32, r.height()).intersected(p["filas"])
            else:
                zonas[zona] = visible
        mitad = (pie.width() - 8) / 2
        izquierda, derecha = QRectF(pie.left(), pie.top(), mitad, pie.height()), QRectF(pie.left() + mitad + 8, pie.top(), mitad, pie.height())
        if self.lado == "lista":
            zonas |= {"calendarios": izquierda, "nueva": derecha}
            if self.dia:
                zonas["seguir"] = QRectF(p["lado"].right() - 86, p["lado"].top(), 86, 26)
        elif self.lado == "calendarios":
            zonas["volver"] = izquierda
            if self.agenda.calendarios:
                zonas["leer"] = derecha
        else:
            zonas |= {"volver": izquierda, "pegar": derecha}
        return zonas

    def wheelEvent(self, evento):
        p, filas = self.partes()["filas"], self.renglones()
        if p.contains(evento.position() / self.escala_ventana()) and filas:
            fondo = filas[-1][2].bottom() + self.corrido
            self.corrido = limitar(self.corrido - evento.angleDelta().y() * 0.6, 0, max(0, fondo - p.bottom()))
            self.update()

    def ayuda_de(self, zona):
        if zona.startswith("fila="):
            p = self.lista()[int(zona[5:])]
            return "Abrir su hoja" if p.hoja else "Pasarla a tu Libreta y abrirla"
        return {"antes": "Mes anterior", "despues": "Mes siguiente", "hecha": "Marcar como hecha",
                "quitar": "Desconectar"}.get(zona.partition("=")[0]) or super().ayuda_de(zona)

    # ---------- qué hace cada botón ----------
    def al_tocar(self, zona, punto):
        que, _, cual = zona.partition("=")
        if que in ("antes", "despues"):
            self.mes = self.mes.addMonths(-1 if que == "antes" else 1)
        elif que == "hoy":
            self.ir_a(QDate.currentDate().toString(Qt.ISODate))
        elif que == "dia":
            if self.lado == "lista" and self.dia == cual:
                self.dia = None                              # otra vez en el mismo día: vuelve lo que sigue
            else:
                self.dia, self.lado, self.corrido = cual, "lista", 0.0
        elif que == "seguir":
            self.dia, self.corrido = None, 0.0
        elif que == "fila":
            self.abrir(self.lista()[int(cual)])
        elif que == "hecha":
            self.marcar(self.lista()[int(cual)])
        elif que == "nueva":
            self.tarea_nueva()
        elif que in ("calendarios", "guia"):
            self.lado, self.corrido, self.agenda.estado = cual or que, 0.0, ""
        elif que == "volver":
            self.lado, self.corrido = ("lista" if self.lado == "calendarios" else "calendarios"), 0.0
        elif que == "leer":
            self.agenda.revisar()
        elif que == "pegar":
            self.pegar()
        elif que == "quitar":
            self.quitar(self.agenda.calendarios[int(cual)])
        else:
            super().al_tocar(zona, punto)
        self.update()

    def con_cuadro(self, preguntar):
        """Mientras hay una pregunta abierta, Brooh no se duerme ni se pone encima."""
        self.brooh.dialogo_abierto = True
        try:
            return preguntar()
        finally:
            self.brooh.dialogo_abierto = False

    def pegar(self):
        copiado = QApplication.clipboard().text()
        enlace = self.con_cuadro(lambda: cuadro_texto("Pega el enlace", "Quien lo tenga puede ver tu calendario. Brooh lo guarda con candado.",
                                                      copiado if enlace_de_calendario(copiado) else "", "Conectar", self))
        if enlace:
            self.agenda.conectar(enlace, self.lado)
            self.lado = "calendarios"

    def quitar(self, calendario):
        if self.con_cuadro(lambda: cuadro_si_no("¿Desconectar este calendario?", f"{calendario['nombre']}. Lo que pasaste a tu Libreta se queda.",
                                                "Desconectar", self, peligro=True)):
            self.agenda.quitar(calendario["id"])

    def marcar(self, p):
        if p.hoja is None:
            self.agenda.marcar(p.evento, not p.hecha)
        else:
            v = self.brooh.ventana_libreta
            if v is not None and v.isVisible() and v.hoja is p.hoja:         # está abierta: ella guarda también lo que escribes
                v.marcar(not p.hecha)
            else:
                p.hoja.datos["entregada"] = not p.hecha
                self.guardar_hoja(p.hoja)
        self.recargar()

    def abrir(self, p):
        """Su hoja en la Libreta. Si solo está en la plataforma, le hace una."""
        hoja = p.hoja
        if hoja is None:
            hoja = self.anotar(p.titulo, p.materia, p.dia, agenda=p.evento["id"], agenda_dia=p.dia, entregada=p.hecha)
        if hoja is not None:
            self.brooh.abrir_hoja(hoja)

    def anotar(self, titulo, materia, dia, **mas):
        try:
            hoja = self.libreta.nueva_hoja(materia or MATERIA_SUELTA, titulo=titulo, tipo="tarea", entrega=dia, **mas)
        except OSError:
            registro.info("Agenda: no pude crear una hoja")
            return None
        self.guardar_hoja(hoja)
        self.recargar()
        return hoja

    def tarea_nueva(self):
        titulo, materia = QLineEdit(), QLineEdit()
        titulo.setPlaceholderText("Ensayo de Historia")
        materia.setPlaceholderText(MATERIA_SUELTA)
        sugiere = QCompleter(self.libreta.materias(), materia)
        sugiere.setCaseSensitivity(Qt.CaseInsensitive)
        materia.setCompleter(sugiere)
        dias = Calendario(QDate.fromString(self.dia, Qt.ISODate) if self.dia else QDate.currentDate())
        cuadro = Cuadro("Tarea nueva", "", (("Cancelar", 0), ("Guardar", 1)), [("Qué", titulo), ("Materia", materia), ("Para cuándo", dias)], self)
        if self.con_cuadro(lambda: abrir_cuadro(cuadro)) and titulo.text().strip():
            dia = dias.selectedDate().toString(Qt.ISODate)
            self.anotar(titulo.text().strip()[:200], materia.text().strip(), dia)
            self.ir_a(dia)

    # ---------- dibujo ----------
    def texto(self, pintor, rect, texto, letra, color, lado=Qt.AlignLeft):
        pintor.setFont(letra)
        pintor.setPen(color)
        pintor.drawText(rect, lado | Qt.AlignVCenter, pintor.fontMetrics().elidedText(texto, Qt.ElideRight, int(rect.width())))

    def parrafo(self, pintor, rect, texto, letra, color):
        """Un texto en varios renglones. Devuelve dónde termina."""
        pintor.setFont(letra)
        pintor.setPen(color)
        return pintor.drawText(rect, Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, texto).bottom()

    def pintar_contenido(self, pintor):
        zonas = self.zonas()
        for zona, texto in (("antes", "‹"), ("despues", "›")):
            color = self.boton_redondo(pintor, zonas[zona].center(), zona)
            self.texto(pintor, zonas[zona].translated(0, -1.5), texto, self.fuente_titulo, color, Qt.AlignHCenter)
        r = zonas["despues"]
        self.texto(pintor, QRectF(r.right() + 14, r.top(), zonas["hoy"].left() - r.right() - 24, 26), f"{MESES[self.mes.month() - 1].capitalize()} {self.mes.year()}",
                   self.fuente_titulo, color_ventana("texto"))
        self.boton(pintor, zonas["hoy"], "Hoy", "hoy")
        self.pintar_mes(pintor)
        if self.lado == "lista":
            self.pintar_lista(pintor)
        elif self.lado == "calendarios":
            self.pintar_calendarios(pintor)
        else:
            self.pintar_guia(pintor, next(g for g in GUIAS if g[0] == self.lado))
        for zona, texto, principal in (("calendarios", "Conectar" if not self.agenda.calendarios else "Calendarios", False), ("nueva", "Tarea nueva", True),
                                       ("volver", "Volver", False), ("leer", "Actualizar", True), ("pegar", "Pegar enlace", True),
                                       ("seguir", "Ver todo", False)):
            if zona in zonas:
                self.boton(pintor, zonas[zona], texto, zona, principal=principal)

    def pintar_mes(self, pintor):
        celdas, hoy, radio = self.celdas(), QDate.currentDate(), redondo(9)
        por_dia = {}
        for p in self.pendientes:
            por_dia.setdefault(p.dia, []).append(p)
        arriba = self.partes()["mes"].top()
        for dia, r in celdas[:7]:
            self.texto(pintor, QRectF(r.left() + 8, arriba, r.width() - 8, 20), DIAS[dia.dayOfWeek() - 1], self.fuente_chica, color_ventana("tenue"))
        for dia, r in celdas:
            clave = dia.toString(Qt.ISODate)
            caja, elegido = r.adjusted(2, 2, -2, -2), clave == self.dia and self.lado == "lista"
            de_este_mes = dia.month() == self.mes.month()
            pintor.setPen(QPen(COLOR_LUZ, 1.4) if elegido else Qt.NoPen)
            pintor.setBrush(color_ventana("vidrio", 30 if self.encima == f"dia={clave}" else 16 if elegido else 10 if de_este_mes else 3))
            pintor.drawRoundedRect(caja, radio, radio)
            numero = QRectF(caja.left() + 5, caja.top() + 4, 20, 20)
            if dia == hoy:
                pintor.setPen(Qt.NoPen)
                pintor.setBrush(COLOR_LUZ)
                pintor.drawEllipse(numero)
            self.texto(pintor, numero, str(dia.day()), self.fuente_negrita if dia == hoy else self.fuente_chica,
                       COLOR_SOBRE_LUZ if dia == hoy else color_ventana("texto" if de_este_mes else "tenue"), Qt.AlignHCenter)
            suyas = por_dia.get(clave, [])
            caben = max(1, int((caja.height() - 28) // FICHA))
            se_ven = suyas if len(suyas) <= caben else suyas[:caben - 1]
            y = caja.top() + 26
            for p in se_ven:
                self.pintar_ficha(pintor, QRectF(caja.left() + 4, y, caja.width() - 8, FICHA - 2), p, 1 if de_este_mes else 0.5)
                y += FICHA
            if len(se_ven) < len(suyas):
                self.texto(pintor, QRectF(caja.left() + 8, y, caja.width() - 12, FICHA - 2), f"{len(suyas) - len(se_ven)} más",
                           self.fuente_chica, color_ventana("suave"))

    def pintar_ficha(self, pintor, r, p, fuerza):
        """Un título en su día, con el color de su materia o de su calendario. Hecho, queda apagado y tachado."""
        color, antes = self.color_de(p), pintor.opacity()
        pintor.setOpacity(antes * fuerza * (0.45 if p.hecha else 1))
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(con_transparencia(color, 70))
        pintor.drawRoundedRect(r, 4, 4)
        pintor.setBrush(color)
        pintor.drawRoundedRect(QRectF(r.left(), r.top(), 3, r.height()), 1.5, 1.5)
        letra = QFont(self.fuente_chica)
        letra.setPointSizeF(letra.pointSizeF() * 0.9)
        letra.setStrikeOut(p.hecha)
        self.texto(pintor, r.adjusted(7, 0, -3, 0), p.titulo, letra, color_ventana("texto"))
        pintor.setOpacity(antes)

    def titulo_lado(self, pintor, texto):
        r = self.partes()["lado"]
        self.texto(pintor, QRectF(r.left(), r.top(), r.width() - (92 if self.dia and self.lado == "lista" else 0), 26), texto, self.fuente_negrita,
                   color_ventana("texto"))

    def pintar_lista(self, pintor):
        f = self.partes()["filas"]
        if self.dia:
            dia = QDate.fromString(self.dia, Qt.ISODate)
            self.titulo_lado(pintor, f"{dia.day()} de {MESES[dia.month() - 1]}")
        else:
            self.titulo_lado(pintor, "Lo que sigue")
        filas = self.renglones()
        if not filas:
            pintar_icono(pintor, "calendario", QPointF(f.center().x(), f.top() + 70), 2.6, COLOR_LUZ)
            self.texto(pintor, QRectF(f.left(), f.top() + 116, f.width(), 24), "Nada para este día" if self.dia else "No debes nada",
                       self.fuente_titulo, color_ventana("texto"), Qt.AlignHCenter)
            if not self.dia:
                pintor.setFont(self.fuente_chica)
                pintor.setPen(color_ventana("suave"))
                pintor.drawText(QRectF(f.left() + 16, f.top() + 144, f.width() - 32, 60), Qt.AlignHCenter | Qt.TextWordWrap,
                                "Anota una tarea, o conecta Classroom, Teams, Moodle y otras.")
        pintor.save()
        pintor.setClipRect(f, Qt.IntersectClip)
        for zona, p, r in filas:
            if r.bottom() < f.top() or r.top() > f.bottom():
                continue
            i = zona[5:]
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(color_ventana("vidrio", 26 if self.encima == zona else 12))
            pintor.drawRoundedRect(r, redondo(10), redondo(10))
            centro, color = QPointF(r.left() + 18, r.center().y()), self.color_de(p)
            pintor.setBrush(color if p.hecha else con_transparencia(color, 60) if self.encima == f"hecha={i}" else Qt.NoBrush)
            pintor.setPen(QPen(color, 1.8))
            pintor.drawEllipse(centro, 7.5, 7.5)
            if p.hecha:
                pintor.setPen(QPen(QColor("#ffffff"), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                pintor.drawPolyline(QPolygonF([centro + QPointF(*q) for q in ((-3.4, 0.2), (-1, 2.8), (3.6, -2.6))]))
            letra = QFont(self.fuente_negrita)
            letra.setStrikeOut(p.hecha)
            self.texto(pintor, QRectF(r.left() + 36, r.top() + 4, r.width() - 46, 19), p.titulo, letra, color_ventana("suave" if p.hecha else "texto"))
            dice = "Hecha" if p.hecha else cuando(p.dia)
            self.texto(pintor, QRectF(r.left() + 36, r.top() + 22, r.width() - 46, 17), " · ".join(x for x in (dice, p.hora, p.materia) if x),
                       self.fuente_chica, VERDE if p.hecha else AMBAR if dice in ("Atrasada", "Para hoy", "Para mañana") else color_ventana("suave"))
        pintor.restore()

    def pintar_calendarios(self, pintor):
        f, hoy = self.partes()["filas"], date.today().isoformat()
        self.titulo_lado(pintor, self.agenda.estado or "Tus calendarios")
        pintor.save()
        pintor.setClipRect(f, Qt.IntersectClip)
        for zona, cosa, r in self.renglones():
            if zona.startswith("guia="):
                self.boton(pintor, r, cosa, zona)
                continue
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(color_ventana("vidrio", 12))
            pintor.drawRoundedRect(r, redondo(10), redondo(10))
            pintor.setBrush(QColor(cosa["color"]))
            pintor.drawEllipse(QPointF(r.left() + 18, r.center().y()), 5, 5)
            self.texto(pintor, QRectF(r.left() + 36, r.top() + 2, r.width() - 72, 19), cosa["nombre"], self.fuente_negrita, color_ventana("texto"))
            faltan = sum(e["dia"] >= hoy for e in cosa["eventos"])
            self.texto(pintor, QRectF(r.left() + 36, r.top() + 20, r.width() - 72, 17), cosa.get("error") or f"{faltan} por venir",
                       self.fuente_chica, AMBAR if cosa.get("error") else color_ventana("suave"))
            pintar_icono(pintor, "basura", QPointF(r.right() - 17, r.center().y()), 0.75,
                         color_ventana("texto" if self.encima == f"quitar={zona[11:]}" else "tenue"))
        y = f.top() + len(self.agenda.calendarios) * FILA_CALENDARIO - self.corrido
        self.texto(pintor, QRectF(f.left(), y, f.width(), 24), "Conectar otro" if self.agenda.calendarios else "¿Qué usa tu universidad?",
                   self.fuente_chica, color_ventana("suave"))
        y += 30 + (len(GUIAS) + 1) // 2 * 42 + 8
        self.parrafo(pintor, QRectF(f.left(), y, f.width(), 80), "Brooh solo lee las fechas. No pide tu contraseña ni cambia nada allá.",
                     self.fuente_chica, color_ventana("tenue"))
        pintor.restore()

    def pintar_guia(self, pintor, guia):
        nombre, pasos, nota = guia
        f = self.partes()["filas"]
        self.titulo_lado(pintor, f"Conectar {nombre}")
        y = f.top() + 4
        for i, paso in enumerate(pasos, 1):
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(con_transparencia(COLOR_LUZ, 60))
            pintor.drawEllipse(QPointF(f.left() + 11, y + 9), 11, 11)
            self.texto(pintor, QRectF(f.left(), y - 2, 22, 22), str(i), self.fuente_negrita, color_ventana("texto"), Qt.AlignHCenter)
            y = self.parrafo(pintor, QRectF(f.left() + 34, y, f.width() - 36, 200), paso, self.fuente, color_ventana("texto")) + 16
        self.parrafo(pintor, QRectF(f.left(), y + 6, f.width(), 120), nota, self.fuente_chica, color_ventana("suave"))
