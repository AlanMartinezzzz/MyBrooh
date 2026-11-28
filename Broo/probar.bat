@echo off
rem === PROBAR: corre Brooh directo desde el codigo (sin construir el .exe) ===
rem Usalo mientras programas: guardas main.py, cierras Brooh y vuelves a abrir este archivo.
cd /d "%~dp0"
echo Cerrando el Brooh instalado para que no salgan dos...
taskkill /IM Brooh.exe /F >nul 2>&1
echo Abriendo Brooh en modo prueba (cierra esta ventana para cerrarlo)...
python main.py
pause
