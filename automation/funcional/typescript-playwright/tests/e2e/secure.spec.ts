import { expect, test } from '../../src/fixtures';
import { env } from '../../src/config/env';

test.describe('US2 · Área privada', () => {
  // La sesión llega lista desde tests/setup: el test no pasa por la pantalla de login.
  test('@US2-S03 un usuario que ingresó ve su nombre en el área privada', { tag: '@e2e' }, async ({ securePage }) => {
    await securePage.open();

    await expect(securePage.welcome).toHaveText(`Hola, ${env.credentials().username}`);
  });
});

test.describe('US2 · Área privada sin sesión', () => {
  // Contexto sin la sesión guardada: el usuario no ingresó.
  test.use({ storageState: { cookies: [], origins: [] } });

  test('@US2-S04 sin sesión el área privada redirige al login', { tag: '@e2e' }, async ({ securePage }) => {
    await securePage.open();

    await expect.poll(() => securePage.currentPath()).toBe('/login');
  });
});
