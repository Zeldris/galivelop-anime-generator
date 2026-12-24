<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gw/init` → PR → `v/0.0.0` (por crear desde `main`) → PR → `main` |
| **Fase / tarea** | 0.0.0, **GVAG-2**, cierre. La persona dijo **sí** (2026-12-24) a llevar `gw/init` a `main` cuando haya decidido la retro y el CI esté en verde, por el camino de ramas de `AGENTS.md`. Roadmap aprobado (D-6 a D-17). Enviadas P-59774g (voice-generator) y A-ptd5yz (video-generator); P-m0jhh7 aceptada. Presupuesto de compactaciones: 2 |
| **Último punto estable** | El commit de la regla de ramas y la retro en borrador |
| **Siguiente paso** | 1) Fase 1: leer el informe del revisor en `$(git rev-parse --git-dir)/review.md` (revisión sobre `481e4fa`; si no está, repetirla con `review-scope.py`) y arreglar lo grave y medio (`Findings: <n>`). 2) Fase 2: presentar a la persona `docs/records/retro-2026-12-24-base.md` (P1 a P4), apuntar su decisión en `Estado` y aplicarla. 3) `reviewed.sh`, push, crear `v/0.0.0` desde `main`, PR de `gw/init` a ella y PR de ella a `main`, cada uno con el CI en verde. 4) **GVAG-1** en `v/0.1.0` (aviso A-fzf39x): lo hecho está en `~/.local/share/galivelop/prueba-3d/`, Blender 5.2.6 en `~/.local/share/galivelop/blender/` con la suma sin confirmar, y las salidas a la SD (D-15). 5) GVAG-4, las dos fijas del faro |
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
