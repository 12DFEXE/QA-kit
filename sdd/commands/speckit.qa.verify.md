---
description: "Cruzar cada escenario con el código de tests y los resultados de ejecución y reportar su estado"
---

# QA · Verificación

## Entrada del usuario

```text
$ARGUMENTS
```

La entrada puede indicar la carpeta de tests (`tests=<ruta>`) y los reportes (`results=<ruta1>,<ruta2>`).

## Pasos

1. **Ubicar la feature.** Desde la raíz del repo ejecutá el script de rutas de Spec Kit que exista en el proyecto: `.specify/scripts/powershell/check-prerequisites.ps1 -Json -PathsOnly` o `.specify/scripts/bash/check-prerequisites.sh --json --paths-only`, leé `FEATURE_DIR` y definí `QA_DIR = FEATURE_DIR/qa`.
2. **Ubicar tests y resultados.**
   - Tests: lo que diga la entrada; si no, buscá carpetas de tests en el repo (`tests/`, `src/test/`, `*.Tests/`, `e2e/`).
   - Resultados: lo que diga la entrada; si no, buscá reportes recientes (`**/junit*.xml`, `**/TEST-*.xml`, `**/*.trx`). Si no hay, ofrecé ejecutar la suite primero; no inventes resultados.
3. **Ejecutar:**
   `python .specify/extensions/qa/scripts/qa_check.py verify --qa-dir "<QA_DIR>" --tests <rutas de tests> --results <reportes> --out "<QA_DIR>/verify.md"`
   (en Windows, si `python` no existe, usá `py`).
4. **Interpretar** el estado de cada escenario:
   - `OK` automatizado y pasó · `FALLA` falló · `OMITIDO` se saltó · `SIN RESULTADO` existe el test pero no hay resultado · `SIN AUTOMATIZAR` no hay test con ese ID · `MANUAL` se prueba a mano.
   - Advertencias `W031` (capa distinta a la de la Strategy) y `W030`/`W032` (IDs que no existen en los escenarios) son deuda de trazabilidad: listalas.
5. **Informar**: resumen por estado, fallas con su archivo, escenarios sin automatizar y los `@manual`. Para estos últimos, sugerí el workspace `manual/` del kit (`qa_manual.py new --features <QA_DIR>/features`). Próximo paso para cerrar la historia: `__SPECKIT_COMMAND_QA_REPORT__`.
6. No modifiques tests ni código de producción en este paso.
