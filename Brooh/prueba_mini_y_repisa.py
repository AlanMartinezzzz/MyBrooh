"""Revisa al mini Brooh y el soltar archivos sin abrir ventanas ni tocar tu ~/.brooh:  python prueba_mini_y_repisa.py
Si le das una carpeta, ahí guarda fotos:  python prueba_mini_y_repisa.py C:/fotos estandar"""
from types import SimpleNamespace
from unittest.mock import patch
import json
import os
import sys
import tempfile
from pathlib import Path

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
fotos = sys.argv[1] if len(sys.argv) > 1 else None
estilo = sys.argv[2] if len(sys.argv) > 2 else "estandar"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts",
                  QT_SCALE_FACTOR="2" if fotos else "1")
(casa / ".brooh").mkdir()
(casa / ".brooh" / "config.json").write_text(json.dumps({"estilo": estilo, "intro": False, "recorrido_visto": True,
                                                        "musica": False, "hoy": False, "rendimiento": False}))
from main import *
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


def esperar(listo, que, segundos=8):
    limite = time.monotonic() + segundos
    while not listo():
        assert time.monotonic() < limite, que
        QTest.qWait(10)


# ---------- dormido: cada estilo tiene su aparato, y lo que tiene vivo cambia al acercarte o con la música ----------
def dormido():
    imagen = QImage(VENTANA_ANCHO, 54, QImage.Format_ARGB32_Premultiplied)
    imagen.fill(Qt.transparent)
    pintor = QPainter(imagen)
    b.pintar_cuerpo_dormido(pintor)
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
    assert dormido() != quieto, f"{nombre} no reacciona a la música"      # al menos, su luz de abajo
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


# ---------- soltar archivos: Libreta a la izquierda, PDF a la derecha ----------
zip_, pdf = casa / "proyecto final.zip", casa / "Informe.pdf"
zip_.write_bytes(b"PK")
pdf.write_bytes(b"%PDF-1.4")
a_libreta, a_pdf = (m.center() for m in b.mitades())
entregados, a_la_libreta = [], []
b.agregar_archivos = entregados.append                    # sin abrir la ventanilla de verdad
b.abrir_libreta = lambda: setattr(b, "ventana_libreta", SimpleNamespace(recibir=a_la_libreta.append))
assert soltar(con(pdf), a_pdf, "elegir_pdf") == Qt.CopyAction           # nunca «mover»
assert entregados == [[pdf]]
soltar(con(pdf), a_libreta, "elegir_libreta", mover=False)            # sin mover el mouse también cuenta la mitad
assert a_la_libreta == [[pdf]] and len(entregados) == 1
soltar(con(zip_), a_pdf)                                              # no sirve para PDF: va a la Libreta
assert a_la_libreta[-1] == [zip_] and len(entregados) == 1
soltar(con(texto="hola"), a_pdf)                                      # texto suelto: no se recibe
assert len(a_la_libreta) == 2 and len(entregados) == 1
del b.abrir_libreta, b.agregar_archivos
b.agregar_archivos([casa / "ya no existe.pdf"])                  # lo borraste justo antes de soltarlo: avisa, no se cae
assert b.ventanilla is None and b.pantalla == "aviso", b.pantalla
b.ventana_libreta = None
print("Soltar: bien", flush=True)

# ---------- la pista de la primera vez: hasta que lo despiertas tú ----------
b.pantalla, b.apertura, b.burbuja, b.abierto, b.ms_mantener_abierto, b.ms_para_dormir = "inicio", 0.0, None, False, 0, 0
b.config["pista_despertar"] = True
assert b.rect_pista() is not None and b.texto_pista() == "Acerca el mouse aquí"
b.actualizar_mascara()
assert b.mask().contains(b.rect_pista().center().toPoint())          # se ve: la máscara no la recorta
foto("pista")
b.config["enrollado"] = True
assert b.texto_pista() == "Toca mis ojitos"
b.config["enrollado"] = False
for _ in range(5):                                                   # sin el mouse: sigue ahí, no se va sola
    b.paso_de_animacion()
assert b.config["pista_despertar"] and not b.abierto
b.mouse_sobre_trapecio = lambda mouse: True                          # lo despiertas
b.paso_de_animacion()
assert b.abierto and not b.config["pista_despertar"] and "Así se hace" in b.burbuja["texto"]
assert cargar_config()["pista_despertar"] is False
del b.mouse_sobre_trapecio
b.burbuja, b.apertura = None, 0.0
assert b.rect_pista() is None                                         # ya no vuelve
print("Pista: bien", flush=True)

# ---------- islas que se quedan aunque Brooh esté enrollado ----------
b.config.update(enrollado=True, islas_sueltas=[])
assert not b.suelta("hoy") and not b.suelta("musica")
b.config["islas_sueltas"] = ["musica"]
assert b.suelta("musica") and b.suelta("iniciar") and not b.suelta("hoy")
b.config.update(enrollado=False)
assert not b.suelta("musica")                                          # sin enrollar, todas son normales
b.config.update(enrollado=False, islas_sueltas=[])
print("Islas sueltas: bien", flush=True)

# ---------- charla: Brooh dice algo de vez en cuando, nunca con No molestar ----------
assert frase_de_charla(8) and frase_de_charla(2, musica=True)
b.burbuja, b.ultima_burbuja, b.ms_charla = None, -1000, 0
b.config["no_molestar"] = True
b.paso_de_animacion()
assert b.burbuja is None and b.ms_charla > 5 * 60 * 1000                # con No molestar se calla (y espera otra vez)
b.config["no_molestar"], b.ms_charla = False, 0
b.paso_de_animacion()
assert b.burbuja is not None
b.burbuja = None
print("Charla: bien", flush=True)

# ---------- el mini Brooh ----------
b.abrir_ajustes()
QTest.qWait(1000)
mini = next(w for w in app.topLevelWidgets() if isinstance(w, MiniBrooh))
esperar(mini.isVisible, "no llegó a Ajustes")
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


def a_la_vista(ventana):
    """¿Quedó solo en esa ventana? El viaje toma medio segundo, y más si la compu está ocupada."""
    QTest.qWait(800)
    for _ in range(50):
        if [m.anfitriona for m in app.topLevelWidgets() if isinstance(m, MiniBrooh) and m.isVisible()] == [ventana]:
            return True
        QTest.qWait(100)


b.abrir_manual()                                           # dos ventanas: sigue solo en la primera
assert a_la_vista(ajustes)
ajustes.close()                                            # se cierra la primera: pasa a la otra
assert a_la_vista(b.ventana_manual)
b.abrir_ajustes()                                          # y no regresa a Ajustes, que ahora es la segunda
ajustes = b.ventana_ajustes
assert a_la_vista(b.ventana_manual)
b.ventana_manual.showMinimized()                           # minimizada tampoco cuenta
assert a_la_vista(ajustes)
b.ventana_manual.close()
ajustes.seccion = "apariencia"
mini = next(m for m in app.topLevelWidgets() if isinstance(m, MiniBrooh) and m.anfitriona is ajustes)
b.aplicar_ajuste("mini_brooh", False)
assert "mini_personaje=brooh" not in ajustes.zonas()       # apagado: no hay a quién elegir
assert not mini.isVisible()


# ---------- Brooh en persona: es uno solo ----------
def en_su_casa():
    return b.ojos_k == 1 and not b.actor.fuera and not b.actor.isVisible()


esperar(en_su_casa, "no volvieron sus ojos")
b.aplicar_ajuste("mini_brooh", True)
assert b.actor.fuera and b.actor.isVisible()               # salió de viaje
esperar(mini.isVisible, "no llegó a Ajustes")
esperar(lambda: b.ojos_k == 0 and b.actor.tam == 0, "se ve dos veces", 2)      # arriba no hay ojos, y el del viaje se quita
assert b.actor.con is mini
ajustes.close()
assert not mini.isVisible() and b.actor.fuera
esperar(en_su_casa, "no regresó al cerrar")

# mientras llega a una ventana que se abre, ella no se vuelve a dibujar: eso le quitaba cuadros y se trababa
b.abrir_ajustes()
v, dibujar, hechos = b.ventana_ajustes, b.ventana_ajustes.pintar, []
v.pintar = lambda p: (hechos.append(b.actor.escena is not None), dibujar(p))
assert v.foto is not None and b.actor.viaja_a(v)           # ya estaba dibujada cuando él salió
esperar(lambda: b.actor.con.isVisible(), "no llegó a Ajustes")
assert not any(hechos), hechos
esperar(lambda: hechos, "Ajustes se quedó en foto")        # y al llegar vuelve a vivir
v.close()
esperar(en_su_casa, "no regresó de Ajustes")
b.abrir_ajustes()                                          # si la tocas antes de que llegue, te hace caso al momento
b.actor.reloj.stop()                                       # él espera en el aire: en una compu lenta llegaba antes de que se abriera
v, dibujar, hechos = b.ventana_ajustes, b.ventana_ajustes.pintar, []
v.pintar = lambda p: (hechos.append(b.actor.escena is not None), dibujar(p))
esperar(lambda: v.k >= 0.995, "no terminó de abrirse")
v.encima = "sec=apariencia"
v.update()
esperar(lambda: hechos, "esperó a que llegara Brooh")
b.actor.reloj.start()
v.close()
esperar(en_su_casa, "no regresó de Ajustes otra vez")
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
b.sin_estorbar(lambda: llego.append("pesado"))             # lo que tarda en cargar no congela la entrada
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
assert not llego and not b.islas_fuera and dice().startswith("Buen")      # lo dice ya con sus islas en su lugar, y como lo elegiste
esperar(lambda: llego and b.isVisible(), "no terminó la entrada")
assert not b.islas_fuera and b.actor.maleta is None and "hoy" in b.islas_a_la_vista()     # cada isla en su lugar
esperar(lambda: b.actor.con is not None and b.actor.con.isVisible(), "no fue a la ventana que abriste al entrar")
esperar(lambda: llego == ["entrada", "pesado"], "no cargó lo pesado al terminar")
b.ver_recorrido()                                          # Brooh lo da en persona: deja la ventanilla y va a la tarjeta
esperar(lambda: b.recorrido.isVisible(), "no llegó a dar el recorrido")
esperar(lambda: b.actor.tam == 0, "se ve dos veces", 2)
assert b.actor.ocupado and b.actor.fuera and b.actor.con is None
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
with patch.object(b, "saludo_del_dia", side_effect=ValueError("de mentira")):       # algo falla a medio camino: no se queda sin ojos
    b.actor.entrar(None)
    esperar(lambda: b.actor.globo, "no saludó otra vez")
    QTest.mouseClick(b.actor, Qt.LeftButton)
    esperar(lambda: not b.actor.ocupado, "se quedó sin ojos")
assert not b.islas_fuera and b.isVisible() and b.windowOpacity() == 1
esperar(lambda: b.actor.escena is None and (not b.actor.fuera or b.actor.con), "no volvió a casa")       # o ya se fue a Ajustes, que sigue abierta
b.actor.despedirse(lambda: llego.append("adios"))
esperar(lambda: b.actor.vuelan, "no guardó sus islas")
foto("guarda")
esperar(lambda: "consola" in b.actor.vuelan, "dejó su consola")
assert b.windowOpacity() == 0 and not b.actor.vuelan["consola"][0].foto.imagen.isNull()          # la trae en el aire: no se ve dos veces
esperar(lambda: "adios" in llego, "no terminó la despedida")
assert "hoy" in b.islas_fuera and b.actor.maleta           # se fue con ellas
assert b.windowOpacity() < 0.05
b.show()
b.marcar_salida()                                          # mientras acaban sus hilos ya no se ve nada: congelado parecía trabado
assert not [v for v in app.topLevelWidgets() if v.isVisible()]
print("Mini Brooh: bien", flush=True)
if os.name == "nt":                                        # igual que en prueba_ventanas.py: os._exit a veces se queda esperando
    import ctypes
    ctypes.windll.kernel32.TerminateProcess(ctypes.c_void_p(-1), 0)
os._exit(0)
