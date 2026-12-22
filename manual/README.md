# manual — Workspace de prueba manual

Una carpeta por historia con las 5 partes de la prueba manual y un script que las valida y arma el reporte.

```
historias/US12-login-con-2fa/
├── 01-analisis.md     alcance, criterios de aceptación, riesgos, entorno y datos, preguntas
├── 02-casos.md        un caso por escenario: ID US<n>-S<nn>, una capa, prioridad, pasos, resultado esperado
├── 03-ejecucion.md    una fila por ejecución (la última de cada caso es la que cuenta)
├── 04-bugs.md         índice de bugs + plantilla de detalle
├── 05-reporte.md      métricas (las escribe el script) + resumen y veredicto (los escribe QA)
└── evidencia/         capturas, videos y logs
```

## Uso

Requiere Python 3.10+. No tiene dependencias.

```bash
python scripts/qa_manual.py new US12 "Login con 2FA"                    # crea historias/US12-login-con-2fa/
python scripts/qa_manual.py new US1 "Demo" --features ../specs/001-x/qa  # carga los casos desde los .feature de sdd
python scripts/qa_manual.py check  historias/US12-login-con-2fa          # valida IDs, capas, ejecuciones y bugs
python scripts/qa_manual.py report historias/US12-login-con-2fa          # actualiza las métricas de 05-reporte.md
```

- `check` sale con código 1 si hay errores, así que también sirve en CI.
- `report` sugiere un veredicto: **NO APTO** si hay un bug Crítico o Alto abierto, o un caso de prioridad Alta que falla o está bloqueado. **APTO CON RIESGOS** si queda algo fallado, bloqueado, sin ejecutar o con bugs abiertos. **APTO** en el resto de los casos. La decisión final la escribe QA en "Veredicto final".
- **Con sdd:** `qa_check.py verify|trace|report --manual historias/US12-...` suma esta ejecución (y los bugs de `04-bugs.md`) al estado de los escenarios de la feature, cuando no hay resultado automático. Es la misma regla de veredicto: un test del kit verifica que las dos coincidan.
- `historias/` se crea al lado de `scripts/`. Con `--root` se puede crear en otra carpeta, por ejemplo dentro del repo del proyecto.

Ejemplo completo: [examples/US1-demo-de-posts-y-elementos](examples/US1-demo-de-posts-y-elementos).
Tests: `python -m unittest discover -s manual/tests` (desde la raíz del kit).

Estado: funcional.
