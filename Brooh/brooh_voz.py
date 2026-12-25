"""Brooh IA — la voz (hablar y escuchar). Todo pasa en tu computadora: ni tu voz ni lo que dice Brooh sale de aquí.

Partes:
   1. Archivos      ~/.brooh/voz/ (la voz natural y el oído se descargan solo si tú quieres)
   2. Hablar        voz natural (Supertonic) o la voz del sistema
   3. Escuchar      el micrófono (Qt) y Whisper, que convierte tu voz en texto
   4. Descargas     con barra de avance; si se corta, no queda nada a medias
"""
import array
import hashlib
import functools
import importlib.util
import json
import logging
import math
import os
import re
import shutil
import sys
import tarfile
import threading
import time
import urllib.error
import urllib.request
from collections import deque
from difflib import SequenceMatcher
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QThread, Signal, QTimer, QLocale

registro = logging.getLogger("brooh")
ES_WINDOWS, ES_MAC = sys.platform == "win32", sys.platform == "darwin"


# ======================================================================
#  1. ARCHIVOS
# ======================================================================
CARPETA_VOZ = Path.home() / ".brooh" / "voz"
CARPETA_NATURAL = CARPETA_VOZ / "supertonic-3"
OIDOS = {"oido": CARPETA_VOZ / "whisper-base", "oido_preciso": CARPETA_VOZ / "parakeet-v3"}

MODELO_QUIEN = CARPETA_VOZ / "quien-habla" / "wespeaker-resnet34.onnx"      # distingue una voz de otra
MI_VOZ = CARPETA_VOZ / "mi_voz.dat"                                         # cómo suena la tuya: números cifrados, nunca el audio (uno por micrófono)
QUIEN_URL = ("https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/"
             "wespeaker_en_voxceleb_resnet34_LM.onnx")                       # WeSpeaker, CC BY 4.0

# Supertonic 3: voz neuronal con diez personas (el modelo es OpenRAIL-M; el motor que lo mueve, sherpa-onnx, Apache 2.0).
VOZ_NATURAL = ("https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/"
               "sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2")
VOZ_ARCHIVOS = ["duration_predictor.int8.onnx", "text_encoder.int8.onnx", "vector_estimator.int8.onnx", "vocoder.int8.onnx",
                "tts.json", "unicode_indexer.bin", "voice.bin", "LICENSE"]
VOCES = {   # nombre y número de cada persona dentro del modelo; Alma y Leo van primero porque son las recomendadas
    "alma": ("Alma", 4), "leo": ("Leo", 5), "luna": ("Luna", 0), "sol": ("Sol", 1), "vera": ("Vera", 2), "nora": ("Nora", 3),
    "max": ("Max", 6), "teo": ("Teo", 7), "bruno": ("Bruno", 8), "hugo": ("Hugo", 9)}
# El oído de siempre: Whisper «base» convertido para faster-whisper (MIT). Es el que espera «Oye Brooh».
WHISPER_ARCHIVOS = ["config.json", "model.bin", "tokenizer.json", "vocabulary.txt"]
WHISPER_URL = "https://huggingface.co/Systran/faster-whisper-base/resolve/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66/"
# El oído preciso: Parakeet TDT 0.6B v3, de NVIDIA (CC BY 4.0). Con eco y ruido falla casi la mitad que Whisper «small» y tarda menos de la mitad.
PARAKEET_URL = ("https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
                "sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8.tar.bz2")
PARAKEET_ARCHIVOS = ["encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt"]
# Huellas SHA-256 de los archivos grandes: si lo descargado no coincide, Brooh lo tira y no lo usa.
HUELLAS = {
    "supertonic-3.tar.bz2": "82fa96f91c4ef8abaae3a14a3f4153facf88bed821d1f7331cec2700f432c427",     # si cambias VOZ_NATURAL, cambia esta
    "whisper-base/model.bin": "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9",
    "parakeet-v3.tar.bz2": "a2bc508667e1016024d4a335627c1f3d866a0b9e70a2279fed299b18e756e3d1",      # si cambias PARAKEET_URL, cambia esta
    "quien-habla/wespeaker-resnet34.onnx": "ce2c5db3fb2c438f1d58de35577c951bc27ea0d41ef74968de4a480a1a59e39b",
}
COMPRIMIDOS = {   # lo que llega en un .tar.bz2: de dónde, a qué carpeta, qué archivos y cuánto puede pesar cuando mucho
    "voz": (VOZ_NATURAL, CARPETA_NATURAL, VOZ_ARCHIVOS, 400 * 1048576),
    "oido_preciso": (PARAKEET_URL, OIDOS["oido_preciso"], PARAKEET_ARCHIVOS, 800 * 1048576)}

DESCARGAS = {   # qué se descarga, cuánto pesa (aprox.) y para qué
    "voz": {"nombre": "Voz natural", "peso": "≈ 123 MB", "para": "Suena como una persona. Tiene diez voces para elegir."},
    "oido": {"nombre": "Oído Whisper", "peso": "≈ 145 MB", "para": "Brooh entiende lo que le dices al micrófono."},
    "oido_preciso": {"nombre": "Oído preciso", "peso": "≈ 466 MB", "para": "Entiende mejor, también de lejos, y más rápido. Recomendado con 8 GB de memoria o más."},
    "mi_voz": {"nombre": "Reconocer tu voz", "peso": "≈ 27 MB", "para": "Distingue tu voz de la televisión y de otras personas."},
}


from brooh_acciones import apps_instaladas, corregir_oido, despedida, entender, normalizar, pista_oido
from seguridad import borrar_clave_segura, coincide_sha256, guardar_clave_segura, leer_clave_segura
from traduccion import PALABRAS_ESPANOL, PALABRAS_INGLES


@functools.cache                                          # no cambia mientras Brooh está abierto, y buscarla en cada fila trababa el chat
def voz_natural_disponible():
    """¿Esta versión de Brooh trae el motor de la voz? (va dentro del instalador)"""
    return importlib.util.find_spec("sherpa_onnx") is not None


def voz_natural_lista():
    return voz_natural_disponible() and all((CARPETA_NATURAL / a).exists() for a in VOZ_ARCHIVOS)


@functools.cache
def oido_disponible():
    """¿Esta versión de Brooh trae la librería de Whisper? (va dentro del instalador)"""
    return importlib.util.find_spec("faster_whisper") is not None


def oido_completo(que):
    if que == "oido_preciso":
        return voz_natural_disponible() and all((OIDOS[que] / a).exists() for a in PARAKEET_ARCHIVOS)
    return oido_disponible() and all((OIDOS[que] / a).exists() for a in WHISPER_ARCHIVOS)


def carpeta_oido():
    """El oído que se usa: el preciso si lo descargaste; si no, el normal; None si no hay ninguno."""
    return next((OIDOS[que] for que in ("oido_preciso", "oido") if oido_completo(que)), None)


def oido_listo():
    return carpeta_oido() is not None


def megas(que):
    """Cuánto pesa la descarga, en MB."""
    return int(DESCARGAS[que]["peso"].split()[1])


def piezas(ram_gb):
    """Todo lo de la voz que le va bien a esta PC, en el orden en que se necesita: primero lo que oye «Oye Brooh»."""
    # Windows reporta un poco menos de lo que dice la caja
    return [que for que, hay in (("oido", oido_disponible()), ("voz", voz_natural_disponible()),
                                 ("oido_preciso", voz_natural_disponible() and ram_gb + 0.9 >= 8), ("mi_voz", voz_natural_disponible())) if hay]


def descarga_lista(que):
    return (voz_natural_lista() if que == "voz" else voz_natural_disponible() and MODELO_QUIEN.exists() if que == "mi_voz" else
            oido_completo(que))


# ---------- ¿quién habla? ----------
_QUIEN = {}                              # el modelo y tu voz, ya cargados
FRASES_MI_VOZ = ("Oye Brooh, abre YouTube y pon música", "Oye Brooh, quiero mandar una foto a la computadora",
                 "Hoy tengo mucha tarea, ayúdame a terminarla")
# Medido con diez voces, con ruido y con música: la misma persona da de 0.5 a 0.8; otra, casi siempre menos de 0.4.
# Una frase de una o dos palabras trae menos de tu voz, así que se le pide menos.
# «Oye Brooh» es muy corto: de lejos y con ruido, tu propia voz da de 0.01 a 0.39, y otra persona llega a 0.41. Por eso, si duda, no
# te rechaza: lo decide con lo que digas después (con una frase te reconoce 9 de cada 10 veces). Desde PARECIDO_QUIZAS se abre mientras lo
# averigua; con menos, espera callado. Medido: tus llamadas pasan casi siempre de 0.24, y las de otras voces, 7 de cada 100 pasan de 0.15.
# Es comodidad, no un candado.
PARECIDO_VOZ, PARECIDO_VOZ_CORTA, SEGUNDOS_VOZ_CORTA = 0.42, 0.33, 1.6
PARECIDO_LLAMADA, PARECIDO_QUIZAS = 0.28, 0.15
SISEO = 0.002
# Tu voz cambia con el cuarto, la distancia y el ruido. Por eso la aprende de cerca y como sonaría de lejos, y además recuerda tus últimas frases
# seguras. Medido con 15 voces: de lejos y con ruido te reconoce 9 de cada 10 veces, en vez de 4. Solo guarda las que se parecen mucho a la que
# le enseñaste, para que otra persona no se vaya colando poco a poco.
PARECIDO_SEGURO, PESO_HOY, CUANTAS_HOY = 0.50, 0.5, 6
# Los audífonos inalámbricos mandan la voz como un teléfono, y ahí todas se parecen más. Medido con ocho voces: con 0.05 más se le
# cuelan los mismos que con el de la laptop, y a ti te reconoce igual.
PARECIDO_TELEFONO = 0.05
_MICRO = {"nombre": "", "telefono": False}   # el micrófono que tiene abierto


def huella_de_voz(datos):
    """Cómo suena quien habla en este audio de 16 kHz: 256 números. Tarda una décima de segundo."""
    import numpy
    import sherpa_onnx
    # Muchas laptops borran el ruido y dejan los silencios en cero exacto. Eso confunde al modelo: la misma persona baja de 0.70 a 0.17.
    # Un siseo que nadie oiría lo arregla. Siempre es el mismo: el mismo audio da los mismos números
    datos = (datos + numpy.random.default_rng(0).normal(size=len(datos)) * SISEO * numpy.abs(datos).max(initial=0)).astype(numpy.float32)
    with _CANDADO_QUIEN:
        if "modelo" not in _QUIEN:
            _QUIEN["modelo"] = sherpa_onnx.SpeakerEmbeddingExtractor(
                sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(MODELO_QUIEN), num_threads=2))
        pieza = _QUIEN["modelo"].create_stream()
        pieza.accept_waveform(16000, datos)
        pieza.input_finished()
        huella = numpy.array(_QUIEN["modelo"].compute(pieza), dtype=numpy.float32)
    return huella / max(float(numpy.linalg.norm(huella)), 1e-6)


def _archivo_mi_voz(micro):
    """Cada micrófono cambia cómo suenas: tu voz se guarda una vez por cada uno."""
    return MI_VOZ.with_stem(f"mi_voz_{hashlib.sha256(micro.encode()).hexdigest()[:12]}") if micro else MI_VOZ


def _candado_mi_voz(archivo):
    return "Brooh " + archivo.stem.replace("_", " ")         # el Llavero de Mac guarda cada una aparte


def conoce_tu_voz_con(micro):
    return _archivo_mi_voz(micro).exists()


def _pide_mas():
    return PARECIDO_TELEFONO if _MICRO["telefono"] and conoce_tu_voz_con(_MICRO["nombre"]) else 0.0


def _de_lejos(datos, semilla):
    """Cómo sonaría esta frase del otro lado del cuarto: rebota en las paredes, pierde agudos y se mezcla con un ventilador."""
    import numpy
    azar = numpy.random.default_rng(semilla)
    rebotes = azar.normal(size=6400) * numpy.exp(-6.9 * numpy.arange(6400) / 6400)                  # 0.4 segundos de eco
    eco = numpy.convolve(datos, rebotes / numpy.sqrt((rebotes ** 2).sum()))[:len(datos)]
    lejos = numpy.convolve(0.4 * datos + 0.6 * eco, numpy.ones(3) / 3, "same")
    ruido = numpy.convolve(azar.normal(size=len(datos)), numpy.ones(6) / 6, "same")
    lejos += ruido * numpy.sqrt((lejos ** 2).mean() / (ruido ** 2).mean()) / 4                      # tu voz, cuatro veces más fuerte
    return (lejos * numpy.abs(datos).max() / max(numpy.abs(lejos).max(), 1e-9)).astype(numpy.float32)


def guardar_mi_voz(grabaciones, micro=""):
    """Aprende tu voz de tus frases. Guarda solo sus números, cifrados con tu cuenta de la computadora."""
    import numpy
    frases = [preparar_audio(_muestras(g)) for g in grabaciones]
    if not _MICRO["telefono"]:                           # unos audífonos siempre están a la misma distancia
        frases += [preparar_audio(_de_lejos(frase, i)) for i, frase in enumerate(frases)]
    suma = sum(huella_de_voz(frase) for frase in frases)
    huella = suma / max(float(numpy.linalg.norm(suma)), 1e-6)
    archivo = _archivo_mi_voz(micro)
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text(guardar_clave_segura(json.dumps([round(float(x), 4) for x in huella]), _candado_mi_voz(archivo)), encoding="utf-8")
    _QUIEN.pop("mia", None)                              # se vuelve a leer, junto con la de tus otros micrófonos
    _QUIEN.pop("llamada", None)
    _QUIEN.pop("hoy", None)


def mi_voz():
    """Los números de tu voz con el micrófono abierto; si no la conoce con ese, un renglón por cada otro. None si no la has enseñado (o falta su descarga)."""
    archivos = list(MI_VOZ.parent.glob("mi_voz*.dat"))
    if not archivos or not descarga_lista("mi_voz"):
        return None
    mia = _QUIEN.get("mia")                              # en una variable: otro hilo puede olvidarla mientras tanto
    if mia is None:
        import numpy
        voces = {}
        for archivo in archivos:
            try:
                voces[archivo] = numpy.array([json.loads(leer_clave_segura(archivo.read_text(encoding="utf-8"), _candado_mi_voz(archivo)))], dtype=numpy.float32)
            except Exception:
                registro.exception("Voz: no pude leer cómo suena tu voz")
        if not voces:
            return None
        mia = _QUIEN["mia"] = voces | {"todas": numpy.concatenate(list(voces.values()))}
    return mia.get(_archivo_mi_voz(_MICRO["nombre"]), mia["todas"])


def olvidar_mi_voz():
    _QUIEN.pop("mia", None)
    _QUIEN.pop("llamada", None)
    _QUIEN.pop("hoy", None)
    for archivo in list(MI_VOZ.parent.glob("mi_voz*.dat")):
        archivo.unlink(missing_ok=True)
        borrar_clave_segura(_candado_mi_voz(archivo))


def es_tu_voz(datos):
    """¿Este audio (ya con preparar_audio) es tuyo? Si no has enseñado tu voz, vale la de cualquiera."""
    mia = mi_voz()
    if mia is None:
        return True
    import numpy
    huella, llamada, micro = huella_de_voz(datos), _QUIEN.get("llamada"), _MICRO["nombre"]
    # shortcut: tus últimas frases se olvidan al cerrar Brooh; guardarlas cifradas si al abrirlo sigue sin reconocerte
    hoy = _QUIEN.get("hoy", [])
    tuya = mia + PESO_HOY * sum([h for con, h in hoy if con == micro] + ([] if llamada is None else [llamada]))
    parecido = float((tuya @ huella / numpy.linalg.norm(tuya, axis=1)).max())
    es = parecido >= (PARECIDO_VOZ_CORTA if len(datos) < SEGUNDOS_VOZ_CORTA * 16000 else PARECIDO_VOZ) + _pide_mas()
    if float((mia @ huella).max()) >= PARECIDO_SEGURO + _pide_mas():
        _QUIEN["hoy"] = (hoy + [(micro, huella)])[-CUANTAS_HOY:]
    registro.info("Voz: %s, parecido %.2f", "eres tú" if es else "habló otra persona", parecido)
    return es


def aprender_su_voz(sonido, frecuencia, cual):
    """Aprende cómo suena él mismo, para no confundirse contigo. cual: qué voz es (al cambiarla, aprende la nueva)."""
    try:
        if _QUIEN.get("suya_de") != cual and len(sonido) > 3 * frecuencia and descarga_lista("mi_voz"):
            import numpy
            datos = _muestras(sonido)
            cuantas = len(datos) * 16000 // frecuencia
            _QUIEN["suya"] = huella_de_voz(numpy.interp(numpy.arange(cuantas) * frecuencia / 16000, numpy.arange(len(datos)), datos).astype(numpy.float32))
            _QUIEN["suya_de"] = cual
    except Exception:
        registro.exception("Voz: no pude aprender cómo sueno")


def olvidar_su_voz(salvo):
    """Va a sonar otra voz: la que recuerda ya no sirve para comparar."""
    if _QUIEN.get("suya_de") != salvo:
        _QUIEN.pop("suya", None)
        _QUIEN.pop("suya_de", None)


def te_interrumpe(datos):
    """Mientras él habla: ¿eres tú, o es su propia voz que sale de las bocinas? True, «quizá», False, o None si no queda claro.
    Medido con eco y ruido: comparar a quién se parece más no lo calla nunca por su eco; solo con tu parecido fallaba el 15 %."""
    mia, suya, huella = mi_voz(), _QUIEN.get("suya"), huella_de_voz(preparar_audio(_muestras(datos)))
    tuyo, de_el = (None if otra is None else float((otra @ huella).max()) for otra in (mia, suya))
    if de_el is not None and de_el >= 0.3 and (tuyo is None or de_el - tuyo > 0.1):
        return False
    if tuyo is None:
        return True if de_el is not None and de_el < 0.2 else None
    if tuyo >= PARECIDO_VOZ or de_el is not None and tuyo > de_el and tuyo >= PARECIDO_VOZ_CORTA:
        return True
    return "quizá" if de_el is not None and tuyo > de_el and tuyo >= 0.2 else None


def es_tu_llamada(datos):
    """¿Seguro que lo llamaste tú? Si no, falta comprobarlo con lo que digas después: None si puede que sí, False si no parece."""
    mia = mi_voz()
    if mia is None:
        return True
    huella = huella_de_voz(datos)
    parecido = float((mia @ huella).max())
    es = parecido >= PARECIDO_LLAMADA + _pide_mas()
    registro.info("Voz: «Oye Brooh», parecido %.2f%s", parecido, "" if es else ": lo compruebo con lo que diga")
    if es:
        _QUIEN["llamada"] = huella
    else:
        _QUIEN.pop("llamada", None)              # en el mismo cuarto otra persona se parece mucho a esa llamada: aquí solo cuentas tú
    return es or (None if parecido >= PARECIDO_QUIZAS + _pide_mas() else False)


def solo_lo_tuyo(audio, juntos):
    """Le quita a la frase lo que salía por las bocinas. juntos: (lo que oyó, lo que sonaba), con unos segundos de antes y el mismo final.
    Devuelve la frase igual de larga, o b"" si al quitarlo no queda nadie hablando."""
    if juntos is None:
        return audio
    import numpy
    from sin_video import SUENA, quitar_lo_que_suena
    fuerza = lambda datos: float(numpy.sqrt((datos ** 2).mean())) if len(datos) else 0.0
    oyo, sono = map(_muestras, juntos)
    cuantas = len(audio) // 2
    if len(oyo) < cuantas or fuerza(sono[-cuantas:]) < SUENA:
        return audio
    queda = quitar_lo_que_suena(oyo, sono)[-cuantas:]
    registro.debug("Voz: sonaba algo en las bocinas; al quitarlo queda el %d %%", 100 * fuerza(queda) / max(fuerza(oyo[-cuantas:]), 1e-9))
    if fuerza(queda) < NADIE_HABLO * fuerza(oyo[-cuantas:]):
        return b""
    return (queda.clip(-1, 1) * 32767).astype(numpy.int16).tobytes()


def _muestras(audio):
    import numpy
    return numpy.frombuffer(audio, dtype=numpy.int16).astype(numpy.float32) / 32768.0


def limpiar_para_voz(texto, tope=700):
    """Lo que se lee en voz alta: sin código, sin enlaces ni símbolos de Markdown, y no demasiado largo."""
    texto = re.sub(r"```.*?```", " Te dejé el código en la pantalla. ", texto, flags=re.S)
    texto = re.sub(r"`([^`]*)`", r"\1", texto)
    texto = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", texto)
    texto = re.sub(r"https?://\S+", "el enlace", texto)
    texto = re.sub(r"^\s*[#>*\-+]+\s*", "", texto, flags=re.M)
    texto = re.sub(r"[*_#|]+", "", texto)
    texto = re.sub(r"^\s*\d+\.\s*", "", texto, flags=re.M)
    texto = re.sub(r"[^\w\s.,;:¿?¡!…%°$€'\"()«»/+=&@-]", " ", texto)             # los emojis y las flechas no se leen
    texto = re.sub(r"\bBrooh\b", "Bro", texto, flags=re.I)                      # así se pronuncia
    texto = re.sub(r"(?<=[\w)»\"])[ \t]*\n+", ". ", texto.strip())               # cada renglón de una lista lleva su pausa
    texto = " ".join(texto.split())
    if len(texto) > tope:
        corte = texto.rfind(". ", 0, tope)
        texto = texto[:corte + 1 if corte > 200 else tope] + " El resto está en la pantalla."
    return texto


FIN_DE_FRASE = re.compile(r"(?<!\b\w)[.!?…:](?=\s)|\n")          # el punto de «3 p. m.» o de «1.» no termina la frase
PAUSA = re.compile(r"[,;](?=\s)")


def frases_listas(texto, desde=0, minimo=40, primera=False):
    """Para hablar mientras el cerebro escribe: las frases completas que llegaron desde «desde».
    No corta dentro de un bloque de código ni de una orden [[…]] que aún no se cierran.
    Si la frase es larga, le basta llegar a una coma. primera: con menos texto, para empezar a hablar cuanto antes.
    Devuelve (las frases, hasta dónde se leyó); ("", desde) si todavía no hay suficiente."""
    if texto.count("```") % 2:
        texto = texto[:texto.rfind("```")]
    if texto.rfind("[[") > texto.rfind("]]"):
        texto = texto[:texto.rfind("[[")]
    finales = [m.end() for m in FIN_DE_FRASE.finditer(texto, desde)]
    if primera:
        minimo = 25
    if not finales and len(texto) - desde > (60 if primera else 110):
        finales = [m.end() for m in PAUSA.finditer(texto, desde + max(25, minimo))][:1 if primera else None]
    if primera and not finales and len(texto) - desde > 60:       # una frase larga sin comas: empieza donde tomaría aire (ver partir_frases)
        finales = [m.end() for m in RESPIRO.finditer(texto, desde + 18, desde + 60)]
    if not finales or finales[-1] - desde < minimo:
        return "", desde
    return texto[desde:finales[-1]], finales[-1]


RESPIRO = re.compile(r", |; |: | (?=(?:porque|donde|cuando|aunque|mientras|para|como|pero|por|con|que|y) )")


def partir_frases(texto, corta=25, larga=100, primera=False):
    """El texto en pedacitos que se dicen de una vez: entre más chico el primero, antes se empieza a oír.
    primera: con esto empieza a hablar, así que lo corta donde una persona tomaría aire."""
    frases = []
    for frase in re.split(r"(?<!\b\w[.!?…:])(?<=[.!?…:])\s+", texto):
        if primera and len(frases) == 1 and len(frases[0]) < corta:      # «¡Claro!» solo se acaba antes de tener lista la que sigue: un silencio
            frase = f"{frases.pop()} {frase}"
        if primera and not frases and len(frase) > 55 and (aire := [m.end() for m in RESPIRO.finditer(frase, 14, 70)]):
            frases, frase = [frase[:aire[-1]].strip()], frase[aire[-1]:]
        while len(frase) > larga:
            corte = max(frase.rfind(", ", 40, larga), frase.rfind("; ", 40, larga)) + 1 or frase.rfind(" ", 40, larga) + 1 or larga
            frases.append(frase[:corte].strip())
            frase = frase[corte:].strip()
        if frases and len(frases[-1]) < corta and len(frases) > 1:      # la primera se queda corta a propósito
            frases[-1] += " " + frase
        else:
            frases.append(frase)
    return [f for f in frases if re.search(r"\w", f)]


# ---------- escribir los números como se dicen (la voz natural no sabe leerlos) ----------
UNIDADES = ("cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete "
            "dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete "
            "veintiocho veintinueve").split()
DECENAS = "treinta cuarenta cincuenta sesenta setenta ochenta noventa".split()
CIENTOS = "ciento doscientos trescientos cuatrocientos quinientos seiscientos setecientos ochocientos novecientos".split()
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
MASCULINAS = {"días", "gigas", "megas", "teras", "programas", "problemas", "sistemas", "temas", "idiomas"}
SE_DICE = [(re.compile(patron), dicho) for patron, dicho in (
    (r"\bEE\.\s?UU\.", "Estados Unidos"), (r"\bCtrl\b", "Control"), (r"\bkm/h\b", "kilómetros por hora"),
    (r"(?<=\d)\s?°\s?C\b|(?<=\d)\s?°", " grados"), (r"(?<=\d)\s?%", " por ciento"), (r"(?<=\d)\s?TB\b", " teras"),
    (r"(?<=\d)\s?GB\b", " gigas"), (r"(?<=\d)\s?MB\b", " megas"), (r"(?<=\d)\s?km\b", " kilómetros"),
    (r"(?<=\d)\s?kg\b", " kilos"), (r"(?<=\d)\s?cm\b", " centímetros"), (r"\$\s?(?=\d)", ""), (r"\s&\s", " y "),
    (r"\s?\+\s?", " más "), (r"\s?=\s?", " igual a "), (r"(?<=\d)\s?[xX×]\s?(?=\d)", " por "))]


def en_palabras(n):
    """1250 → «mil doscientos cincuenta»."""
    if n < 30:
        return UNIDADES[n]
    if n < 100:
        return DECENAS[n // 10 - 3] + (f" y {UNIDADES[n % 10]}" if n % 10 else "")
    if n < 1000:
        return "cien" if n == 100 else CIENTOS[n // 100 - 1] + (" " + en_palabras(n % 100) if n % 100 else "")
    grande, nombre = (1000, "mil") if n < 1_000_000 else (1_000_000, "millones")
    veces = re.sub(r"uno$", "un", en_palabras(n // grande)).replace("veintiun", "veintiún")
    inicio = ("mil" if grande == 1000 else "un millón") if n // grande == 1 else f"{veces} {nombre}"
    return inicio + (" " + en_palabras(n % grande) if n % grande else "")


def _decir_hora(m):
    hora, minutos, mitad = int(m[1]), int(m[2]), (m[3] or "").lower()
    dicho = ("una" if hora == 1 else en_palabras(hora)) + (
        " en punto" if not minutos else f" {'cero ' if minutos < 10 else ''}{en_palabras(minutos)}")
    return dicho + (" de la mañana" if mitad == "a" else "" if not mitad else
                    " de la tarde" if hora == 12 or hora < 7 else " de la noche")


def _decir_numero(m):
    entero, decimal = m[1].replace(",", ""), m[2]
    if len(entero) > 9 or len(entero) > 1 and entero[0] == "0":         # un teléfono o un código: cifra por cifra
        return " ".join(UNIDADES[int(cifra)] for cifra in entero + (decimal or ""))
    dicho = en_palabras(int(entero))
    if decimal:
        return f"{dicho} punto {'cero ' * (len(decimal) - len(decimal.lstrip('0')))}{en_palabras(int(decimal[:6]))}"
    if m[3] and m[3] != "punto" and dicho.endswith("uno"):              # 1 hora → una hora, 21 días → veintiún días
        dicho = dicho[:-1] + "a" if m[3].endswith(("a", "as")) and m[3] not in MASCULINAS else \
            dicho[:-9] + "veintiún" if dicho.endswith("veintiuno") else dicho[:-1]
    return dicho


def como_se_dice(texto):
    texto = re.sub(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b",
                   lambda m: f"{m[1]} de {MESES[int(m[2]) - 1]} de {m[3]}" if 1 <= int(m[2]) <= 12 else m[0], texto)
    texto = re.sub(r"\b([01]?\d|2[0-3]):([0-5]\d)\b(?:\s*([aApP])\.?\s?[mM]\b\.?)?", _decir_hora, texto)
    for patron, dicho in SE_DICE:
        texto = patron.sub(dicho, texto)
    texto = re.sub(r"(?<![\d.,])1 (gigas|megas|teras|grados|kilos|kilómetros|centímetros)\b", lambda m: "un " + m[1][:-1], texto)
    texto = re.sub(r"\b\d+(?:\.\d+){2,}", lambda m: m[0].replace(".", " punto "), texto)                 # versión 1.0.4
    texto = re.sub(r"(?<=\d)\s?[-–]\s?(?=\d)", " a ", texto)             # de 3-5 días, ganó 3-1
    return re.sub(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(?!\d)(?=(?:\s+([a-záéíóúñ]+))?)", _decir_numero, texto)


# ======================================================================
#  2. HABLAR
# ======================================================================
_MOTOR_VOZ = {}
FRECUENCIA_VOZ = 44100                   # la del modelo
_CANDADO_VOZ = threading.Lock()          # una frase a la vez: el motor no se comparte entre hilos


def motor_voz():
    """Carga la voz la primera vez (segundo y medio, 280 MB). Se suelta sola cuando Brooh lleva un rato callado."""
    if "motor" not in _MOTOR_VOZ:
        import numpy  # noqa: F401  (se carga aquí, con calma, y no al preparar la primera frase)
        import sherpa_onnx
        r = {a: str(CARPETA_NATURAL / a) for a in VOZ_ARCHIVOS}
        ajustes = sherpa_onnx.OfflineTtsConfig()
        ajustes.model.supertonic = sherpa_onnx.OfflineTtsSupertonicModelConfig(*(r[a] for a in VOZ_ARCHIVOS[:7]))
        ajustes.model.num_threads = 2            # con más no va más rápido, y le deja PC al cerebro
        _MOTOR_VOZ["motor"] = sherpa_onnx.OfflineTts(ajustes)
    return _MOTOR_VOZ["motor"]


def es_ingles(texto):
    palabras = re.findall(r"[a-záéíóúñü]+", texto.lower())
    return sum(p in PALABRAS_INGLES for p in palabras) > sum(p in PALABRAS_ESPANOL for p in palabras)


def preparar_sonido(muestras, frecuencia, cada_ms=40):
    """Deja la voz lista para sonar: sin los silencios largos de los lados, a buen volumen y con una pausa corta al final.
    Devuelve (audio de 16 bits, qué tan fuerte suena cada pedacito de 0 a 1, para mover los ojos)."""
    import numpy
    voz = numpy.asarray(muestras, dtype=numpy.float32)
    suena = numpy.flatnonzero(numpy.abs(voz) > 0.01)
    if not len(suena):
        return None
    voz = voz[max(0, suena[0] - frecuencia // 25):suena[-1] + frecuencia // 12]
    voz = numpy.clip(voz * min(2.4, 0.85 / numpy.abs(voz).max()), -1, 1)
    voz = numpy.concatenate([voz, numpy.zeros(int(frecuencia * 0.18), numpy.float32)])
    paso = frecuencia * cada_ms // 1000
    fuerza = numpy.sqrt((voz[:len(voz) // paso * paso].reshape(-1, paso) ** 2).mean(axis=1))
    return (voz * 32767).astype("<i2").tobytes(), (fuerza / max(fuerza.max(), 1e-6)).tolist()


PASO_TONOS = 0.025


def tonos_de(muestras, frecuencia):
    """Qué tan fuerte suena cada grupo de tonos, de grave a agudo, cada 0.025 s. Dos voces a la vez casi nunca coinciden en todos."""
    import numpy
    largo, paso = frecuencia // 25, int(frecuencia * PASO_TONOS)
    x = numpy.asarray(muestras, dtype=numpy.float32)
    x = numpy.pad(x, (0, max(0, largo - len(x))))
    trozos = numpy.lib.stride_tricks.sliding_window_view(x, largo)[::paso] * numpy.hanning(largo)
    cuales = numpy.digitize(numpy.fft.rfftfreq(largo, 1 / frecuencia), numpy.geomspace(150, 6000, 15))
    fuerza = numpy.abs(numpy.fft.rfft(trozos, axis=1)) ** 2 / (largo * largo * 0.375)
    return numpy.sqrt(numpy.stack([fuerza[:, cuales == i].sum(axis=1) for i in range(1, 15)], axis=1))


class HiloHabla(QThread):
    """Convierte una frase en sonido. Sin texto, solo carga la voz para que la primera frase salga rápido."""
    listo = Signal(object, object)       # este hilo y lo que devuelve preparar_sonido, o None si falló

    def __init__(self, texto="", voz="leo", velocidad=1.0, pasos=8):
        super().__init__()
        self.texto, self.voz, self.velocidad, self.pasos = texto, voz, velocidad, pasos
        self.cancelado = False         # ya te callaste esta frase: si aún no empieza, ni la prepara
        self.tonos = ()                # cómo suena, para que el oído reconozca su eco
        self.lento = False             # tardó casi lo mismo que dura: la PC está ocupada

    def run(self):
        sonido = None
        try:
            with _CANDADO_VOZ:
                if not self.cancelado:
                    motor = motor_voz()
                    if self.texto:
                        import sherpa_onnx
                        orden, inicio = sherpa_onnx.GenerationConfig(), time.monotonic()
                        orden.sid = VOCES.get(self.voz, VOCES["leo"])[1]
                        orden.num_steps, orden.speed = self.pasos, 0.35 + 0.75 * self.velocidad
                        orden.extra = {"lang": "en" if es_ingles(self.texto) else "es"}
                        audio = motor.generate(self.texto, orden)
                        sonido = preparar_sonido(audio.samples, audio.sample_rate)
                        if sonido:
                            self.tonos = tonos_de(array.array("h", sonido[0]), audio.sample_rate)
                        self.lento = bool(sonido) and time.monotonic() - inicio > 0.7 * len(sonido[0]) / 2 / FRECUENCIA_VOZ
        except Exception:
            registro.exception("Voz: la voz natural falló")
        self.listo.emit(self, sonido)
        if sonido:
            aprender_su_voz(sonido[0], FRECUENCIA_VOZ, self.voz)


class Bocina(QObject):
    """Lo que suena. Vive en su propio hilo: abrir las bocinas tarda casi medio segundo y no debe congelar a Brooh.
    Se abren una vez por respuesta y las frases salen pegadas, sin cortes entre una y otra."""
    pedir_abrir, pedir_poner, pedir_cortar, pedir_pausa = Signal(int), Signal(int, object), Signal(int), Signal(bool)
    empieza = Signal(int, object, float)         # turno, niveles y hora de la frase que empieza a oírse
    callada = Signal(int)                # ya se oyó todo lo que tenía

    def __init__(self):
        super().__init__()
        self.salida = self.flujo = self.reloj = None
        self.turno, self.cola, self.marcas, self.escrito = 0, [], [], 0     # turno: cada respuesta; lo de una vieja se ignora
        self.pedir_abrir.connect(self.abrir)
        self.pedir_poner.connect(self.poner)
        self.pedir_cortar.connect(self.cortar)
        self.pedir_pausa.connect(self.pausar)

    def abrir(self, turno):
        self.cortar(turno)
        from PySide6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices
        formato = QAudioFormat()
        formato.setSampleRate(FRECUENCIA_VOZ)
        formato.setChannelCount(1)
        formato.setSampleFormat(QAudioFormat.Int16)
        self.salida = QAudioSink(QMediaDevices.defaultAudioOutput(), formato, self)     # la que uses en ese momento
        self.salida.setBufferSize(FRECUENCIA_VOZ // 5 * 2)                              # 0.2 s
        self.flujo = self.salida.start()
        if self.reloj is None:
            self.reloj = QTimer(self)
            self.reloj.setTimerType(Qt.PreciseTimer)
            self.reloj.timeout.connect(self.surtir)
        self.reloj.start(20)

    def poner(self, turno, sonido):
        if turno == self.turno:
            datos, niveles = sonido
            self.marcas.append((self.escrito + sum(map(len, self.cola)), niveles))
            self.cola.append(datos)
            self.surtir()

    def surtir(self):
        """Va dando el audio de a poquito y avisa cuándo empieza a oírse cada frase y cuándo se acabó."""
        if self.salida is None:
            return
        if self.flujo is None or self.salida.error().name not in ("NoError", "UnderrunError"):
            registro.warning("Voz: no hay bocinas disponibles")
            self.cortar(self.turno)
            self.callada.emit(self.turno)
            return
        while self.cola and (libre := self.salida.bytesFree() // 2 * 2) > 0:
            hecho = self.flujo.write(self.cola[0][:libre])
            if hecho <= 0:
                break
            self.escrito += hecho
            self.cola[0] = self.cola[0][hecho:]
            if not self.cola[0]:
                self.cola.pop(0)
        oido = self.escrito - (self.salida.bufferSize() - self.salida.bytesFree())
        while self.marcas and oido >= self.marcas[0][0] and self.escrito > self.marcas[0][0]:
            self.empieza.emit(self.turno, self.marcas.pop(0)[1], time.monotonic())
        if self.escrito and not self.cola and not self.marcas and oido >= self.escrito:
            self.escrito = 0
            self.callada.emit(self.turno)

    def pausar(self, si):
        if self.salida is not None:
            self.salida.suspend() if si else self.salida.resume()
            self.reloj.stop() if si else self.reloj.start(20)

    def cortar(self, turno):
        self.turno, self.cola, self.marcas, self.escrito = turno, [], [], 0
        if self.reloj is not None:
            self.reloj.stop()
        if self.salida is not None:
            self.salida.reset()                    # se calla al instante, sin terminar lo que ya tenía
            self.salida.deleteLater()
            self.salida = self.flujo = None


class Voz(QObject):
    """Brooh habla. Usa la voz natural si la descargaste; si no, la del sistema (siempre disponible)."""
    empezo = Signal()
    termino = Signal()

    def __init__(self, ajustes):
        super().__init__()
        self.ajustes = ajustes
        self.sistema = None            # QTextToSpeech (se crea la primera vez)
        self.bocina = self.hilo_bocina = None
        self.turno = 0                 # sube con cada respuesta: así no se cuela nada de la anterior
        self.sonando = False
        self.hilo = None               # el que prepara la frase actual
        self.fila = []                 # frases que esperan su turno (la respuesta mientras se escribe): (cómo se dice, cómo se escribe)
        self.frase, self.escritas = "", []           # la que se oye ahora, para enseñarla, y las que ya van a la bocina
        self.lento = False
        self.hilos = set()             # TODOS los que siguen vivos: si Python suelta un QThread que corre, Brooh se cae
        self.niveles = []
        self.hasta = 0.0               # a qué hora se acaba lo que ya tiene listo
        self.callada_en = 0.0          # se quedó sin nada que decir a media respuesta
        self.dijo = []                 # sus últimas frases: si el micrófono las oye, no eres tú
        self.tonos, self.tramos = (), []             # los tonos de esta frase, y lo último que sonó: (cuándo empezó, sus tonos)
        self.pausada, self.pausada_en = False, 0.0   # lo interrumpiste: se calla mientras averigua si le hablabas a él
        self.hablando = False
        self.inicio = 0.0
        self.reloj_soltar = QTimer(self)          # callado 2 minutos: la voz deja libre su memoria
        self.reloj_soltar.setSingleShot(True)
        self.reloj_soltar.setInterval(120_000)
        self.reloj_soltar.timeout.connect(_MOTOR_VOZ.clear)

    # ---------- elegir voz ----------
    def _motor_sistema(self):
        if self.sistema is None:
            from PySide6.QtTextToSpeech import QTextToSpeech
            motores = QTextToSpeech.availableEngines()
            motor = "winrt" if "winrt" in motores else ("darwin" if "darwin" in motores else "")
            self.sistema = QTextToSpeech(motor) if motor else QTextToSpeech()
            self.dichas = {}
            self.sistema.stateChanged.connect(self._al_cambiar_sistema)
            self.sistema.aboutToSynthesize.connect(lambda i: setattr(self, "frase", self.dichas.get(i, self.frase)))
            self._poner_idioma()
        return self.sistema

    def _poner_idioma(self):
        tts = self.sistema
        espanol = [l for l in tts.availableLocales() if l.language() == QLocale.Spanish]
        preferido = next((l for l in espanol if l.territory() == QLocale.Mexico), espanol[0] if espanol else None)
        if preferido is not None:
            tts.setLocale(preferido)
        elegida = self.ajustes.get("voz_sistema", "")
        voces = tts.availableVoices()
        for voz in voces:
            if voz.name() == elegida:
                tts.setVoice(voz)
                break

    def voces_del_sistema(self):
        try:
            return [v.name() for v in self._motor_sistema().availableVoices()]
        except Exception:
            return []

    def usa_voz_natural(self):
        return self.ajustes.get("voz_tipo", "natural") == "natural" and voz_natural_lista()

    # ---------- hablar ----------
    def decir(self, texto):
        """Calla lo de antes y dice esto."""
        self.callar()
        self.seguir(texto)

    def seguir(self, texto):
        """Dice esto cuando termine lo que está diciendo: así habla la respuesta frase por frase mientras llega."""
        texto = limpiar_para_voz(texto)
        if not texto:
            return
        velocidad = float(self.ajustes.get("voz_velocidad", 1.0))
        if self.usa_voz_natural():
            frases, escritas = (partir_frases(t, primera=not self.hablando) for t in (texto if es_ingles(texto) else como_se_dice(texto), texto))
            self.fila.extend(zip(frases, escritas if len(escritas) == len(frases) else frases))
            if self.fila and not self.hablando:
                self._empezar()
                self._abrir_bocina()
            self._preparar()
            return
        try:
            tts = self._motor_sistema()
            if not self.hablando:
                self._poner_idioma()
                tts.setRate(max(-1.0, min(1.0, (velocidad - 1.0) * 1.5)))
                self.dichas = {}
            self.dichas[tts.enqueue(texto)] = texto
            if not self.hablando:
                self._empezar()
                self.frase = texto
        except Exception:
            registro.exception("Voz: no pude usar la voz del sistema")

    def calentar(self):
        """Carga la voz desde antes (mientras hablas o el cerebro piensa): así contesta sin esperar."""
        if self.usa_voz_natural() and not _MOTOR_VOZ and not self.hilos:
            self._lanzar(HiloHabla())
            self.reloj_soltar.start()

    def _lanzar(self, hilo):
        self.hilos.add(hilo)         # queda guardado hasta que termine, aunque ya no sea el actual
        hilo.finished.connect(self._soltar_hilo)
        hilo.start()

    def _preparar(self):
        """Prepara la siguiente frase de la fila (una a la vez) mientras suena la anterior."""
        if self.hilo is not None or not self.fila:
            return
        # si le queda poco por decir o la PC va apurada, con menos pasos: llega a tiempo y se oye casi igual
        pasos = 8 if self.hasta - time.monotonic() > 2.5 and not self.lento else 5
        frase, escrita = self.fila.pop(0)
        self.hilo = HiloHabla(frase, self.ajustes.get("voz_natural", "leo"),
                              float(self.ajustes.get("voz_velocidad", 1.0)), pasos)
        self.hilo.escrita = escrita
        self.hilo.listo.connect(self._al_tener_audio)
        self._lanzar(self.hilo)

    def _empezar(self):
        self.hablando, self.inicio, self.niveles, self.frase, self.escritas = True, time.monotonic(), [], "", []
        self.pausada, self.hasta, self.callada_en = False, 0.0, 0.0
        self.reloj_soltar.stop()
        self.empezo.emit()

    def _soltar_hilo(self):
        for hilo in [h for h in self.hilos if h.isFinished()]:
            hilo.wait()
            self.hilos.discard(hilo)
            if hilo is self.hilo:
                self.hilo = None
                if self.hablando:
                    self._preparar()
                    self._revisar_final()        # si esa frase falló y no queda nada más, termina

    def _abrir_bocina(self):
        if self.bocina is None:
            self.bocina, self.hilo_bocina = Bocina(), QThread()
            self.bocina.moveToThread(self.hilo_bocina)
            self.bocina.empieza.connect(self._al_sonar)
            self.bocina.callada.connect(self._al_quedar_callada)
            self.hilo_bocina.start()
        self.turno += 1
        self.bocina.pedir_abrir.emit(self.turno)      # se abre mientras se prepara la primera frase

    def _al_tener_audio(self, hilo, sonido):
        if hilo is not self.hilo or not self.hablando:      # una frase vieja (ya la callaste): no suena
            return
        self.lento = hilo.lento
        if sonido:
            ahora = time.monotonic()
            if self.callada_en and ahora - self.callada_en > 0.2:
                registro.info("Voz: silencio de %.1f s entre frases", ahora - self.callada_en)
            self.callada_en = 0.0
            self.hasta = max(self.hasta, ahora) + len(sonido[0]) / 2 / FRECUENCIA_VOZ
            self.sonando = True
            self.escritas.append((hilo.escrita, hilo.tonos))
            self.bocina.pedir_poner.emit(self.turno, sonido)

    def _al_sonar(self, turno, niveles, cuando):
        if turno == self.turno:
            self.niveles, self.inicio = niveles, cuando
            self.frase, self.tonos = self.escritas.pop(0) if self.escritas else ("", ())
            self.tramos = [*self.tramos[-9:], (self.inicio, self.tonos)]
            self.dijo = [*self.dijo[-2:], self.frase]

    def _al_quedar_callada(self, turno):
        if turno == self.turno:
            self.sonando, self.callada_en = False, time.monotonic()
            self._revisar_final()

    def _revisar_final(self):
        if self.hablando and not self.sonando and self.hilo is None and not self.fila:
            self._cortar_bocina()
            self._terminar()

    def _hasta_aqui(self, cuando):
        """Lo que faltaba de esa frase ya no sonó."""
        if self.tramos:
            desde, tonos = self.tramos.pop()
            self.tramos.append((desde, tonos[:max(0, int((cuando - desde) / PASO_TONOS))]))

    def _cortar_bocina(self):
        self._hasta_aqui(time.monotonic())
        self.sonando = False
        if self.bocina is not None:
            self.turno += 1
            self.bocina.pedir_cortar.emit(self.turno)

    def cerrar(self):
        """Al salir de Brooh."""
        self.callar()
        if self.hilo_bocina is not None:
            self.hilo_bocina.quit()                 # antes atiende «cortar», que ya estaba en su fila
            self.hilo_bocina.wait(3000)

    def _al_cambiar_sistema(self, estado):
        from PySide6.QtTextToSpeech import QTextToSpeech
        if estado in (QTextToSpeech.Ready, QTextToSpeech.Error) and self.hablando and not self.usa_voz_natural():
            self._terminar()

    def _terminar(self):
        if self.hablando:
            self.hablando, self.frase, self.pausada = False, "", False
            self.reloj_soltar.start()
            self.termino.emit()

    def callar(self):
        self.fila.clear()
        for hilo in self.hilos:
            hilo.cancelado = True
        self.hilo = None                       # lo que esté preparando ya no se oye
        self._terminar()
        self._cortar_bocina()
        if self.sistema is not None:
            self.sistema.stop()

    def pausar(self):
        """Se calla al instante, sin perder lo que le faltaba decir."""
        if self.hablando and not self.pausada:
            self.pausada, self.pausada_en = True, time.monotonic()
            self._hasta_aqui(self.pausada_en)
            self._pausar(True)

    def reanudar(self):
        if self.pausada:
            self.pausada = False
            sono = self.pausada_en - self.inicio
            self.inicio = time.monotonic() - sono
            self.tramos = [*self.tramos[-9:], (time.monotonic(), self.tonos[int(sono / PASO_TONOS):])]
            self._pausar(False)

    def _pausar(self, si):
        if self.usa_voz_natural():
            if self.bocina is not None:
                self.bocina.pedir_pausa.emit(si)
        elif self.sistema is not None:
            from PySide6.QtTextToSpeech import QTextToSpeech
            self.sistema.pause(QTextToSpeech.BoundaryHint.Immediate) if si else self.sistema.resume()

    def sonaba(self, cuando):
        """Los tonos que sonaban en ese momento: también le llegaron al micrófono. La voz del sistema no los da: cuenta como todos por igual."""
        if not self.usa_voz_natural():
            return float(self.hablando and cuando >= self.inicio and not (self.pausada and cuando > self.pausada_en))
        for desde, tonos in reversed(self.tramos):
            if cuando >= desde:
                i = int((cuando - desde) / PASO_TONOS)
                return tonos[i] if i < len(tonos) else 0.0
        return 0.0

    def nivel(self):
        """Qué tan fuerte habla ahora (0 a 1), para la animación de los ojos."""
        if not self.hablando or self.pausada:
            return 0.0
        if self.usa_voz_natural():
            i = int((time.monotonic() - self.inicio) / 0.04)
            return self.niveles[i] if i < len(self.niveles) else 0.0
        t = time.monotonic() - self.inicio            # voz del sistema: no da el volumen, se imita
        return 0.35 + 0.3 * abs(math.sin(t * 9.0)) * (0.6 + 0.4 * math.sin(t * 2.3))


# ======================================================================
#  3. ESCUCHAR
# ======================================================================
_MODELO_WHISPER = {}
_CANDADO_QUIEN = threading.Lock()
_CANDADO_OIDO = threading.Lock()         # que dos hilos no carguen el mismo oído a la vez


class OidoPreciso:
    """Parakeet: reconoce solo el idioma y no inventa palabras en el silencio. Usa el mismo motor que la voz (sherpa-onnx)."""

    def __init__(self, carpeta):
        import sherpa_onnx
        encoder, decoder, joiner, letras = (str(carpeta / a) for a in PARAKEET_ARCHIVOS)
        self.motor = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=encoder, decoder=decoder, joiner=joiner, tokens=letras, model_type="nemo_transducer",
            num_threads=max(1, min(4, (os.cpu_count() or 2) // 2)))

    def leer(self, datos):
        frase = self.motor.create_stream()
        frase.accept_waveform(16000, datos)
        self.motor.decode_stream(frase)
        texto = frase.result.text.strip()
        return "Sí." if normalizar(texto) == "see" else texto          # un «sí» a secas le suena a inglés


def modelo_oido(carpeta):
    """El modelo ya cargado de esa carpeta. Caben los dos: el preciso entiende y el normal, más ligero, espera «Oye Brooh»."""
    with _CANDADO_OIDO:
        if str(carpeta) not in _MODELO_WHISPER:
            if carpeta == OIDOS["oido_preciso"]:
                _MODELO_WHISPER[str(carpeta)] = OidoPreciso(carpeta)
            else:
                from faster_whisper import WhisperModel
                _MODELO_WHISPER[str(carpeta)] = WhisperModel(str(carpeta), device="cpu", compute_type="int8")
        return _MODELO_WHISPER[str(carpeta)]


# Medido con diez voces: con esta pista Whisper escribe bien el nombre, pero también oye «Brooh» en «Bruno» o «brother».
# Por eso se lee otra vez sin pista, y si ahí sale otro nombre, no era con él.
PISTA_LLAMADA = "Oye Brooh. Oye Brooh, abre YouTube."
LLAMADA = re.compile(r"^\W*(?:oye|oie|oy|hoy|ey|hey)\W*(?:br(?:o+h?|u+h?|ú|ou|os|us|uce|uj|oj)|[gp]ru|bur?u|vru)\b\W*", re.I)
# Solo mira lo que va justo después de «oye»: «Oye Brooh, escríbele a Bruno» sí es con él.
OTRO_NOMBRE = re.compile(r"^\W*(?:h?ay\W+[bv]run+[oa]|(?:oye|oie|oy|hoy|ey|hey)\W*(?:es\W+)?(?:[bv]run+[oa]|br(?:oth|od|ad)er|brom[ao]|brut[oa]|brilla|bueno|hubo|mam[aá]|pap[aá]))", re.I)
# Con la pista, a un timbre, un golpe o un «oye, ven» también le pone «Oye Brooh» (40 de 76 sonidos sin voz). Sin pista, tu llamada se lee
# «oye brú», «hoy es pro» o «only blue», y un ruido, «¡Suscríbete!»: tiene que haber algo que suene a su nombre.
SUENA_A_BROOH = re.compile(r"[bpgfdt][rl]h?[ouóú]", re.I)
BRO_MINIMO = 0.11            # ver _que_tan_bro(): un ruido llegó a 0.08 y «Oye, loco» a 0.08; tus llamadas con eco, casi todas a más de 0.11
# «Oye Brooh, ¿qué hora es?» de corrido lo escribe «Oye Broqueora es»: también hay que revisarlo. Y si el oído preciso lee claro otra cosa
# («Oye, ¿probaste…?»), no te llamó. Medido con nueve voces a tres distancias: oye 198 de 216 llamadas (antes 190) y se abre solo 16 veces de 540 (antes 48).
PEGADO = re.compile(r"^\W*(?:oye|oie|oy|hoy|ey|hey|o)\W*(?:br|pr|bl)[ouqú]\w", re.I)
BRO_PEGADO = 0.3             # pegado, tu llamada da de 0.39 a 0.85; «oye, préstame» no llega
OTRA_COSA = re.compile(r"^\W*(?:oye|oy|hoy|oi)\W*(?:de\W+)?(?:(?:ven|ver|loco|[bv]oy|no|la|y|bueno)\b|prob(?:aste|[eé]\b|amos)|prueb|broma|pr[eé]st|pregunt|brill|bravo|prof|prim[oa]\b)", re.I)
OYE_PERO = re.compile(r"^\W*oye\W+(?:pero|pro|por)\W+", re.I)      # «Oye Bro, sube el volumen» lo lee «Oye, pero sube el volumen»: si sigue una orden, era contigo
MULETILLA = re.compile(r"\W*(?:eh+|e+h*|m+h*m*|hum+|aj[aá]|aja|este|ah+|oh+|uy|ay)\W*", re.I)
SEGUNDOS_LLAMADA = 5
NADIE_HABLO = 0.12           # al restar un video sin nadie más queda menos del 9 %; con alguien hablando la mitad de fuerte que el video, el 45 %
SE_REPITE = re.compile(r"(\b\w[^.!?]{7,}[.!?]?)(?:\s*\1)+", re.I)


def sin_repetir(texto):
    """Whisper a veces escribe la misma frase varias veces seguidas, y la última a medias: queda una."""
    texto = SE_REPITE.sub(r"\1", texto)
    primera, *otras = re.split(r"(?<=[.!?])\s+", texto)
    casi = lambda o: primera.lower().startswith(o.lower().rstrip(" .")) or SequenceMatcher(None, primera.lower(), o.lower()).ratio() > 0.75
    return primera if len(primera) > 8 and otras and not re.search(r"\d", texto) and all(map(casi, otras)) else texto


def quitar_llamada(texto):
    """«Oye Brooh, abre YouTube» → «abre YouTube»."""
    return LLAMADA.sub("", texto, count=1)


def _oir(modelo, datos, segundos):
    """Whisper siempre revisa 30 segundos, aunque hables tres: aquí solo los que hacen falta, y tarda cuatro veces menos."""
    import ctranslate2
    import numpy
    datos = numpy.pad(datos[:segundos * 16000], (0, max(0, segundos * 16000 - len(datos))))
    dibujo = numpy.ascontiguousarray(modelo.feature_extractor(datos)[None, :, :segundos * 100])
    return modelo.model.encode(ctranslate2.StorageView.from_array(dibujo), to_cpu=True)


def _pedido(letras, pista, idioma="es"):
    """Lo que Whisper recibe antes de escribir: la pista, el idioma y que no ponga tiempos."""
    antes = [letras.token_to_id("<|startofprev|>"), *letras.encode(" " + pista, add_special_tokens=False).ids[-223:]] if pista else []
    return antes + [letras.token_to_id(f"<|{t}|>") for t in ("startoftranscript", idioma, "transcribe", "notimestamps")]


def _escribir(modelo, oido, pista="", idioma="es", ancho=2, largo=200):
    """Lo oído, en letras. ancho: cuántas opciones compara; con 2 escribe lo mismo que con 5 y tarda un tercio menos."""
    pedido = _pedido(modelo.hf_tokenizer, pista, idioma)
    salida = modelo.model.generate(oido, [pedido], beam_size=ancho, max_length=len(pedido) + largo)
    return modelo.hf_tokenizer.decode(salida[0].sequences_ids[0]).strip()


def _que_tan_bro(modelo, oido):
    """Con eco o de lejos escribe «Oye, no» o «¡Voy a ir!», pero «bro» todavía le parece probable después de «Oye». Junta lo que le
    parece con la pista y sin ella; desde BRO_MINIMO, te llamó a él."""
    import numpy
    letras, junto = modelo.hf_tokenizer, 1.0
    bro = [letras.token_to_id(t) for t in ("Ġbro", "ĠBro", "Ġbru", "ĠBru")]
    for pista, oye, cuenta in ((PISTA_LLAMADA, " Oye", 1.0), ("", " Oye,", 0.3)):
        oye = letras.encode(oye, add_special_tokens=False).ids
        pedido = _pedido(letras, pista) + oye
        salida = modelo.model.generate(oido, [pedido], beam_size=1, max_length=len(pedido) + 1, return_logits_vocab=True)
        puntos = numpy.array(salida[0].logits[0][len(oye)], dtype=float).ravel()
        tantos = numpy.exp(puntos - puntos.max())
        junto *= (tantos[bro].sum() / tantos.sum()) ** cuenta
    return junto


# Con esto se empieza cuando te corriges o quieres que se calle: «no, espera, mejor abre Spotify»
_CORTE = (r"(?:no+|esp[eé]ra(?:te|me)?(?: un (?:momento|segundo))?|p[aá]ra(?:le|te)?|alto|basta|ya(?: no| est[aá](?: bien)?)?|det[eé]nte|stop|wait"
          r"|hold on|never ?mind|perd[oó]n|disculpa|sorry|me equivoqu[eé]|(?:quise|quer[ií]a) decir|i meant?|digo|olv[ií]dalo|mejor|corrijo"
          r"|(?:un )?momento|(?:eso )?no era(?: eso)?|eso no|oye|bro+h?)")
INTERRUPCION = re.compile(rf"^\W*(?:{_CORTE}\b[^\w¿¡]*)+", re.I)


def _es_orden(texto):
    orden = entender(texto)
    return orden is not None and not orden.permiso and not orden.datos.get("duda")


def sin_interrupcion(texto):
    """«No, espera, mejor abre Spotify» → «abre Spotify», y «espera» → «». Si la palabra era parte de lo que pides
    («no me molestes», «para la música», «no entiendo»), queda igual."""
    corte = INTERRUPCION.match(texto)
    if corte is not None and corte.end() == len(texto):
        return ""                                    # «para», a secas: que se calle él, no tu música
    if corte is None or _es_orden(texto):
        return texto
    resto = sin_interrupcion(texto[corte.end():])
    if not resto:
        return ""
    for otro in re.finditer(rf"\b{_CORTE}\b\W*", texto, re.I):      # «No, me espera, mejor abre Spotify»: lo que vale es la orden del final
        if _es_orden(texto[otro.end():]):
            return texto[otro.end():]
    return resto if entender(resto) is not None or re.search(r"[,.;:!]\s*$", corte[0]) else texto


EN_INGLES = re.compile(r"\b(?:open|play|close|next|skip|pause|stop|mute|louder|quieter|volume|music|song|brightness|screenshot|focus|session|okay)\b", re.I)


def leer_frase(modelo, datos, segundos):
    """Lo que dijiste, en español o en inglés. Devuelve (texto, idioma). En frases cortas Whisper confunde un «sí» con inglés:
    solo cuenta como inglés si además lo que escribió se lee como inglés."""
    if isinstance(modelo, OidoPreciso):
        texto = modelo.leer(datos)
        return texto, "en" if es_ingles(texto) else "es"
    oido = _oir(modelo, datos, segundos)
    largo = 24 + len(datos) // 1600                          # nadie dice más de 10 sílabas por segundo: si se traba repitiendo, para pronto
    suena = {idioma.strip("<|>"): cuanto for idioma, cuanto in modelo.model.detect_language(oido)[0]}
    if suena.get("en", 0) > max(0.3, 2 * suena.get("es", 0)):
        texto = _escribir(modelo, oido, idioma="en", largo=largo)
        if es_ingles(texto) or EN_INGLES.search(texto):
            if len(datos) < 3.5 * 16000 and entender(texto) is None:      # de lejos, «Abre Discord» le suena «Out of this chord»: si en español es una orden, era español
                otra = _escribir(modelo, oido, pista_oido(), largo=largo)
                orden = entender(corregir_oido(sin_repetir(otra), apps_instaladas()))
                if orden is not None and not orden.permiso and not orden.datos.get("duda"):
                    return otra, "es"
            return texto, "en"
    return _escribir(modelo, oido, pista_oido(), largo=largo), "es"          # la pista son las palabras que más se le dicen a Brooh


def suena_a_brooh(texto):
    return SUENA_A_BROOH.search(texto[:20]) is not None          # sin normalizar(): esa quita justo el «oye bro»


def leer_llamada(audio):
    """¿Empieza con «Oye Brooh»? Devuelve lo que dijiste después («» si solo lo llamaste), o None si no era con él."""
    modelo = modelo_oido(OIDOS["oido"] if oido_completo("oido") else carpeta_oido())
    datos = preparar_audio(_muestras(audio))
    if isinstance(modelo, OidoPreciso):                      # solo tienes el preciso
        dicho, oido = modelo.leer(datos[:SEGUNDOS_LLAMADA * 16000]), None
        sin_pista = dicho
    else:
        oido = _oir(modelo, datos, SEGUNDOS_LLAMADA)
        dicho = _escribir(modelo, oido, PISTA_LLAMADA, ancho=1, largo=14)
        sin_pista = _escribir(modelo, oido, ancho=1, largo=14) if LLAMADA.match(dicho) or PEGADO.match(dicho) else ""
    empieza = LLAMADA.match(dicho) is not None
    if not (empieza or PEGADO.match(dicho)) or OTRO_NOMBRE.search(sin_pista):
        registro.debug("Voz: %s, %d palabras", "era otro nombre" if empieza else "no empieza con «Oye Brooh»", len(dicho.split()))      # cuántas, nunca cuáles
        return None
    claro = dicho if isinstance(modelo, OidoPreciso) else modelo_oido(OIDOS["oido_preciso"]).leer(datos[:SEGUNDOS_LLAMADA * 16000]) if oido_completo("oido_preciso") else ""
    seguro = empieza and suena_a_brooh(sin_pista)
    tanto = _que_tan_bro(modelo, oido) if oido is not None and not seguro else 0.0
    pedido = OYE_PERO.sub("", claro) if OYE_PERO.match(claro) else ""
    if pedido and _es_orden(pedido):
        return pedido
    leido = dicho if empieza else next((texto for texto in (claro, sin_pista) if LLAMADA.match(texto)), None)
    if OTRO_NOMBRE.search(claro) or OTRA_COSA.match(claro) or not (
            seguro or (tanto >= BRO_MINIMO or suena_a_brooh(claro) if empieza else leido or tanto >= BRO_PEGADO)):
        registro.debug("Voz: parecía «Oye Brooh», pero al leerlo otra vez no: %d palabras, %.2f de %.2f", len(sin_pista.split()), tanto, BRO_MINIMO if empieza else BRO_PEGADO)
        return None
    return quitar_llamada(leido) if leido else dicho         # pegado: algo pidió, y se lee completo cuando termine


def lo_ultimo(audio):
    """Lo que se dijo después de la última pausa corta, si dura lo de un «Oye Brooh». None si no hay nada así.
    Si hablabas o algo sonó justo antes de llamarlo, la frase no empieza con su nombre, pero termina con él."""
    import numpy
    paso = 320                                               # 20 ms
    datos = _muestras(audio)
    trozos = datos[:len(datos) // paso * paso].reshape(-1, paso)
    if not len(trozos):
        return None
    fuerza = trozos.std(axis=1)
    voz = numpy.flatnonzero(fuerza > max(fuerza.max() * 0.1, min(numpy.percentile(fuerza, 20) * 1.6, fuerza.max() * 0.25)))      # casi sin silencio, ese 20 % ya es voz
    for i in numpy.flatnonzero(numpy.diff(voz) > 5):         # calló más de una décima de segundo
        if 0.35 <= (voz[-1] - voz[i + 1]) * 0.02 <= 1.4:
            return audio[(voz[i + 1] - 4) * paso * 2:]
    return None


class HiloPreparar(QThread):
    """Deja listo su oído: carga los modelos y busca tus apps. Así la primera vez que le hablas no tarda."""

    def __init__(self, llamada):
        super().__init__()
        self.llamada = llamada

    def run(self):
        try:
            if self.llamada and oido_completo("oido"):
                modelo_oido(OIDOS["oido"])
            modelo_oido(carpeta_oido())
            apps_instaladas()
        except Exception:
            registro.exception("Voz: no pude preparar el oído")


class HiloLlamada(QThread):
    """Revisa en su propio hilo si te oyó decir «Oye Brooh»."""
    listo = Signal(object)

    def __init__(self, audio, solo_tu_voz=False, pendiente=False, juntos=None):
        super().__init__()
        self.audio, self.solo_tu_voz, self.juntos = audio, solo_tu_voz, juntos
        self.pendiente = pendiente       # hace un momento lo llamaron y dudó: con que esta frase sea tuya, basta
        self.dudosa = False              # lo llamaron, pero no es seguro que hayas sido tú

    def run(self):
        try:
            self.audio = solo_lo_tuyo(self.audio, self.juntos)
            audio, resto = self.audio, leer_llamada(self.audio) if self.audio else None
            if resto is None and audio:
                ultimo = lo_ultimo(audio)
                if ultimo is not None and leer_llamada(ultimo) == "":
                    audio, resto = ultimo, ""
            if resto is not None:
                eres_tu = not self.solo_tu_voz or es_tu_llamada(preparar_audio(_muestras(audio)))
                self.dudosa = not eres_tu
                self.pendiente = self.pendiente or eres_tu is None and not resto      # quizá: se abre, y lo que digas lo decide
            elif self.pendiente and audio and es_tu_voz(preparar_audio(_muestras(self.audio))):
                resto = True
        except Exception:
            registro.exception("Voz: no pude revisar «Oye Brooh»")
            resto = None
        self.listo.emit(resto)


def preparar_audio(datos, frecuencia=16000):
    """Lo que Whisper necesita para entenderte: solo tu voz (sin los silencios de los lados) y a buen volumen."""
    import numpy
    datos = datos - datos.mean() if len(datos) else datos
    paso = frecuencia // 50                                                    # pedacitos de 20 ms
    trozos = datos[:len(datos) // paso * paso].reshape(-1, paso)
    if len(trozos):
        fuerza = numpy.sqrt((trozos ** 2).mean(axis=1))
        voz = numpy.flatnonzero(fuerza > max(fuerza.max() * 0.08, numpy.percentile(fuerza, 20) * 1.6))
        if len(voz):
            datos = datos[max(0, (voz[0] - 15) * paso):(voz[-1] + 20) * paso]   # deja 0.3 s antes y 0.4 s después
    tope = numpy.abs(datos).max() if len(datos) else 0
    return (datos * min(40.0, 0.9 / tope)).astype(numpy.float32) if tope else datos


class HiloWhisper(QThread):
    """Whisper convierte tu voz en texto, en tu PC (la primera vez tarda un poco más: carga el modelo)."""
    listo = Signal(object)               # este hilo; en «resultado», lo que dijiste, o False si falló

    def __init__(self, audio, idioma="es", solo_tu_voz=False, callado=None, juntos=None):
        super().__init__()
        self.juntos = juntos             # lo que oyó el micrófono y lo que sonaba en las bocinas
        self.callado = callado           # si lo interrumpiste: desde qué byte ya no se encima su voz
        self.audio, self.idioma, self.solo_tu_voz, self.resultado = audio, idioma, solo_tu_voz, None
        self.ajena = False               # no era tu voz: ni se escribe
        self.llamado = False             # empezaba con «Oye Brooh»

    def run(self):
        try:
            self.audio = solo_lo_tuyo(self.audio, self.juntos)
            if not self.audio:                                                 # nadie habló: era puro video
                self.ajena, self.resultado = self.solo_tu_voz, ""
                self.listo.emit(self)
                return
            datos = preparar_audio(_muestras(self.audio))
            tuyo = preparar_audio(_muestras(self.audio[Oido.ANTES * 4 // 5:])) if self.callado else datos      # antes de ti solo sonaba él
            if self.solo_tu_voz and not es_tu_voz(tuyo):
                # Un «adiós» trae tan poca voz que a veces no te reconoce: si es corto revisa si es una despedida. Irse no le hace daño a nadie;
                # todo lo demás se tira sin guardarse, y apagar el micrófono solo lo puede pedir tu voz
                self.ajena = True
                dicho = quitar_llamada(leer_frase(modelo_oido(carpeta_oido()), datos, 6)[0]) if len(datos) < 4 * 16000 else ""
                adios = despedida(dicho) if dicho else None
                self.ajena = adios not in ("adiós", "apaga")
                self.resultado = {"adiós": dicho, "apaga": "adiós"}.get(adios, "")
                self.listo.emit(self)
                return
            modelo = modelo_oido(carpeta_oido())
            segundos, antes = max(5, len(datos) // 16000 + 2), time.monotonic()      # el micrófono se corta a los 25
            preciso = isinstance(modelo, OidoPreciso)
            texto, idioma = leer_frase(modelo, datos, segundos) if self.idioma == "es" or preciso else \
                (_escribir(modelo, _oir(modelo, datos, segundos), idioma=self.idioma), self.idioma)
            texto = sin_repetir(texto)
            if self.callado and len(self.audio) - self.callado > 16000 and sin_interrupcion(texto) == texto and not _es_orden(texto):
                resto = preparar_audio(_muestras(self.audio[self.callado:]))      # su voz ensució el principio: ¿el final era una orden?
                otra = corregir_oido(sin_repetir(leer_frase(modelo, resto, max(5, len(resto) // 16000 + 2))[0]), apps_instaladas())
                texto = otra if _es_orden(sin_interrupcion(otra)) else texto
            if not preciso and (not texto or SE_REPITE.search(texto)):      # se trabó repitiendo: con calma, a la manera de siempre
                partes, _ = modelo.transcribe(datos, language=idioma, beam_size=5, initial_prompt=pista_oido() if idioma == "es" else None,
                                              condition_on_previous_text=False)
                texto = " ".join(p.text.strip() for p in partes).strip()
            registro.info("Voz: te entendí en %.1f s (%s)", time.monotonic() - antes, idioma)
            self.llamado = bool(LLAMADA.match(texto))
            texto = quitar_llamada(texto) or texto
            if idioma == "es":
                texto = corregir_oido(texto, apps_instaladas())
            self.resultado = texto
        except Exception:
            registro.exception("Voz: Whisper falló")
            self.resultado = "" if self.ajena else False         # lo que dijo otra persona no se te contesta, ni con un error
        self.listo.emit(self)


class HiloInterrumpe(QThread):
    """Averigua quién habla mientras Brooh sigue hablando."""
    listo = Signal(object, object)       # este hilo; True, False o None

    def __init__(self, audio, frase):
        super().__init__()
        self.audio, self.frase = audio, frase

    def run(self):
        try:
            eres_tu = te_interrumpe(self.audio)
        except Exception:
            registro.exception("Voz: no pude averiguar quién habla")
            eres_tu = None
        self.listo.emit(self, eres_tu)


def microfono(nombre):
    """El micrófono que elegiste, o el que usa tu PC si no elegiste o no está conectado."""
    from PySide6.QtMultimedia import QMediaDevices
    # shortcut: si dos se llaman igual, abre el primero; guardar también su id cuando a alguien le pase
    return next((m for m in QMediaDevices.audioInputs() if m.description() == nombre), QMediaDevices.defaultAudioInput())


def original_de(entrada):
    """Ese micrófono sin los filtros de Windows, ya abierto, o None si no se puede: entonces se entiende con la señal de siempre."""
    if not ES_WINDOWS:
        return None
    try:
        from microfono_original import MicrofonoOriginal
        original = MicrofonoOriginal(bytes(entrada.id().data()).decode())
        original.start()
        original.listo.wait(0.5)                 # suele ser casi inmediato
        if original.funciona or not original.listo.is_set():      # con la PC ocupada tarda más: entrega en cuanto abra
            return original
        original.cerrar()
    except Exception:
        registro.exception("Voz: no pude abrir el micrófono sin filtros")
    return None


class Oido(QObject):
    """Escucha el micrófono hasta que dejas de hablar y luego pasa tu voz a texto.
    estado: 'escuchando' → 'entendiendo' → (escuchado | fallo).
    vigilar() espera «Oye Brooh»: solo guarda la frase que estás diciendo, y si no era con él, la tira.
    platicar() es lo mismo sin tener que llamarlo: ya están platicando."""
    estado = Signal(str)
    escuchado = Signal(str)
    fallo = Signal(str)          # sin_micro, sin_permiso, no_te_oi, sin_oido, whisper
    llamado = Signal()           # dijiste «Oye Brooh»: ya te está escuchando
    grabado = Signal(object)     # el audio de una frase, cuando está aprendiendo tu voz
    sigue = Signal()             # platicando: eso no era para él; a esperar lo siguiente
    fin_platica = Signal()       # llevan un rato sin hablar: vuelve a esperar «Oye Brooh»
    dudo = Signal()              # dijeron «Oye Brooh», pero lo que siguió no era tu voz
    ajeno = Signal()             # platicando: descartó una frase porque no sonaba a ti
    interrumpe = Signal()        # reconoció tu voz mientras él hablaba: que se calle en lo que entiende qué dijiste
    repite = Signal()            # te oyó hablar después de «Oye Brooh», pero no entendió: sigue escuchando

    FRECUENCIA = 16000
    SILENCIO_FINAL = 0.8         # segundos de silencio después de hablar = terminaste
    ADELANTO = 0.3               # …pero desde aquí ya empieza a entenderte; si sigues hablando, se tira y vuelve a empezar
    ESPERA_MAXIMA = 7.0          # si no dices nada en 7 s, se detiene
    DURACION_MAXIMA = 25.0
    ANTES = int(FRECUENCIA * 2 * 0.5)      # vigilando: el medio segundo de antes de que hablaras (2 bytes por muestra)
    PAUSA_LLAMADA = 0.5          # vigilando: te callaste, ya se puede revisar
    LARGO_PLATICA = 12           # platicando: una canción o la televisión no lo tienen ocupado más de esto
    ESPERA_DUDA = 8              # no supo quién lo llamó: segundos que espera, callado, a que digas algo más
    LLAMADA_LARGA = 2.5          # …o sigues hablando y «Oye Brooh» ya pasó
    VOZ_MINIMA = 0.3             # un golpe, una tecla o una respiración no llega a esto
    SOBRE_FONDO = 1.3            # cuántas veces más fuerte que el fondo tiene que oírse quien lo llama
    # Lo más bajito que cuenta como voz. Pidiendo siempre 120, en un cuarto callado había que acercarse: a ese volumen oía 1 de 11 llamadas, y con 30, las 11
    VOZ_BAJITA, VOZ_NORMAL = 30.0, 120.0
    HAY_FONDO = 10               # …pero si lo bajito no eras tú, es la tele: por estos segundos pide lo normal
    PEDAZO = int(FRECUENCIA * 2 * 0.04)    # el micrófono entrega migajas de 10 ms, y su volumen brinca mucho: se juntan de 40 en 40
    # Medido con cuatro voces y tres cuartos: así casi no se interrumpe solo, y te oye aunque sus bocinas suenen tan fuerte como tú
    SOBRE_ECO, SOBRA = 1.6, 0.45         # cuántas veces su eco se le quita a lo que llega, y cuánto tiene que sobrar
    APRENDE = 5                  # segundos de antes de la frase, para saber cómo llega al micrófono lo que suena en las bocinas
    ECOS = 8.0                   # aprende su eco con los últimos segundos que habló

    def __init__(self):
        super().__init__()
        self.fuente = None
        self.dispositivo = None
        self.microfono = self.abierto = ""     # el que elegiste en sus ajustes («» = el de tu PC) y el que tiene abierto
        self.medios = None
        self.suelto = b""        # lo que aún no completa un pedazo
        self.original = None     # el mismo micrófono sin los filtros de Windows: de ahí salen las palabras
        self.sin_original = None # con este micrófono no sirve: lo acepta, pero no entrega nada…
        self.otra_vez = 0.0      # …y a esta hora lo vuelve a probar, por si solo fue un mal rato
        self.oyo, self.sono = bytearray(), bytearray()      # el último rato: lo que oyó el micrófono y lo que sonaba en las bocinas
        self.sonando = 0.0       # de 0 a 1: qué tan seguido suena algo que no es Brooh
        self.ultimos = b""       # el último pedazo de la señal limpia
        self.datos = bytearray()
        self.nivel_actual = 0.0
        self.oyendo = False
        self.vigilando = False
        self.por_llamada = False # esta vez lo despertó «Oye Brooh», no un botón
        self.dudosa = False      # …y falta comprobar que seas tú, con lo que digas después
        self.duda = 0.0          # hasta esta hora comprueba, sin abrirse, si quien lo llamó eras tú
        self.platicando = False  # oye lo que digas sin que lo llames
        self.fin = 0.0           # …hasta esta hora si nadie dice nada
        self.solo_tu_voz = False # lo que diga otra persona no cuenta (se elige en sus ajustes)
        self.aprendiendo = False # esta frase es para aprender tu voz, no para contestarla
        self.repitio = False     # ya te pidió repetirlo una vez
        self.pidio_permiso = False
        self.hilo_llamada = None
        self.con_fondo, self.bajitas = 0.0, deque(maxlen=4)      # hasta esta hora, lo bajito no cuenta; y cuándo oyó algo bajito que no eras tú
        self.fondo = 0.0         # qué tan fuerte suena lo que no es para él: quien lo llame tiene que oírse por encima
        self.fuerzas, self.recientes = [], deque(maxlen=25)      # las de la frase que oye y las del último segundo
        self.voz_oida = 0.0      # segundos con voz en la frase que está oyendo
        self.boca = None         # su Voz: lo que él dice también entra al micrófono
        self.eco, self.tarda = None, 0.1       # qué tan fuerte le llega su propia voz en este cuarto y cuánto tarda en llegar
        self.hora = 0.0          # la hora de lo que va oyendo, contada por el sonido: si la PC se traba, llega junto y tarde
        self.ecos, self.eco_visto = [], 0.0    # de dónde lo aprende: (cuándo, qué tan fuerte llegó), y cuándo lo revisó
        self.interrumpiendo = False      # oye mientras él piensa o habla
        self.por_nombre = False  # …y como no conoce tu voz, tiene que quedar claro que es con él
        self.paro = False        # se calló por esta frase
        self.encima = False      # esta frase se oyó mientras él hablaba
        self.frase = 0           # cuál frase es: lo que se averiguó de una vieja ya no cuenta
        self.quiza = False       # una vez ya pareció que eras tú
        self.hilo_quien, self.averiguado = None, 0.0     # quién habla, y con cuánta voz se averiguó la última vez
        self.callado = None      # desde dónde ya no se encima su voz con la tuya
        self.siguio = 0.0        # segundos que seguiste hablando cuando él ya estaba callado
        self.hablo = False
        self.inicio = self.ultimo_sonido = self.ultimo_dato = 0.0
        self.piso = None         # el ruido del cuarto: lo más callado que se ha oído
        self.hilo = None
        self.preparado = -9999.0
        self.adelanto = None     # el hilo que ya entiende tu frase mientras se confirma que terminaste
        self.hilos = set()
        self.idioma = "es"
        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self._revisar)

    @property
    def ocupado(self):
        return self.oyendo or self.hilo is not None

    def empezar(self, idioma="es", aprendiendo=False):
        if self.oyendo and self.platicando and not self.hablo:      # ya oía, pero tocaste el micrófono: esta vez cuenta seguro
            self._cerrar_micro()
        if self.ocupado:
            return
        self.idioma, self.aprendiendo = idioma, aprendiendo
        self.por_llamada = self.platicando = self.interrumpiendo = self.dudosa = False
        if not oido_listo():
            self.fallo.emit("sin_oido")
            return
        if ES_MAC and not self._permiso_mac():
            return
        self._cerrar_micro()                    # si estaba esperando «Oye Brooh»
        if not self._abrir_micro():
            self.fallo.emit("sin_micro")
            return
        self.oyendo = True
        self._preparar()
        self.estado.emit("escuchando")

    def _abrir_micro(self):
        from PySide6.QtMultimedia import QAudioFormat, QAudioSource, QMediaDevices
        if self.medios is None:
            self.medios = QMediaDevices(self)
            self.medios.audioInputsChanged.connect(self.revisar_microfono)
        entrada = microfono(self.microfono)
        if entrada.isNull():
            return False
        formato = QAudioFormat()
        formato.setSampleRate(self.FRECUENCIA)
        formato.setChannelCount(1)
        formato.setSampleFormat(QAudioFormat.Int16)
        if not entrada.isFormatSupported(formato):
            return False
        self.datos, self.suelto = bytearray(), b""
        self.oyo, self.sono = bytearray(), bytearray()
        # primero el original: si la señal limpia le lleva ventaja, se pierde el principio de lo que dices
        self.original = original_de(entrada) if entrada.description() != self.sin_original or time.monotonic() > self.otra_vez else None
        self.fuente = QAudioSource(entrada, formato, self)
        self.dispositivo = self.fuente.start()
        if self.dispositivo is None:
            self._cerrar_original()
            self.fuente.deleteLater()
            self.fuente = None
            return False
        if entrada.description() != self.abierto:
            self.abierto = entrada.description()
            _MICRO.update(nombre=self.abierto, telefono=entrada.preferredFormat().sampleRate() <= 16000)
            registro.info("Voz: escucho con «%s»%s", self.abierto, ", sin los filtros de Windows" if self.original is not None else "")
        self.dispositivo.readyRead.connect(self._leer)
        self._frase_nueva()
        self.inicio = self.ultimo_sonido = self.ultimo_dato = time.monotonic()
        self.piso = None
        self.reloj.start(100)
        return True

    def revisar_microfono(self):
        """Elegiste otro, o conectaste o quitaste uno: suelta el que tenía, y al volver a escuchar abre el que toca."""
        if self.fuente is not None and microfono(self.microfono).description() != self.abierto:
            self.dejar_de_vigilar()

    # ---------- esperar «Oye Brooh» ----------
    def vigilar(self, idioma="es"):
        """Deja el micrófono abierto esperando «Oye Brooh». Si no se puede, no dice nada: se intenta otra vez más tarde."""
        if self.ocupado or self.vigilando or not oido_listo():
            return
        if ES_MAC and not self._permiso_mac(en_silencio=True):
            return
        self.idioma, self.dudosa, self.duda = idioma, False, 0.0
        self.vigilando = self._abrir_micro()
        self._otra_frase()
        if self.vigilando:
            self._preparar(True)

    def platicar(self, idioma, fin, interrumpiendo=False, por_nombre=False):
        """Oye lo siguiente que digas, sin «Oye Brooh». fin: la hora en que se cansa de esperar.
        interrumpiendo: Brooh está pensando o hablando, y puedes corregirte o callarlo."""
        if self.oyendo and self.platicando and not self.te_oye():       # ya oía: solo cambia lo que espera
            self.fin, self.interrumpiendo, self.por_nombre = fin, interrumpiendo, por_nombre
        if self.ocupado or not oido_listo() or (ES_MAC and not self._permiso_mac(en_silencio=True)):
            return
        self._cerrar_micro()
        self.idioma, self.fin, self.aprendiendo, self.repitio = idioma, fin, False, True
        self.interrumpiendo, self.por_nombre = interrumpiendo, por_nombre
        if self._abrir_micro():
            self.oyendo = self.platicando = self.por_llamada = True
            self._preparar(True)

    def te_oye(self):
        """¿Está oyendo algo que dices? Platicando, el micrófono abierto y en silencio todavía no cuenta."""
        return self.oyendo and (not self.platicando or self.voz_oida >= self.VOZ_MINIMA)

    def _preparar(self, llamada=False):
        if not any(isinstance(h, HiloPreparar) for h in self.hilos) and time.monotonic() - self.preparado > 500:
            self.preparado = time.monotonic()
            hilo = HiloPreparar(llamada)
            self.hilos.add(hilo)
            hilo.finished.connect(self._soltar_hilo)
            hilo.start()

    def dejar_de_vigilar(self):
        if self.vigilando or (self.oyendo and self.platicando):
            self._cerrar_micro()
            self.datos = bytearray()

    def _frase_nueva(self):
        self.hablo = self.paro = self.encima = self.quiza = False
        self.fuerzas = []
        self.voz_oida, self.siguio, self.callado, self.averiguado = 0.0, 0.0, None, 0.0
        self.frase += 1

    def _otra_frase(self):
        """Tira lo que oyó y espera la siguiente frase."""
        self.datos = self.datos[-self.ANTES:]
        self._frase_nueva()

    def _averiguar(self):
        """Algo suena encima de su voz. Sigue hablando en lo que averigua si eres tú: antes se callaba primero, y con su propio eco
        se trababa. Sin «Reconocer tu voz» no se puede saber por el sonido: espera a entender lo que se dijo."""
        if self.hilo_quien is None and self.voz_oida >= max(0.5, self.averiguado + 0.3) and descarga_lista("mi_voz"):
            self.averiguado = self.voz_oida
            largo = int(min(1.2, self.voz_oida + 0.1) * self.FRECUENCIA) * 2
            self.hilo_quien = hilo = HiloInterrumpe(bytes(self.datos[:len(self.datos) // 2 * 2][-largo:]), self.frase)
            self.hilos.add(hilo)
            hilo.listo.connect(self._al_averiguar)
            hilo.finished.connect(self._soltar_hilo)
            hilo.start()

    def _al_averiguar(self, hilo, eres_tu):
        self.hilo_quien = None
        if hilo.frase != self.frase or not self.oyendo:
            return
        if eres_tu == "quizá":                       # su eco a veces se te parece un momento: tiene que repetirse
            eres_tu, self.quiza = self.quiza, True
            if not eres_tu:
                return
        if eres_tu and self.boca.hablando:
            registro.info("Voz: me interrumpiste")
            self.paro = True
            self.interrumpe.emit()
        elif eres_tu is False:                       # era él mismo
            self._otra_frase()

    def _revisar_llamada(self, ahora):
        callado = ahora - self.ultimo_sonido > self.PAUSA_LLAMADA
        if self.hilo_llamada is not None or not self.hablo:
            return
        if callado and self.voz_oida < self.VOZ_MINIMA:
            self._otra_frase()
        elif callado or len(self.datos) > self.LLAMADA_LARGA * self.FRECUENCIA * 2:
            sobra = max(0, int((ahora - self.ultimo_sonido - 0.2) * self.FRECUENCIA)) * 2 if self.fondo else 0      # al callarte vuelve a oírse el fondo
            self.hilo_llamada = hilo = HiloLlamada(bytes(self.datos[:len(self.datos) - sobra]), self.solo_tu_voz, ahora < self.duda, self._juntos(sobra))
            hilo.pedida, hilo.largo, hilo.voz, hilo.sonidos, hilo.frase, hilo.callado = ahora, len(self.datos), self.voz_oida, len(self.fuerzas), self.frase, callado
            self.hilos.add(hilo)
            hilo.listo.connect(self._al_revisar_llamada)
            hilo.finished.connect(self._soltar_hilo)
            hilo.start()

    def _al_revisar_llamada(self, resto):
        hilo, self.hilo_llamada = self.hilo_llamada, None
        if not self.vigilando or resto is None and hilo.frase != self.frase:      # mientras revisaba, lo apagaste o ya va en otra frase
            return
        duda = hilo.dudosa and not hilo.pendiente          # no se abre todavía. Si lo llaman dos veces seguidas, sí, y pregunta
        if duda:
            self.duda = time.monotonic() + self.ESPERA_DUDA
        if resto is None or duda and resto:                # (una frase larga que no suena a ti ya no es duda)
            despues, self.fuerzas = self.fuerzas[hilo.sonidos:], self.fuerzas[:hilo.sonidos]
            if resto is None:
                registro.debug("Voz: oí algo que no era «Oye Brooh»: %.1f s de voz, volumen %d, ruido del cuarto %d%s", hilo.voz, self._que_tan_fuerte(self.fuerzas), self.piso or 0,
                                "" if self.original is not None else ", con los filtros de Windows")
            self._no_eras_tu(4)
            # Si no se callaba, es la tele o una plática: ya no estorba para oír que lo llamas. Si se calló, lo que siga es otra frase:
            # quien repite «Oye Brooh» lo dice igual de fuerte, y antes la segunda llamada se perdía completa
            self.fondo = 0.0 if hilo.callado else self._que_tan_fuerte(self.fuerzas)
            if self._que_tan_fuerte(despues) > self.fondo * self.SOBRE_FONDO:      # mientras lo revisaba empezaste a llamarlo: eso no se tira
                self.datos, self.fuerzas = self.datos[max(0, hilo.largo - self.ANTES):], despues
                self.voz_oida -= hilo.voz
            else:
                self._otra_frase()
            return
        if not resto:                                      # solo lo llamaste: ahora espera lo que quieres, y guarda lo que ya empezaste
            self.datos = self.datos[max(0, hilo.largo - self.ANTES):]
            self.voz_oida -= hilo.voz
            self.hablo = self.ultimo_sonido > hilo.pedida
        if duda:
            return
        self.dudosa = hilo.dudosa
        self.vigilando, self.oyendo, self.por_llamada, self.repitio = False, True, True, False
        self.platicando = self.aprendiendo = self.interrumpiendo = False
        self.bajitas.clear()
        registro.info("Voz: me llamaste")
        self.inicio = time.monotonic()
        self.llamado.emit()
        self.estado.emit("escuchando")

    def _permiso_mac(self, en_silencio=False):
        """macOS pregunta una vez si Brooh puede usar el micrófono (el texto sale del Info.plist)."""
        from PySide6.QtCore import QMicrophonePermission, Qt
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        permiso = QMicrophonePermission()
        estado = app.checkPermission(permiso)
        if estado == Qt.PermissionStatus.Granted:
            return True
        if estado == Qt.PermissionStatus.Denied:
            if not en_silencio:
                self.fallo.emit("sin_permiso")
            return False
        if en_silencio:                         # «Oye Brooh»: pregunta una vez; cuando digas que sí, empieza solo
            if not self.pidio_permiso:
                self.pidio_permiso = True
                app.requestPermission(permiso, self, lambda _: None)
            return False
        app.requestPermission(permiso, self, self._al_responder_permiso)
        return False

    def _al_responder_permiso(self, permiso):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication
        if QApplication.instance().checkPermission(permiso) == Qt.PermissionStatus.Granted:
            self.empezar(self.idioma)
        else:
            self.fallo.emit("sin_permiso")

    def _leer(self):
        if self.dispositivo is None:
            return
        self.suelto += bytes(self.dispositivo.readAll().data())
        if len(self.suelto) >= self.PEDAZO:
            trozo, self.suelto = self.suelto, b""
            oyo, sono = (self.original.lee() if self.original is not None else None) or (None, None)
            self._recibir(trozo, oyo)
            self._guardar(oyo, sono)
            if self.original is not None and self.voz_oida >= self.VOZ_MINIMA and self.original.no_entrega():
                registro.info("Voz: «%s» sin filtros no entrega nada", self.abierto)
                self.sin_original, self.otra_vez = self.abierto, time.monotonic() + 300
                self._cerrar_original()

    def _guardar(self, oyo, sono):
        """El micrófono y las bocinas, del mismo rato. Si falta uno se empieza de nuevo: si no coinciden, restar estorba."""
        if not oyo:
            if oyo is None:
                self.oyo, self.sono = bytearray(), bytearray()
            return
        for guarda, nuevo in ((self.oyo, oyo), (self.sono, sono)):
            guarda += nuevo
            del guarda[:-int((self.DURACION_MAXIMA + self.APRENDE + 2) * self.FRECUENCIA) * 2]
        if self.boca is None or not self.boca.hablando:
            muestras = array.array("h", sono)
            suena = math.sqrt(sum(m * m for m in muestras[::4]) / max(1, len(muestras[::4]))) > 33      # el SUENA de sin_video.py
            self.sonando += (suena - self.sonando) * min(1.0, len(muestras) / self.FRECUENCIA / 2)

    def suena_algo(self):
        """¿Hay un video o música sonando en la computadora? Un aviso corto no cuenta."""
        return self.sonando > 0.5

    def _juntos(self, sin_final=0):
        """La frase que está oyendo y unos segundos de antes: (micrófono, bocinas). None si este micrófono no se puede comparar."""
        largo = len(self.datos) + self.APRENDE * self.FRECUENCIA * 2
        hasta = len(self.oyo) - sin_final
        return (bytes(self.oyo[max(0, hasta - largo):hasta]), bytes(self.sono[max(0, hasta - largo):hasta])) if self.oyo else None

    def _recibir(self, trozo, original=None):
        """original: lo mismo sin los filtros de Windows. El volumen se mide en la limpia, donde el silencio es silencio y se nota
        cuándo terminas; lo que dices se entiende con la original, que no deforma las palabras."""
        self.ultimo_dato = time.monotonic()
        self.datos.extend(trozo if original is None else original)
        self.ultimos = (self.ultimos + trozo)[-self.PEDAZO:]
        if self.paro and self.callado is None and self.boca.pausada and time.monotonic() - self.boca.pausada_en > 0.15:
            self.callado = len(self.datos) // 2 * 2
        if (self.vigilando or self.platicando) and not self.hablo:
            del self.datos[:-self.ANTES]
        muestras = array.array("h", trozo[:len(trozo) // 2 * 2])
        if not muestras:
            return
        rms = math.sqrt(sum(m * m for m in muestras[::2]) / max(1, len(muestras[::2])))
        dura = len(muestras) / self.FRECUENCIA
        self.hora = min(self.ultimo_dato, self.hora + dura) if self.ultimo_dato - self.hora < 0.5 else self.ultimo_dato
        encima = self.sobre_su_voz()            # siempre, para que aprenda aunque no se oiga nada
        voz = self.hay_voz(rms)
        self.recientes.append(rms)
        self.fondo = min(self.fondo, self._que_tan_fuerte(self.recientes))       # el fondo bajó o se calló
        fuerte = self._que_tan_fuerte(self.fuerzas)
        if voz and self.hilo_llamada is None and self.voz_oida > 0.5 and (rms > 2 * fuerte if self.vigilando else rms > self.VOZ_NORMAL > 1.5 * fuerte):
            self.fondo = fuerte                  # lo de antes era el fondo: alguien habla por encima, y ahí empieza su frase
            self._otra_frase()
        if voz and rms > self.fondo * self.SOBRE_FONDO and encima:
            self.hablo = True
            self.fuerzas.append(rms)
            self.ultimo_sonido, self.adelanto = time.monotonic(), None      # sigues hablando: lo adelantado ya no sirve
            self.voz_oida += dura
            self.encima = self.encima or self.boca is not None and (self.boca.hablando or bool(self.ecos) and self.hora - self.ecos[-1][0] < 0.6)
            if self.paro and self.boca.pausada and time.monotonic() - self.boca.pausada_en > 0.3:
                self.siguio += dura
        self.nivel_actual = min(1.0, rms / 4000)

    @staticmethod
    def _que_tan_fuerte(fuerzas):
        return sorted(fuerzas)[len(fuerzas) * 9 // 10] if fuerzas else 0.0

    def hay_voz(self, rms):
        """¿Este pedacito es voz? Se compara con lo más callado que se ha oído, así puedes hablar desde el primer instante:
        entre palabra y palabra siempre hay un hueco que dice cómo suena tu cuarto."""
        self.piso = min(400.0, rms) if self.piso is None else min(rms, self.piso * 1.01 + 0.5)     # sube despacio si llega más ruido
        # Medido con ocho voces: pidiendo 2.5 veces el ruido, con el ventilador prendido no te oía; con 1.7, sí, y el puro ruido no cuenta como voz
        # Si hablas fuerte, lo bajito que suene al final ya no eres tú: si contara, no sabría que terminaste
        minimo = self.VOZ_NORMAL if self.pide_mas_fuerte() else max(self.VOZ_BAJITA, min(self.VOZ_NORMAL, self._que_tan_fuerte(self.fuerzas) * 0.12))
        return rms > max(minimo, min(2500.0, self.piso * 1.7))

    def pide_mas_fuerte(self):
        return time.monotonic() < self.con_fondo

    def _no_eras_tu(self, seguidas):
        """Oyó algo bajito que no eras tú. Con tantas en medio minuto, es la tele. Al llamarlo pide varias: pudo ser que no te entendió, y lo repites igual."""
        if self._que_tan_fuerte(self.fuerzas) < self.VOZ_NORMAL:
            ahora = time.monotonic()
            self.bajitas.append(ahora)
            if len(self.bajitas) >= seguidas and ahora - self.bajitas[-seguidas] < 30:
                self.con_fondo = ahora + self.HAY_FONDO

    def sobre_su_voz(self):
        """Mientras Brooh habla, su voz sale de las bocinas y entra al micrófono. Sabe qué sonó en cada momento: le quita su eco,
        tono por tono, y si sobra bastante, eres tú."""
        import numpy
        ahora = self.hora
        if self.boca is None or not (self.boca.hablando or self.ecos and ahora - self.ecos[-1][0] < 0.6):
            return True
        if ahora - self.eco_visto > 1.0 and not self.te_oye():
            self.eco_visto = ahora
            self._aprender_eco()
        llega = tonos_de(array.array("h", self.ultimos), self.FRECUENCIA)[0]
        toca = self._eco_en(ahora)
        encima = False
        if self.eco is not None:
            eco = self.eco * toca
            sobra = math.sqrt(numpy.maximum(0, llega ** 2 - (self.SOBRE_ECO * eco) ** 2).sum())
            encima = sobra > max(40.0, self.SOBRA * math.sqrt((eco ** 2).sum()))
        if not encima and not self.hablo and (toca.any() or numpy.any(self.boca.sonaba(ahora))):      # solo mientras él suena y tú no hablas
            self.ecos.append((ahora, llega))
        return encima

    def _eco_en(self, cuando):
        """Lo más fuerte que sonó alrededor de lo que llega ahora: un cuarto no apaga el sonido de golpe."""
        import numpy
        return numpy.max([numpy.zeros(14) + self.boca.sonaba(cuando - self.tarda - d) * (0.7 if d > 0.06 else 1.0)
                          for d in (-0.05, -0.025, 0.0, 0.025, 0.05, 0.075, 0.1)], axis=0)

    def _aprender_eco(self):
        """Compara lo que sonó con lo que llegó: cuánto tarda (en unas bocinas inalámbricas, más) y qué tan fuerte. Con audífonos, casi nada."""
        import numpy
        self.ecos = [e for e in self.ecos if self.hora - e[0] < self.ECOS]
        if len(self.ecos) < 10 or self.ecos[-1][0] - self.ecos[0][0] < 1.0:
            return
        llego, mejor = numpy.stack([x for _, x in self.ecos]), 0.5       # si no se parecen, no cambia cuánto tarda
        fuerza = llego.sum(axis=1)
        for tarda in (numpy.arange(0, 0.5, 0.025) if self.boca.usa_voz_natural() else ()):
            sono = numpy.array([numpy.sum(self.boca.sonaba(t - tarda)) for t, _ in self.ecos])
            if sono.std() > 1 and fuerza.std() > 1 and (igual := float(numpy.corrcoef(sono, fuerza)[0, 1])) > mejor:
                mejor, self.tarda = igual, float(tarda)
        toca = numpy.stack([self._eco_en(t) for t, _ in self.ecos])
        cuanto = toca.sum(axis=1)
        if (cuanto > 0.1 * cuanto.max()).sum() * PASO_TONOS > 1.0:       # con menos de un segundo de su voz, aprendería mal
            self.eco = numpy.array([numpy.percentile(llego[f, i] / toca[f, i], 85) if (f := toca[:, i] > 0.08 * toca[:, i].max()).any() else 0.0
                                    for i in range(14)])

    def _sin_su_voz(self, texto):
        """«Sensación de pesadez. Ciérrame Chrome.» → «Ciérrame Chrome.»: lo primero lo acababa de decir él y entró por el micrófono."""
        suyas = set(normalizar(" ".join(self.boca.dijo)).split()) if self.encima and self.boca is not None else ()
        frases = re.split(r"(?<=[.!?…])\s+", texto.strip())
        while suyas and frases:
            palabras = normalizar(frases[0]).split()
            if len(palabras) < 3 or sum(p in suyas for p in palabras) < 0.8 * len(palabras) or entender(frases[0]) is not None:
                break
            frases.pop(0)
        return " ".join(frases)

    def _vale(self, hilo):
        """Te oyó mientras pensaba o hablaba: ¿era para él, o fue su eco, un ruido o alguien más?"""
        texto = hilo.resultado
        partes = re.split(r"(?<=[.!?…])\s+", texto) if self.paro else []
        for i in range(1, len(partes)):          # «…síntesis. Espera.»: lo primero se le coló de su propia voz
            resto = " ".join(partes[i:])
            if sin_interrupcion(resto) != resto or _es_orden(resto):
                hilo.resultado = texto = resto
                break
        corta = hilo.llamado or sin_interrupcion(texto) != texto
        if self.paro and self.siguio < 0.1 and (not corta or normalizar(texto).strip(" .") in normalizar(self.boca.frase)):
            return False                                     # al callarse él, ya no se oyó nada: era su propia voz
        if despedida(texto) in ("adiós", "apaga"):           # si él acaba de decir «adiós» al contestarte, es su eco
            return self.boca is None or normalizar(texto).strip(" .") not in normalizar(" ".join(self.boca.dijo[-2:]))
        return corta or not self.por_nombre or (_es_orden(texto) and entender(texto).tipo != "cerrar")      # sin saber quién habla, no cierra nada

    def _revisar(self):
        ahora = time.monotonic()
        if self.interrumpiendo and not self.paro and self.te_oye() and self.boca is not None and self.boca.hablando:
            self._averiguar()
        if self.vigilando and ahora - self.ultimo_dato > 5:      # desconectaste ese micrófono: se abre otra vez, con el que haya
            self.dejar_de_vigilar()
        elif self.vigilando:
            self._revisar_llamada(ahora)
        elif self.hablo and self.voz_oida < self.VOZ_MINIMA and ahora - self.ultimo_sonido > self.ADELANTO:
            self._otra_frase()                                   # fue un ruidito, no tú: sigue esperando
        elif self.hablo and ahora - self.ultimo_sonido > self.SILENCIO_FINAL:
            self.parar()
        elif self.hablo and self.adelanto is None and not self.aprendiendo and ahora - self.ultimo_sonido > self.ADELANTO:
            self.adelanto = self._entender()
        elif self.platicando and not self.hablo:
            if ahora > self.fin or ahora - self.ultimo_dato > 5:
                self.cancelar()
                self.fin_platica.emit()
            self.inicio = ahora                                  # los 25 segundos cuentan desde que hablas
        elif not self.hablo and ahora - self.inicio > self.ESPERA_MAXIMA:
            self.cancelar()
            self.fallo.emit("no_te_oi")
        elif ahora - self.inicio > (self.LARGO_PLATICA if self.platicando else self.DURACION_MAXIMA):
            self.parar()

    def _cerrar_micro(self):
        self.reloj.stop()
        self.oyendo = self.vigilando = self.platicando = False
        self.adelanto = None
        self.nivel_actual = self.hora = 0.0
        if self.fuente is not None:
            self.fuente.stop()
            self.fuente.deleteLater()
        self.fuente = self.dispositivo = None
        self._cerrar_original()

    def _cerrar_original(self):
        if self.original is not None:
            self.original.cerrar()
            self.original = None

    def cancelar(self):
        self._cerrar_micro()
        self.hilo = None                          # lo que esté entendiendo ya no se hace
        self.datos, self.oyo, self.sono = bytearray(), bytearray(), bytearray()
        self.estado.emit("")

    def parar(self):
        """Terminaste de hablar: ahora a entender."""
        if not self.oyendo:
            return
        adelanto = self.adelanto
        self._cerrar_micro()
        if self.aprendiendo:
            self.estado.emit("")
            self.grabado.emit(bytes(self.datos))
            return
        if not self.hablo or len(self.datos) < self.FRECUENCIA:     # menos de medio segundo
            self.estado.emit("")
            self.fallo.emit("no_te_oi")
            return
        self.estado.emit("entendiendo")
        self.hilo = adelanto or self._entender()
        if self.hilo.resultado is not None:       # ya había terminado de entenderte
            self._al_leer(self.hilo)

    def _entender(self):
        hilo = HiloWhisper(bytes(self.datos), self.idioma, self.solo_tu_voz and self.por_llamada, self.callado, self._juntos())      # con el botón, eres tú
        self.hilos.add(hilo)             # (igual que en Voz: guardarlo hasta que termine)
        hilo.listo.connect(self._al_leer)
        hilo.finished.connect(self._soltar_hilo)
        hilo.start()
        return hilo

    def _al_leer(self, hilo):
        if hilo is not self.hilo:                 # era un adelanto: espera a que termines, o ya no sirve
            return
        self.hilo = None
        if hilo.resultado:
            hilo.resultado = self._sin_su_voz(hilo.resultado)
        if hilo.resultado is False:
            self._al_fallar_whisper("whisper")
        elif hilo.ajena or (self.interrumpiendo and hilo.resultado.strip(" .,!¿?") and not self._vale(hilo)):
            self.estado.emit("")
            self._no_eras_tu(1)                  # platicando, cada vez que se distrae cierra el micrófono: con una basta
            if self.dudosa:
                self.dudo.emit()
            elif hilo.ajena and not self.interrumpiendo:
                self.ajeno.emit()
            self.sigue.emit()
        else:
            self.bajitas.clear()
            self._al_entender(hilo.resultado)

    def _al_entender(self, texto):
        self.estado.emit("")
        if self.por_llamada and (OTRO_NOMBRE.search(texto) or MULETILLA.fullmatch(texto)):      # «Oye, Bruno», «Ajá»: no era con él
            self.sigue.emit()
            return
        if texto.strip(" .,!¿?"):
            self.escuchado.emit(texto)
        elif self.por_llamada and not self.repitio and self._abrir_micro():
            self.oyendo = self.repitio = True
            registro.info("Voz: no entendí lo que siguió; escucho otra vez")
            self.estado.emit("escuchando")
            self.repite.emit()
        elif self.por_llamada:
            self.sigue.emit()
        else:
            self.fallo.emit("no_te_oi")

    def _al_fallar_whisper(self, tipo):
        self.estado.emit("")
        self.fallo.emit(tipo)

    def _soltar_hilo(self):
        hilo = self.sender()
        if hilo is not None:
            hilo.wait()
            self.hilos.discard(hilo)
        if hilo is self.hilo:
            self.hilo = None

    def nivel(self):
        return self.nivel_actual if self.oyendo else 0.0


ERRORES_VOZ = {
    "sin_micro": "No encontré un micrófono. Conecta uno e inténtalo otra vez.",
    "sin_permiso": ("Falta el permiso del micrófono. Activa Brooh en Ajustes del Sistema → Privacidad y seguridad → "
                    "Micrófono. ¿No aparece en la lista? Descarga la versión más nueva." if ES_MAC else
                    "Falta el permiso del micrófono. En Configuración → Privacidad y seguridad → Micrófono, activa "
                    "«Acceso al micrófono» y el de las aplicaciones de escritorio."),
    "no_te_oi": "No te escuché. Acércate un poco e inténtalo otra vez.",
    "sin_oido": "Para entenderte necesito descargar el oído: 145 MB. Funciona sin internet.",
    "whisper": "No te entendí. Inténtalo otra vez.",
}


# ======================================================================
#  4. DESCARGAS
# ======================================================================
def _dentro(carpeta, ruta):
    """Un archivo comprimido no debe poder escribir fuera de su carpeta (ataque «zip slip»)."""
    return Path(carpeta).resolve() in (Path(carpeta) / ruta).resolve().parents


class HiloDescargaVoz(QThread):
    avance = Signal(str, float)          # texto, fracción 0..1
    terminado = Signal(bool, str)        # salió bien, mensaje

    def __init__(self, que):
        super().__init__()
        self.que = que                   # "voz", "oido" u "oido_preciso"
        self.parar = False

    def _bajar(self, url, destino, texto, desde=0.0, hasta=1.0, tope=None, seguir=False):
        """seguir=True: si se cortó, continúa donde iba. Solo para lo que después se comprueba completo."""
        temporal = destino.with_name(destino.name + ".parcial")
        tenia = temporal.stat().st_size if seguir and temporal.exists() else 0
        pedido = urllib.request.Request(url, headers={"User-Agent": "Brooh", **({"Range": f"bytes={tenia}-"} if tenia else {})})
        try:
            respuesta = urllib.request.urlopen(pedido, timeout=30)
        except urllib.error.HTTPError as error:
            if error.code == 416:                            # el pedazo guardado no cuadra: la próxima vez, desde cero
                temporal.unlink(missing_ok=True)
            raise
        bajado = tenia if respuesta.status == 206 else 0
        with respuesta, open(temporal, "ab" if bajado else "wb") as archivo:
            total = bajado + int(respuesta.headers.get("Content-Length") or 0)
            while True:
                if self.parar:
                    raise InterruptedError
                trozo = respuesta.read(256 * 1024)
                if not trozo:
                    break
                archivo.write(trozo)
                bajado += len(trozo)
                if tope and bajado > tope:
                    raise ValueError("descarga demasiado grande")
                if total:
                    # los archivos chiquitos (menos de 1 MB) no dicen «0 de 0 MB»: solo «Terminando…»
                    medida = f"{bajado / 1048576:.0f} de {total / 1048576:.0f} MB" if total >= 1048576 else "terminando"
                    self.avance.emit(f"{texto} {medida}", desde + (hasta - desde) * bajado / total)
            if total and bajado < total:                     # se cortó sin avisar
                raise ConnectionError(f"llegaron {bajado} de {total} bytes")
        esperada = HUELLAS.get(destino.name) or HUELLAS.get(f"{destino.parent.name}/{destino.name}")
        if esperada and not coincide_sha256(temporal, esperada):
            temporal.unlink(missing_ok=True)
            raise ValueError(f"huella SHA-256 distinta en {destino.name}")
        temporal.replace(destino)

    def run(self):
        CARPETA_VOZ.mkdir(parents=True, exist_ok=True)
        try:
            if self.que in COMPRIMIDOS:
                url, carpeta, archivos, tope = COMPRIMIDOS[self.que]
                comprimido = CARPETA_VOZ / f"{carpeta.name}.tar.bz2"
                self._bajar(url, comprimido, "Voz:" if self.que == "voz" else "Oído:", 0.0, 0.95, tope=tope)
                self.avance.emit("Preparando", 0.96)
                carpeta.mkdir(exist_ok=True)
                with tarfile.open(comprimido) as archivo:
                    for pieza in archivo:                   # solo lo que Brooh usa, y siempre dentro de su carpeta
                        nombre = Path(pieza.name).name
                        if self.parar:
                            raise InterruptedError
                        if pieza.isfile() and nombre in archivos and pieza.size < tope:
                            parcial = carpeta / (nombre + ".parcial")
                            with archivo.extractfile(pieza) as origen, open(parcial, "wb") as destino:
                                shutil.copyfileobj(origen, destino)
                            parcial.replace(carpeta / nombre)
                comprimido.unlink(missing_ok=True)
                listo = descarga_lista(self.que)
                if listo:
                    borrar_vieja(self.que)
            elif self.que == "mi_voz":
                MODELO_QUIEN.parent.mkdir(exist_ok=True)
                self._bajar(QUIEN_URL, MODELO_QUIEN, "Reconocer tu voz:", tope=60 * 1048576)
                listo = descarga_lista("mi_voz")
            else:
                carpeta = OIDOS[self.que]
                carpeta.mkdir(parents=True, exist_ok=True)
                pesos = {"model.bin": 0.95}
                hecho = 0.0
                for nombre in WHISPER_ARCHIVOS:
                    parte = pesos.get(nombre, 0.0167)
                    self._bajar(WHISPER_URL + nombre, carpeta / nombre, "Oído:", hecho, hecho + parte)
                    hecho += parte
                listo = oido_completo(self.que)
            self.terminado.emit(listo, "Listo." if listo else "Algo no quedó bien. Inténtalo otra vez.")
        except InterruptedError:
            self.terminado.emit(False, "Descarga cancelada.")
        except Exception as error:
            registro.exception("Voz: descarga de %s", self.que)
            sin_red = isinstance(error, (urllib.error.URLError, TimeoutError, ConnectionError))
            self.terminado.emit(False, "No hay internet. Inténtalo más tarde." if sin_red
                                else "No pude terminar la descarga. Inténtalo otra vez.")


def borrar_vieja(que):
    """Lo de antes que Brooh descargó y ya no usa: la voz Piper (85 MB) o el oído Whisper «small» (486 MB)."""
    for carpeta in ("piper", "audios") if que == "voz" else ("whisper-small",):
        shutil.rmtree(CARPETA_VOZ / carpeta, ignore_errors=True)
    if que != "voz":
        return
    for archivo in CARPETA_VOZ.glob("es_MX-*-high.onnx*"):
        archivo.unlink(missing_ok=True)


def borrar_descarga(que):
    if que == "voz":
        _MOTOR_VOZ.clear()
        shutil.rmtree(CARPETA_NATURAL, ignore_errors=True)
    elif que == "mi_voz":                          # sin su modelo, los números de tu voz no sirven: se van también
        _QUIEN.clear()
        olvidar_mi_voz()
        shutil.rmtree(MODELO_QUIEN.parent, ignore_errors=True)
    else:
        _MODELO_WHISPER.clear()
        shutil.rmtree(OIDOS[que], ignore_errors=True)


def tamano_descarga(que):
    carpeta = CARPETA_NATURAL if que == "voz" else MODELO_QUIEN.parent if que == "mi_voz" else OIDOS[que]
    total = sum(r.stat().st_size for r in carpeta.rglob("*") if r.is_file()) if carpeta.is_dir() else 0
    return total
