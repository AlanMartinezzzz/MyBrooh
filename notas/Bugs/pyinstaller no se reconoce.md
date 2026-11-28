# Bug: "pyinstaller" no se reconoce como un comando
**Estado:** 🟢 Resuelto
**Fecha:** 2026-11-28

**Qué pasa:** al ejecutar `actualizarBrooh.bat`, la construcción falla de inmediato.

**Mensaje de error:**
```
"pyinstaller" no se reconoce como un comando interno o externo,
programa o archivo por lotes ejecutable.
```

**Causa:** Windows solo encuentra programas que están en las carpetas del **PATH**.
PyInstaller estaba instalado, pero su carpeta (`Scripts` de Python) no estaba en el PATH.
`construir.bat` sí funcionaba porque usaba `python -m PyInstaller`.

**Solución:** en `actualizarBrooh.bat`:
- Cambiar `pyinstaller ...` por `python -m PyInstaller ...`
- Agregar `python -m pip install --quiet pyinstaller PySide6` antes de construir
- Agregar `cd /d "%~dp0"` para trabajar siempre en la carpeta del .bat

**Lección aprendida:** si un comando "no se reconoce", casi siempre es el PATH.
`python -m <paquete>` funciona siempre que Python esté instalado.

Relacionado: [[2026-11-28]]
