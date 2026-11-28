# Idea: inventario tipo rueda de videojuego
**Estado:** 🟢 Hecho (2026-11-28)
**Qué hace:** el inventario se abre como un semicírculo; las casillas salen del centro
una por una con rebote, brillan al pasar el mouse y las bloqueadas ("?") se sacuden al hacer clic.
**Por qué la quiero:** que abrir el inventario se sienta satisfactorio, como en un juego.
**Cómo se hizo:**
- Lista `INVENTARIO` en `main.py` → cada herramienta es un diccionario.
- `pos_casilla()` calcula la posición con seno y coseno (trigonometría).
- `suave()` y `rebote()` son funciones de *easing* (animaciones de videojuegos).
- `self.inv_ms` cuenta los milisegundos desde que se abrió, para escalonar las casillas.
**Para agregar una herramienta:** añadirla a `INVENTARIO` (y un ángulo en `RUEDA_ANGULOS`).

Relacionado: [[2026-11-28]] · [[02 - Roadmap]]
