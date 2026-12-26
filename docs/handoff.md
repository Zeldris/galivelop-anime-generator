<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gvag-5-faro` → PR → `v/0.1.0` |
| **Fase / tarea** | **GVAG-36**, intro de estudio realista con cámara de cine (ficha `docs/tasks/GVAG-36.md`), pedida por la persona al ver el grabado. **GVAG-5**, hecha y medida: espera el Visionado de la persona (GVAG-6). Presupuesto de compactaciones: 1 |
| **Último punto estable** | GVAG-5 medida a 1080p en `estable` y `alto`, con todas sus casillas; los dos Planos completos en `gvag-5-faro`; GVAG-3 fusionada en `v/0.1.0` (PR 5) |
| **Siguiente paso** | **GVAG-6**, Visionado de la persona: ve los dos vídeos del Previo (`bin/gvag estado` da la ruta) y decide dos cosas: aclarar la roca casi negra de día (`AMBIENTE`, en `dia.py`) y si el haz bajo tiene que nacer en la linterna y no en la galería. Con su sí, `bin/gvag aprobar` y Render en `estable` (unos 15 min los dos). **GVAG-36**, parada hasta que la persona avise (memoria): en `spike/gvag-36-cine` (`574ee68`), con 3 de 6 fijas, relanzar Blender (2,9 GB de RAM) y hacer 18,7, 19,3 y 20,3 y la prueba de desenfoque; revisión de director con Fable y a la persona, que apruebe el fotograma con el coste del Render (unas 40 h a 128 muestras, estimado). Sin Render entero hasta ese sí |
| **Check** | `bash .claude/gw/scripts/check.sh`: verde |

## Para la próxima publicación

Nada todavía: la 0.1.0 está en marcha.

## Hecho (5 últimas)

1. 2026-12-25 — GVAG-3: órdenes propias (`bin/gvag`), probadas con Blender: un Render cortado se reanuda con los mismos píxeles.
2. 2026-12-25 — GVAG-4: dos fijas de la entrada; la persona elige grabado. Método enviado a `galivelop-image-generator` (P-z3bfyc).
3. 2026-12-24 — GVAG-1: prueba del Motor; EEVEE principal, Three.js para lo sencillo, Cycles solo fijas.
4. 2026-12-24 — GVAG-2: roadmap de la 0.0.0 a la 1.0.0 y DDD aprobados; retro de la 0.0.0 aplicada.
5. 2026-12-24 — DDD borrador 1, investigación de 3D en la Deck, licencias y flujo Galivelop-workflow v0.11.0.

## Pendiente

Lo pendiente está en [`docs/records/pending.md`](records/pending.md); se añade y se quita allí.

## Comprobar el estado

- Últimos commits: `git fetch origin <rama> && git log --oneline -5 origin/<rama>`.
- El check: `bash .claude/gw/scripts/check.sh`.
- Flujo bien montado: `python3 .claude/gw/scripts/doctor.py`.
- Estado de la bitácora tal como lo recibe una sesión nueva: `python3 .claude/gw/scripts/recover.py --state`.
