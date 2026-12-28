import { expect, test } from '../../src/fixtures';
import { Post } from '../../src/api/posts-client';
import { assertContract } from '../../src/contracts/contract';
import { newPost } from '../../src/data/post-data';

test.describe('US1 · API de posts', () => {
  test('@US1-S01 obtener un post existente devuelve el recurso completo', { tag: '@api' }, async ({ posts, postData }) => {
    const existente = await postData.create();

    const response = await posts.get(existente.id);

    expect(response.status()).toBe(200);
    const post: Post = await response.json();
    assertContract('post', post);
    expect(post).toEqual(existente);
  });

  test('@US1-S02 crear un post devuelve 201 con los datos enviados', { tag: '@api' }, async ({ posts, postData }) => {
    const nuevo = newPost();

    const response = await posts.create(nuevo);

    expect(response.status()).toBe(201);
    const creado: Post = await response.json();
    postData.track(creado.id);
    assertContract('post', creado);
    expect(creado).toMatchObject(nuevo);
  });

  test('@US1-S05 crear un post sin token devuelve 401', { tag: '@api' }, async ({ anonymousPosts }) => {
    const response = await anonymousPosts.create(newPost());

    expect(response.status()).toBe(401);
  });

  test('@US1-S09 crear un post con un token inválido devuelve 401', { tag: '@api' }, async ({ invalidTokenPosts }) => {
    const response = await invalidTokenPosts.create(newPost());

    expect(response.status()).toBe(401);
  });
});
