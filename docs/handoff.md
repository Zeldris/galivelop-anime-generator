<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gvag-4-aspecto` → PR → `v/0.1.0`. El prototipo, en `spike/gvag-4-aspecto` (no se fusiona) |
| **Fase / tarea** | **GVAG-4**: las dos fijas están hechas (`docs/tasks/GVAG-4.md`); falta que la persona elija. Presupuesto de compactaciones: 2 |
| **Último punto estable** | GVAG-1 fusionada en `v/0.1.0` (PR 3) |
| **Siguiente paso** | 1) La persona contesta Q-14 (aspecto) y Q-15 (si el 3D cabe en la marca). 2) Apuntarlo en `docs/ddd.md` y en el roadmap, contarlo en el hilo de P-m0jhh7 y abrir el PR a `v/0.1.0`. 3) GVAG-3, las órdenes propias |
| **Check** | `bash .claude/gw/scripts/check.sh`: verde |

## Para la próxima publicación

Nada todavía: la 0.1.0 está en marcha.

## Hecho (5 últimas)

1. 2026-12-24 — GVAG-1: prueba del Motor; EEVEE principal, Three.js para lo sencillo, Cycles solo fijas.
2. 2026-12-24 — GVAG-2: roadmap de la 0.0.0 a la 1.0.0 y DDD aprobados; retro de la 0.0.0 aplicada.
3. 2026-12-24 — DDD borrador 1, investigación de 3D en la Deck, licencias y flujo Galivelop-workflow v0.11.0.

## Pendiente

Lo pendiente está en [`docs/records/pending.md`](records/pending.md); se añade y se quita allí.

## Comprobar el estado

- Últimos commits: `git fetch origin <rama> && git log --oneline -5 origin/<rama>`.
- El check: `bash .claude/gw/scripts/check.sh`.
- Flujo bien montado: `python3 .claude/gw/scripts/doctor.py`.
- Estado de la bitácora tal como lo recibe una sesión nueva: `python3 .claude/gw/scripts/recover.py --state`.
