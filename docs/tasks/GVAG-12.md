# GVAG-12: Marcador de cada Plano

**Related:** GVAG-31. Sección 8 de `docs/ddd.md`; «cada versión se cierra con sus cifras en el Marcador» (`docs/roadmap.md`).

**Objetivo:** ver en una tabla qué costó cada Plano y qué nota tuvo, para saber en qué es fuerte el estudio.

**Estado:** hecha, implementada y revisada (2026-12-28; dos hallazgos leves, en `docs/records/pending.md`); notas puestas por la persona. **Presupuesto de compactaciones: 0.**

## Formato

La tabla es `docs/records/marcador.md`: texto en git, que se lee tal cual. Una fila por Plano y Nivel aprobado.

| Columna | Qué es | Quién la da |
|---|---|---|
| Plano | `<escena>/<plano>` | la orden |
| Tipo | tipo de pieza, texto corto (`entrada`, `cierre`, `bucle`…) | quien apunta |
| Nivel | `estable` o `alto` | la orden |
| s/fotograma | media medida en la Serie, dos decimales | la orden |
| Trabajo | horas de trabajo, o `—` | quien apunta |
| Vueltas | Visionados hasta el sí, entero de 1 o más, o `—` | quien apunta |
| Nota | de 1 a 10, o `—` | solo la persona |
| Fecha | `AAAA-MM-DD` | la orden |

Lo que no se sabe es `—`: no se estima ni se inventa.

## Órdenes

- `bin/gvag marcador`: comprueba la tabla y la imprime; sale con 1 diciendo **todos** los fallos. Sin Blender, `gvrun` ni configuración.
- `bin/gvag marcador apuntar <plano> --tipo T --nivel N [--trabajo H] [--vueltas V] [--nota 1-10]`: añade la fila, o actualiza la del mismo Plano y Nivel
  (lo que no se pasa se conserva). Los segundos salen de la Serie; sin fotogramas medidos, falla. Sin el sí del fotograma válido en ese Nivel, falla.

## Fuera

- El mínimo estable por tipo de pieza: GVAG-31.
- Medir solas las horas de trabajo.

## Aceptación

- [x] Cada regla tiene un test que falla por su motivo.
- [x] `bin/gvag marcador` corre sobre el repo en el check.
- [x] La tabla tiene `faro/entrada` y `faro/cierre` en `estable`, con los segundos medidos; la nota la pone la persona.
- [x] `docs/ddd.md` y `README.md` dicen cómo se apunta y se mira.
