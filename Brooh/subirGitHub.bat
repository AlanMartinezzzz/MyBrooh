@echo off
rem === SUBIR A GITHUB: guarda todo lo de hoy y lo sube ===
rem Úsalo al terminar cada sesión.
cd /d "%~dp0.."
rem Si OneDrive tiene agarrados archivos de Git, que no pregunte "Should I try again?" (contesta que no solo)
set GIT_ASK_YESNO=false

for /f %%b in ('git branch --show-current') do set RAMA=%%b
if not "%RAMA%"=="main" (
    echo.
    echo  OJO: estas en la rama "%RAMA%", no en "main".
    echo  Pide ayuda antes de subir.
    pause
    exit /b 1
)

echo === Cambios que se van a guardar ===
git status --short
echo.
set /p MENSAJE=Describe en pocas palabras lo que hiciste hoy: 
rem Las comillas del mensaje se quitan: cortarian los comandos de abajo
if defined MENSAJE set "MENSAJE=%MENSAJE:"=%"
if not defined MENSAJE set "MENSAJE=Avances del %date%"

rem Primero trae lo que haya cambiado en GitHub (por ejemplo, si algo se arreglo alla) para no chocar
git pull --rebase --autostash
if errorlevel 1 (
    echo.
    echo  No pude traer los cambios de GitHub. Copia el mensaje de arriba para pedir ayuda.
    pause
    exit /b 1
)
git add -A
if errorlevel 1 goto :no_guardo
rem Los scripts de Mac (.command) se marcan como ejecutables para que abran con doble clic en el Mac
git update-index --chmod=+x Brooh/probar.command Brooh/actualizarBrooh.command Brooh/subirGitHub.command Brooh/probarTodo.command >nul 2>&1
rem Si no hay nada nuevo no hace falta guardar, pero si subir (quiza quedo algo de la vez pasada)
git diff --cached --quiet || git commit -m "%MENSAJE%"
if errorlevel 1 goto :no_guardo
git push
if errorlevel 1 (
    echo.
    echo  ALGO FALLO al subir. Copia el mensaje de arriba para pedir ayuda.
    pause
    exit /b 1
)
echo.
echo  Listo: GitHub ya tiene lo de hoy.
pause
exit /b 0

:no_guardo
echo.
echo  NO SE GUARDO NI SE SUBIO NADA. Copia el mensaje de arriba para pedir ayuda.
pause
exit /b 1
