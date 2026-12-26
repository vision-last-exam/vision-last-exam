#!/usr/bin/env python3
"""Check duplicate prediction keys through the official verifier."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TASK = Path(__file__).resolve().parents[2]


class DuplicateKeyTests(unittest.TestCase):
    def test_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp) / "logs"
            env = dict(os.environ, VLE_WORKSPACE_DIR=tmp, VLE_LOG_DIR=str(logs),
                       VLE_PYTHON=sys.executable)
            subprocess.run(["bash", str(TASK / "solution/solve.sh")], env=env, check=True)
            answer = Path(tmp) / "answer.json"
            oracle = answer.read_text(encoding="utf-8").strip()
            field = '"froude_number":'
            nested = oracle.replace(field, field + "null," + field, 1)
            cases = {
                "oracle": (oracle, 1),
                "empty first": ('{"estimates":{},' + oracle[1:], 0),
                "empty last": (oracle[:-1] + ',"estimates":{}}', 0),
                "nested measurement": (nested, 0),
            }
            for name, (raw, expected) in cases.items():
                with self.subTest(case=name):
                    answer.write_text(raw, encoding="utf-8")
                    run = subprocess.run(["bash", str(TASK / "tests/test.sh")],
                                         env=env, capture_output=True)
                    self.assertEqual(run.returncode, 0)
                    self.assertEqual((logs / "reward.txt").read_text().strip(), str(expected))
                    report = json.loads((logs / "report.json").read_text(encoding="utf-8"))
                    self.assertIs(report["passed"], bool(expected))
                    if not expected:
                        self.assertIn("duplicate", report["error"].lower())


if __name__ == "__main__":
    unittest.main()
