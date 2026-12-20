# Especificación: Demo de posts y elementos de UI

Ejemplo mínimo con la forma de un `spec.md` de Spec Kit, para probar la extensión QA.

## Historias de usuario

### User Story 1 - Consultar y crear posts, y manipular elementos de la UI (Prioridad: P1)

Como usuario quiero consultar y crear posts y manejar elementos de la página para trabajar con el contenido.

**Escenarios de aceptación**

1. **Dado** un post existente, **cuando** lo consulto por ID, **entonces** obtengo todos sus datos.
2. **Dado** datos válidos, **cuando** creo un post, **entonces** se crea y me devuelve lo enviado.
3. **Dado** la página de elementos, **cuando** agrego y borro un elemento, **entonces** la lista se actualiza.
4. **Dado** el dropdown, **cuando** elijo una opción, **entonces** queda seleccionada.

## Requisitos

- **FR-001**: El sistema DEBE devolver un post existente con `id`, `userId`, `title` y `body`.
- **FR-002**: El sistema DEBE crear un post y responder 201 con los datos enviados y un `id`.
- **FR-003**: La UI DEBE permitir agregar y borrar elementos dinámicamente.
- **FR-004**: La UI DEBE permitir elegir una opción del dropdown y mantenerla seleccionada.
