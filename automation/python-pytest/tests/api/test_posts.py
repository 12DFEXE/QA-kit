"""US1 · API de posts"""

import pytest

from qakit.api.posts_client import PostsClient
from qakit.contracts import assert_contract
from qakit.data.posts import PostData, new_post

pytestmark = pytest.mark.api


@pytest.mark.scenario("US1-S01")
def test_obtener_post_existente_devuelve_recurso_completo(posts_client: PostsClient, post_data: PostData) -> None:
    existente = post_data.create()

    response = posts_client.get(existente["id"])

    assert response.status_code == 200
    post = response.json()
    assert_contract("post", post)
    assert post == existente


@pytest.mark.scenario("US1-S02")
def test_crear_post_devuelve_201_con_datos_enviados(posts_client: PostsClient, post_data: PostData) -> None:
    nuevo = new_post()

    response = posts_client.create(nuevo)

    assert response.status_code == 201
    creado = response.json()
    post_data.track(creado["id"])
    assert_contract("post", creado)
    assert {k: creado[k] for k in nuevo} == nuevo


@pytest.mark.scenario("US1-S05")
def test_crear_post_sin_token_devuelve_401(anonymous_posts_client: PostsClient) -> None:
    response = anonymous_posts_client.create(new_post())

    assert response.status_code == 401


@pytest.mark.scenario("US1-S09")
def test_crear_post_con_token_invalido_devuelve_401() -> None:
    client = PostsClient(token="token-invalido-qa-kit")
    try:
        response = client.create(new_post())
    finally:
        client.close()

    assert response.status_code == 401
