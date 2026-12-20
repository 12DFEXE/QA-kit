#!/usr/bin/env python3
"""qa_onboard — inventario de repositorios para armar el mapa de QA de una empresa nueva.

Sin dependencias (solo biblioteca estándar de Python 3.10+). Usa `git` si está instalado.

Recorre uno o más repos (o carpetas que contienen repos) y detecta:
lenguajes, frameworks de aplicación y de test, cantidad de tests, CI, contenedores,
specs de API, variables de entorno declaradas (solo NOMBRES), archivos con más cambios
recientes (zonas de riesgo) y posibles secretos versionados (sin leerlos).

Nunca lee archivos .env reales, claves ni credenciales: solo informa que existen.

Ejemplos:
  python qa_onboard.py ~/empresa/repos                 # carpeta con varios repos
  python qa_onboard.py ../api ../web --out qa-map      # repos sueltos
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

SKIP_DIRS = {
    ".git", "node_modules", "bin", "obj", "target", "build", "dist", "out", ".venv", "venv", "env",
    "__pycache__", ".gradle", ".idea", ".vs", ".vscode", "coverage", "reports", "test-results",
    "playwright-report", "TestResults", ".next", ".nuxt", "vendor", ".terraform", ".pytest_cache",
}
MAX_FILES = 60_000

LANG_EXT = {
    ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript",
    ".cs": "C#", ".java": "Java", ".kt": "Kotlin", ".py": "Python", ".go": "Go", ".rb": "Ruby", ".php": "PHP",
    ".rs": "Rust", ".swift": "Swift", ".scala": "Scala", ".vb": "VB.NET", ".fs": "F#", ".sql": "SQL",
    ".vue": "Vue", ".svelte": "Svelte", ".dart": "Dart", ".asp": "ASP clásico", ".cshtml": "Razor",
}

# nombre detectado → (categoría, nombre para mostrar)
KNOWN = {
    # aplicación
    "react": ("app", "React"), "next": ("app", "Next.js"), "vue": ("app", "Vue"), "nuxt": ("app", "Nuxt"),
    "@angular/core": ("app", "Angular"), "svelte": ("app", "Svelte"), "express": ("app", "Express"),
    "@nestjs/core": ("app", "NestJS"), "fastify": ("app", "Fastify"), "koa": ("app", "Koa"),
    "Microsoft.AspNetCore": ("app", "ASP.NET Core"), "Microsoft.NET.Sdk.Web": ("app", "ASP.NET Core"),
    "Microsoft.EntityFrameworkCore": ("app", "Entity Framework Core"), "MassTransit": ("app", "MassTransit"),
    "spring-boot": ("app", "Spring Boot"), "quarkus": ("app", "Quarkus"), "micronaut": ("app", "Micronaut"),
    "django": ("app", "Django"), "flask": ("app", "Flask"), "fastapi": ("app", "FastAPI"),
    "graphql": ("app", "GraphQL"), "kafka": ("app", "Kafka"), "rabbitmq": ("app", "RabbitMQ"), "amqplib": ("app", "RabbitMQ"),
    # test
    "jest": ("test", "Jest"), "vitest": ("test", "Vitest"), "mocha": ("test", "Mocha"), "jasmine": ("test", "Jasmine"),
    "chai": ("test", "Chai"), "cypress": ("test", "Cypress"), "@playwright/test": ("test", "Playwright"),
    "playwright": ("test", "Playwright"), "Microsoft.Playwright": ("test", "Playwright"), "puppeteer": ("test", "Puppeteer"),
    "webdriverio": ("test", "WebdriverIO"), "@wdio/cli": ("test", "WebdriverIO"), "selenium": ("test", "Selenium"),
    "selenium-webdriver": ("test", "Selenium"), "selenium-java": ("test", "Selenium"), "Selenium.WebDriver": ("test", "Selenium"),
    "supertest": ("test", "Supertest"), "@cucumber/cucumber": ("test", "Cucumber"), "playwright-bdd": ("test", "playwright-bdd"),
    "cucumber-java": ("test", "Cucumber"), "SpecFlow": ("test", "SpecFlow"), "Reqnroll": ("test", "Reqnroll"),
    "xunit": ("test", "xUnit"), "xunit.v3": ("test", "xUnit"), "NUnit": ("test", "NUnit"), "MSTest.TestFramework": ("test", "MSTest"),
    "Moq": ("test", "Moq"), "NSubstitute": ("test", "NSubstitute"), "FluentAssertions": ("test", "FluentAssertions"),
    "junit-jupiter": ("test", "JUnit 5"), "junit": ("test", "JUnit"), "testng": ("test", "TestNG"),
    "rest-assured": ("test", "REST Assured"), "mockito": ("test", "Mockito"), "karate": ("test", "Karate"),
    "pytest": ("test", "pytest"), "behave": ("test", "behave"), "robotframework": ("test", "Robot Framework"),
    "locust": ("test", "Locust"), "k6": ("test", "k6"), "pact": ("test", "Pact"), "@pact-foundation/pact": ("test", "Pact"),
    "testcontainers": ("test", "Testcontainers"), "wiremock": ("test", "WireMock"), "allure": ("test", "Allure"),
}

TEST_FILE = re.compile(
    r"(\.(spec|test|e2e|cy)\.[cm]?[jt]sx?$)|(Tests?\.(cs|java|kt)$)|(^test_.*\.py$)|(_test\.(py|go)$)|(\.feature$)|(\.robot$)"
)
CI_FILES = {
    ".gitlab-ci.yml": "GitLab CI", "azure-pipelines.yml": "Azure Pipelines", "Jenkinsfile": "Jenkins",
    "bitbucket-pipelines.yml": "Bitbucket Pipelines", ".travis.yml": "Travis CI",
}
API_SPEC = re.compile(r"(openapi|swagger).*\.(json|ya?ml)$|\.proto$|\.graphqls?$|\.postman_collection\.json$|asyncapi.*\.(json|ya?ml)$", re.I)
ENV_TEMPLATE = re.compile(r"^\.env\.(example|sample|template|dist)$|^example\.env$", re.I)
SECRET_RISK = re.compile(
    r"^\.env(\.(local|dev|development|prod|production|staging|qa|test))?$|\.(pem|key|pfx|p12|jks|keystore)$|^id_(rsa|ed25519)$|^credentials.*\.json$|^secrets?\.(json|ya?ml)$",
    re.I,
)
ID_IN_TEXT = re.compile(r"(?<![A-Za-z0-9])US(\d+)[-_]S(\d{2,})(?![0-9])")


# --------------------------------------------------------------------------- utilidades

def walk(root: Path):
    count = 0
    stack = [root]
    while stack:
        d = stack.pop()
        try:
            entries = list(d.iterdir())
        except OSError:
            continue
        for e in entries:
            if e.is_symlink():
                continue
            if e.is_dir():
                if e.name not in SKIP_DIRS:
                    stack.append(e)
            else:
                count += 1
                if count > MAX_FILES:
                    return
                yield e


def read(path: Path, limit: int = 400_000) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")[:limit]
    except OSError:
        return ""


def git(repo: Path, *args: str) -> str:
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=30, encoding="utf-8", errors="ignore")
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def sanitize_remote(url: str) -> str:
    """Quita usuario/token de URLs como https://user:token@host/repo.git."""
    return re.sub(r"(https?://)[^/@\s]+@", r"\1", url)


def is_repo(path: Path) -> bool:
    markers = (".git", "package.json", "pom.xml", "build.gradle", "build.gradle.kts", "pyproject.toml",
               "requirements.txt", "go.mod", "composer.json", "Gemfile")
    if any((path / m).exists() for m in markers):
        return True
    # .NET suele tener la solución o los proyectos un nivel abajo
    return any(path.glob("*.sln")) or any(path.glob("*.csproj")) or any(path.glob("*/*.csproj"))


def find_repos(paths: list[Path]) -> list[Path]:
    repos: list[Path] = []
    for p in paths:
        p = p.resolve()
        if is_repo(p):
            repos.append(p)
        else:
            repos.extend(sorted(c for c in p.iterdir() if c.is_dir() and c.name not in SKIP_DIRS and is_repo(c)))
    return repos


# --------------------------------------------------------------------------- detección

def deps_from_manifest(f: Path) -> set[str]:
    name, text = f.name, None
    found: set[str] = set()
    if name == "package.json":
        try:
            data = json.loads(read(f))
        except json.JSONDecodeError:
            return found
        for key in ("dependencies", "devDependencies", "peerDependencies"):
            found.update((data.get(key) or {}).keys())
        return found
    text = read(f)
    if name.endswith((".csproj", ".fsproj", ".vbproj")):
        found.update(re.findall(r'<PackageReference\s+Include="([^"]+)"', text))
        sdk = re.search(r'<Project\s+Sdk="([^"]+)"', text)
        if sdk:
            found.add(sdk.group(1))
    elif name == "pom.xml":
        found.update(re.findall(r"<artifactId>([^<]+)</artifactId>", text))
    elif name.startswith("build.gradle"):
        found.update(re.findall(r"['\"][\w.\-]+:([\w.\-]+)(?::[^'\"]*)?['\"]", text))
    elif name in ("pyproject.toml", "setup.cfg", "Pipfile") or name.startswith("requirements"):
        found.update(m.lower() for m in re.findall(r"(?m)^[\s\"']*([A-Za-z][\w.\-]*)\s*(?:[=<>~!\[;\"']|$)", text))
    elif name == "go.mod":
        found.update(m.split("/")[-1] for m in re.findall(r"(?m)^\s*([\w.\-/]+)\s+v\d", text))
    return found


def classify(deps: set[str]) -> tuple[list[str], list[str]]:
    app, test = set(), set()
    for d in deps:
        for key, (cat, label) in KNOWN.items():
            if d == key or d.startswith(key + ".") or (key in ("spring-boot", "selenium", "allure", "testcontainers", "wiremock", "karate", "pact") and key in d.lower()):
                (app if cat == "app" else test).add(label)
    return sorted(app), sorted(test)


def scan_repo(repo: Path, churn_days: int) -> dict:
    langs: Counter = Counter()
    deps: set[str] = set()
    manifests, ci, containers, api_specs, env_vars, secret_risk, test_dirs = [], [], [], [], {}, [], Counter()
    test_files = 0
    feature_files = 0
    kit_ids: set[str] = set()

    for f in walk(repo):
        rel = f.relative_to(repo).as_posix()
        name = f.name
        if f.suffix in LANG_EXT:
            langs[LANG_EXT[f.suffix]] += 1
        if name in ("package.json", "pom.xml", "build.gradle", "build.gradle.kts", "pyproject.toml", "go.mod",
                    "Pipfile", "setup.cfg") or name.startswith("requirements") and name.endswith(".txt") \
                or f.suffix in (".csproj", ".fsproj", ".vbproj"):
            manifests.append(rel)
            deps |= deps_from_manifest(f)
        if TEST_FILE.search(name):
            test_files += 1
            top = rel.split("/")[0] if "/" in rel else "."
            test_dirs[top] += 1
            if name.endswith(".feature"):
                feature_files += 1
            kit_ids.update(f"US{int(a)}-S{b}" for a, b in ID_IN_TEXT.findall(read(f)))
        if name in CI_FILES:
            ci.append(f"{CI_FILES[name]} ({rel})")
        elif rel.startswith(".github/workflows/") and f.suffix in (".yml", ".yaml"):
            ci.append(f"GitHub Actions ({rel})")
        elif rel.startswith(".circleci/"):
            ci.append(f"CircleCI ({rel})")
        if name.startswith("Dockerfile") or re.match(r"^(docker-)?compose.*\.ya?ml$", name) or name == "Chart.yaml":
            containers.append(rel)
        elif f.suffix == ".tf":
            containers.append(rel)
        if API_SPEC.search(name):
            api_specs.append(rel)
        if ENV_TEMPLATE.match(name):
            env_vars[rel] = sorted(set(re.findall(r"(?m)^\s*(?:export\s+)?([A-Z][A-Z0-9_]*)\s*=", read(f))))
        if SECRET_RISK.search(name) and not ENV_TEMPLATE.match(name):
            secret_risk.append(rel)

    app, test = classify(deps)
    info = {
        "nombre": repo.name,
        "ruta": str(repo),
        "lenguajes": dict(langs.most_common(6)),
        "manifiestos": sorted(manifests)[:30],
        "frameworks_app": app,
        "frameworks_test": test,
        "archivos_de_test": test_files,
        "carpetas_con_tests": dict(test_dirs.most_common(8)),
        "features_gherkin": feature_files,
        "ids_del_kit": len(kit_ids),
        "ci": sorted(set(ci)),
        "contenedores_infra": sorted(containers)[:20],
        "specs_api": sorted(api_specs)[:20],
        "variables_de_entorno": env_vars,
        "posibles_secretos_versionados": sorted(secret_risk),
        "readme": any((repo / n).exists() for n in ("README.md", "readme.md", "README", "README.rst")),
        "git": {},
    }
    if (repo / ".git").exists():
        since = (dt.date.today() - dt.timedelta(days=churn_days)).isoformat()
        log = git(repo, "log", f"--since={since}", "--name-only", "--format=")
        churn = Counter(l for l in log.splitlines() if l.strip() and not any(s in l.split("/") for s in SKIP_DIRS))
        tracked_secrets = []
        if secret_risk:
            tracked = set(git(repo, "ls-files", "--", *secret_risk).splitlines())
            tracked_secrets = sorted(tracked)
        info["git"] = {
            "rama": git(repo, "rev-parse", "--abbrev-ref", "HEAD"),
            "remoto": sanitize_remote(git(repo, "remote", "get-url", "origin")),
            "ultimo_commit": git(repo, "log", "-1", "--format=%cs"),
            "commits_periodo": len(git(repo, "log", f"--since={since}", "--format=%h").splitlines()),
            "autores_periodo": len(set(git(repo, "log", f"--since={since}", "--format=%ae").splitlines())),
            "archivos_mas_cambiados": churn.most_common(10),
            "secretos_en_git": tracked_secrets,
        }
    return info


# --------------------------------------------------------------------------- salida

def suggest_stack(r: dict) -> str:
    langs = set(r["lenguajes"])
    test = set(r["frameworks_test"])
    if "Playwright" in test and langs & {"TypeScript", "JavaScript"}:
        return "typescript-playwright"
    if "C#" in langs:
        return "csharp-xunit-playwright"
    if langs & {"Java", "Kotlin"}:
        return "java-restassured-selenium"
    if "Python" in langs:
        return "python-pytest"
    if langs & {"TypeScript", "JavaScript"}:
        return "typescript-playwright"
    return "a definir"


def to_markdown(repos: list[dict], churn_days: int) -> str:
    today = dt.date.today().isoformat()
    lines = [
        "# Mapa de QA",
        "",
        f"_Inventario generado el {today} por `qa_onboard.py`. Las secciones marcadas **(IA)** las completa el comando `/qa-onboard`._",
        "",
        "## 1. Repositorios",
        "",
        "| Repo | Lenguajes | App | Tests (frameworks) | Archivos de test | CI | Specs API | Contenedores | Stack sugerido del kit |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in repos:
        langs = ", ".join(list(r["lenguajes"])[:3]) or "—"
        lines.append(
            f"| {r['nombre']} | {langs} | {', '.join(r['frameworks_app']) or '—'} | {', '.join(r['frameworks_test']) or '—'} | "
            f"{r['archivos_de_test']} | {'sí' if r['ci'] else '**no**'} | {len(r['specs_api']) or '—'} | "
            f"{'sí' if r['contenedores_infra'] else '—'} | `{suggest_stack(r)}` |"
        )

    alerts = []
    for r in repos:
        if r["archivos_de_test"] == 0:
            alerts.append(f"- **{r['nombre']}**: sin archivos de test detectados.")
        if not r["ci"]:
            alerts.append(f"- **{r['nombre']}**: sin pipeline de CI detectado.")
        if not r["readme"]:
            alerts.append(f"- **{r['nombre']}**: sin README.")
        secrets = r["git"].get("secretos_en_git") if r["git"] else r["posibles_secretos_versionados"]
        if secrets:
            alerts.append(f"- **{r['nombre']}**: posibles secretos versionados (no se leyeron): {', '.join(secrets)}. Avisar al equipo.")
    lines += ["", "## 2. Alertas", "", *(alerts or ["Sin alertas."])]

    lines += ["", "## 3. Detalle por repositorio"]
    for r in repos:
        g = r["git"]
        lines += ["", f"### {r['nombre']}", ""]
        if g:
            lines.append(f"- **Git:** rama `{g['rama']}`, último commit {g['ultimo_commit'] or '—'}, "
                         f"{g['commits_periodo']} commits y {g['autores_periodo']} autores en {churn_days} días. Remoto: {g['remoto'] or '—'}")
        lines.append(f"- **Lenguajes (archivos):** {', '.join(f'{k} {v}' for k, v in r['lenguajes'].items()) or '—'}")
        lines.append(f"- **Manifiestos:** {', '.join(r['manifiestos'][:10]) or '—'}")
        lines.append(f"- **Tests:** {r['archivos_de_test']} archivos en {', '.join(f'{k} ({v})' for k, v in r['carpetas_con_tests'].items()) or '—'}; "
                     f"{r['features_gherkin']} .feature; {r['ids_del_kit']} escenarios con ID del kit.")
        lines.append(f"- **CI:** {', '.join(r['ci']) or '—'}")
        lines.append(f"- **Contenedores / infra:** {', '.join(r['contenedores_infra'][:8]) or '—'}")
        lines.append(f"- **Specs de API:** {', '.join(r['specs_api'][:8]) or '—'}")
        for path, names in r["variables_de_entorno"].items():
            lines.append(f"- **Variables de entorno** ({path}): {', '.join(names) or '—'}")
        if g and g["archivos_mas_cambiados"]:
            top = ", ".join(f"`{p}` ({n})" for p, n in g["archivos_mas_cambiados"][:5])
            lines.append(f"- **Más cambiados en {churn_days} días:** {top}")

    lines += [
        "",
        "## 4. Arquitectura e integraciones (IA)",
        "",
        "<Qué servicio llama a cuál, bases de datos, colas, terceros. Fuente: compose, variables *_URL, clientes HTTP.>",
        "",
        "## 5. Entornos y cómo correr los tests (IA)",
        "",
        "<Entornos detectados en CI y cómo se ejecuta cada suite localmente.>",
        "",
        "## 6. Zonas de riesgo (IA)",
        "",
        "<Dinero, autenticación, datos personales, integraciones y archivos con más cambios, con su motivo.>",
        "",
        "## 7. Plan inicial de QA (IA)",
        "",
        "<Por repo: capa que falta, stack del kit a usar, primeras historias a cubrir con sdd/ y manual/.>",
        "",
        "## 8. Preguntas para el equipo (IA)",
        "",
        "- <pregunta>",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="qa_onboard", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("rutas", nargs="+", type=Path, help="repos, o carpetas que contienen repos")
    p.add_argument("--out", type=Path, default=Path("qa-map"), help="carpeta de salida (default: ./qa-map)")
    p.add_argument("--dias", type=int, default=90, help="ventana para commits y archivos más cambiados (default: 90)")
    a = p.parse_args(argv)

    missing = [str(r) for r in a.rutas if not r.is_dir()]
    if missing:
        sys.stderr.write(f"No existe o no es carpeta: {', '.join(missing)}\n")
        return 2
    repos = find_repos(a.rutas)
    if not repos:
        sys.stderr.write("No se encontraron repositorios en las rutas indicadas.\n")
        return 1
    data = [scan_repo(r, a.dias) for r in repos]
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "inventory.json").write_text(json.dumps(
        {"generado": dt.datetime.now().isoformat(timespec="seconds"), "dias": a.dias, "repos": data},
        ensure_ascii=False, indent=2), encoding="utf-8")
    (a.out / "mapa-qa.md").write_text(to_markdown(data, a.dias), encoding="utf-8")
    print(f"{len(data)} repos analizados → {a.out / 'mapa-qa.md'} y {a.out / 'inventory.json'}")
    for r in data:
        print(f"  - {r['nombre']}: {', '.join(list(r['lenguajes'])[:2]) or '—'} · tests {r['archivos_de_test']} · "
              f"{', '.join(r['frameworks_test']) or 'sin framework de test'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
