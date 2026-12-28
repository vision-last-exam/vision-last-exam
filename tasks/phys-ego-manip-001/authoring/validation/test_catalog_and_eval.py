#!/usr/bin/env python3
"""Regression checks for phys-ego-manip-001 reference catalog and verifier."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

TASK_DIR = Path(__file__).resolve().parents[2]
ASSETS_DIR = TASK_DIR / "environment" / "assets"
CLIPS_JSON = ASSETS_DIR / "clips.json"
OBJECTS_JSON = ASSETS_DIR / "objects.json"
REFS_DIR = ASSETS_DIR / "references"
TEST_SH = TASK_DIR / "tests" / "test.sh"
GT_JSON = TASK_DIR / "tests" / "gt.json"
SOLVE_SH = TASK_DIR / "solution" / "solve.sh"


def _load_oracle() -> dict:
    source = SOLVE_SH.read_text(encoding="utf-8")
    match = re.search(r"^\{", source, re.M)
    if match is None:
        raise ValueError("Could not locate JSON heredoc in solution/solve.sh")
    oracle, _ = json.JSONDecoder().raw_decode(source[match.start():])
    return oracle


def _run_eval(raw_answer: str | None) -> tuple[int, int, dict]:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        log = root / "log"
        log.mkdir()
        if raw_answer is not None:
            (root / "answer.json").write_text(raw_answer, encoding="utf-8")
        env = dict(
            os.environ,
            VLE_WORKSPACE_DIR=str(root),
            VLE_LOG_DIR=str(log),
            VLE_PYTHON=sys.executable,
        )
        proc = subprocess.run(
            ["bash", str(TEST_SH)],
            env=env,
            capture_output=True,
            text=True,
        )
        reward = int((log / "reward.txt").read_text(encoding="utf-8").strip())
        report = json.loads((log / "report.json").read_text(encoding="utf-8"))
        return proc.returncode, reward, report


class CatalogAndEvaluatorTests(unittest.TestCase):
    def test_reference_catalog_complete_and_clean(self):
        clips = json.loads(CLIPS_JSON.read_text(encoding="utf-8"))["clips"]
        objects = json.loads(OBJECTS_JSON.read_text(encoding="utf-8"))["objects"]

        clip_objects: set[str] = set()
        for cid, meta in clips.items():
            present = set(meta["present_objects"])
            self.assertIn(meta["primary_target"], present, f"{cid}: primary_target not in present_objects")
            clip_objects |= present

        catalog_objects = set(objects.keys())
        self.assertEqual(
            clip_objects,
            catalog_objects,
            f"Mismatch between clips.json and objects.json: "
            f"missing={sorted(clip_objects - catalog_objects)}, "
            f"extra={sorted(catalog_objects - clip_objects)}",
        )

        referenced_files: set[Path] = set()
        for name, entry in objects.items():
            rel = entry["reference_crop"]
            img_path = (ASSETS_DIR / rel).resolve()
            self.assertTrue(img_path.is_file(), f"Missing reference image for {name}: {img_path}")
            raw = img_path.read_bytes()
            self.assertTrue(raw.startswith(b"\xff\xd8"), f"{img_path.name} is not a JPEG")
            self.assertNotIn(b"Exif\x00\x00", raw, f"{img_path.name} contains EXIF metadata")
            self.assertGreater(len(raw), 1000, f"{img_path.name} unexpectedly small")
            referenced_files.add(img_path)

        disk_files = {p.resolve() for p in REFS_DIR.glob("*.jpg")}
        self.assertEqual(referenced_files, disk_files, "references/*.jpg must match objects.json 1-to-1")

    def test_evaluator_oracle_and_edge_cases(self):
        oracle = _load_oracle()
        gt = json.loads(GT_JSON.read_text(encoding="utf-8"))

        rc, reward, rep = _run_eval(json.dumps(oracle))
        self.assertEqual((rc, reward, rep["error"]), (0, 1, None))

        # Exact inclusive boundaries
        exact = copy.deepcopy(oracle)
        c1 = gt["clips"]["clip_01"]
        t_lim = max(gt["tolerances"]["tortuosity_abs_floor"], gt["tolerances"]["tortuosity_rel"] * c1["path_tortuosity_ratio"])
        exact["clips"]["clip_01"]["path_tortuosity_ratio"] = c1["path_tortuosity_ratio"] + t_lim
        exact["clips"]["clip_01"]["net_rotation_deg"] = c1["net_rotation_deg"] + gt["tolerances"]["net_rotation_deg"]
        rc, reward, _ = _run_eval(json.dumps(exact))
        self.assertEqual((rc, reward), (0, 1))

        # Oversized JSON integer should not crash evaluator
        huge = "1" + ("0" * 400)
        raw_huge = json.dumps(oracle).replace(
            f'"path_tortuosity_ratio": {oracle["clips"]["clip_01"]["path_tortuosity_ratio"]}',
            f'"path_tortuosity_ratio": {huge}',
            1,
        )
        rc, reward, _ = _run_eval(raw_huge)
        self.assertEqual((rc, reward), (0, 0))

        # Missing file exits 0 with reward 0
        rc, reward, _ = _run_eval(None)
        self.assertEqual((rc, reward), (0, 0))


if __name__ == "__main__":
    unittest.main()
