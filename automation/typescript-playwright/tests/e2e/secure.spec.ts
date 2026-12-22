import { expect, test } from '../../src/fixtures';
import { env } from '../../src/config/env';

test.describe('US2 · Área privada', () => {
  // La sesión llega lista desde tests/setup: el test no pasa por la pantalla de login.
  test('@US2-S03 un usuario que ingresó ve su nombre en el área privada', { tag: '@e2e' }, async ({ securePage }) => {
    await securePage.open();

    await expect(securePage.welcome).toHaveText(`Hola, ${env.credentials().username}`);
  });
});
