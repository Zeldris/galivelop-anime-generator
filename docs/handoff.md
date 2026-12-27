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
| **Siguiente paso** | Que la persona vea los Previos de `faro/entrada` y `faro/cierre` con la Torre de Hércules (GVAG-38) y el muelle nuevo (GVAG-37); si no están enteros, `bin/gvag previo faro/<plano>`, que sigue donde se cortó. Con su sí a los dos, `bin/gvag aprobar`, uno detrás de otro; después, el sí a un fotograma de cada uno en `estable`, y solo entonces el Render (**GVAG-6**, unos 15 min). Con el sí al faro, avisar a `galivelop-video-generator` (hilo P-m0jhh7). **GVAG-36**, parada hasta que la persona avise: cómo se retoma, en `docs/records/pending.md` |
| **Check** | `bash .claude/gw/scripts/check.sh`: verde |

## Para la próxima publicación

Nada todavía: la 0.1.0 está en marcha.

## Hecho (5 últimas)

1. 2026-12-27 — GVAG-38: el faro es la Torre de Hércules en los dos Planos, revisada y fusionada en `gvag-5-faro`; el sí viejo al Previo de `entrada`, quitado.
2. 2026-12-26 — GVAG-37: el muelle de `faro/cierre`, rehecho y fusionado en `gvag-5-faro`; falta el sí de la persona al Previo.
3. 2026-12-25 — GVAG-3: órdenes propias (`bin/gvag`), probadas con Blender: un Render cortado se reanuda con los mismos píxeles.
4. 2026-12-25 — GVAG-4: dos fijas de la entrada; la persona elige grabado. Método enviado a `galivelop-image-generator` (P-z3bfyc).
5. 2026-12-24 — GVAG-1: prueba del Motor; EEVEE principal, Three.js para lo sencillo, Cycles solo fijas.

## Pendiente

Lo pendiente está en [`docs/records/pending.md`](records/pending.md); se añade y se quita allí.

## Comprobar el estado

- Últimos commits: `git fetch origin <rama> && git log --oneline -5 origin/<rama>`.
- El check: `bash .claude/gw/scripts/check.sh`.
- Flujo bien montado: `python3 .claude/gw/scripts/doctor.py`.
- Estado de la bitácora tal como lo recibe una sesión nueva: `python3 .claude/gw/scripts/recover.py --state`.
