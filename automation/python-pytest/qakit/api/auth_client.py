"""Cliente de /api/auth."""

import requests

from qakit import config
from qakit.api.http_log import logged_session


class AuthClient:
    def __init__(self, base_url: str = config.API_BASE_URL, timeout: float = 15) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._session = logged_session()

    def login(self, username: str, password: str) -> requests.Response:
        return self._session.post(
            f"{self._base_url}/api/auth/login", json={"username": username, "password": password}, timeout=self._timeout
        )

    def close(self) -> None:
        self._session.close()


def login_quietly(creds: config.Credentials, base_url: str = config.API_BASE_URL) -> requests.Response:
    """Ingresa sin registrar nada en el log; falla con un mensaje claro si no puede."""
    response = requests.post(
        f"{base_url.rstrip('/')}/api/auth/login", json={"username": creds.username, "password": creds.password}, timeout=15
    )
    if response.status_code != 200:
        raise RuntimeError(f"No se pudo iniciar sesión: {response.status_code}")
    return response
