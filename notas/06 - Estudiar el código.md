# 🔍 Estudiar el código de Brooh
> `main.py` tiene ~1000 líneas. No se lee de corrido: se estudia **por lecciones**, de lo fácil a lo difícil.
> Una lección por sesión (30–45 min). Los números de línea pueden moverse un poco si cambias el código.

## El método (5 pasos por lección)
1. **Leer** el bloque sin ayuda. Marcar lo que no entiendes.
2. **Predecir:** "Si cambio X, creo que pasará Y." Escríbelo.
3. **Experimentar** con `probar.bat`: cambia algo, o **rómpelo a propósito**, y mira qué pasa.
4. **Preguntarme** solo lo que no entendiste: *"Modo profesor: no entiendo la línea N de main.py, ___"*
5. **Explicarlo con tus palabras** en una nota `Código/Lección N`. Si puedes explicarlo, lo entendiste.

> 💡 Ahorra tokens: pégame solo la función o las líneas de la lección, no todo `main.py`.
> 🔒 Antes de experimentar: `git add -A` y `git commit`. Si rompes algo, `git checkout main.py` lo regresa.

---

## Lección 1: Ajustes y constantes (líneas ~1–60)
- [ ] Hecha
**Conceptos:** `import`, constantes en MAYÚSCULAS, tuplas `(ancho, alto)`, `Path`, colores `QColor`.
**Experimento:** cambia `COLAPSADO`, `EXPANDIDO` y `GRIS`. ¿Qué cambió?
**Preguntas:** ¿Por qué `CARPETA` usa `sys._MEIPASS`? ¿Para qué es `try: import winreg`?

## Lección 2: Funciones pequeñas de matemáticas (~79–106)
- [ ] Hecha
**Conceptos:** `def`, parámetros con valor por defecto, `return`, `math.sin` y `math.cos`.
**Experimento:** en una consola de Python, prueba `lerp(0, 100, 0.5)` y `rebote(0.7)`. Cambia `c1` en `rebote`.
**Preguntas:** ¿Qué hace `lerp`? ¿Por qué `rebote(0.7)` da más de 1?
**Extra:** busca en internet "easings.net" para ver estas curvas dibujadas.

## Lección 3: Guardar la configuración (~108–127)
- [ ] Hecha
**Conceptos:** diccionarios, `json`, leer y escribir archivos, `try/except`.
**Experimento:** abre `C:\Users\Alan\.brooh\config.json` con el Bloc de notas, cámbialo y abre Brooh.
Luego escribe basura en el archivo. ¿Brooh explota? ¿Por qué no?
**Preguntas:** el reto de `cargar_config()` que quedó pendiente.

## Lección 4: Iniciar con Windows (~129–180)
- [ ] Hecha
**Conceptos:** registro de Windows (`winreg`), `with`, `sys.frozen`, migrar nombres viejos.
**Experimento:** Win+R → `regedit` → `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`.
Activa y desactiva "Iniciar con Windows" y mira cómo aparece y desaparece "Brooh". **Solo mira, no edites.**

## Lección 5: Word → PDF y los hilos (~182–290)
- [ ] Hecha
**Conceptos:** `subprocess`, timeout, variables de entorno, *logs*, `QThread`, `Signal`.
**Experimento:** baja `TIEMPO_MAX` a `1` y convierte un archivo. ¿Qué mensaje sale? ¿Qué quedó en `errores.log`?
**Preguntas:** ¿Por qué la conversión va en un `QThread` y no directo? (pista: ¿qué pasaría con la animación?)
Relacionado: [[Word a PDF se congela al reintentar]]

## Lección 6: Nace la isla: `__init__` y la bandeja (~293–400)
- [ ] Hecha
**Conceptos:** clases, `self`, herencia (`Isla(QWidget)`), banderas de ventana, `QTimer`, bandeja del sistema.
**Experimento:** quita `Qt.WindowStaysOnTopHint`. Quita `WA_TranslucentBackground`. ¿Qué pasa en cada caso?
**Preguntas:** ¿Cada cuánto se ejecuta `tick`? (busca `self.reloj.start`)

## Lección 7: El corazón: `tick()` y `paintEvent()` (~435–560)
- [ ] Hecha
**Conceptos:** *game loop* (bucle de juego), animación con resorte (`p`, `pv`), dibujar con `QPainter`, máscaras.
**Experimento:** cambia `0.32` y `0.68` en el resorte de `tick`. ¿Se siente más rápido o más elástico?
**Preguntas:** ¿Qué representa `self.p`? ¿Por qué no se cambia el tamaño de la ventana real?
⭐ Esta es la lección más importante: así funcionan los videojuegos.

## Lección 8: Las pantallas y el inventario (~560–785)
- [ ] Hecha
**Conceptos:** coordenadas, `QRectF`, `save()` y `restore()`, degradados, trigonometría para la rueda.
**Experimento:** agrega una herramienta nueva a `INVENTARIO` con su ángulo en `RUEDA_ANGULOS`.
Cambia `RUEDA_RADIO`. Cambia el `70` de `i * 70` en `pintar_inicio` (el retraso entre casillas).
Relacionado: [[Inventario tipo rueda]]

## Lección 9: Clics, mouse y arrastrar archivos (~786–960)
- [ ] Hecha
**Conceptos:** eventos (`mousePressEvent`...), zonas clicables, el patrón `accion(nombre)`, *drag & drop*.
**Experimento:** agrega un `print(nombre)` al inicio de `accion()` y mira la ventana negra de `probar.bat` mientras das clics.
**Preguntas:** ¿Cómo sabe Brooh qué botón tocaste?

## Lección 10: La cola de archivos y el final (~960–1005)
- [ ] Hecha
**Conceptos:** estados (`reposo`, `convirtiendo`, `listo`, `error`), conectar señales, `QApplication`, `app.exec()`.
**Preguntas:** dibuja en papel cómo pasa `self.estado` de un valor a otro. Eso se llama **máquina de estados**.

---

## 🏁 Prueba final
Cuando termines las 10 lecciones: **construye tú solo** la herramienta "Recordatorios"
(de [[02 - Roadmap]]) con mi ayuda solo en Modo profesor. Si puedes, ya no estás haciendo *vibe coding*.
