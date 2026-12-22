"""El veredicto de sdd (qa_check report) y el de manual (qa_manual report) usan la misma regla.

La extensión se instala sola en otros proyectos, así que no puede importar manual/: la regla está
copiada. Este test la compara en todas las combinaciones para que no se separen.
"""

import itertools
import sys
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KIT / "sdd" / "scripts"))
sys.path.insert(0, str(KIT / "manual" / "scripts"))
import qa_check  # noqa: E402

try:
    import qa_manual  # noqa: E402
except ImportError:  # la extensión copiada sola, sin el resto del kit
    qa_manual = None

RESULTS = ("Pasa", "Falla", "Bloqueado", "No ejecutado")
PRIORITIES = ("Alta", "Media", "Baja")
BUGS = ((), ("Crítica",), ("Alta",), ("Media",), ("Baja",), ("Media", "Baja"))


@unittest.skipIf(qa_manual is None, "manual/ no está disponible")
class VerdictParityTests(unittest.TestCase):
    def test_same_verdict_for_every_combination(self):
        cases = 0
        for (r1, p1), (r2, p2) in itertools.product(itertools.product(RESULTS, PRIORITIES), repeat=2):
            estado = {"US1-S01": r1, "US1-S02": r2}
            prioridad = {"US1-S01": p1, "US1-S02": p2}
            for bugs in BUGS:
                with self.subTest(estado=estado, prioridad=prioridad, bugs=bugs):
                    self.assertEqual(qa_check.suggest_verdict(estado, prioridad, list(bugs)),
                                     qa_manual.suggest_verdict(estado, prioridad, list(bugs)))
                cases += 1
        self.assertEqual(qa_check.suggest_verdict({}, {}, []), qa_manual.suggest_verdict({}, {}, []))
        self.assertGreater(cases, 800)


if __name__ == "__main__":
    unittest.main()
