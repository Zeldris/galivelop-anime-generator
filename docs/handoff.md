<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gvag-5-faro` → PR → `v/0.1.0` |
| **Fase / tarea** | **GVAG-36**, intro de estudio realista con cámara de cine (ficha `docs/tasks/GVAG-36.md`), pedida por la persona al ver el grabado. **GVAG-5**, hecha y medida; tras el Visionado (GVAG-6), la persona pide GVAG-37 y GVAG-38. Presupuesto de compactaciones: 1 |
| **Último punto estable** | **GVAG-7 cerrada:** capas de `entrada` y `cierre` en verde, con Ficha y sumas en `entregas/faro/`, y P-m0jhh7 entregada el 2026-12-27 (`043d149`); revisión de bloque `b3917b0...f563b05` con sus cuatro hallazgos arreglados (`ed50db7`, check en verde). `gvag capas` ya mezcla aparte y solo toca lo entregado en verde |
| **Siguiente paso** | La rama `agent/GVAG-7-capas` del remoto no se borra hasta que vídeo cierre P-m0jhh7; el Visionado con textos y sonido (GVAG-6) también espera a vídeo. **En curso, GVAG-8** (ficha `docs/tasks/GVAG-8.md`): `gvag hoja` y `gvag zona`, revisadas y fusionadas (`013937a`), con los límites del faro en `escenas/faro/zonas.json`. Falta leer la medida de los dos Renders (`bin/gvag zona faro/entrada --nivel estable`, y `cierre`), mirar las hojas (`bin/gvag hoja … --zona`) y cerrar la ficha. **GVAG-36: parada por la persona hasta que lo diga**; entonces autoriza el Render entero sin ver las fijas (las juzga la sesión, sin rebajar calidad). Falta: probar `tanda.sh`, fijas a 1080p y la ola; luego 0-363 y la ola, de 12 a 20 h, sin órdenes que pidan permiso y con bloqueo de suspensión (README de `spike/gvag-36-cine`, `f9a0344`) |
| **Check** | `bash .claude/gw/scripts/check.sh`: verde |

## Para la próxima publicación

Nada todavía: la 0.1.0 está en marcha.

## Hecho (5 últimas)

1. 2026-12-27 — GVAG-7: orden `gvag capas`, capas de los dos Planos con Ficha y sumas, P-m0jhh7 entregada y revisión de bloque cerrada.
2. 2026-12-27 — GVAG-6: Render final de los dos Planos en `estable` (150 y 180 fotogramas a 1080p, sin huecos, repetidos ni parpadeo). Falta el Visionado con textos y sonido, que pone vídeo tras la Entrega.
3. 2026-12-27 — GVAG-38: la Torre de Hércules, rehecha con las proporciones de las fotos, y el haz solo por el cristal; fusionada en `gvag-5-faro`. Faltan los Previos.
4. 2026-12-26 — GVAG-37: el muelle de `faro/cierre`, rehecho y fusionado en `gvag-5-faro`; falta el sí de la persona al Previo.
5. 2026-12-25 — GVAG-3: órdenes propias (`bin/gvag`), probadas con Blender: un Render cortado se reanuda con los mismos píxeles.

## Pendiente

Lo pendiente está en [`docs/records/pending.md`](records/pending.md); se añade y se quita allí.

## Comprobar el estado

- Últimos commits: `git fetch origin <rama> && git log --oneline -5 origin/<rama>`.
- El check: `bash .claude/gw/scripts/check.sh`.
- Flujo bien montado: `python3 .claude/gw/scripts/doctor.py`.
- Estado de la bitácora tal como lo recibe una sesión nueva: `python3 .claude/gw/scripts/recover.py --state`.
