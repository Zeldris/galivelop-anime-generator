<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gvag-5-faro` → PR → `v/0.1.0` |
| **Fase / tarea** | **GVAG-36**, intro de estudio realista con cámara de cine (ficha `docs/tasks/GVAG-36.md`), pedida por la persona al ver el grabado. **GVAG-5, parada**: hechas las partes 1 y 2 de 4; el cierre no se empieza hasta que elija aspecto. Presupuesto de compactaciones: 1 |
| **Último punto estable** | Parte 2 de GVAG-5 en `gvag-5-faro`; GVAG-3 fusionada en `v/0.1.0` (PR 5) |
| **Siguiente paso** | GVAG-36: recoger el Previo v3, encargado a un subagente en `spike/gvag-36-cine` (worktree `cine`; `e039b6c` y `cea9a4f` ya subidos o en local, y seguirá haciendo commits), según «Cambios de la persona para la v3» en la ficha. Deja `gvag-36/previo-v3/` en la carpeta de salidas: `previo-v3.mp4`, `hoja-v3.png` y `pase/`. Si se cortó, `--serie` retoma el pase sin repetir fotogramas (README del prototipo). Al recogerlo: commit subido y CI; los 8 puntos de la ficha; el tramo del destello a la primera letra, fotograma a fotograma. Después, revisión de director con un subagente Fable (autorizado por la persona el 2026-12-26 para lo que se juzga a ojo; fila en `selector.cases`): lo que falle claro se corrige, lo de gusto se le lleva con el vídeo. Sin Render entero hasta su sí al movimiento. Si vuelve el grabado: parte 3 de GVAG-5 (hallazgos F, G y H) y revisión de bloque desde `5b652ba` (la ola no está revisada) |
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
