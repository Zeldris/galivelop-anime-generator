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
| `nodos.py` | atajos para montar materiales |
| `escena.py` | monta la Escena y la renderiza; los mandos para el vídeo, en su cabecera |
| `calibra.py` | busca el color que hay que emitir para que AgX devuelva los colores exactos de la marca (versión 1) |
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
