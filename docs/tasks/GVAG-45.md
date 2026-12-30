# GVAG-45: el texto de la `entrada` aparece con el barrido

**Related:** GVAG-9, P-m0jhh7 (cerrada)

**Objetivo:** que el nombre no se vea ya puesto, sino que aparezca con el barrido diagonal de la luz, como en el `cierre`.

**Estado:** `entrada` apaisada hecha y con Previo (2026-12-30); falta el sí de la persona. La vertical y la cuadrada no se han tocado: allí el nombre queda por encima de la linterna y la opción a) no se puede cumplir tal cual.

## Medido

- El montaje (`galivelop-video-generator`, rama `agent/GVV-36-faro-3d`, `content/marca/faro/faro3d.mjs`) ya descubre el nombre con la capa `haz`: máximo acumulado desde el fotograma 0, umbral 40, y entero por fundido desde el 72.
- Con la Entrega `estable-3d929f754026`, el 38 % de la zona del texto (`zonas.json`) queda descubierto de golpe en los fotogramas 8 a 12, al encenderse el haz, que arranca ancho y llega a la parte alta de la zona. Se queda así hasta el 36 y el resto baja en diagonal hasta el 76.
- Empezar la máscara más tarde en el montaje no lo arregla: desde el 24 aparece el 31 % de golpe.

## Hecho

- `entrada`: el haz nace hacia arriba (`haz.nace` -6) y cae hasta `baja` 10 en el tramo `cae` [0, 60]; `desde`, `hasta`, `barrido`, `apaga` y `ola` no cambian. El `cierre` no cambia de movimiento.
- Parte de la zona descubierta, medida sobre las capas del Previo `previo-885018fc870f` (máscara del montaje): 0 % hasta el 24; 5 (28), 13 (32), 28 (40), 44 (48), 65 (56), 85 (64), 98 (72) y 100 % (76). Antes: 28 % en el 8 y 38 % del 12 al 32.
- Como cambia el código de la Escena, cambian las huellas de todos los Planos del faro: las Entregas hechas siguen, y un Render nuevo de cualquiera pide sus síes otra vez.

## Falta: vertical y cuadrada

La zona del nombre queda encima de la linterna. El haz que viene hacia la cámara la tapa casi entera en pocos fotogramas, y con los mismos valores de la apaisada tocaría más al encenderse (18 % y 15 %, cálculo aproximado). Hoy (medido sobre las capas del Previo) descubren de golpe un 20 % y un 17 % en el fotograma 8, no suben más, y el resto lo pone el fundido del montaje desde el 72. Hace falta otro movimiento, y lo decide la persona.

## Aceptación

- [ ] La zona del texto está sin descubrir al encenderse la linterna y la descubre el borde del haz, con test.
- [ ] Sí de la persona al Previo y al fotograma antes del Render entero (también `entrada-vertical` y `entrada-cuadrado`).
