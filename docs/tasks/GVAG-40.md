# GVAG-40: el agua de día, a la altura del resto

**Related:** GVAG-5, GVAG-37, GVAG-38

**Objetivo:** que el agua de día tenga la calidad de la torre, el muelle y la consola. Lo pide la persona el 2026-12-27: «teniendo todo más calidad, lo que falla ahora
es eso, en la parte que es de día; en la noche se ve bien».

**Estado:** hecha en su rama, con el sí de la persona (Q-35 a Q-37, 2026-12-27), dado antes de ver los dos retoques que salieron de él.

## Qué falla hoy

Mirado en `cierre` 40 a 1080p:

1. Un solo azul plano de la orilla al horizonte: no hay profundidad, y el horizonte es un corte recto.
2. No le da el sol: solo trazos de un azul medio, finos y algo borrosos. Sin crestas claras ni valles oscuros, no se ve el volumen de la ola.
3. Ni la torre ni las rocas se reflejan ni oscurecen el agua a su pie: parecen recortadas encima. Los pilotes del muelle sí tienen reflejo.
4. La espuma de las rocas es una mancha blanca lisa contra rocas blancas: no se separan.

## Qué se hace

- **Profundidad:** el color cambia con la distancia: más hondo y saturado cerca, más claro hacia el horizonte. Con los azules de la marca, por pasos o trama, no con un degradado
  liso de fotografía.
- **Luz:** tres tonos por ola (valle, cuerpo y cresta al sol) y destellos de papel, pocos, del lado del sol. Trazos nítidos, gruesos cerca y finos lejos.
- **Reflejos:** las rocas en gris azulado, rotas en franjas horizontales, y una sombra al pie. El ocre de la torre se quitó (Q-36): parecía arena.
- **Espuma:** con dibujo: encaje, huecos y un borde de sombra que la separe de la roca y del agua.

Sigue siendo el mismo grabado, no agua realista. La noche no cambia; en el paso del día a la noche (`cierre` 78 a 110) nada salta. Vale también para `entrada`.

## Aceptación

- [x] Los cuatro fallos ya no se ven en `cierre` 40 y 60 ni en los fotogramas de día de `entrada`, si los hay, a 1080p y junto a fotos y grabados de mar.
- [x] `cierre` 117 (noche), los mismos píxeles que antes.
- [x] Del día a la noche sin saltos: `cierre` 78 a 110, cada pocos fotogramas.
- [x] No parpadea: 6 fotogramas seguidos de `cierre` en `previo`, con la diferencia media frente a la de antes.
- [x] La zona del texto, dentro de los límites de GVAG-5. Segundos por fotograma, medidos antes y después.
- [x] La persona da el sí a la fija: Q-35 a Q-37 (2026-12-27), dado antes de ver los dos retoques (sin ocre y espuma de los pilotes).

## Cómo se hizo

- **Tono:** cinco azules planos en `dia.TONOS` (`agua_0`, el `HONDO` de la marca, a `agua_4`). El tono sale de la distancia en la lámina; la ola lo sube o lo baja según la
  pendiente de cara a `dia.SOL` (`mar.al_sol`, por diferencias en la malla) y la altura. El valle de un tono es el cuerpo del anterior.
- **Reflejos:** `mar.reflejado` da qué se ve en el espejo del agua desde la cámara. La altura que se ve reflejada se multiplica por 2,6 (`ACORTA`), así que el reflejo sale más corto que en un
  espejo quieto (una roca en y = -2,6 y de 0,8 de alto: 4,3 unidades en vez de 9,0); solo se reflejan las rocas.
- **Espuma:** un panal con huecos de agua clara, un canto hondo por fuera y la línea de sombra al pie. La misma (`tinta._espuma_de_dia`) en las rocas y en los pilotes (Q-37);
  de noche, los pilotes siguen con sus hilos.
- **Noche:** el dibujo de día se funde con el de siempre entre `noche` 0,09 y 0,55; desde ahí solo queda el de siempre.

## Medidas (2026-12-27)

- **Noche:** diferencia media y máxima, 0 en `cierre` 117 (`estable` y `previo`), `cierre` 110 (`previo`) y `entrada` 60 (`estable`). `entrada` es toda de noche: no tiene agua de día. Tras Q-36 y Q-37, PSNR `inf` en
  `cierre` 110 y 117 y `entrada` 60 (`estable`).
- **Del día a la noche**, cambio medio del agua (de 255) entre fotogramas en `previo`, ya con la espuma nueva de los pilotes: 78-86, 16,1 (antes 16,2); 86-94, 49,2 (47,6); 94-102, 38,8 (38,2); 102-110, 15,6 (15,6).
- **Parpadeo**, `cierre` 40 a 45 en `previo`, cambio medio del agua entre seguidos: 2,35 a 2,41; antes, 2,37 a 2,42.
- **Tiempo por fotograma** en `estable`, con el material ya compilado: `entrada` 10, 11, 20 y 21, 2,55 s de media (antes 2,08; +22 %); `cierre` 50, 2,67 s (antes 2,27; +18 %,
  un solo fotograma). En `previo`, `cierre` 50 a 57, 1,26 s de media (antes 0,96; +31 %). Los «antes» son de otro momento y la máquina estaba compartida (carga de 3,7 a 5,3, con
  trabajo de otro repo): los porcentajes están falseados por el ruido y no sirven para comparar fino.
- **Compilar el material**, una vez por versión, con la caché vacía: el primer fotograma en `previo` pasa de 10,5 a 15,2 s, y el primero con el haz encendido, de 1,6 a 15,1 s. En
  `estable`, con la máquina ocupada, se vieron primeros fotogramas de 27 a 38 s. No se ha repetido tras la espuma nueva de los pilotes.
- **Zona del texto:** en `cierre` el agua empieza en la fila 846 y el enlace acaba en la 520; en `entrada` no cambia ningún píxel del 60.

## Referencias

Solo para mirar, de Wikimedia Commons (consultadas el 2026-12-27); no están en el repo.

- «Great Wave off Kanagawa2.jpg», Hokusai, dominio público: azules planos por pasos y espuma con huecos.
- «1915, flix-vallotton-le-phare-soir.jpg», Félix Vallotton, dominio público: faro reflejado en franjas.
- «Albert Marquet, 1912 - Le phare de Collioure.jpg», dominio público.
- «Cliffs of Moher, placid sea.jpg», Cmccullough, CC BY-SA 3.0: el agua, oscura al pie de la roca.
- «Costa de Dexo con furnas y vistas sobre la torre de Hércules.jpg», Tanja Freibott, CC BY-SA 4.0.
- «Sun reflection on the Thames from Rotherhithe.jpg», Acabashi, CC BY-SA 4.0: destellos cortos y tendidos.
