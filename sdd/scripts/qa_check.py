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
  verify  Cruza los escenarios con el código de tests (dónde aparece cada ID), con
          los resultados de ejecución (JUnit XML o TRX) y, si se indica, con la
          ejecución manual (03-ejecucion.md de manual/), y da el estado por escenario.
  trace   Matriz de trazabilidad: requisito → escenarios → estado (evidencia de release).
  review  Señala en spec.md lo que impide probar: aclaraciones pendientes, términos
          vagos, historias sin criterios de aceptación, requisitos no obligatorios.
  tasks   Agrega a tasks.md una tarea por escenario que todavía no tenga tarea.
  report  Veredicto de cierre (APTO / APTO CON RIESGOS / NO APTO) a partir de verify,
          las prioridades de la Matriz y los bugs abiertos.

Ejemplos:
  python qa_check.py lint   --qa-dir specs/001-login/qa --spec specs/001-login/spec.md
  python qa_check.py verify --qa-dir specs/001-login/qa --tests ../app-tests --results reports/junit.xml
  python qa_check.py verify --qa-dir specs/001-login/qa --results reports/junit.xml --manual manual/historias/US1-login
  python qa_check.py trace  --qa-dir specs/001-login/qa --spec specs/001-login/spec.md --results reports/junit.xml
  python qa_check.py review --spec specs/001-login/spec.md
  python qa_check.py tasks  --qa-dir specs/001-login/qa --tasks-file specs/001-login/tasks.md --write
  python qa_check.py report --qa-dir specs/001-login/qa --tests tests --results reports/junit.xml --bugs bugs.md
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path

LAYERS = ("unit", "component", "api", "e2e", "perf")
# sinónimos de capa: se escriben distinto pero son la misma capa
LAYER_ALIASES = {"integracion": "api", "integración": "api"}


def canon_layer(text: str) -> str:
    """'@Integracion' -> 'api'; una capa válida queda igual; cualquier otra cosa, tal cual en minúsculas."""
    t = text.strip().lstrip("@").strip().lower()
    return LAYER_ALIASES.get(t, t)
# seguridad es un tipo de prueba, no una capa: se marca con @seguridad en un escenario de cualquier capa
SECURITY_TAGS = {"@seguridad", "@security"}
# temas de una spec o de un área de impacto que piden pruebas de seguridad
SECURITY_TOPIC = re.compile(r"(?i)\b(login|ingres\w*|contraseñ\w*|clave|password|token|sesi[oó]n|autentic\w*|autoriz\w*|permiso\w*|\brol(es)?\b"
                            r"|datos personales|pago\w*|tarjeta\w*|dinero|saldo|admin\w*)")
# un requisito que dice qué pasa cuando no se tiene permiso o las credenciales no sirven
SECURITY_OUTCOME = re.compile(r"(?i)\b(401|403|no autorizad\w*|sin permiso|rechaz\w*|deneg\w*|bloque\w*|cifrad\w*|enmascar\w*"
                              r"|unauthori[sz]ed|forbidden|exigir sesi[oó]n|requerir un token|requiere autenticaci[oó]n)")
# un escenario perf tiene que decir cuánto: un número con su unidad (500 ms, 2 s, 1 %, 50 usuarios, 100 rps)
PERF_THRESHOLD = re.compile(r"(?i)\d+(?:[.,]\d+)?\s*(ms|s\b|seg|segundos?|%|rps|req/s|tps|vus?\b|usuarios?|users?)")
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
CODE_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".cs", ".java", ".kt", ".py", ".rb", ".go", ".php", ".jmx", ".scala", ".yaml", ".yml"}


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
    steps: str = ""  # texto de los pasos, para reglas que miran el contenido (umbral de perf)
    security: bool = False  # @seguridad: tipo de prueba, se cuenta aparte en el reporte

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
            sc.layers = sorted({canon_layer(t) for t in all_tags if canon_layer(t) in LAYERS})
            sc.reqs = sorted({REQ_TAG.match(t).group(1) for t in all_tags if REQ_TAG.match(t)})
            sc.manual = any(t.lower() == "@manual" for t in all_tags)
            sc.security = any(t.lower() in SECURITY_TAGS for t in all_tags)
            scenarios.append(sc)
        elif scenarios and not in_examples and line and not line.startswith("#"):
            scenarios[-1].steps += line + "\n"  # pasos, tablas y docstrings: no afectan tags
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
            issues.append(Issue("error", "E004", f"Escenario sin capa (@unit, @component, @api, @e2e o @perf): '{sc.title}'.", where))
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
            capa = canon_layer(row.get("capa", ""))
            if sc.layer and capa != sc.layer:
                issues.append(Issue("error", "E012", f"{sid}: la capa del .feature (@{sc.layer}) no coincide con la Test Strategy ({capa or 'vacía'}).", where))
            if sc.layer == "perf" and not PERF_THRESHOLD.search(" ".join([sc.title, sc.steps, row.get("escenario", "")])):
                issues.append(Issue("error", "E023", f"{sid}: escenario de perf sin umbral medible (por ejemplo 'p95 < 500 ms con 20 usuarios'): sin un número no hay forma de decir si pasa.", where))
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

    risky = [a for a in impact_areas(strategy) if a["riesgo"].lower() == "alto" and SECURITY_TOPIC.search(" ".join(a.values()))]
    if risky and not any(sc.security for sc in seen.values()):
        areas = ", ".join(a["área"] or "?" for a in risky)
        issues.append(Issue("warning", "W022", f"Riesgo Alto de seguridad en el impacto ({areas}) y ningún escenario @seguridad: "
                                               "sumá casos de credenciales inválidas, falta de permiso o datos ajenos."))
    return scenarios, issues


def impact_areas(strategy: Path) -> list[dict[str, str]]:
    """Filas de la tabla de Impacto de strategy.md (Área | Cambio | Riesgo | Motivo)."""
    out: list[dict[str, str]] = []
    if not strategy.exists():
        return out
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
        if all(set(c) <= set("-: ") for c in cells) or "área" not in header or not any(h.startswith("riesgo") for h in header):
            continue
        row = dict(zip(header, cells))
        risk_col = next(h for h in header if h.startswith("riesgo"))
        out.append({"área": row.get("área", ""), "cambio": row.get("cambio", ""), "riesgo": re.sub(r"\W", "", row.get(risk_col, "")),
                    "motivo": row.get("motivo", "")})
    return out


# --------------------------------------------------------------------------- verify

def is_test_file(p: Path) -> bool:
    """Código de tests, o una colección de Postman (el ID va en el nombre de cada pedido)."""
    return p.suffix in CODE_EXT or p.name.endswith(".postman_collection.json")


def scan_tests(paths: list[Path]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for base in paths:
        files = [base] if base.is_file() else (
            p for p in base.rglob("*") if p.is_file() and is_test_file(p) and not (set(p.parts) & SKIP_DIRS)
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


MANUAL_RESULTS = {"pasa": "passed", "falla": "failed", "bloqueado": "blocked"}  # "No ejecutado" no cuenta
MANUAL_LABEL = {"passed": "pasa (manual)", "failed": "falla (manual)", "blocked": "bloqueado (manual)"}


def manual_run_files(paths: list[Path]) -> list[Path]:
    """Acepta archivos 03-ejecucion.md, carpetas de historia de manual/ o una carpeta con varias historias."""
    files: list[Path] = []
    for base in paths:
        if base.is_file():
            files.append(base)
        elif (base / "03-ejecucion.md").exists():
            files.append(base / "03-ejecucion.md")
        else:
            files.extend(sorted(base.rglob("03-ejecucion.md")))
    return files


def parse_manual_runs(paths: list[Path]) -> dict[str, str]:
    """Último resultado manual de cada ID (tabla con columnas ID y Resultado, como manual/03-ejecucion.md)."""
    runs: dict[str, str] = {}
    for f in manual_run_files(paths):
        header: list[str] | None = None
        for raw in f.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line.startswith("|"):
                header = None
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if header is None:
                header = [c.lower() for c in cells]
                continue
            if all(set(c) <= set("-: ") for c in cells) or not {"id", "resultado"} <= set(header):
                continue
            row = dict(zip(header, cells))
            m = ID_IN_TEXT.search(row.get("id", ""))
            status = MANUAL_RESULTS.get(row.get("resultado", "").strip().lower())
            if m and status:
                runs[norm_id(*m.groups())] = status  # la última fila de cada ID es la que vale
    return runs


def infer_layer(location: str) -> str | None:
    parts = [p.lower() for p in re.split(r"[\\/]", location)]
    for layer in LAYERS:
        if layer in parts:
            return layer
    return None


def verify(qa_dir: Path, tests: list[Path], result_files: list[Path],
           manual: list[Path] | None = None, layers: list[str] | None = None,
           tags: list[str] | None = None, skip_tags: list[str] | None = None) -> tuple[list[dict], list[Issue]]:
    """Estado de cada escenario. Con layers, solo los de esas capas (p. ej. un job de CI que corre solo perf).
    Con tags, solo los que tienen alguna de esas etiquetas; con skip_tags, se excluyen los que tienen alguna
    (p. ej. el job de un stack excluye @dast, que corre el job del escáner)."""
    issues: list[Issue] = []
    scenarios = [s for s in load_scenarios(qa_dir) if s.id]
    known = {s.id for s in scenarios}  # todos: un ID de otra capa no es un ID desconocido
    if layers:
        scenarios = [s for s in scenarios if s.layer in layers]
    norm = lambda t: (t if t.startswith("@") else "@" + t).lower()
    if tags:
        wanted = {norm(t) for t in tags}
        scenarios = [s for s in scenarios if wanted & {t.lower() for t in s.tags}]
    if skip_tags:
        unwanted = {norm(t) for t in skip_tags}
        scenarios = [s for s in scenarios if not unwanted & {t.lower() for t in s.tags}]
    locations = scan_tests(tests)
    results = parse_results(result_files)
    manual_runs = parse_manual_runs(manual or [])
    rows: list[dict] = []

    for sc in scenarios:
        locs = locations.get(sc.id, [])
        result = results.get(sc.id)
        by_hand = manual_runs.get(sc.id)
        fuente = "automático" if result else "-"
        if by_hand and result in (None, "skipped"):
            # sin resultado automático (o test omitido): vale la ejecución manual registrada
            estado = {"passed": "OK", "failed": "FALLA", "blocked": "BLOQUEADO"}[by_hand]
            result, fuente = MANUAL_LABEL[by_hand], "manual"
        elif sc.manual:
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
            "id": sc.id, "capa": sc.layer or "?", "escenario": sc.title, "requisitos": sc.reqs, "seguridad": sc.security,
            "automatizado_en": locs, "resultado": result or "-", "fuente": fuente, "estado": estado,
        })

    for sid in sorted(set(locations) - known):
        issues.append(Issue("warning", "W030", f"{sid} aparece en el código de tests pero no existe como escenario.", locations[sid][0]))
    for sid in sorted(set(results) - known):
        issues.append(Issue("warning", "W032", f"{sid} tiene resultado de ejecución pero no existe como escenario."))
    for sid in sorted(set(manual_runs) - known):
        issues.append(Issue("warning", "W033", f"{sid} tiene ejecución manual pero no existe como escenario."))
    return rows, issues


# --------------------------------------------------------------------------- trace

def spec_requirement_texts(spec: Path | None) -> dict[str, str]:
    texts: dict[str, str] = {}
    if spec and spec.exists():
        for line in spec.read_text(encoding="utf-8").splitlines():
            m = REQ_LINE.search(line)
            if m and m.group(1) not in texts:
                texts[m.group(1)] = m.group(2).strip()
    return texts


def requirement_status(estados: list[str]) -> str:
    if not estados:
        return "SIN ESCENARIOS"
    if "FALLA" in estados:
        return "FALLA"
    if all(e == "OK" for e in estados):
        return "VERIFICADO"
    return "SIN VERIFICAR"


def trace(qa_dir: Path, spec: Path | None, tests: list[Path], result_files: list[Path],
          manual: list[Path] | None = None) -> tuple[list[dict], list[dict], list[Issue]]:
    """Requisito → escenarios (capa y estado) → estado del requisito. Devuelve (requisitos, escenarios sin requisito, issues)."""
    rows, issues = verify(qa_dir, tests, result_files, manual)
    texts = spec_requirement_texts(spec)
    reqs = spec_requirements(spec) or sorted({r for row in rows for r in row["requisitos"]})
    out: list[dict] = []
    for r in reqs:
        covering = [row for row in rows if r in row["requisitos"]]
        out.append({
            "requisito": r,
            "descripcion": texts.get(r, ""),
            "escenarios": [{"id": c["id"], "capa": c["capa"], "estado": c["estado"], "fuente": c["fuente"]} for c in covering],
            "estado": requirement_status([c["estado"] for c in covering]),
        })
    orphans = [{"id": row["id"], "capa": row["capa"], "estado": row["estado"]} for row in rows if not row["requisitos"]]
    return out, orphans, issues


# --------------------------------------------------------------------------- review

NEEDS_CLARIFICATION = re.compile(r"\[(?:NEEDS CLARIFICATION|NECESITA ACLARACI[OÓ]N)[^\]]*\]", re.IGNORECASE)
VAGUE_TERMS = (
    "rápido", "rápida", "rápidamente", "lento", "fácil", "fácilmente", "intuitivo", "intuitiva", "amigable",
    "adecuado", "adecuada", "apropiado", "apropiada", "razonable", "eficiente", "robusto", "robusta", "flexible",
    "óptimo", "óptima", "suficiente", "normalmente", "generalmente", "a veces", "algunos", "algunas", "varios",
    "varias", "muchos", "muchas", "pocos", "pocas", "lo antes posible", "y/o", "etc",
    "fast", "quickly", "slow", "easy", "easily", "intuitive", "user-friendly", "appropriate", "adequate",
    "reasonable", "efficient", "robust", "flexible", "optimal", "sufficient", "usually", "normally", "sometimes",
    "some", "several", "many", "few", "as soon as possible", "and/or",
)
VAGUE_RE = re.compile(r"(?<![\wáéíóúñ])(" + "|".join(re.escape(t) for t in sorted(VAGUE_TERMS, key=len, reverse=True)) + r")(?![\wáéíóúñ])", re.IGNORECASE)
MANDATORY = re.compile(r"\b(MUST|SHALL|DEBE|DEBEN)\b")
OPTIONAL = re.compile(r"\b(SHOULD|MAY|DEBERÍA|DEBERIA|PUEDE|PODRÍA|PODRIA)\b")
ACCEPTANCE_STEP = re.compile(r"\*\*(Given|Dado|Dada|Dados|Dadas)\*\*|^\s*\d+\.\s+(Given|Dado|Dada)\b", re.IGNORECASE)
EDGE_HEADING = re.compile(r"^#+\s*(Edge Cases|Casos (borde|l[ií]mite|extremos))", re.IGNORECASE | re.MULTILINE)
REQ_LINE = re.compile(r"\*\*(FR-\d{3,})\*\*\s*:?\s*(.*)")


def review(spec: Path) -> list[Issue]:
    """Hallazgos objetivos de testabilidad en spec.md. Son observaciones para el equipo, no errores."""
    issues: list[Issue] = []
    text = spec.read_text(encoding="utf-8")
    lines = text.splitlines()
    story: tuple[int, int] | None = None  # (número, línea)
    story_has_acceptance = False

    def close_story() -> None:
        if story and not story_has_acceptance:
            issues.append(Issue("warning", "R003", f"La User Story {story[0]} no tiene escenarios de aceptación (Dado/Cuando/Entonces).", f"{spec.name}:{story[1]}"))

    for n, line in enumerate(lines, start=1):
        where = f"{spec.name}:{n}"
        m = STORY_HEADING.match(line)
        if m:
            close_story()
            story, story_has_acceptance = (int(m.group(1)), n), False
            continue
        if line.startswith("#") and story and not line.startswith("####"):
            close_story()
            story = None
        if ACCEPTANCE_STEP.search(line):
            story_has_acceptance = True
        for c in NEEDS_CLARIFICATION.findall(line):
            issues.append(Issue("warning", "R001", f"Aclaración pendiente: {c}", where))
        req = REQ_LINE.search(line)
        if req or ACCEPTANCE_STEP.search(line):
            vague = sorted({v.lower() for v in VAGUE_RE.findall(line)})
            if vague:
                quien = req.group(1) if req else "Escenario de aceptación"
                issues.append(Issue("warning", "R002", f"{quien}: término vago o no medible: {', '.join(vague)}.", where))
        if req and not MANDATORY.search(req.group(2)):
            tipo = "es opcional (SHOULD/DEBERÍA/PUEDE)" if OPTIONAL.search(req.group(2)) else "no dice qué es obligatorio (DEBE/MUST)"
            issues.append(Issue("warning", "R004", f"{req.group(1)} {tipo}: definí si se prueba y con qué resultado esperado.", where))
    close_story()

    if not spec_requirements(spec):
        issues.append(Issue("warning", "R005", "La spec no tiene requisitos FR-###: no se puede trazar la cobertura."))
    if not EDGE_HEADING.search(text):
        issues.append(Issue("warning", "R006", "La spec no tiene una sección de casos borde (Edge Cases / Casos borde)."))
    topics = sorted({m.group(1).lower() for m in SECURITY_TOPIC.finditer(text)})
    req_texts = [m.group(2) for m in (REQ_LINE.search(l) for l in lines) if m]
    if topics and not any(SECURITY_OUTCOME.search(t) for t in req_texts):
        issues.append(Issue("warning", "R007", f"La spec habla de {', '.join(topics[:5])} pero ningún requisito dice qué pasa sin permiso, "
                                               "con credenciales inválidas o con datos de otro usuario: sin eso no hay escenarios de seguridad."))
    return issues


def review_markdown(spec: Path, issues: list[Issue]) -> str:
    stories = len(spec_stories(spec))
    reqs = len(spec_requirements(spec))
    lines = [f"**Hallazgos automáticos:** {len(issues)} — {stories} historias, {reqs} requisitos.", ""]
    return "\n".join(lines + _issues_md(issues))


# --------------------------------------------------------------------------- config del proyecto

CONFIG_FILE = Path(".specify") / "qa-config.json"
CONFIG_KEYS = {"carpetas", "etiquetas", "guias", "resultados", "comandos", "manual"}
# Rutas dentro de cada plantilla de automation/ (relativas a la carpeta donde se copió). La clave es su carpeta en automation/.
STACK_PRESETS: dict[str, dict] = {
    "funcional/typescript-playwright": {"carpetas": {"api": "tests/api", "e2e": "tests/e2e"}, "resultados": ["reports/junit.xml"],
                              "comandos": ["npx playwright test"]},
    "funcional/csharp-xunit-playwright": {"carpetas": {"api": "QaKit.Tests/Tests/Api", "e2e": "QaKit.Tests/Tests/E2E"},
                                "resultados": ["reports/results.trx"],
                                "comandos": ['dotnet test QaKit.Tests --logger "trx;LogFileName=results.trx" --results-directory reports']},
    "funcional/java-restassured-selenium": {"carpetas": {"api": "src/test/java/qakit/tests/api", "e2e": "src/test/java/qakit/tests/e2e"},
                                  "resultados": ["target/surefire-reports/TEST-*.xml"], "comandos": ["./mvnw test"]},
    "funcional/python-pytest": {"carpetas": {"api": "tests/api", "e2e": "tests/e2e"}, "resultados": ["reports/junit.xml"],
                      "comandos": ["uv run pytest"]},
    "funcional/postman-newman": {"carpetas": {"api": "collection"}, "resultados": ["reports/junit.xml"], "comandos": ["npm test"]},
    # mobile va por etiqueta: sus escenarios son e2e, pero con @mobile van a este proyecto y no al de la web
    "funcional/mobile-appium": {"etiquetas": {"mobile": "tests/e2e"}, "resultados": ["reports/junit.xml"],
                                "comandos": ["bash ci/run-android.sh"]},
    "performance/k6": {"carpetas": {"perf": "tests/perf"}, "resultados": ["reports/junit-*.xml"],
                "comandos": ['mkdir -p reports && for f in tests/perf/*.js; do k6 run "$f"; done']},
    "performance/jmeter": {"carpetas": {"perf": "plans"}, "resultados": ["reports/junit-*.xml"], "comandos": ["python run.py"]},
    "seguridad/zap": {"etiquetas": {"dast": "plans"}, "resultados": ["reports/junit-*.xml"], "comandos": ["python run.py"]},
    "componente/node-test": {"carpetas": {"component": "test"}, "resultados": ["reports/junit.xml"], "comandos": ["npm test"]},
    "componente/dotnet-webapplicationfactory": {"carpetas": {"component": "PostsService.Tests"}, "resultados": ["reports/results.trx"],
                                               "comandos": ['dotnet test PostsService.Tests --logger "trx;LogFileName=results.trx" --results-directory reports']},
    "componente/java-spring-mockmvc": {"carpetas": {"component": "src/test/java"}, "resultados": ["target/surefire-reports/TEST-*.xml"],
                                      "comandos": ["./mvnw test"]},
    "componente/python-fastapi": {"carpetas": {"component": "tests"}, "resultados": ["reports/junit.xml"], "comandos": ["uv run pytest"]},
}
# También se acepta el nombre de la carpeta solo (python-pytest, k6, zap…) y los nombres anteriores a la reorganización.
STACK_ALIASES: dict[str, str] = {
    **{key.split("/", 1)[1]: key for key in STACK_PRESETS},
    "k6-perf": "performance/k6", "jmeter-perf": "performance/jmeter", "zap-security": "seguridad/zap",
    **{f"component/{key.split('/', 1)[1]}": key for key in STACK_PRESETS if key.startswith("componente/")},
}


def stack_key(name: str) -> str:
    """'python-pytest', 'funcional/python-pytest' o 'k6-perf' -> la clave de STACK_PRESETS."""
    name = name.strip().strip("/").replace("\\", "/")
    return name if name in STACK_PRESETS else STACK_ALIASES.get(name, name)


@dataclass
class QaConfig:
    """.specify/qa-config.json: dónde se escriben los tests de cada capa y dónde quedan sus resultados.
    Todas las rutas son relativas a la raíz del proyecto (la carpeta que tiene .specify/)."""
    path: Path
    root: Path
    data: dict

    def _list(self, value) -> list[str]:
        return [value] if isinstance(value, str) else [v for v in (value or []) if isinstance(v, str)]

    def folders(self) -> dict[str, list[str]]:
        return {canon_layer(k): self._list(v) for k, v in (self.data.get("carpetas") or {}).items()}

    def tag_folders(self) -> dict[str, list[str]]:
        return {k.lstrip("@").lower(): self._list(v) for k, v in (self.data.get("etiquetas") or {}).items()}

    def guide(self, key: str) -> str | None:
        guides = self.data.get("guias") or {}
        return guides.get(key) or guides.get("*")

    def target(self, sc: Scenario) -> tuple[str | None, str | None]:
        """(carpeta donde va el test, guía a seguir) para un escenario: primero por etiqueta, después por capa."""
        tags = {t.lstrip("@").lower() for t in sc.tags}
        for tag, dirs in self.tag_folders().items():
            if tag in tags and dirs:
                return dirs[0], self.guide("@" + tag) or self.guide(sc.layer or "")
        dirs = self.folders().get(sc.layer or "", [])
        return (dirs[0] if dirs else None), self.guide(sc.layer or "")

    def tests(self) -> list[Path]:
        dirs = [d for v in [*self.folders().values(), *self.tag_folders().values()] for d in v]
        return [self.root / d for d in dict.fromkeys(dirs) if (self.root / d).exists()]

    def results(self) -> list[Path]:
        found: list[Path] = []
        for pattern in self._list(self.data.get("resultados")):
            found.extend(sorted(self.root.glob(pattern)) if any(c in pattern for c in "*?[") else
                         [self.root / pattern] if (self.root / pattern).exists() else [])
        return list(dict.fromkeys(found))

    def manual(self) -> list[Path]:
        return [self.root / m for m in self._list(self.data.get("manual")) if (self.root / m).exists()]


def find_config(start: Path) -> Path | None:
    """Busca .specify/qa-config.json desde start hacia arriba, hasta la raíz del repo (la carpeta con .git)."""
    here = start.resolve()
    for d in [here, *here.parents]:
        if (d / CONFIG_FILE).is_file():
            return d / CONFIG_FILE
        if (d / ".git").exists():
            return None
    return None


def load_config(path: Path) -> tuple[QaConfig | None, list[Issue]]:
    where = str(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        return None, [Issue("error", "C001", f"No se pudo leer la configuración: {e}", where)]
    if not isinstance(data, dict):
        return None, [Issue("error", "C001", "La configuración tiene que ser un objeto JSON.", where)]
    cfg = QaConfig(path=path, root=path.parent.parent, data=data)
    return cfg, config_issues(cfg)


def config_issues(cfg: QaConfig) -> list[Issue]:
    where = str(cfg.path)
    issues: list[Issue] = []
    for key in cfg.data:
        if not key.startswith("_") and key not in CONFIG_KEYS:
            issues.append(Issue("error", "C002", f"Clave desconocida {key!r} (válidas: {', '.join(sorted(CONFIG_KEYS))}).", where))
    for layer in cfg.folders():
        if layer not in LAYERS:
            issues.append(Issue("error", "C003", f"Capa desconocida {layer!r} en carpetas (válidas: {', '.join(LAYERS)}).", where))
    left = sorted(set(PLACEHOLDER.findall(json.dumps(cfg.data, ensure_ascii=False))))
    if left:
        issues.append(Issue("error", "C005", f"La configuración tiene textos sin completar: {', '.join(left)}.", where))
    paths = [d for v in [*cfg.folders().values(), *cfg.tag_folders().values()] for d in v]
    paths += [g for g in (cfg.data.get("guias") or {}).values() if isinstance(g, str)] + cfg._list(cfg.data.get("manual"))
    for rel in dict.fromkeys(paths):
        if not PLACEHOLDER.search(rel) and not (cfg.root / rel).exists():
            issues.append(Issue("warning", "C004", f"La ruta {rel} no existe (relativa a {cfg.root}).", where))
    if not cfg._list(cfg.data.get("resultados")):
        issues.append(Issue("warning", "C006", "No hay resultados configurados: verify no va a encontrar reportes.", where))
    return issues


def config_layer_issues(cfg: QaConfig, qa_dir: Path) -> list[Issue]:
    """W040: escenarios automatizados de una capa (o etiqueta) sin carpeta en la configuración."""
    issues: list[Issue] = []
    missing: dict[str, list[str]] = {}
    for sc in load_scenarios(qa_dir):
        if sc.id and not sc.manual and cfg.target(sc)[0] is None:
            missing.setdefault(sc.layer or "?", []).append(sc.id)
    for layer, ids in sorted(missing.items()):
        issues.append(Issue("warning", "W040", f"La capa {layer} no tiene carpeta en {CONFIG_FILE.as_posix()} "
                                               f"({', '.join(ids)}): definí dónde se escriben sus tests.", str(cfg.path)))
    return issues


def init_config(root: Path, stack_dir: str, stack: str | None) -> tuple[Path, list[str]]:
    """Crea o completa .specify/qa-config.json con las rutas de un stack copiado en stack_dir (relativo a root)."""
    path = root / CONFIG_FILE
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
        "_ayuda": "Rutas relativas a la raíz del proyecto. carpetas: dónde se escriben los tests de cada capa (la primera, si hay "
                  "varias); etiquetas: carpetas para escenarios con una etiqueta (p. ej. dast); guias: README a seguir por capa o "
                  "etiqueta (* = todas); resultados: reportes JUnit XML o TRX (acepta *); comandos: cómo correr la suite; "
                  "manual: carpeta de manual/ con la ejecución manual."}
    base = stack_dir.rstrip("/").replace("\\", "/")
    if stack:
        preset = STACK_PRESETS[stack_key(stack)]
    else:  # proyecto de tests existente: rutas a completar
        preset = {"carpetas": {"api": "<carpeta de los tests de API>", "e2e": "<carpeta de los tests E2E>"},
                  "resultados": ["<reporte JUnit XML o TRX>"], "comandos": ["<comando que corre la suite>"]}
    join = lambda rel: rel if rel.startswith("<") else f"{base}/{rel}" if base not in ("", ".") else rel
    changes: list[str] = []
    for section in ("carpetas", "etiquetas"):
        for key, rel in preset.get(section, {}).items():
            current = data.setdefault(section, {}).get(key)
            current = [current] if isinstance(current, str) else list(current or [])
            if join(rel) not in current:
                current.append(join(rel))
                changes.append(f"{section}.{key}: {join(rel)}")
            data[section][key] = current[0] if len(current) == 1 else current
            guide = f"{base}/README.md" if base not in ("", ".") else "README.md"
            guide_key = key if section == "carpetas" else "@" + key
            if (root / guide).exists() and guide_key not in data.setdefault("guias", {}):
                data["guias"][guide_key] = guide
                changes.append(f"guias.{guide_key}: {guide}")
    for section in ("resultados", "comandos"):
        values = data.setdefault(section, [])
        for v in preset.get(section, []):
            v = join(v) if section == "resultados" else (f'cd "{base}" && {v}' if base not in ("", ".") and not v.startswith("<") else v)
            if v not in values:
                values.append(v)
                changes.append(f"{section}: {v}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path, changes


# --------------------------------------------------------------------------- tasks

TASK_ID = re.compile(r"\bT(\d{3,})\b")
QA_TASKS_HEADING = "## Fase QA: automatización de escenarios"


def qa_tasks(qa_dir: Path, tasks_file: Path, cfg: QaConfig | None = None) -> tuple[list[str], str]:
    """Tareas nuevas (una por escenario sin tarea en tasks.md) y el bloque markdown a agregar.
    Con la configuración del proyecto, cada tarea dice en qué carpeta va el test y qué guía seguir."""
    scenarios = [s for s in load_scenarios(qa_dir) if s.id]
    current = tasks_file.read_text(encoding="utf-8") if tasks_file.exists() else ""
    already = {norm_id(*m.groups()) for m in ID_IN_TEXT.finditer(current)}
    numbers = [int(n) for n in TASK_ID.findall(current)]
    width = max([len(n) for n in TASK_ID.findall(current)] + [3])
    next_n = max(numbers, default=0) + 1

    new: list[str] = []
    for sc in sorted(scenarios, key=lambda s: (int(s.id[2:].split("-")[0]), s.id)):
        if sc.id in already:
            continue
        us = sc.id.split("-")[0]
        reqs = f" — cubre {', '.join(sc.reqs)}" if sc.reqs else ""
        if sc.manual:
            text = f"Ejecutar a mano @{sc.id} ({sc.layer}) y registrar el resultado: {sc.title}{reqs}"
        else:
            where = ""
            if cfg:
                folder, guide = cfg.target(sc)
                where = (f" en `{folder}`" + (f", siguiendo `{guide}`," if guide else "")) if folder else \
                    f" (la capa no tiene carpeta en {CONFIG_FILE.as_posix()}: definirla antes de implementar)"
            text = f"Automatizar @{sc.id} ({sc.layer}){where} con el ID en el nombre del test: {sc.title}{reqs}"
        new.append(f"- [ ] T{next_n:0{width}d} [{us}] {text}")
        next_n += 1
    if new and not re.search(r"qa[._-]verify|qa_check\.py verify", current):
        commands = cfg._list(cfg.data.get("comandos")) if cfg else []
        run = f"Correr la suite ({'; '.join(f'`{c}`' for c in commands)}) y verificar" if commands else "Verificar"
        new.append(f"- [ ] T{next_n:0{width}d} {run} los escenarios contra tests y resultados (comando `speckit.qa.verify`)")

    if not new:
        return [], ""
    block: list[str] = []
    if QA_TASKS_HEADING not in current:
        block += ["", "---", "", QA_TASKS_HEADING, "",
                  "**Propósito**: un test por escenario de `qa/features/`, en la capa que define la Test Strategy, "
                  "con el ID `@US<n>-S<nn>` en el nombre o las etiquetas del test.", ""]
    else:
        block += [""]
    block += new
    return new, "\n".join(block) + "\n"


# --------------------------------------------------------------------------- report

OPEN_BUG_STATES = ("abierto", "en curso", "resuelto")  # resuelto = falta verificar → sigue abierto para QA
SEVERITIES = ("crítica", "alta", "media", "baja")
STATE_TO_RESULT = {"OK": "Pasa", "FALLA": "Falla", "BLOQUEADO": "Bloqueado"}  # el resto (sin automatizar, sin resultado, omitido, manual pendiente) = No ejecutado


def suggest_verdict(estado: dict[str, str], prioridad: dict[str, str], open_bug_severities: list[str]) -> str:
    """Misma regla que manual/ (qa_manual.py): estado por escenario en Pasa/Falla/Bloqueado/No ejecutado."""
    sev = [s.lower() for s in open_bug_severities]
    alta_no_ok = [sid for sid in estado if prioridad.get(sid, "").lower() == "alta" and estado[sid] != "Pasa"]
    if "crítica" in sev or "alta" in sev or any(estado[s] in ("Falla", "Bloqueado") for s in alta_no_ok):
        return "NO APTO"
    if any(v in ("Falla", "Bloqueado", "No ejecutado") for v in estado.values()) or sev:
        return "APTO CON RIESGOS"
    return "APTO" if estado else "SIN CASOS"


def parse_bugs(files: list[Path]) -> list[dict[str, str]]:
    """Filas de tablas markdown con columnas Severidad y Estado (como manual/04-bugs.md)."""
    bugs: list[dict[str, str]] = []
    for f in files:
        header: list[str] | None = None
        for raw in f.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line.startswith("|"):
                header = None
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if header is None:
                header = [c.lower() for c in cells]
                continue
            if all(set(c) <= set("-: ") for c in cells) or not {"severidad", "estado"} <= set(header):
                continue
            row = dict(zip(header, cells))
            if row.get("severidad", "").startswith("<"):
                continue  # fila de ejemplo de la plantilla
            bugs.append(row)
    return bugs


def exit_criteria(strategy: Path) -> list[str]:
    if not strategy.exists():
        return []
    out: list[str] = []
    inside = False
    for line in strategy.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            inside = "criterios de salida" in line.lower()
            continue
        if inside and line.strip().startswith(("- ", "* ")):
            out.append(line.strip()[2:].strip())
    return out


def manual_bug_files(paths: list[Path]) -> list[Path]:
    """04-bugs.md de las carpetas de manual/ indicadas (junto a cada 03-ejecucion.md)."""
    return [f.parent / "04-bugs.md" for f in manual_run_files(paths) if (f.parent / "04-bugs.md").exists()]


def report(qa_dir: Path, tests: list[Path], result_files: list[Path], bug_files: list[Path],
           manual: list[Path] | None = None) -> dict:
    rows, issues = verify(qa_dir, tests, result_files, manual)
    bug_files = list(dict.fromkeys([*bug_files, *manual_bug_files(manual or [])]))  # sin repetir archivos
    matrix = parse_matrix(qa_dir / "strategy.md")
    prioridad = {sid: row.get("prioridad", "").strip() for sid, row in matrix.items()}
    estado = {r["id"]: STATE_TO_RESULT.get(r["estado"], "No ejecutado") for r in rows}
    bugs = parse_bugs(bug_files)
    open_bugs = [b for b in bugs if b.get("estado", "").lower() in OPEN_BUG_STATES]
    veredicto = suggest_verdict(estado, prioridad, [b.get("severidad", "") for b in open_bugs])

    motivos: list[str] = []
    for b in open_bugs:
        if b.get("severidad", "").lower() in ("crítica", "alta"):
            motivos.append(f"Bug {b.get('severidad')} abierto: {b.get('bug', '?')} {b.get('título', b.get('titulo', ''))}".strip())
    for r in rows:
        p = prioridad.get(r["id"], "")
        if estado[r["id"]] != "Pasa":
            motivos.append(f"{r['id']} (prioridad {p or '?'}): {r['estado']}")
    for b in open_bugs:
        if b.get("severidad", "").lower() not in ("crítica", "alta"):
            motivos.append(f"Bug {b.get('severidad')} abierto: {b.get('bug', '?')}")

    total = len(rows)
    pasa = sum(1 for v in estado.values() if v == "Pasa")
    falla = sum(1 for v in estado.values() if v == "Falla")
    return {
        "veredicto_sugerido": veredicto,
        "total": total,
        "por_capa": {l: sum(1 for r in rows if r["capa"] == l) for l in LAYERS},
        "por_estado": {e: sum(1 for r in rows if r["estado"] == e) for e in sorted({r["estado"] for r in rows})},
        "ejecucion_pct": round(100 * (pasa + falla) / total, 1) if total else 0.0,
        "pasa_pct": round(100 * pasa / (pasa + falla), 1) if pasa + falla else 0.0,
        "bugs_abiertos_por_severidad": {s: sum(1 for b in open_bugs if b.get("severidad", "").lower() == s) for s in SEVERITIES},
        "motivos": motivos,
        "seguridad": {e: sum(1 for r in rows if r["seguridad"] and r["estado"] == e) for e in sorted({r["estado"] for r in rows if r["seguridad"]})},
        "escenarios": [{**r, "prioridad": prioridad.get(r["id"], "")} for r in rows],
        "bugs_abiertos": open_bugs,
        "criterios_de_salida": exit_criteria(qa_dir / "strategy.md"),
        "observaciones": [asdict(i) for i in issues],
    }


def report_markdown(rep: dict) -> str:
    s = rep["bugs_abiertos_por_severidad"]
    lines = [
        f"**Veredicto sugerido:** {rep['veredicto_sugerido']}",
        "",
        f"_Generado: {dt.datetime.now().strftime('%Y-%m-%d %H:%M')} por `qa_check.py report`._",
        "",
        "| Métrica | Valor |",
        "|---|---|",
        f"| Escenarios | {rep['total']} ({', '.join(f'{k}: {v}' for k, v in rep['por_capa'].items() if v)}) |",
        f"| Estados | {', '.join(f'{k}: {v}' for k, v in rep['por_estado'].items()) or '—'} |",
        f"| Ejecución | {rep['ejecucion_pct']} % |",
        f"| Pasan (de los ejecutados) | {rep['pasa_pct']} % |",
        f"| Bugs abiertos | Crítica {s['crítica']} · Alta {s['alta']} · Media {s['media']} · Baja {s['baja']} |",
        *([f"| Seguridad (@seguridad) | {sum(rep['seguridad'].values())} escenarios: {', '.join(f'{k}: {v}' for k, v in rep['seguridad'].items())} |"]
          if rep.get("seguridad") else []),
        "",
        "### Motivos",
        "",
        *([f"- {m}" for m in rep["motivos"]] or ["- Todos los escenarios pasan y no hay bugs abiertos."]),
        "",
        "### Escenarios",
        "",
        "| ID | Capa | Prioridad | Estado |",
        "|---|---|---|---|",
        *[f"| {r['id']}{' (seguridad)' if r.get('seguridad') else ''} | {r['capa']} | {r['prioridad'] or '—'} | {r['estado']} |" for r in rep["escenarios"]],
        "",
        "### Criterios de salida (de la Test Strategy)",
        "",
        *([f"- [ ] {c}" for c in rep["criterios_de_salida"]] or ["- La Test Strategy no define criterios de salida."]),
    ]
    return "\n".join(lines)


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


def trace_markdown(reqs: list[dict], orphans: list[dict], issues: list[Issue]) -> str:
    counts: dict[str, int] = {}
    for r in reqs:
        counts[r["estado"]] = counts.get(r["estado"], 0) + 1
    resumen = ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())) or "sin requisitos"
    lines = [f"**Requisitos:** {len(reqs)} — {resumen}.", "",
             f"_Generado: {dt.datetime.now().strftime('%Y-%m-%d %H:%M')} por `qa_check.py trace`._", "",
             "| Requisito | Descripción | Escenarios (capa, estado) | Estado |", "|---|---|---|---|"]
    for r in reqs:
        desc = r["descripcion"] if len(r["descripcion"]) <= 90 else r["descripcion"][:87] + "..."
        esc = "<br>".join(f"{e['id']} ({e['capa']}, {e['estado']}{', manual' if e['fuente'] == 'manual' else ''})" for e in r["escenarios"]) or "—"
        lines.append(f"| {r['requisito']} | {desc.replace('|', '/')} | {esc} | {r['estado']} |")
    if orphans:
        lines += ["", "**Escenarios sin requisito:** " + ", ".join(f"{o['id']} ({o['estado']})" for o in orphans)]
    lines += ["", *_issues_md(issues)]
    return "\n".join(lines)


def cmd_config(a) -> int:
    root = a.root.resolve()
    if a.init:
        if a.dir is None:
            sys.stderr.write("--init necesita --dir (la carpeta del stack o del proyecto de tests, relativa a --root).\n")
            return 2
        path, changes = init_config(root, a.dir, a.stack)
        sys.stdout.write(f"{'Sin cambios' if not changes else 'Actualizado'}: {path}\n" + "".join(f"  + {c}\n" for c in changes))
    path = root / CONFIG_FILE
    if not path.exists():
        sys.stdout.write(f"No hay {CONFIG_FILE.as_posix()} en {root}: creala con `config --init --stack <stack> --dir <carpeta>`.\n")
        return 1
    cfg, issues = load_config(path)
    if cfg and a.qa_dir:
        issues += config_layer_issues(cfg, a.qa_dir)
    if cfg:
        lines = ["", "| Capa o etiqueta | Carpeta de tests | Guía |", "|---|---|---|"]
        lines += [f"| {k} | {'<br>'.join(v)} | {cfg.guide(k) or '—'} |" for k, v in cfg.folders().items()]
        lines += [f"| @{k} | {'<br>'.join(v)} | {cfg.guide('@' + k) or '—'} |" for k, v in cfg.tag_folders().items()]
        lines += ["", f"**Resultados:** {', '.join(cfg._list(cfg.data.get('resultados'))) or '—'} "
                      f"({len(cfg.results())} reportes encontrados ahora)",
                  f"**Comandos:** {'; '.join(f'`{c}`' for c in cfg._list(cfg.data.get('comandos'))) or '—'}",
                  f"**Manual:** {', '.join(cfg._list(cfg.data.get('manual'))) or '—'}", ""]
        sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.write(("".join(f"[{i.level}] {i.code} {i.message}\n" for i in issues)) or "Sin observaciones.\n")
    return 1 if any(i.level == "error" for i in issues) else 0


def _emit(text: str, out: str | None) -> None:
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text + "\n", encoding="utf-8")
    sys.stdout.write(text + "\n")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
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
    pv.add_argument("--manual", nargs="*", type=Path, default=[], help="carpetas de manual/ (o archivos 03-ejecucion.md) con la ejecución manual")
    pv.add_argument("--strict", action="store_true", help="falla también si hay escenarios sin automatizar, sin resultado, omitidos o bloqueados")
    pv.add_argument("--capas", nargs="+", choices=LAYERS, help="verificar solo los escenarios de estas capas (p. ej. un job que corre solo perf)")
    pv.add_argument("--etiqueta", nargs="+", metavar="TAG", help="verificar solo los escenarios con alguna de estas etiquetas (p. ej. @dast)")
    pv.add_argument("--sin-etiqueta", nargs="+", metavar="TAG", help="excluir los escenarios con alguna de estas etiquetas")
    pv.add_argument("--json", action="store_true")
    pv.add_argument("--out")

    pr = sub.add_parser("review", help="hallazgos de testabilidad en spec.md")
    pr.add_argument("--spec", required=True, type=Path)
    pr.add_argument("--json", action="store_true")
    pr.add_argument("--out")

    pt = sub.add_parser("tasks", help="tareas de QA para tasks.md (una por escenario sin tarea)")
    pt.add_argument("--qa-dir", required=True, type=Path)
    pt.add_argument("--tasks-file", required=True, type=Path, help="tasks.md de la feature")
    pt.add_argument("--write", action="store_true", help="agregar las tareas a tasks.md (si no, solo mostrarlas)")

    pp = sub.add_parser("report", help="veredicto de cierre a partir de verify, prioridades y bugs")
    pp.add_argument("--qa-dir", required=True, type=Path)
    pp.add_argument("--tests", nargs="*", type=Path, default=[])
    pp.add_argument("--results", nargs="*", type=Path, default=[])
    pp.add_argument("--bugs", nargs="*", type=Path, default=[], help="archivos .md con tabla de bugs (Severidad y Estado)")
    pp.add_argument("--manual", nargs="*", type=Path, default=[], help="carpetas de manual/: suma su ejecución y sus bugs (04-bugs.md)")
    pp.add_argument("--strict", action="store_true", help="falla también con APTO CON RIESGOS")
    pp.add_argument("--json", action="store_true")
    pp.add_argument("--out")

    px = sub.add_parser("trace", help="matriz requisito → escenarios → estado")
    px.add_argument("--qa-dir", required=True, type=Path)
    px.add_argument("--spec", type=Path, help="spec.md: lista completa de requisitos y su texto")
    px.add_argument("--tests", nargs="*", type=Path, default=[])
    px.add_argument("--results", nargs="*", type=Path, default=[])
    px.add_argument("--manual", nargs="*", type=Path, default=[])
    px.add_argument("--strict", action="store_true", help="falla también si hay requisitos sin verificar")
    px.add_argument("--json", action="store_true")
    px.add_argument("--out")

    pc = sub.add_parser("config", help="crea o valida .specify/qa-config.json (dónde van los tests de cada capa y sus resultados)")
    pc.add_argument("--root", type=Path, default=Path("."), help="raíz del proyecto (la carpeta que tiene o va a tener .specify/)")
    pc.add_argument("--init", action="store_true", help="crear o completar la configuración con las rutas de un stack")
    pc.add_argument("--stack", type=stack_key, choices=sorted(STACK_PRESETS), metavar="STACK",
                    help="plantilla de automation/ copiada en --dir, por su carpeta (funcional/python-pytest, performance/k6, seguridad/zap, componente/node-test…) o solo su nombre (python-pytest, k6…); sin --stack: proyecto de tests existente")
    pc.add_argument("--dir", help="carpeta del stack o del proyecto de tests, relativa a --root")
    pc.add_argument("--qa-dir", type=Path, help="carpeta qa/ de una feature: avisa si alguna de sus capas no tiene carpeta (W040)")

    for sp in (pl, pv, pt, pp, px):
        sp.add_argument("--config", type=Path, help=f"configuración del proyecto (por defecto se busca {CONFIG_FILE.as_posix()} hacia arriba)")
        sp.add_argument("--sin-config", action="store_true", help="no usar la configuración del proyecto")

    a = p.parse_args(argv)

    if a.cmd == "config":
        return cmd_config(a)

    cfg, cfg_issues = None, []
    if not a.sin_config:
        cfg_path = a.config or find_config(a.qa_dir)
        if a.config and not a.config.exists():
            sys.stderr.write(f"No existe: {a.config}\n")
            return 2
        if cfg_path:
            cfg, cfg_issues = load_config(cfg_path)
    if a.cmd in ("verify", "report", "trace") and cfg_issues:
        bad = [i for i in cfg_issues if i.level == "error"]
        if bad or cfg is None:
            sys.stderr.write("La configuración tiene errores (corré `qa_check.py config`):\n" + "".join(f"  {i.code} {i.message}\n" for i in cfg_issues))
            return 2
    if cfg and a.cmd in ("verify", "report", "trace"):
        a.tests = a.tests or cfg.tests()
        a.results = a.results or cfg.results()
        a.manual = a.manual or cfg.manual()
        sys.stderr.write(f"Configuración: {cfg.path} · {len(a.tests)} carpetas de tests, {len(a.results)} reportes, {len(a.manual)} carpetas de manual\n")

    if a.cmd == "trace":
        missing = [str(f) for f in [*a.tests, *a.results, *a.manual] + ([a.spec] if a.spec else []) if not f.exists()]
        if missing:
            sys.stderr.write(f"No existe: {', '.join(missing)}\n")
            return 2
        reqs, orphans, issues = trace(a.qa_dir, a.spec, a.tests, a.results, a.manual)
        if a.json:
            _emit(json.dumps({"requisitos": reqs, "escenarios_sin_requisito": orphans, "issues": [asdict(i) for i in issues]},
                             ensure_ascii=False, indent=2), a.out)
        else:
            _emit(trace_markdown(reqs, orphans, issues), a.out)
        bad = {"FALLA", "SIN ESCENARIOS"} | ({"SIN VERIFICAR"} if a.strict else set())
        return 1 if any(r["estado"] in bad for r in reqs) else 0

    if a.cmd == "review":
        if not a.spec.exists():
            sys.stderr.write(f"No existe: {a.spec}\n")
            return 2
        issues = review(a.spec)
        if a.json:
            _emit(json.dumps({"issues": [asdict(i) for i in issues]}, ensure_ascii=False, indent=2), a.out)
        else:
            _emit(review_markdown(a.spec, issues), a.out)
        return 0

    if a.cmd == "tasks":
        if not a.tasks_file.exists():
            sys.stderr.write(f"No existe: {a.tasks_file}\n")
            return 2
        new, block = qa_tasks(a.qa_dir, a.tasks_file, cfg)
        if not new:
            sys.stdout.write("Sin tareas nuevas: todos los escenarios ya tienen tarea en tasks.md.\n")
            return 0
        if a.write:
            current = a.tasks_file.read_text(encoding="utf-8")
            a.tasks_file.write_text(current.rstrip("\n") + "\n" + block, encoding="utf-8")
            sys.stdout.write(f"Se agregaron {len(new)} tareas a {a.tasks_file}:\n")
        sys.stdout.write(block)
        return 0

    if a.cmd == "report":
        missing = [str(f) for f in [*a.tests, *a.results, *a.bugs, *a.manual] if not f.exists()]
        if missing:
            sys.stderr.write(f"No existe: {', '.join(missing)}\n")
            return 2
        rep = report(a.qa_dir, a.tests, a.results, a.bugs, a.manual)
        _emit(json.dumps(rep, ensure_ascii=False, indent=2) if a.json else report_markdown(rep), a.out)
        bad = {"NO APTO", "SIN CASOS"} | ({"APTO CON RIESGOS"} if a.strict else set())
        return 1 if rep["veredicto_sugerido"] in bad else 0

    if a.cmd == "lint":
        scenarios, issues = lint(a.qa_dir, a.spec)
        if cfg_issues or cfg:
            issues += cfg_issues + (config_layer_issues(cfg, a.qa_dir) if cfg else [])
        if a.json:
            _emit(json.dumps({"scenarios": [asdict(s) for s in scenarios], "issues": [asdict(i) for i in issues]},
                             ensure_ascii=False, indent=2), a.out)
        else:
            _emit(lint_markdown(scenarios, issues), a.out)
        return 1 if any(i.level == "error" for i in issues) else 0

    missing = [str(f) for f in [*a.tests, *a.results, *a.manual] if not f.exists()]
    if missing:
        sys.stderr.write(f"No existe: {', '.join(missing)}\n")
        return 2
    rows, issues = verify(a.qa_dir, a.tests, a.results, a.manual, a.capas, a.etiqueta, a.sin_etiqueta)
    if a.json:
        _emit(json.dumps({"scenarios": rows, "issues": [asdict(i) for i in issues]}, ensure_ascii=False, indent=2), a.out)
    else:
        _emit(verify_markdown(rows, issues), a.out)
    bad = {"FALLA"} | ({"SIN AUTOMATIZAR", "SIN RESULTADO", "OMITIDO", "BLOQUEADO"} if a.strict else set())
    return 1 if any(r["estado"] in bad for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
