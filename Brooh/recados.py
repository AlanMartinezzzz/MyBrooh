"""Lo que Brooh entiende sin preguntarle al cerebro: fechas y horas dichas como hablamos, recados («anota que…», «avísame en…»), lo que
cuentas de ti y lo que platicaron otro día. Aquí no hay ventanas ni cerebro: por eso funciona igual con cualquier modelo."""
import re
import unicodedata
from datetime import date, datetime, timedelta

from brooh_acciones import NUMERO, _valor, sacar_duracion

DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")


def plano(texto):
    """Sin acentos ni mayúsculas, pero con las mismas letras: lo que se encuentra aquí se puede cortar del original."""
    return "".join(unicodedata.normalize("NFD", c)[0].lower()[:1] or c for c in texto)


# ---------- fechas y horas ----------
_DIA = "|".join(plano(d) for d in DIAS)
_MES = "|".join(MESES)
_CERCA = r"(?:(?:para|el|la|este|esta|proximo|proxima|dia|de|a mas tardar)\s+)*"
FECHA = re.compile(rf"\b{_CERCA}(?:(?P<pasado>pasado manana)|(?P<manana>manana(?!s))|(?P<hoy>hoy)|(?P<en>(?:en|dentro de) (?P<n>{NUMERO}) (?P<u>dias?|semanas?))"
                   rf"|(?P<semana>{_DIA})(?P<otra> (?:de la (?:proxima|otra) semana|que viene|que entra))?"
                   rf"|(?P<num>\d{{1,2}}) de (?P<mes>{_MES})(?: (?:de|del) (?P<anio>20\d\d))?|(?P<solo>(?<=el )\d{{1,2}}(?= *$| *[,.])))\b")
HORA = re.compile(rf"\b(?:a|para|desde)? ?(?:las?|al) (?P<h>{NUMERO})(?::(?P<m>\d\d)| y (?P<media>media|cuarto)| en punto)?"
                  r"(?: ?(?:hrs|horas))?(?: ?(?P<parte>de la (?:manana|tarde|noche|madrugada)|[ap]\.? ?m\b\.?|del dia))?"
                  r"|\b(?:al?|para el) (?P<medio>mediodia|medio dia)\b|\b(?:a|para) (?:la )?(?P<cero>medianoche|media noche)\b")


def _sin(texto, encontrado):
    return " ".join((texto[:encontrado.start()] + " " + texto[encontrado.end():]).split())


def sacar_dia(texto, hoy=None):
    """«el ensayo para el viernes» → (la fecha, «el ensayo»). Sin fecha: (None, el mismo texto)."""
    hoy = hoy or date.today()
    # «de la mañana» es una hora, no el día siguiente
    m = next((x for x in FECHA.finditer(plano(texto)) if not (x["manana"] and re.search(r"\b(?:de|por|en) la $", plano(texto)[:x.start("manana")]))), None)
    if m is None:
        return None, texto
    try:
        if m["pasado"] or m["manana"] or m["hoy"]:
            dia = hoy + timedelta(2 if m["pasado"] else 1 if m["manana"] else 0)
        elif m["en"]:
            dia = hoy + timedelta(int(_valor(m["n"])) * (7 if m["u"].startswith("semana") else 1))
        elif m["semana"]:
            faltan = (_DIA.split("|").index(m["semana"]) - hoy.weekday()) % 7 or 7
            dia = hoy + timedelta(faltan + (7 if m["otra"] and faltan < 7 - hoy.weekday() else 0))
        else:
            numero, mes = int(m["num"] or m["solo"]), MESES.index(m["mes"]) + 1 if m["mes"] else hoy.month
            dia = date(int(m["anio"] or hoy.year), mes, numero)
            if dia < hoy and not m["anio"]:                       # «el 5 de enero», dicho en diciembre, es el que viene
                dia = date(hoy.year + 1, mes, numero) if m["mes"] else date(hoy.year + (mes == 12), mes % 12 + 1, numero)
    except (ValueError, OverflowError):
        return None, texto
    return dia, _sin(texto, m)


def sacar_hora(texto):
    """«a las 7 y media de la tarde» → ((19, 30, True), lo demás). El tercero: ¿dijo si es de la mañana o de la tarde?"""
    m = HORA.search(plano(texto))
    if m is None:
        return None, texto
    if m["medio"] or m["cero"]:
        return (12 if m["medio"] else 0, 0, True), _sin(texto, m)
    hora, minuto = int(_valor(m["h"])), int(m["m"] or {"media": 30, "cuarto": 15}.get(m["media"], 0))
    parte = (m["parte"] or "").replace(".", "").replace(" ", "")
    if hora > 23 or minuto > 59:
        return None, texto
    if hora < 12 and re.search(r"tarde|noche|^pm", parte):
        hora += 12
    elif hora == 12 and re.search(r"noche|madrugada|^am", parte):
        hora = 0
    return (hora, minuto, bool(parte) or hora > 12 or bool(m["m"] and m["h"].startswith("0"))), _sin(texto, m)


def sacar_momento(texto, ahora=None):
    """Cuándo hay que avisar: «en 10 minutos», «mañana a las 7». Devuelve (la fecha con hora o None, lo demás)."""
    ahora = ahora or datetime.now()
    m = re.search(rf"\b(?:en|dentro de|de) (?P<s>{NUMERO}) segundos\b", plano(texto))
    if m:
        return ahora + timedelta(seconds=_valor(m["s"])), _sin(texto, m)
    minutos, resto = sacar_duracion(texto)
    if minutos:
        return ahora + timedelta(minutes=minutos), re.sub(r"\s+", " ", re.sub(r"\b(?:en|dentro de|de)(?=\s*$|\s{2,}|\s+(?:que|para|a|de)\b)", "", resto, flags=re.I)).strip()
    hora, resto = sacar_hora(texto)
    dia, resto = sacar_dia(resto, ahora.date())
    if hora is None:
        return None, texto
    momento = datetime(*(dia or ahora.date()).timetuple()[:3], hora[0], hora[1])
    if not hora[2] and momento <= ahora and hora[0] < 12 and (dia is None or dia == ahora.date()):
        momento += timedelta(hours=12)                            # «a las 7», dicho a mediodía, son las 7 de la noche
    if dia is None and momento <= ahora:
        momento += timedelta(days=1)
    return (momento if momento > ahora else None), resto


def dia_bonito(dia, hoy=None):
    """«mañana», «el jueves», «el 14 de febrero»."""
    faltan = (dia - (hoy or date.today())).days
    if 0 <= faltan < 2:
        return ("hoy", "mañana")[faltan]
    return f"el {DIAS[dia.weekday()]}" if 0 < faltan < 7 else f"el {dia.day} de {MESES[dia.month - 1]}"


def hora_bonita(hora, minuto, seguro=True):
    """seguro=False: no dijo si es de la mañana o de la tarde, y no se inventa."""
    return f"{'a la' if hora in (1, 13) else 'a las'} {hora % 12 or 12}:{minuto:02d}" + \
        ("" if not seguro else " de la mañana" if hora < 12 else " de la tarde" if hora < 19 else " de la noche")


# ---------- recados: «anota que…», «avísame en…» ----------
_PIDE = r"(?:(?:oye|brooh|por favor|porfa|porfis|ok|bueno|puedes|podrias|me puedes|quiero que(?: me)?|necesito que(?: me)?)[ ,]+)*"
_FUE_AVISO = re.compile(rf"^{_PIDE}(?:recuerdame|recordarme|me recuerdas?|recuerdes|(?:que )?no (?:quiero que |vaya a |dejes que )?(?:se )?me (?:vaya a )?(?:olvide|olvidar|deje olvidar|dejes olvidar)|avisame|avisarme|me avisas?|avises|despiertame|remind me|"
                        r"(?:pon|ponme|poner|crea|activa|haz|hazme|programa|set)(?: a| an)?(?: un| una| el| la)? ?(?:nuevo |nueva )?(?:alarma|temporizador|cronometro|timer|recordatorio|aviso|alarm))\b[ ,:]*")
_FUE_NOTA = re.compile(rf"^{_PIDE}(?:anota(?:me|lo)?|anotar|anotes|apunta(?:me|lo)?|apuntar|apuntes|agrega(?:me)?|agregar|agendame|agenda|registra|recuerdame|guarda)\b[ ,:]*")
_TAREA = re.compile(r"\b(?:tareas?|entreg\w+|exam\w+|ensayo|proyecto|exposicion|parcial|quiz|laboratorio|practica|reporte|investigacion|presentacion|leer|estudiar|resumen|trabajo|ejercicios?)\b")
_RELLENO = re.compile(r"^(?:que|por favor|porfa|tarea|de|para|a|sobre|en|un|una|cuando sean?|la tarea|una tarea|como tarea|en (?:mi|la) (?:agenda|libreta))\b[ ,:]*|^[ ,.:;]+")
_TENGO = re.compile(r"^(?:tengo|hay|voy a tener|debo|me toca|es|tengo que|hay que)\b(?: que| un| una| el| la)? *|^entreg(?:o|ar|amos) (?:el |la |un |una |mi )?")


def _limpiar(texto, patrones):
    antes = None
    while antes != texto:
        antes = texto
        for patron in patrones:
            m = patron.match(plano(texto))
            if m:
                texto = texto[m.end():]
    return re.sub(r"(?:\s+(?:para|el|la|a|de|en|y|que|es|son|por|porfa|por favor))+$", "", texto.strip(" ,.;:¿?¡!"), flags=re.I).strip(" ,.;:")


def recado(texto, ahora=None):
    """Lo que pides anotar o que te avise. Devuelve un dict para quien lo guarda, o None:
    {"cual": "aviso", "cuando", "texto"} · {"cual": "tarea", "titulo", "materia", "dia"} · {"cual": "falta", "que": lo que falta decir}."""
    ahora = ahora or datetime.now()
    texto = " ".join(texto.split())
    dicho = plano(re.sub(r"[¿¡]", " ", texto))
    if len(texto) > 240 or re.search(r"\brecuerdame (?:como|que es|que son|cual|quien|por que|donde|la formula|el tema)\b", dicho):
        return None                                               # «recuérdame cómo se deriva» es una pregunta
    aviso, nota = _FUE_AVISO.match(dicho), _FUE_NOTA.match(dicho)
    if aviso is None and nota is None:
        return None
    resto = texto[(aviso or nota).end():]
    if aviso and not re.match(r"que\b.*\b(?:exam|entreg|parcial|exposicion)", plano(resto)):
        if re.search(r"\b(?:tod[oa]s l[oa]s|cada) (?:dias?|noches?|mananas?|tardes?|semanas?|horas?|\d+|" + _DIA + r")", plano(resto)):
            return {"cual": "falta", "que": "repetir"}
        momento, que = sacar_momento(resto, ahora)
        if momento:
            return {"cual": "aviso", "cuando": momento.isoformat(timespec="seconds"), "texto": _limpiar(que, (_RELLENO,))[:120]}
        if sacar_dia(resto, ahora.date())[0] is None:
            return {"cual": "falta", "que": "momento"} if len(resto.split()) < 12 else None
    dia, que = sacar_dia(resto, ahora.date())
    if dia is None:
        return {"cual": "falta", "que": "dia"} if nota and _TAREA.search(plano(resto)) and len(resto.split()) < 14 else None
    hora, que = sacar_hora(que)
    que = _limpiar(que, (_RELLENO, _TENGO))
    if not que:
        return {"cual": "falta", "que": "titulo"}
    materia = re.search(r"\b(?:de|para) (?:la clase de |la materia de |la clase |mi clase de )?(?P<m>[^\W\d_][\w ]{2,28})$", que)
    if hora:
        que += f", {hora_bonita(*hora)}"
    return {"cual": "tarea", "titulo": (que[0].upper() + que[1:])[:200], "dia": dia.isoformat(), "materia": materia["m"].strip().capitalize() if materia else ""}


def es_aviso(a):
    """El archivo de ajustes pudo dañarse o editarse a mano."""
    try:
        return len(a) == 3 and isinstance(a[1], str) and bool(datetime.fromisoformat(a[0]))
    except (TypeError, ValueError):
        return False


_QUE_TENGO = re.compile(r"^(?:(?:oye|y|dime|a ver|que|cuales|cuantas|cuantos|son|mis|cosas|tareas?|entregas?|pendientes?|examenes|examen|tengo|hay|debo|me|toca|falta|hacer|entregar|estudiar|"
                        r"para|el|la|de|en|algo|alguna|algun) ?)+(?P<c>hoy|manana|pasado manana|esta semana|semana|" + _DIA + r")?$")
_PROXIMO = re.compile(r"^(?:oye |y |dime )*(?:cuando (?:es|tengo|toca|hay|entrego)|para cuando es) (?:mi |el |la |un )?(?:proxim[oa] |siguiente )?(?P<que>.{3,60})$")


def pregunta_pendientes(texto):
    """«¿qué tengo para mañana?», «¿cuándo es mi examen de física?» → qué buscar en tus tareas, o None."""
    dicho = " ".join(re.sub(r"[^\w ]", " ", plano(texto)).split())
    m = _QUE_TENGO.match(dicho)
    if m and re.search(r"\btengo\b|\bdebo\b|\btoca\b|\bhay\b", dicho) and (m["c"] or re.search(r"\b(?:tareas|entregas|pendientes?|examenes|entregar|estudiar)\b", dicho)):
        return {"cual": "pendientes", "cuando": m["c"] or ""}
    m = _PROXIMO.match(dicho)
    return {"cual": "pendientes", "busca": m["que"]} if m and _TAREA.search(m["que"]) else None


def lo_que_toca(pendientes, pedido, hoy=None):
    """La respuesta a pregunta_pendientes. pendientes: [(título, materia, día)] en orden, sin las entregadas."""
    hoy = hoy or date.today()
    dice = lambda p: p[0] + (f", de {p[1]}" if p[1] and p[1] != "Mis tareas" and plano(p[1]) not in plano(p[0]) else "")
    if pedido.get("busca"):
        palabras = raices(pedido["busca"]) - {"tarea"}
        p = next((p for p in pendientes if p[2] >= hoy.isoformat() and palabras <= raices(f"{p[0]} {p[1]}")), None)
        return f"{dice(p)}: es {dia_bonito(date.fromisoformat(p[2]), hoy)}." if p else ""         # "" : lo contesta la memoria
    cual = pedido.get("cuando", "")
    if cual in ("", "semana", "esta semana"):
        desde, hasta, cuando = hoy, hoy + timedelta(7 if cual else 60), "en los próximos días" if cual else "por ahora"
    else:
        desde = hasta = sacar_dia(cual, hoy)[0]
        cuando = "para " + dia_bonito(desde, hoy)
    suyas = [p for p in sorted(pendientes, key=lambda p: p[2]) if desde.isoformat() <= p[2] <= hasta.isoformat()]
    if not suyas:
        return f"No tienes nada anotado {cuando}."
    lista = [dice(p) if desde == hasta else f"{dia_bonito(date.fromisoformat(p[2]), hoy)}, {p[0]}" for p in suyas[:4]]
    junto = "; ".join(lista[:-1]) + (" y " if desde == hasta else "; y ") + lista[-1] if len(lista) > 1 else lista[0]
    mas = f". Y {len(suyas) - 4} más en tu Agenda" if len(suyas) > 4 else ""
    return (f"{cuando.capitalize()} tienes: " if desde == hasta else "Lo que sigue: ") + junto + mas + "."


# ---------- cuentas con fechas ----------
_FIESTAS = {"navidad": (12, 25), "nochebuena": (12, 24), "ano nuevo": (1, 1), "san valentin": (2, 14), "halloween": (10, 31), "dia de muertos": (11, 2)}


def cuenta_de_dias(texto, hoy=None):
    """«¿qué día es mañana?», «¿cuántos días faltan para Navidad?»: un cerebro pequeño cuenta mal los días."""
    hoy = hoy or date.today()
    dicho = " ".join(re.sub(r"[^\w ]", " ", plano(texto)).split())
    m = re.fullmatch(r"(?:que dia|en que dia|que fecha) (?:es|cae|sera) (?P<d>.{3,30})|cuant[oa]s? (?:dias )?(?:falta|faltan|queda|quedan)(?: dias)? para (?P<f>.{3,30})", dicho)
    if m is None:
        return None
    cual = re.sub(r"^(?:el |la |que llegue )", "", m["f"] or m["d"])
    if cual in _FIESTAS:
        mes, numero = _FIESTAS[cual]
        dia = date(hoy.year + (date(hoy.year, mes, numero) < hoy), mes, numero)
    else:
        dia, resto = sacar_dia("el " + cual, hoy)
        if dia is None or resto.strip():
            return None
    faltan, bonito = (dia - hoy).days, f"{DIAS[dia.weekday()]} {dia.day} de {MESES[dia.month - 1]}"
    if m["d"]:
        return f"Es {bonito}."
    return "¡Es hoy!" if faltan == 0 else f"{'Falta' if faltan == 1 else 'Faltan'} {faltan} {'día' if faltan == 1 else 'días'}. Cae en {bonito}."


# ---------- lo que cuentas de ti ----------
_FIN = r"(?=$|[.,;!\n]| (?:y|pero|porque|aunque|asi que|entonces|por eso|me puedes|puedes|ayudame) )"
_COSA = r"(?P<x>[^.,;!\n?]{2,60}?)" + _FIN
_NOMBRE = r"(?P<x>[a-z]{2,20})\b"
# (clave: lo nuevo reemplaza a lo viejo, cómo se dice, cómo se guarda)
HECHOS = [(clave, re.compile(patron), frase) for clave, patron, frase in (
    ("nombre", rf"\b(?:me llamo|mi nombre es|llamame|puedes decirme|my name is|call me) {_NOMBRE}", "Se llama {x}"),
    ("estudios", rf"\b(?:estudio|soy estudiante de|mi carrera es|estoy en la carrera de|voy en la carrera de|i study)(?: la carrera de)? (?!para\b|con\b|en la\b|en las\b|en mi\b|mucho|poco|mejor|mas\b|los\b|las\b|de noche|de dia|hoy|manana|much|for\b){_COSA}", "Estudia {x}"),
    ("escuela", rf"\b(?:estudio en|voy en|voy a) (?P<x>(?:la )?(?:universidad|unam|ipn|tec|uvg|uam|prepa|instituto|politecnico|facultad)[^.,;!\n?]{{0,50}}?){_FIN}", "Va en {x}"),
    ("semestre", rf"\bvoy en (?:el )?(?P<x>[\w ]{{2,20}}(?:semestre|cuatrimestre|trimestre|ano))\b", "Va en {x}"),
    ("lugar", rf"\b(?:vivo en|i live in) (?!la casa|una casa|un depa|casa\b){_COSA}", "Vive en {x}"),
    ("trabajo", rf"\b(?P<x>trabajo (?:en|de|como) [^.,;!\n?]{{2,50}}?){_FIN}", "{x}"),
    ("cumple", rf"\bmi cumple(?:anos)? es (?:el )?{_COSA}", "Su cumpleaños es el {x}"),
    ("{a}", rf"\bmi (?P<a>[a-z ]{{3,24}}? (?:favorit[oa]|preferid[oa])) (?:es|son) {_COSA}", "Su {a} es {x}"),
    ("mi {a}", rf"\bmi (?P<a>(?:mama|papa|herman[oa]|novi[oa]|espos[oa]|hij[oa]|perr[oa]|gat[oa]|mascota|mejor amig[oa]|amig[oa]|jef[ea]|profe(?:sora?)?|maestr[oa])(?: de [a-z ]{{3,25}}?)?) se llama (?P<x>[a-z]{{2,20}}(?: [a-z]{{2,20}})?){_FIN}", "{A} se llama {x}"),
    ("gusto {x}", rf"\b(?<!no )(?:me gustan?|me encantan?|amo|soy fan de|i (?:like|love)) (?!que\b|cuando\b|como\b|esa?\b|eso\b|esto\b|esta\b|este\b|alguien|un[oa]? \w+ de mi|tu\b|la idea|mas\b|it\b|this\b|that\b|you\b){_COSA}", "Le gusta: {x}"),
    ("gusto {x}", rf"\b(?:no me gustan?|odio|detesto|no soporto|me chocan?|i hate) (?!que\b|cuando\b|como\b|esa?\b|eso\b|esto\b|esta\b|este\b|mi vida|a mi\b|it\b|this\b|you\b){_COSA}", "No le gusta: {x}"),
    ("prefiere", rf"\b(?:prefiero(?: que me)?|explicame siempre|contestame siempre) (?!no\b|que no\b|el\b|la\b|ese\b|esa\b|otro\b|otra\b){_COSA}", "Prefiere {x}"),
)]
EVENTO = re.compile(r"\bmi (?P<a>(?:examen|parcial|final|exposicion|entrega|presentacion|clase|cita|junta|partido|viaje|proyecto|ensayo|quiz)(?: (?:de|con|en) [\w ]{2,30}?)?) (?:es|son|sera|toca|empieza|lo tengo|la tengo) (?P<x>[^.;!\n?]{3,50})")
# De esto no aprende solo: salud, dinero, contraseñas y lo que duele. Si quieres que lo recuerde, se lo pides
DELICADO = re.compile(r"\b(?:contrasena|clave|password|pin|tarjeta|cuenta|curp|rfc|seguro social|dinero|deudas?|sueldo|gano|enferm\w+|diabet\w+|medicin\w+|pastill\w+|alergi\w+|alergic[oa]|"
                      r"embaraz\w+|depres\w+|ansiedad|terapia|psicolog\w+|psiquiat\w+|drogas?|alcohol|religion|partido politico|vot[eo]|gay|lesbiana|bisexual|trans|arrest\w+|morir\w*|suicid\w+)\b")
_NO_ES_NOMBRE = {"mucho", "poco", "bien", "mal", "la", "el", "una", "un", "asi", "como", "por", "cuando", "luego", "despues", "manana", "atencion"}


def hechos_de(texto, hoy=None):
    """[(clave, frase, hasta cuándo sirve o "")] con lo que cuentas de ti en ese mensaje. De una pregunta no aprende."""
    dicho, hallados = plano(texto), []
    if len(texto) > 400 or "?" in texto or DELICADO.search(dicho) or re.match(r"[¿¡ ]*(?:que|como|cual|cuando|donde|quien|cuant|por que|si\b(?!,)|traduce|corrige|escribe|resume|imagina|haz|di\b)", dicho):
        return []
    for clave, patron, frase in HECHOS:
        for m in patron.finditer(dicho):
            x = texto[m.start("x"):m.end("x")].strip()
            a = texto[m.start("a"):m.end("a")].strip().lower() if "a" in m.groupdict() else ""
            if clave in ("nombre", "mi {a}") and plano(x).split()[0] in _NO_ES_NOMBRE:
                continue
            x = x[:1].upper() + x[1:] if clave == "nombre" else x
            hallados.append((clave.format(a=plano(a), x=plano(x)), frase.format(x=x, a=a, A=f"Su {a}"), ""))
    for m in EVENTO.finditer(dicho):
        cuando = texto[m.start("x"):m.end("x")]
        dia, resto = sacar_dia(cuando, hoy)
        if dia:                                                    # «el jueves» se guarda con su fecha: en una semana ya no sería el mismo
            hora, _ = sacar_hora(resto)
            que = texto[m.start("a"):m.end("a")].strip()
            hallados.append((f"evento {plano(que)}", f"Su {que} es el {DIAS[dia.weekday()]} {dia.day} de {MESES[dia.month - 1]}"
                             + (f" {hora_bonita(*hora)}" if hora else ""), dia.isoformat()))
    return hallados


# ---------- acordarse ----------
_COMUNES = set("para como cuando donde quien porque sobre tambien pero esto esta este esos esas ellos algo nada todo todos cual cuales tengo tienes tiene hacer hace "
               "puedes puede quiero quieres dime dice dijiste dije hablamos recuerdas acuerdas acuerdate vez pasada ayer antes otro dia platicamos conte platique oye "
               "hago haces brooh bien solo eres estoy estas estan seria aquel aquello misma mismo hola gracias favor what when where about that this with have".split())
DE_ANTES = re.compile(r"\b(?:la (?:vez|semana) pasada|la otra vez|el otro dia|ayer|antier|hablamos|platicamos|estabamos|te (?:dije|conte|platique|pregunte|pedi|habia dicho)|te acuerdas|acuerdas|"
                      r"me (?:dijiste|explicaste|contaste|recomendaste)|quedamos|last time|yesterday|we talked|i told you|do you remember)\b")
DE_MI = re.compile(r"\b(?:mis?|me|yo|conmigo|soy|tengo|estudio|vivo|my|me|i)\b")


def raices(texto):
    return {p[:5] for p in re.findall(r"[a-z0-9]{3,}", plano(texto)) if p not in _COMUNES}


def buscar_en_charlas(pregunta, conversaciones, actual=None, cuantos=2):
    """Los pedazos de otras conversaciones que hablan de lo mismo: [(fecha, lo que dijiste, lo que contestó)]."""
    busca = raices(pregunta)
    if not busca:
        return []
    pares, veces = [], {}
    for c in conversaciones:
        mensajes = c["mensajes"][:-12] if c is actual else c["mensajes"]        # lo reciente de esta charla ya lo ve el cerebro
        for tu, el in zip(mensajes, mensajes[1:] + [{"rol": "", "texto": ""}]):
            if tu["rol"] != "tu":
                continue
            suyas = raices(tu["texto"][:400] + " " + (el["texto"][:400] if el["rol"] == "brooh" else ""))
            pares.append((suyas, tu, el))
            for r in busca & suyas:
                veces[r] = veces.get(r, 0) + 1
    puntos = sorted(((sum(1 / veces[r] for r in busca & suyas) + len(busca & suyas) / len(busca), i) for i, (suyas, _, _) in enumerate(pares) if busca & suyas), reverse=True)
    return [(pares[i][1].get("hora", "")[:10], " ".join(pares[i][1]["texto"].split())[:160], " ".join(pares[i][2]["texto"].split())[:220] if pares[i][2]["rol"] == "brooh" else "")
            for _, i in puntos[:cuantos]]


# ---------- ¿era para Brooh? ----------
_QUIEN = r"(?:ma|pa|mama|papa|mami|papi|amor|mi amor|hijo|hija|abuel[oa]|ti[oa]|profe|maestr[oa]|senor|senora)"
_OTRA_PERSONA = re.compile(rf"^(?:(?:(?:si|no|ya|ok|okay|espera|ahorita|perdon|voy)[ ,]+){{1,3}}{_QUIEN}\b(?! (?:de|del|que|se|es|me)\b)|{_QUIEN} ?,)(?!.*\bbrooh\b)")
_DE_LA_TELE = re.compile(r"\b(?:suscribete|suscribanse|dale like|activa la campanita|no se pierda|volvemos despues|subtitulos (?:por|realizados)|gracias por ver)\b")
# cuando ya vienen platicando, esto siempre sigue el tema: aunque suelto no diga nada
SIGUE = re.compile(r"^(?:y|e|ok|pero|entonces|o sea|osea|mas|otr[oa]|explica\w*|sigue|continua|dame|por que|como|si|no|cual|cuando|donde|quien|a ver|gracias)\b")


def no_era_para_mi(texto):
    dicho = plano(texto).strip(" ¿¡")
    return bool(_OTRA_PERSONA.match(re.sub(r"[^\w ,]", " ", dicho)) or _DE_LA_TELE.search(dicho)) and len(dicho.split()) < 16


_SIGLAS = set("html css pdf sql php xml jpg png tv pc rgb dns tcp http https str vs km cm kg mm ml tmb pq xq dm bn grx jsjs jsjsjs mmm hmm".split())


def son_letras_al_azar(texto):
    """«xk dsa jjh», «asdfgh»: casi ninguna palabra se puede pronunciar."""
    palabras = [p for p in re.findall(r"[a-zñ]+", plano(texto)) if len(p) > 1 and p not in _SIGLAS]
    raras = [p for p in palabras if (not re.search(r"[aeiouy]", p) or re.search(r"[^aeiouy]{5}|(?:asd|qwe|zxc|sdf|dfg|jkl)", p))]
    return sum(map(len, palabras)) > 4 and not re.search(r"[\d=+*/^{}<>_]", texto) and len(raras) >= 0.6 * len(palabras) and len(palabras) < 12 and not texto.isupper()
