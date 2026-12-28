<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gvag-13-formatos`, que sale de `gvag-9-encargo`. Antes, `gvag-12-marcador`, que sale de `gvag-9-encargo`. Antes, `gvag-11-biblioteca`, que sale de `gvag-10-medidas`. Antes, `gvag-10-medidas`, que sale de `gvag-9-encargo`. Antes, `gvag-9-encargo`, que sale de `gvag-5-faro` → PR → `v/0.2.0` (nace de `main` cuando la 0.1.0 esté dentro). `gvag-5-faro` → PR → `v/0.1.0` |
| **Fase / tarea** | **GVAG-13 en marcha** (vertical, cuadrado y cierre de 8 s): especificada en `docs/tasks/GVAG-13.md` (Q-46 a Q-50 contestadas). Presupuesto de compactaciones: 1. **GVAG-12 hecha:** `gvag marcador`; notas de la persona sobre 10: `entrada` 8, `cierre` 7. **GVAG-11 hecha y revisada:** `gvag biblioteca`, con las fichas en `biblioteca/`. **GVAG-9 cerrada:** `gvag encargo` y `gvag entrega`; las dos Entregas del faro (150 y 180 fotogramas) cumplen el Encargo de P-m0jhh7 con sus archivos. GVAG-36, Render parado en 395 de 539. **GVAG-10:** `gvag medidas` hecha y calibrada (docs/ddd.md §8); **cerrada**: las dos Escenas del faro pasan; lo que queda fuera, en docs/records/pending.md PR #7 (GVAG-10) y #6 (GVAG-11) fusionados en `gvag-9-encargo` (2026-12-28, confirmado por la persona). |
| **Último punto estable** | **GVAG-8 cerrada:** `gvag hoja` y `gvag zona`, revisadas (`6151635...03496b5`, seis hallazgos arreglados en `60ec265`) y probadas con los dos Renders aprobados: zonas del texto con máximo 22 de 40, síes válidos. Antes, GVAG-7: capas entregadas en P-m0jhh7 (`043d149`) |
| **Siguiente paso** | GVAG-13: la persona eligió **B** (2026-12-28). Hechas las partes 1 a 4 en el código (ola por formato, cierres de 8 s, zonas apuntadas); 16:9 comprobado igual píxel a píxel (Previo de `entrada` y fotogramas en estable de `entrada` y `cierre`); Previos de los 9 Planos hechos y zonas de los 7 nuevos medidas (máximo 22 de 40); la persona dio el sí a los Previos y fotogramas de los 7 (2026-12-28, `aprobado.json`); revisión de bloque hecha (1 medio aceptado, 2 leves en pending.md); después, el PR. **GVAG-36 parada en 395 de 539** (seguir solo cuando la persona lo pida): `gvag-36/final-v1/` en la carpeta de salida; si se cortó, relanzar `noche.sh`; mirar los fotogramas 364-538 antes de entregar el vídeo. Después, GVAG-9 a `v/0.2.0` cuando la 0.1.0 entre en `main`; no borrar `agent/GVAG-7-capas` hasta que cierre P-m0jhh7 |
| **Check** | `bash .claude/gw/scripts/check.sh`: verde |

## Para la próxima publicación

Nada todavía: la 0.1.0 está en marcha.

## Hecho (5 últimas)

1. 2026-12-28 — GVAG-11: Biblioteca con licencia y origen (`biblioteca/`, `gvag biblioteca`), con las cinco fichas del faro.
2. 2026-12-27 — GVAG-9: Encargo y Entrega con esquema y comprobador (`gvag encargo`, `gvag entrega`); las dos Entregas del faro pasan contra P-m0jhh7.
3. 2026-12-27 — GVAG-8: órdenes `gvag hoja` y `gvag zona`, con los límites de luz del faro; medidos los dos Renders aprobados. No se copia código ajeno.
4. 2026-12-27 — GVAG-7: orden `gvag capas`, capas de los dos Planos con Ficha y sumas, P-m0jhh7 entregada y revisión de bloque cerrada.
5. 2026-12-27 — GVAG-6: Render final de los dos Planos en `estable` (150 y 180 fotogramas a 1080p, sin huecos, repetidos ni parpadeo). Falta el Visionado con textos y sonido, que pone vídeo tras la Entrega.

## Pendiente

Lo pendiente está en [`docs/records/pending.md`](records/pending.md); se añade y se quita allí.

## Comprobar el estado

- Últimos commits: `git fetch origin <rama> && git log --oneline -5 origin/<rama>`.
- El check: `bash .claude/gw/scripts/check.sh`.
- Flujo bien montado: `python3 .claude/gw/scripts/doctor.py`.
- Estado de la bitácora tal como lo recibe una sesión nueva: `python3 .claude/gw/scripts/recover.py --state`.
