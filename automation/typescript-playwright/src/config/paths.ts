import path from 'node:path';

/** Sesión guardada por tests/setup (dentro de reports/, que no se sube a git). */
export const SESSION_FILE = path.resolve(__dirname, '..', '..', 'reports', '.auth', 'session.json');
