@echo off
rem === PROBAR: corre Brooh directo desde el codigo (sin construir el .exe) ===
rem Usalo mientras programas: guardas main.py, cierras Brooh y vuelves a abrir este archivo.
rem Abre en MODO DEPURACION: en esta ventana negra ves todo lo que pasa (Brooh se ve normal).
cd /d "%~dp0"
echo Cerrando el Brooh instalado para que no salgan dos...
taskkill /IM Brooh.exe /F >nul 2>&1
python -c "import pypdf, cryptography, PIL" >nul 2>&1 || python -m pip install --quiet pypdf cryptography pillow
set BROOH_DEPURAR=1
rem Para ver las zonas clicables marcadas en rojo, quita el "rem" de la siguiente linea:
rem set BROOH_ZONAS=1
echo Abriendo Brooh en modo prueba (cierra esta ventana para cerrarlo)...
python main.py
pause
