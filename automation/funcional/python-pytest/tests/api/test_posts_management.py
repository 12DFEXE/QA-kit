"""US3 · Gestión de posts por API"""

import pytest

from qakit.api.posts_client import PostsClient
from qakit.contracts import assert_contract
from qakit.data.posts import PostData

pytestmark = pytest.mark.api

# Un ID que la API no asignó nunca.
MISSING_ID = 999_999_999


@pytest.mark.scenario("US3-S01")
def test_consultar_post_inexistente_devuelve_404(posts_client: PostsClient) -> None:
    response = posts_client.get(MISSING_ID)

    assert response.status_code == 404
    assert_contract("error", response.json())


@pytest.mark.scenario("US3-S02")
def test_listar_posts_incluye_el_creado_y_cumple_contrato(posts_client: PostsClient, post_data: PostData) -> None:
    creado = post_data.create()

    response = posts_client.list()

    assert response.status_code == 200
    lista = response.json()
    assert isinstance(lista, list)
    for post in lista:
        assert_contract("post", post)
    assert creado in lista


@pytest.mark.scenario("US3-S03")
def test_borrar_post_devuelve_204_y_ya_no_existe(posts_client: PostsClient, post_data: PostData) -> None:
    creado = post_data.create()

    response = posts_client.delete(creado["id"])

    assert response.status_code == 204
    assert posts_client.get(creado["id"]).status_code == 404


@pytest.mark.scenario("US3-S04")
def test_borrar_post_sin_token_devuelve_401_y_sigue_existiendo(
    posts_client: PostsClient, anonymous_posts_client: PostsClient, post_data: PostData
) -> None:
    creado = post_data.create()

    response = anonymous_posts_client.delete(creado["id"])

    assert response.status_code == 401
    assert_contract("error", response.json())
    assert posts_client.get(creado["id"]).status_code == 200


@pytest.mark.scenario("US3-S05")
def test_borrar_post_inexistente_devuelve_404(posts_client: PostsClient) -> None:
    response = posts_client.delete(MISSING_ID)

    assert response.status_code == 404
    assert_contract("error", response.json())
