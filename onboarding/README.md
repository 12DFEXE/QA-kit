# onboarding — Mapa de QA para una empresa nueva

Lee los repositorios de una empresa y arma `qa-map/mapa-qa.md`: qué hay, cómo se prueba hoy, dónde está el riesgo y por dónde empezar.

## 1. Inventario (script, sin IA)

```bash
python scripts/qa_onboard.py ~/empresa/repos              # carpeta que contiene varios repos
python scripts/qa_onboard.py ../api ../web --out qa-map    # repos sueltos; --dias 90 para la ventana de git
python scripts/qa_onboard.py ~/empresa/repos --anterior viejo/inventory.json   # comparar con otra corrida
```

Detecta, por repo:

- Los repos: una carpeta que contiene varios repos no se toma como un repo grande. Si una ruta no tiene ningún repo, se avisa.
- Lenguajes y frameworks de app y de test (npm, .NET, Maven/Gradle, Python, Go). El stack sugerido de `automation/` sale del lenguaje **dominante** (por cantidad de archivos).
- Cantidad y ubicación de los tests (incluidas las carpetas `__tests__/` de Jest), los `.feature` y los IDs del kit (`US<n>-S<nn>`).
- **Tests por capa (unit / component / API / E2E / perf):** primero por la carpeta más cercana al archivo (`tests/api/`, `component/`, `e2e/`, `integration/`, `*IT.java`) y, si la ruta no lo dice, por lo que usa el test (Playwright/Selenium/Cypress → E2E; `WebApplicationFactory`, `MockMvc`, supertest, Testing Library → componente; REST Assured, `HttpClient`, `requests` → API; k6, Locust, Gatling, JMeter → perf). Sin señales cuenta como unit. Es una heurística: un test que menciona `page.goto` como texto se cuenta como E2E.
- **Más herramientas de test:** además de las dependencias (Jest, Cypress, Karate, Robot, k6, Locust…), reconoce por sus archivos las colecciones de **Postman** (`*.postman_collection.json`, capa API), los planes de **JMeter** (`*.jmx`) y las simulaciones de **Gatling** (`*Simulation.scala/java/kt`), las dos de capa perf, los proyectos de **Katalon** (`.prj` y `Test Cases/*.tc`, capa E2E) y los scripts de **k6** en una carpeta de performance. **Appium** sale de sus dependencias (npm, NuGet, Maven/Gradle `io.appium`, PyPI) y sus tests cuentan como E2E. Así, un repo con solo colecciones de Postman o planes de JMeter aparece como "tiene automatización" y no se sugiere copiar un stack.
- **Monorepos:** si un repo tiene varias carpetas con manifiesto, cada una aparece como proyecto, con sus lenguajes, sus tests por capa y su stack sugerido.
- CI, contenedores e infraestructura, y specs de API (OpenAPI, proto, GraphQL, Postman). Del CI, además, **qué comandos de test corre** (`npm test`, `dotnet test`, `mvn test`, `gradle test`, `pytest`, `playwright test`, `go test` y similares, también en acciones propias de `.github/actions/`); si no corre ninguno, se alerta. Y **qué análisis de seguridad corre**: dependencias vulnerables (`npm audit`, `pip-audit`, Safety, `dotnet list package --vulnerable`, OWASP Dependency-Check, Snyk, Trivy, Grype, OSV-Scanner), SAST (CodeQL, Semgrep, Bandit, gosec), DAST (ZAP), secretos (Gitleaks, TruffleHog), infraestructura (Checkov, tfsec) y Dependabot; si no corre ninguno, se alerta.
- **Capas faltantes:** backend (Express, ASP.NET Core, Spring Boot, FastAPI…) o specs de API sin tests de API; frontend (React, Angular, Vue…) sin E2E; código de aplicación sin unit; y en un monorepo, proyectos con código y sin tests.
- Variables de entorno declaradas en `.env.example`: **solo los nombres**.
- Actividad de git y archivos más cambiados (hotspots).
- **Posibles secretos**, sin copiar nunca el valor:
  - por nombre: `.env` y sus variantes (salvo las plantillas), claves y certificados;
  - por contenido: claves y tokens escritos en el código (solo literales entre comillas) o en la configuración, contraseñas en connection strings, JWT, encabezados Bearer, claves privadas y tokens con formato conocido (GitHub, AWS, Slack, Stripe, Google). Se ignoran las referencias a variables (`${DB_PASSWORD}`, `os.environ[...]`), los valores de ejemplo y los lockfiles. En un repo git solo cuentan los archivos versionados. Lo que aparece en tests se informa aparte, como probables datos de prueba.
- Si un repo pasa de 60.000 archivos, el recorrido se corta y el mapa lo avisa.

Genera `inventory.json` y `mapa-qa.md` (con tabla de repos, alertas, detalle y stack sugerido de `automation/`).

**Seguimiento:** si en la carpeta de salida ya hay un `inventory.json`, el mapa nuevo se compara con ese (o con el que se pase en `--anterior`) y suma la sección "Cambios desde el inventario anterior": repos nuevos o que ya no están, tests ganados o perdidos por capa, cambios en el CI y en lo que corre, alertas nuevas y resueltas. Las alertas se comparan por su clave (por ejemplo, el archivo de un secreto), así que mover una línea no cuenta como alerta nueva. Con `--sin-comparar` no compara. Sirve para repetirlo cada semana y ver cómo avanza la cobertura.

**¿Ya hay automatización?:** en la sección 1, una tabla dice por repo (y por proyecto) si ya tiene proyecto de tests y con qué framework, si deja reporte JUnit XML o TRX (lo que lee `sdd verify`) y qué hacer: usar ese proyecto o copiar un stack de `automation/`. Señala también los repos que son solo de tests (por ejemplo, un repo de E2E aparte). Si hay tests pero no se encuentra el reporte, va a las alertas.

**Para arrancar:** la sección 7 trae, por repo (y por proyecto en un monorepo), los comandos del kit: donde no hay automatización, copiar el stack sugerido de `automation/` junto con `contracts/` a `<repo>/qa/`, crear el `.env` desde `.env.example`, crear `.specify/qa-config.json` con las carpetas de ese stack (`qa_check.py config --init`), instalar la extensión `sdd` y crear la primera historia de `manual/`. Donde ya hay automatización, el comando de configuración queda con la carpeta a completar. Si la app es Express, NestJS, Fastify, ASP.NET Core, Spring Boot, FastAPI, Flask o Django y no tiene tests de componente, señala la plantilla de [automation/componente](../automation/componente/) de su framework. Si es una app mobile (React Native, Expo, Ionic, Capacitor, o código Swift o Dart) sin Appium, señala [automation/funcional/mobile-appium](../automation/funcional/mobile-appium/). Usan `$QA_KIT_HOME`. Qué hacer primero lo decide QA (o `/qa-onboard`).

## 2. Comando de IA `/qa-onboard`

[commands/qa-onboard.md](commands/qa-onboard.md) corre el script, lee los archivos clave y completa las secciones de criterio: arquitectura e integraciones, entornos, zonas de riesgo, plan inicial de QA y preguntas para el equipo.

Instalación para Claude Code: copiar el archivo a `~/.claude/commands/` (para todos los proyectos) o a `.claude/commands/` del proyecto. Para que encuentre el script, definir la variable `QA_KIT_HOME` con la ruta del kit. Uso: `/qa-onboard ~/empresa/repos`.

Tests: `python -m unittest discover -s onboarding/tests` (desde la raíz del kit). Incluyen tests de coherencia: las secciones, campos del inventario y opciones que nombra `/qa-onboard` tienen que existir en el script.

Estado: funcional.
