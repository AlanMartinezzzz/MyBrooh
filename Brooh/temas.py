"""Los colores de Brooh: temas, estilos, aplicar_tema(), color_ventana() y la calidez de la noche.
(Parte de Brooh: antes vivía en main.py; ver docs/arquitectura.md.)"""
from comun import *
from ajustes import *
from utilidades import *

# Cada archivo de Python tiene su propia «libreta» de variables. Cuando cambia el tema, temas.py escribe
# los colores nuevos (COLOR_LUZ, ESTILO_ACTUAL...) en la libreta de cada archivo que se registró aquí.
_ESPACIOS_CON_TEMA = [globals()]


def registrar_tema(espacio):
    """Un archivo pide recibir los colores del tema cada vez que cambien: registrar_tema(globals())."""
    if not any(e is espacio for e in _ESPACIOS_CON_TEMA):
        _ESPACIOS_CON_TEMA.append(espacio)


def publicar_tema(nombre, valor):
    """Escribe un valor del tema en temas.py y en todos los archivos registrados."""
    for espacio in _ESPACIOS_CON_TEMA:
        espacio[nombre] = valor



# --- Colores: dos temas ---
# Cada color tiene un nombre que dice PARA QUÉ sirve. (r, g, b) o (r, g, b, transparencia 0-255).
TEMAS = {
    "oscuro": {
        "luz": (110, 170, 255),            # azul: botón presionado, botón principal
        "luz_encima": (140, 190, 255),     # azul con el mouse encima
        "sobre_luz": (10, 14, 24),         # texto encima del azul
        "ojo": (220, 235, 255),
        "brillo_ojos": (110, 170, 255),    # None = sin brillo
        "texto": (226, 232, 242),
        "texto_suave": (150, 156, 170),
        "texto_gris": (110, 116, 130),
        "rojo": (240, 120, 120),
        "boton": (28, 30, 37),
        "boton_encima": (40, 44, 54),
        "activo_fondo": (26, 32, 46),
        "linea": (52, 56, 66),
        "barra_fondo": (19, 20, 25),
        "barra_borde": (255, 255, 255, 14),
        "etiqueta_fondo": (34, 37, 46),
        "etiqueta_borde": (255, 255, 255, 22),
        "resalte": (255, 255, 255, 12),    # fondo de una fila con el mouse encima
        "soltar_fondo": (255, 255, 255, 6),
        "interruptor_apagado": (44, 47, 56),
        "perilla": (245, 247, 250),
        "z": (220, 230, 245),              # las "z" de Brooh dormido
        "verde": (120, 220, 160),          # éxito (¡Listo!)
        "ventanilla_fondo": (16, 17, 22),      # fondo de la ventanilla
        "ventanilla_panel": (26, 28, 35),      # la vista previa dentro de la ventanilla
        "isla_arriba": (30, 31, 38),           # el material de las islas (degradado de arriba a abajo)
        "isla_abajo": (19, 20, 25),
    },
    "claro": {
        "luz": (40, 110, 230),
        "luz_encima": (70, 135, 245),
        "sobre_luz": (255, 255, 255),
        "ojo": (32, 35, 44),
        "brillo_ojos": None,
        "texto": (30, 33, 42),
        "texto_suave": (90, 96, 110),
        "texto_gris": (140, 146, 160),
        "rojo": (210, 70, 70),
        "boton": (226, 228, 234),
        "boton_encima": (212, 215, 224),
        "activo_fondo": (220, 232, 255),
        "linea": (205, 208, 216),
        "barra_fondo": (228, 230, 236),
        "barra_borde": (0, 0, 0, 14),
        "etiqueta_fondo": (255, 255, 255),
        "etiqueta_borde": (0, 0, 0, 22),
        "resalte": (0, 0, 0, 10),
        "soltar_fondo": (0, 0, 0, 6),
        "interruptor_apagado": (200, 204, 214),
        "perilla": (255, 255, 255),
        "z": (60, 64, 76),
        "verde": (40, 160, 90),
        "ventanilla_fondo": (244, 245, 248),
        "ventanilla_panel": (230, 232, 238),
        "isla_arriba": (232, 234, 239),
        "isla_abajo": (218, 221, 228),
    },
}


# Los colores del tema actual (aplicar_tema() los llena; aquí solo se declaran para que el editor los conozca)
COLOR_LUZ = COLOR_LUZ_ENCIMA = COLOR_SOBRE_LUZ = COLOR_OJO = COLOR_BRILLO_OJOS = COLOR_TEXTO =\
COLOR_TEXTO_SUAVE = COLOR_TEXTO_GRIS = COLOR_ROJO = COLOR_BOTON = COLOR_BOTON_ENCIMA =\
COLOR_ACTIVO_FONDO = COLOR_LINEA = COLOR_BARRA_FONDO = COLOR_BARRA_BORDE = COLOR_ETIQUETA_FONDO =\
COLOR_ETIQUETA_BORDE = COLOR_RESALTE = COLOR_SOLTAR_FONDO = COLOR_INTERRUPTOR_APAGADO =\
COLOR_PERILLA = COLOR_Z = COLOR_VERDE = COLOR_VENTANILLA_FONDO = COLOR_VENTANILLA_PANEL =\
COLOR_ISLA_ARRIBA = COLOR_ISLA_ABAJO = None


# Estilos (Ajustes → Apariencia). Cada estilo cambia TODO: el tema (claro u oscuro), Brooh, las islas y las ventanas.
#   formal   → blanco y negro, claro y sobrio (para la oficina)
#   estandar → el Brooh original, oscuro con azul
#   pastel   → claro y divertido, en el color que elijas (rosa, lila, durazno, menta o cielo)
ESTILOS = [("formal", "Formal"), ("estandar", "Estándar"), ("pastel", "Pastel")]
TEMA_DE_ESTILO = {"formal": "claro", "estandar": "oscuro", "pastel": "claro"}
COLORES_PASTEL = [("rosa", "Rosa", (226, 96, 156)), ("lila", "Lila", (146, 104, 222)),
                  ("durazno", "Durazno", (236, 128, 88)), ("menta", "Menta", (34, 166, 136)),
                  ("cielo", "Cielo", (66, 146, 230))]
COLOR_PASTEL_ACTUAL = "rosa"


def _mezcla(a, b, cuanto):
    return tuple(int(round(x + (y - x) * cuanto)) for x, y in zip(a, b))


def cambios_pastel(color):
    """El estilo Pastel se arma desde UN color: fondos casi blancos teñidos de él y el acento en él."""
    blanco = (255, 255, 255)
    return {"luz": color, "luz_encima": _mezcla(color, blanco, 0.22), "sobre_luz": blanco,
            "ojo": _mezcla(color, (30, 20, 40), 0.55), "texto": _mezcla((34, 30, 44), color, 0.18),
            "texto_suave": _mezcla((100, 92, 112), color, 0.22), "texto_gris": _mezcla((150, 142, 160), color, 0.2),
            "boton": _mezcla(blanco, color, 0.12), "boton_encima": _mezcla(blanco, color, 0.2),
            "activo_fondo": _mezcla(blanco, color, 0.16), "linea": _mezcla(blanco, color, 0.26),
            "barra_fondo": _mezcla(blanco, color, 0.09), "etiqueta_fondo": _mezcla(blanco, color, 0.03),
            "interruptor_apagado": _mezcla(blanco, color, 0.3), "z": _mezcla(color, (40, 20, 40), 0.25),
            "ventanilla_fondo": _mezcla(blanco, color, 0.04), "ventanilla_panel": _mezcla(blanco, color, 0.1),
            "isla_arriba": _mezcla(blanco, color, 0.07), "isla_abajo": _mezcla(blanco, color, 0.16)}


CAMBIOS_DE_ESTILO = {
    "formal": {
        # Blanco: papel y grafito. Grises con contraste, acento negro, sin brillos de color.
        "claro": {"luz": (28, 28, 30), "luz_encima": (64, 64, 68), "sobre_luz": (255, 255, 255),
                  "ojo": (24, 24, 26), "texto": (20, 20, 22), "texto_suave": (88, 88, 94), "texto_gris": (138, 138, 144),
                  "rojo": (186, 46, 46), "boton": (234, 234, 236), "boton_encima": (220, 220, 224),
                  "activo_fondo": (226, 226, 230), "linea": (206, 206, 210), "barra_fondo": (240, 240, 242),
                  "barra_borde": (0, 0, 0, 26), "etiqueta_fondo": (250, 250, 250), "etiqueta_borde": (0, 0, 0, 30),
                  "interruptor_apagado": (200, 200, 204), "z": (60, 60, 64), "verde": (40, 40, 44),
                  "ventanilla_fondo": (246, 246, 247), "ventanilla_panel": (232, 232, 235),
                  "isla_arriba": (246, 246, 247), "isla_abajo": (228, 228, 231)},
        # Negro: ébano y plata. Negro profundo, texto blanco, acento plateado.
        "oscuro": {"luz": (232, 232, 236), "luz_encima": (255, 255, 255), "sobre_luz": (12, 12, 14),
                   "ojo": (244, 244, 246), "brillo_ojos": (170, 170, 176), "texto": (238, 238, 240),
                   "texto_suave": (160, 160, 166), "texto_gris": (112, 112, 118), "rojo": (232, 96, 96),
                   "boton": (24, 24, 26), "boton_encima": (38, 38, 42), "activo_fondo": (32, 32, 36), "linea": (52, 52, 56),
                   "barra_fondo": (12, 12, 13), "barra_borde": (255, 255, 255, 20), "etiqueta_fondo": (26, 26, 28),
                   "interruptor_apagado": (48, 48, 52), "z": (210, 210, 214), "verde": (226, 226, 230),
                   "ventanilla_fondo": (8, 8, 9), "ventanilla_panel": (20, 20, 22),
                   "isla_arriba": (22, 22, 24), "isla_abajo": (8, 8, 9)},
    },
}
TONOS_FORMAL = [("blanco", "Blanco"), ("negro", "Negro")]
TEMA_ACTUAL = "oscuro"
# Las ventanas (Ajustes, Manual, Políticas): color de arriba y de abajo de la tarjeta
FONDO_VENTANAS = {"estandar": ((36, 38, 48), (20, 21, 27)), "formal": ((250, 250, 251), (236, 236, 238)),
                  "formal_negro": ((26, 26, 28), (8, 8, 9))}
ESTILO_ACTUAL = "estandar"


def ventana_clara():
    return TEMA_ACTUAL == "claro"


def color_ventana(clave, alfa=None):
    """Colores de texto y vidrio de las ventanas propias, según si el estilo es claro u oscuro."""
    if clave == "vidrio":                                  # capas encima del fondo (filas, canales, brillos)
        return QColor(255, 255, 255, alfa) if not ventana_clara() else QColor(0, 0, 0, int(alfa * 0.55))
    if clave == "canal":
        return QColor(0, 0, 0, 80) if not ventana_clara() else QColor(0, 0, 0, 22)
    oscuro = {"texto": (236, 238, 244), "suave": (170, 174, 188), "tenue": (120, 126, 140)}
    claro = {"texto": (22, 22, 28), "suave": (92, 92, 104), "tenue": (140, 140, 150)}
    if ESTILO_ACTUAL == "pastel":
        claro = {k: _mezcla(v, COLORES_PASTEL_DICT.get(COLOR_PASTEL_ACTUAL, (226, 96, 156)), 0.18) for k, v in claro.items()}
    return QColor(*(claro if ventana_clara() else oscuro)[clave])


COLORES_PASTEL_DICT = {c: rgb for c, _, rgb in COLORES_PASTEL}


def fondo_ventanas():
    if ESTILO_ACTUAL == "pastel":
        color = COLORES_PASTEL_DICT.get(COLOR_PASTEL_ACTUAL, (226, 96, 156))
        return _mezcla((255, 255, 255), color, 0.05), _mezcla((255, 255, 255), color, 0.14)
    if ESTILO_ACTUAL == "formal" and TEMA_ACTUAL == "oscuro":
        return FONDO_VENTANAS["formal_negro"]
    return FONDO_VENTANAS.get(ESTILO_ACTUAL, FONDO_VENTANAS["estandar"])


def aplicar_tema(nombre, estilo=None, color_pastel=None):
    """Crea las variables COLOR_LUZ, COLOR_TEXTO... con los colores del tema elegido (y su estilo).
    Ejemplo: "luz" -> COLOR_LUZ. Todo el dibujo usa estas variables, por eso cambia de golpe."""
    global ESTILO_ACTUAL, COLOR_PASTEL_ACTUAL, TEMA_ACTUAL
    TEMA_ACTUAL = nombre
    if estilo is not None:
        ESTILO_ACTUAL = estilo if estilo in TEMA_DE_ESTILO else "estandar"
    if color_pastel in COLORES_PASTEL_DICT:
        COLOR_PASTEL_ACTUAL = color_pastel
    colores = dict(TEMAS[nombre])
    if ESTILO_ACTUAL == "pastel" and nombre == "claro":
        colores.update(cambios_pastel(COLORES_PASTEL_DICT[COLOR_PASTEL_ACTUAL]))
    else:
        colores.update(CAMBIOS_DE_ESTILO.get(ESTILO_ACTUAL, {}).get(nombre, {}))
    for clave, valor in colores.items():
        publicar_tema("COLOR_" + clave.upper(), QColor(*valor) if valor else None)
    for nombre_global in ("ESTILO_ACTUAL", "COLOR_PASTEL_ACTUAL", "TEMA_ACTUAL"):
        publicar_tema(nombre_global, globals()[nombre_global])


aplicar_tema("oscuro")


def con_transparencia(color, alfa):
    """El mismo color, pero transparente (alfa 0 = invisible, 255 = sólido)."""
    nuevo = QColor(color)
    nuevo.setAlpha(alfa)
    return nuevo


def mezclar_color(a, b, cuanto):
    return QColor(int(mezclar(a.red(), b.red(), cuanto)), int(mezclar(a.green(), b.green(), cuanto)),
                  int(mezclar(a.blue(), b.blue(), cuanto)), int(mezclar(a.alpha(), b.alpha(), cuanto)))


def aplicar_calidez(tema, calidez):
    """De noche, la luz de Brooh se vuelve más cálida (menos azul): ojos, su brillo y las z."""
    if tema != "oscuro" or calidez <= 0:
        return
    for nombre, calido in (("OJO", QColor(255, 232, 205)), ("BRILLO_OJOS", QColor(255, 176, 120)), ("Z", QColor(250, 228, 200))):
        actual = globals()["COLOR_" + nombre]
        if actual is not None:
            publicar_tema("COLOR_" + nombre, mezclar_color(actual, calido, calidez))
