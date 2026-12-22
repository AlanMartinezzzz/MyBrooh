"""Los colores de Brooh: temas, estilos, aplicar_tema(), color_ventana() y la calidez de la noche.
(Parte de Brooh: antes vivía en main.py; ver docs/arquitectura.md.)"""
from comun import *
from ajustes import *
from utilidades import *
from PySide6.QtGui import QFontDatabase, QImageReader          # cargar las letras de cada estilo (fuentes/)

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


# Estilos (Ajustes → Apariencia). Cada estilo cambia TODO: colores, letras, el material de cada pieza (paneles,
# botones, islas), Brooh, las ventanas, Brooh IA y el ícono. Brooh siempre es el mismo mando con dos ojos.
#   original  → el de fábrica: negro mate y azul cobalto con una tira de luz, como una cocina moderna
#   estandar  → el primer Brooh, gris oscuro con azul
#   relieve   → negro en relieve (neumórfico): lo que tocas sobresale, lo elegido se hunde
#   analogico → radio de hoy con aire clásico: tela grafito, aluminio satinado, cuero caramelo y un naranja
#   abismo    → caverna azul: marcos de plata con filigrana y motas de luz
#   ruinas    → templo en el bosque: piedra tallada, oro, gemas y luciérnagas
ESTILOS = [("original", "Original"), ("estandar", "Estándar"), ("relieve", "Relieve"), ("analogico", "Analógico"),
           ("abismo", "Abismo"), ("ruinas", "Ruinas")]
TEMA_DE_ESTILO = {"original": "oscuro", "estandar": "oscuro", "relieve": "oscuro", "analogico": "oscuro", "abismo": "oscuro",
                  "ruinas": "oscuro"}
ESTILOS_VIEJOS = {"formal": "relieve", "pastel": "estandar"}     # se quitaron en Beta v3: se pasan a uno de estos


def _mezcla(a, b, cuanto):
    return tuple(int(round(x + (y - x) * cuanto)) for x, y in zip(a, b))


# Las letras de cada estilo (archivos en fuentes/, se cargan con cargar_fuentes()). Si una no está, se usa la
# del sistema (FUENTE_SISTEMA).
#   texto    → casi todo   ·  titulo → títulos de ventanas y saludos  ·  numero → reloj, temporizador, medidas
#   etiqueta → textos chiquitos en mayúsculas  ·  frase → frases con personalidad (cursiva)
#   mayusculas / espacio → si los títulos van en MAYÚSCULAS y cuánto aire llevan entre letras (en %)
#   escala   → para que cada letra se lea del mismo tamaño que la del sistema (unas son más chicas o más anchas)
FUENTE_SISTEMA = FUENTE_UI
FUENTE_DIN = "DIN Alternate" if ES_MAC else "Bahnschrift"        # ya vienen con Mac y Windows: la letra de hornos y tableros
_LETRAS_SISTEMA = dict(texto=FUENTE_SISTEMA, titulo=FUENTE_SISTEMA, numero=FUENTE_SISTEMA, etiqueta=FUENTE_SISTEMA,
                       frase=FUENTE_SISTEMA, mayusculas=False, espacio=0, escala=1.0, escala_titulo=1.0, cursiva=False)

# Cada VARIANTE es un tema completo. Guarda:
#   colores  → los que cambian sobre TEMAS["oscuro"]
#   ventanas → (arriba, abajo) del fondo de Ajustes, Manual y Políticas
#   texto    → texto, suave y tenue de esas ventanas (None = los del tema)
#   papel    → las hojas del Manual
#   cuerpo   → el cuerpo de Brooh en la ventana de la IA (arriba, abajo)
#   ambiente → el lugar donde vive: cocina, cristal, taller, radio, caverna o selva (dibujos.py → AMBIENTES)
#   material → cómo se pintan paneles, botones e islas (materiales.py): laca, vidrio, relieve, tela, abismo o piedra
#   letras   → sus letras (ver arriba)
#   sufijo   → el de sus imágenes en frames/ (dormido_base{sufijo}.png...) y su ícono (iconos/icono{sufijo}.png)
VARIANTES = {
    "original": dict(
        colores={"luz": (86, 140, 255), "luz_encima": (126, 168, 255), "sobre_luz": (5, 9, 20),
                 "ojo": (232, 241, 255), "brillo_ojos": (64, 122, 255), "texto": (240, 245, 255),
                 "texto_suave": (156, 169, 198), "texto_gris": (110, 122, 150), "rojo": (255, 112, 124),
                 "boton": (20, 25, 37), "boton_encima": (29, 38, 58), "activo_fondo": (20, 40, 86), "linea": (32, 40, 58),
                 "barra_fondo": (11, 14, 22), "barra_borde": (150, 185, 255, 18), "etiqueta_fondo": (16, 21, 32),
                 "etiqueta_borde": (150, 185, 255, 34), "resalte": (150, 185, 255, 14), "soltar_fondo": (150, 185, 255, 7),
                 "interruptor_apagado": (32, 39, 56), "perilla": (247, 250, 255), "z": (190, 212, 255),
                 "verde": (84, 222, 168), "ventanilla_fondo": (9, 12, 18), "ventanilla_panel": (17, 21, 32),
                 "isla_arriba": (15, 18, 27), "isla_abajo": (5, 6, 10)},
        ventanas=((17, 21, 32), (8, 10, 16)), texto={"texto": (240, 245, 255), "suave": (156, 169, 198),
                                                     "tenue": (110, 122, 150)},
        papel=((246, 248, 252), (224, 230, 242)), cuerpo=((26, 36, 62), (8, 11, 19)), ambiente="cocina",
        material="laca", sufijo="_original", letras=dict(_LETRAS_SISTEMA, titulo=FUENTE_DIN, numero=FUENTE_DIN, escala_titulo=1.06)),
    "estandar": dict(colores={}, ventanas=((36, 38, 48), (20, 21, 27)), texto=None,
                     papel=((250, 247, 240), (226, 220, 208)), cuerpo=((36, 38, 47), (12, 13, 17)),
                     ambiente="cristal", material="vidrio", letras=_LETRAS_SISTEMA, sufijo=""),
    "relieve": dict(
        colores={"luz": (242, 242, 243), "luz_encima": (255, 255, 255), "sobre_luz": (20, 21, 23),
                 "ojo": (244, 246, 251), "brillo_ojos": (190, 200, 222), "texto": (232, 232, 234),
                 "texto_suave": (146, 149, 156), "texto_gris": (106, 109, 116), "rojo": (236, 120, 120),
                 "boton": (36, 37, 41), "boton_encima": (45, 46, 51), "activo_fondo": (24, 24, 27), "linea": (48, 49, 54),
                 "barra_fondo": (31, 32, 35), "barra_borde": (255, 255, 255, 10), "etiqueta_fondo": (40, 41, 45),
                 "etiqueta_borde": (255, 255, 255, 16), "resalte": (255, 255, 255, 8), "soltar_fondo": (255, 255, 255, 5),
                 "interruptor_apagado": (24, 24, 27), "perilla": (46, 47, 51), "z": (190, 194, 202),
                 "verde": (140, 210, 170), "ventanilla_fondo": (30, 31, 34), "ventanilla_panel": (25, 25, 28),
                 "isla_arriba": (34, 35, 38), "isla_abajo": (29, 30, 33)},
        ventanas=((33, 34, 38), (28, 29, 32)), texto={"texto": (236, 236, 238), "suave": (150, 153, 160),
                                                      "tenue": (110, 113, 120)},
        papel=((236, 236, 238), (214, 215, 219)), cuerpo=((46, 47, 51), (28, 29, 32)), ambiente="taller",
        material="relieve", sufijo="_relieve",
        letras=dict(texto="Poppins", titulo="Bebas Neue", numero="Bebas Neue", etiqueta="Poppins", frase="Poppins",
                    mayusculas=True, espacio=8, escala=0.92, escala_titulo=1.55, cursiva=False)),
    "analogico": dict(
        colores={"luz": (255, 146, 84), "luz_encima": (255, 168, 114), "sobre_luz": (36, 17, 6),
                 "ojo": (255, 243, 226), "brillo_ojos": (255, 190, 140), "texto": (245, 241, 235),
                 "texto_suave": (182, 176, 168), "texto_gris": (134, 129, 122), "rojo": (236, 92, 84),
                 "boton": (30, 29, 28), "boton_encima": (62, 59, 57), "activo_fondo": (62, 45, 35), "linea": (66, 63, 61),
                 "barra_fondo": (78, 48, 30), "barra_borde": (226, 222, 215, 40), "etiqueta_fondo": (38, 36, 35),
                 "etiqueta_borde": (226, 222, 215, 60), "resalte": (245, 241, 235, 12), "soltar_fondo": (245, 241, 235, 8),
                 "interruptor_apagado": (24, 23, 22), "perilla": (240, 237, 231), "z": (236, 226, 212),
                 "verde": (150, 205, 150), "ventanilla_fondo": (38, 36, 35), "ventanilla_panel": (29, 28, 27),
                 "isla_arriba": (50, 48, 46), "isla_abajo": (33, 31, 30)},
        ventanas=((46, 44, 42), (31, 30, 29)), texto={"texto": (245, 241, 235), "suave": (182, 176, 168),
                                                      "tenue": (134, 129, 122)},
        papel=((250, 246, 239), (236, 229, 218)), cuerpo=((62, 59, 57), (33, 31, 30)), ambiente="radio",
        material="tela", sufijo="_analogico",
        letras=dict(texto="Poppins", titulo="Poppins", numero="IBM Plex Mono", etiqueta="Poppins", frase="Poppins",
                    mayusculas=False, espacio=0, escala=0.92, escala_titulo=1.0, cursiva=False)),
    "abismo": dict(
        colores={"luz": (191, 227, 255), "luz_encima": (214, 238, 255), "sobre_luz": (6, 10, 20),
                 "ojo": (242, 248, 255), "brillo_ojos": (140, 195, 255), "texto": (227, 234, 247),
                 "texto_suave": (146, 158, 186), "texto_gris": (100, 112, 142), "rojo": (232, 112, 128),
                 "boton": (12, 18, 32), "boton_encima": (20, 29, 50), "activo_fondo": (26, 40, 70), "linea": (58, 70, 98),
                 "barra_fondo": (8, 12, 22), "barra_borde": (196, 210, 235, 50), "etiqueta_fondo": (12, 18, 32),
                 "etiqueta_borde": (196, 210, 235, 90), "resalte": (196, 210, 235, 14), "soltar_fondo": (196, 210, 235, 7),
                 "interruptor_apagado": (6, 9, 17), "perilla": (230, 240, 255), "z": (200, 222, 252),
                 "verde": (120, 220, 190), "ventanilla_fondo": (8, 11, 20), "ventanilla_panel": (5, 8, 15),
                 "isla_arriba": (17, 25, 44), "isla_abajo": (8, 12, 22)},
        ventanas=((18, 27, 48), (8, 12, 22)), texto={"texto": (227, 234, 247), "suave": (150, 162, 190),
                                                     "tenue": (100, 112, 140)},
        papel=((246, 247, 252), (218, 222, 236)), cuerpo=((34, 48, 90), (14, 21, 40)), ambiente="caverna",
        material="abismo", sufijo="_abismo",
        letras=dict(texto="Alegreya Sans", titulo="Cinzel", numero="Cinzel", etiqueta="Cinzel", frase="Alegreya",
                    mayusculas=True, espacio=8, escala=1.1, escala_titulo=1.0, cursiva=True)),
    "ruinas": dict(
        colores={"luz": (217, 173, 79), "luz_encima": (236, 196, 104), "sobre_luz": (42, 29, 8),
                 "ojo": (255, 230, 163), "brillo_ojos": (240, 180, 80), "texto": (239, 230, 207),
                 "texto_suave": (190, 178, 148), "texto_gris": (136, 127, 104), "rojo": (224, 112, 90),
                 "boton": (64, 62, 54), "boton_encima": (78, 75, 66), "activo_fondo": (52, 66, 40), "linea": (31, 30, 26),
                 "barra_fondo": (52, 50, 44), "barra_borde": (217, 173, 79, 90), "etiqueta_fondo": (59, 57, 50),
                 "etiqueta_borde": (217, 173, 79, 120), "resalte": (255, 240, 200, 12), "soltar_fondo": (255, 240, 200, 6),
                 "interruptor_apagado": (36, 35, 31), "perilla": (240, 230, 200), "z": (240, 220, 160),
                 "verde": (143, 196, 90), "ventanilla_fondo": (46, 44, 39), "ventanilla_panel": (36, 35, 31),
                 "isla_arriba": (78, 75, 65), "isla_abajo": (56, 54, 47)},
        ventanas=((79, 76, 66), (51, 49, 43)), texto={"texto": (239, 230, 207), "suave": (192, 180, 150),
                                                      "tenue": (142, 132, 108)},
        papel=((239, 227, 191), (226, 211, 166)), cuerpo=((98, 94, 81), (58, 56, 48)), ambiente="selva",
        material="piedra", sufijo="_ruinas",
        letras=dict(texto="Alegreya", titulo="Uncial Antiqua", numero="Alegreya", etiqueta="Alegreya SC", frase="Alegreya",
                    mayusculas=False, espacio=0, escala=1.1, escala_titulo=1.15, cursiva=True)),
}
TEMA_ACTUAL = "oscuro"
ESTILO_ACTUAL = "original"
TONO_ACTUAL = "oscuro"              # (Relieve tenía claro y oscuro; desde Beta v3 solo es negro)
VARIANTE_ACTUAL = "original"
MATERIAL_ACTUAL = "laca"
LETRAS = dict(_LETRAS_SISTEMA)
FUENTE_TITULO = FUENTE_NUMERO = FUENTE_ETIQUETA = FUENTE_FRASE = FUENTE_SISTEMA


def estilo_valido(estilo):
    """El estilo guardado, o su reemplazo si era uno que ya no existe (Formal → Relieve, Pastel → Estándar)."""
    estilo = ESTILOS_VIEJOS.get(estilo, estilo)
    return estilo if estilo in TEMA_DE_ESTILO else "original"


def tema_de(estilo, tono="oscuro"):
    """¿El estilo es claro u oscuro? (Desde Beta v3 todos son oscuros; tono se queda por compatibilidad.)"""
    return TEMA_DE_ESTILO.get(estilo_valido(estilo), "oscuro")


def variante_de(estilo, tono="oscuro"):
    return estilo_valido(estilo)


def datos_variante(variante=None):
    return VARIANTES.get(variante or VARIANTE_ACTUAL, VARIANTES["original"])


_FUENTES_CARGADAS = set()


def cargar_fuentes():
    """Carga las letras de fuentes/ (Poppins, Oswald, Cinzel...) para que Qt las pueda usar. Se llama una vez,
    después de crear la QApplication. Devuelve las familias que quedaron listas."""
    carpeta = CARPETA / "fuentes"
    for archivo in sorted(carpeta.glob("*.ttf")) if carpeta.exists() else []:
        indice = QFontDatabase.addApplicationFont(str(archivo))
        if indice < 0:
            registro.warning("No pude cargar la letra %s", archivo.name)
            continue
        _FUENTES_CARGADAS.update(QFontDatabase.applicationFontFamilies(indice))
    if QFontDatabase.hasFamily(FUENTE_DIN):
        _FUENTES_CARGADAS.add(FUENTE_DIN)
    return set(_FUENTES_CARGADAS)


def calentar_letras():
    """Dibuja un símbolo raro donde nadie lo ve. El primero obliga a Windows a abrir todas sus letras para encontrarlo
    (medio segundo): mejor aquí, al arrancar, que al tocar un botón."""
    imagen = QImage(8, 8, QImage.Format_ARGB32_Premultiplied)
    pincel = QPainter(imagen)
    for familia in {_familia(letra) for letra in LETRAS.values() if isinstance(letra, str)}:
        pincel.setFont(QFont(familia, 9))
        pincel.drawText(0, 8, "◎")
    pincel.end()


def _familia(nombre):
    """La letra pedida si está cargada (o es la del sistema); si no, la del sistema."""
    return nombre if (nombre == FUENTE_SISTEMA or nombre in _FUENTES_CARGADAS) else FUENTE_SISTEMA


def fuente(papel="texto", puntos=10, peso=None, cursiva=False):
    """Una QFont del estilo actual. papel: texto, titulo, numero, etiqueta o frase.
    Ejemplo: fuente("titulo", 14, QFont.Bold) → Bebas Neue en Relieve, Cinzel en Abismo..."""
    letras = LETRAS
    escala = letras["escala_titulo"] if papel == "titulo" else letras["escala"]
    f = QFont(_familia(letras.get(papel, FUENTE_SISTEMA)))
    f.setPointSizeF(max(5.0, puntos * escala))
    if peso is not None:
        f.setWeight(peso)
    if papel in ("titulo", "etiqueta") and letras["mayusculas"]:
        f.setCapitalization(QFont.AllUppercase)
        f.setLetterSpacing(QFont.PercentageSpacing, 100 + letras["espacio"])
    if cursiva or (papel == "frase" and letras["cursiva"]):
        f.setItalic(True)
    if papel == "numero" and hasattr(f, "setFeature"):      # números del mismo alto y ancho (el reloj no "baila")
        f.setFeature(QFont.Tag("lnum"), 1)
        f.setFeature(QFont.Tag("tnum"), 1)
    return f


def ruta_icono(extension="png", variante=None):
    """El ícono del estilo: frames/iconos/icono_abismo.png (ventanas y bandeja) o brooh_abismo.ico (accesos
    directos de Windows). Si falta, el de Estándar."""
    nombre = "brooh" if extension == "ico" else "icono"
    sufijo = datos_variante(variante)["sufijo"]
    ruta = CARPETA / "frames" / "iconos" / f"{nombre}{sufijo}.{extension}"
    return ruta if ruta.exists() else CARPETA / "frames" / "iconos" / f"{nombre}.{extension}"


def icono_del_estilo():
    """Con todos los tamaños del .ico (16 a 256): la barra de tareas usa el que le toca y no estira uno chico."""
    icono, lector = QIcon(), QImageReader(str(ruta_icono("ico")))
    while (imagen := lector.read()) and not imagen.isNull():
        icono.addPixmap(QPixmap.fromImage(imagen))
        if not lector.jumpToNextImage():
            break
    return icono if not icono.isNull() else QIcon(str(ruta_icono()))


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
    global ESTILO_ACTUAL, TONO_ACTUAL, TEMA_ACTUAL, VARIANTE_ACTUAL, MATERIAL_ACTUAL, LETRAS
    if estilo is not None:
        ESTILO_ACTUAL = estilo_valido(estilo)
    if tono in ("claro", "oscuro"):
        TONO_ACTUAL = tono
    TEMA_ACTUAL = tema_de(ESTILO_ACTUAL, TONO_ACTUAL) if (estilo is not None or nombre is None) else nombre
    VARIANTE_ACTUAL = variante_de(ESTILO_ACTUAL, TONO_ACTUAL)
    datos = datos_variante()
    MATERIAL_ACTUAL = datos["material"]
    LETRAS = dict(datos["letras"])
    colores = dict(TEMAS[TEMA_ACTUAL])
    colores.update(datos["colores"])
    for clave, valor in colores.items():
        publicar_tema("COLOR_" + clave.upper(), QColor(*valor) if valor else None)
    for nombre_global in ("ESTILO_ACTUAL", "TONO_ACTUAL", "TEMA_ACTUAL", "VARIANTE_ACTUAL", "MATERIAL_ACTUAL", "LETRAS"):
        publicar_tema(nombre_global, globals()[nombre_global])
    # las letras: FUENTE_UI es la de casi todo el texto (las que no están cargadas caen en la del sistema)
    for nombre_global, papel in (("FUENTE_UI", "texto"), ("FUENTE_TITULO", "titulo"), ("FUENTE_NUMERO", "numero"),
                                 ("FUENTE_ETIQUETA", "etiqueta"), ("FUENTE_FRASE", "frase")):
        publicar_tema(nombre_global, _familia(LETRAS[papel]))
    olvidar_dibujos()


aplicar_tema(estilo="original")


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
    olvidar_dibujos()
