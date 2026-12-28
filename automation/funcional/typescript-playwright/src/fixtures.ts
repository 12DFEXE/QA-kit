import { test as base, expect } from '@playwright/test';
import { AuthClient } from './api/auth-client';
import { PostsClient } from './api/posts-client';
import { env } from './config/env';
import { PostData } from './data/post-data';
import { AddRemovePage } from './pages/add-remove-page';
import { DropdownPage } from './pages/dropdown-page';
import { SecurePage } from './pages/secure-page';

const ID = /^@US\d+-S\d{2,}\b/;
const LAYERS = ['@unit', '@api', '@e2e'];

/**
 * Regla del kit, verificada en cada test antes de ejecutarlo:
 *  - el título empieza con un único ID @US<n>-S<nn>
 *  - tiene exactamente una capa (@unit, @api o @e2e) y coincide con el proyecto (carpeta)
 */
export function qaRuleViolations(title: string, tags: string[], project: string): string[] {
  const errors: string[] = [];
  const ids = title.match(/@US\d+-S\d+/g) ?? [];
  if (!ID.test(title)) errors.push(`el título debe empezar con el ID @US<n>-S<nn>: "${title}"`);
  if (ids.length > 1) errors.push(`el título tiene más de un ID: ${ids.join(', ')}`);
  const layers = tags.filter((t) => LAYERS.includes(t));
  if (layers.length !== 1) errors.push(`debe tener exactamente una capa (${LAYERS.join(', ')}); tiene: ${layers.join(', ') || 'ninguna'}`);
  else if (layers[0] !== `@${project}`) errors.push(`la capa ${layers[0]} no coincide con el proyecto "${project}" (carpeta tests/${project})`);
  return errors;
}

type TestFixtures = {
  qaRule: void;
  /** Cliente de posts autenticado con el token del usuario de prueba. */
  posts: PostsClient;
  /** Cliente de posts SIN token, para probar los 401. */
  anonymousPosts: PostsClient;
  /** Cliente de posts con un token que no existe (seguridad: credenciales inválidas). */
  invalidTokenPosts: PostsClient;
  /** Crea posts de prueba por API y los borra al terminar el test. */
  postData: PostData;
  auth: AuthClient;
  addRemovePage: AddRemovePage;
  dropdownPage: DropdownPage;
  securePage: SecurePage;
};

type WorkerFixtures = {
  /** Token del usuario de prueba: se pide UNA vez por worker y se reutiliza. */
  apiToken: string;
};

export const test = base.extend<TestFixtures, WorkerFixtures>({
  qaRule: [
    async ({}, use, testInfo) => {
      const errors = qaRuleViolations(testInfo.title, testInfo.tags, testInfo.project.name);
      if (errors.length) throw new Error(`Regla del kit QA:\n - ${errors.join('\n - ')}`);
      await use();
    },
    { auto: true },
  ],
  apiToken: [
    async ({ playwright }, use) => {
      const request = await playwright.request.newContext({ baseURL: env.apiBaseUrl });
      const token = await new AuthClient(request).token(env.credentials());
      await request.dispose();
      await use(token);
    },
    { scope: 'worker' },
  ],
  posts: async ({ request, apiToken }, use) => use(new PostsClient(request, apiToken)),
  anonymousPosts: async ({ request }, use) => use(new PostsClient(request)),
  invalidTokenPosts: async ({ request }, use) => use(new PostsClient(request, 'token-invalido-qa-kit')),
  postData: async ({ posts }, use) => {
    const data = new PostData(posts);
    await use(data);
    await data.cleanup();
  },
  auth: async ({ request }, use) => use(new AuthClient(request)),
  addRemovePage: async ({ page }, use) => use(new AddRemovePage(page)),
  dropdownPage: async ({ page }, use) => use(new DropdownPage(page)),
  securePage: async ({ page }, use) => use(new SecurePage(page)),
});

export { expect };
