"""Revisa al mini Brooh y la Repisa sin abrir ventanas ni tocar tu ~/.brooh:  python prueba_mini_y_repisa.py
Si le das una carpeta, ahí guarda fotos:  python prueba_mini_y_repisa.py C:/fotos estandar"""
import json
import os
import sys
import tempfile
from pathlib import Path

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
fotos = sys.argv[1] if len(sys.argv) > 1 else None
estilo = sys.argv[2] if len(sys.argv) > 2 else "estandar"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts",
                  QT_SCALE_FACTOR="2" if fotos else "1")
(casa / ".brooh").mkdir()
(casa / ".brooh" / "config.json").write_text(json.dumps({"estilo": estilo, "intro": False, "recorrido_visto": True,
                                                        "musica": False, "hoy": False, "rendimiento": False}))
from main import *
import repisa as modulo_repisa
import ventana_brooh
from mini_brooh import MiniBrooh
from recorrido import CAPITULOS
from PySide6.QtCore import QMimeData
from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent
from PySide6.QtTest import QTest

app = QApplication(sys.argv)
cargar_fuentes()
aplicar_tema(estilo=estilo)
b = Brooh()
b.show()


def foto(nombre):
    if fotos:
        b.grab().save(f"{fotos}/{estilo}_{nombre}.png")


# ---------- dormido: cada estilo tiene su aparato, y lo que tiene vivo cambia al acercarte o con la música ----------
def dormido():
    imagen = QImage(VENTANA_ANCHO, 54, QImage.Format_ARGB32_Premultiplied)
    imagen.fill(Qt.transparent)
    pintor = QPainter(imagen)
    b.pintar_cuerpo_dormido(pintor, QRectF(VENTANA_ANCHO / 2 - 60, 0, 120, 54))
    pintor.end()
    return imagen


aparatos = []
for nombre, _ in ESTILOS:
    b.config["estilo"] = nombre
    b.usar_tema()
    quieto = dormido()
    assert quieto not in aparatos, f"{nombre} usa el aparato de otro estilo"
    aparatos.append(quieto)
    b.rapidos, b.mini, b.golpe = 1.0, 1.0, 1.0
    assert (dormido() != quieto) == (nombre != "estandar"), nombre
    b.rapidos = b.mini = b.golpe = 0.0
b.config["estilo"] = estilo
b.usar_tema()


def soltar(datos, punto, nombre=None, mover=True):
    """Como si arrastraras algo desde otra app. Devuelve la acción que Brooh le contestó."""
    todas, izq = Qt.CopyAction | Qt.MoveAction, Qt.LeftButton
    app.sendEvent(b, QDragEnterEvent(punto.toPoint(), todas, datos, izq, Qt.NoModifier))
    b.apertura = 1.0
    if mover:
        app.sendEvent(b, QDragMoveEvent(punto.toPoint(), todas, datos, izq, Qt.NoModifier))
    if nombre:
        foto(nombre)
    evento = QDropEvent(punto, todas, datos, izq, Qt.NoModifier)
    evento.setDropAction(Qt.MoveAction)
    app.sendEvent(b, evento)
    return evento.dropAction()


def con(*rutas, texto=None):
    datos = QMimeData()
    if rutas:
        datos.setUrls([QUrl.fromLocalFile(str(r)) for r in rutas])
    if texto:
        datos.setText(texto)
    return datos


# ---------- la Repisa ----------
r = b.repisa
zip_, pdf, imagen = casa / "proyecto final.zip", casa / "Informe.pdf", casa / "playa.png"
zip_.write_bytes(b"PK")
pdf.write_bytes(b"%PDF-1.4")
dibujo = QImage(400, 240, QImage.Format_RGB32)
dibujo.fill(QColor(90, 150, 220))
dibujo.save(str(imagen))
guardar, a_pdf = (m.center() for m in r.mitades())
entregados = []
b.agregar_archivos = entregados.append                    # sin abrir la ventanilla de verdad

b.pantalla, b.apertura = "repisa", 1.0
foto("repisa_vacia")
assert soltar(con(zip_), a_pdf, "soltar_zip") == Qt.CopyAction         # nunca «mover»
assert [c["ruta"] for c in r.cosas] == [zip_.as_posix()] and b.pantalla == "repisa"
soltar(con(pdf), a_pdf, "elegir_pdf")
assert entregados == [[pdf]] and len(r.cosas) == 1                     # mitad derecha: PDF, como antes
soltar(con(pdf), guardar, "elegir_repisa", mover=False)                # sin mover el mouse también cuenta la mitad
assert len(entregados) == 1 and len(r.cosas) == 2
soltar(con(pdf), guardar)
assert len(r.cosas) == 2 and b.pantalla == "aviso"                     # repetido: no se duplica
soltar(con(imagen), guardar)
soltar(con(texto="Nos vemos el viernes a las 5 en la biblioteca"), guardar)
assert r.cosas[0] == {"texto": "Nos vemos el viernes a las 5 en la biblioteca"}
assert modulo_repisa.Repisa(b).cosas == r.cosas                        # se recuerda al volver a abrir
b.pantalla, b.apertura = "repisa", 1.0
foto("repisa_llena")


def revisar_disco(cosa):
    """Espera a que el hilo de la Repisa termine de mirar ese archivo."""
    r.revisadas.clear()
    r.existe(cosa)
    while r.revisando:
        QTest.qWait(10)
    return r.existe(cosa)


for cosa in r.cosas:
    assert revisar_disco(cosa)
assert not r.dibujo({"ruta": imagen.as_posix()}).isNull() and imagen.as_posix() in r.dibujos
existe_de_verdad = os.path.exists                         # una carpeta de red apagada no congela a Brooh
os.path.exists = lambda ruta: existe_de_verdad(ruta) if "pc-apagada" not in str(ruta) else time.sleep(1) or False
antes = time.monotonic()
red = {"ruta": "//pc-apagada/fotos/a.png"}
assert r.existe(red) and not r.dibujo(red).isNull() and time.monotonic() - antes < 0.2
while r.revisando:
    QTest.qWait(10)
assert not r.existe(red)
os.path.exists = existe_de_verdad


class Arrastre:
    """En lugar del arrastre de Windows: apunta qué salió y contesta lo que digamos."""
    respuesta, salio = Qt.IgnoreAction, None

    def __init__(self, origen): pass
    def setMimeData(self, datos): Arrastre.salio = datos
    def setPixmap(self, foto): assert not foto.isNull()

    def exec(self, acciones):
        assert acciones == Qt.CopyAction
        return Arrastre.respuesta


modulo_repisa.QDrag = Arrastre


def jalar(zona):
    b.apertura, b.pantalla = 1.0, "repisa"
    desde = b.zonas()[zona].center().toPoint()
    QTest.mousePress(b, Qt.LeftButton, pos=desde)
    for tipo_paso in (4, 30):
        punto = QPointF(desde + QPoint(0, tipo_paso))
        app.sendEvent(b, QMouseEvent(QEvent.MouseMove, punto, b.mapToGlobal(punto), Qt.NoButton, Qt.LeftButton, Qt.NoModifier))


from PySide6.QtGui import QMouseEvent
jalar("r_cosa_1")
assert Arrastre.salio.urls()[0].toLocalFile() == imagen.as_posix() and len(r.cosas) == 4    # cancelado: se queda
assert not b.mouse_presionado
Arrastre.respuesta = Qt.CopyAction
jalar("r_cosa_0")
assert Arrastre.salio.text().startswith("Nos vemos") and len(r.cosas) == 3                  # entregado: sale
zip_.unlink()
assert not revisar_disco(r.cosas[2])
Arrastre.salio = None
jalar("r_cosa_2")
assert Arrastre.salio is None                                          # ya no existe: no se arrastra
foto("repisa_ya_no_esta")
r.accion("r_cosa_2")
assert len(r.cosas) == 2
for i in range(7):
    r.recibir(con(texto=f"nota {i}"))
r.rueda(99)
assert r.desde == 5 and len(r.zonas()) == 5
b.accion("r_vaciar")
assert r.cosas == [] and r.desde == 0 and imagen.exists() and pdf.exists()   # vaciar no borra archivos
modulo_repisa.ARCHIVO_REPISA.write_text('[1, {"ruta": 5}, {"texto": "ok"}]')
assert modulo_repisa.Repisa(b).cosas == [{"texto": "ok"}]              # un archivo dañado no lo tumba
print("Repisa: bien", flush=True)

# ---------- el mini Brooh ----------
b.abrir_ajustes()
QTest.qWait(1000)
mini = next(w for w in app.topLevelWidgets() if isinstance(w, MiniBrooh))
assert mini.isVisible()
mini.reloj.stop()
camino, su_lugar = mini.camino()
largo = camino.length()


def en_casa():
    return mini.estado == "casa" and abs((mini.lugar - su_lugar + largo / 2) % largo - largo / 2) < 2


mini.paso(0.03)
desde = mini.pos.toPoint()
QTest.mousePress(mini, Qt.LeftButton, pos=desde)
QTest.mouseMove(mini, desde + QPoint(-60, 90))
assert mini.estado == "agarrado"
QTest.mouseRelease(mini, Qt.LeftButton, pos=desde + QPoint(-60, 90))
assert mini.estado == "cuelga"
for _ in range(400):                                       # lo sueltas: vuelve a su lugar
    mini.paso(0.033)
    if en_casa():
        break
assert en_casa()
pantalla = mini.pantalla()                                 # lo jalas por toda la pantalla: sigue al mouse y se dibuja en el lienzo
for esquina in (pantalla.topLeft(), pantalla.topRight(), pantalla.bottomLeft(), pantalla.bottomRight()):
    desde = mini.pos.toPoint()
    QTest.mousePress(mini, Qt.LeftButton, pos=desde)
    QTest.mouseMove(mini, esquina - mini.pos_ventana())
    for _ in range(3):
        mini.repintar()
    lejos = mini.pos.toPoint() + mini.pos_ventana()
    assert pantalla.contains(lejos) and (lejos - esquina).manhattanLength() < 120, (esquina, lejos)
    assert mini.lienzo.isVisible() and mini.lienzo.geometry() == pantalla and mini.k_lienzo == 3
    QTest.mouseRelease(mini, Qt.LeftButton, pos=esquina - mini.pos_ventana())
    for _ in range(900):
        mini.paso(0.012)
        mini.repintar()
        assert pantalla.contains(mini.pos.toPoint() + mini.pos_ventana())
        if en_casa():
            break
    assert en_casa() and mini.lienzo is None, "no volvió o dejó el lienzo puesto"
estados, zonas = set(), set()
for _ in range(36000):                                     # 20 minutos de su vida
    mini.paso(0.033)
    assert mini.rect().contains(mini.pos.toPoint())
    estados.add(mini.estado)
    zonas.add(int(mini.lugar % largo / largo * 8))
assert estados == {"casa", "camina", "pausa", "cuelga"} and len(zonas) == 8
ajustes = b.ventana_ajustes
ajustes.seccion = "apariencia"
dibujos_vistos = set()
for clave, _ in PERSONAJES_MINI:                           # tocar cada uno en Ajustes cambia al que pasea
    QTest.mouseClick(ajustes, Qt.LeftButton, pos=ajustes.zonas()[f"mini_personaje={clave}"].center().toPoint())
    assert cargar_config()["mini_personaje"] == clave and mini.config["mini_personaje"] == clave
    imagen_mini = mini.grab().toImage()                    # en una variable: si no, Qt la borra antes de leerla
    dibujos_vistos.add(bytes(imagen_mini.constBits()))
assert len(dibujos_vistos) == len(PERSONAJES_MINI)         # y cada uno se ve distinto
for clave, _ in PERSONAJES_MINI:                           # cada quien con su habilidad, y siempre vuelve a casa
    b.config["mini_personaje"] = clave
    debe = {"arana": {"viaja", "cuelga"}, "brooh": {"cuelga"}, "mochi": {"cuelga"}}.get(clave, {"viaja"})
    estados = set()
    for n in range(180000):                                # 10 minutos, o más si al azar todavía no le toca lo suyo
        mini.paso(0.033)
        assert mini.rect().contains(mini.pos.toPoint()), clave
        estados.add(mini.estado)
        if n > 18000 and debe <= estados:
            break
    assert estados & {"viaja", "cuelga"} == debe, (clave, estados)
    assert "casa" in estados and "camina" in estados, clave
    mini.lugar, mini.estado, mini.espera = None, "casa", 9
    mini.paso(0.033)
    desde = mini.pos.toPoint()
    QTest.mouseClick(mini, Qt.LeftButton, pos=desde)       # un toque: enseña su habilidad
    assert mini.estado in ("viaja", "cuelga"), clave
    mini.estado, mini.lugar = "casa", None
    mini.paso(0.033)
    QTest.mousePress(mini, Qt.LeftButton, pos=desde)
    QTest.mouseMove(mini, desde + QPoint(-90, 120))
    QTest.mouseRelease(mini, Qt.LeftButton, pos=desde + QPoint(-90, 120))
    for _ in range(600):                                   # lo sueltas lejos: regresa solo
        mini.paso(0.033)
        if en_casa():
            break
    assert en_casa(), clave
b.config["mini_personaje"] = "no existe"
assert not mini.grab().isNull()                            # un nombre raro: se dibuja Brooh


def a_la_vista():
    QTest.qWait(800)
    return [m.anfitriona for m in app.topLevelWidgets() if isinstance(m, MiniBrooh) and m.isVisible()]


b.abrir_manual()                                           # dos ventanas: sigue solo en la primera
assert a_la_vista() == [ajustes]
ajustes.close()                                            # se cierra la primera: pasa a la otra
assert a_la_vista() == [b.ventana_manual]
b.abrir_ajustes()                                          # y no regresa a Ajustes, que ahora es la segunda
ajustes = b.ventana_ajustes
assert a_la_vista() == [b.ventana_manual]
b.ventana_manual.showMinimized()                           # minimizada tampoco cuenta
assert a_la_vista() == [ajustes]
b.ventana_manual.close()
ajustes.seccion = "apariencia"
mini = next(m for m in app.topLevelWidgets() if isinstance(m, MiniBrooh) and m.anfitriona is ajustes)
b.aplicar_ajuste("mini_brooh", False)
assert "mini_personaje=brooh" not in ajustes.zonas()       # apagado: no hay a quién elegir
assert not mini.isVisible()


# ---------- Brooh en persona: es uno solo ----------
def esperar(listo, que, segundos=8):
    limite = time.monotonic() + segundos
    while not listo():
        assert time.monotonic() < limite, que
        QTest.qWait(10)


def en_su_casa():
    return b.ojos_k == 1 and not b.actor.fuera and not b.actor.isVisible()


esperar(en_su_casa, "no volvieron sus ojos")
b.aplicar_ajuste("mini_brooh", True)
assert b.actor.fuera and b.actor.isVisible()               # salió de viaje
esperar(mini.isVisible, "no llegó a Ajustes")
QTest.qWait(80)
assert b.ojos_k == 0 and b.actor.con is mini and b.actor.tam == 0      # arriba no hay ojos, y no se ve dos veces
ajustes.close()
assert not mini.isVisible() and b.actor.fuera
esperar(en_su_casa, "no regresó al cerrar")
b.abrir_manual()                                           # se arrepiente a medio camino
QTest.qWait(250)
b.ventana_manual.close()
esperar(en_su_casa, "se perdió a medio camino")
b.hide()
b.config["hoy"] = True                                     # una isla, para verla entrar y salir de la maleta
ventana_brooh.ventana_en_pantalla_completa = lambda: None  # si tú ves un video, aquí no cuenta
b.progreso["saludo"], b.config["trato"] = None, "señora"   # el saludo del día, aún sin decir
llego = []
b.actor.entrar(lambda: llego.append("entrada"))            # abre una ventana mientras saluda: va en cuanto termina
b.abrir_ajustes()
esperar(lambda: b.actor.globo and b.actor.escritas > 3, "no saludó")
assert b.actor.maleta and b.actor.escritas < len(b.actor.globo) and not b.isVisible() and not llego      # letra por letra, con su maleta
foto("saluda")
QTest.mouseClick(b.actor, Qt.LeftButton)                   # un clic se salta el saludo
esperar(lambda: b.actor.vuelan, "no sacó sus islas de la maleta")
assert b.actor.maleta and b.islas_fuera and not llego      # la que trae en el aire no se ve dos veces
foto("pone")
dice = lambda: "".join(letra for letra, *_ in b.actor.globo or [])
esperar(lambda: "señora" in dice(), "no dio el saludo del día")
assert not b.islas_fuera and dice().startswith("Buen")      # lo dice ya con sus islas en su lugar, y como lo elegiste
esperar(lambda: llego and b.isVisible(), "no terminó la entrada")
assert not b.islas_fuera and b.actor.maleta is None and "hoy" in b.islas_a_la_vista()     # cada isla en su lugar
esperar(lambda: b.actor.con is not None and b.actor.con.isVisible(), "no fue a la ventana que abriste al entrar")
b.ver_recorrido()                                          # Brooh lo da en persona: deja la ventanilla y va a la tarjeta
esperar(lambda: b.recorrido.isVisible(), "no llegó a dar el recorrido")
QTest.qWait(60)
assert b.actor.ocupado and b.actor.fuera and b.actor.tam == 0 and b.actor.con is None         # no se ve dos veces
assert b.recorrido.lugar_brooh() == b.actor.pos
r = b.recorrido
r.seguir()                                                 # el primer toque completa el texto; el segundo pasa a lo que sigue
assert r.indice == 0 and r.escritas == len(r.letras) and r.explica
r.seguir()
assert r.indice == 1 and r.escritas == 0
esperar(lambda: r.escritas == len(r.letras) and r.demo.isVisible(), "no se escribió solo")
for i in range(len(CAPITULOS)):                            # todo cabe en la caja: tres renglones
    r.ir(i)
    assert max(fila for *_, fila in r.letras) < 3, CAPITULOS[i]
    assert not r.grab().isNull()
r.ir(len(CAPITULOS))
r.seguir()
QTest.keyClick(r, Qt.Key_Right)                            # «Otra vez»: empieza de nuevo
QTest.keyClick(r, Qt.Key_Return)
assert r.indice == 0
QTest.keyClick(r, Qt.Key_Escape)
esperar(lambda: not r.isVisible(), "no se cerró")
assert b.config["recorrido_visto"]
esperar(lambda: not b.actor.ocupado, "no regresó después del recorrido")
b.actor.despedirse(lambda: llego.append("adios"))
esperar(lambda: b.actor.vuelan, "no guardó sus islas")
foto("guarda")
esperar(lambda: "consola" in b.actor.vuelan, "dejó su consola")
assert b.windowOpacity() == 0 and not b.actor.vuelan["consola"][0].isNull()          # la trae en el aire: no se ve dos veces
esperar(lambda: "adios" in llego, "no terminó la despedida")
assert "hoy" in b.islas_fuera and b.actor.maleta           # se fue con ellas
assert b.windowOpacity() < 0.05
print("Mini Brooh: bien", flush=True)
os._exit(0)
