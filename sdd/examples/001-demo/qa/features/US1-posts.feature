# language: es
Característica: US1 · API de posts
  Como consumidor de la API quiero consultar y crear posts.

  @US1-S01 @api @FR-001
  Escenario: Obtener un post existente devuelve el recurso completo
    Dado que existe el post con id 1
    Cuando consulto GET /posts/1
    Entonces la respuesta es 200
    Y el cuerpo tiene id 1, userId, title y body

  @US1-S02 @api @FR-002 @FR-005
  Escenario: Crear un post devuelve 201 con los datos enviados
    Dado que tengo un token válido
    Cuando envío POST /posts con userId 1, title "qa-kit" y body "post de prueba"
    Entonces la respuesta es 201
    Y el cuerpo repite los datos enviados y tiene un id

  @US1-S05 @api @FR-005
  Escenario: Crear un post sin token devuelve 401
    Cuando envío POST /posts sin token
    Entonces la respuesta es 401
