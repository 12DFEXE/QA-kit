#!/usr/bin/env python3
"""Convierte reportes de ZAP (plantilla traditional-json) a JUnit XML por escenario, para que `sdd verify` los lea.

Cada reporte se llama zap-<ID>.json (p. ej. zap-US2-S05.json). El escenario falla si hay alguna alerta con
riesgo igual o mayor al umbral de umbrales.json (por defecto, Alto), o si el escaneo no recorrió ninguna URL.

    python zap_to_junit.py reports/zap-US2-S05.json --umbrales umbrales.json --out-dir reports

Del reporte solo se copian el nombre de la alerta, su riesgo, cuántas veces apareció y la ruta de un ejemplo,
sin query string: la evidencia (respuestas, cabeceras) no pasa al JUnit.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

RISKS = ["Informativo", "Bajo", "Medio", "Alto"]  # índice = riskcode de ZAP
ALIASES = {"info": 0, "informativo": 0, "informational": 0, "bajo": 1, "low": 1,
           "medio": 2, "media": 2, "medium": 2, "alto": 3, "alta": 3, "high": 3}
ID_RE = re.compile(r"US\d+-S\d{2,}")


def risk_level(value: str) -> int:
    key = str(value).strip().lower()
    if key not in ALIASES:
        raise ValueError(f"riesgo desconocido: {value!r} (usá Alto, Medio, Bajo o Informativo)")
    return ALIASES[key]


def scenario_of(path: Path) -> str:
    found = ID_RE.search(path.stem)
    if not found:
        raise ValueError(f"{path.name}: el nombre del reporte tiene que llevar el ID del escenario (zap-US2-S05.json)")
    return found.group(0)


def load_alerts(path: Path) -> tuple[list[str], list[dict]]:
    """(sitios recorridos, alertas) del reporte traditional-json."""
    data = json.loads(path.read_text(encoding="utf-8"))
    sites = data.get("site") or []
    if isinstance(sites, dict):  # versiones viejas: un solo sitio como objeto
        sites = [sites]
    names, alerts = [], []
    for site in sites:
        names.append(site.get("@name", "?"))
        for alert in site.get("alerts") or []:
            instances = alert.get("instances") or []
            uri = instances[0].get("uri", "") if instances else ""
            parts = urlsplit(uri)
            alerts.append({
                "nombre": alert.get("name") or alert.get("alert") or "?",
                "riesgo": int(alert.get("riskcode", 0)),
                "cantidad": int(alert.get("count") or len(instances) or 1),
                "ejemplo": f"{parts.scheme}://{parts.netloc}{parts.path}" if parts.netloc else "",
            })
    return names, alerts


def evaluate(sites: list[str], alerts: list[dict], fail_from: int) -> list[str]:
    """Motivos de falla; vacío si el escenario pasa."""
    if not sites:
        return ["el escaneo no recorrió ninguna URL: revisá ZAP_TARGET y que la aplicación esté levantada"]
    return [f"[{RISKS[a['riesgo']]}] {a['nombre']} ({a['cantidad']}) {a['ejemplo']}".rstrip()
            for a in sorted(alerts, key=lambda a: -a["riesgo"]) if a["riesgo"] >= fail_from]


def summary(alerts: list[dict]) -> str:
    counts = [0, 0, 0, 0]
    for a in alerts:
        counts[a["riesgo"]] += 1
    return ", ".join(f"{RISKS[i]}: {counts[i]}" for i in range(3, -1, -1))


def write_junit(scenario: str, fail_from: int, sites: list[str], alerts: list[dict], reasons: list[str], out: Path) -> None:
    name = f"@{scenario} escaneo pasivo de seguridad sin alertas de riesgo {RISKS[fail_from]} o mayor"
    suite = ET.Element("testsuite", name="zap-security", tests="1", failures=str(int(bool(reasons))), errors="0", skipped="0")
    case = ET.SubElement(suite, "testcase", classname="zap-security", name=name, time="0")
    props = ET.SubElement(case, "properties")
    ET.SubElement(props, "property", name="scenario", value=scenario)
    if reasons:
        failure = ET.SubElement(case, "failure", message=f"{len(reasons)} motivo(s) de falla")
        failure.text = "\n".join(reasons)
    ET.SubElement(case, "system-out").text = (
        f"Sitios: {', '.join(sites) or 'ninguno'}\nAlertas por riesgo (tipos): {summary(alerts)}\n"
        + "\n".join(f"[{RISKS[a['riesgo']]}] {a['nombre']} ({a['cantidad']})" for a in sorted(alerts, key=lambda a: -a["riesgo"])))
    ET.indent(suite)
    ET.ElementTree(suite).write(out, encoding="utf-8", xml_declaration=True)


def thresholds(path: Path | None) -> dict[str, int]:
    if not path:
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {k: risk_level(v.get("falla_desde", "Alto")) for k, v in data.items() if not k.startswith("_")}


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("reportes", nargs="+", type=Path, help="reportes zap-<ID>.json")
    ap.add_argument("--umbrales", type=Path, help="umbrales.json (riesgo desde el que falla cada escenario)")
    ap.add_argument("--falla-desde", default="Alto", help="riesgo por defecto si el escenario no está en umbrales.json")
    ap.add_argument("--out-dir", type=Path, default=Path("reports"))
    a = ap.parse_args(argv)
    try:
        default = risk_level(a.falla_desde)
        limits = thresholds(a.umbrales)
    except ValueError as e:
        print(f"ERROR: {e}")
        return 2
    a.out_dir.mkdir(parents=True, exist_ok=True)
    failed = 0
    for report in a.reportes:
        try:
            scenario = scenario_of(report)
            sites, alerts = load_alerts(report)
        except (ValueError, json.JSONDecodeError, OSError) as e:
            print(f"ERROR: {report}: {e}")
            failed += 1
            continue
        fail_from = limits.get(scenario, default)
        reasons = evaluate(sites, alerts, fail_from)
        out = a.out_dir / f"junit-{scenario}.xml"
        write_junit(scenario, fail_from, sites, alerts, reasons, out)
        state = "FALLA" if reasons else "PASA"
        print(f"{scenario}: {state} (falla desde {RISKS[fail_from]}; alertas {summary(alerts)}) → {out}")
        for r in reasons:
            print(f"  - {r}")
        failed += bool(reasons)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
