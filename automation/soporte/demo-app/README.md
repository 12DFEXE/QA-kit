# demo-app — Aplicación de prueba local

Servidor propio (Node, sin dependencias) contra el que corren los ejemplos de los 4 stacks. Reemplaza a las demos públicas: no depende de la red y tiene login, así los ejemplos muestran autenticación real.

**Requisitos:** Node 20+.

```bash
# bash
QA_USER=qa-bot QA_PASSWORD='<la que quieras>' node demo-app/server.js
# PowerShell
$env:QA_USER='qa-bot'; $env:QA_PASSWORD='<la que quieras>'; node demo-app/server.js
```

Escucha en `http://localhost:3000` (`DEMO_PORT` para cambiarlo). También se puede levantar dentro de un test, sin entorno: `require('./server.js').createApp({ user, password, store })` devuelve el servidor sin abrir ningún puerto, con el store de posts reemplazable (lo usa [component/node-test](../../componente/node-test/)). Los tests usan las mismas `QA_USER` / `QA_PASSWORD`: definilas en la terminal o en el `.env` del stack (ver `.env.example`). En CI se genera una clave aleatoria por corrida (`.github/actions/demo-app`).

| Ruta | Qué hace |
|---|---|
| `GET /api/health` | Estado del servidor |
| `POST /api/auth/login` | `{username, password}` → 200 `{token, user}` · 401 si no coinciden · 400 si faltan |
| `GET /api/posts` · `GET /api/posts/:id` | Lista / un post (404 si no existe) |
| `POST /api/posts` | Crea un post. Requiere `Authorization: Bearer <token>` (401 sin token, 400 si faltan campos) |
| `DELETE /api/posts/:id` | Borra un post. Requiere token (204 / 404) |
| `/add_remove_elements/` · `/dropdown` | Páginas para los E2E de US1 |
| `/login` · `/secure` · `/logout` | Login por formulario y área privada (US2) |

Los datos viven en memoria: al reiniciar, vuelve al estado inicial (un post con id 1).

Estado: funcional.
