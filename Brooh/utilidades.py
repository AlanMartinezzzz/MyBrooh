"""Secciones 2 y 5: matemáticas pequeñas, posiciones de la pantalla y la barra, y el registro (brooh.log).
(Parte de Brooh: antes vivía en main.py; ver docs/arquitectura.md.)"""
from comun import *
from ajustes import *


# ------------------------------------------------------------------
#  2. UTILIDADES
# ------------------------------------------------------------------
def mezclar(desde, hasta, cuanto):
    """Un valor entre 'desde' y 'hasta'. cuanto=0 -> desde, cuanto=1 -> hasta, 0.5 -> a la mitad."""
    return desde + (hasta - desde) * cuanto


def limitar(valor, minimo=0.0, maximo=1.0):
    """Evita que un número se salga de un rango."""
    return max(minimo, min(maximo, valor))


def resorte(valor, velocidad, meta, fuerza=0.03, freno=0.84, minimo=-0.25, maximo=1.0):
    """Un paso de un resorte: el valor persigue la meta, se pasa un poquito y rebota (como gelatina).
    Devuelve (valor, velocidad). Se queda quieto cuando ya llegó."""
    velocidad = (velocidad + (meta - valor) * fuerza) * freno
    valor = min(maximo, max(minimo, valor + velocidad))
    if abs(meta - valor) < 0.002 and abs(velocidad) < 0.002:
        return meta, 0.0
    return valor, velocidad


def suave(x):
    """Empieza rápido y frena al final (ease-out). Recibe y devuelve de 0 a 1."""
    x = limitar(x)
    return 1 - (1 - x) ** 3


# --- Posiciones dentro de la pantalla despierta ---
PANTALLA_X = (VENTANA_ANCHO - TAMANO_DESPIERTO[0]) / 2   # dónde empieza la pantalla dentro de la ventana
PANTALLA_ANCHO, PANTALLA_ALTO = TAMANO_DESPIERTO
MARGEN = 14                                     # espacio entre el borde de la pantalla y el contenido
CONTENIDO_Y = 14                                # dónde empieza el contenido (arriba)
BARRA_Y = PANTALLA_ALTO - 26                    # centro de la barra de botones (abajo)
RADIO_BOTON = 13

# La barra de botones: (zona, ícono, x del centro, nombre que aparece al pasar el mouse)
BARRA = [
    ("pdf", "doc", 81, "Herramientas PDF"),
    ("enfoque", "reloj", 117, "Modo enfoque"),
    ("captura", "tijera", 153, "Captura inteligente"),
    ("ia", "chat", 189, "Brooh IA (Ctrl + Shift + Espacio)"),
    ("opciones", "gear", 243, "Ajustes"),
    ("salir", "power", 279, "Salir"),
]
BARRA_SEPARADOR_X = 216
BARRA_FONDO = (60, 300)                         # dónde empieza y termina el fondo de la barra (x)
TAREAS_ACTIVAS = False          # "Tareas y entregas" está en pausa (esperando una idea mejor); tus datos no se borran                         # dónde empieza y termina el fondo de la barra (x)

# Botones de "Vista" en la pantalla de Opciones: (zona, símbolo, texto)
OPCIONES_VISTA = [("tema", "◐", "Tema"), ("estilo_musica", "♪", "Música"), ("centrar", "◎", "Centrar"),
                  ("ocultar", "-", "Ocultar")]


def rect_en_pantalla(x0, y0, x1, y1):
    """Rectángulo dentro de la pantalla despierta (x = 0 es su borde izquierdo)."""
    return QRectF(PANTALLA_X + x0, y0, x1 - x0, y1 - y0)


def punto_en_pantalla(x, y):
    return QPointF(PANTALLA_X + x, y)


# ------------------------------------------------------------------
#  5. REGISTRO Y DEPURACIÓN
# ------------------------------------------------------------------
# Modo depuración: se activa con la variable de entorno BROOH_DEPURAR=1 (probar.bat ya lo hace)
MODO_DEPURACION = os.environ.get("BROOH_DEPURAR") == "1"
# Dibujar las zonas clicables en rojo (solo para buscar bugs de clics): BROOH_ZONAS=1
MOSTRAR_ZONAS = os.environ.get("BROOH_ZONAS") == "1"
registro = logging.getLogger("brooh")


def preparar_registro():
    """Todo lo que pasa se guarda en brooh.log; en modo depuración también se ve en la consola."""
    registro.setLevel(logging.DEBUG if MODO_DEPURACION else logging.INFO)
    formato = logging.Formatter("%(asctime)s  %(levelname)-7s  %(message)s", "%Y-%m-%d %H:%M:%S")
    try:
        CARPETA_DATOS.mkdir(exist_ok=True)
        archivo = RotatingFileHandler(ARCHIVO_REGISTRO, maxBytes=500_000, backupCount=2, encoding="utf-8")
        archivo.setFormatter(formato)
        registro.addHandler(archivo)
    except Exception:
        pass
    if MODO_DEPURACION and sys.stderr is not None:     # el .exe no tiene consola
        consola = logging.StreamHandler(sys.stderr)
        consola.setFormatter(formato)
        registro.addHandler(consola)

    def al_fallar(tipo, error, rastro):
        """Si algo explota y nadie lo atrapó, queda escrito en el registro."""
        registro.critical("Error inesperado", exc_info=(tipo, error, rastro))
    sys.excepthook = al_fallar
