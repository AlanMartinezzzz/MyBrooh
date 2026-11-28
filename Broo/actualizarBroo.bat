@echo off
rem === Carpeta donde vive tu Broo instalado (usa una carpeta SOLO para Broo) ===
set DESTINO=%LOCALAPPDATA%\Broo

echo Cerrando Broo si esta abierto...
taskkill /IM Broo.exe /F >nul 2>&1

echo Construyendo la nueva version...
pyinstaller --noconfirm --clean --windowed --name Broo --icon broo.ico --add-data "frames;frames" main.py
if errorlevel 1 (
    echo.
    echo ERROR: no se pudo construir. Revisa el mensaje de arriba.
    pause
    exit /b 1
)

echo Copiando a %DESTINO% ...
robocopy "dist\Broo" "%DESTINO%" /MIR /NFL /NDL /NJH /NJS >nul

echo Abriendo Broo...
start "" "%DESTINO%\Broo.exe"

echo.
echo Listo: Broo actualizado en %DESTINO%
pause