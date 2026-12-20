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

**Nuevo test:** `test('@US<n>-S<nn> descripción', { tag: '@api' }, ...)` dentro de la carpeta de su capa. El ID va en el título para que aparezca en el reporte JUnit, que lee `sdd verify`.

**Configuración:** `UI_BASE_URL`, `API_BASE_URL` y `HEADLESS=false` (para ver el navegador). Los secretos van en variables de entorno, nunca en el repo.

**Reportes:** `reports/html` y `reports/junit.xml`.

Estado: funcional. Ejemplos contra una demo pública (the-internet.herokuapp.com y jsonplaceholder.typicode.com).
