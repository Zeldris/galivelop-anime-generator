<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `claude/tras-010`, que sale de `main` |
| **Fase / tarea** | **Cierre de la 0.1.0.** GVAG-5, 37, 38 y 41, hechas (Q-52); GVAG-36 pasa a la 0.2.0 (Q-53). GVAG-6, hecha (Q-54). Presupuesto de compactaciones: 1 |
| **Último punto estable** | **GVAG-8 cerrada:** `gvag hoja` y `gvag zona`, revisadas (`6151635...03496b5`, seis hallazgos arreglados en `60ec265`) y probadas con los dos Renders aprobados: zonas del texto con máximo 22 de 40, síes válidos. Antes, GVAG-7: capas entregadas en P-m0jhh7 (`043d149`) |
| **Siguiente paso** | **0.1.0 en `main`** (PR #13, confirmado por la persona, 2026-12-29). Falta: abrir `v/0.2.0` desde `main` y llevar allí `gvag-9-encargo` (GVAG-9 a 14) conservando este cierre; contestar A-7s1jej con tiempos y licencia; recibir la Entrega de P-nza5wd (sonido de la intro); GVAG-36, 44 y 45. `agent/GVAG-7-capas` se puede borrar cuando la persona lo diga |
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
