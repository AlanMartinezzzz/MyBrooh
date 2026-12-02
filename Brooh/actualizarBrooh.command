#!/bin/bash
# === ACTUALIZAR (Mac): construye Brooh.app y lo instala en tu carpeta Aplicaciones ===
cd "$(dirname "$0")"
OBRA="$HOME/Library/Caches/Brooh_construccion"
DESTINO="$HOME/Applications"

echo "Cerrando Brooh si está abierto..."
pkill -f "Brooh.app/Contents/MacOS/Brooh" 2>/dev/null

echo "Revisando que PyInstaller esté instalado..."
python3 -m pip install --quiet pyinstaller PySide6 pypdf cryptography pillow psutil pyobjc-framework-Cocoa

echo "Construyendo la nueva versión..."
python3 -m PyInstaller --noconfirm --clean --windowed --workpath "$OBRA/build" --distpath "$OBRA/dist" \
    --specpath "$OBRA" --name Brooh --osx-bundle-identifier com.brooh.app \
    --icon "$PWD/diseño/logo_512.png" --add-data "$PWD/Frames:frames" --hidden-import psutil main.py
if [ $? -ne 0 ]; then
    echo; echo "ERROR: no se pudo construir. Revisa el mensaje de arriba."; read -p "Presiona Enter..."; exit 1
fi

# Brooh vive arriba (como en Windows): sin ícono en el Dock
/usr/libexec/PlistBuddy -c "Add :LSUIElement bool true" "$OBRA/dist/Brooh.app/Contents/Info.plist" 2>/dev/null

echo "Copiando a $DESTINO ..."
mkdir -p "$DESTINO"
rm -rf "$DESTINO/Brooh.app"
cp -R "$OBRA/dist/Brooh.app" "$DESTINO/"

echo "Abriendo Brooh..."
open "$DESTINO/Brooh.app"
echo; echo "Listo: Brooh actualizado en $DESTINO"
read -p "Presiona Enter para cerrar..."
