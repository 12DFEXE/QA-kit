# language: es
@e2e
Característica: US1 · UI de elementos
  Como usuario quiero manejar elementos de la página.

  @US1-S03 @FR-003
  Escenario: Agregar y borrar un elemento
    Dado que estoy en la página de agregar/borrar elementos
    Cuando agrego un elemento
    Entonces veo 1 botón "Delete"
    Cuando lo borro
    Entonces no veo botones "Delete"

  @US1-S04 @FR-004
  Escenario: Elegir una opción del dropdown la deja seleccionada
    Dado que estoy en la página del dropdown
    Cuando elijo "Option 2"
    Entonces el dropdown tiene el valor "2"

  @US1-S10 @mobile @FR-011
  Escenario: Agregar y borrar un elemento desde el navegador de un celular
    Dado que estoy en la página de agregar/borrar elementos en Chrome de un celular Android
    Cuando agrego un elemento
    Entonces veo 1 botón "Delete"
    Cuando lo borro
    Entonces no veo botones "Delete"
