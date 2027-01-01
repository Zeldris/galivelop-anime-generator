<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `claude/gvag-48-dado`, en la carpeta principal del repo, que sale de `claude/gvag-47-tormenta` (y esta, de `v/0.2.0`) → PR → `v/0.2.0`. Las pruebas de la tormenta están en `spike/gvag-47-tormenta`, que no se fusiona |
| **Fase / tarea** | **0.2.0 abierta** (`v/0.2.0`, desde `main`). GVAG-9 a 14 y 44, hechas. GVAG-45: PR #17 fusionado en `v/0.2.0` (2026-12-31, confirmado por la persona, CI verde); queda un test leve en `docs/records/pending.md`. En curso GVAG-48 (dado, objetivo 2027-01-07); GVAG-47 (Tarkor), a la espera de dibujos. Siguen 46 y 36; GVAG-43 (0.3.0), sin empezar. Presupuesto de compactaciones: 1 |
| **Último punto estable** | `v/0.2.0` en `356a3cb` (PR #17): P-mhkyd0 entregada con el commit `a14f7f5`; no borrar `claude/gvag-45-formatos` hasta que `video-generator` la cierre |
| **Siguiente paso** | **En espera:** GVAG-47: tormenta terminada y aprobada (`gvag-47/clip-tormenta`, 12 s), avisada en P-ty62py; el niño espera las poses de P-hrfeqw, sin fecha segura (`docs/tasks/GVAG-47.md`); clips el 2027-01-06. **Ahora:** GVAG-48: fotograma aprobado (Q-67) y las tres caídas animadas; sacar los tres Previos (`gvag previo dado/dado-4`, `-14`, `-3`), mirarlos y enseñarlos. Con el sí: Render, Entrega en P-8krm3a y envío a Tarkor por `gvsd`, pedido por la persona. Sin contestar: Q-65 (P-2m6sgx) y Q-66 (P-58kmp8). P-38g8ff (cortinilla), cerrada el 2026-12-31. GVAG-46, cuando lleguen los dibujos (2027-01-10). GVAG-36, parada en 395 de 539, solo si la persona lo pide (`noche.sh`; mirar 364-538). `spike/gvag-animar-fija` no se fusiona. Antes del Render entero de GVAG-13, excepción en `medidas.json`. `agent/GVAG-7-capas` se puede borrar cuando la persona lo diga |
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
