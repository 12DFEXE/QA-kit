# performance/k6

Plantilla de pruebas de **performance** (capa `perf`) con [k6](https://k6.io): carga concurrente contra la API, con el umbral
del escenario como condición de pasa o falla. Sirve para cualquier proyecto, sin importar el lenguaje del equipo: los scripts son JavaScript y k6 es un solo binario.

**Requisitos:** k6 1.x o 2.x ([instalación](https://grafana.com/docs/k6/latest/set-up/install-k6/)). No usa Node ni dependencias.

**Antes de correr:** levantar [demo-app](../../soporte/demo-app/) y definir `QA_USER` / `QA_PASSWORD` (las mismas que la demo-app). Correr desde esta carpeta y crear antes `reports/`, donde se escribe el reporte (k6 no crea carpetas).

```bash
mkdir -p reports                                           # una vez
k6 run tests/perf/US1-S08_consulta_post.js                 # un escenario
for f in tests/perf/*.js; do k6 run "$f"; done              # todos
VUS=5 DURATION=10s k6 run tests/perf/US1-S08_consulta_post.js   # menos carga (el umbral no cambia)
```

**Un escenario por script:** `tests/perf/US<n>-S<nn>_<nombre>.js`, con el ID en el nombre del archivo y en `SCENARIO`. Cada pedido medido lleva el tag `scenario_id`; los de preparación (login, crear y borrar datos) llevan `fase: setup` y no cuentan para el umbral.

**Umbrales:** `thresholdsFor(id, {...})` (en `lib/report.js`) arma los del escenario, por ejemplo `http_req_duration: ['p(95)<500']` y `http_req_failed: ['rate<0.01']`, y siempre suma dos:
- `http_reqs count>0`: si no hubo pedidos medidos (por ejemplo, porque falló el login), el escenario **falla**. Sin esto, k6 da por cumplido un umbral sin datos.
- `checks rate>0.99`: las respuestas tienen que ser correctas, no solo rápidas.

El umbral sale de la Test Strategy (la regla E023 de `sdd` exige que el escenario `perf` lo diga con un número). `VUS` y `DURATION` solo cambian cuánta carga se aplica.

**Autenticación y datos:** `setup()` hace login una sola vez y crea con datos únicos lo que el escenario necesita; `teardown()` lo borra, pase o falle (`lib/api.js`). El token y la clave no se imprimen.

**Configuración:** copiar `.env.example` a `.env` (o `.env.<TEST_ENV>`) y completar `QA_USER` / `QA_PASSWORD`; las variables de entorno tienen prioridad (`lib/config.js`). Los `.env` no se versionan.

**Reportes:** `reports/junit-<ID>.xml`, uno por escenario, con `<property name="scenario" value="US<n>-S<nn>"/>` y el valor medido de cada umbral. Es lo que lee `sdd verify`:

```bash
python ../../sdd/scripts/qa_check.py verify --qa-dir <qa/> --tests tests --results reports/junit-*.xml --capas perf
```

**El umbral vale para el entorno donde se mide.** 500 ms contra la demo-app local no dice nada de producción: medí en un entorno parecido al real y anotá en la Strategy (sección Entornos y datos) dónde y con cuánta carga.

Estado: funcional. Ejemplo contra la [demo-app](../../soporte/demo-app/) local (`@US1-S08`).
