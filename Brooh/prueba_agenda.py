"""Revisa la Agenda con calendarios de mentira, sin internet ni tocar tus Documentos ni tu ~/.brooh:  python prueba_agenda.py
Si le das una carpeta, ahí guarda fotos:  python prueba_agenda.py C:/fotos estandar"""
import json
import os
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
fotos = sys.argv[1] if len(sys.argv) > 1 else None
estilo = sys.argv[2] if len(sys.argv) > 2 else "estandar"
os.environ.update(USERPROFILE=str(casa), HOME=str(casa), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR=r"C:\Windows\Fonts",
                  QT_SCALE_FACTOR="2" if fotos else "1")
(casa / ".brooh").mkdir()
(casa / ".brooh" / "config.json").write_text(json.dumps({"estilo": estilo, "intro": False, "recorrido_visto": True, "musica": False,
                                                        "hoy": False, "rendimiento": False, "sonidos": False}))
import urllib.error
import urllib.request
import libreta
libreta.CARPETA_LIBRETA = casa / "Libreta"                 # nunca en los Documentos de verdad
from main import *
import agenda
import llavero_de_mentira
import ventana_agenda
from agenda import cuando_es, enlace_de_calendario, juntar, leer_ics
from PySide6.QtCore import QDate, QDateTime, QPointF, QTime, QTimeZone
from PySide6.QtTest import QTest


def fallo(*error):                                         # también los que pasan dentro de Qt, que no detienen el programa
    traceback.print_exception(*error)
    os._exit(1)


sys.excepthook = fallo
llavero_de_mentira.poner(agenda)
hoy = date.today()
en = lambda dias: (hoy + timedelta(days=dias)).strftime("%Y%m%d")
iso = lambda dias: (hoy + timedelta(days=dias)).isoformat()
evento = lambda *lineas: "\r\n".join(("BEGIN:VEVENT", *lineas, "END:VEVENT"))
calendario = lambda *eventos, nombre="": "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", *([f"X-WR-CALNAME:{nombre}"] if nombre else []),
                                                       *eventos, "END:VCALENDAR", ""])

# ---------- leer lo que manda cada plataforma ----------
GOOGLE = calendario(evento(f"DTSTART:{en(2)}T180000Z", "UID:g1@google.com", "SUMMARY:Tarea: Integrales\\, parte 2", "STATUS:CONFIRMED",
                           "BEGIN:VALARM", "SUMMARY:Alarma", f"DTSTART:{en(9)}T000000Z", "END:VALARM"),
                    evento(f"DTSTART:{en(3)}T180000Z", "UID:g2@google.com", "SUMMARY:Cancelada", "STATUS:CANCELLED"),
                    evento(f"DTSTART;TZID=America/Guatemala:{en(1)}T070000", "UID:g3@google.com", "SUMMARY:Clase", "RRULE:FREQ=WEEKLY"),
                    nombre="Cálculo II")
nombre, salen = leer_ics(GOOGLE)
assert nombre == "Cálculo II" and [e["titulo"] for e in salen] == ["Tarea: Integrales, parte 2"], salen
en_casa = QDateTime(QDate.fromString(en(2), "yyyyMMdd"), QTime(18, 0), QTimeZone(b"UTC")).toLocalTime()
assert (salen[0]["dia"], salen[0]["hora"]) == (en_casa.date().toString(Qt.ISODate), en_casa.time().toString("HH:mm"))
MOODLE = calendario(evento("UID:77@moodle", "SUMMARY:Vencimiento de Ensayo sobre la revolución indus\r\n trial", f"DTSTART;VALUE=DATE:{en(0)}",
                           "CATEGORIES:Historia 101"))
assert [(e["titulo"], e["materia"], e["dia"], e["hora"]) for e in leer_ics(MOODLE)[1]] == \
    [("Vencimiento de Ensayo sobre la revolución industrial", "Historia 101", iso(0), "")]
CANVAS = calendario(evento("UID:event-assignment-5", "SUMMARY:Laboratorio 3 [QUIM-101]", f"DTSTART;VALUE=DATE;VALUE=DATE:{en(5)}"))
assert [(e["titulo"], e["materia"]) for e in leer_ics(CANVAS)[1]] == [("Laboratorio 3", "QUIM-101")]
OUTLOOK = 'Central America Standard Time'
assert cuando_es("20261224T235900", {"TZID": OUTLOOK}) == cuando_es("20261225T055900Z", {}) == cuando_es("20261224T235900", {"TZID": '"America/Guatemala"'})
assert cuando_es("20261224T235900", {"TZID": "Zona Inventada"}) == ("2026-12-24", "23:59")
assert all(cuando_es(malo, {}) is None for malo in ("", "20261340", "20261224T990000", "ayer", "2026-12-24"))

# ---------- lo raro y lo malo ----------
assert leer_ics(calendario(evento(f"DTSTART:{en(-60)}T000000Z", "UID:1", "SUMMARY:Vieja"), evento("UID:2", "SUMMARY:Sin fecha"),
                           evento(f"DTSTART:{en(1)}T120000", "UID:3"), "BEGIN:VEVENT", "SUMMARY:A medias"))[1] == []
sucio = leer_ics(calendario(evento(f"DTSTART;VALUE=DATE:{en(1)}", "UID:1", "SUMMARY:Hola\u202e\u200b <b>x</b>\\n" + "z" * 5000)))[1][0]["titulo"]
assert sucio.startswith("Hola <b>x</b> z") and len(sucio) == 200
muchos = calendario(*[evento(f"DTSTART;VALUE=DATE:{en(1)}", f"UID:{i}", "SUMMARY:x") for i in range(5000)])
antes = time.monotonic()
assert len(leer_ics(muchos)[1]) == agenda.EVENTOS_MAXIMOS and time.monotonic() - antes < 5
for otra_cosa in ("", "<html>Inicia sesión</html>"):
    try:
        leer_ics(otra_cosa)
        raise SystemExit("aceptó algo que no es un calendario")
    except agenda.NoEsCalendario:
        pass
assert enlace_de_calendario(" webcal://a.com/x.ics ") == "https://a.com/x.ics"
assert not any(enlace_de_calendario(malo) for malo in ("http://a.com/x.ics", "file:///C:/x.ics", "https://u:p@a.com/x", "https://a.com/\nx", "hola", "",
                                                       "webcal://", "https://a.com/" + "x" * 3000))
try:
    agenda.SoloHttps().redirect_request(urllib.request.Request("https://a.com"), None, 302, "", {}, "http://a.com/x.ics")
    raise SystemExit("siguió un enlace sin candado")
except agenda.NoEsCalendario:
    pass

# ---------- conectar ----------
SECRETO = "https://calendar.ejemplo.com/private-abc123/basic.ics"
internet = {SECRETO: GOOGLE}


def bajar(enlace):
    if isinstance(internet[enlace], Exception):
        raise internet[enlace]
    return internet[enlace]


agenda.bajar_calendario = bajar
app = QApplication.instance() or QApplication(sys.argv)
b = Brooh()
a = b.agenda


def esperar():
    hasta = time.monotonic() + 10
    while a.leyendo and time.monotonic() < hasta:
        app.processEvents()
        time.sleep(0.01)
    assert not a.leyendo


a.conectar("http://a.com")
assert a.estado == agenda.ERRORES["enlace"] and not a.leyendo
a.conectar(SECRETO, "Classroom")
esperar()
assert [c["nombre"] for c in a.calendarios] == ["Cálculo II"] and a.estado == "Conectado. 1 fecha por venir", a.estado
a.conectar(SECRETO.replace("https", "webcal"), "Classroom")
esperar()
assert len(a.calendarios) == 1 and a.estado == agenda.ERRORES["repetido"]
guardado = agenda.ARCHIVO_AGENDA.read_text(encoding="utf-8")
assert casa in agenda.ARCHIVO_AGENDA.parents and "abc123" not in guardado and "Integrales" in guardado      # el enlace va con candado
assert a.aviso_de_nuevas() is None                         # lo que ya estaba al conectar no es nuevo

# ---------- lo nuevo se avisa una vez ----------
nueva = evento(f"DTSTART;VALUE=DATE:{en(3)}", "UID:g9@google.com", "SUMMARY:Proyecto final")
internet[SECRETO] = GOOGLE.replace("END:VCALENDAR", nueva + "\r\nEND:VCALENDAR")
a.revisar()
esperar()
otra = agenda.Agenda(b)
assert len(otra.nuevas) == 1 and len(otra.eventos()) == 2  # si cierras Brooh antes del aviso, no se pierde
b.show()
b.burbuja, b.en_pantalla_completa, b.apertura = None, False, 0.0
b.config["no_molestar"] = True
b.vigilar_entregas()
assert b.burbuja is None and a.nuevas                      # ocupado: espera
b.config["no_molestar"] = False
b.vigilar_entregas()
assert b.burbuja["texto"].startswith("Nuevo: *Proyecto final* para "), b.burbuja["texto"]
b.accion("burbuja")
v = b.ventana_agenda
assert v.isVisible() and v.dia == iso(3) and [p.titulo for p in v.lista()] == ["Proyecto final"]
assert a.aviso_de_nuevas() is None

# ---------- sin internet se ve lo último; si el enlace murió, lo dice ----------
for error, dice in ((OSError("sin internet"), ""), (urllib.error.HTTPError(SECRETO, 404, "", None, None), agenda.ERRORES["caducado"])):
    internet[SECRETO] = error
    a.revisar()
    esperar()
    assert a.calendarios[0]["error"] == dice and len(a.eventos()) == 2
assert "abc123" not in "".join(f.read_text(encoding="utf-8", errors="replace") for f in (casa / ".brooh").glob("*.log*"))       # ni en el registro
internet[SECRETO] = GOOGLE.replace("END:VCALENDAR", nueva + "\r\nEND:VCALENDAR")
a.revisar()
esperar()


# ---------- la ventana ----------
def tocar(zona):
    assert zona in v.zonas(), (zona, list(v.zonas())[-12:])
    v.al_tocar(zona, v.zonas()[zona].center())
    app.processEvents()


QTest.qWait(700)
v.grab()
proyecto = lambda: next(p for p in v.pendientes if p.titulo == "Proyecto final")
tocar("hecha=0")
assert proyecto().hecha and a.hechos
tocar("seguir")
assert v.dia is None and [p.titulo for p in v.lista()] == ["Tarea: Integrales, parte 2"]
a.marcar(proyecto().evento, False)
v.recargar()
v.abrir(proyecto())                                        # se vuelve una hoja de tu Libreta, una sola vez
lv = b.ventana_libreta
assert lv.isVisible() and lv.hoja.titulo == "Proyecto final" and lv.hoja.materia == "Cálculo II" and lv.hoja.datos["entrega"] == iso(3)
v.recargar()
assert v.libreta is lv.libreta and proyecto().hoja is lv.hoja and len([p for p in v.pendientes if p.titulo == "Proyecto final"]) == 1
v.marcar(proyecto())
assert lv.hoja.datos["entregada"] and proyecto().hecha
v.marcar(proyecto())
lv.hoja.datos["entrega"] = iso(1)                          # la quieres para antes: se respeta
v.recargar()
assert proyecto().dia == iso(1)
internet[SECRETO] = internet[SECRETO].replace(f"DATE:{en(3)}", f"DATE:{en(6)}")
a.revisar()
esperar()
v.recargar()
assert proyecto().dia == lv.hoja.datos["entrega"] == iso(6)                    # tu profesor la cambió: manda la nueva
lv.al_tocar("agenda", QPointF())
assert v.dia == iso(6)
lv.close()

for zona in ("antes", "despues", "despues", "hoy", "calendarios", "guia=Moodle"):
    tocar(zona)
assert v.lado == "Moodle" and "pegar" in v.zonas()
ventana_agenda.cuadro_texto = lambda *cosas: SECRETO.replace("abc", "moodle")
internet[SECRETO.replace("abc", "moodle")] = MOODLE
tocar("pegar")
esperar()
assert [c["nombre"] for c in a.calendarios] == ["Cálculo II", "Moodle"] and a.calendarios[0]["color"] != a.calendarios[1]["color"]
assert v.lado == "calendarios" and not b.dialogo_abierto
ventana_agenda.cuadro_si_no = lambda *cosas, **mas: True
tocar("quitar=1")
assert len(a.calendarios) == 1 and not any(e["de"] == "Moodle" for e in a.eventos())
while v.k < 0.995 or v.espera_a_brooh():                   # mientras se abre enseña una foto: que termine
    assert v.isVisible()
    QTest.qWait(20)
for nombre, *_ in ventana_agenda.GUIAS:                    # cada guía cabe entera, sin meterse bajo los botones
    v.lado = nombre
    fin = []
    parrafo = v.parrafo
    v.parrafo = lambda *cosas: (fin.append(parrafo(*cosas)), fin[-1])[1]
    v.grab()
    del v.parrafo
    assert fin and max(fin) < v.partes()["pie"].top(), (nombre, max(fin), v.partes()["pie"].top())
tocar("volver")
tocar("volver")


def escribir(cuadro):                                      # la tarea nueva, como si la llenaras tú
    campos = cuadro.findChildren(QLineEdit)
    campos[0].setText("Exposición oral")
    return 1


ventana_agenda.abrir_cuadro = escribir
v.dia = iso(4)
tocar("nueva")
assert v.dia == iso(4) and [(p.titulo, p.materia) for p in v.lista()] == [("Exposición oral", ventana_agenda.MATERIA_SUELTA)]
pendientes = juntar(Libreta().hojas, a.eventos())
assert sorted(p.titulo for p in pendientes) == ["Exposición oral", "Proyecto final", "Tarea: Integrales, parte 2"]

# ---------- un archivo dañado no la rompe ----------
for malo in ("[]", "{", '{"calendarios": [{"id": 1}, 5], "hechos": 3, "nuevas": [7]}',
             '{"calendarios": [{"id": "a", "nombre": "b", "enlace": "c", "color": "#fff", "eventos": [1, {"id": 2}]}]}'):
    agenda.ARCHIVO_AGENDA.write_text(malo, encoding="utf-8")
    sana = agenda.Agenda(b)
    assert sana.eventos() == [] and sana.nuevas == []

if fotos:
    v.close()
    materias = ("Cálculo II", "Historia 101", "Química")
    for i, (dias, titulo) in enumerate(((0, "Ensayo de Historia"), (1, "Laboratorio 3"), (3, "Integrales, parte 2"), (3, "Lectura cap. 4"),
                                        (3, "Quiz de Química"), (3, "Guía 5"), (7, "Proyecto final"), (-2, "Resumen del video"))):
        Libreta().nueva_hoja(materias[i % 3], titulo=titulo, tipo="tarea", entrega=iso(dias), entregada=dias == 1)
    b.abrir_agenda()
    v = b.ventana_agenda
    for nombre, lado, dia in (("mes", "lista", None), ("dia", "lista", iso(3)), ("calendarios", "calendarios", None), ("guia", "Classroom", None)):
        v.lado, v.dia = lado, dia
        v.update()
        QTest.qWait(900)
        v.grab().save(f"{fotos}/agenda_{estilo}_{nombre}.png")
print("La Agenda lee, avisa, guarda y se ve bien.", flush=True)
sys.exit()                                                 # como sale Brooh: con os._exit, Windows a veces lo cierra mal
