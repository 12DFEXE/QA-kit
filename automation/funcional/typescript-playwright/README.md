# typescript-playwright

Plantilla de automatización en TypeScript con Playwright: capa **API** (request context) y capa **E2E** (navegador).

**Requisitos:** Node 20+.

**Antes de correr:** levantar [demo-app](../../soporte/demo-app/) y definir `QA_USER` / `QA_PASSWORD` (las mismas que la demo-app).

```bash
npm install
npm run setup                 # descarga Chromium para Playwright (una vez)
npm test                      # toda la suite
npm run test:api              # solo capa API
npm run test:e2e              # solo capa E2E
npm run test:id -- @US1-S03   # un escenario por ID
npm run report                # abre el reporte HTML
```

**Estructura:** `src/config` (variables de entorno), `src/api` (clientes de API), `src/pages` (page objects), `tests/api` y `tests/e2e` (un proyecto de Playwright por capa).

**Nuevo test:** importar `test` y `expect` desde `src/fixtures` (no desde `@playwright/test`) y escribir `test('@US<n>-S<nn> descripción', { tag: '@api' }, async ({ posts }) => ...)` en la carpeta de su capa. Los page objects y clientes llegan como fixtures.

**Regla del kit:** `src/fixtures.ts` hace fallar cualquier test cuyo título no empiece con un único ID, que no tenga exactamente una capa o cuya capa no coincida con su carpeta.

**Evidencia al fallar:** captura y trace (`npx playwright show-trace`) en `reports/artifacts`. En API, el trace incluye el request y la response.

**Configuración:** copiar `.env.example` a `.env` (o `.env.<TEST_ENV>`) y completar `QA_USER` / `QA_PASSWORD`; las variables de entorno tienen prioridad. Ver [automation/README](../../README.md#configuración-por-entorno). Los `.env` no se versionan.

**Autenticación:** el proyecto `setup` (`tests/setup/session.setup.ts`) hace login una vez y guarda la sesión en `reports/.auth/session.json`, que usan los E2E. La capa API recibe el token por la fixture de worker `apiToken` (fixtures `posts` con token y `anonymousPosts` sin token). Ojo: el trace de un test de login fallido contiene el body del request; no compartas traces de entornos reales.

**Datos y contratos:** la fixture `postData` crea posts únicos por API y los borra al terminar (`src/data/post-data.ts`, builder `newPost()`). `assertContract('post', body)` valida contra `../contracts` con ajv (`src/contracts/contract.ts`).

**Reportes:** `reports/html` y `reports/junit.xml`.

Estado: funcional. Ejemplos contra la [demo-app](../../soporte/demo-app/) local.
