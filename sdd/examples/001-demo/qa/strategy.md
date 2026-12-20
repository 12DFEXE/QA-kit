# Test Strategy — US1 Demo de posts y elementos de UI

> Generado por `speckit.qa.impact` y completado por `speckit.qa.bdd`.

## 1. Impacto

| Área | Cambio | Riesgo | Motivo |
|---|---|---|---|
| API `/posts` | Lectura y alta de posts | Medio | Contrato consumido por la UI |
| UI elementos | Alta/baja dinámica y dropdown | Bajo | Sin persistencia |

**Fuera de alcance:** edición y borrado de posts, autenticación.

## 2. Enfoque por capa

| Capa | Qué se prueba ahí | Herramienta |
|---|---|---|
| unit | — (no hay lógica propia en esta demo) | — |
| api | Contrato y códigos de estado de `/posts` | Stack de `automation/` |
| e2e | Interacción del usuario en la página | Stack de `automation/` |

## 3. Matriz de escenarios

| ID | Escenario | Capa | Requisitos | Prioridad |
|---|---|---|---|---|
| US1-S01 | Obtener un post existente devuelve el recurso completo | api | FR-001 | Alta |
| US1-S02 | Crear un post devuelve 201 con los datos enviados | api | FR-002 | Alta |
| US1-S03 | Agregar y borrar un elemento | e2e | FR-003 | Media |
| US1-S04 | Elegir una opción del dropdown la deja seleccionada | e2e | FR-004 | Baja |

## 4. Entornos y datos

- **Entornos:** demo pública (`UI_BASE_URL`, `API_BASE_URL`).
- **Datos:** el post `1` existe; los posts creados no persisten.

## 5. Criterios de salida

- Todos los escenarios de prioridad Alta en estado OK.
- Sin bugs abiertos de severidad Crítica o Alta.
