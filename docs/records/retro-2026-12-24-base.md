# Retro de la 0.0.0 «Base»

**Estado:** aprobada por la persona (2026-12-24): P1, P2 y P3 aplicadas; P4, aplicada por la persona en artefactos y Claude Docs.

Alcance: la sesión del 2026-12-24 (instalar el flujo, roadmap y DDD). Medido con `measure.py --since` la base de `main`: 46 llamadas de la sesión principal,
contexto medio de 108.659 tokens, 1 compactación; 5 subagentes con 3,3 millones de tokens de entrada frente a 5,0 de la principal.

## Propuestas para este repo

- **P1. Validar los workflows del CI en el check.** Añadir `python3 .claude/gw/scripts/ci-local.py --validate` a `check` en `.claude/gw.json`. Tarda 0,16 s y quita
  un aviso de `doctor.py`: hoy un workflow roto solo se ve cuando lo corre GitHub. Riesgo: ninguno.
- **P2. Exigir la retro con un script.** `requireRetro: true`. `AGENTS.md` ya la exige, pero `reviewed.sh` no lo comprueba. Riesgo: ninguno.
- **P3. No dejar leer `.claude/gw.json` entero.** Con `wholeReadDenyPaths`, que manda a `config.py get <clave>`. Se leyó entero dos veces en la sesión pese a que
  hay regla y aviso, y cada lectura se arrastra en todas las llamadas siguientes. Riesgo: ninguno; la lectura por partes sigue permitida.
- **P4. Desconectar en Claude Code los conectores que este repo no usa** (artefactos, Claude Docs, documentación de la plataforma). Lo hace la persona. El arranque
  fijo son unos 30.600 tokens por llamada, el 28 % de la entrada; no está medido cuánto es de cada conector. Riesgo: no tenerlos si un día hacen falta.

Barrido de leves: ningún script tiene dos o más pendientes (`docs/records/pending.md` está vacío).

## For Galivelop-workflow

- `change-size.py` cuenta las copias del flujo: avisó en cada commit de más de 25.000 líneas, cuando `review-scope.py` deja 2.099 propias. Debería descontarlas.
- `before-stop.py` pidió dos veces vigilar el CI con un `ci-status.py --wait` ya en marcha en segundo plano, caso que dice cubrir (E136). Falta ver por qué no lo detecta.
- `doctor.py` avisa de que `gvsd-inbox` y `gvsd-send` no llevan el prefijo del proyecto, aunque las instala el propio flujo.
- Falta un agente ligero con acceso a la web: las investigaciones tuvieron que ir a `general-purpose`, que arranca con unos 33.000 tokens frente a los 17.000 de `Explore`.

De la revisión de fase 1 (los tres primeros, reproducidos por el revisor en un repo temporal; el resto, leídos en el código sin ejecutar):

- `.githooks/pre-commit:107`: una ruta con acento sale entrecomillada y esquiva el bloqueo de archivos de credenciales.
- `.githooks/pre-commit:66`: con `color.ui=always`, la búsqueda de secretos no ve las líneas añadidas.
- `.githooks/pre-commit:118`: una línea añadida que empieza por `++ ` se descarta como cabecera.
- `.github/workflows/check.yml:182`: el `pre-commit` sale de la rama base, pero llama a scripts del propio pull request, que puede cambiarlos.
- `review-before-main.sh:477`: no reconoce `gh pr new`, alias de `gh pr create`.
- `before-stop.py:328`: no cuenta un subagente lanzado sin `run_in_background` explícito; ya arreglado en el flujo después de la v0.11.0 (E181).
- `/code-review`, lanzada por el revisor, no se limitó a los archivos pedidos y gastó unos 152.000 tokens.
