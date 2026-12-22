"""Configuración por entorno.

Prioridad (gana el primero con valor):
  1. variables de entorno reales (CI, terminal)
  2. archivo .env.<TEST_ENV> en la raíz del stack (p. ej. .env.qa)
  3. archivo .env en la raíz del stack
  4. valores por defecto (demo-app local)

Los .env no se suben a git (ver .env.example). Nunca escribir credenciales en el código.
"""

import os
import re
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
_LINE = re.compile(r"^\s*(?:export\s+)?([A-Z][A-Z0-9_]*)\s*=\s*(.*?)\s*$")

TEST_ENV = os.environ.get("TEST_ENV") or "local"


def _read(name: str) -> dict[str, str]:
    path = ROOT / name
    if not path.is_file():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = _LINE.match(line)
        if m and not line.lstrip().startswith("#"):
            out[m.group(1)] = re.sub(r"^(['\"])(.*)\1$", r"\2", m.group(2))
    return out


_FILE_VARS = {**_read(".env"), **_read(f".env.{TEST_ENV}")}


def _get(name: str, fallback: str = "") -> str:
    return os.environ.get(name) or _FILE_VARS.get(name) or fallback


class Credentials(NamedTuple):
    username: str
    password: str

    def __repr__(self) -> str:  # nunca mostrar la clave en logs ni en reportes de pytest
        return f"Credentials(username={self.username!r}, password='***')"


UI_BASE_URL = _get("UI_BASE_URL", "http://localhost:3000")
API_BASE_URL = _get("API_BASE_URL", "http://localhost:3000")
HEADLESS = _get("HEADLESS", "true").lower() != "false"


def credentials() -> Credentials:
    """Usuario de prueba. Falla con un mensaje claro si no está configurado."""
    user, password = _get("QA_USER"), _get("QA_PASSWORD")
    if not user or not password:
        raise RuntimeError(
            f'Faltan QA_USER y QA_PASSWORD para el entorno "{TEST_ENV}" (variables de entorno o .env; ver .env.example).'
        )
    return Credentials(user, password)
