# manual — Workspace de prueba manual

Una carpeta por historia con las 6 partes de la prueba manual y un script que las valida y arma el reporte.

```
historias/US12-login-con-2fa/
├── 01-analisis.md     alcance, criterios de aceptación, riesgos, entorno y datos, preguntas
├── 02-casos.md        un caso por escenario: ID US<n>-S<nn>, una capa, prioridad, pasos, resultado esperado
├── 03-ejecucion.md    una fila por ejecución, con ciclo, versión y quién ejecutó (la última de cada caso es la que cuenta)
├── 04-bugs.md         índice de bugs + plantilla de detalle
├── 05-reporte.md      métricas (las escribe el script) + resumen y veredicto (los escribe QA)
├── 06-exploratoria.md sesiones exploratorias: objetivo, tiempo, notas y hallazgos con destino
├── 07-api.http        pedidos de API para probar a mano con REST Client (opcional; o una colección de Postman)
├── .env.example       las variables que lee 07-api.http (el .env no se sube a git)
└── evidencia/         capturas, videos y logs
```

## Uso

Requiere Python 3.10+. No tiene dependencias.

```bash
python scripts/qa_manual.py new US12 "Login con 2FA"                    # crea historias/US12-login-con-2fa/
python scripts/qa_manual.py new US1 "Demo" --features ../specs/001-x/qa  # carga los casos desde los .feature de sdd
python scripts/qa_manual.py check  historias/US12-login-con-2fa          # valida IDs, capas, ejecuciones y bugs
python scripts/qa_manual.py check  historias/US12-login-con-2fa --features ../specs/012-x/qa  # además, compara con los .feature
python scripts/qa_manual.py sync   historias/US12-login-con-2fa --features ../specs/012-x/qa  # trae de sdd los cambios de los escenarios
python scripts/qa_manual.py report historias/US12-login-con-2fa          # actualiza las métricas de 05-reporte.md
python scripts/qa_manual.py report historias/US12-login-con-2fa --ciclo R2  # métricas solo del ciclo R2
python scripts/qa_manual.py report historias/US12-login-con-2fa --html salida/US12.html  # además, el reporte en HTML
python scripts/qa_manual.py summary historias                          # tabla con todas las historias
python scripts/qa_manual.py summary historias --html salida/resumen.html  # el resumen en HTML
```

- `check` sale con código 1 si hay errores, así que también sirve en CI. Además de IDs, capas y referencias, revisa:
  - fechas `AAAA-MM-DD` y no futuras (M014, M015), evidencia que exista en `evidencia/` (M016) y, si la tabla tiene esas columnas, versión (M017) y quién ejecutó (M018);
  - bugs Verificados o Cerrados cuyo caso sigue fallando, sin re-test (M023);
  - credenciales escritas en los archivos o en la evidencia de texto, sin mostrar el valor (M030);
  - el veredicto final: aviso si la ejecución terminó y no está escrito (M040), error si es más permisivo que el sugerido sin una línea `Aceptado por:` (M041);
  - las sesiones exploratorias: fecha, duración (M061), que tengan hallazgos (M062) y que cada hallazgo tenga un tipo válido (M063) y un destino: un bug que exista (M064), un ID propuesto para un escenario nuevo (M065) o la pregunta o el motivo (M066);
  - los pedidos de API de `07-api.http` y de las colecciones de Postman (`*.postman_collection.json`): que cada ID exista en `02-casos.md` (M070), que no haya un entorno de Postman guardado en la carpeta (M071) y que la colección sea un JSON válido (M072). En las colecciones, M030 revisa también los bodies, los scripts y los valores de variables, auth y headers;
  - con `--features`, que los casos coincidan con `sdd`: escenarios sin caso (M050), casos que ya no están (M051), capa (M052), prioridad (M053) y título (M054).
- **Ciclos:** la regresión conviene automatizarla (`@regresion` en el CI); acá se registra solo la parte que todavía se hace a mano. La columna Ciclo agrupa las ejecuciones (`R1`, `Regresión 1.2`). `report` usa la última ejecución de cada caso y, si hay ciclos, agrega un resumen por ciclo y una tabla que compara cada caso entre ciclos; `report --ciclo R2` calcula métricas y veredicto solo con ese ciclo.
- **Exploratoria:** `report` resume sesiones, minutos y hallazgos por tipo, y lista los escenarios propuestos para sumarlos a la Test Strategy de `sdd`.
- `sync` aplica lo que define `sdd` (ID, título, capa y prioridad) y agrega los escenarios nuevos. No toca ejecuciones ni bugs, y conserva las precondiciones, los pasos y el resultado esperado que escribió QA (con `--pasos` también los trae del `.feature`). Los casos que ya no están en `sdd` se conservan y se avisan.
- `report` sugiere un veredicto: **NO APTO** si hay un bug Crítico o Alto abierto, o un caso de prioridad Alta que falla o está bloqueado. **APTO CON RIESGOS** si queda algo fallado, bloqueado, sin ejecutar o con bugs abiertos. **APTO** en el resto de los casos. La decisión final la escribe QA en "Veredicto final".
- **Resumen (`summary`):** una fila por historia de la carpeta (busca las que tienen `02-casos.md`, en cualquier nivel) con casos, resultados, avance, bugs abiertos por severidad, último ciclo y versión, veredicto sugerido y final. No modifica archivos. `--out` lo guarda en markdown, `--json` lo da en JSON y `--strict` sale con 1 si alguna historia queda NO APTO o SIN CASOS (para usarlo como gate de release).
- **HTML para compartir (`--html`):** `report --html` exporta la historia completa (métricas, casos, ciclos, bugs, ejecuciones, exploratoria y el resumen y veredicto que escribió QA) y `summary --html` el resumen. Son un solo archivo, sin librerías ni conexión a internet, con modo claro y oscuro; se abren en cualquier navegador. La evidencia va como enlace relativo al HTML (no se embebe), así que para compartirla hay que mandar también `evidencia/`. Todo el contenido se escapa y solo se aceptan enlaces `http(s)` o relativos. Los textos `<...>` de la plantilla sin completar no se exportan. **No exporta si `check` encuentra credenciales escritas (M030).**
- **Con sdd:** `qa_check.py verify|trace|report --manual historias/US12-...` suma esta ejecución (y los bugs de `04-bugs.md`) al estado de los escenarios de la feature, cuando no hay resultado automático. Es la misma regla de veredicto: un test del kit verifica que las dos coincidan.
- **Probar la API a mano:** `new` crea `07-api.http` cuando la historia tiene casos de API: un login y un pedido por caso, con el ID en el título. Se usa con la extensión **REST Client** de VS Code (el kit la recomienda en `.vscode/extensions.json`): "Send Request" arriba de cada pedido y la respuesta se abre al lado; con "Save Response" la guardás en `evidencia/`. La URL y las credenciales salen del `.env` de la carpeta (`{{$dotenv QA_PASSWORD}}`), así que el archivo se puede subir a git sin secretos. **Con Postman** (la app o su extensión de VS Code): exportá la colección como `07-api.postman_collection.json`, con un pedido por caso que empiece con el ID, y dejá el entorno (URL y token) fuera de la carpeta. Para que esa colección corra sola en el CI, ver [automation/funcional/postman-newman](../automation/funcional/postman-newman/).
- `historias/` se crea al lado de `scripts/`. Con `--root` se puede crear en otra carpeta, por ejemplo dentro del repo del proyecto.

Ejemplo completo: [examples/US1-demo-de-posts-y-elementos](examples/US1-demo-de-posts-y-elementos).
Tests: `python -m unittest discover -s manual/tests` (desde la raíz del kit).

Estado: funcional.
