# seguridad/zap

Plantilla de **escaneo pasivo de seguridad (DAST)** con [ZAP](https://www.zaproxy.org), para cualquier lenguaje.
ZAP recorre la aplicación desplegada (spider y pedidos a la API) y analiza las respuestas: cabeceras de seguridad, cookies, formularios sin protección CSRF, datos expuestos. **Es pasivo: no envía ataques**, así que se puede correr contra un entorno compartido.

Seguridad es un **tipo** de prueba, no una capa: el escenario va en la Matriz con su capa (`e2e`, porque mira el sistema desplegado de punta a punta) y en el `.feature` lleva `@seguridad @dast`. Los casos de seguridad funcionales (sin token, token inválido, área privada sin sesión) no van acá: van en el stack del equipo, en su capa, con `@seguridad`.

**Requisitos:** Python 3.10+ (sin dependencias) y uno de estos dos:
- **ZAP instalado** (2.14+): `run.py` lo busca en `ZAP_HOME` o en el PATH.
- **Docker:** usa la imagen `ghcr.io/zaproxy/zaproxy:stable` (configurable con `ZAP_IMAGE`). Es lo que corre el CI.

```bash
python run.py                                      # todos los planes de plans/
python run.py plans/US2-S05_escaneo_pasivo.yaml    # uno
ZAP_MODE=docker python run.py                      # forzar Docker
python -m unittest discover -s tests               # tests del conversor
```

**Antes de correr:** levantar [demo-app](../../soporte/demo-app/) (o definir `ZAP_TARGET` con la URL del entorno). El escaneo no inicia sesión: revisa lo que ve un visitante. No necesita credenciales.

**Un escenario por plan:** `plans/US<n>-S<nn>_<nombre>.yaml`, un plan del Automation Framework de ZAP que deja `reports/zap-<ID>.json`. El mismo plan corre con el ZAP instalado y con Docker.

**Umbral:** en `umbrales.json`, el riesgo desde el que falla cada escenario (`Alto` por defecto; `Medio`, `Bajo` o `Informativo` para ser más estricto). El conversor (`zap_to_junit.py`) hace fallar el escenario si hay alguna alerta de ese riesgo o mayor, o si **el escaneo no recorrió ninguna URL** (por ejemplo, porque la aplicación no estaba levantada). Antes de cada corrida borra el reporte y el JUnit anteriores: un resultado viejo nunca pasa por uno nuevo.

**Con un ZAP que ya tenés:** el conversor sirve solo, con cualquier reporte en formato `traditional-json`, si el archivo se llama `zap-<ID>.json`:

```bash
python zap_to_junit.py zap-US2-S05.json --umbrales umbrales.json --out-dir reports
```

**Qué pasa al JUnit:** el nombre de cada alerta, su riesgo, cuántas veces apareció y la ruta de un ejemplo, sin query string. La evidencia (respuestas, cabeceras) queda solo en `reports/zap-<ID>.json`. El reporte completo de ZAP puede tener datos de la aplicación: no lo publiques fuera del equipo.

**Reportes:** `reports/<plan>.log` (log de ZAP), `reports/zap-<ID>.json` (reporte de ZAP) y `reports/junit-<ID>.xml` (lo que lee `sdd verify`):

```bash
python ../../sdd/scripts/qa_check.py verify --qa-dir <qa/> --tests plans --results reports/junit-*.xml --etiqueta dast
```

**En la demo-app** el escaneo encuentra alertas de riesgo Medio a propósito (faltan las cabeceras CSP y anti-clickjacking, y el formulario de login no tiene token CSRF): con el umbral `Alto` el escenario pasa, y con `Medio` falla. Sirve para ver cómo cambia el resultado según el umbral que fije la Strategy.

**Un escaneo activo** (que sí envía ataques) se agrega como otro plan con un job `activeScan`, solo contra un entorno propio y con permiso del equipo. El plan del kit es pasivo y un test lo controla.

Estado: funcional. Ejemplo contra la [demo-app](../../soporte/demo-app/) local (`@US2-S05`).
