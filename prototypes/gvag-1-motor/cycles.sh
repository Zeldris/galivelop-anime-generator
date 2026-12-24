#!/bin/bash
# Cycles por CPU: el mismo fijo con pocas y con mas muestras, y repetido.
cd "$(dirname "$0")" || exit 1
for s in 48 256; do bash blender.sh cycles-$s gpu,cpu 1800 vulkan no -- --look realista --engine cycles --samples $s --frames 30,30; done
bash blender.sh cycles-48-b gpu,cpu 900 vulkan no -- --look realista --engine cycles --samples 48 --frames 30
