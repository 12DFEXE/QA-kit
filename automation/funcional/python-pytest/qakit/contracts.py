"""Valida respuestas contra los contratos compartidos (automation/funcional/contracts/<nombre>.schema.json, o CONTRACTS_DIR).

Uso: ``assert_contract("post", body)`` → si no cumple, el test falla listando cada violación.
"""

import json
import os
from functools import cache
from pathlib import Path

from jsonschema import Draft7Validator

from qakit.config import ROOT

CONTRACTS_DIR = Path(os.environ.get("CONTRACTS_DIR") or ROOT.parent / "contracts")


@cache
def _validator(name: str) -> Draft7Validator:
    file = CONTRACTS_DIR / f"{name}.schema.json"
    if not file.exists():
        raise FileNotFoundError(f'No existe el contrato "{name}" ({file}). Definí CONTRACTS_DIR si moviste la carpeta.')
    return Draft7Validator(json.loads(file.read_text(encoding="utf-8")))


def contract_errors(name: str, data: object) -> list[str]:
    """Violaciones del contrato (lista vacía = cumple)."""
    errors = sorted(_validator(name).iter_errors(data), key=lambda e: list(e.absolute_path))
    return [f"/{'/'.join(map(str, e.absolute_path))}: {e.message}" for e in errors]


def assert_contract(name: str, data: object) -> None:
    """Falla el test con la lista completa de violaciones si ``data`` no cumple el contrato."""
    errors = contract_errors(name, data)
    if errors:
        raise AssertionError(f'La respuesta no cumple el contrato "{name}":\n - ' + "\n - ".join(errors))
