"""Datos de prueba de posts: builder con datos únicos y registro para borrarlos al final del test."""

import logging
import time
import uuid

from qakit.api.posts_client import NewPost, PostsClient

log = logging.getLogger(__name__)


def unique_suffix() -> str:
    """Sufijo único por llamada: evita choques entre tests en paralelo y corridas repetidas."""
    return f"{int(time.time() * 1000):x}-{uuid.uuid4().hex[:6]}"


def new_post(**overrides) -> NewPost:
    """Builder de un post válido con datos únicos. Se pisan solo los campos que importan al test."""
    post: NewPost = {"userId": 1, "title": f"qa-kit {unique_suffix()}", "body": "post de prueba del kit"}
    post.update(overrides)  # type: ignore[typeddict-item]
    return post


class PostData:
    """Crea posts por API (precondición del test) y borra todo lo creado o registrado al terminar."""

    def __init__(self, posts: PostsClient) -> None:
        self._posts = posts
        self._created: list[int] = []

    def create(self, **overrides) -> dict:
        """Crea un post por API y lo registra para borrarlo al final."""
        response = self._posts.create(new_post(**overrides))
        assert response.status_code == 201, f"precondición: crear el post de prueba devolvió {response.status_code}"
        post = response.json()
        self._created.append(post["id"])
        return post

    def track(self, post_id: int) -> None:
        """Registra un post que creó el propio test, para borrarlo al final."""
        self._created.append(post_id)

    def cleanup(self) -> None:
        for post_id in self._created:
            status = self._posts.delete(post_id).status_code
            if status not in (204, 404):
                log.warning("No se pudo borrar el post %s: %s", post_id, status)
        self._created.clear()
