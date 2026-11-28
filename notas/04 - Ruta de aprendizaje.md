# Ruta de aprendizaje: construir Brooh y aprender de verdad
> Regla de oro: **cada función nueva de Brooh = un tema nuevo que aprendes.**
> Todo es gratis. Marca [x] cuando termines.

---

## Cómo trabajar conmigo (Claude) sin hacer "vibe coding"
Copia una de estas frases al inicio cuando quieras aprender en vez de recibir código:

- **Modo profesor:** "Explícame cómo funcionaría X, pero NO me des el código. Dame pistas y yo lo escribo."
- **Modo revisión:** "Escribí este código, revísalo y dime qué mejorar y por qué." (pegas solo la función, no todo main.py)
- **Modo error:** "Me sale este error: ___. ¿Qué significa? Dame una pista antes de la solución."
- **Modo explicar:** "Explícame línea por línea esta función de main.py: ___"

Esto ahorra tokens: tú escribes, yo solo guío y reviso.

---

## Fase 1 — Bases de Python (2–4 semanas)
Objetivo: entender TODO lo que ya hay en `main.py`.
- [ ] **CS50P de Harvard** (gratis): https://cs50.harvard.edu/python — semanas 0 a 6 mínimo
- [ ] Tutorial oficial de Python en español: https://docs.python.org/es/3/tutorial/
- [ ] Ejercicio: lee `main.py` y escribe en una nota qué hace cada función (`cargar_config`, `convertir_a_pdf`, `Trabajo`...)

Temas clave: variables, funciones, listas/diccionarios, archivos, `json`, `pathlib`, clases, excepciones (`try/except`).

## Fase 2 — Git y GitHub (1 semana, en paralelo)
- [ ] Libro Pro Git en español (gratis): https://git-scm.com/book/es/v2 — capítulos 1, 2 y 3
- [ ] Hábito: 1 commit por cada cambio pequeño, con mensaje claro ("Agrega botón de recordatorio")
- [ ] Aprender ramas: crear `git checkout -b nueva-funcion` antes de experimentar

## Fase 3 — Interfaces con PySide6 (2–3 semanas)
Objetivo: poder agregar pantallas y botones a la Isla tú solo.
- [ ] Documentación oficial Qt for Python: https://doc.qt.io/qtforpython-6/
- [ ] Tutoriales de la doc: "Your First QtWidgets Application", señales y slots
- [ ] Entender en `main.py`: `paintEvent`, `QTimer`, `QThread` + `Signal`, `QSystemTrayIcon`
- [ ] **Proyecto:** agregar una pantalla nueva a Brooh (ej. "Notas rápidas")

## Fase 4 — Guardar datos (1–2 semanas)
- [ ] JSON (ya lo usas en la config) → bien para cosas pequeñas
- [ ] SQLite con el módulo `sqlite3` (viene con Python): https://docs.python.org/es/3/library/sqlite3.html
- [ ] **Proyecto:** lista de tareas del día guardada en SQLite

## Fase 5 — Recordatorios y automatización (1–2 semanas)
- [ ] `datetime` y `QTimer` para revisar la hora
- [ ] Notificaciones con `QSystemTrayIcon.showMessage`
- [ ] **Proyecto:** Brooh te avisa "¡Hora de ___!"

## Fase 6 — Inteligencia artificial GRATIS y local (2–4 semanas)
Para que Brooh piense sin pagar APIs: **Ollama** corre modelos de IA en tu propia PC.
- [ ] Instalar Ollama: https://ollama.com
- [ ] Descargar un modelo pequeño: `ollama pull gemma3` (o `llama3.2`)
- [ ] Librería Python: `pip install ollama` — https://github.com/ollama/ollama-python
- [ ] Ojo: necesita una PC decente; con tarjeta gráfica va mucho más rápido
- [ ] Siempre llamar a la IA dentro de un `QThread` (como ya haces con `Trabajo`) para que Brooh no se congele
- [ ] **Proyecto:** pantalla de chat "Pregúntale a Brooh"
- [ ] Extra: CS50 AI (gratis) para entender cómo funciona la IA por dentro

## Fase 7 — Pensar en usuarios futuros
- [ ] Separar `main.py` en módulos (`interfaz.py`, `conversor.py`, `ia.py`, `datos.py`)
- [ ] `README.md` en GitHub: qué es Brooh, capturas, cómo instalarlo
- [ ] `requirements.txt` con las librerías
- [ ] Elegir licencia open source (MIT es la más simple): https://choosealicense.com/
- [ ] Firmar el .exe para que Windows no lo bloquee → [[Windows bloquea Brooh.exe (Control Inteligente de Aplicaciones)]]
- [ ] Publicar versiones en GitHub Releases con el `.exe` (no subir `dist/` al repo)

---

## Recursos extra gratis
- freeCodeCamp en YouTube (canal en español) — cursos largos de Python
- Stack Overflow en español — para errores
- Documentación oficial siempre primero; es la fuente más confiable

## Mi progreso
| Fecha | Qué aprendí | Qué construí |
|---|---|---|
|  |  |  |
