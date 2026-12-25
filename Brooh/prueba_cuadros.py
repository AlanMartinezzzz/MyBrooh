"""Revisa los cuadros de preguntas en todas las apariencias, sin tocar tu ~/.brooh:  python prueba_cuadros.py"""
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
from main import *
from cuadros import Boton, Calendario, Cuadro, cuadro_si_no, cuadro_texto
from mini_brooh import MiniBrooh
from PySide6.QtTest import QTest

app = QApplication([])
app.setQuitOnLastWindowClosed(False)
cargar_fuentes()


def contestar(hacer):
    QTimer.singleShot(400, lambda: hacer(app.activeModalWidget()))


def revisar_cuadros(padre):
    """Los cuadros de preguntas: todo cabe, no se acepta vacío y, al borrar, Enter cancela."""
    largo = "Un título bastante largo para ver si se parte en renglones y no se sale"
    for cosas in ([], [("Correo", QLineEdit()), ("Clave", QLineEdit())], [("", Calendario(QDate(2026, 2, 28)))]):
        c = Cuadro(largo, "C:/" + "sinespacios" * 20, (("Quitar fecha", 2), ("Cancelar", 0), ("Guardar", 1)), cosas, padre)
        c.show()
        c.paso()
        assert not c.grab().isNull() and c.width() < 620
        partes = [w for w in c.children() if isinstance(w, QWidget)]
        for w in partes:
            assert c.tarjeta().contains(QRectF(w.geometry())), (w, w.geometry(), c.tarjeta())
            assert w.height() >= (w.heightForWidth(w.width()) if w.hasHeightForWidth() else w.minimumHeight()), w
            assert not any(w.geometry().intersects(o.geometry()) for o in partes if o is not w), w
        for boton in c.findChildren(Boton):
            assert boton.fontMetrics().horizontalAdvance(boton.text()) < boton.width() - 16, boton.text()
        c.hide()
        c.deleteLater()

    def vacio_y_lleno(c):
        QTest.keyClick(c.campos[0], Qt.Key_Return)
        assert c.isVisible() and not c.saliendo and c.animo == "sorprendido"
        QTest.keyClicks(c.campos[0], " Quimica ")
        QTest.keyClick(c.campos[0], Qt.Key_Return)
    contestar(vacio_y_lleno)
    assert cuadro_texto("¿Cómo se llama?", padre=padre) == "Quimica"
    contestar(lambda c: QTest.keyClick(c, Qt.Key_Escape))
    assert cuadro_texto("¿Cómo se llama?", valor="algo", padre=padre) is None
    contestar(lambda c: QTest.keyClick(c.focusWidget(), Qt.Key_Return))
    assert cuadro_si_no("¿Borrar?", "Todo", "Borrar", padre, peligro=True) is False
    contestar(lambda c: QTest.keyClick(c.focusWidget(), Qt.Key_Return))
    assert cuadro_si_no("¿Descargar?", "2 MB", "Descargar", padre) is True


for estilo in ("original", "estandar", "relieve", "analogico", "abismo", "ruinas"):
    aplicar_tema(estilo=estilo)
    revisar_cuadros(None)
    print(f"  {estilo}: bien", flush=True)
b = Brooh()
assert b.cargar_ia()
b.ia.chat.show()
revisar_cuadros(b.ia.chat)                                 # Brooh IA tiene su propia hoja de colores: el cuadro no la hereda mal
contestar(lambda c: c.reject())
assert b.ventana_ajustes is None
b.cambiar_ciudad()                                         # desde su isla, sin haber abierto Ajustes
assert not b.dialogo_abierto
subidas = []
b.abrir_ajustes()
mini = next(m for m in app.topLevelWidgets() if isinstance(m, MiniBrooh) and m.anfitriona is b.ventana_ajustes)
MiniBrooh.fila[:] = [mini]


def llega(c):                                              # tu personaje llega con la pregunta ya abierta
    c.al_frente = lambda: subidas.append(1)
    mini.llegar_de_viaje()
    c.reject()


contestar(llega)
b.cambiar_ciudad()
assert subidas, "al llegar el personaje, la pregunta quedó detrás"
print("Cuadros: bien", flush=True)
sys.exit()                                                 # como sale Brooh: con os._exit, Windows a veces lo cierra mal
