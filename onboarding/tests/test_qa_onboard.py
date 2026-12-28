"""Tests de qa_onboard.py. Ejecutar desde la raíz del kit:  python -m unittest discover -s onboarding/tests"""

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qa_onboard  # noqa: E402

SECRET_VALUE = "super-secreto-no-debe-aparecer"


def write(root: Path, rel: str, text: str = "") -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


class OnboardTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        web = self.root / "web"
        write(web, "package.json", json.dumps({
            "dependencies": {"react": "^19", "express": "^5"},
            "devDependencies": {"@playwright/test": "^1", "jest": "^30"},
        }))
        write(web, "src/app.ts", "export const a = 1;")
        write(web, "tests/login.spec.ts", "test('@US3-S01 login', () => {});")
        write(web, "node_modules/x/index.spec.js", "ignored")
        write(web, ".github/workflows/ci.yml", "on: push")
        write(web, "docs/openapi.yaml", "openapi: 3.1.0")
        write(web, ".env.example", "API_URL=https://example\nexport DB_PASSWORD=\n# COMENTARIO=1\n")
        write(web, ".env", f"DB_PASSWORD={SECRET_VALUE}\n")
        write(web, "README.md", "# web")
        api = self.root / "api"
        write(api, "Api.Tests/Api.Tests.csproj",
              '<Project Sdk="Microsoft.NET.Sdk"><ItemGroup><PackageReference Include="xunit" Version="2"/>'
              '<PackageReference Include="Microsoft.AspNetCore.Mvc.Testing" Version="9"/></ItemGroup></Project>')
        write(api, "Api.Tests/OrdersTests.cs", "class OrdersTests {}")
        write(self.root / "notes", "todo.txt", "no es un repo")

    def tearDown(self):
        self._tmp.cleanup()

    def test_finds_repos_in_parent_folder(self):
        names = [r.name for r in qa_onboard.find_repos([self.root])]
        self.assertEqual(names, ["api", "web"])  # 'notes' no es repo; api se detecta por el .csproj anidado

    def test_scan_detects_stack_tests_ci_specs(self):
        r = qa_onboard.scan_repo(self.root / "web", 90)
        self.assertEqual(r["frameworks_app"], ["Express", "React"])
        self.assertEqual(r["frameworks_test"], ["Jest", "Playwright"])
        self.assertEqual(r["archivos_de_test"], 1)  # node_modules se ignora
        self.assertEqual(r["ids_del_kit"], 1)
        self.assertTrue(r["ci"])
        self.assertEqual(r["specs_api"], ["docs/openapi.yaml"])
        self.assertEqual(r["variables_de_entorno"], {".env.example": ["API_URL", "DB_PASSWORD"]})
        self.assertEqual(r["posibles_secretos_versionados"], [".env"])
        self.assertEqual(qa_onboard.suggest_stack(r), "typescript-playwright")

    def test_dotnet_repo(self):
        r = qa_onboard.scan_repo(self.root / "api", 90)
        self.assertIn("xUnit", r["frameworks_test"])
        self.assertIn("ASP.NET Core", r["frameworks_app"])
        self.assertEqual(qa_onboard.suggest_stack(r), "csharp-xunit-playwright")

    def test_secret_values_never_written(self):
        out = self.root / "out"
        self.assertEqual(qa_onboard.main([str(self.root), "--out", str(out)]), 0)
        for f in ("mapa-qa.md", "inventory.json"):
            self.assertNotIn(SECRET_VALUE, (out / f).read_text(encoding="utf-8"))
        md = (out / "mapa-qa.md").read_text(encoding="utf-8")
        self.assertIn("posible secreto versionado (no se leyó): `.env`", md)
        self.assertIn("api**: sin pipeline de CI", md)

    def test_sanitize_remote(self):
        self.assertEqual(qa_onboard.sanitize_remote("https://user:ghp_token@github.com/org/repo.git"),
                         "https://github.com/org/repo.git")
        self.assertEqual(qa_onboard.sanitize_remote("git@github.com:org/repo.git"), "git@github.com:org/repo.git")

    def test_missing_path_exit_code(self):
        self.assertEqual(qa_onboard.main([str(self.root / "no-existe")]), 2)


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_folder_with_repos_is_not_merged_into_one(self):
        write(self.root, "web/.git/HEAD", "ref")
        write(self.root, "web/package.json", "{}")
        write(self.root, "api/.git/HEAD", "ref")
        write(self.root, "api/api.csproj", "<Project/>")
        self.assertEqual([r.name for r in qa_onboard.find_repos([self.root])], ["api", "web"])

    def test_dotnet_repo_without_git_and_nested_project_is_one_repo(self):
        write(self.root, "shop/src/Shop.Api/Shop.Api.csproj", "<Project/>")
        write(self.root, "shop/src/Shop.Core/Shop.Core.csproj", "<Project/>")
        self.assertEqual([r.name for r in qa_onboard.find_repos([self.root / "shop"])], ["shop"])

    def test_path_without_repos_is_warned(self):
        write(self.root, "docs/readme.txt", "x")
        warnings = []
        self.assertEqual(qa_onboard.find_repos([self.root / "docs"], warnings), [])
        self.assertEqual(len(warnings), 1)
        self.assertIn("no se encontró ningún repo", warnings[0])
        out = self.root / "out"
        self.assertEqual(qa_onboard.main([str(self.root / "docs"), "--out", str(out)]), 1)

    def test_truncated_walk_is_reported(self):
        for i in range(5):
            write(self.root, f"r/f{i}.py", "")
        write(self.root, "r/pyproject.toml", "")
        old = qa_onboard.MAX_FILES
        qa_onboard.MAX_FILES = 3
        try:
            r = qa_onboard.scan_repo(self.root / "r", 90)
        finally:
            qa_onboard.MAX_FILES = old
        self.assertTrue(r["recortado"])
        self.assertIn("el recorrido se cortó", qa_onboard.to_markdown([r], 90))


class LayerAndStackTests(unittest.TestCase):
    def test_layer_by_closest_folder_then_content(self):
        L = qa_onboard.test_layer
        self.assertEqual(L("tests/api/orders.spec.ts", "page.goto('/')"), "api")  # la carpeta manda
        self.assertEqual(L("java-restassured-selenium/src/test/java/x/api/AuthTest.java", ""), "api")
        self.assertEqual(L("src/test/java/x/OrdersIT.java", ""), "api")
        self.assertEqual(L("tests/integracion/test_pagos.py", ""), "api")
        self.assertEqual(L("tests/checkout.spec.ts", "await page.goto('/cart')"), "e2e")
        self.assertEqual(L("tests/test_orders.py", "r = requests.post(url)"), "api")
        self.assertEqual(L("src/utils/format.test.ts", "expect(format(1)).toBe('1')"), "unit")
        self.assertEqual(L("Shop.Tests/Unit/PriceTests.cs", "new HttpClient()"), "unit")

    def test_layers_counted_and_jest_tests_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "package.json", '{"devDependencies": {"jest": "29"}}')
            write(root, "src/__tests__/app.js", "test('x', () => {})")
            write(root, "tests/e2e/login.spec.ts", "")
            write(root, "tests/api/orders.spec.ts", "")
            write(root, "tests/x.feature", "Feature: x")
            r = qa_onboard.scan_repo(root, 90)
        self.assertEqual(r["archivos_de_test"], 4)
        self.assertEqual(r["tests_por_capa"], {"unit": 1, "component": 0, "api": 1, "e2e": 1, "perf": 0})

    def test_stack_follows_the_dominant_language(self):
        base = {"frameworks_test": []}
        self.assertEqual(qa_onboard.suggest_stack({**base, "lenguajes": {"TypeScript": 30, "C#": 1}}), "typescript-playwright")
        self.assertEqual(qa_onboard.suggest_stack({**base, "lenguajes": {"Java": 40, "Python": 3}}), "java-restassured-selenium")
        self.assertEqual(qa_onboard.suggest_stack({**base, "lenguajes": {"Go": 20}}), "a definir")
        self.assertEqual(qa_onboard.suggest_stack({"frameworks_test": ["Playwright"], "lenguajes": {"Python": 5, "TypeScript": 5}}),
                         "typescript-playwright")


class SecretContentTests(unittest.TestCase):
    VALUE = "sk_" + "live_" + "51HzQ" + "abcdefghijklmnop" + "QRST"  # armado en partes: no es una clave y no queda literal en el repo

    def hits(self, rel, text):
        return qa_onboard.secret_hits(rel, text)

    def test_detects_secrets_written_in_code_and_config(self):
        self.assertEqual(self.hits("src/config.ts", f'const apiKey = "{self.VALUE}";'), ["src/config.ts:1 (clave o token en el código)"])
        h = self.hits("appsettings.Development.json", '{"Db": "Server=x;User Id=sa;Password=P4ssw0rd!2024;"}')
        self.assertEqual(h, ["appsettings.Development.json:1 (contraseña en una connection string)"])
        self.assertEqual(len(self.hits("deploy/values.yaml", "password: Pr0dPassw0rd")), 1)
        self.assertEqual(len(self.hits("ci.sh", "export GH=ghp_" + "a" * 36)), 1)

    def test_ignores_references_placeholders_and_lockfiles(self):
        for rel, line in [
            ("config.py", "password = os.environ['QA_PASSWORD']"),
            ("env.ts", "const password = get('QA_PASSWORD');"),
            ("app.yml", "password: ${DB_PASSWORD}"),
            ("app.yml", "password: changeme"),
            ("app.yml", "token: QA_TOKEN"),
            ("appsettings.json", '{"Db": "Server=x;Password={{secret}}"}'),
            ("package-lock.json", f'"token": "{self.VALUE}"'),
            ("logo.png", f"password={self.VALUE}"),
        ]:
            self.assertEqual(self.hits(rel, line), [], f"{rel}: {line}")

    def test_hits_in_tests_are_marked_and_values_never_written(self):
        self.assertTrue(self.hits("tests/api/auth.spec.ts", "login({ password: 'clave-incorrecta' })")[0].endswith(", en un test)"))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "repo/package.json", "{}")
            write(root, "repo/src/config.ts", f'const apiKey = "{self.VALUE}";')
            write(root, "repo/tests/auth.spec.ts", "login({ password: 'clave-incorrecta' })")
            out = root / "out"
            self.assertEqual(qa_onboard.main([str(root / "repo"), "--out", str(out)]), 0)
            md = (out / "mapa-qa.md").read_text(encoding="utf-8")
            for f in ("mapa-qa.md", "inventory.json"):
                text = (out / f).read_text(encoding="utf-8")
                self.assertNotIn(self.VALUE, text)
                self.assertNotIn("clave-incorrecta", text)
        self.assertIn("posibles secretos escritos en archivos versionados", md)
        self.assertIn("probablemente datos de prueba", md)


class MonorepoAndCiTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name) / "mono"
        write(self.repo, "package.json", '{"devDependencies": {"turbo": "2"}}')  # raíz solo con herramientas
        write(self.repo, "apps/web/package.json", '{"dependencies": {"react": "19"}, "devDependencies": {"jest": "29"}}')
        write(self.repo, "apps/web/src/App.tsx", "export {}")
        write(self.repo, "apps/web/src/App.test.tsx", "expect(1).toBe(1)")
        write(self.repo, "services/orders/pom.xml", "<project><artifactId>spring-boot-starter-web</artifactId></project>")
        write(self.repo, "services/orders/src/main/java/Orders.java", "class Orders {}")
        write(self.repo, "services/orders/src/test/java/OrdersIT.java", "class OrdersIT {}")
        write(self.repo, "services/billing/pyproject.toml", 'dependencies = ["fastapi"]')
        write(self.repo, "services/billing/app.py", "x = 1")

    def tearDown(self):
        self._tmp.cleanup()

    def test_projects_of_a_monorepo(self):
        r = qa_onboard.scan_repo(self.repo, 90)
        by = {p["carpeta"]: p for p in r["proyectos"]}
        self.assertEqual(sorted(by), ["apps/web", "services/billing", "services/orders"])  # la raíz sin código no cuenta
        self.assertEqual(by["apps/web"]["stack_sugerido"], "typescript-playwright")
        self.assertEqual(by["apps/web"]["tests_por_capa"], {"unit": 1, "component": 0, "api": 0, "e2e": 0, "perf": 0})
        self.assertEqual(by["services/orders"]["tests_por_capa"]["api"], 1)
        self.assertEqual(by["services/orders"]["stack_sugerido"], "java-restassured-selenium")
        self.assertEqual(by["services/billing"]["frameworks_app"], ["FastAPI"])
        md = qa_onboard.to_markdown([r], 90)
        self.assertIn("Proyectos (3):", md)
        self.assertIn("`services/billing`: proyecto con código de aplicación y sin tests", md)
        self.assertIn("tiene frontend (React) y ningún test E2E", md)

    def test_single_project_repo_has_no_projects(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(Path(tmp), "package.json", "{}")
            write(Path(tmp), "src/a.ts", "")
            self.assertEqual(qa_onboard.scan_repo(Path(tmp), 90)["proyectos"], [])

    def test_ci_without_tests_is_alerted(self):
        write(self.repo, ".github/workflows/deploy.yml", "steps:\n  - run: npm ci\n  - run: npm run build\n  # - run: npm test\n")
        r = qa_onboard.scan_repo(self.repo, 90)
        self.assertEqual(r["ci_corre_tests"], [])  # el comentario no cuenta
        md = qa_onboard.to_markdown([r], 90)
        self.assertIn("sí, **sin tests**", md)
        self.assertIn("el CI no corre ningún test", md)

    def test_ci_test_commands_are_found(self):
        write(self.repo, ".github/workflows/ci.yml", "steps:\n  - run: npm run test:unit\n  - run: npx playwright test --project=chromium\n")
        write(self.repo, ".gitlab-ci.yml", "test:\n  script:\n    - ./mvnw -B verify\n    - uv run pytest -q\n")
        write(self.repo, ".github/actions/setup/action.yml", "runs:\n  steps:\n    - run: dotnet test\n")
        r = qa_onboard.scan_repo(self.repo, 90)
        self.assertEqual(r["ci_corre_tests"], ["dotnet test", "mvnw -B verify", "npm run test:unit", "npx playwright test", "uv run pytest"])
        self.assertIn("sí, corre tests", qa_onboard.to_markdown([r], 90))

    def test_ci_security_tools_are_found(self):
        write(self.repo, ".github/workflows/ci.yml", "steps:\n  - run: npm audit --audit-level=high\n"
              "  - uses: github/codeql-action/init@v3\n  - uses: zaproxy/action-baseline@v0.12.0\n  # - run: snyk test\n")
        write(self.repo, ".gitlab-ci.yml", "sec:\n  script:\n    - trivy fs .\n    - gitleaks detect\n")
        write(self.repo, ".github/dependabot.yml", "version: 2\n")
        r = qa_onboard.scan_repo(self.repo, 90)
        self.assertEqual(r["seguridad_en_ci"], ["CodeQL", "Dependabot", "Gitleaks", "Trivy", "ZAP", "npm/yarn/pnpm audit"])
        md = qa_onboard.to_markdown([r], 90)
        self.assertIn("- **Seguridad en CI:** CodeQL, Dependabot", md)
        self.assertNotIn("ningún análisis de seguridad", md)

    def test_ci_without_security_is_alerted(self):
        write(self.repo, ".github/workflows/ci.yml", "jobs:\n  test:\n    name: Seguridad y tests\n    steps:\n      - run: npm test\n")
        r = qa_onboard.scan_repo(self.repo, 90)
        self.assertEqual(r["seguridad_en_ci"], [])
        self.assertIn("ci-sin-seguridad", [k for k, _ in qa_onboard.repo_alerts(r)])

    def test_no_ci_has_no_security_alert(self):
        r = qa_onboard.scan_repo(self.repo, 90)
        keys = [k for k, _ in qa_onboard.repo_alerts(r)]
        self.assertIn("sin-ci", keys)
        self.assertNotIn("ci-sin-seguridad", keys)

    def test_layer_gaps(self):
        base = {"frameworks_app": [], "specs_api": [], "tests_por_capa": {"unit": 3, "api": 0, "e2e": 0}}
        self.assertEqual(qa_onboard.layer_gaps(base), [])
        self.assertEqual(qa_onboard.layer_gaps({**base, "specs_api": ["openapi.yaml"]}), ["tiene backend (specs de API) y ningún test de API"])
        self.assertIn("tiene backend (Express) y ningún test de API", qa_onboard.layer_gaps({**base, "frameworks_app": ["Express"]}))
        self.assertEqual(qa_onboard.layer_gaps({**base, "tests_por_capa": {"unit": 0, "api": 0, "e2e": 0}, "frameworks_app": ["React"]}), [])
        self.assertEqual(qa_onboard.layer_gaps({**base, "frameworks_app": ["Angular"], "tests_por_capa": {"unit": 0, "api": 0, "e2e": 2}}),
                         ["tiene código de aplicación y ningún test unitario"])


class CommandCoherenceTests(unittest.TestCase):
    """El comando /qa-onboard nombra secciones, campos y opciones: tienen que existir en el script."""

    COMMAND = Path(__file__).resolve().parents[1] / "commands" / "qa-onboard.md"

    @classmethod
    def setUpClass(cls):
        cls.text = cls.COMMAND.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            write(Path(tmp), "repo/package.json", "{}")
            out = Path(tmp) / "out"
            qa_onboard.main([str(Path(tmp) / "repo"), "--out", str(out)])
            cls.inventory = json.loads((out / "inventory.json").read_text(encoding="utf-8"))
            cls.mapa = (out / "mapa-qa.md").read_text(encoding="utf-8")

    def test_frontmatter(self):
        self.assertTrue(self.text.startswith("---\n"))
        head = self.text.split("---", 2)[1]
        self.assertIn("description:", head)
        self.assertIn("argument-hint:", head)

    def test_script_path_and_options_exist(self):
        kit = self.COMMAND.parents[2]
        for rel in set(re.findall(r"onboarding/scripts/[\w.]+\.py", self.text)):
            self.assertTrue((kit / rel).exists(), rel)
        options = set(re.findall(r"(?<![\w-])--[a-z][\w-]*", self.text))
        self.assertTrue(options)
        parser_src = Path(qa_onboard.__file__).read_text(encoding="utf-8")
        for opt in options:
            self.assertIn(f'"{opt}"', parser_src, opt)

    def test_inventory_fields_cited_exist(self):
        keys = set(self.inventory) | set(self.inventory["repos"][0]) | {"inventory.json"}
        cited = set(re.findall(r"`([a-z]+(?:_[a-z]+)+)`", self.text))
        self.assertTrue(cited, "el comando debería citar campos del inventario")
        self.assertEqual(sorted(cited - keys), [])

    def test_ai_sections_match_the_generated_map(self):
        cited = re.findall(r"^(\d)\. \*\*([^:*]+):?\*\*", self.text, re.M)
        self.assertEqual([n for n, _ in cited], ["4", "5", "6", "7", "8"])
        for n, title in cited:
            self.assertIn(f"## {n}. {title.strip()} (IA)", self.mapa)
        self.assertIn("(IA)", self.mapa)


class FollowUpTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        write(self.root, "repos/web/package.json", '{"dependencies": {"react": "19"}}')
        write(self.root, "repos/web/src/a.test.ts", "")
        write(self.root, "repos/web/.env.qa", "X=1")
        self.out = self.root / "out"

    def tearDown(self):
        self._tmp.cleanup()

    def run_map(self, *extra):
        code = qa_onboard.main([str(self.root / "repos"), "--out", str(self.out), *extra])
        return code, (self.out / "mapa-qa.md").read_text(encoding="utf-8")

    def test_second_run_compares_with_the_previous_inventory(self):
        code, md = self.run_map()
        self.assertEqual(code, 0)
        self.assertNotIn("Cambios desde el inventario anterior", md)
        write(self.root, "repos/web/tests/e2e/home.spec.ts", "")
        write(self.root, "repos/web/.github/workflows/ci.yml", "steps:\n  - run: npm test\n")
        (self.root / "repos/web/.env.qa").unlink()
        write(self.root, "repos/api/go.mod", "module api\n")
        code, md = self.run_map()
        section = md.split("### Cambios desde el inventario anterior", 1)[1].split("## 3.", 1)[0]
        self.assertIn("**api**: repo nuevo en el inventario.", section)
        self.assertIn("**web**: tests 1 → 2 (e2e +1).", section)
        self.assertIn("**web**: el CI ahora corre `npm test`.", section)
        self.assertIn("resuelto: tiene frontend (React) y ningún test E2E.", section)
        self.assertIn("resuelto: posible secreto versionado (no se leyó): `.env.qa`", section)
        inv = json.loads((self.out / "inventory.json").read_text(encoding="utf-8"))
        self.assertIn("clave", inv["repos"][0]["alertas"][0])

    def test_new_alerts_and_removed_repos(self):
        self.run_map()
        write(self.root, "repos/web/config.yml", "password: Pr0dPassw0rd")
        code, md = self.run_map()
        self.assertIn("alerta nueva: posibles secretos escritos en archivos versionados", md)
        self.assertNotIn("Pr0dPassw0rd", md)
        prev = json.loads((self.out / "inventory.json").read_text(encoding="utf-8"))
        prev["repos"].append({**prev["repos"][0], "nombre": "legacy"})
        (self.root / "viejo.json").write_text(json.dumps(prev), encoding="utf-8")
        _, md = self.run_map("--anterior", str(self.root / "viejo.json"))
        self.assertIn("**legacy**: ya no está en el inventario", md)

    def test_inventory_from_an_older_version_is_accepted(self):
        old = {"generado": "2026-01-01T00:00:00", "repos": [{"nombre": "web", "archivos_de_test": 0, "ci": [], "readme": False}]}
        (self.root / "old.json").write_text(json.dumps(old), encoding="utf-8")
        code, md = self.run_map("--anterior", str(self.root / "old.json"))
        self.assertEqual(code, 0)
        self.assertIn("(2026-01-01)", md)
        self.assertIn("**web**: tests 0 → 1 (unit +1).", md)
        self.assertIn("resuelto: sin archivos de test detectados.", md)

    def test_compare_options(self):
        self.run_map()
        _, md = self.run_map("--sin-comparar")
        self.assertNotIn("Cambios desde", md)
        self.assertEqual(qa_onboard.main([str(self.root / "repos"), "--out", str(self.out), "--anterior", str(self.root / "no.json")]), 2)

    def test_start_commands_use_existing_kit_paths(self):
        kit = Path(qa_onboard.__file__).resolve().parents[2]
        for stack in qa_onboard.STACK_DIRS:
            self.assertTrue((kit / "automation" / "funcional" / stack / ".env.example").exists(), stack)
        for template in set(qa_onboard.COMPONENT_TEMPLATES.values()):
            self.assertTrue((kit / "automation" / "componente" / template).is_dir(), template)
        self.assertTrue((kit / "automation" / "funcional" / "contracts").is_dir())
        self.assertTrue((kit / "sdd" / "extension.yml").exists())
        self.assertTrue((kit / "manual" / "scripts" / "qa_manual.py").exists())
        _, md = self.run_map()
        cmds = md.split("### Para arrancar (comandos del kit)", 1)[1]
        self.assertIn('specify extension add --dev "$QA_KIT_HOME/sdd"', cmds)
        self.assertIn("qa_manual.py\" new US1", cmds)
        # sin tests: se copia el stack con contracts/ al lado
        bare = {"nombre": "web", "ruta": "/r/web", "lenguajes": {"TypeScript": 5}}
        text = "\n".join(qa_onboard.start_commands([bare]))
        self.assertIn('cp -r "$QA_KIT_HOME/automation/funcional/typescript-playwright" "/r/web/qa/typescript-playwright"', text)
        self.assertIn("/r/web/qa/contracts", text)
        self.assertIn('config --root "/r/web" --init --stack funcional/typescript-playwright --dir "qa/typescript-playwright"', text)
        for template in set(qa_onboard.COMPONENT_TEMPLATES.values()):
            self.assertTrue((kit / "automation" / "componente" / template / "README.md").exists(), template)
        self.assertLess(md.index("## 7. Plan inicial"), md.index("### Para arrancar"))
        self.assertLess(md.index("### Para arrancar"), md.index("## 8. Preguntas"))

    def test_start_commands_per_project_and_unknown_stack(self):
        repo = {"nombre": "mono", "ruta": "/r/mono", "lenguajes": {"Go": 3}, "frameworks_test": [], "proyectos": [
            {"carpeta": "apps/web", "stack_sugerido": "typescript-playwright"},
            {"carpeta": "svc/api", "stack_sugerido": "a definir"}]}
        text = "\n".join(qa_onboard.start_commands([repo]))
        self.assertIn("**mono/apps/web** · stack `typescript-playwright`", text)
        self.assertIn('"/r/mono/apps/web/qa/typescript-playwright"', text)
        self.assertIn("**mono/svc/api** · stack `a definir`", text)
        self.assertIn("# stack a definir", text)


class ExistingAutomationTests(unittest.TestCase):
    """¿El repo ya tiene automatización? Entonces no se sugiere copiar un stack del kit."""

    @staticmethod
    def repo(name, tests=0, app=("express",), langs=None, junit="no detectado", **kw):
        return {"nombre": name, "ruta": f"/r/{name}", "lenguajes": langs or {"TypeScript": 10}, "frameworks_app": list(app),
                "frameworks_test": ["Playwright"] if tests else [], "archivos_de_test": tests,
                "tests_por_capa": {"unit": 0, "api": 0, "e2e": tests}, "reporte_junit": {"estado": junit, "donde": []}, **kw}

    def test_existing_tests_are_used_and_no_stack_is_copied(self):
        r = self.repo("web", tests=12, junit="configurado", app=("Express",))
        text = "\n".join(qa_onboard.start_commands([r]))
        self.assertIn("**web** · automatización existente", text)
        self.assertIn("los casos nuevos van ahí", text)
        self.assertNotIn("cp -r", text)
        self.assertIn('--init --dir "<carpeta del proyecto de tests>"', text)
        self.assertIn('automation/componente/node-test', text)  # app Express sin tests de componente
        mobile = {"nombre": "app", "ruta": "/r/app", "lenguajes": {"TypeScript": 9}, "frameworks_app": ["React Native"]}
        self.assertIn('automation/funcional/mobile-appium', "\n".join(qa_onboard.start_commands([mobile])))
        self.assertTrue((Path(qa_onboard.__file__).resolve().parents[2] / "automation" / "funcional" / "mobile-appium").is_dir())
        section = "\n".join(qa_onboard.automation_section([r]))
        self.assertIn("| web | tiene automatización (12 archivos de test; Playwright) | configurado | usar ese proyecto", section)

    def test_without_tests_the_stack_is_copied(self):
        section = "\n".join(qa_onboard.automation_section([self.repo("api")]))
        self.assertIn("| api | sin automatización | — | copiar el stack `typescript-playwright`", section)

    def test_separate_test_repo_is_pointed_out(self):
        app = self.repo("reservas")
        e2e = self.repo("reservas-e2e", tests=40, app=(), langs={"TypeScript": 45})
        self.assertEqual(qa_onboard.test_repos([app, e2e]), ["reservas-e2e"])
        section = "\n".join(qa_onboard.automation_section([app, e2e]))
        self.assertIn("| reservas | sin tests propios | — | si sus tests viven en `reservas-e2e`, usar ese repo", section)
        self.assertIn("Repos que son solo de tests: `reservas-e2e`", section)
        text = "\n".join(qa_onboard.start_commands([app, e2e]))
        self.assertIn("# si los tests de este repo viven en un repo de tests aparte", text)

    def test_tests_without_junit_report_raise_an_alert(self):
        keys = [k for k, _ in qa_onboard.repo_alerts(self.repo("web", tests=3))]
        self.assertIn("sin-reporte-junit", keys)
        keys = [k for k, _ in qa_onboard.repo_alerts(self.repo("web", tests=3, junit="configurado"))]
        self.assertNotIn("sin-reporte-junit", keys)

    def test_junit_report_detection(self):
        self.assertEqual(qa_onboard.junit_report(["playwright.config.ts"], [], [])["estado"], "configurado")
        self.assertEqual(qa_onboard.junit_report([], ["JUnit 5"], [])["estado"], "por defecto (Maven/Gradle)")
        self.assertEqual(qa_onboard.junit_report([], [], ["mvnw -B verify"])["estado"], "por defecto (Maven/Gradle)")
        self.assertEqual(qa_onboard.junit_report([], ["Jest"], ["npm test"])["estado"], "no detectado")
        self.assertTrue(qa_onboard.REPORT_HINT.search('reporter: [["junit", { outputFile: "r.xml" }]]'))
        self.assertTrue(qa_onboard.REPORT_HINT.search("dotnet test --logger trx"))


class ComponentLayerTests(unittest.TestCase):
    """Componente: el servicio o el componente de UI levantado dentro del test, con dependencias simuladas."""

    def test_component_by_folder_and_content(self):
        L = qa_onboard.test_layer
        self.assertEqual(L("tests/component/orders.test.ts", ""), "component")
        self.assertEqual(L("Shop.Tests/Componentes/OrdersTests.cs", ""), "component")
        self.assertEqual(L("Shop.Tests/OrdersEndpointTests.cs", "class X : IClassFixture<WebApplicationFactory<Program>>"), "component")
        self.assertEqual(L("src/test/java/x/OrdersControllerTest.java", "@WebMvcTest(OrdersController.class) MockMvc mvc;"), "component")
        self.assertEqual(L("test/orders.test.js", "const request = require('supertest'); request(app).post('/orders')"), "component")
        self.assertEqual(L("src/Login.test.tsx", "import { render } from '@testing-library/react'"), "component")
        self.assertEqual(L("tests/orders.spec.ts", "await request.post('/api/orders')"), "api")  # contra el entorno desplegado

    def test_old_inventory_gets_component(self):
        old = {"nombre": "x", "tests_por_capa": {"unit": 1, "api": 2, "e2e": 3, "perf": 0}}
        self.assertEqual(qa_onboard.normalize(old)["tests_por_capa"]["component"], 0)


class MoreToolsTests(unittest.TestCase):
    """Postman, JMeter, Gatling, Appium y Katalon, y la capa perf."""

    def test_perf_layer_by_folder_file_and_content(self):
        L = qa_onboard.test_layer
        self.assertEqual(L("perf/checkout.js", ""), "perf")
        self.assertEqual(L("tests/load-tests/login.test.js", ""), "perf")
        self.assertEqual(L("tests/smoke.test.js", "import http from 'k6/http'"), "perf")
        self.assertEqual(L("locustfile_test.py", "from locust import HttpUser"), "perf")
        self.assertEqual(L("plans/Checkout.jmx", ""), "perf")
        self.assertEqual(L("src/test/scala/CheckoutSimulation.scala", ""), "perf")
        self.assertEqual(L("collections/Orders.postman_collection.json", ""), "api")
        self.assertEqual(L("tests/login.spec.ts", "const driver = await remote({ capabilities: { 'appium:app': x } })"), "e2e")
        self.assertEqual(L("upload/files.test.ts", ""), "unit")  # 'upload' no es 'load'

    def test_tools_detected_by_files_and_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "pom.xml", "<project><dependencies><dependency><groupId>io.appium</groupId>"
                                   "<artifactId>java-client</artifactId></dependency></dependencies></project>")
            write(root, "src/test/java/app/LoginTest.java", "AppiumDriver driver;")
            write(root, "postman/Orders.postman_collection.json", '{"info": {}}')
            write(root, "jmeter/Checkout.jmx", "<jmeterTestPlan/>")
            write(root, "src/test/scala/CheckoutSimulation.scala", "class CheckoutSimulation extends Simulation")
            write(root, "katalon/Shop.prj", "<Project><name>Shop</name><!-- Katalon Studio --></Project>")
            write(root, "katalon/Test Cases/Login.tc", "<TestCaseEntity/>")
            r = qa_onboard.scan_repo(root, 90)
        for tool in ("Appium", "Postman", "JMeter", "Gatling", "Katalon"):
            self.assertIn(tool, r["frameworks_test"], tool)
        self.assertEqual(r["tests_por_capa"], {"unit": 0, "component": 0, "api": 1, "e2e": 2, "perf": 2})
        self.assertEqual(r["archivos_de_test"], 5)

    def test_k6_script_in_a_perf_folder_counts_as_perf_test(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "tests/perf/checkout.js", "import http from 'k6/http';\nexport default function () {}")
            write(root, "src/app.js", "import http from 'k6/http'")  # fuera de una carpeta de perf: no es un test
            write(root, "tests/perf/lib/api.js", "import http from 'k6/http';\nexport function login() {}")  # librería, no script
            r = qa_onboard.scan_repo(root, 90)
        self.assertIn("k6", r["frameworks_test"])
        self.assertEqual(r["archivos_de_test"], 1)
        self.assertEqual(r["tests_por_capa"]["perf"], 1)

    def test_repo_with_only_postman_is_not_without_automation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for n in range(3):
                write(root, f"collections/Api{n}.postman_collection.json", "{}")
            r = qa_onboard.scan_repo(root, 90)
        situation, todo = qa_onboard.automation_plan(r, qa_onboard.suggest_stack(r), [])
        self.assertTrue(situation.startswith("tiene automatización (3 archivos de test; Postman)"), situation)
        self.assertIn("usar ese proyecto", todo)

    def test_old_inventory_without_perf_is_completed(self):
        old = {"nombre": "x", "tests_por_capa": {"unit": 1, "api": 2, "e2e": 3}}
        self.assertEqual(qa_onboard.normalize(old)["tests_por_capa"], {"unit": 1, "component": 0, "api": 2, "e2e": 3, "perf": 0})


if __name__ == "__main__":
    unittest.main()
