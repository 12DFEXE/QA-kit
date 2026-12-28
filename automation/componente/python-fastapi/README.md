# componente/python-fastapi

Test de componente con pytest y `TestClient` de FastAPI.

```bash
uv run pytest     # deja reports/junit.xml
```

- `posts_service/app.py` es un servicio de ejemplo que replica la validación del alta de posts de la demo-app. Sus dependencias (store y validación de tokens) entran con `Depends`.
- El test las reemplaza con `app.dependency_overrides` (un store espía y un validador que acepta solo el token que genera el test) y llama a la app en el proceso, sin servidor.
- Requiere Python 3.11+ (lo pide FastAPI) y [uv](https://docs.astral.sh/uv/).

Escenario: `@US1-S06` (ver [component](../README.md)). Estado: funcional.
