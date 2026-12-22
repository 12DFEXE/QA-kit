---
description: "Cerrar la historia con un veredicto de QA (APTO, APTO CON RIESGOS o NO APTO) a partir de resultados, prioridades y bugs"
---

# QA · Reporte de cierre

## Entrada del usuario

```text
$ARGUMENTS
```

La entrada puede indicar tests (`tests=<ruta>`), reportes (`results=<ruta1>,<ruta2>`) y archivos de bugs (`bugs=<ruta>`).

## Pasos

1. **Ubicar la feature.** Desde la raíz del repo ejecutá el script de rutas de Spec Kit que exista en el proyecto: `.specify/scripts/powershell/check-prerequisites.ps1 -Json -PathsOnly` o `.specify/scripts/bash/check-prerequisites.sh --json --paths-only`, leé `FEATURE_DIR` y definí `QA_DIR = FEATURE_DIR/qa`.
2. **Ubicar insumos.**
   - Tests y resultados: como en `__SPECKIT_COMMAND_QA_VERIFY__` (reportes JUnit XML o TRX recientes). Si no hay resultados, ofrecé ejecutar la suite primero; no inventes resultados.
   - Bugs: archivos markdown con una tabla con columnas `Severidad` (Crítica, Alta, Media, Baja) y `Estado` (Abierto, En curso, Resuelto, Verificado, Cerrado, Rechazado), como `04-bugs.md` del workspace `manual/`. Si el equipo usa un gestor, pedí la lista de bugs abiertos de la historia y armá esa tabla en `QA_DIR/bugs.md`.
3. **Ejecutar:**
   `python .specify/extensions/qa/scripts/qa_check.py report --qa-dir "<QA_DIR>" --tests <rutas> --results <reportes> --bugs <archivos> --out "<QA_DIR>/report.md"`
   (en Windows, si `python` no existe, usá `py`). Regla del veredicto sugerido (la misma que `manual/`):
   - **NO APTO**: un bug Crítico o Alto abierto, o un escenario de prioridad Alta que falla.
   - **APTO CON RIESGOS**: cualquier otra falla, escenario sin ejecutar (sin automatizar, sin resultado, omitido o manual sin registrar) o bug abierto.
   - **APTO**: todo pasa y no hay bugs abiertos.
4. **Criterios de salida.** El reporte copia los criterios de salida de la Test Strategy como casillas. Marcá cada uno `[x]` o dejalo `[ ]` con una línea de motivo debajo, según la evidencia (no según suposiciones).
5. **Conclusión.** Agregá al final de `report.md` una sección `### Conclusión` con: el veredicto final (el sugerido, o uno más estricto si un criterio de salida no se cumple; nunca uno más permisivo), los riesgos que se aceptan y quién debería aceptarlos.
6. **Informar**: veredicto, motivos y próximos pasos. No modifiques tests, código ni bugs en este paso.
