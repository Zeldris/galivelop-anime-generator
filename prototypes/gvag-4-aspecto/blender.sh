#!/bin/bash
# blender.sh NOMBRE RECURSO TOPE_S BACKEND PANTALLA(si|no) -- args de entrada.py ; GVAG_OUT = carpeta de salida
set -u
: "${GVAG_OUT:?falta GVAG_OUT}"
N=$1 RES=$2 TOPE=$3 BK=$4 PANT=$5; shift 6
H=$(cd "$(dirname "$0")" && pwd) R=$HOME/.local/share/galivelop
quita=()
[ "$PANT" = no ] && quita=(-u DISPLAY -u WAYLAND_DISPLAY)
mkdir -p "$GVAG_OUT/$N" && cd "$GVAG_OUT/$N" || exit 1
exec gvrun hold "$RES" --app gvanime -- timeout "$TOPE" python3 -I "$H/medir.py" "$N" -- \
  env "${quita[@]}" BLENDER_USER_RESOURCES="$R/prueba-3d/blender-user" \
  "$R/blender/5.2.6/blender-5.2.6-linux-x64/blender" --background --factory-startup --gpu-backend "$BK" \
  --python-exit-code 3 --python "$H/entrada.py" -- --out "$GVAG_OUT/$N" "$@"
