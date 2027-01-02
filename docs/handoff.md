<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `claude/gvag-49-efectos`, en la carpeta principal del repo, que sale de `claude/gvag-48-dado` (esta, de `claude/gvag-47-tormenta`, y esta, de `v/0.2.0`) → PR → `v/0.2.0`. Las pruebas de la tormenta están en `spike/gvag-47-tormenta`, que no se fusiona |
| **Fase / tarea** | **0.2.0 abierta** (`v/0.2.0`, desde `main`). GVAG-9 a 14, 44 y 48, hechas. GVAG-45: PR #17 fusionado en `v/0.2.0` (2026-12-31, confirmado por la persona, CI verde); queda un test leve en `docs/records/pending.md`. En curso, GVAG-49 (efectos de Tarkor); GVAG-47 (Tarkor), con los dibujos del niño ya recibidos. Siguen 46 y 36; GVAG-43 (0.3.0), sin empezar. Presupuesto de compactaciones: 1 |
| **Último punto estable** | `v/0.2.0` en `356a3cb` (PR #17): P-mhkyd0 entregada con el commit `a14f7f5`; no borrar `claude/gvag-45-formatos` hasta que `video-generator` la cierre |
| **Siguiente paso** | **Ahora:** el niño (GVAG-47), efecto a efecto. El Previo entero, rechazado (Q-73 b). Base del niño de pie, aprobada (Q-75 a: `gvag-47/nino-suma/c-mas-nino`). Polvo y cámara, aprobados (Q-76); caída, aprobada (Q-77 a: `nino-caida/d-cae-entero`). En curso, alzar y grito en el mismo plano: escrito, **sin mirar**; orden y pasos, al final de `docs/tasks/GVAG-47.md`. Método: `docs/research/metodos-animar-ilustracion.md`; código en `spike/gvag-47-fuego`. Clips, tope 11-12 de enero (P-ty62py). **Después:** `nombre-viento` (objetivo 9 de enero), remates del dado (`spike/gvag-48-remates`), `eco-2-cuevas`, `eco-3-bandada`, `frase-arena`; GVAG-50 (P-58kmp8). **En espera:** GVAG-46 (2027-01-10). GVAG-36, parada, solo si la persona lo pide. `spike/gvag-animar-fija` no se fusiona. `agent/GVAG-7-capas` se borra cuando la persona lo diga |
| **Check** | `bash .claude/gw/scripts/check.sh`: verde |

## Para la próxima publicación

Nada todavía: la 0.1.0 está en `main` y la 0.2.0 en marcha.

## Hecho (5 últimas)

1. 2027-01-01 — GVAG-48: el dado de hueso en 3D, tres caídas (4, 3 y 14), entregado en P-8krm3a.
2. 2026-12-29 — 0.1.0 «El faro» en `main` (PR #13).
3. 2026-12-28 — GVAG-14: muestra CC0 en la Biblioteca y `biblioteca bajar`.
4. 2026-12-28 — GVAG-13: el faro en vertical y cuadrado y el cierre de 8 s, hasta fotograma y Previo.
5. 2026-12-28 — GVAG-12: Marcador de cada Plano (`gvag marcador`); GVAG-10: Medidas completas.

## Pendiente

Lo pendiente está en [`docs/records/pending.md`](records/pending.md); se añade y se quita allí.

## Comprobar el estado

- Últimos commits: `git fetch origin <rama> && git log --oneline -5 origin/<rama>`.
- El check: `bash .claude/gw/scripts/check.sh`.
- Flujo bien montado: `python3 .claude/gw/scripts/doctor.py`.
- Estado de la bitácora tal como lo recibe una sesión nueva: `python3 .claude/gw/scripts/recover.py --state`.
