"""Tests del conversor de reportes de ZAP → JUnit. Desde automation/seguridad/zap:  python -m unittest discover -s tests"""

import io
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import zap_to_junit as z  # noqa: E402


def alert(name, risk, count=1, uri="http://localhost:3000/login"):
    return {"name": name, "riskcode": str(risk), "count": str(count), "instances": [{"uri": uri, "evidence": "<form ...>"}]}


def report(*alerts, sites=True):
    return {"site": [{"@name": "http://localhost:3000", "alerts": list(alerts)}] if sites else []}


class ConverterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_conv(self, data, *extra, name="zap-US2-S05.json"):
        path = self.dir / name
        path.write_text(json.dumps(data), encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out):
            rc = z.main([str(path), "--out-dir", str(self.dir), *extra])
        junit = self.dir / "junit-US2-S05.xml"
        return rc, (ET.parse(junit).getroot() if junit.exists() else None), out.getvalue()

    def test_medium_alerts_pass_with_default_high_threshold(self):
        rc, suite, _ = self.run_conv(report(alert("CSP Header Not Set", 2, 5), alert("X-Content-Type-Options", 1)))
        self.assertEqual(rc, 0)
        case = suite.find("testcase")
        self.assertIsNone(case.find("failure"))
        self.assertEqual(case.find("properties/property").get("value"), "US2-S05")
        self.assertIn("@US2-S05", case.get("name"))

    def test_high_alert_fails(self):
        rc, suite, out = self.run_conv(report(alert("SQL Injection", 3, 2, "http://localhost:3000/api/posts?id=1")))
        self.assertEqual(rc, 1)
        failure = suite.find("testcase/failure")
        self.assertIn("[Alto] SQL Injection (2)", failure.text)
        self.assertIn("FALLA", out)

    def test_threshold_from_umbrales(self):
        umbrales = self.dir / "umbrales.json"
        umbrales.write_text(json.dumps({"_ayuda": "x", "US2-S05": {"falla_desde": "Medio"}}), encoding="utf-8")
        rc, suite, _ = self.run_conv(report(alert("CSP Header Not Set", 2)), "--umbrales", str(umbrales))
        self.assertEqual(rc, 1)
        self.assertIn("[Medio]", suite.find("testcase/failure").text)

    def test_no_sites_fails(self):
        """Un escaneo que no recorrió nada no es un PASA."""
        rc, suite, _ = self.run_conv(report(sites=False))
        self.assertEqual(rc, 1)
        self.assertIn("no recorrió ninguna URL", suite.find("testcase/failure").text)

    def test_evidence_and_query_string_are_not_copied(self):
        _, suite, _ = self.run_conv(report(alert("SQL Injection", 3, 1, "http://localhost:3000/api/posts?token=abc123")))
        text = ET.tostring(suite, encoding="unicode")
        self.assertNotIn("abc123", text)
        self.assertNotIn("<form", text)
        self.assertIn("http://localhost:3000/api/posts", text)

    def test_report_name_needs_scenario_id(self):
        path = self.dir / "zap.json"
        path.write_text(json.dumps(report()), encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(z.main([str(path), "--out-dir", str(self.dir)]), 1)
        self.assertFalse(list(self.dir.glob("junit-*.xml")))

    def test_unknown_risk_is_rejected(self):
        with redirect_stdout(io.StringIO()):
            rc, _, _ = self.run_conv(report(), "--falla-desde", "Crítico")
        self.assertEqual(rc, 2)

    def test_single_site_object_is_accepted(self):
        data = {"site": {"@name": "http://localhost:3000", "alerts": [alert("XSS", 3)]}}
        rc, _, _ = self.run_conv(data)
        self.assertEqual(rc, 1)


class PlanTests(unittest.TestCase):
    def test_each_plan_has_scenario_id_and_threshold(self):
        here = Path(__file__).resolve().parents[1]
        limits = json.loads((here / "umbrales.json").read_text(encoding="utf-8"))
        plans = sorted((here / "plans").glob("*.yaml"))
        self.assertTrue(plans)
        for plan in plans:
            scenario = z.scenario_of(plan)
            text = plan.read_text(encoding="utf-8")
            self.assertIn(f"zap-{scenario}.json", text, plan.name)
            self.assertIn(scenario, limits, plan.name)
            self.assertNotIn("activeScan", text, "el plan del kit es pasivo")


if __name__ == "__main__":
    unittest.main()
