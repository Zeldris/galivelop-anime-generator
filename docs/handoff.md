<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gw/init` (sale de `main`; pull request a `main`) |
| **Fase / tarea** | 0.0.0, **GVAG-2**: el roadmap de la 0.0.0 a la 1.0.0 (`docs/tasks/roadmap-1.0.md`). Q-1 a Q-7 contestadas; P-m0jhh7 aceptada (piloto: hasta dónde se llega y cuánto tarda). Investigación de técnicas hecha (`docs/research/tecnicas-y-personajes.md`); en marcha la de skills y repos (`docs/research/skills-y-repos.md`). Presupuesto de compactaciones: 1 |
| **Último punto estable** | El commit de la ronda 1 de preguntas |
| **Siguiente paso** | 1) Revisar las dos investigaciones (si no están en el repo, volver a encargarlas). 2) Ronda 2: orden de versiones, herramientas y contrato. 3) Escribir `docs/roadmap.md` y poner al día `docs/ddd.md` (sección 6: Blender ya está probado; sección 7: entrega por carpeta local). 4) Con el sí de la persona, `gw/init` a `main`. 5) **GVAG-1**, la prueba del Motor: es de este repo (aviso A-fzf39x); lo hecho está en `~/.local/share/galivelop/prueba-3d/` y Blender 5.2.6 en `~/.local/share/galivelop/blender/`, con la suma del paquete sin confirmar |
| **Check** | `python3 .claude/gw/scripts/config.py validate`: verde |

## Para la próxima publicación

El flujo (rama `gw/init`). Espera la confirmación de la persona.

## Hecho (5 últimas)

1. 2026-12-24 — DDD borrador 1, investigación de 3D en la Deck, licencias y flujo Galivelop-workflow v0.11.0.

## Pendiente

Lo pendiente está en [`docs/records/pending.md`](records/pending.md); se añade y se quita allí.

## Comprobar el estado

- Últimos commits: `git fetch origin <rama> && git log --oneline -5 origin/<rama>`.
- El check: `python3 .claude/gw/scripts/config.py validate`.
- Flujo bien montado: `python3 .claude/gw/scripts/doctor.py`.
- Estado de la bitácora tal como lo recibe una sesión nueva: `python3 .claude/gw/scripts/recover.py --state`.
