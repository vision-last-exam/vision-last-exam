"""Black-box regressions for the task's Harbor verifier. Run with Python 3."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TASK = Path(__file__).resolve().parents[2]


class TestMapping(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.logs = self.work / "logs"
        self.env = dict(os.environ, VLE_WORKSPACE_DIR=str(self.work),
                        VLE_LOG_DIR=str(self.logs), VLE_PYTHON=sys.executable)
        self.answer = self.work / "answer.json"
        subprocess.run(["bash", str(TASK / "solution/solve.sh")],
                       env=self.env, check=True, cwd=self.work)
        self.oracle = json.loads(self.answer.read_text(encoding="utf-8"))["mapping"]

    def check(self, raw, reward, bijection=None):
        self.answer.write_text(raw, encoding="utf-8")
        run = subprocess.run(["bash", str(TASK / "tests/test.sh")], env=self.env,
                             cwd=self.work, text=True, capture_output=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual((self.logs / "reward.txt").read_text().strip(), str(reward))
        report = json.loads((self.logs / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["reward"], reward)
        if bijection is not None:
            self.assertIs(report["is_bijection"], bijection)

    def test_mapping_contract(self):
        m = self.oracle
        first, second = list(m)[:2]
        cases = [
            ("oracle", m, 1, True),
            ("reordered", dict(reversed(list(m.items()))), 1, True),
            ("wav suffix", {k: " " + v + ".wav " for k, v in m.items()}, 1, True),
            ("swapped", {**m, first: m[second], second: m[first]}, 0, True),
            ("extra video", {**m, "video_99": m[first]}, 0, False),
            ("missing video", {k: v for k, v in m.items() if k != first}, 0, False),
            ("unknown audio", {**m, first: "audio_Z"}, 0, False),
            ("reused audio", {**m, first: m[second] + ".wav"}, 0, False),
            ("null", {**m, first: None}, 0, False),
            ("list", {**m, first: [m[first]]}, 0, False),
            ("object", {**m, first: {}}, 0, False),
        ]
        for name, mapping, reward, bijection in cases:
            with self.subTest(name=name):
                self.check(json.dumps({"mapping": mapping}), reward, bijection)

    def test_duplicate_json_fields(self):
        m = self.oracle
        first, second = list(m)[:2]
        original = json.dumps(m)
        extra = json.dumps({first: m[second]})[1:-1]
        cases = {
            "conflict before": '{"mapping":{' + extra + ',' + original[1:] + '}',
            "conflict after": '{"mapping":' + original[:-1] + ',' + extra + '}}',
            "two mappings": '{"mapping":{},"mapping":' + original + '}',
        }
        for name, raw in cases.items():
            with self.subTest(name=name):
                self.check(raw, 0)
                report = json.loads((self.logs / "report.json").read_text())
                self.assertIn("duplicate", report.get("error", "").lower())


if __name__ == "__main__":
    unittest.main()
