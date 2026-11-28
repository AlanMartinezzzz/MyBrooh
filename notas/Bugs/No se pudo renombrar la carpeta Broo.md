# Bug: no se pudo renombrar la carpeta `Broo` a `Brooh`
**Estado:** 🔴 Pendiente
**Fecha:** 2026-11-28

**Qué pasa:** al cambiar el nombre del personaje, todo se renombró menos la carpeta del código.

**Mensaje de error:** `Permission denied` (permiso denegado)

**Causa probable:** la carpeta estaba abierta en otro programa (VS Code, el Explorador,
una terminal o Brooh corriendo), o OneDrive la estaba sincronizando (muy probable: ver [[PyInstaller Acceso denegado en build (OneDrive)]]).
Windows no deja renombrar carpetas que algún programa está usando.

**Solución:** cerrar VS Code, terminales y Brooh, y renombrar desde el Explorador.
Después actualizar las rutas en [[01 - Estado actual]] y en `CLAUDE.md`.

**Lección aprendida:** en Windows, "permiso denegado" al mover o renombrar muchas veces
significa "algo tiene ese archivo abierto", no que te falten permisos.

Relacionado: [[2026-11-28]]
