"""Cliente del recurso /posts. Los tests hablan con la API solo a través de clientes como este."""

from typing import TypedDict

import requests

from qakit import config


class NewPost(TypedDict):
    userId: int
    title: str
    body: str


class PostsClient:
    def __init__(self, base_url: str = config.API_BASE_URL, timeout: float = 15) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._session = requests.Session()

    def get(self, post_id: int) -> requests.Response:
        return self._session.get(f"{self._base_url}/posts/{post_id}", timeout=self._timeout)

    def create(self, post: NewPost) -> requests.Response:
        return self._session.post(f"{self._base_url}/posts", json=post, timeout=self._timeout)

    def close(self) -> None:
        self._session.close()
