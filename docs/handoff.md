<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | Cierre de la 0.0.0: `gw/init` → PR → `v/0.0.0` → PR → `main`. Con eso en `main`, la siguiente es `v/0.1.0`, que nace de `main`, y una rama de trabajo desde ella |
| **Fase / tarea** | **GVAG-2** hecha: roadmap, DDD y retro aprobados por la persona, que también dijo **sí** (2026-12-24) a fusionar los dos PR con el CI en verde. Enviadas P-59774g (voice-generator) y A-ptd5yz (video-generator); P-m0jhh7 aceptada. Presupuesto de compactaciones: 2 |
| **Último punto estable** | El commit que aprueba el DDD, con las tres fases hechas |
| **Siguiente paso** | 1) Si `origin/main` aún no tiene este commit, acabar los dos PR de la fila «Rama» (`gh pr list --state all`). 2) **GVAG-1** en `v/0.1.0` (aviso A-fzf39x): lo hecho está en `~/.local/share/galivelop/prueba-3d/`, Blender 5.2.6 en `~/.local/share/galivelop/blender/` con la suma sin confirmar, y las salidas a la SD (D-15). 3) GVAG-4, las dos fijas del faro para P-m0jhh7 |
| **Check** | `bash .claude/gw/scripts/check.sh`: verde |

## Para la próxima publicación

Nada más: la 0.0.0 va en los dos PR de arriba.

## Hecho (5 últimas)

1. 2026-12-24 — GVAG-2: roadmap de la 0.0.0 a la 1.0.0 y DDD aprobados; retro de la 0.0.0 aplicada.
2. 2026-12-24 — DDD borrador 1, investigación de 3D en la Deck, licencias y flujo Galivelop-workflow v0.11.0.

## Pendiente

Lo pendiente está en [`docs/records/pending.md`](records/pending.md); se añade y se quita allí.

## Comprobar el estado

- Últimos commits: `git fetch origin <rama> && git log --oneline -5 origin/<rama>`.
- El check: `bash .claude/gw/scripts/check.sh`.
- Flujo bien montado: `python3 .claude/gw/scripts/doctor.py`.
- Estado de la bitácora tal como lo recibe una sesión nueva: `python3 .claude/gw/scripts/recover.py --state`.
