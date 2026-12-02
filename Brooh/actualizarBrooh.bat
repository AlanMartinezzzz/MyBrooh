@echo off
rem Trabajar siempre en la carpeta de este .bat (aunque lo abras desde otro lado)
cd /d "%~dp0"
rem === Carpeta donde vive tu Brooh instalado (usa una carpeta SOLO para Brooh) ===
set DESTINO=%LOCALAPPDATA%\Brooh
rem Carpeta de trabajo de PyInstaller FUERA de OneDrive (OneDrive bloquea archivos al sincronizar)
set OBRA=%LOCALAPPDATA%\Brooh_construccion

echo Cerrando Brooh si esta abierto...
taskkill /IM Brooh.exe /F >nul 2>&1
taskkill /IM Broo.exe /F >nul 2>&1

echo Revisando que PyInstaller este instalado...
python -m pip install --quiet pyinstaller PySide6 pypdf cryptography pillow
python -m pip install --quiet winrt-runtime winrt-Windows.Media.Control winrt-Windows.Storage.Streams winrt-Windows.Foundation pycaw comtypes psutil pywin32 winrt-Windows.Media.Ocr winrt-Windows.Graphics.Imaging winrt-Windows.Storage winrt-Windows.Foundation.Collections

echo Construyendo la nueva version...
rem "python -m PyInstaller" funciona aunque "pyinstaller" no este en el PATH
python -m PyInstaller --noconfirm --clean --windowed --workpath "%OBRA%\build" --distpath "%OBRA%\dist" --specpath "%OBRA%" --name Brooh --collect-submodules winrt --collect-submodules comtypes --hidden-import win32pdh --hidden-import psutil --icon "%~dp0brooh.ico" --add-data "%~dp0Frames;frames" main.py
if errorlevel 1 (
    echo.
    echo ERROR: no se pudo construir. Revisa el mensaje de arriba.
    pause
    exit /b 1
)

echo Copiando a %DESTINO% ...
robocopy "%OBRA%\dist\Brooh" "%DESTINO%" /MIR /NFL /NDL /NJH /NJS >nul

echo Creando accesos directos (Escritorio y menu Inicio)...
powershell -NoProfile -Command "$w = New-Object -ComObject WScript.Shell; foreach ($d in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))) { $l = $w.CreateShortcut((Join-Path $d 'Brooh.lnk')); $l.TargetPath = '%DESTINO%\Brooh.exe'; $l.WorkingDirectory = '%DESTINO%'; $l.IconLocation = '%DESTINO%\Brooh.exe,0'; $l.Description = 'Brooh, tu asistente'; $l.Save() }"

echo Abriendo Brooh...
start "" "%DESTINO%\Brooh.exe"

echo.
echo Listo: Brooh actualizado en %DESTINO%
pause