# Trazabilidad — 001-demo

> Generado por `speckit.qa.verify` (`qa_check.py trace`) con los resultados de `automation/python-pytest` y la ejecución manual de `manual/examples/US1-demo-de-posts-y-elementos`.

**Requisitos:** 7 — VERIFICADO: 7.

_Generado: 2026-12-22 15:54 por `qa_check.py trace`._

| Requisito | Descripción | Escenarios (capa, estado) | Estado |
|---|---|---|---|
| FR-001 | El sistema DEBE devolver un post existente con `id`, `userId`, `title` y `body`. | US1-S01 (api, OK) | VERIFICADO |
| FR-002 | El sistema DEBE crear un post y responder 201 con los datos enviados y un `id`. | US1-S02 (api, OK) | VERIFICADO |
| FR-003 | La UI DEBE permitir agregar y borrar elementos dinámicamente. | US1-S03 (e2e, OK) | VERIFICADO |
| FR-004 | La UI DEBE permitir elegir una opción del dropdown y mantenerla seleccionada. | US1-S04 (e2e, OK) | VERIFICADO |
| FR-005 | Crear un post DEBE requerir un token válido; sin token se responde 401. | US1-S02 (api, OK)<br>US1-S05 (api, OK) | VERIFICADO |
| FR-006 | El ingreso con credenciales válidas DEBE devolver un token; con credenciales inválidas,... | US2-S01 (api, OK)<br>US2-S02 (api, OK) | VERIFICADO |
| FR-007 | El área privada DEBE mostrar el usuario que ingresó y exigir sesión. | US2-S03 (e2e, OK) | VERIFICADO |

Sin observaciones.
