"""US1 · posts, capa component: la app corre dentro del test (TestClient), con store y tokens reemplazados."""

import secrets

import pytest
from fastapi.testclient import TestClient

from posts_service.app import MemoryPostStore, app, get_store, get_tokens

pytestmark = pytest.mark.component


class SpyStore(MemoryPostStore):
    """Store en memoria que además registra lo que se guardó."""

    def __init__(self) -> None:
        super().__init__()
        self.added: list[dict] = []

    def add(self, data):
        self.added.append(data)
        return super().add(data)


class FakeTokens:
    def __init__(self, valid: str) -> None:
        self.valid = valid

    def is_valid(self, token: str) -> bool:
        return token == self.valid


@pytest.fixture
def component():
    token = secrets.token_hex(16)  # solo vive en este test
    store = SpyStore()
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_tokens] = lambda: FakeTokens(token)
    with TestClient(app) as client:
        client.headers["Authorization"] = f"Bearer {token}"
        yield client, store
    app.dependency_overrides.clear()


@pytest.mark.scenario("US1-S06")
def test_US1_S06_crear_post_con_datos_invalidos_devuelve_400_y_no_lo_guarda(component) -> None:
    client, store = component

    response = client.post("/api/posts", json={"userId": 0, "title": "   ", "body": "qa-kit"})

    assert response.status_code == 400
    detail = " | ".join(response.json()["details"])
    assert "userId" in detail
    assert "title" in detail
    assert store.added == []
