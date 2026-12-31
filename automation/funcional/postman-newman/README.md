# postman-newman — Tests de API como colección de Postman

Los escenarios de API del ejemplo de `sdd` (US1, US2 y US3) escritos como una **colección de Postman**, que se usa de dos formas:

- **A mano**, desde Postman (la app o la extensión de VS Code): importás la colección y mandás cada pedido.
- **Automática**, con **Newman** (la herramienta de línea de comandos de Postman): `npm test` corre toda la colección y deja `reports/junit.xml`, que lee `sdd verify`. Así la puede correr Jenkins o cualquier CI.

Sirve cuando el equipo ya trabaja con Postman. Si no, los tests de API de los stacks de código ([typescript-playwright](../typescript-playwright/), [python-pytest](../python-pytest/), etc.) hacen lo mismo.

## Uso

Requiere Node.js 18 o superior.

```bash
npm ci
cp .env.example .env        # API_BASE_URL, QA_USER y QA_PASSWORD (el .env no se sube a git)
npm test                    # toda la colección → reports/junit.xml
node run.js "US3 · Gestión de posts por API"   # una sola carpeta de la colección
```

Contra la demo-app del kit: `node ../../soporte/demo-app/server.js` en otra terminal, con las mismas `QA_USER` y `QA_PASSWORD`.

## Cómo está armada

- **`collection/qa-kit-demo.postman_collection.json`**: una carpeta por historia y un pedido por escenario. **Cada pedido empieza con el ID** (`US3-S04 borrar un post sin token…`) y sus validaciones están en la pestaña *Tests* de Postman, con el ID en el nombre de cada `pm.test`. Así el ID llega al `junit.xml`.
- **Login una vez por corrida:** el script *Pre-request* de la colección inicia sesión si todavía no hay token y lo guarda en una variable de la colección. Los pedidos heredan `Authorization: Bearer {{token}}`; los que prueban el acceso sin token usan *No Auth*.
- **Datos únicos y limpieza:** los escenarios que necesitan un post lo crean en su *Pre-request* (`pm.sendRequest`) y lo borran al final de sus *Tests*.
- **Contratos:** `run.js` pasa los esquemas de [../contracts](../contracts/) como variables (`schema_post`, `schema_error`) y los *Tests* validan con `qa.assertContract('post', …)`. Es el mismo archivo que usan los otros stacks.
- **`run.js`**: lee la configuración (variables de entorno → `.env.<TEST_ENV>` → `.env`), revisa que cada pedido empiece con un ID, borra el reporte anterior y corre Newman. Sale con 1 si falla alguna validación o si no se ejecutó ningún pedido.

## Credenciales

- La URL, el usuario y la clave **nunca** se escriben en la colección: son variables (`{{baseUrl}}`, `{{qaUser}}`, `{{qaPassword}}`).
- Newman las recibe en memoria desde `run.js`, no por la línea de comandos.
- **En Postman**, cargalas en un *Environment* propio. El entorno se queda en tu Postman o fuera del repo: `*.postman_environment.json` está en el `.gitignore`.
- Al exportar la colección, revisá que no tenga valores en las variables `token` o `qaPassword`. `manual/` marca error (M030) si una colección trae credenciales escritas.

## Para tu propia API

Exportá tu colección como v2.1 y ponela en `collection/`. Cada pedido tiene que empezar con el ID del escenario de la Test Strategy y validar con `pm.test('US<n>-S<nn> …', …)`. Después, `npm test` y `sdd verify --capas api --tests collection --results reports/junit.xml`.

Estado: funcional.
