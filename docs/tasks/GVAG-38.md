# GVAG-38: el faro es la Torre de Hércules

**Related:** GVAG-5, GVAG-6, GVAG-36

**Objetivo:** el faro de `escenas/faro/` pasa a ser la Torre de Hércules (A Coruña). Lo pide la persona (2026-12-26): «que el faro sea la torre de hercules», en la apertura y
en el cierre.

**Estado:** en curso. Fusionada en `gvag-5-faro` (`a4dbdb5`), pero el 2026-12-27 la persona ve los Previos y dice que no es la Torre de Hércules: hay que rehacerla.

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

- La lámpara no se mueve de `optica.LAMPARA`: haz, linterna fija en pantalla y rótulos siguen igual. Lado del cuerpo, unas 1,9 unidades (160 px): de la lámpara al pie hay 4,1
  lados, como en la foto.
- Girada unos 45°, algo menos, para que se vean dos caras: una al sol y otra en sombra. Es lo que la hace reconocible.
- El pináculo, detrás de la linterna, para no tapar el haz en ninguno de los dos Planos.
- Material de sillares de granito en cada cara, con el mismo grabado; hoy las líneas dan la vuelta a una torre redonda.
- Todo modelado a mano. Sin letreros, ni las placas de bronce, ni logotipo.

## Licencia

La obra es del siglo XVIII y se modela desde cero: no entra ningún Modelo, foto ni textura ajena. En lo consultado no aparece ninguna restricción al uso comercial de su imagen, pero
**no se ha comprobado** si el nombre o un logotipo están registrados como marca. Aquí no se usa ni uno ni otro.

## Aceptación

- [ ] La persona la reconoce como la Torre de Hércules a 1080p en `entrada` 60 y `cierre` 40 y 117, junto a fotos desde varios ángulos.
- [x] La linterna, en su píxel, (321, 270) y (1446, 236); la zona del texto, dentro de los límites de GVAG-5: máximo 31 de 255 en `cierre` 124, en `previo`.
- [x] Las gaviotas no la tocan: la tercera sale algo antes (`vuelo.py`), y el test usa el ancho real de la torre.
- [ ] Ventanas, barandas y banda no parpadean entre fotogramas seguidos. Mirado solo en `cierre` 40 a 43, en `previo`; falta verlo entero en los Previos.
- [ ] Check en verde; Previo de los dos Planos visto y aprobado por la persona.

## Cómo quedó

- Medidas en lados del cuerpo: cuerpo cuadrado, 2,36 (la foto da 2,7); segundo, 0,85; tercero, 0,34. El cuadrado es más corto porque no se mueven ni la lámpara ni el pie.
- La plataforma mide 3,3 unidades de ancho, no las 5,2 que saldrían de los 32,40 m: así caben las rocas.
- El pasamanos de la galería cruza la parte baja de la lente. El haz asoma por debajo de la galería, igual que con el faro anterior.

## Diferencias con la real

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

- `tests/test_faro.py` da por hecho que lo más ancho de la torre está a 100 px de la linterna, para que las gaviotas no la toquen: con la Torre hay que ajustarlo, y quizá `vuelo.py`.
- `muelle.py`, `haz.py` y `escena.py` usan funciones de `torre.py`.
