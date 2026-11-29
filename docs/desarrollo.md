# Guía de desarrollo

## Requisitos
- Windows 10/11
- Python 3.12 o superior
- `pip install PySide6 pyinstaller`
- LibreOffice o Microsoft Word (para probar la conversión)

## Scripts
| Script | Uso | Tiempo |
|---|---|---|
| `Broo/probar.bat` | Ejecuta Brooh desde el código (`python main.py`) | ~1 s |
| `Broo/actualizarBrooh.bat` | Construye el `.exe`, lo instala y crea accesos directos | 1–2 min |
| `Broo/subirGitHub.bat` | Guarda todos los cambios (commit) y los sube a GitHub | segundos |

`actualizarBrooh.bat` construye en `%LOCALAPPDATA%\Brooh_construccion` e instala en `%LOCALAPPDATA%\Brooh`.

## Imágenes generadas
Algunas imágenes de `Broo/Frames/` se generan con scripts de `Broo/diseño/` (requieren `pip install pillow numpy`):
| Script | Genera |
|---|---|
| `diseño/generar_dormido.py` | `dormido_base.png`, `dormido_ojos.png` |
| `diseño/generar_despierto.py` | `despierto_base.png`, `despierto_silueta.png` (la pantalla) |
Si cambias colores o medidas del diseño, edita el script y vuelve a ejecutarlo.

## Flujo de trabajo
1. Antes de un cambio grande, guardar lo que funciona: `git add -A` y `git commit -m "..."`.
2. Programar y probar con `probar.bat`.
3. Documentar el cambio en `CHANGELOG.md`, sección **[Sin publicar]**,
   y en `docs/` si cambia el uso o la arquitectura.
4. Commit con un mensaje que diga **qué** cambió: `git commit -m "Agrega carpeta de salida a Word a PDF"`
5. Subir: `git push` (todo se trabaja en `main`).

## Agregar una herramienta
1. En `INVENTARIO`, poner `"listo": True` a la herramienta, y agregar su botón en `BARRA` (zona = su `id`).
2. Crear su pantalla: una función `pantalla_<id>(p)` y llamarla en `pintar_pantalla()`.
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
