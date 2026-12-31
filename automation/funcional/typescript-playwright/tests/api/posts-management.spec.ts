import { expect, test } from '../../src/fixtures';
import { Post } from '../../src/api/posts-client';
import { assertContract } from '../../src/contracts/contract';

/** Un ID que la API no asignó nunca. */
const MISSING_ID = 999_999_999;

test.describe('US3 · Gestión de posts por API', () => {
  test('@US3-S01 consultar un post que no existe devuelve 404 con el formato de error', { tag: '@api' }, async ({ posts }) => {
    const response = await posts.get(MISSING_ID);

    expect(response.status()).toBe(404);
    assertContract('error', await response.json());
  });

  test('@US3-S02 listar los posts incluye el creado y cada uno cumple el contrato', { tag: '@api' }, async ({ posts, postData }) => {
    const creado = await postData.create();

    const response = await posts.list();

    expect(response.status()).toBe(200);
    const lista: Post[] = await response.json();
    expect(Array.isArray(lista)).toBe(true);
    lista.forEach((post) => assertContract('post', post));
    expect(lista).toContainEqual(creado);
  });

  test('@US3-S03 borrar un post devuelve 204 y después ya no existe', { tag: '@api' }, async ({ posts, postData }) => {
    const creado = await postData.create();

    const response = await posts.delete(creado.id);

    expect(response.status()).toBe(204);
    expect((await posts.get(creado.id)).status()).toBe(404);
  });

  test('@US3-S04 borrar un post sin token devuelve 401 y el post sigue existiendo', { tag: '@api' }, async ({ posts, anonymousPosts, postData }) => {
    const creado = await postData.create();

    const response = await anonymousPosts.delete(creado.id);

    expect(response.status()).toBe(401);
    assertContract('error', await response.json());
    expect((await posts.get(creado.id)).status()).toBe(200);
  });

  test('@US3-S05 borrar un post que no existe devuelve 404', { tag: '@api' }, async ({ posts }) => {
    const response = await posts.delete(MISSING_ID);

    expect(response.status()).toBe(404);
    assertContract('error', await response.json());
  });
});
