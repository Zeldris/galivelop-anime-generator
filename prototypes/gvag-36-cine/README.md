# La intro desde una barca, «el nombre es la costa» (GVAG-36)

Prueba para tirar: no se fusiona. Hace imágenes fijas de 1920×1080 con EEVEE y un Previo en vídeo. Nada de lo que genera o descarga va en git. La versión 1 (roca oscura, cámara de
frente) está en el commit 425f5ff.

| Archivo | Qué hace |
|---|---|
| `contornos.py` | saca los contornos del nombre con el peso 800 de la tipografía (`contornos.json`) |
| `plano.py` | las medidas del plano: sitio y giro de cada letra, punto de la I, logotipo, barca y faro; sin argumentos, dice dónde cae cada cosa en pantalla |
| `tallar.py` | talla en mármol las nueve letras, la piedra redonda con el GV grabado y cuatro bloques sueltos (`.npz`) |
| `mar.py` | oleaje por FFT en tres tamaños, rompientes y espuma, sobre un abanico centrado en la barca: vale cualquier cámara |
| `guion.py` | la línea de tiempo: de un segundo, todos los mandos; sin argumentos, comprueba velocidades, giros, destello, corte escondido, ritmo de las letras y duración, y sale en rojo si algo se pasa de sus límites (con el Python de Blender) |
| `ola.py` | momento 6, de 12,6 a 16,1 s del vídeo (`RETRASO`; su reloj propio va de 12,2 a 15,7): la ola como una cinta con perfil propio (crece, vuelca, se rompe), sus rociones y gotas, la espuma que tapa la cámara y cómo se hunden las letras; sin argumentos, comprueba distancias y tiempos (con el Python de Blender) |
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
   `./blender.sh previo 5400 escena.py --serie 0,16.0834,12 --scale 33.3334 --samples 28`. Un ensayo barato, unos 3,5 s por fotograma: `--serie 0,16,2 --scale 17 --samples 8 --sin trazado,brillo,foco`;
   segundos sueltos: `--guion 1.6,7,12`.
7. El vídeo: `ffmpeg -framerate 12 -i previo_%04d.png -c:v libx264 -crf 16 -pix_fmt yuv420p previo-v2.mp4`.
8. La ola: `./blender.sh ola 5400 escena.py --serie 12,16.0834,12 --scale 33.3334 --samples 28`. Un ensayo de su forma:
   `--guion 13,13.5,14,14.5,15,15.5,16.0834 --scale 17 --samples 8 --sin volumen,trazado,brillo,foco`. Con `OLA_NIEBLA=700`, bruma por delante de la pared: tapa el aspecto de hielo, pero también el relieve; va apagada.

## Cómo está hecho el principio

- La barca va hacia el faro a 5,9 m/s y pasa de 56 a 36 m; la costa (`acantilados()` en `escena.py`) queda detrás y fuera del encuadre final.
- **Corte escondido:** en mitad del blanco, a 3,4 s, la barca salta de 36 a unos 78 m del faro y la mirada cambia de rumbo, porque el encuadre final necesita el faro entero y más lejos.
- El destello (`destello()` en `guion.py`) suma luz a todo el cuadro y sube la exposición: la luz se va en seguida y el ojo tarda cerca de 1 s.
- Las letras que el haz ya ha pasado las alumbra otro foco tenue (`RASTRO`).
- Hasta 640×360, la bruma se calcula con teselas de 2 y 256 capas (`VOL_TESELA`, `VOL_CAPAS`): sin eso, el haz sale de la lámpara en cuentas.

## Cómo está hecha la ola

Es una malla aparte, no el mar: su perfil sale de trece puntos y pasa de lomo a pared que vuelca y a espuma rota, con cada tramo a su compás. No es agua simulada: no
rodea las letras ni se conserva. Va a unos 150 m/s, mucho más que una ola de ese alto, porque tiene que salvar 300 m en segundo y medio.

Medido a 640×360 con 28 muestras: 11,9 s por fotograma, 10,5 min los 51; 2,6 GB de RAM y 4,2 GB de GPU. Flojo: de 14 a 15 s la pared rota parece hielo o nieve más que agua, con
motas oscuras en los pliegues; de cerca no tiene detalle; el agua no se abre al chocar con las letras.

## Medidas del Previo v2

194 fotogramas, 16,17 s, a 640×360 con 28 muestras: 15,7 s por fotograma de media (23,1 el peor) y 51 min en total; 2,6 GB de RAM y 4,8 GB de GPU. Es más lento que el v1 (9,9 s) por la bruma fina.
