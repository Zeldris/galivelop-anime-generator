# GVAG-3: órdenes propias

**Objetivo:** sacar un fotograma suelto, un Previo o un Render con una orden, sin perder lo hecho si se corta y sin saltarse los síes de la persona.

**Estado:** hecha (2026-12-25, PR 5).

## Órdenes

`bin/gvag <orden>`; el Plano se nombra `<escena>/<plano>`, por ejemplo `faro/entrada`. Python 3 sin dependencias. Sin `--nivel`, es `alto`.

| Orden | Qué hace |
|---|---|
| `fotograma <plano> <n>... [--nivel estable]` | Saca los fotogramas `n` en ese Nivel. En `estable` y `alto`, sin los dos síes, 5 por Serie como mucho y nunca el Plano entero (salvo que tenga uno) |
| `previo <plano>` | Todos los fotogramas en Nivel `previo` y un vídeo ligero |
| `render <plano> [--nivel estable]` | Todos los fotogramas y un vídeo ligero. Se niega sin los dos síes |
| `aprobar <plano> previo` · `aprobar <plano> fotograma <n> [--nivel estable]` | Apunta el sí **de la persona** y dice a qué vídeo o fotograma; el agente no lo escribe por ella. El del Previo pide también su vídeo |
| `estado [<plano>]` | Hechos y pendientes, segundos por fotograma, tiempo que falta y síes |
| `limpiar [--borrar <código>]` | Enseña lo que sobra y cuánto ocupa; solo borra con el código de esa misma lista |

## Contrato de una Escena

`escenas/<escena>/escena.py`, que corre dentro de Blender, y `escenas/<escena>/planos.json`:

- `planos.json`: `{"<plano>": {"frames", "fps", "size": [ancho, alto], "background": "opaque"|"transparent", "semilla", "tiempos": {…}}}`. `tiempos` es libre: lo lee la Escena.
- `montar(plano, nivel)`: deja la Escena hecha, con su cámara. `fotograma(n)`, opcional: se llama antes de cada fotograma, después de `frame_set(n)`.
- Un fotograma depende solo de `n`, nunca de los anteriores: si no, reanudar cambiaría la imagen.
- Tamaño, fps, muestras, formato y transparencia los pone `gvag`, no la Escena.

## Decisiones

1. **La Serie es la unidad en disco:** `<salida>/planos/<escena>/<plano>/<nivel>-<huella>/0000.png…`. La huella sale del código de la Escena, la entrada
   del Plano, el Nivel, el Motor y el guion que corre dentro de Blender. Si algo de eso cambia, es otra Serie: nunca se mezclan fotogramas de dos versiones.
   No cuentan como Escena, ni para la huella ni para la copia: archivos y carpetas ocultos, `*.blend1` a `*.blend32`, `*~` y `*.parcial`.
2. **Se renderiza una copia** de la Escena guardada en la Serie, no el archivo de trabajo: editar a media noche no estropea el Render en marcha.
   Al reanudar se comprueba que la copia sigue siendo la de esa huella; si no, y ya hay fotogramas, la orden para y lo dice.
3. **Tandas por tiempo** (300 s): cada una es un proceso de Blender con su turno de `gvrun hold gpu`, que se suelta al acabar para que entren otros repos.
   Una tanda sin ningún fotograma nuevo para la orden con el motivo; no reintenta sin fin.
4. **Un fotograma está hecho cuando existe con su nombre final:** se escribe aparte y se renombra. Al reanudar se comprueba que el PNG acaba bien.
5. **Un fotograma suelto entra en la misma Serie que el Render** de su Nivel, y este no lo repite: GVAG-1 comprobó que salen iguales.
6. **Los síes** van en `escenas/<escena>/aprobado.json`, en git. El del Previo vale mientras no cambie la entrada del Plano; el del fotograma, mientras no
   cambie la huella y para su Nivel. Cambiar el movimiento en el código sin tocar los tiempos no invalida el Previo: eso lo vigila quien lleva la Escena.
7. **Configuración local** en `~/.config/galivelop-anime/config.json` (`GVAG_CONFIG` la cambia): `salida`, `montaje`, `blender`, `usuario_blender`. Con `montaje`
   que no está montado, ninguna orden escribe nada: si no, llenaría el disco interno.
8. **Motor fijado** en `gvag/motor.json` (versión y controlador gráfico); si el instalado es otro, o la GPU real no es la que toca, falla.
9. **Limpiar toca solo Series propias** (con su `serie.json`), viejas y sin sí de la persona, y nunca una en uso. Tampoco
   las de un Plano que no está en la rama, ni las que tengan dentro algo que `gvag` no escribe. Lo demás lo enseña como ajeno.
   `aprobar` deja el sí también en la Serie (`si.json`), porque `aprobado.json` es de una rama y la salida es de todas. Esa marca no
   caduca: una Serie que tuvo el sí no la borra ninguna orden; si ya no hace falta, la borra la persona a mano.

**Niveles** (`gvag/niveles.json`): `previo`, mitad de tamaño y 8 muestras; `estable`, tamaño entero y 16; `alto`, tamaño entero y 32.

## Fuera

Capas, Ficha y comprobación de repetidos (GVAG-7); Medidas (GVAG-10); cola que sobrevive a un reinicio (GVAG-33).

## Aceptación

- [x] Cortar un Render a la mitad y repetir la orden da los mismos píxeles que hacerlo de un tirón, con Blender de verdad.
- [x] `render` sin los síes, o con uno caducado, se niega y dice cuál falta.
- [x] Sin la tarjeta montada no se crea ni una carpeta.
- [x] `limpiar` sin código no borra; con un código de otra lista, tampoco; no toca lo ajeno, lo aprobado ni lo que está en uso.
- [x] Segundos por fotograma de cada Nivel, medidos.
- [x] Los tests corren en el check y en el CI sin Blender ni GPU; lo que piden Blender y la GPU se comprueba en la máquina y se apunta aquí.

## Comprobado en la máquina (2026-12-25)

Con Blender 5.2.6, EEVEE y Vulkan, sobre `prueba/cubo` (12 fotogramas, 640×360, las 12 imágenes distintas):

- Un Render en `alto` cortado con SIGTERM a los 5 fotogramas y repetido da los mismos píxeles que otro hecho de un tirón. Cada fotograma se
  renderizó una vez y tras el corte no quedó ningún Blender en marcha.
- Segundos por fotograma, media (mínimo a máximo), sin contar el arranque de Blender y con la máquina ocupada en otras cosas:

| Nivel | Fotogramas | Segundos |
|---|---|---|
| `previo` | 12 | 0,27 (0,07 a 0,53) |
| `estable` | 3 | 0,41 (0,25 a 0,51) |
| `alto` | 12 | 0,48 (0,28 a 0,71) |

Es un cubo a 640×360: no sirven para prever un Plano a 1080p. Esas cifras saldrán con el faro (GVAG-5).

La revisión encontró 16 fallos (uno grave: `limpiar` borraba lo aprobado en otra rama); arreglados los 16.
