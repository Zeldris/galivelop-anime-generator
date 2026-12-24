#!/bin/bash
# Cycles por CPU: el mismo fijo con pocas muestras (repetido, en el mismo proceso y en otro) y con mas.
cd "$(dirname "$0")" || exit 1
c() { bash blender.sh "cycles-$1" gpu,cpu 900 vulkan no -- --look realista --engine cycles --samples "$2" --frames "$3"; }
c 48 48 30,30; c 48-b 48 30; c 256 256 30
