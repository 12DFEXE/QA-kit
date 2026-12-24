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


class PerfLayerTests(VerifyTests):
    """La capa perf: umbral obligatorio (E023) y verify filtrado por capas."""

    def add_perf(self, title, steps="    Cuando 20 usuarios consultan durante 30 s\n    Entonces el p95 es menor a 500 ms\n"):
        path = self.qa / "strategy.md"
        path.write_text(path.read_text(encoding="utf-8") + f"| US1-S03 | {title} | perf | FR-001 | Media |\n", encoding="utf-8")
        self.feature(f"# language: es\nCaracterística: perf\n\n  @US1-S03 @perf @FR-001\n  Escenario: {title}\n{steps}", name="perf.feature")

    def test_perf_with_threshold_passes_lint(self):
        self.add_perf("consultar con carga")
        self.assertEqual(codes(qa_check.lint(self.qa, self.spec)[1]), [])

    def test_perf_without_threshold_is_E023(self):
        self.add_perf("consultar rápido", steps="    Cuando muchos usuarios consultan\n    Entonces responde rápido\n")
        self.assertEqual(codes(qa_check.lint(self.qa, self.spec)[1]), ["E023"])

    def test_threshold_in_matrix_title_is_enough(self):
        self.add_perf("p95 < 2 s con 50 usuarios", steps="    Cuando consultan\n    Entonces cumple el umbral\n")
        self.assertEqual(codes(qa_check.lint(self.qa, self.spec)[1]), [])

    def test_verify_by_layers(self):
        self.add_perf("consultar con carga")
        junit = self.write("perf.xml", """\
            <testsuite><testcase name="@US1-S03 carga"><properties><property name="scenario" value="US1-S03"/></properties></testcase></testsuite>""")
        rows, issues = qa_check.verify(self.qa, [], [junit], layers=["perf"])
        self.assertEqual([(r["id"], r["estado"]) for r in rows], [("US1-S03", "OK")])
        self.assertEqual(codes(issues), [])  # los IDs de otras capas no son desconocidos
        rows, _ = qa_check.verify(self.qa, [self.tests], [], layers=["unit", "api", "e2e"])
        self.assertNotIn("US1-S03", {r["id"] for r in rows})
        self.assertEqual(qa_check.main(["verify", "--qa-dir", str(self.qa), "--results", str(junit), "--capas", "perf", "--strict"]), 0)
        self.assertEqual(qa_check.main(["verify", "--qa-dir", str(self.qa), "--results", str(junit), "--strict"]), 1)

    def test_steps_do_not_leak_between_scenarios(self):
        self.add_perf("consultar")  # el umbral está en sus pasos
        scs = {s.id: s for s in qa_check.load_scenarios(self.qa)}
        self.assertIn("500 ms", scs["US1-S03"].steps)
        self.assertNotIn("500 ms", scs["US1-S01"].steps)


class ReviewTests(unittest.TestCase):
    def review(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "spec.md"
            spec.write_text(textwrap.dedent(text), encoding="utf-8")
            return qa_check.review(spec)

    def test_clean_spec(self):
        issues = self.review("""\
            ### User Story 1 - Demo
            1. **Dado** algo, **cuando** pasa, **entonces** se ve.
            ## Requisitos
            - **FR-001**: El sistema DEBE responder 200.
            ### Casos borde
            - vacío
            """)
        self.assertEqual(codes(issues), [])

    def test_findings(self):
        issues = self.review("""\
            ### User Story 1 - Sin criterios
            Texto.
            ### User Story 2 - Con criterios
            1. **Given** x, **When** y, **Then** responde rápido.
            ## Requisitos
            - **FR-001**: El sistema DEBE ser intuitivo y/o fácil.
            - **FR-002**: El sistema DEBERÍA guardar el historial.
            - **FR-003**: System MUST use [NEEDS CLARIFICATION: auth method]
            - **FR-004**: El listado muestra varios resultados.
            """)
        self.assertEqual(codes(issues), ["R001", "R002", "R002", "R002", "R003", "R004", "R004", "R006"])
        r003 = [i for i in issues if i.code == "R003"][0]
        self.assertIn("User Story 1", r003.message)
        self.assertIn("y/o", next(i.message for i in issues if i.code == "R002" and "FR-001" in i.message))

    def test_bundled_example_only_lacks_edge_cases(self):
        self.assertEqual(codes(qa_check.review(EXAMPLE / "spec.md")), ["R006"])


class TasksTests(Base):
    def setUp(self):
        super().setUp()
        self.feature(FEATURE_OK + "\n  @US1-S03 @api @manual @FR-001\n  Escenario: tres\n    Dado algo\n")
        (self.qa / "strategy.md").write_text(STRATEGY + "| US1-S03 | tres | api | FR-001 | Baja |\n", encoding="utf-8")
        self.tasks = self.root / "tasks.md"
        self.tasks.write_text("# Tasks\n\n- [ ] T001 Setup\n- [ ] T0002 [US1] Test de US1-S01\n", encoding="utf-8")

    def test_new_tasks_skip_existing_and_continue_numbering(self):
        new, block = qa_check.qa_tasks(self.qa, self.tasks)
        self.assertEqual(len(new), 3)  # S02, S03 (manual) y verificar
        self.assertTrue(new[0].startswith("- [ ] T0003 [US1] Automatizar @US1-S02 (e2e)"))
        self.assertIn("Ejecutar a mano @US1-S03", new[1])
        self.assertIn("`speckit.qa.verify`", new[2])
        self.assertIn(qa_check.QA_TASKS_HEADING, block)

    def test_cli_write_is_idempotent(self):
        args = ["tasks", "--qa-dir", str(self.qa), "--tasks-file", str(self.tasks), "--write"]
        self.assertEqual(qa_check.main(args), 0)
        first = self.tasks.read_text(encoding="utf-8")
        self.assertIn("speckit.qa.verify", first)
        self.assertEqual(qa_check.main(args), 0)
        self.assertEqual(self.tasks.read_text(encoding="utf-8"), first)
        self.assertEqual(first.count(qa_check.QA_TASKS_HEADING), 1)


class ReportTests(VerifyTests):
    def junit(self, cases):
        body = "".join(f'<testcase name="@{sid} x">{"<failure/>" if failed else ""}</testcase>' for sid, failed in cases)
        return self.write("junit.xml", f"<testsuite>{body}</testsuite>")

    def bugs(self, rows):
        text = "| Bug | ID escenario | Título | Severidad | Estado | Enlace |\n|---|---|---|---|---|---|\n"
        text += "".join(f"| BUG-{n} | US1-S01 | t | {sev} | {est} | - |\n" for n, (sev, est) in enumerate(rows, 1))
        return self.write("bugs.md", text)

    def verdict(self, cases, bugs=()):
        return qa_check.report(self.qa, [], [self.junit(cases)], [self.bugs(bugs)])["veredicto_sugerido"]

    def test_all_pass(self):
        self.assertEqual(self.verdict([("US1-S01", False), ("US1-S02", False)]), "APTO")

    def test_high_priority_failure(self):
        self.assertEqual(self.verdict([("US1-S01", True), ("US1-S02", False)]), "NO APTO")

    def test_medium_failure_or_missing_result_is_risk(self):
        self.assertEqual(self.verdict([("US1-S01", False), ("US1-S02", True)]), "APTO CON RIESGOS")
        self.assertEqual(self.verdict([("US1-S01", False)]), "APTO CON RIESGOS")

    def test_open_high_bug_blocks_closed_does_not(self):
        ok = [("US1-S01", False), ("US1-S02", False)]
        self.assertEqual(self.verdict(ok, [("Alta", "Abierto")]), "NO APTO")
        self.assertEqual(self.verdict(ok, [("Alta", "Cerrado")]), "APTO")
        self.assertEqual(self.verdict(ok, [("Baja", "Resuelto")]), "APTO CON RIESGOS")

    def test_cli_exit_codes_and_exit_criteria(self):
        (self.qa / "strategy.md").write_text(STRATEGY + "\n## Criterios de salida\n\n- Altas en OK.\n", encoding="utf-8")
        ok = self.junit([("US1-S01", False)])
        base = ["report", "--qa-dir", str(self.qa), "--results", str(ok)]
        self.assertEqual(qa_check.main(base), 0)                 # APTO CON RIESGOS
        self.assertEqual(qa_check.main(base + ["--strict"]), 1)
        self.assertEqual(qa_check.report(self.qa, [], [ok], [])["criterios_de_salida"], ["Altas en OK."])


class ManualAndTraceTests(VerifyTests):
    RUNS_HEADER = "| Fecha | ID | Resultado | Entorno | Evidencia | Bug | Notas |\n|---|---|---|---|---|---|---|\n"

    def story(self, runs, bugs=None, name="US1-demo"):
        folder = self.root / "manual" / name
        folder.mkdir(parents=True)
        (folder / "03-ejecucion.md").write_text(
            self.RUNS_HEADER + "".join(f"| 2026-01-01 | {sid} | {res} | qa | - | | |\n" for sid, res in runs), encoding="utf-8")
        if bugs is not None:
            (folder / "04-bugs.md").write_text(
                "| Bug | ID escenario | Título | Severidad | Estado | Enlace |\n|---|---|---|---|---|---|\n"
                + "".join(f"| BUG-{n} | US1-S01 | t | {sev} | {est} | - |\n" for n, (sev, est) in enumerate(bugs, 1)),
                encoding="utf-8")
        return folder

    def junit(self, cases):
        body = "".join(f'<testcase name="@{sid} x">{extra}</testcase>' for sid, extra in cases)
        return self.write("junit.xml", f"<testsuite>{body}</testsuite>")

    def states(self, results, manual):
        rows, _ = qa_check.verify(self.qa, [], results, manual)
        return {r["id"]: (r["estado"], r["fuente"]) for r in rows}

    def test_last_manual_run_counts_when_no_automated_result(self):
        story = self.story([("US1-S02", "Falla"), ("US1-S02", "Pasa"), ("US1-S01", "No ejecutado")])
        self.assertEqual(self.states([], [story]), {"US1-S01": ("SIN AUTOMATIZAR", "-"), "US1-S02": ("OK", "manual")})

    def test_automated_result_wins_unless_skipped(self):
        story = self.story([("US1-S01", "Pasa"), ("US1-S02", "Pasa")])
        junit = self.junit([("US1-S01", "<failure/>"), ("US1-S02", "<skipped/>")])
        self.assertEqual(self.states([junit], [story]), {"US1-S01": ("FALLA", "automático"), "US1-S02": ("OK", "manual")})

    def test_blocked_and_folder_discovery(self):
        self.story([("US1-S01", "Bloqueado")])
        manual_root = self.root / "manual"  # carpeta con varias historias
        self.assertEqual(self.states([], [manual_root])["US1-S01"], ("BLOQUEADO", "manual"))
        args = ["verify", "--qa-dir", str(self.qa), "--manual", str(manual_root)]
        self.assertEqual(qa_check.main(args), 0)
        self.assertEqual(qa_check.main(args + ["--strict"]), 1)

    def test_manual_run_of_unknown_scenario_warns(self):
        story = self.story([("US9-S01", "Pasa")])
        _, issues = qa_check.verify(self.qa, [], [], [story])
        self.assertIn("W033", codes(issues))

    def test_report_uses_manual_runs_and_bugs(self):
        ok = self.story([("US1-S01", "Pasa"), ("US1-S02", "Pasa")], bugs=[("Alta", "Abierto")])
        self.assertEqual(qa_check.report(self.qa, [], [], [], [ok])["veredicto_sugerido"], "NO APTO")
        closed = self.story([("US1-S01", "Pasa"), ("US1-S02", "Pasa")], bugs=[("Alta", "Verificado")], name="US1-b")
        self.assertEqual(qa_check.report(self.qa, [], [], [], [closed])["veredicto_sugerido"], "APTO")

    def test_blocked_high_priority_is_not_apt(self):
        story = self.story([("US1-S01", "Bloqueado"), ("US1-S02", "Pasa")])
        self.assertEqual(qa_check.report(self.qa, [], [], [], [story])["veredicto_sugerido"], "NO APTO")

    def test_trace_statuses(self):
        self.spec.write_text(SPEC + "- **FR-003**: tres\n", encoding="utf-8")
        junit = self.junit([("US1-S01", ""), ("US1-S02", "<failure/>")])
        reqs, orphans, _ = qa_check.trace(self.qa, self.spec, [], [junit])
        self.assertEqual({r["requisito"]: r["estado"] for r in reqs},
                         {"FR-001": "VERIFICADO", "FR-002": "FALLA", "FR-003": "SIN ESCENARIOS"})
        self.assertEqual(reqs[0]["descripcion"], "uno")
        self.assertEqual(orphans, [])

    def test_trace_cli_exit_codes(self):
        base = ["trace", "--qa-dir", str(self.qa), "--spec", str(self.spec)]
        self.assertEqual(qa_check.main(base), 0)                     # sin resultados: SIN VERIFICAR
        self.assertEqual(qa_check.main(base + ["--strict"]), 1)
        story = self.story([("US1-S01", "Pasa"), ("US1-S02", "Falla")])
        self.assertEqual(qa_check.main(base + ["--manual", str(story)]), 1)  # FR-002 con falla


if __name__ == "__main__":
    unittest.main()
