@echo off
rem === MULTIPRUEBA: corre todas las pruebas de Brooh y dice que esta bien y que fallo ===
rem No abre ventanas, no toca tus datos y puedes seguir usando la computadora. Tarda unos minutos.
cd /d "%~dp0"
chcp 65001 >nul
python -X utf8 prueba_todo.py
pause
