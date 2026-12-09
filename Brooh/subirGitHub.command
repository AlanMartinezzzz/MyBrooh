#!/bin/bash
# === SUBIR A GITHUB (Mac): guarda todo lo de hoy y lo sube ===
cd "$(dirname "$0")/.."
RAMA=$(git branch --show-current)
if [ "$RAMA" != "main" ]; then
    echo; echo "  OJO: estás en la rama \"$RAMA\", no en \"main\". Pide ayuda antes de subir."
    read -p "Presiona Enter..."; exit 1
fi
echo "=== Cambios que se van a guardar ==="
git status --short
echo
read -p "Describe en pocas palabras lo que hiciste hoy: " MENSAJE
[ -z "$MENSAJE" ] && MENSAJE="Avances del $(date +%F)"
# Primero trae lo que haya cambiado en GitHub, para no chocar
if ! git pull --rebase --autostash; then
    echo; echo "  No pude traer los cambios de GitHub. Copia el mensaje para pedir ayuda."; read -p "Presiona Enter..."; exit 1
fi
git add -A
git commit -m "$MENSAJE"
if ! git push; then
    echo; echo "  ALGO FALLÓ al subir. Copia el mensaje de arriba para pedir ayuda."
    read -p "Presiona Enter..."; exit 1
fi
echo; echo "  Listo: GitHub ya tiene lo de hoy."
read -p "Presiona Enter para cerrar..."
