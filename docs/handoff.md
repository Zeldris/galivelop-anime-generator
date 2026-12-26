<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gvag-5-faro` → PR → `v/0.1.0` |
| **Fase / tarea** | **GVAG-36**, intro de estudio realista con cámara de cine (ficha `docs/tasks/GVAG-36.md`), pedida por la persona al ver el grabado. **GVAG-5**, hecha y medida; tras el Visionado (GVAG-6), la persona pide GVAG-37 y GVAG-38. Presupuesto de compactaciones: 1 |
| **Último punto estable** | GVAG-5 medida a 1080p en `estable` y `alto`, con todas sus casillas; los dos Planos completos en `gvag-5-faro`; GVAG-3 fusionada en `v/0.1.0` (PR 5) |
| **Siguiente paso** | La persona pide mejor muelle (**GVAG-37**, repartida a un subagente `sonnet medium` en la rama local `agent/GVAG-37-muelle`, `.claude/worktrees/GVAG-37-muelle`, desde `61cc891`; si se cortó, seguir desde sus commits y `git status` de esa carpeta. Al volver: mirar día y noche a 1080p, revisión corta con `gw-reviewer`, `merge-branch.sh` y enseñarlo a la persona) y que el faro sea la Torre de Hércules (**GVAG-38**, detrás, y al fusionarla se quita de `aprobado.json` el sí al Previo de `entrada`: las dos tocan `tinta.py`); cada una, en su ficha. Después, Previo nuevo de `entrada` y `cierre`, el sí de la persona a los dos y a un fotograma en `estable`, y solo entonces el Render (**GVAG-6**, unos 15 min). El sí al Previo de `entrada` era con el faro viejo. **GVAG-36**, parada hasta que la persona avise (memoria): en `spike/gvag-36-cine` (`574ee68`), con 3 de 6 fijas, relanzar Blender (2,9 GB de RAM) y hacer 18,7, 19,3 y 20,3 y la prueba de desenfoque; revisión de director con Fable y a la persona, que apruebe el fotograma con el coste del Render (unas 40 h a 128 muestras, estimado). Sin Render entero hasta ese sí |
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
