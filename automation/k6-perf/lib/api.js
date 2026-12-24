// Cliente mínimo de la API para preparar y limpiar datos. El token nunca se imprime.
import http from 'k6/http';
import { config, requireCredentials } from './config.js';

const JSON_HEADERS = { 'Content-Type': 'application/json' };

// Las llamadas de preparación llevan el tag setup: así no cuentan para los umbrales del escenario.
const SETUP = { tags: { fase: 'setup' } };

export function login() {
  requireCredentials();
  const res = http.post(`${config.apiBaseUrl}/api/auth/login`,
    JSON.stringify({ username: config.user, password: config.password }), { headers: JSON_HEADERS, ...SETUP });
  if (res.status !== 200) throw new Error(`El login falló con ${res.status}: revisá QA_USER, QA_PASSWORD y API_BASE_URL.`);
  return res.json('token');
}

function auth(token) {
  return { headers: { ...JSON_HEADERS, Authorization: `Bearer ${token}` }, ...SETUP };
}

// Datos únicos por corrida, como en los otros stacks del kit.
export function newPost() {
  const suffix = `${Date.now()}-${Math.floor(Math.random() * 1e6)}`;
  return { userId: 1, title: `qa-kit ${suffix}`, body: 'Post creado por k6-perf; se borra al terminar.' };
}

export function createPost(token, post) {
  const res = http.post(`${config.apiBaseUrl}/api/posts`, JSON.stringify(post), auth(token));
  if (res.status !== 201) throw new Error(`No se pudo crear el post de prueba (${res.status}).`);
  return res.json();
}

export function deletePost(token, id) {
  http.del(`${config.apiBaseUrl}/api/posts/${id}`, null, auth(token));
}
