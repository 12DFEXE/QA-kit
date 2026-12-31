# funcional — pruebas de API y E2E

Un proyecto por lenguaje. Cada uno tiene los tests de **API** y los de **E2E** en carpetas separadas, y comparte entre las dos el login (una vez por corrida), la configuración por entorno, los datos de prueba y el reporte con el ID de cada escenario.

| Proyecto | Tests de API | Tests E2E |
|---|---|---|
| [typescript-playwright/](typescript-playwright/) | `tests/api/` | `tests/e2e/` |
| [csharp-xunit-playwright/](csharp-xunit-playwright/) | `QaKit.Tests/Tests/Api/` | `QaKit.Tests/Tests/E2E/` |
| [java-restassured-selenium/](java-restassured-selenium/) | `src/test/java/qakit/tests/api/` | `src/test/java/qakit/tests/e2e/` |
| [python-pytest/](python-pytest/) | `tests/api/` | `tests/e2e/` |
| [mobile-appium/](mobile-appium/) | — (la API se prueba en los de arriba) | `tests/e2e/`, en un celular o emulador Android, con `@mobile` |
| [postman-newman/](postman-newman/) | `collection/`: los mismos escenarios de API como colección de Postman, corrida con Newman | — |

[contracts/](contracts/) tiene los esquemas JSON que validan los tests de API de todos los proyectos. Cada proyecto lo busca en `../contracts` (o en `CONTRACTS_DIR`): al copiar un proyecto, copiá también `contracts/` al lado.

Se usa solo si el repo no tiene automatización: se copia el proyecto del lenguaje del equipo (ver [automation](../README.md)). Si el equipo ya prueba la API con Postman, [postman-newman/](postman-newman/) muestra cómo sumar esas colecciones al circuito de `sdd`. Los casos funcionales de seguridad (`@seguridad`: sin token, token inválido, área privada sin sesión) también están acá.
