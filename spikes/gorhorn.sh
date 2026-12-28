#!/usr/bin/env bash
# Ensayo: fotogramas por piezas, clip con polvo y arena, y hoja de fotogramas.
# Uso: gvrun hold cpu,gpu -- bash spikes/gorhorn.sh PYTHON_CON_NUMPY_Y_PILLOW IMAGEN SALIDA
# Necesita GW_PLAYWRIGHT_DIR (un repo con playwright ya instalado).
set -euo pipefail
aqui=$(dirname "$(readlink -f "$0")")
"$1" -B "$aqui/gorhorn_piezas.py" "$2" "$3/fases"
node "$aqui/gorhorn_render.mjs" "$2" "$3"
ffmpeg -v error -y -i "$3/gorhorn.mp4" -vf "select='not(mod(n\,33))',scale=640:-1,tile=3x3" -frames:v 1 "$3/hoja.png"
