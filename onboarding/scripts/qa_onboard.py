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
    "react-native": ("app", "React Native"), "expo": ("app", "Expo"), "@ionic/core": ("app", "Ionic"),
    "@capacitor/core": ("app", "Capacitor"),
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
    "newman": ("test", "Postman/Newman"), "jmeter-maven-plugin": ("test", "JMeter"), "ApacheJMeter_core": ("test", "JMeter"),
    "ApacheJMeter_http": ("test", "JMeter"), "gatling-charts-highcharts": ("test", "Gatling"), "gatling-maven-plugin": ("test", "Gatling"),
    "io.gatling": ("test", "Gatling"), "@gatling.io/core": ("test", "Gatling"), "@gatling.io/http": ("test", "Gatling"),
    "appium": ("test", "Appium"), "io.appium": ("test", "Appium"), "@wdio/appium-service": ("test", "Appium"),
    "Appium.WebDriver": ("test", "Appium"), "appium-python-client": ("test", "Appium"),
}

TEST_FILE = re.compile(
    r"(\.(spec|test|e2e|cy)\.[cm]?[jt]sx?$)|((Tests?|Specs?|IT)\.(cs|java|kt|groovy|scala)$)|(^test_.*\.py$)|(_test\.(py|go)$)"
    r"|(_spec\.rb$)|(\.feature$)|(\.robot$)"
    r"|(\.postman_collection\.json$)|(\.jmx$)|(Simulation\.(scala|java|kt)$)"
)
# herramientas que se reconocen por sus archivos, no por una dependencia
FILE_TOOLS = (
    (re.compile(r"\.postman_collection\.json$"), "Postman"),
    (re.compile(r"\.jmx$"), "JMeter"),
    (re.compile(r"Simulation\.(scala|java|kt)$"), "Gatling"),
)
K6_IMPORT = re.compile(r"""from\s+['"]k6(/[\w-]+)?['"]""")  # script de k6: un .js común que importa k6
K6_ENTRY = re.compile(r"export\s+(default\s+function|const\s+options)")  # el script que se corre, no una librería
KATALON_CASE = re.compile(r"(^|/)Test Cases/.+\.tc$")  # casos de un proyecto Katalon Studio
TEST_DIR_FILE = re.compile(r"\.[cm]?[jt]sx?$")  # cualquier .js/.ts dentro de __tests__/ (convención de Jest)
LAYERS = ("unit", "component", "api", "e2e", "perf")
# capa por la ruta: carpetas o nombres que la dicen
LAYER_PATH = (
    ("perf", re.compile(r"(^|[_.-])(perf|performance|load|loadtest|load-tests?|stress|soak|k6|jmeter|gatling|locust)([_.-]|$)", re.I)),
    ("e2e", re.compile(r"(^|[_.-])(e2e|end-to-end|ui|cypress|selenium|acceptance|browser)([_.-]|$)", re.I)),
    ("component", re.compile(r"(^|[_.-])(component|components|componente|componentes)([_.-]|$)", re.I)),
    ("api", re.compile(r"(^|[_.-])(api|apis|integration|integrations|integracion|integraciones|contract|contracts|it)([_.-]|$)", re.I)),
    ("unit", re.compile(r"(^|[_.-])(unit|units)([_.-]|$)", re.I)),
)
TEST_PATH = re.compile(r"(^|/)(tests?|specs?|__tests__|e2e|testing)(/|$)", re.I)
# capa por lo que usa el test, si la ruta no la dice
LAYER_CONTENT = (
    ("perf", re.compile(r"from\s+['\"]k6|k6/http|HttpUser|from\s+locust|io\.gatling|jmeterTestPlan", re.I)),
    ("e2e", re.compile(r"appium|AppiumBy|AppiumDriver|XCUITest|UiAutomator|cypress|selenium|webdriver|puppeteer|page\.goto|\.goto\(|IWebDriver|ChromeDriver|browser\.new_page|\bpage\.(click|locator|fill)", re.I)),
    # componente: el servicio o el componente de UI levantado dentro del test, con sus dependencias simuladas
    ("component", re.compile(r"WebApplicationFactory|MockMvc|@WebMvcTest|@SpringBootTest|TestRestTemplate|WebTestClient|supertest"
                             r"|net/http/httptest|TestClient\(app\)|@testing-library/(react|vue|angular|svelte)|\bmount\(|experimental-ct", re.I)),
    ("api", re.compile(r"rest-?assured|RestAssured|httpx|\brequests\.(get|post|put|delete)|axios|HttpClient"
                       r"|APIRequestContext|request\.(get|post|put|delete)\(|\bfetch\(", re.I)),
)
CI_FILES = {
    ".gitlab-ci.yml": "GitLab CI", "azure-pipelines.yml": "Azure Pipelines", "Jenkinsfile": "Jenkins",
    "bitbucket-pipelines.yml": "Bitbucket Pipelines", ".travis.yml": "Travis CI",
}
API_SPEC = re.compile(r"(openapi|swagger).*\.(json|ya?ml)$|\.proto$|\.graphqls?$|\.postman_collection\.json$|asyncapi.*\.(json|ya?ml)$", re.I)
ENV_TEMPLATE = re.compile(r"^\.env\.(example|sample|template|dist)$|^example\.env$", re.I)
SECRET_RISK = re.compile(
    r"^\.env(\..+)?$|\.(pem|key|pfx|p12|jks|keystore)$|^id_(rsa|ed25519|ecdsa|dsa)$|^credentials.*\.json$|^secrets?\.(json|ya?ml)$",
    re.I,
)
# secretos escritos en el contenido: se informa archivo, línea y tipo, NUNCA el valor
SECRET_KEYS = r"(?:clave|contraseña|contrasena|password|passwd|pwd|secret|secreto|token|api[_-]?key|access[_-]?key|client[_-]?secret|private[_-]?key)"
NOT_A_VALUE = r"(?!<|\*{3}|\$|%|\{\{|#\{)"
SECRET_CONTENT = (
    ("contraseña en una connection string", "any", re.compile(
        r"(?i)^(?=.*\b(?:server|data source|host|user id|uid|initial catalog|database)\s*=)"
        r".*?\b(?:password|pwd)\s*=\s*(?!\$|\{|%|<)([^;\"'\s]{4,})")),
    # en código, solo literales entre comillas (password = os.environ[...] no es un secreto)
    ("clave o token en el código", "code", re.compile(rf"(?i)\b{SECRET_KEYS}\b[\"']?\s*[:=]\s*[\"']{NOT_A_VALUE}([^\"'\s]{{6,}})[\"']")),
    # en configuración, también sin comillas
    ("clave o token en configuración", "config", re.compile(rf"(?i)\b{SECRET_KEYS}\b[\"']?\s*[:=]\s*[\"']?{NOT_A_VALUE}([^\s\"'|<>,;]{{6,}})")),
    ("encabezado Bearer", "any", re.compile(r"\bBearer\s+([A-Za-z0-9._~+/=-]{20,})")),
    ("clave privada", "any", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----()")),
    ("JWT", "any", re.compile(r"\b(eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{5,})")),
    ("token de GitHub", "any", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})")),
    ("clave de AWS", "any", re.compile(r"\b(AKIA[0-9A-Z]{16})\b")),
    ("token de Slack", "any", re.compile(r"\b(xox[baprs]-[A-Za-z0-9-]{10,})")),
    ("clave de Stripe", "any", re.compile(r"\b([sr]k_live_[A-Za-z0-9]{16,})")),
    ("clave de Google", "any", re.compile(r"\b(AIza[0-9A-Za-z_-]{35})")),
)
PLACEHOLDER = re.compile(r"^(changeme|change_me|password|secret|example|sample|dummy|placeholder|your[_-]?.*|x{3,}.*|\*+|none|null|true|false|undefined)$", re.I)
ENV_REF = re.compile(r"^[A-Z][A-Z0-9_]{2,}$")  # QA_PASSWORD: nombre de variable, no un valor
CODE_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".cs", ".java", ".kt", ".py", ".go", ".rb", ".php", ".rs", ".swift",
            ".scala", ".groovy", ".vb", ".fs", ".dart", ".vue", ".svelte", ".sh", ".ps1", ".bat", ".cmd", ".asp", ".cshtml", ".sql"}
CONFIG_EXT = {".json", ".yml", ".yaml", ".xml", ".config", ".properties", ".ini", ".toml", ".conf", ".cfg", ".tf", ".tfvars",
              ".env", ".txt", ".md", ".http", ".rest"}
SKIP_SECRET_FILES = re.compile(r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|composer\.lock|Gemfile\.lock|poetry\.lock|uv\.lock|go\.sum)$|\.min\.(js|css)$", re.I)
# comandos que corren tests en un pipeline
CI_TEST_CMD = re.compile(
    r"\b(npm\s+(?:run\s+)?test[\w:-]*|yarn\s+(?:run\s+)?test[\w:-]*|pnpm\s+(?:run\s+)?test[\w:-]*|(?:npx\s+|bunx\s+)?playwright\s+test"
    r"|(?:npx\s+)?(?:jest|vitest|cypress\s+run|mocha)\b|dotnet\s+test|mvnw?\s+[^\n]*?\b(?:test|verify|integration-test)\b"
    r"|(?:\./)?gradlew?\s+[^\n]*?\b(?:test|check|integrationTest)\b|(?:uv\s+run\s+|poetry\s+run\s+|python3?\s+-m\s+)?pytest|python3?\s+-m\s+unittest"
    r"|tox\b|nox\b|go\s+test|rspec|phpunit|newman\s+run|k6\s+run|robot\s)", re.I)
# análisis de seguridad en un pipeline: (herramienta, patrón)
CI_SECURITY = [
    ("npm/yarn/pnpm audit", r"\b(?:npm|yarn|pnpm)\s+audit\b"),
    ("pip-audit", r"\bpip-audit\b"),
    ("Safety", r"\bsafety\s+(?:check|scan)\b"),
    ("dotnet list package --vulnerable", r"\bdotnet\s+list\b[^\n]*--vulnerable"),
    ("OWASP Dependency-Check", r"\bdependency-check\b"),
    ("Snyk", r"\bsnyk\b"),
    ("Trivy", r"\btrivy\b"),
    ("Grype", r"\bgrype\b"),
    ("Semgrep", r"\bsemgrep\b"),
    ("CodeQL", r"\bcodeql-action\b|\bcodeql\s+database\b"),
    ("ZAP", r"\bzaproxy\b|\bzap-(?:baseline|full-scan|api-scan)(?:\.py)?\b|\bzap\.sh\b"),
    ("Bandit", r"\bbandit\b"),
    ("gosec", r"\bgosec\b"),
    ("Gitleaks", r"\bgitleaks\b"),
    ("TruffleHog", r"\btrufflehog\b"),
    ("OSV-Scanner", r"\bosv-scanner\b"),
    ("Checkov", r"\bcheckov\b"),
    ("tfsec", r"\btfsec\b"),
]
CI_SECURITY_RE = [(name, re.compile(rx, re.I)) for name, rx in CI_SECURITY]
BACKEND_APPS = {"Express", "NestJS", "Fastify", "Koa", "ASP.NET Core", "Spring Boot", "Quarkus", "Micronaut", "Django", "Flask", "FastAPI", "GraphQL"}
FRONTEND_APPS = {"React", "Next.js", "Vue", "Nuxt", "Angular", "Svelte"}
# app mobile: por framework (npm) o por lenguaje nativo (Swift: iOS; Dart: Flutter)
MOBILE_APPS = {"React Native", "Expo", "Ionic", "Capacitor"}
MOBILE_LANGS = {"Swift", "Dart"}
MANIFEST_NAMES = ("package.json", "pom.xml", "build.gradle", "build.gradle.kts", "pyproject.toml", "go.mod", "Pipfile", "setup.cfg", "Cargo.toml")
MAX_PROJECTS = 30
ID_IN_TEXT = re.compile(r"(?<![A-Za-z0-9])US(\d+)[-_]S(\d{2,})(?![0-9])")


# --------------------------------------------------------------------------- utilidades

def walk(root: Path, state: dict | None = None):
    """Archivos del repo, sin las carpetas de SKIP_DIRS. Si pasa de MAX_FILES corta y lo marca en state['recortado']."""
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
                    if state is not None:
                        state["recortado"] = True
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


REPO_MARKERS = (".git", "package.json", "pom.xml", "build.gradle", "build.gradle.kts", "pyproject.toml",
                "requirements.txt", "go.mod", "composer.json", "Gemfile", "Cargo.toml")


def is_repo_root(path: Path) -> bool:
    """Marcadores en la raíz misma: .git, un manifiesto o una solución/proyecto .NET."""
    return any((path / m).exists() for m in REPO_MARKERS) or any(path.glob("*.sln")) or any(path.glob("*.slnx")) \
        or any(path.glob("*.csproj"))


def is_repo(path: Path) -> bool:
    # .NET suele tener los proyectos un nivel abajo, sin nada en la raíz
    return is_repo_root(path) or any(path.glob("*/*.csproj")) or any(path.glob("*/*/*.csproj"))


def find_repos(paths: list[Path], warnings: list[str] | None = None) -> list[Path]:
    """Repos de cada ruta. Una carpeta que contiene repos no se toma como un repo más grande."""
    repos: list[Path] = []
    for p in paths:
        p = p.resolve()
        if is_repo_root(p):
            repos.append(p)
            continue
        children = sorted(c for c in p.iterdir() if c.is_dir() and c.name not in SKIP_DIRS and is_repo(c))
        if any(is_repo_root(c) for c in children):
            repos.extend(children)
        elif is_repo(p):
            repos.append(p)
        elif children:
            repos.extend(children)
        elif warnings is not None:
            warnings.append(f"{p}: no se encontró ningún repo (ni .git ni manifiestos); no se analizó.")
    return list(dict.fromkeys(repos))


# --------------------------------------------------------------------------- detección

GROUP_IDS = ("io.appium", "io.gatling")  # su artifactId (java-client, ...) es demasiado genérico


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
        found.update(g for g in GROUP_IDS if f"<groupId>{g}" in text)
    elif name.startswith("build.gradle"):
        found.update(re.findall(r"['\"][\w.\-]+:([\w.\-]+)(?::[^'\"]*)?['\"]", text))
        found.update(g for g in GROUP_IDS if g in text)
    elif name in ("pyproject.toml", "setup.cfg", "Pipfile") or name.startswith("requirements"):
        found.update(m.lower() for m in re.findall(r"(?m)^[\s\"']*([A-Za-z][\w.\-]*)\s*(?:[=<>~!\[;\"']|$)", text))
        if name in ("pyproject.toml", "Pipfile"):  # listas en una línea: dependencies = ["fastapi>=0.1", "uvicorn[standard]"]
            found.update(m.lower() for m in re.findall(r"[\"']([A-Za-z][\w.\-]*)(?:\[[^\]]*\])?\s*(?:[<>=~!;][^\"']*)?[\"']", text))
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


def test_layer(rel: str, text: str) -> str:
    """unit, component, api, e2e o perf: primero por la ruta (tests/api/...), después por lo que usa el test. Sin señales, unit."""
    parts = rel.split("/")
    if re.search(r"IT\.(java|kt)$", parts[-1]):
        return "api"
    if re.search(r"(\.jmx|Simulation\.(scala|java|kt))$", parts[-1]):
        return "perf"
    if parts[-1].endswith(".postman_collection.json"):
        return "api"
    if parts[-1].endswith(".tc"):  # caso de Katalon Studio: recorre la UI (web o mobile)
        return "e2e"
    parts[-1] = re.sub(r"\.[^.]+$", "", parts[-1])
    for part in reversed(parts):  # la carpeta más cercana al archivo es la que manda
        for layer, rx in LAYER_PATH:
            if rx.search(part):
                return layer
    for layer, rx in LAYER_CONTENT:
        if rx.search(text):
            return layer
    return "unit"


def secret_hits(rel: str, text: str) -> list[str]:
    """'archivo:línea (tipo)' por cada posible secreto. El valor nunca sale de esta función."""
    if SKIP_SECRET_FILES.search(rel):
        return []
    suffix = Path(rel).suffix.lower()
    name = Path(rel).name.lower()
    kind_of_file = "code" if suffix in CODE_EXT else "config" if (suffix in CONFIG_EXT or name.startswith(".env")) else None
    if kind_of_file is None:
        return []
    hits = []
    for n, line in enumerate(text.splitlines(), start=1):
        if len(line) > 2000:  # líneas minificadas o datos embebidos
            continue
        for label, scope, rx in SECRET_CONTENT:
            if scope not in ("any", kind_of_file):
                continue
            m = rx.search(line)
            if not m:
                continue
            value = m.group(1) if m.groups() else ""
            if value and (ENV_REF.match(value) or PLACEHOLDER.match(value)):
                continue
            is_test = bool(TEST_FILE.search(Path(rel).name) or TEST_PATH.search(rel))
            hits.append(f"{rel}:{n} ({label}{', en un test' if is_test else ''})")
            break
    return hits


def projects(manifest_deps: dict[str, set[str]], files: list[tuple[str, str | None, str | None]]) -> list[dict]:
    """Proyectos de un monorepo: una carpeta con manifiesto. Cada archivo cuenta para el proyecto más profundo que lo contiene.
    Vacío si hay un solo proyecto (el repo entero)."""
    dirs = sorted(manifest_deps, key=lambda d: (d != ".", -d.count("/"), d))
    if len([d for d in dirs if d != "."]) < 2:
        return []
    data = {d: {"langs": Counter(), "layers": Counter(), "tests": 0} for d in dirs}
    ordered = sorted(dirs, key=lambda d: -len(d))
    for rel, lang, layer in files:
        owner = next((d for d in ordered if d != "." and (rel == d or rel.startswith(d + "/"))), "." if "." in data else None)
        if owner is None:
            continue
        if lang:
            data[owner]["langs"][lang] += 1
        if layer:
            data[owner]["layers"][layer] += 1
    out = []
    for d in sorted(dirs):
        app, test = classify(manifest_deps[d])
        langs = dict(data[d]["langs"].most_common(4))
        if not langs and not app and not test:
            continue  # manifiesto sin código propio (por ejemplo, el package.json de la raíz con herramientas)
        item = {"carpeta": d, "lenguajes": langs, "frameworks_app": app, "frameworks_test": test,
                "tests_por_capa": {l: data[d]["layers"][l] for l in LAYERS}}
        item["stack_sugerido"] = suggest_stack(item)
        out.append(item)
    return out[:MAX_PROJECTS]


def layer_gaps(r: dict) -> list[str]:
    """Capas que faltan según lo que hay: backend o specs de API sin tests de API, frontend sin E2E, código sin unit."""
    c = r["tests_por_capa"]
    if sum(c.values()) == 0:
        return []  # "sin archivos de test" ya lo dice
    gaps = []
    app = set(r["frameworks_app"])
    if (app & BACKEND_APPS or r.get("specs_api")) and c["api"] == 0:
        why = ", ".join(sorted(app & BACKEND_APPS)) or "specs de API"
        gaps.append(f"tiene backend ({why}) y ningún test de API")
    if app & FRONTEND_APPS and c["e2e"] == 0:
        gaps.append(f"tiene frontend ({', '.join(sorted(app & FRONTEND_APPS))}) y ningún test E2E")
    if app and c["unit"] == 0:
        gaps.append("tiene código de aplicación y ningún test unitario")
    return gaps


def scan_repo(repo: Path, churn_days: int) -> dict:
    langs: Counter = Counter()
    deps: set[str] = set()
    manifests, ci, containers, api_specs, env_vars, secret_risk, test_dirs = [], [], [], [], {}, [], Counter()
    test_files = 0
    feature_files = 0
    kit_ids: set[str] = set()
    layers: Counter = Counter()
    secret_content: list[str] = []
    state: dict = {}
    ci_commands: set[str] = set()
    ci_security: set[str] = set()
    manifest_deps: dict[str, set[str]] = {}   # carpeta del manifiesto → dependencias
    files: list[tuple[str, str | None, str | None]] = []  # (ruta, lenguaje, capa si es test)
    report_hints: set[str] = set()  # archivos que configuran un reporte JUnit XML o TRX
    file_tools: set[str] = set()  # Postman, JMeter, Gatling, Katalon: se reconocen por sus archivos

    for f in walk(repo, state):
        rel = f.relative_to(repo).as_posix()
        name = f.name
        lang = LANG_EXT.get(f.suffix)
        layer = None
        if lang:
            langs[lang] += 1
        if name in MANIFEST_NAMES or name.startswith("requirements") and name.endswith(".txt") \
                or f.suffix in (".csproj", ".fsproj", ".vbproj"):
            manifests.append(rel)
            found = deps_from_manifest(f)
            deps |= found
            folder = rel.rsplit("/", 1)[0] if "/" in rel else "."
            manifest_deps.setdefault(folder, set()).update(found)
        in_tests_dir = "/__tests__/" in f"/{rel}" and TEST_DIR_FILE.search(name)
        for rx, tool in FILE_TOOLS:
            if rx.search(name):
                file_tools.add(tool)
        katalon = bool(KATALON_CASE.search(rel))
        # un script de k6 no tiene sufijo de test: se reconoce por una carpeta de perf y el import de k6
        k6_script = (f.suffix in (".js", ".mjs", ".ts") and not TEST_FILE.search(name)
                     and any(LAYER_PATH[0][1].search(part) for part in rel.split("/")[:-1]) and bool(K6_IMPORT.search(read(f))) and bool(K6_ENTRY.search(read(f))))
        if k6_script:
            file_tools.add("k6")
        if katalon or (f.suffix == ".prj" and "katalon" in read(f).lower()):
            file_tools.add("Katalon")
        if TEST_FILE.search(name) or in_tests_dir or katalon or k6_script:
            text = read(f)
            test_files += 1
            top = rel.split("/")[0] if "/" in rel else "."
            test_dirs[top] += 1
            if name.endswith(".feature"):
                feature_files += 1
            else:
                layer = test_layer(rel, text)
                layers[layer] += 1
            kit_ids.update(f"US{int(a)}-S{b}" for a, b in ID_IN_TEXT.findall(text))
        is_ci = True
        if name in CI_FILES:
            ci.append(f"{CI_FILES[name]} ({rel})")
        elif rel.startswith(".github/workflows/") and f.suffix in (".yml", ".yaml"):
            ci.append(f"GitHub Actions ({rel})")
        elif rel.startswith(".circleci/"):
            ci.append(f"CircleCI ({rel})")
        else:
            is_ci = rel.startswith(".github/actions/") and name in ("action.yml", "action.yaml")  # acciones propias que usa el CI
        if is_ci:
            for line in read(f).splitlines():
                if line.lstrip().startswith("#"):
                    continue
                ci_commands.update(re.sub(r"\s+", " ", m.group(1).strip()) for m in CI_TEST_CMD.finditer(line))
                ci_security.update(tool for tool, rx in CI_SECURITY_RE if rx.search(line))
        if rel in (".github/dependabot.yml", ".github/dependabot.yaml"):
            ci_security.add("Dependabot")
        files.append((rel, lang, layer))
        if (is_ci or REPORT_CONFIG.match(name) or f.suffix in (".csproj", ".runsettings")) and REPORT_HINT.search(read(f)):
            report_hints.add(rel)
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
        elif not ENV_TEMPLATE.match(name) and f.stat().st_size <= 400_000:
            secret_content.extend(secret_hits(rel, read(f)))

    app, test = classify(deps)
    test = sorted(set(test) | file_tools)
    info = {
        "nombre": repo.name,
        "ruta": str(repo),
        "lenguajes": dict(langs.most_common(6)),
        "manifiestos": sorted(manifests)[:30],
        "frameworks_app": app,
        "frameworks_test": test,
        "archivos_de_test": test_files,
        "carpetas_con_tests": dict(test_dirs.most_common(8)),
        "tests_por_capa": {l: layers[l] for l in LAYERS},
        "features_gherkin": feature_files,
        "ids_del_kit": len(kit_ids),
        "ci": sorted(set(ci)),
        "ci_corre_tests": sorted(ci_commands)[:15],
        "seguridad_en_ci": sorted(ci_security),
        "reporte_junit": junit_report(sorted(report_hints), test, sorted(ci_commands)),
        "proyectos": projects(manifest_deps, files),
        "contenedores_infra": sorted(containers)[:20],
        "specs_api": sorted(api_specs)[:20],
        "variables_de_entorno": env_vars,
        "posibles_secretos_versionados": sorted(secret_risk),
        "posibles_secretos_en_contenido": secret_content[:50],
        "recortado": bool(state.get("recortado")),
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
        if git(repo, "rev-parse", "--is-inside-work-tree") == "true":
            # en un repo git, solo cuenta lo versionado (un .env local sin commitear no es una fuga)
            files = set(git(repo, "ls-files").splitlines())
            info["posibles_secretos_en_contenido"] = [h for h in info["posibles_secretos_en_contenido"]
                                                      if h.rsplit(":", 1)[0] in files]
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

STACK_BY_LANG = (
    ("typescript-playwright", {"TypeScript", "JavaScript", "Vue", "Svelte"}),
    ("csharp-xunit-playwright", {"C#", "F#", "VB.NET", "Razor"}),
    ("java-restassured-selenium", {"Java", "Kotlin", "Scala"}),
    ("python-pytest", {"Python"}),
)


# archivos donde suele configurarse el reporte de resultados
REPORT_CONFIG = re.compile(r"^(package\.json|(playwright|jest|vitest|cypress|wdio)\.conf(ig)?\.[cm]?[jt]s|pytest\.ini|pyproject\.toml|"
                           r"setup\.cfg|tox\.ini|pom\.xml|build\.gradle(\.kts)?|Directory\.Build\.props)$")
REPORT_HINT = re.compile(r"(?i)junit|--logger[\s=\"']*trx|\btrx\b")
JAVA_BUILD_TOOLS = {"JUnit", "JUnit 5", "TestNG"}  # Maven Surefire y Gradle dejan JUnit XML sin configurar nada


def junit_report(hints: list[str], test_frameworks: list[str], ci_commands: list[str]) -> dict:
    """¿Los tests dejan un reporte JUnit XML o TRX, que es lo que lee `sdd verify`?"""
    if hints:
        return {"estado": "configurado", "donde": hints[:5]}
    if JAVA_BUILD_TOOLS & set(test_frameworks) or any(c.split()[0].endswith(("mvn", "mvnw", "gradle", "gradlew")) for c in ci_commands if c):
        return {"estado": "por defecto (Maven/Gradle)", "donde": []}
    return {"estado": "no detectado", "donde": []}


def test_repos(repos: list[dict]) -> list[str]:
    """Repos que son solo de tests: tienen tests y ningún framework de aplicación (p. ej. un repo de E2E aparte)."""
    return [r["nombre"] for r in map(normalize, repos) if r["archivos_de_test"] and not r["frameworks_app"]
            and sum(r["tests_por_capa"].values()) >= max(1, sum(r["lenguajes"].values()) // 2)]


def automation_plan(target: dict, stack: str, others: list[str]) -> tuple[str, str]:
    """(situación, qué hacer) para un repo o proyecto: usar su automatización o copiar un stack del kit."""
    tests = sum((target.get("tests_por_capa") or {}).values())
    fw = ", ".join(target.get("frameworks_test") or []) or "framework no identificado"
    if tests:
        return (f"tiene automatización ({tests} archivos de test; {fw})",
                "usar ese proyecto: los casos nuevos van ahí, con el ID `@US<n>-S<nn>` en el nombre del test. No copiar un stack del kit.")
    if others:
        where = ", ".join(f"`{o}`" for o in others)
        return ("sin tests propios", f"si sus tests viven en {where}, usar ese repo. Si no, copiar el stack `{stack}` del kit.")
    if stack in STACK_DIRS:
        return ("sin automatización", f"copiar el stack `{stack}` del kit y subirlo como repo de tests (o como carpeta `qa/` del repo).")
    return ("sin automatización", "el lenguaje no tiene stack propio en el kit: para API sirve cualquiera de los 4.")


def suggest_stack(r: dict) -> str:
    """El stack del lenguaje dominante (por cantidad de archivos); un archivo suelto de otro lenguaje no decide."""
    langs = r["lenguajes"]
    score = {stack: sum(langs.get(l, 0) for l in group) for stack, group in STACK_BY_LANG}
    best = max(score.values(), default=0)
    if best == 0:
        return "a definir"
    winners = [s for s, v in score.items() if v == best]
    if len(winners) > 1 and "Playwright" in r["frameworks_test"] and "typescript-playwright" in winners:
        return "typescript-playwright"
    return winners[0]


def ci_cell(r: dict) -> str:
    if not r["ci"]:
        return "**no**"
    return "sí, corre tests" if r["ci_corre_tests"] else "sí, **sin tests**"


def _cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def repo_alerts(r: dict) -> list[tuple[str, str]]:
    """(clave, texto) de cada alerta del repo. La clave sirve para comparar corridas: no cambia si solo se mueve una línea."""
    r = normalize(r)
    out: list[tuple[str, str]] = []
    if r["archivos_de_test"] == 0:
        out.append(("sin-tests", "sin archivos de test detectados."))
    if not r["ci"]:
        out.append(("sin-ci", "sin pipeline de CI detectado."))
    elif not r["ci_corre_tests"]:
        out.append(("ci-sin-tests", "el CI no corre ningún test (no se encontró `npm test`, `dotnet test`, `mvn test`, "
                                    "`pytest`, `playwright test` ni similares; pueden estar en un script aparte: confirmarlo)."))
    if r["ci"] and not r["seguridad_en_ci"]:
        out.append(("ci-sin-seguridad", "el CI no corre ningún análisis de seguridad (dependencias vulnerables, SAST, DAST "
                                        "ni búsqueda de secretos; tampoco hay Dependabot): confirmarlo, puede estar en un script aparte o en otra herramienta."))
    if sum(r["tests_por_capa"].values()) and r["reporte_junit"]["estado"] == "no detectado":
        out.append(("sin-reporte-junit", "tiene tests pero no se encontró un reporte JUnit XML o TRX configurado (lo necesita `sdd verify`): confirmarlo."))
    for gap in layer_gaps(r):
        out.append((f"capa:{gap}", f"{gap}."))
    for pr in r["proyectos"]:
        if sum(pr["tests_por_capa"].values()) == 0 and pr["frameworks_app"]:
            out.append((f"proyecto-sin-tests:{pr['carpeta']}", f" · `{pr['carpeta']}`: proyecto con código de aplicación y sin tests."))
    if not r["readme"]:
        out.append(("sin-readme", "sin README."))
    secrets = r["git"].get("secretos_en_git") if r["git"] else r["posibles_secretos_versionados"]
    for f in secrets or []:
        out.append((f"secreto-archivo:{f}", f"posible secreto versionado (no se leyó): `{f}`. Avisar al equipo."))
    all_hits = r["posibles_secretos_en_contenido"]
    real = [h for h in all_hits if not h.endswith(", en un test)")]
    fake = [h for h in all_hits if h.endswith(", en un test)")]
    for hits, key, what, tail in ((real, "secreto-contenido", "posibles secretos escritos en archivos versionados (no se copió el valor)",
                                   " Revisarlos con el equipo y rotarlos si son reales."),
                                  (fake, "secreto-en-test", "valores con forma de secreto en tests, probablemente datos de prueba (confirmar)", "")):
        if hits:
            more = f" y {len(hits) - 10} más" if len(hits) > 10 else ""
            files = sorted({h.rsplit(":", 1)[0] for h in hits})
            out.append((f"{key}:{','.join(files)}", f"{what}: {', '.join(f'`{h}`' for h in hits[:10])}{more}.{tail}"))
    if r["recortado"]:
        out.append(("recortado", f"el repo tiene más de {MAX_FILES:,} archivos y el recorrido se cortó; el inventario está incompleto.".replace(",", ".")))
    return out


DEFAULTS = {"archivos_de_test": 0, "ci": [], "ci_corre_tests": [], "seguridad_en_ci": [], "proyectos": [], "readme": True, "git": {},
            "posibles_secretos_versionados": [], "posibles_secretos_en_contenido": [], "recortado": False,
            "frameworks_app": [], "frameworks_test": [], "specs_api": [], "lenguajes": {}, "tests_por_capa": None,
            "reporte_junit": {"estado": "no detectado", "donde": []}}


def normalize(r: dict) -> dict:
    """Completa los campos que no tenía un inventario de una versión anterior del script."""
    r = {**DEFAULTS, **r}
    r["tests_por_capa"] = {l: (r["tests_por_capa"] or {}).get(l, 0) for l in LAYERS}
    return r


def compare(previous: dict, repos: list[dict]) -> list[str]:
    """Líneas de la sección de cambios contra un inventario anterior."""
    old = {r["nombre"]: normalize(r) for r in previous.get("repos", [])}
    new = {r["nombre"]: r for r in repos}
    lines: list[str] = []
    for name in sorted(set(new) - set(old)):
        lines.append(f"- **{name}**: repo nuevo en el inventario.")
    for name in sorted(set(old) - set(new)):
        lines.append(f"- **{name}**: ya no está en el inventario (¿se dejó de analizar o se archivó?).")
    for name in sorted(set(new) & set(old)):
        a, b = old[name], normalize(new[name])
        changes = []
        if a["archivos_de_test"] != b["archivos_de_test"] or a["tests_por_capa"] != b["tests_por_capa"]:
            per = ", ".join(f"{l} {b['tests_por_capa'][l] - a['tests_por_capa'][l]:+d}" for l in LAYERS
                            if b["tests_por_capa"][l] != a["tests_por_capa"][l])
            changes.append(f"tests {a['archivos_de_test']} → {b['archivos_de_test']}" + (f" ({per})" if per else ""))
        if bool(a["ci"]) != bool(b["ci"]):
            changes.append("ahora tiene CI" if b["ci"] else "ya no tiene CI")
        added = sorted(set(b["ci_corre_tests"]) - set(a["ci_corre_tests"]))
        removed = sorted(set(a["ci_corre_tests"]) - set(b["ci_corre_tests"]))
        if added:
            changes.append(f"el CI ahora corre {', '.join(f'`{c}`' for c in added)}")
        if removed:
            changes.append(f"el CI ya no corre {', '.join(f'`{c}`' for c in removed)}")
        sec_added = sorted(set(b["seguridad_en_ci"]) - set(a["seguridad_en_ci"]))
        sec_removed = sorted(set(a["seguridad_en_ci"]) - set(b["seguridad_en_ci"]))
        if sec_added:
            changes.append(f"seguridad nueva en CI: {', '.join(sec_added)}")
        if sec_removed:
            changes.append(f"el CI ya no corre {', '.join(sec_removed)}")
        prev_keys = {k for k, _ in repo_alerts(a)}
        cur = repo_alerts(b)
        cur_keys = {k for k, _ in cur}
        resolved = [t for k, t in repo_alerts(a) if k not in cur_keys]
        for c in changes:
            lines.append(f"- **{name}**: {c}.")
        for k, t in cur:
            if k not in prev_keys:
                lines.append(f"- **{name}**{'' if t.startswith(' · ') else ': '}alerta nueva: {t.lstrip(' · ')}")
        for t in resolved:
            lines.append(f"- **{name}**{'' if t.startswith(' · ') else ': '}resuelto: {t.lstrip(' · ')}")
    return lines or ["Sin cambios."]


STACK_DIRS = ("typescript-playwright", "csharp-xunit-playwright", "java-restassured-selenium", "python-pytest")  # en automation/funcional/
# plantilla de tests de componente según el framework de la app (van en el repo de la app, junto al código)
COMPONENT_TEMPLATES = {"Express": "node-test", "NestJS": "node-test", "Fastify": "node-test", "Koa": "node-test",
                       "ASP.NET Core": "dotnet-webapplicationfactory", "Spring Boot": "java-spring-mockmvc",
                       "FastAPI": "python-fastapi", "Flask": "python-fastapi", "Django": "python-fastapi"}


def targets(repos: list[dict]) -> list[tuple[dict, str, Path, dict, str]]:
    """(repo, etiqueta, ruta, repo o proyecto, stack sugerido) por cada repo, o por cada proyecto de un monorepo."""
    out = []
    for r in map(normalize, repos):
        if r["proyectos"]:
            out += [(r, f"{r['nombre']}/{pr['carpeta']}", Path(r["ruta"]) / pr["carpeta"], pr, pr["stack_sugerido"]) for pr in r["proyectos"]]
        else:
            out.append((r, r["nombre"], Path(r["ruta"]), r, suggest_stack(r)))
    return out


def automation_section(repos: list[dict]) -> list[str]:
    """Sección que responde, por repo, si ya hay automatización o hay que copiar un stack del kit."""
    tr = test_repos(repos)
    lines = ["### ¿Ya hay automatización?", "",
             "Si un repo ya tiene su proyecto de tests, los casos nuevos se escriben ahí y no se copia ningún stack del kit. "
             "`sdd verify` solo necesita que cada test lleve el ID `@US<n>-S<nn>` en el nombre y que la suite deje un reporte JUnit XML o TRX.", "",
             "| Repo / proyecto | Situación | Reporte JUnit/TRX | Qué hacer |", "|---|---|---|---|"]
    for r, label, _, target, stack in targets(repos):
        others = [] if r["nombre"] in tr else [t for t in tr if t != r["nombre"]]
        situation, todo = automation_plan(target, stack, others)
        rep_cell = r["reporte_junit"]["estado"] if sum((target.get("tests_por_capa") or {}).values()) else "—"
        lines.append(f"| {_cell(label)} | {situation} | {rep_cell} | {todo} |")
    if tr:
        lines += ["", f"Repos que son solo de tests: {', '.join(f'`{t}`' for t in tr)}. Confirmar con el equipo qué aplicación prueba cada uno."]
    return lines + [""]


def start_commands(repos: list[dict]) -> list[str]:
    """Comandos del kit para arrancar en cada repo (y en cada proyecto de un monorepo). Las prioridades las decide QA."""
    lines = ["### Para arrancar (comandos del kit)", "",
             f"Con `QA_KIT_HOME` apuntando al kit (en esta máquina: `{Path(__file__).resolve().parents[2]}`). "
             "Un stack del kit se copia solo donde no hay automatización (ver «¿Ya hay automatización?» en la sección 1). "
             "Los stacks traen tests de ejemplo contra la demo-app del kit: reemplazalos por los del repo. "
             "En el `.gitignore` del repo tienen que estar `.env` y `.env.*` (salvo `.env.example`): las credenciales van solo en variables de entorno.", ""]
    tr = test_repos(repos)
    for r, label, path, target, stack in targets(repos):
        dest = path.as_posix()
        has_tests = sum((target.get("tests_por_capa") or {}).values()) > 0
        lines += [f"**{label}** · " + ("automatización existente" if has_tests else f"stack `{stack}`"), "", "```bash"]
        config = f'python "$QA_KIT_HOME/sdd/scripts/qa_check.py" config --root "{dest}" --init'
        if has_tests:
            lines.append("# ya tiene proyecto de tests: los casos nuevos van ahí, con el ID @US<n>-S<nn> en el nombre (no copiar un stack)")
            if r["reporte_junit"]["estado"] == "no detectado":
                lines.append("# configurar la suite para que deje un reporte JUnit XML o TRX: es lo que lee sdd verify")
            lines.append(f'{config} --dir "<carpeta del proyecto de tests>"   # después completar carpetas, resultados y comandos')
        elif stack in STACK_DIRS:
            if r["nombre"] not in tr and [t for t in tr if t != r["nombre"]]:
                lines.append("# si los tests de este repo viven en un repo de tests aparte, usá ese y salteá estas 3 líneas")
            lines += [f'cp -r "$QA_KIT_HOME/automation/funcional/{stack}" "{dest}/qa/{stack}"',
                      f'cp -r "$QA_KIT_HOME/automation/funcional/contracts" "{dest}/qa/contracts"   # los stacks buscan <stack>/../contracts',
                      f'cp "{dest}/qa/{stack}/.env.example" "{dest}/qa/{stack}/.env"   # completar QA_USER / QA_PASSWORD; no se commitea',
                      f'{config} --stack funcional/{stack} --dir "qa/{stack}"   # dónde va cada capa: sdd tasks y verify lo leen']
        else:
            lines.append("# stack a definir: el lenguaje del repo no tiene stack propio en el kit; para API sirve cualquiera de los 4")
        component = next((COMPONENT_TEMPLATES[f] for f in target.get("frameworks_app") or [] if f in COMPONENT_TEMPLATES), None)
        if component and not (target.get("tests_por_capa") or {}).get("component"):
            lines.append(f'# tests de componente ({", ".join(target["frameworks_app"])}): patrón en "$QA_KIT_HOME/automation/componente/{component}" '
                         "(van en el repo de la app, junto al código)")
        mobile = sorted(set(target.get("frameworks_app") or []) & MOBILE_APPS) or sorted(set(target.get("lenguajes") or {}) & MOBILE_LANGS)
        if mobile and "Appium" not in (target.get("frameworks_test") or []):
            lines.append(f'# app mobile ({", ".join(mobile)}): E2E en el celular con "$QA_KIT_HOME/automation/funcional/mobile-appium" '
                         "(escenarios @e2e @mobile; el emulador o el celular se conectan por adb)")
        lines += [f'cd "{dest}" && specify extension add --dev "$QA_KIT_HOME/sdd"   # si el repo usa Spec Kit',
                  f'python "$QA_KIT_HOME/manual/scripts/qa_manual.py" new US1 "<primera historia>" --root "{dest}/qa/manual"',
                  "```", ""]
    return lines


def to_markdown(repos: list[dict], churn_days: int, warnings: list[str] | None = None, previous: dict | None = None) -> str:
    today = dt.date.today().isoformat()
    lines = [
        "# Mapa de QA",
        "",
        f"_Inventario generado el {today} por `qa_onboard.py`. Las secciones marcadas **(IA)** las completa el comando `/qa-onboard`._",
        "",
        "## 1. Repositorios",
        "",
        "| Repo | Lenguajes | App | Tests (frameworks) | Archivos de test | Unit / Comp / API / E2E / Perf | CI | Specs API | Contenedores | Stack sugerido del kit |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in repos:
        langs = ", ".join(list(r["lenguajes"])[:3]) or "—"
        lines.append(
            f"| {_cell(r['nombre'])} | {langs} | {', '.join(r['frameworks_app']) or '—'} | {', '.join(r['frameworks_test']) or '—'} | "
            f"{r['archivos_de_test']} | {' / '.join(str(r['tests_por_capa'].get(l, 0)) for l in LAYERS)} | "
            f"{ci_cell(r)} | {len(r['specs_api']) or '—'} | "
            f"{'sí' if r['contenedores_infra'] else '—'} | {'usar el existente' if r['archivos_de_test'] else f'`{suggest_stack(r)}`'} |"
        )

    lines += ["", *automation_section(repos)]
    alerts = [f"- **{r['nombre']}**{'' if text.startswith(' · ') else ': '}{text}" for r in repos for _, text in repo_alerts(r)]
    alerts += [f"- {w}" for w in (warnings or [])]
    lines += ["## 2. Alertas", "", *(alerts or ["Sin alertas."])]
    if previous is not None:
        lines += ["", f"### Cambios desde el inventario anterior ({str(previous.get('generado', '—'))[:10]})", "", *compare(previous, repos)]

    lines += ["", "## 3. Detalle por repositorio"]
    for r in repos:
        g = r["git"]
        lines += ["", f"### {r['nombre']}", ""]
        if g:
            lines.append(f"- **Git:** rama `{g['rama']}`, último commit {g['ultimo_commit'] or '—'}, "
                         f"{g['commits_periodo']} commits y {g['autores_periodo']} autores en {churn_days} días. Remoto: {g['remoto'] or '—'}")
        lines.append(f"- **Lenguajes (archivos):** {', '.join(f'{k} {v}' for k, v in r['lenguajes'].items()) or '—'}")
        lines.append(f"- **Manifiestos:** {', '.join(r['manifiestos'][:10]) or '—'}")
        c = r["tests_por_capa"]
        lines.append(f"- **Tests:** {r['archivos_de_test']} archivos en {', '.join(f'{k} ({v})' for k, v in r['carpetas_con_tests'].items()) or '—'}; "
                     f"por capa: {' · '.join(f'{l} {c.get(l, 0)}' for l in LAYERS)}; "
                     f"{r['features_gherkin']} .feature; {r['ids_del_kit']} escenarios con ID del kit.")
        lines.append(f"- **CI:** {', '.join(r['ci']) or '—'}")
        if r["ci"]:
            lines.append(f"- **Tests en CI:** {', '.join(f'`{c}`' for c in r['ci_corre_tests']) or 'ninguno encontrado'}")
            lines.append(f"- **Seguridad en CI:** {', '.join(r['seguridad_en_ci']) or 'ninguna encontrada'}")
        lines.append(f"- **Contenedores / infra:** {', '.join(r['contenedores_infra'][:8]) or '—'}")
        lines.append(f"- **Specs de API:** {', '.join(r['specs_api'][:8]) or '—'}")
        for path, names in r["variables_de_entorno"].items():
            lines.append(f"- **Variables de entorno** ({path}): {', '.join(names) or '—'}")
        if r["proyectos"]:
            lines += ["", f"Proyectos ({len(r['proyectos'])}):", "",
                      "| Carpeta | Lenguajes | App | Tests (frameworks) | Unit / Comp / API / E2E / Perf | Stack sugerido |", "|---|---|---|---|---|---|"]
            for pr in r["proyectos"]:
                c = pr["tests_por_capa"]
                lines.append(f"| `{_cell(pr['carpeta'])}` | {', '.join(pr['lenguajes']) or '—'} | {', '.join(pr['frameworks_app']) or '—'} | "
                             f"{', '.join(pr['frameworks_test']) or '—'} | {' / '.join(str(c.get(l, 0)) for l in LAYERS)} | `{pr['stack_sugerido']}` |")
            lines.append("")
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
        "<Por repo: capa que falta, proyecto de tests a usar (el existente o un stack del kit), primeras historias a cubrir con sdd/ y manual/.>",
        "",
        *start_commands(repos),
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
    p.add_argument("--anterior", type=Path, help="inventory.json de una corrida anterior, para mostrar qué cambió "
                                                 "(default: el inventory.json que ya esté en --out)")
    p.add_argument("--sin-comparar", action="store_true", help="no comparar con el inventario anterior")
    a = p.parse_args(argv)

    missing = [str(r) for r in a.rutas if not r.is_dir()]
    if missing:
        sys.stderr.write(f"No existe o no es carpeta: {', '.join(missing)}\n")
        return 2
    warnings: list[str] = []
    repos = find_repos(a.rutas, warnings)
    for w in warnings:
        sys.stderr.write(f"Aviso: {w}\n")
    if not repos:
        sys.stderr.write("No se encontraron repositorios en las rutas indicadas.\n")
        return 1
    data = [scan_repo(r, a.dias) for r in repos]
    previous = None
    prev_path = a.anterior or (a.out / "inventory.json")
    if not a.sin_comparar and prev_path.exists():
        try:
            previous = json.loads(prev_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            sys.stderr.write(f"Aviso: no se pudo leer el inventario anterior {prev_path}; no se compara.\n")
    elif a.anterior and not a.sin_comparar:
        sys.stderr.write(f"No existe el inventario anterior {a.anterior}.\n")
        return 2
    for r in data:
        r["alertas"] = [{"clave": k, "texto": t.lstrip(" · ")} for k, t in repo_alerts(r)]
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "inventory.json").write_text(json.dumps(
        {"generado": dt.datetime.now().isoformat(timespec="seconds"), "dias": a.dias, "avisos": warnings, "repos": data},
        ensure_ascii=False, indent=2), encoding="utf-8")
    (a.out / "mapa-qa.md").write_text(to_markdown(data, a.dias, warnings, previous), encoding="utf-8")
    print(f"{len(data)} repos analizados → {a.out / 'mapa-qa.md'} y {a.out / 'inventory.json'}"
          + (f" (comparado con el inventario del {str(previous.get('generado', '—'))[:10]})" if previous is not None else ""))
    for r in data:
        c = r["tests_por_capa"]
        extra = f" · {len(r['proyectos'])} proyectos" if r["proyectos"] else ""
        print(f"  - {r['nombre']}{extra}: {', '.join(list(r['lenguajes'])[:2]) or '—'} · tests {r['archivos_de_test']} "
              f"({' · '.join(f'{l} {c.get(l, 0)}' for l in LAYERS)}) · {', '.join(r['frameworks_test']) or 'sin framework de test'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
