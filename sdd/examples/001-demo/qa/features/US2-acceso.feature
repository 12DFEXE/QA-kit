# language: es
Característica: US2 · Acceso con usuario y clave
  Como usuario registrado quiero ingresar para usar las funciones privadas.

  @US2-S01 @api @FR-006
  Escenario: Ingresar con credenciales válidas devuelve un token
    Cuando ingreso por la API con mis credenciales
    Entonces la respuesta es 200
    Y recibo un token no vacío

  @US2-S02 @api @FR-006
  Escenario: Ingresar con una clave incorrecta devuelve 401
    Cuando ingreso por la API con una clave incorrecta
    Entonces la respuesta es 401

  @US2-S03 @e2e @FR-007
  Escenario: Un usuario que ingresó ve su nombre en el área privada
    Dado que ingresé (sesión reutilizada, sin pasar por la pantalla de login)
    Cuando abro el área privada
    Entonces veo "Hola, <mi usuario>"
