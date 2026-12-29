# GVAG-45: el texto de la `entrada` aparece con el barrido

**Related:** GVAG-9, P-m0jhh7 (cerrada)

**Objetivo:** que el nombre no se vea ya puesto, sino que aparezca con el barrido diagonal de la luz, como en el `cierre`.

**Estado:** diagnosticada (2026-12-29); falta la decisión de la persona (`docs/questions.md`).

## Medido

- El montaje (`galivelop-video-generator`, rama `agent/GVV-36-faro-3d`, `content/marca/faro/faro3d.mjs`) ya descubre el nombre con la capa `haz`: máximo acumulado desde el fotograma 0, umbral 40, y entero por fundido desde el 72.
- Con la Entrega `estable-3d929f754026`, el 38 % de la zona del texto (`zonas.json`) queda descubierto de golpe en los fotogramas 8 a 12, al encenderse el haz, que arranca ancho y llega a la parte alta de la zona. Se queda así hasta el 36 y el resto baja en diagonal hasta el 76.
- Empezar la máscara más tarde en el montaje no lo arregla: desde el 24 aparece el 31 % de golpe.

## Aceptación

- [ ] La zona del texto está sin descubrir al encenderse la linterna y la descubre el borde del haz, con test.
- [ ] Sí de la persona al Previo y al fotograma antes del Render entero (también `entrada-vertical` y `entrada-cuadrado`).
