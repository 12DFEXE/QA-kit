# US1 · Demo de posts y elementos — Casos de prueba

Un caso por escenario. **ID** `US<n>-S<nn>` único y **una sola capa** (`unit`, `api` o `e2e`), la misma de la Test Strategy.
Prioridad: Alta, Media o Baja. En celdas con varias líneas usar `<br>`.

| ID | Caso | Capa | Prioridad | Precondiciones | Pasos | Resultado esperado |
|---|---|---|---|---|---|---|
| US1-S01 | Obtener un post existente devuelve el recurso completo | api | Alta | Dado que creé un post de prueba por API | 1. Cuando consulto GET /api/posts/{id} con su id | Entonces la respuesta es 200<br>Y el cuerpo cumple el contrato de Post<br>Y coincide con el post creado |
| US1-S02 | Crear un post devuelve 201 con los datos enviados | api | Alta | Dado que tengo un token válido | 1. Cuando envío POST /api/posts con datos únicos | Entonces la respuesta es 201<br>Y el cuerpo cumple el contrato de Post<br>Y repite los datos enviados |
| US1-S03 | Agregar y borrar un elemento | e2e | Media | Dado que estoy en la página de agregar/borrar elementos | 1. Cuando agrego un elemento<br>2. Cuando lo borro | Entonces veo 1 botón "Delete"<br>Entonces no veo botones "Delete" |
| US1-S04 | Elegir una opción del dropdown la deja seleccionada | e2e | Baja | Dado que estoy en la página del dropdown | 1. Cuando elijo "Option 2" | Entonces el dropdown tiene el valor "2" |
| US1-S05 | Crear un post sin token devuelve 401 | api | Alta |  | 1. Cuando envío POST /api/posts sin token | Entonces la respuesta es 401 |
| US1-S06 | Crear un post con datos inválidos devuelve 400 con el detalle y no lo guarda | component | Media | Dado el servicio de posts levantado dentro del test, con el store reemplazado por un doble | 1. Cuando envío POST /api/posts con userId 0 y title vacío, con un token válido | Entonces la respuesta es 400<br>Y el detalle nombra userId y title<br>Y el store no guardó nada |
| US1-S08 | Consultar un post con 20 usuarios concurrentes responde con p95 menor a 500 ms | perf | Media | Dado que creé un post de prueba por API | 1. Cuando 20 usuarios virtuales consultan GET /api/posts/{id} durante 30 s | Entonces el p95 del tiempo de respuesta es menor a 500 ms<br>Y menos del 1 % de las respuestas son errores |
| US1-S09 | Crear un post con un token inválido devuelve 401 | api | Alta |  | 1. Cuando envío POST /api/posts con un token que el servidor no emitió | Entonces la respuesta es 401 |
| US1-S10 | Agregar y borrar un elemento desde el navegador de un celular | e2e | Media | Dado que estoy en la página de agregar/borrar elementos en Chrome de un celular Android | 1. Cuando agrego un elemento<br>2. Cuando lo borro | Entonces veo 1 botón "Delete"<br>Entonces no veo botones "Delete" |
