# Reporte de QA — 001-demo

> Generado por `speckit.qa.report` con los resultados del stack `automation/python-pytest` contra la demo-app.

**Veredicto sugerido:** APTO

_Generado: 2026-12-21 23:40 por `qa_check.py report`._

| Métrica | Valor |
|---|---|
| Escenarios | 8 (api: 5, e2e: 3) |
| Estados | OK: 8 |
| Ejecución | 100.0 % |
| Pasan (de los ejecutados) | 100.0 % |
| Bugs abiertos | Crítica 0 · Alta 0 · Media 0 · Baja 0 |

### Motivos

- Todos los escenarios pasan y no hay bugs abiertos.

### Escenarios

| ID | Capa | Prioridad | Estado |
|---|---|---|---|
| US1-S03 | e2e | Media | OK |
| US1-S04 | e2e | Baja | OK |
| US1-S01 | api | Alta | OK |
| US1-S02 | api | Alta | OK |
| US1-S05 | api | Alta | OK |
| US2-S01 | api | Alta | OK |
| US2-S02 | api | Alta | OK |
| US2-S03 | e2e | Alta | OK |

### Criterios de salida (de la Test Strategy)

- [x] Todos los escenarios de prioridad Alta en estado OK.
  Los 6 escenarios de prioridad Alta están en OK.
- [x] Sin bugs abiertos de severidad Crítica o Alta.
  No se registraron bugs para esta historia.

### Conclusión

**Veredicto final: APTO.** Los 8 escenarios pasan y se cumplen los criterios de salida.
Riesgo aceptado: los casos negativos que señaló la revisión (`review.md`: post inexistente, alta inválida, token vencido, acceso sin sesión) no están en el alcance de esta historia. Lo acepta el responsable de producto; se proponen como escenarios de una próxima iteración.
