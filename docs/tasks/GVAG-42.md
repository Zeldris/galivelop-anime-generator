# GVAG-42: la entrada, más despacio y con un haz bien hecho

**Related:** GVAG-5, GVAG-6, GVAG-38, GVAG-41

**Objetivo:** la persona, al ver el Previo de `entrada` (2026-12-27): «es muy rápido» y «el haz de luz no está bien hecho».

**Estado:** en marcha.

## Qué falla hoy

1. El haz solo se ve del fotograma 21 al 35, medio segundo: aparece y desaparece de golpe, porque la cúpula y la galería lo recortan entero.
2. Es una cuña de color plano con bordes de recorte: no parece luz en el aire, y apenas alumbra el agua.
3. Todo pasa en 3,2 s: encendido, barrido, nombre y ola.

## Qué se hace

- **Haz:** luz en el aire, con núcleo claro, bordes que se deshacen, pérdida con la distancia y luz que se nota en mar, rocas y torre. Entra y sale con suavidad y se ve durante todo el
  barrido. Sigue sin atravesar la piedra.
- **Ritmo:** `entrada` pasa a 5 s (150 fotogramas). Es una propuesta de la sesión, no una decisión de la persona: P-m0jhh7 pide 3,2 s y su sonido ya está hecho, así que alargarla
  obliga a `galivelop-video-generator` a rehacerlo. Los tiempos son datos: volver a 96 es cambiar `planos.json`. No se le avisa hasta que la persona vea el Previo.

## Aceptación

- [ ] El haz se ve sin interrupciones durante el barrido, sin aparecer ni desaparecer de golpe, y a 1080p no parece un recorte.
- [ ] La zona del texto (x 640-1800, y 270-870) queda barrida y luego lisa y oscura, con al menos 1 s quieta antes de la ola.
- [ ] `cierre`, los mismos píxeles que antes, con su haz: la persona lo da por perfecto.
- [ ] Fotogramas seguidos sin parpadeo. Segundos por fotograma, antes y después.
- [ ] La persona da el sí al Previo nuevo, también a los 5 s.
