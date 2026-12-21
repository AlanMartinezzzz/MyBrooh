#!/bin/bash
# === ACTUALIZAR (Mac): construye Brooh.app y lo instala en tu carpeta Aplicaciones ===
cd "$(dirname "$0")"
OBRA="$HOME/Library/Caches/Brooh_construccion"
DESTINO="$HOME/Applications"

echo "Cerrando Brooh si está abierto..."
pkill -f "Brooh.app/Contents/MacOS/Brooh" 2>/dev/null

echo "Revisando lo que Brooh necesita..."
# La lista es requirements.txt, la misma que usa GitHub (sin el oído, que va aparte)
mkdir -p "$OBRA"
grep -v '^faster-whisper' ../requirements.txt > "$OBRA/librerias.txt"
if ! python3 -m pip install --quiet -r "$OBRA/librerias.txt"; then
    echo; echo "ERROR: falta algo de lo que Brooh necesita. Revisa tu internet y el mensaje de arriba."; read -p "Presiona Enter..."; exit 1
fi
# El oído de Brooh IA (Whisper). Aparte: si no se puede instalar, Brooh se construye igual (sin oído)
python3 -m pip install --quiet faster-whisper
# Si falla (Python muy nuevo): sin onnxruntime, que solo sirve para un filtro que Brooh no usa
python3 -c "import faster_whisper" 2>/dev/null || {
    python3 -m pip install --quiet --only-binary=:all: av ctranslate2 tokenizers huggingface_hub tqdm numpy
    python3 -m pip install --quiet --no-deps faster-whisper
}
OIDO=""
python3 -c "import faster_whisper" 2>/dev/null && OIDO="--collect-all faster_whisper --collect-all ctranslate2"

echo "Construyendo la nueva versión..."
python3 -m PyInstaller --noconfirm --clean --windowed --workpath "$OBRA/build" --distpath "$OBRA/dist" \
    --specpath "$OBRA" --name Brooh --osx-bundle-identifier com.brooh.app \
    --icon "$PWD/diseño/logo_512.png" --add-data "$PWD/Frames:frames" --add-data "$PWD/fuentes:fuentes" --hidden-import psutil \
    --collect-data pptx --hidden-import mammoth --hidden-import openpyxl --hidden-import Vision --hidden-import Quartz --collect-data certifi $OIDO main.py
if [ $? -ne 0 ]; then
    echo; echo "ERROR: no se pudo construir. Revisa el mensaje de arriba."; read -p "Presiona Enter..."; exit 1
fi

# Brooh vive arriba (como en Windows): sin ícono en el Dock
/usr/libexec/PlistBuddy -c "Add :LSUIElement bool true" "$OBRA/dist/Brooh.app/Contents/Info.plist" 2>/dev/null
# Brooh IA: el texto que macOS muestra al pedir el micrófono (sin esto, macOS no deja escuchar)
/usr/libexec/PlistBuddy -c "Add :NSMicrophoneUsageDescription string Brooh escucha tu voz solo cuando tocas el micrófono. El audio no sale de tu Mac." "$OBRA/dist/Brooh.app/Contents/Info.plist" 2>/dev/null
/usr/libexec/PlistBuddy -c "Add :NSAppleEventsUsageDescription string Brooh lee la canción que suena y, en el modo enfoque, cierra la pestaña que te distrae." "$OBRA/dist/Brooh.app/Contents/Info.plist" 2>/dev/null
codesign --force --deep --sign - "$OBRA/dist/Brooh.app" 2>/dev/null

echo "Copiando a $DESTINO ..."
mkdir -p "$DESTINO"
rm -rf "$DESTINO/Brooh.app"
cp -R "$OBRA/dist/Brooh.app" "$DESTINO/"

echo "Abriendo Brooh..."
open "$DESTINO/Brooh.app"
echo; echo "Listo: Brooh actualizado en $DESTINO"
read -p "Presiona Enter para cerrar..."
