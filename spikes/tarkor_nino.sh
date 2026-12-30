#!/usr/bin/env bash
# Previo de tarkor-2: capas, clip y hoja de fotogramas.
# Uso: gvrun hold cpu,gpu -- bash spikes/tarkor_nino.sh PYTHON_CON_NUMPY_Y_PILLOW IMAGEN SALIDA [CONFIG.json]
# Con "separar": false en el JSON, las capas ya vienen hechas y IMAGEN no se usa.
# Necesita GW_PLAYWRIGHT_DIR (un repo con playwright ya instalado).
set -euo pipefail
aqui=$(dirname "$(readlink -f "$0")")
cfg=${4:-$aqui/tarkor_nino.json}
if grep -q '"separar": true' "$cfg"; then "$1" -B "$aqui/tarkor_nino_capas.py" "$2" "$3/capas" "$cfg"; fi
node "$aqui/tarkor_nino_render.mjs" "$3" "$cfg"
ffmpeg -v error -y -i "$3/tarkor-2-previo.mp4" -vf "select='not(mod(n\,38))',tile=2x3:padding=4" -frames:v 1 "$3/hoja.png"
