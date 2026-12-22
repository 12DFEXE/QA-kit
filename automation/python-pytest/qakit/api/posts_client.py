"""Cliente del recurso /posts. Los tests hablan con la API solo a través de clientes como este."""

import logging
from typing import TypedDict

import requests

from qakit import config

log = logging.getLogger("qakit.api")
SENSITIVE = {"authorization", "cookie", "set-cookie", "x-api-key"}
MAX_BODY = 2000


class NewPost(TypedDict):
    userId: int
    title: str
    body: str


def _headers(headers) -> str:
    return "".join(f"\n   {k}: {'***' if k.lower() in SENSITIVE else v}" for k, v in headers.items())


def _body(body) -> str:
    if not body:
        return ""
    text = body.decode("utf-8", "replace") if isinstance(body, bytes) else str(body)
    return "\n   " + (text[:MAX_BODY] + "…(truncado)" if len(text) > MAX_BODY else text)


def _log_exchange(response: requests.Response, *args, **kwargs) -> None:
    """Hook de requests: deja request y response en el log (pytest lo muestra si el test falla)."""
    req = response.request
    log.info("→ %s %s%s%s", req.method, req.url, _headers(req.headers), _body(req.body))
    log.info("← %s %s%s%s", response.status_code, response.reason, _headers(response.headers), _body(response.text))


class PostsClient:
    def __init__(self, base_url: str = config.API_BASE_URL, timeout: float = 15) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._session = requests.Session()
        self._session.hooks["response"].append(_log_exchange)

    def get(self, post_id: int) -> requests.Response:
        return self._session.get(f"{self._base_url}/posts/{post_id}", timeout=self._timeout)

    def create(self, post: NewPost) -> requests.Response:
        return self._session.post(f"{self._base_url}/posts", json=post, timeout=self._timeout)

    def close(self) -> None:
        self._session.close()
