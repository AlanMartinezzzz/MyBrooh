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
    echo  Pidele ayuda a Claude antes de subir.
    pause
    exit /b 1
)

echo === Cambios que se van a guardar ===
git status --short
echo.
set /p MENSAJE=Describe en pocas palabras lo que hiciste hoy: 
if "%MENSAJE%"=="" set MENSAJE=Avances del %date%

rem Primero trae lo que haya cambiado en GitHub (por ejemplo, si Claude arreglo algo alla) para no chocar
git pull --rebase --autostash
if errorlevel 1 (
    echo.
    echo  No pude traer los cambios de GitHub. Copia el mensaje de arriba y mandaselo a Claude.
    pause
    exit /b 1
)
git add -A
rem Los scripts de Mac (.command) se marcan como ejecutables para que abran con doble clic en el Mac
git update-index --chmod=+x Brooh/probar.command Brooh/actualizarBrooh.command Brooh/subirGitHub.command >nul 2>&1
git commit -m "%MENSAJE%"
git push
if errorlevel 1 (
    echo.
    echo  ALGO FALLO al subir. Copia el mensaje de arriba y mandaselo a Claude.
    pause
    exit /b 1
)
echo.
echo  Listo: GitHub ya tiene lo de hoy.
pause
