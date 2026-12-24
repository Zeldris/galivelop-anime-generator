<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gvag-1-prueba-motor` → PR → `v/0.1.0` (nace de `main`, que ya tiene la 0.0.0). La siguiente tarea, en rama nueva desde `v/0.1.0` |
| **Fase / tarea** | **GVAG-1** hecha: EEVEE es el Motor principal; cifras en `docs/tasks/GVAG-1.md`. Presupuesto de compactaciones: 2 |
| **Último punto estable** | El commit que cierra GVAG-1 |
| **Siguiente paso** | 1) Si el PR de GVAG-1 a `v/0.1.0` sigue abierto, fusionarlo con el CI en verde. 2) **GVAG-4**: dos fijas de la `entrada` de P-m0jhh7 en el fotograma 60 (de noche, faro a la izquierda, zona del texto lisa), una en grabado y otra realista, para que la persona elija; se parte de `prototypes/gvag-1-motor/faro.py` en `spike/gvag-1-motor` y del faro que describe la Petición (`gvsd show P-m0jhh7`). 3) GVAG-3, las órdenes propias |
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
