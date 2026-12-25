"""El correo: Brooh mira tu Gmail, te enseña lo importante y esconde lo demás.

Solo lee. Abre tu bandeja en modo de solo lectura y pide nada más quién escribe, el asunto y la hora: nunca el
contenido. No marca, mueve, borra ni responde nada. Lo importante lo decide Gmail con su propia búsqueda.
Entra con una «contraseña de aplicación» de Google, que se guarda con candado (seguridad.py)."""
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from dibujos import pintar_icono
from enfoque import leer_json, escribir_json
from personajes import pintar_mini, PISO, ROJO
from seguridad import guardar_clave_segura, leer_clave_segura, borrar_clave_segura, abrir_enlace_seguro
import imaplib
import ssl
from email import message_from_string
from email.header import decode_header, make_header
from email.utils import parseaddr
from urllib.parse import quote
from PySide6.QtCore import QObject
from cuadros import Cuadro, abrir_cuadro
from ventanas import GUIA_CORREO
registrar_tema(globals())          # recibe los colores nuevos cuando cambias de tema

ARCHIVO_CORREO = CARPETA_DATOS / "correo.json"
SERVICIO_CORREO = "Brooh Correo"                # el nombre de su clave en el Llavero de Mac
SIN_LEER = "is:unread newer_than:7d"            # se escribe igual que en el buscador de Gmail
DE_CLASES = "from:(classroom.google.com OR teams.microsoft.com)"       # Classroom y Teams avisan por correo de cada tarea nueva
IMPORTANTES = SIN_LEER + f" {{(is:important -category:promotions -category:social) (is:starred -category:promotions -category:social) {DE_CLASES}}}"
MAXIMO = 30                                     # cuántos importantes trae, como mucho
POR_PAGINA = 3
CADA_CUANTO = 5 * 60                            # segundos entre una revisión y otra
DURA_AVISO = 9.0                                # segundos que se queda el sobre
PAPEL, PAPEL_OSCURO, PAPEL_LINEA = QColor("#f4efe4"), QColor("#d8cfbd"), QColor("#a89d88")


ERRORES = {"clave": "Google no aceptó esa contraseña",
           "candado": "Conéctate otra vez",
           "red": "No pude entrar a Gmail. ¿Hay internet?"}


class ClaveRechazada(Exception):
    """Google no aceptó el correo o la contraseña de aplicación."""


# ------------------------------------------------------------------
#  Hablar con Gmail (en un hilo)
# ------------------------------------------------------------------
def texto_limpio(crudo):
    """Un encabezado de correo en una sola línea, sin letras invisibles ni que volteen el texto."""
    try:
        texto = str(make_header(decode_header(str(crudo or ""))))
    except Exception:                                      # codificado de una forma rara: se ve tal como llegó
        texto = str(crudo)
    return " ".join("".join(c if c.isprintable() else " " if c.isspace() else "" for c in texto).split())[:200]


def leer_correos(cuenta, clave, cuantos=MAXIMO):
    """Devuelve (los importantes más nuevos, cuántos sin leer se quedaron escondidos)."""
    gmail = imaplib.IMAP4_SSL("imap.gmail.com", ssl_context=ssl.create_default_context(), timeout=20)
    try:
        try:
            gmail.login(cuenta, clave)
        except gmail.abort:                                # se cortó la conexión: no es culpa de la contraseña
            raise
        except gmail.error as error:
            if re.search("AUTHENTICATIONFAILED|credentials|password", str(error), re.I):
                raise ClaveRechazada from None
            raise

        def pedir(que, *datos):
            bien, respuesta = gmail.uid(que, *datos)
            if bien != "OK":
                raise OSError(f"Gmail no contestó {que}")
            return respuesta

        bien, _ = gmail.select("INBOX", readonly=True)     # solo lectura: ni siquiera se marcan como leídos
        if bien != "OK":
            raise OSError("Gmail no abrió la bandeja")
        importantes, todos = (((pedir("SEARCH", "X-GM-RAW", f'"{b}"')[0]) or b"").split() for b in (IMPORTANTES, SIN_LEER))
        correos = []
        if importantes:
            pedazos = pedir("FETCH", b",".join(importantes[-cuantos:]).decode(),
                            "(X-GM-MSGID INTERNALDATE BODY.PEEK[HEADER.FIELDS (FROM SUBJECT)])")
            for pedazo in pedazos:
                numero = re.search(rb"X-GM-MSGID (\d+)", pedazo[0]) if isinstance(pedazo, tuple) else None
                if numero is None:
                    continue
                carta = message_from_string(pedazo[1].decode("utf-8", "replace"))
                nombre, direccion = parseaddr(str(carta["From"] or ""))
                cuando = imaplib.Internaldate2tuple(pedazo[0])
                correos.append({"id": format(int(numero[1]), "x"),        # así lo escribe Gmail en su dirección web
                                "de": texto_limpio(nombre) or texto_limpio(direccion) or "Sin remitente",
                                "asunto": texto_limpio(carta["Subject"]) or "Sin asunto",
                                "cuando": time.mktime(cuando) if cuando else 0.0})
        correos.sort(key=lambda c: c["cuando"], reverse=True)
        return correos, max(0, len(todos) - len(importantes))
    finally:
        try:
            gmail.logout()
        except Exception:
            pass


def hace_cuanto(cuando):
    """«ahora», «5 min», «14:30», «ayer» o «12/12»."""
    if not cuando:
        return ""
    fecha, ahora = datetime.fromtimestamp(cuando), datetime.now()
    minutos = int((ahora - fecha).total_seconds() // 60)
    if minutos < 1:
        return "ahora"
    if minutos < 60:
        return f"{minutos} min"
    dias = (ahora.date() - fecha.date()).days
    return fecha.strftime("%H:%M") if dias == 0 else "ayer" if dias == 1 else fecha.strftime("%d/%m")


# ------------------------------------------------------------------
#  El sobre en cuadritos
# ------------------------------------------------------------------
def pintar_sobre(p, centro, cuadrito, abre=0.0):
    """Un sobre de 14 x 9 cuadritos. abre: 0 cerrado con su sello, 1 abierto con la carta afuera."""
    hoja = QImage(16, 16, QImage.Format_ARGB32_Premultiplied)
    hoja.fill(Qt.transparent)
    h = QPainter(hoja)
    r = lambda color, x, y, ancho=1, alto=1: h.fillRect(x, y, ancho, alto, color)
    if abre > 0.3:                                         # la solapa levantada
        for i in range(2 if abre < 0.7 else 4):
            r(PAPEL_LINEA, 2 + i, 6 - i, 12 - 2 * i, 1)
    if abre > 0.5:                                         # la carta sale poco a poco
        sale = round(limitar((abre - 0.5) * 2) * 5)
        r(PAPEL_LINEA, 2, 6 - sale, 12, sale + 1)          # la orilla: si no, se pierde en la tarjeta blanca
        r(QColor("#ffffff"), 3, 7 - sale, 10, sale)
        for y in range(9 - sale, 7, 2):
            r(PAPEL_OSCURO, 5, y, 6, 1)
    r(PAPEL, 1, 7, 14, 8)
    r(PAPEL_OSCURO, 1, 15, 14, 1)
    if abre > 0.3:
        for i in range(5):                                 # abierto: los dobleces de enfrente
            r(PAPEL_LINEA, 1 + i, 8 + i)
            r(PAPEL_LINEA, 14 - i, 8 + i)
        r(PAPEL_LINEA, 6, 12, 4, 1)
    else:
        for i in range(5):                                 # cerrado: la solapa hacia abajo y el sello
            r(PAPEL_LINEA, 1 + i, 7 + i)
            r(PAPEL_LINEA, 14 - i, 7 + i)
        r(PAPEL_LINEA, 6, 12, 4, 1)
        r(ROJO, 7, 11, 2, 2)
    h.end()
    m = p.deviceTransform()                                # cada cuadrito mide píxeles enteros, como los personajes
    escala = math.hypot(m.m11(), m.m12()) or 1.0
    q = max(1, round(cuadrito * escala)) / escala
    p.save()
    p.setRenderHint(QPainter.SmoothPixmapTransform, False)
    p.drawImage(QRectF(centro.x() - 8 * q, centro.y() - 11.5 * q, 16 * q, 16 * q), hoja)
    p.restore()


# ------------------------------------------------------------------
#  El cuadro para pegar tu contraseña de aplicación
# ------------------------------------------------------------------
def preguntar_cuenta(cuenta="", ver_guia=None):
    """Devuelve (correo, contraseña de aplicación), o None si cancelas o prefieres ver la guía."""
    correo, clave = QLineEdit(cuenta), QLineEdit()
    correo.setPlaceholderText("tucorreo@gmail.com o el de tu escuela")
    clave.setPlaceholderText("xxxx xxxx xxxx xxxx")
    clave.setEchoMode(QLineEdit.Password)
    respuesta = abrir_cuadro(Cuadro("Conectar Gmail", "Pega las 16 letras que te dio Google, no tu contraseña normal.",
                                    (("Ver la guía", 2), ("Cancelar", 0), ("Conectar", 1)),
                                    [("Correo", correo), ("Contraseña de aplicación", clave)], obligatorio=True))
    if respuesta == 2:
        ver_guia()
    return (correo.text(), clave.text()) if respuesta == 1 else None


# ------------------------------------------------------------------
#  La herramienta Correo y el aviso animado
# ------------------------------------------------------------------
class Correo(QObject):
    """Guarda tu conexión, revisa cada 5 minutos en un hilo, y pinta la lista y el sobre que trae tu personaje."""
    llego = Signal(int, object)                            # (qué conexión lo pidió, lo que pasó)

    def __init__(self, brooh):
        super().__init__(brooh)
        self.brooh = brooh
        datos = leer_json(ARCHIVO_CORREO, {})
        datos = datos if isinstance(datos, dict) else {}
        texto = lambda nombre: datos.get(nombre) if isinstance(datos.get(nombre), str) else ""
        ids = lambda nombre: [i for i in datos.get(nombre, []) if isinstance(i, str)] if isinstance(datos.get(nombre), list) else []
        self.cuenta, self.guardada = texto("cuenta"), texto("clave")       # la clave cifrada, nunca tal cual
        self.avisados, self.quitados = ids("avisados"), ids("quitados")
        self.correos, self.escondidos, self.desde = [], 0, 0
        self.estado = ""                                   # lo que se lee en Ajustes y abajo de la lista
        self.revisando, self.detenido = False, False       # detenido: Google rechazó la clave, no insistimos
        self.turno = 0                                     # sube al conectar o desconectar: lo que venía en camino ya no cuenta
        self.ultima_vez = None                             # cuándo se revisó (monotonic)
        self.escena = None                                 # el aviso que se está viendo: {"correo", "mas", "desde"}
        self.abierta_desde = self.pintada = 0.0            # para que los sobres entren cada vez que abres la herramienta
        self.llego.connect(self.al_llegar)
        self.reloj = QTimer(self)
        self.reloj.timeout.connect(self.paso)
        if self.conectado:
            self.reloj.start(15_000)

    @property
    def conectado(self):
        return bool(self.cuenta and self.guardada)

    def guardar(self):
        escribir_json(ARCHIVO_CORREO, {"cuenta": self.cuenta, "clave": self.guardada, "avisados": self.avisados[-300:],
                                       "quitados": self.quitados[-300:]})

    # ---------- conectar y desconectar ----------
    def pedir_cuenta(self):
        self.brooh.dialogo_abierto = True
        try:
            respuesta = preguntar_cuenta(self.cuenta, lambda: self.brooh.abrir_manual(GUIA_CORREO))
        finally:
            self.brooh.dialogo_abierto = False
        if respuesta:
            self.conectar(*respuesta)

    def conectar(self, cuenta, clave):
        """Prueba la contraseña con Gmail y la guarda solo si funciona."""
        cuenta, clave = cuenta.strip(), "".join(clave.split())             # Google la enseña con espacios
        if not re.fullmatch(r"[\w.+\-]+@[\w\-]+(\.[\w\-]+)+", cuenta, re.ASCII):
            self.estado = "Ese correo no se ve completo"
        elif not re.fullmatch(r"[a-zA-Z]{16}", clave):
            self.estado = "Son 16 letras"
        else:
            self.estado = "Conectando con Gmail"
            self.turno += 1
            self.revisando = True
            threading.Thread(target=self.trabajar, args=(self.turno, cuenta, clave, None), daemon=True).start()

    def desconectar(self):
        self.turno += 1
        self.reloj.stop()
        threading.Thread(target=borrar_clave_segura, args=(SERVICIO_CORREO,), daemon=True).start()
        self.cuenta = self.guardada = ""
        self.correos, self.avisados, self.quitados = [], [], []
        self.escondidos, self.desde, self.ultima_vez, self.escena = 0, 0, None, None
        self.revisando = self.detenido = False
        self.estado = "Desconectado"
        try:
            ARCHIVO_CORREO.unlink(missing_ok=True)
        except OSError:
            self.guardar()                                 # no se dejó borrar: al menos queda vacío

    # ---------- revisar ----------
    def paso(self):
        """Cada 15 segundos: si ya toca, revisa; y si hay algo por avisar y es buen momento, avisa."""
        if not self.detenido and (self.ultima_vez is None or time.monotonic() - self.ultima_vez > CADA_CUANTO):
            self.revisar()
        self.avisar()

    def revisar(self):
        if self.conectado and not self.revisando:
            self.revisando = True
            threading.Thread(target=self.trabajar, args=(self.turno, self.cuenta, None, self.guardada), daemon=True).start()

    def trabajar(self, turno, cuenta, clave, guardada):
        """(En un hilo) clave: la que acabas de pegar. guardada: la que ya estaba cifrada."""
        try:
            abierta = clave or leer_clave_segura(guardada, SERVICIO_CORREO)
            if abierta:
                correos, escondidos = leer_correos(cuenta, abierta, MAXIMO + len(self.quitados))     # de más: los que quitaste no se enseñan
                resultado = {"correos": correos, "escondidos": escondidos}
            else:
                resultado = {"error": "candado"}
        except ClaveRechazada:
            resultado = {"error": "clave"}
        except Exception as error:                         # solo el tipo: el texto podría traer tu correo
            registro.warning("Correo: no pude revisar (%s)", type(error).__name__)
            resultado = {"error": "red"}
        resultado["nueva"] = (cuenta, clave) if clave else None
        try:
            self.llego.emit(turno, resultado)
        except RuntimeError:                               # Brooh se estaba cerrando
            pass

    def al_llegar(self, turno, resultado):
        if turno != self.turno:                            # conectaste otra cuenta o te desconectaste mientras tanto
            return
        self.revisando, self.ultima_vez = False, time.monotonic()
        if resultado.get("error"):
            self.estado = ERRORES[resultado["error"]]
            cuenta = (resultado.get("nueva") or (self.cuenta,))[0]
            if resultado["error"] == "clave" and not cuenta.lower().endswith(("@gmail.com", "@googlemail.com")):
                self.estado = "Google no aceptó. ¿Tu escuela lo permite?"     # Gmail de escuela o trabajo: cabe en un renglón
            if resultado["error"] != "red" and not resultado["nueva"]:
                self.detenido = True                       # insistir con una clave mala puede bloquear tu cuenta
            return
        if resultado["nueva"]:
            cuenta, clave = resultado["nueva"]
            try:
                self.guardada = guardar_clave_segura(clave, SERVICIO_CORREO)
            except Exception as error:
                registro.warning("Correo: no pude guardar la clave (%s)", type(error).__name__)
                self.estado = "No pude guardar la contraseña"
                return
            if cuenta != self.cuenta:
                self.avisados, self.quitados = [], []
            self.cuenta = cuenta
            self.guardar()
            self.reloj.start(15_000)
        self.detenido, self.estado = False, ""
        self.correos = [c for c in resultado["correos"] if c["id"] not in self.quitados][:MAXIMO]
        self.escondidos = resultado["escondidos"]
        self.rueda(0)
        self.avisar()

    # ---------- avisar ----------
    def avisar(self):
        """El personaje trae el sobre. Si estás ocupado no se pierde: lo intenta otra vez en 15 segundos."""
        nuevos = [c for c in self.correos if c["id"] not in self.avisados]
        b = self.brooh
        if not nuevos or self.escena or b.config.get("no_molestar") or b.sesion is not None or b.en_pantalla_completa \
                or b.apertura > 0.05 or b.arrastrando_archivos or not b.isVisible():
            return
        self.escena = {"correo": nuevos[0], "mas": len(nuevos) - 1, "desde": time.monotonic()}
        self.avisados += [c["id"] for c in nuevos]
        self.guardar()
        b.sonar("aviso")

    def rect_aviso(self):
        """Dónde sale, debajo de Brooh dormido. None si no hay aviso (o si ya despertaste a Brooh)."""
        if self.escena is None:
            return None
        if time.monotonic() - self.escena["desde"] > DURA_AVISO or self.brooh.apertura > 0.05:
            self.escena = None
            return None
        if self.brooh.al_lado():                        # Brooh en un costado: junto a él
            return self.brooh.junto_a_pastilla(320, 70)
        return QRectF(VENTANA_ANCHO / 2 - 160, 20 if self.brooh.enrollado_k > 0.5 else 46, 320, 70)

    def pintar_aviso(self, p):
        """Baja tu personaje con el sobre en las manos, lo suelta, se abre y se extiende la tarjeta."""
        caja = self.rect_aviso()
        if caja is None:
            return False
        from bienvenida import colores_de_estilo           # aquí y no arriba: ese archivo carga media app
        b, c = self.brooh, self.brooh.config
        t = time.monotonic() - self.escena["desde"]
        parte = lambda desde, dura: suave(limitar((t - desde) / dura))
        se_va = parte(DURA_AVISO - 0.45, 0.45)
        p.save()
        p.setClipRect(caja)                                # sale de atrás de Brooh, no por encima
        p.setOpacity(1 - se_va)
        p.translate(0, -30 * se_va)
        piso = caja.top() + 58
        tarjeta = QRectF(caja.left() + 54, caja.top() + 8, 262, 50)
        ancho = mezclar(50, tarjeta.width(), parte(1.5, 0.5))
        sobre = QPointF(tarjeta.left() + 26, tarjeta.center().y() + 3)
        # 1) la tarjeta: primero del tamaño del sobre, luego se extiende
        if t > 1.05:
            claro = c["tema"] == "claro"
            p.setOpacity((1 - se_va) * parte(1.05, 0.25))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 60))
            vista = QRectF(tarjeta.left(), tarjeta.top(), ancho, tarjeta.height())
            p.drawRoundedRect(vista.translated(0, 2), 14, 14)
            p.setBrush(QColor(32, 34, 42) if claro else QColor(250, 251, 253))      # al revés del tema, como su burbuja
            p.drawRoundedRect(vista, 14, 14)
            p.setOpacity((1 - se_va) * parte(1.8, 0.35))
            texto = QRectF(tarjeta.left() + 54, tarjeta.top(), tarjeta.width() - 64, tarjeta.height())
            tinta = QColor(240, 242, 247) if claro else QColor(25, 28, 38)
            correo, mas = self.escena["correo"], self.escena["mas"]
            reservado = 0
            if mas:
                reservado = 34
                globo = QRectF(texto.right() - 28, texto.top() + 8, 28, 16)
                p.setBrush(ROJO)
                p.setPen(Qt.NoPen)
                p.drawRoundedRect(globo, 8, 8)
                p.setFont(b.fuente_texto)
                p.setPen(Qt.white)
                p.drawText(globo, Qt.AlignCenter, f"+{mas}")
            p.setFont(b.fuente_negrita)
            p.setPen(tinta)
            p.drawText(texto.adjusted(0, 8, -reservado, -25), Qt.AlignVCenter | Qt.AlignLeft,
                       p.fontMetrics().elidedText(correo["de"], Qt.ElideRight, int(texto.width() - reservado)))
            p.setFont(b.fuente_texto)
            tinta.setAlpha(180)
            p.setPen(tinta)
            p.drawText(texto.adjusted(0, 25, 0, -8), Qt.AlignVCenter | Qt.AlignLeft,
                       p.fontMetrics().elidedText(correo["asunto"], Qt.ElideRight, int(texto.width())))
        p.setOpacity(1 - se_va)
        # 2) el personaje: baja, camina a su lugar y se queda contento
        baja, camina = parte(0, 0.45), parte(0.45, 0.55)
        quien = QPointF(mezclar(caja.center().x(), caja.left() + 26, camina), piso - PISO - 34 * (1 - baja))
        if c.get("mini_brooh", True):
            p.save()
            p.translate(quien)
            caminando = 0.45 < t < 1.0
            pintar_mini(p, c.get("mini_personaje", "brooh"), colores_de_estilo(c.get("estilo", "original"), c.get("tono", "claro")),
                        t=t, fase=t * 16, camina=caminando, aire=baja < 1, feliz=1.5 < t < 4, voltea=-0.8 if caminando else 0.6 if t > 1 else 0,
                        aplasta=0.22 * math.sin(limitar((t - 0.45) / 0.25) * math.pi), sube=5 * abs(math.sin(t * 6)) if 1.5 < t < 2.6 else 0)
            p.restore()
        # 3) el sobre: va sobre su cabeza, salta a la tarjeta y se abre
        salta = limitar((t - 1.0) / 0.4)
        manos = quien - QPointF(0, 22)
        lugar = QPointF(mezclar(manos.x(), sobre.x(), suave(salta)), mezclar(manos.y(), sobre.y(), salta) - 16 * math.sin(salta * math.pi))
        pintar_sobre(p, lugar, mezclar(1.5, 2.4, salta), limitar((t - 1.5) / 0.5))
        p.restore()
        return True

    # ---------- la herramienta ----------
    def zonas(self):
        if not self.conectado:
            return {"co_conectar": self.brooh.rect_soltar()}
        zonas = {}
        if self.brooh.al_lado():                        # en un costado: tarjetas de dos renglones, y caben más
            a = self.brooh.adentro
            for i, _ in enumerate(self.correos[self.desde:self.desde + self.por_pagina()]):
                y = 66 + i * 44
                zonas[f"co_quitar_{self.desde + i}"] = a(158, y, 180, y + 20)
                zonas[f"co_abrir_{self.desde + i}"] = a(0, y, 180, y + 40)
            zonas["co_revisar"] = a(0, 310, 180, 332)
            return zonas
        for i, _ in enumerate(self.correos[self.desde:self.desde + POR_PAGINA]):
            y = 35 + i * 20
            zonas[f"co_quitar_{self.desde + i}"] = rect_en_pantalla(PANTALLA_ANCHO - MARGEN - 20, y, PANTALLA_ANCHO - MARGEN, y + 18)
            zonas[f"co_abrir_{self.desde + i}"] = rect_en_pantalla(MARGEN, y, PANTALLA_ANCHO - MARGEN, y + 18)
        zonas["co_revisar"] = rect_en_pantalla(PANTALLA_ANCHO - MARGEN - 50, 95, PANTALLA_ANCHO - MARGEN, 109)
        return zonas

    def accion(self, zona):
        if zona == "co_conectar":
            self.brooh.abrir_ajustes_correo()
        elif zona == "co_revisar":
            self.detenido = False
            self.revisar()
        elif zona == "co_aviso" and self.escena:
            self.abrir(self.escena["correo"])
            self.escena = None
        elif zona.startswith(("co_abrir_", "co_quitar_")):
            i = int(zona.rsplit("_", 1)[1])
            if i < len(self.correos):
                (self.abrir if zona.startswith("co_abrir_") else self.quitar)(self.correos[i])

    def abrir(self, correo):
        """Lo abre en Gmail, en tu navegador, y sale de la lista."""
        # authuser elige la cuenta; /mail/u/<correo>/ daba «Temporary Error (404)» con cuentas de escuela
        abrir_enlace_seguro(f"https://mail.google.com/mail/?authuser={quote(self.cuenta, safe='@')}#all/{correo['id']}")
        self.quitar(correo)

    def quitar(self, correo):
        """Lo quita de la lista de Brooh. En Gmail no cambia nada."""
        self.correos = [c for c in self.correos if c["id"] != correo["id"]]
        self.quitados.append(correo["id"])
        self.rueda(0)
        self.guardar()

    def por_pagina(self):
        return 5 if self.brooh.al_lado() else POR_PAGINA

    def rueda(self, pasos):
        self.desde = int(limitar(self.desde + pasos, 0, max(0, len(self.correos) - self.por_pagina())))

    def texto_de_abajo(self):
        if self.revisando:
            return "Revisando"
        if self.estado:
            return self.estado
        total = len(self.correos)
        if total > self.por_pagina():
            return f"{self.desde + 1}–{min(total, self.desde + self.por_pagina())} de {total} · usa la rueda"
        return f"Menos importantes, escondidos: {self.escondidos}" if self.escondidos else "Solo lo importante, sin leer"

    def pintar(self, p):
        b, ahora = self.brooh, time.monotonic()
        if ahora - self.pintada > 0.5:                     # acabas de abrir la herramienta
            self.abierta_desde = ahora
        self.pintada = ahora
        if not self.correos:
            self.pintar_vacio(p, ahora)
        claro = b.config["tema"] == "claro"
        tenue = lambda a: QColor(0, 0, 0, a) if claro else QColor(255, 255, 255, a)
        zonas, opacidad = self.zonas(), p.opacity()
        lado = b.al_lado()
        for i, correo in enumerate(self.correos[self.desde:self.desde + self.por_pagina()]):
            n = self.desde + i
            caja = zonas[f"co_abrir_{n}"]
            quitar, encima = b.zona_bajo_mouse == f"co_quitar_{n}", b.zona_bajo_mouse in (f"co_abrir_{n}", f"co_quitar_{n}")
            entra = suave(limitar((ahora - self.abierta_desde - i * 0.09) / 0.35))          # uno detrás de otro
            p.save()
            p.setOpacity(opacidad * entra)
            p.translate(-26 * (1 - entra), 0)
            p.setPen(Qt.NoPen)
            p.setBrush(tenue(26 if encima else 10))
            p.drawRoundedRect(caja, 7, 7)
            arriba = QRectF(caja.left(), caja.top() + 3, caja.width(), 17) if lado else caja      # parada: nombre y, debajo, asunto
            pintar_sobre(p, QPointF(caja.left() + 14, arriba.center().y() + 1), 1.0, 1.0 if encima else 0.0)
            hora = hace_cuanto(correo["cuando"])
            p.setFont(b.fuente_negrita)
            nombre = p.fontMetrics().elidedText(correo["de"], Qt.ElideRight, 96)
            p.setPen(COLOR_TEXTO)
            p.drawText(QRectF(caja.left() + 28, arriba.top(), 100, arriba.height()), Qt.AlignVCenter | Qt.AlignLeft, nombre)
            p.setFont(b.fuente_texto)
            p.setPen(COLOR_TEXTO_SUAVE)
            fin = caja.right() - 10 - p.fontMetrics().horizontalAdvance(hora)
            asunto = QRectF(caja.left() + 8, caja.top() + 20, caja.width() - 16, 16) if lado else \
                QRectF(caja.left() + 130, caja.top(), fin - 8 - caja.left() - 130, caja.height())
            p.drawText(asunto, Qt.AlignVCenter | Qt.AlignLeft, p.fontMetrics().elidedText(correo["asunto"], Qt.ElideRight, int(asunto.width())))
            if encima:                                     # con el mouse encima, la hora se vuelve una ✕
                pintar_icono(p, "close", zonas[f"co_quitar_{n}"].center(), 0.8, COLOR_ROJO if quitar else COLOR_TEXTO_GRIS)
            else:
                p.setPen(COLOR_TEXTO_GRIS)
                p.drawText(arriba.adjusted(0, 0, -8, 0), Qt.AlignVCenter | Qt.AlignRight, hora)
            p.restore()
        if not self.conectado:
            return
        boton = zonas["co_revisar"]
        encima = b.zona_bajo_mouse == "co_revisar"
        p.setFont(b.fuente_texto)
        p.setPen(Qt.NoPen)
        p.setBrush(tenue(26 if encima else 14))
        p.drawRoundedRect(boton, 7, 7)
        p.setPen(COLOR_TEXTO if encima else COLOR_TEXTO_SUAVE)
        p.drawText(boton, Qt.AlignCenter, "Revisar")
        p.setPen(COLOR_TEXTO_GRIS)
        abajo = b.adentro(2, 288, 178, 306) if lado else rect_en_pantalla(MARGEN + 2, 95, PANTALLA_ANCHO - 70, 109)
        p.drawText(abajo, Qt.AlignVCenter | Qt.AlignLeft, p.fontMetrics().elidedText(self.texto_de_abajo(), Qt.ElideRight, int(abajo.width())))

    def pintar_vacio(self, p, ahora):
        """Sin correos: tu personaje con su sobre, y qué hacer."""
        from bienvenida import colores_de_estilo
        b, c = self.brooh, self.brooh.config
        encima = b.zona_bajo_mouse == "co_conectar"
        if not self.conectado:
            p.setPen(QPen(COLOR_LUZ if encima else COLOR_LINEA, 1.2, Qt.DashLine))
            p.setBrush(con_transparencia(COLOR_LUZ, 30 if encima else 0))
            p.drawRoundedRect(b.rect_soltar().adjusted(1, 1, -1, -1), 12, 12)
        lado = b.al_lado()                                  # en un costado: tu personaje arriba y el texto debajo
        izquierda, piso = (b.adentro(66, 0, 66, 0).x(), b.adentro(0, 176, 0, 176).y()) if lado else (PANTALLA_X + 62, 72)
        p.save()
        p.translate(izquierda, piso)
        pintar_mini(p, c.get("mini_personaje", "brooh"), colores_de_estilo(c.get("estilo", "original"), c.get("tono", "claro")),
                    t=ahora, apertura=1.0 if encima or not self.conectado else 0.0, feliz=encima, voltea=0.5)
        p.restore()
        pintar_sobre(p, QPointF(izquierda + 36, piso + 8), 1.5, 0.0 if self.conectado else 0.5 + 0.5 * math.sin(ahora * 2))
        primera, segunda = ("Nada importante por ahora", "Si llega algo, te lo traigo") if self.conectado else \
            ("Conecta tu Gmail", "Te enseño solo lo importante")
        if self.revisando and self.ultima_vez is None:
            primera, segunda = "Abriendo tu correo", "La primera vez tarda un poquito"
        p.setFont(b.fuente_negrita)
        p.setPen(COLOR_TEXTO)
        como = Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap if lado else Qt.AlignVCenter | Qt.AlignLeft
        p.drawText(b.adentro(8, 198, 172, 216) if lado else rect_en_pantalla(128, 52, PANTALLA_ANCHO - MARGEN, 68), como, primera)
        p.setFont(b.fuente_texto)
        p.setPen(COLOR_TEXTO_SUAVE)
        p.drawText(b.adentro(8, 217, 172, 260) if lado else rect_en_pantalla(128, 69, PANTALLA_ANCHO - MARGEN, 84), como, segunda)
