#!/usr/bin/env python3
"""Regression controls for the actual Harbor shell entrypoints; stdlib only."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

TASK_DIR = Path(__file__).resolve().parent.parent


class WordBoundaryRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.truth = json.loads((TASK_DIR / "tests/gt.json").read_text(encoding="utf-8"))["text"]

    def judge(self, text=None, oracle=False):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            workspace = root / "workspace"
            workspace.mkdir()
            logs = root / "logs"
            env = dict(os.environ, VLE_WORKSPACE_DIR=str(workspace), VLE_LOG_DIR=str(logs))
            if oracle:
                subprocess.run(["bash", str(TASK_DIR / "solution/solve.sh")], env=env, check=True)
            elif text is not None:
                (workspace / "answer.json").write_text(json.dumps({"text": text}), encoding="utf-8")
            proc = subprocess.run(["bash", str(TASK_DIR / "tests/test.sh")], env=env,
                                  capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            report = json.loads((logs / "report.json").read_text(encoding="utf-8"))
            reward = int((logs / "reward.txt").read_text(encoding="ascii").strip())
            self.assertEqual(report["reward"], reward)
            return reward, report

    def test_oracle_and_missing(self):
        self.assertEqual(self.judge(oracle=True)[0], 1)
        self.assertEqual(self.judge()[0], 0)

    def test_supported_prosign_and_whitespace_aliases(self):
        for alias in ("+", "<AR>", "[AR]", "AR"):
            with self.subTest(alias=alias):
                candidate = " \t" + self.truth.lower().replace(" + ", f"  {alias}\n") + "\t  "
                reward, report = self.judge(candidate)
                self.assertEqual(reward, 1)
                self.assertTrue(report["symbol_exact_match"])
                self.assertTrue(report["word_sequence_exact_match"])
                self.assertEqual(report["cer"], 0.0)

    def test_wrong_word_boundaries_with_identical_symbols(self):
        words = self.truth.split()
        controls = [
            "".join(words),                               # no word gaps
            words[0] + words[1] + " " + " ".join(words[2:]),  # one missed gap
            words[0][:-1] + " " + words[0][-1] + words[1] + " " + " ".join(words[2:]),  # shifted gap
            " ".join([words[0][:-1], words[0][-1], *words[1:]]),  # extra gap
        ]
        for candidate in controls:
            with self.subTest(candidate=candidate):
                reward, report = self.judge(candidate)
                self.assertEqual(reward, 0)
                self.assertTrue(report["symbol_exact_match"])
                self.assertFalse(report["word_sequence_exact_match"])
                self.assertFalse(report["exact_match"])
                self.assertEqual(report["cer"], 0.0)

    def test_wrong_symbol(self):
        candidate = ("A" if self.truth[0] != "A" else "B") + self.truth[1:]
        reward, report = self.judge(candidate)
        self.assertEqual(reward, 0)
        self.assertFalse(report["symbol_exact_match"])
        self.assertFalse(report["word_sequence_exact_match"])
        self.assertGreater(report["cer"], 0.0)


if __name__ == "__main__":
    unittest.main()
