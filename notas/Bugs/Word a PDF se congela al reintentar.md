# Bug: Word a PDF se congela en "Convirtiendo..." al reintentar
**Estado:** 🟡 Corregido, falta probar en mi PC
**Fecha:** 2026-11-28

**Qué pasa:** al convertir un Word, primero salió error con botón "Reintentar".
Al reintentar, se quedó en "Convirtiendo..." para siempre.

**Cómo reproducirlo:** convertir un .docx sin LibreOffice instalado (usa Microsoft Word),
que falle una vez, y darle "Reintentar".

**Error original (confirmado con captura):**
```
'NoneType' object has no attribute 'write'
```
Pasa en el **.exe**: PyInstaller con `--windowed` no tiene consola, así que `sys.stdout` y
`sys.stderr` valen `None`. `docx2pdf` intenta escribir su barra de progreso ahí → error.
Por eso con `python main.py` podía funcionar y con el .exe no.

**Por qué después se congelaba:**
- Sin LibreOffice, Brooh usaba `docx2pdf`, que abre **Word invisible**.
- Al fallar la primera vez, Word se quedó abierto escondido con el documento bloqueado.
- Al reintentar, Word quiso mostrar un aviso ("el archivo está en uso"), pero como era
  invisible nadie lo podía contestar → Brooh esperaba para siempre.
- `docx2pdf` **no tenía límite de tiempo**.

**Solución (en `main.py`):**
- Quitar `docx2pdf`. Ahora Word se maneja con un script de PowerShell (`SCRIPT_WORD`) que
  abre el documento en **solo lectura** y con los avisos desactivados (`DisplayAlerts = 0`).
- Nueva función `correr()`: todo programa externo tiene **límite de tiempo** (`TIEMPO_MAX = 120` s).
  Si se pasa, muestra un error en vez de congelarse.
- LibreOffice usa un perfil temporal propio para no chocar con uno que esté abierto.
- Nueva función `registrar_error()`: guarda el error completo en `~/.brooh/errores.log`.

**Si vuelve a pasar:** abrir `C:\Users\Alan\.brooh\errores.log` y mandárselo a Claude.
Si Word quedó trabado: Administrador de tareas → cerrar "Microsoft Word".

**Lección aprendida:**
1. Todo lo que dependa de otro programa necesita un **límite de tiempo** (timeout).
2. Un programa invisible no puede pedir ayuda: hay que desactivar sus avisos.
3. Un .exe sin consola no tiene dónde escribir: cuidado con librerías que imprimen cosas.
4. Guardar los errores en un archivo (*log*) ahorra mucho tiempo al investigar.

Relacionado: [[2026-11-28]]
