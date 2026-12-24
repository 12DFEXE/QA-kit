# QA Kit

Kit portable de QA para llevar de un proyecto a otro: onboarding en empresas nuevas, diseño de pruebas guiado por
especificaciones, prueba manual por historia y plantillas de automatización en 4 stacks.

Para ver el recorrido completo y en qué se diferencia cada módulo, abrí [docs/guia.html](docs/guia.html) en el navegador
(descargalo o cloná el repo: GitHub muestra el código del HTML, no la página).

## Contenido

| Carpeta | Para qué sirve | Herramienta principal |
|---|---|---|
| [onboarding/](onboarding/) | Leer los repos de una empresa nueva y armar el mapa para QA | `qa_onboard.py` + comando `/qa-onboard` |
| [sdd/](sdd/) | Extensión de QA para GitHub Spec Kit: etapas `review`, `impact`, `bdd`, `tasks`, `gate`, `verify` y `report` | `specify extension add` + `qa_check.py` |
| [manual/](manual/) | Workspace de prueba manual por historia: análisis, casos, ejecución, bugs y reporte | `qa_manual.py` |
| [automation/](automation/) | Plantillas de automatización: TypeScript, C#, Java y Python, más performance con k6 o JMeter | Playwright, xUnit, REST Assured, Selenium, pytest, k6, JMeter |

## Orden de uso

1. **onboarding**: `qa_onboard.py <repos>` + `/qa-onboard` → `qa-map/mapa-qa.md`, con el sistema, los riesgos, el stack sugerido y los comandos del kit para arrancar en cada repo. Al volver a correrlo, el mapa muestra qué cambió.
2. **sdd**: por cada historia, `/speckit-qa-review` revisa la spec, `/speckit-qa-impact` arma la Test Strategy, `/speckit-qa-bdd` escribe los escenarios, `/speckit-qa-tasks` suma las tareas de automatización y `/speckit-qa-gate` aprueba la historia antes de implementar.
3. **automatizar**: escribir los tests de cada escenario en su capa, en el proyecto de tests que ya tenga el repo o, si no hay ninguno, en un stack de `automation/` (ver «¿Tu empresa ya tiene automatización?»). El ID va en el nombre del test.
4. **manual**: `qa_manual.py new --features specs/<feature>/qa` para lo que se prueba a mano. Después `check` y `report`; `summary` junta todas las historias y `--html` exporta para compartir.
5. **sdd verify y report**: `/speckit-qa-verify` cruza cada escenario con los tests y los resultados; `/speckit-qa-report` cierra la historia con un veredicto (APTO, APTO CON RIESGOS o NO APTO).

## ¿Tu empresa ya tiene automatización?

`automation/` no es obligatorio: es la base de un proyecto de tests para cuando no hay ninguno. `sdd` solo necesita que cada test
lleve el ID del escenario en el nombre (`US4-S01`) y que la suite deje un reporte JUnit XML o TRX, que es lo que lee `verify`.

| Situación | Dónde se escriben los tests de cada historia | Qué se usa del kit |
|---|---|---|
| **Ya hay un repo o proyecto de tests** que funciona (por ejemplo, un repo de E2E en Bitbucket que corre en Jenkins) | En ese repo, con su lenguaje y su framework, al lado de los tests que ya existen | `onboarding`, `sdd` y `manual`. `automation` no se usa |
| **No hay tests**, o los que hay no sirven de base | En el stack de `automation/` del lenguaje del equipo, copiado al repo (carpeta `qa/`) o subido como repo de tests nuevo | Los 4 módulos |

En los dos casos el circuito de cada historia es el mismo: `sdd` diseña los escenarios, los tests se escriben con el ID en el nombre, el CI los corre,
lo manual se registra en `manual/` y `sdd verify` y `report` cierran con el veredicto. Los tests que ya existían no se tocan: `sdd` solo sigue los que tienen ID.

`onboarding` lo responde por repo en la sección **«¿Ya hay automatización?»** del mapa: si hay proyecto de tests, si deja reporte JUnit/TRX y qué hacer.

## Regla clave

Cada escenario tiene un **ID único** con el formato `@US<n>-S<nn>` (por ejemplo `@US12-S03`)
y se prueba en **una sola capa**: unit, API, E2E o perf (performance). La capa la define la **Test Strategy** de la historia,
no quien automatiza. El mismo ID sigue al escenario en el `.feature`, el caso manual, el test automatizado, el bug y el reporte.
`qa_check.py lint` (en sdd) y `qa_manual.py check` (en manual) verifican esta regla automáticamente.

## Requisitos

- Python 3.10+ para los scripts de `onboarding/`, `sdd/` y `manual/`, que no tienen dependencias.
- Spec Kit (`specify`) para la extensión `sdd/`.
- Para cada stack de `automation/`, lo que indique su README: Node 20+, .NET 10, JDK 21+, Python con `uv`, y k6 o JMeter (con Java 17+) para performance.
- Para correr los ejemplos de automation: Node 20+ para la [demo-app](automation/demo-app/) local (ver [automation/README](automation/README.md)).

## Verificar el kit

```bash
python -m unittest discover -s sdd/tests
python -m unittest discover -s manual/tests
python -m unittest discover -s onboarding/tests
```

## Estado

Funcional: los 4 módulos tienen scripts probados, plantillas y un ejemplo completo (la historia US1 está en sdd, manual y automation).
