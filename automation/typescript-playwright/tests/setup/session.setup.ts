import { test as setup } from '@playwright/test';
import { AuthClient } from '../../src/api/auth-client';
import { env } from '../../src/config/env';
import { SESSION_FILE } from '../../src/config/paths';

/**
 * Ingresa UNA vez por API y guarda la sesión (cookies) para que los tests E2E arranquen
 * ya logueados, sin pasar por la pantalla de login. No es un escenario: no lleva ID.
 */
setup('sesión de usuario de prueba', async ({ request }) => {
  await new AuthClient(request).token(env.credentials());
  await request.storageState({ path: SESSION_FILE });
});
