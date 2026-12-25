@echo off
rem === PROBAR: corre Brooh directo desde el codigo (sin construir el .exe) ===
rem Usalo mientras programas: guardas main.py, cierras Brooh y vuelves a abrir este archivo.
rem Abre en MODO DEPURACION: en esta ventana negra ves todo lo que pasa (Brooh se ve normal).
cd /d "%~dp0"
echo Cerrando el Brooh instalado para que no salgan dos...
taskkill /IM Brooh.exe /F >nul 2>&1
echo Revisando lo que Brooh necesita...
rem La lista es requirements.txt, la misma que usa GitHub (sin el oido: lo instala actualizarBrooh.bat)
findstr /v /b "faster-whisper sherpa-onnx" "..\requirements.txt" > "%TEMP%\brooh_librerias.txt"
python -m pip install --quiet -r "%TEMP%\brooh_librerias.txt"
del "%TEMP%\brooh_librerias.txt"
set BROOH_DEPURAR=1
rem Para ver las zonas clicables marcadas en rojo, quita el "rem" de la siguiente linea:
rem set BROOH_ZONAS=1
echo Abriendo Brooh en modo prueba (cierra esta ventana para cerrarlo)...
python main.py
pause
