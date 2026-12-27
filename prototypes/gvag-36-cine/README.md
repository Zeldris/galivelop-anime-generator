# La intro desde una barca, «el nombre es la costa» (GVAG-36)

Prueba para tirar: no se fusiona. Hace imágenes fijas de 1920×1080 con EEVEE y un Previo en vídeo. Nada de lo que genera o descarga va en git. La versión 1 (roca oscura, cámara de
frente) está en el commit 425f5ff.

| Archivo | Qué hace |
|---|---|
| `contornos.py` | saca los contornos del nombre con el peso 800 de la tipografía (`contornos.json`) |
| `plano.py` | las medidas del plano: sitio y giro de cada letra, punto de la I, logotipo, barca y faro; sin argumentos, dice dónde cae cada cosa en pantalla |
| `tallar.py` | talla en mármol las nueve letras, la piedra redonda con el GV grabado y cuatro bloques sueltos (`.npz`) |
| `mar.py` | oleaje por FFT en tres tamaños, rompientes y espuma, sobre un abanico centrado en la barca: vale cualquier cámara |
| `guion.py` | la línea de tiempo: de un segundo, todos los mandos; sin argumentos, comprueba continuidad (barca, mirada y haz), proa, recorrido de la luz, foco, letras, ola, gaviotas y duración, y sale en rojo si algo se pasa de sus límites (con el Python de Blender; `--todo`, tabla más fina) |
| `ola.py` | la ola del final, desde 15,17 s: una cinta con perfil propio (crece, vuelca, se rompe), sus rociones y gotas, la espuma que tapa la cámara y cómo se hunden las letras. Tiene reloj propio, de 12,2 a 15,7; `COMPAS` dice a qué ritmo corre |
| `aves.py` | las gaviotas: sus círculos y cómo escapan de la ola una a una; sin argumentos, cuándo levanta cada una, cuánto le saca a la ola y lo grande que se ve |
| `torre.py` | la Torre de Hércules del lado del faro: sus piezas, sin Blender |
| `nodos.py` | atajos para montar materiales |
| `escena.py` | monta la Escena y la renderiza; los mandos para el vídeo, en su cabecera |
| `calibra.py` | busca el color que hay que emitir para que AgX devuelva los colores exactos de la marca (versión 1) |
| `tanda.sh` | una tanda reanudable del Render final a 1920×1080 y 24 fps. **Sin probar** |
| `blender.sh`, `medir.py` | esperan memoria libre y turno de `gvrun`, abren Blender sin ventana y miden tiempo y memoria |

## Cómo se repite

1. Descarga lo que lista `LICENCIAS.md` en una carpeta, `GVAG_DATOS`, con un directorio por nombre, y reduce los `*_4k` a `*_2k` con ffmpeg.
2. De cada `marble_*` con relieve, sus alturas en crudo:
   `ffmpeg -i marble_cliff_06_disp_2k.png -vf scale=1024:1024 -f rawvideo -pix_fmt gray16le alturas_1k.raw`.
3. `GVAG_PROC=3 python3 tallar.py $GVAG_DATOS piedras.npz 0.3`, con el Python que trae Blender (tiene numpy). Se talla una vez; con un cuarto argumento
   (`39`, en hexadecimal) solo se rehacen esas piezas. No a la vez que un Render.
4. `GVAG_OUT=… GVAG_DATOS=… GVAG_ROCAS=piedras.npz ./blender.sh fija 900 escena.py --scale 100 --samples 128`.
5. Una letra a medio salir, con el agua cayendo: añade a lo anterior
   `--alturas 1,1,.55,0,0,0,0,0,0,0 --agua .5,.65,1,0,0,0,0,0,0,0 --mira 2 --todo 0.12 --dia 0.45 --abre 15`. El GV sin color: `--logo piedra`.
6. El Previo entero, del faro a la espuma, en un solo proceso (los fotogramas que ya estén no se repiten, así que tras un corte basta con lanzarlo otra vez):
   `./blender.sh previo 5400 escena.py --serie 0,22.3333,12 --scale 33.3334 --samples 28`. Un ensayo barato, unos 3,5 s por fotograma: `--serie 0,22.3333,2 --scale 17 --samples 8 --sin trazado,brillo,foco`;
   segundos sueltos, siempre de menor a mayor: `--guion 1.6,7,12` (la ola, una vez creada, se queda en la escena).
7. El vídeo: `ffmpeg -framerate 12 -i previo_%04d.png -c:v libx264 -crf 16 -pix_fmt yuv420p previo-v5.mp4`.
8. La ola: `./blender.sh ola 5400 escena.py --serie 15,22.3333,12 --scale 33.3334 --samples 28`. Un ensayo de su forma:
   `--guion 16,17,18,19,19.5,20,20.5 --scale 17 --samples 8 --sin volumen,trazado,brillo,foco`. La bruma de la ola se gradúa con `OLA_BRUMA` (0,05).

## Cómo está hecho el principio

- **Un solo plano:** la barca va siempre por la misma recta hacia el faro, de 114 a 69 m, y acaba en el sitio del encuadre final. La proa no deja de apuntarle; gira la cabeza (`_giro`).
- **La luz** gira a 45°/s, a paso de faro. A 3,75 s nos da de lleno, pasa de largo por la izquierda, frena y a 7,17 s se para en el punto del agua del que sale la G a 7,58.
- **El deslumbre** (`destello()`): luz sumada a todo el cuadro, más exposición, más desenfoque de la imagen entera (`BORRA`, en el compositor). La luz se va antes que el desenfoque.
- Las letras que el haz ya ha pasado las alumbra otro foco tenue (`RASTRO`).

## Cómo está hecha la ola

Es una malla aparte, no el mar: su perfil sale de trece puntos y pasa de lomo a pared que vuelca y a espuma rota, con cada tramo a su compás. No es agua simulada: no
rodea las letras ni se conserva. Dura 1,74 veces más que en `ola-v1`: llega a unos 50 m/s y golpea a unos 140.

La llegada (desde 19,3 s): el pie de la ola pasa de filo a rodillo de espuma (`LLEGA`), se adelanta por el lado del faro, sube por la torre y le apaga linterna,
ventanas y haz (`APAGA`), cruza el agua hasta la barca y la tapa (`CUBRE`). De cerca la pared toma el dibujo de la espuma de cámara (`hierve`), y esa entra de arriba abajo.

Medido en la primera ola, a 640×360 con 28 muestras: 11,9 s por fotograma, 10,5 min los 51; 2,6 GB de RAM y 4,2 GB de GPU. Flojo: en el reloj de la ola, de 14 a 15 s, la pared rota parece hielo o nieve más que agua, con
motas oscuras en los pliegues; de cerca no tiene detalle; el agua no se abre al chocar con las letras.

## Medidas del Previo v3

245 fotogramas, 20,42 s, a 640×360 con 28 muestras: 7,6 s por fotograma de media (12,5 el peor), medido en los 207 del pase final; esos 207 tardaron 26,5 min.
2,6 GB de RAM y 4,3 GB de GPU. El v2 tardaba 15,7 s: la bruma va ahora con teselas de 4 y 16 pasos de sombra en vez de 2 y 32, sin diferencia a la vista
a este tamaño (`--bruma 2:256:32,4:256:16` saca los dos para compararlos; a otro tamaño hay que volver a mirarlo).

La v3b son 252 fotogramas, 21 s. Solo se rehicieron 64 (3,58 a 6,25 s y desde 18,42 s); el resto se copió de la v3, y los fotogramas de los bordes, repetidos con el código nuevo, salen iguales.

## La v4

263 fotogramas, 21,92 s. Cambia cuatro cosas de la v3b; la ola y lo que sigue van 11 fotogramas más tarde (5 por el faro y 6 por la vuelta del haz, para no quitar tiempo de lectura al nombre).

- **Faro borroso:** la mirada espera `ESPERA` (5 fotogramas); el faro sale de cuadro hacia 5,9 s, con la vista casi clara.
- **Vuelta del haz:** de la P al GV, de 13,1 a 14,5 s, con arranque y frenada suaves (`VUELVE`).
- **Gaviotas:** 15 sitios en el cielo del encuadre final (`CIELO`, en `aves.py`), encima del nombre; planean desde 13 s y huyen escalonadas.
- **Final de la ola:** sin picos (los bultos menguan cerca de la cámara), con relieve y luz de luna en la espuma (`hierve`); cubre el faro en 6 fotogramas, de 20,25 a 20,75 s (`FRENO`).

Flojo: de 20,2 a 20,6 s el frente parece ladera nevada más que agua; de 20,8 a 21 s la espuma se ve lisa, como nubes.

Medido: 220 fotogramas nuevos en 38 min, 10,2 s de media (17,3 el peor, con la máquina cargada); 2,6 GB de RAM y 4,3 GB de GPU. Del 0 al 43 se copiaron de la v3b, menos el 20, repetido para comparar: 78 dB.

## La v5: el agua de la ola

269 fotogramas, 22,42 s: `COLA` alarga 0,5 s la espuma del final, y el tope de duración de `guion.py` sube de 22 a 22,5 s. Cámara, ritmo y avance de la ola, los de la v4.

- **Agua:** oscura y translúcida, con espuma en vetas y encaje y velo de burbujas (`ola_mat`). El relieve hirviente queda solo en la cresta y el pie; la cara lleva pliegues largos.
- **Rociones:** bruma en volumen en la cresta y la base, y gotas como trazos en la dirección en que vuelan.
- **Mancha del haz:** el haz y su falda se apagan al acercarse la pared.
- **Sombras:** las de tres luces débiles se apagan al final; a calidad final, el código anterior llenaba el búfer de sombras en 20,3 s.
- **Desenfoque de movimiento:** la escena no tiene. `--obturador 180:8:24` (grados, pasos, fps) suma en luz lineal la escena en varios instantes. **Sin probar.**

A 1920×1080 con 128 muestras, segundos por fotograma, sin contar 5 a 10 s de montaje:

| Segundo | Código anterior | v5 |
|---|---|---|
| 2,5 | | 147 |
| 9,5 | | 163 |
| 15,3 | 168 | 176 |
| 18,7 | 194 | sin medir |
| 19,3 | 213 | sin medir |
| 20,3 | 412 | sin medir |

Código anterior: 2,9 GB de RAM y 5,4 GB de GPU. La máquina iba cargada en las dos tandas.

**Falta:** 18,7, 19,3 y 20,3 a calidad final y 18,7 y 20,3 con `--obturador`: la tanda se cortó porque la máquina se quedaba sin memoria. Su aspecto solo está mirado en ensayos de 960×540.
Flojo: motas de humo sueltas en la cara a 19,3 s; la cresta aún algo rocosa a 18,2 s; la junta de la ola con el mar, recta; el agua no se abre contra las letras.

## La versión final: de 0 a 15 s (parada el 2026-12-27, para seguir por la noche)

El Render entero **no se ha lanzado**. Fotograma `n` = segundo × 24; la ola nace en el 364, así que la primera parte es del 0 al 363 y la segunda, del 364 al 538.

Lo hecho: la Torre de Hércules en granito (`torre.py`, `granito()`), acantilado con relieve sin pliegues (`acantilados()`), haz más tenue y ancho, agua que cae de las letras, mármol con pátina,
mar más mate (`MAR_ROMO`) y `--limpia color|guia`, que quita el grano con OpenImageDenoise en el compositor, antes del brillo.

Medido en el segundo 15,0 a 1920×1080, con la máquina cargada (carga de 6 a 18). «Rinde» son los segundos del fotograma, sin contar 2 a 7,5 s de montaje. El grano es la sigma de Immerkaer en niveles de 0 a 255, en
la piedra de la Torre y en el mar cercano; ahí también cuenta la textura, así que **solo compara filas con el mismo mar**. En el cielo y el haz da 0,40 a 0,42 en todas: no distingue la trama, que se juzgó a ojo.

| Ensayo | Muestras | Limpieza | Mar | Rinde | Torre | Mar cercano | A la vista, a 1:1 |
|---|---|---|---|---|---|---|---|
| g32 | 32 | no | antes | 48,9 | 2,42 | 2,35 | trama en el haz, motas en las sombras de la Torre |
| g32d | 32 | guia | antes | 46,0 | 2,35 | 2,28 | casi igual que g32 |
| g64 | 64 | no | antes | 72,0 | 2,19 | 2,10 | haz sin trama; quedan motas leves en las sombras |
| g64d | 64 | guia | antes | 91,7 | 2,12 | 2,03 | casi limpia |
| **h64c** | 64 | color | mate | 85,6 | 1,73 | 1,09 | **la más limpia:** haz y Torre sin grano; puntos de brillo en el agua cercana |
| h64v | 64 | guia, bruma de 2 | mate | 188,2 | 1,73 | 1,15 | cuesta el doble, 7,2 GB de GPU y llena el búfer de sombras: descartada |
| h64o | 64 | guia, `--obturador 180:4:24` | mate, retocado | 104,0 | 1,82 | 0,55 | la trama vuelve al haz y las motas a la cornisa: descartada |

- El mar de h64o es el del código de ahora, más mate cerca que el de h64c: su 0,55 no se compara con el resto. Con lo elegido, ese mar solo está visto a 480×270.
- **Elegido por ahora:** `--samples 64 --limpia color`, sin obturador. A unos 91 s por fotograma son unas 9 h para 0-363 y 13,6 h para los 539: **estimado de un solo fotograma**, y la ola puede costar más.
- **Obturador, de 0 a 15 s, no hace falta:** el único giro rápido (27 a 34 px por fotograma, de 5 a 6 s) cae con la imagen borrosa por el deslumbre; a 6,5 s son 8 px y en el resto, menos de 6. En la ola, sin decidir.
- El barrido de 0 a 9 s a 480×270 (19 fotogramas, 6 s cada uno) no enseña fallos de bulto. Se cortó ahí: de 9,5 a 15 s falta.

**Falta en el primer tramo:** comparar con 128 y 256 muestras; tres fotogramas seguidos, para ver si el grano o la limpieza bailan; mirar a 1080p los segundos 2,5 y 9,5 con lo elegido y el último retoque del mar
cercano; probar `tanda.sh`: que corta, que devuelve 10, que sigue y que rehace un `.parte.png`.

**Falta en la ola** (los últimos cambios de `ola.py` no se han visto en ninguna imagen): cresta de 18,2 a 18,7 s, que aún recuerda a nieve; letras a 18,7-19,0, que parecían losas sin salpicadura; junta recta con el mar a 20,3;
gotas que de cerca parecen puntos cuadrados; obturador.

**Para seguir.** Primero la prueba, con `GVAG_OUT`, `GVAG_DATOS` y `GVAG_ROCAS` puestas. La orden se repite: sale con 10 mientras queden fotogramas y con 0 al acabar.

    GVAG_MINUTOS=2 ./tanda.sh prueba 226 228 --samples 64 --limpia color

Si corta, sigue y sale limpia, el tramo, desde una copia congelada del código:

    ./tanda.sh final 0 363 --samples 64 --limpia color
