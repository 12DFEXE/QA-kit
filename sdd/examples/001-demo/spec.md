# Especificación: Demo de posts, elementos de UI y acceso

Ejemplo mínimo con la forma de un `spec.md` de Spec Kit, para probar la extensión QA.

## Historias de usuario

### User Story 1 - Consultar y crear posts, y manipular elementos de la UI (Prioridad: P1)

Como usuario quiero consultar y crear posts y manejar elementos de la página para trabajar con el contenido.

**Escenarios de aceptación**

1. **Dado** un post existente, **cuando** lo consulto por ID, **entonces** obtengo todos sus datos.
2. **Dado** datos válidos, **cuando** creo un post, **entonces** se crea y me devuelve lo enviado.
3. **Dado** la página de elementos, **cuando** agrego y borro un elemento, **entonces** la lista se actualiza.
4. **Dado** el dropdown, **cuando** elijo una opción, **entonces** queda seleccionada.
5. **Dado** 20 usuarios consultando posts a la vez, **cuando** piden un post por ID, **entonces** el 95 % de las respuestas llega en menos de 500 ms.

### User Story 2 - Ingresar con usuario y clave (Prioridad: P1)

Como usuario registrado quiero ingresar con mi usuario y clave para usar las funciones privadas.

**Escenarios de aceptación**

1. **Dado** credenciales válidas, **cuando** ingreso por la API, **entonces** obtengo un token.
2. **Dado** una clave incorrecta, **cuando** intento ingresar, **entonces** se rechaza el acceso.
3. **Dado** que ingresé, **cuando** abro el área privada, **entonces** veo mi nombre de usuario.

## Requisitos

- **FR-001**: El sistema DEBE devolver un post existente con `id`, `userId`, `title` y `body`.
- **FR-002**: El sistema DEBE crear un post y responder 201 con los datos enviados y un `id`.
- **FR-003**: La UI DEBE permitir agregar y borrar elementos dinámicamente.
- **FR-004**: La UI DEBE permitir elegir una opción del dropdown y mantenerla seleccionada.
- **FR-005**: Crear un post DEBE requerir un token válido; sin token se responde 401.
- **FR-006**: El ingreso con credenciales válidas DEBE devolver un token; con credenciales inválidas, 401.
- **FR-007**: El área privada DEBE mostrar el usuario que ingresó y exigir sesión.
- **FR-008**: La consulta de un post por ID DEBE responder con un p95 menor a 500 ms y menos del 1 % de errores con 20 usuarios concurrentes.
