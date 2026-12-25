#!/bin/bash
# blender.sh NOMBRE TOPE_S guion.py args... : Blender sin ventana, con Vulkan y turno de gvrun.
# GVAG_OUT = carpeta de salida; GVAG_DATOS = descargas; GVAG_ROCAS = .npz de rocas.py. Recurso: GVAG_RES (gpu).
set -u
: "${GVAG_OUT:?falta GVAG_OUT}"
N=$1 TOPE=$2 G=$3; shift 3
H=$(cd "$(dirname "$0")" && pwd) R=$HOME/.local/share/galivelop
mkdir -p "$GVAG_OUT" && cd "$GVAG_OUT" || exit 1
exec gvrun hold "${GVAG_RES:-gpu}" --app gvanime -- timeout "$TOPE" python3 -I "$H/medir.py" "$N" -- \
  env -u DISPLAY -u WAYLAND_DISPLAY BLENDER_USER_RESOURCES="$R/prueba-3d/blender-user" \
  "$R/blender/5.2.6/blender-5.2.6-linux-x64/blender" --background --factory-startup --disable-autoexec --gpu-backend vulkan \
  --python-exit-code 3 --python "$H/$G" -- --name "$N" "$@"
