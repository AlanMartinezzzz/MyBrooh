# Idea: que Brooh avise cuando hay una versión nueva
**Estado:** 🟡 Planeada
**Fecha:** 2026-11-28
**Qué hace:** los usuarios que ya tienen `Brooh.exe` ven en la isla "¡Nueva versión disponible!"
y pueden actualizar sin entrar a GitHub.
**Por qué la quiero:** que los usuarios futuros siempre tengan la última versión.

**Cómo se haría (pasos):**
1. Agregar `VERSION = "1.0.0"` en `main.py`.
2. Publicar cada versión en **GitHub Releases** con un `.zip` o instalador.
3. Al abrir, Brooh pregunta a la API de GitHub cuál es la última versión
   (`https://api.github.com/repos/AlanMartinezzzz/MyBroo/releases/latest`), dentro de un `QThread`.
4. Si es mayor que `VERSION` → aviso en la isla con botón "Descargar".
5. (Después) instalador con **Inno Setup** (gratis) que reemplace la versión vieja.

**Qué aprendería:** versiones semánticas, peticiones HTTP, JSON de una API, hilos, instaladores.
**Dificultad (1-5):** 3

Relacionado: [[02 - Roadmap]] · [[04 - Ruta de aprendizaje]]
