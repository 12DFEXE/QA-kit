import Ajv, { ValidateFunction } from 'ajv';
import fs from 'node:fs';
import path from 'node:path';

/** Carpeta de esquemas compartida por los 4 stacks (automation/funcional/contracts), o CONTRACTS_DIR. */
const CONTRACTS_DIR = process.env.CONTRACTS_DIR ?? path.resolve(__dirname, '..', '..', '..', 'contracts');

const ajv = new Ajv({ allErrors: true });
const cache = new Map<string, ValidateFunction>();

function validator(name: string): ValidateFunction {
  let validate = cache.get(name);
  if (!validate) {
    const file = path.join(CONTRACTS_DIR, `${name}.schema.json`);
    if (!fs.existsSync(file)) throw new Error(`No existe el contrato "${name}" (${file}). Definí CONTRACTS_DIR si moviste la carpeta.`);
    validate = ajv.compile(JSON.parse(fs.readFileSync(file, 'utf8')));
    cache.set(name, validate);
  }
  return validate;
}

/**
 * Violaciones del contrato `<name>.schema.json` (lista vacía = cumple).
 */
export function contractErrors(name: string, data: unknown): string[] {
  const validate = validator(name);
  if (validate(data)) return [];
  return (validate.errors ?? []).map((e) => `${e.instancePath || '/'}: ${e.message}`);
}

/**
 * Falla el test con la lista completa de violaciones si `data` no cumple el contrato.
 * Uso: assertContract('post', body).
 */
export function assertContract(name: string, data: unknown): void {
  const errors = contractErrors(name, data);
  if (errors.length) throw new Error(`La respuesta no cumple el contrato "${name}":\n - ${errors.join('\n - ')}`);
}
