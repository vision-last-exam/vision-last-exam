#!/usr/bin/env python3
"""Unit tests for `phys-chandra-xray-spectroscopy-001/tests/evaluate.py`."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

import sys
TESTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS_DIR))
from evaluate import grade_predictions  # noqa: E402


class TestEvaluateChandra(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.gt = json.loads((TESTS_DIR / "gt.json").read_text(encoding="utf-8"))

    def test_exact_gt_gets_reward_one(self) -> None:
        rw, rep = grade_predictions(copy.deepcopy(self.gt), self.gt)
        self.assertEqual(rw, 1)
        self.assertEqual(rep["cubes_passed"], 12)
        self.assertEqual(rep["probes_passed"], 36)

    def test_within_tolerance_still_passes(self) -> None:
        pred = copy.deepcopy(self.gt)
        for cid, c in pred["cubes"].items():
            c["diffuse_median_energy_kev"] = round(c["diffuse_median_energy_kev"] + 0.07, 3)
            if c["compact_continuum_xy"] is not None:
                c["compact_continuum_xy"] = [c["compact_continuum_xy"][0] + 2.5, c["compact_continuum_xy"][1] - 2.5]
        for pid, p in pred["spectral_probes"].items():
            p["net_hardness_ratio"] = max(-1.0, min(1.0, round(p["net_hardness_ratio"] + 0.09, 3)))
            p["net_median_energy_kev"] = round(p["net_median_energy_kev"] - 0.12, 3)
        rw, rep = grade_predictions(pred, self.gt)
        self.assertEqual(rw, 1)

    def test_null_or_malformed_or_failed_gate_gets_zero(self) -> None:
        self.assertEqual(grade_predictions({}, self.gt)[0], 0)
        bad = copy.deepcopy(self.gt)
        for cid in list(bad["cubes"].keys())[:4]:
            bad["cubes"][cid]["has_interior_compact_continuum"] = not bad["cubes"][cid]["has_interior_compact_continuum"]
        self.assertEqual(grade_predictions(bad, self.gt)[0], 0)


if __name__ == "__main__":
    unittest.main()
