# US1 · Demo de posts y elementos — Reporte de pruebas

## Métricas

<!-- qa-manual:metricas:inicio -->
_Actualizado: 2026-12-20 18:58 por `qa_manual.py report`._

| Métrica | Valor |
|---|---|
| Casos | 4 (unit 0 · api 2 · e2e 2) |
| Pasa / Falla / Bloqueado / No ejecutado | 3 / 0 / 1 / 0 |
| Ejecución (Pasa + Falla sobre total) | 75.0% |
| Tasa de éxito (sobre ejecutados) | 100.0% |
| Bugs abiertos / total | 0 / 1 |
| Abiertos por severidad (Crít · Alta · Media · Baja) | 0 · 0 · 0 · 0 |
| Prioridad Alta sin pasar | ninguno |
| **Veredicto sugerido** | **APTO CON RIESGOS** |

| ID | Último resultado |
|---|---|
| US1-S01 | Pasa |
| US1-S02 | Pasa |
| US1-S03 | Pasa |
| US1-S04 | Bloqueado |
<!-- qa-manual:metricas:fin -->

## Resumen

Historia de ejemplo del kit. Se ejecutaron los 4 casos en la demo-app local. US1-S03 falló (BUG-01, simulado) y pasó en el re-test. US1-S04 quedó bloqueado por el entorno.

## Riesgos y pendientes

- US1-S04 (prioridad Baja) sin ejecutar por entorno caído: re-ejecutar cuando vuelva.

## Veredicto final

APTO CON RIESGOS — los casos de prioridad Alta pasan; queda pendiente un caso de prioridad Baja.
