#!/bin/bash
# === PROBAR (Mac): corre Brooh directo desde el código (sin construir la app) ===
# Úsalo mientras programas: guardas main.py, cierras Brooh y vuelves a abrir este archivo.
cd "$(dirname "$0")"
echo "Revisando lo que Brooh necesita..."
python3 -m pip install --quiet --upgrade PySide6 pypdf cryptography pillow psutil pyobjc-framework-Cocoa
export BROOH_DEPURAR=1
echo "Abriendo Brooh en modo prueba (cierra esta ventana para cerrarlo)..."
echo "La primera vez macOS te pedirá permiso de 'Automatización' (música y pestañas): acéptalo."
python3 main.py
