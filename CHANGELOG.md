# Registro de cambios

Todos los cambios importantes de Brooh se documentan en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el proyecto usa [Versionado Semántico](https://semver.org/lang/es/).

## [Sin publicar]

### Agregado
- Nuevo Brooh **despierto**: al despertar, su trapecio crece hasta convertirse en una **pantalla de vidrio oscura**.
  - En reposo, los ojos de Brooh (parpadean y siguen al mouse).
  - **Barra de botones** abajo: 📄 Word a PDF, 🔔 Recordatorios, ✓ Tareas, 💬 Pregúntale a Brooh,
    ⚙ Opciones y ⏻ Salir. Las herramientas que aún no existen muestran "Próximamente" y se sacuden.
  - Al elegir algo, los ojos se hacen chiquitos en la esquina y la pantalla muestra esa opción; ✕ regresa.
  - **Opciones**: interruptores (abrir al pasar el mouse, iniciar con Windows, moverlo libremente)
    y **Vista** (Tema, Centrar, Ocultar).
  - Botón presionado: hundido con aro de luz azul.
- Script `Broo/diseño/generar_despierto.py` (genera la pantalla: `despierto_base.png` y `despierto_silueta.png`).
- Nuevo Brooh **dormido**: descansa en un trapecio invertido neumórfico pegado al borde superior de la pantalla,
  en relieve, con los ojos cerrados que brillan y "respiran", y sus "z".
- Script `Broo/diseño/generar_dormido.py` que genera las imágenes del estado dormido (`dormido_base.png`,
  `dormido_ojos.png`) con sus sombras ya calculadas.
- Inventario en forma de rueda: un semicírculo se despliega y las herramientas salen una por una
  con animación de rebote. Las casillas brillan al pasar el mouse y muestran su nombre en el centro.
- Casillas "Próximamente" (Recordatorios, Tareas del día, Pregúntale a Brooh, Unir PDFs) que se
  sacuden al hacer clic.
- Lista `INVENTARIO` en `main.py` para agregar herramientas nuevas con una sola línea.
- Límite de tiempo de 120 s por documento al convertir a PDF.
- Registro de errores en `~/.brooh/errores.log`.
- `probar.bat` para ejecutar Brooh desde el código sin construir el `.exe`.
- `actualizarBrooh.bat` crea accesos directos en el Escritorio y en el menú Inicio.
- README, documentación en `docs/` y este registro de cambios.

### Cambiado
- Brooh dormido despierta solo cuando el mouse toca exactamente el trapecio (antes, un área rectangular más grande).
- La isla dormida mide 100 × 46 y queda pegada al borde superior (`MARGEN_SUPERIOR = 0`).
- El personaje cambia de nombre: **Broo → Brooh**. La configuración y el inicio automático
  anteriores se migran solos.
- La conversión con Microsoft Word ahora usa PowerShell, abre el documento en solo lectura
  y sin avisos.
- LibreOffice usa un perfil temporal propio para no chocar con una ventana de LibreOffice abierta.
- `actualizarBrooh.bat` construye en `%LOCALAPPDATA%\Brooh_construccion`, fuera de OneDrive.
- `actualizarBrooh.bat` usa `python -m PyInstaller` e instala las dependencias si faltan.

### Quitado
- La isla rectangular y el inventario en forma de rueda (reemplazados por la pantalla).
- Dependencia de `docx2pdf`.

### Corregido
- Word a PDF fallaba en el `.exe` con `'NoneType' object has no attribute 'write'`.
- Word a PDF se quedaba congelado en "Convirtiendo..." al reintentar.
- `actualizarBrooh.bat` fallaba con "pyinstaller no se reconoce como un comando".
- La construcción fallaba con "Acceso denegado" por la sincronización de OneDrive.

## [0.1.0] - 2026-11-28

Primera versión (con el nombre Broo).

### Agregado
- Isla flotante sin bordes en la parte superior de la pantalla, con animación tipo resorte.
- Mando animado que duerme, despierta y parpadea.
- Inventario con la herramienta Word a PDF (arrastrar o elegir archivos `.doc` / `.docx`).
- Configuración: abrir al pasar el mouse, mover libremente, iniciar con Windows,
  ocultar, centrar y salir.
- Ícono en la bandeja del sistema.

[Sin publicar]: https://github.com/AlanMartinezzzz/MyBrooh/compare/605378c...HEAD
[0.1.0]: https://github.com/AlanMartinezzzz/MyBrooh/commit/605378c
