# python-pytest

Plantilla de automatización en Python con pytest: capa **API** (requests) y capa **E2E** (pytest-playwright).

**Requisitos:** Python 3.11+ y [uv](https://docs.astral.sh/uv/).

**Antes de correr:** levantar [demo-app](../../soporte/demo-app/) y definir `QA_USER` / `QA_PASSWORD` (las mismas que la demo-app).

```bash
uv sync                                  # crea .venv e instala dependencias
uv run playwright install chromium       # una vez
uv run pytest                            # toda la suite
uv run pytest -m api                     # solo capa API
uv run pytest --scenario US1-S03         # un escenario por ID (varios: US1-S01,US1-S03)
uv run pytest --scenario=@US1-S03        # con @ usar "=" (pytest toma "@x" suelto como archivo)
```

**Estructura:** `qakit/config.py` (variables de entorno), `qakit/api` (clientes de API), `qakit/pages` (page objects), `tests/conftest.py` (fixtures y filtro `--scenario`), `tests/api` y `tests/e2e`.

**Nuevo test:** `pytestmark = pytest.mark.api` en el módulo y `@pytest.mark.scenario("US<n>-S<nn>")` en cada test.

**Regla del kit:** si un test no tiene un único `scenario` y una única capa, o si la capa no coincide con su carpeta, pytest no arranca y lista los errores (`qakit/qa_rule.py`).

**Evidencia al fallar:** captura y trace de Playwright en `reports/artifacts`. API registra el request y la response en el log, que pytest muestra cuando el test falla. `Authorization` y `Cookie` quedan ocultos.

**Configuración:** copiar `.env.example` a `.env` (o `.env.<TEST_ENV>`) y completar `QA_USER` / `QA_PASSWORD`; las variables de entorno tienen prioridad. Ver [automation/README](../../README.md#configuración-por-entorno). Los `.env` no se versionan.

**Autenticación:** la fixture de sesión `user_login` hace login una sola vez; `posts_client` usa el token y `anonymous_posts_client` no. Los E2E que necesitan sesión piden `ui_session_state` como `storage_state` del contexto (ver `tests/e2e/test_secure.py`).

**Datos y contratos:** la fixture `post_data` crea posts únicos por API y los borra al terminar (`qakit/data/posts.py`, builder `new_post()`). `assert_contract("post", body)` valida contra `../contracts` con jsonschema (`qakit/contracts.py`).

**Reportes:** `reports/junit.xml`. Cada caso lleva `<property name="scenario" value="US<n>-S<nn>"/>`, que lee `sdd verify`.

Estado: funcional. Ejemplos contra la [demo-app](../../soporte/demo-app/) local.
