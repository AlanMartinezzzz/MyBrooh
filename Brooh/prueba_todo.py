"""La multiprueba: corre todas las pruebas de Brooh, varias a la vez, y dice en una lista qué está bien y qué falló.
    python prueba_todo.py              o doble clic en probarTodo.bat (en Mac, probarTodo.command)
No abre ventanas ni toca tu ~/.brooh. Una prueba nueva entra sola con llamarse prueba_algo.py."""
import os
import random
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).parent
TARDADAS = ("ventanas", "costado", "arriba", "basica", "mini_y_repisa", "libreta")     # primero: así todo acaba antes
TOPE = 480                                                 # segundos: una prueba trabada también cuenta como falla


def orden(archivo):
    nombre = archivo.stem[7:]
    return TARDADAS.index(nombre) if nombre in TARDADAS else len(TARDADAS)


def trabajos():
    for archivo in sorted(AQUI.glob("prueba_*.py"), key=orden):
        nombre = archivo.stem[7:]
        if nombre == "al_azar":                            # dos recorridos distintos cada vez
            for semilla in random.sample(range(10000), 2):
                yield f"al azar, semilla {semilla}", [archivo.name, str(semilla), "45"]
        elif nombre != "todo":
            yield nombre.replace("_", " "), [archivo.name]
            if nombre == "ventanas" and sys.platform == "win32":
                yield "ventanas como si fuera una Mac", [archivo.name, "mac"]


def correr(trabajo):
    nombre, partes = trabajo
    inicio, notas = time.monotonic(), carpeta / f"{nombre}.txt"
    with open(notas, "wb") as salida:
        try:                                               # con prioridad baja: puedes seguir usando la computadora
            codigo = subprocess.run([sys.executable, "-X", "utf8", "-B", *partes], cwd=AQUI, stdout=salida, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                    timeout=TOPE, creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)).returncode
        except subprocess.TimeoutExpired:
            codigo = "se trabó"
    print(f"  {'✓' if codigo == 0 else '✗'} {nombre} ({time.monotonic() - inicio:.0f} s)", flush=True)
    return nombre, codigo, notas


if __name__ == "__main__":
    carpeta, inicio, todos = Path(tempfile.mkdtemp(prefix="brooh_prueba_")), time.monotonic(), list(trabajos())
    print(f"Multiprueba de Brooh: {len(todos)} pruebas. Tarda unos minutos.\n", flush=True)
    with ThreadPoolExecutor(max(2, min(5, (os.cpu_count() or 4) // 2))) as varios:
        fallas = [r for r in varios.map(correr, todos) if r[1] != 0]
    for nombre, codigo, notas in fallas:
        print(f"\n--- {nombre} ({codigo}) ---\n" + "\n".join(notas.read_text(encoding="utf-8", errors="replace").splitlines()[-25:]))
    minutos = (time.monotonic() - inicio) / 60
    print(f"\nTodo bien: {len(todos)} de {len(todos)}, en {minutos:.1f} minutos." if not fallas else
          f"\nFallaron {len(fallas)} de {len(todos)}: {', '.join(n for n, *_ in fallas)}.\nLo que dijo cada una: {carpeta}")
    sys.exit(bool(fallas))
