---
description: "Escribir los escenarios Gherkin de la Matriz, cada uno con su ID @US<n>-S<nn>, su capa y sus requisitos"
---

# QA · Escenarios BDD

## Entrada del usuario

```text
$ARGUMENTS
```

Tené en cuenta la entrada del usuario (si no está vacía): puede pedir solo algunos IDs o un idioma de Gherkin.

## Pasos

1. **Ubicar la feature.** Desde la raíz del repo ejecutá el script de rutas de Spec Kit que exista en el proyecto: `.specify/scripts/powershell/check-prerequisites.ps1 -Json -PathsOnly` o `.specify/scripts/bash/check-prerequisites.sh --json --paths-only`, leé `FEATURE_DIR` y `FEATURE_SPEC`, y definí `QA_DIR = FEATURE_DIR/qa`. Si no existe `QA_DIR/strategy.md`, detenete y pedí correr primero `__SPECKIT_COMMAND_QA_IMPACT__`.
2. **Leer** `strategy.md` (la Matriz de escenarios es la fuente de verdad), `spec.md` y, si existen, `plan.md` y `contracts/`.
3. **Escribir los .feature** en `QA_DIR/features/`, un archivo por User Story: `US<n>-<slug>.feature`.
   - Gherkin en español con `# language: es` en la primera línea (salvo que el equipo pida inglés).
   - Cada escenario lleva en la línea anterior **exactamente**: su ID (`@US<n>-S<nn>`), su capa (`@unit`, `@component`, `@api`, `@e2e` o `@perf`, igual a la Matriz) y sus requisitos (`@FR-###`, los mismos que la columna Requisitos de la Matriz: si difieren es error `E022`).
   - Escenarios que se ejecutan solo a mano llevan además `@manual`.
   - Escenarios de seguridad llevan además `@seguridad` (es un tipo de prueba, no una capa: la capa sigue siendo una sola). Un escaneo DAST lleva también `@dast`.
   - Un escenario `@perf` dice en sus pasos la carga (usuarios, duración) y el umbral con su número, por ejemplo `Entonces el p95 del tiempo de respuesta es menor a 500 ms` (sin número es error `E023`).
   - Pasos declarativos (qué, no cómo): sin selectores, sin URLs completas, sin datos sensibles. Un `Entonces` verificable por escenario como mínimo.
   - `Esquema del escenario` + `Ejemplos` cuando cambian solo los datos; el ID es del esquema, no de cada fila.
   - Si un escenario necesita otro comportamiento, no lo agregues a este: proponé un ID nuevo y actualizá la Matriz.
4. **Validar** con el script de la extensión y corregí hasta que pase:
   - `python .specify/extensions/qa/scripts/qa_check.py lint --qa-dir "<QA_DIR>" --spec "<FEATURE_SPEC>"`
   - (En Windows, si `python` no existe, probá `py`.)
5. **Informar** la lista de archivos, los escenarios por capa y el resultado del lint. Próximo paso: `__SPECKIT_COMMAND_QA_GATE__` (se ejecuta también automáticamente antes de implementar).
