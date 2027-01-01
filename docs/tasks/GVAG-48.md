# GVAG-48: el dado de hueso de «Grito mi nombre»

**Related:** P-8krm3a (`galivelop-video-generator`, para su GVV-33), GVAG-47

**Objetivo:** un d20 de hueso en 3D, tosco, gastado y con los números grabados, que cae sobre roca rojiza, bota, rueda, levanta polvo y se para. Tres caídas distintas, con los números reales de la partida: 4, 3 y 14.

**Estado:** en curso (aceptada por la persona, 2026-12-31). La tormenta de P-ty62py está terminada y el niño espera dibujos, así que se adelanta.

**Fechas:** 2027-01-07 como objetivo, no como garantía (dicho en el hilo); el vídeo sale el 14.

**Lo pedido**

- 1920×1080 a 30 fps. Alrededor de 1 s de caída y al menos 1,5 s quieto con el número a la vista; fotogramas de más al principio y al final.
- Se dice en qué fotograma se para cada una: casa con la voz en los segundos 81,3, 119,4 y 121,6 del vídeo (cambio del 2026-12-31 en el hilo, que no dice qué caída va en cada uno).
- Cámara baja y cercana. Luz cálida y rasante en el 4; noche de tormenta, rojiza y oscura, en el 3 y el 14.
- Mejor el dado con sombra y polvo sobre transparencia y la roca aparte; vale todo junto si queda mejor.
- Piezas: `dado-4`, `dado-3`, `dado-14` (webm o mov con transparencia, o secuencia png).

## Aceptación

- [ ] La persona da el sí a un fotograma del dado antes de animarlo.
- [ ] Al pararse, la cara de arriba es la pedida en las tres, con test.
- [ ] La persona da el sí al Previo antes del Render entero.
- [ ] Entregado en P-8krm3a, con el fotograma de parada de cada clip.

## 2027-01-01

- **Hecho:** Escena `escenas/dado/`. `d20.py` (sin Blender): caras, numeración corriente con las opuestas sumando 21, trazos de los números y pose con uno arriba; probado en `tests/test_dado.py`. `hueso.py`, `roca.py` y `escena.py`: malla tallada, suelo, cámara y dos luces (`tarde` para el 4, `tormenta` para el 3 y el 14).
- **Sin ver todavía:** el fotograma. La primera prueba (`bin/gvag fotograma dado/dado-4 0 --nivel previo`) esperaba turno de GPU; materiales y luz están puestos a ciegas.
- **Provisional:** los tres Planos tienen un solo fotograma, con el dado ya parado; la caída, el polvo y la duración vienen tras el sí al fotograma.
- **Falta:** ajustar el aspecto, el sí de la persona al fotograma, animar las tres caídas, Previo, Render y Entrega.
