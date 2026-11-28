# Instrucciones para Claude — Proyecto Brooh

## Bitácora en Obsidian (OBLIGATORIO)
La bóveda de Obsidian está en `notas/`. Mientras trabajamos:
- **Cada bug** que ocurra → crear nota en `notas/Bugs/` usando `_Plantilla bug.md`
  (qué pasa, cómo reproducirlo, mensaje de error, solución, lección aprendida).
  Si queda pendiente, marcar `Estado: 🔴 Pendiente`; al resolverlo, `🟢 Resuelto`.
- **Cada idea** que diga Alan → nota en `notas/Ideas/` usando `_Plantilla idea.md`
  y agregarla a `notas/02 - Roadmap.md`.
- **Decisiones** importantes → fila en `notas/03 - Decisiones.md`.
- **Al final de cada sesión** → nota en `notas/Diario/AAAA-MM-DD.md` con lo que se hizo,
  y actualizar `notas/01 - Estado actual.md`.
- Enlazar notas entre sí con [[enlaces]].

## Forma de enseñar
Alan quiere APRENDER, no solo recibir código. Explicar el porqué de cada cambio en
lenguaje simple y dejar un pequeño ejercicio cuando tenga sentido. Responder en español.

## Proyecto
- Código: `Broo/main.py` (PySide6). Construir/instalar con `Broo/actualizarBrooh.bat`.
- Herramientas del inventario: lista `INVENTARIO` en `main.py`.
