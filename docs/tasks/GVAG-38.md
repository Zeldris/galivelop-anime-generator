# GVAG-38: el faro es la Torre de Hércules

**Related:** GVAG-5, GVAG-6, GVAG-36

**Objetivo:** el faro de `escenas/faro/` pasa a ser la Torre de Hércules (A Coruña). Lo pide la persona (2026-12-26): «que el faro sea la torre de hercules», en la apertura y
en el cierre.

**Estado:** hecha (la persona, 2026-12-29, Q-52). Antes: en curso. Fusionada en `gvag-5-faro` (`a4dbdb5`), pero el 2026-12-27 la persona ve los Previos y dice que no es la Torre de Hércules: hay que rehacerla. Rehecha, y con el haz saliendo solo por el cristal. La persona dio el sí a las fijas el 2026-12-27: la torre con el haz recortado y la
piedra ocre. Faltan los Previos.

## Alcance

- `entrada` y `cierre` comparten `torre.py`: cambian los dos a la vez y siguen teniendo el mismo faro. **El sí al Previo de `entrada` era con el otro faro: se quita y se vuelve
  a pedir.**
- La intro realista (GVAG-36) tiene su propio faro y sigue parada; el suyo se cambia allí cuando la persona la retome («en la de open ya lo haremos»).
- P-m0jhh7 pide el faro de la lámina 2D. Cuando la persona dé el sí al nuevo, se avisa a `galivelop-video-generator`: su pareja 2D y sus ilustraciones usan el otro.

## Cómo es (medido el 2026-12-26)

Con fuente:

- 55 m de alto en total; cuerpo principal cuadrado, de 11,75 m de lado; plataforma poligonal de 32,40 m de ancho
  ([Ayuntamiento de A Coruña](https://www.coruna.gal/the-tower/en/discover-the-tower/curiosities-of-the-tower)).
- Forro de granito de Eustaquio Giannini, de 1788 a 1790 o 1791 según la fuente, con dos cuerpos octogonales encima y una banda en espiral que recuerda la rampa romana
  ([Buildings 2023, 13(5), 1219](https://www.mdpi.com/2075-5309/13/5/1219)).

A ojo, sobre dos fotos de Wikimedia Commons que solo sirven de referencia y no entran en el repo («Torre de Hércules 2023.jpg» y «Torre de Hércules -
DivesGallaecia2012-62.jpg»):

- **Cuerpo cuadrado:** alto, unas 2,7 a 2,8 veces el lado, sin estrecharse. Cornisa saliente arriba.
- **Ventanas:** en cada cara, 4 filas de 2, rectangulares, con marco y dintel; unas abiertas y otras ciegas.
- **Banda:** una línea en relieve que en todas las caras sube hacia la derecha de quien mira, unas 5 por cara, y enlaza en las esquinas.
- **Segundo cuerpo:** nace del cuadrado con un faldón que se curva y pasa a octógono; alto, casi 1 lado; ventana en las caras y cornisa.
- **Tercer cuerpo:** octógono más estrecho, de unos 0,45 lados de ancho y 0,35 de alto; galería con barandilla fina.
- **Linterna:** acristalada, con cúpula baja y clara.
- **Pináculo:** pegado a la linterna, un cono de piedra con anillos, más alto que la cúpula, con pararrayos.

## Cómo se hace

- La lámpara no se mueve de `optica.LAMPARA`: linterna fija en pantalla y rótulos siguen igual. El lado del cuerpo sale de ahí: de la lámpara al pie hay 4,1 lados, como en la foto.
- Girada unos 45°, algo menos, para que se vean dos caras: una al sol y otra en sombra. Es lo que la hace reconocible.
- El pináculo, al otro lado del haz en los dos Planos: en `cierre` la torre da media vuelta (`VUELTA`, en `torre.py`) y queda a la derecha de la linterna. Las rocas no giran.
- Material de sillares de granito en cada cara, con el mismo grabado; hoy las líneas dan la vuelta a una torre redonda.
- Todo modelado a mano. Sin letreros, ni las placas de bronce, ni logotipo.

## Licencia

La obra es del siglo XVIII y se modela desde cero: no entra ningún Modelo, foto ni textura ajena. En lo consultado no aparece ninguna restricción al uso comercial de su imagen, pero
**no se ha comprobado** si el nombre o un logotipo están registrados como marca. Aquí no se usa ni uno ni otro.

## Aceptación

- [x] La persona la reconoce como la Torre de Hércules a 1080p en `entrada` 60 y `cierre` 40 y 117, junto a fotos desde varios ángulos. Sí del
      2026-12-27, a las fijas, no al Previo ni al Render.
- [x] La linterna, en su píxel, (321, 270) y (1446, 236); la zona del texto, dentro de los límites de GVAG-5: máximo 22 de 255 en `entrada` 60 (`estable`) y en la zona del enlace de `cierre` 130 (`previo`).
- [x] Las gaviotas no la tocan: la tercera sale algo antes (`vuelo.py`), y el test usa el ancho real de la torre.
- [ ] Ventanas, barandas y banda no parpadean entre fotogramas seguidos. Con la torre nueva, sin mirar: se ve en los Previos.
- [ ] Check en verde; Previo de los dos Planos visto y aprobado por la persona.

## Cómo quedó

Rehecha el 2026-12-27: la torre sale de las proporciones de las fotos y la lámpara, el haz y el halo se ajustan a ella. En lados del cuerpo cuadrado; en las fotos, a ojo y
corrigiendo que se ven dos caras en escorzo:

| | Real | La nuestra |
|---|---|---|
| Cuerpo cuadrado, alto | 2,7 a 2,8 en las fotos, que lo acortan | 2,80 |
| Segundo cuerpo, alto y ancho | 0,7 a 0,8; 0,78 a 0,83 | 0,80; 0,78 |
| Tercer cuerpo, alto y ancho | 0,31 a 0,38; 0,45 | 0,36; 0,45 |
| Cristal de la linterna, ancho | 0,26 a 0,32 (un 20 % de lo que se ve del cuerpo) | 0,30 |
| Pináculo, alto desde la terraza | 0,93 a 0,95 | 0,97 |
| La punta del pináculo sobre la cúpula | 0,16 a 0,23 | 0,19 |
| Del pie al pararrayos | 4,68 (55 m entre 11,75) | 4,70 |
| Banda: sube por cara, y de línea a línea | 0,12; 0,52 | 0,13; 0,52 |
| Ventana, ancho y alto | 0,15; 0,25 | 0,145; 0,25 |
| Plataforma, ancho | 2,76 (32,40 m) | 2,76 |

- La linterna sigue en su píxel, (321, 270) y (1446, 236): con las proporciones reales, el lado mide 1,81 unidades (152 px) y el pie queda casi donde estaba.
- La banda es una hélice de un solo hilo, no de dos. Filas de ventanas: en `entrada`, 4 en la cara del sol y 5 en la de sombra, con la de abajo de esta cortada por el suelo; en `cierre`, con la media vuelta, las dos caras que se ven tienen 5 y ninguna cortada.
- El haz sale solo por el cristal: ver «El haz».
- La piedra tiene color propio, cálido de día y gris azulado de noche (`piedra` en `dia.py`), con sillares pequeños; el grabado son sus juntas. Las rocas, con el dibujo de antes, recolocadas y más bajas para que se vea el muro.
- Están la garita y la caseta de la plataforma. No están las farolas del muro, los cables del pináculo ni la línea vertical junto a las esquinas. Las cuñas salen algo más curvas que las reales.

## El haz

Pedido por la persona el 2026-12-27: la luz no salía del foco al apuntar hacia abajo y atravesaba la piedra. Los `tiempos` y sus ángulos no cambian.

- Es una lámina que nace dentro de la lente, con el 65 % de su ancho (`RADIO_HAZ`): más ancha, en ningún ángulo saldría entera entre la cúpula y la galería.
- De los rayos que la forman, solo se dibujan los que pasan bajo la cúpula y sobre la galería, vistos desde la cámara de ese fotograma (`optica.abertura`). Al subir o bajar se
  estrecha hasta desaparecer. El foco alumbra lo mismo que se ve; sin haz, nada. El halo y la linterna siguen encendidos.

| Fotogramas (ángulo del eje) | `entrada` | `cierre` |
|---|---|---|
| Sin haz, tapado por la cúpula | 1 a 20 (-62° a -44°) | ninguno |
| Recortado por la cúpula | 21 a 28 (-40° a -1°) | 79 a 103 (205° a 181°) |
| Entero | 29 (5°) | 104 a 106 (177° a 170°) |
| Recortado por la galería | 30 a 35 (11° a 41°) | 107 a 114 (166° a 142°) |
| Sin haz, tapado por la galería | 36 a 95 (45° a 73°) | 115 a 167 (139° a 123°) |

En `cierre`, el haz está apagado hasta el 78 y desde el 168.

Consecuencia: la luz sobre el agua, la roca y la espuma que pedía GVAG-5 se pierde. El haz y el foco se cortan antes de bajar: el eje solo toca el agua dentro del cuadro
en `entrada` 34 y 35 y en `cierre` 113 y 114, con 1,4° o menos de media abertura. Y `apaga` ([147, 168] en `cierre`) ya no se nota, porque el haz está tapado desde el 115.

El haz barre así las zonas acordadas con vídeo, medido en una rejilla de 20 × 10 px: el 78 % de la del texto (`entrada`) y el 91 % de la del enlace (`cierre`); antes, el 100 %.
Quedan sin barrer la esquina de abajo a la izquierda de la del texto (de x 640, bajo y 450, a x 1365, en y 865) y la de abajo a la derecha de la del enlace (x de 985 a 1200, y de 407 a 520).

## Diferencias con la real (de la torre rechazada)

A ojo, sobre una hoja con cuatro fotos de Wikimedia Commons a la misma altura:

- **Linterna:** casi el doble de ancha que la real (0,36 lados aparentes frente a 0,2), y la cúpula llega a la altura del pináculo; en la real queda claramente por debajo.
- **Pináculo:** el real es un cono liso y macizo que se afila; el nuestro va por tramos, como un remate torneado.
- **Faldón:** al real le asoman cuñas de piedra en las esquinas, donde el cuadrado pasa a octógono; el nuestro es una falda curva lisa.
- **Banda:** sube con el doble de inclinación y en trazo negro; la real es suave y fina.
- **Plataforma:** la real es un muro bajo y mucho más ancho que la torre; la nuestra, un zócalo estrecho entre rocas.
- **Cuerpo:** más corto, con ventanas grandes; hay caras de la real con 5 filas, no 4.
- **Piedra y cornisas:** la real tiene sillares pequeños y aleros finos; la nuestra, bloques grandes, rayas onduladas y molduras gruesas.
- **Falta** la garita con cúpula junto al tercer cuerpo.

Confirmado por la persona el 2026-12-27, los ocho puntos y que la lámpara cambie de tamaño y se mueva un poco: primero la torre con sus proporciones reales y después la lámpara y el haz ajustados a ella, naciendo de la lente; la luz se movería un poco en
pantalla y habría que comprobar los rótulos. Antes de repetir los Previos, una fija junto a las fotos.

La hoja está fuera de git, en la carpeta de salidas, `comparaciones/torre-de-hercules.png`. Fotos de Commons, solo de referencia: «A Coruña - Torre de Hércules 02.JPG»,
«Torre de Hercules, A Coruna, Spain 06-2024.jpg», «Πύργος του Ηρακλή 2026-08-10 2936.jpg» y «A coruna torre de hercules sunset.jpg».

## Ojo

- `torre.ventana` no incluye el pináculo. Hoy no importa; con otros ángulos en `planos.json`, el haz podría atravesarlo.
- `tests/test_faro.py` compara las gaviotas con la torre sin la plataforma, que es más ancha y queda por debajo de ellas.
- `muelle.py`, `haz.py` y `escena.py` usan funciones de `torre.py`.
