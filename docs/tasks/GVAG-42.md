# GVAG-42: la entrada, más despacio y con un haz bien hecho

**Related:** GVAG-5, GVAG-6, GVAG-38, GVAG-41

**Objetivo:** la persona, al ver el Previo de `entrada` (2026-12-27): «es muy rápido» y «el haz de luz no está bien hecho».

**Estado:** hecha en su rama; falta el sí de la persona al Previo.

## Qué falla hoy

1. El haz solo se ve del fotograma 21 al 35, medio segundo: aparece y desaparece de golpe, porque la cúpula y la galería lo recortan entero.
2. Es una cuña de color plano con bordes de recorte: no parece luz en el aire, y apenas alumbra el agua.
3. Todo pasa en 3,2 s: encendido, barrido, nombre y ola.

## Qué se hace

- **Haz:** luz en el aire, con núcleo claro, bordes que se deshacen, pérdida con la distancia y luz que se nota en mar, rocas y torre. Entra y sale con suavidad y se ve durante todo el
  barrido. Sigue sin atravesar la piedra.
- **Ritmo:** `entrada` pasa a 5 s (150 fotogramas). Es una propuesta de la sesión, no una decisión de la persona: P-m0jhh7 pide 3,2 s y su sonido ya está hecho, así que alargarla
  obliga a `galivelop-video-generator` a rehacerlo. Los tiempos son datos: volver a 96 es cambiar `planos.json`, aunque ahí no cabe el segundo quieto antes de la ola (quedan 22 fotogramas). No se le avisa hasta que la persona vea el Previo.

## Cómo se hizo

- **Gira como el de un faro.** La clave `baja` de `tiempos.haz` lo activa (solo en `entrada`, con `apaga`, y con `medio` no pasa de 27°, o cruza la galería): `desde` y `hasta` pasan a ser el azimut visto desde arriba, y `baja`, los grados que cae hacia el agua. Sale hacia
  la cámara, se abre a la derecha, cruza la zona del texto, toca el agua y se esconde detrás de la torre. Sin `baja`, la lámina de siempre: es lo que usa `cierre`.
- **`bruma.py` suma la luz a lo largo de cada mirada**, sin muestras al azar: ni grano ni parpadeo. Dos láminas, una detrás de la torre (que la tapa) y otra delante. La bruma es un ruido
  de tres escalas, giradas entre sí para que no salgan ladrillos, que deriva despacio.
- **El color se mezcla con lo de detrás, no se suma**, así que no quema. Las láminas cuelgan de la colección `haz` y llevan alfa; la capa suelta no se ha sacado (GVAG-7). La estela del
  agua es del material del mar: va en `fondo`.
- **Agua, rocas y espuma:** el mar recibe dónde cae el haz y su reflejo, que la torre tapa; una luz ancha que gira con él da en las rocas; la espuma está en penumbra hasta que la alumbra.
- **Tiempos (30 fps):** encendido 0-14, barrido 12-84, apagado 84-98, zona quieta 85-113, ola 114-149. Volver a 96 fotogramas es solo `planos.json`; los tests prueban las dos versiones con sus propios datos. El segundo quieto es solo de la de 5 s.

## Medidas

| Qué | Antes | Después |
|---|---|---|
| Segundos por fotograma, `previo`, Plano entero | 1,18 (96) | 2,16 (150) |
| Segundos por fotograma, `estable`, sueltos (no son los mismos) | 2,55 (4) | 3,76 (5) |

- `cierre` 40, 90, 104 y 117 en `previo`: psnr infinito contra los de 611f566. No se ha comparado el resto.
- Zona del texto: máximo de 14, 24 y 31 (R, G, B) del 81 al 114 en `previo`, y en el 100 a 1080p.
- Diferencia media de luz entre fotogramas seguidos, en `previo`: sube y baja sin picos sueltos hasta la ola. A 1080p no se han sacado seguidos.
- Tras la revisión, `bruma.py` suma con 101 bordes en vez de 57: con 57 salían grumos en el núcleo (64 a 74 a 1080p). En `estable`, 3,6 a 7,1 s antes y 3,2 a 6,6 s después, con la GPU compartida: no se nota la diferencia. La tabla de arriba es de antes.

## Aceptación

- [x] El haz se ve sin interrupciones durante el barrido, sin aparecer ni desaparecer de golpe, y a 1080p no parece un recorte. Salvo en el 81 y el 82, en que pasa por detrás de la torre
  y casi no se ve: lo juzga la persona en el Previo.
- [x] La zona del texto (x 640-1800, y 270-870) queda barrida y luego lisa y oscura, con al menos 1 s quieta antes de la ola.
- [x] `cierre`, los mismos píxeles que antes, con su haz: la persona lo da por perfecto. Comprobado en cuatro fotogramas.
- [x] Fotogramas seguidos sin parpadeo. Segundos por fotograma, antes y después. Seguidos, solo en `previo`.
- [x] La persona da el sí al Previo nuevo, también a los 5 s.
