# Taller: muestra de piezas CC0 en el Motor (GVAG-14)

Comprobado el 2026-12-28 con Blender 5.2.6. Nueve piezas, 52 MB, ninguna en git: cada una tiene su ficha en [`biblioteca/`](../../biblioteca/) y
se baja con `bin/gvag biblioteca bajar [id]` a `<salida>/descargas/taller/<id>/`. La hoja de imágenes queda en `<salida>/gvag-14/hoja.png`.

## Licencias leídas

| Fuente | Página | Lo que dice | Qué bajamos |
|---|---|---|---|
| KayKit (Kay Lousberg) | `LICENSE.txt` de cada repo en <https://github.com/KayKit-Game-Assets>, en el commit que lleva la url de la ficha | «License: (Creative Commons Zero, CC0)» y «This content is free to use in personal, educational and commercial projects» | GitHub raw a commit fijo |
| Poly Haven | <https://polyhaven.com/license> | «Our assets are all licensed as CC0» y «You can use our assets for any purpose, including commercial work» | `dl.polyhaven.org` |
| ambientCG | <https://docs.ambientcg.com/license/> | «All ambientCG assets are provided under the Creative Commons CC0 1.0 Universal License» | `ambientcg.com/get?file=…` |
| Quaternius | <https://quaternius.com/faq.html> y la página de cada paquete | «each kit uses either CC0 or the QAL License» | Nada (ver abajo) |

Las urls de Poly Haven y ambientCG no llevan versión: si la fuente rehace un archivo, `bajar` falla por la suma y hay que mirar el cambio. Las
listas de archivos de Poly Haven salen de su API, que pide un `User-Agent` propio ([condiciones](https://github.com/Poly-Haven/Public-API/blob/master/ToS.md));
`bajar` no usa la API.

## Quaternius: fuera de la muestra

- No publica una url directa fiable: cada paquete es una carpeta de Google Drive. Se puede listar, pero las descargas por url probadas (dos modelos
  y el `License.txt` de dos paquetes) respondieron «Quota exceeded» en varios intentos del 2026-12-28.
- No todo es CC0: hay paquetes bajo la [QAL](https://quaternius.com/license.html) (v1.0, fechada el 8/28/2026), que no deja redistribuir las piezas
  sueltas. Antes de usar un paquete se mira la licencia de su página; `gvag biblioteca` no admite QAL.
- Páginas leídas que dicen CC0: Ultimate Nature, Ultimate Animated Animals, Animated Women, Pirate Kit, Universal Animation Library y Universal Base
  Characters.
- Su GitHub (`Quaternius/TestGltfAssets`) tiene tres modelos sin archivo de licencia: no se usa.
- Para meter una pieza suya, la persona baja el paquete a mano y se decide de dónde la toma `bajar` (una release propia, si es CC0).

## Piezas

Triángulos de las mallas visibles al importar. Las texturas se probaron en una esfera y un plano, con color, normal y rugosidad.

| Pieza | Triángulos | Esqueleto | Movimientos | Pegas | Para qué vale |
|---|---|---|---|---|---|
| `kaykit-caballero` | 6.952 (15 mallas) | 41 huesos (`Rig`, con controles IK) | 76, a 24 fps | Entran a la vez todas las armas y escudos, y hay que ocultar los que sobren. Aspecto de juguete, lejos del grabado del faro. Un solo atlas de 1024 | Probar movimiento de personajes y el paso entre Esqueletos (GVAG-24); figuras pequeñas en plano general |
| `kaykit-esqueleto-guerrero` | 5.934 (10 mallas) | Los mismos 41 huesos, con los mismos nombres | 95: los 76 del caballero y 19 más | El mismo aspecto; los ojos brillan con su propio material (`Glow`) | Lo mismo; confirma que los movimientos de KayKit sirven de un personaje a otro |
| `kaykit-farol-de-poste` | 568 (2 mallas) | No | No | Muy simple; el cristal va pintado y no alumbra | Utilería de fondo |
| `polyhaven-farol` | 33.902 (2 mallas) | No | No | Escala real (29 cm). El cristal es un material aparte y sale oscuro en EEVEE. Sin llama | Primer plano; farol de mano de noche |
| `polyhaven-boya` | 12.240 | No | No | Escala real (2,7 m). Foto realista, con su mapa de emisión | Vida en el mar del faro |
| `polyhaven-rocas-de-costa` | 771.724 | No | No | Muy densa para su tamaño (4 m): para repetirla hay que instanciar o reducir. Es un trozo suelto, no un acantilado | Pie del faro y primer plano de costa |
| `polyhaven-tablones` | — | — | — | 1k se queda corto en primer plano | Muelle y madera gastada |
| `ambientcg-roca-035` | — | — | — | Trae un `.blend` en el zip: no se abre, se usan los JPG. El zip hay que abrirlo antes de usarlo | Roca mojada y acantilado; el color es casi negro |
| `ambientcg-adoquin-138` | — | — | — | Mapas de 512×1024, no cuadrados. Lo mismo del zip | Suelo de puerto o de paseo |

Comunes: las seis mallas traen UV y ningún texto incrustado. Para integrarlas en el dibujo del faro habrá que rehacerles el material; eso queda
fuera de esta tarea.

## Resumen por fuente

- **KayKit:** la mejor para personajes y movimientos CC0 ya puestos y con url estable. Estilo de juguete.
- **Poly Haven:** la mejor para objetos y rocas realistas en primer plano; pesan más.
- **ambientCG:** materiales PBR en un zip, con url sencilla.
- **Quaternius:** mucho catálogo con esqueleto, pero sin descarga que se pueda repetir desde un script.

## Veredicto de la persona (2026-12-28, Q-51)

Se quedan las 9 piezas, para un posible juego de Tarkor u otra variante. No dan la calidad de las imágenes de Tarkor de `galivelop-image-generator`: no son para sus vídeos.
