"""Exercise the actual shell verifier using a fresh, temporary workspace."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TASK = Path(__file__).resolve().parents[2]
FIELD = "diagnoses"


class TestAnswerKeys(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.logs = self.work / "logs"
        self.env = dict(os.environ, VLE_WORKSPACE_DIR=str(self.work),
                        VLE_LOG_DIR=str(self.logs), VLE_PYTHON=sys.executable)
        self.answer = self.work / "answer.json"
        subprocess.run(["bash", str(TASK / "solution/solve.sh")],
                       check=True, env=self.env, cwd=self.work)
        self.oracle = json.loads(self.answer.read_text(encoding="utf-8"))[FIELD]

    def check(self, raw, reward, valid):
        self.answer.write_text(raw, encoding="utf-8")
        run = subprocess.run(["bash", str(TASK / "tests/test.sh")], env=self.env,
                             cwd=self.work, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual((self.logs / "reward.txt").read_text().strip(), str(reward))
        report = json.loads((self.logs / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["reward"], reward)
        self.assertIs(report["valid_format"], valid)
        if not valid:
            self.assertTrue(report["error"])

    def test_key_normalization(self):
        m = self.oracle
        k = next(iter(m))
        wrong = "normal" if m[k] != "normal" else "rod_knock"
        rest = {key: value for key, value in m.items() if key != k}
        conflict = {k + " ": wrong}
        before, after = {**conflict, **m}, {**m, **conflict}
        self.assertEqual(before, after)
        cases = [
            ("oracle", m, 1, True),
            ("reordered", dict(reversed(list(m.items()))), 1, True),
            ("trimmed", {**rest, " " + k + "\t": m[k]}, 1, True),
            ("wrong", {**m, k: wrong}, 0, True),
            ("missing", rest, 0, False),
            ("alias before", before, 0, False),
            ("alias after", after, 0, False),
            ("two aliases", {**rest, "\t" + k: wrong, k + " ": m[k]}, 0, False),
            ("same value", {**m, k + " ": m[k]}, 0, False),
        ]
        for name, values, reward, valid in cases:
            with self.subTest(name=name):
                self.check(json.dumps({FIELD: values}), reward, valid)


if __name__ == "__main__":
    unittest.main()
