#!/usr/bin/env python3
"""Unit tests for `geo-nexrad-dealiasing-mesocyclone-001` verifier."""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS_DIR))
from evaluate import grade_predictions  # noqa: E402

GT_PATH = TESTS_DIR / "gt.json"


class TestNexradVerifier(unittest.TestCase):
    def setUp(self) -> None:
        self.gt = json.loads(GT_PATH.read_text(encoding="utf-8"))

    def _perfect(self) -> dict:
        return {
            "storms": copy.deepcopy(self.gt["storms"]),
            "velocity_probes": copy.deepcopy(self.gt["velocity_probes"]),
        }

    def test_perfect_scores_one(self) -> None:
        r, rep = grade_predictions(self._perfect(), self.gt)
        self.assertEqual(r, 1)
        self.assertEqual(rep["storms_passed"], 12)
        self.assertEqual(rep["probes_passed"], 36)

    def test_thresholds_ten_storms_and_thirtythree_probes(self) -> None:
        sub = self._perfect()
        for sk in ["S01", "S02"]:
            sub["storms"][sk]["p99_precip_speed_mps"] += 8.0
        for pk in ["P01", "P02", "P03"]:
            sub["velocity_probes"][pk]["nyquist_fold_k"] = 2 if sub["velocity_probes"][pk]["nyquist_fold_k"] != 2 else -2
        r_ok, rep_ok = grade_predictions(sub, self.gt)
        self.assertEqual(r_ok, 1)
        self.assertEqual(rep_ok["storms_passed"], 10)
        self.assertEqual(rep_ok["probes_passed"], 33)

        sub["velocity_probes"]["P04"]["dealiased_vel_mps"] += 5.0
        self.assertEqual(grade_predictions(sub, self.gt)[0], 0)

    def test_schema_consistency_enforced(self) -> None:
        bad = self._perfect()
        false_sid = next(k for k, v in bad["storms"].items() if not v["has_tornadic_debris_signature"])
        bad["storms"][false_sid]["tds_vortex_last_xy"] = [100.0, 100.0]
        self.assertEqual(grade_predictions(bad, self.gt)[0], 0)


if __name__ == "__main__":
    unittest.main()
