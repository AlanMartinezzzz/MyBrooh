#!/bin/bash
# === MULTIPRUEBA (Mac): corre todas las pruebas de Brooh y dice qué está bien y qué falló ===
cd "$(dirname "$0")"
python3 prueba_todo.py
read -n 1 -s -r -p "Presiona una tecla para cerrar"
