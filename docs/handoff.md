<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `claude/gvag-47-tarkor`, que sale de `v/0.2.0` → PR → `v/0.2.0` |
| **Fase / tarea** | **0.2.0 abierta** (`v/0.2.0`, desde `main`). GVAG-9 a 14, hechas y traídas de `gvag-9-encargo`. Siguen GVAG-36, 44, 45 y 46; GVAG-43 (0.3.0), sin empezar. Presupuesto de compactaciones: 1 |
| **Último punto estable** | `gvag-9-encargo` (GVAG-9 a 14) fusionada con `main` en `claude/gvag-9-a-020`, check en verde (2026-12-29) |
| **Siguiente paso** | **2026-12-30 noche:** ver «Estado a 2026-12-30» en `docs/tasks/GVAG-47.md` (tormenta, Zense por decidir, entrega de P-mhkyd0). Antes:  GVAG-47 (Tarkor, `P-ty62py`): empezar por la tormenta de la hondonada (Previo); el niño espera las poses de `P-hrfeqw`. PR #16 (GVAG-45) fusionado en `v/0.2.0` (confirmado por la persona, 2026-12-30). Falta la cortinilla de vertical y cuadrada (`P-38g8ff`). P-nza5wd (sonido de la intro) entregada y cerrada. Después: GVAG-36 (parada en 395 de 539, solo si la persona lo pide; `noche.sh`; mirar 364-538); GVAG-46 cuando lleguen los dibujos (2027-01-10). `spike/gvag-animar-fija` no se fusiona. Antes del Render entero de GVAG-13, excepción en `medidas.json`. `agent/GVAG-7-capas` se puede borrar cuando la persona lo diga |
| **Check** | `bash .claude/gw/scripts/check.sh`: verde |

## Para la próxima publicación

Nada todavía: la 0.1.0 está en `main` y la 0.2.0 en marcha.

## Hecho (5 últimas)

1. 2026-12-29 — 0.1.0 «El faro» en `main` (PR #13).
2. 2026-12-28 — GVAG-14: muestra CC0 en la Biblioteca y `biblioteca bajar`.
3. 2026-12-28 — GVAG-13: el faro en vertical y cuadrado y el cierre de 8 s, hasta fotograma y Previo.
4. 2026-12-28 — GVAG-12: Marcador de cada Plano (`gvag marcador`); GVAG-10: Medidas completas.
5. 2026-12-28 — GVAG-11: Biblioteca con licencia y origen (`biblioteca/`, `gvag biblioteca`).

## Pendiente

Lo pendiente está en [`docs/records/pending.md`](records/pending.md); se añade y se quita allí.

## Comprobar el estado

- Últimos commits: `git fetch origin <rama> && git log --oneline -5 origin/<rama>`.
- El check: `bash .claude/gw/scripts/check.sh`.
- Flujo bien montado: `python3 .claude/gw/scripts/doctor.py`.
- Estado de la bitácora tal como lo recibe una sesión nueva: `python3 .claude/gw/scripts/recover.py --state`.
