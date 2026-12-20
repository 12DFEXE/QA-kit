# automation — Plantillas de automatización

Una plantilla por stack. Las cuatro implementan los mismos escenarios de ejemplo con la misma estructura:
config por variables de entorno → clientes de API → page objects → tests separados por capa.

| Stack | Correr todo | Una capa | Un escenario |
|---|---|---|---|
| [typescript-playwright/](typescript-playwright/) | `npm test` | `npm run test:api` | `npm run test:id -- @US1-S03` |
| [csharp-xunit-playwright/](csharp-xunit-playwright/) | `dotnet test` | `--filter "Layer=api"` | `--filter "Scenario=US1-S03"` |
| [java-restassured-selenium/](java-restassured-selenium/) | `./mvnw test` | `-Dgroups=api` | `-Dgroups=US1-S03` |
| [python-pytest/](python-pytest/) | `uv run pytest` | `-m api` | `--scenario US1-S03` |

## Escenarios de ejemplo (US1)

| ID | Capa | Escenario |
|---|---|---|
| @US1-S01 | API | GET `/posts/1` devuelve 200 y el recurso completo |
| @US1-S02 | API | POST `/posts` devuelve 201 con los datos enviados |
| @US1-S03 | E2E | Agregar un elemento muestra un botón "Delete"; borrarlo lo quita |
| @US1-S04 | E2E | Elegir "Option 2" en el dropdown la deja seleccionada |

Apuntan a demos públicas (`the-internet.herokuapp.com` y `jsonplaceholder.typicode.com`).
Para tu proyecto: cambiar `UI_BASE_URL` / `API_BASE_URL` y reemplazar los ejemplos por tus escenarios.

Estado: funcional.
