"""La Repisa: sueltas archivos o texto encima de Brooh, él los cuida, y luego los arrastras a otra app.

De los archivos solo guarda dónde están: nunca los mueve, copia ni borra.
Se recuerda al cerrar Brooh en ~/.brooh/repisa.json."""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from dibujos import pintar_icono
from enfoque import leer_json, escribir_json
from PySide6.QtCore import QFileInfo, QMimeData
from PySide6.QtGui import QDrag, QImageReader
from PySide6.QtWidgets import QFileIconProvider
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema

ARCHIVO_REPISA = CARPETA_DATOS / "repisa.json"
POR_PAGINA = 4
TEXTO_MAXIMO = 100_000             # letras: más que eso ya es un documento


class Repisa:
    """Sus cosas son diccionarios: {"ruta": "C:/…"} o {"texto": "…"}. Brooh la pinta y le pasa el mouse."""

    def __init__(self, brooh):
        self.brooh = brooh
        guardadas = leer_json(ARCHIVO_REPISA, [])
        self.cosas = [c for c in guardadas if isinstance(c, dict) and isinstance(c.get("ruta") or c.get("texto"), str)] \
            if isinstance(guardadas, list) else []
        self.desde = 0
        self.dibujos = {}                          # ruta -> miniatura
        self.fotos = {}                            # ruta -> la foto que leyó el hilo (vacía si no es una foto)
        self.revisadas = {}                        # ruta -> (cuándo lo revisé, si existe)
        self.revisando = set()                     # rutas que un hilo está mirando ahora

    # ---------- guardar y sacar ----------
    @staticmethod
    def sirve(datos):
        return datos.hasUrls() or datos.hasText()

    def recibir(self, datos):
        """Guarda lo que soltaron. Devuelve cuántas cosas nuevas entraron."""
        nuevas = [{"ruta": u.toLocalFile()} for u in datos.urls() if u.isLocalFile()]
        texto = datos.text().strip()
        if not nuevas and 0 < len(texto) <= TEXTO_MAXIMO:      # también los enlaces del navegador
            nuevas = [{"texto": texto}]
        nuevas = [c for c in nuevas if c not in self.cosas]
        if nuevas:
            self.cosas = nuevas + self.cosas
            self.desde = 0
            escribir_json(ARCHIVO_REPISA, self.cosas)
        return len(nuevas)

    def quitar(self, cosa):
        if cosa in self.cosas:
            self.cosas.remove(cosa)
        self.rueda(0)
        escribir_json(ARCHIVO_REPISA, self.cosas)

    def existe(self, cosa):
        """¿El archivo sigue ahí? Contesta al instante lo último que se supo (al principio, que sí) y cada
        2 segundos lo vuelve a mirar en un hilo: una carpeta de red apagada tarda más de 20 s en contestar."""
        if "texto" in cosa:
            return True
        ruta = cosa["ruta"]
        cuando, esta = self.revisadas.get(ruta, (None, True))
        if ruta not in self.revisando and (cuando is None or time.monotonic() - cuando > 2):
            self.revisando.add(ruta)
            threading.Thread(target=self.revisar, args=(ruta,), daemon=True).start()
        return esta

    def revisar(self, ruta):
        """(En un hilo) Mira si el archivo existe y, la primera vez, lee su miniatura."""
        esta = False
        try:
            esta = os.path.exists(ruta)
            if esta and ruta not in self.dibujos and ruta not in self.fotos:
                self.fotos[ruta] = self.leer_foto(ruta)
        finally:
            self.revisadas[ruta] = (time.monotonic(), esta)
            self.revisando.discard(ruta)

    @staticmethod
    def leer_foto(ruta):
        lector = QImageReader(ruta)
        lector.setAutoTransform(True)              # las fotos del celular vienen giradas
        if not (lector.canRead() and lector.size().isValid()):
            return QImage()
        lector.setScaledSize(lector.size().scaled(128, 72, Qt.KeepAspectRatio))
        return lector.read()

    def cosa_de(self, zona):
        i = int(zona[7:]) if zona and zona.startswith("r_cosa_") else len(self.cosas)
        return self.cosas[i] if i < len(self.cosas) else None

    def arrastrar(self, zona):
        """Empezaste a jalar una cosa: se la damos a Windows o Mac, que la lleva hasta donde la sueltes."""
        cosa = self.cosa_de(zona)
        if cosa is None or not self.existe(cosa):
            return
        datos = QMimeData()
        if "ruta" in cosa:
            datos.setUrls([QUrl.fromLocalFile(cosa["ruta"])])
        else:
            datos.setText(cosa["texto"])
        arrastre = QDrag(self.brooh)
        arrastre.setMimeData(datos)
        arrastre.setPixmap(self.dibujo(cosa))
        # Solo copiar: con «mover», Windows se llevaría tu archivo de su carpeta
        if arrastre.exec(Qt.CopyAction) != Qt.IgnoreAction:
            self.quitar(cosa)                      # ya lo entregó

    def accion(self, zona):
        if zona == "r_vaciar":
            self.cosas = []
            self.quitar(None)
            return
        cosa = self.cosa_de(zona)
        if cosa is not None and not self.existe(cosa):
            self.quitar(cosa)
        elif cosa is not None:
            self.brooh.decir("Arrástralo a donde quieras.", segundos=3, importante=True)

    def rueda(self, pasos):
        self.desde = int(limitar(self.desde + pasos, 0, max(0, len(self.cosas) - POR_PAGINA)))

    # ---------- dibujo ----------
    def zonas(self):
        if not self.cosas:
            return {}
        ancho = (PANTALLA_ANCHO - 2 * MARGEN - 3 * 6) / POR_PAGINA
        zonas = {}
        for i in range(min(POR_PAGINA, len(self.cosas) - self.desde)):
            x = MARGEN + i * (ancho + 6)
            zonas[f"r_cosa_{self.desde + i}"] = rect_en_pantalla(x, 36, x + ancho, 92)
        zonas["r_vaciar"] = rect_en_pantalla(PANTALLA_ANCHO - MARGEN - 50, 95, PANTALLA_ANCHO - MARGEN, 109)
        return zonas

    def dibujo(self, cosa):
        """Foto: su miniatura. Otros archivos: el ícono que le pone tu sistema. Texto: una hojita."""
        clave = cosa.get("ruta", "")
        if clave not in self.dibujos:
            if clave and clave not in self.fotos:
                return self.dibujo({"texto": ""})  # el hilo de revisar() todavía no la lee: la hojita mientras tanto
            foto = QPixmap()
            if clave:
                foto = QPixmap.fromImage(self.fotos.pop(clave))
                if foto.isNull():
                    foto = QFileIconProvider().icon(QFileInfo(clave)).pixmap(48, 48)
            if foto.isNull():
                foto = QPixmap(48, 48)
                foto.fill(Qt.transparent)
                pintor = QPainter(foto)
                pintor.setRenderHint(QPainter.Antialiasing)
                pintar_icono(pintor, "doc", QPointF(24, 24), 2.4, COLOR_LUZ)
                pintor.end()
            if len(self.dibujos) > 60:
                self.dibujos.clear()
            self.dibujos[clave] = foto
        return self.dibujos[clave]

    def pintar(self, pintor):
        b = self.brooh
        if b.arrastrando_archivos or not self.cosas:
            self.pintar_hueco(pintor, b.rect_soltar(), "folder", b.arrastrando_archivos,
                              "Suéltalo aquí" if b.arrastrando_archivos else "Tu repisa está vacía",
                              "yo te lo cuido" if b.arrastrando_archivos else "Arrastra algo y te lo cuido")
            return
        claro = b.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
        pintor.setFont(b.fuente_texto)
        for zona, caja in self.zonas().items():
            encima = b.zona_bajo_mouse == zona
            pintor.setPen(Qt.NoPen)
            if zona == "r_vaciar":
                pintor.setBrush(con_transparencia(COLOR_ROJO, 60) if encima else tenue(14))
                pintor.drawRoundedRect(caja, 7, 7)
                pintor.setPen(COLOR_ROJO if encima else COLOR_TEXTO_SUAVE)
                pintor.drawText(caja, Qt.AlignCenter, "Vaciar")
                continue
            cosa = self.cosa_de(zona)
            esta = self.existe(cosa)
            pintor.setBrush(tenue(26 if encima else 10))
            pintor.drawRoundedRect(caja, 10, 10)
            foto = self.dibujo(cosa)
            lado = foto.deviceIndependentSize().scaled(caja.width() - 12, 34, Qt.KeepAspectRatio)
            pintor.save()
            pintor.setOpacity(pintor.opacity() * (1.0 if esta else 0.3))
            pintor.drawPixmap(QRectF(caja.center().x() - lado.width() / 2, caja.top() + 21 - lado.height() / 2 - (1.5 if encima else 0),
                                     lado.width(), lado.height()), foto, QRectF(foto.rect()))
            pintor.restore()
            nombre = Path(cosa["ruta"]).name if "ruta" in cosa else " ".join(cosa["texto"][:80].split())
            pintor.setPen(COLOR_TEXTO if esta else COLOR_TEXTO_GRIS)
            pintor.drawText(QRectF(caja.left() + 4, caja.bottom() - 16, caja.width() - 8, 14), Qt.AlignCenter,
                            pintor.fontMetrics().elidedText(nombre if esta else "Ya no está", Qt.ElideMiddle if "ruta" in cosa else Qt.ElideRight, int(caja.width() - 8)))
        total = len(self.cosas)
        cuenta = f"{self.desde + 1}–{min(total, self.desde + POR_PAGINA)} de {total} · usa la rueda" if total > POR_PAGINA \
            else "Arrástralos a donde los necesites"
        pintor.setPen(COLOR_TEXTO_GRIS)
        pintor.drawText(rect_en_pantalla(MARGEN + 2, 95, PANTALLA_ANCHO - 70, 109), Qt.AlignVCenter | Qt.AlignLeft, cuenta)

    def pintar_hueco(self, pintor, zona, icono, vivo, primera, segunda):
        """Un lugar donde soltar cosas (se enciende cuando traes algo encima)."""
        pintor.setPen(QPen(COLOR_LUZ if vivo else COLOR_LINEA, 1.2, Qt.DashLine))
        pintor.setBrush(con_transparencia(COLOR_LUZ, 40 if vivo else 0))
        pintor.drawRoundedRect(zona.adjusted(1, 1, -1, -1), 12, 12)
        pintar_icono(pintor, icono, QPointF(zona.center().x(), zona.top() + 17), 1.1, COLOR_LUZ if vivo else COLOR_TEXTO_GRIS)
        pintor.setFont(self.brooh.fuente_negrita)
        pintor.setPen(COLOR_TEXTO)
        pintor.drawText(QRectF(zona.left(), zona.top() + 30, zona.width(), 16), Qt.AlignCenter, primera)
        pintor.setFont(self.brooh.fuente_texto)
        pintor.setPen(COLOR_TEXTO_SUAVE)
        pintor.drawText(QRectF(zona.left(), zona.top() + 46, zona.width(), 14), Qt.AlignCenter, segunda)

    def mitades(self):
        """Con un archivo que también sirve para PDF, eliges dónde soltarlo: repisa a la izquierda, PDF a la derecha."""
        todo = self.brooh.rect_soltar()
        medio = todo.center().x()
        return QRectF(todo.left(), todo.top(), medio - 4 - todo.left(), todo.height()), \
            QRectF(medio + 4, todo.top(), todo.right() - medio - 4, todo.height())

    def pintar_mitades(self, pintor, en_repisa):
        repisa, pdf = self.mitades()
        self.pintar_hueco(pintor, repisa, "folder", en_repisa, "Guardar", "en tu repisa")
        self.pintar_hueco(pintor, pdf, "doc", not en_repisa, "Herramientas PDF", "convertir, unir, firmar")
