# GVAG-5: Escena del faro

**Objetivo:** una sola Escena, `escenas/faro/`, de la que salen los dos Planos de P-m0jhh7 (`gvsd show P-m0jhh7`), con el aspecto de grabado que eligió la
persona (D-18) y los tiempos como datos. Aquí se construye y se mide; el Visionado de la persona es GVAG-6, y las capas en PNG, GVAG-7.

**Estado:** hecha (la persona, 2026-12-29, Q-52). Antes: hechas las 4 partes y medida. En el Visionado (GVAG-6), la persona pide otro muelle (GVAG-37) y otro faro (GVAG-38).

## Partes, en este orden

1. **Entrada sin ola:** los módulos de abajo salvo `ola.py`, `dia.py` y `muelle.py`; torre, rocas, mar, haz, linterna y cámara de `faro/entrada`.
2. **Ola:** `ola.py`, para los dos Planos.
3. **Cierre:** `dia.py`, lo que cambia del día a la noche en los demás, y `muelle.py`; `faro/cierre`.
   - [x] Hallazgos F, G y H de la revisión de la parte 1: las cuentas de la cámara, en `optica.py` y con tests sin Blender; la vertical sale de
     `LINTERNA` por toma; `cierre`, en `planos.json`.
   - [x] El día y el anochecer, en `dia.py`.
   - [x] El muelle con la consola y las tres gaviotas, en `muelle.py` y `vuelo.py`.
4. **Medir:** el Previo entero de los dos Planos y las cifras a 1080p de los tres Niveles, en esta ficha.

## Archivos de `escenas/faro/`

| Archivo | Qué tiene |
|---|---|
| `planos.json` | `entrada` y `cierre`, a 30 fps, 1920×1080, `opaque`, semilla 7 |
| `tiempos.py` | De `tiempos` y `n` saca los valores del fotograma. **Solo biblioteca estándar**, para probarlo en el check sin Blender |
| `borde.py` | Por dónde va la ola y qué forma tiene, en alturas de ola, y por dónde va la frontera con el vídeo. **Solo biblioteca estándar**, como `tiempos.py` |
| `dia.py` | Los colores, el sol y la luz de ambiente según `noche`. **Solo biblioteca estándar**, como `tiempos.py` |
| `optica.py` | Las cuentas de la cámara: horizonte, desvío de la lente, rayos y cono del haz. **Solo biblioteca estándar**, como `tiempos.py` |
| `vuelo.py` | Por dónde va cada gaviota y cómo bate las alas, en píxeles. **Solo biblioteca estándar**, como `tiempos.py` |
| `tinta.py` | Los materiales de grabado, y el canto y el hueco del vídeo de la ola (`OLA`); los tonos de su agua y su espuma están en `dia.TONOS` |
| `torre.py`, `mar.py`, `haz.py`, `ola.py`, `muelle.py` | Torre y rocas; mar y espuma; haz, halo y foco; ola de la transición; muelle, consola y gaviotas |
| `escena.py` | `montar` y `fotograma(n)`: cámara, luces y cielo, y pone lo que da `tiempos.py` |

Se parte de `prototypes/gvag-4-aspecto/entrada.py` (rama `spike/gvag-4-aspecto`): se copia lo que vale del aspecto `grabado`; lo realista, no.

## `tiempos` de cada Plano

Fotogramas, los dos extremos incluidos. Los ángulos, en pantalla: 0° es la derecha, en sentido horario; `medio` es la mitad de la abertura del haz.

| Clave | `cierre` |
|---|---|
| `toma` | `"cierre"` |
| `linterna` (se enciende) | [78, 96] |
| `barrido` | [87, 128] |
| `haz` | de 205 a 124, `medio` 6 |
| `apaga` (el haz) | [147, 168] |
| `ola` | [0, 23] |
| `anochece` | [78, 110] |
| `gaviotas` (60 fotogramas o más) | [12, 85] |

Las cifras de `entrada` ya no van aquí: están en `escenas/faro/planos.json`, y su haz, que ahora gira (clave `baja`), en GVAG-42.

Un cierre de 8 s tiene que salir cambiando solo `frames` y estas cifras.

## Decisiones

1. **El haz sale entero de la zona del texto** al acabar el barrido (72° en `entrada`, como en la pieza 2D, y 124° en `cierre`, más abajo que en ella): así en el fotograma 49 y en el 128 ya ha salido entero de la zona del texto. Tras el barrido, deriva
   muy despacio y sin volver a entrar. Desde GVAG-38, los ángulos son los mismos, pero el haz deja de verse antes: solo sale por el cristal (no hay haz
   en `entrada` 36 a 95 ni en `cierre` 115 a 167).
2. **El haz es una luz de verdad:** su eje en 3D sale del ángulo en pantalla, con la cámara de ese fotograma, inclinado hacia quien mira. Desde GVAG-38 (ver «El haz») la galería lo tapa al bajar y ya no llega a alumbrar roca ni espuma, y el agua apenas.
3. **La linterna se queda fija en pantalla,** en (321, 270) y (1446, 236): los rótulos no se mueven. La cámara se desplaza despacio de lado y el volumen se nota en
   cómo se separan torre, rocas y fondo.
4. **La ola es una sola, grande, y cruza de lado** (GVAG-41). En `cierre` va de izquierda a derecha, de día, y al pasar deja la Escena; en `entrada` es la misma en espejo y de
   noche, y deja el vídeo. Mientras tapa el cuadro entero, y solo entonces, `borde.frontera` cruza por detrás: nunca se ve el corte. El hueco del vídeo se pinta liso, `#cfd8dd`.
5. **Día y noche con el mismo material:** la línea aparece donde falta luz, así que el día es más luz, cielo de papel y contorno de tinta. El anochecer mueve el
   sol y cambia los colores; nunca funde dos imágenes.
6. **Capas preparadas:** cada objeto cuelga de una colección `fondo`, `haz` u `ola`. Los tonos de su agua y su espuma están en `dia.TONOS`; en `tinta.OLA`, el canto y el hueco del vídeo: teñirla es cambiar `canto`.
7. **El cielo del cierre en el fotograma 87:** el Encargo lo pide oscuro ahí, pero anochece del 78 al 110. Se cumple cuando importa: el haz llega al texto hacia
   el 100, y ahí ya es oscuro. Se le dice a vídeo con el Previo.

## Fuera

Capas en PNG, máscara de la ola y Ficha (GVAG-7); vertical, cuadrado y cierre de 8 s (GVAG-13); texto, logotipo y fundido final a negro (los pone vídeo).

## Aceptación

- [x] `tests/test_faro.py`, sin Blender: en el fotograma 49 de `entrada` el haz ha pasado entero la zona (x 640 a 1800, y 270 a 870); en el 117 de `cierre` su borde
      de delante ha pasado el enlace (x 80 a 1200, y 372 a 520) y en el 128 el haz está fuera de su zona; la ola solo existe en su tramo y en él pasa por
      cuadro lleno; ningún valor da un salto entre fotogramas seguidos; un cierre de 240 fotogramas con otras cifras vale.
- [x] Un fotograma depende solo de `n`: sacado suelto y dentro de una tanda, los mismos píxeles.
- [x] Zona del texto lisa y oscura, sin el haz: luz de 40 o menos (de 255) en `entrada` 50 a 71 y en `cierre` 110 a 179; de 70 o menos en el 100 del `cierre`.
- [x] El faro se reconoce como el de GVAG-4 en los dos Planos; el haz aclara roca, agua y espuma; el mar se mueve en calma y sin parpadeo. Sustituido en
      parte por GVAG-38: el faro es la Torre de Hércules y el haz, que sale solo por el cristal, ya no aclara roca ni espuma, y el agua apenas.
- [x] El fotograma 0 de `entrada` se entiende. Sin texto, logotipos ni marcas, tampoco en la consola.
- [x] Segundos por fotograma a 1080p de cada Nivel y Plano.

## Medido

**Parte 1, `entrada` sin ola** (2026-12-25; las casillas de arriba esperan a los dos Planos):

- Zona del texto, fotogramas 50 a 71 en `previo`: luz máxima 22 y media 21, de 255.
- El borde del haz cae en su píxel: fotograma 60 en `alto`, fila 700, columna 543, la calculada con 69,14° ± 6,5°.
- Los fotogramas 37 y 60 en `previo`, sacados sueltos y en la tanda de 96: los mismos píxeles (los PNG difieren en la fecha que guarda Blender).
- Segundos por fotograma, mediana (mínimo a máximo), con la máquina ocupada y sin el primero de cada tanda: `previo` 0,92 (0,59 a 1,33) en 95;
  `estable` 1,96 (1,65 a 2,95) en 3; `alto` 2,78 (2,71 a 2,78) en 2. El primero con los sombreadores sin preparar tarda unos 9 s.
- `medio` es la mitad de la abertura **en pantalla**. En la fija de GVAG-4 los 6,5° eran del cono en 3D, unos 8,7° en pantalla; por eso `entrada` lleva 8,5 y no 6,5.
  Las cifras de arriba son de antes de ensancharlo.
- A lo lejos el mar es un tono liso: allí los trazos miden menos de un píxel y chispeaban.

**Parte 2, la ola** (2026-12-25; la bajada, con un `cierre` provisional sin subir, aún de noche y con la linterna en su altura de `entrada`):

- `entrada`: la cresta asoma en el fotograma 75 y ha salido por arriba en el 80; la ola llena el cuadro sola del 80 al 87; el encaje se ve del 88 al 92 y
  del 93 al 95 es todo vídeo. Los tres primeros y los tres últimos del tramo son el arranque y la llegada, fuera del cuadro.
- `cierre`: del 0 al 2, todo vídeo; la Escena queda libre en el 21.
- El hueco sale en `#cfd8dd` con ±1 por canal, por el tramado de Blender.
- Los fotogramas 76 y 90 en `previo`, sueltos y en la tanda de 96: los mismos píxeles. Del 0 al 71 solo cambia el mar, por su semilla nueva (mirado en el
  5, el 49 y el 60). Zona del texto, del 50 al 71: luz máxima 22.
- Segundos por fotograma, con la máquina ocupada: `alto`, 2,3 sin ola (71) y 3,5, 6,3 y 4,3 con ella (76, 84 y 90); `previo`, mediana 0,88 sin y 1,26 con.
  Con el cuadro lleno se sigue calculando la Escena de detrás, que no se ve.

**Parte 3, `optica.py`** (2026-12-26; `previo`, 960×540; el día aún no está):

- `entrada`, antes y después, fotogramas 5, 37, 60 y 84: iguales salvo redondeo; cambian 67, 193, 137 y 0 píxeles de 518 400, todos en un solo nivel de 255.
- `cierre`, fotogramas 8, 60, 100, 117 y 179, mirados: la linterna sale en (1446, 236), el agua llega al borde de abajo y el haz del 117 cae en el agua.

**Parte 3, el día y el anochecer** (2026-12-26; `previo`; sin mirar en `estable`, en `alto` ni en movimiento):

- `cierre`, mirados 14 fotogramas del 24 al 150: día hasta el 77, noche desde el 110 y, en medio, azules, sin gris plano. El contorno cruza el tono del
  cielo hacia el 92 arriba y el 94 abajo, nunca en los dos a la vez.
- Zona del texto sin el haz, luz máxima y media: 61 y 46 en el 100; 22 y 21 en el 110 y el 150.
- `entrada` 5, 37 y 84, y `cierre` 110 y 150: los mismos píxeles que antes del cambio.
- De día, la cara en sombra de la roca de detrás de la torre sale casi negra; se aclara con `AMBIENTE`, en `dia.py`. Se decide al ver el Previo.

**Parte 3, el muelle, la consola y las gaviotas** (2026-12-26; `previo`; sin mirar en `estable`, en `alto` ni en movimiento):

- `cierre`, mirados 13 fotogramas del 18 al 150: consola y muelle se reconocen de día y de noche; las gaviotas salen por arriba antes de la torre.
- Calculado con la geometría, a 1080p: envergaduras a la vista de 139 a 167, de 119 a 143 y de 95 a 114 px; entre dos gaviotas quedan siempre 53 px
  o más, descontadas las medias envergaduras.
- `entrada` 5, 37 y 84: los mismos píxeles que antes del cambio.

**Parte 4, el Previo entero de los dos Planos** (2026-12-26; 96 y 180 fotogramas a 960×540; mirado en tiras de fotogramas, no reproducido):

- Las gaviotas aletean y planean sin saltos ni tocarse; el día pasa a noche de forma continua, por azules; el haz sale entero de la zona del texto.
- Cambio medio entre fotogramas seguidos (de 255): zona del texto de `entrada` tras el barrido, 0,0; cielo del `cierre` desde el 126, 0,1 o menos;
  torre en calma, 0,7 o menos. Sin parpadeo a la vista.
- La ola no destella a cuadro completo: su luz media sube seguida de 47 a 97 y a 200. Por cuartos de pantalla oscila entre 70 y 117 al pasar las crestas;
  no es una prueba formal de destellos.
- Segundos por fotograma en `previo`, con la máquina ocupada (otro repo usaba la GPU): mediana 1,95 (1,31 a 3,69) en `entrada` y 1,72 (0,72 a 3,00) en
  `cierre`. Más lento que el 0,92 de la parte 1; no se sabe cuánto es de la Escena y cuánto de la máquina.

**Parte 4, a 1080p** (2026-12-26; 5 fotogramas sueltos por Plano y Nivel: 20, 60, 76, 84 y 90 de `entrada`; 10, 40, 92, 117 y 150 de `cierre`; con la
máquina ocupada):

| Segundos por fotograma: mediana (mínimo a máximo) | `entrada` | `cierre` |
|---|---|---|
| `estable` | 3,3 (2,7 a 5,1) | 2,9 (2,5 a 4,8) |
| `alto` | 4,3 (3,8 a 8,2) | 3,7 (3,2 a 9,2) |

- Los máximos son los fotogramas con el cuadro lleno de ola (84 y 10). Render entero de los dos Planos, calculado con estas cifras: unos 15 minutos en `estable` y
  unos 20 en `alto`, sin contar la espera de la GPU.
- `estable` y `alto` no se distinguen a simple vista: PSNR de 49 a 60 dB en los 10 fotogramas. Para el Render basta `estable`.
- El fotograma 92 de `cierre` en `previo`, suelto y en la tanda de 180: los mismos píxeles.
- Zona del texto en el Previo, luz máxima: 22 en `entrada` del 50 al 71 y en `cierre` del 124 al 179; 61 en el 100. Del 110 al 123 la cruza el haz (88 a 122).
- Para el Visionado: de día la roca de detrás de la torre sale casi negra también a 1080p; y con el haz bajo (60 de `entrada`, 150 de `cierre`) la luz
  parece nacer en la galería y no en la linterna.

**Visionado (GVAG-6)** (2026-12-26): la persona da el sí al Previo, pide aclarar la roca y deja el haz bajo como está.

- De día, `AMBIENTE` pasa de 0,2 a 0,42 y el sol (`FUERZA`) de 3,7 a 2,9: la sombra de la roca coge trazos y las rocas al sol conservan los suyos. Subir solo
  el ambiente las dejaba lisas. Mirado en el fotograma 40 de `cierre` en `previo`; la noche no cambia.
