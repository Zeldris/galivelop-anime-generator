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
| **Siguiente paso** | **GVAG-36** (intro realista): **parada por la persona el 2026-12-27 hasta la noche**; se sigue cuando lo diga, y autoriza el Render entero sin ver las fijas (las juzga la sesión, sin rebajar calidad). Código y órdenes en el README de `spike/gvag-36-cine` (`f9a0344`). Falta: probar `tanda.sh`, fijas a 1080p y la ola; luego 0-363 y la ola, de 12 a 20 h. Sin órdenes que pidan permiso; bloqueo de suspensión nuevo. **Faro, primero: GVAG-7** (ficha `docs/tasks/GVAG-7.md`; diseño cerrado con una sonda). El código de `gvag capas` lo escribe un subagente (`sonnet medium`) en la rama local `agent/GVAG-7-capas`, en un worktree de `.claude/worktrees/`, sin subir: si ya acabó, revisar su diff con `gw-reviewer` y juntarla con `merge-branch.sh`; si se cortó, seguir desde su último commit. Luego: sacar las capas de los dos Planos (unos 40 min de GPU), mirar a 1080p los bordes y la máscara, que la sonda no llegó a comprobar, y entregar. **Sin respuesta de la persona:** si se avisa ya a vídeo, en el hilo de P-m0jhh7, de que `entrada` pasa de 3,2 a 5 s y de que el haz ya barre toda la zona del texto; hasta que diga que sí, no se escribe, Entrega de P-m0jhh7, avisando de los 5 s (rehacer sonido) y de que la estela va en `fondo`. Render final hecho en `planos/faro/` de la salida: `entrada/estable-3d929f754026` y `cierre/estable-befe64ecd4cd` |
| **Check** | `bash .claude/gw/scripts/check.sh`: verde |

## Para la próxima publicación

Nada todavía: la 0.1.0 está en marcha.

## Hecho (5 últimas)

1. 2026-12-27 — GVAG-6: Render final de los dos Planos en `estable` (150 y 180 fotogramas a 1080p, sin huecos, repetidos ni parpadeo). Falta el Visionado con textos y sonido, que pone vídeo tras la Entrega.
2. 2026-12-27 — GVAG-38: la Torre de Hércules, rehecha con las proporciones de las fotos, y el haz solo por el cristal; fusionada en `gvag-5-faro`. Faltan los Previos.
3. 2026-12-26 — GVAG-37: el muelle de `faro/cierre`, rehecho y fusionado en `gvag-5-faro`; falta el sí de la persona al Previo.
4. 2026-12-25 — GVAG-3: órdenes propias (`bin/gvag`), probadas con Blender: un Render cortado se reanuda con los mismos píxeles.
5. 2026-12-25 — GVAG-4: dos fijas de la entrada; la persona elige grabado. Método enviado a `galivelop-image-generator` (P-z3bfyc).

## Pendiente

Lo pendiente está en [`docs/records/pending.md`](records/pending.md); se añade y se quita allí.

## Comprobar el estado

- Últimos commits: `git fetch origin <rama> && git log --oneline -5 origin/<rama>`.
- El check: `bash .claude/gw/scripts/check.sh`.
- Flujo bien montado: `python3 .claude/gw/scripts/doctor.py`.
- Estado de la bitácora tal como lo recibe una sesión nueva: `python3 .claude/gw/scripts/recover.py --state`.
