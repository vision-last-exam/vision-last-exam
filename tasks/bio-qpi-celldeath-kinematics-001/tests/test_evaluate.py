#!/usr/bin/env python3
"""Regression tests for bio-qpi-celldeath-kinematics-001 verifier (TASK_DESIGN §4.3)."""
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


class TestQpiCellDeathVerifier(unittest.TestCase):
    def setUp(self) -> None:
        self.gt = json.loads(GT_JSON.read_text(encoding="utf-8"))
        self.preds = self.gt["predictions"]
        self.min_req = int(self.gt["min_matched_cells"])
        self.total = len(self.preds)

    def test_exact_oracle_passes(self) -> None:
        rc, rw, rep = run_verifier(json.dumps({"predictions": self.preds}))
        self.assertEqual(rc, 0)
        self.assertEqual(rw, 1)
        self.assertEqual(rep["full_item_correct_count"], self.total)

    def test_threshold_19_of_24_and_inclusive_6frame_tolerance(self) -> None:
        p = json.loads(json.dumps(self.preds))
        death_keys = [k for k, v in sorted(p.items()) if v["fate"] != "survival"]
        kd = death_keys[0]
        p[kd]["death_frame"] += 6  # exact +6 inclusive tolerance!
        other = [k for k in sorted(p.keys()) if k != kd]
        n_bad = self.total - self.min_req
        for k in other[:n_bad]:
            p[k] = {"fate": "survival", "death_frame": None} if p[k]["fate"] != "survival" else {"fate": "apoptosis", "death_frame": 100}
        rc, rw, rep = run_verifier(json.dumps({"predictions": p}))
        self.assertEqual(rc, 0)
        self.assertEqual(rw, 1)
        self.assertEqual(rep["full_item_correct_count"], self.min_req)

        # Corrupt 1 more -> 18 / 24 -> reward = 0!
        kn = other[n_bad]
        p[kn] = {"fate": "survival", "death_frame": None} if p[kn]["fate"] != "survival" else {"fate": "apoptosis", "death_frame": 100}
        rc2, rw2, rep2 = run_verifier(json.dumps({"predictions": p}))
        self.assertEqual(rc2, 0)
        self.assertEqual(rw2, 0)
        self.assertEqual(rep2["full_item_correct_count"], self.min_req - 1)

    def test_consistency_and_extreme_float_overflow(self) -> None:
        p1 = json.loads(json.dumps(self.preds))
        p1["C01"] = {"fate": "survival", "death_frame": 50}
        self.assertEqual(run_verifier(json.dumps({"predictions": p1}))[1], 0)

        p2 = json.loads(json.dumps(self.preds))
        p2["C01"] = {"fate": "apoptosis", "death_frame": 1e308}
        rc, rw, _ = run_verifier(json.dumps({"predictions": p2}))
        self.assertEqual(rc, 0)
        self.assertEqual(rw, 0)

        self.assertEqual(run_verifier(json.dumps({"predictions": self.preds, " predictions ": {}}))[1], 0)
        for bad in (None, "", "{bad", "[]"):
            self.assertEqual(run_verifier(bad)[1], 0)


if __name__ == "__main__":
    unittest.main()
