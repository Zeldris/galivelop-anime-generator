# GVAG-14: Taller de Modelos y movimientos CC0

**Related:** GVAG-11, GVAG-8. D-10 y D-13 de `docs/ddd.md`.

**Objetivo:** tener en la Biblioteca una muestra de Modelos, movimientos y texturas CC0 de fuera, probada en el Motor, y saber para qué sirve cada fuente.

**Estado:** hecha, falta la fusión. **Presupuesto de compactaciones: 1.**

## Partes, en este orden

1. **Orden de bajada:** `bin/gvag biblioteca bajar [id]` baja los archivos con `url` y `sha256` a `<salida>/descargas/<ruta>`, comprueba la suma y
   salta lo que ya está bien. La `url` puede ser la de la fuente: no hace falta publicar una release propia.
2. **Muestra:** de Quaternius, KayKit, Poly Haven y ambientCG, pocas piezas (menos de 1 GB en total), cada una con su ficha y la página de licencia leída.
3. **Evaluación:** cada pieza se abre en el Motor y se apunta en `docs/research/taller-cc0.md`: triángulos, Esqueleto, movimientos, pegas y para qué vale; con una hoja de imágenes para la persona.

## Fuera

- Usar las piezas en la Escena del faro, y pasar movimientos entre Esqueletos (GVAG-24).
- Nada descargado entra en git ni en una release.

## Aceptación

- [x] `bajar` tiene tests que fallan por su motivo (suma distinta, sin `url`, id desconocido, salida sin montar), sin red.
- [x] `bin/gvag biblioteca` pasa con las fichas nuevas, y `bajar` recupera todas en una carpeta vacía.
- [x] La persona ha visto la hoja y dicho qué piezas se quedan.
