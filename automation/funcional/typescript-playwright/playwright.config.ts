import { defineConfig, devices } from '@playwright/test';
import { env } from './src/config/env';
import { SESSION_FILE } from './src/config/paths';

/**
 * Un proyecto por capa: cada escenario vive en una sola capa (api o e2e),
 * según la Test Strategy. El ID @US<n>-S<nn> va al inicio del título y la capa
 * como tag; src/fixtures.ts hace fallar el test si no se cumple.
 * Evidencia al fallar: trace (incluye requests y responses de API) y captura en reports/artifacts.
 * Entorno: TEST_ENV + .env.<TEST_ENV> (ver src/config/env.ts y .env.example).
 */
export default defineConfig({
  testDir: './tests',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  timeout: 30_000,
  reporter: [
    ['list'],
    ['html', { outputFolder: 'reports/html', open: 'never' }],
    ['junit', { outputFile: 'reports/junit.xml' }],
  ],
  outputDir: 'reports/artifacts',
  projects: [
    {
      // Ingresa una vez por API y guarda la sesión que reutilizan los tests E2E.
      name: 'setup',
      testDir: './tests/setup',
      testMatch: /.*\.setup\.ts/,
      use: { baseURL: env.apiBaseUrl },
    },
    {
      name: 'api',
      testDir: './tests/api',
      use: { baseURL: env.apiBaseUrl, trace: 'retain-on-failure' },
    },
    {
      name: 'e2e',
      testDir: './tests/e2e',
      dependencies: ['setup'],
      use: {
        ...devices['Desktop Chrome'],
        baseURL: env.uiBaseUrl,
        headless: env.headless,
        storageState: SESSION_FILE,
        screenshot: 'only-on-failure',
        trace: 'retain-on-failure',
      },
    },
  ],
});
