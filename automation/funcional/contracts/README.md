# contracts — Contratos de la API

Esquemas JSON (draft-07) compartidos por los 4 stacks: un mismo archivo define qué forma tiene cada respuesta, y cada stack lo valida con su librería (ajv, JsonSchema.Net, networknt, jsonschema).

| Archivo | Contrato |
|---|---|
| `post.schema.json` | Un post de `/api/posts` (sin campos extra) |
| `error.schema.json` | Toda respuesta de error (4xx): `error` y, si aplica, `details` por campo |

**Uso:** en los tests de API, después de verificar el status, se valida el cuerpo contra su contrato (`post`, o `error` en las respuestas 4xx). Si no cumple, el error lista cada violación con su ruta (p. ej. `/title: must NOT have fewer than 1 characters`).

**Ubicación:** los stacks buscan los esquemas en `automation/funcional/contracts/`. Si copiás un stack a otro repo, copiá también esta carpeta o definí `CONTRACTS_DIR` con su ruta.

**Nuevo contrato:** agregar `<recurso>.schema.json` acá y validarlo por nombre desde los tests.

Estado: funcional.
