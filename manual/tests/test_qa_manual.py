"""Tests de qa_manual.py. Ejecutar desde la raíz del kit:  python -m unittest discover -s manual/tests"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qa_manual  # noqa: E402

KIT = Path(__file__).resolve().parents[2]
SDD_EXAMPLE = KIT / "sdd" / "examples" / "001-demo" / "qa"

CASOS = """\
| ID | Caso | Capa | Prioridad | Precondiciones | Pasos | Resultado esperado |
|---|---|---|---|---|---|---|
| US1-S01 | uno | api | Alta | - | 1. a | ok |
| US1-S02 | dos | e2e | Media | - | 1. b | ok |
"""


def codes(issues):
    return sorted(i.code for i in issues)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.story = qa_manual.cmd_new("US1", "Demo", self.root, None, False)
        (self.story / "02-casos.md").write_text(CASOS, encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def runs(self, *rows):
        head = "| Fecha | ID | Resultado | Entorno | Evidencia | Bug | Notas |\n|---|---|---|---|---|---|---|\n"
        (self.story / "03-ejecucion.md").write_text(head + "\n".join(rows) + "\n", encoding="utf-8")

    def bugs(self, *rows):
        head = "| Bug | ID escenario | Título | Severidad | Estado | Enlace |\n|---|---|---|---|---|---|\n"
        (self.story / "04-bugs.md").write_text(head + "\n".join(rows) + "\n", encoding="utf-8")


class NewTests(unittest.TestCase):
    def test_new_creates_five_parts_and_slug(self):
        with tempfile.TemporaryDirectory() as tmp:
            story = qa_manual.cmd_new("us12", "Login con 2FA ñandú", Path(tmp), None, False)
            self.assertEqual(story.name, "US12-login-con-2fa-nandu")
            for name in qa_manual.FILES:
                self.assertTrue((story / name).exists(), name)
            self.assertTrue((story / "evidencia").is_dir())
            # una historia nueva sin casos reales no tiene errores, solo el aviso de que faltan casos
            self.assertEqual(codes(qa_manual.cmd_check(story)), ["M007"])

    def test_new_refuses_to_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            qa_manual.cmd_new("US1", "x", Path(tmp), None, False)
            with self.assertRaises(SystemExit):
                qa_manual.cmd_new("US1", "x", Path(tmp), None, False)

    def test_new_from_sdd_features(self):
        with tempfile.TemporaryDirectory() as tmp:
            story = qa_manual.cmd_new("US1", "Demo", Path(tmp), SDD_EXAMPLE, False)
            cases = qa_manual.read_table(story / "02-casos.md", ("id", "capa"))
            self.assertEqual([c["id"] for c in cases], ["US1-S01", "US1-S02", "US1-S03", "US1-S04", "US1-S05"])
            self.assertEqual([c["capa"] for c in cases], ["api", "api", "e2e", "e2e", "api"])
            self.assertEqual(cases[0]["prioridad"], "Alta")  # tomado de strategy.md
            self.assertEqual(qa_manual.cmd_check(story), [])


class CheckTests(Base):
    def test_valid(self):
        self.runs("| 2026-01-01 | US1-S01 | Pasa | qa | - | | |")
        self.assertEqual(qa_manual.cmd_check(self.story), [])

    def test_bad_layer_and_duplicate(self):
        text = CASOS.replace("| e2e |", "| api, e2e |") + "| US1-S01 | otra vez | api | Alta | - | - | ok |\n"
        (self.story / "02-casos.md").write_text(text, encoding="utf-8")
        found = codes(qa_manual.cmd_check(self.story))
        self.assertIn("M002", found)
        self.assertIn("M004", found)

    def test_execution_and_bug_references(self):
        self.runs("| 2026-01-01 | US1-S09 | Pasa | qa | - | | |",
                  "| 2026-01-01 | US1-S01 | Falla | qa | - | | |",
                  "| 2026-01-01 | US1-S02 | Raro | qa | - | BUG-9 | |")
        self.bugs("| BUG-1 | US1-S07 | x | Alta | Abierto | - |")
        found = codes(qa_manual.cmd_check(self.story))
        for code in ("M010", "M012", "M011", "M013", "M020"):
            self.assertIn(code, found)


class ReportTests(Base):
    def test_apto(self):
        self.runs("| d | US1-S01 | Pasa | qa | | | |", "| d | US1-S02 | Pasa | qa | | | |")
        m = qa_manual.cmd_report(self.story)
        self.assertEqual(m["veredicto_sugerido"], "APTO")
        self.assertEqual(m["pasa_pct"], 100.0)
        self.assertIn("**APTO**", (self.story / "05-reporte.md").read_text(encoding="utf-8"))

    def test_last_run_wins(self):
        self.runs("| d | US1-S01 | Falla | qa | | BUG-1 | |", "| d | US1-S01 | Pasa | qa | | | re-test |",
                  "| d | US1-S02 | Pasa | qa | | | |")
        self.bugs("| BUG-1 | US1-S01 | x | Alta | Verificado | - |")
        self.assertEqual(qa_manual.metrics(self.story)["veredicto_sugerido"], "APTO")

    def test_open_high_bug_is_no_apto(self):
        self.runs("| d | US1-S01 | Pasa | qa | | | |", "| d | US1-S02 | Falla | qa | | BUG-1 | |")
        self.bugs("| BUG-1 | US1-S02 | x | Alta | Abierto | - |")
        self.assertEqual(qa_manual.metrics(self.story)["veredicto_sugerido"], "NO APTO")

    def test_pending_is_con_riesgos(self):
        self.runs("| d | US1-S01 | Pasa | qa | | | |")
        m = qa_manual.metrics(self.story)
        self.assertEqual(m["veredicto_sugerido"], "APTO CON RIESGOS")
        self.assertEqual(m["ejecucion_pct"], 50.0)

    def test_report_is_idempotent(self):
        self.runs("| d | US1-S01 | Pasa | qa | | | |")
        qa_manual.cmd_report(self.story)
        qa_manual.cmd_report(self.story)
        text = (self.story / "05-reporte.md").read_text(encoding="utf-8")
        self.assertEqual(text.count(qa_manual.MARK_START), 1)
        self.assertIn("## Veredicto final", text)


if __name__ == "__main__":
    unittest.main()
