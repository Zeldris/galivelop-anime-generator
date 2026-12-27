# GVAG-41: el agua que hace el corte, con calidad

**Related:** GVAG-5, GVAG-6, GVAG-40

**Objetivo:** rehacer la ola de la transición de `entrada` y `cierre`. La persona, al ver los Previos (2026-12-27): «el agua que hace el corte no me gusta», «necesita más calidad,
no un dibujo así cutre». Del `cierre`, todo lo demás está «perfecto».

**Estado:** hecha; falta la revisión del código, juntarla con GVAG-42 y el sí de la persona.

## Qué falla hoy

1. Tres filas de garras pequeñas, casi iguales y en hilera: se lee como un estampado, no como una ola.
2. El cuerpo es un relleno de rayas verticales onduladas: sin volumen, ni luz, ni agua que se mueva.
3. La espuma son manchas blancas de borde duro y las gotas, óvalos con contorno celeste.
4. El borde del vídeo es una franja recta de espuma recortada.

## Qué se hace

Una ola grande con volumen de verdad (malla 3D, no lámina con rayas): labio que rompe, cara con luz que la atraviesa cerca de la cresta, tonos del agua de día de GVAG-40, espuma con
capas y encaje, y rocío fino de tamaños distintos. A la altura de la torre y el muelle, y del mismo mundo que ellos.

## Cómo se hizo

- `borde.py` (biblioteca estándar) dice por dónde va la ola, cuánto ha roto y dónde está la frontera entre la Escena y el vídeo. La frontera solo cruza mientras la ola tapa el
  cuadro entero, así que quedan uno a cada lado.
- `ola.py` mueve tres mallas: el agua con su labio que se enrosca, un rodillo de espuma y, encima, borbotones con bolas sobre bolas que ruedan con él. Por la cola, los menudos se
  sueltan. El pie de la espuma se extiende hacia quien mira para que por debajo no asome lo de detrás.
- `tinta.py` los pinta por pasos de `dia.TONOS`: luz a través del agua junto a la cresta, línea grabada en el tubo, encaje, y jirones en el filo de cada borbotón. El canto celeste
  es otra malla, un poco mayor y por detrás de todo.
- Sin descargas ni referencias de terceros: la forma sale de cuentas propias.

## Medidas (2026-12-27)

- 1080p en `estable`, segundos por fotograma con ola: antes, de 2,1 a 3,6; ahora, de 4,6 a 7,7. Los demás no cambian.
- `cierre` 24 a 179 en Previo, contra el que vio la persona: los 156, idénticos. Un fotograma suelto y el mismo dentro de la tanda, idénticos.
- Tramo de 36 fotogramas (`entrada` de 150): mirado seguido, sin saltos. Fue con la ola de un ajuste antes, sin el pie extendido; las pruebas de `borde.py` cubren otros largos.
- Queda a la vista: en uno o dos fotogramas de la salida asoma una rendija de pocos píxeles al pie del cuadro.

## Aceptación

- [x] Los cuatro fallos ya no se ven, a 1080p, en al menos cuatro momentos de la ola de cada Plano.
- [x] Sigue cubriendo el cuadro entero en algún fotograma, sin dejar ver un corte, y destapa el vídeo donde toca. El canto se puede teñir y la máscara sigue siendo posible (por
  construcción; no se ha sacado todavía ninguna).
- [x] `cierre` 24 a 179, los mismos píxeles que antes: la persona lo da por perfecto.
- [x] Vale con cualquier largo del tramo de la ola, no solo 24 fotogramas.
- [x] Fotogramas seguidos sin parpadeo ni saltos. Segundos por fotograma, antes y después.
- [ ] La persona da el sí a los Previos nuevos.
