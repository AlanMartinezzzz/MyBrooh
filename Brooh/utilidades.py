"""Secciones 2 y 5: matemáticas pequeñas, posiciones de la pantalla y la barra, y el registro (brooh.log).
(Parte de Brooh: antes vivía en main.py; ver docs/arquitectura.md.)"""
from contextlib import contextmanager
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


def acercar(valor, meta, paso):
    """El valor camina hacia la meta, un paso a la vez y sin pasarse."""
    return min(meta, valor + paso) if meta > valor else max(meta, valor - paso)


def suave(x):
    """Empieza rápido y frena al final (ease-out). Recibe y devuelve de 0 a 1."""
    x = limitar(x)
    return 1 - (1 - x) ** 3


def sin_ligaduras(fuente):
    """Para lo que termina en un PDF: algunas letras juntan «fi» o «ti» en un solo signo, y al buscar «filas» no aparece."""
    fuente.setFeature(QFont.Tag("liga"), 0)
    return fuente


# --- Posiciones dentro de la pantalla despierta ---
PANTALLA_X = (VENTANA_ANCHO - TAMANO_DESPIERTO[0]) / 2   # dónde empieza la pantalla dentro de la ventana
PANTALLA_ANCHO, PANTALLA_ALTO = TAMANO_DESPIERTO
MARGEN = 14                                     # espacio entre el borde de la pantalla y el contenido
CONTENIDO_Y = 14                                # dónde empieza el contenido (arriba)
BARRA_Y = PANTALLA_ALTO - 26                    # centro de la barra de botones (abajo)
RADIO_BOTON = 13

# La barra de botones: (zona, ícono, x del centro, nombre que aparece al pasar el mouse)
BARRA = [
    ("todo", "cuadricula", 38, "Todas las herramientas"),
    ("pdf", "doc", 69, "Herramientas PDF"),
    ("enfoque", "reloj", 100, "Modo enfoque"),
    ("captura", "tijera", 131, "Captura inteligente"),
    ("celular", "celular", 162, "Del celular"),
    ("libreta", "libreta", 193, "Libreta"),
    ("correo", "sobre", 224, "Correo"),
    ("ia", "chat", 255, "Brooh IA"),
    ("opciones", "gear", 292, "Ajustes"),
    ("salir", "power", 322, "Salir"),
]
BARRA_SEPARADOR_X = 273.5
# Qué hace cada una, cortito para que se lea entero: lo dice la barra al pasar el mouse y las fichas de la cápsula
EN_CORTO = {"todo": "Verlas todas", "pdf": "Convierte y une", "enfoque": "Concéntrate", "captura": "Copia lo que ves",
            "celular": "Fotos a tu compu", "libreta": "Apuntes y tareas", "correo": "Lo importante",
            "ia": "Pregúntale algo", "hablar": "Dime algo"}
BARRA_FONDO = (20, 340)                         # dónde empieza y termina el fondo de la barra (x)



# Quién pasea por las ventanillas (cómo se dibuja cada uno: personajes.py)
TAMANOS_MINI = {"chico": 1.0, "normal": 1.3, "grande": 1.7}
HABILIDADES_MINI = {"brooh": "Su hilo de luz", "arana": "Trepa con seda", "pixel": "Se teletransporta", "fantasma": "Atraviesa todo",
                    "mochi": "Se estira", "ninja": "Lanza su gancho", "robot": "Sale volando"}
PERSONAJES_MINI = [("brooh", "Brooh"), ("arana", "Araña"), ("pixel", "Píxel"), ("fantasma", "Fantasma"), ("mochi", "Mochi"),
                   ("ninja", "Ninja"), ("robot", "Robotito")]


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


# ------------------------------------------------------------------
#  Dibujos guardados: lo que no cambia se dibuja una vez y después solo se pega
# ------------------------------------------------------------------
_DIBUJOS = {}                                       # {llave: (imagen, lo que devolvió, cuadro, qué parte cubre, su escala)}
_ULTIMOS, _VISTOS = {}, set()                       # la última llave de cada pieza, y las llaves que ya salieron una vez
_HACIENDO = []                                      # la pieza que se está guardando ahora
_DE_UNA = []                                        # con algo adentro, las piezas se guardan desde la primera vez (guardar_de_una)
MEGAS_DE_DIBUJOS = 48                               # al pasarse, se olvida lo que hace más tiempo no se usa


def olvidar_dibujos():
    """Cambiaron los colores: lo guardado ya no sirve."""
    for cosas in (_DIBUJOS, _ULTIMOS, _VISTOS):
        cosas.clear()


@contextmanager
def guardar_de_una():
    """Lo que se dibuje aquí adentro seguro se repite (una ventana que se abre): se guarda sin esperar a la segunda vez."""
    _DE_UNA.append(True)
    try:
        yield
    finally:
        _DE_UNA.pop()


def dibujo_guardado(pintor, clave, rect, aire, dibujar, cuadro=0):
    """Pinta con dibujar(pintor) una pieza que se repite igual en cada cuadro, y devuelve lo que ella devuelva.
    Si sale dos veces igual, la guarda como imagen y desde ahí solo la pega. Si está creciendo, estira la última que
    guardó: en movimiento no se nota, y al quedarse quieta vuelve la nítida.
    clave: todo lo que cambia su aspecto. aire: cuánto se sale su sombra del rect.
    cuadro: para lo que se mueve muy despacio; cuando cambia este número, se vuelve a dibujar."""
    t = pintor.deviceTransform()
    zx, zy = t.m11(), t.m22()
    if t.m12() or t.m21() or zx <= 0 or zy <= 0 or _HACIENDO:                   # girada, o adentro de otra que se guarda: directo
        return dibujar(pintor)
    caja = rect.adjusted(-aire, -aire, aire, aire)
    x, y = zx * caja.x() + t.dx(), zy * caja.y() + t.dy()
    ox, oy = math.floor(x), math.floor(y)                                       # la imagen cae justo en los píxeles: no se ve borrosa
    pieza = clave, round(rect.width(), 2), round(rect.height(), 2)
    llave = *pieza, round(zx, 4), round(zy, 4), round(x - ox, 2), round(y - oy, 2)
    guardado = _DIBUJOS.pop(llave, None)
    if guardado is None or guardado[2] != cuadro:
        if llave not in _VISTOS and not _DE_UNA:
            if len(_VISTOS) > 2000:
                _VISTOS.clear()
            _VISTOS.add(llave)
            de_antes = _DIBUJOS.get(_ULTIMOS.get(pieza))
            if de_antes is None or de_antes[2] != cuadro or de_antes[4] == zx:
                return dibujar(pintor)
            imagen, valor, _, cubre, _ = de_antes
            suave_antes = pintor.testRenderHint(QPainter.SmoothPixmapTransform)
            pintor.setRenderHint(QPainter.SmoothPixmapTransform)
            pintor.drawPixmap(cubre.translated(rect.topLeft()), imagen, QRectF(imagen.rect()))
            pintor.setRenderHint(QPainter.SmoothPixmapTransform, suave_antes)
            return valor
        imagen = QPixmap(math.ceil(x - ox + caja.width() * zx) + 1, math.ceil(y - oy + caja.height() * zy) + 1)
        imagen.fill(Qt.transparent)
        con_imagen = QPainter(imagen)
        con_imagen.setRenderHints(pintor.renderHints())
        con_imagen.setTransform(t * QTransform.fromTranslate(-ox, -oy))
        _HACIENDO.append(clave)
        try:
            valor = dibujar(con_imagen)
        finally:
            _HACIENDO.pop()
            con_imagen.end()
        cubre = QRectF((ox - x) / zx - aire, (oy - y) / zy - aire, imagen.width() / zx, imagen.height() / zy)
        guardado, _ULTIMOS[pieza] = (imagen, valor, cuadro, cubre, zx), llave
        pesan = sum(d[0].width() * d[0].height() for d in _DIBUJOS.values()) * 4 / 1e6
        while _DIBUJOS and pesan > MEGAS_DE_DIBUJOS:
            vieja = _DIBUJOS.pop(next(iter(_DIBUJOS)))[0]
            pesan -= vieja.width() * vieja.height() * 4 / 1e6
        if len(_ULTIMOS) > 2000:
            _ULTIMOS.clear()
    _DIBUJOS[llave] = guardado                                                  # al final de la fila: es la más reciente
    imagen, antes = guardado[0], pintor.worldTransform()
    pintor.setWorldTransform(QTransform())
    solo = pintor.deviceTransform()                                             # lo que queda es la escala de la pantalla
    pintor.drawPixmap(QRectF((ox - solo.dx()) / solo.m11(), (oy - solo.dy()) / solo.m22(),
                             imagen.width() / solo.m11(), imagen.height() / solo.m22()), imagen, QRectF(imagen.rect()))
    pintor.setWorldTransform(antes)
    return guardado[1]
