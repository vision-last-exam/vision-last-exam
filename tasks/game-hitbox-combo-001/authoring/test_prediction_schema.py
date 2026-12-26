"""Exercise the bundled oracle and actual verifier shell in temporary workspaces."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TASK = Path(__file__).resolve().parents[1]


def reject_constant(value):
    raise ValueError(f"non-JSON report constant: {value}")


class PredictionSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            env = {**os.environ, "VLE_WORKSPACE_DIR": d}
            subprocess.run(["bash", str(TASK / "solution/solve.sh")], env=env,
                           check=True, capture_output=True, text=True, timeout=20)
            cls.answer = (Path(d) / "answer.json").read_text(encoding="utf-8")
            cls.matches = json.loads(cls.answer)["matches"]
            cls.unused = next(f"R{i:02d}" for i in range(1, 13)
                              if f"R{i:02d}" not in cls.matches.values())

    def judge(self, text, expected, status=None):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            ws, logs = root / "workspace", root / "logs"
            ws.mkdir()
            answer = ws / "answer.json"
            if text is not None:
                answer.write_text(text, encoding="utf-8")
            env = {**os.environ, "VLE_WORKSPACE_DIR": str(ws), "VLE_LOG_DIR": str(logs),
                   "VLE_PRED_FILE": str(answer), "VLE_PYTHON": sys.executable}
            run = subprocess.run(["bash", str(TASK / "tests/test.sh")], env=env,
                                 capture_output=True, text=True, timeout=20)
            reward_path = logs / "reward.txt"
            observed = reward_path.read_text().strip() if reward_path.is_file() else "missing"
            self.assertEqual(run.returncode, 0, f"exit={run.returncode}, reward={observed}")
            self.assertEqual(float(observed), expected)
            report = json.loads((logs / "report.json").read_text(encoding="utf-8"),
                                parse_constant=reject_constant)
            self.assertEqual(report["reward"], expected)
            if status:
                self.assertEqual(report["status"], status)
            return report

    def doc(self, mapping):
        return json.dumps({"matches": mapping})

    def test_bundled_oracle(self):
        report = self.judge(self.answer, 1, "ok")
        self.assertEqual(report["correct"], 8)

    def test_nop(self):
        self.judge(None, 0, "missing_prediction")

    def test_order_and_value_normalization_preserved(self):
        aliases = {k: " " + v.lower() + " " for k, v in reversed(list(self.matches.items()))}
        self.judge(self.doc(aliases), 1, "ok")

    def test_one_wrong_distinct_recipe_still_fails(self):
        report = self.judge(self.doc({**self.matches, "combo_01": self.unused}), 0)
        self.assertEqual(report["correct"], 7)

    def test_duplicate_recipe_still_fails(self):
        self.judge(self.doc({**self.matches, "combo_01": self.matches["combo_02"]}), 0, "duplicate_recipes")

    def test_duplicate_clip_key_both_orders(self):
        items = list(self.matches.items())
        wrong = ("combo_01", self.unused)
        for pairs in ([wrong] + items, items + [wrong]):
            with self.subTest(first=pairs[0][1] == self.unused):
                fields = ",".join(json.dumps(k) + ":" + json.dumps(v) for k, v in pairs)
                self.judge('{"matches":{' + fields + '}}', 0, "invalid_json")

    def test_duplicate_root_key(self):
        self.judge('{"matches":null,"matches":' + json.dumps(self.matches) + '}', 0, "invalid_json")

    def test_extra_clip_rejected(self):
        for value in (None, self.unused, self.matches["combo_01"]):
            with self.subTest(value=value):
                self.judge(self.doc({**self.matches, "combo_09": value}), 0, "invalid_schema")

    def test_missing_or_non_string_values(self):
        missing = {k: v for k, v in self.matches.items() if k != "combo_01"}
        self.judge(self.doc(missing), 0, "invalid_values")
        for val in (None, 42, [], {}, True):
            with self.subTest(val=val):
                self.judge(self.doc({**self.matches, "combo_01": val}), 0, "invalid_values")

    def test_bad_root_or_json(self):
        for text, status in [('{"matches":null}', "invalid_schema"), ("[]", "invalid_schema"),
                             ("{", "invalid_json")]:
            with self.subTest(text=text):
                self.judge(text, 0, status)

    def test_large_exponent_does_not_write_infinity(self):
        # A valid JSON number in a field requiring strings; Python decodes it to infinity.
        self.judge('{"matches":{"combo_01":1e400}}', 0, "invalid_values")

    def test_nested_invalid_label_does_not_crash_verifier(self):
        # Decodes on default Python 3.12 but previously crashes during diagnostics.
        nested = "[" * 992 + "null" + "]" * 992
        self.judge('{"matches":{"combo_01":' + nested + '}}', 0)


if __name__ == "__main__":
    unittest.main()
