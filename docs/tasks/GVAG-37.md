# GVAG-37: el muelle de `faro/cierre`, con más calidad

**Related:** GVAG-5, GVAG-6

**Objetivo:** que el muelle del `cierre` se vea hecho a mano y metido en el agua. Lo pide la persona al ver el Previo (2026-12-26): «el puente creo que se puede
mejorar la calidad no?».

**Estado:** hecha (la persona, 2026-12-29, Q-52). Antes: en curso: segunda vuelta revisada y con el sí a la fija (2026-12-27); falta el Previo. La primera se fusionó (`a7ca847`, 2026-12-26) y la persona pide mejorarla el 2026-12-27, tras dar el sí al faro.

## Qué falla hoy

Mirado a 1080p en los fotogramas 40 (día) y 117 (noche):

1. Todas las tablas miden y asoman casi igual; la veta es la misma en todas y vibra como una cebra.
2. Los pilotes son tubos perfectos, y su tapa, otro tubo.
3. Los pilotes acaban cortados a ras de agua: ni espuma, ni marca de humedad, ni reflejo o sombra.
4. Una sola diagonal fina por tramo: no parece que sostenga nada.
5. Todo tiene el mismo gris: no se separan piso, canto, largueros y lo que queda debajo.

## Qué se hace

- **Tablas:** ancho, largo, altura y giro algo distintos en cada una, con semilla fija; alguna con la punta mellada o una raja; testa con anillos, no con vetas; clavos.
- **Pilotes:** algo cónicos, torcidos y con facetas; cabeza gastada; una maroma con sus vueltas en los dos amarres.
- **Agua:** espuma en anillo alrededor de cada pilote, como la de las rocas, y la parte de abajo mojada, más oscura.
- **Estructura:** travesaños con cuerpo, en aspa o en diagonal doble, con su perno.
- **Tonos:** el piso, lo más claro; el canto, medio; debajo, oscuro. Vetas más largas, menos y de grueso distinto.

La consola, las gaviotas, la cámara y los `tiempos` no cambian. El muelle sigue por debajo de la zona del texto (x 80 a 1200, y 160 a 520).

## Aceptación

- [x] A 1080p, en `cierre` 40, 92 y 117, los cinco fallos de arriba ya no se ven.
- [ ] La veta no parpadea ni hace aguas entre fotogramas seguidos (cámara en movimiento). Medido solo en 40 a 43, en `previo`: diferencia media de 5,11 a 5,13, antes de la tarea 5,45; falta verlo entero en el Previo.
- [x] `entrada`, sin cambios: 5, 37 y 60, los mismos píxeles.
- [x] Un fotograma depende solo de `n`; check en verde.
- [ ] Previo de `cierre` visto y aprobado por la persona.

## Segunda vuelta

Mirado en `cierre` 40 a 1080p, junto a fotos de muelles de Wikimedia Commons (solo para mirar):

1. **Vetas:** las testas llevan remolinos grandes y negros, casi iguales, que parecen un dibujo infantil. Van finas: anillos parciales y grietas, distintas en cada tabla.
2. **Color:** el muelle es gris al lado de una torre ocre. Pasa a madera gastada, un pardo grisáceo que case con la piedra sin igualarla.
3. **Aspas:** parecen palitos y se comen la vista. Menos y con más cuerpo, o solo en algunos tramos, con pilotes más gruesos.
4. **Piso:** no se ve que se pueda andar por él: se ve algo más de tablero, con las juntas hacia el fondo.
5. **Contraste:** blanco y negro por igual en todas partes. Luz arriba, medios en los cantos y sombra debajo, para que destaque la consola.
6. **Agua:** la espuma de los pilotes se ve poco y falta su reflejo o sombra.

**Hecho (2026-12-27):**

- **Vetas:** la testa lleva anillos finos a trozos, de un corazón que cae casi siempre fuera, y alguna grieta. Fuera los clavos de la testa: parecían ojos.
- **Color:** `madera` y `madera_sombra` en `dia.py`, un pardo más gris que la piedra; de noche, gris azulado.
- **Aspas:** fuera. Solo un pilote de cada dos lleva dos tornapuntas, gruesas; los pilotes pasan de 0,17 a 0,23 de radio, y hay 4 por lado en vez de 5.
- **Piso:** baja de 0,95 a 0,80 y va de -8,0 a -2,2 de fondo (antes, de -7,2 a -5,2): en la lámina, de unos 7 px de alto a unos 22.
- **Contraste:** piso claro, testa media, larguero y lo de detrás oscuros; el rayado solo sale donde falta luz.
- **Agua:** espuma más ancha en anillos, la sombra del muelle y el reflejo de cada pilote, roto en trazos (atributo `sombra` de `mar.py`).

Parpadeo, medido en `previo`, 40 a 45, sobre el muelle (400 × 78 px desde 0, 462): diferencia media entre fotogramas seguidos de 2,85 a 2,95; antes, de 4,64 a 4,70.
`entrada` 37 en `estable`: los mismos píxeles.

- [x] Los seis puntos, vistos en `cierre` 40 y 117 a 1080p junto a las fotos.
- [x] La persona da el sí a la fija (2026-12-27).
