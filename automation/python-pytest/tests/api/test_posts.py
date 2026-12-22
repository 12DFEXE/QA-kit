"""US1 · API de posts"""

import pytest

from qakit.api.posts_client import NewPost, PostsClient

pytestmark = pytest.mark.api


@pytest.mark.scenario("US1-S01")
def test_obtener_post_existente_devuelve_recurso_completo(posts_client: PostsClient) -> None:
    response = posts_client.get(1)

    assert response.status_code == 200
    post = response.json()
    assert post["id"] == 1
    assert isinstance(post["userId"], int)
    assert post["title"].strip()
    assert post["body"].strip()


@pytest.mark.scenario("US1-S02")
def test_crear_post_devuelve_201_con_datos_enviados(posts_client: PostsClient) -> None:
    nuevo: NewPost = {"userId": 1, "title": "qa-kit", "body": "post de prueba"}

    response = posts_client.create(nuevo)

    assert response.status_code == 201
    creado = response.json()
    assert {k: creado[k] for k in nuevo} == nuevo
    assert isinstance(creado["id"], int)


@pytest.mark.scenario("US1-S05")
def test_crear_post_sin_token_devuelve_401(anonymous_posts_client: PostsClient) -> None:
    response = anonymous_posts_client.create({"userId": 1, "title": "sin token", "body": "-"})

    assert response.status_code == 401
