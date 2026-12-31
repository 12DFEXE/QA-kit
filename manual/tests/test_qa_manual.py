"""Tests de qa_manual.py. Ejecutar desde la raíz del kit:  python -m unittest discover -s manual/tests"""

import datetime as dt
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
    def test_new_creates_all_parts_and_slug(self):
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
            self.assertEqual([c["id"] for c in cases], ["US1-S01", "US1-S02", "US1-S03", "US1-S04", "US1-S05", "US1-S06", "US1-S08", "US1-S09", "US1-S10"])
            self.assertEqual([c["capa"] for c in cases], ["api", "api", "e2e", "e2e", "api", "component", "perf", "api", "e2e"])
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


class StrictCheckTests(Base):
    def setUp(self):
        super().setUp()
        self.verdict("NO APTO — veredicto de prueba (más estricto que cualquier sugerido).")

    def verdict(self, text):
        path = self.story / "05-reporte.md"
        head = path.read_text(encoding="utf-8").split("## Veredicto final")[0]
        path.write_text(head + "## Veredicto final\n\n" + text + "\n", encoding="utf-8")

    def test_dates(self):
        future = (dt.date.today() + dt.timedelta(days=3)).isoformat()
        self.runs("| ayer | US1-S01 | Pasa | qa | - | | |", f"| {future} | US1-S02 | Pasa | qa | - | | |",
                  "| 2026-02-30 | US1-S02 | Pasa | qa | - | | |", "| 2026-01-01 10:30 | US1-S01 | Pasa | qa | - | | |")
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), ["M014", "M014", "M015"])

    def test_evidence_must_exist(self):
        (self.story / "evidencia" / "ok.png").write_bytes(b"x")
        self.runs("| 2026-01-01 | US1-S01 | Pasa | qa | ok.png, falta.png | | |",
                  "| 2026-01-01 | US1-S02 | Pasa | qa | https://ci.example/run/1 | | |")
        issues = qa_manual.cmd_check(self.story)
        self.assertEqual(codes(issues), ["M016"])
        self.assertIn("falta.png", issues[0].message)

    def test_closed_bug_needs_passing_retest(self):
        self.runs("| 2026-01-01 | US1-S01 | Falla | qa | - | BUG-1 | |", "| 2026-01-01 | US1-S02 | Pasa | qa | - | | |")
        self.bugs("| BUG-1 | US1-S01 | x | Media | Verificado | - |")
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), ["M023"])
        self.runs("| 2026-01-01 | US1-S01 | Falla | qa | - | BUG-1 | |", "| 2026-01-02 | US1-S01 | Pasa | qa | - | | re-test |",
                  "| 2026-01-01 | US1-S02 | Pasa | qa | - | | |")
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), [])

    def test_secrets_are_detected_without_echoing_them(self):
        (self.story / "01-analisis.md").write_text(
            "- Usuario: qa / Clave: Sup3rS3creta!\n- Header: Bearer abcdefghijklmnop1234\n"
            "- password: QA_PASSWORD\n- token: <se pide>\n- Authorization: Bearer ***\n", encoding="utf-8")
        (self.story / "evidencia" / "red.har").write_text('{"token": "eyJhbGciOiJIUzI1.eyJzdWIiOiIxMjM0.abcdefgh"}', encoding="utf-8")
        issues = qa_manual.cmd_check(self.story)
        self.assertEqual(codes(issues), ["M030", "M030", "M030"])
        self.assertTrue(all("Sup3rS3creta" not in i.message for i in issues))
        self.assertIn("evidencia/red.har", " ".join(i.where for i in issues))

    def test_final_verdict(self):
        self.runs("| 2026-01-01 | US1-S01 | Pasa | qa | - | | |", "| 2026-01-01 | US1-S02 | Falla | qa | - | BUG-1 | |")
        self.bugs("| BUG-1 | US1-S02 | x | Baja | Abierto | - |")   # sugerido: APTO CON RIESGOS
        self.verdict("<APTO / APTO CON RIESGOS / NO APTO> — <justificación>")
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), ["M040"])  # todo ejecutado, sin veredicto
        self.verdict("APTO — no es grave.")
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), ["M041"])
        self.verdict("APTO — no es grave.\n\n<!-- agregá \"Aceptado por: <nombre o rol>\" -->\nAceptado por: <nombre>")
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), ["M041"])  # comentario y valor de plantilla no cuentan
        self.verdict("APTO — no es grave.\n\nAceptado por: Producto (Ana)")
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), [])
        self.verdict("NO APTO — preferimos esperar el fix.")  # más estricto: siempre se puede
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), [])


class SddSyncTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.story = qa_manual.cmd_new("US1", "Demo", Path(self._tmp.name), SDD_EXAMPLE, False)

    def tearDown(self):
        self._tmp.cleanup()

    def edit_cases(self, old, new):
        path = self.story / "02-casos.md"
        path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")

    def test_in_sync_after_new(self):
        self.assertEqual(qa_manual.features_issues(self.story, SDD_EXAMPLE), [])

    def test_integracion_alias_counts_as_api(self):
        path = self.story / "02-casos.md"
        lines = [l.replace(" | api | ", " | integracion | ", 1) if l.startswith("| US1-S01 ") else l
                 for l in path.read_text(encoding="utf-8").splitlines()]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.assertIn("| integracion |", path.read_text(encoding="utf-8"))
        self.assertEqual(qa_manual.features_issues(self.story, SDD_EXAMPLE), [])

    def test_drift_is_reported(self):
        self.edit_cases("| Agregar y borrar un elemento | e2e | Media |", "| Agregar y borrar un elemento | api | Media |")                       # capa de US1-S03
        self.edit_cases("| Elegir una opción del dropdown la deja seleccionada |", "| Dropdown |")
        lines = (self.story / "02-casos.md").read_text(encoding="utf-8").splitlines()
        (self.story / "02-casos.md").write_text("\n".join(l for l in lines if "US1-S05" not in l) + "\n"
                                                 + "| US1-S19 | viejo | api | Baja | - | - | ok |\n", encoding="utf-8")
        self.assertEqual(codes(qa_manual.features_issues(self.story, SDD_EXAMPLE)), ["M050", "M051", "M052", "M054"])

    def test_sync_fixes_owned_fields_and_keeps_manual_steps(self):
        self.edit_cases("| Agregar y borrar un elemento | e2e | Media |", "| Agregar y borrar un elemento | api | Media |")
        self.edit_cases("Dado que estoy en la página", "Dado que abrí con Chrome la página")
        changes = qa_manual.cmd_sync(self.story, SDD_EXAMPLE, steps=False)
        self.assertEqual(changes, ["~ US1-S03: capa"])
        text = (self.story / "02-casos.md").read_text(encoding="utf-8")
        self.assertIn("abrí con Chrome", text)                     # los pasos de QA manual se conservan
        self.assertEqual(qa_manual.features_issues(self.story, SDD_EXAMPLE), [])
        self.assertEqual(qa_manual.cmd_sync(self.story, SDD_EXAMPLE, steps=False), [])  # idempotente
        qa_manual.cmd_sync(self.story, SDD_EXAMPLE, steps=True)
        self.assertNotIn("abrí con Chrome", (self.story / "02-casos.md").read_text(encoding="utf-8"))

    def test_story_inferred_from_case_ids(self):
        renamed = self.story.with_name("sin-prefijo")
        self.story.rename(renamed)
        self.story = renamed
        self.assertEqual(qa_manual.features_issues(self.story, SDD_EXAMPLE), [])


class CycleTests(Base):
    HEAD = "| Fecha | Ciclo | ID | Resultado | Versión | Ejecutado por | Entorno | Evidencia | Bug | Notas |\n|---|---|---|---|---|---|---|---|---|---|\n"

    def cycle_runs(self, *rows):
        (self.story / "03-ejecucion.md").write_text(self.HEAD + "\n".join(rows) + "\n", encoding="utf-8")

    def test_metrics_per_cycle_and_comparison(self):
        self.cycle_runs("| 2026-01-01 | R1 | US1-S01 | Falla | 1.0 | qa | x | - | BUG-1 | |",
                        "| 2026-01-01 | R1 | US1-S02 | Pasa | 1.0 | qa | x | - | | |",
                        "| 2026-01-05 | R2 | US1-S01 | Pasa | 1.1 | qa | x | - | | |")
        self.bugs("| BUG-1 | US1-S01 | x | Media | Verificado | - |")
        general = qa_manual.metrics(self.story)
        self.assertEqual(general["estado_por_caso"], {"US1-S01": "Pasa", "US1-S02": "Pasa"})
        self.assertEqual(general["veredicto_sugerido"], "APTO")
        r1 = qa_manual.metrics(self.story, "R1")
        self.assertEqual(r1["veredicto_sugerido"], "NO APTO")             # en R1 falló un caso Alta
        r2 = qa_manual.metrics(self.story, "R2")
        self.assertEqual(r2["estado_por_caso"]["US1-S02"], "No ejecutado")  # R2 no lo ejecutó
        self.assertEqual(general["por_ciclo"]["US1-S01"], {"R1": "Falla", "R2": "Pasa"})
        self.assertEqual([c["ciclo"] for c in general["ciclos"]], ["R1", "R2"])
        self.assertEqual(general["ciclos"][1]["versiones"], ["1.1"])
        md = qa_manual.metrics_markdown(r1)
        self.assertIn("ciclo **R1**", md)
        self.assertIn("| US1-S01 | Falla | Pasa |", md)

    def test_unknown_cycle(self):
        self.cycle_runs("| 2026-01-01 | R1 | US1-S01 | Pasa | 1.0 | qa | x | - | | |")
        with self.assertRaises(SystemExit):
            qa_manual.metrics(self.story, "R9")

    def test_version_and_executor_warnings_only_when_columns_exist(self):
        self.cycle_runs("| 2026-01-01 | R1 | US1-S01 | Pasa | | - | x | - | | |")
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), ["M017", "M018"])
        self.runs("| 2026-01-01 | US1-S01 | Pasa | qa | - | | |")    # tabla vieja, sin esas columnas
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), [])


class ExploratoryTests(Base):
    def session(self, findings, objetivo="Explorar el alta con datos límite", fecha="2026-01-02", duracion="60 min"):
        text = ("# Exploratoria\n\n## Sesión EXP-01\n\n"
                f"- **Objetivo:** {objetivo}\n- **Fecha:** {fecha} · **Duración:** {duracion} · **Versión:** 1.0\n\n"
                "### Hallazgos\n\n| # | Hallazgo | Tipo | Destino |\n|---|---|---|---|\n" + "\n".join(findings) + "\n")
        (self.story / "06-exploratoria.md").write_text(text, encoding="utf-8")

    def test_template_session_is_ignored(self):
        self.assertEqual(qa_manual.parse_sessions(self.story), [])  # la plantilla de new no cuenta
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), [])

    def test_valid_findings_and_metrics(self):
        self.bugs("| BUG-1 | US1-S01 | x | Baja | Abierto | - |")
        self.session(["| 1 | algo | Bug | BUG-1 |", "| 2 | otra | Escenario nuevo | US1-S03 Crear con datos inválidos |",
                      "| 3 | duda | Pregunta | ¿Cuál es el límite? |", "| 4 | ok | Sin acción | esperado |"])
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), [])
        e = qa_manual.metrics(self.story)["exploratoria"]
        self.assertEqual((e["sesiones"], e["minutos"]), (1, 60))
        self.assertEqual(e["escenarios_propuestos"], ["US1-S03"])
        self.assertEqual(e["hallazgos_por_tipo"]["Bug"], 1)

    def test_findings_need_a_destination(self):
        self.session(["| 1 | a | Bug | BUG-9 |", "| 2 | b | Escenario nuevo | agregar uno |",
                      "| 3 | c | Pregunta | - |", "| 4 | d | Idea | x |"], fecha="mañana", duracion="un rato")
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), ["M014", "M061", "M063", "M064", "M065", "M066"])

    def test_session_without_findings_warns(self):
        self.session([])
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), ["M062"])


if __name__ == "__main__":
    unittest.main()


class SummaryTests(Base):
    def test_summary_lists_every_story_with_its_verdict(self):
        self.runs("| 2026-01-01 | US1-S01 | Pasa | qa | - | | |", "| 2026-01-01 | US1-S02 | Pasa | qa | - | | |")
        other = qa_manual.cmd_new("US2", "Otra", self.root, None, False)
        (other / "02-casos.md").write_text(CASOS.replace("US1-", "US2-"), encoding="utf-8")
        (other / "03-ejecucion.md").write_text(
            "| Fecha | ID | Resultado |\n|---|---|---|\n| 2026-01-01 | US2-S01 | Falla |\n", encoding="utf-8")
        s = qa_manual.summary(self.root)
        self.assertEqual([r["historia"] for r in s["filas"]], ["US1", "US2"])
        self.assertEqual([r["titulo"] for r in s["filas"]], ["Demo", "Otra"])
        self.assertEqual([r["veredicto_sugerido"] for r in s["filas"]], ["APTO", "NO APTO"])
        self.assertEqual(s["por_veredicto"], {"APTO": 1, "NO APTO": 1})
        self.assertIn("| US2 | Otra |", qa_manual.summary_markdown(s))

    def test_summary_does_not_modify_files_and_strict_fails_on_no_apto(self):
        self.runs("| 2026-01-01 | US1-S01 | Falla | qa | - | | |")
        before = {p: p.read_bytes() for p in self.story.iterdir() if p.is_file()}
        self.assertEqual(qa_manual.main(["summary", str(self.root)]), 0)
        self.assertEqual(qa_manual.main(["summary", str(self.root), "--strict"]), 1)
        self.assertEqual(before, {p: p.read_bytes() for p in self.story.iterdir() if p.is_file()})

    def test_summary_of_a_single_story_folder(self):
        self.assertEqual(len(qa_manual.summary(self.story)["filas"]), 1)


class HtmlTests(Base):
    def test_story_html_escapes_content_and_drops_unsafe_links(self):
        (self.story / "02-casos.md").write_text(CASOS.replace("| uno |", "| uno <script>alert(1)</script> |"), encoding="utf-8")
        self.runs("| 2026-01-01 | US1-S01 | Pasa | qa | - | | [x](javascript:alert(1)) |")
        out = self.root / "out" / "US1.html"
        self.assertEqual(qa_manual.main(["report", str(self.story), "--html", str(out)]), 0)
        page = out.read_text(encoding="utf-8")
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertNotIn("<script>", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn("javascript:", page.replace("[x](javascript:alert(1))", ""))
        self.assertNotIn('href="javascript', page)

    def test_story_html_links_evidence_relative_to_the_output(self):
        (self.story / "evidencia" / "s01.png").write_bytes(b"png")
        self.runs("| 2026-01-01 | US1-S01 | Pasa | qa | s01.png | | |")
        out = self.root / "salida" / "US1.html"
        qa_manual.main(["report", str(self.story), "--html", str(out)])
        self.assertIn(f'href="../{self.story.name}/evidencia/s01.png"', out.read_text(encoding="utf-8"))

    def test_export_refuses_when_credentials_are_written(self):
        (self.story / "01-analisis.md").write_text("password: Sup3rSecreta99\n", encoding="utf-8")
        out = self.root / "US1.html"
        with self.assertRaises(SystemExit) as ctx:
            qa_manual.main(["report", str(self.story), "--html", str(out)])
        self.assertIn("M030", str(ctx.exception))
        self.assertNotIn("Sup3rSecreta99", str(ctx.exception))
        self.assertFalse(out.exists())
        with self.assertRaises(SystemExit):
            qa_manual.main(["summary", str(self.root), "--html", str(out)])
        self.assertFalse(out.exists())

    def test_summary_html_has_one_row_per_story(self):
        out = self.root / "resumen.html"
        qa_manual.main(["summary", str(self.root), "--html", str(out)])
        page = out.read_text(encoding="utf-8")
        self.assertEqual(page.count("<tr>") - 1, 1)  # encabezado + una historia
        self.assertIn("Demo", page)

    def test_story_html_skips_template_placeholders(self):
        out = self.root / "US1.html"
        qa_manual.main(["report", str(self.story), "--html", str(out)])
        page = out.read_text(encoding="utf-8")
        self.assertNotIn("&lt;Qu", page)  # "<Qué se probó...>" de la plantilla
        self.assertNotIn("<h2>Resumen</h2>", page)
        self.assertNotIn("<h2>Veredicto final</h2>", page)

    def test_markdown_to_html_basics(self):
        h = qa_manual.markdown_to_html("## Título\n\nTexto **fuerte** y `code`.\n\n- a\n- [b](https://x.test)\n\n| A | B |\n|---|---|\n| 1 | 2 |\n<!-- oculto -->")
        self.assertIn("<h3>Título</h3>", h)
        self.assertIn("<strong>fuerte</strong>", h)
        self.assertIn("<code>code</code>", h)
        self.assertIn('<a href="https://x.test">b</a>', h)
        self.assertIn("<td>1</td>", h)
        self.assertNotIn("oculto", h)


class ApiRequestTests(Base):
    """07-api.http (REST Client) y colecciones de Postman en la carpeta de la historia."""

    def setUp(self):
        super().setUp()
        self.http = self.story / qa_manual.API_HTTP

    def collection(self, items, **extra):
        import json
        data = {"info": {"name": "x", "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"}, "item": items, **extra}
        (self.story / "07-api.postman_collection.json").write_text(json.dumps(data), encoding="utf-8")

    def test_new_writes_one_request_per_api_case_from_features(self):
        with tempfile.TemporaryDirectory() as tmp:
            story = qa_manual.cmd_new("US3", "Gestión", Path(tmp), SDD_EXAMPLE, False)
            text = (story / qa_manual.API_HTTP).read_text(encoding="utf-8")
            titles = [l for l in text.splitlines() if l.startswith("### US")]
            self.assertEqual([t.split()[1] for t in titles], ["US3-S01", "US3-S02", "US3-S03", "US3-S04", "US3-S05"])
            self.assertIn("{{$dotenv QA_PASSWORD}}", text)
            self.assertTrue((story / ".env.example").exists())
            self.assertEqual(codes(qa_manual.cmd_check(story)), [])

    def test_new_skips_requests_when_there_are_no_api_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            story = qa_manual.cmd_new("US9", "Sin API", Path(tmp), SDD_EXAMPLE, False)
            self.assertFalse((story / qa_manual.API_HTTP).exists())

    def test_http_request_for_an_unknown_case_is_an_error(self):
        self.http.write_text("### US1-S01 uno\nGET {{baseUrl}}/a\n\n### US1-S07 no existe\nGET {{baseUrl}}/b\n", encoding="utf-8")
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), ["M070"])

    def test_http_with_env_references_is_fine_but_literals_are_not(self):
        ok = '### US1-S01 uno\nPOST {{baseUrl}}/login\n\n{"password": "{{$dotenv QA_PASSWORD}}"}\nAuthorization: Bearer {{login.response.body.token}}\n'
        self.http.write_text(ok, encoding="utf-8")
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), [])
        literal = "Sup3r" + "Secreto9"
        self.http.write_text(ok + '{"password": "' + literal + '"}\n', encoding="utf-8")
        issues = qa_manual.cmd_check(self.story)
        self.assertEqual(codes(issues), ["M030"])
        self.assertNotIn(literal, " ".join(i.message + i.where for i in issues))

    def test_postman_collection_ids_are_checked_in_folders(self):
        self.collection([{"name": "US1 · carpeta", "item": [{"name": "US1-S01 uno", "request": {}}, {"name": "US1-S09 otro", "request": {}}]}])
        issues = qa_manual.cmd_check(self.story)
        self.assertEqual(codes(issues), ["M070"])
        self.assertIn("US1-S09", issues[0].message)

    def test_postman_literal_secrets_in_body_auth_and_variables(self):
        literal = "Sup3r" + "Secreto9"
        body = '{\n  "username": "{{qaUser}}",\n  "password": "' + literal + '"\n}'
        self.collection(
            [{"name": "US1-S01 uno", "request": {"body": {"mode": "raw", "raw": body},
                                                  "auth": {"type": "bearer", "bearer": [{"key": "token", "value": "abc" + "1234567890xyz"}]}}}],
            variable=[{"key": "qaPassword", "value": literal}, {"key": "token", "value": ""}, {"key": "baseUrl", "value": "http://localhost"}],
        )
        issues = qa_manual.cmd_check(self.story)
        self.assertEqual(codes(issues), ["M030", "M030", "M030"])
        self.assertNotIn(literal, " ".join(i.message + i.where for i in issues))

    def test_postman_with_variables_only_is_fine(self):
        self.collection([{"name": "US1-S01 uno", "request": {
            "body": {"mode": "raw", "raw": '{"password": "{{qaPassword}}"}'},
            "auth": {"type": "bearer", "bearer": [{"key": "token", "value": "{{token}}"}]}}}])
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), [])

    def test_postman_environment_and_broken_collection(self):
        (self.story / "qa.postman_environment.json").write_text('{"values": []}', encoding="utf-8")
        (self.story / "roto.postman_collection.json").write_text("{no es json", encoding="utf-8")
        self.assertEqual(codes(qa_manual.cmd_check(self.story)), ["M071", "M072"])

    def test_kit_example_requests_match_its_cases(self):
        example = KIT / "manual" / "examples" / "US1-demo-de-posts-y-elementos"
        ids = [sid for sid, _ in qa_manual.api_request_ids(example)]
        self.assertEqual(ids, ["US1-S01", "US1-S02", "US1-S05", "US1-S09"])
        self.assertFalse([i for i in qa_manual.cmd_check(example) if i.code in ("M030", "M070")])
