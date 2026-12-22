# typescript-playwright

Plantilla de automatización en TypeScript con Playwright: capa **API** (request context) y capa **E2E** (navegador).

**Requisitos:** Node 20+.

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

**Configuración:** `UI_BASE_URL`, `API_BASE_URL` y `HEADLESS=false` (para ver el navegador). Los secretos van en variables de entorno, nunca en el repo.

**Reportes:** `reports/html` y `reports/junit.xml`.

Estado: funcional. Ejemplos contra una demo pública (the-internet.herokuapp.com y jsonplaceholder.typicode.com).
