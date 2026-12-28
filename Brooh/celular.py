"""Del celular a la PC: escaneas un código QR y mandas fotos o archivos a tu compu, por tu propia red (sin internet).

Seguridad:
- El servidor escucha solo en la dirección de tu red local, no en todas, y solo mientras la ventana está abierta
  (se apaga a los 10 minutos sin uso).
- Cada vez que se enciende crea un código secreto nuevo de 128 bits (secrets). Sin él, todo contesta 404.
- Solo recibe: no hay forma de leer, listar ni bajar nada de tu PC.
- Máximo 50 MB por archivo y 300 archivos por vez; revisa que quede espacio en el disco.
- Limpia los nombres (sin carpetas, sin caracteres raros, sin nombres reservados de Windows) y rechaza programas y
  scripts (EXTENSIONES_PROGRAMAS). Brooh nunca abre solo lo que llega.
- Todo se guarda en Documentos/Brooh/Del celular."""
import contextlib
import hmac
import re
import secrets
import shutil
import socket
import threading
import unicodedata
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from socketserver import TCPServer

import segno
from comun import *
from ajustes import *
from utilidades import *
from temas import *
from dibujos import pintar_icono
from ventanas import VentanaPintada
from brooh_acciones import EXTENSIONES_PROGRAMAS
from PySide6.QtCore import QFile, QMimeData, QObject, QFileInfo, Signal
from PySide6.QtGui import QDrag, QDesktopServices, QImageReader
from PySide6.QtWidgets import QFileIconProvider
import libreta
registrar_tema(globals())

MAXIMO_ARCHIVO = 50 * 1024 * 1024
MAXIMO_POR_VEZ = 300
MINUTOS_SIN_USO = 10
SEGUNDOS_AL_DESPEDIRSE = 10                                    # lo más que se espera a que el celular termine de mandar algo rechazado
RESERVADOS = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def carpeta_celular():
    """Junto a la Libreta, en Documentos/Brooh (se calcula al usarla: las pruebas cambian la Libreta de lugar)."""
    return Path(libreta.CARPETA_LIBRETA).parent / "Del celular"


def nombre_seguro(nombre):
    """El nombre que mandó el celular, sin carpetas ni caracteres que Windows no acepta. None si es un programa."""
    nombre = unicodedata.normalize("NFC", str(nombre or "")).replace("\\", "/").split("/")[-1]
    nombre = "".join(c for c in nombre if c.isprintable() and c not in '<>:"|?*').strip(" .")[:90].strip(" .")
    base, punto, extension = nombre.rpartition(".")
    if not punto:
        base, extension = nombre, ""
    if ("." + extension.lower()) in EXTENSIONES_PROGRAMAS:
        return None
    if not base or base.split(".")[0].upper() in RESERVADOS:
        base = "foto"
    elif re.fullmatch(r"[0-9A-Fa-f-]{20,}", base):          # el iPhone manda códigos como 0287DD50-ECE5-…: no dicen nada
        base = time.strftime("Foto %d-%m %H.%M")
    return f"{base}.{extension}" if extension else base


def lugar_libre(carpeta, nombre):
    """Si ya hay un archivo con ese nombre, le pone (2), (3)..."""
    destino = carpeta / nombre
    numero = 2
    while destino.exists():
        destino = carpeta / f"{Path(nombre).stem} ({numero}){Path(nombre).suffix}"
        numero += 1
    return destino


def ip_de_mac():
    """En Mac se lee de sus tarjetas de red (en0, en1…; las VPN se llaman distinto). Preguntar con un socket pide el permiso de
    «Red local», y si dices que no parece que no hay wifi. Recibir archivos no necesita ese permiso."""
    import psutil
    encendidas, tarjetas = psutil.net_if_stats(), psutil.net_if_addrs()
    for nombre in sorted((n for n in tarjetas if re.fullmatch(r"en\d+", n)), key=lambda n: int(n[2:])):
        for direccion in tarjetas[nombre] if nombre in encendidas and encendidas[nombre].isup else ():
            if direccion.family == socket.AF_INET and not direccion.address.startswith(("127.", "0.", "169.254.")):
                return direccion.address
    return None


def ip_de_tu_red():
    """La dirección de esta compu en tu wifi. Conectar un socket UDP no manda nada: solo pregunta por dónde saldría."""
    if ES_MAC:
        return ip_de_mac()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.168.255.255", 1))
            ip = s.getsockname()[0]
        except OSError:
            return None
    return None if ip.startswith(("127.", "0.")) else ip


PAGINA = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Brooh</title>
<style>body{font-family:system-ui,sans-serif;background:#14161c;color:#eef0f5;margin:0;padding:32px 20px;text-align:center}
h1{font-size:22px;font-weight:600;margin:8px 0 4px}p{color:#a9afbd;margin:0 0 28px}
label{display:block;background:#4b7bff;color:#fff;border-radius:16px;padding:20px;font-size:18px;font-weight:600}
input{display:none}#lista{margin-top:24px;text-align:left}.f{padding:10px 4px;border-bottom:1px solid #262a33;font-size:15px}
.ok{color:#6fd28c}.no{color:#ff7a7a}</style></head><body>
<h1>Manda algo a tu compu</h1><p>Llega a Brooh al instante, por tu propia red.</p>
<label>Elegir fotos o archivos<input id="a" type="file" multiple></label><div id="lista"></div>
<script>
const a=document.getElementById('a'),lista=document.getElementById('lista');
a.onchange=async()=>{for(const f of a.files){const d=document.createElement('div');d.className='f';
d.textContent=f.name+': mandando';lista.prepend(d);
if(f.size>MAXIMO){d.textContent=f.name+': es más grande que 50 MB';d.className='f no';continue}
try{const r=await fetch(location.pathname+'/subir',{method:'POST',headers:{'X-Nombre':encodeURIComponent(f.name)},body:f});
const t=await r.text();d.textContent=f.name+': '+t;d.className='f '+(r.ok?'ok':'no')}
catch(e){d.textContent=f.name+': no llegó. Revisa que sigas en el mismo wifi';d.className='f no'}}a.value=''};
</script></body></html>""".replace("MAXIMO", str(MAXIMO_ARCHIVO))


class Servidor(ThreadingHTTPServer):
    server_bind = TCPServer.server_bind      # el de siempre también busca el nombre de tu compu en la red: en Mac congelaba a Brooh 35 s


class Recibidor(QObject):
    """El servidor que recibe del celular. llego(ruta) cada archivo; conectado() la primera vez que abre la página."""
    llego = Signal(str)
    conectado = Signal()

    def __init__(self):
        super().__init__()
        self.servidor = None
        self.codigo, self.direccion = "", ""
        self.ultimo_uso = time.monotonic()
        self.recibidos = 0
        self.ya_se_conecto = False

    def encender(self):
        """Devuelve la dirección para el QR, o None si no hay red."""
        if self.servidor is not None:
            return self.direccion
        ip = ip_de_tu_red()
        if ip is None:
            return None
        self.codigo, self.recibidos, self.ya_se_conecto = secrets.token_urlsafe(16), 0, False
        recibidor = self

        class Atiende(BaseHTTPRequestHandler):
            server_version, sys_version = "Brooh", ""            # no dice qué programa ni qué versión es
            timeout = 30                                          # una conexión que no manda nada se cierra sola

            def log_message(self, *args):
                pass

            def contestar(self, codigo, texto, tipo="text/plain; charset=utf-8"):
                cuerpo = texto.encode("utf-8")
                self.send_response(codigo)
                self.send_header("Content-Type", tipo)
                self.send_header("Content-Length", str(len(cuerpo)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
                                 "style-src 'unsafe-inline'; connect-src 'self'; form-action 'none'; frame-ancestors 'none'")
                try:
                    self.end_headers()
                    self.wfile.write(cuerpo)
                except OSError:                                   # el celular ya se fue: nada que contestar
                    pass

            def finish(self):
                """Al terminar, tira lo que el celular siga mandando. Si se cuelga antes, el celular pierde la respuesta."""
                super().finish()
                limite = time.monotonic() + SEGUNDOS_AL_DESPEDIRSE
                try:
                    self.connection.shutdown(socket.SHUT_WR)      # «ya contesté»: el celular lee la respuesta y cuelga
                    while (queda := limite - time.monotonic()) > 0:
                        self.connection.settimeout(queda)
                        if not self.connection.recv(65536):
                            break
                except OSError:                                   # ya colgó, o tardó demasiado
                    pass

            def es_suyo(self, ruta):
                """¿La ruta trae el código secreto de esta vez? (comparación de tiempo constante)."""
                partes = urllib.parse.urlsplit(self.path).path.strip("/").split("/")
                return (len(partes) == len(ruta) + 1 and bool(recibidor.codigo)
                        and hmac.compare_digest(partes[0].encode("utf-8", "replace"), recibidor.codigo.encode())
                        and partes[1:] == ruta)

            def do_GET(self):
                if not self.es_suyo([]):
                    return self.contestar(404, "No existe")
                recibidor.ultimo_uso = time.monotonic()
                if not recibidor.ya_se_conecto:
                    recibidor.ya_se_conecto = True
                    recibidor.conectado.emit()
                self.contestar(200, PAGINA, "text/html; charset=utf-8")

            def do_POST(self):
                if not self.es_suyo(["subir"]):
                    return self.contestar(404, "No existe")
                recibidor.ultimo_uso = time.monotonic()
                try:
                    largo = int(self.headers.get("Content-Length", ""))
                except ValueError:
                    return self.contestar(411, "falta el tamaño")
                nombre = nombre_seguro(urllib.parse.unquote(self.headers.get("X-Nombre", "")))
                if nombre is None:
                    return self.contestar(415, "los programas no se pueden mandar")
                if largo <= 0 or largo > MAXIMO_ARCHIVO:
                    return self.contestar(413, "es más grande que 50 MB")
                if recibidor.recibidos >= MAXIMO_POR_VEZ:
                    return self.contestar(429, "ya mandaste muchos; cierra y abre la ventana")
                carpeta = carpeta_celular()
                try:
                    carpeta.mkdir(parents=True, exist_ok=True)
                    libre = shutil.disk_usage(carpeta).free
                except OSError as error:
                    registro.warning("Del celular: no puedo guardar en Documentos (%s)", type(error).__name__)
                    return self.contestar(500, "tu compu no me deja guardar en Documentos")
                if libre < largo + 200 * 1024 * 1024:
                    return self.contestar(507, "la compu no tiene espacio")
                temporal = carpeta / f".llegando-{secrets.token_hex(6)}"
                try:
                    with open(temporal, "wb") as archivo:
                        falta = largo
                        while falta:
                            trozo = self.rfile.read(min(65536, falta))
                            if not trozo:
                                raise ConnectionError("se cortó")
                            archivo.write(trozo)
                            falta -= len(trozo)
                    destino = lugar_libre(carpeta, nombre)
                    os.replace(temporal, destino)
                except (OSError, ConnectionError):
                    with contextlib.suppress(OSError):
                        temporal.unlink(missing_ok=True)
                    return self.contestar(500, "no llegó completo, intenta otra vez")
                recibidor.recibidos += 1
                registro.info("Del celular: llegó %s", destino.suffix)
                recibidor.llego.emit(str(destino))
                self.contestar(200, "listo, ya está en tu compu")

            def do_PUT(self):
                self.contestar(405, "No")
            do_DELETE = do_HEAD = do_OPTIONS = do_PATCH = do_PUT

        try:
            self.servidor = Servidor((ip, 0), Atiende)
        except OSError as error:
            registro.info("Del celular: no pude encender (%s)", error)
            return None
        self.servidor.daemon_threads = True
        self.direccion = f"http://{ip}:{self.servidor.server_address[1]}/{self.codigo}"
        self.ultimo_uso = time.monotonic()
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        registro.info("Del celular: encendido en tu red local")
        return self.direccion

    def apagar(self):
        if self.servidor is not None:
            servidor, self.servidor = self.servidor, None
            threading.Thread(target=lambda: (servidor.shutdown(), servidor.server_close()), daemon=True).start()
            self.codigo = self.direccion = ""
            registro.info("Del celular: apagado")

    def sin_uso(self):
        return self.servidor is not None and time.monotonic() - self.ultimo_uso > MINUTOS_SIN_USO * 60


def imagen_qr(texto, lado):
    """El código QR, negro sobre blanco con su margen (la cámara lo necesita), de lado x lado píxeles."""
    qr = segno.make(texto, error="m")
    filas = list(qr.matrix_iter(scale=1, border=4))
    n = len(filas)
    imagen = QImage(n, n, QImage.Format_RGB32)
    for y, fila in enumerate(filas):
        for x, oscuro in enumerate(fila):
            imagen.setPixel(x, y, 0xFF000000 if oscuro else 0xFFFFFFFF)
    return imagen.scaled(lado, lado, Qt.KeepAspectRatio, Qt.FastTransformation)   # sin suavizar: cuadritos nítidos


class VentanaCelular(VentanaPintada):
    """A la izquierda el QR; a la derecha lo que llegó (arrástralo a otra app o tócalo para abrirlo)."""
    ANCHO, ALTO, TITULO = 600, 400, "Del celular"
    FILAS = 6

    def __init__(self, brooh):
        super().__init__(brooh)
        self.recibidor = Recibidor()
        self.recibidor.llego.connect(self.al_llegar)
        self.recibidor.conectado.connect(self.al_conectar)
        self.direccion, self.qr, self.estado = None, None, ""
        self.negada = False                                 # ¿la computadora no nos deja usar Documentos?
        self.llegados = []                                  # rutas, lo más nuevo primero
        self.miniaturas = {}
        self.desde = 0
        self.ver_pasos = False                              # con archivos, «Cómo funciona» vuelve a enseñar los pasos
        self.de_mouse = None                                 # dónde presionaste una fila (para saber si la arrastras)
        self.reloj_apagar = QTimer(self)
        self.reloj_apagar.timeout.connect(self.revisar_uso)
        self.reloj_apagar.start(20_000)

    # ---------- encender y apagar ----------
    def mostrar(self):
        self.encender()
        super().mostrar()

    def encender(self):
        self.direccion = self.recibidor.encender()
        self.qr = imagen_qr(self.direccion, 400) if self.direccion else None
        self.estado = "espera" if self.direccion else "sin_red"
        carpeta = carpeta_celular()
        try:
            if ES_MAC:                                      # que pregunte ahora por Documentos, y no con el celular ya mandando
                carpeta.mkdir(parents=True, exist_ok=True)
            if not self.llegados and carpeta.is_dir():      # lo último que llegó otras veces
                viejos = sorted((r for r in carpeta.iterdir() if r.is_file() and not r.name.startswith(".")),
                                key=lambda r: r.stat().st_mtime, reverse=True)
                self.llegados = [str(r) for r in viejos[:30]]
            self.negada = False
        except OSError as error:
            registro.warning("Del celular: no puedo usar Documentos (%s)", type(error).__name__)
            self.negada = True
        self.update()

    def revisar_uso(self):
        if self.recibidor.sin_uso():
            self.recibidor.apagar()
            self.direccion, self.qr, self.estado = None, None, "dormido"
            self.update()

    def closeEvent(self, evento):
        self.recibidor.apagar()
        super().closeEvent(evento)

    def al_conectar(self):
        self.estado = "conectado"
        self.brooh.sonar("listo")
        self.update()

    def al_llegar(self, ruta):
        if ruta in self.llegados:
            self.llegados.remove(ruta)
        self.llegados.insert(0, ruta)
        self.desde, self.ver_pasos = 0, False
        self.estado = "conectado"
        self.update()

    # ---------- dónde está cada cosa ----------
    def caja_qr(self):
        t = self.tarjeta()
        return QRectF(t.left() + 34, t.top() + 78, 210, 210)

    def zonas(self):
        zonas = super().zonas()
        t = self.tarjeta()
        if self.estado in ("sin_red", "dormido"):
            caja = self.caja_qr()
            zonas["encender"] = QRectF(caja.left() + 35, caja.bottom() - 40, caja.width() - 70, 32)
        x, ancho = t.left() + 278, t.width() - 278 - 26
        if self.llegados:
            zonas["como"] = QRectF(t.right() - 26 - 130, t.top() + 42, 130, 20)
        if self.pasos_a_la_vista():
            return zonas
        for i, ruta in enumerate(self.llegados[self.desde:self.desde + self.FILAS]):
            fila = QRectF(x, t.top() + 78 + i * 40, ancho, 36)
            zonas[f"quitar={self.desde + i}"] = QRectF(fila.right() - 34, fila.top() + 4, 28, 28)
            zonas[f"fila={self.desde + i}"] = fila
        if self.llegados:
            abajo = t.bottom() - 52
            zonas["pdf"] = QRectF(x, abajo, 134, 32)
            zonas["libreta"] = QRectF(x + 142, abajo, 104, 32)
            zonas["carpeta"] = QRectF(t.right() - 26 - 40, abajo, 40, 32)
        return zonas

    def pasos_a_la_vista(self):
        return not self.llegados or self.ver_pasos

    def ayuda_de(self, zona):
        if zona.startswith("fila="):
            return "Arrástralo a otra app o tócalo para abrirlo"
        if zona.startswith("quitar="):
            return "Mandar a la papelera"
        return {"pdf": "Une las fotos y los PDF en uno solo", "libreta": "Guárdalos como tarea",
                "carpeta": "Abrir la carpeta Del celular"}.get(zona) or super().ayuda_de(zona)

    def existentes(self):
        return [Path(r) for r in self.llegados if Path(r).is_file()]

    def al_tocar(self, zona, punto):
        if zona == "encender":
            self.encender()
        elif zona == "como":
            self.ver_pasos = not self.ver_pasos
        elif zona.startswith("quitar="):
            ruta = self.llegados.pop(int(zona[7:]))
            if Path(ruta).is_file() and not QFile.moveToTrash(ruta):     # a la papelera: si te equivocaste, ahí está
                self.llegados.insert(int(zona[7:]), ruta)
            self.miniaturas.pop(ruta, None)
            self.desde = int(limitar(self.desde, 0, max(0, len(self.llegados) - self.FILAS)))
        elif zona.startswith("fila="):
            ruta = Path(self.llegados[int(zona[5:])])
            if not ruta.is_file():
                self.llegados.remove(str(ruta))
            elif ruta.suffix.lower() not in EXTENSIONES_PROGRAMAS:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(ruta)))
        elif zona == "pdf":
            archivos = [r for r in self.existentes() if r.suffix.lower() in FORMATOS_ACEPTADOS]
            if archivos:
                self.brooh.agregar_archivos(archivos)
        elif zona == "libreta":
            if self.existentes():
                self.brooh.abrir_libreta()
                self.brooh.ventana_libreta.recibir(self.existentes()[:10])
        elif zona == "carpeta":
            with contextlib.suppress(OSError):
                carpeta_celular().mkdir(parents=True, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(carpeta_celular())))
        else:
            super().al_tocar(zona, punto)
        self.update()

    def wheelEvent(self, evento):
        paso = 1 if evento.angleDelta().y() < 0 else -1
        self.desde = int(limitar(self.desde + paso, 0, max(0, len(self.llegados) - self.FILAS)))
        self.update()

    # ---------- arrastrar a otra app ----------
    def mousePressEvent(self, evento):
        zona = self.zona_en(evento.position() / self.escala_ventana())
        self.de_mouse = (zona, evento.position()) if zona and zona.startswith("fila=") else None
        super().mousePressEvent(evento)

    def mouseMoveEvent(self, evento):
        if self.de_mouse and (evento.position() - self.de_mouse[1]).manhattanLength() > 8:
            ruta = Path(self.llegados[int(self.de_mouse[0][5:])])
            self.de_mouse = self.presionado = None
            if ruta.is_file():
                datos = QMimeData()
                datos.setUrls([QUrl.fromLocalFile(str(ruta))])
                arrastre = QDrag(self)
                arrastre.setMimeData(datos)
                arrastre.setPixmap(self.miniatura(ruta).scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                arrastre.exec(Qt.CopyAction)                 # solo copiar: tu archivo se queda en su carpeta
            return
        super().mouseMoveEvent(evento)

    def mouseReleaseEvent(self, evento):
        self.de_mouse = None
        super().mouseReleaseEvent(evento)

    # ---------- dibujo ----------
    def miniatura(self, ruta):
        clave = str(ruta)
        if clave not in self.miniaturas:
            lector = QImageReader(clave)
            lector.setAutoTransform(True)                    # las fotos del celular vienen giradas
            foto = QPixmap()
            if lector.canRead() and lector.size().isValid():
                lector.setScaledSize(lector.size().scaled(64, 64, Qt.KeepAspectRatio))
                foto = QPixmap.fromImage(lector.read())
            if foto.isNull():
                foto = QFileIconProvider().icon(QFileInfo(clave)).pixmap(48, 48)
            if len(self.miniaturas) > 80:
                self.miniaturas.clear()
            self.miniaturas[clave] = foto
        return self.miniaturas[clave]

    PASOS = (("Escanea el código", "Con la cámara de tu celular. Los dos en el mismo wifi"),
             ("Elige fotos o archivos", "O toma una foto en ese momento"),
             ("Aparecen aquí", "Arrástralos a otra app, únelos en PDF o mándalos a la Libreta"))

    def pintar_pasos(self, pintor, caja):
        """Qué hace esta ventana, en tres pasos y una línea de seguridad: para quien la abre por primera vez."""
        y = caja.top() + 4
        for numero, (que, como) in enumerate(self.PASOS, 1):
            circulo = QRectF(caja.left(), y, 26, 26)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(con_transparencia(COLOR_LUZ, 55))
            pintor.drawEllipse(circulo)
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(circulo, Qt.AlignCenter, str(numero))
            pintor.drawText(QRectF(caja.left() + 38, y, caja.width() - 38, 20), Qt.AlignLeft | Qt.AlignVCenter, que)
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(caja.left() + 38, y + 20, caja.width() - 38, 34), Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, como)
            y += 62
        linea = QRectF(caja.left(), y + 8, caja.width(), 62 if self.negada else 40)
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(color_ventana("vidrio", 12))
        pintor.drawRoundedRect(linea, 10, 10)
        color = color_ventana("texto" if self.negada else "suave")
        pintar_icono(pintor, "candado", QPointF(linea.left() + 18, linea.center().y()), 0.75, color)
        pintor.setFont(self.fuente_chica)
        pintor.setPen(color)
        pintor.drawText(linea.adjusted(34, 0, -8, 0), Qt.AlignLeft | Qt.AlignVCenter | Qt.TextWordWrap,
                        ". ".join(libreta.SIN_DOCUMENTOS) if self.negada else
                        "Solo por tu wifi, sin internet. Nadie puede ver tu compu desde el celular")

    def pintar_contenido(self, pintor):
        t, zonas = self.tarjeta(), self.zonas()
        pintor.setFont(self.fuente_chica)                    # el título lo pinta VentanaPintada: aquí solo lo de abajo
        pintor.setPen(color_ventana("suave"))
        pintor.drawText(QRectF(t.left() + 24, t.top() + 42, 420, 20), Qt.AlignLeft | Qt.AlignVCenter,
                        "Manda fotos y archivos de tu celular a esta compu")
        # el QR, en su tarjeta blanca
        caja = self.caja_qr()
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor(255, 255, 255) if self.qr else color_ventana("vidrio", 16))
        pintor.drawRoundedRect(caja, 16, 16)
        if self.qr:
            pintor.drawImage(caja.adjusted(8, 8, -8, -8), self.qr)
        else:
            pintar_icono(pintor, "celular", QPointF(caja.center().x(), caja.top() + 64), 2.4, color_ventana("suave"))
            pintor.setFont(self.fuente_negrita)
            pintor.setPen(color_ventana("texto"))
            pintor.drawText(QRectF(caja.left(), caja.top() + 104, caja.width(), 20), Qt.AlignCenter,
                            "Sin red" if self.estado == "sin_red" else "Me dormí para cuidar tu red")
            pintor.setFont(self.fuente_chica)
            pintor.setPen(color_ventana("suave"))
            pintor.drawText(QRectF(caja.left() + 12, caja.top() + 124, caja.width() - 24, 34), Qt.AlignCenter | Qt.TextWordWrap,
                            "Conéctate a un wifi" if self.estado == "sin_red" else "Pasaron 10 minutos sin usarme")
            self.boton(pintor, zonas["encender"], "Intentar otra vez" if self.estado == "sin_red" else "Despertar", "encender",
                       principal=True)
        textos = {"espera": ("Escanéalo con la cámara de tu celular", "Los dos en el mismo wifi"),
                  "conectado": ("Tu celular está conectado", "Lo que mandes aparece aquí"),
                  "sin_red": ("", ""), "dormido": ("", "")}
        primera, segunda = textos.get(self.estado, ("", ""))
        pintor.setFont(self.fuente_negrita)
        pintor.setPen(COLOR_LUZ if self.estado == "conectado" else color_ventana("texto"))
        pintor.drawText(QRectF(caja.left() - 20, caja.bottom() + 10, caja.width() + 40, 18), Qt.AlignCenter, primera)
        pintor.setFont(self.fuente_chica)
        pintor.setPen(color_ventana("suave"))
        pintor.drawText(QRectF(caja.left() - 20, caja.bottom() + 28, caja.width() + 40, 16), Qt.AlignCenter, segunda)
        # lo que llegó
        x = t.left() + 278
        if "como" in zonas:
            pintor.setFont(self.fuente_chica)
            pintor.setPen(COLOR_LUZ if self.encima == "como" else color_ventana("suave"))
            pintor.drawText(zonas["como"], Qt.AlignRight | Qt.AlignVCenter, "Ver lo que llegó" if self.ver_pasos else "Cómo funciona")
        if self.pasos_a_la_vista():
            self.pintar_pasos(pintor, QRectF(x, t.top() + 78, t.right() - 26 - x, 230))
            return
        for zona, rect in zonas.items():
            if not zona.startswith("fila="):
                continue
            ruta = Path(self.llegados[int(zona[5:])])
            esta = ruta.is_file()
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(color_ventana("vidrio", 26 if self.encima == zona else 10))
            pintor.drawRoundedRect(rect, 10, 10)
            if esta:
                foto = self.miniatura(ruta)
                lado = foto.deviceIndependentSize().scaled(28, 28, Qt.KeepAspectRatio)
                pintor.drawPixmap(QRectF(rect.left() + 8 + (28 - lado.width()) / 2, rect.center().y() - lado.height() / 2,
                                         lado.width(), lado.height()), foto, QRectF(foto.rect()))
            indice = zona[5:]
            vivo = self.encima in (zona, f"quitar={indice}")
            pintor.setFont(self.fuente)
            pintor.setPen(color_ventana("texto") if esta else color_ventana("suave"))
            ancho = int(rect.width() - (88 if vivo else 56))
            pintor.drawText(QRectF(rect.left() + 44, rect.top(), ancho, rect.height()), Qt.AlignLeft | Qt.AlignVCenter,
                            pintor.fontMetrics().elidedText(ruta.name if esta else "Ya no está", Qt.ElideMiddle, ancho))
            if vivo:                                         # la ✕ sale solo en la fila bajo el mouse
                quitar = zonas[f"quitar={indice}"]
                color = self.boton_redondo(pintor, quitar.center(), f"quitar={indice}", 12)
                pintor.setPen(QPen(color, 1.5, Qt.SolidLine, Qt.RoundCap))
                c = quitar.center()
                pintor.drawLine(c + QPointF(-3.5, -3.5), c + QPointF(3.5, 3.5))
                pintor.drawLine(c + QPointF(-3.5, 3.5), c + QPointF(3.5, -3.5))
        self.boton(pintor, zonas["pdf"], "Unir en PDF", "pdf", principal=True)
        self.boton(pintor, zonas["libreta"], "A la Libreta", "libreta")
        self.boton(pintor, zonas["carpeta"], "", "carpeta")
        pintar_icono(pintor, "folder", zonas["carpeta"].center(), 0.9, color_ventana("texto"))
