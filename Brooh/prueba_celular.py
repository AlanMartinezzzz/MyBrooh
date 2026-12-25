"""Revisa «Del celular» sin tocar tu ~/.brooh ni tu red:  python prueba_celular.py
Intenta entrar sin el código, subir programas, nombres con carpetas, archivos gigantes y leer tus archivos."""
import http.client
import json
import os
import socket
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen")
(casa / ".brooh").mkdir()
(casa / ".brooh" / "config.json").write_text(json.dumps({"intro": False, "recorrido_visto": True, "musica": False}))
import libreta
libreta.CARPETA_LIBRETA = casa / "Libreta"                  # nunca la Libreta real
from main import *
import celular
from PySide6.QtTest import QTest

app = QApplication(sys.argv)
celular.ip_de_tu_red = lambda: "127.0.0.1"                 # la prueba no sale de esta compu (ni pide permiso al firewall)
carpeta = celular.carpeta_celular()
assert carpeta == casa / "Del celular"

# ---------- nombres ----------
n = celular.nombre_seguro
assert n("../../Windows/system32/a.png") == "a.png" and n("..\\..\\b.jpg") == "b.jpg"
assert n("C:\\x\\CON.txt") == "foto.txt" and n("nul") == "foto" and n("") == "foto" and n("...") == "foto"
assert n("virus.exe") is None and n("x.PDF.bat") is None and n("atajo.lnk") is None and n("a.ps1") is None
assert n('ta<re>a:"1"|?*.docx') == "tarea1.docx" and n("foto\x00.jpg") == "foto.jpg"
assert len(n("a" * 300 + ".jpg")) <= 90
assert n("0287DD50-ECE5-4A1B-9F81-7D6BCF000000.jpeg").startswith("Foto ") and n("IMG_2045.HEIC") == "IMG_2045.HEIC"

# ---------- el servidor ----------
r = celular.Recibidor()
llegaron, conecto = [], []
r.llego.connect(llegaron.append)
r.conectado.connect(lambda: conecto.append(1))
direccion = r.encender()
partes = urllib.parse.urlsplit(direccion)
codigo = partes.path.strip("/")
assert partes.hostname == "127.0.0.1" and len(codigo) >= 22                  # 16 bytes al azar = 128 bits
assert r.encender() == direccion                                               # encender dos veces no abre otro


def pedir(metodo, ruta, cuerpo=None, encabezados=None):
    c = http.client.HTTPConnection(partes.hostname, partes.port, timeout=10)
    c.request(metodo, ruta, body=cuerpo, headers=encabezados or {})
    respuesta = c.getresponse()
    datos = respuesta.read()
    c.close()
    QTest.qWait(30)                                                            # que lleguen las señales
    return respuesta.status, datos, respuesta


def subir(nombre, datos, codigo_usado=None, **extra):
    return pedir("POST", f"/{codigo_usado or codigo}/subir", datos,
                 {"X-Nombre": urllib.parse.quote(nombre), "Content-Length": str(len(datos)), **extra})


# sin el código: nada
secreto = casa / "secreto.txt"
secreto.write_text("no lo leas")
for ruta in ("/", "/subir", f"/{codigo[:-1]}", f"/{codigo}x", f"/x{codigo}", f"/{codigo}/../secreto.txt",
             f"/{codigo}/secreto.txt", "/../../secreto.txt", f"/{codigo}/subir/../../x"):
    estado, datos, _ = pedir("GET", ruta)
    assert estado == 404 and b"no lo leas" not in datos, ruta
assert subir("a.jpg", b"hola", codigo_usado="adivinado")[0] == 404
assert not conecto and not carpeta.exists()

# con el código: solo la página de subir
estado, pagina, respuesta = pedir("GET", f"/{codigo}")
assert estado == 200 and b"Manda algo a tu compu" in pagina and conecto == [1]
assert respuesta.getheader("Server", "").startswith("Brooh") and "Python" not in respuesta.getheader("Server", "")
assert "default-src 'none'" in respuesta.getheader("Content-Security-Policy") and respuesta.getheader("Cache-Control") == "no-store"
pedir("GET", f"/{codigo}")
assert conecto == [1]                                                          # el aviso sale una vez
for metodo in ("PUT", "DELETE", "PATCH", "OPTIONS"):
    assert pedir(metodo, f"/{codigo}/subir", b"x", {"Content-Length": "1"})[0] == 405, metodo

# subir
assert subir("Tarea 1.jpg", b"\xff\xd8foto")[0] == 200
assert subir("Tarea 1.jpg", b"\xff\xd8otra")[0] == 200                       # no se pisa: (2)
assert subir("../../fuera.png", b"png")[0] == 200
assert sorted(p.name for p in carpeta.iterdir()) == ["Tarea 1 (2).jpg", "Tarea 1.jpg", "fuera.png"]
assert not (casa / "fuera.png").exists() and (carpeta / "Tarea 1.jpg").read_bytes() == b"\xff\xd8foto"
assert [Path(x).name for x in llegaron] == ["Tarea 1.jpg", "Tarea 1 (2).jpg", "fuera.png"]

# lo que no se acepta
assert subir("instalar.exe", b"MZ")[0] == 415 and subir("x.bat", b"@echo")[0] == 415
assert pedir("POST", f"/{codigo}/subir", b"", {"X-Nombre": "a.jpg", "Content-Length": "0"})[0] == 413
assert pedir("POST", f"/{codigo}/subir", b"", {"X-Nombre": "a.jpg", "Content-Length": "tres"})[0] == 411
grande = str(celular.MAXIMO_ARCHIVO + 1)
assert pedir("POST", f"/{codigo}/subir", b"", {"X-Nombre": "a.jpg", "Content-Length": grande})[0] == 413
# el motivo llega aunque el celular siga mandando el archivo rechazado
for _ in range(5):
    estado, motivo, _r = subir("instalar grande.exe", b"M" * 4 * 1024 * 1024)
    assert estado == 415 and "programas" in motivo.decode("utf-8")
assert f"f.size>{celular.MAXIMO_ARCHIVO}" in celular.PAGINA                    # la página avisa antes de mandar uno enorme
celular.SEGUNDOS_AL_DESPEDIRSE = 0.5                                           # y quien no cuelga no deja a Brooh esperando
with socket.create_connection((partes.hostname, partes.port), timeout=5) as terco:
    terco.sendall(f"PUT /{codigo}/subir HTTP/1.1\r\nHost: x\r\nContent-Length: 9\r\n\r\n".encode())
    empezo, colgo = time.monotonic(), False
    while time.monotonic() - empezo < 4 and not colgo:
        time.sleep(0.1)
        try:
            terco.sendall(b"x")
        except OSError:
            colgo = True
    assert colgo, "Brooh sigue escuchando a quien no cuelga"
celular.SEGUNDOS_AL_DESPEDIRSE = 10
r.recibidos = celular.MAXIMO_POR_VEZ
assert subir("uno mas.jpg", b"x")[0] == 429
r.recibidos = 3
assert len(list(carpeta.iterdir())) == 3 and len(llegaron) == 3

# un envío cortado no deja archivos a medias
s = socket.create_connection((partes.hostname, partes.port))
s.sendall(f"POST /{codigo}/subir HTTP/1.1\r\nHost: x\r\nX-Nombre: cortado.jpg\r\nContent-Length: 1000\r\n\r\nsolo un poco".encode())
s.shutdown(socket.SHUT_WR)                                                      # se cortó; cuando contesta, ya limpió
s.settimeout(10)
assert s.recv(200).split()[1] == b"500"
s.close()
quedo = [a.name for a in carpeta.iterdir() if a.name.startswith((".llegando-", "cortado"))]
assert not quedo, quedo

# se duerme sin uso y al apagar el código deja de servir
assert not r.sin_uso()
r.ultimo_uso -= celular.MINUTOS_SIN_USO * 60 + 1
assert r.sin_uso()
r.apagar()
assert r.servidor is None and r.codigo == ""
time.sleep(0.3)
try:
    pedir("GET", f"/{codigo}")
    raise AssertionError("sigue contestando después de apagarse")
except OSError:
    pass
nuevo = r.encender()
assert nuevo != direccion                                                      # un código nuevo cada vez
r.apagar()
print("Servidor: bien", flush=True)

# ---------- la ventana ----------
b = Brooh()
b.abrir_celular()
v = b.ventana_celular
assert v.qr is not None and v.qr.width() == 400 and v.estado == "espera"
assert len(v.llegados) == 3                                                    # lo de antes se ve
assert v.qr.pixel(0, 0) == 0xFFFFFFFF                                          # su margen blanco, para la cámara
z = v.zonas()
assert {"fila=0", "pdf", "libreta", "carpeta"} <= set(z)
v.al_tocar("como", None)                                                      # los pasos otra vez, sin botones de archivos
assert v.pasos_a_la_vista() and "fila=0" not in v.zonas() and "pdf" not in v.zonas()
v.repaint()
v.al_tocar("como", None)
assert not v.pasos_a_la_vista() and "fila=0" in v.zonas()
v.repaint()
abiertos = []
celular.QDesktopServices.openUrl = lambda url: abiertos.append(url.toLocalFile()) or True
v.al_tocar("fila=0", None)
assert len(abiertos) == 1 and Path(abiertos[0]).parent == carpeta
programa = carpeta / "raro.cmd"
programa.write_text("echo")
v.al_llegar(str(programa))
v.al_tocar("fila=0", None)
assert len(abiertos) == 1                                                      # Brooh nunca abre un programa
a_pdf = []
b.agregar_archivos = a_pdf.append
v.al_tocar("pdf", None)
assert a_pdf and all(p.suffix.lower() in FORMATOS_ACEPTADOS for p in a_pdf[0]) and programa not in a_pdf[0]
assert b.boton_activo("celular")
basura = []
celular.QFile.moveToTrash = staticmethod(lambda ruta: basura.append(ruta) or True)   # sin tocar tu papelera
antes = list(v.llegados)
v.encima = "fila=1"
v.repaint()                                                                    # la ✕ se pinta en la fila bajo el mouse
assert "quitar=1" in v.zonas() and v.zona_en(v.zonas()["quitar=1"].center()) == "quitar=1"
v.al_tocar("quitar=1", None)
assert basura == [antes[1]] and v.llegados == antes[:1] + antes[2:]
celular.QFile.moveToTrash = staticmethod(lambda ruta: False)                   # si Windows no puede, se queda en la lista
v.al_tocar("quitar=0", None)
assert v.llegados == antes[:1] + antes[2:]
servidor = v.recibidor
v.close()
assert servidor.servidor is None                                              # cerrar la ventana apaga el servidor
celular.ip_de_tu_red = lambda: None                                           # sin wifi: lo dice, no truena
v.encender()
assert v.estado == "sin_red" and v.qr is None and "encender" in v.zonas()
v.repaint()
v.recibidor.apagar()
print("Del celular: bien", flush=True)
