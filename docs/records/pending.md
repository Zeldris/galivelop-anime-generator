# Pendiente

Lo que queda abierto; la bitácora solo apunta aquí. Se añade y se quita en este archivo.

## Pendiente

- Las skills `gvsd-*` van por la 0.5.0 y ya hay una 0.7.0: actualizarlas con `gvsd`.
- Petición P-z3bfyc a `galivelop-image-generator` (aprender a hacer fijas en 3D con aspecto de grabado): contestar dudas en su hilo y, cuando entreguen, comprobarlo y cerrarla con `gvsd close`.
- Dos `aprobar` a la vez en la misma Escena pueden perder un sí: `aprobado.json` se lee y se reescribe sin cerrojo.
- El sí a un Previo no caduca al cambiar el código de la Escena: `si_previo` (`gvag/plano.py`) solo compara la entrada de `planos.json`. No pedir el de `faro/cierre` hasta que tenga el día.
- El tiempo que falta en `estado` se queda corto: no cuenta el arranque de Blender ni la cola de `gvrun`.
- GVAG-25: los tiempos de cada sonido ya existen (P-59774g, comprobada y cerrada el 2026-12-25). Los da `gvoice timings` de `galivelop-voice-generator`, formato `gvoice.timings/1` (su `docs/api.md`), commit 0680ed0 en `v/marketplace-product`, aún sin llegar a su `main`. El texto tiene que ser justo el que se dice, y los tiempos solo valen para el audio de su huella.
- Limpieza de disco y memoria (2026-12-26, pedida por la persona): temporales de otros repos movidos a la tarjeta, con enlace en su sitio, y compilación de `galivelop-ade` borrada. Avisos por `gvsd`, solo esperan Acuse: A-tmmzc3, A-as1y95, A-cempqz, A-kp6ndy, A-f0bgmp, A-hx5z27, A-7ntqcf, A-gdtexh, A-zjnnne, A-8m50n1, A-m05w08.
- GVAG-40: en `mar.mover`, la pendiente hacia +y sale mal en la malla en abanico (se cuela parte de la de x). Arreglo: `por_y = (dz_fila - por_x * dx_fila) / _dy`, con `dx_fila = np.gradient(x, axis=0)`. No se hace ahora porque cambia la imagen ya aprobada.
- **GVAG-36**, reanudada (Q-44, 2026-12-28): Render parado por la persona (2026-12-28) en 395 de 539 fotogramas, desde `spike/gvag-36-cine` (`f9a0344`), 64 muestras. La Torre de Hércules ya está. Se sigue con `final-v1/noche.sh`, que salta lo hecho. Al acabar, revisar la ola y entregar el vídeo a la persona para su sí.
- GVAG-36: `tanda.sh` se salta el primer fotograma de un tramo que no empiece en 0 (redondea el segundo a 6 decimales hacia arriba).
- GVAG-37: en `cierre` 92 la espuma de los pilotes casi no se ve; que la persona lo juzgue en el Previo. El cálculo de la espuma en `mar.py` no tiene test (usa numpy, que el Python del sistema no trae); tampoco la sombra del muelle y el reflejo de los pilotes (`_a_la_sombra`).
- GVAG-38, leve de la revisión: en `cierre`, la media vuelta esconde la garita detrás del tercer cuerpo y las dos caras a la vista tienen las mismas ventanas abiertas; que la persona lo juzgue en el Previo.
- GVAG-38, leve de la revisión: los tests de `Haz` miden los ángulos sin el recorte y nada prueba el 78 % y el 91 % de zona barrida; y los marcos de ventana en sombra pueden llevar una raya suelta (`_granito` en `tinta.py`: `juntas=0` no quita `trazo`).
- GVAG-42, leve de la revisión: `bruma._sumar` y `mar.alumbrar` no tienen test (usan numpy, que el Python del sistema no trae); no se toca el CI por esto.
- GVAG-7: la carpeta `.trabajo` de las capas entregadas ocupa 653 MB (2026-12-27) y `gvag limpiar` no toca `entregas/`; `docs/ddd.md` dice que los intermedios se borran al aprobar el Plano. Decidirlo cuando vídeo cierre P-m0jhh7.
- GVAG-7: la Ficha dice `mezcla: sRGB`, pero sus medidas llevan los bordes de la ola sobre el vídeo en luz lineal; todo en sRGB, el peor es el 0,447 % (`cierre` 8). El hilo lo avisa, la Ficha no da la cifra.
- GVAG-8, anterior a la tarea: en Python 3.11, `gvag aprobar <plano> fotograma --nivel estable 6` sale con «unrecognized arguments: 6» (comprobado con 3.11.18; en el Python del sistema va bien). El número delante de `--nivel` funciona. Arreglo: en `argumentos` de `gvag/cli.py`, recoger también el `n` opcional, como con las listas.
- GVAG-9: las zonas de la Ficha van en píxeles del tamaño completo y `size` es el de los PNG; con un `porcentaje` menor de 100, `gvag entrega` las rechazaría. Hoy `estable` y `alto` van al 100. Decidirlo si se entrega un tamaño reducido.
- GVAG-9, observación de la revisión: `montaje.orden` puede nombrar capas que no existen y `gvag entrega` no lo dice.
- GVAG-9, de la revisión de cierre: `gvag capas` sale con 0 y `gvag entrega` rechaza lo escrito en tres casos provocados: un archivo ajeno en la raíz de la entrega, un `video.mp4` del Render vacío y un `NaN` en `tiempos` de `planos.json`.
- GVAG-9, de la revisión de cierre: sin `--encargo`, `gvag entrega` acepta una Ficha con la capa `plano` más corta que el Plano, y con fondo opaco, `haz` u `ola` en `RGB`; `gvag capas` nunca las escribe. Tampoco repite los `medidas.repetidos` de la Ficha.
- GVAG-10: las Medidas no comprueban que repetir un fotograma suelto dé el mismo resultado (`docs/ddd.md` §8); pide Blender.
- GVAG-10: las Medidas no van en la Ficha, que `docs/tasks/GVAG-9.md` dejaba para esta tarea.
- GVAG-10: los límites de `restos` (0.01) y `bucle` (1.2) están sin calibrar: no hay ninguna Serie aprobada transparente ni en bucle.
- GVAG-10, leve de la revisión: un Plano `transparent` sin ningún píxel transparente pasa las Medidas.
- GVAG-10, leve de la revisión: `gvag/esquemas/entrega.1.schema.json` (línea 78) y `docs/tasks/GVAG-9.md` (línea 46) aún remiten a GVAG-10 para las Medidas en la Ficha.
- La Ficha de la Entrega no nombra las piezas de la Biblioteca en `origen` (GVAG-11).
- GVAG-11, leve de la revisión: `gvag biblioteca` ignora sin aviso las fichas en subcarpetas de `biblioteca/` o acabadas en `.JSON`.
- GVAG-11, leve de la revisión: una ruta de ficha con un sustituto suelto (`\ud800`) rompe `gvag biblioteca` con traza.
- GVAG-11, leve de la revisión: `gvag biblioteca` imprime `nombre` sin limpiar saltos de línea ni escapes.
- GVAG-12, revisión (leve): al volver a apuntar un Plano tras cambiar la Escena, `marcador apuntar` conserva `Nota` y `Vueltas` de la versión anterior (la especificación dice «lo que no se pasa se conserva»). Decidir si la fila guarda la huella y las pone en `—` cuando cambie.
- GVAG-12, revisión (leve): dos `marcador apuntar` a la vez pueden perder una fila sin error (sin cerrojo y con el mismo `.parcial`). Arreglo: `flock` al leer y escribir en `gvag/marcador.py`.
- GVAG-16, idea de la persona (2026-12-28, para más adelante): dar vida al cielo del faro, con sol y nubes de día y luna y estrellas al anochecer. Cambia la Escena (caducan los síes y hay que rehacer los Renders) y no puede estorbar las zonas del texto. Es, con el menor contenido, lo que separa al `cierre` (7) de la `entrada` (8).
- GVAG-13, revisión (leve): los `cierre-*` nuevos no tienen en `escenas/faro/medidas.json` la excepción del fotograma 1 repetido que sí tiene `cierre`; `gvag medidas` los dará por fallidos en un Render entero. Añadirla antes del primero.
- GVAG-13, revisión (leve): las cajas del texto están en `encuadre.py` y en `zonas.json`. Quitarlas de `encuadre.py` la próxima vez que cambie la Escena (cambia la huella y caducan los síes).
- GVAG-14, leve de la revisión: `biblioteca bajar` no tiene prueba contra un `HTTPResponse` real (un HTTPS local); sus tests la sustituyen.
- GVAG-14, leve de la revisión: `biblioteca bajar` no tiene tope de tamaño ni comprueba que haya sitio antes de bajar.
- GVAG-14, leve de la revisión: tras un SIGKILL quedan `.bajando-*` huérfanos en `descargas/`.
- GVAG-14, leve de la revisión: los archivos que baja `biblioteca bajar` quedan con permisos 0600.
- GVAG-14: Quaternius queda fuera de la muestra (Google Drive responde «Quota exceeded» a la descarga por url; algunos paquetes son QAL, no CC0). Si interesa, la persona baja el paquete a mano (`docs/research/taller-cc0.md`).
- Aviso A-6bgyp4 (`galivelop-social-manage`): si este repo llega a tener instalador de AppImage, al instalar y actualizar en la carpeta de apps de Galivelop escribe las miniaturas freedesktop con su monograma y las quita al desinstalar (referencia: `gvsm/installer.py`). Hoy no tiene instalador.
- GVAG-44: tras cambiar la ola solo se ha rehecho `faro/entrada`. `cierre`, los `cierre-8s` y los formatos vertical y cuadrado tienen los síes caducados; rehacerlos (Previo y sí) solo si se van a volver a entregar.
- Aviso A-8k20bw (`galivelop-video-generator`): monograma GV/AG de este repo en su rama `claude/0.2.0-esquemas`, commit 8531993, `docs/research/monogramas/galivelop-anime-generator.svg`; recogerlo cuando el repo muestre monograma.
- GVAG-45, leve de la revisión de bloque: falta el test de que la zona del nombre se descubre poco a poco en `entrada` (tope a lo que crece por fotograma); hasta entonces, su primera casilla de aceptación queda sin marcar.
- GVAG-45, leve de la revisión de bloque: de las tres formas de fallar de la regla `nace` de `tiempos.comprobar` solo se prueba una (faltan `cae` sin `nace`, y `nace` con `cae` sin `baja`).
- GVAG-45, leve de la revisión de bloque: `docs/records/marcador.md` sigue con la `faro/entrada` anterior (5,49 s/fotograma; la entregada mide 7,786); volver a apuntar y pedir la nota a la persona.
- GVAG-36: el sonido de la intro está entregado y cerrado (P-nza5wd, versión de piano; en la SD, gvag-36/sonido-P-nza5wd). Al publicar, crédito obligatorio: «Salamander Grand Piano», Alexander Holm, CC BY 3.0 (https://creativecommons.org/licenses/by/3.0/), modificado: ecualizado y mezclado.
- D-20 (app instalable como `gvig`): el roadmap no tiene ninguna tarea para ello. Mirar cómo se instala y se usa `gvig` (con agentes, sin ellos y con agentes locales) y proponer a la persona en qué versiones entra; las animaciones de Tarkor viven en `spikes/` y habría que pasarlas a órdenes.
- P-rcaj4h (a `galivelop-runtime`, pedida por la persona el 2027-01-01): que `gvrun hold` espere a que haya memoria libre antes de lanzar la orden. Sin prisa. Al entregarla, comprobarla y cerrar; hasta entonces, un Render cortado se relanza y sigue donde iba.
