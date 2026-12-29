# GVAG-7: capas, Ficha y Entrega del faro

**Related:** GVAG-3, GVAG-5, GVAG-6, GVAG-41, GVAG-42. Petición P-m0jhh7.

**Objetivo:** sacar del Render aprobado de cada Plano las capas que pide vídeo, con su Ficha y sus sumas, y comprobarlas con un script antes de entregar.

**Estado:** hecha (2026-12-27).

## Orden

`bin/gvag capas <plano> [--nivel estable]`. Pide el Render entero de esa versión y los dos síes válidos; si falta algo, se niega y dice qué. Se corta y se repite como las demás: solo saca lo que falta.

Deja en `<salida>/entregas/<escena>/<plano>/<nivel>-<huella>/`, numerado como el Plano y en PNG sRGB de 8 bits:

| Carpeta | Qué lleva | Fotogramas |
|---|---|---|
| `fondo` | La escena opaca, con la estela, el resplandor de la linterna y la luz del haz en rocas y agua; sin el cono ni la ola | todos |
| `haz` | Solo el cono de luz, con alfa recto | todos; vacío donde no hay haz |
| `ola` | La ola y su espuma, con alfa recto y sin el hueco del vídeo | los de `tiempos.ola` |
| `ola-mascara` | Blanco donde va el vídeo, negro donde va la Escena; opaca | los de `tiempos.ola` |
| `ola-borde` | Blanco en el canto celeste, para teñirlo; opaca | los de `tiempos.ola` |

Además, `video.mp4` (el del Render) y `sumas.sha256`. En git, `entregas/<escena>/<plano>.json` (Ficha) y `entregas/<escena>/<plano>.sha256` (las mismas sumas), sin ninguna ruta de la máquina.

## Decisiones

1. **No se toca nada que entre en la huella** (`escenas/faro/`, `gvag/dentro.py`, `niveles.json`, `motor.json`): caducarían los síes. Las capas salen de la copia de la Escena guardada en la Serie aprobada, con un guion aparte.
2. **Contrato con la Escena:** colecciones `fondo`, `haz` y `ola`; en `ola`, el objeto con el material `video` es el hueco, y los que llevan `canto` en el nombre, el borde. Por el nombre `hueco` no vale: la torre tiene objetos que se llaman igual.
3. **Las luces de la colección `haz` se quedan en `fondo`**, y también el `halo`: solo se ocultan las láminas del cono.
4. **El `haz` se calcula por diferencia** entre el Render aprobado y `fondo`, con el alfa más pequeño que lo explica. Así la torre lo recorta donde toca, vale para el haz que se mezcla y para el que se suma, y al montarlo sale el Render aprobado, a 1 nivel como mucho.
   **Un nivel de 8 bits de diferencia no cuenta** (se descuenta antes de dividir): junto al 0 o al 255 un solo nivel pedía un
   alfa enorme y oscuro, que sobre otro fondo se ve como motas. No quita todos los píxeles que oscurecen: a 1080p, con
   tolerancia 0 → 1, `entrada` 40 pasa de 30 a 0; `entrada` 82, de 200 a 0; `cierre` 104, de 260 a 157 (0,008 % del cuadro). El
   montaje se queda a 1 nivel como mucho en los tres. Con 2 aún quedan 98 en `cierre` 104: se deja en 1.
5. **La `ola` se ajusta a la mezcla en sRGB**, que es la de los montadores: Blender mezcla en luz lineal y sus bordes, montados en sRGB, cambiarían. Donde detrás va el vídeo se deja el alfa de Blender. `ola-borde` y lo que
   tapa la ola (`cubre`) van con el alfa de la `ola` entregada, no con el de Blender.
6. **La comprobación es parte de la orden:** sin ella en verde no se escriben la Ficha ni las sumas, ni se toca lo entregado.
   Se mezcla aparte, en `.trabajo/mezcla-<código de mezcla_capas.py>/`, y solo en verde se copia a la entrega lo que falte o
   difiera; antes se borran sus sumas, así que un corte a mitad la deja sin ellas y se repite la orden.
7. **El canto va también dentro del agua:** el material `agua` lo mezcla junto a cada roto del labio. En `ola-borde`, una mezcla
   de color cuyo segundo color es el del canto conserva su factor, sobre negro y con blanco.

## Medido en la sonda (2026-12-27, `estable`, 1080p)

- `fondo` y `haz` montados, contra el Render aprobado: iguales en `entrada` 40, 82 y 105 y en `cierre` 104 y 130. En los que no tienen haz (105 y 130), `fondo` ya es el Render.
- `ola` en `entrada` 124: montada en sRGB, el 0,60 % de los píxeles se va más de 2 niveles; en lineal, el 0,03 %.
- Segundos por fotograma: `fondo`, de 2,7 a 8,5; `ola`, de 6,9 a 8,2; máscara, de 1,8 a 3,0; borde, de 4,9 a 6,0.
- La máscara de la sonda salió vacía por el choque de nombres de la decisión 2: está sin comprobar.

## Comprobación

- Número exacto de cada capa, sin huecos ni sobrantes; 1920×1080 y 8 bits; RGBA en `haz` y `ola`.
- Sin repetidos seguidos en `fondo`. En `haz` solo valen iguales los vacíos.
- Montadas (`fondo`, `haz`, color del hueco con la máscara, `ola`) contra el Render aprobado: como mucho el 0,05 % de los píxeles a más de 2 niveles, en todos los fotogramas. Los bordes a medias de la ola sobre el vídeo llevan el alfa de Blender (decisión 5) y se comprueban como él los mezcla, en luz lineal: en sRGB se iba hasta el 0,447 % (`cierre` 8) por la cuenta, no por la capa; en lineal, el 0,040 %.
- Donde no hay cono a la vista (se apunta al sacar `fondo`), `haz` está vacío: si no, a `fondo` le falta algo del Render.
- `ola-borde` no sale vacío donde la ola se ve y no tapa todo el cuadro.
- La máscara empieza y acaba donde toca: en `entrada`, de negra a blanca; en `cierre`, de blanca a negra; y solo cambia mientras la ola tapa todo el cuadro.

Las cuentas de `mezcla_capas.py` se prueban con el numpy del Python que corre los tests o con el de Blender; sin ninguno,
`tests/test_mezcla.py` sale omitido con su motivo (en el CI).

## Aceptación

- [x] La orden se niega sin Render entero o sin los síes, y no deja nada escrito en git si la comprobación falla. Con tests.
- [x] Cortada y repetida, no rehace lo hecho.
- [x] Los síes de los dos Planos siguen válidos después.
- [x] Las capas de `entrada` (150) y `cierre` (180) pasan la comprobación: el peor, el 0,019 % (`entrada` 145) y el 0,040 % (`cierre` 8).
- [x] Vistas a 1080p: bordes limpios en `haz` y `ola` sobre un fondo distinto. Vistos `entrada` 40, 82, 126 y 145 y `cierre` 8, 18 y 104. En el `haz` de `cierre` 104, sobre un gris liso, se ven rayas de 1 píxel por el redondeo a 8 bits y unas motas casi invisibles junto a la torre.
- [x] Ficha con motor y versión, Escena, semilla, Nivel, tiempos, segundos por fotograma, origen y licencia, y medidas.
- [x] P-m0jhh7 entregada (2026-12-27, commit `043d149`), con el aviso de los 5 s de `entrada` y de que la estela va en `fondo`.
