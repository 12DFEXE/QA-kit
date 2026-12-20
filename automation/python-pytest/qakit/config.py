"""Configuración por variables de entorno.

Nunca escribir credenciales acá: los secretos se pasan por el entorno
(o por el gestor de secretos del CI).
"""

import os


def _get(name: str, fallback: str) -> str:
    return os.environ.get(name) or fallback


UI_BASE_URL = _get("UI_BASE_URL", "https://the-internet.herokuapp.com")
API_BASE_URL = _get("API_BASE_URL", "https://jsonplaceholder.typicode.com")
HEADLESS = _get("HEADLESS", "true").lower() != "false"
