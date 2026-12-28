"""Fixtures y filtro por ID de escenario.

Uso:
    uv run pytest -m api                 # solo capa API
    uv run pytest -m e2e                 # solo capa E2E
    uv run pytest --scenario US<n>-S<nn>  # solo un escenario (acepta varios, separados por coma)
"""

from urllib.parse import urlparse

import pytest

from qakit import config, qa_rule
from qakit.api.auth_client import AuthClient, login_quietly
from qakit.api.posts_client import PostsClient
from qakit.data.posts import PostData


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--scenario",
        action="store",
        default=None,
        help="Ejecutar solo estos IDs de escenario, p. ej. US<n>-S<nn>,US<n>-S<nn> (con o sin @).",
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    # Regla del kit: un ID y una capa por test. Si algún test la rompe, la corrida no arranca.
    errors = []
    for item in items:
        ids = [m.args[0] if m.args else "" for m in item.iter_markers("scenario")]
        layers = sorted({layer for layer in qa_rule.LAYERS if item.get_closest_marker(layer)})
        parts = item.path.relative_to(config.rootpath).parts
        folder = parts[1] if len(parts) > 2 and parts[0] == "tests" else None
        errors += [f"{item.nodeid}: {e}" for e in qa_rule.violations(ids, layers, folder)]
        # El ID viaja al reporte JUnit como <property name="scenario" value="US1-S01"/>
        if ids:
            item.user_properties.append(("scenario", ids[0]))
    if errors:
        raise pytest.UsageError("Regla del kit QA:\n - " + "\n - ".join(errors))

    wanted = config.getoption("--scenario")
    if not wanted:
        return
    ids = {s.strip().lstrip("@") for s in wanted.split(",") if s.strip()}
    selected, deselected = [], []
    for item in items:
        marker = item.get_closest_marker("scenario")
        (selected if marker and marker.args[0] in ids else deselected).append(item)
    if deselected:
        config.hook.pytest_deselected(items=deselected)
    items[:] = selected


# --- E2E (pytest-playwright) ---

@pytest.fixture(scope="session")
def base_url() -> str:
    return config.UI_BASE_URL


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args: dict) -> dict:
    return {**browser_type_launch_args, "headless": config.HEADLESS}


@pytest.fixture(scope="session")
def ui_session_state(user_login) -> dict:
    """Cookies de sesión del usuario de prueba, en formato storage_state de Playwright.

    Para que un módulo E2E arranque ya logueado (sin pasar por la pantalla de login):
        @pytest.fixture
        def browser_context_args(browser_context_args, ui_session_state):
            return {**browser_context_args, "storage_state": ui_session_state}
    """
    host = urlparse(config.UI_BASE_URL).hostname
    cookies = [
        {"name": c.name, "value": c.value, "domain": host, "path": c.path or "/", "httpOnly": True, "secure": False, "sameSite": "Lax"}
        for c in user_login.cookies
    ]
    return {"cookies": cookies, "origins": []}


# --- API ---

@pytest.fixture(scope="session")
def user_login():
    """Ingresa UNA vez por corrida (sin log) y reutiliza token y cookie en todos los tests."""
    return login_quietly(config.credentials())


@pytest.fixture
def posts_client(user_login):
    """Cliente de posts autenticado con el token del usuario de prueba."""
    client = PostsClient(token=user_login.json()["token"])
    yield client
    client.close()


@pytest.fixture
def post_data(posts_client):
    """Crea posts de prueba por API y los borra al terminar el test, pase o falle."""
    data = PostData(posts_client)
    yield data
    data.cleanup()


@pytest.fixture
def anonymous_posts_client():
    """Cliente de posts SIN token, para probar los 401."""
    client = PostsClient()
    yield client
    client.close()


@pytest.fixture
def auth_client():
    client = AuthClient()
    yield client
    client.close()
