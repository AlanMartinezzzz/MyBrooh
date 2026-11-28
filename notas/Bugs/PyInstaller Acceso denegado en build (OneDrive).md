# Bug: PyInstaller "Acceso denegado" al borrar la carpeta build
**Estado:** 🟡 Corregido, falta probar
**Fecha:** 2026-11-28

**Mensaje de error:**
```
PermissionError: [WinError 5] Acceso denegado:
'...\MyProject\Broo\build\Brooh\localpycs'
```

**Causa:** el proyecto está en el Escritorio, que **OneDrive sincroniza**. Mientras OneDrive
sube archivos, los bloquea. PyInstaller borra y recrea `build/` y `dist/` (cientos de archivos)
en cada construcción → choca con OneDrive.
Probablemente es la misma causa de [[No se pudo renombrar la carpeta Broo]].

**Solución:** en `actualizarBrooh.bat`, PyInstaller trabaja en `%LOCALAPPDATA%\Brooh_construccion`
(fuera de OneDrive) con `--workpath`, `--distpath` y `--specpath`.
El ícono y las imágenes se pasan con ruta completa (`%~dp0`) porque las rutas relativas
se calculan desde la carpeta del `.spec`.

**Limpieza opcional:** borrar a mano `Broo\build` y `Broo\dist` (ya no se usan).

**Lección aprendida:** las carpetas sincronizadas (OneDrive, Google Drive, Dropbox) no son
buen lugar para archivos temporales que cambian mucho. El código sí; lo que se construye, no.

Relacionado: [[2026-11-28]]
