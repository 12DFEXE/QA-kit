// Configuración del stack: variables de entorno > .env.<TEST_ENV> > .env > valores por defecto.
// Se carga en el contexto de inicio de k6 (open() solo funciona ahí). Nunca se imprime la clave.

function readEnvFile(path) {
  let text;
  try {
    text = open(path); // relativo a este archivo: ../.env es la raíz del stack
  } catch (_) {
    return {};
  }
  const out = {};
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith('#') || !line.includes('=')) continue;
    const i = line.indexOf('=');
    const key = line.slice(0, i).replace(/^export\s+/, '').trim();
    let value = line.slice(i + 1).trim();
    if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) value = value.slice(1, -1);
    out[key] = value;
  }
  return out;
}

const base = readEnvFile('../.env');
const testEnv = __ENV.TEST_ENV || base.TEST_ENV || 'local';
const byEnv = readEnvFile(`../.env.${testEnv}`);

function get(name, fallback) {
  const value = __ENV[name] || byEnv[name] || base[name];
  return value === undefined || value === '' ? fallback : value;
}

export const config = {
  testEnv,
  apiBaseUrl: get('API_BASE_URL', 'http://localhost:3000').replace(/\/$/, ''),
  user: get('QA_USER'),
  password: get('QA_PASSWORD'),
  vus: Number(get('VUS', '20')),
  duration: get('DURATION', '30s'),
};

export function requireCredentials() {
  const missing = ['QA_USER', 'QA_PASSWORD'].filter((n) => !get(n));
  if (missing.length) {
    throw new Error(`Faltan ${missing.join(' y ')}: definilas como variables de entorno o en .env (ver .env.example).`);
  }
}
