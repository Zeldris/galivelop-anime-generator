# GVAG-2: roadmap de la 0.0.0 a la 1.0.0

**Petición de la persona (2026-12-24):** «quiero hacer un roadmap de la version 0.0.0 a 1.0.0 de todo lo que haremos en este repo, ya tienes algun
contexto pero tenemos que ampliarlo y complementar el resto de repos que dependeran de este de galivelop».

**Hecho cuando** la persona aprueba `docs/roadmap.md`, con un «Hecho cuando» y sus tareas `GVAG-N` por versión, y el DDD dice lo mismo.

**Cómo:** rondas de preguntas con la skill `grilling`, guardadas en `docs/questions.md`. Ronda 1: qué es el repo, para quién y con qué aspecto. Ronda 2:
orden de versiones, herramientas y contrato, según lo contestado.

## Lo que hay en los demás repos (leído el 2026-12-24)

| Repo | Qué nos da | Qué nos pide o condiciona |
|---|---|---|
| `galivelop-video-generator` | Formato: 30 fps fijos en su motor; 1920×1080, 1080×1920, 1080×1080 y 2560×1440 | **Petición P-m0jhh7** (GVV-29): entrada de 96 fotogramas y cierre de 180, sin fecha. Su orden de versiones propuesto (Q-47, sin contestar) pone el 3D de marca en su 0.4.0 y el primer personaje en su 0.6.0. El tráiler de Tarkor solo está propuesto |
| `galivelop-image-generator` | PNG, texturas sin costura (`tileable`), hojas de marca | Su hoja de Galivelop prohíbe degradados, sombras y 3D. No hace hojas de personaje ni vistas de giro; las referencias están sin versión |
| `galivelop-voice-generator` | Audio | No entrega tiempos por fonema ni visema: la boca con la voz necesita una Petición |
| `galivelop-music-generator` | Marcas en segundos, con desvío máximo de 0,008 s, y tramos con compás y bpm | No entrega una lista de golpes sueltos |
| `galivelop-social-manage` | Publica los vídeos | No pide nada directamente |
| `galivelop-runtime` | `gvrun hold gpu`: un turno a la vez, con límite solo para la espera | No pausa un trabajo en marcha: el Render va por tandas cortas que se reanudan |
| `galivelop-shared-dealer` | `gvsd deliver` | Solo entrega lo que está en un commit: los fotogramas van en carpeta local con sha256, y en el commit la Ficha y la Escena |
| Los demás (web, portal, Tarkor, terminal, ADE, marketplace…) | — | Ninguno tiene escrito que necesite 3D ni personajes. Tarkor solo pide imágenes fijas |

## Lo que se sabe del Motor

Del aviso A-fzf39x y del disco: Blender 5.2.6 con EEVEE y Vulkan pinta sin ventana en la Deck; el faro plano a 1920×1080 tarda unos 1,4 s por fotograma (tanda de
16 de 60, con la máquina cargada). Sin medir: realista, grabado, memoria, repetición exacta, Cycles y Three.js. Quedan 25 GB libres en el disco.
