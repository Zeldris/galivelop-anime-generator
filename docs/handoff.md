<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `claude/cierre-010`, que sale de `v/0.1.0` → PR → `v/0.1.0`; después, PR `v/0.1.0` → `main` |
| **Fase / tarea** | **Cierre de la 0.1.0.** GVAG-5, 37, 38 y 41, hechas (Q-52); GVAG-36 pasa a la 0.2.0 (Q-53). GVAG-6 espera Q-54. Presupuesto de compactaciones: 1 |
| **Último punto estable** | **GVAG-8 cerrada:** `gvag hoja` y `gvag zona`, revisadas (`6151635...03496b5`, seis hallazgos arreglados en `60ec265`) y probadas con los dos Renders aprobados: zonas del texto con máximo 22 de 40, síes válidos. Antes, GVAG-7: capas entregadas en P-m0jhh7 (`043d149`) |
| **Siguiente paso** | Tres fases hechas y retro aplicada; PR #12 (`claude/cierre-010` → `v/0.1.0`) con CI verde, sin fusionar. Falta: fusionarlo (lo confirma la persona), Q-54 (comparar el montaje 3D de vídeo con el 2D: `video-faro3d.mp4` y `video-faro.mp4` en `content/proyectos/galivelop-workflow/2026-12-27/01-guia/media/` de `galivelop-video-generator`) y PR `v/0.1.0` → `main` con su confirmación. El sonido de la intro, `P-nza5wd`, sin Entrega. `agent/GVAG-7-capas` se puede borrar cuando la persona lo diga. No mezclar el roadmap de `gvag-9-encargo` sin conservar este cierre |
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
