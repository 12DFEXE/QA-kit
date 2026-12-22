# automation — Plantillas de automatización

Una plantilla por stack. Las cuatro implementan los mismos escenarios de ejemplo con la misma estructura:
config por variables de entorno → clientes de API → page objects → tests separados por capa.

| Stack | Correr todo | Una capa | Un escenario |
|---|---|---|---|
| [typescript-playwright/](typescript-playwright/) | `npm test` | `npm run test:api` | `npm run test:id -- @US1-S03` |
| [csharp-xunit-playwright/](csharp-xunit-playwright/) | `dotnet test` | `--filter "Layer=api"` | `--filter "Scenario=US1-S03"` |
| [java-restassured-selenium/](java-restassured-selenium/) | `./mvnw test` | `-Dgroups=api` | `-Dgroups=US1-S03` |
| [python-pytest/](python-pytest/) | `uv run pytest` | `-m api` | `--scenario US1-S03` |

## Antes de correr: la demo-app

Los ejemplos corren contra [demo-app/](demo-app/), un servidor local propio. En otra terminal:

```bash
QA_USER=qa-bot QA_PASSWORD='<la que quieras>' node demo-app/server.js
```

y en la terminal de los tests, las mismas variables (o copiá `.env.example` a `.env` en el stack y completalas).

## Configuración por entorno

Cada stack lee, de mayor a menor prioridad: variables de entorno → `.env.<TEST_ENV>` → `.env` → valores por defecto (`http://localhost:3000`).
`TEST_ENV=qa` usa `.env.qa`. Los `.env*` no se versionan (salvo `.env.example`, sin valores secretos).

| Variable | Para qué |
|---|---|
| `UI_BASE_URL` / `API_BASE_URL` | URLs de la app bajo prueba |
| `QA_USER` / `QA_PASSWORD` | Usuario de prueba (obligatorias; nunca en el repo) |
| `TEST_ENV` | Elige el archivo `.env.<TEST_ENV>` |
| `HEADLESS=false` | Ver el navegador |

**Autenticación reutilizable:** cada stack hace login una sola vez por corrida, reutiliza el token en la capa API y la sesión del navegador en la E2E. Los logs ocultan `Authorization`, `Cookie`, `password` y `token`.

## Escenarios de ejemplo

| ID | Capa | Escenario |
|---|---|---|
| @US1-S01 | API | Obtener un post existente devuelve el recurso completo |
| @US1-S02 | API | Crear un post (con token) devuelve 201 con los datos enviados |
| @US1-S03 | E2E | Agregar un elemento muestra un botón "Delete"; borrarlo lo quita |
| @US1-S04 | E2E | Elegir "Option 2" en el dropdown la deja seleccionada |
| @US1-S05 | API | Crear un post sin token devuelve 401 |
| @US2-S01 | API | Login con credenciales válidas devuelve un token |
| @US2-S02 | API | Login con clave incorrecta devuelve 401 |
| @US2-S03 | E2E | Un usuario que ingresó ve su nombre en el área privada |

Están definidos en [sdd/examples/001-demo](../sdd/examples/001-demo/qa/strategy.md).
Para tu proyecto: apuntar `UI_BASE_URL` / `API_BASE_URL` a tu app y reemplazar los ejemplos por tus escenarios.

Estado: funcional.
