# GVAG-11: Biblioteca con licencia y origen, con comprobador

**Related:** GVAG-9, GVAG-38. Q-45. Invariante 3 y sección 2 de `docs/ddd.md`.

**Objetivo:** mirar en un sitio qué Modelos, texturas y movimientos hay antes de hacer uno, y que un script impida usar o publicar uno sin licencia apuntada.

**Estado:** hecha (2026-12-28), falta la revisión. **Presupuesto de compactaciones: 0.**

## Formato

`gvag.pieza/1`, `gvag/esquemas/pieza.1.schema.json`; una ficha por pieza en `biblioteca/<id>.json`:

| Campo | Qué es |
|---|---|
| `schema`, `id`, `nombre`, `descripcion` | El `id` es el nombre del archivo |
| `tipo` | `modelo`, `personaje`, `textura` o `movimiento` |
| `origen` | `propio`, o la dirección de donde sale |
| `autor` | Obligatorio si la licencia pide atribución |
| `licencia` | `propio`, `CC0-1.0` o `CC-BY-4.0`. Otra, fallo |
| `archivos` | Lista de `{ruta, sha256?, url?}`. En git: solo `ruta`. En una release: `ruta`, `url` y `sha256` |

## Orden

`bin/gvag biblioteca`: lista las piezas y sale con 1 diciendo **todos** los fallos. Sin Blender, `gvrun` ni configuración.

1. Cada ficha cumple el esquema y su `id` es su nombre.
2. `origen` `propio` va con `licencia` `propio`, y al revés; si no es propio, es una dirección `https://`.
3. `CC-BY-4.0` sin `autor`, fallo.
4. Las rutas son relativas, no salen del repo; las de git existen y git las sigue, con 1 MB de tope por archivo.
5. Las de release llevan `url` `https://` y `sha256`, y no están en git.
6. **Ningún archivo de Modelo, textura o movimiento sin ficha:** cada archivo seguido por git con extensión de recurso (`.blend`, `.glb`, `.gltf`, `.fbx`,
   `.obj`, `.stl`, `.usd*`, `.bvh`, `.png`, `.jpg`, `.jpeg`, `.exr`, `.hdr`, `.tif`, `.tiff`, `.svg`, `.ttf`, `.otf`,
   `.ply`, `.dae`, `.abc`, `.vdb`, `.webp`, `.gif`, `.bmp`, `.tga`, `.psd`, `.woff`, `.woff2`, `.zip`) tiene que estar en alguna ficha.

Las fichas de partida son los Modelos propios del faro: la Torre de Hércules, las gaviotas, el muelle con la consola, el mar y la ola.

El check del proyecto la corre.

## Fuera

- Bajar archivos de una release: no hay ninguno.
- Que la Ficha de la Entrega nombre sus piezas en `origen`: sigue siendo texto; se apunta en pendientes.

## Aceptación

- [x] Cada regla tiene un test que falla por su motivo.
- [x] `bin/gvag biblioteca` pasa sobre el repo y corre en el check.
- [x] `docs/ddd.md` y `README.md` dicen cómo se mira y cómo se añade una pieza.
