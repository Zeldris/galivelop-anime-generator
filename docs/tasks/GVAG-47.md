# GVAG-47: la apertura de Tarkor, animada

**Related:** P-ty62py (`galivelop-video-generator`, para su GVV-33), P-hrfeqw (`galivelop-image-generator`)

**Objetivo:** animar tarkor-1 (tormenta de arena muy fuerte sobre la hondonada, que afloja un instante) y tarkor-2 (el niño, siempre de espaldas: de pie, cae de rodillas como suplicando, mira al cielo y grita). Clips a 1920×1080 o más y, si cambia, la curva de viento.

**Estado:** aceptada (la persona, 2026-12-30). La hondonada puede empezarse con sus cuatro capas; el niño espera las poses de `P-hrfeqw`.

**Fechas y voz (hilo de P-ty62py):** clips el 2027-01-06 (vídeo el 14); la hondonada dura 3,8 s y el niño de pie 7,6 s, con la caída al acabar la frase.

**Método:** el del vídeo de lore de WoW que eligió la persona: 3 o 4 fijas casi iguales, movimientos leves y el escenario en marcha.

**Cambio (la persona, 2026-12-30; detalle en el hilo de P-hrfeqw):** el fondo pasa a ser el campamento Maktor arrasado (la persona lo ve antes de las poses). Acción: de pie, paso-1, paso-2, rodillas cediendo, de rodillas, grito; el niño se aleja, así que cambian línea de suelo y escala. Huellas solo detrás. Fechas: de-pie, de-rodillas, grito y suelo el 2-01; pasos y caída el 3-01. Pedidos también para el 3-01 cielo, humo y fuego (sin fecha de image-generator aún).

## Aceptación

- [ ] La persona da el sí al Previo y al fotograma antes del Render entero.
- [ ] La caída y el grito se ven convincentes; antes no se enseña.
- [ ] Entregado en P-ty62py.

## Estado a 2026-12-30, noche

- Gusta el fuego y el humo del Previo del niño; ese vídeo no vale (fondo nuevo). Ajustes: `spikes/tarkor_nino.json` en `spike/gvag-47-fuego` (7d2765b, sin subir).
- Tormenta: primer Previo en `spike/gvag-47-tormenta` (961bb0e, sin subir), salida `gvag-47/previo/`. Segunda pasada en curso, salida `gvag-47/previo-2/`: nubes con volumen, primer plano, cortinas, luz, avance, Zense Ceniza y surcos de ruptidar. Sin estandartes; fuegos en las cuevas, apagados (el lore no sitúa a nadie allí).
- Bestiario: fichas por región de World-Maker-Fantasy (`llanuras-del-viento-rojo.md`); arte en Portal-Galivelop `public/proyectos/tarkor/arte/`.
- Sin decidir: pedir a `image-generator` cuatro fijas transparentes de la Zense Ceniza (detrás de las poses del niño) y que un ave pase cerca de la cámara.
- P-mhkyd0 (aceptada por la persona): renders de `entrada-vertical` y `entrada-cuadrado` en curso en `claude/gvag-45-formatos` (worktree `.claude/worktrees/p-mhkyd0`); falta comprobar, subir y `gvsd deliver`.
- Decidido (la persona, 2026-12-30): las imágenes nacen siempre en `image-generator`; cuatro fijas de la Zense pedidas en P-3t08pr. Una Zense pasa cerca de la cámara; muchas lejanas, como sombras. Sustituye al «Sin decidir» de arriba.
- Segundo Previo de la tormenta hecho (`gvag-47/previo-2/`, `spike/gvag-47-tormenta` 3e19328), enseñado a la persona; falta: Ruptidar como surco, tormenta menos uniforme, Zense con las fijas de P-3t08pr.

## 2026-12-31

- **Tiempos con la voz definitiva** (hilo de P-ty62py; sustituyen a los de arriba): hondonada 6,2 s más 0,8 s de fundido, y afloja entre 4,5 y 5,1 s; niño de pie 6,8 s, con 0,8 s de fundido de entrada antes; caída hasta 1,8 s; grito hasta 2,4 s y unos 3 s más de rodillas. Fotogramas de más al principio y al final.
- **Dibujos** de `P-hrfeqw` (`tarkor-apertura-*`, ficha `tarkor-apertura.md`): valen fondo, suelo, suelo-pasos, de-pie, paso-1 y paso-2. `cayendo-1` y `cayendo-2`, no: las espinillas encogen. La sombra de los pies la ponemos aquí.
- **Decidido (la persona, opción a):** tres poses clave mejor pintadas (de pie, de rodillas, grito); la caída, tapada con polvo o con un cambio de plano; el grito, en un plano más cercano. Pedida también `alzando`. Acción: cae, mira al suelo unos dos segundos, alza los brazos con rabia y grita al cielo.
- **Riesgo:** `image-generator` repinta la figura y no da fecha segura; los clips del niño para el 6 de enero dependen de eso. La tormenta, no.
- **Tercera pasada de la tormenta, hecha** (`gvag-47/previo-3/`, `spike/gvag-47-tormenta` 2a5e3d2): muros de arena con claros entre ellos, Ruptidar como surco hundido, Zense solo como sombras lejanas, arena a ras del suelo y sacudida leve de cámara. 8 s a 30 fps: 7 s de plano, con el fundido, y 0,5 s de más a cada lado; afloja entre 4,5 y 5,1 s del plano (5,0-5,6 s del clip). Los 30 fps salen de P-8krm3a, que es para el mismo vídeo; el hilo de P-ty62py no los dice.
- **Respuesta de la persona al tercer Previo (2026-12-31):** gusta, pero la transición es brusca. Tiene que ser progresiva: sombras, se va la tormenta, se ve todo y vuelve despacio, con los detalles claros. Tiempos del plano: ida de 2,0 a 4,5 s, limpio de 4,5 a 5,1 s y vuelta de 5,1 a 7,0 s, que acaba en el fundido con el niño.
- **Cuarta pasada, descartada sin enseñarla** (`gvag-47/previo-4/`): la arena ya se iba por zonas y la neblina dejaba siluetas, pero la vuelta tapaba casi todo en algo más de un segundo.
- **Quinta pasada, hecha** (`gvag-47/previo-5/`): la tormenta empieza a irse a 1,2 s, siluetas hacia 2,3-3,3 s, limpio de 4,5 a 5,1 s y vuelta de 5,0 a 7,5 s, ya en el fundido. 960×540, 30 fps, 8 s, sin saltos (diferencia media entre fotogramas 4,5; máxima 7,5). Mirada en una tira de fotogramas, no en movimiento. Si aún se queda corta, se pide a `video-generator` un plano más largo.
- **Respuesta de la persona al quinto Previo (2026-12-31):** todavía no; 2 o 3 s más de hondonada sin tormenta, porque casi no da tiempo a apreciar nada y el cambio sigue pareciendo rápido.
- **Sexta pasada, hecha** (`gvag-47/previo-6/`, 960×540, 30 fps, 12 s; sin saltos: diferencia media entre fotogramas 3,6, máxima 7,5; mirada en una tira, no en movimiento): el plano pasa de 7 a 11 s (clip de 12 s). Ida de 1,2 a 5,2 s, con la hondonada asomando en «los Maktor»; limpio hasta 8,2 s; vuelta hasta 11,3 s. Avisado `video-generator` en el hilo de P-ty62py, con la pregunta de si le cabe.
- **Respuesta de la persona al sexto Previo (2026-12-31):** el ritmo, muchísimo mejor. Falta que las cascadas de arena no sean todas iguales: más fuertes y grandes según el viento, y más pequeñas cuanto más lejos.
- **Séptima pasada, hecha** (`gvag-47/previo-7/`, 12 s, sin saltos; mirada en fotogramas, no en movimiento): el viento entra por la izquierda. Cortinas anchas en la pared izquierda, que es la cercana; hilos finos y lentos en la del fondo; soplos en la derecha. Las rachas las avivan una tras otra y tras la tormenta se agotan. Los tiempos no cambian.
- **Respuesta de la persona al séptimo Previo (2026-12-31):** casi. Último retoque: los tres Ruptidar se montan en las paredes; que vayan solo por la arena y con mejores físicas.
- **Octava pasada, hecha** (`gvag-47/previo-8/`, 12 s, sin saltos; mirada en fotogramas, no en movimiento): cada Ruptidar va por un arco sobre arena libre (medido con la cámara y el primer plano en todo el tramo visible), sale y se hunde dentro del suelo, avanza a empujones, más despacio y más pequeño cuanto más lejos, y el surco se desmorona.
- **Previo aprobado por la persona (2026-12-31):** el octavo.
- **Clip de la tormenta, hecho (2026-12-31):** `gvag-47/clip-tormenta/tarkor-hondonada-tormenta.mp4`, 1920×1080, 30 fps, 360 fotogramas, 12,0 s (plano de 11 s y 0,5 s de más a cada lado), sha256 `d5a0888f6dc774b4…`. Sin saltos, negros ni congelados; mirado en fotogramas. Sale de `spike/gvag-47-tormenta` en `ee1b726`. Color en rango completo. Avisado en el hilo de P-ty62py, sin cerrar la Petición.
- **Recibido el 2027-01-01** (hilo de P-ty62py): `video-generator` ha montado la tormenta sin pedir cambios. El grito grabado dura 1,45 s: entra en el 44,0 del vídeo, va con fuerza hasta el 44,7 y se apaga en el 45,45; luego queda el eco hasta el 49, así que la pose se aguanta hasta ahí. El audio está en la entrega `tarkor/entrega-2027-01-01-grito` de `voice-generator`. Piden la fecha del niño en cuanto se sepa; las poses (P-hrfeqw) siguen sin fecha.
- **Siguiente:** el niño, cuando lleguen las poses de P-hrfeqw; con los dos clips, la Entrega de P-ty62py.

## 2027-01-02

- **Dibujos del niño, recibidos** (P-hrfeqw, aprobados por la persona): `clave-de-pie`, `clave-de-rodillas`, `clave-alzando` y `clave-grito`, cada una con su sombra y su versión `-grande` (la de `alzando`, 1024×1344: 160 px más por lado que las otras). Fondo nuevo por capas: cielo, terreno, luz (en modo sumar), seis humos, siete fuegos, `suelo` (de pie) y `suelo-pasos` (desde que cae). El fondo anterior no vale.
- No hay pasos ni caída con la figura nueva: cae desde `clave-de-pie`, tapada con polvo o con un corte. El pelo y los hombros cambian algo entre poses.
- **Tiempos** (hilo de P-ty62py, del 2027-01-01): cae de 41,8 a 43,6 s del vídeo, grita de 44,0 a 45,45 y aguanta la pose hasta el 49. Clips mejor el 11 de enero; tope, el 12.
- **Un plano más:** el niño de pie ante el poblado, 5,2 s más 0,5 a cada lado, en la escena 10. Preguntan si vale el clip de pie de 6,8 s, con humo y fuego en movimiento.
- Mirados el montaje y las cuatro poses grandes, en pequeño: sirven. El Previo anterior del niño es de otro fondo; sus ajustes están en `spike/gvag-47-fuego`.
- **Decidido por la persona (2027-01-02, Q-70 a Q-72):** el niño va primero; `nombre-viento` será la escena 10 entera, con objetivo el 9 de enero y sin garantía; no se piden más dibujos. Contestado a los dos repos.
- **Diseño del Previo:** un clip de 15,8 s (del 33,7 al 49,5 del vídeo). Plano abierto y fijo, de pie y caída tapada con polvo; corte a un plano cercano en el 43,4 para alzar los brazos y gritar; aguanta y la cámara se aleja hasta el 49. El trozo de pie vale también para la escena 10.
- **Previo del niño, hecho** (`gvag-47/previo-nino-2/tarkor-apertura.mp4`, 960×540, 30 fps, 474 fotogramas; `spike/gvag-47-fuego`): sin congelados y sin más salto que el corte del 43,4. Mirado en fotogramas y tiras, no en movimiento. Entre de pie y de rodillas no hay dibujo intermedio: la figura baja encogiéndose y el cambio lo tapan el movimiento y el polvo. Pendiente de la persona (Q-73).
- **Respuesta de la persona al Previo del niño (2027-01-02, Q-73 b):** no. La imagen pierde calidad frente al dibujo, los efectos entran de golpe y fuerzan (quiere transición) y todo junto sobrecarga. Pide añadir los efectos poco a poco, valorándolos uno a uno, y métodos que se elijan según la escena, no reglas fijas.
- **Medido:** la pérdida venía del tamaño (960×540), del plano cercano (fondo ampliado casi al doble y desenfocado), del humo (mezclaba dos muestras separadas) y del color sin etiquetar.
- **Método elegido:** «uno a uno», del catálogo `docs/research/metodos-animar-ilustracion.md`. La página enciende cada efecto por separado (`?con=`), pinta al tamaño del dibujo y reduce a 1920×1080 con el color etiquetado. Siete clips de 5 s del niño de pie (`gvag-47/nino-uno-a-uno/`), hechos.
- **Idea para la caída y el grito, sin hacer:** un solo plano que se acerca despacio (hasta unos 1700 px del lienzo), sin corte ni temblor; bajar de 41,75 a 42,85 fundiendo los dos dibujos ya alineados; alzar los brazos de 43,05 a 44,15; polvo suave y lento.
- **Resultado de los siete clips:** sin efectos, el fotograma es casi idéntico al dibujo (51,9 dB): el proceso ya no quita calidad. Detalle que conserva cada efecto en su zona, medido en el vídeo: humo 96 %, fuego 97 %, cielo 96 %, figura 98 %, arena y bruma 97 %, chispas 100 %. La arena y la bruma son lo que más cambia entre fotogramas y apenas se ven: candidatas a quedarse fuera. Mirados en fotogramas, no en movimiento. Pendiente de la persona (Q-74).
- **Q-74 a (2027-01-02):** se empieza por humo y fuego y se añaden el cielo y la figura de uno en uno. Arena y bruma, fuera; chispas, para el final. Tres clips acumulados en `gvag-47/nino-suma/`, en marcha.
- **Tres clips acumulados, hechos** (`gvag-47/nino-suma/`): sin saltos (el mayor cambio entre fotogramas es 1,3 veces la media) y sin manchas ni cortes en los fotogramas mirados. En movimiento, lo juzga la persona (Q-75).
- **Q-75 a (2027-01-02):** humo, fuego, cielo y figura quedan de base. **Caída, en curso:** un solo plano, 1,45 s desde el 41,75; siete marcas comunes a los dos dibujos (coronilla, orejas, piel, cinturón, falda, pies) se deforman a la vez y uno se funde en otro en marcha; la cadera va antes y la cabeza llega la última. Polvo y cámara, apagados, para valorarlos aparte.
- **Caída, hecha** (`gvag-47/nino-caida/`, 4 s a 1920×1080: sola, con polvo lento y con la cámara acercándose). El cambio entre fotogramas sube y baja sin picos. Punto débil: las vendas se funden con las plantas de los pies hacia el 42,7, y el polvo llega después, así que no lo tapa. Si molesta, dibujo intermedio a `image-generator`. Mirada en fotogramas; en movimiento, la juzga la persona (Q-76).
- **Q-76 d (2027-01-02):** polvo y cámara, bien; la caída, no: «no parece que se cae, más bien que se encoge». Causa: se aplastaba el cuerpo entero a la vez. Se rehace en tres tiempos que se pisan: ceden las rodillas con el cuerpo ladeado, el torso baja entero sin cambiar de tamaño (las piernas las tapa la falda) y, ya en el suelo, se vence hacia delante.
- **Caída rehecha** (`gvag-47/nino-caida/d-cae-entero`, con polvo y cámara). Segunda causa del encogimiento: el dibujo de rodillas es más pequeño que el de pie (un 24 % menos de alto al posarse); se agranda 1,16 desde el suelo. Mirada en fotogramas: el torso conserva su tamaño y no hay saltos. Puntos débiles: los pies suben unos 47 px mientras cae y, ya de rodillas, la sombra empieza algo por debajo de los pies. La valora la persona (Q-77).
- **Q-77 a (2027-01-02):** la caída rehecha, aprobada («sí, mucho mejor»). Sigue alzar los brazos y el grito, en el mismo plano.
- **Alzar y grito, escrito y sin mirar** (`spike/gvag-47-fuego`, efecto `grito` de `?con=`): los brazos de los dibujos `alzando` y `grito` se mueven con hueso (hombro, codo, puño; `hueso` y `miembro` en el shader, `BR`, `DIB` y `brazos` en `dibuja`). Un solo gesto de 43,20 a 44,08; relevos de dibujo en 43,00-43,32 y 43,74-43,96, con la misma postura; la cabeza se yergue a la vez; aguanta con temblor leve y cede desde el 45,5.
  - **Mirar en la prueba:** hombro cortado o doble, pliegue del codo, puños dobles en los relevos, brazo demasiado largo al colgar, que los puños no se salgan con la cámara.
  - **Orden:** `GW_PLAYWRIGHT_DIR=<repo galivelop> gvrun hold cpu,gpu --app gvanime --timeout 5000 -- node spikes/tarkor_apertura_render.mjs <gvag-47/nino-capas> <salida> DESDE HASTA NOMBRE=EFECTOS`, en segundo plano; `ANCHO=1344` para la prueba (42,9 a 44,6; `humo,fuego,luz,cielo,figura,polvo,grito`). El bueno: 40,8 a 47,5, sumando `camara`, a `gvag-47/nino-grito/`.
  - **Después, de uno en uno:** la tierra que levanta el grito (`tierra`) y las chispas (`chispas`). Con el sí de la persona, el clip entero y la entrega de P-ty62py. Antes del PR, `/code-review` del bloque (pasa de 1000 líneas).
- **Prueba rápida del grito, mirada (2027-01-02):** el gesto es continuo, sin puños dobles ni picos. Corregido, sin comprobar: restos de oreja y pelo flotando sobre la cabeza en el relevo a `grito` (43,74-43,96). Flojo: al empezar a subir (43,3) los brazos quedan algo finos y separados del cuerpo. Lanzado el clip a 1920×1080, `gvag-47/nino-grito/a-grito` (40,8 a 47,5): si falta o pesa 48 bytes, repetir la orden de arriba.
