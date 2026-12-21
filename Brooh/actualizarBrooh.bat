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

echo Revisando lo que Brooh necesita...
rem La lista es requirements.txt, la misma que usa GitHub (sin el oido, que va aparte)
if not exist "%OBRA%" mkdir "%OBRA%"
findstr /v /b "faster-whisper" "..\requirements.txt" > "%OBRA%\librerias.txt"
python -m pip install --quiet -r "%OBRA%\librerias.txt"
if errorlevel 1 (
    echo.
    echo ERROR: falta algo de lo que Brooh necesita. Revisa tu internet y el mensaje de arriba.
    pause
    exit /b 1
)

rem El oido de Brooh IA (Whisper). Va aparte: si tu Python es muy nuevo y aun no existe para el, Brooh se construye igual (sin oido)
rem --only-binary: usa solo paquetes ya hechos; asi nunca intenta compilar "av" (fallaba con un error largo en Python 3.15)
python -m pip install --quiet --only-binary=:all: faster-whisper >nul 2>&1
rem Si falla (Python muy nuevo): se instala sin onnxruntime, que solo sirve para un filtro que Brooh no usa
python -c "import faster_whisper" >nul 2>&1 || (
    python -m pip install --quiet --only-binary=:all: av ctranslate2 tokenizers huggingface_hub tqdm numpy >nul 2>&1
    python -m pip install --quiet --no-deps faster-whisper >nul 2>&1
)
set OIDO=
python -c "import faster_whisper" >nul 2>&1 && set OIDO=--collect-all faster_whisper --collect-all ctranslate2
if not defined OIDO echo Aviso: el oido de Brooh IA (faster-whisper) aun no existe para tu version de Python. Brooh se construye igual, sin microfono.

echo Construyendo la nueva version...
rem "python -m PyInstaller" funciona aunque "pyinstaller" no este en el PATH
python -m PyInstaller --noconfirm --clean --windowed --workpath "%OBRA%\build" --distpath "%OBRA%\dist" --specpath "%OBRA%" --name Brooh --collect-submodules winrt --collect-submodules comtypes --hidden-import win32pdh --hidden-import psutil --collect-data pptx --hidden-import mammoth --hidden-import openpyxl %OIDO% --icon "%~dp0brooh.ico" --add-data "%~dp0Frames;frames" --add-data "%~dp0fuentes;fuentes" main.py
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