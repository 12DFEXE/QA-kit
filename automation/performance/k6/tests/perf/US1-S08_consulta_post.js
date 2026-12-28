// @US1-S08 @perf — Consultar un post con 20 usuarios concurrentes: p95 < 500 ms y errores < 1 %.
// El umbral es el del escenario en la Test Strategy; VUS y DURATION solo cambian la carga aplicada.
import http from 'k6/http';
import { check } from 'k6';
import { config } from '../../lib/config.js';
import { login, newPost, createPost, deletePost } from '../../lib/api.js';
import { summary, thresholdsFor } from '../../lib/report.js';

const SCENARIO = { id: 'US1-S08', title: 'Consultar un post con 20 usuarios concurrentes: p95 < 500 ms y errores < 1 %', file: 'US1-S08_consulta_post' };
const TAGS = { scenario_id: SCENARIO.id };

export const options = {
  vus: config.vus,
  duration: config.duration,
  thresholds: thresholdsFor(SCENARIO.id, {
    http_req_duration: ['p(95)<500'], // p95 < 500 ms
    http_req_failed: ['rate<0.01'], // errores < 1 %
  }),
};

// Una sola vez por corrida: login y un post propio, que se borra en teardown pase o falle.
export function setup() {
  const token = login();
  const post = createPost(token, newPost());
  return { token, id: post.id };
}

export default function (data) {
  const res = http.get(`${config.apiBaseUrl}/api/posts/${data.id}`, { tags: TAGS });
  check(res, {
    'responde 200': (r) => r.status === 200,
    'devuelve el post pedido': (r) => r.status === 200 && r.json('id') === data.id,
  }, TAGS);
}

export function teardown(data) {
  deletePost(data.token, data.id);
}

export function handleSummary(data) {
  return summary(data, SCENARIO);
}
