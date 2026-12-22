# {{US}} · {{TITULO}} — Ejecución

Una fila por ejecución (se pueden repetir IDs: para el reporte cuenta **la última** de cada caso; con `report --ciclo` cuenta la última de ese ciclo).
**Resultado:** `Pasa`, `Falla`, `Bloqueado` o `No ejecutado`. Si falla, poné el bug en la columna Bug.
**Fecha:** `AAAA-MM-DD` (opcional con hora). **Ciclo:** nombre de la vuelta de prueba (`R1`, `Regresión 1.2`, `Sprint 14`). **Versión:** build o versión probada. **Ejecutado por:** usuario o rol de quien ejecutó.
La evidencia va en `evidencia/` (capturas, videos, logs) y acá solo el nombre del archivo, o un enlace `https://`: `check` verifica que exista.
Nunca pegues claves, tokens ni encabezados `Authorization` en estos archivos ni en la evidencia de texto: `check` los marca como error.

| Fecha | Ciclo | ID | Resultado | Versión | Ejecutado por | Entorno | Evidencia | Bug | Notas |
|---|---|---|---|---|---|---|---|---|---|
