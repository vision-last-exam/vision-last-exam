"""Exercise the real verifier CLI using disposable files and a toy reference."""

import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "tests" / "evaluate.py"


class VerifierTest(unittest.TestCase):
    def test_large_answers(self):
        evaluate = runpy.run_path(str(SCRIPT))["evaluate"]
        valid = b'{"example":{"pairs":[["a","b"]],"singles":[]}}'
        wrong = b'{"example":{"pairs":[],"singles":["a","b"]}}'
        with tempfile.TemporaryDirectory() as tmp:
            gt, pred = Path(tmp) / "gt.json", Path(tmp) / "answer.json"
            gt.write_bytes(valid)
            for raw, expected in ((valid, 1), (wrong, 0)):
                pred.write_bytes(raw.ljust(2**21, b" "))
                report = evaluate(gt, pred)
                self.assertTrue(report["valid_format"])
                self.assertEqual(report["reward"], expected)

    def test_malformed_utf8(self):
        valid = b'{"example":{"pairs":[],"singles":["mark"]}}'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "gt.json").write_bytes(valid)
            for raw in (b"\xff", valid.replace(b"mark", b"m\xc3("), valid + b"\xe2\x82"):
                with self.subTest(raw=raw):
                    (root / "answer.json").write_bytes(raw)
                    for name in ("reward.txt", "report.json"):
                        (root / name).unlink(missing_ok=True)
                    result = subprocess.run(
                        [sys.executable, "-I", "-B", str(SCRIPT), "--gt", "gt.json",
                         "--pred", "answer.json", "--reward", "reward.txt",
                         "--report", "report.json"],
                        cwd=root, capture_output=True, timeout=15,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual((root / "reward.txt").read_bytes(), b"0\n")
                    report = json.loads((root / "report.json").read_bytes())
                    self.assertEqual(report, {
                        "reward": 0, "valid_format": False, "error": "Invalid UTF-8 JSON."
                    })
                    self.assertEqual(json.loads(result.stdout), report)


if __name__ == "__main__":
    unittest.main()
