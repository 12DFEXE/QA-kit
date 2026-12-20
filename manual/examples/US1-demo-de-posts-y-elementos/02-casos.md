# US1 · Demo de posts y elementos — Casos de prueba

Un caso por escenario. **ID** `US<n>-S<nn>` único y **una sola capa** (`unit`, `api` o `e2e`), la misma de la Test Strategy.
Prioridad: Alta, Media o Baja. En celdas con varias líneas usar `<br>`.

| ID | Caso | Capa | Prioridad | Precondiciones | Pasos | Resultado esperado |
|---|---|---|---|---|---|---|
| US1-S01 | Obtener un post existente devuelve el recurso completo | api | Alta | Dado que existe el post con id 1 | 1. Cuando consulto GET /posts/1 | Entonces la respuesta es 200<br>Y el cuerpo tiene id 1, userId, title y body |
| US1-S02 | Crear un post devuelve 201 con los datos enviados | api | Alta |  | 1. Cuando envío POST /posts con userId 1, title "qa-kit" y body "post de prueba" | Entonces la respuesta es 201<br>Y el cuerpo repite los datos enviados y tiene un id |
| US1-S03 | Agregar y borrar un elemento | e2e | Media | Dado que estoy en la página de agregar/borrar elementos | 1. Cuando agrego un elemento<br>2. Cuando lo borro | Entonces veo 1 botón "Delete"<br>Entonces no veo botones "Delete" |
| US1-S04 | Elegir una opción del dropdown la deja seleccionada | e2e | Baja | Dado que estoy en la página del dropdown | 1. Cuando elijo "Option 2" | Entonces el dropdown tiene el valor "2" |
