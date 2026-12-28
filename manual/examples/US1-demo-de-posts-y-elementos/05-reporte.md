# US1 · Demo de posts y elementos — Reporte de pruebas

## Métricas

<!-- qa-manual:metricas:inicio -->
_Actualizado: 2026-12-28 16:30 por `qa_manual.py report` · última ejecución de cada caso._

| Métrica | Valor |
|---|---|
| Casos | 9 (unit 0 · component 1 · api 4 · e2e 3 · perf 1) |
| Pasa / Falla / Bloqueado / No ejecutado | 4 / 0 / 0 / 5 |
| Ejecución (Pasa + Falla sobre total) | 44.4% |
| Tasa de éxito (sobre ejecutados) | 100.0% |
| Bugs abiertos / total | 0 / 1 |
| Abiertos por severidad (Crít · Alta · Media · Baja) | 0 · 0 · 0 · 0 |
| Prioridad Alta sin pasar | US1-S05, US1-S09 |
| **Veredicto sugerido** | **APTO CON RIESGOS** |

| ID | Último resultado |
|---|---|
| US1-S01 | Pasa |
| US1-S02 | Pasa |
| US1-S03 | Pasa |
| US1-S04 | Pasa |
| US1-S05 | No ejecutado |
| US1-S06 | No ejecutado |
| US1-S08 | No ejecutado |
| US1-S09 | No ejecutado |
| US1-S10 | No ejecutado |

**Ciclos**

| Ciclo | Versión | Fechas | Casos ejecutados | Pasa / Falla / Bloqueado |
|---|---|---|---|---|
| R1 | 0.1.0, 0.1.1 | 2026-12-20 | 4 | 3 / 0 / 1 |
| R2 | 0.2.0 | 2026-12-21 | 4 | 4 / 0 / 0 |

| ID | R1 | R2 |
|---|---|---|
| US1-S01 | Pasa | Pasa |
| US1-S02 | Pasa | Pasa |
| US1-S03 | Pasa | Pasa |
| US1-S04 | Bloqueado | Pasa |
| US1-S05 | — | — |
| US1-S06 | — | — |
| US1-S08 | — | — |
| US1-S09 | — | — |
| US1-S10 | — | — |

**Prueba exploratoria**

- 1 sesión, 45 minutos.
- Hallazgos: Bug 0 · Escenario nuevo 2 · Pregunta 1 · Sin acción 1.
- Escenarios propuestos para sdd: US1-S06, US1-S07 (sumarlos a la Test Strategy con `/speckit-qa-impact`).
<!-- qa-manual:metricas:fin -->

## Resumen

Historia de ejemplo del kit, probada en la demo-app local en dos ciclos. En R1 (versiones 0.1.0 y 0.1.1) US1-S03 falló (BUG-01, simulado) y pasó en el re-test, y US1-S04 quedó bloqueado por el entorno. En la regresión R2 (0.2.0) pasaron US1-S01 a S04. US1-S05 se sumó con `qa_manual.py sync` y no tiene ejecución manual. Una sesión exploratoria de 45 minutos dejó una pregunta y dos escenarios propuestos (US1-S06 y US1-S07).

## Riesgos y pendientes

- US1-S05 (prioridad Alta) sin ejecución manual: lo cubre el test automatizado de la capa API (`sdd verify` lo muestra en OK); ejecutarlo a mano solo si se pide evidencia manual.
- Validaciones del alta y consulta de un post inexistente sin escenarios: propuestos US1-S06 y US1-S07 para la Test Strategy.
- Largo máximo de `title` y `body` sin definir (pregunta abierta).

## Veredicto final

APTO CON RIESGOS — los casos ejecutados pasan en la regresión R2; queda US1-S05 sin ejecución manual (cubierto por automatización) y dos escenarios propuestos por la exploración.
