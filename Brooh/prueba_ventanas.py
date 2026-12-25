"""Revisa que las ventanas se estiren y recuerden su tamaño, sin abrir nada ni tocar tu ~/.brooh:  python prueba_ventanas.py
Con «mac» hace como si la computadora fuera una Mac:  python prueba_ventanas.py mac
(sirve para encontrar errores del código de Mac desde Windows; no reemplaza probar en una Mac de verdad)"""
import gc
import json
import os
import sys
import tempfile
from pathlib import Path

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts")
(casa / ".brooh").mkdir()
(casa / ".brooh" / "config.json").write_text(json.dumps({"intro": False, "recorrido_visto": True, "musica": False,
                                                        "hoy": False, "rendimiento": False}))
from PySide6.QtCore import QObject
if "mac" in sys.argv:
    import comun                                          # lo de Python se carga antes: solo Brooh cree que es Mac
    import asyncio, ctypes, multiprocessing, platform, socket, urllib.request, uuid, zipfile
    sys.platform, platform.system, comun.winreg = "darwin", lambda: "Darwin", None
    import subprocess
    subprocess.run = subprocess.Popen = lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError("no hay programas de Mac aquí"))
from main import *
import brooh_acciones
from estirar import Borde
from mini_brooh import MiniBrooh
from personajes import pintar_mini
from bienvenida import colores_de_estilo, VentanaPoliticas
from primeros_pasos import PASOS
from unittest.mock import patch
from PySide6.QtTest import QTest

assert ES_MAC or "mac" not in sys.argv


def fallo(*error):                                         # también los que pasan dentro de Qt, que no detienen el programa
    traceback.print_exception(*error)
    os._exit(1)


sys.excepthook = fallo
app = QApplication(sys.argv)
cargar_fuentes()


def jalar(ventana, bordes, dx, dy):
    """Agarra esa orilla con el mouse y la mueve."""
    orilla = next(b for b in ventana.findChildren(Borde) if b.bordes == bordes)
    punto = orilla.rect().center()
    QTest.mousePress(orilla, Qt.LeftButton, pos=punto)
    QTest.mouseMove(orilla, punto + QPoint(dx, dy))
    QTest.mouseRelease(orilla, Qt.LeftButton, pos=orilla.mapFromGlobal(orilla.mapToGlobal(punto)))


def llegar(ventana):
    """Espera a que termine de volar a su tamaño nuevo."""
    for _ in range(300):
        if ventana.vuelo is None:
            return
        QTest.qWait(10)
    raise AssertionError("se quedó volando")


def revisar_pintada(ventana):
    ventana.mostrar()
    assert ventana.windowTitle() and "python" not in ventana.windowTitle().lower()     # lo que dice la barra de tareas
    assert not ventana.reloj_tamano.isActive()             # abrirse (quizá recortada) no cambia el tamaño que recuerda
    ventana.resize(ventana.normal)                         # la pantalla de mentira mide 800x800: ahí se abre recortada
    QTest.qWait(60)
    antes = ventana.geometry()
    assert ventana.escala_ventana() == 1 and ventana.tarjeta() == QRectF(20, 16, ventana.ANCHO, ventana.ALTO)
    jalar(ventana, Qt.RightEdge | Qt.BottomEdge, 150, 110)
    assert ventana.size() == antes.size() + QSize(150, 110) and ventana.pos() == antes.topLeft(), ventana.geometry()
    assert ventana.escala_ventana() > 1.1 and not ventana.grab().isNull()
    derecha = ventana.geometry().right()
    jalar(ventana, Qt.LeftEdge, 2000, 0)                   # no se puede hacer más chica que su mínimo, ni se corre
    assert ventana.width() == ventana.minimumWidth() and ventana.geometry().right() == derecha
    assert not ventana.grab().isNull()
    tarjeta = ventana.tarjeta_real()
    assert QRectF(ventana.rect()).contains(tarjeta)
    vacio = QPoint(int(tarjeta.center().x()), int(tarjeta.top() + 12))
    chica = ventana.geometry()
    QTest.mouseDClick(ventana, Qt.LeftButton, pos=vacio)   # doble clic arriba: lo más grande que cabe, volando
    assert ventana.vuelo and not ventana.grab().isNull()
    llegar(ventana)
    assert ventana.geometry() == ventana.lugar_amplio() and ventana.esta_amplia() and not ventana.grab().isNull()
    z = ventana.escala_ventana()                           # y el botón la regresa a donde estaba
    QTest.mouseClick(ventana, Qt.LeftButton, pos=(ventana.zonas()["ampliar"].center() * z).toPoint())
    assert ventana.vuelo and not ventana.grab().isNull()
    llegar(ventana)
    assert ventana.geometry() == chica and not ventana.esta_amplia()
    zonas = ventana.zonas()                                # la chincheta no se encima con nada
    assert not [n for n, r in zonas.items() if n != "fijar" and r.intersects(zonas["fijar"])], type(ventana).__name__
    QTest.mouseClick(ventana, Qt.LeftButton, pos=(zonas["fijar"].center() * ventana.escala_ventana()).toPoint())
    nombre = type(ventana).__name__
    assert not ventana.fijada and not ventana.windowFlags() & Qt.WindowStaysOnTopHint and ventana.isVisible()
    assert ventana.geometry() == chica and cargar_config()["fijadas"][nombre] is False and not ventana.grab().isNull()
    ventana.fijar()                                        # y otra vez encima de todo
    assert ventana.fijada and ventana.windowFlags() & Qt.WindowStaysOnTopHint and cargar_config()["fijadas"][nombre]
    ventana.resize(ventana.normal * 1.2)
    ventana.guardar_tamano()
    z = ventana.escala_ventana()
    assert z > 1.15
    return z



broohs = []                                                # Brooh solo hay uno: aquí no se tiran los anteriores a medio camino
QSystemTrayIcon.isSystemTrayAvailable = staticmethod(lambda: True)      # para probar también su menú
for estilo in ("original", "estandar", "relieve", "analogico", "abismo", "ruinas"):
    b = Brooh()
    broohs.append(b)
    assert not gc.isenabled() and b.reloj_memoria.isActive()         # la memoria solo se limpia en el hilo principal
    aplicar_tema(estilo=estilo)                            # después de crearlo: al arrancar pone el estilo guardado
    b.config.update(estilo=estilo, tamanos_ventanas={})
    b.show()
    b.abrir_ajustes()
    v = b.ventana_ajustes
    z = revisar_pintada(v)
    for seccion, _, _ in v.SECCIONES:                      # cada sección se toca donde se ve, aunque esté más grande
        QTest.mouseClick(v, Qt.LeftButton, pos=(v.zonas()[f"sec={seccion}"].center() * z).toPoint())
        assert v.seccion == seccion and not v.grab().isNull()
        assert all(v.tarjeta().contains(r) for r in v.zonas().values()), seccion
    v.seccion = "apariencia"
    QTest.mouseClick(v, Qt.LeftButton, pos=(v.zonas()["mini_tamano=grande"].center() * z).toPoint())
    assert b.config["mini_tamano"] == "grande"
    for lugar, alto in (("izquierda", min(ALTO_LADO, b.area_lado().height())), ("arriba", VENTANA_ALTO)):   # el lugar de Brooh cambia al momento
        QTest.mouseClick(v, Qt.LeftButton, pos=(v.zonas()[f"lugar={lugar}"].center() * z).toPoint())
        assert b.config["lugar"] == lugar and b.height() == alto, (lugar, b.height())
    mini = next(m for m in app.topLevelWidgets() if isinstance(m, MiniBrooh) and m.anfitriona is v)
    assert mini.caja() == v.tarjeta_real().translated(120, 120)        # camina por el borde que se ve
    QTest.mouseClick(v, Qt.LeftButton, pos=(v.zonas()["cerrar"].center() * z).toPoint())
    assert not v.isVisible()
    b.abrir_ajustes()
    assert b.ventana_ajustes.size() == v.size().boundedTo(v.screen().availableSize()) and cargar_config()["tamanos_ventanas"]["VentanaAjustes"]     # lo recuerda
    b.ventana_ajustes.close()
    b.abrir_manual()
    revisar_pintada(b.ventana_manual)
    assert all(b.ventana_manual.libro().bottom() - 28 >= r.bottom() for z, r in b.ventana_manual.zonas().items() if z.startswith("ir="))   # el índice cabe
    for pliego in range(b.ventana_manual.pliegos()):
        b.ventana_manual.ir(pliego)
        b.ventana_manual.giro = 0.3
        assert not b.ventana_manual.grab().isNull()
    m, lienzo = b.ventana_manual, QPixmap(10, 10)            # ningún texto se sale de su hoja ni toca los botones
    pintor, hoja = QPainter(lienzo), m.libro().adjusted(0, 0, -m.libro().width() / 2, 0)
    for n, (titulo, _) in enumerate(m.paginas):
        sobra = hoja.bottom() - (66 if titulo == GUIA_CORREO else 28) - (m.pintar_hoja(pintor, hoja, n, n % 2 == 0) or 0)
        assert sobra >= 0, (estilo, titulo, sobra)
    pintor.end()
    b.ventana_manual.close()
    for _ in range(4):                                       # la ventana vieja se destruye: no se acumulan
        b.abrir_manual()
        b.ventana_manual.close()
        QTest.qWait(5)
    assert sum(isinstance(w, type(m)) and w.brooh is b for w in app.topLevelWidgets()) == 1
    b.hoy_abierta, b.vis_hoy, b.ext_hoy = True, 1.0, 1.0
    for dormido in (True, False):                            # cada pantalla de Brooh se dibuja y cada una dice qué se puede tocar
        for b.pantalla in ("inicio", "pdf", "captura", "correo", "enfoque", "enfoque_fin", "respirar", "islas", "pronto", "aviso"):
            b.apertura, b.abierto = (0.0, False) if dormido else (1.0, True)
            assert not b.grab().isNull() and b.zonas() is not None, b.pantalla
    b.apertura, b.abierto = 0.0, False                       # las islas se ven más chicas: se tocan justo donde se ven
    b.vis_rend, b.mini, b.extension = 1.0, 1.0, 1.0
    musica, hoy, rend, centro = b.rect_isla_dormido(), b.rect_isla_hoy(), b.rect_isla_rend(), VENTANA_ANCHO / 2
    assert abs(hoy.width() - 264 * ESCALA_ISLAS) < 0.01 and abs(musica.width() - 312 * ESCALA_ISLAS) < 0.01
    assert abs(hoy.left() - centro - TRAPECIO_ARRIBA / 2 - 8) < 0.01 and abs(centro - TRAPECIO_ARRIBA / 2 - 8 - musica.right()) < 0.01
    assert abs(rend.left() - hoy.right() - 8 * ESCALA_ISLAS) < 0.01                  # en fila, sin encimarse
    for isla, zonas in ((musica, b.zonas_isla_dormido()), (hoy, b.zonas_isla_hoy())):
        assert len(zonas) > 1
        for zona, caja in zonas.items():
            assert isla.adjusted(-0.01, -0.01, 0.01, 0.01).contains(caja), zona
            assert zona.endswith("cerrar") or b.zona_en(caja.center().toPoint()) == zona, zona
    clima_de_antes, b.clima = b.clima, {**b.clima, "ok": True}       # con clima a la vista, su crédito se puede tocar
    credito = b.zonas_isla_hoy()["hoy_credito"]
    assert hoy.contains(credito) and b.zona_en(credito.center().toPoint()) == "hoy_credito"
    b.clima = clima_de_antes
    b.vis_rend, b.mini, b.extension = 0.0, 0.0, 0.0
    b.hoy_abierta = False
    b.accion("volver")
    assert b.pantalla == "inicio"
    politicas = VentanaPoliticas(b, lambda: None)
    revisar_pintada(politicas)
    for i in range(len(politicas.pasos)):
        politicas.indice = i
        assert not politicas.grab().isNull()
    politicas.pasos = VentanaPoliticas.PASOS_PRIMERA_VEZ          # cada paso, como lo ve alguien nuevo
    for i, paso in enumerate(politicas.pasos):
        politicas.indice, politicas.k_paso = i, 1.0
        assert not politicas.grab().isNull() and politicas.texto_boton()
        zonas = politicas.zonas()
        for zona, caja in zonas.items():
            assert politicas.tarjeta().contains(caja), (paso, zona)
            assert politicas.zona_en(caja.center()) == zona, (paso, zona, politicas.zona_en(caja.center()))
    politicas.al_tocar("lugar=derecha", QPointF())                # dónde vive y qué deja listo
    assert b.config["lugar"] == "derecha"
    politicas.al_tocar("lugar=arriba", QPointF())
    politicas.al_tocar("listo=ia", QPointF())
    politicas.al_tocar("listo=correo", QPointF())
    politicas.al_tocar("listo=ia", QPointF())
    assert politicas.elegidos == {"correo"}, "se elige y se quita"
    politicas.hide()
    b.config["pasos_elegidos"], b.config["pasos_hechos"] = ["correo"], []             # «Primeros pasos»
    b.config.get("fijadas", {}).pop("VentanaPrimerosPasos", None)
    b.abrir_primeros_pasos()
    pasos = b.ventana_pasos
    assert not pasos.fijada, "las herramientas se abren encima, no detrás"
    pasos.fijar()                                                 # si la fijas, se porta como las demás
    revisar_pintada(pasos)
    assert pasos.pasos[0][0] == "correo" and len(pasos.pasos) == len(PASOS), "lo que elegiste va primero"
    assert pasos.hechos() == []
    for clave, abre in (("libreta", "ventana_libreta"), ("agenda", "ventana_agenda"), ("celular", "ventana_celular")):
        pasos.al_tocar(f"paso={clave}", QPointF())
        assert getattr(b, abre).isVisible() and b.paso_hecho(clave), clave
        getattr(b, abre).hide()
    b.abrir_libreta()                                             # usarla dos veces no la cuenta dos veces
    b.ventana_libreta.hide()
    pasos.al_tocar("paso=enfoque", QPointF())
    assert b.pantalla == "enfoque" and not b.paso_hecho("enfoque"), "abrirlo no es usarlo"
    b.accion("volver")
    pasos.al_tocar("paso=comandos", QPointF())
    b.los_comandos().close()
    assert cargar_config()["pasos_hechos"] == ["libreta", "agenda", "celular", "comandos"], cargar_config()["pasos_hechos"]
    with patch.object(type(b.correo), "pedir_cuenta", lambda self: pedidas.append("correo")):
        pedidas = []
        pasos.al_tocar("paso=correo", QPointF())
    assert pedidas == ["correo"] and not b.paso_hecho("correo"), "conectar no es haber abierto la ventana"
    b.config["pasos_elegidos"], abiertas = ["ia"], []             # la marcaste en la bienvenida: igual ves cuánto pesa, y con un sí se descarga todo
    b.cargar_ia()
    with patch.object(type(b.ia), "abrir_asistente", lambda self: abiertas.append(bool(self.nucleo.activada))):
        b.dar_paso("ia")
    assert abiertas == [False], "se activó sin enseñar qué se descarga, y así no empezaba la descarga"
    dile = lambda texto: b.herramienta_desde_ia(brooh_acciones.entender_todo(texto)[0].datos)      # «quita el enfoque», «cierra la libreta»
    b.empezar_enfoque("Prueba", 25)
    assert b.sesion is not None and dile("quita el enfoque") == "Listo, terminé el enfoque." and b.sesion is None
    assert dile("quita el enfoque") == "No estás en modo enfoque."
    for frase, abrir, ventana in (("cierra la libreta", b.abrir_libreta, "ventana_libreta"), ("quita la agenda", b.abrir_agenda, "ventana_agenda")):
        abrir()
        assert getattr(b, ventana).isVisible() and dile(frase).startswith("Listo, cerré"), frase
        assert not getattr(b, ventana).isVisible() and dile(frase).startswith("No veo"), frase
    b.accion("volver")
    b.config["pasos_hechos"] = [clave for clave, *_ in PASOS]
    assert not pasos.grab().isNull()                              # y con casi todo hecho también se pinta
    b.config["pasos_elegidos"], b.config["pasos_hechos"] = [], []
    pasos.hide()
    b.agregar_archivos([])                                  # Herramientas PDF
    pdf = b.ventanilla
    if pdf is not None:
        pdf.crece = 1.0
        QTest.qWait(50)
        antes, t = pdf.geometry(), pdf.tarjeta()
        esquina = QPoint(int(t.right()) - 2, int(t.bottom()) - 2)
        QTest.mousePress(pdf, Qt.LeftButton, pos=esquina)
        QTest.mouseMove(pdf, esquina + QPoint(40, 20))
        QTest.mouseRelease(pdf, Qt.LeftButton, pos=esquina)
        assert pdf.size() == antes.size() + QSize(40, 20), (pdf.size(), antes)
        assert not pdf.grab().isNull()
        pdf.terminar_de_cerrar()
        assert cargar_config()["tamanos_ventanas"]["ventanilla"] == [pdf.tarjeta().toRect().width(), pdf.tarjeta().toRect().height()]
    b.abrir_ia()
    QTest.qWait(400)
    chat = b.ia.chat
    chat.show()
    antes = chat.size()
    jalar(chat, Qt.LeftEdge, -60, 0)
    assert chat.width() == antes.width() + 60 and not chat.grab().isNull()
    chat.hide()
    lienzo = QImage(200, 200, QImage.Format_ARGB32_Premultiplied)
    p = QPainter(lienzo)
    for clave, _ in PERSONAJES_MINI:                        # cada personaje, en cualquier postura
        for i in range(12):
            pintar_mini(p, clave, colores_de_estilo(estilo), t=i, fase=i, camina=i % 2 == 0, aire=i % 3 == 0, motor=i % 4 == 0,
                        deshecho=i / 11, voltea=i / 6 - 1, vuelta=i / 11, aplasta=i / 40, sube=i)
            pintar_mini(p, clave, colores_de_estilo(estilo), t=i, camina=i % 2 == 0, voltea=i / 6 - 1, vuelta=i / 11)
    for t in range(0, 40):                                  # el lugar donde vive el estilo, en grande, chico y casi nada
        for lado in (200, 90, 5):
            pintar_ambiente(p, QRectF(0, 0, lado, lado), t * 0.7)
    barra, anchos = BarraJuego(b), set()                    # los FPS: la línea no baila al cambiar los números
    b.rendimiento = {"cpu": 5, "gpu": 99, "ram": None}
    for cuantos in (7, 45, 240, 111, 222, 444, 888, None):
        barra.al_llegar({"juego": "a.exe", "fps": cuantos, "estado": "ok"})
        barra.visible = 1.0
        anchos.add(barra.width())
        assert not barra.grab().isNull() and barra.height() <= 32
    assert len(anchos) == 1 and barra.testAttribute(Qt.WA_TranslucentBackground) and barra.windowFlags() & Qt.WindowTransparentForInput
    barra.al_llegar({"juego": "a.exe", "fps": None, "estado": "sin_permiso"})
    assert barra.width() > anchos.pop() and not barra.grab().isNull()          # y si falta algo, cabe el aviso
    pantalla = QGuiApplication.primaryScreen().geometry()                       # la barra va donde la elijas
    for alto, lado in (("arriba", "izquierda"), ("abajo", "derecha"), ("arriba", "centro")):
        b.config.update(fps_alto=alto, fps_lado=lado)
        barra.colocar()
        caja = barra.geometry()
        assert pantalla.contains(caja), (alto, lado, caja)
        assert (caja.top() - pantalla.top() < 20) == (alto == "arriba"), (alto, caja)
        assert {"izquierda": caja.left() - pantalla.left() < 20, "derecha": pantalla.right() - caja.right() < 20,
                "centro": abs(caja.center().x() - pantalla.center().x()) <= 2}[lado], (lado, caja)
    b.config.update(fps_alto="arriba", fps_lado="izquierda")
    barra.reloj.stop()
    barra.close()
    p.end()
    b.hide()
    for ventana in app.topLevelWidgets():
        ventana.hide()
    print(f"  {estilo}: bien", flush=True)

# ---------- la partida: resumen de FPS al salir y aviso de pantalla completa ----------
assert nombre_de_juego("RocketLeague.exe") == "Rocket League" and nombre_de_juego("cs2.exe") == "cs2"
barra = BarraJuego(b)
barra.reloj.stop()
dichos = []
barra.terminar_partida = lambda: dichos.append(barra.partida)  # sin esperar los temporizadores
barra.seguir_partida("RocketLeague.exe", 30, 0)
for s in range(1, 41):                                           # los primeros 5 s son de carga: no cuentan
    barra.seguir_partida("RocketLeague.exe", 100 if s % 10 else 60, s)
partida = barra.partida
assert len(partida.fps) == 36 and partida.resumen() == "Rocket League: 96 FPS de promedio, bajó hasta 60", partida.resumen()
barra.seguir_partida(None, None, 41)                             # fuiste a Discord y volviste: la misma partida
assert partida.fin == 61 and not dichos
barra.seguir_partida("RocketLeague.exe", 100, 50)
assert barra.partida is partida and partida.fin is None
barra.seguir_partida("otro.exe", 100, 60)                        # otro juego: se cierra la de antes
assert dichos == [partida] and barra.partida.juego == "otro.exe"
assert Partida("x.exe", 0).resumen() is None                     # muy corta: sin resumen
del barra.terminar_partida
dichos.clear()
b.decir, decir_antes = (lambda texto, *a, **k: dichos.append(texto)), b.decir
b.config["fps_avisados"] = []
for _ in range(2):                                               # el aviso de pantalla completa sale una vez por juego
    barra.partida = Partida("RocketLeague.exe", 0)
    barra.partida.fps, barra.partida.exclusiva = [120] * 30, True
    barra.terminar_partida()
QTest.qWait(10500)
assert dichos.count("Rocket League: 120 FPS de promedio, bajó hasta 120") == 2, dichos
assert sum("Sin bordes" in d for d in dichos) == 1 and b.config["fps_avisados"] == ["RocketLeague.exe"], dichos
b.decir = decir_antes
barra.close()
print("Ventanas, resumen de la partida: bien", flush=True)

# ---------- dormido gasta menos ----------
b.apertura, b.abierto, b.abierto_por_clic, b.sesion, b.burbuja = 0.0, False, False, None, None
b.decir = lambda *a, **k: None
for _ in range(400):
    b.paso_de_animacion()
assert b.ms_paso == MS_POR_PASO * 3 == b.reloj.interval()
for b.ms_paso in (MS_POR_PASO, MS_POR_PASO * 3):             # a los dos pasos, lo de «cada 40» toca una sola vez por vuelta
    b.pasos, toques = 0, 0
    for _ in range(1200 * MS_POR_PASO // b.ms_paso):
        b.pasos += b.ms_paso // MS_POR_PASO
        toques += b.cada(40, 20)
    assert toques == 30, toques
b.decir = Brooh.decir.__get__(b)
b.decir("Hola", importante=True)                             # algo se mueve: de vuelta al paso rápido
b.paso_de_animacion()
assert b.ms_paso == MS_POR_PASO == b.reloj.interval()
b.burbuja = None

# ---------- La señal de cada apariencia va justo en el mouse, aunque des un salto ----------
import dibujos


class HojaSenal(QWidget):
    def paintEvent(self, evento):
        forma = QPainterPath()
        forma.addRect(QRectF(self.rect()))
        pintor = QPainter(self)
        for detras in (True, False):
            dibujos.pintar_senal(pintor, QRectF(self.rect()), forma, detras)


estilo_antes, cursor_real, raton_antes = b.config["estilo"], dibujos.QCursor, dict(dibujos._RATON)
for estilo in ("original", "estandar", "relieve", "analogico", "abismo", "ruinas"):
    aplicar_tema(estilo=estilo)
    hoja, fotos = HojaSenal(), []
    hoja.resize(400, 220)
    for x, y, caso, prisa in ((60, 60, 0.0, 0), (300, 120, 1.0, 0), (300, 120, 1.0, 5000)):
        lugar = hoja.mapToGlobal(QPoint(x, y))
        dibujos.QCursor = type("Cursor", (), {"pos": staticmethod(lambda lugar=lugar: lugar)})
        dibujos._RATON.update(caso=caso, hora=time.monotonic() + 60, lugar=QPointF(-900, -900), vel=QPointF(prisa, -prisa), giro=0.0,
                              pasos=[(time.monotonic() - i / 50, lugar - QPoint(9 * i, 0)) for i in range(10, 0, -1)] if prisa else [])
        fotos.append(hoja.grab().toImage())
    escala = fotos[0].width() / hoja.width()
    nuevos = [(x / escala, y / escala) for x in range(fotos[0].width()) for y in range(fotos[0].height()) if fotos[0].pixel(x, y) != fotos[1].pixel(x, y)]
    for eje, esperado in ((0, 300), (1, 120)):
        lados = [n[eje] for n in nuevos]
        assert abs((min(lados) + max(lados)) / 2 - esperado) <= (8 if estilo in ("estandar", "relieve") else 1.5), (estilo, eje, min(lados), max(lados))
    assert (fotos[1] != fotos[2]) == (estilo in ("original", "abismo")), estilo    # al moverte rápido, estas cambian de forma
    hoja.deleteLater()
dibujos.QCursor = cursor_real
dibujos._RATON.update(raton_antes)
aplicar_tema(estilo=estilo_antes)

# ---------- FPS: el permiso se pregunta una vez por partida ----------
import islas
juegos, preguntas = iter(["a.exe", "a.exe", "a.exe"] + [""] * 7 + ["b.exe", "b.exe"]), []   # 7 vacíos: pasa la gracia de 3 s
fps = LectorFPS()
fps.msleep = lambda ms: None


def siguiente(con_pid=False):
    juego = next(juegos, None)
    fps.seguir = juego is not None
    return (juego, 7) if juego else juego


de_antes = islas.juego_en_pantalla, islas.tengo_permiso_fps, islas.ruta_presentmon
islas.juego_en_pantalla, islas.tengo_permiso_fps, islas.ruta_presentmon = siguiente, lambda: preguntas.append(1) or False, lambda: "x"
fps.run()
islas.juego_en_pantalla, islas.tengo_permiso_fps, islas.ruta_presentmon = de_antes
assert len(preguntas) == 2, preguntas

assert tamano_guardado({"tamanos_ventanas": {"x": ["a", None]}}, "x") is None and tamano_guardado({}, "x") is None
b.ia.chat.show()                                           # salir con Brooh IA abierta también cierra Brooh
b.agregar_archivos([])
b.ventanilla.trabajando = lambda: True                      # con un PDF a medias no se apaga: avisa


def ahora_si():
    assert "Espera" in b.ventanilla.aviso and not b.ventanilla.cerrando
    del b.ventanilla.trabajando
    b.config["intro"] = True                               # y antes se despide
    esperado.append(1)
    b.menu_bandeja.actions()[-1].trigger()                 # «Salir», junto al reloj


esperado = []
QTimer.singleShot(0, lambda: b.accion("salir"))
QTimer.singleShot(800, ahora_si)
QTimer.singleShot(20000, lambda: (print("Brooh no se cerró", flush=True), os._exit(1)))
assert app.exec() == 0 and esperado
print("Ventanas: bien" + (" (en modo Mac)" if ES_MAC else ""), flush=True)
if os.name == "nt":                                        # aquí hubo cinco Brooh: en Windows os._exit a veces se queda esperando
    import ctypes
    ctypes.windll.kernel32.TerminateProcess(ctypes.c_void_p(-1), 0)
os._exit(0)
