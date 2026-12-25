# Imagen final de la intro, «el nombre es la costa» (GVAG-36)

Prueba para tirar: no se fusiona. Hace una imagen fija de 1920×1080 con EEVEE. Nada de lo que genera o descarga va en git.

| Archivo | Qué hace |
|---|---|
| `contornos.py` | saca los contornos del nombre con el peso 800 de la tipografía (`contornos.json`) |
| `rocas.py` | talla cada letra como un acantilado: campo de distancia con estratos, bloques y grietas, y su malla (`.npz`) |
| `mar.py` | oleaje por FFT en tres tamaños, rompientes y espuma, sobre una malla repartida según la pantalla |
| `nodos.py` | atajos para montar materiales |
| `escena.py` | monta la Escena (letras, faro, baliza con el logotipo, mar, bruma, haz, cielo) y la renderiza |
| `calibra.py` | busca el color que hay que emitir para que AgX devuelva los colores exactos de la marca |
| `blender.sh`, `medir.py` | abren Blender sin ventana, con turno de `gvrun`, y miden tiempo y memoria |

## Cómo se repite

1. Descarga lo que lista `LICENCIAS.md` en una carpeta, `GVAG_DATOS`, con un directorio por nombre.
2. Reduce cada textura `*_4k` a `*_2k` (ffmpeg), y `cliff_side` también a datos crudos:
   `ffmpeg -i cliff_side_disp_4k.png -vf scale=2048:2048 -f rawvideo -pix_fmt gray16le alturas.raw`.
3. `python3 rocas.py contornos.json alturas.raw rocas.npz 0.28`, con el Python que trae Blender (tiene numpy). Unos 5 minutos y 2 procesos; no a la vez que
   un Render: entre los dos agotan la memoria.
4. `GVAG_OUT=… GVAG_DATOS=… GVAG_ROCAS=rocas.npz ./blender.sh fija 900 escena.py --scale 100 --samples 128`.
