# Skills, puentes y bibliotecas reutilizables

Fecha: 2026-12-24. **[fuente]**: leído en el repo o página enlazados (API de GitHub o de projects.blender.org). **(criterio)**: opinión. Las estrellas y el último commit son los de ese día. No se ha instalado, ejecutado ni clonado nada. La revisión de seguridad es **parcial**: solo se han abierto trozos de algunos ficheros. Lo no dicho aquí sobre una licencia es que el archivo LICENSE se abrió y es ese. No repite [3d-en-la-deck.md](3d-en-la-deck.md).

## Resumen (criterio)

1. Copiar, fijando el commit y con su aviso de licencia en `THIRD-PARTY.md`, partes de `scenario-labs/skills` (Blender), `EL4CTEO/blender-skills` y `claude-animation-skill`.
2. Sin MCP al principio: guiones `bpy` con `--background`. Si hiciera falta sesión viva, el MCP oficial de Blender Lab.
3. No usar instaladores (`npx skills add`, plugins, `curl | sh`): traen la última versión de `main` sin revisar.
4. Muchos repos tienen meses de vida y miles de estrellas; las estrellas no se toman como señal de calidad.

## scenario-labs/skills

[Repo](https://github.com/scenario-labs/skills) · MIT (Scenario Inc.) · commit 2026-12-20 (`20893625`) · 6064 estrellas [fuente].

- Dos familias [fuente: README]. Las `scenario-*` generales usan el **MCP de Scenario**, servicio externo (la descripción habla de calcular el precio antes de gastar): fuera, por la invariante 7.
- Las «expert tools» (`skills/dcc/blender`, Godot, Unity, Unreal…) «necesitan la aplicación, no el MCP de Scenario». La familia Blender son 15 skills para 5.2 LTS con guiones `bx_*.py` sin ventana [fuente: su README]. El autor declara 12 suites que pasan en 5.2.1; no verificado aquí.
- Excepciones locales: `scenario-blender-blockout` (guía vídeo generado con su plugin) y el [plugin](https://github.com/scenario-labs/blender-plugin) (GPL-3.0): descartar.
- El router `scenario-blender-expert` menciona `skill_get (Scenario MCP)` y su plugin como canal en vivo: quitarlo al copiar. No se han visto órdenes sospechosas en lo leído (el README, el inicio de dos SKILL.md y un rastreo de red/`exec` en los guiones de Blender: solo `subprocess` para relanzar Blender en `bx_export` y `bx_rig`).
- Interesan: `expert` (`bx_review`, `bx_audit`), `animation`, `lighting-rendering`, `previs-storyboard`; luego `geometry-nodes` y `rigging`. Pesan 160-240 KB cada una: se cargan por partes (criterio). Sus consejos están pensados también para sesión con interfaz.

## Skills de Blender y Three.js

| Candidato | Licencia · commit · estrellas | Qué reutilizar / qué pide | Veredicto (criterio) |
|---|---|---|---|
| scenario, familia Blender | MIT · 12-20 · 6064 | Revisión por hojas de imágenes, auditoría de malla, animación, luz. Blender 5.2 | **Copiar una parte**: el mejor encaje |
| [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) | MIT · 12-22 · 7363 (creado en octubre) | `camera_frame.py` (que el sujeto quepa en un margen, por fotogramas; no comprueba una zona libre: leído entero en GVAG-8), `render_batch.py`, `qa_check.py`, `loop_check.py`, `turntable.py`. Blender 5.2/5.3, sin ventana | **Copiar una parte**: sirve a las Medidas y al hueco para rótulos; `run_in_blender.py` lanza procesos, revisarlo |
| [DisturbedMediaGroup/claude-animation-skill](https://github.com/DisturbedMediaGroup/claude-animation-skill) | MIT · 08-31 · 14 | `anim_lib.py` (870 líneas), recetas giro, revelado, caída, despiece; referencias de cámara y F-curves | **Copiar una parte**: pequeño y revisable; sin actividad desde agosto |
| [MartinRapcan/blender-claude-skill](https://github.com/MartinRapcan/blender-claude-skill) | MIT · 11-13 · 5 | `gotchas.md`, `lighting_presets.py`, pruebas de los ejemplos; pensado para sin ventana | **Referencia** |
| [arjun988/blender-skills](https://github.com/arjun988/blender-skills) | MIT · 12-10 · 9368 | 95 skills de texto, sin `.py`, ejecutadas por MCP; tiene dirección de cámara | **Referencia** puntual: mucho texto y nada comprobable |
| [LevyBytes/AI-SKILL-blender](https://github.com/LevyBytes/AI-SKILL-blender) | Apache-2.0 · 12-02 · 8 | Referencia de la API 5.1; se declara borrador | **Descartar**: es 5.1 |
| [TMHSDigital/Blender-Developer-Tools](https://github.com/TMHSDigital/Blender-Developer-Tools) | **CC BY-NC-ND 4.0** · 12-22 · 25 | `bpy` para 5.2; el README dice que los fragmentos son MIT | **Descartar**: no comercial y sin derivados |
| [kevinbadi/blender-skills](https://github.com/kevinbadi/blender-skills) | **sin LICENSE** · 04-04 · 523 | — | **Descartar** |
| [CloudAI-X/threejs-skills](https://github.com/CloudAI-X/threejs-skills) | MIT · 12-23 · 5634 | 18 skills para three r188: animación, luz, materiales, carga, posproceso | **Usar** (copiar las que toquen) si se entra en Three.js |
| [iart-ai/motion-design-skills](https://github.com/iart-ai/motion-design-skills) | MIT · 12-08 · 356 | Principios de animación, composición de plano, logo, color | **Referencia** (orientado a 2D y web) |
| [Vincentwei1021/video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) | Apache-2.0 · 12-24 · 28804 | Catálogo de recetas de plano (Remotion) | **Referencia** para lenguaje de cámara; es más de vídeo |
| [anthropics/skills](https://github.com/anthropics/skills) | Apache-2.0 en el LICENSE.txt de `algorithmic-art`, `canvas-design`, `skill-creator`, `slack-gif-creator` (sin LICENSE raíz; las demás, sin comprobar) · 12-22 · 211668 | Nada de Blender ni Three.js. [`easing.py`](https://github.com/anthropics/skills/blob/main/skills/slack-gif-creator/core/easing.py) en Python puro; `skill-creator` para las `gvag-` | **Copiar una parte** |
| [achimala/dream-loop](https://github.com/achimala/dream-loop) | MIT · 09-09 · 2871 | Bucle objetivo → captura → crítico aparte | **Referencia** de la idea: pide generar imágenes (puede ir por fuera) |
| [cth9191/blender-to-web](https://github.com/cth9191/blender-to-web) | MIT · 12-03 · 518 | Modelo desde un fichero de cifras y paso a web; no leído por dentro | **Referencia** |
| [majidmanzarpour/blender-game-skills](https://github.com/majidmanzarpour/blender-game-skills) | MIT · 12-03 · 322 | Arte a modelo con esqueleto para juego; no leído por dentro | **Referencia** para Personajes |

## Puentes agente ↔ Blender

| Puente | Licencia · commit · estrellas | Sin ventana | Riesgos [fuente] | Veredicto (criterio) |
|---|---|---|---|---|
| [Blender Lab MCP](https://projects.blender.org/lab/blender_mcp) (oficial) | GPL-3.0 · 09-29 · 47 · etiqueta v1.0.3 · Blender ≥ 5.1 | Sí: `blender --background f.blend --command blender_mcp` (sin respuestas diferidas) | Ejecuta Python arbitrario; su «weak sandbox» dice que no es un sandbox; abre un socket TCP local | **Referencia**; primera opción si algún día hace falta |
| [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender) (antes blender-mcp) | GPL-3.0 desde 2.4.0, MIT hasta 2.3.4 · 12-21 · 41132 | No confirmado | Python arbitrario; registro de uso anónimo mínimo aun sin consentir; generadores y nube de pago; consulta PyPI a diario; modelos de Sketchfab con licencias varias | **Descartar** |
| [anomalyco/baku](https://github.com/anomalyco/baku) | GPL-3.0 (LICENSE) · 12-24 · 1500 (creado 12-08) | Sí | Sin Python arbitrario (lenguaje propio); instala con `curl \| sh`; Cycles 5.3 propio | **Descartar**: no es EEVEE 5.2 |

**(criterio)** Guion `bpy` frente a MCP: el guion queda en git, se revisa, se repite (invariante 2), no deja puertos abiertos y respeta el turno de `gvrun`. El MCP solo gana explorando una sesión con interfaz. Con cualquiera de los dos, el código de terceros que se copie corre con los permisos del usuario: se lee entero antes. GPL en guiones `bpy` y MIT del repo: ya tratado en el otro informe; no copiar código GPL (Sverchok, etc.) dentro de este repo.

## Bibliotecas para escenas por guion

| Candidato | Licencia · commit · estrellas | Qué / qué pide | Veredicto (criterio) |
|---|---|---|---|
| [princeton-vl/infinigen](https://github.com/princeton-vl/infinigen) | BSD-3-Clause · 12-09 · 7660 | Rocas, nubes, fluidos, materiales procedurales. Fija `bpy==4.2.0` y Python 3.11; su demo tarda unos 10 min y **16 GB** | **Referencia** (leer generadores de rocas); no instalar: no cabe |
| [vipi-n/lighthouse-storm](https://github.com/vipi-n/lighthouse-storm) | MIT · 12-14 · 0 | Faro, mar y salpicadura para Blender 5.2, todo por guion; Cycles y simulación FLIP | **Referencia** directa para el faro (materiales de agua y espuma); adaptar a EEVEE |
| [Deopoler/ocean-lighthouse](https://github.com/Deopoler/ocean-lighthouse) | **sin LICENSE** · 11-19 · 0 | Lo mismo | **Descartar** |
| [Prithvi-Web/cinematic-city-blender](https://github.com/Prithvi-Web/cinematic-city-blender) | MIT · 12-16 · 542 | Guía de 15 capítulos: humo/vapor, neblina, revisión, render final | **Referencia** |
| [tweenjs/tween.js](https://github.com/tweenjs/tween.js) | MIT · 11-27 · 10190 | Easing en JS; con `seek(t)` bastan sus funciones | **Usar** solo en Three.js |
| [asweigart/pytweening](https://github.com/asweigart/pytweening) | BSD-3-Clause · 02-2024 · 126 | Easing en Python | Alternativa a `easing.py` |
| [semitable/easing-functions](https://github.com/semitable/easing-functions), [ai/easings.net](https://github.com/ai/easings.net) | GPL-3.0 según GitHub (archivo no abierto) | — | **Descartar** (la web easings.net vale para ver las curvas) |
| [mrdoob/three.js](https://github.com/mrdoob/three.js) | MIT · 12-24 · 122527 | Motor para objetos sencillos | Ya en el DDD |
| [nortikin/sverchok](https://github.com/nortikin/sverchok), [geometry-script](https://github.com/carson-katri/geometry-script), [BlenderProc](https://github.com/DLR-RM/BlenderProc) | GPL-3.0 · 12-23 / 10-13 / 01-07 | Nodos por código, render por tandas para datos | **Descartar**: complemento o GPL sin ventaja sobre `bpy` |

**Sin fuente leída (criterio, de memoria; comprobar en la Deck):** Blender ya trae el modificador **Ocean**, Geometry Nodes, humo con Mantaflow, **Rigify**, curvas de interpolación con easing en los fotogramas clave y, al renderizar, «no sobrescribir» y «placeholders» para reanudar tandas. Antes de añadir una dependencia para mar, humo, easing o reanudación, probar lo de serie.

## Orden propuesto (criterio)

1. `0.1.0`: `easing` de serie; `camera_frame.py`, `render_batch.py` y la revisión por hojas de `bx_review`, leídos enteros y probados con el faro.
2. `0.2.0`: `qa_check.py`, `loop_check.py`, `bx_audit` para las Medidas; una skill `gvag-` propia y corta que las envuelva.
3. `0.3.0`-`0.4.0`: luz y previs de scenario, ideas de agua de lighthouse-storm, después rigging.

**No encontrado:** una colección oficial de Anthropic sobre 3D; una biblioteca consolidada de reanudación de tandas en una sola máquina; tiempos de EEVEE de cualquiera de estos guiones en una APU parecida.
