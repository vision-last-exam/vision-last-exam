"""Exercise inclusive IoU and image bounds through the task's shell verifier."""
import copy
import json
import os
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TASK = Path(__file__).resolve().parents[2]


class TestBoxIoU(unittest.TestCase):
    def test_iou_and_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp) / "logs"
            answer = Path(tmp) / "answer.json"
            env = dict(os.environ, VLE_WORKSPACE_DIR=tmp, VLE_LOG_DIR=str(logs),
                       VLE_PRED_FILE=str(answer), VLE_PYTHON=sys.executable)
            subprocess.run(["bash", str(TASK / "solution/solve.sh")],
                           env=env, cwd=tmp, check=True)
            oracle = json.loads(answer.read_text(encoding="utf-8"))
            first, large = ("case_1", "f05"), ("case_4", "f45")
            x, y, u, v = map(Decimal, oracle["cases"][first[0]][first[1]])
            # A containing box with 1.6 times the width and 1.25 times the
            # height has twice the area, giving IoU exactly 1/2.
            dx, dy = (u - x) * Decimal("0.3"), (v - y) / 8
            exact = [x - dx, y - dy, u + dx, v + dy]
            step = Decimal("1e-18")
            a, b, c, d = oracle["cases"][large[0]][large[1]]
            cases = [
                ("oracle", first, [x, y, u, v], 1),
                ("exact", first, exact, 1),
                ("shift", first, [x - dx + Decimal("0.1"), y - dy,
                                  u + dx + Decimal("0.1"), v + dy], 1),
                ("inside", first, [x - dx + step, *exact[1:]], 1),
                ("outside", first, [x - dx - step, *exact[1:]], 0),
                ("valid edges", large, [0, 0, 767, 575], 1),
                ("negative x", large, [-1, b, c, d], 0),
                ("negative y", large, [a, -1, c, d], 0),
                ("right", large, [a, b, 768, d], 0),
                ("bottom", large, [a, b, c, 576], 0),
                ("zero width", large, [a, b, a, d], 0),
                ("nonfinite", large, ["NaN", b, c, d], 0),
                ("exponent", large, ["-1e-999999999", b, c, d], 0),
            ]
            for name, (cid, frame), box, expected in cases:
                with self.subTest(name=name):
                    pred = copy.deepcopy(oracle)
                    pred["cases"][cid][frame] = "BOX"
                    # Emit decimal JSON tokens without passing through float.
                    raw_box = "[" + ", ".join(map(str, box)) + "]"
                    answer.write_text(json.dumps(pred).replace('"BOX"', raw_box), encoding="utf-8")
                    run = subprocess.run(["bash", str(TASK / "tests/test.sh")], env=env,
                                         cwd=tmp, text=True, capture_output=True, timeout=15)
                    self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                    self.assertEqual((logs / "reward.txt").read_text().strip(), str(expected))
                    report = json.loads((logs / "report.json").read_text(encoding="utf-8"))
                    self.assertEqual(report["reward"], expected)
                    detail = report["details"][f"{cid}:{frame}"]
                    self.assertEqual(detail.startswith("OK"), bool(expected))


if __name__ == "__main__":
    unittest.main()
