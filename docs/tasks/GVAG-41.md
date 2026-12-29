# GVAG-41: el agua que hace el corte, con calidad

**Related:** GVAG-5, GVAG-6, GVAG-40

**Objetivo:** rehacer la ola de la transición de `entrada` y `cierre`. La persona, al ver los Previos (2026-12-27): «el agua que hace el corte no me gusta», «necesita más calidad,
no un dibujo así cutre». Del `cierre`, todo lo demás está «perfecto».

**Estado:** hecha (la persona, 2026-12-29, Q-52). Antes: hecha, junta con GVAG-42 y revisada. La persona dio el sí a los Previos; la revisión alargó después la salida de la ola y falta que vea ese final.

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
- `ola.py` mueve tres mallas: el agua con su labio que se enrosca y se rompe en flecos y gotas, un rodillo de espuma con masas grandes (luz de un lado, sombra en los huecos) y, encima, borbotones con bolas sobre bolas que ruedan con él. Por la cola, los menudos se
  sueltan. El pie de la espuma se extiende hacia quien mira para que por debajo no asome lo de detrás.
- `tinta.py` los pinta por pasos de `dia.TONOS`: luz a través del agua junto a la cresta, línea grabada en el tubo, encaje, y jirones en el filo de cada borbotón. El canto celeste
  es otra malla, un poco mayor y por detrás de todo.
- Sin descargas ni referencias de terceros: la forma sale de cuentas propias.

## Medidas (2026-12-27, código final, con el haz de GVAG-42 dentro)

- 1080p en `estable`, segundos por fotograma con ola: antes, de 2,1 a 3,6; ahora, de 5,5 a 8,9 (`entrada` 124, 130, 135 y 144; `cierre` 8, 13, 17 y 21, con la GPU compartida).
  Sin ola: 3,8 (`entrada` 45) y 3,1 (`cierre` 90).
- Previos contra los que aprobó la persona: cambian `entrada` 134 a 149 y `cierre` 13 a 23, el final de la ola; el resto, idénticos (PSNR infinito).
- Al acabar, la ola sale entera: `entrada` 149 queda del todo en el color del hueco del vídeo y en `cierre` 23 no se ve espuma.
- Al pie, la rendija de la salida está cerrada; `test_por_debajo_de_la_espuma_no_asoma_nada` lo comprueba con tramos de muchos largos, sobre las cuentas de `borde.py`.

## Aceptación

- [x] Los cuatro fallos ya no se ven, a 1080p, en al menos cuatro momentos de la ola de cada Plano (`entrada` 124, 130, 135 y 144; `cierre` 8, 13, 17 y 21).
- [x] Sigue cubriendo el cuadro entero en algún fotograma, sin dejar ver un corte, y destapa el vídeo donde toca. El canto se puede teñir y la máscara sigue siendo posible (por
  construcción; no se ha sacado todavía ninguna).
- [x] `cierre` 24 a 179, los mismos píxeles que en el Previo aprobado: la persona lo da por perfecto.
- [x] Vale con cualquier largo del tramo de la ola, no solo 24 fotogramas.
- [x] Fotogramas seguidos sin parpadeo ni saltos. Segundos por fotograma, antes y después.
- [x] La persona da el sí a los Previos nuevos.
- [ ] La persona ve el final de la ola que cambió la revisión (`entrada` 134 a 149; `cierre` 13 a 23).
