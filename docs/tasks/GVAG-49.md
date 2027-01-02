# GVAG-49: los efectos de «Grito mi nombre»

**Related:** P-2m6sgx (`galivelop-video-generator`, para su GVV-33), P-ehs9ay (dibujos, de `image-generator`), GVAG-47, GVAG-48

**Objetivo:** diez efectos para el vídeo de Tarkor que sale el 2027-01-14: tres ecos, la frase y el nombre en la arena, los remates del dado, el grito de Gorhorn y el Aullador.

**Estado:** aceptada por la persona (Q-65, 2027-01-01), por partes y sin garantizar fechas. En curso: la muestra `eco-1-piedras`.

**Lo pedido** (entero en `gvsd show P-2m6sgx`)

- 1920×1080 o más, 30 fps, en capas con transparencia, sobre el lienzo del dibujo y sin movimiento de cámara; un clip cerrado vale si queda mejor. Fotogramas de más y el fotograma del golpe marcado.
- Nada de ondas ni aros: el sonido se ve en lo que mueve o rompe. Cada efecto, en un solo momento. Si algo no convence, se dice en vez de entregarlo.
- Fondo: la Hondonada aprobada, en capas. Los golpes de los ecos, en 14,3, 15,3 y 16,2 s, con cortes en 15,22 y 16,10.
- Tras el cambio de tiempos del 2026-12-31: los ecos no se mueven; el Aullador aparece de 86,9 a 98,2 s, se congela en 102,2 y sigue así hasta 106,0; los dados, en 119,4 y 121,6; el nombre en la arena, de 150 a 158,2.

## Orden y estado

| Pieza | Depende de | Estado |
|---|---|---|
| `eco-1-piedras` (la muestra) | nada; objetivo 2027-01-05 | en curso, en `escenas/ecos/` |
| `eco-2-cuevas`, `eco-3-bandada` | el sí de la persona a la muestra | sin empezar |
| `dado-falla` (4 y 3), `dado-acierta` (14) | nada | prueba en `spike/gvag-48-remates`, vista solo en fotogramas sueltos |
| `frase-arena` | el texto exacto, que da `video-generator` | sin empezar |
| `nombre-viento` | nada | sin empezar |
| `gorhorn-grita`, `aullador-aparece`, `aullador-congelado` | los dibujos de P-ehs9ay | en espera |

## Aceptación

- [ ] La persona da el sí a la muestra `eco-1-piedras` antes de hacer los otros ecos.
- [ ] Cada pieza, con fotograma y Previo aprobados por la persona antes de su Render.
- [ ] Los remates del dado se rehacen desde la prueba con tests, y el número se lee siempre.
- [ ] Entregado en P-2m6sgx, con el fotograma del golpe de cada pieza; lo que no llegue, avisado antes en el hilo.

## Diseño de `eco-1-piedras` (la muestra)

**Qué se ve mal en la prueba de `video-generator`:** las piedras parecen pegadas encima, la grieta es una línea de neón sin fondo y los bloques caen del aire, no de la pared.

**Idea:** el primer plano (`capa-4`) se rehace como relieve 3D con el propio dibujo proyectado desde la cámara. Parado es idéntico al dibujo; en el golpe se rompe de verdad. La pieza sustituye a `capa-4` en el montaje: mismo lienzo (2688×1536), fondo transparente, sin movimiento de cámara ni temblor (eso lo pone `video-generator`).

**Cámara:** 24 mm sobre sensor de 36, a 1,6 m del suelo, sin inclinar; el horizonte del dibujo está hacia y = 564 de 1536 y se lleva ahí con `shift_y`. Un punto (u, v) del dibujo mira hacia ((u−1344)/1792, 1, (564−v)/1792).

**Relieve:** malla sobre la rejilla del dibujo, cada punto a lo largo de su rayo. Zonas a mano: suelo de arena, piedras del borde, peñasco de la derecha y pared. No da sombra sobre sí misma, porque el dibujo ya trae las suyas.

**Luz:** el dibujo se enseña tal cual y solo se oscurece donde cae la sombra de una piedra nueva; la luz de las brasas se suma según el relieve. Sol bajo, desde la izquierda y algo por detrás, como en el dibujo.

**Golpe** (un solo instante; nada de ondas ni aros):

1. La grieta corre por el suelo en unos 4 fotogramas y sube al peñasco y a la pared, donde llega antes de que se abra el hueco. Es un hueco: borde roto, pared de dentro visible y brasa al fondo, oscura y desigual, que se apaga a ratos. Los bordes se levantan unos centímetros.
2. Las piedras del suelo saltan con alturas muy distintas, giran, caen y ruedan. Con sombra desde el primer fotograma y el mismo color que la roca del dibujo.
3. La roca de un sitio concreto de la pared se parte en 14 trozos muy desiguales (tres grandes), que se sueltan, dejan el hueco oscuro, caen, ruedan y sueltan esquirlas, y levantan polvo al dar en el suelo.
4. Polvo: a ras de suelo y desde la grieta, con volumen y a contraluz; no una banda pareja.

**Tiempos:** 30 fps, 66 fotogramas. Golpe en el fotograma 15 (14,3 s del vídeo); el corte del montaje cae 28 después (15,22 s), así que lo principal pasa antes del 43.

**Comprobable con tests, sin Blender:** en reposo ninguna piedra está por debajo del suelo; antes del golpe nada se mueve; cada piedra acaba quieta y apoyada; la grieta crece y no encoge; los bloques salen de la pared y no la atraviesan.

**A ojo:** con la pieza sobre las otras tres capas, el fotograma 0 no se distingue del dibujo aprobado.

**Entrada:** `capa-4` no va en git. Se copia a `escenas/ecos/capa-4.png` (ignorada por git) y la Escena comprueba su sha256 antes de montar.

**De dónde sale:** es la capa de delante del dibujo de la Hondonada, de `galivelop-image-generator`, hecho con Z-Image Turbo (Apache 2.0, que permite uso comercial y repo público) y aprobado por la persona el 2026-12-28.

## 2027-01-01

**Hecho:** la Escena `escenas/ecos/` con el plano `eco-1-piedras`, hasta los fotogramas sueltos del golpe. No hay Previo ni nada aprobado.

- El dibujo es una malla en relieve con el propio dibujo proyectado. La grieta es un hueco con pared de dentro y brasa en tres tramos.
- El movimiento (`movimiento.py`) se calcula sin Blender: unas 260 piedras y esquirlas y 14 bloques.
- **Bloques:** la roca del hueco (`HUECO`, un solo borde) se parte con planos en 14 trozos muy desiguales, y cada uno pierde esquinas. Ya no hay empujes buscados a mano: cada trozo prueba empujes al azar, siempre los mismos, hasta uno con el que sale limpio, cae a tiempo, queda a la vista y no pisa a otro. De 80 repartos se queda el que menos trozos iguales deja pegados: sin eso salía una columna de trozos como una escalera.
- **La cara apagada y borrosa** se fue al hacer que todo aparezca a medio camino entre dos fotogramas. Antes el trozo aparecía en el fotograma justo y el hueco, medio antes; lo probable es que el obturador mezclara los dos (no se probó aparte).
- **Luz de los bloques:** se mide en blanco y se lleva a la gama del dibujo; ninguna cara puede salir más viva que su roca.
- **Dentro de la grieta y del hueco** no hay luces: llevan el color del dibujo en ese sitio, más rojo y siempre más oscuro. Con eso se fueron el gris verdoso y el cordón claro de las grietas finas.
- **Polvo:** láminas de cara a la cámara con ruido, no volúmenes. El gris era su color, no el alfa: salía igual donde la capa es opaca. La causa del corte recto no se buscó; con láminas no sale.
- **Sombra a escalones:** era un solo rayo de sombra por muestra; ahora, cuatro.
- `tests/test_ecos.py`: 21 tests, entre 20 y 30 s. Los nuevos y los cambiados se han visto fallar al romper lo que vigilan.
- **Medido:** fotograma 0 en `alto` contra el dibujo, color 0,16 y alfa 0,06 de 255 de media. En `previo`, 7 s por fotograma (mediana de 38, con la máquina cargada).

**Arreglos de la revisión y aspecto:**

- **Sombra de los bloques:** el sol viene de detrás de la pared y lo enterrado daba sombra a través de la roca. Ahora solo la da lo que ya ha salido, y entra en 4 fotogramas. Luz respecto al fotograma 13, del 16 al 24: en (2540-2580, 740-800) no baja de 0,93; en (2500-2540, 880-940), 1,00 hasta el 20 y luego 0,99, 0,81, 0,65 y 0,90, con los bloques ya cayendo por delante.
- **Orden del golpe:** la rama que sube a la pared corre más y llega arriba 3,8 fotogramas después del golpe; el hueco se abre a los 5 (se calcula desde la llegada) y los trozos se sueltan de 5,5 a 8,4. Todos han dado en el suelo antes de los 25.
- **Nada se hunde al caer:** cada postura se guarda ya corregida. Antes una china bajaba más que su propio radio.
- **Si un bloque no encuentra empuje**, se pasa al siguiente reparto; si no queda ninguno, el error pide otra semilla. La Escena se niega a montar con otro tamaño u otros fps.
- **Obturador de 0,5 a 0,22** en toda la Escena: el trozo grande se lee como roca al caer.
- **Polvo de las caídas:** jirones bajos que salen a los dos lados, menos hacia la grieta, según el peso y la fuerza de cada golpe. Crecen deprisa: los tres trozos grandes dan en el suelo entre los fotogramas 32 y 36, y la nube tiene que verse antes del corte, en el 43.
- **Medido otra vez:** fotograma 0 en `alto` contra el dibujo, color 0,16 y alfa 0,06 de 255 de media; después solo cambió el polvo de las caídas, que ahí no existe.

**Flojo todavía:**

- El polvo de la grieta es discreto.
- A cuadro completo la brasa se nota sobre todo en el peñasco; en los otros dos tramos, apenas.
- Al pasar por delante de la pared de la derecha, el trozo grande tiene casi su mismo color y se despega poco de ella.
- Los bloques acaban en parte fuera del cuadro, abajo a la derecha.

**Queda:** enseñar el fotograma del golpe a la persona; con su sí, el Previo.

**Aprobado por la persona (2027-01-01) el fotograma 27 y sacar el Previo. Enseñado:** el fotograma 27 como fotograma del golpe, el 42 y el vídeo del 13 al 50 en `previo`, de `35fdf1a`. Están en la carpeta de salidas, en `muestras/eco-1-piedras/`. El Render se pide aparte. Nadie ha visto aún el vídeo en marcha: falta saber si la caída va fluida.

**Previo (2027-01-01):** los 66 fotogramas, serie `previo-6bb107a9af77`. Compuesto sobre el dibujo está en la carpeta de salidas, `muestras/eco-1-piedras/previo-entero.mp4`. La persona aprobó el Previo el 2027-01-01 y el Render, con la condición de que las medidas salgan bien. El fotograma 27 en `alto` (`alto-7fd1b2584c9a`), comparado con el aprobado en `previo`: el mismo, más nítido (PSNR 42 dB reducido a su tamaño); el sí se apunta también en `alto`.

**Medidas del Previo (2027-01-01):** pasan todas menos `restos`: máximo 0,0147 en el fotograma 65, con límite 0,01 (sin calibrar, `docs/ddd.md` §8). Sube poco a poco y lo supera desde el 48; en el 43, donde corta el montaje, 0,0084. Mirado el mapa del 27, el 42 y el 65: es una franja en el borde de la nube de polvo, no un velo suelto. La persona decidió (Q-69) subir el límite a 0,02 solo en este plano, en `escenas/ecos/medidas.json`, y lanzar el Render en `alto`.

**Render (2027-01-02):** los 66 fotogramas en `alto`, serie `alto-7fd1b2584c9a`, unos 30-35 s cada uno. Mirados del 15 al 45, de dos en dos, sobre el dibujo: la misma secuencia que el Previo, sin fallos a la vista. Montado en la carpeta de salidas, `muestras/eco-1-piedras/render-entero.mp4`. Vídeo de la serie, hecho. `gvag medidas --nivel alto`: pasan todas (0 repetidos, ruido 0,20, restos 0,0145 con límite 0,02). La persona lo dio por bueno el 2027-01-02 y pidió entregarlo.

**Novedades del hilo de P-2m6sgx (leídas el 2027-01-02):**
- `frase-arena`, texto exacto: «Grito mi nombre y espero el eco.» (en español, con el punto final).
- Remates del dado, tiempo que se ven: el del 4, 1,4 s; el del 3, medio segundo escaso (lo tapa una ráfaga); el del 14, 0,7 s.
- `nombre-viento` crece: ya no es una capa, sino un clip cerrado de la escena 10 entera, con la Hondonada en calma y viva y el viento que escribe el nombre y lo borra. 1920x1080, 30 fps, 9,4 s más 0,5 s a cada lado, sin cámara; el nombre, entre el 0,4 y el 8,6. Piden fecha y, si no cabe entero, qué parte sí: lo decide la persona.

**Pieza lista (2027-01-02):** Ficha y sumas en `entregas/ecos/eco-1-piedras.json` y `.sha256`; origen en `entregas/ecos/origen.json`. Golpe en el fotograma 15, contando desde 0. Avisada en el hilo de P-2m6sgx con `gvsd reply` y el commit `4487dcc`; a la espera de si les vale.
- **Orden decidido por la persona (2027-01-02, Q-70 y Q-71):** tras el niño de GVAG-47, `nombre-viento` (escena 10 entera, objetivo 9 de enero, sin garantía), remates del dado, `eco-2-cuevas`, `eco-3-bandada` y `frase-arena`.
