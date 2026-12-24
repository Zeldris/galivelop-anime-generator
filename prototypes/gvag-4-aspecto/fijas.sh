#!/bin/bash
# fijas.sh [args de entrada.py]: el fotograma 60 en los dos aspectos. GVAG_OUT = carpeta de salida.
cd "$(dirname "$0")" || exit 1
for look in grabado realista; do bash blender.sh $look gpu 240 vulkan no -- --look $look "$@"; done
