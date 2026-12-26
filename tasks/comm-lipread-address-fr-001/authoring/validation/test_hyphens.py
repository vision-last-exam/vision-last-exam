#!/usr/bin/env python3
"""Exercise word separators through the official verifier without embedding the answer."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TASK = Path(__file__).resolve().parents[2]


class HyphenTests(unittest.TestCase):
    def test_word_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            logs = Path(tmp) / "logs"
            env = dict(os.environ, VLE_WORKSPACE_DIR=tmp, VLE_LOG_DIR=str(logs),
                       VLE_PYTHON=sys.executable)
            subprocess.run(["bash", str(TASK / "solution/solve.sh")], env=env, check=True)
            answer = Path(tmp) / "answer.json"
            text = json.loads(answer.read_text(encoding="utf-8"))["transcript"]
            self.assertIn(" ", text)

            # Vary only one existing boundary. Punctuation removal still joins words.
            separators = (" ", "-", "\u2010", "\u2011", "\u2013", "\u2014", "/")
            for sep in (*separators, "", ","):
                with self.subTest(separator=ascii(sep)):
                    expected = sep in separators
                    value = text.replace(" ", sep, 1)
                    answer.write_text(json.dumps({"transcript": value}), encoding="utf-8")
                    result = subprocess.run(["bash", str(TASK / "tests/test.sh")],
                                            env=env, capture_output=True)
                    self.assertEqual(result.returncode, 0)
                    self.assertEqual((logs / "reward.txt").read_text().strip(), str(int(expected)))
                    report = json.loads((logs / "report.json").read_text(encoding="utf-8"))
                    self.assertIs(report["exact_match"], expected)
                    self.assertIs(report["word_edit_distance"] == 0, expected)


if __name__ == "__main__":
    unittest.main()
