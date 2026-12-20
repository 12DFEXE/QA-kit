# QA Kit

Kit portable de QA para llevar de un proyecto a otro: diseño de pruebas guiado por especificaciones,
prueba manual por historia, onboarding en empresas nuevas y plantillas de automatización en varios stacks.

## Contenido

| Carpeta | Para qué sirve |
|---|---|
| [onboarding/](onboarding/) | Leer los repos de una empresa nueva y armar el mapa para QA. |
| [sdd/](sdd/) | Extensión de QA para GitHub Spec Kit: etapas `impact`, `bdd`, `gate`, `verify`. |
| [manual/](manual/) | Workspace de prueba manual por historia: análisis, casos, ejecución, bugs y reporte. |
| [automation/](automation/) | Plantillas de automatización por stack (TypeScript, C#, Java, Python). |

## Orden de uso

1. **onboarding** — entender el sistema, sus repos y sus riesgos.
2. **sdd** — por cada historia: analizar el impacto, escribir los escenarios BDD, pasar el gate y verificar.
3. **manual** — ejecutar y documentar lo que se prueba a mano.
4. **automation** — automatizar los escenarios en el stack del proyecto.

## Regla clave

Cada escenario tiene un **ID único** con el formato `@US<n>-S<nn>` (por ejemplo `@US12-S03`)
y se prueba en **una sola capa**: unit, API o E2E. La capa la define la **Test Strategy** de la historia,
no quien automatiza. El mismo ID sigue al escenario en el caso manual, el test automatizado, el bug y el reporte.

## Estado

Esqueleto: carpetas y READMEs, sin código todavía.
