# DDD: galivelop-anime-generator

> **Estado:** aprobado por la persona (2026-12-24), con las decisiones D-1 a D-17. Se escribió desde `galivelop-video-generator` (GVV-30). Lo que sigue
> abierto está en `docs/records/pending.md`; un cambio de vocabulario o de reparto se consulta con ella.

## 1. Propósito

Hacer la animación y el 3D de los proyectos Galivelop **con un mínimo de calidad que se mide y sube**, y entregarlos como planos listos para montar.

Nace de un límite concreto: `galivelop-video-generator` anima páginas web y las graba. Con eso salen rótulos, esquemas y capturas con cámara, pero no
un objeto con volumen y luz, un tráiler con ambiente ni un personaje que actúa. Ese oficio pide modelos, esqueletos, escenas y horas de render, y su
propio sitio donde probar y aprender.

**Hecho cuando** otro repo pide un plano por `gvsd` y recibe sus fotogramas, con la duración y el encuadre exactos, aprobados por la persona y con
lo necesario para volver a sacarlos.

## 2. Lenguaje del dominio

| Término | Qué es |
|---|---|
| **Encargo** | Lo que se pide: uno o varios Planos, para qué vídeo, con qué marca y para cuándo. Llega por `gvsd` |
| **Plano** | La unidad de trabajo y de entrega: una toma continua de cámara, con su duración en fotogramas, tamaño y fondo (opaco o transparente) |
| **Escena** | Lo que hay delante de la cámara: Modelos, luz, cámara y movimiento. Un Plano sale de una Escena; una Escena puede dar varios |
| **Modelo** | Un objeto en 3D con sus materiales: el faro, un logotipo, una pantalla |
| **Personaje** | Un Modelo con Esqueleto y su hoja: proporciones, gestos y qué no hace nunca |
| **Esqueleto** | Los huesos y controles que permiten mover un Personaje |
| **Motor** | Lo que convierte la Escena en fotogramas. Ver la sección 6 |
| **Previo** | El Plano en bruto: formas simples y movimiento definitivo, sin materiales. Barato; aquí se decide la cámara y el tiempo |
| **Render** | Sacar los fotogramas definitivos |
| **Nivel** | Cuánta calidad se pide al Render: `previo`, `estable` o `alto`. Cada uno, con su tiempo por fotograma medido |
| **Medidas** | Control automático que descarta un Plano. No dice si gusta |
| **Visionado** | La persona mira el Plano y lo aprueba o lo devuelve |
| **Ficha** | Lo que acompaña a cada Plano: Motor y versión, Escena, semilla, Nivel, tiempos, licencia de cada Modelo y Medidas |
| **Biblioteca** | Los Modelos y Personajes aprobados. Se mira antes de hacer uno nuevo |

**Montaje**, **rótulo**, **guion gráfico** y **entrega del vídeo** son palabras de `galivelop-video-generator`: aquí no se usan para otra cosa.

## 3. Recorrido

Encargo → mirar la Biblioteca → Modelos que falten → Previo → Visionado del Previo → materiales y luz → un fotograma en Nivel `alto` → Visionado del
fotograma → Render → Medidas → Visionado → Entrega por `gvsd` → Modelos nuevos a la Biblioteca

El Previo y el fotograma suelto están para eso: que ninguna noche de Render se gaste en algo que la persona no ha visto.

## 4. Invariantes

1. No hay Render entero sin Previo y fotograma aprobados por la persona.
2. Ningún Plano sin Ficha, y con ella se puede volver a sacar.
3. Ningún Modelo, textura ni movimiento sin licencia apuntada que permita uso comercial y repo público. Si no se sabe, no se usa.
4. La duración y el encuadre del Encargo se cumplen al fotograma: el montaje cuenta con ellos.
5. Los Planos no llevan texto: los rótulos los pone el montaje, en cada idioma. Lo escrito en un objeto (una caja, una pantalla) se pide en el Encargo.
6. La marca es la del repo del que trata el Plano y manda sobre el gusto del agente.
7. Se genera en local; ningún Encargo sale a un servicio externo.
8. No se imita a un estudio, una serie ni un personaje ajenos, y no se representa a personas reales.
9. Un Plano que no pasa las Medidas no se enseña a la persona.
10. Quien pide es el cliente: se hace lo que pide, o mejor. Si la máquina no da, se dice con el tiempo medido y la mejor alternativa.
11. La máquina se comparte: el Render pide turno con `gvrun`.

## 5. Alcance

- **Dentro:** Modelos, materiales, luz, cámara, Personajes, Esqueletos, movimiento, simulación sencilla (agua, humo, tela) y Render; la Biblioteca; las
  medidas de calidad y tiempo.
- **Fuera:** diseñar y montar el vídeo, rótulos, esquemas y datos animados en 2D, sonido, subtítulos y miniatura (`galivelop-video-generator`); imágenes
  fijas (`galivelop-image-generator`); voz (`galivelop-voice-generator`); música y sonidos (`galivelop-music-generator`); publicar.

**Dónde está la raya con el vídeo:** si se dibuja en un plano y lleva palabras o cifras, lo hace `galivelop-video-generator`. Si tiene volumen, luz o un
personaje, se hace aquí. Un personaje dibujado en 2D también es de aquí.

| Caso | Quién |
|---|---|
| Un esquema cuyas cajas se mueven | vídeo |
| El faro de Galivelop con la cámara dando la vuelta | aquí |
| Una captura de un programa que se inclina en perspectiva | vídeo |
| Esa captura dentro de un aparato en 3D, con reflejos | aquí; la captura la manda vídeo |
| Tráiler de un juego | vídeo diseña y monta; aquí, los planos con volumen y ambiente |
| Un personaje que habla | aquí la actuación, con el audio y los tiempos de `galivelop-voice-generator` que manda vídeo |

## 6. Motor

Sin decidir del todo. Lo mirado, con sus fuentes, está en `docs/research/`. **Blender 5.2.6 con EEVEE y Vulkan ya pinta sin ventana en esta máquina**: el faro
plano, a 1920×1080, en 1,4 s por fotograma (16 fotogramas de 60, con la máquina cargada). La de referencia es una Steam Deck: 8 hilos, 14 GB de memoria compartida con la GPU y sin permisos de administrador.

| Candidato | Para qué | Lo que se sabe | Lo que falta por saber |
|---|---|---|---|
| **Blender con EEVEE** (LTS 5.2, el `tar.xz` oficial) | El principal: Modelos, Personajes, Esqueletos, simulación | Se descomprime y funciona sin instalar; las Escenas se escriben en Python; la Deck cumple los mínimos | Cuánto tarda en grabado y en realista, cuánta memoria pide y si repite los mismos píxeles |
| **Blender con Cycles** | Imágenes fijas de mucha calidad | Aquí va por CPU: entre 441 y 1.499 s por imagen en escenas de banco de pruebas publicadas | Cuánto baja con escenas sencillas, pocas muestras y quitarruido |
| **Three.js en el navegador** | Objetos y marca, sin salir del motor de vídeo | El Chromium de Playwright usa la GPU de la Deck sin ventana (medido); repite el fotograma idéntico | La biblioteca en sí no se ha probado; no trae herramientas para modelar ni animar personajes |
| **Godot, modo película** | Algo tipo juego | Licencia MIT; saca fotogramas fijos | Si funciona sin ventana |

**Propuesta:** Blender con EEVEE como Motor principal y Three.js para objetos sencillos, si la prueba lo confirma. **Generar Modelos con IA en local, no
por ahora:** lo mirado pide CUDA o más memoria de la que hay.

**La prueba que decide** es el primer trabajo de este repo: el mismo faro sencillo, girando 2 s, en Blender con EEVEE y en Three.js, más un fotograma en
Cycles. Se mide segundos por fotograma, memoria, si dos Renders salen iguales y cuál prefiere la persona. Con turno de `gvrun` y sin otros trabajos.

Un guion que use la API de Blender (`bpy`) y se publique tiene que llevar una licencia compatible con la GPL; la MIT de este repo lo es. Lo que se
renderiza es de quien lo hace.

## 7. Contrato con quien pide

**Encargo**, por Plano: `id`, para qué escena del vídeo, qué se ve y qué tiene que hacer sentir, `frames` y `fps`, `size`, `background` (`opaque` o
`transparent`), marca, referencias, marcas de tiempo a las que algo tiene que ocurrir (un golpe de música, una sílaba), fecha y qué no puede salir.

**Entrega**, por Plano: los fotogramas en PNG numerados desde 0, su Ficha, un vídeo ligero para verlo y, si sirve de fondo a un rótulo, la zona que
queda lisa. Los fotogramas van fuera de git, en una carpeta del equipo con sus sumas sha256 (D-15); en el commit que entrega `gvsd` van la Ficha y la Escena, porque `gvsd`
solo entrega lo que está en git.

Quien pide manda la duración cerrada **después** de tener la voz y la música: rehacer un Plano por medio segundo puede costar otra noche.

## 8. Cómo se sabe si es bueno

**Medidas** (las hace un script): número de fotogramas y tamaño exactos; ninguno vacío, repetido por error o a medias; sin saltos bruscos de luz entre
fotogramas seguidos; ruido por debajo de un umbral; bordes limpios en los transparentes; mismo resultado al repetir un fotograma suelto.

**Marcador:** una tabla en `docs/records/` con cada Plano hecho: tipo de pieza, Nivel, segundos por fotograma, vueltas hasta el sí y nota de la persona
(1 a 5). Es lo que dirá en qué es fuerte el estudio y en qué no, y cuál es el **mínimo estable**: el Nivel más barato que la persona aprueba.

## 9. Lo que hace falta

| Pieza | Para qué | Cuándo |
|---|---|---|
| El Motor, fuera del sistema y con versión fijada | que un Plano se pueda rehacer meses después | 0.1.0 |
| Escenas escritas como código | que se revisen, se repitan y las haga un agente | 0.1.0 |
| Orden de Previo y de fotograma suelto | decidir en minutos | 0.1.0 |
| Render por tandas que se reanuda si se corta | noches enteras en una máquina compartida | 0.1.0 |
| Ficha y comprobación básica (número, tamaño y repetidos) | poder rehacer un Plano y no entregarlo incompleto | 0.1.0 |
| Medidas completas | no enseñar Planos rotos | 0.2.0 |
| Biblioteca con licencias | no modelar dos veces lo mismo | 0.2.0 |
| Formato cerrado de Encargo y Entrega, con su comprobador | que otro repo pida sin preguntar | 0.2.0 |
| Materiales y luz de cada marca | que todo parezca de la misma casa | 0.3.0 |
| Esqueletos y movimiento | Personajes que actúan | 0.4.0 |
| Boca con la voz y gestos | Personajes que hablan | 0.5.0 |

## 10. Versiones

En `docs/roadmap.md`.

## 11. Riesgos

- **Tiempo de Render.** A 30 fotogramas por segundo, 10 s son 300 fotogramas: a 10 s cada uno, 50 minutos; a 100 s, más de 8 horas. Todo depende de una cifra
  que aún no se ha medido.
- **Que quede peor que el 2D.** Un 3D pobre se nota más que un buen dibujo plano. Por eso el marcador compara, y se puede decir «esto, en 2D».
- **Personajes.** Es lo más caro y lo que peor envejece si sale regular; van después de objetos y ambiente.
- **Licencias.** Muchos modelos «gratis» no dejan uso comercial o republicar el archivo.
- **Disco.** Un segundo a 1920×1080 en PNG ocupa entre 16 y 67 MB (medido en imágenes 2D); no hay tope, pero se borran los intermedios al aprobar el Plano, y la Ficha permite
  rehacerlos. Lo generado va a la tarjeta SD (D-15).

## 12. Preguntas abiertas

Las rondas de preguntas están en `docs/questions.md`. De las cinco del borrador, la 1 y la 2 las decide la persona ante dos fijas del faro (GVAG-4); la 4 pasa a la
versión que compara las tres vías de Personaje, y la 5 está contestada (D-11).

1. **¿Cabe el 3D en la marca?** La hoja de marca de Galivelop de `galivelop-image-generator` prohíbe hoy en las imágenes los degradados, las
   sombras y el 3D. Propuesta: permitirlo en vídeo con reglas propias (formas simples, tintas de la marca, luz plana y sin brillos de plástico), y
   decidirlo ante dos fotogramas del faro, uno con sombreado plano y otro realista.
2. **¿Qué aspecto tiene la casa?** Plano como un dibujo, maqueta de papel o realista. Propuesta: sombreado de dibujo, que va con la marca y pide menos
   Render; realista, solo en tráileres.
3. **¿Los archivos de Modelo van en git?** Propuesta: en git, las Escenas como código y los Modelos propios pequeños; lo pesado, en una release.
4. **¿Quién es el primer Personaje?** Propuesta: ninguno hasta la 0.4.0, y que nazca de un encargo.
5. **¿El nombre se queda?** «Anime» se entiende como animación japonesa, y aquí cabe toda la animación. Propuesta: dejarlo si gusta; cambiarlo cuesta poco
   ahora y más cuando lo pidan otros repos.

## Decisiones

- **D-1** (persona, 2026-12-24): la animación y el 3D viven en su propio repo, público, y no en `galivelop-video-generator`. La persona dejó la decisión
  al criterio del agente, y este dijo que sí.
- **D-2** (persona, 2026-12-24): se prueban todos los tipos (objetos y marca, tráiler, personajes) y se ve en cuáles es fuerte y en cuáles no.
- **D-3** (persona, 2026-12-24): se empieza por cosas simples y la calidad sube midiéndola. El Render tarda lo que haga falta, pero se busca el mínimo
  estable para ser productivo.
- **D-4** (persona, 2026-12-24): se puede probar Blender en la máquina, y se valoran más herramientas.
- **D-5** (persona, 2026-12-24): las entregas con fecha van primero, y cada mejora grande se estrena en un vídeo real.
- **D-6** (persona, 2026-12-24, Q-1): se acepta P-m0jhh7, la entrada y el cierre con el faro, como piloto para ver hasta dónde se llega y cuánto tarda.
- **D-7** (persona, 2026-12-24, Q-2 y Q-3): este repo crea y maqueta las animaciones, y `galivelop-video-generator` monta el vídeo. Es quien pide casi siempre; en el
  futuro quizá pidan Tarkor o las páginas web. Los contenidos que falten se buscan en los demás repos o se les piden.
- **D-8** (persona, 2026-12-24, Q-4): un aspecto por marca; el de Galivelop se elige ante dos fotogramas del mismo faro, grabado y realista.
- **D-9** (persona, 2026-12-24, Q-5): se prueban las tres vías de Personaje (3D con acabado de dibujo, 2D por piezas y mezcla) y se comparan en tiempo y resultado.
- **D-10** (persona, 2026-12-24, Q-6): manda lo que se pida; entre encargos se reúnen herramientas, modelos, investigaciones y skills de GitHub que se puedan reutilizar.
- **D-11** (persona, 2026-12-24, Q-7): el nombre se queda y el prefijo es `gvag-`.
- **D-12** (persona, 2026-12-24, Q-8 y Q-13): el orden de versiones y lo que cierra la 1.0.0 son los de `docs/roadmap.md`.
- **D-13** (persona, 2026-12-24, Q-9): de lo ajeno se copian solo partes leídas enteras, con el commit fijado y su licencia, sin instaladores. Lo que pueda vivir
  de forma determinista en el proceso se prefiere a una skill; el caso concreto queda a criterio del agente.
- **D-14** (persona, 2026-12-24, Q-11): de día se usa la máquina todo lo que se necesite; los ciclos más largos se dejan para la noche si hace falta.
- **D-15** (persona, 2026-12-24, Q-12): sin tope de disco, limpiando la basura cuando toque. Según el Aviso A-9pjrgb, lo generado va a la tarjeta SD, con
  la ruta en la configuración local, fuera del repo, y comprobando antes que está montada; el Motor y el repo, en el disco interno.
- **D-16** (persona, 2026-12-24, Q-10): se piden a `galivelop-voice-generator` los tiempos de cada sonido (P-59774g).
- **D-17** (persona, 2026-12-24): se trabaja de rama de trabajo a pull request, rama de versión, pull request y `main`. La regla está en `AGENTS.md`.
