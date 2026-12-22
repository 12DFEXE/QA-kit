"""Fixtures y filtro por ID de escenario.

Uso:
    uv run pytest -m api                 # solo capa API
    uv run pytest -m e2e                 # solo capa E2E
    uv run pytest --scenario US<n>-S<nn>  # solo un escenario (acepta varios, separados por coma)
"""

import pytest

from qakit import config, qa_rule
from qakit.api.posts_client import PostsClient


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


# --- API ---

@pytest.fixture
def posts_client():
    client = PostsClient()
    yield client
    client.close()
