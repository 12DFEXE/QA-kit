"""Sesión de Appium, regla del kit, filtro por ID y evidencia al fallar.

Uso:
    uv run pytest                          # todos los escenarios mobile
    uv run pytest --scenario US<n>-S<nn>   # solo un escenario (acepta varios, separados por coma)
"""

from pathlib import Path

import pytest

from qakit_mobile import qa_rule
from qakit_mobile.driver import start_session

ARTIFACTS = Path(__file__).resolve().parents[1] / "reports" / "artifacts"


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--scenario", action="store", default=None,
                     help="Ejecutar solo estos IDs de escenario, p. ej. US<n>-S<nn>,US<n>-S<nn> (con o sin @).")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    # Regla del kit: un ID, una capa y la etiqueta mobile por test. Si algún test la rompe, la corrida no arranca.
    errors = []
    for item in items:
        ids = [m.args[0] if m.args else "" for m in item.iter_markers("scenario")]
        layers = sorted({layer for layer in qa_rule.LAYERS if item.get_closest_marker(layer)})
        parts = item.path.relative_to(config.rootpath).parts
        folder = parts[1] if len(parts) > 2 and parts[0] == "tests" else None
        errors += [f"{item.nodeid}: {e}" for e in qa_rule.violations(ids, layers, folder, bool(item.get_closest_marker("mobile")))]
        if ids:  # el ID viaja al reporte JUnit como <property name="scenario" value="US1-S10"/>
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


@pytest.fixture(scope="session")
def driver():
    """Una sesión de Appium por corrida: levantar Chrome en el emulador es lo más lento."""
    session = start_session()
    yield session
    session.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed and "driver" in item.funcargs:
        ARTIFACTS.mkdir(parents=True, exist_ok=True)
        name = item.nodeid.replace("/", "_").replace("::", "__")
        try:  # evidencia: captura de pantalla del celular y el HTML de la página
            item.funcargs["driver"].save_screenshot(str(ARTIFACTS / f"{name}.png"))
            (ARTIFACTS / f"{name}.html").write_text(item.funcargs["driver"].page_source, encoding="utf-8")
        except Exception as exc:  # la evidencia nunca tapa el error original
            report.sections.append(("evidencia", f"no se pudo guardar: {exc}"))
