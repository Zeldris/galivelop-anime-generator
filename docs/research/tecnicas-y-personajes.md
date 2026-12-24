# Técnicas, personajes, boca, movimiento, render y medidas

Fecha: 2026-12-24. Complementa `3d-en-la-deck.md`. **[fuente]**: página o código abierto y leído (mediante resumen automático de la descarga). **[extracto]**: solo el resumen del buscador. **(criterio)**: opinión o conocimiento previo sin comprobar aquí. No se ha instalado, descargado ni ejecutado nada de terceros. No es consejo legal.

Dato de partida: Blender 5.2 + EEVEE pinta sin ventana en la Deck, ~1,4 s por fotograma 1080p en escena plana.

## 1. Aspecto de dibujo y de grabado

| Técnica | Qué se sabe | Sin ventana y coste |
|---|---|---|
| Shader to RGB + rampa | Solo EEVEE ([código 5.2](https://github.com/blender/blender/blob/blender-v5.2-release/source/blender/nodes/shader/nodes/node_shader_shader_to_rgb.cc)) [fuente]; rompe el flujo PBR y algunos pases ([manual](https://www.blender.org/manual/en/render/shader_nodes/converter/shader_to_rgb.html)) [extracto] | Es parte de EEVEE: debe ir; coste casi nulo (criterio) |
| [Line Art](https://docs.blender.org/manual/en/dev/grease_pencil/modifiers/generate/line_art.html) (modificador de Grease Pencil) | Cada modificador calcula su oclusión; hay caché y horneado a fotogramas [extracto] | Sin dato en consola ni de tiempos. Crece con la malla (criterio) |
| [Freestyle](https://docs.blender.org/manual/en/4.5/render/freestyle/index.html) | Con EEVEE hubo imágenes negras y cuelgues en la serie 2.8 ([fallo](https://projects.blender.org/blender/blender/issues/56015)) [extracto, antiguo] | Estado en 5.2: no encontrado. Segunda opción (criterio) |
| Contorno por casco invertido (Solidify, normales volteadas) | Técnica conocida (criterio) | La más barata; sin líneas interiores (criterio) |
| Tramas de tinta | Luz de Shader to RGB que elige entre 2-3 texturas de rayado propias (criterio) | En coordenadas de objeto o UV: en las de pantalla el rayado «resbala» al mover (criterio) |

**Recomendado (criterio):** Shader to RGB + casco invertido, Line Art solo donde hagan falta líneas interiores. Parte de Blender (GPL; lo renderizado es del autor). **Probar:** mismo fotograma y 2 s con cada contorno: segundos, parpadeo de la línea y del rayado, y si dos renders son iguales.

## 2. Personajes por tres vías

### a) 3D con acabado de dibujo

| Pieza | Licencia | Por código |
|---|---|---|
| Rigify (incluido en Blender) | GPL (criterio, sin abrir) | Sí, `bpy` (criterio) |
| [Quaternius: animaciones universales](https://quaternius.com/packs/universalanimationlibrary.html) | CC0; 120+ animaciones sobre un esqueleto común; FBX, GLB, blend [fuente] | Sí |
| [KayKit Adventurers](https://kaylousberg.itch.io/kaykit-adventurers) | CC0 [fuente] | Sí |
| [MPFB / MakeHuman](https://static.makehumancommunity.org/about/license.html) | Código GPL; recursos del núcleo CC0 (los de terceros, aparte); la página no habla de lo exportado [fuente] | Extensión de Blender, scriptable (criterio) |
| [VRM Add-on](https://github.com/saturday06/VRM-Addon-for-Blender) | MIT y GPL-3.0; Blender 2.93-5.3; API de Python [fuente] | Sí |
| [VRoid Studio](https://vroid.com/en/studio/guidelines) | Uso comercial de mallas y preajustes permitido salvo cláusula especial; los [modelos de muestra](https://vroid.pixiv.help/hc/en-us/articles/4402614652569-Do-VRoid-Studio-s-sample-models-come-with-conditions-of-use) tienen condiciones propias [extracto; la web dio 403] | No: editor gráfico, para Windows (criterio) |

Redistribuir en un repo público un VRM hecho con preajustes: **no confirmado**; no subirlo hasta leer las condiciones.

### b) 2D por piezas articuladas

| Herramienta | Licencia | Por código y sin interfaz |
|---|---|---|
| Grease Pencil (Blender) | GPL, como Blender | Sí, `bpy`, mismo motor y misma cámara que el 3D (criterio) |
| SVG/Canvas propio en navegador | La del repo | Sí: el texto es el código fuente (criterio) |
| [Inochi Creator](https://github.com/Inochi2D/inochi-creator) / [inox2d](https://github.com/Inochi2D/inox2d) | BSD-2 [fuente / extracto] | Montaje a mano; no se documenta consola; inox2d es experimental [extracto] |
| [DragonBones JS](https://github.com/DragonBones/DragonBonesJS) | Runtime MIT [fuente]; licencia del editor LoongBones: no encontrada | El JSON se podría generar (criterio) |
| [Spine](https://esotericsoftware.com/spine-editor-license) | De pago; usar los runtimes exige licencia de editor; redistribuir con su aviso y quien modifique necesita la suya [fuente] | **Descartado** (criterio) |
| [OpenToonz](https://github.com/opentoonz/opentoonz) | BSD modificada salvo terceros y pinceles [fuente] | `tcomposer` por consola; puede fallar sin el complemento gráfico de Qt ([foro](https://groups.google.com/g/opentoonz_en/c/Gp0Hu5cQB3k)) [extracto] |
| [Synfig](https://github.com/synfig/synfig) | GPL-3.0 [fuente] | Consola: no confirmada en lo abierto |

### c) Mezcla 3D/2D

Cuerpo en 3D plano y cara (ojos, boca, cejas) como dibujos cambiables con Grease Pencil o planos con textura, pegados al hueso de la cabeza (criterio). Licencias: las de a) y b). Se maneja por `bpy`.

**Recomendado (criterio):** comparar (a) Quaternius CC0 sombreado, (b) Grease Pencil por piezas y (c) el cuerpo de (a) con la cara de (b), los tres en Blender. **Probar:** el mismo saludo con una frase hablada; horas del agente hasta el sí, segundos por fotograma y nota de la persona.

## 3. Boca con la voz

| Herramienta | Licencia | Español / inglés, offline en CPU |
|---|---|---|
| [Rhubarb Lip Sync](https://github.com/DanielSWolf/rhubarb-lip-sync) | MIT ([con terceros permisivos](https://github.com/DanielSWolf/rhubarb-lip-sync/blob/master/LICENSE.md)); lo generado es tuyo [fuente] | Inglés con PocketSphinx; otros idiomas con el reconocedor fonético, menos preciso [fuente]. Programa local de consola |
| [Montreal Forced Aligner](https://github.com/MontrealCorpusTools/Montreal-Forced-Aligner) | MIT; [modelos](https://github.com/MontrealCorpusTools/mfa-models/blob/main/LICENSE) CC BY 4.0 [fuente] | [Español](https://mfa-models.readthedocs.io/en/latest/acoustic/Spanish/index.html) (España y Latinoamérica) [fuente] e inglés. Necesita el texto; se instala con conda (criterio). La [ficha del modelo](https://huggingface.co/MontrealCorpusTools/spanish_mfa) cita un corpus con licencia propia [extracto] |
| [Vosk](https://alphacephei.com/vosk/models) | Modelos `es` y `en-us` elegidos Apache 2.0 (39 MB a 1,4 GB en español; algunos ingleses son AGPL o LGPL) [fuente] | Offline; da tiempos por palabra, no fonemas (criterio) |

**Recomendado (criterio):** si `galivelop-voice-generator` manda tiempos por palabra o fonema, convertirlos a visemas con una tabla propia (el español se lee casi como se escribe) y no instalar nada. Si no, Rhubarb; MFA si no llega la precisión. **Probar:** qué tiempos da hoy la voz; 3 frases en cada idioma con Rhubarb, tiempo en CPU y visionado.

## 4. Movimiento

| Fuente | Licencia | Comercial | En repo público |
|---|---|---|---|
| [Quaternius](https://quaternius.com/packs/universalanimationlibrary.html), [KayKit](https://kaylousberg.itch.io/kaykit-adventurers) | CC0 [fuente] | Sí | Sí |
| [100STYLE](https://www.ianxmason.com/100style/) (estilos de andar) | CC BY 4.0, con crédito [fuente] | Sí | Sí |
| [CMU](https://mocap.cs.cmu.edu/) | Libre para investigación y comercial según conversiones antiguas [extracto]; **la web no respondió** | Probable | Sin confirmar; ojo con conversiones NC |
| [Mixamo](https://community.adobe.com/questions-696/mixamo-faq-licensing-royalties-ownership-eula-and-tos-589400) | Sin regalías; prohibido distribuir los archivos en bruto [extracto de un foro de Adobe, 2022; la FAQ oficial dio 403] | Sí | **No** los archivos |
| [Rokoko](https://www.rokoko.com/mocap/free-mocap-assets) | Uso comercial anunciado; redistribución sin aclarar ([términos de Vision](https://support.rokoko.com/hc/en-us/articles/29449288418065-Rokoko-Vision-Terms-of-Use) la restringen) [extracto] | Sí | No (criterio) |
| [LAFAN1](https://github.com/ubisoft/ubisoft-laforge-animation-dataset) | CC BY-NC-ND 4.0 [fuente] | **No** | No |
| [AMASS](https://amass.is.tue.mpg.de/license.html) | Solo no comercial [fuente] | **No** | No |

Captura desde vídeo en local:

| Herramienta | Licencia | Cuidado |
|---|---|---|
| [MediaPipe](https://github.com/google-ai-edge/mediapipe) | Código Apache 2.0 [fuente] | Condiciones de los pesos sin abrir; pose 3D en CPU y paso a huesos propio (criterio) |
| [MMPose](https://github.com/open-mmlab/mmpose) | Apache 2.0 [fuente] | Los pesos heredan las condiciones de sus datos (criterio) |
| [FreeMoCap](https://github.com/freemocap/freemocap) | AGPL-3.0 [fuente] | Pensado para varias cámaras (criterio) |

**Recomendado (criterio):** clips CC0 y gestos escritos como claves; 100STYLE para andares. Captura desde vídeo, después, con MediaPipe. **Probar:** retarget por guion de un clip CC0 a Rigify o MPFB (pies que no patinen).

## 5. Bajar el tiempo de render

A 1,4 s por fotograma, 10 s de vídeo son ~7 min a 30 fps y ~2,8 min a 12 fps (calculado; escena plana). **(criterio)** Con escenas así, ni interpolar ni escalar son urgentes.

| Técnica | Licencia | GPU AMD y tiempos |
|---|---|---|
| A doses: renderizar 12/15 fps y repetir fotogramas (ffmpeg) | [LGPL/GPL](https://ffmpeg.org/legal.html) [fuente] | Ahorro directo; es estética, no defecto. La cámara puede ir aparte a 30 (criterio) |
| Capas: fondo fijo una vez y móviles con transparencia | Blender | Sombras y reflejos entre capas complican; no vale si la cámara se mueve en 3D (criterio) |
| [rife-ncnn-vulkan](https://github.com/nihui/rife-ncnn-vulkan) | MIT; [pesos Practical-RIFE](https://github.com/hzwer/Practical-RIFE) MIT [fuente] | Binario para AMD por Vulkan [fuente]. Tiempos en Deck: no encontrados. Deforma líneas finas y rayados (criterio) |
| [Real-ESRGAN ncnn](https://github.com/xinntao/Real-ESRGAN-ncnn-vulkan) | MIT; [proyecto base](https://github.com/xinntao/Real-ESRGAN) BSD-3 [fuente] | Vulkan, con modelo para animación [fuente]. Tiempos en Deck: no encontrados. Puede parpadear (criterio) |
| Quitar ruido ([OIDN](https://github.com/RenderKit/oidn)) | Apache 2.0 [fuente] | En CPU desde el compositor (criterio); en EEVEE con sombreado plano apenas hace falta: subir muestras antes |

**Recomendado (criterio):** a doses + capas. **Probar:** 24 fotogramas a 1080p directos frente a 720p + Real-ESRGAN y a 12 fps + RIFE: segundos, memoria y cuál se prefiere.

## 6. Medidas de calidad automáticas

| Qué mide | Con qué |
|---|---|
| Fotogramas congelados o repetidos | [ffmpeg](https://ffmpeg.org/ffmpeg-filters.html) `freezedetect`, `mpdecimate`; hash de PNG. A doses, se comprueba el patrón esperado |
| Saltos de luz y parpadeo | `signalstats` (luma media y diferencia entre fotogramas), `scdet`; en máscara de zonas quietas (criterio) |
| Vacíos; ruido | `blackdetect`, `bitplanenoise`; [scikit-image](https://github.com/scikit-image/scikit-image/blob/main/LICENSE.txt) (BSD-3 [fuente]) |
| Bordes de alfa | `alphaextract`; guion propio: píxeles semitransparentes, halos sobre fondo negro y blanco, contacto con el marco (criterio) |
| Frente a un render de referencia | [FLIP](https://github.com/NVlabs/flip) (BSD-3, `pip`; CUDA opcional) y [VMAF](https://github.com/Netflix/vmaf) (BSD+Patent) [fuente] |

De los filtros solo se comprobó que están en el índice de la documentación; sus opciones, sin leer.

**Recomendado (criterio):** ffmpeg + scikit-image para todo Plano; FLIP solo para juzgar escalado, interpolado o repetibilidad. VMAF está pensado para compresión de vídeo real: no usarlo de umbral. **Probar:** que el `ffmpeg` de la Deck trae esos filtros, y calibrar umbrales con un Plano bueno y otro roto a propósito (el rayado dispara falsos positivos de ruido).

## Sin comprobar

- Nada de esto se ha ejecutado en la máquina.
- No abiertos (403, 404 o sin respuesta): manual de Blender, FAQ oficial de Mixamo, web de CMU, guía de VRoid.
- Licencias de Rigify y LoongBones; pesos de MediaPipe y MMPose; corpus de los modelos MFA.
