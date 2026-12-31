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

  @US2-S04 @e2e @seguridad @FR-007
  Escenario: Sin sesión, el área privada redirige al login
    Dado que no ingresé
    Cuando abro el área privada
    Entonces estoy en la página de login

  @US2-S05 @e2e @seguridad @dast @FR-009
  Escenario: El escaneo pasivo de seguridad no encuentra alertas de riesgo Alto
    Dado que la aplicación está desplegada
    Cuando corro un escaneo pasivo de sus páginas y su API
    Entonces no hay alertas de riesgo Alto

  @US2-S06 @api @FR-016 @FR-015
  Escenario: Ingresar sin usuario o sin clave devuelve 400 con el formato de error
    Cuando ingreso por la API sin clave
    Entonces la respuesta es 400
    Y el cuerpo cumple el contrato "error"
    Cuando ingreso por la API sin usuario
    Entonces la respuesta es 400
    Y el cuerpo cumple el contrato "error"
