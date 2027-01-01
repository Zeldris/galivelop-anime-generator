# GVAG-48: el dado de hueso de «Grito mi nombre»

**Related:** P-8krm3a (`galivelop-video-generator`, para su GVV-33), GVAG-47

**Objetivo:** un d20 de hueso en 3D, tosco, gastado y con los números grabados, que cae sobre roca rojiza, bota, rueda, levanta polvo y se para. Tres caídas distintas, con los números reales de la partida: 4, 3 y 14.

**Estado:** hecha y entregada (2027-01-01); aceptada por la persona el 2026-12-31. La tormenta de P-ty62py está terminada y el niño espera dibujos, así que se adelanta.

**Fechas:** 2027-01-07 como objetivo, no como garantía (dicho en el hilo); el vídeo sale el 14.

**Lo pedido**

- 1920×1080 a 30 fps. Alrededor de 1 s de caída y al menos 1,5 s quieto con el número a la vista; fotogramas de más al principio y al final.
- Se dice en qué fotograma se para cada una: casa con la voz en los segundos 81,3, 119,4 y 121,6 del vídeo (cambio del 2026-12-31 en el hilo, que no dice qué caída va en cada uno).
- Cámara baja y cercana. Luz cálida y rasante en el 4; noche de tormenta, rojiza y oscura, en el 3 y el 14.
- Mejor el dado con sombra y polvo sobre transparencia y la roca aparte; vale todo junto si queda mejor.
- Piezas: `dado-4`, `dado-3`, `dado-14` (webm o mov con transparencia, o secuencia png).

## Aceptación

- [x] La persona da el sí a un fotograma del dado antes de animarlo (Q-67, 2027-01-01).
- [x] Al pararse, la cara de arriba es la pedida en las tres, con test.
- [x] La persona da el sí al Previo antes del Render entero.
- [x] Entregado en P-8krm3a, con el fotograma de parada de cada clip.
- [x] Acabado y animado, enviado a Tarkor por `gvsd` para que lo valoren como el dado del juego (pedido por la persona al aprobar Q-67).

## 2027-01-01

- **Hecho:** Escena `escenas/dado/`. `d20.py` (sin Blender): caras, numeración corriente con las opuestas sumando 21, trazos de los números y pose con uno arriba; probado en `tests/test_dado.py`. `hueso.py`, `roca.py` y `escena.py`: malla tallada, suelo, cámara y dos luces (`tarde` para el 4, `tormenta` para el 3 y el 14).
- **Primera prueba del 4, vista (sin enseñar a la persona):** el hueso y los números tallados convencen; el dado se salía del cuadro, el 18 del frente mandaba sobre el 4 de arriba, los filos eran romos y la roca, plana. 180 s el fotograma en `previo`, con la GPU compartida y el arranque dentro; sin medir en limpio.
- **Segunda pasada, vista (sin enseñar a la persona):** cámara a 50° (ahora 59°) y dado entero en cuadro, filos más vivos, hueso más pulido y roca con más relieve. Se aparta de la cámara «baja» pedida para que se lea el número; decirlo al entregar.
- **Lo que fallaba en la segunda:** a 50° la cámara mira de frente a la cara delantera y su número compite con el de arriba; la punta de delante quedaba en el aire; el 14, apagado. El fotograma tarda 3 s en `previo` con los materiales ya compilados.
- **Tercera pasada, vista:** el dado se hunde un poco en la arena, y el número que sale conserva el hollín entero mientras los demás lo tienen gastado (`GASTADO` en `hueso.py`), así que el hollín cambia de una caída a otra. Cámara y luz se eligen entre variantes (50° o 59°; sol más o menos por detrás).
- **Elegido y enseñado a la persona (Q-67):** cámara a 59° y luz desde atrás, que alumbra la cara de arriba y deja en sombra las de delante; en la tormenta, un foco rojizo sobre el dado. Los tres fotogramas, a Nivel `estable`.
- **Animado:** `caida.py` (sin Blender) calcula el dado como sólido rígido que bota y rueda sobre las puntas. Por la simetría del d20, cada tirada se gira para que acabe con el número pedido y la pose ya aprobada. `polvo.py` pone nubes y chinas en cada golpe según su fuerza. La cámara tiembla un instante en los golpes fuertes.
- **Tiempos:** 100 fotogramas a 30 fps; los tres se paran en el **fotograma 40** (contando desde 0) y quedan 2 s quietos. El 4 llega por la izquierda, el 3 por la derecha y el 14 por la izquierda baja: por detrás, su sombra entraba medio segundo antes que él.
- **Visto en prueba pequeña (4 y 14):** la caída se lee y acaba en el encuadre aprobado. El relieve de la roca no entra en el cálculo: el dado solo sube y baja con el alto medio del suelo.
- **Revisión de bloque** (desde `061c0e818267`), sin nada grave: la cámara subía unos 5 píxeles antes de cada primer golpe y ahora está quieta hasta él; dos golpes seguidos suman sus sacudidas; de dos contactos casi a la vez cuenta el más fuerte, y el 3 gana un golpe con polvo hacia el fotograma 25. El movimiento del dado no cambia. Los Previos anteriores ya no valen. En el Render, los primeros fotogramas, con el dado aún fuera, pueden salir repetidos en `gvag medidas`: si pasa, apuntar la excepción en `escenas/dado/medidas.json`.
- **Previos con los arreglos** (100 fotogramas cada uno): `dado-4` `e18a65912b33`, `dado-14` `0d2a1161e948`, `dado-3` `74b926de1df9`. Mirados en hojas de fotogramas, no en movimiento: el dado entra, bota, rueda y acaba en el encuadre aprobado, con el número legible desde que frena; el polvo se nota poco.
- **Medidas de los Previos:** pasan. `escenas/dado/medidas.json` excluye de «repetidos» solo los primeros fotogramas, con el dado aún fuera de cuadro y nada que se mueva (salían iguales el 3 en `dado-4` y el 6 y el 7 en `dado-14`).
- **Prueba de los remates** (`spike/gvag-48-remates`, `bd207c6`), vista solo en fotogramas sueltos: el 14 prende y las rajas del 4 y del 3 paran antes del número. No da por aceptada P-2m6sgx.
- **Sí de la persona a los tres Previos** (Q-68, 2027-01-01): «es todo perfecto y me encanta».
- **Aviso a Tarkor** (`world-maker-fantasy`): A-1952c8, con los tres Previos, para que prueben si la animación cabe en el juego. Si les sirve, mandarán una Petición. Al acabar el Render, avisarles en ese hilo.
- **Fotograma 60 en `estable`:** `dado-4` `83f116423f5a`, `dado-3` `5bee3b3df5c2`, `dado-14` `12f73c8963cd`. Comparados con los que aprobó la persona en Q-67: mismo encuadre, luz y número (SSIM 0,991 a 0,995); solo cambian las chinas y el polvo de la caída, ya vistos en los Previos de Q-68. Por eso su sí queda apuntado con esas dos respuestas, sin preguntar otra vez.
- **Turno doble:** `gvag` ya pide su turno con `gvrun hold`; envolverlo en otro `gvrun hold` lo deja esperándose a sí mismo con la GPU cogida hasta que vence el `timeout`.
- **Render cortado dos veces** por falta de memoria en el equipo (lo paró Claude Code con 30 fotogramas del 4 y, después, con 44 del 3) y retomado desde ahí. `gvrun hold` no mira la memoria: pedido en P-rcaj4h.
- **Las tres caídas, acabadas en `estable`:** 100 fotogramas cada uno, Medidas bien, miradas en una hoja de 16 fotogramas, Ficha y sumas en `entregas/dado/` y `gvag entrega` bien (101 archivos cada uno).
- **Entregado** en P-8krm3a con el commit `fb2e23d`: parada en el fotograma 40 (contando desde 0) en las tres. Dicho en el hilo: sin transparencia, cámara a 59° y no baja, y que el clip del 14 entra 0,9 s después de pararse el 3 (119,4 y 121,6 s del vídeo), así que hay que cortar el 3.
- **Tarkor, avisado** de la versión final en A-3hxy8t: un Aviso no admite respuestas, así que no pudo ir en A-1952c8.
- **Queda fuera de esta tarea:** que `video-generator` cierre P-8krm3a o la devuelva, y lo que conteste Tarkor; los remates del dado son de GVAG-49.
