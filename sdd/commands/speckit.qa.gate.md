---
description: "Validar que la historia está lista para implementar (IDs, capas, cobertura de requisitos, estrategia completa)"
---

# QA · Gate antes de implementar

## Entrada del usuario

```text
$ARGUMENTS
```

## Pasos

1. **Ubicar la feature.** Desde la raíz del repo ejecutá el script de rutas de Spec Kit que exista en el proyecto: `.specify/scripts/powershell/check-prerequisites.ps1 -Json -PathsOnly` o `.specify/scripts/bash/check-prerequisites.sh --json --paths-only`, leé `FEATURE_DIR` y `FEATURE_SPEC`, y definí `QA_DIR = FEATURE_DIR/qa`.
2. **Chequeo determinístico.** Ejecutá:
   `python .specify/extensions/qa/scripts/qa_check.py lint --qa-dir "<QA_DIR>" --spec "<FEATURE_SPEC>"`
   (en Windows, si `python` no existe, usá `py`). Código de salida distinto de 0 = hay errores. **No** los corrijas en este paso: el gate informa, no arregla.
   El lint ya cubre lo verificable sin criterio: IDs y capas (`E001`–`E013`), prioridades (`E014`), historias y requisitos que existen en la spec (`E015`, `E021`), Matriz y `.feature` coherentes (`E022`), umbral medible en los escenarios de perf (`E023`), cobertura de requisitos (`E020`), plantilla completa (`E016`), configuración del proyecto válida (`C001`–`C006`) y con carpeta para cada capa que se automatiza (`W040`, que el gate cuenta como ❌), y escenarios `@seguridad` cuando hay riesgo Alto de seguridad (`W022`: una advertencia que el gate cuenta como ❌ si no hay motivo escrito en la Strategy).
3. **Chequeo de criterio** sobre `strategy.md` y los `.feature`. Marcá cada punto como ✅ o ❌ con una línea de motivo:
   - Cada riesgo Alto tiene al menos un escenario de prioridad Alta y una mitigación.
   - La capa de cada escenario es la más baja posible (no hay E2E que podría ser API o unit).
   - Los escenarios son verificables: tienen un `Entonces` observable, sin pasos ambiguos.
   - Entornos, datos y dependencias externas están definidos.
   - Hay criterios de salida.
   - No hay credenciales ni datos personales reales en los archivos.
4. **Veredicto:**
   - **APROBADO** → lint sin errores y ningún ❌.
   - **BLOQUEADO** → cualquier error de lint o algún ❌. Listá qué corregir y con qué comando (`__SPECKIT_COMMAND_QA_IMPACT__` o `__SPECKIT_COMMAND_QA_BDD__`).
5. **Escribir** `QA_DIR/gate.md` con fecha, veredicto, salida del lint y la lista de chequeos.
6. **Si el gate se ejecuta como hook antes de implementar y el veredicto es BLOQUEADO**, decilo claramente y recomendá no continuar con la implementación hasta corregirlo.
