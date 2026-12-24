# Revisión de la spec — 001-demo

> Generado por `speckit.qa.review`. La spec no se modifica: estas preguntas son para `clarify` o para el equipo.

**Veredicto:** Lista con preguntas — los requisitos tienen resultados observables, pero faltan casos negativos y casos borde.

## 1. Hallazgos automáticos

**Hallazgos automáticos:** 1 — 2 historias, 8 requisitos.

| Nivel | Código | Detalle | Dónde |
|---|---|---|---|
| warning | R006 | La spec no tiene una sección de casos borde (Edge Cases / Casos borde). |  |

## 2. Revisión por requisito

| Requisito | ¿Resultado medible? | Caso negativo | Límites | Observación |
|---|---|---|---|---|
| FR-001 | Sí: campos `id`, `userId`, `title`, `body` | Falta: post inexistente | No aplica | No dice qué responde un ID que no existe |
| FR-002 | Sí: 201 con lo enviado y un `id` | Falta: datos inválidos o incompletos | Faltan: largo de `title` y `body` | No dice qué código y mensaje devuelve un alta inválida |
| FR-003 | Parcial: "dinámicamente" no dice qué se ve | No aplica | Falta: cantidad máxima de elementos | Definir qué muestra la página al agregar y al borrar |
| FR-004 | Sí: la opción queda seleccionada | Falta: la opción vacía inicial | No aplica | ¿La opción inicial se puede elegir? |
| FR-005 | Sí: 401 sin token | Falta: token inválido o vencido | No aplica | ¿Un token inválido responde igual que la falta de token? |
| FR-006 | Sí: token o 401 | Definido (credenciales inválidas) | Falta: intentos fallidos | No dice si hay bloqueo ni qué pasa con campos vacíos |
| FR-007 | Parcial: "exigir sesión" no dice cómo | Falta: acceso sin sesión | No aplica | ¿Sin sesión redirige al login o muestra un error? |
| FR-008 | Sí: p95 < 500 ms y errores < 1 % | No aplica | Definido: 20 usuarios concurrentes | No dice en qué entorno vale el umbral |

## 3. Casos borde a definir

- Consultar un post que no existe → código y cuerpo a definir.
- Crear un post con `title` vacío o `userId` no numérico → código y mensaje a definir.
- Usar un token inválido o vencido → ¿401 como sin token?
- Entrar al área privada sin sesión o con la sesión vencida → ¿redirección al login?
- Ingresar con usuario o clave vacíos → ¿400 o 401?

## 4. Preguntas para el equipo

| # | Pregunta | Afecta | Por qué importa para probar |
|---|---|---|---|
| 1 | ¿Qué responde la API al consultar un post inexistente (código y cuerpo)? | FR-001 | Sin eso no se puede escribir el escenario negativo de consulta |
| 2 | ¿Qué código y mensaje devuelve un alta con datos inválidos, y cuáles son los largos máximos de `title` y `body`? | FR-002 | Define los escenarios de validación y sus valores límite |
| 3 | ¿Un token inválido o vencido responde 401 igual que la falta de token? | FR-005 | Decide si son uno o dos escenarios |
| 4 | Sin sesión, ¿el área privada redirige al login o muestra un error? | FR-007 | Define el resultado esperado del escenario negativo E2E |
| 5 | ¿Hay bloqueo después de varios ingresos fallidos? ¿Cuántos? | FR-006 | Si existe, es un escenario de seguridad de prioridad Alta |
| 6 | ¿En qué entorno vale el umbral de FR-008 (local, UAT, producción) y con qué datos? | FR-008 | El mismo umbral da resultados distintos en cada entorno: sin eso el escenario perf no dice nada del sistema real |

## 5. Supuestos

- Mientras no haya respuesta, los escenarios cubren solo los caminos que la spec define (US1-S01 a S05, US2-S01 a S03). Riesgo: los casos negativos sin definir quedan fuera de la Test Strategy.
