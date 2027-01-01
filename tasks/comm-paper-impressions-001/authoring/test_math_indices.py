"""Run with python3 authoring/test_math_indices.py from this task folder."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest


TASK = Path(__file__).resolve().parents[1]
grade = runpy.run_path(str(TASK / "tests/evaluate.py"))["grade"]
REFERENCE = json.loads((TASK / "tests/gt.json").read_text(encoding="utf-8"))


class TestMathIndices(unittest.TestCase):
    def check(self, numerator, denominator, score, matches):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "answer.json"
            path.write_text(json.dumps(dict(REFERENCE, D=[numerator, denominator])), encoding="utf-8")
            report = grade(REFERENCE, path)
        self.assertEqual(report["reward"], score)
        self.assertEqual(report["groups"]["D"]["position_matches"], matches)
        self.assertEqual(report["total"] - report["matched"], matches.count(False))

    def test_distinct_expressions(self):
        for numerator in ("sin(x)⁻ˣ", "sin(x)₋ₓ", "sin⁽ˣ⁾-x", "sinₓ-x"):
            with self.subTest(numerator=numerator):
                self.check(numerator, "x^3", 0, [False, True])
        self.check("sin(x)-x", "ₓ³", 0, [True, False])

    def test_existing_aliases(self):
        for power in ("x^3", "x³", "x**3", "x^(3)", "x^{3}"):
            with self.subTest(power=power):
                self.check("sin x − x", power, 1, [True, True])
        self.check("ｓｉｎ（ｘ）－ｘ", "ｘ＾３", 1, [True, True])


if __name__ == "__main__":
    unittest.main()
