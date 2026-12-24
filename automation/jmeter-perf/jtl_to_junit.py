#!/usr/bin/env python3
"""Convierte resultados de JMeter (.jtl, CSV o XML) en un JUnit XML por escenario, para `sdd verify`.

Un escenario son los samplers cuyo nombre lleva su ID (por ejemplo "@US1-S08 GET /api/posts/{id}"); los de
preparación ("setup: ...", "teardown: ...") no llevan ID y no cuentan. El umbral de cada escenario está en un
JSON (umbrales.json): {"US1-S08": {"p95_ms": 500, "errores_pct": 1}}. Sin dependencias: solo la biblioteca estándar.

    python jtl_to_junit.py reports/*.jtl --umbrales umbrales.json --out-dir reports

Sale con 1 si algún escenario no cumple su umbral, no tuvo pedidos medidos o no tiene umbral definido.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

ID = re.compile(r"\bUS(\d+)-S(\d{2,})\b")


def read_samples(path: Path) -> list[tuple[str, int, bool]]:
    """(nombre del sampler, ms, éxito) de cada muestra del .jtl."""
    text = path.read_text(encoding="utf-8", errors="replace").lstrip()
    if text.startswith("<"):  # formato XML de JMeter
        root = ET.fromstring(text)
        return [(el.get("lb", ""), int(el.get("t", "0")), el.get("s", "true") == "true")
                for el in root.iter() if el.tag in ("httpSample", "sample")]
    rows = csv.DictReader(text.splitlines())
    if not rows.fieldnames or not {"label", "elapsed", "success"} <= set(rows.fieldnames):
        raise ValueError(f"{path}: el CSV no tiene las columnas label, elapsed y success (¿falta el encabezado?)")
    return [(r["label"], int(r["elapsed"] or 0), r["success"].strip().lower() == "true") for r in rows]


def p95(values: list[int]) -> float:
    ordered = sorted(values)
    return float(ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)])


def evaluate(samples: list[tuple[str, int, bool]], thresholds: dict[str, dict]) -> list[dict]:
    by_id: dict[str, list[tuple[int, bool]]] = {}
    for label, ms, ok in samples:
        for a, b in {m.groups() for m in ID.finditer(label)}:
            by_id.setdefault(f"US{int(a)}-S{b}", []).append((ms, ok))
    out = []
    for sid in sorted(set(thresholds) | set(by_id)):
        data = by_id.get(sid, [])
        rule = thresholds.get(sid)
        lines, failed = [], []
        if not data:
            failed.append("no hubo pedidos medidos con este ID (¿falló la preparación o el nombre del sampler no lleva el ID?)")
        if rule is None:
            failed.append("no tiene umbral en umbrales.json: sin umbral no hay forma de decir si pasa")
        if data and rule:
            measured_p95 = p95([ms for ms, _ in data])
            errors = 100 * sum(1 for _, ok in data if not ok) / len(data)
            lines.append(f"pedidos={len(data)}")
            if "p95_ms" in rule:
                ok = measured_p95 < rule["p95_ms"]
                lines.append(f"p95 {measured_p95:.0f} ms < {rule['p95_ms']} ms → {'cumple' if ok else 'NO cumple'}")
                ok or failed.append(lines[-1])
            if "errores_pct" in rule:
                ok = errors < rule["errores_pct"]
                lines.append(f"errores {errors:.2f} % < {rule['errores_pct']} % → {'cumple' if ok else 'NO cumple'}")
                ok or failed.append(lines[-1])
        out.append({"id": sid, "ok": not failed, "lines": lines, "failed": failed})
    return out


def junit(result: dict) -> str:
    sid = result["id"]
    failure = ""
    if result["failed"]:
        message = quoteattr(f"{len(result['failed'])} condición(es) sin cumplir")
        failure = f"<failure message={message}>{escape(chr(10).join(result['failed']))}</failure>"
    fails = 0 if result["ok"] else 1
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<testsuites name="jmeter-perf" tests="1" failures="{fails}">\n'
            f'  <testsuite name="jmeter-perf" tests="1" failures="{fails}">\n'
            f'    <testcase classname="jmeter-perf" name={quoteattr("@" + sid + " perf")}>\n'
            f'      <properties><property name="scenario" value="{sid}"/><property name="layer" value="perf"/></properties>\n'
            f'      {failure}\n      <system-out>{escape(chr(10).join(result["lines"]))}</system-out>\n'
            f'    </testcase>\n  </testsuite>\n</testsuites>\n')


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("jtl", nargs="+", type=Path, help="resultados de JMeter (-l resultado.jtl)")
    p.add_argument("--umbrales", type=Path, required=True, help="JSON con el umbral de cada escenario")
    p.add_argument("--out-dir", type=Path, default=Path("reports"), help="dónde escribir junit-<ID>.xml")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # consolas de Windows en cp1252
    thresholds = {k: v for k, v in json.loads(a.umbrales.read_text(encoding="utf-8")).items() if not k.startswith("_")}
    samples = [s for f in a.jtl for s in read_samples(f)]
    a.out_dir.mkdir(parents=True, exist_ok=True)
    results = evaluate(samples, thresholds)
    for r in results:
        (a.out_dir / f"junit-{r['id']}.xml").write_text(junit(r), encoding="utf-8")
        print(f"@{r['id']}: {'PASA' if r['ok'] else 'FALLA'}")
        for line in r["lines"] + [f for f in r["failed"] if f not in r["lines"]]:
            print(f"  {line}")
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
