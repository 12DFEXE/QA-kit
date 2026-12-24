'use strict';
// US1 · posts, capa component: el servicio corre dentro del proceso del test, en un puerto libre,
// con credenciales generadas por el test y el store reemplazado por un doble. No necesita entorno.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const { createApp } = require('../app');
const { spyStore } = require('./doubles');

async function startComponent(t, store) {
  const user = 'qa-component';
  const password = crypto.randomBytes(16).toString('hex'); // solo vive en este test
  const server = createApp({ user, password, store });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise((resolve) => { server.closeAllConnections(); server.close(resolve); }));
  const base = `http://127.0.0.1:${server.address().port}`;
  const login = await fetch(`${base}/api/auth/login`, {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ username: user, password }),
  });
  assert.equal(login.status, 200, 'el login del componente tiene que funcionar');
  return { base, token: (await login.json()).token };
}

test('@US1-S06 crear un post con datos inválidos devuelve 400 con el detalle y no lo guarda', async (t) => {
  const store = spyStore();
  const { base, token } = await startComponent(t, store);

  const response = await fetch(`${base}/api/posts`, {
    method: 'POST',
    headers: { 'content-type': 'application/json', authorization: `Bearer ${token}` },
    body: JSON.stringify({ userId: 0, title: '   ', body: 'qa-kit' }),
  });

  assert.equal(response.status, 400);
  const detail = (await response.json()).details.join(' | ');
  assert.match(detail, /userId/);
  assert.match(detail, /title/);
  assert.deepEqual(store.added, []);
});
