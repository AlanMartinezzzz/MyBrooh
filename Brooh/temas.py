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


# Estilos (Ajustes → Apariencia). Cada estilo cambia TODO: el tema (claro u oscuro), Brooh, las islas, las ventanas,
# Brooh IA y el ícono. Brooh siempre es el mismo mando con dos ojos: solo cambian su material y su luz.
#   estandar  → el Brooh original, oscuro con azul
#   relieve   → gris suave en relieve (neumórfico), en claro u oscuro
#   analogico → crema, grafito y latón, como una cámara de rollo
#   abismo    → azul noche profundo con motas de luz que suben despacio
#   ruinas    → piedra con musgo, ojos ámbar y luciérnagas
ESTILOS = [("estandar", "Estándar"), ("relieve", "Relieve"), ("analogico", "Analógico"), ("abismo", "Abismo"),
           ("ruinas", "Ruinas")]
TEMA_DE_ESTILO = {"estandar": "oscuro", "relieve": "claro", "analogico": "claro", "abismo": "oscuro", "ruinas": "oscuro"}
TONOS_RELIEVE = [("claro", "Claro"), ("oscuro", "Oscuro")]
ESTILOS_VIEJOS = {"formal": "relieve", "pastel": "estandar"}     # se quitaron en Beta v3: se pasan a uno de estos


def _mezcla(a, b, cuanto):
    return tuple(int(round(x + (y - x) * cuanto)) for x, y in zip(a, b))


# Cada VARIANTE es un tema completo (Relieve tiene dos: claro y oscuro). Guarda:
#   colores  → los que cambian sobre TEMAS["claro"] u TEMAS["oscuro"]
#   ventanas → (arriba, abajo) del fondo de Ajustes, Manual y Políticas
#   texto    → texto, suave y tenue de esas ventanas (None = los de claro/oscuro)
#   papel    → las hojas del Manual
#   cuerpo   → el cuerpo de Brooh en la ventana de la IA (arriba, abajo)
#   ambiente → algo que se mueve en sus pantallas: None, "motas" (Abismo) o "luciernagas" (Ruinas)
#   sufijo   → el de sus imágenes en frames/ (dormido_base{sufijo}.png...) y su ícono (iconos/icono{sufijo}.png)
VARIANTES = {
    "estandar": dict(colores={}, ventanas=((36, 38, 48), (20, 21, 27)), texto=None,
                     papel=((250, 247, 240), (226, 220, 208)), cuerpo=((36, 38, 47), (12, 13, 17)),
                     ambiente=None, sufijo=""),
    "relieve_claro": dict(
        colores={"luz": (84, 110, 156), "luz_encima": (104, 132, 180), "sobre_luz": (255, 255, 255),
                 "ojo": (46, 52, 66), "brillo_ojos": None, "texto": (44, 50, 64), "texto_suave": (98, 106, 122),
                 "texto_gris": (146, 152, 166), "rojo": (200, 80, 80), "boton": (227, 230, 236),
                 "boton_encima": (236, 239, 244), "activo_fondo": (214, 220, 232), "linea": (204, 208, 216),
                 "barra_fondo": (227, 230, 236), "barra_borde": (0, 0, 0, 16), "etiqueta_fondo": (236, 239, 244),
                 "etiqueta_borde": (0, 0, 0, 18), "resalte": (0, 0, 0, 9), "soltar_fondo": (0, 0, 0, 6),
                 "interruptor_apagado": (206, 211, 220), "perilla": (250, 251, 252), "z": (90, 98, 116),
                 "verde": (60, 150, 110), "ventanilla_fondo": (229, 232, 238), "ventanilla_panel": (220, 224, 231),
                 "isla_arriba": (234, 237, 242), "isla_abajo": (219, 223, 230)},
        ventanas=((234, 237, 242), (219, 223, 230)), texto={"texto": (40, 46, 60), "suave": (96, 104, 120),
                                                             "tenue": (140, 146, 160)},
        papel=((247, 248, 250), (222, 225, 231)), cuerpo=((238, 240, 245), (212, 216, 224)), ambiente=None,
        sufijo="_relieve_claro"),
    "relieve_oscuro": dict(
        colores={"luz": (136, 168, 222), "luz_encima": (160, 188, 236), "sobre_luz": (18, 20, 26),
                 "ojo": (222, 230, 244), "brillo_ojos": (120, 150, 210), "texto": (222, 226, 234),
                 "texto_suave": (156, 162, 176), "texto_gris": (112, 118, 132), "rojo": (236, 120, 120),
                 "boton": (46, 49, 56), "boton_encima": (55, 59, 67), "activo_fondo": (52, 58, 72), "linea": (62, 66, 75),
                 "barra_fondo": (43, 46, 52), "barra_borde": (255, 255, 255, 12), "etiqueta_fondo": (50, 53, 60),
                 "etiqueta_borde": (255, 255, 255, 18), "resalte": (255, 255, 255, 10), "soltar_fondo": (255, 255, 255, 6),
                 "interruptor_apagado": (58, 62, 71), "perilla": (236, 238, 242), "z": (200, 208, 222),
                 "verde": (120, 210, 160), "ventanilla_fondo": (40, 43, 49), "ventanilla_panel": (48, 51, 58),
                 "isla_arriba": (51, 54, 61), "isla_abajo": (38, 41, 47)},
        ventanas=((51, 54, 61), (36, 39, 45)), texto=None, papel=((242, 243, 246), (220, 222, 228)),
        cuerpo=((54, 57, 64), (34, 36, 42)), ambiente=None, sufijo="_relieve_oscuro"),
    "analogico": dict(
        colores={"luz": (168, 122, 52), "luz_encima": (190, 144, 70), "sobre_luz": (255, 250, 238),
                 "ojo": (42, 38, 34), "brillo_ojos": None, "texto": (40, 36, 32), "texto_suave": (106, 96, 84),
                 "texto_gris": (150, 138, 122), "rojo": (178, 64, 48), "boton": (232, 222, 202),
                 "boton_encima": (224, 212, 188), "activo_fondo": (238, 222, 190), "linea": (212, 198, 172),
                 "barra_fondo": (238, 229, 211), "barra_borde": (60, 40, 10, 30), "etiqueta_fondo": (246, 240, 228),
                 "etiqueta_borde": (60, 40, 10, 34), "resalte": (60, 40, 10, 14), "soltar_fondo": (60, 40, 10, 8),
                 "interruptor_apagado": (210, 196, 170), "perilla": (252, 248, 240), "z": (90, 78, 62),
                 "verde": (86, 130, 70), "ventanilla_fondo": (240, 233, 218), "ventanilla_panel": (230, 220, 200),
                 "isla_arriba": (243, 235, 219), "isla_abajo": (226, 214, 192)},
        ventanas=((245, 238, 223), (228, 217, 196)), texto={"texto": (40, 36, 32), "suave": (106, 96, 84),
                                                             "tenue": (150, 138, 122)},
        papel=((250, 245, 232), (228, 218, 196)), cuerpo=((244, 236, 220), (222, 210, 186)), ambiente=None,
        sufijo="_analogico"),
    "abismo": dict(
        colores={"luz": (150, 190, 236), "luz_encima": (176, 208, 244), "sobre_luz": (8, 12, 24),
                 "ojo": (240, 244, 255), "brillo_ojos": (130, 178, 240), "texto": (222, 230, 244),
                 "texto_suave": (138, 152, 180), "texto_gris": (96, 108, 136), "rojo": (232, 112, 128),
                 "boton": (22, 28, 46), "boton_encima": (30, 38, 60), "activo_fondo": (26, 36, 62), "linea": (40, 48, 72),
                 "barra_fondo": (12, 15, 28), "barra_borde": (170, 200, 255, 18), "etiqueta_fondo": (22, 28, 46),
                 "etiqueta_borde": (170, 200, 255, 26), "resalte": (170, 200, 255, 12), "soltar_fondo": (170, 200, 255, 6),
                 "interruptor_apagado": (34, 42, 66), "perilla": (236, 242, 255), "z": (200, 220, 250),
                 "verde": (120, 220, 190), "ventanilla_fondo": (10, 13, 24), "ventanilla_panel": (18, 23, 40),
                 "isla_arriba": (22, 28, 46), "isla_abajo": (10, 13, 24)},
        ventanas=((22, 28, 46), (8, 10, 20)), texto={"texto": (226, 232, 246), "suave": (150, 164, 192),
                                                     "tenue": (100, 112, 140)},
        papel=((246, 247, 252), (218, 222, 236)), cuerpo=((26, 32, 52), (8, 10, 20)), ambiente="motas",
        sufijo="_abismo"),
    "ruinas": dict(
        colores={"luz": (132, 180, 96), "luz_encima": (154, 200, 116), "sobre_luz": (14, 20, 10),
                 "ojo": (255, 228, 160), "brillo_ojos": (236, 172, 72), "texto": (232, 228, 210),
                 "texto_suave": (164, 162, 140), "texto_gris": (118, 118, 100), "rojo": (220, 110, 90),
                 "boton": (44, 46, 40), "boton_encima": (54, 57, 49), "activo_fondo": (46, 58, 40), "linea": (62, 64, 56),
                 "barra_fondo": (30, 32, 28), "barra_borde": (220, 230, 190, 14), "etiqueta_fondo": (44, 46, 40),
                 "etiqueta_borde": (220, 230, 190, 22), "resalte": (220, 230, 190, 12), "soltar_fondo": (220, 230, 190, 6),
                 "interruptor_apagado": (58, 61, 52), "perilla": (240, 236, 220), "z": (230, 220, 180),
                 "verde": (150, 210, 110), "ventanilla_fondo": (26, 28, 24), "ventanilla_panel": (38, 40, 35),
                 "isla_arriba": (50, 53, 46), "isla_abajo": (30, 32, 28)},
        ventanas=((48, 51, 44), (26, 28, 24)), texto={"texto": (234, 230, 212), "suave": (168, 166, 144),
                                                      "tenue": (122, 122, 104)},
        papel=((246, 240, 222), (222, 212, 184)), cuerpo=((60, 63, 55), (30, 32, 27)), ambiente="luciernagas",
        sufijo="_ruinas"),
}
CAMBIOS_DE_ESTILO = {v: d["colores"] for v, d in VARIANTES.items()}   # (nombre de antes, por si algo lo usa)
TEMA_ACTUAL = "oscuro"
ESTILO_ACTUAL = "estandar"
TONO_ACTUAL = "claro"               # el de Relieve
VARIANTE_ACTUAL = "estandar"


def estilo_valido(estilo):
    """El estilo guardado, o su reemplazo si era uno que ya no existe (Formal → Relieve, Pastel → Estándar)."""
    estilo = ESTILOS_VIEJOS.get(estilo, estilo)
    return estilo if estilo in TEMA_DE_ESTILO else "estandar"


def tema_de(estilo, tono="claro"):
    """¿El estilo es claro u oscuro? (Relieve depende del tono que elegiste.)"""
    if estilo == "relieve":
        return "oscuro" if tono == "oscuro" else "claro"
    return TEMA_DE_ESTILO.get(estilo, "oscuro")


def variante_de(estilo, tono="claro"):
    return f"relieve_{tema_de(estilo, tono)}" if estilo == "relieve" else estilo_valido(estilo)


def datos_variante(variante=None):
    return VARIANTES.get(variante or VARIANTE_ACTUAL, VARIANTES["estandar"])


def ruta_icono(extension="png", variante=None):
    """El ícono del estilo: frames/iconos/icono_abismo.png (ventanas y bandeja) o brooh_abismo.ico (accesos
    directos de Windows). Si falta, el de Estándar."""
    nombre = "brooh" if extension == "ico" else "icono"
    sufijo = datos_variante(variante)["sufijo"]
    ruta = CARPETA / "frames" / "iconos" / f"{nombre}{sufijo}.{extension}"
    return ruta if ruta.exists() else CARPETA / "frames" / "iconos" / f"{nombre}.{extension}"


def icono_del_estilo():
    return QIcon(str(ruta_icono()))


def ventana_clara():
    return TEMA_ACTUAL == "claro"


def color_ventana(clave, alfa=None):
    """Colores de texto y vidrio de las ventanas propias, según el estilo."""
    if clave == "vidrio":                                  # capas encima del fondo (filas, canales, brillos)
        return QColor(255, 255, 255, alfa) if not ventana_clara() else QColor(0, 0, 0, int(alfa * 0.55))
    if clave == "canal":
        return QColor(0, 0, 0, 80) if not ventana_clara() else QColor(0, 0, 0, 22)
    oscuro = {"texto": (236, 238, 244), "suave": (170, 174, 188), "tenue": (120, 126, 140)}
    claro = {"texto": (22, 22, 28), "suave": (92, 92, 104), "tenue": (140, 140, 150)}
    propios = datos_variante()["texto"] or (claro if ventana_clara() else oscuro)
    return QColor(*propios[clave])


def fondo_ventanas():
    return datos_variante()["ventanas"]


def aplicar_tema(nombre=None, estilo=None, tono=None):
    """Crea las variables COLOR_LUZ, COLOR_TEXTO... con los colores del estilo elegido.
    Ejemplo: "luz" -> COLOR_LUZ. Todo el dibujo usa estas variables, por eso cambia de golpe.
    nombre ("claro"/"oscuro") se deduce del estilo; solo se usa si no das un estilo."""
    global ESTILO_ACTUAL, TONO_ACTUAL, TEMA_ACTUAL, VARIANTE_ACTUAL
    if estilo is not None:
        ESTILO_ACTUAL = estilo_valido(estilo)
    if tono in ("claro", "oscuro"):
        TONO_ACTUAL = tono
    TEMA_ACTUAL = tema_de(ESTILO_ACTUAL, TONO_ACTUAL) if (estilo is not None or nombre is None) else nombre
    VARIANTE_ACTUAL = variante_de(ESTILO_ACTUAL, TONO_ACTUAL)
    colores = dict(TEMAS[TEMA_ACTUAL])
    colores.update(datos_variante()["colores"])
    for clave, valor in colores.items():
        publicar_tema("COLOR_" + clave.upper(), QColor(*valor) if valor else None)
    for nombre_global in ("ESTILO_ACTUAL", "TONO_ACTUAL", "TEMA_ACTUAL", "VARIANTE_ACTUAL"):
        publicar_tema(nombre_global, globals()[nombre_global])


aplicar_tema(estilo="estandar")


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
