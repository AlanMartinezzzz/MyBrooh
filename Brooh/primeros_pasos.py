"""«Primeros pasos»: la lista que acompaña a alguien nuevo. Cada renglón te lleva a una herramienta y se palomea solo
cuando la usas de verdad, la abras desde aquí o desde donde sea. Sale al terminar el recorrido y se queda en el Manual."""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from bienvenida import VentanaConTarjetas, VentanaPoliticas
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema

# (clave, ícono, qué, cómo). Para agregar uno: una línea aquí, a dónde lleva en Brooh.dar_paso() y su Brooh.hecho(clave).
PASOS = [
    ("despertar", "ojo", "Despiértame", ""),               # el cómo depende de tus Ajustes: Brooh.texto_pista()
    ("comandos", "cuadricula", "Pídeme algo", f"Con {ATAJO_COMANDOS}"),
    ("libreta", "libreta", "Abre tu Libreta", "Para tus apuntes y tareas"),
    ("agenda", "calendario", "Mira tu Agenda", "Tus entregas, y las de Classroom"),
    ("celular", "celular", "Manda una foto", "De tu celular a tu PC con un código"),
    ("enfoque", "reloj", "Estudia con enfoque", "Elige los minutos y toca Empezar"),
    ("ia", "micro", "Prepara Brooh IA", "Para decirme «Oye Brooh»"),
    ("correo", "sobre", "Conecta tu Gmail", "Te aviso de lo importante"),
]


class VentanaPrimerosPasos(VentanaConTarjetas):
    ANCHO, ALTO, TITULO = 640, 500, "Primeros pasos"
    FIJADA = False                                         # una ventana normal: las herramientas se abren encima y ella espera detrás

    def __init__(self, brooh):
        super().__init__(brooh)
        elegidos = [clave for clave, *_ in VentanaPoliticas.LISTO if clave in brooh.config.get("pasos_elegidos", [])]
        # primero lo que elegiste en la bienvenida
        self.pasos = sorted(PASOS, key=lambda paso: elegidos.index(paso[0]) if paso[0] in elegidos else len(elegidos))
        self.avance = 0.0

    def hechos(self):
        return [clave for clave, *_ in self.pasos if self.brooh.paso_hecho(clave)]

    def paso(self):
        super().paso()
        self.avance += (len(self.hechos()) / len(self.pasos) - self.avance) * 0.12

    def rect_paso(self, i):
        """Dos columnas de cuatro."""
        t = self.tarjeta()
        ancho = (t.width() - 48 - 12) / 2
        return QRectF(t.left() + 24 + i % 2 * (ancho + 12), t.top() + 138 + i // 2 * 73, ancho, 64)

    def zonas(self):
        zonas, t = super().zonas(), self.tarjeta()
        zonas.update({f"paso={clave}": self.rect_paso(i) for i, (clave, *_) in enumerate(self.pasos)})
        zonas["recorrido"] = QRectF(t.left() + 24, t.bottom() - 54, 160, 36)
        zonas["listo"] = QRectF(t.right() - 204, t.bottom() - 54, 180, 36)
        return zonas

    def al_tocar(self, zona, punto):
        if zona.startswith("paso="):
            self.brooh.dar_paso(zona.split("=")[1])
        elif zona == "recorrido":
            self.close()
            self.brooh.ver_recorrido()
        elif zona == "listo":
            self.close()
        else:
            super().al_tocar(zona, punto)

    def pintar_contenido(self, pintor):
        t, zonas, hechos = self.tarjeta(), self.zonas(), self.hechos()
        todo = len(hechos) == len(self.pasos)
        self.brooh_mini(pintor, QPointF(t.left() + 74, t.top() + 82), 88, 48, feliz=todo)
        pintor.setFont(fuente("titulo", 18, QFont.Bold))
        pintor.setPen(color_ventana("texto"))
        pintor.drawText(QRectF(t.left() + 138, t.top() + 47, 440, 34), Qt.AlignLeft | Qt.AlignVCenter | Qt.TextDontClip,
                        "¡Ya me conoces!" if todo else "Conóceme a tu ritmo")
        pintor.setFont(self.fuente)
        pintor.setPen(color_ventana("suave"))
        pintor.drawText(QRectF(t.left() + 138, t.top() + 81, 460, 22), Qt.AlignLeft | Qt.AlignVCenter,
                        "Vuelve cuando quieras: estoy en el Manual." if todo else "Toca uno y te llevo. Sin orden y sin prisa.")
        barra = QRectF(t.left() + 138, t.top() + 112, t.width() - 138 - 90, 6)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color_ventana("vidrio", 34))
        pintor.drawRoundedRect(barra, 3, 3)
        pintor.setBrush(COLOR_LUZ)
        pintor.drawRoundedRect(QRectF(barra.topLeft(), QSizeF(max(6, barra.width() * self.avance), 6)), 3, 3)
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(color_ventana("texto"))
        pintor.drawText(QRectF(barra.right() + 8, barra.center().y() - 11, 60, 22), Qt.AlignRight | Qt.AlignVCenter,
                        f"{len(hechos)} de {len(self.pasos)}")
        for i, (clave, icono, titulo, como) in enumerate(self.pasos):
            caja, hecho = zonas[f"paso={clave}"], clave in hechos
            self.tarjetita(pintor, caja, self.encima == f"paso={clave}")
            self.icono(pintor, icono, QPointF(caja.left() + 34, caja.center().y()), 22)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("suave" if hecho else "texto"))
            pintor.drawText(QRectF(caja.left() + 64, caja.top() + 11, caja.width() - 104, 20), Qt.AlignLeft | Qt.AlignVCenter, titulo)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(caja.left() + 64, caja.top() + 32, caja.width() - 78, 20), Qt.AlignLeft | Qt.AlignVCenter,
                            como or self.brooh.texto_pista().replace("aquí", "donde vivo"))
            self.palomita(pintor, QPointF(caja.right() - 20, caja.top() + 20), hecho)
        self.boton(pintor, zonas["recorrido"], "Ver el recorrido", "recorrido")
        self.boton(pintor, zonas["listo"], "Listo" if todo else "Lo veo después", "listo", principal=todo)
