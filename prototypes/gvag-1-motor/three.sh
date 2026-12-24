#!/bin/bash
# three.sh NOMBRE LOOK FOTOGRAMAS [cpu]
set -u
: "${GVAG_OUT:?falta GVAG_OUT}" "${PLAYWRIGHT:?falta PLAYWRIGHT}"
H=$(cd "$(dirname "$0")" && pwd); mkdir -p "$GVAG_OUT/$1"
exec gvrun hold gpu --app gvanime -- timeout 900 python3 -I "$H/medir.py" "$1" -- env -u DISPLAY -u WAYLAND_DISPLAY node "$H/three.mjs" "$2" "$3" "$GVAG_OUT/$1" ${4:-}
