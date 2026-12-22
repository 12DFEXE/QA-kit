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
```

- `check` sale con código 1 si hay errores, así que también sirve en CI. Además de IDs, capas y referencias, revisa:
  - fechas `AAAA-MM-DD` y no futuras (M014, M015), evidencia que exista en `evidencia/` (M016) y, si la tabla tiene esas columnas, versión (M017) y quién ejecutó (M018);
  - bugs Verificados o Cerrados cuyo caso sigue fallando, sin re-test (M023);
  - credenciales escritas en los archivos o en la evidencia de texto, sin mostrar el valor (M030);
  - el veredicto final: aviso si la ejecución terminó y no está escrito (M040), error si es más permisivo que el sugerido sin una línea `Aceptado por:` (M041);
  - las sesiones exploratorias: fecha, duración (M061), que tengan hallazgos (M062) y que cada hallazgo tenga un tipo válido (M063) y un destino: un bug que exista (M064), un ID propuesto para un escenario nuevo (M065) o la pregunta o el motivo (M066);
  - con `--features`, que los casos coincidan con `sdd`: escenarios sin caso (M050), casos que ya no están (M051), capa (M052), prioridad (M053) y título (M054).
- **Ciclos:** la columna Ciclo agrupa las ejecuciones (`R1`, `Regresión 1.2`). `report` usa la última ejecución de cada caso y, si hay ciclos, agrega un resumen por ciclo y una tabla que compara cada caso entre ciclos; `report --ciclo R2` calcula métricas y veredicto solo con ese ciclo.
- **Exploratoria:** `report` resume sesiones, minutos y hallazgos por tipo, y lista los escenarios propuestos para sumarlos a la Test Strategy de `sdd`.
- `sync` aplica lo que define `sdd` (ID, título, capa y prioridad) y agrega los escenarios nuevos. No toca ejecuciones ni bugs, y conserva las precondiciones, los pasos y el resultado esperado que escribió QA (con `--pasos` también los trae del `.feature`). Los casos que ya no están en `sdd` se conservan y se avisan.
- `report` sugiere un veredicto: **NO APTO** si hay un bug Crítico o Alto abierto, o un caso de prioridad Alta que falla o está bloqueado. **APTO CON RIESGOS** si queda algo fallado, bloqueado, sin ejecutar o con bugs abiertos. **APTO** en el resto de los casos. La decisión final la escribe QA en "Veredicto final".
- **Con sdd:** `qa_check.py verify|trace|report --manual historias/US12-...` suma esta ejecución (y los bugs de `04-bugs.md`) al estado de los escenarios de la feature, cuando no hay resultado automático. Es la misma regla de veredicto: un test del kit verifica que las dos coincidan.
- `historias/` se crea al lado de `scripts/`. Con `--root` se puede crear en otra carpeta, por ejemplo dentro del repo del proyecto.

Ejemplo completo: [examples/US1-demo-de-posts-y-elementos](examples/US1-demo-de-posts-y-elementos).
Tests: `python -m unittest discover -s manual/tests` (desde la raíz del kit).

Estado: funcional.
