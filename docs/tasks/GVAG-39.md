# GVAG-39: la consola de `faro/cierre` recuerda a una Steam Deck

**Related:** GVAG-5, GVAG-37, GVAG-38

**Objetivo:** que la consola del muelle se reconozca como una Steam Deck. Lo pide la persona el 2026-12-27, tras dar el sí al faro: «creo que nos falta mejorar el
puente y la consola que sea mas una steam deck».

**Estado:** hecha y revisada, con el sí de la persona a la fija (2026-12-27).

## Qué se hace

- **Proporción:** 298 × 117 mm de frente (2,55 a 1); la de hoy es 2,08 a 1. Extremos redondeados, con las empuñaduras más bajas y salientes.
- **Color:** carcasa casi negra, con la pantalla encendida en el azul de la Escena; de noche se sigue leyendo por su línea clara.
- **Mandos:** arriba a cada lado, un stick; por fuera de ellos, cruceta a la izquierda y cuatro botones en rombo a la derecha; debajo de cada stick, un panel táctil
  cuadrado; más abajo, un botón pequeño y la rejilla del altavoz. Gatillos asomando por arriba.
- **Sin marca:** ni logotipos ni letras, tampoco en los botones (los Planos no llevan texto).

## Hecho (2026-12-27)

Las medidas, en mm de la real, están en `SILUETA`, `MANDOS` y `REJILLA` de `muelle.py`. Las del cuerpo son las de la ficha; las de los mandos salen de una foto de
frente («ASUS ROG-Handheld-Leistungsanalyse 06», Geekerwan, CC BY 3.0) a 4,7 px por mm: valen a 1 mm.

| | Real | Nuestra |
|---|---|---|
| Cuerpo | 298 × 117 (2,547 a 1) | 298 × 117 (2,547 a 1) |
| Cristal | 176 × 108 | 176 × 107 |
| Stick: centro, desde el medio y desde abajo; diámetro | 104, 93; 27,5 | 103,9, 92,6; 27,5 |
| Panel: centro; lado | 107, 60; 33,5 | 107,1, 59,4; 33,5 |
| Cruceta: centro; ancho | 133, 98; 23 | 132,9, 97,7; 23 |
| Botones: centro del rombo; diámetro | 133, 98; 9 | 133,1, 97,7; 9 |

Pasa de 2,45 a 4,3 unidades de ancho y, en todo el paseo de la cámara, su caja va de x 148 a 676 e y 753 a 954. Los gatillos asoman algo más que en la foto, para que se
vean. La línea clara entre piezas es del dibujo, no de la real: la persona la deja (2026-12-27) y quita el rayado de las empuñaduras.

## Aceptación

- [x] En `cierre` 40, a 1080p y junto a fotos de la real, la persona la reconoce. Sí del 2026-12-27, a la fija y a su tamaño.
- [x] De noche (`cierre` 117) se distinguen pantalla, sticks y paneles.
- [x] Sin texto, logotipos ni marcas. Sigue por debajo de la zona del texto (x 80 a 1200, y 160 a 520).
- [x] Medidas y sitio de cada mando, comprobados con un test sin Blender.

## Referencias

Fotos de Wikimedia Commons, solo para mirar; no van al repo: «Steam Deck (front)» y «Comparison of Nintendo Switch, Nintendo Switch OLED, and Steam Deck», CC BY-SA 4.0.
