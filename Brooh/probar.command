#!/bin/bash
# === PROBAR (Mac): corre Brooh directo desde el código (sin construir la app) ===
# Úsalo mientras programas: guardas main.py, cierras Brooh y vuelves a abrir este archivo.
cd "$(dirname "$0")"
echo "Revisando lo que Brooh necesita..."
# La lista es requirements.txt, la misma que usa GitHub (sin el oído: lo instala actualizarBrooh.command)
grep -v -e '^faster-whisper' -e '^sherpa-onnx' ../requirements.txt > "$TMPDIR/brooh_librerias.txt"
python3 -m pip install --quiet -r "$TMPDIR/brooh_librerias.txt"
rm "$TMPDIR/brooh_librerias.txt"
export BROOH_DEPURAR=1
echo "Abriendo Brooh en modo prueba (cierra esta ventana para cerrarlo)..."
echo "La primera vez macOS te pedirá permiso de 'Automatización' (música y pestañas): acéptalo."
python3 main.py
