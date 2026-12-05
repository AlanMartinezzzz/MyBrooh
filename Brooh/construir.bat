@echo off
cd /d "%~dp0"
echo === Construyendo Brooh ===
echo Carpeta de trabajo: %cd%
echo.

python -m pip install --upgrade pyinstaller PySide6
if errorlevel 1 goto :error

python -m PyInstaller --noconfirm --clean --windowed --name Brooh --icon brooh.ico --add-data "frames;frames" --add-data "fuentes;fuentes" main.py
if errorlevel 1 goto :error

echo.
echo ==============================================
echo  LISTO. Tu app esta en:
echo  %cd%\dist\Brooh\Brooh.exe
echo ==============================================
pause
exit /b 0

:error
echo.
echo ==============================================
echo  ALGO FALLO. Copia el mensaje de arriba y
echo  mandaselo a Claude para resolverlo.
echo ==============================================
pause
exit /b 1