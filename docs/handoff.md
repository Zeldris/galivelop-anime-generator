<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gvag-4-aspecto` → PR → `v/0.1.0`. El prototipo, en `spike/gvag-4-aspecto` (no se fusiona) |
| **Fase / tarea** | **GVAG-4** a medias: el fotograma 60 de `entrada` en grabado y realista, con el faro modelado según la lámina 2D (`prototypes/gvag-4-aspecto/entrada.py`). Hecha una primera prueba de los dos; la segunda, corregida, espera turno de GPU. Presupuesto de compactaciones: 2 |
| **Último punto estable** | GVAG-1 fusionada en `v/0.1.0` (PR 3) |
| **Siguiente paso** | 1) `bash fijas.sh` en el prototipo, con `GVAG_OUT`: mirar mar, espuma, rocas y haz, y corregir. 2) Sacar las dos fijas con todas las muestras a la carpeta de salidas (`gvag-4/`) y enseñárselas a la persona: elige el aspecto y si el 3D cabe en la marca. 3) Apuntar su decisión en `docs/ddd.md` y contarla en el hilo de P-m0jhh7. Después, GVAG-3, las órdenes propias |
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
