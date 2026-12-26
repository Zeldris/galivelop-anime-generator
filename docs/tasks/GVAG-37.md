# GVAG-37: el muelle de `faro/cierre`, con más calidad

**Related:** GVAG-5, GVAG-6

**Objetivo:** que el muelle del `cierre` se vea hecho a mano y metido en el agua. Lo pide la persona al ver el Previo (2026-12-26): «el puente creo que se puede
mejorar la calidad no?».

**Estado:** hecha y fusionada en `gvag-5-faro` (`a7ca847`, 2026-12-26); falta verla en movimiento y el sí de la persona al Previo, junto con GVAG-38.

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
