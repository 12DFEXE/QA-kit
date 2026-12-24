# sdd — Extensión de QA para GitHub Spec Kit

Suma las etapas de QA al flujo de Spec-Driven Development. Todo lo que genera queda en `specs/<feature>/qa/`.

```
specify → review → clarify → impact → plan → bdd → tasks → tasks QA → gate → implement → verify → report
```

| # | Etapa de QA | Comando | Cuándo (hook) | Qué produce |
|---|---|---|---|---|
| 1 | Revisión de requisitos | `/speckit-qa-review` | después de `specify` (opcional) | `qa/review.md`: hallazgos de testabilidad y preguntas para `clarify` |
| 2 | Impacto, estrategia y plan | `/speckit-qa-impact` | antes de `plan` (opcional) | `qa/strategy.md`: impacto, enfoque por capa, **Matriz de escenarios** (ID + capa única + requisitos + prioridad), entornos y criterios de salida |
| 3 | Diseño de casos | `/speckit-qa-bdd` | después de `plan` (opcional) | `qa/features/US<n>-*.feature` con `@US<n>-S<nn> @<capa> @FR-###` |
| 4 | Tareas de automatización | `/speckit-qa-tasks` | después de `tasks` (opcional) | Una tarea por escenario al final de `tasks.md`, sin duplicar |
| 5 | Gate | `/speckit-qa-gate` | antes de `implement` (**obligatorio**) | `qa/gate.md`: APROBADO o BLOQUEADO |
| 6 | Verificación | `/speckit-qa-verify` | después de `implement` (opcional) | `qa/verify.md`: estado de cada escenario según tests, resultados y ejecución manual · `qa/trace.md`: requisito → escenarios → estado |
| 7 | Cierre | `/speckit-qa-report` | a demanda | `qa/report.md`: APTO, APTO CON RIESGOS o NO APTO, con motivos y criterios de salida |

El veredicto de `report` usa la misma regla que [manual/](../manual/): **NO APTO** si hay un bug Crítico o Alto abierto o falla un escenario de prioridad Alta; **APTO CON RIESGOS** ante cualquier otra falla, escenario sin ejecutar o bug abierto; **APTO** si todo pasa.

## Instalación en un proyecto Spec Kit

```bash
specify extension add --dev <ruta-al-kit>/sdd
specify extension list          # debe mostrar "QA Kit" con 7 comandos y 6 hooks
```

Requiere Spec Kit 1.5+ (probada con `specify` 1.5.1) y Python 3.10+. Para quitarla: `specify extension remove qa`.

## Validador determinístico (`scripts/qa_check.py`)

Sin dependencias. Lo usan los comandos para todo lo que se puede calcular sin criterio, y también se puede usar solo o en CI:

```bash
# Reglas del kit: 1 ID único y 1 capa por escenario, coherentes con la Test Strategy, y todo FR-### cubierto
python scripts/qa_check.py lint --qa-dir specs/001-x/qa --spec specs/001-x/spec.md

# Estado por escenario: dónde está automatizado y qué resultado tuvo (JUnit XML o TRX)
python scripts/qa_check.py verify --qa-dir specs/001-x/qa --tests tests/ --results reports/junit.xml --strict

# Solo algunas capas, cuando cada suite corre en un job aparte (p. ej. performance)
python scripts/qa_check.py verify --qa-dir specs/001-x/qa --tests perf/ --results reports/junit-*.xml --capas perf

# Sumar la ejecución manual registrada en manual/ (vale si no hay resultado automático o el test se omitió)
python scripts/qa_check.py verify --qa-dir specs/001-x/qa --results reports/junit.xml --manual ../manual/historias/US1-x

# Matriz de trazabilidad por requisito: sale 1 si algún requisito falla o no tiene escenarios (--strict: también sin verificar)
python scripts/qa_check.py trace --qa-dir specs/001-x/qa --spec specs/001-x/spec.md --results reports/junit.xml --manual ../manual/historias/US1-x --out specs/001-x/qa/trace.md

# Hallazgos de testabilidad de la spec (R001–R006): informativo, siempre sale 0
python scripts/qa_check.py review --spec specs/001-x/spec.md

# Tareas de QA que faltan en tasks.md (con --write las agrega)
python scripts/qa_check.py tasks --qa-dir specs/001-x/qa --tasks-file specs/001-x/tasks.md --write

# Veredicto de cierre: sale 1 si es NO APTO (con --strict, también si es APTO CON RIESGOS)
# Con --manual suma también la ejecución y los bugs (04-bugs.md) de esas carpetas
python scripts/qa_check.py report --qa-dir specs/001-x/qa --tests tests/ --results reports/junit.xml --bugs bugs.md --manual ../manual/historias/US1-x
```

Reglas de `lint` (todas son errores salvo las `W`):

| Código | Regla |
|---|---|
| E000 | Hay al menos un `.feature` con escenarios |
| E001–E006 | Cada escenario tiene un único ID `@US<n>-S<nn>` con formato válido, no repetido, y una única capa |
| E010–E013 | La Matriz existe; cada escenario está en ella con la misma capa, y cada fila de la Matriz tiene escenario |
| E014 | Prioridad `Alta`, `Media` o `Baja` |
| E015 | El `US<n>` del ID existe como `User Story <n>` en spec.md (W021 si la spec no declara historias) |
| E016 | La Test Strategy no conserva textos `<...>` de la plantilla |
| E020 | Cada `FR-###` de spec.md está cubierto por un escenario de un `.feature` (W020 si la spec no tiene requisitos) |
| E021 | Los `@FR-###` de los escenarios existen en spec.md |
| E022 | Los requisitos de cada escenario coinciden con la columna Requisitos de la Matriz |
| E023 | Un escenario `perf` dice su umbral con un número y su unidad (`500 ms`, `1 %`, `20 usuarios`) |

Advertencias de `verify`: `W030`/`W032`/`W033` un ID en tests, resultados o ejecución manual que no existe como escenario; `W031` test en una carpeta de otra capa.

Códigos de salida: `0` OK · `1` errores (o, en `verify`, fallas; con `--strict` también sin automatizar o sin resultado) · `2` rutas inexistentes.
`--json` para integrarlo con otras herramientas y `--out archivo.md` para guardar el resultado.

## Ejemplo

[examples/001-demo](examples/001-demo) es una historia completa (spec, revisión, strategy, features, trazabilidad y reporte de cierre) con los mismos escenarios que las plantillas de [automation/](../automation/). Para probar:

```bash
python scripts/qa_check.py lint --qa-dir examples/001-demo/qa --spec examples/001-demo/spec.md
python scripts/qa_check.py verify --qa-dir examples/001-demo/qa \
  --tests ../automation/typescript-playwright/tests --results ../automation/typescript-playwright/reports/junit.xml
```

Tests del validador y de la coherencia de la extensión (manifiesto, comandos, hooks y rutas): `python -m unittest discover -s sdd/tests` (desde la raíz del kit).

Estado: funcional.
