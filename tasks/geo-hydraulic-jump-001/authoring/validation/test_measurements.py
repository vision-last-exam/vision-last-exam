"""Exercise the seven-pair and median rules through the real shell verifier."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from decimal import Decimal
from pathlib import Path

TASK = Path(__file__).resolve().parents[2]


class MeasurementTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.answer = Path(tmp.name) / "answer.json"
        self.logs = Path(tmp.name) / "logs"
        self.env = dict(os.environ, VLE_WORKSPACE_DIR=tmp.name,
                        VLE_LOG_DIR=str(self.logs), VLE_PYTHON=sys.executable)
        subprocess.run(["bash", TASK / "solution/solve.sh"], env=self.env, check=True)
        self.oracle = json.loads(self.answer.read_text())

    def check(self, prediction, expected):
        self.answer.write_text(json.dumps(prediction))
        run = subprocess.run(["bash", TASK / "tests/test.sh"], env=self.env,
                             capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual((self.logs / "reward.txt").read_text().strip(), str(expected))
        self.assertIs(json.loads((self.logs / "report.json").read_text())["passed"],
                      bool(expected))

    def test_incomplete(self):
        for count in (4, 6):
            pred = deepcopy(self.oracle)
            pred["estimates"] = dict(list(pred["estimates"].items())[:count])
            self.check(pred, 0)
        del self.oracle["estimates"]["1"]["conjugate_depth_ratio"]
        self.check(self.oracle, 0)

    def test_invalid_ranking(self):
        order = self.oracle["froude_ascending_order"]
        for bad in (order + [None], order[::-1], [True if i == 1 else i for i in order]):
            self.check(dict(self.oracle, froude_ascending_order=bad), 0)

    def test_invalid_measurements(self):
        for value in (None, True, "3.83", 10**400, float("nan"), float("inf")):
            self.oracle["estimates"]["1"]["froude_number"] = value
            self.check(self.oracle, 0)

    def test_inclusive_medians(self):
        # Three misses and three exact hits make clip 2 the deciding estimate.
        for field in ("froude_number", "conjugate_depth_ratio"):
            pred = deepcopy(self.oracle)
            rows = pred["estimates"]
            for clip in ("1", "3", "4"):
                rows[clip][field] *= 1.5
            ref = Decimal(str(rows["2"][field]))
            for factor, step in (("0.75", "-0.000001"), ("1.25", "0.000001")):
                edge = ref * Decimal(factor)
                rows["2"][field] = float(edge)
                self.check(pred, 1)
                rows["2"][field] = float(edge + Decimal(step))
                self.check(pred, 0)


if __name__ == "__main__":
    unittest.main()
