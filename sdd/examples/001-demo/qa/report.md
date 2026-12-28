# Reporte de QA — 001-demo

> Generado por `speckit.qa.report` con los resultados de `automation/funcional/python-pytest`, `automation/performance/k6`, `automation/seguridad/zap` y `automation/componente/node-test` contra la demo-app.

**Veredicto sugerido:** APTO

_Generado: 2026-12-24 01:29 por `qa_check.py report`._

| Métrica | Valor |
|---|---|
| Escenarios | 13 (component: 1, api: 6, e2e: 5, perf: 1) |
| Estados | OK: 13 |
| Ejecución | 100.0 % |
| Pasan (de los ejecutados) | 100.0 % |
| Bugs abiertos | Crítica 0 · Alta 0 · Media 0 · Baja 0 |
| Seguridad (@seguridad) | 4 escenarios: OK: 4 |

### Motivos

- Todos los escenarios pasan y no hay bugs abiertos.

### Escenarios

| ID | Capa | Prioridad | Estado |
|---|---|---|---|
| US1-S03 | e2e | Media | OK |
| US1-S04 | e2e | Baja | OK |
| US1-S01 | api | Alta | OK |
| US1-S02 | api | Alta | OK |
| US1-S08 | perf | Media | OK |
| US1-S05 (seguridad) | api | Alta | OK |
| US1-S06 | component | Media | OK |
| US1-S09 (seguridad) | api | Alta | OK |
| US2-S01 | api | Alta | OK |
| US2-S02 | api | Alta | OK |
| US2-S03 | e2e | Alta | OK |
| US2-S04 (seguridad) | e2e | Alta | OK |
| US2-S05 (seguridad) | e2e | Alta | OK |

### Criterios de salida (de la Test Strategy)

- [ ] Todos los escenarios de prioridad Alta en estado OK.
- [ ] Sin bugs abiertos de severidad Crítica o Alta.
