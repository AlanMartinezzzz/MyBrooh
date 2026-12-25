"""Prueba de «quita» y «cierra»: qué se entiende, cuándo pregunta y que de verdad se cierre. Solo toca ventanas suyas.
Uso: python prueba_cerrar.py
"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

casa = Path(tempfile.mkdtemp(prefix="brooh_prueba_"))
assert "ajustes" not in sys.modules, "Brooh ya se cargó con tus datos de verdad: corre esta prueba sola"
os.environ["USERPROFILE"] = os.environ["HOME"] = str(casa)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import brooh_acciones as ba
import brooh_ia as ia
from brooh_acciones import entender, entender_todo

mias = ["Bloc de notas", "Brave", "Discord", "Minecraft Launcher", "Obsidian", "Rocket League", "Spotify", "Steam", "WhatsApp", "Word"]


def que_entendio(frase):
    accion = entender(frase)
    return None if accion is None else (accion.tipo, accion.datos.get("cual") or accion.datos.get("nombre") or accion.datos.get("frente"))


with patch.dict(ba._APPS, nombres=mias, tuyas=["Obsidian", "Rocket League"], carpetas={}):
    # ---------- lo que se cierra al decirlo ----------
    for espera, frases in {
        ("herramienta", "fin_enfoque"): ("quita el enfoque", "quitar enfoque", "quita el modo enfoque", "quítame el enfoque", "cierra el enfoque", "termina el modo enfoque",
                                         "apaga el modo enfoque", "desactiva el enfoque", "detén el enfoque", "cancela el enfoque", "para el enfoque", "sal del modo enfoque",
                                         "ya no quiero enfoque", "ya no quiero estar en modo enfoque", "sácame del enfoque", "quiero que quites el enfoque", "stop the focus session"),
        ("cerrar", "navegador"): ("quita el navegador", "quitar navegador", "cierra el navegador", "cierra internet", "me puedes quitar el navegador", "close the browser"),
        ("cerrar", "discord"): ("quita Discord", "quítame Discord", "cierra Discord", "quita el Discord", "apaga Discord", "puedes cerrar Discord", "quiero cerrar Discord", "me cierras Discord",
                                "quiero que cierres Discord", "quiero que quites Discord", "mata Discord", "sal de Discord", "salte de Discord", "sácame de Discord", "cierra la app de Discord",
                                "quita la aplicación Discord", "cierra ya Discord", "cierra Discord ahorita", "ya no quiero ver Discord", "close Discord"),
        ("cerrar", "youtube"): ("quita YouTube", "cierra YouTube", "cierra la página de YouTube", "quita el YouTube"),
        ("cerrar", "word"): ("quita Word", "cierra el Word"),
        ("cerrar", "rocket league"): ("quita Rocket League", "cierra el juego Rocket League"),
        ("cerrar", "calculadora"): ("quita la calculadora", "cierra la calculadora"),
        ("cerrar", "ventana"): ("cierra esto", "quita esto", "cierra esta ventana", "quita la ventana", "cierra esta app", "cierra lo que tengo abierto"),
        ("cerrar", "pestaña"): ("cierra la pestaña", "quita esta pestaña", "cierra esta página"),
        ("herramienta", "cerrar_mio"): ("cierra la libreta", "quita la libreta", "cierra la agenda", "quita tus ajustes", "cierra el manual", "cierra el chat"),
    }.items():
        for frase in frases:
            assert que_entendio(frase) == espera, (frase, que_entendio(frase), espera)
            assert not ia.hay_que_preguntar(entender(frase)), f"preguntó por algo que se dijo claro: {frase}"
            assert ia.hay_que_preguntar(entender(frase), "siempre"), f"en «Preguntar siempre» no preguntó: {frase}"

    # ---------- pregunta solo si entendió otra cosa, o si es algo que no se deshace ----------
    dudosa = entender("cierra maincra")
    assert dudosa.titulo == "Cerrar Minecraft Launcher" and dudosa.permiso and ia.hay_que_preguntar(dudosa), dudosa
    for frase in ("apaga la computadora", "quita Discord del inicio", "cierra Brooh", "cierra el juego"):
        assert ia.hay_que_preguntar(entender(frase)), frase
    for frase in ("cierra Discord", "quita el enfoque"):                             # lo que propone el cerebro, siempre con tu Sí
        assert ia.hay_que_preguntar(entender(frase), del_cerebro=True) and ia.hay_que_preguntar(entender(frase), "nunca", True, True), frase
    for por_llamada in (True, False):                                               # con «Oye Brooh» tampoco pregunta lo que se dijo claro
        modo = ia.ChatIA.modo_permiso(SimpleNamespace(por_voz=True, nucleo=SimpleNamespace(
            ajustes={"permiso_acciones": "cambios"}, _oido=SimpleNamespace(por_llamada=por_llamada))))
        assert not ia.hay_que_preguntar(entender("cierra Discord"), modo)

    # ---------- lo que ya significaba otra cosa sigue igual ----------
    for frase, tipo in (("quita la música", "musica"), ("quita el video", "musica"), ("quítale la pausa", "musica"), ("quita el silencio", "volumen"), ("quita el volumen", "volumen"),
                        ("quita las ventanas", "escritorio"), ("minimiza todo", "escritorio"), ("quita el modo oscuro", "tema"), ("sácame la calculadora", "app"), ("saca el bloc de notas", "app")):
        assert que_entendio(frase)[0] == tipo, (frase, que_entendio(frase))
    for frase, cual in (("quita no molestar", "ajuste"), ("quita las islas", "ajuste"), ("quita la isla de música", "ajuste"), ("quita el modo juego", "ajuste"), ("quita mis avisos", "sin_avisos"),
                        ("empieza el modo enfoque", "enfoque"), ("modo enfoque 45", "enfoque"), ("quiero enfocarme una hora", "enfoque")):
        assert que_entendio(frase) == ("herramienta", cual), (frase, que_entendio(frase))
    for frase in ("quita el acento de esta palabra", "quita las comas", "quita el último párrafo", "termina mi ensayo", "termina la historia", "apaga la luz", "quita las notas",
                  "cierra la sesión", "cierra todo", "cómo cierro Discord", "cómo quito el modo enfoque", "por qué se cierra Discord", "quítame el estrés", "saca la raíz de 16",
                  "ya no quiero estudiar", "cierra el ensayo con una frase bonita", "mata el tiempo conmigo", "ya cerré Discord"):
        accion = entender(frase)
        assert accion is None or accion.tipo not in ("cerrar", "herramienta"), (frase, accion)
    assert [a.datos["nombre"] for a in entender_todo("cierra Discord y Spotify")] == ["discord", "spotify"]
    assert [a.datos["nombre"] for a in entender_todo("quita Discord y Word")] == ["discord", "word"]
    assert [a.tipo for a in entender_todo("quita el enfoque y pon música")] == ["herramienta", "herramienta"]
    assert entender_todo("cierra la puerta y dime un chiste") == []
assert ia.orden_de({"function": {"name": "terminar_enfoque", "arguments": {}}}) and que_entendio(ia.COMO_ORDEN["terminar_enfoque"]({})) == ("herramienta", "fin_enfoque")

# ---------- «ciérralo»: lo último que abrió; si no abrió nada, lo que tienes al frente ----------
for ultima, dicho, queda in (("Discord", "cierralo", "cierra Discord"), ("YouTube", "ya quitala", "cierra YouTube"), ("", "cierralo", "cierra esto"), ("", "quitalo", "quitalo")):
    assert ia.ChatIA.completar(SimpleNamespace(falta="", ultima_app=ultima), dicho, dicho) == queda, (ultima, dicho)
print("Entender: bien", flush=True)

# ---------- qué ventana se cierra, sin tocar ninguna ----------
VENTANAS = [ba.Ventana(1, "Inicio - Brave", "brave.exe", "Chrome_WidgetWin_1"), ba.Ventana(2, "Gatos (4K) - YouTube - Brave", "brave.exe", "Chrome_WidgetWin_1"),
            ba.Ventana(3, "Tarea - Microsoft Edge", "msedge.exe", "Chrome_WidgetWin_1"), ba.Ventana(4, "Calculadora", "calculatorapp.exe", "ApplicationFrameWindow"),
            ba.Ventana(5, "Descargas: Explorador de archivos", "explorer.exe", "CabinetWClass"), ba.Ventana(6, "ensayo.docx - Word", "winword.exe", "OpusApp"),
            ba.Ventana(7, "brooh - Visual Studio Code", "code.exe", "Chrome_WidgetWin_1"), ba.Ventana(8, "Cómo usar Discord - Brave", "brave.exe", "Chrome_WidgetWin_1")]
if ba.ES_WINDOWS:
    pedidas, pestanas = [], []
    with patch.object(ba, "ventanas_abiertas", lambda: list(VENTANAS)), patch.object(ba, "_pedir_cierre", lambda v: (pedidas.extend(x.id for x in v), "cerradas")[1]), \
            patch.object(ba, "_cerrar_pestana", lambda v: pestanas.append(v.id) or True), patch.object(ba, "procesos_de", lambda n: {"spotify": ["Spotify.exe"], "brave": ["brave.exe"], "edge": ["msedge.exe"], "word": ["WINWORD.EXE"]}.get(n, [])), \
            patch.object(ba, "_cerrar_procesos", lambda p: False), patch.dict(ba._APPS, nombres=mias):
        for frase, cierra, pestana in (("quita el navegador", [1, 2, 8], []), ("quita Brave", [1, 2, 8], []), ("cierra Edge", [3], []), ("cierra YouTube", [], [2]), ("quita la calculadora", [4], []),
                                       ("cierra el explorador", [5], []), ("quita Word", [6], []), ("cierra esto", [1], []), ("cierra la pestaña", [], [1])):
            pedidas.clear(), pestanas.clear()
            bien, dijo = ba.hacer(entender(frase))
            assert (sorted(pedidas), pestanas) == (cierra, pestana) and bien and dijo.startswith("Listo, cerré"), (frase, pedidas, pestanas, dijo)
        for frase, dice in (("cierra Discord", "No veo Discord entre lo que tienes abierto."), ("cierra Netflix", "No veo Netflix al frente. Pon esa pestaña adelante y dímelo otra vez."),
                            ("quita Spotify", "Spotify sigue trabajando junto al reloj. Ahí lo puedes cerrar del todo.")):
            pedidas.clear(), pestanas.clear()
            assert ba.hacer(entender(frase)) == (False, dice) and not pedidas and not pestanas, (frase, ba.hacer(entender(frase)))
    with patch.object(ba, "ventanas_abiertas", lambda: list(VENTANAS)), patch.object(ba, "procesos_de", lambda n: ["WINWORD.EXE"]):
        for como, dice in (("pregunta", "Quise cerrar Word, pero sigue ahí. Quizá tiene algo sin guardar."), ("protegida", "No pude cerrar Word. Windows lo protege: ciérralo con su X.")):
            with patch.object(ba, "_pedir_cierre", lambda v, como=como: como):
                assert ba.hacer(entender("cierra Word")) == (False, dice)
    assert not {"brooh.exe", "python.exe"} & {v.programa for v in ba.ventanas_abiertas()} and all(v.clase not in ("Progman", "Shell_TrayWnd") for v in ba.ventanas_abiertas())
    with patch("psutil.process_iter", lambda campos: [SimpleNamespace(info={"name": n}) for n in ("Code.exe", "cod.exe", "Discord.exe", "steamwebhelper.exe", "svchost.exe")]):
        assert ba.procesos_de("cod") == ["cod.exe"] and ba.procesos_de("visual studio code") == ["Code.exe"] and ba.procesos_de("discord") == ["Discord.exe"]
        assert ba.procesos_de("host") == [] and ba.procesos_de("steam") == ["steamwebhelper.exe"]
print("Elegir la ventana: bien", flush=True)

# ---------- de verdad: un programa hecho aquí, que se cierra, y otro que se niega ----------
compilador = Path(os.environ.get("WINDIR", "C:/Windows")) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
if ba.ES_WINDOWS and compilador.exists():
    (casa / "p.cs").write_text("""using System; using System.Windows.Forms; using System.Drawing;
class P { [STAThread] static void Main(string[] a) { var f = new Form(); f.Text = "Hoja - Pruebita"; f.StartPosition = FormStartPosition.Manual;
  f.Location = new Point(-4000, -4000); f.ShowInTaskbar = false; if (a.Length > 0) f.FormClosing += (s, e) => { e.Cancel = true; };
  var t = new Timer(); t.Interval = 30000; t.Tick += (s, e) => Environment.Exit(0); t.Start(); Application.Run(f); } }""", encoding="utf-8")
    programa = casa / "pruebitabrooh.exe"
    subprocess.run([str(compilador), "-nologo", "-target:winexe", f"-out:{programa}", str(casa / "p.cs")], check=True, capture_output=True, creationflags=ba.SIN_VENTANA)

    def abrir(*como, cuantas=1):
        p = subprocess.Popen([str(programa), *como])
        fin = time.time() + 10
        while time.time() < fin and sum(v.programa == "pruebitabrooh.exe" for v in ba.ventanas_abiertas()) < cuantas:
            time.sleep(0.05)
        return p
    dos = [abrir(), abrir(cuantas=2)]
    assert ba.hacer(entender("cierra pruebitabrooh")) == (True, "Listo, cerré Pruebitabrooh.")
    assert all(p.wait(3) == 0 for p in dos), "dijo que lo cerró y sigue abierto"
    terca = abrir("terca")
    try:
        bien, dijo = ba.hacer(entender("cierra pruebitabrooh"))
        assert not bien and "sigue ahí" in dijo and terca.poll() is None, dijo      # nunca a la fuerza: puede tener algo sin guardar
        assert not ba.cerrar_programa(["pruebitabrooh.exe"])                             # el botón del panel usa lo mismo
    finally:
        terca.kill()
        terca.wait()
    assert ba.hacer(entender("cierra pruebitabrooh")) == (False, "No veo Pruebitabrooh entre lo que tienes abierto.")
    print("Cerrar de verdad: bien", flush=True)
print("Todo bien: «quita» y «cierra»")
