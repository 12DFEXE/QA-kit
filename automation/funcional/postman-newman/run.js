#!/usr/bin/env node
/**
 * Corre la colección con Newman y deja reports/junit.xml para `sdd verify`.
 *
 * Configuración por entorno, igual que los otros stacks (gana el primero que tenga valor):
 *   1. variables de entorno reales (CI, terminal)
 *   2. .env.<TEST_ENV> en esta carpeta (p. ej. .env.qa)
 *   3. .env en esta carpeta
 *   4. valores por defecto (demo-app local)
 * Las credenciales pasan a Newman como variables en memoria: no se escriben en la colección ni en la línea de comandos.
 *
 * Uso: node run.js [carpeta de la colección…]   (p. ej. node run.js "US3 · Gestión de posts por API")
 */
const fs = require('node:fs');
const path = require('node:path');
const newman = require('newman');

const ROOT = __dirname;
const COLLECTION = path.join(ROOT, 'collection', 'qa-kit-demo.postman_collection.json');
const CONTRACTS_DIR = process.env.CONTRACTS_DIR || path.resolve(ROOT, '..', 'contracts');
const REPORT = path.join(ROOT, 'reports', 'junit.xml');
const ID_AT_START = /^US\d+-S\d{2,}\b/;

function readEnvFile(name) {
  const file = path.join(ROOT, name);
  if (!fs.existsSync(file)) return {};
  const vars = {};
  for (const raw of fs.readFileSync(file, 'utf-8').split(/\r?\n/)) {
    const m = /^\s*(?:export\s+)?([A-Z][A-Z0-9_]*)\s*=\s*(.*?)\s*$/.exec(raw);
    if (m && !raw.trimStart().startsWith('#')) vars[m[1]] = m[2].replace(/^(['"])(.*)\1$/, '$2');
  }
  return vars;
}

const testEnv = process.env.TEST_ENV || 'local';
const fileVars = { ...readEnvFile('.env'), ...readEnvFile(`.env.${testEnv}`) };
const get = (key, fallback) => process.env[key] || fileVars[key] || fallback;

/** La regla del kit: cada pedido lleva un ID al principio del nombre (una sola capa: api). */
function ruleViolations(items, trail = []) {
  const out = [];
  for (const it of items) {
    if (it.item) out.push(...ruleViolations(it.item, [...trail, it.name]));
    else if (!ID_AT_START.test(it.name)) out.push([...trail, it.name].join(' / '));
  }
  return out;
}

function main() {
  const user = get('QA_USER');
  const password = get('QA_PASSWORD');
  if (!user || !password) {
    console.error(`Faltan QA_USER y QA_PASSWORD para el entorno "${testEnv}" (variables de entorno o .env; ver .env.example).`);
    process.exit(2);
  }
  const collection = JSON.parse(fs.readFileSync(COLLECTION, 'utf-8'));
  const bad = ruleViolations(collection.item);
  if (bad.length) {
    console.error('Pedidos sin ID de escenario al principio del nombre (formato US<n>-S<nn>):\n - ' + bad.join('\n - '));
    process.exit(2);
  }

  const envVar = [
    { key: 'baseUrl', value: get('API_BASE_URL', 'http://localhost:3000').replace(/\/$/, '') },
    { key: 'qaUser', value: user },
    { key: 'qaPassword', value: password },
  ];
  for (const file of fs.readdirSync(CONTRACTS_DIR).filter((f) => f.endsWith('.schema.json'))) {
    envVar.push({ key: `schema_${file.replace('.schema.json', '')}`, value: fs.readFileSync(path.join(CONTRACTS_DIR, file), 'utf-8') });
  }

  fs.mkdirSync(path.dirname(REPORT), { recursive: true });
  fs.rmSync(REPORT, { force: true }); // nunca leer el resultado de una corrida anterior

  const folders = process.argv.slice(2);
  newman.run({
    collection,
    envVar,
    folder: folders.length ? folders : undefined,
    reporters: ['cli', 'junit'],
    reporter: { junit: { export: REPORT }, cli: { noBanner: true } },
    timeoutRequest: 15000,
  }, (err, summary) => {
    if (err) {
      console.error('Newman no pudo correr la colección: ' + err.message);
      process.exit(2);
    }
    const failures = summary.run.failures.length;
    const requests = summary.run.stats.requests.total;
    if (!requests) {
      console.error('No se ejecutó ningún pedido: revisá el nombre de la carpeta.');
      process.exit(1);
    }
    process.exit(failures ? 1 : 0);
  });
}

main();
