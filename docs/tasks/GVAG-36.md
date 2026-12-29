# GVAG-36: intro de estudio, realista y con cámara de cine

**Pregunta:** ¿puede el faro ser una intro de estudio de cine, hecha en la Steam Deck?

**Qué pide la persona (2026-12-25):** al ver la entrada en grabado le sigue pareciendo 2D. Quiere el faro realista, una cámara que se mueva, sensación de
profundidad en el plano, la luz del faro con el mismo trato, y las letras y los logos también en 3D: «una intro de estudio nivel cine».

## Qué cambia

- **GVAG-5 se para** con la entrada en grabado hecha y el cierre sin empezar. Nada se borra.
- **D-18 y D-19** (grabado, sin brillos) quedan en revisión hasta que la persona vea esta prueba.
- **Los Planos no llevan texto:** aquí, por encargo de la persona, sí lo llevan: el nombre y el logotipo son objetos de la Escena.
- **P-m0jhh7** pide otra cosa (sin texto, linterna quieta, zona lisa, calma y «sin tono de tráiler»). No se le cambia nada hasta que la persona elija;
  entonces se le propone a `galivelop-video-generator`.

## Prueba

Un prototipo en su propia rama (`spike/gvag-36-cine`, no se fusiona): un plano corto con movimiento, visto en vídeo y no solo en fijas. No es el Render final.

## Decide la persona

1. Si este aspecto sustituye al grabado, y dónde: solo en la intro o en todo.
2. Si la intro sustituye a la entrada de 3,2 s o es una pieza aparte, más larga.

## Dirección (la persona la deja en nuestras manos, 2026-12-25)

«Quédate con la idea, pero quiero calidad tipo Century Fox (mejor)». Del referente se toma el nivel (escala, luz, un plano que impone), nunca su diseño: ni
focos cruzados, ni monumento dorado, ni su fanfarria.

**Idea: el nombre es la costa.** Un solo plano, sin cortes:

1. **Mar de noche, a ras de agua.** La cámara avanza entre olas grandes y bruma. Al fondo, un punto de luz que gira.
2. **Paredes de roca mojada.** El haz pasa y descubre, a trozos y muy cerca, unos acantilados enormes. Todavía no se sabe qué son. La espuma rompe en ellos.
3. **El haz cruza la cámara:** destello y bruma encendida.
4. **La cámara sube y se aleja.** Los acantilados son las letras del nombre, tan altas como el faro que se levanta entre ellas. Empieza a clarear.
5. **Imagen final:** el nombre, el faro y el logotipo, con el haz abierto sobre el mar y el reflejo en el agua. Se queda quieta para leerse.

La escala se consigue con lo pequeño: gaviotas, espuma fina, ventanas encendidas y bruma que separa los planos. Rocas, texturas y cielos ajenos, solo CC0 y con su
licencia apuntada.

## Imagen final, primera versión (2026-12-25)

En `spike/gvag-36-cine` (425f5ff), carpeta `prototypes/gvag-36-cine/`; la imagen, en la carpeta de salidas (`gvag-36/imagen-final-eevee.png`). EEVEE a 1920×1080, con el
equipo cargado: 105 s con 128 muestras y 54 a 80 s con 48. Unos 2,4 GB de RAM y 4,3 GB de GPU: dos Blender a la vez agotan la memoria.

Vale el camino (roca, cielo, mar, escala). **Aún no tiene el nivel pedido.** A corregir antes de animar, por orden:

1. **El faro entre la L y la I se lee como otra letra** («GALIIVELOP»). Sale de la palabra: en su propio islote, a un lado o detrás, y más imponente.
2. **El logotipo en una torre parece una valla publicitaria.** Propuesta: un bloque macizo celeste que sale del mar delante del nombre, tan alto como las letras,
   con la misma agua y la misma luz; el color exacto, solo en el último segundo.
3. **Cámara de frente y letras en fila:** plano. Más baja y en ángulo, con el nombre en perspectiva y más canto a la vista.
4. **Luz:** más noche y más contraste; un haz más ancho, con jirones de bruma, que recorte las letras.
5. **Acabado:** roca distinta en cada letra y con agua que escurre, espuma con volumen y letras reflejadas en el mar.

Para el vídeo, además: malla del mar para cualquier cámara, roca más fina para el primer plano, haz sin conos falsos y rociado que se mueva.

**La persona, al verla (2026-12-25):** las letras, de **roca blanca, tipo mármol**. Se hace así: acantilados de mármol blanco con vetas grises, cara del nombre
labrada y limpia, cantos rotos en bruto, base mojada y más oscura. El faro, también claro, se separa de ellas por distancia, luz y zócalo de piedra oscura.

**El logotipo, idea de la persona (2026-12-25):** es el **punto de la I**: una roca redonda de mármol blanco con el GV grabado en la piedra. Sustituye al bloque
celeste de la corrección 2. Se prueba el surco relleno de celeste y en piedra desnuda, y el haz del faro lo señala.

## Historia, idea de la persona (2026-12-25)

Sustituye a los cinco tiempos de «Dirección» y a las correcciones 1 y 3. **La cámara es alguien que navega en un barco**: a la altura de los ojos, meciéndose con
el oleaje, y todo en un solo plano.

1. **El faro nos ve.** De noche, desde el barco, pasamos cerca del faro, en primer plano. El haz gira y deslumbra a la cámara.
2. **Busca.** La luz se va hacia el horizonte y recorre el agua.
3. **Emerge el nombre.** Las letras de mármol salen del mar una a una, chorreando, y el haz las va enfocando.
4. **El logotipo.** La roca redonda con el GV queda como punto de la I y la luz llega a ella.
5. **Todo iluminado.** El nombre completo, quieto lo justo para leerse. Es la imagen final que se está haciendo.
6. **La ola.** Choca con las letras, las hunde otra vez y alcanza el barco: agua y espuma llenan la pantalla.

La pantalla llena de espuma puede servir de paso al vídeo que venga detrás, como la ola de la entrada de P-m0jhh7. La duración (unos 12 a 15 s, sin decidir) sale
de la prueba de movimiento. Lo más difícil: el agua que cae de cada letra y el choque de la ola.

## Imagen final, segunda versión (2026-12-25)

En `spike/gvag-36-cine` (a575f8e); en la carpeta de salidas, `gvag-36/`: `imagen-final-v2.png`, `prueba-emergiendo.png` (una letra a medio salir) y `piedras-v2.npz` (la
talla, para no repetirla). La persona vio un borrador casi igual y dijo «me gusta lo que veo, sigue así»; la definitiva está por enseñar.

- **Medido, con el equipo cargado:** 124 a 187 s a 1920×1080 con 128 muestras; 28 s a 960×540 con 48. 2,9 GB de RAM y 4,9 GB de GPU: un solo Blender a la vez.
- **Estimado, sin medir:** 35 a 50 s por fotograma con 32 muestras; la ola, 50 a 80 s.
- **Flojo:** el celeste del GV queda en `#5fa5c7` y no en `#1aa6df`; la piedra del punto casi toca la V; vetas oscuras en la segunda L y la O; las letras casi no se
  reflejan; brillos con grano en el mar; el agua que cae se confunde con el mármol.
- **Ya son parámetros:** altura y agua de cada letra, haz (también hacia la cámara), barca y tiempo. Sin construir: la ola final.
- **Sigue:** Previo a baja calidad de los seis momentos, para juzgar ritmo y movimiento, con la ola probada aparte.

## Previo en movimiento, primera versión (2026-12-25)

En `spike/gvag-36-cine` (7d34b08): `guion.py` lleva la línea de tiempo y `escena.py --serie` renderiza en un solo proceso y retoma si se corta. En la carpeta de
salidas, `gvag-36/previo-v1/`: `previo-v1.mp4` (momentos 1 a 5, 12,25 s, 640×360, 12 fotogramas por segundo) y `hoja-v1.png`. **Por ver la persona.**

- **Medido:** 9,9 s por fotograma con 28 muestras, 24,6 min en total; 2,6 GB de RAM y 3,8 GB de GPU, sin crecer. El brillo no parpadea.
- **Tiempos:** destello a 1,6 s; letras de 4,6 a 9,4; la luz llega al GV a 10,15; todo iluminado desde 11,3. De 12,2 a 14,5, sitio para la ola.
- **La piedra del GV sube encima de la I**, como un solo bloque, y su celeste se enciende cuando llega el haz.
- **Flojo:** el faro no impone (cabe entero, a 45 m o más); el destello es un velo azul que no ciega; las letras suben demasiado rápido para su tamaño y el agua las
  tapa cerca de 1 s; las que el haz deja atrás quedan apagadas; la barca vira deprisa; el haz sale de la lámpara en cuentas; brillos con grano en el mar.

## Historia, segunda vuelta de la persona (2026-12-25)

Tras el Previo v1. Manda sobre «Historia» donde no coincidan:

1. **La barca avanza hacia la costa**, con el faro delante.
2. **De repente el faro la ciega**, casi blanco total (pregunta 17), y ese destello le hace apartar la mirada hacia el horizonte del mar.
3. **Allí ve salir las letras** mientras el faro las va iluminando, más lentas y pesadas que en la v1 (pregunta 18).
4. **Se iluminan todas.**
5. **Un tsunami cubre las letras y arremete contra la barca**; el plano acaba lleno de agua y espuma.

**Cómo lo llevamos a la v2 (propuesta nuestra):** se nota el avance desde el primer segundo, con el faro creciendo en el cuadro y la costa en silueta detrás; el haz
llega sin avisar; la cámara se aparta de golpe y se asienta despacio en el mar vacío; unos 2 s por letra; giros más suaves después. La pregunta 19 (luz en las letras
que el haz deja atrás) sigue sin respuesta: se prueba con luz tenue, que es lo recomendado.

## Prueba de la ola (2026-12-25)

En `spike/gvag-36-cine` (f0dbd4a): `ola.py`, una malla aparte que crece, vuelca y se rompe; el mar de antes de 12,2 s no cambia. En la carpeta de salidas, `gvag-36/ola-v1/`:
`ola-v1.mp4` (4,25 s, 640×360, 12 fotogramas por segundo) y `hoja-ola-v1.png`. **A la persona le encanta** (2026-12-25): se conservan su tamaño,
su forma y su ritmo. Es un sí a la ola, no al movimiento entero, que se decide con la v2.

- **Medido:** 11,9 s por fotograma; 2,6 GB de RAM y 4,2 GB de GPU. Dura 3,5 s (de 12,2 a 15,7), no 2,3.
- **Vale:** crece tras las letras, las tapa, llega a la barca y el último fotograma es todo espuma, sin huecos.
- **Flojo:** cerca de 1 s, la pared rota parece hielo o nieve; el agua atraviesa las letras en vez de abrirse; va a unos 150 m/s; el paso a blanco dura unos 3 fotogramas.
- **Para la v2:** solo se retoca ese tramo, con rociones y bruma, sin cambiar el resto. Simular el agua solo si así no convence a la persona.

## Previo en movimiento, segunda versión (2026-12-26)

En `spike/gvag-36-cine` (9f5ecb3), del faro a la espuma. En la carpeta de salidas, `gvag-36/previo-v2/`: `previo-v2.mp4` (194 fotogramas, 16,17 s, 640×360, 12 por segundo) y
`hoja-v2.png`. **Vista por la persona** (2026-12-26): pide los cambios de abajo; nosotros solo lo hemos revisado en hojas, no en reproducción.

- **Tiempos:** avance hasta 3,3 s; destello a 3,33; mar vacío de 4,1 a 5,7; letras de 5,3 a 11,7; todo iluminado a 12,1; ola desde 12,6; todo espuma desde 15,7.
- **Vale:** el faro crece hasta salirse del cuadro; el blanco dura 4 fotogramas (0,33 s) y es uno solo; letras de 2,1 s con luz tenue detrás del haz; el nombre entero se ve unos
  1,7 s; la ola es la de `ola-v1`, sin cambios.
- **Corte escondido:** en pleno blanco, la barca salta de 36 a unos 78 m del faro, porque el encuadre final pide el faro entero. Deja de ser un solo plano.
- **Flojo:** el giro de la mirada queda casi dentro del blanco y se ve poco; al volver, el faro asoma más pequeño por la derecha 2 o 3 fotogramas; la costa se ve poco; franjas
  oscuras en algunas letras con luz tenue; la pared de la ola sigue pareciendo hielo de 14,3 a 15,4 s (se probó bruma por encima, borraba el relieve y quedó apagada).
- **Medido:** 15,7 s por fotograma, 51 min en total; 2,6 GB de RAM y 4,8 GB de GPU.

## Cambios de la persona para la v3 (2026-12-26)

Mandan sobre todo lo anterior donde no coincidan. Lo que no se nombra aquí «lo ve genial» y se conserva.

1. **Un solo plano, sin corte** ni salto de sitio en el destello.
2. **La barca sigue apuntando al faro.** Lo que gira hacia el mar es la cabeza de quien mira, no la barca.
3. **La luz hace el recorrido entero, a la vista:** el foco nos da y ciega, pasa de largo y sigue barriendo hasta el mar del fondo. No puede estar ya en las letras al volver.
4. **Recuperar la vista:** deslumbrado, ve el faro borroso mientras la luz sigue avanzando; recupera el foco y ve que el haz se ha parado en un punto del mar.
5. **De ese punto emerge la primera letra**, y así todas.
6. **La ola, más lenta:** llega poco a poco. Cambia el ritmo aprobado en `ola-v1`; la forma y el tamaño se conservan.
7. **Las gaviotas gustan mucho;** cuando la ola está llegando, escapan.
8. Las letras que el haz deja atrás conservan la luz tenue (pregunta 19).

**Cómo lo llevamos (propuesta nuestra):** la barca recorre una sola línea hacia el faro y acaba donde pide el encuadre final, así que empieza más lejos; la proa queda abajo a la
derecha, bajo el faro, cuando la mirada va al mar. Si un faro enorme al principio y el plano continuo chocan, gana el plano continuo.

## Previo en movimiento, tercera versión (2026-12-26)

En `spike/gvag-36-cine` (2c82d25), un solo plano. En la carpeta de salidas, `gvag-36/previo-v3/`: `previo-v3.mp4` (245 fotogramas, 20,42 s, 640×360, 12 por segundo),
`hoja-v3.png` y `pase/`. **Por ver la persona;** nosotros solo lo hemos mirado en hojas, no en reproducción.

- **Tiempos:** blanco a 3,58 s; faro borroso desde 4,0; el faro sale de cuadro a 5,5; vista recuperada a 6,0; haz parado en el mar a 6,75; la G se ve desde 7,6; GV sobre la I a 10,3;
  nombre entero a 13,6; la ola se ve desde 15,3; gaviotas en fuga de 15,3 a 16,75; la ola cubre las letras hacia 18; todo espuma desde 19,83.
- **Comprobado fotograma a fotograma, de 3,3 a 8,25 s:** no hay corte; el haz pasa de largo y llega al mar, a la vista; de ese punto sale la G; la proa queda abajo a la derecha.
- **Flojo, según quien lo hizo:** la pared rota de la ola sigue pareciendo hielo (18,2 a 19,5); gaviotas pequeñas hasta las 17 s; el haz vuelve deprisa al GV (12,7 a 13,3); la lámpara del
  faro asoma en la espuma 2 fotogramas (19,67 y 19,75).
- **Medido:** 7,6 s por fotograma de media (la mitad que la v2, por la bruma); 2,6 GB de RAM y 4,3 GB de GPU.
- **Revisión de director (Fable, 2026-12-26):** cumplen los puntos 1 a 5 y 8; el 7, justo; el 6, a medias. No tocar: el destello, la pausa del mar vacío, el ritmo de las letras, el
  encuadre final y la ola creciendo hasta los 18 s.
- **Se corrige en la v3b** (`gvag-36/previo-v3b/`, mismo subagente): la ola no llega a la barca, sino que la espuma brota de golpe ante la cámara (18,4 a 19,8); la lámpara se ve
  a través de la espuma; el mar se ve nítido antes que el faro (4,9 a 5,8). Las cuestiones de gusto, preguntadas a la persona en `docs/questions.md`.

## Previo v3b: el final de la ola (2026-12-26)

En `spike/gvag-36-cine` (091c8d8). En la carpeta de salidas, `gvag-36/previo-v3b/`: `previo-v3b.mp4` (252 fotogramas, 21 s) y `hoja-v3b.png`. **Es la que tiene que ver la persona.** Igual que la
v3 salvo de 3,58 a 6,25 s (desenfoque) y desde 18,42 (ola).

- **Comprobado en hoja:** el agua llega al islote a 19,25 s, cubre y apaga el faro hacia 19,5, toca la barca a 19,67 y lo llena todo desde 20,2; no queda punto blanco de la lámpara; el
  desenfoque es parejo.
- **Flojo:** picos en la espuma que parecen tela o montañas (19,58 a 19,75); el frente, plano y gris de 19,2 a 19,5; el faro desaparece en unos 3 fotogramas.
- **Medido:** 8,0 s por fotograma; 2,8 GB de RAM y 4,3 GB de GPU. Las carpetas `ensayo-v3b-*` se pueden borrar cuando la persona dé el sí.

## Cambios para la v4 (2026-12-26)

La persona contesta «ok» a las preguntas 22 a 25. No ha dicho aún el sí al movimiento: se le pide con la v4.

1. **Gaviotas:** el doble de grandes en el cuadro, o más cerca, y 3 o 4 a la vista desde el segundo 13, para que la huida tenga un antes.
2. **Faro borroso:** unos 0,4 s más en pantalla mientras se recupera la vista. La pausa del mar vacío y el ritmo de las letras no se acortan: lo de detrás se retrasa.
3. **Haz final:** se queda en el GV; la vuelta desde la última letra, más lenta.
4. **Nuestro:** quitar los picos de la espuma (19,58 a 19,75 de la v3b), dar relieve al frente gris (19,2 a 19,5) y que el faro tarde algo más en desaparecer.
5. **La pared que parece hielo** se deja para después del sí al movimiento.

## Previo en movimiento, cuarta versión (2026-12-26)

En `spike/gvag-36-cine` (0fad9ab). En la carpeta de salidas, `gvag-36/previo-v4/`: `previo-v4.mp4` (263 fotogramas, 21,92 s) y `hoja-v4.png`. Lleva los cuatro cambios. **Pendiente del sí de
la persona al movimiento** (pregunta 26).

- **Tiempos:** blanco de 3,58 a 3,92 s; el faro sale de cuadro a 5,9; la G asoma a 8,0; vuelta del haz al GV de 13,1 a 14,5; la ola se ve desde 16,5, tapa las letras hacia 19,0, cubre
  el faro de 20,25 a 20,75 y lo llena todo desde 21,25.
- **Ola 6 fotogramas más tarde** de lo pedido, para que la vuelta lenta del haz no quite lectura al nombre (2,75 s).
- **Revisión de director (Fable):** cumple los cuatro cambios y los 8 puntos; ningún fallo que impida aprobar el movimiento.
- **Para después del sí:** la pared que parece hielo y el frente que parece ladera nevada (20,0 a 20,6); el borde duro de la mancha del haz sobre la ola (20,25 a 20,5); el tamaño
  de las gaviotas, a juzgar en un fotograma a calidad final.

## Sí al movimiento (2026-12-26)

La persona aprueba el movimiento de la v4 y sigue las recomendaciones de las preguntas 26 a 28: la espuma del final dura 0,5 s más y la intro es una **pieza aparte**; la entrada corta de
P-m0jhh7 sigue en grabado. Espera que la calidad final tenga el realismo y las texturas que al Previo le faltan, que «no parezca un CGI».

- **Sigue:** aspecto del agua de la ola y seis fijas a 1920×1080 (carpeta de salidas, `gvag-36/aspecto-v1/`), encargadas a un subagente. Con ellas la persona aprueba el fotograma, y solo entonces hay
  Render entero.
- **Coste del Render, estimado:** a 30 fotogramas por segundo son unos 670. Con lo medido en la imagen final v2 (124 a 187 s, 128 muestras), de 23 a 35 horas; con 32 muestras (35 a 50 s, sin medir), de 7 a
  9. Se vuelve a calcular con las fijas nuevas.

## Aspecto del agua, primera versión (2026-12-26)

En `spike/gvag-36-cine` (574ee68). En la carpeta de salidas, `gvag-36/aspecto-v1/`. **A medias:** Claude Code paró la tanda por falta de memoria en la máquina.

- **Hecho a 1920×1080:** 2,5, 9,5 y 15,3 s. **Falta:** 18,7, 19,3 y 20,3, y la prueba de desenfoque de movimiento (`--obturador 180:8:24`, escrita y sin ejecutar; hoy la escena no tiene).
- **La resolución sola no arregla la ola:** a 1920×1080 seguía pareciendo hielo y nieve. Con el material nuevo, en ensayos a 960×540: a 19,3 se lee como agua; a 20,3, como agua revuelta con humo plano
  (ensayo anterior al último retoque); a 18,7 la cresta aún recuerda a roca. La ola nueva no se ha visto en movimiento.
- **Espuma final** 0,5 s más larga: 269 fotogramas a 12 por segundo, 22,42 s.
- **Lo que aún delata el CGI:** 2,5, acantilado con pliegues de cortina y haz de borde limpio; 9,5, poca agua cayendo de las letras; 15,3, mármol muy blanco e igual; 18,7, el agua no se abre contra
  las letras; 19,3, junta recta con el mar; 20,3, falta encaje y gotas cerca.
- **Coste a 128 muestras, con la máquina cargada:** de 147 a 213 s por fotograma y 412 a 20,3 (la ola, medida con el material anterior), más 5 a 10 s de montaje. A 30 fotogramas por segundo son unos 673:
  **alrededor de 40 horas**, estimado. Con menos muestras, sin medir.

## Render entero (2026-12-29)

`gvag-36/final-v1/intro-v1.mp4` en la carpeta de salidas: 539 fotogramas a 1920×1080 y 24 por segundo, 22,46 s, 64 muestras con `--limpia color`, sin obturador y sin sonido. Código de
`spike/gvag-36-cine` (`f9a0344`), congelado en `final-v1/codigo-1228/`. **Aprobado por la persona (2026-12-29): «me vale».** Una tanda murió por falta de memoria del equipo (00:23) y `noche.sh` la relanzó solo.
Mirado en hojas de contacto, no en reproducción: la ola se lee como agua; sin saltos de brillo sueltos.

## Cuándo se usa cada intro (la persona, 2026-12-29)

- **Esta, 3D y de cine:** vídeos animados de calidad.
- **La de la Torre de Hércules en grabado** (entrada corta de P-m0jhh7): todo lo demás, lo formativo o informativo (tutoriales, demos).
- Sonido con licencia libre para uso comercial: aprobado. No hay versión corta: la intro es la que es (la persona, 2026-12-29).

## Sonido (2026-12-29)

`gvag-36/final-v1/intro-v1-sonido.mp4` en la carpeta de salidas: el Render aprobado, con el vídeo copiado sin recodificar y audio AAC a 48 kHz. -16,1 LUFS integrados, pico
-1,8 dBTP, fundidos de entrada y salida. La mezcla se rehace con `python3 -I gvag-36/sonido/mezcla.py`. **Falta que la persona la escuche**; colocación comprobada con
`ebur128` y espectrograma, no de oído.

Todo de Freesound, versión MP3 de escucha (sin cuenta), con licencia CC0 1.0 comprobada en la página de cada sonido. Nada sintetizado: la tensión previa al destello
es el golpe puesto del revés. Sin música.

| Uso | Archivo | Autor | URL | Licencia |
|---|---|---|---|---|
| Mar de noche | Waves crashing on a rocky shore - Reunion Island | nyoz | https://freesound.org/people/nyoz/sounds/615750/ | CC0 |
| Agua junto a la barca | waterfront rocky seashore waves close | teatov | https://freesound.org/people/teatov/sounds/830368/ | CC0 |
| Crujido de la barca | 080101-rowing boat various paddles creak6-M | martian | https://freesound.org/people/martian/sounds/234361/ | CC0 |
| Destello y golpe de la ola | Cinematic Impact | deleted_user_3277771 | https://freesound.org/people/deleted_user_3277771/sounds/177242/ | CC0 |
| Retumbo de letras y ola | bass rumble deep subterranean subsonic | kyles | https://freesound.org/people/kyles/sounds/453405/ | CC0 |
| Letras que salen y rompiente | waterFLOSH | PPWEISS | https://freesound.org/people/PPWEISS/sounds/161717/ | CC0 |
| Chorreo de las letras | Water Pouring Onto Stone | TheWoodlandNomad | https://freesound.org/people/TheWoodlandNomad/sounds/363119/ | CC0 |
| Ola que crece | Raging Ocean from the Cliffside in Big Lagoon, CA 2 | CVLTIV8R | https://freesound.org/people/CVLTIV8R/sounds/859143/ | CC0 |
| Rompiente y espuma | Beach Waves Crashing and Fizzing | flumpytripod | https://freesound.org/people/flumpytripod/sounds/845414/ | CC0 |
| Gaviotas | Möwen | schneidi67 | https://freesound.org/people/schneidi67/sounds/394373/ | CC0 |
| Gaviotas | seagull 2 fx | Snapper4298 | https://freesound.org/people/Snapper4298/sounds/166710/ | CC0 |
| Gaviotas | seagulls | nthnlsctt | https://freesound.org/people/nthnlsctt/sounds/561797/ | CC0 |

### Segunda versión del sonido (2026-12-29)

La persona oyó la primera: «un ruido raro de fondo, parece una gallina» y «a las letras les falta fuerza, no está bien casado». `intro-v2-sonido.mp4` (la primera no se toca), con
`python3 -I gvag-36/sonido/mezcla-v2.py`: -16,2 LUFS, pico -1,9 dBTP, vídeo copiado sin recodificar.

- **La gallina, hipótesis sin confirmar de oído:** las risas de gaviota repetidas (`seagull 2 fx`) o el crujido de la barca (martian). Fuera los dos, y también `seagulls` (nthnlsctt);
  quedan solo gritos de `Möwen`, a partir de 13,9 s. Fragmentos para identificarlo en `gvag-36/sonido/sospechoso-*.wav`.
- **Letras:** cada una con golpe grave, salida de agua y cascada de 1,75 s, con paneo de izquierda a derecha y tono distinto; rompen a los 7,81, 8,37, 8,93, 9,68 (I y GV), 10,03, 10,57,
  11,11, 11,63 y 12,13 s (`guion.py` y fotogramas). El resto baja mientras salen. Sobre el fondo (>150 Hz): golpe de +10,5 a +15,8 dB y cascada de +8,6 a +13,7 dB.
- **Sintetizado:** el golpe grave de cada letra (seno descendente, `aevalsrc`). Las demás fuentes son las de la tabla.

**El sonido no se hace aquí (la persona, 2026-12-29):** es de `galivelop-music-generator`. Las mezclas de la sección «Sonido» no se usan.
