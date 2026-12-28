"""Servicio de posts de ejemplo. Las dependencias (store y validación de tokens) entran por Depends:
un test de componente las reemplaza con app.dependency_overrides."""

from __future__ import annotations

import itertools
import os
import threading
from typing import Any

from fastapi import Depends, FastAPI, Header
from fastapi.responses import JSONResponse


class MemoryPostStore:
    def __init__(self) -> None:
        self._posts: dict[int, dict[str, Any]] = {}
        self._ids = itertools.count(1)
        self._lock = threading.Lock()

    def add(self, data: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            post = {"id": next(self._ids), **data}
            self._posts[post["id"]] = post
        return post

    def get(self, post_id: int) -> dict[str, Any] | None:
        return self._posts.get(post_id)


class TokenValidator:
    """Acepta el token de la variable de entorno POSTS_TOKEN."""

    def is_valid(self, token: str) -> bool:
        expected = os.environ.get("POSTS_TOKEN", "")
        return bool(expected) and token == expected


_store = MemoryPostStore()
_tokens = TokenValidator()


def get_store() -> MemoryPostStore:
    return _store


def get_tokens() -> TokenValidator:
    return _tokens


def errors(p: dict[str, Any]) -> list[str]:
    out = []
    user_id = p.get("userId")
    if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id < 1:
        out.append("userId debe ser un entero positivo")
    if not isinstance(p.get("title"), str) or not p["title"].strip():
        out.append("title es obligatorio")
    if not isinstance(p.get("body"), str):
        out.append("body debe ser texto")
    return out


app = FastAPI(title="posts-service")


@app.post("/api/posts")
def create_post(payload: dict[str, Any], authorization: str = Header(default=""),
                store: MemoryPostStore = Depends(get_store), tokens: TokenValidator = Depends(get_tokens)):
    token = authorization[7:].strip() if authorization.lower().startswith("bearer ") else ""
    if not tokens.is_valid(token):
        return JSONResponse({"error": "falta un token válido"}, status_code=401)
    details = errors(payload)
    if details:
        return JSONResponse({"error": "datos inválidos", "details": details}, status_code=400)
    data = {k: payload[k] for k in ("userId", "title", "body")}
    return JSONResponse(store.add(data), status_code=201)


@app.get("/api/posts/{post_id}")
def get_post(post_id: int, store: MemoryPostStore = Depends(get_store)):
    post = store.get(post_id)
    return post if post else JSONResponse({"error": "no existe"}, status_code=404)
