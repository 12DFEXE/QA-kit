import { test as base, expect } from '@playwright/test';
import { PostsClient } from './api/posts-client';
import { AddRemovePage } from './pages/add-remove-page';
import { DropdownPage } from './pages/dropdown-page';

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

type Fixtures = {
  qaRule: void;
  posts: PostsClient;
  addRemovePage: AddRemovePage;
  dropdownPage: DropdownPage;
};

export const test = base.extend<Fixtures>({
  qaRule: [
    async ({}, use, testInfo) => {
      const errors = qaRuleViolations(testInfo.title, testInfo.tags, testInfo.project.name);
      if (errors.length) throw new Error(`Regla del kit QA:\n - ${errors.join('\n - ')}`);
      await use();
    },
    { auto: true },
  ],
  posts: async ({ request }, use) => use(new PostsClient(request)),
  addRemovePage: async ({ page }, use) => use(new AddRemovePage(page)),
  dropdownPage: async ({ page }, use) => use(new DropdownPage(page)),
});

export { expect };
