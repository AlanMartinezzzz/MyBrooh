"""La Agenda por dentro: junta las tareas de tu Libreta con las fechas de tus plataformas (Classroom, Moodle, Canvas...).
(La ventana está en ventana_agenda.py.)

Cada plataforma da un «enlace de calendario» (iCal). Brooh solo lo lee: no entra a tu cuenta, no pide tu contraseña y no
cambia nada allá. Ese enlace abre tu calendario a quien lo tenga, así que se guarda con candado (seguridad.py)."""
import textwrap
import urllib.request
import uuid
from datetime import date, timedelta
from types import SimpleNamespace

from comun import *
from ajustes import *
from utilidades import *
from enfoque import leer_json, escribir_json
from libreta import COLORES_MATERIA, cuando
from seguridad import borrar_clave_segura, direccion_segura, guardar_clave_segura, leer_clave_segura
from PySide6.QtCore import QDate, QDateTime, QObject, QTime, QTimeZone

ARCHIVO_AGENDA = CARPETA_DATOS / "agenda.json"
CADA_CUANTO = 30 * 60                                      # segundos entre una revisión y otra
CALENDARIO_MAXIMO = 5 * 1024 * 1024                        # un calendario de clases pesa mucho menos
EVENTOS_MAXIMOS, CALENDARIOS_MAXIMOS = 1000, 12
DIAS_ATRAS, DIAS_ADELANTE = 30, 400
ERRORES = {"enlace": "Ese enlace no es de un calendario",
           "red": "No pude leerlo. ¿Hay internet?",
           "caducado": "Ese enlace ya no sirve. Copia uno nuevo",
           "candado": "Conéctalo otra vez",
           "repetido": "Ese calendario ya está conectado"}


class NoEsCalendario(Exception):
    """El enlace abrió, pero trae otra cosa."""


# ------------------------------------------------------------------
#  Leer un calendario
# ------------------------------------------------------------------
def limpio(texto, largo=200):
    """Lo que viene de internet, en una línea y sin letras invisibles ni que volteen el texto."""
    texto = re.sub(r"\\([nN,;\\])", lambda m: " " if m[1] in "nN" else m[1], texto)
    return " ".join("".join(c if c.isprintable() else " " if c.isspace() else "" for c in texto).split())[:largo].strip()


def cuando_es(valor, datos):
    """El día y la hora en tu zona: ("2026-12-24", "23:59"), o sin hora si dura todo el día. None si no se entiende."""
    m = re.fullmatch(r"(\d{4})(\d\d)(\d\d)(?:T(\d\d)(\d\d)(\d\d)?(Z?))?", valor.strip())
    if m is None or not QDate(int(m[1]), int(m[2]), int(m[3])).isValid():
        return None
    dia = QDate(int(m[1]), int(m[2]), int(m[3]))
    if m[4] is None:
        return dia.toString(Qt.ISODate), ""
    hora = QTime(int(m[4]), int(m[5]))
    if not hora.isValid():
        return None
    zona = None
    if m[7]:
        zona = QTimeZone(b"UTC")
    elif datos.get("TZID"):
        nombre = datos["TZID"].strip('"').encode("ascii", "ignore")
        zona = QTimeZone(nombre)                           # Qt trae las zonas del mundo; Outlook usa los nombres de Windows
        if not zona.isValid():
            zona = QTimeZone(QTimeZone.windowsIdToDefaultIanaId(nombre) or b"-")
    if zona is not None and zona.isValid():
        local = QDateTime(dia, hora, zona).toLocalTime()
        dia, hora = local.date(), local.time()
    return dia.toString(Qt.ISODate), hora.toString("HH:mm")


def leer_ics(texto, hoy=None):
    """(nombre del calendario, sus eventos). Solo lo cercano a hoy, y sin lo que se repite: son horarios de clase, no entregas."""
    if "BEGIN:VCALENDAR" not in texto[:2000]:
        raise NoEsCalendario
    hoy = hoy or date.today()
    desde, hasta = (hoy - timedelta(days=DIAS_ATRAS)).isoformat(), (hoy + timedelta(days=DIAS_ADELANTE)).isoformat()
    nombre, eventos, evento, dentro = "", {}, None, 0
    for linea in re.sub(r"\r?\n[ \t]", "", texto).splitlines():        # las líneas largas vienen partidas
        cabeza, hay, valor = linea.partition(":")
        while hay and cabeza.count('"') % 2:                 # dos puntos dentro de comillas
            pedazo, hay, valor = valor.partition(":")
            cabeza += ":" + pedazo
        clave, *mas = cabeza.split(";")
        clave = clave.upper()
        if clave == "BEGIN" and valor.upper() == "VEVENT":
            evento, dentro = {}, 0
        elif clave == "BEGIN":
            dentro += 1                                      # la alarma de un evento trae sus propios datos
        elif clave == "END" and valor.upper() != "VEVENT":
            dentro -= 1
        elif clave == "END" and evento is not None:
            es = evento.get("cuando")
            if es and evento.get("titulo") and not evento.get("fuera") and desde <= es[0] <= hasta:
                titulo, materia = evento["titulo"], evento.get("materia", "")
                if not materia and (m := re.fullmatch(r"(.+?) \[([^\[\]]+)\]", titulo)):       # Canvas: «Tarea 1 [QUIM-101]»
                    titulo, materia = m[1], m[2]
                quien = f"{evento.get('uid') or titulo + es[0]}|{evento.get('vez', '')}"[:300]
                eventos[quien] = {"id": quien, "titulo": titulo, "materia": materia, "dia": es[0], "hora": es[1]}
            evento = None
        elif evento is None:
            if clave == "X-WR-CALNAME":
                nombre = limpio(valor, 60)
        elif dentro <= 0:
            if clave == "SUMMARY":
                evento["titulo"] = limpio(valor)
            elif clave == "DTSTART":
                evento["cuando"] = cuando_es(valor, dict(m.split("=", 1) for m in mas if "=" in m))
            elif clave == "CATEGORIES":                     # Moodle pone aquí el nombre del curso
                evento["materia"] = limpio(valor, 60)
            elif clave == "UID":
                evento["uid"] = limpio(valor)
            elif clave == "RECURRENCE-ID":
                evento["vez"] = limpio(valor, 40)
            elif clave == "RRULE" or clave == "STATUS" and valor.strip().upper() == "CANCELLED":
                evento["fuera"] = True
    return nombre, sorted(eventos.values(), key=lambda e: (e["dia"], e["hora"]))[:EVENTOS_MAXIMOS]


def enlace_de_calendario(pegado):
    """El enlace listo para leerlo, o None. Solo https: el enlace es secreto y no debe viajar a la vista."""
    enlace = re.sub(r"^webcals?://", "https://", str(pegado).strip(), flags=re.I)
    return enlace if enlace.lower().startswith("https://") and len(enlace) < 2000 and direccion_segura(enlace) else None


class SoloHttps(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, pedido, archivo, codigo, mensaje, cabeceras, nueva):
        if enlace_de_calendario(nueva) is None:
            raise NoEsCalendario
        return super().redirect_request(pedido, archivo, codigo, mensaje, cabeceras, nueva)


def bajar_calendario(enlace):
    pedido = urllib.request.Request(enlace, headers={"User-Agent": "Brooh/1.0 (desktop assistant)", "Accept": "text/calendar, */*;q=0.5"})
    with urllib.request.build_opener(SoloHttps).open(pedido, timeout=20) as respuesta:
        datos = respuesta.read(CALENDARIO_MAXIMO + 1)
    if len(datos) > CALENDARIO_MAXIMO:
        raise NoEsCalendario
    return datos.decode("utf-8-sig", "replace")


# ------------------------------------------------------------------
#  Juntar todo
# ------------------------------------------------------------------
def juntar(hojas, eventos=(), hechos=()):
    """Todo lo que tiene fecha, en orden. Un evento que ya pasaste a la Libreta sale una vez, con la fecha de la plataforma:
    si tu profesor la cambia, te enteras. Si la cambiaste tú en su hoja, queda la tuya."""
    tareas = [h for h in hojas if h.tipo == "tarea"]
    suyas = {h.datos["agenda"]: h for h in tareas if isinstance(h.datos.get("agenda"), str)}
    todo, con_evento = [], set()
    for e in eventos:
        hoja = suyas.get(e["id"])
        con_evento.add(e["id"])
        tuya = hoja and hoja.datos.get("agenda_dia") == e["dia"] and hoja.datos.get("entrega")
        dia = tuya if isinstance(tuya, str) and QDate.fromString(tuya, Qt.ISODate).isValid() else e["dia"]
        todo.append(SimpleNamespace(titulo=hoja and hoja.titulo or e["titulo"], materia=hoja.materia if hoja else e["materia"] or e["de"],
                                    dia=dia, hora=e["hora"] if dia == e["dia"] else "", hecha=bool(hoja.datos.get("entregada")) if hoja else e["id"] in hechos,
                                    hoja=hoja, evento=e, color=e["color"]))
    for h in tareas:
        dia = h.datos.get("entrega")
        if isinstance(dia, str) and QDate.fromString(dia, Qt.ISODate).isValid() and h.datos.get("agenda") not in con_evento:
            todo.append(SimpleNamespace(titulo=h.titulo or h.materia, materia=h.materia, dia=dia, hora="",
                                        hecha=bool(h.datos.get("entregada")), hoja=h, evento=None, color=None))
    return sorted(todo, key=lambda p: (p.dia, p.hora or "99", p.titulo))


def titulo_corto(titulo, largo=24):
    titulo = titulo.replace("*", "")                         # el * resalta en la burbuja
    return textwrap.shorten(titulo, largo, placeholder="") or titulo[:largo]


def aviso_de_entregas(pendientes, hoy=None):
    """(lo que dice Brooh, lo que abre) si hay algo para hoy o mañana, o None."""
    hoy = hoy or date.today()
    partes, primera = [], None
    for dia, dice in ((hoy, "hoy"), (hoy + timedelta(days=1), "mañana")):
        suyas = [p for p in pendientes if p.dia == dia.isoformat() and not p.hecha]
        if suyas:
            partes.append(f"{dice} *{len(suyas)} más*" if primera else                               # dos renglones: con tres tapa sus ojos
                          f"{dice} *{titulo_corto(suyas[0].titulo)}*" if len(suyas) == 1 else f"{dice} *{len(suyas)} tareas*")
            primera = primera or suyas[0]
    return (f"Para {' y '.join(partes)}. Toca y te llevo", primera) if partes else None


# (nombre, los pasos, qué hacer si no sale). Los nombres de los botones son los de cada plataforma, en diciembre de 2026.
GUIAS = [
    ("Classroom", ["Abre Google Calendar en tu compu, con tu cuenta de la universidad.",
                   "A la izquierda, junto al calendario de tu clase, toca los tres puntos y Configuración y uso compartido.",
                   "Baja a Integrar el calendario y copia la Dirección secreta en formato iCal."],
     "Cada clase tiene su calendario. ¿No sale la dirección secreta? Tu universidad puede tenerla apagada."),
    ("Teams", ["Abre Outlook en internet y toca Configuración, Calendario, Calendarios compartidos.",
               "En Publicar un calendario elige el tuyo, con todos los detalles, y toca Publicar.",
               "Copia el enlace ICS, no el HTML."],
     "Salen las tareas que tu profesor manda al calendario. Tu universidad puede tenerlo apagado."),
    ("Moodle", ["Abre tu Calendario y toca Exportar calendario, abajo.",
                "Elige Todos los eventos, y Recientes y próximos 60 días.",
                "Toca Obtener URL del calendario y cópiala."], "Trae las fechas de todos tus cursos."),
    ("Canvas", ["Abre Calendario, en el menú de la izquierda.",
                "Abajo a la derecha toca Feed del calendario, o Calendar Feed.",
                "Copia el enlace que aparece."], "Trae las fechas de todos tus cursos."),
    ("Blackboard", ["Abre Calendario y toca su Configuración.",
                    "Toca los tres puntos y Compartir calendario.",
                    "Copia el enlace."], "Trae las fechas de todos tus cursos."),
    ("Galileo", ["Busca en tu calendario del GES una opción de exportar o iCal. Si la tiene, copia el enlace.",
                 "Si no la tiene, conecta tu correo @galileo.edu en la herramienta Correo: ahí llegan los avisos.",
                 "Anota la fecha aquí con Tarea nueva."],
     "El manual del GES no menciona un enlace de calendario."),
]


class Agenda(QObject):
    """Tus calendarios conectados. Los lee cada 30 minutos en otro hilo y los guarda, para verlos también sin internet."""
    llego = Signal(object)                                   # lo que trajo el hilo
    cambio = Signal()                                        # la ventana se vuelve a dibujar

    def __init__(self, brooh):
        super().__init__(brooh)
        self.brooh = brooh
        datos = leer_json(ARCHIVO_AGENDA, {})
        datos = datos if isinstance(datos, dict) else {}
        lista = lambda nombre: datos.get(nombre) if isinstance(datos.get(nombre), list) else []
        texto = lambda d, *campos: isinstance(d, dict) and all(isinstance(d.get(c), str) for c in campos)
        self.calendarios = [c for c in lista("calendarios") if texto(c, "id", "nombre", "enlace", "color") and isinstance(c.get("eventos"), list)]
        for c in self.calendarios:
            c["eventos"] = [e for e in c["eventos"] if texto(e, "id", "titulo", "materia", "dia", "hora")]
        self.hechos = [h for h in lista("hechos") if isinstance(h, str)]
        self.nuevas = [e for e in lista("nuevas") if texto(e, "id", "titulo", "dia")]        # lo que falta contarte
        self.estado, self.leyendo = "", False
        self.ultima_vez = None
        self.llego.connect(self.al_llegar)

    def guardar(self):
        return escribir_json(ARCHIVO_AGENDA, {"calendarios": self.calendarios, "hechos": self.hechos[-2000:], "nuevas": self.nuevas[-200:]})

    def eventos(self):
        return [{**e, "id": f"{c['id']}/{e['id']}", "color": c["color"], "de": c["nombre"]} for c in self.calendarios for e in c["eventos"]]

    def marcar(self, evento, hecho):
        self.hechos = [h for h in self.hechos if h != evento["id"]] + ([evento["id"]] if hecho else [])
        self.guardar()

    # ---------- conectar y quitar ----------
    def conectar(self, pegado, nombre=""):
        enlace = enlace_de_calendario(pegado)
        if enlace is None:
            self.estado = ERRORES["enlace"]
        elif len(self.calendarios) >= CALENDARIOS_MAXIMOS:
            self.estado = f"Son {CALENDARIOS_MAXIMOS} calendarios como máximo"
        elif self.leyendo:
            self.estado = "Espera un momento y prueba otra vez"
        else:
            self.estado, self.leyendo = "Leyendo tu calendario", True
            threading.Thread(target=self.trabajar, args=(self.guardados(), enlace, nombre), daemon=True).start()
        self.cambio.emit()

    def quitar(self, cual):
        self.calendarios = [c for c in self.calendarios if c["id"] != cual]
        self.hechos = [h for h in self.hechos if not h.startswith(cual + "/")]
        self.nuevas = [e for e in self.nuevas if not e["id"].startswith(cual + "/")]
        threading.Thread(target=borrar_clave_segura, args=(self.servicio(cual),), daemon=True).start()
        self.estado = ""
        self.guardar()
        self.cambio.emit()

    @staticmethod
    def servicio(cual):
        return f"Brooh Agenda {cual}"                        # el nombre de su enlace en el Llavero de Mac

    # ---------- leer ----------
    def guardados(self):
        return [(c["id"], c["enlace"]) for c in self.calendarios]

    def paso(self):
        if self.calendarios and not self.leyendo and (self.ultima_vez is None or time.monotonic() - self.ultima_vez > CADA_CUANTO):
            self.revisar()

    def revisar(self):
        if self.leyendo or not self.calendarios:
            return
        self.leyendo = True
        threading.Thread(target=self.trabajar, args=(self.guardados(),), daemon=True).start()

    def trabajar(self, guardados, nuevo=None, nombre=""):
        """(En un hilo) Lee los que ya tienes, o el que acabas de pegar."""
        salen = []
        for cual, enlace in [(None, nuevo)] if nuevo else guardados:
            try:
                abierto = enlace if nuevo else leer_clave_segura(enlace, self.servicio(cual))
                if not abierto or nuevo and any(leer_clave_segura(e, self.servicio(c)) == nuevo for c, e in guardados):
                    salen.append((cual, "repetido" if nuevo else "candado", None))
                    continue
                suyo, eventos = leer_ics(bajar_calendario(abierto))
                salen.append((cual, None, (suyo, eventos)))
            except NoEsCalendario:
                salen.append((cual, "enlace", None))
            except Exception as error:                       # solo el tipo: el texto podría traer tu enlace
                registro.warning("Agenda: no pude leer un calendario (%s)", type(error).__name__)
                salen.append((cual, "caducado" if getattr(error, "code", 0) in (401, 403, 404, 410) else "red", None))
        try:
            self.llego.emit((salen, nuevo, nombre))
        except RuntimeError:                                 # Brooh se estaba cerrando
            pass

    def al_llegar(self, trajo):
        salen, nuevo, nombre = trajo
        self.leyendo = False
        if nuevo:
            _, error, datos = salen[0]
            self.estado = ERRORES[error] if error else self.agregar(nuevo, datos[0] or nombre or "Calendario", datos[1])
        else:
            self.ultima_vez = time.monotonic()
            hoy = date.today().isoformat()
            for c in self.calendarios:
                error, datos = next(((e, d) for cual, e, d in salen if cual == c["id"]), ("", None))
                if error is None:
                    antes = {e["id"] for e in c["eventos"]}
                    self.nuevas += [{**e, "id": f"{c['id']}/{e['id']}"} for e in datos[1] if e["id"] not in antes and e["dia"] >= hoy]
                    c["eventos"] = datos[1]
                c["error"] = ERRORES.get(error, "") if error != "red" else ""      # sin internet se ve lo último: no es un problema
            self.guardar()
        self.cambio.emit()

    def agregar(self, enlace, nombre, eventos):
        cual = uuid.uuid4().hex[:12]
        try:
            candado = guardar_clave_segura(enlace, self.servicio(cual))
        except Exception as error:
            registro.warning("Agenda: no pude guardar el enlace (%s)", type(error).__name__)
            return "No pude guardar el enlace"
        usados = {c["color"] for c in self.calendarios}
        color = next((c for c in COLORES_MATERIA if c not in usados), COLORES_MATERIA[len(self.calendarios) % len(COLORES_MATERIA)])
        self.calendarios.append({"id": cual, "nombre": nombre, "enlace": candado, "color": color, "eventos": eventos})
        self.guardar()
        hoy = date.today().isoformat()
        faltan = sum(e["dia"] >= hoy for e in eventos)
        return f"Conectado. {faltan} fecha{'s' * (faltan != 1)} por venir" if faltan else "Conectado. Aún no trae fechas por venir"

    def aviso_de_nuevas(self):
        """(lo que dice Brooh, el día) de lo que apareció en tus plataformas, o None. Se dice una sola vez."""
        vivas = {e["id"] for e in self.eventos()}
        nuevas = sorted((e for e in self.nuevas if e["id"] in vivas and e["dia"] >= date.today().isoformat()), key=lambda e: e["dia"])
        if not self.nuevas:
            return None
        self.nuevas = []
        self.guardar()
        if not nuevas:
            return None
        if len(nuevas) > 1:
            return f"Hay *{len(nuevas)} fechas nuevas* en tu Agenda. Toca y te llevo", nuevas[0]["dia"]
        dice = cuando(nuevas[0]["dia"])
        return f"Nuevo: *{titulo_corto(nuevas[0]['titulo'])}* {dice[:1].lower()}{dice[1:]}. Toca y te llevo", nuevas[0]["dia"]
