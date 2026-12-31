# GVAG-45: el texto de la `entrada` aparece con el barrido

**Related:** GVAG-9, P-m0jhh7 (cerrada)

**Objetivo:** que el nombre no se vea ya puesto, sino que aparezca con el barrido diagonal de la luz, como en el `cierre`.

**Estado:** las tres entradas tienen Entrega: apaisada `estable-60609fc29ed8`, cuadrada `estable-91ff5e7814ec` y vertical `estable-90cf2a6c18f8`. Las dos últimas van en P-mhkyd0. Falta el test de la primera casilla de aceptación (`docs/records/pending.md`).

## Medido

- El montaje (`galivelop-video-generator`, rama `agent/GVV-36-faro-3d`, `content/marca/faro/faro3d.mjs`) ya descubre el nombre con la capa `haz`: máximo acumulado desde el fotograma 0, umbral 40, y entero por fundido desde el 72.
- Con la Entrega `estable-3d929f754026`, el 38 % de la zona del texto (`zonas.json`) queda descubierto de golpe en los fotogramas 8 a 12, al encenderse el haz, que arranca ancho y llega a la parte alta de la zona. Se queda así hasta el 36 y el resto baja en diagonal hasta el 76.
- Empezar la máscara más tarde en el montaje no lo arregla: desde el 24 aparece el 31 % de golpe.

## Hecho

- `entrada`: el haz nace hacia arriba (`haz.nace` -6) y cae hasta `baja` 10 en el tramo `cae` [0, 60]; `desde`, `hasta`, `barrido`, `apaga` y `ola` no cambian. El `cierre` no cambia de movimiento.
- Parte de la zona descubierta, medida sobre las capas del Previo `previo-885018fc870f` (máscara del montaje): 0 % hasta el 24; 5 (28), 13 (32), 28 (40), 44 (48), 65 (56), 85 (64), 98 (72) y 100 % (76). Antes: 28 % en el 8 y 38 % del 12 al 32.
- Como cambia el código de la Escena, cambian las huellas de todos los Planos del faro: las Entregas hechas siguen, y un Render nuevo de cualquiera pide sus síes otra vez.
- La persona dio el sí al Previo y al fotograma 56 (2026-12-30). Render `estable-60609fc29ed8`: 150 fotogramas y Medidas bien (0 repetidos, 0 vacíos, saltos 15,36 de 30, pico 2,32 de 10, parpadeo 0,00 de 0,5, ruido 0,88 de 3). La Entrega anterior `estable-3d929f754026` sigue como estaba.
- Entrega `estable-60609fc29ed8` (`entregas/faro/entrada.json` y `.sha256`): montaje a más de 2 niveles del Render en el 0,01977 % como mucho (tope 0,05 %), sumas comprobadas. Máscara del nombre medida sobre sus capas `haz`: 0 % hasta el 20, 0,3 % en el 24; 5,3 (28), 13,4 (32), 27,8 (40), 44,0 (48), 64,9 (56), 85,2 (64), 98,4 (72) y 100 % (76). La anterior sigue en la salida sin tocar.

## Falta: vertical y cuadrada

La zona del nombre queda encima de la linterna. El haz que viene hacia la cámara la tapa casi entera en pocos fotogramas, y con los mismos valores de la apaisada tocaría más al encenderse (18 % y 15 %, cálculo aproximado). Hoy (medido sobre las capas del Previo) descubren de golpe un 20 % y un 17 % en el fotograma 8, no suben más, y el resto lo pone el fundido del montaje desde el 72. Hace falta otro movimiento, y lo decide la persona.

La persona eligió la opción b para las dos (2026-12-30): el haz plano del `cierre`, naciendo sin tocar la zona y descubriéndola hasta casi el 100 % hacia el 72. **No se ha hecho: con ese haz no se puede.** La cúpula recorta el haz plano entre unos -141° y -36°, justo donde está el nombre. Cálculo geométrico (la zona que tocan todos los ángulos juntos; es un máximo, la máscara da menos): con el `medio` 6 del `cierre`, 3 % en la vertical y 19 % en la cuadrada; abriéndolo a `medio` 40, 51 % y 58 %. En la apaisada serían 82 %. Falta otra decisión de la persona.

## Aceptación

- [ ] La zona del texto está sin descubrir al encenderse la linterna y la descubre el borde del haz, con test.
- [ ] Sí de la persona al Previo y al fotograma antes del Render entero (también `entrada-vertical` y `entrada-cuadrado`).

## Vertical y cuadrada (la persona, 2026-12-30: opción a)

No se toca la Escena. La cortinilla diagonal de esos dos formatos la pone `video-generator`: Petición `P-38g8ff`.

## Capas de la vertical y la cuadrada (P-mhkyd0, 2026-12-30)

- Sí de la persona a los dos Renders. Previos apuntados: `previo-ed511c59548a` (vertical) y `previo-20ccb7918492` (cuadrada), los que usó `video-generator` en sus vídeos. Sí del fotograma 60 en `estable`.
- Cuadrada: Render `estable-91ff5e7814ec`, Medidas bien (0 repetidos, 0 vacíos, saltos 18,63 de 30, pico 2,15 de 10, parpadeo 0,00 de 0,5, ruido 0,96 de 3). Entrega en `entregas/faro/entrada-cuadrado.json` y `.sha256`; `bin/gvag entrega` da 409 archivos bien; montaje a más de 2 niveles del Render en el 0,02083 % como mucho (tope 0,05 %).
- Vertical: Render `estable-90cf2a6c18f8` (150 fotogramas y vídeo), pero **parpadeo 4,64 de 0,5** en el fotograma 142; las demás Medidas, bien. No es del Render: su Previo aprobado da la misma cifra. Es la ola: la luz media baja del 141 al 142 (162 a 158) entre dos subidas. Las capas no se han sacado.
- Salidas posibles, a decidir: (a) apuntar en `escenas/faro/medidas.json` un tope de parpadeo propio para `entrada-vertical` si la persona da por bueno el movimiento (no cambia la huella: solo faltarían `capas`); (b) corregir la ola en la Escena (cambia las huellas y pide síes y Render nuevos).

## Parpadeo de la vertical (2026-12-30)

La persona acepta el parpadeo de la ola en `entrada-vertical` (4,64 frente a 0,5, fotograma 142): tope propio en
`escenas/faro/medidas.json`. Parado para reiniciar la consola, mientras esperaba turno de GPU. Falta:
`gvag capas faro/entrada-vertical --nivel estable`, dejar Ficha y sumas como la cuadrada, commit, push y entregar
las dos con `gvsd deliver P-mhkyd0`.

## Entrega de la vertical (2026-12-31)

Capas de `estable-90cf2a6c18f8` en `entregas/faro/entrada-vertical.json` y `.sha256`: 150 fotogramas de `fondo` y `haz`, 36 de `ola`, `ola-mascara` y `ola-borde`, y `video.mp4`. Montaje a más de 2 niveles del Render en el 0,01591 % como mucho (tope 0,05 %). La cortinilla del nombre (P-38g8ff) está entregada y cerrada.
