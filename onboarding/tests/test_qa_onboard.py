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


if __name__ == "__main__":
    unittest.main()
