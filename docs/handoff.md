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
| **Siguiente paso** | **GVAG-36** (intro realista): **parada por la persona el 2026-12-27 hasta la noche**; se sigue cuando lo diga, y autoriza el Render entero sin ver las fijas (las juzga la sesión, sin rebajar calidad). Código y órdenes en el README de `spike/gvag-36-cine` (`f9a0344`). Falta: probar corte y reanudación de `tanda.sh`, tres fotogramas seguidos, 2,5 y 9,5 s a 1080p, y la ola (cresta, letras, junta, gotas). Luego 0-363 y después la ola: de 12 a 20 h, no cabe en una noche. Sin órdenes que pidan permiso; bloqueo de suspensión nuevo. **Previos de faro, vistos (Q-38, Q-39):** `cierre`, perfecto menos el agua del corte; `entrada`, rápida, con mal haz y mal corte. **GVAG-42** (haz y 5 s), hecha en `agent/GVAG-42-haz-ritmo` (`413be4b`) y vista por la sesión: falta su revisión de código, arreglos y fusión. **GVAG-41** (ola), en marcha en `agent/GVAG-41-ola-corte`: al acabar, juzgarla con dureza, revisarla y fusionarla (las dos tocan `tinta.py`; repetir `cierre` 40, 90, 104 y 117 idénticos). Luego, Previos nuevos de los dos juntos para su sí, con aviso de que 5 s obliga a rehacer el sonido; sin él, ningún Render (GVAG-6) |
| **Check** | `bash .claude/gw/scripts/check.sh`: verde |

## Para la próxima publicación

Nada todavía: la 0.1.0 está en marcha.

## Hecho (5 últimas)

1. 2026-12-27 — GVAG-38: la Torre de Hércules, rehecha con las proporciones de las fotos, y el haz solo por el cristal; fusionada en `gvag-5-faro`. Faltan los Previos.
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
