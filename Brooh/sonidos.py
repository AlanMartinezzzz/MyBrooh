"""Los sonidos de Brooh (clics hechos con matemáticas).
(Parte de Brooh: antes vivía en main.py; ver docs/arquitectura.md.)"""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from sistema import *
from config import *
from herramientas_pdf import *
from dibujos import *
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema


# ==================================================================
#  SONIDOS: clics "satisfactorios" hechos con matemáticas (no hay archivos que descargar)
# ==================================================================
CARPETA_SONIDOS = CARPETA_DATOS / "sonidos"
VERSION_SONIDOS = 2                     # si cambias la receta, sube este número para que se vuelvan a crear


def _onda(duracion, muestra):
    """Crea un sonido: 'muestra(t)' devuelve la amplitud (-1..1) en el segundo t. 44.1 kHz, 16 bits, mono."""
    import struct
    frecuencia = 44100
    total = int(duracion * frecuencia)
    datos = bytearray()
    for i in range(total):
        t = i / frecuencia
        valor = max(-1.0, min(1.0, muestra(t))) * min(1.0, (total - i) / (0.008 * frecuencia))   # se apaga suave al final
        datos += struct.pack("<h", int(valor * 32000))
    cabecera = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(datos), b"WAVE", b"fmt ", 16, 1, 1,
                           frecuencia, frecuencia * 2, 2, 16, b"data", len(datos))
    return cabecera + bytes(datos)


PAQUETES_SONIDO = [("suave", "Gota"), ("burbuja", "Burbuja"), ("madera", "Madera"), ("cristal", "Cristal"),
                   ("tecla", "Tecla")]
VOLUMENES_SONIDO = {"bajo": 0.45, "medio": 0.75, "alto": 1.0}


def _timbre(paquete):
    """Cada paquete es un 'instrumento': nota(frecuencia, t) → amplitud. Todos con ataque suave (sin chasquidos)
    y apagado rápido, para que sean agradables aunque los oigas cien veces."""
    import random
    azar = random.Random(11)
    ruido = [azar.uniform(-1, 1) for _ in range(2048)]
    ataque = lambda t: min(1.0, t / 0.003)              # 3 ms de entrada: nada de "clic" seco

    if paquete == "burbuja":                             # una burbujita: el tono sube un poquito
        def nota(f, t):
            return ataque(t) * math.sin(2 * math.pi * (f * 0.7 * t + f * 2.2 * t * t)) * math.exp(-t * 34)
        return nota, 0.11, 520
    if paquete == "madera":                              # "toc" de madera: corto y cálido
        def nota(f, t):
            cuerpo = math.sin(2 * math.pi * f * t) + 0.35 * math.sin(2 * math.pi * f * 2.76 * t)
            return ataque(t) * cuerpo * math.exp(-t * 55) * 0.8
        return nota, 0.09, 640
    if paquete == "cristal":                             # campanita muy suave
        def nota(f, t):
            return ataque(t) * (math.sin(2 * math.pi * f * t) + 0.25 * math.sin(2 * math.pi * f * 2.0 * t)) * math.exp(-t * 16) * 0.55
        return nota, 0.26, 1320
    if paquete == "tecla":                               # tecla suave de teclado (golpecito + tono grave)
        def nota(f, t):
            i = int(t * 44100)
            suave_ruido = (ruido[i % 2048] + ruido[(i + 1) % 2048] + ruido[(i + 2) % 2048]) / 3
            return ataque(t) * (0.55 * suave_ruido * math.exp(-t * 260) + 0.6 * math.sin(2 * math.pi * f * 0.5 * t) * math.exp(-t * 70))
        return nota, 0.07, 360

    def nota(f, t):                                      # "gota": redondita y grave (la de siempre, pero amable)
        return ataque(t) * math.sin(2 * math.pi * (f * t - f * 1.6 * t * t)) * math.exp(-t * 42)
    return nota, 0.1, 480


def _recetas(paquete="suave", volumen=0.75):
    nota, dur, f = _timbre(paquete)
    nivel = 0.42 * volumen                               # bajito por defecto: acompaña, no molesta

    def una(t):
        return nivel * nota(f, t)

    def tic(t):
        return nivel * 0.55 * nota(f * 1.25, t)

    def dos(f1, f2):
        def muestra(t):
            a = nota(f1, t)
            b = nota(f2, t - 0.055) if t > 0.055 else 0.0
            return nivel * 0.8 * (a * (1 if t < 0.055 else 0.4) + b)
        return muestra

    def exito(t):
        total = 0.0
        for i, factor in enumerate((1.0, 1.26, 1.5, 2.0)):
            t0 = t - i * 0.085
            if t0 > 0:
                total += nota(f * factor, t0) * (0.9 if i < 3 else 0.7)
        return nivel * 0.7 * total

    return {"clic": (dur, una), "tic": (dur * 0.7, tic), "encender": (dur + 0.07, dos(f, f * 1.5)),
            "apagar": (dur + 0.07, dos(f * 1.5, f)), "exito": (max(0.5, dur + 0.35), exito)}


class Sonidos:
    """Reproduce los sonidos de Brooh con lo que ya trae cada sistema (sin librerías extra):
    Windows → winsound · Mac → NSSound. Si algo falla, simplemente no suena (nunca traba a Brooh).
    Los .wav se crean la primera vez que eliges un paquete y volumen (después se reutilizan)."""

    def __init__(self, config):
        self.config = config
        self.archivos, self.mac = {}, {}
        self.efectos = {}
        self.ultimo = 0.0

    def archivo(self, nombre):
        paquete = self.config.get("sonido_estilo", "suave")
        volumen = self.config.get("volumen_sonidos", "medio")
        clave = (paquete, volumen, nombre)
        if clave not in self.archivos:
            try:
                CARPETA_SONIDOS.mkdir(parents=True, exist_ok=True)
                destino = CARPETA_SONIDOS / f"v{VERSION_SONIDOS}_{paquete}_{volumen}_{nombre}.wav"
                if not destino.exists():
                    duracion, muestra = _recetas(paquete, VOLUMENES_SONIDO.get(volumen, 0.75))[nombre]
                    destino.write_bytes(_onda(duracion, muestra))
                self.archivos[clave] = destino
            except Exception as error:
                registro.debug("Sin sonido %s: %s", clave, error)
                self.archivos[clave] = None
        return self.archivos[clave]

    def sonar(self, nombre="clic"):
        if not nombre or not self.config.get("sonidos", True):
            return
        ahora = time.monotonic()
        if ahora - self.ultimo < 0.05:                # dos clics pegados suenan a uno
            return
        self.ultimo = ahora
        archivo = self.archivo(nombre)
        if archivo is None:
            return
        try:
            if sys.platform == "win32":
                efecto = self.efectos.get(str(archivo))
                if efecto is None:
                    efecto = QSoundEffect()
                    efecto.setSource(QUrl.fromLocalFile(str(archivo)))
                    self.efectos[str(archivo)] = efecto
                efecto.play()
            elif ES_MAC:
                sonido = self.mac.get(str(archivo))
                if sonido is None:
                    from AppKit import NSSound
                    sonido = self.mac[str(archivo)] = NSSound.alloc().initWithContentsOfFile_byReference_(str(archivo), True)
                sonido.stop()
                sonido.play()
        except Exception as error:
            registro.debug("No sonó %s: %s", nombre, error)
