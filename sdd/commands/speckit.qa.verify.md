---
description: "Cruzar cada escenario con el código de tests y los resultados de ejecución y reportar su estado"
---

# QA · Verificación

## Entrada del usuario

```text
$ARGUMENTS
```

La entrada puede indicar la carpeta de tests (`tests=<ruta>`), los reportes (`results=<ruta1>,<ruta2>`) y la ejecución manual (`manual=<carpeta>`).

## Pasos

1. **Ubicar la feature.** Desde la raíz del repo ejecutá el script de rutas de Spec Kit que exista en el proyecto: `.specify/scripts/powershell/check-prerequisites.ps1 -Json -PathsOnly` o `.specify/scripts/bash/check-prerequisites.sh --json --paths-only`, leé `FEATURE_DIR` y `FEATURE_SPEC`, y definí `QA_DIR = FEATURE_DIR/qa`.
2. **Ubicar tests y resultados.** Si el proyecto tiene `.specify/qa-config.json`, `verify` y `trace` toman de ahí las carpetas de tests, los reportes y la carpeta de `manual/` cuando no se les pasan: corrélos sin `--tests`, `--results` ni `--manual`. Si los reportes no existen, corré antes los comandos de la configuración (`comandos`). Sin configuración:
   - Tests: lo que diga la entrada; si no, buscá carpetas de tests en el repo (`tests/`, `src/test/`, `*.Tests/`, `e2e/`).
   - Resultados: lo que diga la entrada; si no, buscá reportes recientes (`**/junit*.xml`, `**/TEST-*.xml`, `**/*.trx`). Si no hay, ofrecé ejecutar la suite primero; no inventes resultados.
   - Ejecución manual: lo que diga la entrada; si no, buscá carpetas del workspace `manual/` de esta historia (las que tienen `03-ejecucion.md` con IDs `US<n>-S<nn>` de esta feature). Si no hay, seguí sin ellas.
3. **Ejecutar** (omití `--manual` si no hay ejecución manual; en Windows, si `python` no existe, usá `py`):
   - Estado por escenario: `python .specify/extensions/qa/scripts/qa_check.py verify --qa-dir "<QA_DIR>" --tests <rutas de tests> --results <reportes> --manual <carpetas> --out "<QA_DIR>/verify.md"`
   - Trazabilidad por requisito: `python .specify/extensions/qa/scripts/qa_check.py trace --qa-dir "<QA_DIR>" --spec "<FEATURE_SPEC>" --tests <rutas de tests> --results <reportes> --manual <carpetas> --out "<QA_DIR>/trace.md"`
   Si la suite de una capa corre aparte (por ejemplo los `perf` en otro job), `--capas` limita `verify` a esas capas: `--capas perf` o `--capas unit api e2e`. Lo mismo con etiquetas: `--etiqueta dast` verifica solo el escaneo de seguridad y `--sin-etiqueta dast` lo excluye del job de un stack.
   El resultado automático tiene prioridad; la ejecución manual (la última fila de cada ID) cuenta cuando no hay resultado automático o el test se omitió.
4. **Interpretar** el estado de cada escenario:
   - `OK` pasó · `FALLA` falló · `BLOQUEADO` no se pudo ejecutar a mano · `OMITIDO` se saltó · `SIN RESULTADO` existe el test pero no hay resultado · `SIN AUTOMATIZAR` no hay test con ese ID · `MANUAL` se prueba a mano y todavía no tiene ejecución registrada. El resultado dice `(manual)` cuando viene de la ejecución manual.
   - Por requisito (`trace.md`): `VERIFICADO` todos sus escenarios en OK · `FALLA` alguno falló · `SIN VERIFICAR` alguno sin ejecutar o bloqueado · `SIN ESCENARIOS` nadie lo cubre.
   - Advertencias `W031` (capa distinta a la de la Strategy) y `W030`/`W032`/`W033` (IDs en tests, resultados o ejecución manual que no existen como escenarios) son deuda de trazabilidad: listalas.
5. **Informar**: resumen por estado, requisitos que no quedaron `VERIFICADO`, fallas con su archivo, escenarios sin automatizar y los `@manual` sin ejecución. Para estos últimos, sugerí el workspace `manual/` del kit (`qa_manual.py new --features <QA_DIR>/features`). Próximo paso para cerrar la historia: `__SPECKIT_COMMAND_QA_REPORT__`.
6. No modifiques tests ni código de producción en este paso.
