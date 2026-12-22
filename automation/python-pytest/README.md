# python-pytest

Plantilla de automatización en Python con pytest: capa **API** (requests) y capa **E2E** (pytest-playwright).

**Requisitos:** Python 3.11+ y [uv](https://docs.astral.sh/uv/).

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

**Configuración:** `UI_BASE_URL`, `API_BASE_URL` y `HEADLESS=false`. Los secretos van en variables de entorno, nunca en el repo.

**Reportes:** `reports/junit.xml`. Cada caso lleva `<property name="scenario" value="US<n>-S<nn>"/>`, que lee `sdd verify`.

Estado: funcional. Ejemplos contra una demo pública.
