# GVAG-4: aspecto de Galivelop, grabado o realista

**Pregunta:** ¿qué aspecto lleva el 3D de Galivelop, y cabe en su marca? Es el paso 1 de P-m0jhh7: sin el sí de la persona no se sigue.

**Estado (2026-12-24):** las dos fijas están hechas; falta que la persona elija (Q-14 y Q-15 en `docs/questions.md`).

## Qué se ha hecho

El fotograma 60 de `entrada`, a 1920×1080, sin texto, con la misma Escena y el mismo encuadre en los dos aspectos. El faro es nuestro, modelado con las
medidas de la lámina 2D: fuste claro, zócalo de sillería, balcón, linterna y cúpula. No hay modelos ni texturas ajenos.

| | Grabado | Realista |
|---|---|---|
| Segundos del fotograma | 2,4 (32 muestras) | 7,8 (96 muestras y trazado de rayos) |
| Una pasada de los 276 fotogramas, a ese ritmo | unos 11 min | unos 36 min |
| Zona del texto: color medio; luz mínima y máxima (de 255) | `#0d171e`; 20 y 22 | `#10202a`; 24 y 37 |

Son de una imagen cada uno, con la máquina casi libre; el Previo y las capas se miden aparte.

## Sin comprobar

- El movimiento: si las líneas del grabado tiemblan al mover la cámara se ve en el Previo (GVAG-6).
- El haz nace en la linterna y no lo tapa el balcón: es una licencia de dibujo, como en la pieza 2D.

## Dónde está

Guion en `spike/gvag-4-aspecto`, carpeta `prototypes/gvag-4-aspecto/` (no se fusiona). Imágenes y lámina en la carpeta de salidas (`gvag-4/`), fuera de git.
