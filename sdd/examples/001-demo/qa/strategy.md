# Test Strategy — Demo de posts, elementos de UI y acceso (US1, US2)

> Generado por `speckit.qa.impact` y completado por `speckit.qa.bdd`.

## 1. Impacto

| Área | Cambio | Riesgo | Motivo |
|---|---|---|---|
| API `/posts` | Lectura y alta de posts | Medio | Contrato consumido por la UI |
| UI elementos | Alta/baja dinámica y dropdown, también desde el navegador de un celular | Bajo | Sin persistencia |
| Autenticación | Login por API y sesión de UI | Alto | Protege la creación de datos y el área privada |

**Fuera de alcance:** edición de posts, registro de usuarios y recuperación de clave.

## 2. Enfoque por capa

| Capa | Qué se prueba ahí | Herramienta |
|---|---|---|
| unit | — (no hay lógica propia en esta demo) | — |
| component | Validación del alta de posts con la demo-app levantada dentro del test y el store reemplazado por un doble | `automation/componente/` (va en el repo de la app) |
| api | Contrato (`automation/funcional/contracts/post.schema.json`) y códigos de estado de `/api/posts` | Stack de `automation/` |
| e2e | Interacción del usuario en la página; en el celular, con la etiqueta `@mobile` | Stack de `automation/`; mobile: `automation/funcional/mobile-appium` (Chrome en un emulador Android) |
| perf | Tiempo de respuesta y errores de `GET /api/posts/{id}` con carga concurrente | `automation/performance/k6` |

**Seguridad** (tipo, no capa: etiqueta `@seguridad`): acceso sin token o con token inválido, área privada sin sesión (api y e2e, en el stack) y escaneo pasivo DAST de la aplicación desplegada (`automation/seguridad/zap`, etiqueta `@dast`).

## 3. Matriz de escenarios

| ID | Escenario | Capa | Requisitos | Prioridad |
|---|---|---|---|---|
| US1-S01 | Obtener un post existente devuelve el recurso completo | api | FR-001 | Alta |
| US1-S02 | Crear un post devuelve 201 con los datos enviados | api | FR-002, FR-005 | Alta |
| US1-S03 | Agregar y borrar un elemento | e2e | FR-003 | Media |
| US1-S04 | Elegir una opción del dropdown la deja seleccionada | e2e | FR-004 | Baja |
| US1-S05 | Crear un post sin token devuelve 401 | api | FR-005 | Alta |
| US1-S06 | Crear un post con datos inválidos devuelve 400 con el detalle y no lo guarda | component | FR-010 | Media |
| US1-S09 | Crear un post con un token inválido devuelve 401 | api | FR-005 | Alta |
| US1-S10 | Agregar y borrar un elemento desde el navegador de un celular | e2e | FR-011 | Media |
| US1-S08 | Consultar un post con 20 usuarios concurrentes: p95 < 500 ms y errores < 1 % | perf | FR-008 | Media |
| US2-S01 | Ingresar con credenciales válidas devuelve un token | api | FR-006 | Alta |
| US2-S02 | Ingresar con una clave incorrecta devuelve 401 | api | FR-006 | Alta |
| US2-S03 | Un usuario que ingresó ve su nombre en el área privada | e2e | FR-007 | Alta |
| US2-S04 | Sin sesión, el área privada redirige al login | e2e | FR-007 | Alta |
| US2-S05 | El escaneo pasivo de seguridad no encuentra alertas de riesgo Alto | e2e | FR-009 | Alta |

## 4. Entornos y datos

- **Entornos:** `automation/soporte/demo-app` local (`UI_BASE_URL`, `API_BASE_URL`, elegidos con `TEST_ENV`).
- **Datos:** cada escenario crea sus posts por API con datos únicos y los borra al terminar; no depende de datos precargados.
- **Carga (perf):** 20 usuarios virtuales durante 30 s contra la demo-app local; el umbral vale para ese entorno, no para producción.
- **Escaneo DAST:** pasivo (sin ataques) contra la demo-app local; falla con alertas de riesgo Alto.
- **Credenciales:** `QA_USER` y `QA_PASSWORD` por entorno; en CI se generan al azar en cada corrida.

## 5. Criterios de salida

- Todos los escenarios de prioridad Alta en estado OK.
- Sin bugs abiertos de severidad Crítica o Alta.
