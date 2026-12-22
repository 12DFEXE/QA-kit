#!/usr/bin/env python3
"""qa_check — validador determinístico de la extensión QA para Spec Kit.

Sin dependencias (solo biblioteca estándar de Python 3.10+).

Subcomandos:
  lint    Valida los .feature de una historia contra la regla del kit:
          cada escenario tiene exactamente un ID @US<n>-S<nn> (único) y exactamente
          una capa (@unit, @api o @e2e), coherente con la Matriz de escenarios de la
          Test Strategy (capa, requisitos y prioridad); los IDs y requisitos existen en
          spec.md, cada requisito FR-### queda cubierto por un .feature y la Test
          Strategy no conserva textos de la plantilla sin completar.
  verify  Cruza los escenarios con el código de tests (dónde aparece cada ID) y con
          los resultados de ejecución (JUnit XML o TRX) y da el estado por escenario.

Ejemplos:
  python qa_check.py lint   --qa-dir specs/001-login/qa --spec specs/001-login/spec.md
  python qa_check.py verify --qa-dir specs/001-login/qa --tests ../app-tests --results reports/junit.xml
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path

LAYERS = ("unit", "api", "e2e")
ID_TAG = re.compile(r"^@US(\d+)-S(\d{2,})$")
# En código y reportes el ID puede aparecer como US1-S01, @US1-S01 o US1_S01.
ID_IN_TEXT = re.compile(r"(?<![A-Za-z0-9])US(\d+)[-_]S(\d{2,})(?![0-9])")
REQ_IN_SPEC = re.compile(r"\b(FR-\d{3,})\b")
REQ_TAG = re.compile(r"^@(FR-\d{3,})$")
# Encabezados de historia en spec.md: "### User Story 1 - ..." (Spec Kit) o "### Historia 1 ..." / "Historia de usuario 1".
STORY_HEADING = re.compile(r"^#+\s*(?:User Story|Historia(?: de usuario)?)\s+(\d+)\b", re.IGNORECASE | re.MULTILINE)
PRIORITIES = ("alta", "media", "baja")
PLACEHOLDER = re.compile(r"<[^<>\n]+>")
STRATEGY_TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "strategy-template.md"

FEATURE_KW = ("feature:", "característica:", "caracteristica:", "funcionalidad:", "necesidad del negocio:")
RULE_KW = ("rule:", "regla:")
BACKGROUND_KW = ("background:", "antecedentes:", "contexto:")
SCENARIO_KW = (
    "scenario outline:", "scenario template:", "scenario:", "example:",
    "esquema del escenario:", "esquema de escenario:", "escenario:", "ejemplo:",
)
EXAMPLES_KW = ("examples:", "scenarios:", "ejemplos:")

SKIP_DIRS = {
    "node_modules", ".git", "bin", "obj", "target", "build", "dist", ".venv", "venv",
    "__pycache__", "reports", "test-results", "playwright-report", "TestResults", ".gradle", ".idea", ".vs",
}
COMMENT_PREFIXES = ("//", "#", "/*", "*", "--")
CODE_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".cs", ".java", ".kt", ".py", ".rb", ".go", ".php"}


# --------------------------------------------------------------------------- modelo

@dataclass
class Scenario:
    title: str
    file: str
    line: int
    tags: list[str]
    ids: list[str] = field(default_factory=list)
    layers: list[str] = field(default_factory=list)
    reqs: list[str] = field(default_factory=list)
    manual: bool = False

    @property
    def id(self) -> str | None:
        return self.ids[0] if len(self.ids) == 1 else None

    @property
    def layer(self) -> str | None:
        return self.layers[0] if len(self.layers) == 1 else None


@dataclass
class Issue:
    level: str  # "error" | "warning"
    code: str
    message: str
    where: str = ""


def norm_id(us: str, s: str) -> str:
    return f"US{int(us)}-S{s}"


# --------------------------------------------------------------------------- Gherkin

def _parse_tags(line: str) -> list[str]:
    line = line.split(" #", 1)[0]
    return [t for t in line.split() if t.startswith("@")]


def parse_feature(path: Path, root: Path | None = None) -> list[Scenario]:
    """Parser mínimo de Gherkin: alcanza para tags y títulos (en inglés o español)."""
    rel = (path.relative_to(root) if root else path).as_posix()
    feature_tags: list[str] = []
    rule_tags: list[str] = []
    pending: list[str] = []
    scenarios: list[Scenario] = []
    in_examples = False

    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        low = line.lower()
        if line.startswith("@"):
            pending.extend(_parse_tags(line))
            continue
        if low.startswith(FEATURE_KW):
            feature_tags, pending = pending, []
            in_examples = False
        elif low.startswith(RULE_KW):
            rule_tags, pending = pending, []
            in_examples = False
        elif low.startswith(BACKGROUND_KW):
            pending = []
            in_examples = False
        elif low.startswith(EXAMPLES_KW):
            pending = []  # tags de Examples no cambian el ID ni la capa del escenario
            in_examples = True
        elif low.startswith(SCENARIO_KW):
            title = line.split(":", 1)[1].strip()
            own = pending
            pending = []
            in_examples = False
            all_tags = feature_tags + rule_tags + own
            sc = Scenario(title=title, file=rel, line=n, tags=all_tags)
            for t in own:  # el ID se exige a nivel de escenario, nunca heredado
                m = ID_TAG.match(t)
                if m:
                    sc.ids.append(norm_id(*m.groups()))
            sc.layers = sorted({t[1:].lower() for t in all_tags if t[1:].lower() in LAYERS})
            sc.reqs = sorted({REQ_TAG.match(t).group(1) for t in all_tags if REQ_TAG.match(t)})
            sc.manual = any(t.lower() == "@manual" for t in all_tags)
            scenarios.append(sc)
        # cualquier otra línea (pasos, tablas, docstrings) no afecta tags
    return scenarios


def load_scenarios(qa_dir: Path) -> list[Scenario]:
    files = sorted(qa_dir.rglob("*.feature"))
    out: list[Scenario] = []
    for f in files:
        out.extend(parse_feature(f, qa_dir))
    return out


# --------------------------------------------------------------------------- Test Strategy

def parse_matrix(strategy: Path) -> dict[str, dict[str, str]]:
    """Lee la tabla 'Matriz de escenarios' de strategy.md: ID | Escenario | Capa | Requisitos | ..."""
    rows: dict[str, dict[str, str]] = {}
    if not strategy.exists():
        return rows
    header: list[str] | None = None
    for raw in strategy.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if all(set(c) <= set("-: ") for c in cells):
            continue
        if "id" not in header or "capa" not in header:
            continue
        row = dict(zip(header, cells))
        m = ID_IN_TEXT.search(row.get("id", ""))
        if m:
            rows[norm_id(*m.groups())] = row
    return rows


def spec_requirements(spec: Path | None) -> list[str]:
    if not spec or not spec.exists():
        return []
    return sorted(set(REQ_IN_SPEC.findall(spec.read_text(encoding="utf-8"))))


def spec_stories(spec: Path | None) -> set[int]:
    if not spec or not spec.exists():
        return set()
    return {int(n) for n in STORY_HEADING.findall(spec.read_text(encoding="utf-8"))}


def template_placeholders() -> set[str]:
    """Textos <...> de la plantilla de la Test Strategy: si siguen en strategy.md, falta completarla."""
    if not STRATEGY_TEMPLATE.exists():
        return set()
    return set(PLACEHOLDER.findall(STRATEGY_TEMPLATE.read_text(encoding="utf-8")))


# --------------------------------------------------------------------------- lint

def lint(qa_dir: Path, spec: Path | None) -> tuple[list[Scenario], list[Issue]]:
    issues: list[Issue] = []
    scenarios = load_scenarios(qa_dir)
    if not scenarios:
        issues.append(Issue("error", "E000", f"No hay escenarios en {qa_dir} (se buscan archivos *.feature)."))
        return scenarios, issues

    seen: dict[str, Scenario] = {}
    for sc in scenarios:
        where = f"{sc.file}:{sc.line}"
        bad_ids = [t for t in sc.tags if t.upper().startswith("@US") and not ID_TAG.match(t)]
        for t in bad_ids:
            issues.append(Issue("error", "E001", f"Tag con formato de ID inválido: {t} (formato: @US<n>-S<nn>).", where))
        if not sc.ids:
            issues.append(Issue("error", "E002", f"Escenario sin ID: '{sc.title}'.", where))
        elif len(sc.ids) > 1:
            issues.append(Issue("error", "E003", f"Escenario con más de un ID: {', '.join(sc.ids)}.", where))
        if not sc.layers:
            issues.append(Issue("error", "E004", f"Escenario sin capa (@unit, @api o @e2e): '{sc.title}'.", where))
        elif len(sc.layers) > 1:
            issues.append(Issue("error", "E005", f"Escenario con más de una capa: {', '.join(sc.layers)}.", where))
        if sc.id:
            if sc.id in seen:
                prev = seen[sc.id]
                issues.append(Issue("error", "E006", f"ID duplicado {sc.id} (ya usado en {prev.file}:{prev.line}).", where))
            else:
                seen[sc.id] = sc

    strategy = qa_dir / "strategy.md"
    matrix = parse_matrix(strategy)
    if not matrix:
        issues.append(Issue("error", "E010", "No se encontró la Matriz de escenarios en strategy.md (tabla con columnas ID y Capa)."))
    else:
        for sid, sc in seen.items():
            where = f"{sc.file}:{sc.line}"
            row = matrix.get(sid)
            if row is None:
                issues.append(Issue("error", "E011", f"{sid} no está en la Matriz de escenarios de la Test Strategy.", where))
                continue
            capa = row.get("capa", "").strip().lower().lstrip("@")
            if sc.layer and capa != sc.layer:
                issues.append(Issue("error", "E012", f"{sid}: la capa del .feature (@{sc.layer}) no coincide con la Test Strategy ({capa or 'vacía'}).", where))
            matrix_reqs = sorted(set(REQ_IN_SPEC.findall(row.get("requisitos", ""))))
            if matrix_reqs != sc.reqs:
                issues.append(Issue("error", "E022", f"{sid}: los requisitos del .feature ({', '.join(sc.reqs) or 'ninguno'}) no coinciden con la Test Strategy ({', '.join(matrix_reqs) or 'ninguno'}).", where))
        for sid, row in matrix.items():
            if sid not in seen:
                issues.append(Issue("error", "E013", f"{sid} está en la Test Strategy pero no tiene escenario en ningún .feature."))
            prioridad = row.get("prioridad")
            if prioridad is None:
                issues.append(Issue("error", "E014", "La Matriz de escenarios no tiene la columna Prioridad (Alta, Media o Baja)."))
                break
            if prioridad.strip().lower() not in PRIORITIES:
                issues.append(Issue("error", "E014", f"{sid}: prioridad inválida '{prioridad.strip()}' (Alta, Media o Baja)."))

    if strategy.exists():
        left = sorted(set(PLACEHOLDER.findall(strategy.read_text(encoding="utf-8"))) & template_placeholders())
        if left:
            issues.append(Issue("error", "E016", f"La Test Strategy conserva textos de la plantilla sin completar: {', '.join(left)}.", strategy.name))

    stories = spec_stories(spec)
    if stories:
        for sid, sc in seen.items():
            n = int(sid[2:].split("-")[0])
            if n not in stories:
                issues.append(Issue("error", "E015", f"{sid}: spec.md no tiene la User Story {n}.", f"{sc.file}:{sc.line}"))
    elif spec is not None and spec.exists():
        issues.append(Issue("warning", "W021", f"No se encontraron historias ('### User Story <n>') en {spec}; no se validaron los IDs contra la spec."))

    reqs = spec_requirements(spec)
    if reqs:
        known = set(reqs)
        covered: set[str] = set()
        for sc in seen.values():
            covered.update(sc.reqs)
            for r in sc.reqs:
                if r not in known:
                    issues.append(Issue("error", "E021", f"{sc.id}: el requisito {r} no existe en spec.md.", f"{sc.file}:{sc.line}"))
        for r in reqs:
            if r not in covered:
                issues.append(Issue("error", "E020", f"Requisito {r} de spec.md sin escenario que lo cubra en un .feature."))
    elif spec is not None:
        issues.append(Issue("warning", "W020", f"No se encontraron requisitos FR-### en {spec}; no se validó la cobertura."))

    return scenarios, issues


# --------------------------------------------------------------------------- verify

def scan_tests(paths: list[Path]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for base in paths:
        files = [base] if base.is_file() else (
            p for p in base.rglob("*") if p.is_file() and p.suffix in CODE_EXT and not (set(p.parts) & SKIP_DIRS)
        )
        for f in files:
            try:
                text = f.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            seen_here: set[str] = set()
            for n, line in enumerate(text.splitlines(), start=1):
                if line.lstrip().startswith(COMMENT_PREFIXES):
                    continue
                for m in ID_IN_TEXT.finditer(line):
                    sid = norm_id(*m.groups())
                    if sid not in seen_here:  # una ubicación por archivo: la primera
                        seen_here.add(sid)
                        found.setdefault(sid, []).append(f"{f.as_posix()}:{n}")
    return found


RANK = {"failed": 3, "skipped": 1, "passed": 2}


def _merge(results: dict[str, str], sid: str, status: str) -> None:
    prev = results.get(sid)
    if prev is None or RANK[status] > RANK[prev]:
        results[sid] = status


def parse_results(files: list[Path]) -> dict[str, str]:
    """JUnit XML (Playwright, pytest, Surefire, etc.) y TRX (dotnet test --logger trx)."""
    results: dict[str, str] = {}
    for f in files:
        root = ET.parse(f).getroot()
        tag = root.tag.split("}")[-1]
        if tag == "TestRun":  # TRX
            for el in root.iter():
                if el.tag.split("}")[-1] != "UnitTestResult":
                    continue
                outcome = (el.get("outcome") or "").lower()
                status = "passed" if outcome == "passed" else "failed" if outcome in ("failed", "error", "timeout", "aborted") else "skipped"
                for m in ID_IN_TEXT.finditer(el.get("testName", "")):
                    _merge(results, norm_id(*m.groups()), status)
            continue
        for tc in root.iter("testcase"):
            kids = {c.tag for c in tc}
            status = "failed" if kids & {"failure", "error"} else "skipped" if "skipped" in kids else "passed"
            text = " ".join([tc.get("name", ""), tc.get("classname", "")] +
                            [p.get("value", "") for p in tc.iter("property")])
            for sid in {norm_id(*m.groups()) for m in ID_IN_TEXT.finditer(text)}:
                _merge(results, sid, status)
    return results


def infer_layer(location: str) -> str | None:
    parts = [p.lower() for p in re.split(r"[\\/]", location)]
    for layer in LAYERS:
        if layer in parts:
            return layer
    return None


def verify(qa_dir: Path, tests: list[Path], result_files: list[Path]) -> tuple[list[dict], list[Issue]]:
    issues: list[Issue] = []
    scenarios = [s for s in load_scenarios(qa_dir) if s.id]
    locations = scan_tests(tests)
    results = parse_results(result_files)
    rows: list[dict] = []
    known = {s.id for s in scenarios}

    for sc in scenarios:
        locs = locations.get(sc.id, [])
        result = results.get(sc.id)
        if sc.manual:
            estado = "MANUAL"
        elif not locs and not result:
            estado = "SIN AUTOMATIZAR"
        elif result == "failed":
            estado = "FALLA"
        elif result == "passed":
            estado = "OK"
        elif result == "skipped":
            estado = "OMITIDO"
        else:
            estado = "SIN RESULTADO"
        for loc in locs:
            inferred = infer_layer(loc)
            if inferred and sc.layer and inferred != sc.layer:
                issues.append(Issue("warning", "W031", f"{sc.id} es @{sc.layer} pero aparece en una carpeta de capa '{inferred}'.", loc))
        rows.append({
            "id": sc.id, "capa": sc.layer or "?", "escenario": sc.title,
            "automatizado_en": locs, "resultado": result or "-", "estado": estado,
        })

    for sid in sorted(set(locations) - known):
        issues.append(Issue("warning", "W030", f"{sid} aparece en el código de tests pero no existe como escenario.", locations[sid][0]))
    for sid in sorted(set(results) - known):
        issues.append(Issue("warning", "W032", f"{sid} tiene resultado de ejecución pero no existe como escenario."))
    return rows, issues


# --------------------------------------------------------------------------- salida

def _issues_md(issues: list[Issue]) -> list[str]:
    if not issues:
        return ["Sin observaciones."]
    out = ["| Nivel | Código | Detalle | Dónde |", "|---|---|---|---|"]
    for i in issues:
        out.append(f"| {i.level} | {i.code} | {i.message} | {i.where} |")
    return out


def lint_markdown(scenarios: list[Scenario], issues: list[Issue]) -> str:
    errors = sum(1 for i in issues if i.level == "error")
    lines = [
        f"**Resultado:** {'PASA' if errors == 0 else 'NO PASA'} — {len(scenarios)} escenarios, "
        f"{errors} errores, {len(issues) - errors} advertencias.",
        "",
        "| ID | Capa | Requisitos | Escenario | Archivo |",
        "|---|---|---|---|---|",
    ]
    for s in scenarios:
        lines.append(f"| {', '.join(s.ids) or '—'} | {', '.join(s.layers) or '—'} | {', '.join(s.reqs) or '—'} | {s.title} | {s.file}:{s.line} |")
    lines += ["", *_issues_md(issues)]
    return "\n".join(lines)


def verify_markdown(rows: list[dict], issues: list[Issue]) -> str:
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["estado"]] = counts.get(r["estado"], 0) + 1
    resumen = ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())) or "sin escenarios"
    lines = [f"**Resumen:** {resumen}.", "", "| ID | Capa | Estado | Resultado | Automatizado en | Escenario |", "|---|---|---|---|---|---|"]
    for r in rows:
        locs = "<br>".join(r["automatizado_en"]) or "—"
        lines.append(f"| {r['id']} | {r['capa']} | {r['estado']} | {r['resultado']} | {locs} | {r['escenario']} |")
    lines += ["", *_issues_md(issues)]
    return "\n".join(lines)


def _emit(text: str, out: str | None) -> None:
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text + "\n", encoding="utf-8")
    sys.stdout.write(text + "\n")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="qa_check", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    pl = sub.add_parser("lint", help="valida IDs, capas, Test Strategy y cobertura de requisitos")
    pl.add_argument("--qa-dir", required=True, type=Path, help="carpeta qa/ de la historia (strategy.md + *.feature)")
    pl.add_argument("--spec", type=Path, help="spec.md de la historia, para validar cobertura de FR-###")
    pl.add_argument("--json", action="store_true")
    pl.add_argument("--out", help="además, escribir el resultado en este archivo")

    pv = sub.add_parser("verify", help="cruza escenarios con código de tests y resultados")
    pv.add_argument("--qa-dir", required=True, type=Path)
    pv.add_argument("--tests", nargs="*", type=Path, default=[], help="carpetas o archivos de tests donde buscar los IDs")
    pv.add_argument("--results", nargs="*", type=Path, default=[], help="reportes JUnit XML o TRX")
    pv.add_argument("--strict", action="store_true", help="falla también si hay escenarios sin automatizar o sin resultado")
    pv.add_argument("--json", action="store_true")
    pv.add_argument("--out")

    a = p.parse_args(argv)

    if a.cmd == "lint":
        scenarios, issues = lint(a.qa_dir, a.spec)
        if a.json:
            _emit(json.dumps({"scenarios": [asdict(s) for s in scenarios], "issues": [asdict(i) for i in issues]},
                             ensure_ascii=False, indent=2), a.out)
        else:
            _emit(lint_markdown(scenarios, issues), a.out)
        return 1 if any(i.level == "error" for i in issues) else 0

    missing = [str(f) for f in [*a.tests, *a.results] if not f.exists()]
    if missing:
        sys.stderr.write(f"No existe: {', '.join(missing)}\n")
        return 2
    rows, issues = verify(a.qa_dir, a.tests, a.results)
    if a.json:
        _emit(json.dumps({"scenarios": rows, "issues": [asdict(i) for i in issues]}, ensure_ascii=False, indent=2), a.out)
    else:
        _emit(verify_markdown(rows, issues), a.out)
    bad = {"FALLA"} | ({"SIN AUTOMATIZAR", "SIN RESULTADO", "OMITIDO"} if a.strict else set())
    return 1 if any(r["estado"] in bad for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
