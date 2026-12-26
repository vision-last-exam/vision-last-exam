"""Regression tests for conflicting/invalid serve mappings.

Run with: python3 tasks/sport-tt-spin-001/authoring/test_prediction_schema.py
The task's actual shell oracle and verifier run in isolated temporary paths.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TASK = Path(__file__).resolve().parents[1]


def wrong(label):
    return "backspin" if label == "topspin" else "topspin"


class PredictionSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            env = {**os.environ, "VLE_WORKSPACE_DIR": d}
            subprocess.run(["bash", str(TASK / "solution/solve.sh")], env=env,
                           check=True, capture_output=True, text=True, timeout=20)
            cls.answer = (Path(d) / "answer.json").read_text(encoding="utf-8")
            cls.serves = json.loads(cls.answer)["serves"]

    def judge(self, text, reward, *, valid=None):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            ws, logs = root / "workspace", root / "logs"
            ws.mkdir()
            if text is not None:
                (ws / "answer.json").write_text(text, encoding="utf-8")
            env = {**os.environ, "VLE_WORKSPACE_DIR": str(ws), "VLE_LOG_DIR": str(logs),
                   "VLE_PYTHON": sys.executable}
            run = subprocess.run(["bash", str(TASK / "tests/test.sh")], env=env,
                                 capture_output=True, text=True, timeout=20)
            observed = (logs / "reward.txt").read_text().strip() if (logs / "reward.txt").is_file() else "missing"
            self.assertEqual(run.returncode, 0, f"exit={run.returncode}, reward={observed}")
            self.assertEqual(float(observed), reward)
            report = json.loads((logs / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["reward"], reward)
            self.assertEqual(report["passed"], bool(reward))
            if valid is not None:
                self.assertIs(report["valid_format"], valid)
            return report

    def doc(self, mapping):
        return json.dumps({"serves": mapping})

    def test_bundled_oracle(self):
        report = self.judge(self.answer, 1, valid=True)
        self.assertEqual(report["matched_serves"], 8)
        self.assertEqual(report["continuous_score"], 1.0)

    def test_nop(self):
        self.judge(None, 0, valid=False)

    def test_existing_aliases_still_work(self):
        aliases = {
            "  Serve " + k + " ": "TOP-SPIN" if v == "topspin" else "Under spin"
            for k, v in self.serves.items()
        }
        self.judge(self.doc(aliases), 1, valid=True)

    def test_wrong_single_answer(self):
        report = self.judge(self.doc({**self.serves, "1": wrong(self.serves["1"])}), 0, valid=True)
        self.assertEqual(report["matched_serves"], 7)

    def test_conflicting_aliases_both_orders(self):
        maps = [
            {"Serve 1": wrong(self.serves["1"]), **self.serves},
            {**self.serves, "Serve 1": wrong(self.serves["1"])},
        ]
        for m in maps:
            with self.subTest(order=list(m)):
                self.judge(self.doc(m), 0, valid=False)

    def test_duplicate_identical_alias(self):
        self.judge(self.doc({**self.serves, "Serve 1": self.serves["1"]}), 0, valid=False)

    def test_literal_duplicate_json_key_both_orders(self):
        # Build pairs deliberately; a dict would discard the duplicate before serialization.
        items = list(self.serves.items())
        for pairs in [[("1", wrong(self.serves["1"]))] + items, items + [("1", wrong(self.serves["1"]))]]:
            with self.subTest(duplicate_first=pairs[0][1] != self.serves["1"]):
                body = ",".join(json.dumps(k) + ":" + json.dumps(v) for k, v in pairs)
                self.judge('{"serves":{' + body + '}}', 0, valid=False)

    def test_duplicate_root_serves_key(self):
        self.judge('{"serves":null,"serves":' + json.dumps(self.serves) + '}', 0, valid=False)

    def test_unexpected_serve_id(self):
        self.judge(self.doc({**self.serves, "9": "topspin"}), 0, valid=False)

    def test_missing_or_wrong_types_and_bad_json(self):
        missing = {k: v for k, v in self.serves.items() if k != "1"}
        for text in [self.doc(missing), '{"serves":null}', '{"serves":[]}', '{"serves":42}', '[]', '{',
                     self.doc({**self.serves, "1": []}), self.doc({**self.serves, "1": {}})]:
            with self.subTest(text=text):
                self.judge(text, 0, valid=False)

    def test_escaped_unpaired_surrogate_does_not_crash_diagnostics(self):
        # json.loads accepts the escaped code unit; it remains an invalid spin label.
        self.judge(self.doc({**self.serves, "1": "\ud800"}), 0, valid=False)


if __name__ == "__main__":
    unittest.main()
