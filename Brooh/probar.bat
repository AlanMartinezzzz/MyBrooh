@echo off
rem === PROBAR: corre Brooh directo desde el codigo (sin construir el .exe) ===
rem Usalo mientras programas: guardas main.py, cierras Brooh y vuelves a abrir este archivo.
rem Abre en MODO DEPURACION: en esta ventana negra ves todo lo que pasa (Brooh se ve normal).
cd /d "%~dp0"
echo Cerrando el Brooh instalado para que no salgan dos...
taskkill /IM Brooh.exe /F >nul 2>&1
python -c "import pypdf, cryptography, PIL" >nul 2>&1 || python -m pip install --quiet pypdf cryptography pillow
rem Musica en la isla de estudio (lee lo que suena en Windows: Spotify, YouTube...). Si no se puede instalar, Brooh igual funciona.
python -c "import winrt.windows.media.control" >nul 2>&1 || python -m pip install --quiet winrt-runtime winrt-Windows.Media.Control winrt-Windows.Storage.Streams winrt-Windows.Foundation
python -c "import pycaw" >nul 2>&1 || python -m pip install --quiet pycaw comtypes
python -c "import psutil, win32pdh" >nul 2>&1 || python -m pip install --quiet psutil pywin32
rem Captura inteligente: el lector de texto (OCR) que trae Windows
python -c "import winrt.windows.media.ocr, winrt.windows.graphics.imaging, winrt.windows.storage" >nul 2>&1 || python -m pip install --quiet winrt-Windows.Media.Ocr winrt-Windows.Graphics.Imaging winrt-Windows.Storage winrt-Windows.Foundation.Collections
set BROOH_DEPURAR=1
rem Para ver las zonas clicables marcadas en rojo, quita el "rem" de la siguiente linea:
rem set BROOH_ZONAS=1
echo Abriendo Brooh en modo prueba (cierra esta ventana para cerrarlo)...
python main.py
pause
