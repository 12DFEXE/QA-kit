"""Configuración por entorno.

Prioridad (gana el primero con valor):
  1. variables de entorno reales (CI, terminal)
  2. archivo .env.<TEST_ENV> en la raíz del proyecto (p. ej. .env.qa)
  3. archivo .env en la raíz del proyecto
  4. valores por defecto (demo-app local vista desde el emulador de Android)

Los .env no se suben a git (ver .env.example). Nunca escribir credenciales en el código.
"""

import os
import re
from pathlib import Path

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


APPIUM_URL = _get("APPIUM_URL", "http://127.0.0.1:4723")
# 10.0.2.2 es la máquina anfitriona vista desde el emulador de Android
UI_BASE_URL = _get("UI_BASE_URL", "http://10.0.2.2:3000").rstrip("/")
ANDROID_UDID = _get("ANDROID_UDID")
ANDROID_PLATFORM_VERSION = _get("ANDROID_PLATFORM_VERSION")
