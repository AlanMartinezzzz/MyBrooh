# Guía de desarrollo

## Requisitos
- Windows 10/11
- Python 3.12 o superior
- `pip install -r requirements.txt` (PySide6, pypdf, cryptography, pillow, pyinstaller, winrt, pycaw, psutil, pywin32,
  mammoth, openpyxl, python-pptx, certifi; en Mac además pyobjc Cocoa, Vision y Quartz)
- Internet para el clima (Open-Meteo) y para descargar PresentMon la primera vez que se activa el Modo juego
- Opcional: LibreOffice o Microsoft Word (la conversión de `.docx`, `.xlsx`, `.pptx` y `.txt` ya viene incluida)
- Opcional, para Brooh IA: [Ollama](https://ollama.com/download). Brooh descarga el modelo la primera vez; para
  probar a mano, `ollama run qwen2.5:7b`. La IA no necesita paquetes de Python nuevos: usa `urllib`, `ctypes`
  (DPAPI y el atajo) y `pypdf` (que ya usa Brooh).
- Para ver el asistente de la primera vez otra vez, borra `activada` de `~/.brooh/ia/ajustes.json` (o el
  archivo entero; la clave cifrada se pierde).

## Scripts
| Script | Uso | Tiempo |
|---|---|---|
| `Brooh/probar.bat` | Ejecuta Brooh desde el código en **modo depuración** | ~1 s |
| `Brooh/actualizarBrooh.bat` | Construye el `.exe`, lo instala y crea accesos directos | 1–2 min |
| `Brooh/subirGitHub.bat` | Guarda todos los cambios (commit) y los sube a GitHub | segundos |

`actualizarBrooh.bat` construye en `%LOCALAPPDATA%\Brooh_construccion` e instala en `%LOCALAPPDATA%\Brooh`.

## Mac
Brooh también corre en macOS. En la carpeta `Brooh/` están los equivalentes de los `.bat`:

| Windows | Mac | Qué hace |
|---|---|---|
| `probar.bat` | `probar.command` | Corre Brooh desde el código (modo depuración) |
| `actualizarBrooh.bat` | `actualizarBrooh.command` | Construye `Brooh.app` y la instala en `~/Applications` |
| `subirGitHub.bat` | `subirGitHub.command` | Guarda y sube todo a GitHub (`main`) |

**Primera vez en el Mac**
1. Instala Python 3 (python.org) y Git.
2. Clona el repositorio y abre `Brooh/probar.command` con doble clic. Si macOS no lo deja abrirlo, ejecuta en
   Terminal `chmod +x Brooh/*.command` (al subir desde Windows, `subirGitHub.bat` ya los marca como ejecutables).
3. Acepta los permisos que pide macOS:
   - **Automatización:** para leer Spotify o Música y las pestañas del navegador;
   - **Accesibilidad:** solo para cerrar pestañas de Firefox.

**Qué cambia en Mac**
- Música: Spotify y Música por AppleScript (no hay volumen por app; se usa el del sistema).
- Escudo: Chrome, Edge, Brave, Vivaldi, Opera, Arc y Safari cierran la pestaña con AppleScript; Firefox con
  Cmd+W; las apps se ocultan.
- No disponibles por ahora: lectura de texto (OCR) en Captura, la GPU en Rendimiento, el Modo juego y
  Word/PowerPoint con Office (sí con LibreOffice).
- El código usa `ES_MAC`, `FUENTE_UI`, `siempre_visible_en_mac()` y `arriba_de_la_pantalla()`.

> Esta versión todavía no se ha probado en un Mac real: anota en Obsidian lo que falle.

## Cambiar colores
Los colores están en `TEMAS` (sección 1 de `main.py`). Cambia el mismo nombre en `"oscuro"` y `"claro"`.
Si cambias el fondo de la pantalla o del trapecio, cámbialo también en los scripts de `diseño/`.

## Imágenes generadas
Algunas imágenes de `Brooh/Frames/` se generan con scripts de `Brooh/diseño/` (requieren `pip install pillow numpy`):
| Script | Genera |
|---|---|
| `diseño/generar_dormido.py` | `dormido_base.png`, `dormido_ojos.png` (+ `_claro`) |
| `diseño/generar_despierto.py` | `despierto_base.png` (+ `_claro`), `despierto_silueta.png` |
| `diseño/generar_icono.py` | `brooh.ico` (programa y accesos directos), `Frames/icono.png` (bandeja), `diseño/logo_512.png` |
Si cambias colores o medidas del diseño, edita el script y vuelve a ejecutarlo.

## Depurar
1. Abre `probar.bat`: la ventana negra muestra todo lo que pasa (Brooh se ve normal).
   Para ver las zonas clicables en rojo, quita el `rem` de `set BROOH_ZONAS=1` en `probar.bat`.
2. Para registrar algo tuyo: `registro.debug("Mi valor: %s", valor)` (sale solo en depuración)
   o `registro.info(...)` (siempre queda en `brooh.log`).
3. Si algo falla en el `.exe`, revisa `C:\Users\<tú>\.brooh\brooh.log`.

## Flujo de trabajo
1. Antes de un cambio grande, guardar lo que funciona: `git add -A` y `git commit -m "..."`.
2. Programar y probar con `probar.bat`.
3. Documentar el cambio en `CHANGELOG.md`, sección **[Sin publicar]**,
   y en `docs/` si cambia el uso o la arquitectura.
4. Commit con un mensaje que diga **qué** cambió: `git commit -m "Agrega carpeta de salida a Word a PDF"`
5. Subir: `git push` (todo se trabaja en `main`).

## Agregar una herramienta
1. En `INVENTARIO`, poner `"listo": True` a la herramienta; su botón ya está en `BARRA` (zona = su `id`).
2. Crear su pantalla: `pintar_pantalla_<id>(pintor)` y llamarla en `pintar_pantalla()`.
3. Agregar sus zonas clicables en `zonas()` y sus acciones en `accion()`.

## Versiones
Se usa [Versionado Semántico](https://semver.org/lang/es/): `MAYOR.MENOR.PARCHE`
- **PARCHE** (0.2.**1**): se corrigen errores.
- **MENOR** (0.**3**.0): se agrega algo nuevo sin romper lo anterior.
- **MAYOR** (**1**.0.0): cambios grandes o la primera versión estable.
- **-beta.N** (1.0.0-**beta.1**): versión de prueba antes de la estable.

Al publicar una versión: renombrar **[Sin publicar]** en `CHANGELOG.md` a `[X.Y.Z] - AAAA-MM-DD`
y crear una sección **[Sin publicar]** vacía arriba.

## Publicar una versión (Windows y Mac)
GitHub construye Brooh en sus propias computadoras (Windows y Mac) con `.github/workflows/construir.yml`
(copia en `docs/construir-brooh.yml`). Así no hace falta tener un Mac para crear la versión de Mac.
1. Actualiza `CHANGELOG.md` (ver «Versiones») y `VERSION` en `main.py`.
2. Doble clic en **`Brooh/publicarVersion.bat`**: copia la receta a `.github/workflows/`, sube todo y abre
   GitHub con la versión ya escrita (para otra versión, cambia `v1.0.0-beta.1` dentro del `.bat`).
   A mano sería: **Releases → Draft a new release → Choose a tag** (`v1.0.0-beta.1`) → título.
3. **Publish release**. En la pestaña **Actions** verás «Construir Brooh» trabajando (~10–15 min).
4. Al terminar, la versión tiene `Brooh-Windows.zip` y `Brooh-Mac.zip` para descargar.

Para probar la construcción sin publicar: **Actions → Construir Brooh → Run workflow**. Los archivos quedan
como «Artifacts» al final de esa ejecución.

## Problemas conocidos
| Problema | Solución |
|---|---|
| Windows bloquea `Brooh.exe` (Control Inteligente de Aplicaciones) | El `.exe` no está firmado. Usar `probar.bat` mientras tanto. |
| "Acceso denegado" al construir | OneDrive bloquea archivos; `actualizarBrooh.bat` ya construye fuera de OneDrive. |
