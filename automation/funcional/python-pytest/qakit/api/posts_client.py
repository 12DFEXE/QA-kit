"""Cliente del recurso /api/posts. Los tests hablan con la API solo a través de clientes como este.

Con token envía Authorization: Bearer; sin token sirve para probar los 401.
"""

from typing import TypedDict

import requests

from qakit import config
from qakit.api.http_log import logged_session


class NewPost(TypedDict):
    userId: int
    title: str
    body: str


class PostsClient:
    def __init__(self, token: str | None = None, base_url: str = config.API_BASE_URL, timeout: float = 15) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._session = logged_session()
        if token:
            self._session.headers["Authorization"] = f"Bearer {token}"

    def list(self) -> requests.Response:
        return self._session.get(f"{self._base_url}/api/posts", timeout=self._timeout)

    def get(self, post_id: int) -> requests.Response:
        return self._session.get(f"{self._base_url}/api/posts/{post_id}", timeout=self._timeout)

    def create(self, post: NewPost) -> requests.Response:
        return self._session.post(f"{self._base_url}/api/posts", json=post, timeout=self._timeout)

    def delete(self, post_id: int) -> requests.Response:
        return self._session.delete(f"{self._base_url}/api/posts/{post_id}", timeout=self._timeout)

    def close(self) -> None:
        self._session.close()
