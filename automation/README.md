# automation — Plantillas de automatización

**Solo hace falta si el repo no tiene automatización.** Si ya hay un proyecto de tests, los casos nuevos se escriben ahí con el ID en el nombre y este módulo no se usa (ver «¿Tu empresa ya tiene automatización?» en el [README raíz](../README.md)).

Una plantilla por stack, más la [demo-app](demo-app/) contra la que corren y los [contratos](contracts/) que comparten. Las cuatro primeras implementan los mismos escenarios de ejemplo (unit, API y E2E) con la misma estructura; [k6-perf/](k6-perf/) y [jmeter-perf/](jmeter-perf/) cubren la capa `perf` con k6 o con JMeter, y [zap-security/](zap-security/) hace un escaneo pasivo de seguridad (DAST) con ZAP; los tres sirven para cualquier lenguaje. [component/](component/) muestra el patrón de los tests de componente en Node, .NET, Java y Python: esos van en el repo de la app, junto al código. Los stacks tienen además casos de seguridad funcionales (sin token, token inválido, área privada sin sesión) con la etiqueta `@seguridad`:
config por variables de entorno → clientes de API → page objects → tests separados por capa.

| Stack | Correr todo | Una capa | Un escenario |
|---|---|---|---|
| [typescript-playwright/](typescript-playwright/) | `npm test` | `npm run test:api` | `npm run test:id -- @US1-S03` |
| [csharp-xunit-playwright/](csharp-xunit-playwright/) | `dotnet test` | `--filter "Layer=api"` | `--filter "Scenario=US1-S03"` |
| [java-restassured-selenium/](java-restassured-selenium/) | `./mvnw test` | `-Dgroups=api` | `-Dgroups=US1-S03` |
| [python-pytest/](python-pytest/) | `uv run pytest` | `-m api` | `--scenario US1-S03` |
| [k6-perf/](k6-perf/) (capa `perf`) | `for f in tests/perf/*.js; do k6 run "$f"; done` | — (todo es `perf`) | `k6 run tests/perf/US1-S08_consulta_post.js` |
| [jmeter-perf/](jmeter-perf/) (capa `perf`) | `python run.py` | — (todo es `perf`) | `python run.py plans/US1-S08_consulta_post.jmx` |
| [component/](component/) (capa `component`) | según la plantilla: `npm test`, `dotnet test`, `./mvnw test`, `uv run pytest` | — (todo es `component`) | — |
| [zap-security/](zap-security/) (seguridad, `@dast`) | `python run.py` | — | `python run.py plans/US2-S05_escaneo_pasivo.yaml` |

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

## Datos de prueba

Cada test crea por API los datos que necesita, con valores únicos (`qa-kit <sufijo>`), y los borra al terminar, pase o falle. Así los tests no dependen de datos precargados ni entre sí, y se pueden repetir o correr en paralelo.
Builder `newPost()` para armar datos válidos + `PostData` (`create()` como precondición, `track(id)` para lo que crea el propio test, borrado automático).

## Contratos

[contracts/](contracts/) guarda los esquemas JSON (draft-07) compartidos por los 4 stacks. Los tests de API validan cada respuesta con `assertContract("post", body)` (el nombre varía según el lenguaje); si no cumple, el error lista cada violación con su ruta.

## Escenarios de ejemplo

| ID | Capa | Escenario |
|---|---|---|
| @US1-S01 | API | Obtener un post existente devuelve el recurso completo |
| @US1-S02 | API | Crear un post (con token) devuelve 201 con los datos enviados |
| @US1-S03 | E2E | Agregar un elemento muestra un botón "Delete"; borrarlo lo quita |
| @US1-S04 | E2E | Elegir "Option 2" en el dropdown la deja seleccionada |
| @US1-S05 | API · seguridad | Crear un post sin token devuelve 401 |
| @US1-S09 | API · seguridad | Crear un post con un token inválido devuelve 401 |
| @US2-S01 | API | Login con credenciales válidas devuelve un token |
| @US2-S02 | API | Login con clave incorrecta devuelve 401 |
| @US2-S03 | E2E | Un usuario que ingresó ve su nombre en el área privada |
| @US2-S04 | E2E · seguridad | Sin sesión, el área privada redirige al login |

En los stacks de performance y seguridad: `@US1-S08` (perf, en [k6-perf](k6-perf/) y [jmeter-perf](jmeter-perf/)) y `@US2-S05` (escaneo pasivo, en [zap-security](zap-security/)). En las plantillas de componente: `@US1-S06` (crear un post con datos inválidos devuelve 400 y no lo guarda, en [component](component/)).

Están definidos en [sdd/examples/001-demo](../sdd/examples/001-demo/qa/strategy.md).
Para tu proyecto: apuntar `UI_BASE_URL` / `API_BASE_URL` a tu app y reemplazar los ejemplos por tus escenarios.

Estado: funcional.
