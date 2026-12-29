# GVAG-44: leves de la ola

**Related:** GVAG-41 (revisión), GVAG-36

**Objetivo:** arreglar lo que la revisión de GVAG-41 dejó sin tocar porque cambia la imagen aprobada de `entrada`.

**Estado:** hecha (2026-12-29): arreglos en `467ae67`, Previo y fotograma 124 aprobados, Render `estable` de `entrada` con las Medidas bien.

## Cambios

1. `ola.py`, `_Pieza.poner`: el `lado` del canto celeste se aplica dos veces y la línea sale más fina.
2. `borde.py`, `alto_pared`: aplica `cae(ola)` solo con `c <= 0`; deja un escalón de hasta 76 px.
3. `ola.py`, `_Borbotones.mover`: van a una fila entera de la malla y avanzan desigual (12 a 24 px).
4. `ola.py`, `_Espuma.masas`: el margen `1.3 * r` no cuenta `tuerce` y corta alguna masa.
5. Falta un test de que el labio rompe más con el tiempo (`rota` en `borde.rotura`).

## Aceptación

- [x] Los cambios 2 y 5 tienen test; 1, 3 y 4, si se pueden probar sin Blender ni numpy (3 y 4, solo su función auxiliar).
- [x] La persona da el sí al Previo de `entrada` antes del Render entero.
