# galivelop-anime-generator

Animación y 3D de los proyectos Galivelop: objetos, ambientes y personajes, entregados como planos listos para montar en un vídeo.

*Local animation and 3D shots for Galivelop videos: objects, scenes and characters. Documentation is in Spanish.*

## Estado

Empezando: ya saca fotogramas, Previos y Renders de una Escena de prueba; todavía no hay Planos de verdad. El diseño está en [`docs/ddd.md`](docs/ddd.md), y lo investigado, en
[`docs/research/`](docs/research/).

## Uso

Python 3.11 o posterior, sin dependencias; además Blender (la versión de [`gvag/motor.json`](gvag/motor.json)), `ffmpeg` y `gvrun`.

La configuración es de cada máquina: `~/.config/galivelop-anime/config.json`, o el archivo que diga `GVAG_CONFIG`.

```json
{
  "salida": "/ruta/a/la/salida",
  "montaje": "/ruta/al/punto/de/montaje",
  "blender": "/ruta/a/blender",
  "usuario_blender": "/ruta/a/la/carpeta/de/usuario/de/blender"
}
```

- `salida`: donde quedan las Series (fotogramas y vídeos), fuera del repo.
- `montaje` (opcional): con ella, `salida` tiene que estar dentro, y si no está montada no se escribe nada.
- `blender`: el ejecutable.
- `usuario_blender`: su carpeta de usuario (`BLENDER_USER_RESOURCES`).

El Plano se nombra `<escena>/<plano>`; las Escenas están en [`escenas/`](escenas/).

```sh
bin/gvag fotograma prueba/cubo 0 6           # fotogramas sueltos (--nivel estable); sin los síes, pocos
bin/gvag previo prueba/cubo                  # todos en previo y un vídeo ligero
bin/gvag aprobar prueba/cubo previo          # el sí de la persona
bin/gvag aprobar prueba/cubo fotograma 6     # el sí de la persona a un fotograma (--nivel estable)
bin/gvag render prueba/cubo                  # todos y un vídeo (--nivel estable); pide los dos síes
bin/gvag capas faro/entrada --nivel estable  # capas, Ficha y sumas de un Render aprobado (docs/tasks/GVAG-7.md)
bin/gvag hoja faro/entrada [n...] --zona     # una imagen con los fotogramas ya hechos (hoja.png en la Serie)
bin/gvag zona faro/entrada                   # luz de las zonas del texto (zonas.json); falla si se pasan
bin/gvag medidas faro/entrada                # Medidas de la Serie entera (medidas.json cambia límites); falla si alguna se pasa
bin/gvag estado                              # hechos, pendientes, tiempos y síes
bin/gvag limpiar                             # lo que sobra; borra solo con el código que enseña
bin/gvag encargo encargo.json                # comprueba un Encargo (sin configuración ni Blender)
bin/gvag entrega uno.json --carpeta <dir>    # comprueba una Entrega; --encargo compara con lo pedido
bin/gvag biblioteca                          # lista las piezas y comprueba sus licencias (sin configuración ni Blender)
bin/gvag biblioteca bajar [id]               # baja los archivos de release a <salida>/descargas/ y comprueba su sha256
bin/gvag marcador                            # comprueba e imprime el Marcador (sin configuración ni Blender)
bin/gvag marcador apuntar faro/entrada --tipo entrada --nivel estable [--trabajo 2] [--vueltas 1] [--nota 8]
```

Los Niveles están en [`gvag/niveles.json`](gvag/niveles.json); sin `--nivel` es `alto`. Si una orden se corta, repetirla saca
solo lo que falta. El contrato entero: [`docs/tasks/GVAG-3.md`](docs/tasks/GVAG-3.md).

Antes de hacer un Modelo, textura o movimiento, se mira la [Biblioteca](biblioteca/) con `bin/gvag biblioteca`. Para añadir una pieza se escribe
`biblioteca/<id>.json` con la forma de [`gvag/esquemas/pieza.1.schema.json`](gvag/esquemas/pieza.1.schema.json) y se repite la orden
(reglas en [`docs/tasks/GVAG-11.md`](docs/tasks/GVAG-11.md)).

El [Marcador](docs/records/marcador.md) dice qué costó cada Plano y qué nota tuvo. `marcador apuntar` pide el sí del fotograma válido en ese
Nivel y saca los segundos de la Serie; repetirlo actualiza la fila y conserva lo que no se pasa. La nota solo la pone la persona, y lo que no se
sabe queda `—` (reglas en [`docs/tasks/GVAG-12.md`](docs/tasks/GVAG-12.md)).

Para pedir un Plano desde otro repo y comprobar lo que llega: [`docs/contrato.md`](docs/contrato.md).

## Con quién trabaja

`galivelop-video-generator` diseña y monta los vídeos y pide aquí los planos con volumen, luz o personajes. Las imágenes fijas, la voz y la música
tienen sus propios repos.

## Licencia

Código: MIT ([`LICENSE`](LICENSE)). Contenido: CC BY-NC-SA 4.0 ([`LICENSE-content.md`](LICENSE-content.md)).
El material de terceros conserva la suya ([`THIRD-PARTY.md`](THIRD-PARTY.md)).
