"""Exercise normalized case IDs through the task's shell verifier."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TASK = Path(__file__).resolve().parents[2]


class TestAssignmentKeys(unittest.TestCase):
    def test_key_normalization(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp) / "logs"
            answer = Path(tmp) / "answer.json"
            env = dict(os.environ, VLE_WORKSPACE_DIR=tmp, VLE_LOG_DIR=str(logs),
                       VLE_PRED_FILE=str(answer), VLE_PYTHON=sys.executable)
            subprocess.run(["bash", str(TASK / "solution/solve.sh")],
                           env=env, cwd=tmp, check=True)
            m = json.loads(answer.read_text(encoding="utf-8"))["assignments"]
            k = next(iter(m))
            wrong = next(v for v in m.values() if v != m[k])
            rest = {key: value for key, value in m.items() if key != k}
            alias = {k + " ": wrong}
            before, after = {**alias, **m}, {**m, **alias}
            self.assertEqual(before, after)
            cases = [
                ("oracle", m, 1, True),
                ("reordered", dict(reversed(list(m.items()))), 1, True),
                ("trimmed", {**rest, " " + k + "\t": m[k]}, 1, True),
                ("wrong", {**m, k: wrong}, 0, True),
                ("extra", {**m, "case_99": m[k]}, 0, False),
                ("alias before", before, 0, False),
                ("alias after", after, 0, False),
                ("two aliases", {**rest, "\t" + k: wrong, k + " ": m[k]}, 0, False),
                ("same value", {**m, k + " ": m[k]}, 0, False),
            ]
            for name, mapping, reward, valid in cases:
                with self.subTest(name=name):
                    answer.write_text(json.dumps({"assignments": mapping}), encoding="utf-8")
                    run = subprocess.run(["bash", str(TASK / "tests/test.sh")], env=env,
                                         cwd=tmp, text=True, capture_output=True)
                    self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                    self.assertEqual((logs / "reward.txt").read_text().strip(), str(reward))
                    report = json.loads((logs / "report.json").read_text(encoding="utf-8"))
                    self.assertIs(report["pass"], bool(reward))
                    self.assertEqual("error" in report, not valid)


if __name__ == "__main__":
    unittest.main()
