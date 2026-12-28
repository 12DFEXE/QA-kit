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

## Configuración del proyecto (`.specify/qa-config.json`)

Conecta `sdd` con el proyecto de tests: dónde se escribe el test de cada capa, qué guía seguir, dónde quedan los resultados y cómo se corre la suite. Con ella, `tasks` escribe tareas completas ("Automatizar @US1-S02 (api) en `qa/python-pytest/tests/api`, siguiendo `qa/python-pytest/README.md`…"), `verify`, `trace` y `report` toman las rutas sin que se las pasen, y `lint` (y por lo tanto el gate) avisa si una capa que se automatiza no tiene carpeta.

```bash
# después de copiar un stack de automation/ (una vez por stack; se pueden sumar varios)
python scripts/qa_check.py config --root <repo> --init --stack funcional/python-pytest --dir qa/python-pytest
python scripts/qa_check.py config --root <repo> --init --stack seguridad/zap --dir qa/zap
# con un proyecto de tests que ya existe: crea la configuración con rutas a completar
python scripts/qa_check.py config --root <repo> --init --dir tests
# ver qué quedó y validarla (con --qa-dir, también que cada capa de esa feature tenga carpeta)
python scripts/qa_check.py config --root <repo> --qa-dir specs/001-x/qa
```

`--stack` es la carpeta de la plantilla dentro de `automation/` (`funcional/python-pytest`, `componente/node-test`, `performance/k6`, `seguridad/zap`…). También acepta solo el nombre (`python-pytest`, `k6`, `zap`) y los nombres anteriores a la reorganización (`k6-perf`, `zap-security`, `component/node-test`).

```json
{
  "carpetas":   {"api": "qa/python-pytest/tests/api", "e2e": "qa/python-pytest/tests/e2e"},
  "etiquetas":  {"dast": "qa/zap/plans"},
  "guias":      {"api": "qa/python-pytest/README.md", "e2e": "qa/python-pytest/README.md", "@dast": "qa/zap/README.md"},
  "resultados": ["qa/python-pytest/reports/junit.xml", "qa/zap/reports/junit-*.xml"],
  "comandos":   ["cd \"qa/python-pytest\" && uv run pytest", "cd \"qa/zap\" && python run.py"],
  "manual":     "qa/manual"
}
```

Las rutas son relativas a la raíz del proyecto y pueden apuntar fuera de él (por ejemplo, `../reservas-e2e/tests/api` si los tests viven en otro repo clonado al lado). Una etiqueta en `etiquetas` manda sobre la capa. Se busca desde la carpeta `qa/` de la feature hacia arriba hasta la raíz del repo; `--config` usa otra y `--sin-config` la ignora. No lleva credenciales.

| Código | Regla |
|---|---|
| C001 | El archivo es un JSON válido |
| C002 | Solo claves conocidas (`carpetas`, `etiquetas`, `guias`, `resultados`, `comandos`, `manual`; las que empiezan con `_` son comentarios) |
| C003 | Las capas de `carpetas` existen |
| C004 | Las carpetas, guías y la carpeta de manual existen (advertencia) |
| C005 | No quedan textos `<...>` sin completar |
| C006 | Hay resultados configurados (advertencia) |
| W040 | (en `lint`) cada capa que se automatiza en la feature tiene carpeta |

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

# Hallazgos de testabilidad de la spec (R001–R007): informativo, siempre sale 0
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
| W022 | Si el Impacto tiene un riesgo Alto de seguridad (login, sesión, permisos, datos personales, pagos), hay al menos un escenario `@seguridad` |

La capa `api` acepta el sinónimo `integracion` (`@integracion` en el `.feature`, `integracion` en la Matriz o en `carpetas` de la configuración): es la misma capa, y `@api @integracion` juntas no cuentan como dos.

**Mobile** tampoco es una capa: un recorrido en el celular es `e2e` y lleva además `@mobile`. Con `.specify/qa-config.json` (`--stack funcional/mobile-appium`) esos escenarios van a su proyecto, y `verify --etiqueta mobile` / `--sin-etiqueta mobile` separa el job del emulador del de la web.

Seguridad es un **tipo** de prueba, no una capa: el escenario lleva su capa (`api`, `e2e`…) y además la etiqueta `@seguridad`; `report` los cuenta aparte. Un escaneo DAST lleva también `@dast` y lo corre [automation/seguridad/zap](../automation/seguridad/zap/).

`verify --etiqueta dast` verifica solo los escenarios con esa etiqueta y `--sin-etiqueta dast` los excluye: así un job de CI verifica lo que él corre (el stack excluye `@dast`, el job del escáner verifica solo `@dast`), igual que `--capas`.

Advertencias de `verify`: `W030`/`W032`/`W033` un ID en tests, resultados o ejecución manual que no existe como escenario; `W031` test en una carpeta de otra capa.

Códigos de salida: `0` OK · `1` errores (o, en `verify`, fallas; con `--strict` también sin automatizar o sin resultado) · `2` rutas inexistentes.
`--json` para integrarlo con otras herramientas y `--out archivo.md` para guardar el resultado.

## Ejemplo

[examples/001-demo](examples/001-demo) es una historia completa (spec, revisión, strategy, features, trazabilidad y reporte de cierre) con los mismos escenarios que las plantillas de [automation/](../automation/). Para probar:

```bash
python scripts/qa_check.py lint --qa-dir examples/001-demo/qa --spec examples/001-demo/spec.md
python scripts/qa_check.py verify --qa-dir examples/001-demo/qa \
  --tests ../automation/funcional/typescript-playwright/tests --results ../automation/funcional/typescript-playwright/reports/junit.xml
```

Tests del validador y de la coherencia de la extensión (manifiesto, comandos, hooks y rutas): `python -m unittest discover -s sdd/tests` (desde la raíz del kit).

Estado: funcional.
