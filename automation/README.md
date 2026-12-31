# automation — Plantillas de automatización

**Solo hace falta si el repo no tiene automatización.** Si ya hay un proyecto de tests, los casos nuevos se escriben ahí con el ID en el nombre y este módulo no se usa (ver «¿Tu empresa ya tiene automatización?» en el [README raíz](../README.md)).

## Cómo está ordenado

Por **tipo de prueba**. Todo lo que hay acá es código de pruebas que corre solo (en tu máquina o en el CI) y deja un reporte JUnit XML o TRX con el ID de cada escenario, que lee `sdd verify`.

```
automation/
├── funcional/      pruebas funcionales: API y E2E, un proyecto por lenguaje
│   ├── typescript-playwright/     tests/api/ y tests/e2e/
│   ├── csharp-xunit-playwright/   Tests/Api/ y Tests/E2E/
│   ├── java-restassured-selenium/ tests/api/ y tests/e2e/
│   ├── python-pytest/             tests/api/ y tests/e2e/
│   ├── mobile-appium/             tests/e2e/ en el celular (@mobile)
│   ├── postman-newman/            los tests de API como colección de Postman, corrida con Newman
│   └── contracts/                 esquemas JSON que comparten todos
├── componente/     un servicio probado solo, con sus dependencias simuladas (va en el repo de la app)
│   └── node-test/, dotnet-webapplicationfactory/, java-spring-mockmvc/, python-fastapi/
├── performance/    tiempos y errores bajo carga, con umbral numérico
│   ├── k6/
│   └── jmeter/
├── seguridad/      escaneo pasivo de la aplicación desplegada (DAST)
│   └── zap/
└── soporte/        lo que no es una prueba
    └── demo-app/   la aplicación local contra la que corren los ejemplos
```

| Carpeta | Capa o tipo | Se copia a | Depende del lenguaje del equipo |
|---|---|---|---|
| [funcional/](funcional/) | `api` y `e2e` (y los casos `@seguridad` funcionales) | el repo de tests, o `qa/` dentro de la app, junto con `contracts/` | Sí: se elige uno de los 4 |
| [componente/](componente/) | `component` | el repo de la **app**, junto al código | Sí: la plantilla del framework de la app |
| [performance/](performance/) | `perf` | donde quieras | No |
| [seguridad/](seguridad/) | `@seguridad` `@dast` | donde quieras | No |
| [soporte/](soporte/) | — | no se copia: es solo para correr los ejemplos | — |

En cada proyecto funcional, API y E2E están separadas en dos carpetas pero comparten el login, la configuración por entorno y los datos de prueba: por eso es un solo proyecto por lenguaje. Estructura: config por variables de entorno → clientes de API → page objects → tests separados por capa.

| Proyecto | Correr todo | Una capa | Un escenario |
|---|---|---|---|
| [funcional/typescript-playwright/](funcional/typescript-playwright/) | `npm test` | `npm run test:api` | `npm run test:id -- @US1-S03` |
| [funcional/csharp-xunit-playwright/](funcional/csharp-xunit-playwright/) | `dotnet test` | `--filter "Layer=api"` | `--filter "Scenario=US1-S03"` |
| [funcional/java-restassured-selenium/](funcional/java-restassured-selenium/) | `./mvnw test` | `-Dgroups=api` | `-Dgroups=US1-S03` |
| [funcional/python-pytest/](funcional/python-pytest/) | `uv run pytest` | `-m api` | `--scenario US1-S03` |
| [funcional/mobile-appium/](funcional/mobile-appium/) (E2E en Android, `@mobile`) | `bash ci/run-android.sh` | — (todo es `e2e`) | `uv run pytest --scenario US1-S10` |
| [funcional/postman-newman/](funcional/postman-newman/) (API en Postman) | `npm test` | — (todo es `api`) | `node run.js "US3 · Gestión de posts por API"` (una carpeta) |
| [componente/](componente/) (capa `component`) | según la plantilla: `npm test`, `dotnet test`, `./mvnw test`, `uv run pytest` | — (todo es `component`) | — |
| [performance/k6/](performance/k6/) (capa `perf`) | `for f in tests/perf/*.js; do k6 run "$f"; done` | — (todo es `perf`) | `k6 run tests/perf/US1-S08_consulta_post.js` |
| [performance/jmeter/](performance/jmeter/) (capa `perf`) | `python run.py` | — (todo es `perf`) | `python run.py plans/US1-S08_consulta_post.jmx` |
| [seguridad/zap/](seguridad/zap/) (`@dast`) | `python run.py` | — | `python run.py plans/US2-S05_escaneo_pasivo.yaml` |

## Antes de correr: la demo-app

Los ejemplos corren contra [soporte/demo-app/](soporte/demo-app/), un servidor local propio. En otra terminal, desde `automation/`:

```bash
QA_USER=qa-bot QA_PASSWORD='<la que quieras>' node soporte/demo-app/server.js
```

y en la terminal de los tests, las mismas variables (o copiá `.env.example` a `.env` en el proyecto y completalas).

## Configuración por entorno

Cada proyecto funcional lee, de mayor a menor prioridad: variables de entorno → `.env.<TEST_ENV>` → `.env` → valores por defecto (`http://localhost:3000`).
`TEST_ENV=qa` usa `.env.qa`. Los `.env*` no se versionan (salvo `.env.example`, sin valores secretos).

| Variable | Para qué |
|---|---|
| `UI_BASE_URL` / `API_BASE_URL` | URLs de la app bajo prueba |
| `QA_USER` / `QA_PASSWORD` | Usuario de prueba (obligatorias; nunca en el repo) |
| `TEST_ENV` | Elige el archivo `.env.<TEST_ENV>` |
| `HEADLESS=false` | Ver el navegador |

**Autenticación reutilizable:** cada proyecto funcional hace login una sola vez por corrida, reutiliza el token en la capa API y la sesión del navegador en la E2E. Los logs ocultan `Authorization`, `Cookie`, `password` y `token`.

## Datos de prueba

Cada test crea por API los datos que necesita, con valores únicos (`qa-kit <sufijo>`), y los borra al terminar, pase o falle. Así los tests no dependen de datos precargados ni entre sí, y se pueden repetir o correr en paralelo.
Builder `newPost()` para armar datos válidos + `PostData` (`create()` como precondición, `track(id)` para lo que crea el propio test, borrado automático).

## Contratos

[funcional/contracts/](funcional/contracts/) guarda los esquemas JSON (draft-07) compartidos por los 4 stacks. Los tests de API validan cada respuesta con `assertContract("post", body)` (el nombre varía según el lenguaje); si no cumple, el error lista cada violación con su ruta.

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
| @US2-S06 | API | Login sin usuario o sin clave devuelve 400 con el formato de error |
| @US3-S01 | API | Consultar un post que no existe devuelve 404 con el formato de error |
| @US3-S02 | API | Listar los posts incluye el creado y cada uno cumple el contrato |
| @US3-S03 | API | Borrar un post devuelve 204 y después ya no existe |
| @US3-S04 | API · seguridad | Borrar un post sin token devuelve 401 y el post sigue existiendo |
| @US3-S05 | API | Borrar un post que no existe devuelve 404 |
| @US1-S10 | E2E · mobile | Agregar y borrar un elemento desde Chrome de un celular Android (solo en [funcional/mobile-appium](funcional/mobile-appium/)) |

En performance y seguridad: `@US1-S08` (perf, en [performance/k6](performance/k6/) y [performance/jmeter](performance/jmeter/)) y `@US2-S05` (escaneo pasivo, en [seguridad/zap](seguridad/zap/)). En las plantillas de componente: `@US1-S06` (crear un post con datos inválidos devuelve 400 y no lo guarda, en [componente](componente/)).

Están definidos en [sdd/examples/001-demo](../sdd/examples/001-demo/qa/strategy.md).
Para tu proyecto: apuntar `UI_BASE_URL` / `API_BASE_URL` a tu app y reemplazar los ejemplos por tus escenarios.

Estado: funcional.
