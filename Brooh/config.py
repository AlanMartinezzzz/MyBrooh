"""Sección 3: cargar y guardar la configuración (~/.brooh/config.json).
(Parte de Brooh: antes vivía en main.py; ver docs/arquitectura.md.)"""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from sistema import *
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema


# ------------------------------------------------------------------
#  3. CONFIGURACIÓN (se guarda en C:\Users\<tú>\.brooh\config.json)
# ------------------------------------------------------------------
CONFIG_POR_DEFECTO = {
    "abrir_al_pasar": True,      # despertar al pasar el mouse (si no, con clic)
    "mover_libre": False,        # se puede arrastrar a cualquier lugar
    "posicion": None,            # dónde lo dejaste (si se mueve libre)
    "carpeta_pdf": None,         # dónde guardar los PDF (None = junto al original)
    "unir_pdf": False,           # unir varios archivos en un solo PDF
    "tema": "oscuro",            # "oscuro" o "claro"
    "musica": True,              # mostrar tu música (Spotify...) en Brooh dormido y despierto
    "estilo_musica": "ritmo",    # "ritmo" (islas: Brooh se mueve con la música) o "clasica" (alitas y panel)
    "hoy": True,                 # la isla Hoy (hora, fecha y clima) junto a Brooh dormido
    "ciudad_clima": None,        # None = la de tu zona horaria de Windows
    "rendimiento": True,         # la isla Rendimiento (CPU, GPU, RAM, red, disco)
    "modo_juego": False,         # barra de FPS al jugar (usa PresentMon; pide un permiso una vez)
    "fps_alto": "arriba",        # dónde sale la barra de FPS: "arriba" o "abajo"
    "fps_lado": "izquierda",     # y "izquierda", "centro" o "derecha"
    "islas_arriba": "siempre",   # si una ventana usa la parte de arriba (Chrome, Word...): "siempre", "discretas" o "escondidas"
    "enrollado": False,          # botón rápido ▴: Brooh enrollado, solo se asoman sus ojitos
    "islas_vista": "siempre",    # cuándo se ven tus islas: "siempre" o "al_acercar" (salen al llevar el mouse arriba)
    "islas_guardadas": False,    # botón rápido: islas guardadas en rayitas (aunque no haya ventanas arriba)
    "no_molestar": False,        # botón rápido 🌙: no despierta al pasar el mouse ni manda avisos
    "tablero": False,            # (quitado en 1.0 Beta 2) el tablero de racha/nivel al despertar
    "voz_a_mano": False,         # le dijiste «ya no me escuches»: el micrófono queda entre los botones rápidos
    "oye_avisado": False,        # ya te dijo que espera «Oye Brooh» y dónde se apaga (una sola vez)
    "habla": True,               # Brooh dice cositas con burbujitas (ánimo, recordatorios)
    "avisar_pc_lenta": True,     # si tu PC va lenta varios minutos, Brooh te avisa y ofrece revisarla
    "avisar_entregas": True,     # te recuerda las tareas de la Libreta un día antes y el mismo día
    "avisos": [],                # lo que pediste que te avise: [["2026-12-22T19:00:00", "sacar la ropa", se lo dijiste hablando], …]
    "entregas_avisadas": "",     # el último turno en que avisó: "2026-12-22" (mañana) o "2026-12-22 tarde"
    "sonidos": True,             # sonidito al tocar botones e interruptores
    "estilo": "original",        # original / estandar / relieve / analogico / abismo / ruinas (ver ESTILOS en temas.py)
    "tono": "claro",             # el estilo Relieve: claro u oscuro
    "volumen_sonidos": "medio",  # bajo / medio / alto
    "trato": "nombre",           # cómo te llama Brooh al saludarte: señor / señora / nombre
    "vista_islas": {},           # cuánto muestra cada isla: "poco", "normal" o "mucho"
    "islas_sueltas": [],         # las islas que se quedan a la vista aunque Brooh esté enrollado
    "ultima_app_musica": None,   # tu app de música (para la isla "Abrir Spotify" cuando la cierras)
    "luz_enfoque": "auto",       # luz del modo enfoque: "auto" (según la hora) o una franja fija
    "intensidad_enfoque": "media",   # "suave", "media" o "fuerte"
    "pantalla_foco": True,       # bordes de luz en la pantalla durante el enfoque
    "cerrar_distracciones": True,    # el escudo cierra TikTok, Shorts... (si no, solo avisa)
    "lado_enfoque": "izquierda", # la isla de enfoque: junto a la música o junto a Hoy
    "brooh_calido": True,        # de noche los ojos de Brooh se vuelven cálidos
    "mini_brooh": True,          # el mini Brooh que pasea por el borde de las ventanillas
    "mini_personaje": "brooh",   # quién pasea: uno de PERSONAJES_MINI (utilidades.py)
    "mini_tamano": "normal",     # "chico", "normal" o "grande" (TAMANOS_MINI)
    "tamanos_ventanas": {},      # el tamaño que le diste a cada ventana: {"VentanaAjustes": [ancho, alto]}
    "fijadas": {},               # cada ventana encima de todo (true) o normal (false): {"VentanaLibreta": false}
    "intro": True,               # Brooh saluda al abrir y se despide al salir
    "escala": "estandar",        # tamaño de Brooh: "pequeno", "estandar", "grande" o "ultra"
    "recorrido_visto": False,     # el recorrido de bienvenida (se repite desde el Manual)
    "pasos_elegidos": [],        # lo que quisiste dejar listo en la bienvenida: "ia", "correo", "agenda"
    "pasos_hechos": [],          # lo que ya usaste de «Primeros pasos» (claves de PASOS, en primeros_pasos.py)
    "lugar": "arriba",           # dónde vive Brooh: "arriba", "izquierda" o "derecha"
    "altura_lado": None,         # en un costado: el centro de Brooh (en el monitor); None = a media altura
    "pista_despertar": False,     # tras el recorrido: la flechita de «acerca el mouse aquí», hasta que lo despiertes
    "atajo_comandos": True,      # Ctrl + Shift + Espacio abre los comandos rápidos
    "avisar_actualizaciones": True,   # mirar de vez en cuando si hay una versión nueva (solo avisa, nunca instala)
    "ultima_revision": "",       # el día de la última vez que miró
    "politicas": None,           # la versión de las políticas que aceptaste (se pregunta una sola vez)
    "version_config": 5,         # sube cuando un cambio necesita arreglar configuraciones viejas (ver cargar_config)
}
TIPOS_SI_VACIO = {"posicion": list, "carpeta_pdf": str, "ciudad_clima": str, "ultima_app_musica": str, "politicas": str}
NOMBRES_VIEJOS_CONFIG = {"libre": "mover_libre", "pos": "posicion"}   # versiones anteriores de Brooh


def tipo_correcto(clave, valor):
    """¿El valor guardado es del tipo que Brooh espera? Si alguien editó el archivo a mano (o se dañó), Brooh no truena."""
    esperado = CONFIG_POR_DEFECTO[clave]
    if esperado is None:
        if valor is None:
            return True
        tipo = TIPOS_SI_VACIO.get(clave)
        return tipo is not None and isinstance(valor, tipo) and (tipo is not list or
                                                                   (len(valor) == 2 and all(type(n) in (int, float) for n in valor)))
    return type(valor) is type(esperado)                                   # True no cuela como número, ni 1 como interruptor


def cargar_config():
    config = dict(CONFIG_POR_DEFECTO)
    try:
        # Si aún no existe la config nueva, usamos la de cuando se llamaba Broo
        ruta = ARCHIVO_CONFIG if ARCHIVO_CONFIG.exists() else ARCHIVO_CONFIG_VIEJO
        guardada = json.loads(ruta.read_text(encoding="utf-8"))
        for viejo, nuevo in NOMBRES_VIEJOS_CONFIG.items():
            if viejo in guardada and nuevo not in guardada:
                guardada[nuevo] = guardada.pop(viejo)
        config.update({k: v for k, v in guardada.items() if k in CONFIG_POR_DEFECTO and tipo_correcto(k, v)})
        if guardada.get("version_config", 1) < 2:
            # v2 (2026-12-01): llegan las islas. Las configuraciones viejas guardaron "clasica" sin que nadie
            # la escogiera (se guarda todo junto), así que una sola vez pasamos a "ritmo".
            config["estilo_musica"] = "ritmo"
            config["version_config"] = 2
        if guardada.get("version_config", 1) < 3:
            # v3 (2026-12-01): las islas siempre se ven; guardarlas con ventanas arriba es una opción que tú eliges
            config["islas_arriba"] = "siempre"
            config["version_config"] = 3
        if guardada.get("version_config", 1) < 4:
            # v4 (1.0 Beta 2): el tablero se quitó (se veía confuso al despertar)
            config["tablero"] = False
            config["version_config"] = 4
        if guardada.get("version_config", 1) < 5:
            # v5 (Beta v3): se quitaron Formal y Pastel. Formal pasa a Relieve (Negro → Relieve oscuro) y Pastel a Estándar
            if guardada.get("estilo") == "formal":
                config["estilo"] = "relieve"
                config["tono"] = "oscuro" if guardada.get("formal_tono") == "negro" else "claro"
            elif guardada.get("estilo") == "pastel":
                config["estilo"] = "estandar"
            config["version_config"] = 5
    except FileNotFoundError:
        pass                                     # primera vez: usamos los valores por defecto
    except Exception:
        registro.exception("No pude leer la configuración; uso la de por defecto")
    return config


def leer_texto(ruta):
    """El texto de un archivo. Si no está en UTF-8, es del formato viejo de Windows (así guarda Excel los .csv)."""
    try:
        return ruta.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        with open(ruta, "rb") as archivo:
            utf16 = archivo.read(2) in (b"\xff\xfe", b"\xfe\xff")        # «Texto Unicode» de Excel
        return ruta.read_text(encoding="utf-16" if utf16 else "cp1252", errors="replace")


def leer_json(ruta, defecto):
    """Lo que guarda ese archivo. Si no existe, está dañado o trae otra cosa (una lista donde va un diccionario), defecto."""
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        if defecto is None or isinstance(datos, type(defecto)):
            return datos
        registro.error("Lo que guarda %s no sirve: empieza de nuevo", ruta.name)
    except FileNotFoundError:
        pass
    except Exception:
        registro.exception("No pude leer %s", ruta.name)
    return defecto


def escribir_json(ruta, datos):
    """Así se guarda todo lo de Brooh: primero en otro archivo. Si se va la luz, el bueno sigue entero."""
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = ruta.with_suffix(".tmp")
        with open(temporal, "w", encoding="utf-8") as archivo:
            archivo.write(json.dumps(datos, indent=2, ensure_ascii=False))    # de una vez: json.dump escribe en pedacitos y tarda el cuádruple
            archivo.flush()
            os.fsync(archivo.fileno())                    # que ya esté en el disco antes de cambiarlo por el bueno
        temporal.replace(ruta)
        return True
    except Exception:
        registro.exception("No pude guardar %s", ruta.name)
        return False


def guardar_config(config):
    escribir_json(ARCHIVO_CONFIG, {k: v for k, v in config.items() if k in CONFIG_POR_DEFECTO})


# ------------------------------------------------------------------


def tamano_guardado(config, ventana):
    """El tamaño que le diste a esa ventana (QSize), o None."""
    tamano = (config.get("tamanos_ventanas") or {}).get(ventana)
    return QSize(*tamano) if isinstance(tamano, list) and [type(n) for n in tamano] == [int, int] else None


def guardar_tamano(config, ventana, tamano):
    if tamano_guardado(config, ventana) != tamano:
        config["tamanos_ventanas"] = {**(config.get("tamanos_ventanas") or {}), ventana: [tamano.width(), tamano.height()]}
        guardar_config(config)
