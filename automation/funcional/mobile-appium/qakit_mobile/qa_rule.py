"""Regla del kit: cada test tiene exactamente un ID US<n>-S<nn>, exactamente una capa y, en este proyecto, la etiqueta mobile.

La aplica tests/conftest.py al recolectar los tests: si alguno la rompe, la corrida no arranca.
"""

import re

ID = re.compile(r"^US\d+-S\d{2,}$")
LAYERS = ("e2e",)  # en un celular se prueban recorridos del usuario: la API se prueba en los proyectos web


def violations(scenario_ids: list[str], layers: list[str], folder: str | None, mobile: bool) -> list[str]:
    errors = []
    if len(scenario_ids) != 1 or not ID.match(scenario_ids[0]):
        errors.append(f"debe tener un único @pytest.mark.scenario('US<n>-S<nn>') (tiene: {', '.join(scenario_ids) or 'ninguno'})")
    if len(layers) != 1:
        errors.append(f"debe tener una única capa {'/'.join(LAYERS)} (tiene: {', '.join(layers) or 'ninguna'})")
    elif folder and folder != layers[0]:
        errors.append(f"la capa {layers[0]} no coincide con la carpeta tests/{folder}")
    if not mobile:
        errors.append("debe tener @pytest.mark.mobile (es la etiqueta @mobile del escenario)")
    return errors
