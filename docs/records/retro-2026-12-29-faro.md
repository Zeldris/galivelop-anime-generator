# Retro de la 0.1.0 «El faro»

**Estado:** aprobada por la persona (2026-12-29) y aplicada (P1, P2, P3).

Alcance: el cierre de la 0.1.0. El registro de sesión que queda solo cubre el tramo final (9 llamadas, contexto medio de 74.629 tokens, sin compactaciones; arranque fijo del 37 %).
De toda la versión hay el ledger (`metrics.py quality`, 2026-12): `claude-opus-5-6` 276,53 USD y `claude-sonnet-5-6` 18,97 USD; la tarea más cara, GVAG-41 (35,52 USD, 8 commits `WIP:`).

## Propuestas para este repo

- **P1. El estado, en la rama de la versión.** La bitácora, el roadmap, las preguntas y los pendientes han divergido entre `v/0.1.0`, `gvag-9-encargo` y `spike/gvag-animar-fija`:
  la sesión arrancó con la bitácora de un spike y los números de pregunta se repiten entre ramas. Regla nueva en «Reglas del proyecto» de `AGENTS.md`: una rama `spike/` no
  lleva decisiones ni estado; se apuntan en la rama de trabajo de la versión. Riesgo: cambiar de rama para apuntar algo durante una prueba.
- **P2. `roadmapFiles`.** Poner `["docs/roadmap.md"]` en `.claude/gw.json`: hoy `roadmap.py list|done` falla y las filas se editan a mano (cuatro tareas entregadas seguían
  abiertas al cerrar). Riesgo: ninguno.
- **P3. Barrido de leves de la ola: GVAG-44, en la 0.2.0.** Script `ola.py` (con `borde.py`): la línea fina del canto celeste, el escalón de `borde.alto_pared`, el avance desigual de
  los borbotones y la masa de espuma cortada. Riesgo: cambia la imagen aprobada, así que pide Previo y sí de nuevo.

## For Galivelop-workflow

- `recover.py --state` muestra la bitácora de la rama actual sin avisar de que otra rama tiene una más nueva, y el aviso de revisión pendiente salta en ramas `spike/`, que no se fusionan.
- `pre-push` no deja crear `v/0.0.0` desde un `main` anterior al flujo: `private-check` no encuentra `.claude/gw.json` en ese commit.
- `agent-signatures.py` toma `--body-file ruta;` con el `;` dentro de la ruta y bloquea `gh pr create`.
