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
#  Las reglas para que acompañen y no molesten: entran suave, no tienen agudos ásperos, todas las notas son de la misma
#  escala y ninguno pasa de su tope de volumen, escojas el paquete que escojas.
# ==================================================================
CARPETA_SONIDOS = CARPETA_DATOS / "sonidos"
VERSION_SONIDOS = 3                     # si cambias la receta, sube este número para que se vuelvan a crear
TOPE_SONIDO = 0.26                      # lo más fuerte que llega a sonar Brooh, con el volumen en Alto (1 = todo lo que da la bocina)
AGUDO_MAXIMO = 2600                     # Hz: de aquí para arriba se va apagando


def _onda(duracion, muestra, tope):
    """Crea un sonido: 'muestra(t)' devuelve la amplitud en el segundo t. Se le quitan los agudos, se ajusta para que su
    parte más fuerte sea 'tope' (0..1) y se apaga suave al final. 44.1 kHz, 16 bits, mono."""
    import array
    import struct
    frecuencia = 44100
    total = int(duracion * frecuencia)
    paso = 1 - math.exp(-2 * math.pi * AGUDO_MAXIMO / frecuencia)
    onda, uno, dos = [], 0.0, 0.0
    for i in range(total):
        uno += (muestra(i / frecuencia) - uno) * paso                   # dos filtros iguales, uno tras otro
        dos += (uno - dos) * paso
        onda.append(dos * min(1.0, (total - i) / (0.02 * frecuencia)))
    fuerza = 32767 * tope / (max(map(abs, onda)) or 1.0)
    datos = array.array("h", (int(v * fuerza) for v in onda))
    if sys.byteorder == "big":
        datos.byteswap()
    datos = datos.tobytes()
    cabecera = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(datos), b"WAVE", b"fmt ", 16, 1, 1,
                           frecuencia, frecuencia * 2, 2, 16, b"data", len(datos))
    return cabecera + datos


PAQUETES_SONIDO = [("suave", "Gota"), ("burbuja", "Burbuja"), ("madera", "Madera"), ("cristal", "Cristal"),
                   ("tecla", "Tecla")]
VOLUMENES_SONIDO = {"bajo": 0.5, "medio": 0.7, "alto": 1.0}


def _timbre(paquete):
    """Cada paquete es un 'instrumento': nota(frecuencia, t) → amplitud. Devuelve también cuánto dura y su nota base."""
    def entra(t, en):                                    # sube como una ola, sin chasquido
        return 0.5 - 0.5 * math.cos(math.pi * min(1.0, t / en))

    def tono(f, t, resbala=0.0, en=0.02):                # 'resbala': empieza más arriba (+) o más abajo (−) y llega a su nota
        return math.sin(2 * math.pi * f * (t + resbala * en * (1 - math.exp(-t / en))))

    if paquete == "burbuja":                             # una burbujita: el tono sube y se acomoda
        return lambda f, t: entra(t, 0.007) * tono(f, t, -0.42, 0.03) * math.exp(-t * 26), 0.17, 523.25
    if paquete == "madera":                              # marimba: cálida, con un golpecito cuatro notas arriba
        return (lambda f, t: entra(t, 0.004) * (tono(f, t) * math.exp(-t * 24) + 0.16 * tono(f * 4, t) * math.exp(-t * 90)),
                0.19, 392.0)
    if paquete == "cristal":                             # campanita que se queda un momento
        return (lambda f, t: entra(t, 0.009) * (tono(f, t) + 0.14 * tono(f * 2, t) * math.exp(-t * 8)) * math.exp(-t * 12),
                0.36, 783.99)
    if paquete == "tecla":                               # una tecla sobre tela: grave y cortita
        return lambda f, t: entra(t, 0.005) * (tono(f, t, 0.5, 0.008) + 0.2 * tono(f * 2, t)) * math.exp(-t * 48), 0.11, 293.66
    return lambda f, t: entra(t, 0.006) * tono(f, t, 0.3, 0.014) * math.exp(-t * 28), 0.16, 440.0      # gota: redonda


def _recetas(paquete="suave", volumen=0.75):
    """{nombre: (cuánto dura, muestra, su tope)}. Lo que suena seguido es lo más bajito."""
    nota, dur, f = _timbre(paquete)

    def notas(*factores, cada=0.09):                     # una tras otra, como una palabrita
        return (dur + cada * (len(factores) - 1) + 0.05,
                lambda t: sum(nota(f * factor, t - i * cada) for i, factor in enumerate(factores) if t > i * cada))

    def soplo(dura):                                     # «puff»: aire suave que se va
        azar, aire = random.Random(7), 0.0

        def muestra(t):
            nonlocal aire
            aire += (azar.uniform(-1, 1) - aire) * (0.02 + 0.1 * math.exp(-t * 14))
            return aire * math.sin(math.pi * min(1.0, t / dura) ** 0.6) * math.exp(-t * 2 / dura)
        return dura, muestra

    sonidos = {"letra": ((0.045, lambda t: math.sin(2 * math.pi * 440 * t) * math.sin(math.pi * min(1.0, t / 0.045))), 0.2),
               "tic": ((dur * 0.8, lambda t: nota(f * 1.25, t)), 0.42),
               "clic": (notas(1.0), 0.6),
               "encender": (notas(1.0, 1.5, cada=0.07), 0.6), "apagar": (notas(1.5, 1.0, cada=0.07), 0.6),
               "puffito": (soplo(0.2), 0.35), "puff": (soplo(0.4), 0.5),
               "hola": (notas(1.0, 1.25, 1.5), 0.75), "adios": (notas(1.5, 1.25, 1.0), 0.75),
               "objeto": (notas(1.0, 1.125, 1.25, 1.5, 2.0, cada=0.085), 0.8),
               "exito": (notas(1.0, 1.25, 1.5, 2.0), 0.9)}
    return {nombre: (*receta, TOPE_SONIDO * volumen * parte) for nombre, (receta, parte) in sonidos.items()}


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
                    for viejo in CARPETA_SONIDOS.glob("v*_*.wav"):              # los de recetas pasadas, que Brooh mismo creó
                        if not viejo.name.startswith(f"v{VERSION_SONIDOS}_"):
                            viejo.unlink(missing_ok=True)
                    destino.write_bytes(_onda(*_recetas(paquete, VOLUMENES_SONIDO.get(volumen, 0.7))[nombre]))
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
