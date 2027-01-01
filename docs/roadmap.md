# Roadmap: de la 0.0.0 a la 1.0.0

> **Estado:** orden y cierre de la 1.0.0 aprobados por la persona (2026-12-24, Q-8 y Q-13 en `docs/questions.md`). Ninguna versión tiene fecha.

**Reglas del orden**

- Lo que pide otro repo va primero; lo demás se mueve.
- Cada versión se cierra con un Plano visto y aprobado por la persona, y con sus cifras en el Marcador: tiempo de trabajo, segundos por fotograma, vueltas y nota.
- Cada versión incorpora al menos una herramienta, modelo o skill ajena ya evaluada (la fila «Taller»).
- Lo que un guion pueda hacer siempre igual se hace con un guion y su test; una skill queda solo para lo que pide criterio.
- Si falta un contenido, primero se mira en los demás repos y luego se pide por `gvsd`.

## `0.0.0` «Base»

**Hecho cuando** el DDD y este roadmap están aprobados y en `main`.

| ID | Tarea | Estado |
|---|---|---|
| GVAG-2 | Roadmap, DDD al día e investigación de técnicas, skills y repos | hecha |

## `0.1.0` «El faro» (piloto)

**Hecho cuando** `galivelop-video-generator` recibe la entrada y el cierre de P-m0jhh7, la persona los prefiere a la pareja 2D, y se sabe cuánto ha costado cada aspecto.

| ID | Tarea | Estado |
|---|---|---|
| GVAG-1 | Prueba del Motor: el mismo faro plano, en grabado y realista con EEVEE, más Three.js y un fijo en Cycles. Segundos, memoria y si dos Renders salen iguales. Confirmar antes la suma del paquete de Blender | hecha |
| GVAG-3 | Órdenes propias: fotograma suelto, Previo y Render por tandas cortas que se reanudan, con turno de `gvrun`. Carpeta de salida configurable, en la tarjeta SD, y orden de limpieza que enseña lo que va a borrar | hecha |
| GVAG-4 | Dos fijas de la entrada (grabado y realista): la persona elige el aspecto de Galivelop y si el 3D cabe en su marca | hecha |
| GVAG-5 | Escena del faro: torre, rocas, mar que se mueve, haz que ilumina y ola, con los tiempos como datos | hecha |
| GVAG-37 | El muelle del `cierre`, con más calidad: tablas y pilotes desiguales, espuma al pie y tonos separados | hecha |
| GVAG-38 | El faro de los dos Planos es la Torre de Hércules, modelada a mano | hecha |
| GVAG-39 | La consola del `cierre` recuerda a una Steam Deck, sin logotipos ni letras | hecha |
| GVAG-40 | El agua de día de los dos Planos, a la altura del faro y el muelle: profundidad, luz del sol, reflejos y espuma | hecha |
| GVAG-41 | El agua que hace el corte en los dos Planos, rehecha con volumen, luz y espuma de verdad | hecha |
| GVAG-42 | La entrada, más despacio y con un haz de luz bien hecho | hecha |
| GVAG-6 | Previo de los dos Planos y Visionado con los textos y el sonido de vídeo | hecha (2026-12-29) |
| GVAG-7 | Render por capas (`fondo`, `haz`, `ola`), Ficha y comprobación de número, tamaño y repetidos; Entrega de P-m0jhh7 | hecha |
| GVAG-8 | Taller: guiones propios con tests a partir de lo que sirva de `scenario-labs/skills` y `EL4CTEO/blender-skills` (revisión por hojas de imágenes, encuadre, tandas), leído entero, con el commit fijado y su licencia. Skill `gvag-` solo si queda algo que pida criterio | hecha |

## `0.2.0` «Se puede pedir»

**Hecho cuando** otro repo pide un Plano con un Encargo comprobado por un script y recibe la Entrega sin preguntas de ida y vuelta.

| ID | Tarea | Estado |
|---|---|---|
| GVAG-36 | Intro de estudio: faro realista, cámara de cine, luz en el aire, letras y logotipo en 3D. Prueba en vídeo para que la persona elija | en marcha: la prueba está aprobada; falta rehacerla con ficha y tests, y el sonido (P-nza5wd) |
| GVAG-9 | Encargo y Entrega con esquema versionado y comprobador; sirve para vídeo, Tarkor y webs | hecha |
| GVAG-10 | Medidas completas: parpadeo, saltos de luz, ruido, bordes de transparencia y bucle cerrado | hecha |
| GVAG-11 | Biblioteca con licencia y origen por Modelo, textura y movimiento, con comprobador | hecha |
| GVAG-12 | Marcador: tiempo, Nivel, vueltas y nota de cada Plano | hecha |
| GVAG-13 | El faro en vertical y cuadrado, y el cierre de 8 s, sin rehacer la Escena | hecha |
| GVAG-14 | Taller: reunir Modelos y movimientos CC0 (Quaternius, KayKit, Poly Haven, ambientCG) y evaluarlos | hecha |
| GVAG-46 | Las caídas y la entrada por turno de «la cola de la fragua», para `video-generator` (P-cs38c1), antes del 2027-01-17; dibujos de `image-generator` el 10 | pendiente |
| GVAG-47 | La apertura de Tarkor animada (tormenta en la hondonada; el niño cae de rodillas y grita), para `video-generator` (P-ty62py); poses pedidas en P-hrfeqw | pendiente |
| GVAG-48 | El dado de hueso en 3D de «Grito mi nombre»: tres caídas (4, 3 y 14), para `video-generator` (P-8krm3a), objetivo 2027-01-07, detrás de GVAG-47 | hecha (2027-01-01) |
| GVAG-49 | Los diez efectos de «Grito mi nombre» (ecos, arena, remates del dado, Aullador), para `video-generator` (P-2m6sgx), por partes; muestra `eco-1-piedras`, objetivo 2027-01-05 | pendiente |
| GVAG-50 | El diseño de nuestra app con la idea base de la de vídeo (P-58kmp8), solo documento, detrás de GVAG-49 | pendiente |
| GVAG-44 | Leves de la ola (`ola.py`, `borde.py`): canto celeste fino en `entrada`, escalón de `alto_pared`, avance desigual de los borbotones y masa de espuma cortada. Cambia la imagen: pide Previo y sí | hecha (2026-12-29) |
| GVAG-45 | Mejora de la `entrada`: que el texto no se vea ya puesto, sino que aparezca con el barrido diagonal de la luz, como en el `cierre`. El texto lo pone `galivelop-video-generator`: ver qué parte es de cada repo (la persona, 2026-12-29) | pendiente |

## `0.3.0` «Ambiente»

**Hecho cuando** hay tres Planos de tráiler aprobados con el aspecto de una marca que no es Galivelop.

| ID | Tarea | Estado |
|---|---|---|
| GVAG-15 | Hoja de aspecto por marca (luz, materiales, línea) y la segunda: Tarkor | pendiente |
| GVAG-16 | Escenario con profundidad: niebla, humo, agua, lluvia y cielo | pendiente |
| GVAG-17 | Cámara de cine: recorridos, enfoque y ritmo, con recetas reutilizables | pendiente |
| GVAG-18 | Planos de un tráiler de Tarkor, si `galivelop-video-generator` lo encarga | pendiente |
| GVAG-19 | Taller: bajar el tiempo de Render (animar a 12 fps, capas, escalar, interpolar), con cifras | pendiente |
| GVAG-43 | Método de luces: cómo entra la luz (sol que baja, contorno, sombras) y su física, sobre fijas; parte de `gorhorn-sol` | pendiente |

## `0.4.0` «Tres maneras de actuar»

**Hecho cuando** la persona ha visto el mismo gesto hecho de las tres maneras, con su tiempo al lado, y ha elegido para qué vale cada una.

| ID | Tarea | Estado |
|---|---|---|
| GVAG-20 | Hoja del Personaje de prueba, original: proporciones, gestos y límites | pendiente |
| GVAG-21 | Vía A: 3D con acabado de dibujo | pendiente |
| GVAG-22 | Vía B: dibujo 2D por piezas articuladas | pendiente |
| GVAG-23 | Vía C: cuerpo en 3D y cara dibujada | pendiente |
| GVAG-24 | Taller: pasar un movimiento de la Biblioteca a cada vía sin que patinen los pies | pendiente |

## `0.5.0` «Personaje que habla»

**Hecho cuando** un Personaje dice una frase en español y en inglés con la boca a tiempo y tres gestos, y sale en un corto.

| ID | Tarea | Estado |
|---|---|---|
| GVAG-25 | Tiempos de los sonidos de la voz: Petición P-59774g a `galivelop-voice-generator`, enviada; si no llegan, Rhubarb en local | pendiente |
| GVAG-26 | Boca, ojos y cejas; gestos reutilizables | pendiente |
| GVAG-27 | Corto con el Personaje, encargado por `galivelop-video-generator` | pendiente |

## `0.6.0` «Producto y web»

**Hecho cuando** una web de Galivelop usa un bucle con transparencia y un vídeo usa un aparato en 3D con una captura dentro.

| ID | Tarea | Estado |
|---|---|---|
| GVAG-28 | Aparatos genéricos con una captura en la pantalla y reflejos | pendiente |
| GVAG-29 | Bucles con transparencia para web, con peso máximo y una imagen fija de reserva | pendiente |
| GVAG-30 | Taller: decidir con datos si merece la pena entregar Modelos en vivo (glTF) | pendiente |

## `0.7.0` «Productivo»

**Hecho cuando** dos Encargos seguidos salen en el tiempo previsto.

| ID | Tarea | Estado |
|---|---|---|
| GVAG-31 | Mínimo estable por tipo de pieza, sacado del Marcador | pendiente |
| GVAG-32 | Previsión de tiempo y disco antes de aceptar un Encargo, contrastada con lo real | pendiente |
| GVAG-33 | Cola de Renders que sobrevive a un corte, con los más largos de noche | pendiente |

## `1.0.0` «Estable»

**Hecho cuando** se cumple todo esto:

- El contrato de Encargo y Entrega está probado por un test y no cambia sin versión nueva.
- Hay al menos un Plano aprobado y usado de cada tipo que se mantiene: marca, ambiente, Personaje y producto.
- Han recibido Planos al menos dos repos.
- Un Plano de la 0.1.0 se vuelve a sacar desde su Ficha y sale igual.
- No quedan hallazgos graves ni medios de las revisiones.

| ID | Tarea | Estado |
|---|---|---|
| GVAG-34 | Test del contrato y Plano antiguo rehecho desde su Ficha | pendiente |
| GVAG-35 | Guía para que otro repo pida un Plano, y revisión final | pendiente |

## Encaje con `galivelop-video-generator`

Su orden (Q-47 de su repo) está propuesto y sin contestar: 3D de marca en su 0.4.0 y primer Personaje en su 0.6.0. Aquí el faro llega en la 0.1.0 y el
Personaje que habla en la 0.5.0, así que ambos estarían listos antes de que los necesite si avanzan a la par. Se le ha contado en el Aviso A-ptd5yz.
