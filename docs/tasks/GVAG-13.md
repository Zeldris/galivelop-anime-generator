# GVAG-13: el faro en vertical y cuadrado, y el cierre de 8 s

**Objetivo:** que `escenas/faro/` dé los dos Planos en 1080×1920 y 1080×1080, y el `cierre` de 8 s, desde la misma Escena. Cambian la cámara y dónde va
cada cosa en pantalla; Modelos, materiales, día, noche y tiempos son los mismos.

**Estado:** en marcha.

## Decidido por la persona (Q-46 a Q-50, 2026-12-28)

- Vertical 1080×1920 y cuadrado 1080×1080, a 30 fps.
- Se llega hasta un fotograma a tamaño completo y el Previo, con su sí. Render entero y Entrega, cuando otro repo los pida con un Encargo.
- Texto arriba y faro abajo. En vertical, nada importante en la franja de abajo, que tapan los botones de Shorts y Reels. Se confirma con dos fijas por formato.
- El `cierre` conserva el muelle con la consola y las tres gaviotas, recolocados.
- `cierre` de 8 s: 240 fotogramas; los tiempos del de 6 s no cambian y los 2 s de más quedan al final, para leer. En los tres formatos. La cámara es la excepción: su movimiento lento se reparte entre los 240 fotogramas y sigue hasta el final; la persona lo aceptó al ver los Previos (2026-12-28).
- Composición **B** en vertical y en cuadrado (2026-12-28): es la única; la A se quitó. En `cierre`, linterna y muelle se corrieron para que las rocas no rocen el borde derecho.

## Partes, en este orden

1. **Encuadre por formato:** el `size` del Plano elige el encuadre (tamaño de la lámina, píxel de la linterna, px por unidad, horizonte y paseo de la
   cámara). Lo da un módulo sin Blender, como `optica.py`.
2. **Fijas:** `entrada` 60 y `cierre` 70, dos composiciones por formato. La persona elige.
3. **Lo que va en píxeles:** ola y frontera (`borde.py`, `ola.py`), gaviotas (`vuelo.py`), muelle y consola, bruma y mar, según el encuadre elegido.
4. **`cierre` de 8 s** en los tres formatos: solo datos en `planos.json`.
5. **Zonas del texto** de cada formato, medidas con `gvag zona`, y fotograma y Previo de cada Plano para el sí.

## Aceptación

- [ ] Los Planos de 16:9 dan los mismos píxeles que antes (comprobado en fotogramas sueltos de `entrada` y `cierre`).
- [ ] Sin Blender: en cada formato la linterna cae en su píxel, la ola llena el cuadro en su tramo y las gaviotas caben y no se tocan.
- [ ] Cada Plano nuevo tiene su zona del texto lisa y oscura (luz de 40 o menos, de 255) cuando se lee.
- [ ] En vertical, faro, consola y zona del texto quedan por encima de la franja de abajo.
- [ ] La persona da el sí a un fotograma a tamaño completo y al Previo de cada Plano nuevo.

## Fuera

Render entero, capas, Ficha y Entrega de los formatos nuevos; texto y logotipo; cambiar Modelos, materiales o tiempos.
