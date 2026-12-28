// Reporte JUnit XML de una corrida de k6: un testcase por escenario, que falla si falla algún umbral.
// Es el formato que lee `sdd verify` (el ID va en el nombre y en la propiedad scenario).

function esc(text) {
  return String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function metricValue(metric) {
  if (!metric || !metric.values) return '';
  const v = metric.values;
  if (metric.type === 'counter') return `pedidos=${v.count}`;
  if (v['p(95)'] !== undefined) return `p95=${v['p(95)'].toFixed(1)} ms`;
  if (v.rate !== undefined) return `tasa=${(v.rate * 100).toFixed(2)} %`;
  return '';
}

// scenario: { id: 'US1-S08', title: '...', file: 'US1-S08_consulta_post' }
export function junit(data, scenario) {
  const lines = [];
  const failed = [];
  for (const [name, metric] of Object.entries(data.metrics)) {
    if (!metric.thresholds || !name.includes(`scenario_id:${scenario.id}`)) continue;
    for (const [expr, result] of Object.entries(metric.thresholds)) {
      const line = `${name} ${expr} → ${result.ok ? 'cumple' : 'NO cumple'} (${metricValue(metric)})`;
      lines.push(line);
      if (!result.ok) failed.push(line);
    }
  }
  if (!lines.length) failed.push(`no se encontró ningún umbral con el tag scenario_id:${scenario.id}`);
  const failure = failed.length ? `<failure message="${esc(`${failed.length} umbral(es) sin cumplir`)}">${esc(failed.join('\n'))}</failure>` : '';
  return `<?xml version="1.0" encoding="UTF-8"?>
<testsuites name="k6-perf" tests="1" failures="${failed.length ? 1 : 0}">
  <testsuite name="k6-perf" tests="1" failures="${failed.length ? 1 : 0}">
    <testcase classname="k6-perf.${esc(scenario.file)}" name="@${esc(scenario.id)} ${esc(scenario.title)}">
      <properties><property name="scenario" value="${esc(scenario.id)}"/><property name="layer" value="perf"/></properties>
      ${failure}
      <system-out>${esc(lines.join('\n'))}</system-out>
    </testcase>
  </testsuite>
</testsuites>
`;
}

// Umbrales de un escenario. Siempre suma dos: que hubo pedidos medidos (sin datos, k6 da por cumplido
// cualquier umbral y el escenario pasaría sin haber probado nada) y que los checks del escenario pasan.
export function thresholdsFor(id, own) {
  const out = {
    [`http_reqs{scenario_id:${id}}`]: ['count>0'],
    [`checks{scenario_id:${id}}`]: ['rate>0.99'],
  };
  for (const [metric, rules] of Object.entries(own)) out[`${metric}{scenario_id:${id}}`] = rules;
  return out;
}

export function summary(data, scenario) {
  const xml = junit(data, scenario);
  const ok = !xml.includes('<failure');
  const text = [`@${scenario.id} ${scenario.title}: ${ok ? 'PASA' : 'FALLA'}`,
    ...xml.split('<system-out>')[1].split('</system-out>')[0].split('\n').map((l) => `  ${l.replace(/&gt;/g, '>').replace(/&lt;/g, '<').replace(/&amp;/g, '&')}`)];
  return { stdout: `${text.join('\n')}\n`, [`reports/junit-${scenario.id}.xml`]: xml };
}
