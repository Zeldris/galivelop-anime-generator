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
| `ola.py` | la ola del final, de 14,25 a 20,33 s: una cinta con perfil propio (crece, vuelca, se rompe), sus rociones y gotas, la espuma que tapa la cámara y cómo se hunden las letras. Tiene reloj propio, de 12,2 a 15,7; `COMPAS` dice a qué ritmo corre |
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
   `./blender.sh previo 5400 escena.py --serie 0,20.9167,12 --scale 33.3334 --samples 28`. Un ensayo barato, unos 3,5 s por fotograma: `--serie 0,20,2 --scale 17 --samples 8 --sin trazado,brillo,foco`;
   segundos sueltos: `--guion 1.6,7,12`.
7. El vídeo: `ffmpeg -framerate 12 -i previo_%04d.png -c:v libx264 -crf 16 -pix_fmt yuv420p previo-v3b.mp4`.
8. La ola: `./blender.sh ola 5400 escena.py --serie 14,20.9167,12 --scale 33.3334 --samples 28`. Un ensayo de su forma:
   `--guion 15,16,17,18,18.5,19,19.5 --scale 17 --samples 8 --sin volumen,trazado,brillo,foco`. Con `OLA_NIEBLA=700`, bruma por delante de la pared: tapa el aspecto de hielo, pero también el relieve; va apagada.

## Cómo está hecho el principio

- **Un solo plano:** la barca va siempre por la misma recta hacia el faro, de 114 a 69 m, y acaba en el sitio del encuadre final. La proa no deja de apuntarle; gira la cabeza (`_giro`).
- **La luz** gira a 45°/s, a paso de faro. A 3,75 s nos da de lleno, pasa de largo por la izquierda, frena y a 6,75 s se para en el punto del agua del que sale la G a 7,17.
- **El deslumbre** (`destello()`): luz sumada a todo el cuadro, más exposición, más desenfoque de la imagen entera (`BORRA`, en el compositor). La luz se va antes que el desenfoque.
- Las letras que el haz ya ha pasado las alumbra otro foco tenue (`RASTRO`).

## Cómo está hecha la ola

Es una malla aparte, no el mar: su perfil sale de trece puntos y pasa de lomo a pared que vuelca y a espuma rota, con cada tramo a su compás. No es agua simulada: no
rodea las letras ni se conserva. Dura 1,74 veces más que en `ola-v1`: llega a unos 50 m/s y golpea a unos 140.

La llegada (v3b, desde 18,4 s): el pie de la ola pasa de filo a rodillo de espuma (`LLEGA`), se adelanta por el lado del faro, sube por la torre y le apaga linterna,
ventanas y haz (`APAGA`), cruza el agua hasta la barca y la tapa (`CUBRE`). De cerca la pared toma el dibujo de la espuma de cámara (`hierve`), y esa entra de arriba abajo.

Medido a 640×360 con 28 muestras: 11,9 s por fotograma, 10,5 min los 51; 2,6 GB de RAM y 4,2 GB de GPU. Flojo: de 14 a 15 s la pared rota parece hielo o nieve más que agua, con
motas oscuras en los pliegues; de cerca no tiene detalle; el agua no se abre al chocar con las letras.

## Medidas del Previo v3

245 fotogramas, 20,42 s, a 640×360 con 28 muestras: 7,6 s por fotograma de media (12,5 el peor), medido en los 207 del pase final; esos 207 tardaron 26,5 min.
2,6 GB de RAM y 4,3 GB de GPU. El v2 tardaba 15,7 s: la bruma va ahora con teselas de 4 y 16 pasos de sombra en vez de 2 y 32, sin diferencia a la vista
a este tamaño (`--bruma 2:256:32,4:256:16` saca los dos para compararlos; a otro tamaño hay que volver a mirarlo).

La v3b son 252 fotogramas, 21 s. Solo se rehicieron 64 (3,58 a 6,25 s y desde 18,42 s); el resto se copió de la v3, y los fotogramas de los bordes, repetidos con el código nuevo, salen iguales.
