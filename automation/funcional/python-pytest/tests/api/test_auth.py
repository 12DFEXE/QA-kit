"""US2 · Acceso con usuario y clave"""

import re

import pytest

from qakit import config
from qakit.api.auth_client import AuthClient
from qakit.contracts import assert_contract

pytestmark = pytest.mark.api


@pytest.mark.scenario("US2-S01")
def test_ingresar_con_credenciales_validas_devuelve_token(auth_client: AuthClient) -> None:
    creds = config.credentials()

    response = auth_client.login(creds.username, creds.password)

    assert response.status_code == 200
    assert re.fullmatch(r"\S{16,}", response.json()["token"])


@pytest.mark.scenario("US2-S02")
def test_ingresar_con_clave_incorrecta_devuelve_401(auth_client: AuthClient) -> None:
    response = auth_client.login(config.credentials().username, "clave-incorrecta")

    assert response.status_code == 401


@pytest.mark.scenario("US2-S06")
def test_ingresar_sin_usuario_o_sin_clave_devuelve_400(auth_client: AuthClient) -> None:
    username = config.credentials().username

    for user, password in ((username, ""), ("", "una-clave")):
        response = auth_client.login(user, password)

        assert response.status_code == 400
        assert_contract("error", response.json())
