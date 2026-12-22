"""Tests de qa_check.py. Ejecutar desde la raíz del kit:  python -m unittest discover -s sdd/tests"""

import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qa_check  # noqa: E402

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "001-demo"

STRATEGY = """\
# Test Strategy

## Matriz de escenarios

| ID | Escenario | Capa | Requisitos | Prioridad |
|---|---|---|---|---|
| US1-S01 | uno | api | FR-001 | Alta |
| US1-S02 | dos | e2e | FR-002 | Media |
"""

FEATURE_OK = """\
# language: es
Característica: demo

  @US1-S01 @api @FR-001
  Escenario: uno
    Dado algo

  @US1-S02 @e2e @FR-002
  Escenario: dos
    Dado algo
"""

SPEC = "### User Story 1 - Demo (Priority: P1)\n\n- **FR-001**: uno\n- **FR-002**: dos\n"


def codes(issues):
    return sorted(i.code for i in issues)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.qa = self.root / "qa"
        (self.qa / "features").mkdir(parents=True)
        self.spec = self.root / "spec.md"
        self.spec.write_text(SPEC, encoding="utf-8")
        (self.qa / "strategy.md").write_text(STRATEGY, encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def strategy_row(self, sid, new_row):
        path = self.qa / "strategy.md"
        lines = [new_row if l.startswith(f"| {sid} ") else l for l in path.read_text(encoding="utf-8").splitlines()]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def feature(self, text, name="a.feature"):
        (self.qa / "features" / name).write_text(textwrap.dedent(text), encoding="utf-8")


class LintTests(Base):
    def test_valid_story_passes(self):
        self.feature(FEATURE_OK)
        _, issues = qa_check.lint(self.qa, self.spec)
        self.assertEqual(codes(issues), [])

    def test_bundled_example_passes(self):
        _, issues = qa_check.lint(EXAMPLE / "qa", EXAMPLE / "spec.md")
        self.assertEqual(codes(issues), [])

    def test_missing_id(self):
        self.feature(FEATURE_OK.replace("@US1-S02 ", ""))
        _, issues = qa_check.lint(self.qa, self.spec)
        self.assertIn("E002", codes(issues))
        self.assertIn("E013", codes(issues))  # US1-S02 quedó en la Strategy sin escenario

    def test_invalid_id_format(self):
        self.feature(FEATURE_OK.replace("@US1-S02", "@US1-S2"))
        self.assertIn("E001", codes(qa_check.lint(self.qa, self.spec)[1]))

    def test_duplicate_id(self):
        self.feature(FEATURE_OK)
        self.feature(FEATURE_OK, name="b.feature")
        self.assertIn("E006", codes(qa_check.lint(self.qa, self.spec)[1]))

    def test_two_layers(self):
        self.feature(FEATURE_OK.replace("@US1-S01 @api", "@US1-S01 @api @e2e"))
        self.assertIn("E005", codes(qa_check.lint(self.qa, self.spec)[1]))

    def test_layer_inherited_from_feature(self):
        self.feature("""\
            @api
            Feature: demo
              @US1-S01 @FR-001
              Scenario: uno
                Given algo
              @US1-S02 @e2e @FR-002
              Scenario: dos
                Given algo
            """)
        self.assertIn("E005", codes(qa_check.lint(self.qa, self.spec)[1]))  # @api heredado + @e2e

    def test_layer_mismatch_with_strategy(self):
        self.feature(FEATURE_OK.replace("@US1-S01 @api", "@US1-S01 @unit"))
        self.assertIn("E012", codes(qa_check.lint(self.qa, self.spec)[1]))

    def test_id_not_in_strategy(self):
        self.feature(FEATURE_OK + "\n  @US1-S03 @api @FR-001\n  Escenario: tres\n    Dado algo\n")
        self.assertIn("E011", codes(qa_check.lint(self.qa, self.spec)[1]))

    def test_uncovered_requirement(self):
        self.spec.write_text(SPEC + "- **FR-003**: tres\n", encoding="utf-8")
        self.feature(FEATURE_OK)
        self.assertIn("E020", codes(qa_check.lint(self.qa, self.spec)[1]))

    def test_unknown_requirement_tag(self):
        self.feature(FEATURE_OK.replace("@US1-S01 @api @FR-001", "@US1-S01 @api @FR-001 @FR-099"))
        self.strategy_row("US1-S01", "| US1-S01 | uno | api | FR-001, FR-099 | Alta |")
        self.assertEqual(codes(qa_check.lint(self.qa, self.spec)[1]), ["E021"])

    def test_requirements_differ_from_strategy(self):
        self.feature(FEATURE_OK.replace("@US1-S02 @e2e @FR-002", "@US1-S02 @e2e @FR-001"))
        # FR-002 solo figura en la Matriz: no cuenta como cubierto
        self.assertEqual(codes(qa_check.lint(self.qa, self.spec)[1]), ["E020", "E022"])

    def test_invalid_priority(self):
        self.feature(FEATURE_OK)
        self.strategy_row("US1-S02", "| US1-S02 | dos | e2e | FR-002 | Urgente |")
        self.assertEqual(codes(qa_check.lint(self.qa, self.spec)[1]), ["E014"])

    def test_missing_priority_column(self):
        self.feature(FEATURE_OK)
        (self.qa / "strategy.md").write_text(
            "| ID | Escenario | Capa | Requisitos |\n|---|---|---|---|\n"
            "| US1-S01 | uno | api | FR-001 |\n| US1-S02 | dos | e2e | FR-002 |\n", encoding="utf-8")
        self.assertEqual(codes(qa_check.lint(self.qa, self.spec)[1]), ["E014"])

    def test_story_not_in_spec(self):
        self.spec.write_text(SPEC.replace("User Story 1", "User Story 2"), encoding="utf-8")
        self.feature(FEATURE_OK)
        self.assertEqual(codes(qa_check.lint(self.qa, self.spec)[1]), ["E015", "E015"])

    def test_spec_without_stories_warns(self):
        self.spec.write_text("- **FR-001**: uno\n- **FR-002**: dos\n", encoding="utf-8")
        self.feature(FEATURE_OK)
        self.assertEqual(codes(qa_check.lint(self.qa, self.spec)[1]), ["W021"])

    def test_template_placeholders_left(self):
        self.feature(FEATURE_OK)
        with open(self.qa / "strategy.md", "a", encoding="utf-8") as f:
            f.write("\n- **Entornos:** <dónde se prueba; URLs por variables de entorno>\n- Header: Bearer <token>\n")
        issues = qa_check.lint(self.qa, self.spec)[1]
        self.assertEqual(codes(issues), ["E016"])
        self.assertNotIn("<token>", issues[0].message)  # solo marca textos de la plantilla

    def test_outline_examples_tags_do_not_add_scenarios(self):
        self.feature("""\
            Feature: demo
              @US1-S01 @api @FR-001
              Scenario Outline: uno <x>
                Given <x>
                @smoke
                Examples:
                  | x |
                  | 1 |
              @US1-S02 @e2e @FR-002
              Scenario: dos
                Given algo
            """)
        scenarios, issues = qa_check.lint(self.qa, self.spec)
        self.assertEqual(len(scenarios), 2)
        self.assertEqual(codes(issues), [])


class VerifyTests(Base):
    def setUp(self):
        super().setUp()
        self.feature(FEATURE_OK)
        self.tests = self.root / "tests"
        (self.tests / "api").mkdir(parents=True)
        (self.tests / "api" / "a.spec.ts").write_text(
            "// US1-S02 en un comentario no cuenta\ntest('@US1-S01 uno', () => {});\n", encoding="utf-8")

    def write(self, name, text):
        p = self.root / name
        p.write_text(textwrap.dedent(text), encoding="utf-8")
        return p

    def test_junit_pass_and_missing(self):
        junit = self.write("junit.xml", """\
            <testsuites><testsuite name="s">
              <testcase name="@US1-S01 uno" classname="x"/>
            </testsuite></testsuites>""")
        rows, _ = qa_check.verify(self.qa, [self.tests], [junit])
        estado = {r["id"]: r["estado"] for r in rows}
        self.assertEqual(estado, {"US1-S01": "OK", "US1-S02": "SIN AUTOMATIZAR"})

    def test_junit_failure_and_property(self):
        junit = self.write("junit.xml", """\
            <testsuite>
              <testcase name="test_uno"><properties><property name="scenario" value="US1-S01"/></properties>
                <failure message="boom"/></testcase>
            </testsuite>""")
        rows, _ = qa_check.verify(self.qa, [self.tests], [junit])
        self.assertEqual({r["id"]: r["estado"] for r in rows}["US1-S01"], "FALLA")

    def test_trx(self):
        trx = self.write("r.trx", """\
            <TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010"><Results>
              <UnitTestResult testName="@US1-S02 dos" outcome="Passed"/>
            </Results></TestRun>""")
        rows, _ = qa_check.verify(self.qa, [], [trx])
        self.assertEqual({r["id"]: r["estado"] for r in rows}["US1-S02"], "OK")

    def test_layer_folder_mismatch_warning(self):
        (self.tests / "api" / "b.spec.ts").write_text("test('@US1-S02 dos', () => {});\n", encoding="utf-8")
        _, issues = qa_check.verify(self.qa, [self.tests], [])
        self.assertIn("W031", codes(issues))

    def test_orphan_id_in_tests(self):
        (self.tests / "api" / "c.spec.ts").write_text("test('@US9-S99 otro', () => {});\n", encoding="utf-8")
        _, issues = qa_check.verify(self.qa, [self.tests], [])
        self.assertIn("W030", codes(issues))

    def test_cli_strict_exit_code(self):
        self.assertEqual(qa_check.main(["verify", "--qa-dir", str(self.qa), "--tests", str(self.tests)]), 0)
        self.assertEqual(qa_check.main(["verify", "--qa-dir", str(self.qa), "--tests", str(self.tests), "--strict"]), 1)


if __name__ == "__main__":
    unittest.main()
