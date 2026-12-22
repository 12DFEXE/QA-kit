import fs from 'node:fs';
import path from 'node:path';

/**
 * Configuración por entorno. Orden de prioridad (gana el primero que tenga valor):
 *   1. variables de entorno reales (CI, terminal)
 *   2. archivo .env.<TEST_ENV> en la raíz del stack (p. ej. .env.qa)
 *   3. archivo .env en la raíz del stack
 *   4. valores por defecto (demo-app local)
 * Los .env no se suben a git (ver .env.example). Nunca escribir credenciales en el código.
 */
const ROOT = path.resolve(__dirname, '..', '..');

function readEnvFile(name: string): Record<string, string> {
  const file = path.join(ROOT, name);
  if (!fs.existsSync(file)) return {};
  const vars: Record<string, string> = {};
  for (const raw of fs.readFileSync(file, 'utf-8').split(/\r?\n/)) {
    const m = /^\s*(?:export\s+)?([A-Z][A-Z0-9_]*)\s*=\s*(.*?)\s*$/.exec(raw);
    if (m && !raw.trimStart().startsWith('#')) vars[m[1]] = m[2].replace(/^(['"])(.*)\1$/, '$2');
  }
  return vars;
}

const testEnv = process.env.TEST_ENV || 'local';
const fileVars = { ...readEnvFile('.env'), ...readEnvFile(`.env.${testEnv}`) };
const get = (key: string, fallback?: string): string | undefined => process.env[key] || fileVars[key] || fallback;

export interface Credentials {
  username: string;
  password: string;
}

export const env = {
  name: testEnv,
  uiBaseUrl: get('UI_BASE_URL', 'http://localhost:3000')!,
  apiBaseUrl: get('API_BASE_URL', 'http://localhost:3000')!,
  headless: get('HEADLESS', 'true') !== 'false',
  /** Usuario de prueba. Falla con un mensaje claro si no está configurado. */
  credentials(): Credentials {
    const username = get('QA_USER');
    const password = get('QA_PASSWORD');
    if (!username || !password) {
      throw new Error(`Faltan QA_USER y QA_PASSWORD para el entorno "${testEnv}" (variables de entorno o .env; ver .env.example).`);
    }
    return { username, password };
  },
};
