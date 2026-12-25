"""Revisa los comandos rápidos y su sección en Ajustes, sin tocar tu ~/.brooh:  python prueba_comandos.py [carpeta para fotos]"""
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
                                                        "hoy": False, "rendimiento": False, "sonidos": False}))
from main import *
import brooh_ia
import comandos
from comandos import COMANDOS, Comandos, INTERRUPTORES, buscar
from PySide6.QtTest import QTest

fotos = sys.argv[1] if len(sys.argv) > 1 else None
app = QApplication([])
app.setQuitOnLastWindowClosed(False)
cargar_fuentes()
b = Brooh()
assert b.config["estilo"] == ESTILO_ACTUAL == "original"                # la de quien lo abre por primera vez

# ---------- se encuentran con dos letras, sin acentos y por lo que hacen ----------
for texto, clave in (("lib", "libreta"), ("GUIA", "manual"), ("canc sig", "di:siguiente"), ("spotify", "t_musica"), ("mole", "r_nomolestar")):
    assert buscar(texto)[0][0] == clave, (texto, buscar(texto))
assert buscar("") == COMANDOS and not buscar("zzz")
for clave, _, _, _ in COMANDOS:
    assert not clave.startswith("di:") or comandos.entender(clave[3:]), clave       # cada orden se entiende

# ---------- cada comando llega a donde debe ----------
hecho = []
for nombre in ("abrir_ia", "abrir_manual", "iniciar_recorte", "abrir_ajustes", "abrir_libreta"):
    setattr(b, nombre, lambda *a, _n=nombre, **k: hecho.append((_n, a, k)))
comandos.hacer = lambda orden: (hecho.append(("orden", orden.titulo)), (True, ""))[1]


def usar(texto, *teclas):
    """Como tú: la tecla, escribir y Enter."""
    hecho.clear()
    c = b.los_comandos()
    c.abrir()
    assert c.isVisible()
    c.campo.insert(texto)                                               # keyClicks se cae con los acentos
    for tecla in (*teclas, Qt.Key_Return):
        QTest.keyClick(c.campo, tecla)
    assert not c.isVisible() and not c.reloj.isActive()                 # cerrada no gasta nada
    QTest.qWait(60)
    return hecho[0] if hecho else None


assert usar("libreta")[0] == "abrir_libreta" and usar("captu")[0] == "iniciar_recorte" and usar("manual")[0] == "abrir_manual"
assert usar("hablarle") == ("abrir_ia", (), {"escuchar": True})
assert usar("abre youtube") == ("orden", "Abrir YouTube") and usar("volumen al 30") == ("orden", "Volumen al 30 %")
assert usar("bloq") == ("orden", "Bloquear la PC")
assert usar("por qué el cielo es azul") == ("abrir_ia", ("por qué el cielo es azul",), {"enviar": True})
assert usar("qué hora es") is None                                      # la respuesta ya se lee en el renglón
for pantalla in ("correo", "correo", "pdf"):                  # dos veces seguidas también se abre
    usar(pantalla)
    assert b.pantalla == pantalla and b.ms_mantener_abierto > 3000, pantalla
for clave, ajuste in INTERRUPTORES.items():
    antes = bool(b.config[ajuste])
    for esperado in (not antes, antes):
        b.los_comandos().hacer(clave)
        assert b.config[ajuste] == esperado, clave

# ---------- vacía: las herramientas en fichas con cómo va cada una, y lo que sirve ahora ----------
QGuiApplication.clipboard().setText("Un texto copiado")
c = b.los_comandos()
c.abrir()
for _ in range(60):
    c.paso()
assert not c.reloj.isActive() and c.rect().contains(c.pastilla().toAlignedRect())
assert [f[1] for f in c.filas[:c.fichas]] == [n for _, n in comandos.FICHAS]
assert c.filas[c.fichas][1] == "Resumir lo que copiaste" and c.filas[c.fichas][2] == "Ahora"
assert c.filas[5][2] == "Conecta tu Gmail"
for tecla, elegida in ((Qt.Key_Right, 1), (Qt.Key_Down, 1 + comandos.COLUMNAS), (Qt.Key_Down, c.fichas),
                       (Qt.Key_Up, c.fichas - comandos.COLUMNAS), (Qt.Key_Left, c.fichas - comandos.COLUMNAS - 1)):
    QTest.keyClick(c.campo, tecla)
    assert c.elegida == elegida, (tecla, c.elegida)
for _ in range(len(c.filas) + 1):                                       # con Tab se recorre todo y la elegida siempre se ve
    QTest.keyClick(c.campo, Qt.Key_Tab)
    assert c.caja(c.elegida) is not None and c.pastilla().contains(c.caja(c.elegida))
hecho.clear()
QTest.mouseClick(c, Qt.LeftButton, pos=c.caja(4).center().toPoint())  # la ficha de la Libreta
QTest.qWait(30)
assert hecho[0][0] == "abrir_libreta"
b.accion("todo")                                                        # el botón de los cuatro cuadritos la abre
assert c.isVisible()
c.close()
c.abrir()
QTest.keyClick(c.campo, Qt.Key_Escape)
assert not c.isVisible()
c.abrir()
c.abrir()                                                               # la misma tecla la quita
assert not c.isVisible()

# ---------- la tecla: con y sin Brooh IA, apagada, u ocupada por otro programa ----------
class Atajo:
    principal = True

    def __init__(self, abrir, hablar):
        self.abre, self.habla = abrir, hablar

    def quitar(self):
        pass


real, brooh_ia.AtajoGlobal = brooh_ia.AtajoGlobal, Atajo
b.preparar_atajo_ia(False)
assert b.atajo_ia.habla is None
b.atajo_ia.abre()
assert c.isVisible()
c.close()
b.preparar_atajo_ia(True)
assert b.atajo_ia.habla
b.config["atajo_comandos"] = False
b.preparar_atajo_ia(True)
hecho.clear()
b.atajo_ia.abre()
assert hecho[0][0] == "abrir_ia" and not c.isVisible()                  # apagados: la tecla vuelve a ser de Brooh IA
b.preparar_atajo_ia(False)
assert b.atajo_ia is None
b.aplicar_ajuste("atajo_comandos", True)
assert b.atajo_ia and cargar_config()["atajo_comandos"]

# ---------- un ícono no le quita el color a lo que se escribe después ----------
p = QPainter(hoja := QImage(40, 40, QImage.Format_RGB32))
p.setPen(QColor(1, 2, 3))
pintar_icono(p, "chat", QPointF(20, 20), 1.0, QColor(255, 0, 0))
assert p.pen().style() != Qt.NoPen and p.pen().color() == QColor(1, 2, 3)
p.end()

# ---------- su sección en Ajustes, en cada estilo ----------
del b.abrir_ajustes
for estilo, _ in ESTILOS:
    aplicar_tema(estilo=estilo)
    b.config["estilo"] = estilo
    b.abrir_ajustes()
    v = b.ventana_ajustes
    v.seccion, v.cambio_seccion, v.k = "comandos", 1.0, 1.0
    zonas = v.zonas()
    assert all(v.tarjeta().contains(r) for r in zonas.values()) and sum(z.startswith("comando=") for z in zonas) == len(COMANDOS)
    letras = QFontMetricsF(v.fuente)
    assert all(letras.horizontalAdvance(n) + 60 < zonas[f"comando={k}"].width() for k, _, n, _ in COMANDOS), estilo
    c = Comandos(b)
    for texto in ("", "abre youtube"):
        c.abrir()
        c.campo.setText(texto)
        for _ in range(60):
            c.paso()
        assert not c.grab().isNull()
        if fotos:
            foto = QImage(v.width() + c.width(), v.height(), QImage.Format_RGB32)
            foto.fill(QColor(96, 130, 190))
            p = QPainter(foto)
            p.drawPixmap(0, 0, v.grab())
            p.drawPixmap(v.width(), 20, c.grab())
            p.end()
            foto.save(f"{fotos}/comandos_{estilo}{'_texto' if texto else ''}.png")
        c.close()
    hecho.clear()
    v.al_tocar("comando=manual", QPointF())
    assert hecho[0][0] == "abrir_manual"
    v.close()
print("Comandos: bien", flush=True)

# ---------- «Tu PC va lenta» ----------
abiertas = []
b.abrir_ia = lambda texto=None, escuchar=False, enviar=False: abiertas.append((texto, enviar))
b.show()
b.burbuja, b.ultima_burbuja, b.config["no_molestar"], b.apertura = None, 0, False, 0.0      # Brooh dormido
b.lenta_seguidas, b.aviso_lenta, b.en_pantalla_completa = 0, -AVISO_LENTA_CADA, False   # sin video en pantalla completa
for _ in range(2):
    b.vigilar_pc((95, 20))
assert b.burbuja is None                                   # 2 minutos lenta: todavía no
b.vigilar_pc((50, 20))
b.vigilar_pc((95, 20)); b.vigilar_pc((60, 96))
assert b.burbuja is None                                   # se cortó la racha: vuelve a contar
b.vigilar_pc((40, 97))
assert b.burbuja and "lenta" in b.burbuja["texto"]          # 3 seguidos: avisa
caja = b.rect_burbuja()
assert b.zona_en(caja.center()) == "burbuja"
b.accion("burbuja")
assert abiertas == [("mi pc va lenta", True)] and b.burbuja is None   # tocarla abre el doctor
b.vigilar_pc((99, 99))
assert b.burbuja is None                                   # no repite antes de 30 minutos
b.aviso_lenta, b.config["no_molestar"] = -AVISO_LENTA_CADA, True
b.vigilar_pc((99, 99))
assert b.burbuja is None                                   # con No molestar, nunca
b.config["no_molestar"], b.config["avisar_pc_lenta"] = False, False
b.vigilar_pc((99, 99))
assert b.burbuja is None                                   # apagado en Ajustes
assert comandos.entender("mi pc va lenta").tipo == "doctor"
b.config["avisar_pc_lenta"], b.config["inicio_conocido"], abiertas[:] = True, None, []
discord = [{"clave": "Discord", "nombre": "Discord", "activo": True}]
b.aviso_lenta = -AVISO_LENTA_CADA
b.vigilar_pc((40, 10), (50, discord))
assert b.burbuja is None and b.config["inicio_conocido"] == ["Discord"]       # la 1.ª vez solo aprende la lista
b.vigilar_pc((40, 10), (50, discord + [{"clave": "Steam", "nombre": "Steam", "activo": True}]))
assert b.burbuja and "Steam" in b.burbuja["texto"] and b.config["inicio_conocido"] == ["Discord", "Steam"]
b.accion("burbuja")
assert abiertas == [("revisa mi pc", True)]
b.aviso_lenta, b.config["no_molestar"] = -AVISO_LENTA_CADA, True
b.vigilar_pc((40, 10), (50, discord + [{"clave": "Spotify", "nombre": "Spotify", "activo": True}]))
assert b.burbuja is None and "Spotify" not in b.config["inicio_conocido"]   # ocupado: lo avisa la próxima vez
b.config["no_molestar"] = False
b.vigilar_pc((40, 10), (5, discord))
assert b.burbuja and "disco" in b.burbuja["texto"]
print("Aviso de PC lenta: bien", flush=True)
os._exit(0)
