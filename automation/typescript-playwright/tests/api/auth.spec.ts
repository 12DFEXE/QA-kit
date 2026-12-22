import { expect, test } from '../../src/fixtures';
import { env } from '../../src/config/env';

test.describe('US2 · Acceso con usuario y clave', () => {
  test('@US2-S01 ingresar con credenciales válidas devuelve un token', { tag: '@api' }, async ({ auth }) => {
    const response = await auth.login(env.credentials());

    expect(response.status()).toBe(200);
    expect((await response.json()).token).toMatch(/^\S{16,}$/);
  });

  test('@US2-S02 ingresar con una clave incorrecta devuelve 401', { tag: '@api' }, async ({ auth }) => {
    const { username } = env.credentials();

    const response = await auth.login({ username, password: 'clave-incorrecta' });

    expect(response.status()).toBe(401);
  });
});
