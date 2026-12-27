# GVAG-8: taller, hoja de imágenes y zona del texto

**Related:** GVAG-3, GVAG-5, GVAG-10, GVAG-38, GVAG-42.

**Objetivo:** guiones propios, con tests, a partir de lo que sirva de `scenario-labs/skills` y `EL4CTEO/blender-skills`.

**Estado:** en marcha (2026-12-27).

## Lo leído

Los tres guiones, enteros y sin ejecutar nada (2026-12-27). Sin red, `subprocess`, `exec` ni lectura del entorno.

| Guion | Commit · licencia | Decisión |
|---|---|---|
| `bx_review.py` (`scenario-labs/skills`) | `ea5bb89c` · MIT (Scenario Inc.) | **Solo la idea** de la hoja. El suyo hace fotos de una malla en Workbench, desde varias vistas; aquí se juzgan fotogramas ya hechos |
| `camera_frame.py` (`EL4CTEO/blender-skills`) | `d26a1324` · MIT (EL4CTEO) | **Descartado.** Comprueba que el sujeto quepa en un margen, no que una zona quede libre. Solo hace `frame_set` y nuestras Escenas se mueven con `fotograma(n)`: las vería quietas |
| `render_batch.py` (`EL4CTEO/blender-skills`) | `d26a1324` · MIT (EL4CTEO) | **Descartado.** No reanuda, ni tiene huella, turno o escritura atómica; `gvag/tandas.py` sí |

No se copia código, así que `THIRD-PARTY.md` no cambia. `qa_check.py` y `loop_check.py`, para GVAG-10: solo vistos por encima.

## Órdenes

**`bin/gvag hoja <plano> [n...] [--nivel alto] [--zona]`**: una imagen con los fotogramas ya hechos, cada uno con su número. No renderiza nada.
Sin números, los reparte por todo el Plano, con el primero y el último. Con `--zona` dibuja encima las zonas del texto.

**`bin/gvag zona <plano> [--nivel alto]`**: mide la luz de cada zona del texto en cada fotograma de su tramo y dice cuáles se pasan del máximo.
Sale en rojo si se pasa alguno o si falta algún fotograma del tramo.

## Decisiones

1. **Las zonas van en `escenas/<escena>/zonas.json`, fuera de la huella**, como `planos.json` y `aprobado.json`: apuntar o cambiar una zona no
   cambia la imagen y no puede caducar los síes. En `planos.json` sí los caducaría, porque su entrada forma parte de la huella.
2. **La luz es la de `.2126 R + .7152 G + .0722 B` sobre los valores de 8 bits**, de 0 a 255, como en GVAG-4 y GVAG-5. Manda el máximo de todos los
   píxeles: una sola línea clara detrás del texto ya molesta.
3. **Solo se mide el tramo en que la zona tiene que estar quieta**: durante el barrido la cruza el haz, y es lo que se quiere.
4. **`ffmpeg` y biblioteca estándar**, con turno de CPU de `gvrun`; ni numpy ni Blender.
5. **Sin skill `gvag-`**: lo que pide criterio, mirar la hoja, ya lo cubre el Previo.

## Aceptación

- [ ] `hoja` con huecos en la Serie, con números sueltos y con fondo transparente. Pide el fotograma que falte por su número.
- [ ] `zona` en verde y en rojo, y con un tramo incompleto. Con tests que miran el motivo.
- [ ] Un `zonas.json` mal escrito se rechaza diciendo qué falla.
- [ ] Los síes de los dos Planos siguen válidos después, y `limpiar` reconoce como suyo lo que deja `hoja`.
- [ ] Probadas con los Renders aprobados de `entrada` y `cierre`, y la hoja, vista.
