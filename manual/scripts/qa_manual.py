#!/usr/bin/env python3
"""qa_manual — workspace de prueba manual por historia.

Sin dependencias (solo biblioteca estándar de Python 3.10+).

Subcomandos:
  new     Crea la carpeta de una historia con las 5 partes (análisis, casos, ejecución, bugs, reporte).
          Con --features carga los casos desde los .feature de la extensión sdd (ID, capa, pasos).
  check   Valida la consistencia: IDs y capas de los casos, ejecuciones y bugs que apuntan a casos reales.
  report  Calcula métricas, sugiere un veredicto y las escribe en 05-reporte.md.

Ejemplos:
  python qa_manual.py new US12 "Login con 2FA"
  python qa_manual.py new US1 "Demo" --features ../sdd/examples/001-demo/qa
  python qa_manual.py check historias/US12-login-con-2fa
  python qa_manual.py report historias/US12-login-con-2fa
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
DEFAULT_ROOT = Path(__file__).resolve().parents[1] / "historias"
FILES = ("01-analisis.md", "02-casos.md", "03-ejecucion.md", "04-bugs.md", "05-reporte.md")

ID_RE = re.compile(r"^@?US(\d+)-S(\d{2,})$")
US_RE = re.compile(r"^US(\d+)$", re.I)
LAYERS = ("unit", "api", "e2e")
PRIORITIES = ("alta", "media", "baja")
RESULTS = {"pasa": "Pasa", "falla": "Falla", "bloqueado": "Bloqueado", "no ejecutado": "No ejecutado"}
SEVERITIES = ("crítica", "alta", "media", "baja")
BUG_STATES = ("abierto", "en curso", "resuelto", "verificado", "cerrado", "rechazado")
OPEN_STATES = ("abierto", "en curso", "resuelto")  # resuelto = falta verificar → sigue abierto para QA
MARK_START = "<!-- qa-manual:metricas:inicio -->"
MARK_END = "<!-- qa-manual:metricas:fin -->"


# --------------------------------------------------------------------------- utilidades

def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50] or "historia"


def norm_id(cell: str) -> str | None:
    m = ID_RE.match(cell.strip().strip("`"))
    return f"US{int(m.group(1))}-S{m.group(2)}" if m else None


def _cells(line: str) -> list[str]:
    inner = line.strip()
    inner = inner[1:] if inner.startswith("|") else inner
    inner = inner[:-1] if inner.endswith("|") and not inner.endswith("\\|") else inner
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", inner)]


def read_table(path: Path, required: tuple[str, ...]) -> list[dict[str, str]]:
    """Devuelve las filas (con número de línea en '_line') de la primera tabla que tenga esas columnas."""
    if not path.exists():
        return []
    rows: list[dict[str, str]] = []
    header: list[str] | None = None
    active = False
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip().startswith("|"):
            if active:
                break
            header = None
            continue
        cells = _cells(raw)
        if header is None:
            header = [c.lower() for c in cells]
            active = all(r in header for r in required)
            continue
        if not active or all(set(c) <= set("-: ") for c in cells):
            continue
        row = dict(zip(header, cells))
        row["_line"] = str(n)
        rows.append(row)
    return rows


@dataclass
class Issue:
    level: str
    code: str
    message: str
    where: str = ""


# --------------------------------------------------------------------------- Gherkin → casos

STEP_GIVEN = ("dado ", "dada ", "dados ", "dadas ", "given ")
STEP_WHEN = ("cuando ", "when ")
STEP_THEN = ("entonces ", "then ")
STEP_AND = ("y ", "e ", "pero ", "and ", "but ", "* ")
SCENARIO_KW = ("scenario outline:", "scenario template:", "scenario:", "example:", "esquema del escenario:",
               "esquema de escenario:", "escenario:", "ejemplo:")


def cases_from_features(source: Path) -> list[dict[str, str]]:
    files = sorted(source.rglob("*.feature")) if source.is_dir() else [source]
    base = source if source.is_dir() else source.parent
    # strategy.md está en qa/; se acepta pasar qa/, qa/features/ o un .feature suelto
    strategy = next((p for p in (base / "strategy.md", base.parent / "strategy.md") if p.exists()), base / "strategy.md")
    priorities = {}
    for row in read_table(strategy, ("id", "capa")):
        sid = norm_id(row.get("id", ""))
        if sid:
            priorities[sid] = row.get("prioridad", "")

    cases: list[dict[str, str]] = []
    for f in files:
        feature_tags: list[str] = []
        pending: list[str] = []
        current: dict | None = None
        section = "given"
        for raw in f.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            low = line.lower()
            if not line or line.startswith("#"):
                continue
            if line.startswith("@"):
                pending += [t for t in line.split(" #")[0].split() if t.startswith("@")]
                continue
            if low.startswith(("feature:", "característica:", "caracteristica:", "funcionalidad:")):
                feature_tags, pending = pending, []
                continue
            if low.startswith(SCENARIO_KW):
                tags = feature_tags + pending
                pending = []
                ids = [norm_id(t) for t in tags if norm_id(t)]
                layers = [t[1:].lower() for t in tags if t[1:].lower() in LAYERS]
                current = {"id": ids[0] if ids else "", "caso": line.split(":", 1)[1].strip(),
                           "capa": layers[0] if len(layers) == 1 else "", "given": [], "when": [], "then": []}
                current["prioridad"] = priorities.get(current["id"], "")
                cases.append(current)
                section = "given"
                continue
            if low.startswith(("background:", "antecedentes:", "rule:", "regla:", "examples:", "ejemplos:")):
                current = None if not low.startswith(("examples:", "ejemplos:")) else current
                pending = []
                continue
            if current is None or line.startswith("|"):
                continue
            if low.startswith(STEP_GIVEN):
                section = "given"
            elif low.startswith(STEP_WHEN):
                section = "when"
            elif low.startswith(STEP_THEN):
                section = "then"
            elif not low.startswith(STEP_AND):
                continue
            current[section].append(line)

    def order(c: dict) -> tuple:
        m = ID_RE.match(c["id"] or "")
        return (int(m.group(1)), int(m.group(2))) if m else (10**9, 0)

    out = []
    for c in sorted(cases, key=order):
        pasos = [f"{i}. {s}" for i, s in enumerate(c["when"], start=1)]
        out.append({
            "id": c["id"], "caso": c["caso"], "capa": c["capa"], "prioridad": c["prioridad"],
            "precondiciones": "<br>".join(c["given"]), "pasos": "<br>".join(pasos),
            "esperado": "<br>".join(c["then"]),
        })
    return out


def _md_cell(text: str) -> str:
    return text.replace("|", "\\|")


# --------------------------------------------------------------------------- new

def cmd_new(us: str, title: str, root: Path, features: Path | None, force: bool) -> Path:
    m = US_RE.match(us.strip().lstrip("@"))
    if not m:
        raise SystemExit(f"Historia inválida: {us!r} (formato: US<n>, p. ej. US12)")
    us = f"US{int(m.group(1))}"
    target = root / f"{us}-{slugify(title)}"
    if target.exists() and not force:
        raise SystemExit(f"Ya existe {target}. Usá --force para regenerar las plantillas (sobrescribe).")
    (target / "evidencia").mkdir(parents=True, exist_ok=True)
    (target / "evidencia" / ".gitkeep").touch()

    if features:
        all_cases = cases_from_features(features)
        cases = [c for c in all_cases if c["id"].startswith(us + "-")]
        foreign = [c["id"] for c in all_cases if c not in cases]
        if foreign:
            sys.stderr.write(f"Aviso: se ignoran casos de otra historia: {', '.join(foreign)}\n")
        rows = [
            "| " + " | ".join(_md_cell(c[k]) for k in ("id", "caso", "capa", "prioridad", "precondiciones", "pasos", "esperado")) + " |"
            for c in cases
        ]
    else:
        rows = [f"| {us}-S01 | <qué se prueba> | <unit\\|api\\|e2e> | <Alta\\|Media\\|Baja> | <estado previo> | 1. <paso> | <resultado observable> |"]

    values = {"{{US}}": us, "{{TITULO}}": title, "{{FECHA}}": dt.date.today().isoformat(), "{{CASOS}}": "\n".join(rows)}
    for name in FILES:
        text = (TEMPLATES / name).read_text(encoding="utf-8")
        for k, v in values.items():
            text = text.replace(k, v)
        (target / name).write_text(text, encoding="utf-8")
    return target


# --------------------------------------------------------------------------- check

def load(folder: Path):
    # las filas de plantilla (Caso = "<...>") no cuentan hasta que se completan
    cases = [c for c in read_table(folder / "02-casos.md", ("id", "capa")) if not c.get("caso", "").startswith("<")]
    runs = read_table(folder / "03-ejecucion.md", ("id", "resultado"))
    bugs = read_table(folder / "04-bugs.md", ("bug", "id escenario"))
    return cases, runs, bugs


def cmd_check(folder: Path) -> list[Issue]:
    issues: list[Issue] = []
    if not (folder / "02-casos.md").exists():
        return [Issue("error", "M000", f"No es una carpeta de historia (falta 02-casos.md): {folder}")]
    cases, runs, bugs = load(folder)
    us = folder.name.split("-", 1)[0].upper()
    known: dict[str, dict] = {}
    for c in cases:
        where = f"02-casos.md:{c['_line']}"
        raw_id = c.get("id", "")
        sid = norm_id(raw_id)
        if sid is None:
            if "<" not in raw_id:  # las filas de plantilla (<...>) se ignoran
                issues.append(Issue("error", "M001", f"ID inválido: {raw_id!r} (formato US<n>-S<nn>).", where))
            continue
        if sid in known:
            issues.append(Issue("error", "M002", f"ID duplicado: {sid}.", where))
        known[sid] = c
        if US_RE.match(us) and not sid.startswith(us + "-"):
            issues.append(Issue("warning", "M003", f"{sid} no pertenece a la historia {us}.", where))
        capa = c.get("capa", "").lower().strip("@ ")
        if capa not in LAYERS:
            issues.append(Issue("error", "M004", f"{sid}: la capa debe ser una sola de unit, api o e2e (tiene {c.get('capa', '')!r}).", where))
        prio = c.get("prioridad", "").lower()
        if prio and prio not in PRIORITIES:
            issues.append(Issue("warning", "M005", f"{sid}: prioridad {c.get('prioridad')!r} no es Alta, Media ni Baja.", where))
        esperado = c.get("resultado esperado", "").strip()
        if not esperado or esperado.startswith("<"):
            issues.append(Issue("warning", "M006", f"{sid}: falta el resultado esperado.", where))
    if not known:
        issues.append(Issue("warning", "M007", "No hay casos con ID válido todavía."))

    bug_ids = {b.get("bug", "").strip() for b in bugs}
    for r in runs:
        where = f"03-ejecucion.md:{r['_line']}"
        sid = norm_id(r.get("id", ""))
        if sid is None or sid not in known:
            issues.append(Issue("error", "M010", f"La ejecución apunta a un caso inexistente: {r.get('id')!r}.", where))
        res = r.get("resultado", "").strip().lower()
        if res not in RESULTS:
            issues.append(Issue("error", "M011", f"Resultado inválido {r.get('resultado')!r} (Pasa, Falla, Bloqueado, No ejecutado).", where))
        bug = r.get("bug", "").strip()
        if res == "falla" and not bug:
            issues.append(Issue("warning", "M012", f"{sid}: falló sin bug asociado.", where))
        if bug and bug not in bug_ids and bug not in ("-", "—"):
            issues.append(Issue("warning", "M013", f"{sid}: el bug {bug} no está en 04-bugs.md.", where))

    for b in bugs:
        where = f"04-bugs.md:{b['_line']}"
        sid = norm_id(b.get("id escenario", ""))
        if sid is None or sid not in known:
            issues.append(Issue("error", "M020", f"Bug {b.get('bug')} apunta a un escenario inexistente: {b.get('id escenario')!r}.", where))
        if b.get("severidad", "").lower() not in SEVERITIES:
            issues.append(Issue("error", "M021", f"Bug {b.get('bug')}: severidad inválida {b.get('severidad')!r}.", where))
        if b.get("estado", "").lower() not in BUG_STATES:
            issues.append(Issue("error", "M022", f"Bug {b.get('bug')}: estado inválido {b.get('estado')!r}.", where))
    return issues


# --------------------------------------------------------------------------- report

def suggest_verdict(estado: dict[str, str], prioridad: dict[str, str], open_bug_severities: list[str]) -> str:
    """Veredicto sugerido. sdd/scripts/qa_check.py usa la misma regla (un test del kit lo verifica).

    NO APTO: bug Crítico o Alto abierto, o un caso de prioridad Alta que falla o está bloqueado.
    APTO CON RIESGOS: cualquier falla, bloqueo, caso sin ejecutar o bug abierto.
    """
    sev = [s.lower() for s in open_bug_severities]
    alta_no_ok = [sid for sid in estado if prioridad.get(sid, "").lower() == "alta" and estado[sid] != "Pasa"]
    if "crítica" in sev or "alta" in sev or any(estado[s] in ("Falla", "Bloqueado") for s in alta_no_ok):
        return "NO APTO"
    if any(v in ("Falla", "Bloqueado", "No ejecutado") for v in estado.values()) or sev:
        return "APTO CON RIESGOS"
    return "APTO" if estado else "SIN CASOS"


def metrics(folder: Path) -> dict:
    cases, runs, bugs = load(folder)
    ids = {norm_id(c["id"]): c for c in cases if norm_id(c.get("id", ""))}
    last: dict[str, str] = {}
    for r in runs:  # la última ejecución de cada caso es la que vale
        sid = norm_id(r.get("id", ""))
        res = RESULTS.get(r.get("resultado", "").strip().lower())
        if sid in ids and res:
            last[sid] = res
    estado = {sid: last.get(sid, "No ejecutado") for sid in ids}
    count = {k: sum(1 for v in estado.values() if v == k) for k in RESULTS.values()}
    total = len(ids)
    ejecutados = count["Pasa"] + count["Falla"]
    open_bugs = [b for b in bugs if b.get("estado", "").lower() in OPEN_STATES]
    sev = {s: sum(1 for b in open_bugs if b.get("severidad", "").lower() == s) for s in SEVERITIES}
    alta_no_ok = [sid for sid, c in ids.items() if c.get("prioridad", "").lower() == "alta" and estado[sid] != "Pasa"]

    veredicto = suggest_verdict(estado, {sid: c.get("prioridad", "") for sid, c in ids.items()},
                                [b.get("severidad", "") for b in open_bugs])

    por_capa = {l: sum(1 for c in ids.values() if c.get("capa", "").lower().strip("@ ") == l) for l in LAYERS}
    return {
        "total": total, "por_capa": por_capa, "resultados": count,
        "ejecucion_pct": round(100 * ejecutados / total, 1) if total else 0.0,
        "pasa_pct": round(100 * count["Pasa"] / ejecutados, 1) if ejecutados else 0.0,
        "bugs_total": len(bugs), "bugs_abiertos": len(open_bugs), "bugs_abiertos_por_severidad": sev,
        "alta_sin_pasar": alta_no_ok, "estado_por_caso": estado, "veredicto_sugerido": veredicto,
    }


def metrics_markdown(m: dict) -> str:
    r = m["resultados"]
    s = m["bugs_abiertos_por_severidad"]
    lines = [
        f"_Actualizado: {dt.datetime.now().strftime('%Y-%m-%d %H:%M')} por `qa_manual.py report`._",
        "",
        "| Métrica | Valor |",
        "|---|---|",
        f"| Casos | {m['total']} (unit {m['por_capa']['unit']} · api {m['por_capa']['api']} · e2e {m['por_capa']['e2e']}) |",
        f"| Pasa / Falla / Bloqueado / No ejecutado | {r['Pasa']} / {r['Falla']} / {r['Bloqueado']} / {r['No ejecutado']} |",
        f"| Ejecución (Pasa + Falla sobre total) | {m['ejecucion_pct']}% |",
        f"| Tasa de éxito (sobre ejecutados) | {m['pasa_pct']}% |",
        f"| Bugs abiertos / total | {m['bugs_abiertos']} / {m['bugs_total']} |",
        f"| Abiertos por severidad (Crít · Alta · Media · Baja) | {s['crítica']} · {s['alta']} · {s['media']} · {s['baja']} |",
        f"| Prioridad Alta sin pasar | {', '.join(m['alta_sin_pasar']) or 'ninguno'} |",
        f"| **Veredicto sugerido** | **{m['veredicto_sugerido']}** |",
        "",
        "| ID | Último resultado |",
        "|---|---|",
    ]
    lines += [f"| {sid} | {res} |" for sid, res in m["estado_por_caso"].items()]
    return "\n".join(lines)


def cmd_report(folder: Path) -> dict:
    m = metrics(folder)
    report = folder / "05-reporte.md"
    text = report.read_text(encoding="utf-8") if report.exists() else f"# Reporte\n\n## Métricas\n\n{MARK_START}\n{MARK_END}\n"
    if MARK_START not in text or MARK_END not in text:
        text += f"\n## Métricas\n\n{MARK_START}\n{MARK_END}\n"
    head, rest = text.split(MARK_START, 1)
    _, tail = rest.split(MARK_END, 1)
    report.write_text(f"{head}{MARK_START}\n{metrics_markdown(m)}\n{MARK_END}{tail}", encoding="utf-8")
    return m


# --------------------------------------------------------------------------- CLI

def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="qa_manual", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    pn = sub.add_parser("new", help="crear la carpeta de una historia")
    pn.add_argument("us", help="historia, p. ej. US12")
    pn.add_argument("titulo")
    pn.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="carpeta donde crear la historia (default: manual/historias)")
    pn.add_argument("--features", type=Path, help="carpeta qa/ de sdd (o un .feature) para cargar los casos")
    pn.add_argument("--force", action="store_true")
    pc = sub.add_parser("check", help="validar una historia")
    pc.add_argument("carpeta", type=Path)
    pc.add_argument("--json", action="store_true")
    pr = sub.add_parser("report", help="calcular métricas y actualizar 05-reporte.md")
    pr.add_argument("carpeta", type=Path)
    pr.add_argument("--json", action="store_true")
    a = p.parse_args(argv)

    if a.cmd == "new":
        target = cmd_new(a.us, a.titulo, a.root, a.features, a.force)
        print(f"Historia creada en {target}")
        return 0
    if a.cmd == "check":
        issues = cmd_check(a.carpeta)
        if a.json:
            print(json.dumps([asdict(i) for i in issues], ensure_ascii=False, indent=2))
        else:
            errors = sum(1 for i in issues if i.level == "error")
            print(f"{'OK' if errors == 0 else 'CON ERRORES'} — {errors} errores, {len(issues) - errors} advertencias.")
            for i in issues:
                print(f"  [{i.level}] {i.code} {i.message} {('(' + i.where + ')') if i.where else ''}")
        return 1 if any(i.level == "error" for i in issues) else 0
    m = cmd_report(a.carpeta)
    print(json.dumps(m, ensure_ascii=False, indent=2) if a.json else metrics_markdown(m))
    return 0


if __name__ == "__main__":
    sys.exit(main())
