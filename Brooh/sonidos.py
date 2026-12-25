"""Los sonidos de Brooh (notas hechas con matemáticas).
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
#  SONIDOS: notas cortas y limpias hechas con matemáticas (no hay archivos que descargar)
#  Cada apariencia tiene su instrumento. Solo suena lo importante: al terminar algo, en un aviso, al encender algo, al saludar
#  y cuando Brooh saca o guarda sus cosas en la maleta.
#  Las reglas para que acompañen y no molesten: entran suave, no tienen agudos ásperos, todas las notas son de la misma
#  escala y ninguno pasa de su tope de volumen.
# ==================================================================
CARPETA_SONIDOS = CARPETA_DATOS / "sonidos"
VERSION_SONIDOS = 5                     # si cambias la receta, sube este número para que se vuelvan a crear
TOPE_SONIDO = 0.26                      # lo más fuerte que llega a sonar Brooh, con el volumen en Alto (1 = todo lo que da la bocina)
AGUDO_MAXIMO = 2000                     # Hz: de aquí para arriba se va apagando


def _onda(duracion, muestra, tope):
    """Crea un sonido: 'muestra(t)' recibe todos los instantes juntos y devuelve la amplitud de cada uno. Se le quitan los agudos, se ajusta para que su
    parte más fuerte sea 'tope' (0..1) y se apaga suave al final. 44.1 kHz, 16 bits, mono."""
    import struct
    import numpy
    frecuencia = 44100
    total = int(duracion * frecuencia)
    paso = 1 - math.exp(-2 * math.pi * AGUDO_MAXIMO / frecuencia)
    onda, uno, dos = [], 0.0, 0.0
    for valor in muestra(numpy.arange(total) / frecuencia).tolist():
        uno += (valor - uno) * paso                   # dos filtros iguales, uno tras otro
        dos += (uno - dos) * paso
        onda.append(dos)
    onda = numpy.array(onda) * numpy.minimum(1.0, numpy.arange(total, 0, -1) / (0.02 * frecuencia))
    datos = (onda * 32767 * tope / (abs(onda).max() or 1.0)).astype("<i2").tobytes()
    cabecera = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(datos), b"WAVE", b"fmt ", 16, 1, 1,
                           frecuencia, frecuencia * 2, 2, 16, b"data", len(datos))
    return cabecera + datos


ESCALA_MALETA = (0.75, 1.0, 1.25, 1.5, 2.0, 2.5)     # cada cosa que saca sube un escalón; al guardarlas, baja
VOLUMENES_SONIDO = {"bajo": 0.5, "medio": 0.7, "alto": 1.0}


def _timbre(material):
    """El instrumento de cada apariencia: nota(frecuencia, t) → amplitud. Devuelve también cuánto dura y su nota base."""
    from numpy import cos, exp, minimum, pi, sin
    def entra(t, en):                                    # sube como una ola, sin chasquido
        return 0.5 - 0.5 * cos(pi * minimum(1.0, t / en))

    def tono(f, t, resbala=0.0, en=0.02):                # 'resbala': empieza más arriba (+) o más abajo (−) y llega a su nota
        return sin(2 * pi * f * (t + resbala * en * (1 - exp(-t / en))))

    def gota(f, t):                                      # Abismo: una gota en una cueva, con su eco
        def cae(t):
            return entra(t, 0.01) * tono(f, t, -0.35, 0.03) * exp(-t * 17) * (t > 0)
        return cae(t) + 0.3 * cae(t - 0.14) + 0.1 * cae(t - 0.28)

    def perilla(f, t):                                   # Analógico: el clic de una perilla y la nota tibia de una radio
        aire = sin(12345.678 * sin(t * 91234.5))
        return entra(t, 0.006) * (tono(f, t) + 0.22 * tono(f * 2, t)) * exp(-t * 15) + 0.14 * aire * entra(t, 0.002) * exp(-t * 160)
    return {
        # Original: un sintetizador cálido, dos voces casi iguales
        "laca": (lambda f, t: entra(t, 0.018) * (tono(f, t) + 0.5 * tono(f * 1.004, t) + 0.16 * tono(f * 2, t)) * exp(-t * 11), 0.38, 349.23),
        # Estándar: el canto de una copa
        "vidrio": (lambda f, t: entra(t, 0.014) * (tono(f, t) + 0.1 * tono(f * 2.76, t) * exp(-t * 22)) * exp(-t * 9), 0.48, 523.25),
        # Relieve: una tecla acolchada
        "relieve": (lambda f, t: entra(t, 0.007) * (tono(f, t, 0.4, 0.01) + 0.14 * tono(f * 2, t)) * exp(-t * 24), 0.2, 293.66),
        "tela": (perilla, 0.32, 329.63),
        "abismo": (gota, 0.52, 392.0),
        # Ruinas: una kalimba, láminas de metal sobre madera
        "piedra": (lambda f, t: entra(t, 0.005) * (tono(f, t) + 0.18 * tono(f * 2, t) * exp(-t * 14)
                                                   + 0.1 * tono(f * 5.4, t) * exp(-t * 60)) * exp(-t * 12), 0.4, 392.0),
    }[material]


def _recetas(material, volumen=0.7):
    """{nombre: (cuánto dura, muestra, su tope)}. Lo que suena más seguido es lo más bajito."""
    from numpy import exp, minimum, sin
    nota, dur, f = _timbre(material)

    def notas(*factores, cada=0.1):                      # una tras otra, como una palabrita
        return (dur + cada * (len(factores) - 1) + 0.05,
                lambda t: sum(nota(f * factor, t - i * cada) * (t > i * cada) for i, factor in enumerate(factores)))

    def broche(*factores):                               # dos notas graves, cada una con el golpecito de la tapa
        golpe = lambda t: sin(12345.678 * sin(t * 91234.5)) * minimum(1.0, t / 0.002) * exp(-t * 90) * (t > 0)
        largo, suenan = notas(*factores, cada=0.09)
        return largo, lambda t: suenan(t) + 0.3 * (golpe(t) + golpe(t - 0.09))
    maleta = {"abre": (broche(0.75, 1.0), 0.45), "cierra": (broche(1.0, 0.75), 0.45)}
    for i, (abajo, arriba) in enumerate(zip(ESCALA_MALETA, ESCALA_MALETA[1:]), 1):
        maleta[f"saca{i}"] = notas(abajo, arriba, cada=0.06), 0.45
        maleta[f"mete{i}"] = notas(arriba, abajo, cada=0.06), 0.45
    sonidos = {**maleta, "encender": (notas(1.0, 1.5, cada=0.08), 0.45), "aviso": (notas(1.5, 1.25, cada=0.13), 0.6),
               "listo": (notas(1.0, 1.25, 1.5), 0.6), "objeto": (notas(1.0, 1.5, 2.0), 0.6),
               "hola": (notas(1.0, 1.25, 1.5), 0.65), "adios": (notas(1.5, 1.25, 1.0), 0.6),
               "exito": (notas(1.0, 1.25, 1.5, 2.0), 0.85)}
    return {nombre: (*receta, TOPE_SONIDO * volumen * parte) for nombre, (receta, parte) in sonidos.items()}


class Sonidos:
    """Reproduce los sonidos de Brooh con lo que ya trae cada sistema (sin librerías extra):
    Windows → winsound · Mac → NSSound. Si algo falla, simplemente no suena (nunca traba a Brooh).
    Los .wav se crean la primera vez que se usan con una apariencia y volumen (después se reutilizan)."""

    def __init__(self, config):
        self.config = config
        self.archivos, self.mac = {}, {}
        self.efectos = {}
        self.ultimo = 0.0

    def archivo(self, nombre):
        volumen = self.config.get("volumen_sonidos", "medio")
        clave = (MATERIAL_ACTUAL, volumen, nombre)
        if clave not in self.archivos:
            try:
                CARPETA_SONIDOS.mkdir(parents=True, exist_ok=True)
                destino = CARPETA_SONIDOS / f"v{VERSION_SONIDOS}_{MATERIAL_ACTUAL}_{volumen}_{nombre}.wav"
                if not destino.exists():
                    for viejo in CARPETA_SONIDOS.glob("v*_*.wav"):              # los de recetas pasadas, que Brooh mismo creó
                        if not viejo.name.startswith(f"v{VERSION_SONIDOS}_"):
                            viejo.unlink(missing_ok=True)
                    destino.write_bytes(_onda(*_recetas(MATERIAL_ACTUAL, VOLUMENES_SONIDO.get(volumen, 0.7))[nombre]))
                self.archivos[clave] = destino
            except Exception as error:
                registro.debug("Sin sonido %s: %s", clave, error)
                self.archivos[clave] = None
        return self.archivos[clave]

    def efecto(self, archivo):
        if str(archivo) not in self.efectos:
            efecto = self.efectos[str(archivo)] = QSoundEffect()
            efecto.setSource(QUrl.fromLocalFile(str(archivo)))
        return self.efectos[str(archivo)]

    def preparar(self, *nombres):
        """Los deja listos antes de una animación: crearlos a medio salto la trabaría."""
        for archivo in map(self.archivo, nombres if self.config.get("sonidos", True) else ()):
            if archivo is not None and sys.platform == "win32":
                self.efecto(archivo)

    def sonar(self, nombre):
        if not nombre or not self.config.get("sonidos", True):
            return
        ahora = time.monotonic()
        if ahora - self.ultimo < 0.25:                # dos cosas a la vez suenan a una
            return
        self.ultimo = ahora
        archivo = self.archivo(nombre)
        if archivo is None:
            return
        try:
            if sys.platform == "win32":
                self.efecto(archivo).play()
            elif ES_MAC:
                sonido = self.mac.get(str(archivo))
                if sonido is None:
                    from AppKit import NSSound
                    sonido = self.mac[str(archivo)] = NSSound.alloc().initWithContentsOfFile_byReference_(str(archivo), True)
                sonido.stop()
                sonido.play()
        except Exception as error:
            registro.debug("No sonó %s: %s", nombre, error)
