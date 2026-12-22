import { expect, test } from '../../src/fixtures';
import { NewPost, Post } from '../../src/api/posts-client';

test.describe('US1 · API de posts', () => {
  test('@US1-S01 obtener un post existente devuelve el recurso completo', { tag: '@api' }, async ({ posts }) => {
    const response = await posts.get(1);

    expect(response.status()).toBe(200);
    const post: Post = await response.json();
    expect(post.id).toBe(1);
    expect(post.userId).toEqual(expect.any(Number));
    expect(post.title).toEqual(expect.any(String));
    expect(post.body).toEqual(expect.any(String));
  });

  test('@US1-S02 crear un post devuelve 201 con los datos enviados', { tag: '@api' }, async ({ posts }) => {
    const nuevo: NewPost = { userId: 1, title: 'qa-kit', body: 'post de prueba' };

    const response = await posts.create(nuevo);

    expect(response.status()).toBe(201);
    const creado: Post = await response.json();
    expect(creado).toMatchObject(nuevo);
    expect(creado.id).toEqual(expect.any(Number));
  });

  test('@US1-S05 crear un post sin token devuelve 401', { tag: '@api' }, async ({ anonymousPosts }) => {
    const response = await anonymousPosts.create({ userId: 1, title: 'sin token', body: '-' });

    expect(response.status()).toBe(401);
  });
});
