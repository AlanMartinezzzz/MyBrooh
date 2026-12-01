# Guía de desarrollo

## Requisitos
- Windows 10/11
- Python 3.12 o superior
- `pip install -r requirements.txt` (PySide6, pypdf, cryptography, pillow, pyinstaller, winrt, pycaw, psutil, pywin32)
- Internet para el clima (Open-Meteo) y para descargar PresentMon la primera vez que se activa el Modo juego
- LibreOffice o Microsoft Word (para probar la conversión)

## Scripts
| Script | Uso | Tiempo |
|---|---|---|
| `Brooh/probar.bat` | Ejecuta Brooh desde el código en **modo depuración** | ~1 s |
| `Brooh/actualizarBrooh.bat` | Construye el `.exe`, lo instala y crea accesos directos | 1–2 min |
| `Brooh/subirGitHub.bat` | Guarda todos los cambios (commit) y los sube a GitHub | segundos |

`actualizarBrooh.bat` construye en `%LOCALAPPDATA%\Brooh_construccion` e instala en `%LOCALAPPDATA%\Brooh`.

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

Al publicar una versión: renombrar **[Sin publicar]** en `CHANGELOG.md` a `[X.Y.Z] - AAAA-MM-DD`
y crear una sección **[Sin publicar]** vacía arriba.

## Problemas conocidos
| Problema | Solución |
|---|---|
| Windows bloquea `Brooh.exe` (Control Inteligente de Aplicaciones) | El `.exe` no está firmado. Usar `probar.bat` mientras tanto. |
| "Acceso denegado" al construir | OneDrive bloquea archivos; `actualizarBrooh.bat` ya construye fuera de OneDrive. |
