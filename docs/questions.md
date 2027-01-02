# Questions

Questions for the user, one entry each; `python3 .claude/gw/scripts/questions.py` reads and rewrites this
file (format: header of scripts/questions.py). Answer by number: `questions.py answer "5. a, 6. ok"`.

## Q-1
- Refs: GVAG-2
- Status: answered
- Asked: 2026-12-24
- Question: ¿Aceptamos la Petición P-m0jhh7 (entrada y cierre de los vídeos del taller en 3D: faro, mar y luz) como primer encargo del repo?
- Recommendation: Sí, aceptarla: es el primer trabajo real y decide el Motor y el aspecto
- Answer: sí; vale de piloto para ver hasta dónde podemos llegar y cuánto tarda
- Answered: 2026-12-24

## Q-2
- Refs: GVAG-2
- Status: answered
- Asked: 2026-12-24
- Question: ¿Qué es este repo en la 1.0.0? a) un estudio que lleva un agente: órdenes de consola, Escenas como código y Biblioteca; b) además, una herramienta instalable que otros repos ejecutan solos; c) además, una app con ventana, como galivelop-image-generator
- Recommendation: a) estudio que lleva un agente, con sus órdenes y sin app ni instalador
- Answer: a: crear y maquetar las animaciones; el montaje del vídeo es de video-generator. Si hacen falta contenidos se miran los demás repos o se les piden. Hoy pide casi siempre GVV; en el futuro quizá Tarkor o las páginas web
- Answered: 2026-12-24

## Q-3
- Refs: GVAG-2
- Status: answered
- Asked: 2026-12-24
- Question: ¿Para quién trabaja? a) vídeo, más bucles y objetos con transparencia para las webs; b) solo vídeo; c) también modelos 3D en vivo (glTF) para webs y juegos
- Recommendation: a) galivelop-video-generator como cliente principal, y además bucles y objetos con transparencia para webs; nada de modelos en vivo hasta que un repo lo pida
- Answer: a: lo dicho en la 2 (vídeo ahora; Tarkor y las webs en el futuro)
- Answered: 2026-12-24

## Q-4
- Refs: GVAG-2
- Status: answered
- Asked: 2026-12-24
- Question: ¿Un aspecto distinto por marca, y el de Galivelop lo eliges ante dos fotogramas del mismo faro, uno de grabado y otro realista?
- Recommendation: Sí: un aspecto por marca. El de Galivelop se decide ante dos imágenes fijas (grabado y realista); Tarkor y las demás tendrán el suyo
- Answer: sí: correcto
- Answered: 2026-12-24

## Q-5
- Refs: GVAG-2
- Status: answered
- Asked: 2026-12-24
- Question: ¿Cómo son los Personajes? a) 3D con acabado de dibujo; b) dibujo 2D por piezas articuladas; c) los dos, y se prueba con el mismo gesto
- Recommendation: a) 3D con acabado de dibujo: una sola técnica para objetos y personajes, y el personaje se reutiliza en cualquier plano
- Answer: las tres: se prueban y se compara cuánto lleva cada una y cuál queda mejor y hasta dónde se llega
- Answered: 2026-12-24

## Q-6
- Refs: GVAG-2
- Status: answered
- Asked: 2026-12-24
- Question: Después del faro, ¿qué va antes? a) ambiente y tráiler (Tarkor); b) el primer Personaje; c) objetos de producto (aparatos con una captura en la pantalla)
- Recommendation: a) el ambiente antes que el personaje: aprovecha el mar y la luz del faro y sirve para el tráiler de Tarkor
- Answer: lo que pidan; y por nuestra parte ir juntando herramientas y modelos e investigaciones que ayuden a mejorar: sobre todo repos de GitHub con skills reutilizables (por ejemplo scenario-labs/skills)
- Answered: 2026-12-24

## Q-7
- Refs: GVAG-2
- Status: answered
- Asked: 2026-12-24
- Question: ¿Se queda el nombre galivelop-anime-generator?
- Recommendation: Sí, dejarlo: los Personajes llevarán acabado de dibujo y el nombre ya está en uso en otros repos
- Answer: sí: se queda ese nombre y el prefijo es gvag-
- Answered: 2026-12-24

## Q-8
- Refs: GVAG-2
- Status: answered
- Asked: 2026-12-24
- Question: ¿Vale el orden de versiones del borrador (docs/roadmap.md): faro, se puede pedir, ambiente, tres maneras de actuar, Personaje que habla, producto y web, productivo y 1.0.0?
- Recommendation: Sí
- Answer: ok
- Answered: 2026-12-24

## Q-9
- Refs: GVAG-2
- Status: answered
- Asked: 2026-12-24
- Question: ¿Reutilizamos skills ajenas copiando partes revisadas, sin instaladores?
- Recommendation: Sí: copiar solo las partes que sirvan, leídas enteras, con el commit fijado y su licencia apuntada; sin instaladores automáticos
- Answer: sí a copiar partes revisadas, pero si algo puede vivir de forma determinista en el proceso se prefiere eso al uso de skills; el resto a criterio del agente
- Answered: 2026-12-24

## Q-10
- Refs: GVAG-2
- Status: answered
- Asked: 2026-12-24
- Question: ¿Enviamos ya a galivelop-voice-generator la Petición de los tiempos de cada sonido, para la boca de los Personajes?
- Recommendation: Sí, enviarla ya: es la pieza que más puede tardar y no la controlamos
- Answer: sí
- Answered: 2026-12-24

## Q-11
- Refs: GVAG-2
- Status: answered
- Asked: 2026-12-24
- Question: ¿Renders largos solo de noche, y de día tandas de hasta 15 minutos?
- Recommendation: Sí: Renders largos solo de noche y tras aprobar Previo y fotograma; de día, tandas de hasta 15 minutos
- Answer: de día todo lo que se necesite; los ciclos más largos se dejan para la noche si hace falta
- Answered: 2026-12-24

## Q-12
- Refs: GVAG-2
- Status: answered
- Asked: 2026-12-24
- Question: ¿Un tope de 10 GB en disco para este repo, con 25 GB libres hoy?
- Recommendation: Sí: tope de 10 GB, borrando los intermedios al aprobar cada Plano
- Answer: no: sin límite de disco; hay que limpiar la basura cuando toque
- Answered: 2026-12-24

## Q-13
- Refs: GVAG-2
- Status: answered
- Asked: 2026-12-24
- Question: ¿Vale lo que cierra la 1.0.0: contrato probado, un Plano usado de cada tipo, dos repos servidos y un Plano antiguo rehecho igual?
- Recommendation: Sí
- Answer: sí
- Answered: 2026-12-24

## Q-14
- Refs: GVAG-4
- Status: answered
- Asked: 2026-12-24
- Question: ¿Qué aspecto lleva el faro de Galivelop: a) grabado o b) realista?
- Recommendation: Grabado: es el mismo dibujo que la marca ya usa, con volumen, y tarda la tercera parte
- Answer: a
- Answered: 2026-12-25

## Q-15
- Refs: GVAG-4
- Status: answered
- Asked: 2026-12-24
- Question: ¿Cabe el 3D en la marca Galivelop, que hoy lo prohíbe en las imágenes?
- Recommendation: Sí, solo en vídeo y con reglas: tintas de la marca, línea grabada y sin brillos de plástico
- Answer: ok
- Answered: 2026-12-25

## Q-16
- Refs: GVAG-36
- Status: answered
- Asked: 2026-12-25
- Question: ¿Acercamos la barca al faro al principio, para que imponga más?
- Recommendation: Sí: cámara más cerca y más baja, y que la linterna salga por arriba del cuadro antes del destello.
- Answer: La barca avanza hacia la costa; de repente el faro la ciega y le hace mirar al horizonte del mar
- Answered: 2026-12-25

## Q-17
- Refs: GVAG-36
- Status: answered
- Asked: 2026-12-25
- Question: ¿El destello del haz debe cegar del todo a la cámara?
- Recommendation: Sí: blanco casi total durante unos 0,25 s.
- Answer: sí
- Answered: 2026-12-25

## Q-18
- Refs: GVAG-36
- Status: answered
- Asked: 2026-12-25
- Question: ¿Hacemos más lenta y pesada la salida de las letras?
- Recommendation: Sí, unos 2 s por letra, aunque la intro crezca alrededor de 1 s.
- Answer: sí
- Answered: 2026-12-25

## Q-19
- Refs: GVAG-36
- Status: answered
- Asked: 2026-12-25
- Question: ¿Las letras que el haz deja atrás se quedan a oscuras, como ahora, o con algo de luz?
- Recommendation: Dejar una luz tenue en las letras que ya han salido, para que el nombre se lea mientras crece.
- Answer: ok
- Answered: 2026-12-26

## Q-20
- Refs: GVAG-36
- Status: answered
- Asked: 2026-12-26
- Question: ¿Te vale el movimiento y el ritmo del Previo v2 (previo-v2.mp4)?
- Recommendation: Verlo entero un par de veces; si convence, sí, y se pasa al acabado.
- Answer: no del todo: destello y barrido de la luz sin corte; ola más lenta; gaviotas que huyen; el resto le parece genial (detalle en la ficha)
- Answered: 2026-12-26

## Q-21
- Refs: GVAG-36
- Status: answered
- Asked: 2026-12-26
- Question: ¿Vale el corte escondido en el destello, aunque la idea era un solo plano?
- Recommendation: Sí: el salto queda tapado por el blanco y permite un faro enorme al principio y el nombre con el faro entero al final.
- Answer: no: un solo plano; gira la cabeza y no la barca
- Answered: 2026-12-26

## Q-22
- Refs: GVAG-36
- Status: answered
- Asked: 2026-12-26
- Question: Previo v3, gaviotas: escapan a tiempo pero se ven muy pequeñas. ¿Las hacemos más grandes o cercanas, y que se vean antes de la huida?
- Recommendation: Sí a las dos cosas: el doble de grandes o más cerca, y 3 o 4 a la vista desde el segundo 13, para que la huida tenga un antes.
- Answer: ok
- Answered: 2026-12-26

## Q-23
- Refs: GVAG-36
- Status: answered
- Asked: 2026-12-26
- Question: Previo v3, vista deslumbrada: el faro sale de cuadro (5,4 s) antes de verse del todo nítido (hacia 5,8). ¿Lo retenemos un poco más en pantalla?
- Recommendation: Sí: unos 0,4 s más, para que se note que se recupera la vista.
- Answer: ok
- Answered: 2026-12-26

## Q-24
- Refs: GVAG-36
- Status: answered
- Asked: 2026-12-26
- Question: Previo v3, pared rota de la ola (18 a 19,4 s): sigue pareciendo hielo. ¿Lo atacamos ya o después de aprobar el movimiento?
- Recommendation: Dejarlo para después del sí al movimiento: la forma está aprobada y es cosa de acabado, no de ritmo.
- Answer: ok
- Answered: 2026-12-26

## Q-25
- Refs: GVAG-36
- Status: answered
- Asked: 2026-12-26
- Question: Previo v3, final del haz: tras la última letra vuelve deprisa hasta el GV (12,7 a 13,3 s). ¿Se queda en el GV o al final del nombre?
- Recommendation: Mantenerlo en el GV, como en el encuadre que ya viste, y hacer la vuelta más lenta.
- Answer: ok
- Answered: 2026-12-26

## Q-26
- Refs: GVAG-36
- Status: answered
- Asked: 2026-12-26
- Question: Previo v4: ¿das el sí al movimiento (ritmo, cámara, luz, letras y ola)?
- Recommendation: Sí, si al verlo en marcha el ritmo convence: la revisión de director no ve nada que lo impida. Lo que falta es material (pared y frente de la ola), no movimiento.
- Answer: ok, sí al movimiento de la v4
- Answered: 2026-12-26

## Q-27
- Refs: GVAG-36
- Status: answered
- Asked: 2026-12-26
- Question: Previo v4, final: la pantalla llena de espuma dura 0,67 s. ¿La alargamos unos 0,5 s?
- Recommendation: Sí: da sitio para cortar o fundir con el vídeo que venga detrás, y no cambia nada de lo anterior.
- Answer: ok
- Answered: 2026-12-26

## Q-28
- Refs: GVAG-36
- Status: answered
- Asked: 2026-12-26
- Question: Esta intro, ¿es una pieza aparte o sustituye a la entrada corta de 3,2 s en grabado?
- Recommendation: Pieza aparte: dura 22 s y lleva el nombre; la entrada de 3,2 s que pidió galivelop-video-generator (P-m0jhh7) es sin texto y en calma, y seguiría en grabado.
- Answer: ok, pieza aparte
- Answered: 2026-12-26

## Q-29
- Refs: GVAG-6
- Status: answered
- Asked: 2026-12-26
- Question: ¿Se aclara la roca de detrás de la torre, que de día sale casi negra?
- Recommendation: Sí, un poco, hasta que se vean trazos en la sombra
- Answer: ok
- Answered: 2026-12-26

## Q-30
- Refs: GVAG-6
- Status: answered
- Asked: 2026-12-26
- Question: Con el haz bajo, la luz parece nacer en la galería y no en la linterna: ¿se corrige?
- Recommendation: Dejarlo: solo se nota con la imagen parada; se cambia si molesta en el vídeo
- Answer: ok
- Answered: 2026-12-26

## Q-31
- Refs: GVAG-6
- Status: answered
- Asked: 2026-12-26
- Question: ¿Das el sí al Previo de los dos Planos y al Render en estable, tras los cambios que pidas?
- Recommendation: Sí, en estable: no se distingue de alto y tarda menos
- Answer: si
- Answered: 2026-12-26

## Q-32
- Refs: GVAG-37
- Status: answered
- Asked: 2026-12-27
- Question: ¿Das el sí al muelle nuevo en las fijas de cierre 40 y 117?
- Recommendation: sí: es madera, se ve el piso y el agua lo recoge
- Answer: sí
- Answered: 2026-12-27

## Q-33
- Refs: GVAG-39
- Status: answered
- Asked: 2026-12-27
- Question: ¿Das el sí a la consola, con el tamaño nuevo (1,75 veces la anterior)?
- Recommendation: sí: a menor tamaño se pierden los botones
- Answer: sí
- Answered: 2026-12-27

## Q-34
- Refs: GVAG-39
- Status: answered
- Asked: 2026-12-27
- Question: La Steam Deck real no lleva el rayado de las empuñaduras ni la línea clara entre piezas: ¿se quitan?
- Recommendation: quitar el rayado y dejar la línea, que de noche la dibuja
- Answer: ok
- Answered: 2026-12-27

## Q-35
- Refs: GVAG-40
- Status: answered
- Asked: 2026-12-27
- Question: El agua de día nueva (azul por pasos hasta el horizonte, olas con luz y sombra, espuma con dibujo): ¿vale en la fija?
- Recommendation: sí
- Answer: sí
- Answered: 2026-12-27

## Q-36
- Refs: GVAG-40
- Status: answered
- Asked: 2026-12-27
- Question: El reflejo ocre de la torre, delante de las rocas: ¿se quita o se deja?
- Recommendation: quitar el ocre y dejar solo el reflejo oscuro y la sombra: parece arena o suciedad
- Answer: ok
- Answered: 2026-12-27

## Q-37
- Refs: GVAG-40
- Status: answered
- Asked: 2026-12-27
- Question: La espuma de los pilotes del muelle: ¿se rehace con el mismo encaje que la de las rocas?
- Recommendation: sí, solo de día: la de ahora es más maciza y se nota la diferencia
- Answer: ok
- Answered: 2026-12-27

## Q-38
- Refs: GVAG-6
- Status: answered
- Asked: 2026-12-27
- Question: Previo de la entrada del faro (3,2 s): ¿das el sí para generar la versión final?
- Recommendation: sí, si en movimiento no ves nada raro
- Answer: no: es muy rápido; el haz de luz no está bien hecho y el agua que hace el corte no gusta (GVAG-41 y GVAG-42)
- Answered: 2026-12-27

## Q-39
- Refs: GVAG-6
- Status: answered
- Asked: 2026-12-27
- Question: Previo del cierre del faro (6 s): ¿das el sí para generar la versión final?
- Recommendation: sí, si en movimiento no ves nada raro
- Answer: perfecto menos el agua que hace el corte: necesita más calidad y no un dibujo cutre (GVAG-41)
- Answered: 2026-12-27

## Q-40
- Refs: GVAG-41, GVAG-42
- Status: answered
- Asked: 2026-12-27
- Question: Previo nuevo de la entrada del faro (5 s, haz que gira y ola nueva): ¿das el sí para la versión final? Con 5 s hay que rehacer su sonido.
- Recommendation: sí, si la ola y el ritmo convencen en movimiento
- Answer: sí: perfecta
- Answered: 2026-12-27

## Q-41
- Refs: GVAG-41
- Status: answered
- Asked: 2026-12-27
- Question: Previo nuevo del cierre del faro (6 s, con la ola nueva): ¿das el sí para la versión final?
- Recommendation: sí, si la ola convence en movimiento
- Answer: sí: perfecto
- Answered: 2026-12-27

## Q-42
- Refs: GVAG-6, GVAG-41
- Status: answered
- Asked: 2026-12-27
- Question: Fotogramas a 1080p en estable, con el final de la ola algo más rápido para que salga entera: entrada 124 y cierre 90. ¿Das el sí y se genera la versión final de los dos?
- Recommendation: sí
- Answer: sí
- Answered: 2026-12-27

## Q-43
- Refs: GVAG-36, GVAG-9
- Status: answered
- Asked: 2026-12-27
- Question: Con la 0.1.0 a la espera de vídeo, ¿qué va ahora? a) solo GVAG-9 (esquema y comprobador de Encargos y Entregas), con GVAG-36 parada; b) solo GVAG-36 (la intro): fijas, ola y Render entero sin que la persona vea las fijas; c) las dos: el Render de GVAG-36 en segundo plano y GVAG-9 mientras tanto.
- Recommendation: c
- Answer: a
- Answered: 2026-12-27

## Q-44
- Refs: GVAG-10, GVAG-36
- Status: answered
- Asked: 2026-12-27
- Question: ¿Qué tarea sigue? a) GVAG-10, medidas completas (parpadeo, saltos de luz, ruido, bordes de transparencia y bucle cerrado); b) reanudar GVAG-36, la intro, con de 12 a 40 h de Render por delante según las muestras; c) otra del roadmap.
- Recommendation: a: no depende de vídeo y amplía el comprobador de GVAG-9
- Answer: b
- Answered: 2026-12-28

## Q-45
- Refs: GVAG-11
- Status: answered
- Asked: 2026-12-28
- Question: Para GVAG-11 (biblioteca con licencias): ¿los archivos de Modelo van en git? Propuesta: en git las Escenas como código y los Modelos propios pequeños; lo pesado, en una release de GitHub.
- Recommendation: sí: es la propuesta de docs/ddd.md
- Answer: ok
- Answered: 2026-12-28

## Q-46
- Refs: GVAG-13
- Status: answered
- Asked: 2026-12-28
- Question: GVAG-13: ¿los tamaños son vertical 1080x1920 y cuadrado 1080x1080, a 30 fps?
- Recommendation: 1080x1920 y 1080x1080, a 30 fps
- Answer: ok
- Answered: 2026-12-28

## Q-47
- Refs: GVAG-13
- Status: answered
- Asked: 2026-12-28
- Question: GVAG-13: nadie ha pedido aún estos formatos. ¿Llegamos solo hasta fotograma a tamaño completo y Previo con tu sí, y dejamos el Render entero y la Entrega para cuando lleguen en un Encargo?
- Recommendation: Hasta fotograma a 1080p y Previo con tu sí; Render y Entrega cuando otro repo los pida
- Answer: ok
- Answered: 2026-12-28

## Q-48
- Refs: GVAG-13
- Status: answered
- Asked: 2026-12-28
- Question: GVAG-13: ¿el texto va arriba y el faro abajo en vertical y cuadrado (en vertical, sin nada importante en la franja inferior que tapan los botones de Shorts y Reels), y lo confirmas sobre dos fijas por formato?
- Recommendation: Texto arriba y faro abajo en los dos formatos, dejando libre la franja inferior en vertical; se prueba con dos fijas por formato antes de decidir
- Answer: ok
- Answered: 2026-12-28

## Q-49
- Refs: GVAG-13
- Status: answered
- Asked: 2026-12-28
- Question: GVAG-13: en el cierre vertical y cuadrado, ¿se mantienen el muelle con la consola y las tres gaviotas, recolocados?
- Recommendation: Sí, se conservan consola y gaviotas, recolocadas
- Answer: ok
- Answered: 2026-12-28

## Q-50
- Refs: GVAG-13
- Status: answered
- Asked: 2026-12-28
- Question: GVAG-13: en el cierre de 8 s (240 fotogramas), ¿los 2 s de más van al final, quietos para leer (el resto de tiempos igual que en el de 6 s), en los tres formatos?
- Recommendation: Los 2 s de más van al final, quietos para leer; lo demás no cambia; y vale para los tres formatos
- Answer: ok
- Answered: 2026-12-28

## Q-51
- Refs: GVAG-14
- Status: answered
- Asked: 2026-12-28
- Question: GVAG-14: de la hoja de la muestra CC0 (gvag-14/hoja.png en la carpeta de salida), ¿qué piezas se quedan en la Biblioteca?
- Recommendation: Quedarse 3, 4, 5, 6, 7 y 8 (props, rocas y texturas); quitar 1 y 2 hasta la 0.4.0 y el 9
- Answer: se quedan las 9: valen para un posible juego de Tarkor u otra variante
- Answered: 2026-12-28

## Q-52
- Refs: GVAG-5, GVAG-37, GVAG-38, GVAG-41
- Status: answered
- Asked: 2026-12-29
- Question: ¿Se dan por hechas GVAG-5, 37, 38 y 41, con su trabajo en v/0.1.0 y entregado?
- Recommendation: Sí; lo leve que quede sigue en pendientes
- Answer: ok
- Answered: 2026-12-29

## Q-53
- Refs: GVAG-36
- Status: answered
- Asked: 2026-12-29
- Question: ¿Qué se hace con la intro aprobada, que está en una rama spike y sin sonido?
- Recommendation: Pasa a la 0.2.0 y se rehace con ficha y tests
- Answer: ok
- Answered: 2026-12-29

## Q-54
- Refs: GVAG-6
- Status: answered
- Asked: 2026-12-29
- Question: ¿Prefieres la entrada y el cierre 3D, ya con sus textos, a la pareja 2D? (sí / todavía no los he visto montados / no)
- Recommendation: Contestar según lo visto; si no los has visto, pedir el montaje a galivelop-video-generator antes de ir a main
- Answer: sí, prefiero el montaje 3D
- Answered: 2026-12-29

## Q-55
- Refs:
- Status: answered
- Asked: 2026-12-29
- Question: ¿Aceptamos P-cs38c1 (video-generator): animar dos caídas y la entrada por turno de «la cola de la fragua», entrega antes del 17 de enero?
- Recommendation: Aceptar: nace de dibujos que ya existen más las poses pedidas; antes, pedirles esas poses y piezas
- Answer: sí, lo recomendado
- Answered: 2026-12-29

## Q-56
- Refs: GVAG-45
- Status: answered
- Asked: 2026-12-29
- Question: GVAG-45: el haz de la entrada arranca ancho y destapa de golpe el 38 % de la zona del nombre. ¿Lo cambiamos aquí? a) el haz nace por encima de la zona y baja en diagonal, sin tocarla al encenderse; b) la entrada usa el mismo haz plano de arriba abajo que el cierre; c) solo lo arregla video-generator con una cortinilla en el montaje.
- Recommendation: a: conserva el haz que gira, ya aprobado, y solo cambia dónde arranca; pide Previo y Render de las tres entradas
- Answer: a
- Answered: 2026-12-29

## Q-57
- Refs: GVAG-46
- Status: answered
- Asked: 2026-12-30
- Question: ¿Aceptamos P-ty62py (video-generator): animar la apertura de Tarkor (el niño cae de rodillas y grita, siempre de espaldas; tormenta de arena en la hondonada), en clips de 1920x1080 o más?
- Recommendation: Aceptar: la escena de Tarkor sigue a los dibujos ya aprobados; antes, pedir a image-generator la postura de rodillas y capas
- Answer: si
- Answered: 2026-12-30

## Q-58
- Refs: GVAG-48
- Status: answered
- Asked: 2026-12-31
- Question: ¿Aceptamos P-8krm3a (video-generator): dado de hueso en 3D, tres caídas (4, 3 y 14)?
- Recommendation: Sí, detrás de los clips de Tarkor; el 7 de enero como objetivo y un fotograma antes de animar
- Answer: si
- Answered: 2026-12-31

## Q-59
- Refs: GVAG-47
- Status: answered
- Asked: 2026-12-31
- Question: Caída del niño de Tarkor (P-hrfeqw): ¿a) tres poses clave mejor pintadas, con la caída tapada con polvo o cambio de plano y el grito más cercano, o b) esperar la caída dibujada?
- Recommendation: a: conserva los dos pasos y pide también la pose alzando
- Answer: a
- Answered: 2026-12-31

## Q-60
- Refs: GVAG-47
- Status: answered
- Asked: 2026-12-31
- Question: Tormenta de la hondonada, tercer Previo (gvag-47/previo-3) y sus dos fotogramas a 1920x1080 (gvag-47/previo-3-1080): ¿das el sí para el Render del clip entero?
- Recommendation: Sí, y pasar al clip de 1920x1080; las Zense de cerca se añaden solo si sus fijas (P-3t08pr) llegan antes del 5 de enero
- Answer: Gusta, pero la transición tiene que ser más lenta, fluida y progresiva: primero se ven las sombras, luego se va la tormenta y se ve todo, y vuelve igual de despacio; los detalles se tienen que apreciar con claridad
- Answered: 2026-12-31

## Q-61
- Refs: GVAG-47
- Status: answered
- Asked: 2026-12-31
- Question: Tormenta de la hondonada, quinto Previo (gvag-47/previo-5), con la ida y la vuelta más lentas: ¿das el sí para el Render del clip entero a 1920x1080?
- Recommendation: Sí: la ida y la vuelta ya pasan por las sombras; antes del clip entero se revisan dos fotogramas a 1920x1080
- Answer: Todavía no: 2 o 3 segundos más de hondonada sin tormenta, porque casi no da tiempo a apreciar nada y el cambio sigue pareciendo muy rápido
- Answered: 2026-12-31

## Q-62
- Refs: GVAG-47
- Status: answered
- Asked: 2026-12-31
- Question: Tormenta de la hondonada, sexto Previo (gvag-47/previo-6), con el plano de 11 s: ¿das el sí para el Render del clip entero a 1920x1080?
- Recommendation: Sí: unos 4 s de hondonada despejada, con la ida y la vuelta más lentas; antes del clip entero se revisan dos fotogramas a 1920x1080
- Answer: Muchísimo mejor; falta que las cascadas de arena de las paredes no sean todas iguales: más grandes y fuertes según el viento, y más pequeñas cuanto más lejos
- Answered: 2026-12-31

## Q-63
- Refs: GVAG-47
- Status: answered
- Asked: 2026-12-31
- Question: Tormenta de la hondonada, séptimo Previo (gvag-47/previo-7), con las cascadas de arena distintas: ¿das el sí para el Render del clip entero a 1920x1080?
- Recommendation: Sí: cortinas anchas en la pared izquierda, hilos al fondo y soplos a la derecha, con el ritmo que ya gustó; antes del clip entero se revisan dos fotogramas a 1920x1080
- Answer: Casi: último retoque, los Ruptidar (los tres surcos de arena) se montan en las paredes; que se muevan solo por la arena de la hondonada y con mejores físicas
- Answered: 2026-12-31

## Q-64
- Refs: GVAG-47
- Status: answered
- Asked: 2026-12-31
- Question: Tormenta de la hondonada, octavo Previo (gvag-47/previo-8), con los Ruptidar solo por la arena: ¿das el sí para el Render del clip entero a 1920x1080?
- Recommendation: Sí: los tres Ruptidar van solo por arena libre, y ritmo y cascadas no cambian; antes del clip entero se revisan dos fotogramas a 1920x1080
- Answer: Sí: «lo tenemos! gran trabajo». Se saca el clip entero a 1920x1080
- Answered: 2026-12-31

## Q-65
- Refs: P-2m6sgx
- Status: answered
- Asked: 2027-01-01
- Question: ¿Aceptamos P-2m6sgx (video-generator): diez efectos para el vídeo de Tarkor «Grito mi nombre», que sale el 14 de enero (tres ecos, arena, Aullador, remates del dado)?
- Recommendation: Sí, por partes y sin garantizar fechas: primero la muestra eco-1-piedras (objetivo 5 de enero), luego los otros dos ecos, los remates del dado, la frase y el nombre en la arena; lo del Aullador y Gorhorn, solo cuando lleguen sus dibujos (P-ehs9ay)
- Answer: Sí
- Answered: 2027-01-01

## Q-66
- Refs: P-58kmp8
- Status: answered
- Asked: 2027-01-01
- Question: ¿Aceptamos P-58kmp8 (video-generator): escribir el diseño de nuestra app con la misma idea base que la de vídeo?
- Recommendation: Sí, después de las piezas de Tarkor: es solo un documento corto y encaja con tu decisión de que esto acabe siendo una app como gvig (D-20)
- Answer: Sí
- Answered: 2027-01-01

## Q-67
- Refs: GVAG-48
- Status: answered
- Asked: 2027-01-01
- Question: ¿Apruebas el fotograma del dado de hueso (4 con luz de tarde; 14 y 3 con la tormenta) para animar las tres caídas?
- Recommendation: Sí: el número se lee de un vistazo en los tres; con tu sí animo las caídas y te enseño el Previo
- Answer: Sí, me gusta. Una vez acabado y animado, enviarlo también a Tarkor para que lo valore como el dado que se podría usar dentro del juego
- Answered: 2027-01-01

## Q-68
- Refs: GVAG-48
- Status: answered
- Asked: 2027-01-01
- Question: ¿Apruebas las tres caídas del dado (4, 14 y 3) en su Previo, para sacar el vídeo final?
- Recommendation: Sí: el dado entra, bota, rueda y el número se lee en cuanto frena; con tu sí saco el vídeo final, lo entrego y se lo mando a Tarkor
- Answer: Sí: es todo perfecto y me encanta; avisar a Tarkor por gvsd para que pruebe si se puede añadir esta animación al juego
- Answered: 2027-01-01

## Q-69
- Refs: GVAG-49
- Status: answered
- Asked: 2027-01-01
- Question: Las medidas del Previo de eco-1-piedras fallan solo en «restos» (0,0147; límite 0,01, sin calibrar), desde el fotograma 48, por el borde suave del polvo; el montaje corta en el 43. ¿a) subir el límite a 0,02 solo en este plano y hacer el Render, o b) recortar ese borde y repetir Previo y síes?
- Recommendation: a, subirlo a 0,02 solo en este plano
- Answer: a
- Answered: 2027-01-01

## Q-70
- Refs: GVAG-47, GVAG-49
- Status: answered
- Asked: 2027-01-02
- Question: Ya han llegado las cuatro poses del niño y el fondo por capas (P-hrfeqw). ¿Qué va ahora? a) el niño (de pie, caída y grito) y después nombre-viento, los remates del dado, eco-2, eco-3 y frase-arena; b) seguir con eco-2-cuevas y dejar el niño para después
- Recommendation: a: es lo que la petición pone por delante, tiene tope el 11-12 de enero y la música espera a esa escena
- Answer: a
- Answered: 2027-01-02

## Q-71
- Refs: GVAG-47, GVAG-49
- Status: answered
- Asked: 2027-01-02
- Question: ¿Qué fecha damos a video-generator para nombre-viento, que ahora es la escena 10 entera (9,4 s)? a) entera, objetivo 9 de enero, sin garantía; b) solo el nombre en la arena, en capa, y ellos ponen el fondo
- Recommendation: a: cabe entera porque la Hondonada viva ya está hecha en la tormenta; lo nuevo es la arena que escribe el nombre
- Answer: a
- Answered: 2027-01-02

## Q-72
- Refs: GVAG-47, GVAG-49
- Status: answered
- Asked: 2027-01-02
- Question: image-generator pregunta qué dibujos del niño siguen haciendo falta (de-pie-viento, de-rodillas-viento, mirando-arriba, grito-2, arena-rodillas, hondonada-capas). a) ninguno, que cierren la entrega; b) alguno: di cuál
- Recommendation: a: con las cuatro poses y las capas basta; el viento y el polvo los ponemos aquí
- Answer: a
- Answered: 2027-01-02

## Q-73
- Refs: GVAG-47
- Status: answered
- Asked: 2027-01-02
- Question: ¿Apruebas el Previo del niño (gvag-47/previo-nino-2, 15,8 s)? a) sí, sacar el clip a 1920×1080 y entregarlo; b) no: di qué cambiar
- Recommendation: a, si en movimiento la caída te convence: es lo único que no se puede juzgar en fotogramas
- Answer: b: la imagen pierde calidad, los efectos entran de golpe (quiere transición) y la calidad general es baja; añadir los efectos poco a poco y valorarlos uno a uno; métodos elegibles según la escena, sin reglas fijas
- Answered: 2027-01-02

## Q-74
- Refs: GVAG-47
- Status: answered
- Asked: 2027-01-02
- Question: Niño de pie, efectos sueltos (gvag-47/nino-uno-a-uno, siete clips de 5 s): ¿con cuáles se empieza a sumar? a) humo y fuego, y después cielo y figura de uno en uno; b) otros: di los números; c) ninguno convence: di qué falla
- Recommendation: a: son los que mueven algo que ya está en el dibujo y conservan su detalle
- Answer: a: humo y fuego, y después cielo y figura de uno en uno (sigue la recomendación)
- Answered: 2027-01-02

## Q-75
- Refs: GVAG-47
- Status: answered
- Asked: 2027-01-02
- Question: Niño de pie, efectos sumados (gvag-47/nino-suma, tres clips de 5 s): ¿vale c-mas-nino (humo, fuego, cielo y niño) como base para pasar a la caída? a) sí; b) sí, pero con más o menos movimiento en algo: di en qué; c) mejor quedarse en a-humo-fuego o b-mas-cielo
- Recommendation: a: los tres se acompañan y la imagen sigue limpia
- Answer: a
- Answered: 2027-01-02

## Q-76
- Refs: GVAG-47
- Status: answered
- Asked: 2027-01-02
- Question: Caída del niño (gvag-47/nino-caida, tres clips de 4 s): ¿cuál queda? a) c-mas-camara (caída, polvo lento y acercamiento); b) b-mas-polvo, cámara quieta; c) a-caida, sin polvo ni cámara; d) la caída no convence: di qué falla
- Recommendation: a: el polvo posa la figura en el suelo y el acercamiento lleva al grito sin corte
- Answer: d: no parece que se cae, parece que se encoge; el resto de efectos (polvo y cámara) los ve bien
- Answered: 2027-01-02

## Q-77
- Refs: GVAG-47
- Status: answered
- Asked: 2027-01-02
- Question: Caída rehecha (gvag-47/nino-caida/d-cae-entero, con polvo y cámara): ¿vale? a) sí, seguir con alzar los brazos y el grito; b) casi: pedir a image-generator un dibujo intermedio con las rodillas dobladas; c) no: di qué falla
- Recommendation: a: el cuerpo ya baja con su tamaño y el resto está aprobado
- Answer: a: sí, mucho mejor; seguir con alzar los brazos y el grito
- Answered: 2027-01-02
