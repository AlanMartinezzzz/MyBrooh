"""Revisa el correo con un Gmail de mentira en tu computadora, sin internet ni tocar tu ~/.brooh:  python prueba_correo.py
Si le das una carpeta, ahí guarda fotos:  python prueba_correo.py C:/fotos estandar"""
import json
import os
import re
import socketserver
import sys
import tempfile
import threading
import time
from email.header import Header
from pathlib import Path

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
fotos = sys.argv[1] if len(sys.argv) > 1 else None
estilo = sys.argv[2] if len(sys.argv) > 2 else "estandar"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts",
                  QT_SCALE_FACTOR="2" if fotos else "1")
(casa / ".brooh").mkdir()
(casa / ".brooh" / "config.json").write_text(json.dumps({"estilo": estilo, "intro": False, "recorrido_visto": True, "musica": False,
                                                        "hoy": False, "rendimiento": False, "sonidos": False}))
from main import *
import ssl
import correo
from PySide6.QtTest import QTest


def fallo(*error):                                         # también los que pasan dentro de Qt, que no detienen el programa
    traceback.print_exception(*error)
    os._exit(1)


sys.excepthook = fallo
CLAVE, CUENTA = "abcdefghijklmnop", "alguien@ejemplo.com"
ahora = time.strftime("%d-%b-%Y %H:%M:%S +0000", time.gmtime(time.time() - 300))
raro = Header("Reunión mañana ☕ con tu equipo", "utf-8").encode()
CARTAS = {                                                 # uid: (importante, encabezados tal como llegan)
    b"3": (True, f"From: \"Ana López\" <ana@ejemplo.com>\r\nSubject: {raro}\r\n\r\n"),
    b"4": (False, "From: Ofertas <promo@tienda.com>\r\nSubject: 50% de descuento\r\n\r\n"),
    b"7": (True, "From: banco@ejemplo.com\r\nSubject: Tu estado de cuenta\r\n de este mes\r\n\r\n"),
    b"8": (True, "From: =?no-existe?B?????= <x@ejemplo.com>\r\n\r\n"),                  # dañado y sin asunto
    b"9": (True, "From: Escuela \u202e<e@ejemplo.com>\r\nSubject: Cambio de horario\r\n\r\n")}
ordenes, cortar = [], []


class GmailDeMentira(socketserver.StreamRequestHandler):
    def handle(self):
        di = lambda texto: self.wfile.write(texto if isinstance(texto, bytes) else texto.encode())
        di("* OK listo\r\n")
        for linea in self.rfile:
            marca, orden = linea.strip().split(b" ", 1)
            ordenes.append(orden.decode())
            que = orden.split()[0].upper()
            if cortar:
                return
            if que == b"CAPABILITY":
                di("* CAPABILITY IMAP4REV1 X-GM-EXT-1\r\n")
            elif que == b"LOGIN" and CLAVE.encode() not in orden:
                di(marca + b" NO [AUTHENTICATIONFAILED] Invalid credentials (Failure)\r\n")
                continue
            elif que == b"EXAMINE":
                di("* 9 EXISTS\r\n")
            elif b"SEARCH" in orden:
                di(b"* SEARCH " + b" ".join(u for u, (si, _) in CARTAS.items() if si or b"important" not in orden) + b"\r\n")
            elif b"FETCH" in orden:
                for uid in orden.split()[2].split(b","):
                    texto = CARTAS[uid][1].encode()
                    di(b'* %s FETCH (X-GM-MSGID %d UID %s INTERNALDATE "%s" BODY[HEADER.FIELDS (FROM SUBJECT)] {%d}\r\n'
                       % (uid, 255 + int(uid), uid, ahora.encode(), len(texto)) + texto + b")\r\n")
            elif que == b"LOGOUT":
                di(b"* BYE adios\r\n" + marca + b" OK\r\n")
                return
            di(marca + b" OK listo\r\n")


servidor = socketserver.ThreadingTCPServer(("127.0.0.1", 0), GmailDeMentira)
servidor.daemon_threads = True
threading.Thread(target=servidor.serve_forever, daemon=True).start()


def conexion_de_mentira(host, ssl_context, timeout):
    assert host == "imap.gmail.com" and ssl_context.verify_mode == ssl.CERT_REQUIRED and ssl_context.check_hostname
    return correo.imaplib.IMAP4("127.0.0.1", servidor.server_address[1], timeout)


correo.imaplib.IMAP4_SSL = conexion_de_mentira
abiertos = []
correo.abrir_enlace_seguro = abiertos.append
if ES_MAC:                                                 # en la prueba no se toca el Llavero de verdad
    llavero = {}
    correo.guardar_clave_segura = lambda clave, servicio: llavero.update({servicio: clave}) or "llavero"
    correo.leer_clave_segura = lambda guardada, servicio: llavero.get(servicio, "")
    correo.borrar_clave_segura = lambda servicio: llavero.pop(servicio, None)
app = QApplication(sys.argv)
cargar_fuentes()
aplicar_tema(estilo=estilo)
b = Brooh()
b.show()
c = b.correo


def esperar():
    limite = time.monotonic() + 10
    while c.revisando:
        assert time.monotonic() < limite, "el hilo no contestó"
        QTest.qWait(10)


def foto(nombre, caja=None):
    imagen = b.grab(caja) if caja else b.grab()
    if fotos:
        imagen.save(f"{fotos}/{estilo}_{nombre}.png")


def despierto(pantalla, despues=0.0):
    b.reloj.stop()
    b.apertura, b.velocidad_apertura, b.pantalla, b.abierto = 1.0, 0.0, pantalla, True
    b.grab()
    c.abierta_desde -= 2                                   # que ya hayan entrado los sobres


ZONA = QRect(500, 0, 400, VENTANA_ALTO)
# ---------- antes de conectar ----------
despierto("correo")
assert "co_conectar" in b.zonas()
foto("sin_conectar", ZONA)
b.accion("co_conectar")
v = b.ventana_ajustes
assert v.seccion == "correo" and {"correo_conectar", "correo_guia"} <= v.zonas().keys()
if fotos:
    v.cambio_seccion = 1.0
    QTest.qWait(700)
    v.grab().save(f"{fotos}/{estilo}_ajustes_pasos.png")
# la guía: se abre dentro de Brooh, con un botón por paso
import cuadros
import ventanas
paginas, pedidos, pedir = [], [], c.pedir_cuenta
ventanas.QDesktopServices = type("Navegador", (), {"openUrl": staticmethod(lambda url: paginas.append(url.toString()))})
c.pedir_cuenta = lambda: pedidos.append(1)
v.al_tocar("correo_guia", None)
m = b.ventana_manual
QTest.qWait(900)
assert not paginas and m.isVisible()
assert [m.paginas[m.pliego * 2 + n][0] for n in (0, 1)] == [ventanas.GUIA_CORREO, "Si Gmail no conecta"]
for zona in ventanas.BOTONES_GUIA:
    assert m.libro().contains(m.zonas()[zona])
if fotos:
    m.grab().save(f"{fotos}/{estilo}_guia.png")
m.al_tocar("correo_pasos", None)
m.al_tocar("correo_claves", None)
m.al_tocar("correo_conectar", None)
assert paginas == list(ventanas.ENLACES_CORREO.values()) and pedidos == [1]
m.ir(0)
assert "correo_conectar" not in m.zonas()                  # los botones solo viven en su hoja
m.close()
c.pedir_cuenta = pedir
QTimer.singleShot(300, lambda: next(e for e in app.activeModalWidget().findChildren(cuadros.Boton) if e.text() == "Ver la guía").click())
c.pedir_cuenta()                                           # «Ver la guía» cierra el cuadro y abre la guía
assert b.ventana_manual.isVisible() and not b.dialogo_abierto and not c.conectado
b.ventana_manual.close()
for cuenta, clave in (("sin arroba", CLAVE), (CUENTA, "corta"), (f"{CUENTA}\r\nA1 DELETE INBOX", CLAVE), (CUENTA, CLAVE[:-1] + '"')):
    c.conectar(cuenta, clave)
    assert not c.revisando and c.estado, cuenta            # ni siquiera sale a internet
assert ordenes == []
c.conectar(CUENTA, "zzzzzzzzzzzzzzzz")                      # mal: se dice y no se guarda nada
esperar()
assert "no aceptó" in c.estado and not c.conectado and not correo.ARCHIVO_CORREO.exists()

# ---------- conectar ----------
b.apertura, b.abierto = 0.0, False
c.conectar(f" {CUENTA} ", "abcd efgh ijkl mnop")            # con espacios, como la enseña Google
esperar()
assert c.conectado and [(m["de"], m["asunto"]) for m in c.correos if m["id"] != "107"] == [
    ("Ana López", "Reunión mañana ☕ con tu equipo"), ("banco@ejemplo.com", "Tu estado de cuenta de este mes"),
    ("Escuela", "Cambio de horario")], c.correos
assert next(m for m in c.correos if m["id"] == "107")["asunto"] == "Sin asunto"                # el dañado no lo tumba
assert c.escondidos == 1 and all(correo.hace_cuanto(m["cuando"]) in ("4 min", "5 min") for m in c.correos)
guardado = correo.ARCHIVO_CORREO.read_text(encoding="utf-8")
registro_texto = ARCHIVO_REGISTRO.read_text(encoding="utf-8") if ARCHIVO_REGISTRO.exists() else ""
assert CLAVE not in guardado and "Ana" not in guardado     # ni la clave tal cual ni lo que dicen tus correos
assert CLAVE not in registro_texto and CUENTA not in registro_texto
permitidas = re.compile(r"CAPABILITY|LOGIN |EXAMINE |UID SEARCH |UID FETCH [\d,]+ \(X-GM-MSGID INTERNALDATE BODY\.PEEK\[HEADER|LOGOUT")
assert all(permitidas.match(o) for o in ordenes), ordenes  # solo lectura: nada de SELECT, STORE, COPY, MOVE ni DELETE
assert not any("spam" in o.lower() for o in ordenes)

# ---------- el sobre ----------
assert c.escena and c.escena["mas"] == 3 and len(c.avisados) == 4
for momento in (0.25, 0.75, 1.2, 1.7, 3.0, 8.8):
    c.escena["desde"] = time.monotonic() - momento
    foto(f"aviso_{momento}", ZONA)
c.escena["desde"] = time.monotonic() - 3
punto = c.rect_aviso().center()
assert b.zona_en(punto) == "co_aviso"
b.actualizar_mascara()
assert b.mask().contains(punto.toPoint())
QTest.mouseClick(b, Qt.LeftButton, pos=punto.toPoint())
assert re.fullmatch(r"https://mail\.google\.com/mail/\?authuser=alguien@ejemplo\.com#all/[0-9a-f]+", abiertos[-1]) and len(c.correos) == 3
assert c.escena is None
c.avisar()
assert c.escena is None                                    # el mismo correo no se avisa dos veces
c.avisados = []
for estorbo in ({"no_molestar": True}, None):              # ocupado: espera, y después sí
    b.config["no_molestar"] = bool(estorbo)
    c.avisar()
    assert bool(c.escena) == (estorbo is None)
c.escena["desde"] -= 60
assert c.rect_aviso() is None and c.escena is None

# ---------- la lista ----------
despierto("correo")
assert len([z for z in b.zonas() if z.startswith("co_abrir_")]) == 3
foto("lista", ZONA)
b.zona_bajo_mouse = "co_quitar_1"
foto("lista_mouse", ZONA)
antes = len(abiertos)
QTest.mouseClick(b, Qt.LeftButton, pos=b.zonas()["co_quitar_1"].center().toPoint())
assert len(c.correos) == 2 and len(abiertos) == antes      # la ✕ quita, no abre
QTest.mouseClick(b, Qt.LeftButton, pos=b.zonas()["co_revisar"].center().toPoint())
esperar()
assert len(c.correos) == 2                                 # lo que quitaste no regresa
maximo, correo.MAXIMO = correo.MAXIMO, 2                     # los que quitaste no ocupan el lugar de los demás
c.revisar()
esperar()
assert len(c.correos) == 2, c.correos
correo.MAXIMO = maximo
b.abrir_ajustes_correo()
assert "correo_desconectar" in b.ventana_ajustes.zonas()
if fotos:
    b.ventana_ajustes.cambio_seccion = 1.0
    QTest.qWait(300)
    b.ventana_ajustes.grab().save(f"{fotos}/{estilo}_ajustes_conectado.png")
b.ventana_ajustes.close()

# ---------- cuando algo falla ----------
cortar.append(1)                                           # sin conexión: se queda la lista y lo sigue intentando
c.revisar()
esperar()
assert "internet" in c.estado and len(c.correos) == 2 and not c.detenido
cortar.clear()
c.conectar(CUENTA, "zzzzzzzzzzzzzzzz")                      # probar otra mala no rompe la que sí sirve
esperar()
assert c.conectado and not c.detenido
c.revisar()
esperar()
assert c.estado == ""
buena, CLAVE = CLAVE, "otraotraotraotra"                   # la anulaste en Google: no insiste
c.revisar()
esperar()
cuantas = len(ordenes)
c.ultima_vez = None
c.paso()
assert c.detenido and not c.revisando and len(ordenes) == cuantas
CLAVE = buena

# ---------- volver a abrir, y desconectar ----------
otro = correo.Correo(b)
assert otro.conectado and otro.quitados == c.quitados and not otro.correos
otro.reloj.stop()
c.accion("co_revisar")
c.desconectar()                                            # lo que venía en camino ya no cuenta
QTest.qWait(400)
assert not c.conectado and c.correos == [] and not correo.ARCHIVO_CORREO.exists()
correo.ARCHIVO_CORREO.write_text('{"cuenta": 5, "clave": [], "avisados": {"a": 1}}')
assert not correo.Correo(b).conectado                      # un archivo dañado no lo tumba
c.conectar(CUENTA, CLAVE)
esperar()
c.correos, c.escondidos = [], 12
despierto("correo")
foto("lista_vacia", ZONA)
despierto("inicio")
foto("barra", ZONA)
assert CLAVE not in (ARCHIVO_REGISTRO.read_text(encoding="utf-8") if ARCHIVO_REGISTRO.exists() else "")
escuela = correo.Correo(b)                                   # Gmail de escuela: el rechazo dice por qué puede ser
escuela.al_llegar(escuela.turno, {"error": "clave", "nueva": ("alumno@uni.edu.mx", "a" * 16)})
assert "escuela" in escuela.estado
escuela.al_llegar(escuela.turno, {"error": "clave", "nueva": ("yo@gmail.com", "a" * 16)})
assert escuela.estado == correo.ERRORES["clave"]
print("Correo: bien", flush=True)
os._exit(0)
