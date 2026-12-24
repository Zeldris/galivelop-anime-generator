<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gw/init` (sale de `main`; pull request a `main`) |
| **Fase / tarea** | 0.0.0: el DDD y el flujo, montados desde `galivelop-video-generator`. Aún no hay código propio |
| **Último punto estable** | El commit que instala el flujo |
| **Siguiente paso** | 1) Revisar `docs/ddd.md` con la persona, empezando por las cinco preguntas de su sección 12 (Opus, esfuerzo alto; skills `grilling` y `domain-modeling`). 2) Con su confirmación, llevar esta rama a `main`. 3) **GVAG-1**, la prueba que elige el Motor: el mismo faro en Blender con EEVEE y en Three.js (sección 6). La persona ya autorizó descargar Blender en una carpeta fuera del repo; quizá la adelante `galivelop-video-generator` (GVV-30): mirar antes si el resultado ya está en `docs/research/` |
| **Check** | `python3 .claude/gw/scripts/config.py validate`: verde |

## Para la próxima publicación

El flujo (rama `gw/init`). Espera la confirmación de la persona.

## Hecho (5 últimas)

1. 2026-12-24 — DDD borrador 1, investigación de 3D en la Deck, licencias y flujo Galivelop-workflow v0.11.0.

## Pendiente

Lo pendiente está en el archivo de `pendingFile` (`.claude/gw.json`; por defecto `docs/records/pending.md`): decisiones de la persona que bloquean algo, problemas conocidos, ideas sin planificar. Se añade y se quita allí; `handoff.py move-pending` rehace esta línea y `handoff.py add-pending "texto"` añade sin leer el archivo.

## Comprobar el estado

- Últimos commits: `git fetch origin <rama> && git log --oneline -5 origin/<rama>`.
- El check: `python3 .claude/gw/scripts/config.py validate`.
- Flujo bien montado: `python3 .claude/gw/scripts/doctor.py`.
- Estado de la bitácora tal como lo recibe una sesión nueva: `python3 .claude/gw/scripts/recover.py --state`.
