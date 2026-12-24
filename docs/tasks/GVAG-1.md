# GVAG-1: prueba del Motor

**Pregunta:** ¿con qué Motor se hacen los Planos en la Steam Deck, y cuánto cuesta cada fotograma?

**Veredicto (2026-12-24):** **Blender 5.2.6 con EEVEE y Vulkan es el Motor principal.** Three.js 0.188.0 queda para objetos sencillos y para Previos
muy rápidos. Cycles, solo para una imagen fija suelta: tarda entre 20 y 80 veces más que EEVEE y, en esta Escena, apenas se le nota. Es lo que proponía el
DDD (sección 6), que esperaba a esta prueba.

## Cómo se midió

El mismo faro, con la cámara girando 44° en 60 fotogramas (2 s), a 1920×1080, sin ventana y con el turno de `gvrun`. La máquina **no estaba libre**: otros
trabajos por CPU dejaron la carga entre 5 y 14 para 8 hilos. Las cifras son de un día normal; con la máquina sola deberían bajar, sin medir cuánto.

| Motor y aspecto | Segundos por fotograma (mediana; peor) | 2 s de vídeo | Memoria (proceso + GPU) | PNG de 1 s |
|---|---|---|---|---|
| EEVEE plano, 16 muestras | 1,22; 1,89 | 79 s | 0,5 + 1,4 GB | 39 MB |
| EEVEE grabado, 16 muestras | 1,18; 2,10 | 83 s | 0,6 + 1,4 GB | 48 MB |
| EEVEE realista, 64 muestras y trazado de rayos | 5,11; 6,80 | 316 s | 0,6 + 1,5 GB | 68 MB |
| Three.js plano | 0,12; 0,20 | 9 s | 0,65 + 0,3 GB | — |
| Three.js realista | 0,65; 0,97 | 45 s | 0,66 + 0,3 GB | — |
| Cycles realista por CPU, 48 muestras y quitarruido | 106 a 114 (3 imágenes) | — | 2,2 GB | — |
| Cycles realista por CPU, 256 muestras y quitarruido | 424 (1 imagen) | — | 2,2 GB | — |

Los segundos incluyen guardar el PNG. Sin la primera imagen de cada tanda, que prepara los sombreadores.

**¿Dos Renders salen iguales? Sí, píxel a píxel,** en los tres Motores: repitiendo un fotograma en el mismo proceso y ocho en otro proceso (en Cycles, uno).
Solo cambia si se cambia el controlador: el realista con OpenGL en vez de Vulkan difiere en entre un 6 y un 12 % de los valores, hasta 10 niveles de 255. Por eso la
Ficha tiene que apuntar también el controlador gráfico, y un Plano no se reparte entre los dos.

## Lo que sale de aquí

- **P-m0jhh7** son 276 fotogramas: a estos tiempos, unos 6 minutos en grabado y 24 en realista por cada pasada completa. Con mar que se mueve, haz con volumen
  y tres capas será más; se vuelve a medir en GVAG-5.
- El **grabado** se hace con materiales (la línea engorda donde falta luz) y un contorno, sin coste extra frente al plano.
- Las líneas del mar y del cielo van fijas a la pantalla: en una cámara que se desplace pueden «nadar». A mirar en el Previo (GVAG-6).
- **Paquete de Blender comprobado:** la suma del `tar.xz` oficial coincide con la publicada en `download.blender.org` y en tres copias, y lo instalado es
  igual al paquete archivo a archivo, salvo el dueño. El de Three.js coincide con el registro de npm.

## Sin comprobar

- Tiempos con la máquina libre, y con menos muestras en el realista (los Niveles se fijan en GVAG-3).
- Si el resultado se repite tras actualizar SteamOS (Mesa) o Blender.
- Transparencias, simulación y Personajes: no entraban en la prueba.

## Dónde está

Los guiones, en la rama `spike/gvag-1-motor`, carpeta `prototypes/gvag-1-motor/`: prueba para tirar, no se fusiona. Fotogramas, vídeos y lámina, en la carpeta
de salidas del equipo (`gvag-1/`), fuera de git.
