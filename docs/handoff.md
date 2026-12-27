<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gvag-9-encargo`, que sale de `gvag-5-faro` → PR → `v/0.2.0` (nace de `main` cuando la 0.1.0 esté dentro). `gvag-5-faro` → PR → `v/0.1.0` |
| **Fase / tarea** | **GVAG-9**, Encargo y Entrega con esquema y comprobador (ficha `docs/tasks/GVAG-9.md`), elegida por la persona (Q-43). Las dos partes, fusionadas (`3e1783d`) y revisadas; la revisión de cierre, con seis arreglos. Solo faltan las Fichas reales del faro. GVAG-36, parada por ella. Presupuesto de compactaciones: 2 |
| **Último punto estable** | **GVAG-8 cerrada:** `gvag hoja` y `gvag zona`, revisadas (`6151635...03496b5`, seis hallazgos arreglados en `60ec265`) y probadas con los dos Renders aprobados: zonas del texto con máximo 22 de 40, síes válidos. Antes, GVAG-7: capas entregadas en P-m0jhh7 (`043d149`) |
| **Siguiente paso** | **En curso (2026-12-27):** el script de capas sigue en segundo plano; la Ficha de `faro/entrada` ya está escrita, sin dar por comprobada (falta leer la salida de `gvag entrega`), y `faro/cierre` va detrás. **GVAG-9:** 1) `bin/gvag capas faro/entrada --nivel estable` y `faro/cierre`: escriben la Ficha nueva; la primera vez rehacen la mezcla (CPU, unos 10 min cada uno) y los fotogramas salen iguales. 2) `bin/gvag entrega entregas/faro/<plano>.json --encargo encargos/P-m0jhh7.json --carpeta <salida>/<carpeta de la Ficha>`. 3) Marcar la primera casilla de la aceptación y cerrar la tarea. **La 0.1.0 espera a vídeo:** no borrar `agent/GVAG-7-capas` hasta que cierre P-m0jhh7; el Visionado (GVAG-6), también. **GVAG-36:** si la persona la reanuda, autoriza el Render entero sin ver las fijas; falta `tanda.sh`, fijas a 1080p y la ola, y de 12 a 20 h de Render (README de `spike/gvag-36-cine`) |
| **Check** | `bash .claude/gw/scripts/check.sh`: verde |

## Para la próxima publicación

Nada todavía: la 0.1.0 está en marcha.

## Hecho (5 últimas)

1. 2026-12-27 — GVAG-8: órdenes `gvag hoja` y `gvag zona`, con los límites de luz del faro; medidos los dos Renders aprobados. No se copia código ajeno.
2. 2026-12-27 — GVAG-7: orden `gvag capas`, capas de los dos Planos con Ficha y sumas, P-m0jhh7 entregada y revisión de bloque cerrada.
3. 2026-12-27 — GVAG-6: Render final de los dos Planos en `estable` (150 y 180 fotogramas a 1080p, sin huecos, repetidos ni parpadeo). Falta el Visionado con textos y sonido, que pone vídeo tras la Entrega.
4. 2026-12-27 — GVAG-38: la Torre de Hércules, rehecha con las proporciones de las fotos, y el haz solo por el cristal; fusionada en `gvag-5-faro`. Faltan los Previos.
5. 2026-12-26 — GVAG-37: el muelle de `faro/cierre`, rehecho y fusionado en `gvag-5-faro`; falta el sí de la persona al Previo.

## Pendiente

Lo pendiente está en [`docs/records/pending.md`](records/pending.md); se añade y se quita allí.

## Comprobar el estado

- Últimos commits: `git fetch origin <rama> && git log --oneline -5 origin/<rama>`.
- El check: `bash .claude/gw/scripts/check.sh`.
- Flujo bien montado: `python3 .claude/gw/scripts/doctor.py`.
- Estado de la bitácora tal como lo recibe una sesión nueva: `python3 .claude/gw/scripts/recover.py --state`.
