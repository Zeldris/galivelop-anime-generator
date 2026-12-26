<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gvag-5-faro` → PR → `v/0.1.0` |
| **Fase / tarea** | **GVAG-36**, intro de estudio realista con cámara de cine (ficha `docs/tasks/GVAG-36.md`), pedida por la persona al ver el grabado. **GVAG-5, en curso** mientras tanto: hechas las partes 1, 2 y 3 de 4 y el Previo de la 4; queda medir a 1080p. Presupuesto de compactaciones: 1 |
| **Último punto estable** | El muelle, la consola y las gaviotas de `faro/cierre` fusionados en `gvag-5-faro`, revisados; GVAG-3 fusionada en `v/0.1.0` (PR 5) |
| **Siguiente paso** | **GVAG-5**, sin esperar a la persona: el Previo de los dos Planos está hecho (`bin/gvag estado` da la ruta) y falta lo de «Falta» al final de su ficha, con `bin/gvag fotograma --nivel estable` y `alto`; luego, Visionado de la persona (GVAG-6): preguntarle por la roca casi negra de día. **GVAG-36**, parada hasta que la persona avise (memoria): en `spike/gvag-36-cine` (`574ee68`), con 3 de 6 fijas, relanzar Blender (2,9 GB de RAM) y hacer 18,7, 19,3 y 20,3 y la prueba de desenfoque; revisión de director con Fable y a la persona, que apruebe el fotograma con el coste del Render (unas 40 h a 128 muestras, estimado). Sin Render entero hasta ese sí |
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
