"""La Libreta por dentro: materias, temas y hojas guardadas en tus Documentos, y cómo adivina dónde va una tarea.
(La ventana está en ventana_libreta.py.)

Todo son carpetas normales:  Documentos/Brooh/Libreta/Materia/Tema/Título.hoja
Las tareas y los PDF de entrega quedan junto a su hoja, así los abres aunque no tengas Brooh. No hay un
índice aparte: si mueves o cambias el nombre de una carpeta, la libreta lo entiende al abrirse."""
import contextlib
import unicodedata
from datetime import date

from comun import *
from ajustes import ES_MAC
from config import escribir_json
from enfoque import leer_json
from PySide6.QtCore import QFile

registro = logging.getLogger("brooh")

CARPETA_LIBRETA = Path(QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation) or Path.home() / "Documents") / "Brooh" / "Libreta"
COLORES_MATERIA = ["#5b8def", "#d98a3d", "#3fae7c", "#c9659b", "#8d6fd1", "#d8574a", "#3aa5b5", "#b59a3c"]
TEMA_GENERAL = "General"
SIN_DOCUMENTOS = ("No puedo ver tus Documentos",               # en Mac, si dijiste que no cuando te preguntó
                  "Actívame en Ajustes del Sistema → Privacidad y seguridad → Archivos y carpetas, y ábreme otra vez." if ES_MAC else
                  "Revisa los permisos de tu carpeta Documentos.")
LEIDO_MAXIMO = 6000                  # letras de una tarea que se recuerdan para buscarla y para adivinar
PROHIBIDOS = {"con", "prn", "aux", "nul", *(f"{n}{i}" for n in ("com", "lpt") for i in range(1, 10))}     # Windows no los deja usar
# Palabras que no dicen de qué materia es algo
VACIAS = set("""para pero como este esta esto estos estas desde hasta entre sobre cuando donde porque tambien tiene tienen
todo todos toda todas cada otro otra otros otras solo sino segun durante mediante tarea tareas trabajo trabajos ensayo examen
actividad actividades ejercicio ejercicios escaneo documento documentos archivo hoja hojas clase pagina parte nombre alumno
alumna fecha grupo profesor profesora entrega final version copia resumen apuntes apunte that this with from your have""".split())


def sin_acentos(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def raices(texto):
    """Las palabras que importan, recortadas: «derivadas» y «derivar» cuentan como la misma."""
    return {p[:6] for p in re.findall(r"[a-z]{4,}", sin_acentos(texto)) if p not in VACIAS}


def nombre_de_archivo(titulo):
    """Un título cualquiera, convertido en un nombre que Windows y Mac aceptan."""
    nombre = " ".join(re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", titulo).split())[:80].strip(" .")
    return "Sin título" if not nombre else nombre + " 1" if nombre.split(".")[0].lower() in PROHIBIDOS else nombre


def ruta_libre(carpeta, nombre, extension):
    ruta, n = carpeta / (nombre + extension), 2
    while ruta.exists():
        ruta, n = carpeta / f"{nombre} {n}{extension}", n + 1
    return ruta


def cuando(entrega, hoy=None):
    """«2026-12-18» → «Para el viernes»."""
    try:
        dia = date.fromisoformat(entrega)
    except (TypeError, ValueError):
        return ""
    faltan = (dia - (hoy or date.today())).days
    if faltan < 0:
        return "Atrasada"
    if faltan < 2:
        return ("Para hoy", "Para mañana")[faltan]
    if faltan < 7:
        return "Para el " + ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")[dia.weekday()]
    return f"Para el {dia.day} de " + ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
                                       "octubre", "noviembre", "diciembre")[dia.month - 1]


def leer_tarea(ruta):
    """El texto de una tarea, o "" si no tiene o no lo entiendo. De un PDF bastan sus primeras páginas."""
    try:
        if ruta.suffix.lower() == ".pdf":
            from pypdf import PdfReader
            lector = PdfReader(str(ruta))
            return "\n".join(lector.pages[i].extract_text() or "" for i in range(min(6, len(lector.pages))))
        if ruta.suffix.lower() in (".docx", ".txt", ".md", ".csv", ".html", ".py"):
            from brooh_ia import leer_documento
            return leer_documento(ruta)
    except Exception:                                          # con contraseña, dañada, vacía: se adivina por su nombre
        registro.info("Libreta: no pude leer el texto de una tarea")
    return ""


def tarjetas_de(parrafos):
    """[(pregunta, respuesta)] de un apunte: un renglón que termina en «?» es la pregunta y el siguiente, su respuesta."""
    renglones = [r for r in ("".join(p[0] for p in parrafo).lstrip("•☐☑ ").strip() for parrafo in parrafos) if r]
    return [(r, siguiente) for r, siguiente in zip(renglones, renglones[1:]) if r.endswith("?") and not siguiente.endswith("?")]


class Hoja:
    """Una hoja y dónde está guardada. datos:
        titulo · texto (párrafos: [[letras, "n" negrita / "s" subrayado / "c" cursiva / "x" tachado / "r" resaltado], …]) · cajas (texto escrito encima de la tarea) ·
        tinta (trazos) · fondo (raya, cuadro, punto, blanco) · archivo (la tarea que soltaste) · leido (su texto) ·
        pdf (el de la entrega) · entrega (el día) · entregada · creada · tipo ("tarea" o "apunte")"""

    def __init__(self, ruta, datos):
        self.ruta, self.datos = ruta, datos

    materia = property(lambda self: self.ruta.parent.parent.name)
    tema = property(lambda self: self.ruta.parent.name)
    titulo = property(lambda self: self.datos.get("titulo") or "")

    archivo = property(lambda self: self.junto("archivo"))
    # las hojas de antes no traen tipo: con una tarea soltada, una fecha o ya entregada, es tarea
    tipo = property(lambda self: self.datos.get("tipo") if self.datos.get("tipo") in ("tarea", "apunte") else
                    "tarea" if any(self.datos.get(k) for k in ("archivo", "entrega", "entregada")) else "apunte")
    pdf = property(lambda self: self.junto("pdf"))

    def junto(self, cual):
        """Dónde está la tarea o el PDF de esta hoja, o None. Solo el nombre: nada de salirse de su carpeta."""
        nombre = self.datos.get(cual)
        return self.ruta.parent / Path(nombre).name if isinstance(nombre, str) and nombre else None

    @property
    def plano(self):
        """Todo lo escrito con teclado, sin formato."""
        cajas = [c.get("texto", []) for c in self.datos.get("cajas", [])]
        return "\n".join("".join(p[0] for p in parrafo) for parrafos in [self.datos.get("texto", []), *cajas] for parrafo in parrafos)

    @property
    def abajo(self):
        """La línea chica de la lista."""
        if self.datos.get("entregada"):
            return "Entregada"
        return cuando(self.datos.get("entrega")) or next((r.strip() for r in self.plano.splitlines() if r.strip()), "") \
            or self.datos.get("archivo") or "Vacía"

    def acompanantes(self):
        """Los archivos que son solo de esta hoja."""
        return [r for r in (self.archivo, self.pdf) if r and r.is_file()]


class Libreta:
    def __init__(self, carpeta=None):
        self.carpeta = Path(carpeta or CARPETA_LIBRETA)
        self.ajustes = self.carpeta / "libreta.json"           # solo los colores de las materias
        self.leer()

    def leer(self):
        self.negada = False                                    # ¿la computadora no nos deja ver la carpeta?
        colores = leer_json(self.ajustes, {})
        self.colores = {k: v for k, v in colores.items() if isinstance(v, str)} if isinstance(colores, dict) else {}
        self.hojas = []
        # shortcut: lee todas las hojas al abrir; con miles de hojas convendría leer solo la materia abierta
        for ruta in sorted(self.carpeta.glob("*/*/*.hoja")):
            datos = leer_json(ruta, None)
            try:
                Hoja(ruta, datos).plano
                self.hojas.append(Hoja(ruta, datos))
            except (AttributeError, TypeError, IndexError, KeyError):
                pass                                           # una dañada no se muestra, pero tampoco se toca
        self.hojas.sort(key=lambda h: str(h.datos.get("creada")), reverse=True)        # la más nueva primero

    # ---------- materias y temas ----------
    def carpetas(self, donde):
        try:
            return sorted((c.name for c in donde.iterdir() if c.is_dir() and not c.name.startswith(".")), key=sin_acentos)
        except (FileNotFoundError, NotADirectoryError):
            return []
        except OSError as error:
            if not self.negada:
                registro.warning("Libreta: no puedo ver la carpeta (%s)", type(error).__name__)
            self.negada = True
            return []

    def materias(self):
        return self.carpetas(self.carpeta)

    def temas(self, materia):
        return self.carpetas(self.carpeta / materia)

    def color(self, materia):
        return self.colores.get(materia) or COLORES_MATERIA[sum(map(ord, materia)) % len(COLORES_MATERIA)]

    def lugar(self, materia, tema=""):
        """Los nombres de la materia y el tema, creándolos si hace falta. «calculo» es la misma que «Cálculo»."""
        def hallar(nombre, hay):
            nombre = nombre_de_archivo(nombre)
            return next((h for h in hay if sin_acentos(h) == sin_acentos(nombre)), nombre)
        materia = hallar(materia, self.materias())
        tema = hallar(tema.strip() or TEMA_GENERAL, self.temas(materia))
        if materia not in self.colores:
            usados = [self.color(m) for m in self.materias()]
            self.pintar_materia(materia, next((c for c in COLORES_MATERIA if c not in usados), self.color(materia)))
        (self.carpeta / materia / tema).mkdir(parents=True, exist_ok=True)
        return materia, tema

    def pintar_materia(self, materia, color):
        self.colores[materia] = color
        escribir_json(self.ajustes, self.colores)

    def renombrar(self, carpeta, nombre):
        """Cambia el nombre de una materia o un tema. False si ya hay otra con ese nombre."""
        nueva = carpeta.with_name(nombre_de_archivo(nombre))
        if nueva == carpeta:
            return True
        if nueva.exists() and not nueva.samefile(carpeta):      # (cambiar solo mayúsculas sí se puede)
            return False
        carpeta.rename(nueva)
        if carpeta.parent == self.carpeta and carpeta.name in self.colores:
            self.pintar_materia(nueva.name, self.colores.pop(carpeta.name))
        self.leer()
        return True

    # ---------- hojas ----------
    def nueva_hoja(self, materia, tema="", **datos):
        materia, tema = self.lugar(materia, tema)
        hoja = Hoja(ruta_libre(self.carpeta / materia / tema, nombre_de_archivo(datos.get("titulo", "")), ".hoja"),
                    {"titulo": "", "texto": [], "tinta": [], "fondo": "raya",
                     "creada": datetime.now().isoformat(timespec="seconds"), **datos})
        self.hojas.insert(0, hoja)
        self.guardar(hoja)
        return hoja

    def guardar(self, hoja):
        """Escribe la hoja y, si cambió su título, también el nombre de su archivo. False si no se pudo."""
        if not escribir_json(hoja.ruta, hoja.datos):
            return False
        nombre = nombre_de_archivo(hoja.titulo)
        if not re.fullmatch(re.escape(nombre) + r"( \d+)?", hoja.ruta.stem):
            try:
                hoja.ruta = hoja.ruta.rename(ruta_libre(hoja.ruta.parent, nombre, ".hoja"))
            except OSError:
                registro.info("Libreta: no pude cambiar el nombre de una hoja")
        return True

    def mover(self, hoja, materia, tema):
        materia, tema = self.lugar(materia, tema)
        destino = self.carpeta / materia / tema
        if destino == hoja.ruta.parent:
            return
        cambios = {}
        for archivo in hoja.acompanantes():                    # primero sus archivos, sin pisar otros que se llamen igual
            nuevo = ruta_libre(destino, archivo.stem, archivo.suffix)
            shutil.move(archivo, nuevo)
            cambios[archivo.name] = nuevo.name
        for cual in ("archivo", "pdf"):
            hoja.datos[cual] = cambios.get(hoja.datos.get(cual), hoja.datos.get(cual))
        nueva = ruta_libre(destino, nombre_de_archivo(hoja.titulo), ".hoja")
        antes = hoja.ruta.parent
        shutil.move(hoja.ruta, nueva)
        hoja.ruta = nueva
        self.guardar(hoja)
        with contextlib.suppress(OSError):
            antes.rmdir()                                      # solo se puede si quedó vacía

    def borrar(self, hoja):
        """A la papelera, con sus archivos: se puede recuperar. False si no se pudo."""
        QFile.moveToTrash(str(hoja.ruta))
        if hoja.ruta.exists():                                 # lo que responde Qt cambia de una versión a otra: se mira el disco
            return False
        for archivo in hoja.acompanantes():
            QFile.moveToTrash(str(archivo))
        self.hojas.remove(hoja)
        return True

    def borrar_materia(self, materia):
        QFile.moveToTrash(str(self.carpeta / materia))
        if (self.carpeta / materia).exists():
            return False
        self.leer()
        return True

    def buscar(self, texto):
        palabras = sin_acentos(texto).split()
        return [h for h in self.hojas if all(p in sin_acentos(" ".join((h.titulo, h.plano, h.materia, h.tema, h.datos.get("leido") or "")))
                                             for p in palabras)]

    # ---------- tareas ----------
    def adivinar(self, nombre, leido=""):
        """(materia, tema) donde parece ir una tarea, o None si no se parece a nada. Compara sus palabras con los nombres de
        tus materias y temas, y con lo que ya hay en ellos: por eso aprende sola cuando la corriges."""
        lugares = {(m, t): set() for m in self.materias() for t in self.temas(m)}
        for hoja in self.hojas:
            lugares.setdefault((hoja.materia, hoja.tema), set()).update(
                raices(f"{hoja.titulo} {hoja.plano} {hoja.datos.get('leido') or ''}"))
        del_nombre, de_adentro = raices(Path(nombre).stem), raices(leido[:LEIDO_MAXIMO])
        puntos = {}
        for (materia, tema), suyas in lugares.items():
            total, de_tema, de_materia = 0.0, raices(tema) - raices(TEMA_GENERAL), raices(materia)
            for raiz in del_nombre | de_adentro:
                vale = 4 * (raiz in de_tema) + 3 * (raiz in de_materia)
                if raiz in suyas:                              # lo que sale en muchos temas dice poco
                    vale += 2 / sum(raiz in otras for otras in lugares.values())
                total += vale * (2 if raiz in del_nombre else 1)
            puntos[materia, tema] = total
        orden = sorted(puntos, key=puntos.get, reverse=True)
        if not orden or puntos[orden[0]] < 3:
            return None
        # ninguna ventaja clara entre dos materias distintas: mejor preguntar
        rival = next((puntos[o] for o in orden if o[0] != orden[0][0]), 0)
        return orden[0] if puntos[orden[0]] > 1.25 * rival else None

    def guardar_tarea(self, ruta, materia, tema, leido="", entrega=None):
        """Copia el archivo a su lugar (el tuyo no se toca) y le hace su hoja."""
        materia, tema = self.lugar(materia, tema)
        destino = self.carpeta / materia / tema
        copia = ruta_libre(destino, nombre_de_archivo(ruta.stem), ruta.suffix.lower())
        shutil.copy2(ruta, copia)
        return self.nueva_hoja(materia, tema, titulo=ruta.stem, archivo=copia.name, leido=leido[:LEIDO_MAXIMO], entrega=entrega)
