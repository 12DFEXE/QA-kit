# language: es
Característica: US1 · API de posts
  Como consumidor de la API quiero consultar y crear posts.
  Los posts que crea cada escenario se borran al terminar.

  @US1-S01 @api @FR-001
  Escenario: Obtener un post existente devuelve el recurso completo
    Dado que creé un post de prueba por API
    Cuando consulto GET /api/posts/{id} con su id
    Entonces la respuesta es 200
    Y el cuerpo cumple el contrato de Post
    Y coincide con el post creado

  @US1-S02 @api @FR-002 @FR-005
  Escenario: Crear un post devuelve 201 con los datos enviados
    Dado que tengo un token válido
    Cuando envío POST /api/posts con datos únicos
    Entonces la respuesta es 201
    Y el cuerpo cumple el contrato de Post
    Y repite los datos enviados

  @US1-S08 @perf @FR-008
  Escenario: Consultar un post con 20 usuarios concurrentes responde con p95 menor a 500 ms
    Dado que creé un post de prueba por API
    Cuando 20 usuarios virtuales consultan GET /api/posts/{id} durante 30 s
    Entonces el p95 del tiempo de respuesta es menor a 500 ms
    Y menos del 1 % de las respuestas son errores

  @US1-S05 @api @seguridad @FR-005
  Escenario: Crear un post sin token devuelve 401
    Cuando envío POST /api/posts sin token
    Entonces la respuesta es 401

  @US1-S06 @component @FR-010
  Escenario: Crear un post con datos inválidos devuelve 400 con el detalle y no lo guarda
    Dado el servicio de posts levantado dentro del test, con el store reemplazado por un doble
    Cuando envío POST /api/posts con userId 0 y title vacío, con un token válido
    Entonces la respuesta es 400
    Y el detalle nombra userId y title
    Y el store no guardó nada

  @US1-S09 @api @seguridad @FR-005
  Escenario: Crear un post con un token inválido devuelve 401
    Cuando envío POST /api/posts con un token que el servidor no emitió
    Entonces la respuesta es 401
