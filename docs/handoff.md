<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gvag-5-faro` → PR → `v/0.1.0` |
| **Fase / tarea** | **GVAG-36**, intro de estudio realista con cámara de cine (ficha `docs/tasks/GVAG-36.md`), pedida por la persona al ver el grabado. **GVAG-5, parada**: hechas las partes 1 y 2 de 4; el cierre no se empieza hasta que elija aspecto. Presupuesto de compactaciones: 1 |
| **Último punto estable** | Parte 2 de GVAG-5 en `gvag-5-faro`; GVAG-3 fusionada en `v/0.1.0` (PR 5) |
| **Siguiente paso** | GVAG-36, en marcha con un subagente desde el 2026-12-25 (si no está `gvag-36/imagen-final-v2.png` en la carpeta de salidas, se retoma desde el último commit de su rama; si está, se revisa y se enseña a la persona): segunda versión de la imagen final en `spike/gvag-36-cine` (worktree `cine`, junto a `spike`), con la historia de la ficha (cámara desde un barco, el faro busca, las letras emergen y una ola lo hunde todo), las letras de mármol blanco y el logotipo grabado en una roca redonda que hace de punto de la I (lo pide la persona) y las 5 correcciones de la ficha; luego el vídeo. Si vuelve el grabado: parte 3 de GVAG-5 (hallazgos F, G y H) y revisión de bloque desde `5b652ba` (la ola no está revisada) |
| **Check** | `bash .claude/gw/scripts/check.sh`: verde |

## Para la próxima publicación

Nada todavía: la 0.1.0 está en marcha.

## Hecho (5 últimas)

1. 2026-12-25 — GVAG-3: órdenes propias (`bin/gvag`), probadas con Blender: un Render cortado se reanuda con los mismos píxeles.
2. 2026-12-25 — GVAG-4: dos fijas de la entrada; la persona elige grabado. Método enviado a `galivelop-image-generator` (P-z3bfyc).
3. 2026-12-24 — GVAG-1: prueba del Motor; EEVEE principal, Three.js para lo sencillo, Cycles solo fijas.
4. 2026-12-24 — GVAG-2: roadmap de la 0.0.0 a la 1.0.0 y DDD aprobados; retro de la 0.0.0 aplicada.
5. 2026-12-24 — DDD borrador 1, investigación de 3D en la Deck, licencias y flujo Galivelop-workflow v0.11.0.

## Pendiente

Lo pendiente está en [`docs/records/pending.md`](records/pending.md); se añade y se quita allí.

## Comprobar el estado

- Últimos commits: `git fetch origin <rama> && git log --oneline -5 origin/<rama>`.
- El check: `bash .claude/gw/scripts/check.sh`.
- Flujo bien montado: `python3 .claude/gw/scripts/doctor.py`.
- Estado de la bitácora tal como lo recibe una sesión nueva: `python3 .claude/gw/scripts/recover.py --state`.
