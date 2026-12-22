"""Sección 1: tamaños, tiempos, versión, archivos de datos, formatos y el inventario de herramientas.
(Parte de Brooh: antes vivía en main.py; ver docs/arquitectura.md.)"""
from comun import *


# ------------------------------------------------------------------
#  1. AJUSTES (Cambiar si queremos )
# ------------------------------------------------------------------
# --- Tamaños (en píxeles) ---
VENTANA_ANCHO, VENTANA_ALTO = 1400, 196          # la ventana real; NO cambia de tamaño, solo se anima lo de adentro
LIENZO_ANCHO, LIENZO_ALTO = 400, 180            # Brooh con su sombra; los lados (transparentes) son para las islas
LIENZO_X = (VENTANA_ANCHO - LIENZO_ANCHO) / 2   # dónde empieza Brooh dentro de la ventana
ALTO_LADO = 800                                 # en un costado la ventana es así de alta (o lo que quepa): ahí va el riel de Brooh y sus islas
DESPIERTO_LADO = (240, 348)                     # en un costado la pantalla va parada (ancho, alto); arriba es TAMANO_DESPIERTO
ANCHO_LADO = 560                                # y así de ancha: cabe la pantalla despierta con lo que dice a un lado
LIENZO_LADO, LIENZO_LADO_Y = (268, 392), 16     # su imagen con la sombra, y dónde empieza la pantalla dentro de ella
LADO_ANCHO, LADO_ALTO = 52, 132                 # su aparato del costado (diseño/generar_lado.py): 42 se ven, lo demás es sombra
TAMANO_DORMIDO = (120, 54)                      # zona de Brooh dormido (ancho, alto), incluye la sombra
TAMANO_DESPIERTO = (360, 156)                   # la pantalla cuando Brooh despierta (ancho, alto)
MARGEN_SUPERIOR = 0                             # separación con el borde de arriba (modo fijo)
SEPARACION = 6                                  # cuánto flotan las islas debajo de ese borde (en Original, también Brooh)
ES_MAC = sys.platform == "darwin"               # Brooh también corre en Mac (ver docs/desarrollo.md)
try:                                            # certificados de internet: sin esto, en la app de Mac el clima
    import certifi                              # (y la portada de Spotify) fallaban con "CERTIFICATE_VERIFY_FAILED"
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
except Exception:
    pass
VERSION = "1.0.0-beta.4"                        # la versión publicada (igual que en CHANGELOG.md)
NOMBRE_VERSION = "1.0 Beta 4"
# Las teclas se llaman distinto en cada sistema: en Mac, lo que en Windows es Ctrl es ⌘ (Comando).
# (Qt ya convierte los atajos «Ctrl+…» a ⌘ en Mac; estos textos solo dicen lo correcto al usuario.)
TECLA = "⌘" if ES_MAC else "Ctrl"
ATAJO_COMANDOS = "Control + Shift + Espacio" if ES_MAC else "Ctrl + Shift + Espacio"
ATAJO_IA_HABLAR = "Option + Shift + Espacio" if ES_MAC else "Ctrl + Alt + Espacio"
DONDE_ESTA_EL_ICONO = ("junto al reloj, arriba a la derecha" if ES_MAC else
                       "junto al reloj, en la flechita ^")
FUENTE_UI = "Helvetica Neue" if ES_MAC else "Segoe UI"   # la letra del sistema en cada uno
TRAPECIO_ARRIBA, TRAPECIO_ABAJO, TRAPECIO_ALTO = 100, 76, 38   # forma de Brooh dormido (ancho arriba, ancho abajo, alto)
# (Si cambias estos tamaños, cambia también los scripts de la carpeta diseño/ y vuelve a ejecutarlos)
ESCALA_ISLAS = 0.85              # las islas junto a Brooh: 1 es igual de altas que él dormido

# --- Tiempos ---
MS_POR_PASO = 12                                # cada cuántos milisegundos se mueve la animación (~80 veces por segundo)
AVISO_LENTA_CADA = 30 * 60                      # «Tu PC va lenta»: como mucho una vez cada 30 minutos (segundos)
MS_ANTES_DE_DORMIR = 140                        # cuánto espera Brooh antes de dormirse al quitar el mouse
MS_ENTRE_PARPADEOS = (3000, 6000)               # parpadea cada 3 a 6 segundos (al azar)
MS_POR_CUADRO_PARPADEO = 70
APERTURA_OJOS_AL_PARPADEAR = [1.0, 0.55, 0.12, 0.55]   # abierto -> medio -> cerrado -> medio
MS_AVISO = 1600                                 # cuánto se ve un aviso corto en la pantalla


# --- Archivos de Brooh ---
CARPETA_DATOS = Path.home() / ".brooh"
ARCHIVO_CONFIG = CARPETA_DATOS / "config.json"
ARCHIVO_CONFIG_VIEJO = Path.home() / ".broo" / "config.json"   # de cuando se llamaba Broo
ARCHIVO_REGISTRO = CARPETA_DATOS / "brooh.log"

# --- Formatos que Brooh puede convertir a PDF ---
FORMATOS = {
    "word":       {".doc", ".docx", ".odt", ".rtf", ".txt"},
    "powerpoint": {".ppt", ".pptx", ".odp"},
    "excel":      {".xls", ".xlsx", ".ods", ".csv"},
    "imagen":     {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"},
    "pdf":        {".pdf"},                     # solo sirve para UNIR varios PDF en uno
}
FORMATOS_ACEPTADOS = set().union(*FORMATOS.values())
SEGUNDOS_MAXIMOS = 120                          # por documento, antes de rendirse


# ------------------------------------------------------------------
#  INVENTARIO nuevas herrmamientas a implementar
#  "listo": True  -> se puede usar
#  sin "listo"    -> aparece bloqueado como "Próximamente"
# ------------------------------------------------------------------
INVENTARIO = [
    {"id": "pdf", "icono": "doc", "nombre": "Herramientas PDF", "listo": True,
    "descripcion": "Convierte, une, firma y más"},
    {"id": "enfoque", "icono": "reloj", "nombre": "Modo enfoque", "listo": True,
    "descripcion": "Concéntrate sin distracciones"},
    {"id": "recordatorios", "icono": "bell", "nombre": "Recordatorios",
    "descripcion": "Brooh te avisará a la hora que le digas"},
    {"id": "captura", "icono": "tijera", "nombre": "Captura inteligente", "listo": True,
    "descripcion": "Copia texto de tu pantalla"},
    {"id": "celular", "icono": "celular", "nombre": "Del celular", "listo": True,
    "descripcion": "Manda fotos de tu celular a tu compu"},
    {"id": "libreta", "icono": "libreta", "nombre": "Libreta", "listo": True,
    "descripcion": "Tus apuntes y tareas, en orden"},
    {"id": "correo", "icono": "sobre", "nombre": "Correo", "listo": True,
    "descripcion": "Solo lo importante de tu Gmail"},
    {"id": "ia", "icono": "chat", "nombre": "Brooh IA", "listo": True,
    "descripcion": "Pregúntale lo que sea"},
]
