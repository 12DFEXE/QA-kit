#!/usr/bin/env node
/**
 * demo-app — aplicación de ejemplo LOCAL para las plantillas de automation (UI + API).
 * Sin dependencias: solo Node 18+. Los datos viven en memoria y se pierden al reiniciar.
 *
 *   QA_USER=<usuario> QA_PASSWORD=<clave> node automation/soporte/demo-app/server.js
 *
 * Las credenciales NO están en el código: el servidor acepta las que recibe por entorno,
 * y los tests leen las mismas variables. Puerto: DEMO_PORT (default 3000).
 */
'use strict';

const http = require('node:http');
const crypto = require('node:crypto');
const PORT = Number(process.env.DEMO_PORT || 3000);

/** Posts en memoria. Es la dependencia que un test de componente puede reemplazar por un doble. */
function memoryStore() {
  const posts = new Map([[1, { id: 1, userId: 1, title: 'Post inicial', body: 'Creado al arrancar el demo-app.' }]]);
  let nextId = 2;
  return {
    list: () => [...posts.values()],
    get: (id) => posts.get(id),
    add: (data) => { const post = { id: nextId++, ...data }; posts.set(post.id, post); return post; },
    remove: (id) => posts.delete(id),
  };
}

/**
 * Arma la aplicación (sin escuchar en ningún puerto): node server.js la levanta en DEMO_PORT, y un test de
 * componente la levanta dentro del proceso con sus credenciales y su store (ver automation/componente/node-test).
 */
function createApp({ user, password, store = memoryStore() } = {}) {
  if (!user || !password) throw new Error('createApp necesita user y password');
  // ------------------------------------------------------------------ estado en memoria
  const tokens = new Map(); // token -> usuario (API, Authorization: Bearer)
  const sessions = new Map(); // sid -> usuario (UI, cookie)

  // ------------------------------------------------------------------ utilidades
  const sha = (s) => crypto.createHash('sha256').update(String(s)).digest();
  const validCredentials = (u, p) =>
    typeof u === 'string' && typeof p === 'string' &&
    crypto.timingSafeEqual(sha(u), sha(user)) && crypto.timingSafeEqual(sha(p), sha(password));

  const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

  function cookies(req) {
    return Object.fromEntries((req.headers.cookie || '').split(';').filter(Boolean).map((c) => {
      const i = c.indexOf('=');
      return [c.slice(0, i).trim(), decodeURIComponent(c.slice(i + 1).trim())];
    }));
  }

  function readBody(req) {
    return new Promise((resolve, reject) => {
      let data = '';
      req.on('data', (chunk) => {
        data += chunk;
        if (data.length > 1_000_000) reject(new Error('body demasiado grande'));
      });
      req.on('end', () => {
        const type = req.headers['content-type'] || '';
        try {
          if (type.includes('application/json')) resolve(data ? JSON.parse(data) : {});
          else if (type.includes('application/x-www-form-urlencoded')) resolve(Object.fromEntries(new URLSearchParams(data)));
          else resolve({});
        } catch {
          reject(Object.assign(new Error('JSON inválido'), { status: 400 }));
        }
      });
    });
  }

  function json(res, status, payload, headers = {}) {
    res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', ...headers });
    res.end(payload === undefined ? '' : JSON.stringify(payload));
  }

  function html(res, status, title, body, headers = {}) {
    res.writeHead(status, { 'Content-Type': 'text/html; charset=utf-8', ...headers });
    res.end(`<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>${title} · demo-app</title>
  <style>body{font-family:system-ui,sans-serif;max-width:40rem;margin:2rem auto;padding:0 1rem}
  button{margin:.25rem}#flash{color:#b00020}label{display:block;margin:.5rem 0}</style></head>
  <body><nav><a href="/">Inicio</a></nav>${body}</body></html>`);
  }

  function redirect(res, location, headers = {}) {
    res.writeHead(303, { Location: location, ...headers });
    res.end();
  }

  function newSession(user) {
    const sid = crypto.randomBytes(24).toString('hex');
    sessions.set(sid, user);
    return { sid, cookie: `sid=${sid}; HttpOnly; Path=/; SameSite=Lax` };
  }

  function bearerUser(req) {
    const m = /^Bearer\s+(.+)$/i.exec(req.headers.authorization || '');
    return m ? tokens.get(m[1]) : undefined;
  }

  function validatePost(p) {
    const errors = [];
    if (!Number.isInteger(p.userId) || p.userId < 1) errors.push('userId debe ser un entero positivo');
    if (typeof p.title !== 'string' || !p.title.trim()) errors.push('title es obligatorio');
    if (typeof p.body !== 'string') errors.push('body debe ser texto');
    return errors;
  }

  // ------------------------------------------------------------------ API
  async function api(req, res, path) {
    if (path === '/api/health' && req.method === 'GET') return json(res, 200, { status: 'ok' });

    if (path === '/api/auth/login' && req.method === 'POST') {
      const { username, password } = await readBody(req);
      if (!username || !password) return json(res, 400, { error: 'username y password son obligatorios' });
      if (!validCredentials(username, password)) return json(res, 401, { error: 'credenciales inválidas' });
      const token = crypto.randomBytes(24).toString('hex');
      tokens.set(token, username);
      const { cookie } = newSession(username); // también deja la sesión de UI lista (para reutilizarla en E2E)
      return json(res, 200, { token, user: { username } }, { 'Set-Cookie': cookie });
    }

    if (path === '/api/posts' && req.method === 'GET') return json(res, 200, store.list());

    if (path === '/api/posts' && req.method === 'POST') {
      if (!bearerUser(req)) return json(res, 401, { error: 'falta un token válido' });
      const data = await readBody(req);
      const errors = validatePost(data);
      if (errors.length) return json(res, 400, { error: 'datos inválidos', details: errors });
      const post = store.add({ userId: data.userId, title: data.title, body: data.body });
      return json(res, 201, post);
    }

    const m = /^\/api\/posts\/(\d+)$/.exec(path);
    if (m) {
      const id = Number(m[1]);
      if (req.method === 'GET') { const post = store.get(id); return post ? json(res, 200, post) : json(res, 404, { error: 'no existe' }); }
      if (req.method === 'DELETE') {
        if (!bearerUser(req)) return json(res, 401, { error: 'falta un token válido' });
        return store.remove(id) ? json(res, 204) : json(res, 404, { error: 'no existe' });
      }
    }
    return json(res, 404, { error: 'ruta inexistente' });
  }

  // ------------------------------------------------------------------ UI
  const LOGIN_FORM = (flash = '') => `<h1>Ingresar</h1>
  <p id="flash" role="alert">${flash}</p>
  <form id="login" method="post" action="/login">
    <label>Usuario <input name="username" autocomplete="username"></label>
    <label>Clave <input name="password" type="password" autocomplete="current-password"></label>
    <button type="submit">Ingresar</button>
  </form>`;

  async function ui(req, res, path) {
    if (path === '/' && req.method === 'GET') {
      return html(res, 200, 'Inicio', `<h1>demo-app</h1><ul>
  <li><a href="/add_remove_elements/">Agregar y borrar elementos</a></li>
  <li><a href="/dropdown">Dropdown</a></li>
  <li><a href="/login">Ingresar</a></li></ul>`);
    }
    if (path === '/add_remove_elements/' && req.method === 'GET') {
      return html(res, 200, 'Elementos', `<h1>Agregar y borrar elementos</h1>
  <button type="button" onclick="addElement()">Add Element</button>
  <div id="elements"></div>
  <script>
  function addElement() {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'added-manually'; b.textContent = 'Delete';
    b.onclick = () => b.remove();
    document.getElementById('elements').appendChild(b);
  }
  </script>`);
    }
    if (path === '/dropdown' && req.method === 'GET') {
      return html(res, 200, 'Dropdown', `<h1>Dropdown</h1>
  <select id="dropdown"><option value="" disabled selected>Elegí una opción</option>
  <option value="1">Option 1</option><option value="2">Option 2</option></select>`);
    }
    if (path === '/login' && req.method === 'GET') return html(res, 200, 'Ingresar', LOGIN_FORM());
    if (path === '/login' && req.method === 'POST') {
      const { username, password } = await readBody(req);
      if (!validCredentials(username, password)) return html(res, 401, 'Ingresar', LOGIN_FORM('Usuario o clave incorrectos.'));
      const { cookie } = newSession(username);
      return redirect(res, '/secure', { 'Set-Cookie': cookie });
    }
    if (path === '/secure' && req.method === 'GET') {
      const user = sessions.get(cookies(req).sid);
      if (!user) return redirect(res, '/login');
      return html(res, 200, 'Área privada', `<h1>Área privada</h1>
  <p id="welcome">Hola, ${escapeHtml(user)}</p><a href="/logout">Salir</a>`);
    }
    if (path === '/logout' && req.method === 'GET') {
      sessions.delete(cookies(req).sid);
      return redirect(res, '/login', { 'Set-Cookie': 'sid=; HttpOnly; Path=/; Max-Age=0' });
    }
    return html(res, 404, 'No existe', '<h1>404</h1>');
  }

  // ------------------------------------------------------------------ servidor
  return http.createServer(async (req, res) => {
    const path = new URL(req.url, 'http://localhost').pathname;
    try {
      await (path.startsWith('/api/') ? api(req, res, path) : ui(req, res, path));
    } catch (err) {
      if (!res.headersSent) json(res, err.status || 500, { error: err.message });
    }
  });
}

module.exports = { createApp, memoryStore };

if (require.main === module) {
  const user = process.env.QA_USER;
  const password = process.env.QA_PASSWORD;
  if (!user || !password) {
    console.error('demo-app: faltan las variables QA_USER y QA_PASSWORD (cualquier valor; los tests usan las mismas).');
    process.exit(1);
  }
  const server = createApp({ user, password });
  server.listen(PORT, () => console.log(`demo-app escuchando en http://localhost:${PORT} (API en /api)`));
  for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => server.close(() => process.exit(0)));
}
