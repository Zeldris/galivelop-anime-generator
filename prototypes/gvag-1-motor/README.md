# PROTOTIPO GVAG-1: prueba del Motor (para tirar)

Pregunta: ¿qué Motor usa el estudio en la Deck? El veredicto está en `docs/tasks/GVAG-1.md` de la rama de versión.

- `faro.py`: la escena en Blender (plano, grabado, realista). `faro.html` y `three.mjs`: la misma en Three.js 0.188.0.
- `eevee.sh`, `cycles.sh`, `three.sh`: las tandas, con turno de `gvrun`. `GVAG_OUT` = carpeta de salida, fuera de git.
- `medir.py`: tiempo y memoria. `comparar.py`: si dos fotogramas salen iguales.
