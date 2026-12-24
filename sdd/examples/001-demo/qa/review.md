# Revisión de la spec — 001-demo

> Generado por `speckit.qa.review`. La spec no se modifica: estas preguntas son para `clarify` o para el equipo.

**Veredicto:** Lista con preguntas — los requisitos tienen resultados observables, pero faltan casos negativos y casos borde.

## 1. Hallazgos automáticos

**Hallazgos automáticos:** 1 — 2 historias, 10 requisitos.

| Nivel | Código | Detalle | Dónde |
|---|---|---|---|
| warning | R006 | La spec no tiene una sección de casos borde (Edge Cases / Casos borde). |  |

## 2. Revisión por requisito

| Requisito | ¿Resultado medible? | Caso negativo | Límites | Observación |
|---|---|---|---|---|
| FR-001 | Sí: campos `id`, `userId`, `title`, `body` | Falta: post inexistente | No aplica | No dice qué responde un ID que no existe |
| FR-002 | Sí: 201 con lo enviado y un `id` | Definido en FR-010 (400 con el detalle) | Faltan: largo de `title` y `body` | Falta el largo máximo de `title` y `body` |
| FR-003 | Parcial: "dinámicamente" no dice qué se ve | No aplica | Falta: cantidad máxima de elementos | Definir qué muestra la página al agregar y al borrar |
| FR-004 | Sí: la opción queda seleccionada | Falta: la opción vacía inicial | No aplica | ¿La opción inicial se puede elegir? |
| FR-005 | Sí: 401 sin token | Parcial: token inválido definido como 401 (US1-S09); falta el vencido | No aplica | ¿Un token vencido responde igual que uno inválido? |
| FR-006 | Sí: token o 401 | Definido (credenciales inválidas) | Falta: intentos fallidos | No dice si hay bloqueo ni qué pasa con campos vacíos |
| FR-007 | Sí: sin sesión redirige al login (escenario de aceptación 4) | Definido (sin sesión) | No aplica | Falta la sesión vencida |
| FR-008 | Sí: p95 < 500 ms y errores < 1 % | No aplica | Definido: 20 usuarios concurrentes | No dice en qué entorno vale el umbral |
| FR-009 | Sí: sin alertas de riesgo Alto en el escaneo pasivo | No aplica | Definido: el umbral es riesgo Alto | No dice qué se hace con las alertas de riesgo Medio |
| FR-010 | Sí: 400 con el detalle de cada campo, sin guardar | Es el caso negativo de FR-002 | Definido: `userId` entero positivo, `title` no vacío | — |

## 3. Casos borde a definir

- Consultar un post que no existe → código y cuerpo a definir.
- Crear un post con `title` o `body` muy largos → ¿hay un máximo? (los datos inválidos ya están definidos en FR-010).
- Usar un token vencido → ¿401 como uno inválido?
- Entrar al área privada con la sesión vencida → ¿redirección al login, como sin sesión?
- Ingresar con usuario o clave vacíos → ¿400 o 401?

## 4. Preguntas para el equipo

| # | Pregunta | Afecta | Por qué importa para probar |
|---|---|---|---|
| 1 | ¿Qué responde la API al consultar un post inexistente (código y cuerpo)? | FR-001 | Sin eso no se puede escribir el escenario negativo de consulta |
| 2 | ~~¿Qué código y mensaje devuelve un alta con datos inválidos?~~ Respondida: 400 con el detalle de cada campo (FR-010, US1-S06). Sigue abierta: ¿cuáles son los largos máximos de `title` y `body`? | FR-002 | Define los valores límite |
| 3 | ~~¿Un token inválido o vencido responde 401 igual que la falta de token?~~ Respondida para el inválido: 401 (US1-S09). Sigue abierta para el vencido | FR-005 | Decide si el vencido es otro escenario |
| 4 | ~~Sin sesión, ¿el área privada redirige al login o muestra un error?~~ Respondida: redirige al login (US2-S04) | FR-007 | — |
| 5 | ¿Hay bloqueo después de varios ingresos fallidos? ¿Cuántos? | FR-006 | Si existe, es un escenario de seguridad de prioridad Alta |
| 6 | ¿En qué entorno vale el umbral de FR-008 (local, UAT, producción) y con qué datos? | FR-008 | El mismo umbral da resultados distintos en cada entorno: sin eso el escenario perf no dice nada del sistema real |
| 7 | ¿Las alertas de riesgo Medio del escaneo (faltan las cabeceras CSP y anti-clickjacking) se aceptan como riesgo o se corrigen? | FR-009 | Si se corrigen, el umbral de US2-S05 baja a Medio |

## 5. Supuestos

- Mientras no haya respuesta, los escenarios cubren solo los caminos que la spec define (US1-S01 a S06, US1-S08, US1-S09, US2-S01 a S05). Riesgo: los casos negativos sin definir quedan fuera de la Test Strategy.
