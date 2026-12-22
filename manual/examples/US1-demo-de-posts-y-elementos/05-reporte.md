# US1 · Demo de posts y elementos — Reporte de pruebas

## Métricas

<!-- qa-manual:metricas:inicio -->
_Actualizado: 2026-12-22 16:12 por `qa_manual.py report`._

| Métrica | Valor |
|---|---|
| Casos | 5 (unit 0 · api 3 · e2e 2) |
| Pasa / Falla / Bloqueado / No ejecutado | 3 / 0 / 1 / 1 |
| Ejecución (Pasa + Falla sobre total) | 60.0% |
| Tasa de éxito (sobre ejecutados) | 100.0% |
| Bugs abiertos / total | 0 / 1 |
| Abiertos por severidad (Crít · Alta · Media · Baja) | 0 · 0 · 0 · 0 |
| Prioridad Alta sin pasar | US1-S05 |
| **Veredicto sugerido** | **APTO CON RIESGOS** |

| ID | Último resultado |
|---|---|
| US1-S01 | Pasa |
| US1-S02 | Pasa |
| US1-S03 | Pasa |
| US1-S04 | Bloqueado |
| US1-S05 | No ejecutado |
<!-- qa-manual:metricas:fin -->

## Resumen

Historia de ejemplo del kit. Se ejecutaron 4 de los 5 casos en la demo-app local. US1-S03 falló (BUG-01, simulado) y pasó en el re-test. US1-S04 quedó bloqueado por el entorno. US1-S05 se sumó después con `qa_manual.py sync` y todavía no tiene ejecución manual.

## Riesgos y pendientes

- US1-S04 (prioridad Baja) sin ejecutar por entorno caído: re-ejecutar cuando vuelva.
- US1-S05 (prioridad Alta) sin ejecución manual: lo cubre el test automatizado de la capa API (`sdd verify` lo muestra en OK); ejecutarlo a mano solo si se pide evidencia manual.

## Veredicto final

APTO CON RIESGOS — los casos de prioridad Alta ejecutados pasan; quedan pendientes US1-S04 (bloqueado) y US1-S05 (sin ejecución manual, cubierto por automatización).
