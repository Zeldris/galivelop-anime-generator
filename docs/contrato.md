# Cómo pedir un Plano y comprobar lo que llega

Para quien pide desde otro repo. Tú escribes un **Encargo** (JSON); recibes una **Entrega**: fotogramas, un vídeo para verlos y su **Ficha**.
Hace falta un checkout de este repo y Python 3.11; ni Blender ni configuración.

## 1. Escribir el Encargo

El formato es [`gvag/esquemas/encargo.1.schema.json`](../gvag/esquemas/encargo.1.schema.json). Una clave que no está ahí es un error.

- **Arriba:** `schema` (`gvag.encargo/1`), `para` (el vídeo, pantalla o web), `marca` (`nombre`; opcionales `aspecto` y `colores`, en `#rrggbb`
  con minúsculas) y `planos`. Opcionales: `fecha` (`AAAA-MM-DD`), `referencias` (`donde` y `que`) y `prohibido`.
- **Cada Plano:** `id` (minúsculas, cifras, `-` y `_`; así se llamará), `para`, `que_se_ve`, `sensacion`, `frames`, `fps`, `size`
  (`[ancho, alto]`), `background` (`opaque` o `transparent`) y `duracion_cerrada`. Con `false` (falta la voz o la música) solo se hace el Previo.
- **Opcionales del Plano:**
  - `bucle`: después del último fotograma va otra vez el 0.
  - `marcas`: qué tiene que ocurrir en cada `tramo`.
  - `zonas`: dónde va un texto tuyo y tiene que quedar oscuro y liso: `nombre`, `caja` `[x0, y0, x1, y1]` en píxeles de `size`, `tramo` y
    `maximo` (luz, de 0 a 255).
  - `capas`: lo que necesitas por separado (`nombre`, `que`, y `tramo` si no es todo el Plano). Sin ellas llega una sola, `plano`.
  - `escrito`: lo único escrito que puede salir, lo que lleve un objeto (`donde`, `texto`). Los planos no llevan rótulos.

Un `tramo` es `[primero, último]`, contando desde 0 y con los dos dentro. No se imita a estudios ni personajes ajenos, ni salen personas reales.

### Ejemplo: una animación para una web

```json
{
  "schema": "gvag.encargo/1",
  "para": "La cabecera de la web de Galivelop",
  "marca": {"nombre": "Galivelop", "aspecto": "grabado", "colores": {"celeste": "#1aa6df", "tinta": "#13212b"}},
  "prohibido": ["textos y logotipos", "destellos rápidos"],
  "planos": [
    {
      "id": "linterna-web",
      "para": "junto al título de la portada, sin parar",
      "que_se_ve": "La linterna de un faro, sola, que gira despacio",
      "sensacion": "calma",
      "frames": 72, "fps": 24, "size": [640, 640], "background": "transparent",
      "duracion_cerrada": true, "bucle": true
    }
  ]
}
```

### Ejemplo: un fondo para un vídeo de Tarkor (World-Maker-Fantasy)

```json
{
  "schema": "gvag.encargo/1",
  "para": "El vídeo de presentación de Tarkor, el juego de World-Maker-Fantasy",
  "marca": {"nombre": "Tarkor"},
  "prohibido": ["personas", "textos y logotipos"],
  "planos": [
    {
      "id": "valle",
      "para": "fondo del primer rótulo",
      "que_se_ve": "Un valle al anochecer, con niebla baja, una torre en ruinas a la derecha y ascuas que suben",
      "sensacion": "un mundo antiguo y vacío que invita a entrar",
      "frames": 180, "fps": 30, "size": [1920, 1080], "background": "opaque", "duracion_cerrada": false,
      "marcas": [{"tramo": [60, 90], "que": "se enciende una luz en la torre"}],
      "zonas": [{"nombre": "titulo", "caja": [120, 180, 1100, 520], "tramo": [30, 179], "maximo": 45}]
    }
  ]
}
```

## 2. Comprobarlo y mandarlo

`bin/gvag` se corre desde un checkout de este repo; `gvsd`, desde el tuyo, porque toma como remitente el repo de la carpeta en la que estás.

```sh
bin/gvag encargo encargo.json          # o un Markdown con un único bloque ```json, o «-» para la entrada
```

Con todo bien dice una línea por Plano y los avisos; si no, todos los fallos y sale con 1.

La Petición lleva ese JSON dentro de un bloque ` ```json ` en el cuerpo:

```sh
bin/gvag encargo <tu repo>/peticion.md   # en este checkout: antes de mandarla, comprueba el mismo archivo
cd <tu repo>
gvsd send galivelop-anime-generator --type activo --title "Plano: ..." --body-file peticion.md
```

El Encargo aceptado se guarda aquí en `encargos/<id de la Petición>.json`. Un cambio se acuerda en el hilo y se corrige ahí.

**Lo que hoy no se sabe dar**, aunque el Encargo pase: capas con nombre en un Plano sin ola (va en una sola, `plano`), y capas de la ola con fondo
transparente. Pregúntalo en el hilo antes de contar con ello.

## 3. Qué recibes

- **En git**, en el commit que cierra la Petición: la Ficha `entregas/<escena>/<plano>.json` y, a su
  lado, `<plano>.sha256`, con la suma de cada archivo.
- **Fuera de git**, en la carpeta del equipo: `<salida>/<carpeta>/`, donde `carpeta` la dice la Ficha y `salida` está en
  `~/.config/galivelop-anime/config.json` de la máquina que hizo el Plano. Dentro, una carpeta por capa con PNG `0000.png`, `0001.png`... (el
  número es el fotograma, desde 0) y `video.mp4`, ligero, para verlo.
- En la Ficha: `size`, `fps`, `frames`, `background`, el tramo y el color de cada capa, cómo montarlas (`montaje`), las zonas y el origen y la
  licencia de lo que sale. El formato es [`gvag/esquemas/entrega.1.schema.json`](../gvag/esquemas/entrega.1.schema.json).

## 4. Comprobar la Entrega

Desde el checkout de este repo, puesto en el commit de la Entrega:

```sh
bin/gvag entrega entregas/<escena>/<plano>.json --encargo encargos/<id de la Petición>.json --carpeta <salida>/<carpeta>
```

El Encargo es el guardado aquí, no tu copia: lleva los cambios acordados en el hilo.

Sin `--encargo` no compara con lo pedido; sin `--carpeta` no mira los archivos (con ella lee varios GB). Dice todos los fallos y sale con 1.

La Ficha, además, tiene que casar consigo misma: `carpeta` es `entregas/<escena>/<plano>/<nivel>-<huella>`; con `transparent` ninguna capa es `RGB`
(valen `RGBA` y `gris`, una máscara) y `plano` es `RGBA`; con `opaque`, `plano` es `RGB`. Los nombres de zona son de una línea, también en el Encargo.

Cumple el Encargo si `frames`, `fps`, `size` y `background` son iguales; están las capas pedidas, con su tramo (puede haber de más); y cada zona
pedida está por su nombre, con una caja y un tramo que la contienen y un `maximo` igual o menor.

**Queda sin comprobar**, y lo miras tú: que las `marcas` ocurran a su hora, que el `bucle` cierre, la luz real de las zonas, el texto escrito, y
que lo que se ve, `prohibido` incluido, sea lo que pediste. Con `duracion_cerrada: false` en el Encargo, la Entrega lo vuelve a avisar.
