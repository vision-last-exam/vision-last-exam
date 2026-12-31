#!/usr/bin/env python3
"""Regression tests for bio-multichannel-mosaic-001 verifier (TASK_DESIGN §4.3)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
EVAL_PY = TESTS_DIR / "evaluate.py"
GT_JSON = TESTS_DIR / "gt.json"


def run_verifier(payload: str | None) -> tuple[int, int, dict]:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        pred = tdp / "answer.json"
        if payload is not None:
            pred.write_text(payload, encoding="utf-8")
        rew = tdp / "reward.txt"
        rep = tdp / "report.json"
        res = subprocess.run(
            [sys.executable, str(EVAL_PY), "--gt", str(GT_JSON), "--pred", str(pred), "--reward", str(rew), "--report", str(rep)],
            capture_output=True,
            text=True,
            check=False,
        )
        return res.returncode, int(rew.read_text(encoding="utf-8").strip()), json.loads(rep.read_text(encoding="utf-8"))


class TestMultichannelMosaicVerifier(unittest.TestCase):
    def setUp(self) -> None:
        self.gt = json.loads(GT_JSON.read_text(encoding="utf-8"))
        self.preds = self.gt["predictions"]
        self.min_req = int(self.gt["min_matched_tiles"])
        self.total = len(self.preds)

    def test_exact_oracle_passes(self) -> None:
        rc, rw, rep = run_verifier(json.dumps({"predictions": self.preds}))
        self.assertEqual(rc, 0)
        self.assertEqual(rw, 1)
        self.assertEqual(rep["full_pose_correct_count"], self.total)

    def test_threshold_36_of_45_and_bijection_enforcement(self) -> None:
        p = json.loads(json.dumps(self.preds))
        keys = sorted(p.keys())
        # Flip mirrored on 9 tiles (45 - 9 = 36 -> exact pass threshold, bijection preserved!)
        for k in keys[:9]:
            p[k]["mirrored"] = not p[k]["mirrored"]
        rc, rw, rep = run_verifier(json.dumps({"predictions": p}))
        self.assertEqual(rc, 0)
        self.assertEqual(rw, 1)
        self.assertEqual(rep["full_pose_correct_count"], 36)

        # Flip 10th tile -> 35 / 45 -> fails (reward = 0)!
        p[keys[9]]["mirrored"] = not p[keys[9]]["mirrored"]
        rc2, rw2, rep2 = run_verifier(json.dumps({"predictions": p}))
        self.assertEqual(rc2, 0)
        self.assertEqual(rw2, 0)
        self.assertEqual(rep2["full_pose_correct_count"], 35)

        # Duplicate slot assignment -> non-bijective -> reward = 0!
        p_dup = json.loads(json.dumps(self.preds))
        p_dup[keys[0]] = dict(p_dup[keys[1]])
        rc3, rw3, rep3 = run_verifier(json.dumps({"predictions": p_dup}))
        self.assertEqual(rc3, 0)
        self.assertEqual(rw3, 0)
        self.assertFalse(rep3["bijective_slots"])

    def test_rejects_huge_int_duplicate_keys_and_malformed(self) -> None:
        self.assertEqual(run_verifier(json.dumps({"predictions": self.preds, " predictions ": {}}))[1], 0)
        huge_int = json.dumps({"predictions": self.preds}).replace('"row": 1', '"row": ' + ("9" * 5000), 1)
        rc, rw, _ = run_verifier(huge_int)
        self.assertEqual(rc, 0)
        self.assertEqual(rw, 0)
        for bad in (None, "", "{bad", "[]"):
            self.assertEqual(run_verifier(bad)[1], 0)


if __name__ == "__main__":
    unittest.main()
