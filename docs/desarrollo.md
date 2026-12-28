# Guía de desarrollo

## Requisitos
- Windows 10/11
- Python 3.12 o superior
- `pip install -r requirements.txt` (PySide6, pypdf, cryptography, pillow, pyinstaller, winrt, pycaw, psutil, pywin32,
  mammoth, openpyxl, python-pptx, certifi, faster-whisper, sherpa-onnx; en Mac además pyobjc Cocoa, Vision y Quartz)
- Internet para el clima (Open-Meteo) y para descargar PresentMon la primera vez que se activa el Modo juego
- Opcional: LibreOffice o Microsoft Word (la conversión de `.docx`, `.xlsx`, `.pptx` y `.txt` ya viene incluida)
- Opcional, para Brooh IA: [Ollama](https://ollama.com/download). Brooh descarga el modelo la primera vez; para
  probar a mano, `ollama run qwen3.5:4b`. El cerebro usa `urllib`, `ctypes` (DPAPI y los atajos) y `pypdf`.
- Para que Brooh IA escuche: `faster-whisper` (trae `ctranslate2`). Es el único paquete nuevo de la IA. En Python
  3.15 su dependencia `onnxruntime` aún no existe (solo sirve para un filtro que Brooh no usa); en ese caso:
  `pip install --only-binary=:all: av ctranslate2 tokenizers huggingface_hub tqdm numpy` y luego
  `pip install --no-deps faster-whisper` (los scripts de construcción lo hacen solos, siempre con `--only-binary=:all:` para no compilar `av`, que en
  Python 3.15 falla). Sin la librería, Brooh
  funciona igual pero sin oído. El modelo (~145 MB) no va en el programa: se descarga desde Ajustes de Brooh IA → Voz a
  `~/.brooh/voz/`.
- Para la voz natural: `sherpa-onnx` (~19 MB, Windows y Mac). Sin la librería, Brooh habla con la voz del sistema. El modelo
  Supertonic 3 (~123 MB) también se descarga desde Ajustes.
- Para ver el asistente de la primera vez otra vez, borra `activada` de `~/.brooh/ia/ajustes.json` (o el
  archivo entero; la clave cifrada se pierde).
- Para ver la bienvenida otra vez, borra `politicas` de `~/.brooh/config.json`. Si pones ahí una fecha vieja,
  verás la versión corta («Brooh se actualizó»).

## Scripts
| Script | Uso | Tiempo |
|---|---|---|
| `Brooh/probar.bat` | Ejecuta Brooh desde el código en **modo depuración** | ~1 s |
| `Brooh/actualizarBrooh.bat` | Construye el `.exe`, lo instala y crea accesos directos | 1–2 min |
| `Brooh/subirGitHub.bat` | Guarda todos los cambios (commit) y los sube a GitHub | segundos |
| `Brooh/probarTodo.bat` | Corre todas las pruebas y dice qué falló | unos minutos |

`actualizarBrooh.bat` construye en `%LOCALAPPDATA%\Brooh_construccion` e instala en `%LOCALAPPDATA%\Brooh`.
`requirements.txt` fija la versión exacta de cada librería, la que pasó las pruebas. Para subir una, cambia su número, corre las pruebas y construye; Dependabot avisa
cuando hay una nueva. Lo que esas librerías instalan por su cuenta no está fijado.

Los scripts de probar y de construir instalan lo que dice `requirements.txt`, la misma lista que usa GitHub: una librería
nueva se agrega solo ahí (si PyInstaller no la encuentra, también en `construir.yml` y `actualizarBrooh`).
Si `faster-whisper` se instaló bien, agrega `--collect-all faster_whisper --collect-all ctranslate2` a PyInstaller
(si no, avisa y construye sin oído). Lo mismo con `sherpa-onnx` y `--collect-all sherpa_onnx`: sin él, Brooh usa la voz del sistema. `actualizarBrooh.command` hace lo mismo en Mac y además agrega
`NSMicrophoneUsageDescription` al `Info.plist` (sin eso macOS no deja usar el micrófono) y vuelve a firmar la app.

## Mac
Brooh también corre en macOS. En la carpeta `Brooh/` están los equivalentes de los `.bat`:

| Windows | Mac | Qué hace |
|---|---|---|
| `probar.bat` | `probar.command` | Corre Brooh desde el código (modo depuración) |
| `actualizarBrooh.bat` | `actualizarBrooh.command` | Construye `Brooh.app` y la instala en `~/Applications` |
| `subirGitHub.bat` | `subirGitHub.command` | Guarda y sube todo a GitHub (`main`) |
| `probarTodo.bat` | `probarTodo.command` | Corre todas las pruebas |

**Primera vez en el Mac**
1. Instala Python 3 (python.org) y Git.
2. Clona el repositorio y abre `Brooh/probar.command` con doble clic. Si macOS no lo deja abrirlo, ejecuta en
   Terminal `chmod +x Brooh/*.command` (al subir desde Windows, `subirGitHub.bat` ya los marca como ejecutables).
3. Acepta los permisos que pide macOS:
   - **Automatización:** para leer Spotify o Música y las pestañas del navegador;
   - **Accesibilidad:** solo para cerrar pestañas de Firefox;
   - **Micrófono:** solo si le hablas a Brooh IA.

**Qué cambia en Mac**
- Música: Spotify y Música por AppleScript, cada una con su propio volumen.
- Escudo: Chrome, Edge, Brave, Vivaldi, Opera, Arc y Safari cierran la pestaña con AppleScript; Firefox con
  Cmd+W; las apps se ocultan.
- No disponibles por ahora: lectura de texto (OCR) en Captura, la GPU en Rendimiento, el Modo juego y
  Word/PowerPoint con Office (sí con LibreOffice).
- Brooh IA: la voz natural usa el mismo código que en Windows, pero falta probarla en una Mac. El atajo para
  hablar es Option + Shift + Espacio.
- El código usa `ES_MAC`, `FUENTE_UI`, `siempre_visible_en_mac()` y `arriba_de_la_pantalla()`. Los clics, los niveles y los permisos se explican en [arquitectura.md](arquitectura.md#v35-presentación-vistas-y-mac).

## Letras (`Brooh/fuentes/`)
- Los `.ttf` de los estilos viven en `Brooh/fuentes/` y sus licencias (SIL OFL 1.1) en `fuentes/licencias/`.
- En esa carpeta también viajan `creditos.txt` (se escribe a mano) y `librerias.txt`, con la licencia de cada librería. Al
  cambiar `requirements.txt`, corre `python juntar_licencias.py` en `Brooh/`; `prueba_basica.py` avisa si falta alguna.
  Para agregar una, copia el `.ttf` ahí y pon su familia en `letras` de la variante (`temas.py`).
- `actualizarBrooh.bat` empaqueta la carpeta con `--add-data "fuentes;fuentes"`.
  Si construyes a mano, no la olvides: sin ella Brooh usa la letra del sistema.

## Cambiar colores
- Los colores base están en `TEMAS` (`temas.py`). Si cambias uno, cambia el mismo nombre en `"oscuro"` y en
  `"claro"`.
- Lo propio de cada estilo está en `VARIANTES` (`temas.py`).
- Si cambias el cuerpo, la pantalla o el ícono de un estilo, cámbialo también en `diseño/estilos_diseño.py` y
  vuelve a generar las imágenes.

## Imágenes generadas
Algunas imágenes de `Brooh/Frames/` se generan con scripts de `Brooh/diseño/` (requieren `pip install pillow numpy`).
Los colores y detalles de cada estilo (musgo, aluminio, motas) están en `diseño/estilos_diseño.py`. Cada script crea
las imágenes de todos los estilos. El sufijo es `""`, `_original`, `_relieve`, `_analogico`, `_abismo` o `_ruinas`.

| Script | Genera |
|---|---|
| `diseño/generar_arriba.py` | `arriba/*.png` y `arriba/piezas.json`: las piezas con las que `arriba.py` arma a Brooh, sus islas y su placa. Con un nombre (`python generar_arriba.py ruinas`) hace solo esa apariencia. Usa los materiales de `generar_lado.py` |
| `diseño/generar_despierto.py` | `despierto_base{sufijo}.png`, `despierto_silueta.png` (la app ya no la usa) y `lado_despierto{sufijo}.png` (la pantalla parada de un costado) |
| `diseño/generar_lado.py` | `lado/*.png` y `lado/piezas.json`: las piezas con las que `piezas_lado.py` arma a Brooh en un costado. Sus nombres empiezan con la apariencia (`estandar_`, `ruinas_`...). Con un nombre (`python generar_lado.py ruinas`) hace solo esa. Usa `diseño/taller.py`, que calcula formas, metales, vidrios y sombras |
| `diseño/generar_icono.py` | `Frames/iconos/icono{sufijo}.png` (bandeja y ventanas), `Frames/iconos/brooh{sufijo}.ico` (accesos directos de Windows); con Original también `brooh.ico` (el `.exe`) y `diseño/logo_512.png` (Mac) |

Ejecútalos desde la carpeta `diseño/`:

```
cd diseño
python generar_arriba.py
```

Si cambias colores o medidas del diseño, edita el script y vuelve a ejecutarlo.

## Depurar
1. Abre `probar.bat`: la ventana negra muestra todo lo que pasa (Brooh se ve normal).
   Para ver las zonas clicables en rojo, quita el `rem` de `set BROOH_ZONAS=1` en `probar.bat`.
2. Para registrar algo tuyo: `registro.debug("Mi valor: %s", valor)` (sale solo en depuración)
   o `registro.info(...)` (siempre queda en `brooh.log`).
3. Si algo falla en el `.exe`, revisa `C:\Users\<tú>\.brooh\brooh.log`.

## Pruebas automáticas
**Todas de una vez:** doble clic en `probarTodo.bat` (en Mac, `probarTodo.command`) o `python prueba_todo.py`. Corre varias a la vez con prioridad baja, tarda unos minutos y termina con una
lista de lo que está bien y lo que falló. Una prueba nueva entra sola si se llama `prueba_algo.py`.

**Una prueba nunca toca tus datos.** `~/.brooh` se decide en cuanto se importa cualquier archivo de Brooh, así que la carpeta temporal va antes. Copia las primeras líneas de otra
prueba: incluyen un `assert` que la detiene si Brooh ya se había cargado con tus datos.

Por separado, dentro de `Brooh/`, sin abrir ventanas ni tocar tu `~/.brooh`:
- `python prueba_al_azar.py`: usa a Brooh sin orden durante un minuto: abre, toca, escribe, arrastra y cambia de apariencia. Dice qué falló, con qué toques, y dónde se trabó más de 0.4 s.
  Con el número que imprime repites el mismo recorrido (`python prueba_al_azar.py 1088`). Mientras corre no puede abrir programas ni páginas, usar internet, borrar archivos tuyos ni vaciar la
  papelera; en Windows lo impide el propio sistema.
- `python prueba_seguridad.py`: le lanza a Brooh entradas hechas para colarse y ninguna debe pasar: enlaces a programas o
  con `attach=`, comillas de Word en PowerShell, comillas en AppleScript, archivos comprimidos que escriben afuera, abrir
  programas o scripts, órdenes escondidas en documentos, ajustes editados a mano con tipos raros y la clave de Gemini.
- `python prueba_actualizar.py`: «Actualizar con un clic» con una llave de prueba y sin internet. Rechaza firmas de otra
  llave o de otra versión, `.zip` cambiados después de firmar, archivos que escriben afuera y `.zip` sin Brooh; en
  Windows y Mac cambia de verdad una carpeta falsa y comprueba que espera a que Brooh se cierre y limpia lo viejo.
- `python prueba_basica.py`: privacidad de la IA, búsquedas en internet (con páginas de mentira, sin conexión), órdenes y herramientas de «Mi PC», el permiso, los datos tapados para la nube, los botones de la bienvenida, la voz que habla mientras escribe, un solo
  Brooh, ajustes, Llavero (simulado), PDF, convertidor incluido, órdenes y distracciones.
- `python prueba_cuadros.py`: los cuadros de preguntas en cada apariencia: que todo quepa, no acepten vacío y Enter no borre.
- `python prueba_comandos.py`: los avisos de la PC (lenta, disco e inicio), los comandos rápidos, las fichas de la cápsula vacía y sus flechas, el botón de la barra, su tecla y su sección en Ajustes. Con una carpeta al final, guarda fotos.
- `python prueba_agenda.py`: la Agenda con calendarios de mentira: formatos de cada plataforma, enlaces peligrosos, avisos y su ventana.
- `python prueba_libreta.py`: la Libreta, en una carpeta temporal: guardar, adivinar, tinta, entregas y salir con cambios.
- `python prueba_herramientas.py`: los útiles de la Libreta (figuras, lazo, rehacer, zoom, listas) y ampliar su ventana.
- `python prueba_mini_y_repisa.py`: el mini Brooh, sus viajes, el saludo, la despedida y soltar archivos en Libreta o PDF.
- `python prueba_costado.py`: Brooh en el costado izquierdo y derecho: lugar, cuerpo de cada estilo, despedida, que
  ninguna isla se encime en las 81 combinaciones de vistas y varias alturas de pantalla, cada pantalla parada, enrollado, arrastrar y la luz de cada apariencia. Con una carpeta (`python prueba_costado.py C:/fotos`) guarda fotos.
- `python prueba_arriba.py`: Brooh arriba en las seis apariencias: que ocupe poco, que nada salga cortado, que la barra llegue a cada isla, que enrollado no tape las
  islas sueltas y que lo que platica se lea. Con una carpeta (`python prueba_arriba.py C:/fotos`) guarda fotos.
- `python prueba_hablando.py`: platicar con Brooh desde su lugar, con micrófono y voz de mentira: el permiso, la ×, cuándo abre el chat, y que nada
  se encime en las seis apariencias, los tres lugares y enrollado.
- `python prueba_en_vivo.py`: la plática en vivo con un Google de mentira en tu computadora (sin internet ni clave): qué se manda y qué no, interrumpir, los permisos, despedirse y qué
  pasa si falla.
- `python prueba_cerrar.py`: «cierra…» y «quita…»: qué entiende, qué cierra, cuándo pregunta y que no diga que cerró algo que sigue abierto. No toca tus programas.
- `python prueba_descargas.py`: descargar todo con un sí, con Ollama e internet de mentira: el orden, los cortes, seguir al abrir Brooh, un instalador con otra firma, y los videos de ayuda.
- `python prueba_celular.py`: Del celular sin salir de tu compu: que sin el código nada conteste, que no se puedan leer
  archivos, que no lleguen programas ni nombres con carpetas, los límites de tamaño, los envíos cortados, mandar a la papelera y que se apague.
- `python prueba_correo.py`: el correo con un Gmail de mentira en tu computadora (sin internet), y que Brooh solo mande
  órdenes de lectura.
- `python prueba_ventanas.py`: estirar ventanas, recordar su tamaño y dibujar personajes en los seis estilos, y que
  ningún texto del Manual se salga de su hoja. Con `mac`
  al final, Brooh cree que está en una Mac: encuentra errores de ese código, pero no reemplaza una Mac de verdad.
- `python prueba_mac.py`: lo que solo pasa en una Mac, también desde Windows: quién recibe los clics, los niveles de las ventanas, sin permiso de Documentos, el volumen, qué apps se pueden cerrar, la app de adelante y la pantalla completa.
  Lo que contesta macOS es de mentira. En una Mac, `python prueba_mac.py pantalla` abre seis ventanas reales, toma una foto de cada una, da clics de verdad si la Mac lo permite y le pregunta a macOS quién recibe cada clic. GitHub corre las dos.

Al subir cambios, `.github/workflows/probar.yml` las corre todas en una Windows y en una Mac de GitHub
(**Actions → Probar Brooh**). Espera la palomita verde antes de publicar una versión. Las pruebas que guardan claves llaman a
`llavero_de_mentira.poner(modulo)`: en Mac usan una carpeta de usuario de mentira, donde macOS no encuentra ningún Llavero.
Una prueba espera a que algo pase, nunca un tiempo fijo: la Mac de GitHub es más lenta.

## Flujo de trabajo
1. Antes de un cambio grande, guardar lo que funciona: `git add -A` y `git commit -m "..."`.
2. Programar y probar con `probar.bat`.
3. Documentar el cambio en `CHANGELOG.md`, sección **[Sin publicar]**,
   y en `docs/` si cambia el uso o la arquitectura.
4. Commit con un mensaje que diga **qué** cambió: `git commit -m "Agrega carpeta de salida a Word a PDF"`
5. Subir: `git push` (todo se trabaja en `main`).

## Agregar una herramienta
1. En `INVENTARIO` (`ajustes.py`), poner `"listo": True` a la herramienta; su botón ya está en `BARRA`
   (`utilidades.py`, zona = su `id`).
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
GitHub construye Brooh en sus propias computadoras (Windows y Mac) con `.github/workflows/construir.yml`.
Esa es la única receta: si la cambias, hazlo ahí. Así no hace falta tener un Mac para crear la versión de Mac.
1. Actualiza `CHANGELOG.md` (ver «Versiones») y `VERSION` en `ajustes.py`.
2. Doble clic en **`Brooh/publicarVersion.bat`**: sube todo y abre GitHub con la versión ya escrita (para otra versión, cambia `v1.0.0-beta.4` y el título dentro del `.bat`).
   A mano sería: **Releases → Draft a new release → Choose a tag** (`v1.0.0-beta.1`) → título.
3. **Publish release**. En la pestaña **Actions** verás «Construir Brooh» trabajando (~10–15 min).
4. Al terminar, la versión tiene `Brooh-Windows.zip` y `Brooh-Mac.zip` para descargar.
5. **Firma.** La ventana de `publicarVersion.bat` sigue abierta: espera esos `.zip`, los firma con la llave del autor
   (`Brooh/firmar.py`) y sube `Brooh-Windows.zip.sig` y `Brooh-Mac.zip.sig`. Sin esa firma, «Actualizar con un clic» no
   instala la versión y Brooh ofrece **Descargar**. Si vuelves a construir los `.zip` de una versión ya firmada, corre
   otra vez `python Brooh/firmar.py firmar vX.Y.Z`.

**Corregir una versión ya publicada, con el mismo nombre:** el mismo `publicarVersion.bat` lo nota, pregunta y corre `python Brooh/firmar.py reemplazar`: mueve la etiqueta a lo
último de `main`, construye y firma los `.zip` nuevos. No borres la versión en GitHub: si su etiqueta se queda, se construiría el código anterior. Quien ya la tenía no recibe aviso,
porque Brooh compara el número; si mucha gente la descargó, conviene una versión nueva.

### La llave de firma
- Se crea una sola vez con `python Brooh/firmar.py crear`. La llave secreta queda en `~/.brooh-firma/llave.dat`,
  cifrada con DPAPI (solo tu usuario de Windows la abre), y una copia en el Escritorio para guardar en una USB.
- La llave pública va en `LLAVE_PUBLICA` de `Brooh/actualizaciones.py`. **No la cambies:** los Brooh instalados
  solo confían en esa.
- En una computadora nueva: `python Brooh/firmar.py crear <copia.pem>` recupera la llave desde la USB.

Para probar la construcción sin publicar: **Actions → Construir Brooh → Run workflow**. Los archivos quedan
como «Artifacts» al final de esa ejecución.

## Videos de ayuda (`web/videos/`)
Los mismos archivos sirven para la página y para Brooh: los `.bat`, los `.command` y `construir.yml` los empaquetan con `--add-data`. Para agregar uno, ponlo ahí y añádelo a `VIDEOS` en
`ayuda.py`. Si cambia una pantalla que sale en un video, hay que grabarlo otra vez.

## Página web (`web/`)
La página de descarga es HTML, CSS y JavaScript sin dependencias: `web/index.html`, `web/estilos.css`,
`web/descarga.js`, `web/capas.js`, `web/apariencias.js` y `web/vitrina.js`. Las imágenes están en `web/img/`:
el logo (copia de `Brooh/diseño/logo_512.png`) y, en `web/img/app/`, capturas reales de Brooh en `.webp`
(Brooh despierto, dormido y en la orilla en cada estilo, su maleta, Ajustes, Apariencia, Brooh IA, Agenda, Repasar, Del celular
y la ventana PDF). Las mismas capturas,
para el README, están en `docs/img/`. Si cambia cómo se ve Brooh, hay que volver a sacarlas.
- **Íconos:** son de línea y están dibujados una sola vez como `<symbol>` al principio de `index.html`; se usan con
  `<svg><use href="#i-doc"/></svg>`. La página no usa emojis.
- **Publicarla:** `.github/workflows/pagina.yml` la sube a GitHub Pages cada vez que cambia algo en `web/`, cuando
  «Construir Brooh» termina. No se lanza con `release`: GitHub no permite publicar la página desde una etiqueta.
  Requiere una vez: **Settings → Pages → Source: GitHub Actions**.
  Al publicarla agrega la versión a los enlaces de los `.css` y `.js` (`estilos.css?v=41361de`), para que el navegador no
  junte la página nueva con archivos guardados de la anterior.
- **Versión más nueva:** `descarga.js` consulta la lista de versiones de GitHub (incluye las *pre-release*) y, para
  cada sistema, usa la versión más nueva que ya tenga su `.zip`. Si GitHub no responde, usa `versiones.json`
  (lo guarda la acción) y, si no, la versión escrita en `RESPALDO` dentro de `descarga.js`.
- **Aviso de versión:** `PAGINA`, en `descarga.js`, es la versión que describe la página. Mientras la descarga sea anterior,
  se muestra `#aviso-anterior`. Al sacar otra versión, cambia `PAGINA`, el texto de ese aviso y la tarjeta «También es nuevo».
  Cuando ya esté publicada, pasa a ella `RESPALDO` y los textos fijos de `index.html` (versión, enlaces y tamaños).
- **El inicio (`capas.js`):** `#inicio` mide `340svh` y dentro tiene `.historia-escena`, fija (`sticky`) a la
  altura de la pantalla. `meta()` calcula qué tanto has bajado (0 a 1); lo que se ve camina hacia esa meta con un
  tope de velocidad, así nunca brinca. `pintar(p)` gira la `.pila` y separa cada `.capa` con `translateZ`
  (tablas `A` y `B`); los nombres de las capas se giran al revés para quedar de frente. Los capítulos (`CAPITULOS`)
  cambian en 0.28 y 0.70. Con `prefers-reduced-motion` salta directo a cada capítulo. Brooh llega con la clase
  `dormido`, parpadea con `parpadeo`, sonríe con `feliz` al tocarlo y en el capítulo 3 sus `.boton-h` se encienden
  uno por uno.
- **Sus botones:** `.fila-h`, en `index.html`, copia a mano los de la app y su orden (`INVENTARIO`, en `Brooh/ajustes.py`, más
  el de ver todo, Ajustes y Apagar). Si allá cambia una herramienta, hay que cambiarla aquí.
- **Las capturas (`vitrina.js`):** pestañas accesibles (`role="tab"`) que cambian cada 7 s; el tiempo se pausa con el
  mouse y se detiene al tocar una. También mueve la luz de las tarjetas de «Qué hace», la charla de Brooh IA y el
  reloj del modo enfoque.
- **El tamaño de la descarga:** `descarga.js` lo toma del `.zip` en GitHub y lo pone en `#peso-brooh`,
  `[data-tamano-principal]` y `[data-tamano="windows|mac"]`. Los tamaños opcionales (voz, oído, cerebros, Ollama)
  están escritos en `index.html`: si cambian en `Brooh/brooh_ia.py`, hay que cambiarlos ahí.
- **Los estilos (`apariencias.js`):** muestra `img/app/despierto_<estilo>.webp`, `dormido_<estilo>.webp` y `lado_<estilo>.webp`; los colores de cada estilo están en `estilos.css` como variables
  (`[data-estilo="ruinas"] { --c-a: ... }`), copiados de `Brooh/temas.py`. Si se cambia un color allá, hay que
  cambiarlo aquí también. El estilo nuevo se pone encima del anterior y, al terminar su animación, se quita el viejo.
- **Probarla en tu PC:** en la carpeta `web`, `python -m http.server 8765` y abre `http://localhost:8765`.

## Problemas conocidos
| Problema | Solución |
|---|---|
| Windows bloquea `Brooh.exe` (Control Inteligente de Aplicaciones) | El `.exe` no está firmado. Usar `probar.bat` mientras tanto. |
| "Acceso denegado" al construir | OneDrive bloquea archivos; `actualizarBrooh.bat` ya construye fuera de OneDrive. |
