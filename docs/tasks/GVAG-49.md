# GVAG-49: los efectos de «Grito mi nombre»

**Related:** P-2m6sgx (`galivelop-video-generator`, para su GVV-33), P-ehs9ay (dibujos, de `image-generator`), GVAG-47, GVAG-48

**Objetivo:** diez efectos para el vídeo de Tarkor que sale el 2027-01-14: tres ecos, la frase y el nombre en la arena, los remates del dado, el grito de Gorhorn y el Aullador.

**Estado:** aceptada por la persona (Q-65, 2027-01-01), por partes y sin garantizar fechas. Sin empezar, salvo la prueba de los remates.

**Lo pedido** (entero en `gvsd show P-2m6sgx`)

- 1920×1080 o más, 30 fps, en capas con transparencia, sobre el lienzo del dibujo y sin movimiento de cámara; un clip cerrado vale si queda mejor. Fotogramas de más y el fotograma del golpe marcado.
- Nada de ondas ni aros: el sonido se ve en lo que mueve o rompe. Cada efecto, en un solo momento. Si algo no convence, se dice en vez de entregarlo.
- Fondo: la Hondonada aprobada, en capas. Los golpes de los ecos, en 14,3, 15,3 y 16,2 s, con cortes en 15,22 y 16,10.
- Tras el cambio de tiempos del 2026-12-31: los ecos no se mueven; el Aullador aparece de 86,9 a 98,2 s, se congela en 102,2 y sigue así hasta 106,0; los dados, en 119,4 y 121,6; el nombre en la arena, de 150 a 158,2.

## Orden y estado

| Pieza | Depende de | Estado |
|---|---|---|
| `eco-1-piedras` (la muestra) | nada; objetivo 2027-01-05 | sin empezar |
| `eco-2-cuevas`, `eco-3-bandada` | el sí de la persona a la muestra | sin empezar |
| `dado-falla` (4 y 3), `dado-acierta` (14) | nada | prueba en `spike/gvag-48-remates`, vista solo en fotogramas sueltos |
| `frase-arena` | el texto exacto, que da `video-generator` | sin empezar |
| `nombre-viento` | nada | sin empezar |
| `gorhorn-grita`, `aullador-aparece`, `aullador-congelado` | los dibujos de P-ehs9ay | en espera |

## Aceptación

- [ ] La persona da el sí a la muestra `eco-1-piedras` antes de hacer los otros ecos.
- [ ] Cada pieza, con fotograma y Previo aprobados por la persona antes de su Render.
- [ ] Los remates del dado se rehacen desde la prueba con tests, y el número se lee siempre.
- [ ] Entregado en P-2m6sgx, con el fotograma del golpe de cada pieza; lo que no llegue, avisado antes en el hilo.
