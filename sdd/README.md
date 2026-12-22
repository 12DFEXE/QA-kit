# sdd — Extensión de QA para GitHub Spec Kit

Suma 4 etapas de QA al flujo de Spec-Driven Development (`specify` → `plan` → `tasks` → `implement`).
Todo lo que genera queda en `specs/<feature>/qa/`.

| Comando | Cuándo (hook) | Qué produce |
|---|---|---|
| `/speckit-qa-impact` | después de `specify` (opcional) | `qa/strategy.md`: impacto, enfoque por capa y **Matriz de escenarios** (ID + capa única + requisitos) |
| `/speckit-qa-bdd` | después de `plan` (opcional) | `qa/features/US<n>-*.feature` con `@US<n>-S<nn> @<capa> @FR-###` |
| `/speckit-qa-gate` | antes de `implement` (**obligatorio**) | `qa/gate.md`: APROBADO o BLOQUEADO |
| `/speckit-qa-verify` | después de `implement` (opcional) | `qa/verify.md`: estado de cada escenario según tests y resultados |

## Instalación en un proyecto Spec Kit

```bash
specify extension add --dev <ruta-al-kit>/sdd
specify extension list          # debe mostrar "QA Kit" con 4 comandos y 4 hooks
```

Requiere Spec Kit 1.5+ (probada con `specify` 1.5.1) y Python 3.10+. Para quitarla: `specify extension remove qa`.

## Validador determinístico (`scripts/qa_check.py`)

Sin dependencias. Lo usan `bdd`, `gate` y `verify`, y también se puede usar solo o en CI:

```bash
# Reglas del kit: 1 ID único y 1 capa por escenario, coherentes con la Test Strategy, y todo FR-### cubierto
python scripts/qa_check.py lint --qa-dir specs/001-x/qa --spec specs/001-x/spec.md

# Estado por escenario: dónde está automatizado y qué resultado tuvo (JUnit XML o TRX)
python scripts/qa_check.py verify --qa-dir specs/001-x/qa --tests tests/ --results reports/junit.xml --strict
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

Códigos de salida: `0` OK · `1` errores (o, en `verify`, fallas; con `--strict` también sin automatizar o sin resultado) · `2` rutas inexistentes.
`--json` para integrarlo con otras herramientas y `--out archivo.md` para guardar el resultado.

## Ejemplo

[examples/001-demo](examples/001-demo) es una historia completa (spec + strategy + features) con los mismos escenarios que las plantillas de [automation/](../automation/). Para probar:

```bash
python scripts/qa_check.py lint --qa-dir examples/001-demo/qa --spec examples/001-demo/spec.md
python scripts/qa_check.py verify --qa-dir examples/001-demo/qa \
  --tests ../automation/typescript-playwright/tests --results ../automation/typescript-playwright/reports/junit.xml
```

Tests del validador y de la coherencia de la extensión (manifiesto, comandos, hooks y rutas): `python -m unittest discover -s sdd/tests` (desde la raíz del kit).

Estado: funcional.
