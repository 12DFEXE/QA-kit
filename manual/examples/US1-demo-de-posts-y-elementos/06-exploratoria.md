# US1 · Demo de posts y elementos — Prueba exploratoria

Una sección por sesión, con un objetivo y un tiempo acotado (por ejemplo 60–90 minutos).
Cada hallazgo termina en un **destino**: un bug de `04-bugs.md`, un escenario propuesto con ID nuevo (`US<n>-S<nn>`, para sumarlo a la Test Strategy de sdd), una pregunta para el equipo, o "Sin acción" con el motivo.
**Tipo:** `Bug`, `Escenario nuevo`, `Pregunta` o `Sin acción`.

## Sesión EXP-01

- **Objetivo:** Explorar el alta, la consulta y el borrado de posts por API con datos límite e inválidos para descubrir validaciones que la spec no define
- **Fecha:** 2026-12-21 · **Duración:** 45 min · **Versión:** 0.2.0 · **Entorno:** demo-app local · **Ejecutado por:** qa-demo

### Notas

- Alta con `title` de 10.000 caracteres, `userId` 0, `title` con solo espacios y campos faltantes.
- Borrado repetido del mismo post y consulta de un ID que no existe.
- La autenticación se hizo con el usuario de prueba de las variables de entorno.

### Hallazgos

| # | Hallazgo | Tipo | Destino |
|---|---|---|---|
| 1 | Un `title` de 10.000 caracteres se acepta (201): la spec no define un largo máximo | Pregunta | ¿Cuál es el largo máximo de `title` y `body`? (es la pregunta 2 de la revisión de sdd) |
| 2 | `userId` 0 y `title` con solo espacios devuelven 400 con el detalle del error; ningún escenario cubre las validaciones del alta | Escenario nuevo | US1-S06 Crear un post con datos inválidos devuelve 400 con el detalle |
| 3 | Consultar un post inexistente devuelve 404 con `{"error":"no existe"}` | Escenario nuevo | US1-S07 Consultar un post inexistente devuelve 404 (confirmar con producto: pregunta 1 de la revisión) |
| 4 | Borrar dos veces el mismo post devuelve 204 y después 404 | Sin acción | Es el comportamiento esperado y el borrado no está en el alcance de US1 |
