# 3D y animación en la Steam Deck: Blender, Three.js y alternativas

Fecha: 2026-12-24, escrito en `galivelop-video-generator`: «el motor», «este repo» y «las piezas» son los suyos. Todo se consultó ese día. **[medido]**: visto en esta máquina. **[fuente]**: lo dice la página citada. **[extracto]**: la página oficial rechazó la descarga (403; pasa con `blender.org` y sus manuales) y se cita lo que devolvió el buscador. **(criterio)**: opinión. No repite [video-motor-movimiento.md](https://github.com/Zeldris/galivelop-video-generator/blob/claude/0.1.0-ddd/docs/research/video-motor-movimiento.md). No se ha instalado ni descargado ningún programa; se ha leído código fuente suelto y se ha usado el Chromium que el motor ya tiene.

## La máquina [medido]

AMD Custom APU 0405 (8 hilos), GPU Van Gogh (RDNA2, gfx1033) con RADV, Vulkan 1.4.350, OpenGL 4.6, 14 GB compartidos, 29 GB libres, glibc 2.43, Python 3.14. Existe `/dev/kfd`, pero no hay biblioteca HIP (`libamdhip64`). No hay Blender; Flatpak sí, con el runtime `org.freedesktop.Platform` 26.08 ya puesto.

## Blender

| Qué | Dato |
|---|---|
| Versiones | Estable 5.3.1 (8-12); LTS 5.2.6 (15-12, soporte hasta julio de 2028) [extracto: [notas](https://www.blender.org/download/releases/), [LTS](https://www.blender.org/download/lts/)] |
| Descarga | `tar.xz` de Linux, unos 370-385 MB en la serie 5.2 ([copia en GitHub](https://github.com/ziva-sh/ziva-runtimes/releases/tag/blender-5.2.2): 383 295 504 bytes la 5.2.2; secundaria). Flatpak: 509 MB de descarga, 1,19 GB instalado [fuente: [Flathub](https://flathub.org/api/v2/summary/org.blender.Blender)] |
| Sin instalar ni `sudo` | Sí: se descomprime y se ejecuta; una carpeta `portable` al lado guarda la configuración [extracto: [instalar](https://docs.blender.org/manual/en/latest/getting_started/installing/linux.html), [carpetas](https://docs.blender.org/manual/en/latest/advanced/blender_directory_layout.html)] |
| Requisitos mínimos | glibc 2.28, 4 núcleos con SSE4.2, 8 GB de RAM, GPU con 2 GB, OpenGL 4.3 y Vulkan 1.3 [extracto: [requisitos](https://www.blender.org/download/requirements/)]. La 5.3 baja Vulkan a 1.1 [extracto: [notas EEVEE](https://developer.blender.org/docs/release_notes/5.3/eevee/)] |

- La Deck cumple. La GPU reserva 1 GB propio y toma el resto de la RAM, así que los «2 GB» no deberían ser problema (criterio).
- La Flatpak no trae HIP [extracto: [fallo 120451](https://projects.blender.org/blender/blender/issues/120451)]. **(criterio)** Si se prueba, el `tar.xz`: es la distribución oficial y se borra entera.

### Sin ventana (`--background`)

- Se renderiza desde consola sin entorno gráfico [extracto: [manual](https://docs.blender.org/manual/en/latest/advanced/command_line/render.html)].
- **EEVEE** necesita GPU (no tiene modo CPU). En Linux hay modo sin pantalla desde la 3.4 [extracto: [notas](https://developer.blender.org/docs/release_notes/3.4/eevee/)]; el código de la 5.2 intenta una superficie fuera de pantalla y, si falla, el sistema `headless` ([GHOST_ISystem.cc](https://github.com/blender/blender/blob/blender-v5.2-release/intern/ghost/intern/GHOST_ISystem.cc)) [fuente]. Existe `--gpu-backend` para elegir `vulkan` u `opengl` ([creator_args.cc](https://github.com/blender/blender/blob/blender-v5.2-release/source/creator/creator_args.cc)) [fuente]; desde la 5.3, Vulkan es el de serie en Linux. **(criterio)** Debería funcionar con RADV, sin probar.
- **Cycles con GPU (HIP): contar con que no.** El manual admite RDNA1 en adelante, APU incluidas, con el controlador de AMD 24.30 o ROCm HIP 6.3 [extracto: [GPU](https://docs.blender.org/manual/en/latest/render/cycles/gpu_rendering.html)]. Pero la lista de arquitecturas con núcleos precompilados **no incluye gfx1033** en 5.2 ni en 5.3 ([CMakeLists](https://github.com/blender/blender/blob/blender-v5.3-release/CMakeLists.txt), `CYCLES_HIP_BINARIES_ARCH`) [fuente], tampoco está en la [matriz de ROCm](https://rocm.docs.amd.com/en/docs-7.2.0/compatibility/compatibility-matrix.html) [extracto] y SteamOS no trae HIP [medido]. Hay quien lo fuerza con variables de entorno, con [cuelgues publicados](https://github.com/rocm-arch/rocm-arch/issues/944) [extracto, antiguo]. **(criterio)** Cycles = CPU.

### Guiones, repetición y licencia

- Las escenas se pueden escribir en Python (`bpy`) y lanzar con `--background --python`: el guion es el código fuente de la escena (criterio). Que dos renders den los mismos píxeles está sin comprobar.
- Hay un paquete [`bpy` en PyPI](https://pypi.org/project/bpy/) (5.3.1, rueda Linux de 428 MB) que exige Python 3.13; aquí hay 3.14 [fuente y medido].
- Blender es GPL. Lo que se crea con él, renders y `.blend` incluidos, es del autor. **Los guiones que usan la API de Python, si se publican, han de ir con licencia compatible con la GPL** [extracto: [licencia](https://www.blender.org/about/license/)]. Este repo es MIT: MIT es compatible, pero conviene decirlo en `THIRD-PARTY.md` y revisarlo antes de publicar (criterio; no es consejo legal).

## Tiempos publicados

No se ha encontrado nada de **EEVEE** en Steam Deck, ni puntuación de Blender Open Data para esta APU. Sí hay **Cycles en CPU** para «AMD Custom APU 0405» en [OpenBenchmarking](https://openbenchmarking.org/s/AMD+Custom+APU+0405) [extracto]:

| Escena de prueba (una imagen, ajustes de la escena) | Versión | Segundos |
|---|---|---|
| BMW27 | 3.6 / 4.0 | 441 / 446 |
| Classroom | 3.6 | 1115 |
| Pabellón de Barcelona | 3.6 | 1499 |

**Extrapolación (no medida):** a 441 s por fotograma, 1 s de vídeo a 30 fps serían unas 3,7 h. Son escenas de banco de pruebas, con muchas muestras; bajándolas, con quitarruido y escenas sencillas saldrá mucho menos, pero no hay dato de cuánto. **(criterio)** Cycles sirve aquí para imágenes fijas (miniaturas, fondos, planos que luego mueve el motor), no para animación larga; la animación tendría que ser EEVEE, y hay que medirla.

## Three.js dentro del motor

### El Chromium del motor sí puede usar la GPU sin ventana [medido]

Prueba: un sombreador a pantalla completa (39 iteraciones, más pesado que el del otro informe), 1920x1080, `seek(t)` y captura JPEG 95; Playwright de `../galivelop`.

| Arranque de Chromium | Quién pinta | Con `DISPLAY` (1 pasada) | Sin `DISPLAY` (3 pasadas) |
|---|---|---|---|
| Como hoy, sin opciones | SwiftShader (CPU) | 1518 ms | 477-682 ms |
| `--enable-gpu --use-angle=vulkan --enable-features=Vulkan` | RADV, GPU real | 209 ms | 89-121 ms |
| Lo mismo con `channel: 'chromium'` | RADV | 232 ms | 87-142 ms |
| `channel: 'chromium'`, `--enable-gpu --use-angle=gl-egl` | radeonsi | 210 ms | 61-128 ms |

- En los cuatro, repetir un `t` dio un JPEG idéntico.
- **Los milisegundos no son fiables:** la máquina tenía otros trabajos (carga entre 6 y 28). Con GPU fue entre 4 y 11 veces más rápido dentro de cada pasada; la cifra exacta, no.
- Coincide con la [guía de Chromium](https://chromium.googlesource.com/chromium/src/+/refs/heads/main/docs/gpu/using-gpu-hardware-in-headless-chrome.md): `--enable-gpu` quita el pintado por CPU forzado y `--use-angle=vulkan` funciona «en algunas configuraciones» sin X11 [fuente].

### Qué permitiría y qué no

- Permite: modelos glTF, luces, sombras y posproceso (brillo, oclusión, desenfoque de campo) con [módulos del propio repo](https://github.com/mrdoob/three.js/tree/dev/examples/jsm) (`GLTFLoader`, `UnrealBloomPass`, `GTAOPass`, `BokehPass`) [fuente]. Mismo `seek(t)`, mismo `check`, texto en HTML encima y sin paso intermedio en disco (criterio).
- Para acabado fotográfico hay [three-gpu-pathtracer](https://github.com/gkjohnson/three-gpu-pathtracer) (MIT), que acumula muestras; su coste aquí, sin dato.
- Frente a Blender no tiene (criterio): iluminación global de serie, modelado, simulaciones ni esqueletos y animación editables con herramientas. Las animaciones de un glTF sí se pueden situar en `t`. Con nivel de «pieza de marca» (objetos, logos propios, cámara, luces) llega; con personajes o materiales realistas, cuesta.
- Riesgos: la GPU añade una fuente de píxeles distintos entre máquinas y versiones; el CI no tiene esta GPU y pintaría por CPU. No se ha probado qué cambia en las piezas 2D si se activa la GPU: activarla solo en las que la pidan (criterio).

## Otras opciones libres

- [Godot](https://docs.godotengine.org/en/stable/tutorials/animation/creating_movies.html) (MIT): modo película con `--write-movie` y fotogramas fijos; secuencia PNG con transparencia; la documentación no dice que funcione sin ventana. **(criterio)** Otro motor y otro lenguaje; solo compensa si se quiere algo tipo juego.
- [Manim Community](https://github.com/ManimCommunity/manim) (MIT): animación matemática y diagramas en Python. **(criterio)** No es un motor 3D fotorrealista.
- [three-gpu-pathtracer](https://github.com/gkjohnson/three-gpu-pathtracer) (MIT): ver arriba.

## Modelos y materiales

| Fuente | Licencia | Qué pide / cuidado |
|---|---|---|
| [Poly Haven](https://polyhaven.com/license) (HDRI, texturas, modelos) | CC0 | Nada; se puede redistribuir. Los renders y textos de la web no son CC0; la API tiene condiciones aparte [fuente] |
| [ambientCG](https://docs.ambientcg.com/license/) (materiales) | CC0 | Nada; se pueden incluir los archivos [fuente] |
| [Kenney](https://kenney.nl/support) (modelos estilizados) | CC0 | Nada; el logo no [extracto] |
| [Archivos de demostración de Blender](https://www.blender.org/download/demo-files/) | Cada uno la suya (CC0, CC BY…) | Mirar cada archivo [extracto] |
| [Blender Studio](https://studio.blender.org/) | CC BY 4.0 salvo que diga otra (hay ND y SA) | Atribuir [extracto] |
| [BlenderKit](https://devel.blenderkit.com/docs/licenses/) | «Royalty Free» o CC0 | El Royalty Free **no permite redistribuir el archivo**: no va a un repo público [extracto] |
| Propios (guion `bpy` o geometría en Three.js) | La del repo | **(criterio)** Lo preferible: sin archivos ajenos y sin peso |

**(criterio)** Solo CC0 y propios en el repo, con un registro de origen por archivo (como `LICENSE-content.md` y `THIRD-PARTY.md`); los binarios grandes, fuera de git o descargados por guion.

### Modelos 3D generados por IA en local

**(criterio) No contar con ello.** [TripoSR](https://github.com/VAST-AI-Research/TripoSR) (MIT) pide unos 6 GB de VRAM y documenta CUDA; su README no explica el uso en CPU [fuente]. Aquí hay 14 GB para todo (unos 6 disponibles al mirar) y no hay CUDA. TRELLIS y Hunyuan3D piden 10-24 GB, y la licencia de Hunyuan3D excluiría la UE (blogs, secundario, sin comprobar). Quizá TripoSR arranque en CPU; la malla sería de poca calidad para primer plano.

## Unión con el motor

- Blender saca secuencia PNG RGBA o EXR ([formatos](https://docs.blender.org/manual/en/latest/files/media/image_formats.html)) [extracto]; el fondo transparente es la opción «Film > Transparent» (de memoria, sin fuente leída). PNG RGBA de 8 bits basta; EXR solo si se va a componer o corregir color después (criterio).
- El motor ya sabe el camino: un `<img>` que `seek` cambia esperando a `decode()` (la «secuencia de imágenes» del otro informe, medida solo con JPEG). El render es un paso previo, guardado en la carpeta de trabajo, y el HTML pone el texto encima (criterio).

| Formato a 1920x1080, 30 fps | Por fotograma | Por segundo de vídeo |
|---|---|---|
| RGBA 8 bits sin comprimir (calculado) | 8,3 MB | 249 MB |
| EXR half RGBA sin comprimir (calculado, techo) | 16,6 MB | 498 MB |
| PNG real: cuatro imágenes 1080p RGB del repo, ninguna 3D [medido] | 0,54-2,2 MB | 16-67 MB |

**(criterio)** Con 29 GB libres, decenas de segundos en PNG son 0,5-3 GB: cabe si se borra al terminar y se guarda el guion, no los fotogramas.

## Para el roadmap (criterio)

1. **Three.js con GPU** es lo barato: sin instalar un programa, mismo motor, ya visto que la GPU responde.
2. **Blender con EEVEE** añade calidad y modelado; cuesta unos 1,5 GB y una prueba de tiempos antes de prometer nada.
3. **Cycles** solo para fijos.

Prueba que decide (necesita permiso: descargar unos 385 MB): la LTS en `tar.xz`, una escena por guion, EEVEE y Cycles con `--background`, tiempo por fotograma y si repite píxeles; con `gvrun` y la máquina libre.

## Sin comprobar

- Blender entero: que arranque, EEVEE sin ventana con RADV, tiempos, memoria, repetibilidad.
- HIP con gfx1033 forzado, y si el quitarruido por GPU sirve (el código de Cycles no lo ofrece para gfx1033).
- Tiempos limpios de GPU frente a CPU en Chromium, y Three.js: no está instalado ni probado.
- Que activar la GPU no cambie el aspecto de las piezas 2D, ni si la prueba de Chromium se repite con la sesión cerrada o por SSH (solo se quitó `DISPLAY` y `WAYLAND_DISPLAY`).
- Peso de PNG con alfa y EXR de renders 3D reales, y coste de decodificarlos en el motor.
- Godot y Manim sin ventana.
- Lo marcado [extracto]: conviene abrir las páginas de `blender.org` antes de fijar versión o licencia.
