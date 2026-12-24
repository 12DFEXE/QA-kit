---
description: "Agregar a tasks.md una tarea por escenario de QA (automatizar o ejecutar a mano), sin duplicar las existentes"
---

# QA · Tareas de los escenarios

## Entrada del usuario

```text
$ARGUMENTS
```

## Pasos

1. **Ubicar la feature.** Desde la raíz del repo ejecutá el script de rutas de Spec Kit que exista en el proyecto: `.specify/scripts/powershell/check-prerequisites.ps1 -Json -PathsOnly` o `.specify/scripts/bash/check-prerequisites.sh --json --paths-only`, leé `FEATURE_DIR`, `TASKS` (si el JSON no lo trae, es `FEATURE_DIR/tasks.md`) y definí `QA_DIR = FEATURE_DIR/qa`. Si no existe `tasks.md`, detenete y pedí correr primero `__SPECKIT_COMMAND_TASKS__`. Si no hay `.feature` en `QA_DIR/features`, pedí correr `__SPECKIT_COMMAND_QA_BDD__`.
2. **Ver qué falta.** Ejecutá sin `--write` para ver las tareas que se agregarían:
   `python .specify/extensions/qa/scripts/qa_check.py tasks --qa-dir "<QA_DIR>" --tasks-file "<TASKS>"`
   (en Windows, si `python` no existe, usá `py`). Un escenario cuyo ID ya aparece en `tasks.md` no genera tarea nueva.
3. **Agregar.** Ejecutá el mismo comando con `--write`. Agrega la sección `## Fase QA: automatización de escenarios` al final de `tasks.md`, numerada después de la última tarea, con:
   - una tarea por escenario automatizable, en su capa;
   - una tarea de ejecución manual por cada escenario `@manual`;
   - una tarea final de verificación.
4. **Completar las rutas.** Si el proyecto tiene `.specify/qa-config.json`, cada tarea ya dice la carpeta de su capa y la guía (README del stack) que hay que seguir: completá solo el nombre del archivo de test. Una tarea que dice "la capa no tiene carpeta" se resuelve agregando la carpeta a la configuración (`qa_check.py config --init` o a mano), no inventando una. Sin configuración, según `plan.md` y la estructura del repo, agregá al final de cada tarea de automatización el archivo de test donde va (carpeta de su capa: unit, component, api, e2e o perf). No cambies los IDs ni la capa.
5. **Dependencias.** Si un escenario necesita algo que se construye en otra tarea (un endpoint, una pantalla), dejá la tarea de QA después de esa tarea o anotá la dependencia; no marques `[P]` dos tareas que tocan el mismo archivo de test.
6. **Informar**: cuántas tareas se agregaron, por capa, y cuáles son manuales. Próximo paso: `__SPECKIT_COMMAND_IMPLEMENT__` (antes corre `__SPECKIT_COMMAND_QA_GATE__`).
