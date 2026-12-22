"""Tests de qa_onboard.py. Ejecutar desde la raíz del kit:  python -m unittest discover -s onboarding/tests"""

import json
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
        self.assertIn("posibles secretos versionados", md)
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
        self.assertEqual(r["tests_por_capa"], {"unit": 1, "api": 1, "e2e": 1})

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


if __name__ == "__main__":
    unittest.main()
