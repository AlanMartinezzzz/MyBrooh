# 🧰 Mis archivos .bat
> Un `.bat` es una lista de comandos que Windows ejecuta en orden cuando le das doble clic.
> Todos viven en la carpeta `Broo/`.

## ¿Cuál uso?
| Quiero... | Usa | Tarda |
|---|---|---|
| Ver un cambio que acabo de hacer en el código | **`probar.bat`** | 1 segundo |
| Dejar instalada la versión nueva (con acceso directo) | **`actualizarBrooh.bat`** | 1–2 minutos |
| ~~Solo construir el .exe~~ | ~~`construir.bat`~~ (viejo, no usar) | — |

## Mi rutina
1. Cambio algo en `main.py` y guardo.
2. Abro **`probar.bat`** → reviso que funcione. Repito hasta que me guste.
3. Abro **`actualizarBrooh.bat`** → queda instalado.
4. Guardo en Git: `git add -A` → `git commit -m "qué cambié"` → `git push`
5. Lo anoto en mi [[Diario/2026-11-28|Diario]].

---

## ▶️ probar.bat
**Qué hace:**
1. Cierra el Brooh instalado (para que no salgan dos islas).
2. Ejecuta `python main.py` → abre Brooh directo desde el código.

**Cuándo:** todo el tiempo mientras programo.
**Para cerrarlo:** cierro la ventana negra.
**Ojo:** no activar "Iniciar con Windows" desde aquí (guardaría la ruta del código, no del .exe).

## 📦 actualizarBrooh.bat
**Qué hace:**
1. Cierra Brooh (y el `Broo.exe` viejo) si están abiertos.
2. Revisa que PyInstaller y PySide6 estén instalados (`pip install`).
3. Construye `Brooh.exe` con PyInstaller **fuera de OneDrive**, en `%LOCALAPPDATA%\Brooh_construccion`.
4. Lo copia a `%LOCALAPPDATA%\Brooh` (la versión instalada).
5. Crea el acceso directo en el Escritorio y en el menú Inicio.
6. Abre Brooh.

**Cuándo:** cuando algo ya quedó bien y quiero la versión "oficial".
**Si falla:** leer el mensaje rojo/arriba y buscar en `Bugs/`. Bugs que ya pasaron aquí:
- [[pyinstaller no se reconoce]]
- [[PyInstaller Acceso denegado en build (OneDrive)]]
- [[Windows bloquea Brooh.exe (Control Inteligente de Aplicaciones)]]

## 🗑️ construir.bat (viejo)
Era la primera versión: construye dentro de OneDrive (`Broo/dist`) y no instala nada.
Ya no hace falta → `actualizarBrooh.bat` hace todo. Lo puedo borrar.

---

## Palabras que aparecen en los .bat
| Comando | Qué significa |
|---|---|
| `@echo off` | No mostrar cada comando, solo los mensajes |
| `cd /d "%~dp0"` | Ir a la carpeta donde está este .bat |
| `%~dp0` | "La carpeta de este archivo" |
| `set NOMBRE=valor` | Crear una variable; se usa como `%NOMBRE%` |
| `%LOCALAPPDATA%` | `C:\Users\Alan\AppData\Local` |
| `echo texto` | Mostrar un mensaje |
| `taskkill /IM X.exe /F` | Cerrar a la fuerza un programa |
| `>nul 2>&1` | Esconder lo que imprima el comando |
| `python -m algo` | Ejecutar un paquete de Python (evita problemas de PATH) |
| `if errorlevel 1` | "Si el comando anterior falló..." |
| `robocopy A B /MIR` | Copiar A en B dejándolos idénticos |
| `start "" programa` | Abrir un programa sin esperar a que se cierre |
| `pause` | Esperar a que presione una tecla |
