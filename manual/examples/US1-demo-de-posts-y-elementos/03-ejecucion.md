# US1 · Demo de posts y elementos — Ejecución

Una fila por ejecución (se pueden repetir IDs: para el reporte cuenta **la última** de cada caso).
**Resultado:** `Pasa`, `Falla`, `Bloqueado` o `No ejecutado`. Si falla, poné el bug en la columna Bug.
La evidencia va en `evidencia/` (capturas, videos, logs) y acá solo el nombre del archivo.

| Fecha | ID | Resultado | Entorno | Evidencia | Bug | Notas |
|---|---|---|---|---|---|---|
| 2026-12-20 | US1-S01 | Pasa | demo | - | | |
| 2026-12-20 | US1-S02 | Pasa | demo | - | | |
| 2026-12-20 | US1-S03 | Falla | demo | - | BUG-01 | Ejemplo: falla simulada |
| 2026-12-20 | US1-S03 | Pasa | demo | - | | Re-test tras el fix |
| 2026-12-20 | US1-S04 | Bloqueado | demo | - | | Ejemplo: entorno caído |
