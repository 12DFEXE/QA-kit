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
| [automation/](automation/) | Plantillas de automatización ordenadas por tipo de prueba: `funcional/` (API y E2E en TypeScript, C#, Java y Python), `componente/`, `performance/` (k6, JMeter) y `seguridad/` (ZAP) | Playwright, xUnit, REST Assured, Selenium, pytest, k6, JMeter |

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
| **No hay tests**, o los que hay no sirven de base | En el proyecto de `automation/funcional/` del lenguaje del equipo, copiado al repo (carpeta `qa/`) o subido como repo de tests nuevo | Los 4 módulos |

En los dos casos el circuito de cada historia es el mismo: `sdd` diseña los escenarios, los tests se escriben con el ID en el nombre, el CI los corre,
lo manual se registra en `manual/` y `sdd verify` y `report` cierran con el veredicto. Los tests que ya existían no se tocan: `sdd` solo sigue los que tienen ID.

`onboarding` lo responde por repo en la sección **«¿Ya hay automatización?»** del mapa: si hay proyecto de tests, si deja reporte JUnit/TRX y qué hacer.

En los dos casos, `.specify/qa-config.json` le dice a `sdd` **dónde** va el test de cada capa, qué guía seguir y dónde quedan los resultados
(`qa_check.py config --init`, ver [sdd](sdd/README.md)). Con eso, `sdd tasks` le indica al agente la carpeta exacta de cada test y `verify` encuentra solo tests y reportes,
aunque estén en otro repo clonado al lado. `onboarding` deja el comando listo en «Para arrancar».

## Niveles de prueba y capas del kit

| Nivel | Capa | Qué se prueba | Plantilla en `automation/` |
|---|---|---|---|
| Unitario | `unit` | Una función o una clase, sin I/O | — (la escribe desarrollo con el framework del repo) |
| Componente | `component` | Un servicio o un componente de UI entero, levantado en el test con sus dependencias simuladas. No necesita entorno | [componente/](automation/componente/): Node, .NET, Java y Python (va en el repo de la app) |
| Integración y API | `api` (o su sinónimo `integracion`) | El sistema desplegado, por su API, con sus dependencias reales (base, otros servicios, login) | `funcional/`, en los 4 lenguajes |
| End-to-end | `e2e` | Recorridos del usuario por la UI integrada (en el celular, con la etiqueta `@mobile`) | `funcional/`, en los 4 lenguajes; mobile: `funcional/mobile-appium` (Android) |
| Performance | `perf` | Tiempo de respuesta y errores bajo carga, con umbral numérico | `performance/k6`, `performance/jmeter` |

Si el equipo le dice "integración" a esta capa, se puede escribir `@integracion` (o `integracion` en la Matriz y en `manual/`): el kit la trata como `api`, y los proyectos que ya usan `@api` siguen igual.

"Funcional" no es una capa: es el tipo de casi todos los escenarios, en cualquier capa.

**Regresión** tampoco es una capa: es volver a correr escenarios que ya existen, y **conviene automatizarla**. Se marca con la etiqueta `@regresion` en los escenarios que entran en la suite de regresión, en cualquier capa; el CI corre esos tests en cada cambio y `verify --etiqueta regresion` verifica solo esos. A `manual/` va solo la parte de la regresión que todavía no se puede automatizar, registrada por ciclo (R1, R2…). Un caso que se repite a mano en cada ciclo es candidato a pasar a un test con `@regresion`.

**`manual/`** es para lo que no conviene o no se puede automatizar: la historia nueva mientras cambia todos los días, la prueba exploratoria, lo que se juzga mirando (diseño, textos), la UAT y lo que no tiene un entorno automatizable (por ejemplo, un pago real con un banco). Cada ejecución queda con su ID, y `sdd verify --manual` la cuenta igual que un test automático para el veredicto. Para probar la API a mano, cada historia trae `07-api.http` (pedidos para la extensión REST Client de VS Code) o acepta una colección de Postman; y si el equipo usa Postman, [automation/funcional/postman-newman](automation/funcional/postman-newman/) la corre sola con Newman.

**Seguridad** tampoco es una capa, es un tipo: el escenario va en su capa y lleva la etiqueta `@seguridad`. Los casos funcionales (sin sesión, token inválido, datos de otro usuario) van en `api` o `e2e`, en el stack del equipo; el escaneo pasivo de la aplicación desplegada (DAST) lo hace [automation/seguridad/zap](automation/seguridad/zap/) y lleva además `@dast`. `sdd review` pregunta por los casos de seguridad que la spec no define, `lint` avisa si hay riesgo Alto de seguridad sin escenarios `@seguridad` (W022), `report` los cuenta aparte y `onboarding` avisa si el CI de un repo no corre ningún análisis de seguridad.

### Equivalencia con ISTQB

Las capas responden a dónde se escribe y se corre cada test; ISTQB clasifica con otro criterio. En el día a día se usan las capas del kit; esta tabla sirve para hablar con alguien que usa los términos de ISTQB.

| En el kit | En ISTQB | Para tener en cuenta |
|---|---|---|
| `unit` | Prueba de componente (también unitaria o de módulo) | ISTQB le dice «componente» a lo que el kit llama `unit` |
| `component` | Prueba de componente, de un servicio entero con sus dependencias simuladas | Es el único nombre que confunde: con alguien de ISTQB, decí «prueba de componente de servicio» |
| `api` (`@integracion`) | Prueba de integración (de componentes o de sistemas) | De sistemas cuando cruza a sistemas externos |
| `e2e` | Prueba de sistema | También de integración de sistemas si recorre varios |
| `perf` | Prueba no funcional de rendimiento | En ISTQB es un tipo de prueba, no un nivel |
| `@seguridad`, `@dast` | Prueba no funcional de seguridad | También en el kit es un tipo (etiqueta), no una capa |
| `@regresion` | Prueba de regresión | Prueba relacionada con cambios |
| Re-test de un bug en `manual/` | Prueba de confirmación | Prueba relacionada con cambios |
| UAT en `manual/` | Prueba de aceptación | Solo como registro manual; no tiene plantilla automatizada |
| Exploratoria en `manual/` | Técnica basada en la experiencia | No es un nivel: se usa en cualquiera |

## Regla clave

Cada escenario tiene un **ID único** con el formato `@US<n>-S<nn>` (por ejemplo `@US12-S03`)
y se prueba en **una sola capa**: unit, component, API, E2E o perf (performance). La capa la define la **Test Strategy** de la historia,
no quien automatiza. El mismo ID sigue al escenario en el `.feature`, el caso manual, el test automatizado, el bug y el reporte.
`qa_check.py lint` (en sdd) y `qa_manual.py check` (en manual) verifican esta regla automáticamente.

## Requisitos

- Python 3.10+ para los scripts de `onboarding/`, `sdd/` y `manual/`, que no tienen dependencias.
- Spec Kit (`specify`) para la extensión `sdd/`.
- Para cada stack de `automation/`, lo que indique su README: Node 20+, .NET 10, JDK 21+, Python con `uv`, k6 o JMeter (con Java 17+) para performance, y ZAP o Docker para el escaneo de seguridad.
- Para correr los ejemplos de automation: Node 20+ para la [demo-app](automation/soporte/demo-app/) local (ver [automation/README](automation/README.md)).

## Verificar el kit

```bash
python -m unittest discover -s sdd/tests
python -m unittest discover -s manual/tests
python -m unittest discover -s onboarding/tests
```

## Estado

Funcional: los 4 módulos tienen scripts probados, plantillas y un ejemplo completo (la historia US1 está en sdd, manual y automation).
