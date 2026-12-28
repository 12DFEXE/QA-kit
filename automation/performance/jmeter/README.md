# performance/jmeter

Plantilla de pruebas de **performance** (capa `perf`) con [Apache JMeter](https://jmeter.apache.org), para equipos que ya usan JMeter o lo prefieren a [k6](../k6/).
JMeter no deja JUnit XML: este stack trae un **conversor** (`jtl_to_junit.py`) que lee sus resultados (`.jtl`) y escribe un reporte por escenario, que es lo que lee `sdd verify`.

**Requisitos:** JMeter 5.6+ con Java 17 o superior, y Python 3.10+ para `run.py` y el conversor (sin dependencias).

**Antes de correr:** levantar [demo-app](../../soporte/demo-app/) y definir `QA_USER` / `QA_PASSWORD` (las mismas que la demo-app). Si `jmeter` no está en el PATH, definí `JMETER_HOME`.

```bash
python run.py                                    # todos los planes de plans/
python run.py plans/US1-S08_consulta_post.jmx    # uno
VUS=5 DURATION=10 python run.py                  # menos carga (el umbral no cambia)
python -m unittest discover -s tests             # tests del conversor
```

**Un escenario por plan:** `plans/US<n>-S<nn>_<nombre>.jmx`. Los samplers que se miden llevan el ID en el nombre (`@US1-S08 GET /api/posts/{id}`); los de preparación se llaman `setup: ...` o `teardown: ...`, no llevan ID y no cuentan para el umbral.

**Umbrales:** en `umbrales.json`, uno por escenario, el mismo de la Test Strategy (`p95_ms` y `errores_pct`). El conversor hace fallar el escenario si no cumple el umbral, si **no hubo pedidos medidos** (por ejemplo, porque falló el login) o si un ID medido no tiene umbral.

**Con un JMeter que ya tenés:** el conversor sirve solo, con cualquier plan, siempre que los samplers lleven el ID en el nombre y el `.jtl` tenga encabezado (el formato CSV por defecto lo tiene, y el XML también se lee):

```bash
jmeter -n -t mi-plan.jmx -l resultados.jtl
python jtl_to_junit.py resultados.jtl --umbrales umbrales.json --out-dir reports
```

**Credenciales:** `run.py` lee la configuración como los otros stacks (variables de entorno > `.env.<TEST_ENV>` > `.env`) y le pasa usuario y clave a JMeter en un archivo de propiedades temporal (`-q`) que borra al terminar: nunca van en el plan ni en la línea de comandos. El plan no usa scripts (Groovy), así que funciona con cualquier Java que soporte JMeter.

**Datos:** el grupo `setup` hace login una vez y crea un post con datos únicos; el grupo `teardown` lo borra, pase o falle. Los samplers usan keep-alive, como un cliente real: sin eso, con mucha carga el sistema operativo se queda sin puertos y aparecen errores que no son de la aplicación.

**Reportes:** `reports/<plan>.jtl` (resultados crudos), `reports/<plan>.log` (log de JMeter) y `reports/junit-<ID>.xml` (lo que lee `sdd verify`):

```bash
python ../../sdd/scripts/qa_check.py verify --qa-dir <qa/> --tests plans --results reports/junit-*.xml --capas perf
```

**El umbral vale para el entorno donde se mide:** anotá en la Strategy dónde y con cuánta carga.

Estado: funcional. Ejemplo contra la [demo-app](../../soporte/demo-app/) local (`@US1-S08`, el mismo escenario que [k6](../k6/)).
