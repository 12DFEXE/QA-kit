# US1 · Demo de posts y elementos — Ejecución

Una fila por ejecución (se pueden repetir IDs: para el reporte cuenta **la última** de cada caso; con `report --ciclo` cuenta la última de ese ciclo).
**Resultado:** `Pasa`, `Falla`, `Bloqueado` o `No ejecutado`. Si falla, poné el bug en la columna Bug.
**Fecha:** `AAAA-MM-DD` (opcional con hora). **Ciclo:** nombre de la vuelta de prueba (`R1`, `Regresión 1.2`, `Sprint 14`). **Versión:** build o versión probada. **Ejecutado por:** usuario o rol de quien ejecutó.
La evidencia va en `evidencia/` (capturas, videos, logs) y acá solo el nombre del archivo, o un enlace `https://`: `check` verifica que exista.
Nunca pegues claves, tokens ni encabezados `Authorization` en estos archivos ni en la evidencia de texto: `check` los marca como error.

| Fecha | Ciclo | ID | Resultado | Versión | Ejecutado por | Entorno | Evidencia | Bug | Notas |
|---|---|---|---|---|---|---|---|---|---|
| 2026-12-20 | R1 | US1-S01 | Pasa | 0.1.0 | qa-demo | demo-app local | - | | |
| 2026-12-20 | R1 | US1-S02 | Pasa | 0.1.0 | qa-demo | demo-app local | - | | |
| 2026-12-20 | R1 | US1-S03 | Falla | 0.1.0 | qa-demo | demo-app local | - | BUG-01 | Ejemplo: falla simulada |
| 2026-12-20 | R1 | US1-S03 | Pasa | 0.1.1 | qa-demo | demo-app local | - | | Re-test tras el fix |
| 2026-12-20 | R1 | US1-S04 | Bloqueado | 0.1.1 | qa-demo | demo-app local | - | | Ejemplo: entorno caído |
| 2026-12-21 | R2 | US1-S01 | Pasa | 0.2.0 | qa-demo | demo-app local | - | | Regresión |
| 2026-12-21 | R2 | US1-S02 | Pasa | 0.2.0 | qa-demo | demo-app local | - | | Regresión |
| 2026-12-21 | R2 | US1-S03 | Pasa | 0.2.0 | qa-demo | demo-app local | - | | Regresión |
| 2026-12-21 | R2 | US1-S04 | Pasa | 0.2.0 | qa-demo | demo-app local | - | | El entorno volvió |
