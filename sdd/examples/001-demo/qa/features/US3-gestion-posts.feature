# language: es
@api
Característica: US3 · Gestión de posts por API
  Como integrador de la API quiero listar, consultar y borrar posts, y recibir errores claros.

  Antecedentes:
    Dado que tengo un token válido

  @US3-S01 @FR-012 @FR-015
  Escenario: Consultar un post que no existe devuelve 404 con el formato de error
    Cuando consulto un post con un ID que no existe
    Entonces la respuesta es 404
    Y el cuerpo cumple el contrato "error"

  @US3-S02 @FR-013
  Escenario: Listar los posts incluye el creado y cada uno cumple el contrato
    Dado que creé un post por API
    Cuando listo los posts
    Entonces la respuesta es 200
    Y cada post de la lista cumple el contrato "post"
    Y la lista incluye el post que creé

  @US3-S03 @FR-014
  Escenario: Borrar un post devuelve 204 y después ya no existe
    Dado que creé un post por API
    Cuando lo borro
    Entonces la respuesta es 204
    Y consultarlo devuelve 404

  @US3-S04 @seguridad @FR-014 @FR-015
  Escenario: Borrar un post sin token devuelve 401 y el post sigue existiendo
    Dado que creé un post por API
    Cuando intento borrarlo sin token
    Entonces la respuesta es 401
    Y el cuerpo cumple el contrato "error"
    Y el post sigue existiendo

  @US3-S05 @FR-012 @FR-015
  Escenario: Borrar un post que no existe devuelve 404
    Cuando intento borrar un post con un ID que no existe
    Entonces la respuesta es 404
    Y el cuerpo cumple el contrato "error"
