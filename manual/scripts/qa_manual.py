#!/usr/bin/env python3
"""qa_manual — workspace de prueba manual por historia.

Sin dependencias (solo biblioteca estándar de Python 3.10+).

Subcomandos:
  new     Crea la carpeta de una historia con las 6 partes (análisis, casos, ejecución, bugs, reporte, exploratoria).
          Con --features carga los casos desde los .feature de la extensión sdd (ID, capa, pasos).
  check   Valida la consistencia: IDs y capas de los casos, ejecuciones (fecha, evidencia) y bugs que
          apuntan a casos reales, credenciales escritas en archivos y el veredicto final. Con --features
          compara los casos con los .feature de sdd.
  sync    Actualiza 02-casos.md desde los .feature de sdd sin tocar ejecuciones ni bugs.
  report  Calcula métricas, sugiere un veredicto y las escribe en 05-reporte.md. Con --ciclo, solo
          con las ejecuciones de ese ciclo; si hay ciclos, compara cada caso entre ciclos.

Ejemplos:
  python qa_manual.py new US12 "Login con 2FA"
  python qa_manual.py new US1 "Demo" --features ../sdd/examples/001-demo/qa
  python qa_manual.py check historias/US12-login-con-2fa --features ../specs/012-login/qa
  python qa_manual.py sync  historias/US12-login-con-2fa --features ../specs/012-login/qa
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
FILES = ("01-analisis.md", "02-casos.md", "03-ejecucion.md", "04-bugs.md", "05-reporte.md", "06-exploratoria.md")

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
CASE_COLUMNS = ("id", "caso", "capa", "prioridad", "precondiciones", "pasos", "resultado esperado")
DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:[ T]\d{2}:\d{2}(?::\d{2})?)?$")
NO_VALUE = ("", "-", "—", "n/a", "na")
VERDICTS = ("NO APTO", "APTO CON RIESGOS", "APTO")  # de más estricto a más permisivo
CLOSED_STATES = ("verificado", "cerrado")
TEXT_EXT = {".md", ".txt", ".log", ".json", ".har", ".csv", ".xml", ".yml", ".yaml"}
SECRET_PATTERNS = (
    ("clave o token con valor", re.compile(
        r"(?i)\b(clave|contraseña|contrasena|password|passwd|pwd|secret|secreto|token|api[_-]?key|access[_-]?key)\b"
        r"[\"']?\s*[:=]\s*[\"']?(?!<|\*{3}|\$|%|\{\{)([^\s\"'|<>,;]{6,})")),
    ("encabezado Bearer", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{16,}")),
    ("clave privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("JWT", re.compile(r"\beyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{5,}")),
    ("token de GitHub", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}")),
    ("clave de AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
)
FINDING_TYPES = {"bug": "Bug", "escenario nuevo": "Escenario nuevo", "pregunta": "Pregunta", "sin acción": "Sin acción", "sin accion": "Sin acción"}
SESSION_RE = re.compile(r"^##\s*Sesi[oó]n\s+(\S+)", re.I)
ENV_REF = re.compile(r"^[A-Z][A-Z0-9_]{2,}$")  # QA_PASSWORD: nombre de variable, no un valor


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


def parse_sessions(folder: Path) -> list[dict]:
    """Sesiones de 06-exploratoria.md. Las que conservan el objetivo de la plantilla (<...>) no cuentan."""
    path = folder / "06-exploratoria.md"
    if not path.exists():
        return []
    sessions: list[dict] = []
    current: dict | None = None
    header: list[str] | None = None
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        m = SESSION_RE.match(line)
        if m:
            current = {"id": m.group(1), "line": n, "objetivo": "", "fecha": "", "duracion": "", "hallazgos": []}
            sessions.append(current)
            header = None
            continue
        if current is None:
            continue
        if (o := re.search(r"\*\*Objetivo:?\*\*:?\s*(.*)", line)):
            current["objetivo"] = o.group(1).strip()
        if (f := re.search(r"\*\*Fecha:?\*\*:?\s*([^·|]*)", line)):
            current["fecha"] = f.group(1).strip()
        if (d := re.search(r"\*\*Duraci[oó]n:?\*\*:?\s*([^·|]*)", line)):
            current["duracion"] = d.group(1).strip()
        if not line.startswith("|"):
            header = None
            continue
        cells = _cells(line)
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if all(set(c) <= set("-: ") for c in cells) or not {"hallazgo", "tipo", "destino"} <= set(header):
            continue
        row = dict(zip(header, cells))
        if not row.get("hallazgo", "").startswith("<"):
            row["_line"] = str(n)
            current["hallazgos"].append(row)
    return [s for s in sessions if s["objetivo"] and not s["objetivo"].startswith("<")]


def _date_issue(value: str, who: str, where: str) -> Issue | None:
    m = DATE_RE.match(value.strip())
    try:
        day = dt.date.fromisoformat(m.group(1)) if m else None
    except ValueError:
        day = None
    if day is None:
        return Issue("error", "M014", f"{who}: fecha inválida {value!r} (formato AAAA-MM-DD).", where)
    if day > dt.date.today():
        return Issue("error", "M015", f"{who}: fecha en el futuro ({value}).", where)
    return None


def exploratory_issues(folder: Path, bug_ids: set[str]) -> list[Issue]:
    issues: list[Issue] = []
    for ses in parse_sessions(folder):
        where = f"06-exploratoria.md:{ses['line']}"
        if (issue := _date_issue(ses["fecha"], f"Sesión {ses['id']}", where)):
            issues.append(issue)
        if not re.match(r"^\d+", ses["duracion"]):
            issues.append(Issue("warning", "M061", f"Sesión {ses['id']}: falta la duración en minutos.", where))
        if not ses["hallazgos"]:
            issues.append(Issue("warning", "M062", f"Sesión {ses['id']}: no tiene hallazgos (si no hubo, anotá uno 'Sin acción' con lo que se cubrió).", where))
        for h in ses["hallazgos"]:
            hw = f"06-exploratoria.md:{h['_line']}"
            tipo = FINDING_TYPES.get(h.get("tipo", "").strip().lower())
            destino = h.get("destino", "").strip()
            label = f"Sesión {ses['id']}, hallazgo {h.get('#', '?')}"
            if tipo is None:
                issues.append(Issue("error", "M063", f"{label}: tipo inválido {h.get('tipo')!r} (Bug, Escenario nuevo, Pregunta o Sin acción).", hw))
            elif tipo == "Bug" and destino not in bug_ids:
                issues.append(Issue("error", "M064", f"{label}: el bug {destino or '(vacío)'} no está en 04-bugs.md.", hw))
            elif tipo == "Escenario nuevo" and not norm_id(destino.split()[0] if destino else ""):
                issues.append(Issue("error", "M065", f"{label}: un escenario nuevo necesita un ID propuesto US<n>-S<nn> en Destino.", hw))
            elif tipo in ("Pregunta", "Sin acción") and destino.lower() in NO_VALUE:
                issues.append(Issue("error", "M066", f"{label}: escribí la pregunta o el motivo en Destino.", hw))
    return issues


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
    last_run: dict[str, str] = {}
    for r in runs:
        where = f"03-ejecucion.md:{r['_line']}"
        sid = norm_id(r.get("id", ""))
        if sid is None or sid not in known:
            issues.append(Issue("error", "M010", f"La ejecución apunta a un caso inexistente: {r.get('id')!r}.", where))
        if (issue := _date_issue(r.get("fecha", ""), str(sid or r.get("id")), where)):
            issues.append(issue)
        # columnas opcionales: si la tabla las tiene, se esperan completas
        if "versión" in r and r["versión"].strip().lower() in NO_VALUE:
            issues.append(Issue("warning", "M017", f"{sid or r.get('id')}: falta la versión probada.", where))
        if "ejecutado por" in r and r["ejecutado por"].strip().lower() in NO_VALUE:
            issues.append(Issue("warning", "M018", f"{sid or r.get('id')}: falta quién ejecutó.", where))
        for ev in re.split(r"[,\s]+", r.get("evidencia", "").strip()):
            if ev.lower() in NO_VALUE or ev.startswith(("http://", "https://")):
                continue
            ev = ev.strip("`")
            if not ((folder / "evidencia" / ev).exists() or (folder / ev).exists()):
                issues.append(Issue("error", "M016", f"{sid or r.get('id')}: la evidencia {ev!r} no existe en evidencia/.", where))
        res = r.get("resultado", "").strip().lower()
        if sid and res in RESULTS:
            last_run[sid] = res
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
        if b.get("estado", "").lower() in CLOSED_STATES and sid and last_run.get(sid) == "falla":
            issues.append(Issue("error", "M023", f"Bug {b.get('bug')} está {b.get('estado')} pero la última ejecución de {sid} falla: falta el re-test que lo respalde.", where))

    issues += exploratory_issues(folder, bug_ids)
    issues += secret_issues(folder)
    issues += verdict_issues(folder)
    return issues


def secret_issues(folder: Path) -> list[Issue]:
    """Credenciales escritas en los archivos de la historia o en evidencia de texto. Nunca muestra el valor."""
    issues: list[Issue] = []
    for f in sorted(folder.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in TEXT_EXT:
            continue
        try:
            lines = f.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        for n, line in enumerate(lines, start=1):
            for kind, rx in SECRET_PATTERNS:
                m = rx.search(line)
                if not m:
                    continue
                if kind == "clave o token con valor" and ENV_REF.match(m.group(2)):
                    continue
                rel = f.relative_to(folder).as_posix()
                issues.append(Issue("error", "M030", f"Posible credencial ({kind}) escrita en {rel}: sacala del archivo y usá variables de entorno.", f"{rel}:{n}"))
                break
    return issues


def final_verdict(folder: Path) -> tuple[str | None, bool]:
    """(veredicto escrito en '## Veredicto final', tiene 'Aceptado por:')."""
    report = folder / "05-reporte.md"
    if not report.exists():
        return None, False
    text = report.read_text(encoding="utf-8")
    m = re.search(r"^##\s*Veredicto final\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S | re.I)
    if not m:
        return None, False
    body = re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S)  # los comentarios de la plantilla no cuentan
    first = next((l.strip() for l in body.splitlines() if l.strip()), "")
    if first.startswith("<"):
        return None, False
    upper = first.upper().lstrip("*_ ")
    verdict = next((v for v in sorted(VERDICTS, key=len, reverse=True) if upper.startswith(v)), None)
    accepted = bool(re.search(r"aceptado por:\s*[^\s<]", body, re.I))
    return verdict, accepted


def verdict_issues(folder: Path) -> list[Issue]:
    verdict, accepted = final_verdict(folder)
    m = metrics(folder)
    if verdict is None:
        if m["total"] and not m["resultados"]["No ejecutado"]:  # ejecución terminada: el reporte debería cerrarse
            return [Issue("warning", "M040", "Todos los casos tienen ejecución pero el veredicto final de 05-reporte.md no está completo.", "05-reporte.md")]
        return []
    suggested = m["veredicto_sugerido"]
    if suggested in VERDICTS and VERDICTS.index(verdict) > VERDICTS.index(suggested) and not accepted:
        return [Issue("error", "M041", f"El veredicto final ({verdict}) es más permisivo que el sugerido ({suggested}): agregá 'Aceptado por: <nombre o rol>' con quién acepta el riesgo.", "05-reporte.md")]
    return []


# --------------------------------------------------------------------------- sdd: comparar y sincronizar

def story_us(folder: Path) -> str | None:
    """US<n> de la historia: del nombre de la carpeta (US12-...) o, si no lo tiene, del ID más común de sus casos."""
    prefix = folder.name.split("-", 1)[0].upper()
    if US_RE.match(prefix):
        return f"US{int(prefix[2:])}"
    ids = [norm_id(c.get("id", "")) for c in load(folder)[0]]
    stories = [i.split("-")[0] for i in ids if i]
    return max(set(stories), key=stories.count) if stories else None


def story_cases_from_features(folder: Path, features: Path) -> list[dict[str, str]]:
    us = story_us(folder)
    if us is None:
        raise SystemExit(f"No se pudo saber la historia de {folder}: nombrá la carpeta US<n>-... o cargá al menos un caso.")
    return [c for c in cases_from_features(features) if c["id"].startswith(us + "-")]


def features_issues(folder: Path, features: Path) -> list[Issue]:
    """Compara 02-casos.md con los .feature de sdd: sdd define ID, título, capa y prioridad."""
    issues: list[Issue] = []
    cases, _, _ = load(folder)
    mine = {norm_id(c.get("id", "")): c for c in cases if norm_id(c.get("id", ""))}
    theirs = {c["id"]: c for c in story_cases_from_features(folder, features)}
    for sid, fc in theirs.items():
        c = mine.get(sid)
        if c is None:
            issues.append(Issue("error", "M050", f"{sid} está en los .feature pero no tiene caso: corré sync."))
            continue
        where = f"02-casos.md:{c['_line']}"
        if c.get("capa", "").lower().strip("@ ") != fc["capa"]:
            issues.append(Issue("error", "M052", f"{sid}: la capa ({c.get('capa')}) no coincide con el .feature ({fc['capa']}).", where))
        if fc["prioridad"] and c.get("prioridad", "").lower() != fc["prioridad"].lower():
            issues.append(Issue("warning", "M053", f"{sid}: la prioridad ({c.get('prioridad') or 'vacía'}) no coincide con la Test Strategy ({fc['prioridad']}).", where))
        if c.get("caso", "").strip() != fc["caso"].strip():
            issues.append(Issue("warning", "M054", f"{sid}: el título no coincide con el .feature ('{fc['caso']}'): corré sync.", where))
    for sid, c in mine.items():
        if sid not in theirs:
            issues.append(Issue("warning", "M051", f"{sid} ya no está en los .feature: revisá si se renombró o se quitó.", f"02-casos.md:{c['_line']}"))
    return issues


def _row(values: dict[str, str], header: list[str]) -> str:
    return "| " + " | ".join(_md_cell(values.get(h, "")) for h in header) + " |"


def cmd_sync(folder: Path, features: Path, steps: bool) -> list[str]:
    """Actualiza 02-casos.md desde los .feature. Devuelve la lista de cambios."""
    path = folder / "02-casos.md"
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next((i for i, l in enumerate(lines) if l.strip().startswith("|")
                  and all(c in [x.lower() for x in _cells(l)] for c in ("id", "capa"))), None)
    if start is None:
        raise SystemExit(f"No se encontró la tabla de casos en {path}.")
    end = start + 1
    while end < len(lines) and lines[end].strip().startswith("|"):
        end += 1
    header = [c.lower() for c in _cells(lines[start])]
    existing = []
    for l in lines[start + 2:end]:
        row = dict(zip(header, _cells(l)))
        if not row.get("caso", "").startswith("<"):
            existing.append(row)
    by_id = {norm_id(r.get("id", "")): r for r in existing if norm_id(r.get("id", ""))}

    changes: list[str] = []
    order: list[dict[str, str]] = []
    for fc in story_cases_from_features(folder, features):
        source = {"id": fc["id"], "caso": fc["caso"], "capa": fc["capa"], "prioridad": fc["prioridad"],
                  "precondiciones": fc["precondiciones"], "pasos": fc["pasos"], "resultado esperado": fc["esperado"]}
        row = by_id.pop(fc["id"], None)
        if row is None:
            order.append(source)
            changes.append(f"+ {fc['id']}: caso nuevo")
            continue
        owned = ["caso", "capa", "prioridad"] + (["precondiciones", "pasos", "resultado esperado"] if steps else [])
        diff = [k for k in owned if source[k] and row.get(k, "") != source[k]]
        for k in diff:
            row[k] = source[k]
        if diff:
            changes.append(f"~ {fc['id']}: {', '.join(diff)}")
        order.append(row)
    for sid, row in by_id.items():  # casos que ya no están en los .feature: se conservan (pueden tener ejecuciones)
        order.append(row)
        changes.append(f"? {sid}: ya no está en los .feature (se conserva)")
    new_rows = [_row(r, header) for r in order]
    path.write_text("\n".join(lines[:start + 2] + new_rows + lines[end:]) + "\n", encoding="utf-8")
    return changes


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


def cycles_of(runs: list[dict]) -> list[str]:
    seen: list[str] = []
    for r in runs:
        c = r.get("ciclo", "").strip()
        if c and c not in seen:
            seen.append(c)
    return seen


def metrics(folder: Path, ciclo: str | None = None) -> dict:
    cases, all_runs, bugs = load(folder)
    ids = {norm_id(c["id"]): c for c in cases if norm_id(c.get("id", ""))}
    ciclos = cycles_of(all_runs)
    if ciclo is not None and ciclo not in ciclos:
        raise SystemExit(f"No hay ejecuciones del ciclo {ciclo!r}. Ciclos: {', '.join(ciclos) or 'ninguno'}.")
    runs = [r for r in all_runs if ciclo is None or r.get("ciclo", "").strip() == ciclo]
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
    por_ciclo: dict[str, dict[str, str]] = {sid: {} for sid in ids}
    resumen_ciclos = []
    for c in ciclos:
        rows = [r for r in all_runs if r.get("ciclo", "").strip() == c]
        last_c: dict[str, str] = {}
        for r in rows:
            sid = norm_id(r.get("id", ""))
            res = RESULTS.get(r.get("resultado", "").strip().lower())
            if sid in ids and res:
                last_c[sid] = res
        for sid, res in last_c.items():
            por_ciclo[sid][c] = res
        fechas = sorted(r.get("fecha", "")[:10] for r in rows if r.get("fecha"))
        versiones = sorted({r.get("versión", "").strip() for r in rows} - {"", "-"})
        resumen_ciclos.append({
            "ciclo": c, "casos": len(last_c), "pasa": sum(v == "Pasa" for v in last_c.values()),
            "falla": sum(v == "Falla" for v in last_c.values()), "bloqueado": sum(v == "Bloqueado" for v in last_c.values()),
            "versiones": versiones, "desde": fechas[0] if fechas else "", "hasta": fechas[-1] if fechas else "",
        })
    sesiones = parse_sessions(folder)
    hallazgos = [h for ses in sesiones for h in ses["hallazgos"]]
    exploratoria = {
        "sesiones": len(sesiones),
        "minutos": sum(int(m.group()) for ses in sesiones if (m := re.match(r"\d+", ses["duracion"]))),
        "hallazgos_por_tipo": {t: sum(1 for h in hallazgos if FINDING_TYPES.get(h.get("tipo", "").strip().lower()) == t)
                               for t in ("Bug", "Escenario nuevo", "Pregunta", "Sin acción")},
        "escenarios_propuestos": [h.get("destino", "").split()[0] for h in hallazgos
                                  if FINDING_TYPES.get(h.get("tipo", "").strip().lower()) == "Escenario nuevo" and h.get("destino")],
    }
    return {
        "ciclo": ciclo, "ciclos": resumen_ciclos, "por_ciclo": por_ciclo, "exploratoria": exploratoria,
        "total": total, "por_capa": por_capa, "resultados": count,
        "ejecucion_pct": round(100 * ejecutados / total, 1) if total else 0.0,
        "pasa_pct": round(100 * count["Pasa"] / ejecutados, 1) if ejecutados else 0.0,
        "bugs_total": len(bugs), "bugs_abiertos": len(open_bugs), "bugs_abiertos_por_severidad": sev,
        "alta_sin_pasar": alta_no_ok, "estado_por_caso": estado, "veredicto_sugerido": veredicto,
    }


def metrics_markdown(m: dict) -> str:
    r = m["resultados"]
    s = m["bugs_abiertos_por_severidad"]
    alcance = f"ciclo **{m['ciclo']}**" if m.get("ciclo") else "última ejecución de cada caso"
    lines = [
        f"_Actualizado: {dt.datetime.now().strftime('%Y-%m-%d %H:%M')} por `qa_manual.py report` · {alcance}._",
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
    if m["ciclos"]:
        names = [c["ciclo"] for c in m["ciclos"]]
        lines += ["", "**Ciclos**", "", "| Ciclo | Versión | Fechas | Casos ejecutados | Pasa / Falla / Bloqueado |", "|---|---|---|---|---|"]
        for c in m["ciclos"]:
            fechas = c["desde"] if c["desde"] == c["hasta"] else f"{c['desde']} a {c['hasta']}"
            lines.append(f"| {c['ciclo']} | {', '.join(c['versiones']) or '—'} | {fechas or '—'} | {c['casos']} | {c['pasa']} / {c['falla']} / {c['bloqueado']} |")
        lines += ["", "| ID | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
        for sid, per in m["por_ciclo"].items():
            lines.append(f"| {sid} | " + " | ".join(per.get(n, "—") for n in names) + " |")
    e = m["exploratoria"]
    if e["sesiones"]:
        t = e["hallazgos_por_tipo"]
        lines += ["", "**Prueba exploratoria**", "",
                  f"- {e['sesiones']} {'sesión' if e['sesiones'] == 1 else 'sesiones'}, {e['minutos']} minutos.",
                  f"- Hallazgos: Bug {t['Bug']} · Escenario nuevo {t['Escenario nuevo']} · Pregunta {t['Pregunta']} · Sin acción {t['Sin acción']}."]
        if e["escenarios_propuestos"]:
            lines.append(f"- Escenarios propuestos para sdd: {', '.join(e['escenarios_propuestos'])} (sumarlos a la Test Strategy con `/speckit-qa-impact`).")
    return "\n".join(lines)


def cmd_report(folder: Path, ciclo: str | None = None) -> dict:
    m = metrics(folder, ciclo)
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
    pc.add_argument("--features", type=Path, help="carpeta qa/ de sdd: compara los casos con los .feature")
    pc.add_argument("--json", action="store_true")
    ps = sub.add_parser("sync", help="actualizar 02-casos.md desde los .feature de sdd")
    ps.add_argument("carpeta", type=Path)
    ps.add_argument("--features", type=Path, required=True, help="carpeta qa/ de sdd (o un .feature)")
    ps.add_argument("--pasos", action="store_true", help="pisar también precondiciones, pasos y resultado esperado")
    pr = sub.add_parser("report", help="calcular métricas y actualizar 05-reporte.md")
    pr.add_argument("carpeta", type=Path)
    pr.add_argument("--ciclo", help="calcular solo con las ejecuciones de este ciclo")
    pr.add_argument("--json", action="store_true")
    a = p.parse_args(argv)

    if a.cmd == "new":
        target = cmd_new(a.us, a.titulo, a.root, a.features, a.force)
        print(f"Historia creada en {target}")
        return 0
    if a.cmd == "sync":
        changes = cmd_sync(a.carpeta, a.features, a.pasos)
        print(f"{len(changes)} cambios en {a.carpeta / '02-casos.md'}" if changes else "Sin cambios: los casos ya coinciden con los .feature.")
        for c in changes:
            print(f"  {c}")
        return 0
    if a.cmd == "check":
        issues = cmd_check(a.carpeta)
        if a.features and (a.carpeta / "02-casos.md").exists():
            issues += features_issues(a.carpeta, a.features)
        if a.json:
            print(json.dumps([asdict(i) for i in issues], ensure_ascii=False, indent=2))
        else:
            errors = sum(1 for i in issues if i.level == "error")
            print(f"{'OK' if errors == 0 else 'CON ERRORES'} — {errors} errores, {len(issues) - errors} advertencias.")
            for i in issues:
                print(f"  [{i.level}] {i.code} {i.message} {('(' + i.where + ')') if i.where else ''}")
        return 1 if any(i.level == "error" for i in issues) else 0
    m = cmd_report(a.carpeta, a.ciclo)
    print(json.dumps(m, ensure_ascii=False, indent=2) if a.json else metrics_markdown(m))
    return 0


if __name__ == "__main__":
    sys.exit(main())
