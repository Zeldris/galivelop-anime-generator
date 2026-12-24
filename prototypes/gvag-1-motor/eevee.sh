#!/bin/bash
# Mide EEVEE: 60 fotogramas por aspecto (el 30 dos veces) y otra pasada, en otro proceso, de 8 para comparar pixeles.
cd "$(dirname "$0")" || exit 1
ALL=30,$(seq -s, 0 59)
for look in plano grabado realista; do
  bash blender.sh $look-a gpu 1800 vulkan no -- --look $look --frames "$ALL"
  bash blender.sh $look-b gpu 600 vulkan no -- --look $look --frames 0,8,16,24,30,40,50,59
done
bash blender.sh realista-gl gpu 600 opengl no -- --look realista --frames 30,0,59
