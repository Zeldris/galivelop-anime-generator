# GVAG-9: Encargo y Entrega, con esquema y comprobador

**Related:** GVAG-7, GVAG-8, GVAG-10, GVAG-11.

**Objetivo:** que otro repo (vídeo, Tarkor, una web) pida un Plano y reciba su Entrega sin preguntas de ida y vuelta, y que un script diga si cada
uno está bien. Cierra el contrato de la sección 7 de `docs/ddd.md`.

**Estado:** en marcha (2026-12-27).

## Formatos

- **`gvag.encargo/1`**, `gvag/esquemas/encargo.1.schema.json`: uno o varios Planos, con la marca, el tamaño, la duración, las marcas de tiempo, las
  zonas del texto y las capas.
- **`gvag.entrega/1`**, `gvag/esquemas/entrega.1.schema.json`: la Ficha que ya escribe `gvag capas`, con `schema`, `background`, `carpeta` y `zonas`.

## Órdenes

**`bin/gvag encargo <archivo|->`** comprueba un Encargo. Admite el JSON solo o un Markdown con un único bloque ` ```json ` que lo lleve: así va dentro
del cuerpo de la Petición de `gvsd`. Con todo bien, una línea por Plano (tamaño, fotogramas y segundos) y los avisos.

**`bin/gvag entrega <ficha.json> [--encargo <archivo|->] [--carpeta <carpeta>]`** comprueba una Entrega:

1. La Ficha contra su esquema, y `<plano>.sha256`, a su lado, contra `sumas_sha256`.
2. Que las sumas nombren justo los fotogramas de cada capa y el vídeo: ni uno más ni uno menos.
3. Con `--encargo`, que el Plano cumple lo pedido.
4. Con `--carpeta`, los archivos: que estén todos, enteros, con su suma, su tamaño y su color.

Las dos dicen **todos** los fallos, no solo el primero, y salen con 1. Funcionan sin configuración, Blender, `gvrun` ni la tarjeta SD: las corre quien
pide, en su equipo, desde un checkout de este repo.

## Decisiones

1. **El esquema es la única verdad.** Lo interpreta un validador propio, pequeño y sin dependencias, que da error ante una palabra de JSON Schema que
   no conoce: así nunca se calla una regla. Quien quiera lo usa con cualquier otro validador.
2. **Lo que el esquema no puede decir va en código:** ids, zonas y capas sin repetir; tramos en orden y dentro del Plano; cajas no vacías y dentro del
   cuadro; fecha real; claves repetidas en el JSON.
3. **Claves desconocidas, error**, para que una errata no se pierda. Añadir una clave opcional no sube el número del formato; quitarla, renombrarla o
   hacerla obligatoria, sí, y el comprobador sigue aceptando el anterior.
4. **`duracion_cerrada: false` vale, con aviso:** solo se hace el Previo hasta que la voz y la música estén.
5. **El Encargo aceptado se guarda en `encargos/<id de la Petición>.json`** y se corrige aquí si se acuerda un cambio en el hilo. Es contra lo que se
   comprueba la Entrega. El de P-m0jhh7 ya está, con los 150 fotogramas que se avisaron, no los 96 pedidos.
6. **El Plano se llama como su `id` en el Encargo.** Es lo que los une.
7. **Un Plano sin ola también se entrega.** `gvag capas` deja hoy sin salida a cualquier Plano que no sea el faro. Sin `tiempos.ola`, copia el Render
   en una sola capa, `plano`, sin Blender.
8. **Lo que no se comprueba se dice.** `gvag entrega` acaba con la lista: marcas de tiempo, bucle, luz de las zonas y texto escrito. La luz ya la mide
   `gvag zona`; meter las Medidas en la Ficha es de GVAG-10, y ordenar `origen` por Modelo, de GVAG-11.

## Cumple el Encargo cuando

- `frames`, `fps`, `size` y `background` son iguales.
- Están todas las capas pedidas, y las que piden `tramo` lo tienen igual; sin él, van del 0 al último. Puede haber capas de más. Sin `capas` en el
  Encargo, hay una sola, `plano`.
- Cada zona pedida está en la Ficha por su nombre, con una caja y un tramo que la contienen y un `maximo` igual o menor.

## Aceptación

- [ ] El Encargo de P-m0jhh7 pasa, y las dos Entregas ya hechas pasan contra él, con sus archivos.
- [x] Un Encargo para web (transparente, en bucle) y uno de Tarkor, en `docs/contrato.md`, pasan en un test.
- [x] Un Plano sin ola se entrega y pasa el comprobador.
- [x] Cada regla tiene un test que falla por su motivo.
- [x] `docs/contrato.md` explica a otro repo cómo pedir y cómo comprobar, sin leer nada más.
