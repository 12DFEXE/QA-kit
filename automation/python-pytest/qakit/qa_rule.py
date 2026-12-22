"""Regla del kit: cada test tiene exactamente un ID US<n>-S<nn> y exactamente una capa.

La aplica tests/conftest.py al recolectar los tests: si alguno la rompe, la corrida no arranca.
"""

import re

ID = re.compile(r"^US\d+-S\d{2,}$")
LAYERS = ("unit", "api", "e2e")


def violations(scenario_ids: list[str], layers: list[str], folder: str | None) -> list[str]:
    """scenario_ids: args de los markers scenario; layers: markers de capa; folder: carpeta tests/<folder>/."""
    errors = []
    if len(scenario_ids) != 1 or not ID.match(scenario_ids[0]):
        errors.append(f"debe tener un único @pytest.mark.scenario('US<n>-S<nn>') (tiene: {', '.join(scenario_ids) or 'ninguno'})")
    if len(layers) != 1:
        errors.append(f"debe tener una única capa {'/'.join(LAYERS)} (tiene: {', '.join(layers) or 'ninguna'})")
    elif folder in LAYERS and folder != layers[0]:
        errors.append(f"la capa {layers[0]} no coincide con la carpeta tests/{folder}")
    return errors
