"""Tests del conversor .jtl → JUnit. Desde automation/performance/jmeter:  python -m unittest discover -s tests"""

import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import jtl_to_junit as j  # noqa: E402

HEADER = "timeStamp,elapsed,label,responseCode,responseMessage,threadName,dataType,success,failureMessage,bytes\n"


def csv_jtl(rows):
    return HEADER + "".join(f"1,{ms},{label},200,OK,t,text,{str(ok).lower()},,10\n" for label, ms, ok in rows)


class ConverterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def jtl(self, text, name="r.jtl"):
        p = self.dir / name
        p.write_text(text, encoding="utf-8")
        return p

    def test_passes_and_ignores_setup_samplers(self):
        rows = [("setup: login", 9000, False)] + [("@US1-S08 GET", ms, True) for ms in range(1, 101)]
        res = j.evaluate(j.read_samples(self.jtl(csv_jtl(rows))), {"US1-S08": {"p95_ms": 500, "errores_pct": 1}})
        self.assertEqual([(r["id"], r["ok"]) for r in res], [("US1-S08", True)])
        self.assertIn("pedidos=100", res[0]["lines"])
        self.assertIn("p95 95 ms < 500 ms → cumple", res[0]["lines"])

    def test_threshold_and_errors_fail(self):
        rows = [("@US1-S08 GET", 800, True)] * 95 + [("@US1-S08 GET", 10, False)] * 5
        res = j.evaluate(j.read_samples(self.jtl(csv_jtl(rows))), {"US1-S08": {"p95_ms": 500, "errores_pct": 1}})
        self.assertFalse(res[0]["ok"])
        self.assertEqual(len(res[0]["failed"]), 2)

    def test_no_samples_fails(self):
        res = j.evaluate(j.read_samples(self.jtl(csv_jtl([("setup: login", 5, True)]))), {"US1-S08": {"p95_ms": 500}})
        self.assertFalse(res[0]["ok"])
        self.assertIn("no hubo pedidos medidos", res[0]["failed"][0])

    def test_id_without_threshold_fails(self):
        res = j.evaluate(j.read_samples(self.jtl(csv_jtl([("@US1-S09 GET", 5, True)]))), {})
        self.assertFalse(res[0]["ok"])
        self.assertIn("no tiene umbral", res[0]["failed"][0])

    def test_xml_jtl(self):
        xml = '<?xml version="1.0"?><testResults><httpSample t="12" lb="@US1-S08 GET" s="true"/><httpSample t="30" lb="@US1-S08 GET" s="false"/></testResults>'
        self.assertEqual(j.read_samples(self.jtl(xml)), [("@US1-S08 GET", 12, True), ("@US1-S08 GET", 30, False)])

    def test_csv_without_header_is_rejected(self):
        with self.assertRaises(ValueError):
            j.read_samples(self.jtl("1,10,@US1-S08 GET,200,OK,t,text,true,,10\n"))

    def test_junit_is_what_sdd_verify_reads(self):
        out = self.dir / "out"
        umbrales = self.jtl('{"_comentario": "x", "US1-S08": {"p95_ms": 500}}', "u.json")
        code = j.main([str(self.jtl(csv_jtl([("@US1-S08 GET", 5, True)]))), "--umbrales", str(umbrales), "--out-dir", str(out)])
        self.assertEqual(code, 0)
        tc = ET.parse(out / "junit-US1-S08.xml").getroot().find(".//testcase")
        self.assertEqual(tc.find(".//property[@name='scenario']").get("value"), "US1-S08")
        self.assertIsNone(tc.find("failure"))


if __name__ == "__main__":
    unittest.main()
