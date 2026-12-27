#!/bin/bash
# tanda.sh NOMBRE PRIMERO ÚLTIMO [opciones de escena.py]: una tanda del Render final, a 1920×1080 y 24 fps, con su propio turno de GPU.
# La misma orden se repite hasta que sale con 0: salta los fotogramas hechos, para a los GVAG_MINUTOS (25) y sale con 10 si quedan. Un fotograma cortado queda en NOMBRE_NNNN.parte.png y se rehace.
set -u
H=$(cd "$(dirname "$0")" && pwd) N=$1 A=$2 B=$3; shift 3
M=${GVAG_MINUTOS:-25}
"$H/blender.sh" "$N" $((M * 60 + 900)) escena.py --serie "$(LC_ALL=C awk -v a="$A" -v b="$B" 'BEGIN {printf "%.6f,%.6f,24", a / 24, b / 24}')" --scale 100 --minutos "$M" "$@"
