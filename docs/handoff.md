<!-- galivelop-workflow v0.11.0 -->
# Bitácora (traspaso)

> Léela entera al empezar cualquier sesión. Lo que no está subido no existe: commit + push en cada punto estable,
> con esta bitácora actualizada en el mismo commit. El flujo nunca la sobrescribe una vez creada.

## Estado actual

| Campo | Valor |
|---|---|
| **Rama** | `gw/init` (sale de `main`; pull request a `main`) |
| **Fase / tarea** | 0.0.0, **GVAG-2**: roadmap de la 0.0.0 a la 1.0.0. Q-1 a Q-13 contestadas; orden y cierre de la 1.0.0 aprobados (`docs/roadmap.md`, D-6 a D-16 en `docs/ddd.md`). P-m0jhh7 aceptada (piloto). Enviadas la Petición P-59774g (tiempos de cada sonido, a voice-generator) y el Aviso A-ptd5yz (orden de versiones, a video-generator). Visto A-9pjrgb: lo generado, a la SD. Presupuesto de compactaciones: 1 |
| **Último punto estable** | El commit del roadmap aprobado |
| **Siguiente paso** | 1) Pedir el sí de la persona para llevar `gw/init` a `main` y, con él, las tres fases (código, entorno y retro presentada, cierre). 2) **GVAG-1**, la prueba del Motor (aviso A-fzf39x): lo hecho está en `~/.local/share/galivelop/prueba-3d/` y Blender 5.2.6 en `~/.local/share/galivelop/blender/`, con la suma del paquete sin confirmar; las salidas, a la SD. 3) GVAG-4, las dos fijas del faro para P-m0jhh7 |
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
