"""Run directly with Python 3.10+ from a task checkout. No video required."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TASK = Path(__file__).resolve().parents[2]


class DistanceTests(unittest.TestCase):
    def check_reward(self, offsets, expected):
        gt = json.loads((TASK / "tests/gt.json").read_text())["shots"]
        shots = {}
        for key, (x, y) in gt.items():
            dx, dy = offsets.get(key, (0.0, 0.0))
            shots[key] = [round(x + dx, 4), round(y + dy, 4)]
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            log = work / "log"
            (work / "answer.json").write_text(json.dumps({"shots": shots}))
            subprocess.run(
                ["bash", str(TASK / "tests/test.sh")],
                env={**os.environ, "VLE_PYTHON": sys.executable,
                     "VLE_WORKSPACE_DIR": str(work), "VLE_LOG_DIR": str(log)},
                cwd=work, check=True, capture_output=True, text=True,
            )
            report = json.loads((log / "report.json").read_text())
            self.assertTrue(report["valid_format"])
            self.assertEqual(int((log / "reward.txt").read_text()), expected)
            self.assertEqual(report["reward"], expected)
            return report

    def test_reference(self):
        self.check_reward({}, 1)

    def test_inside_mean(self):
        # (7 * hypot(0.08, 0.04) + 0.0139) / 8 < 0.08.
        offsets = {str(i): (0.08, 0.04) for i in range(1, 8)}
        offsets["8"] = (0.0139, 0.0)
        self.assertLess(self.check_reward(offsets, 1)["mean_dist"], 0.08)

    def test_outside_max(self):
        # hypot(0.15, 0.0001) > 0.15 even though both round to 0.150000.
        self.assertGreater(self.check_reward({"1": (0.15, 0.0001)}, 0)["max_dist"], 0.15)

    def test_inclusive_max(self):
        self.check_reward({"1": (0.15, 0.0)}, 1)

    def test_inclusive_mean_and_just_outside(self):
        offsets = {str(i): (0.08, 0.0) for i in range(1, 9)}
        self.check_reward(offsets, 1)
        offsets["1"] = (0.0801, 0.0)
        self.check_reward(offsets, 0)


if __name__ == "__main__":
    unittest.main()
