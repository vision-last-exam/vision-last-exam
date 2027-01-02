#!/usr/bin/env python3
"""Offline structural, metadata, oracle, and zero-pixel baseline checks for `geo-iss-nightday-001`."""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import tempfile
from PIL import Image

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "ground_truth.json"
SOLVE_SH = TASK_DIR / "solution" / "solve.sh"
TEST_SH = TASK_DIR / "tests" / "test.sh"


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    landmarks = gt["landmarks"]
    assert set(landmarks.keys()) == {"scene_01", "scene_02", "scene_03"}

    # 1. Verify assets dimensions, zero EXIF, zero non-media sidecar files
    found_files = sorted(p.relative_to(ASSETS_DIR).as_posix() for p in ASSETS_DIR.rglob("*") if p.is_file())
    expected_files = sorted(
        f"scene_{i:02d}/{fn}" for i in (1, 2, 3) for fn in ("night_query.jpg", "day_map.jpg")
    )
    assert found_files == expected_files, f"Asset mismatch: {found_files} vs {expected_files}"

    for sid in ("scene_01", "scene_02", "scene_03"):
        with Image.open(ASSETS_DIR / sid / "night_query.jpg") as im_n:
            assert im_n.size == (960, 768), f"{sid} night_query size {im_n.size}"
            assert not im_n.getexif(), f"{sid} night_query has EXIF!"
        with Image.open(ASSETS_DIR / sid / "day_map.jpg") as im_d:
            assert im_d.size == (1400, 1400), f"{sid} day_map size {im_d.size}"
            assert not im_d.getexif(), f"{sid} day_map has EXIF!"
        for pid in ("P1", "P2", "P3"):
            x, y = landmarks[sid][pid]
            assert 150.0 <= x <= 1250.0 and 150.0 <= y <= 1250.0, f"GT near border: {sid}/{pid} {(x, y)}"

    # 2. Verify oracle solve.sh -> reward = 1
    with tempfile.TemporaryDirectory() as td:
        ws = pathlib.Path(td) / "ws"
        logs = pathlib.Path(td) / "logs"
        ws.mkdir()
        logs.mkdir()
        env = os.environ.copy()
        env["VLE_WORKSPACE_DIR"] = str(ws)
        env["VLE_LOG_DIR"] = str(logs)
        subprocess.run(["bash", str(SOLVE_SH)], env=env, check=True)
        subprocess.run(["bash", str(TEST_SH)], env=env, check=True)
        reward = int((logs / "reward.txt").read_text(encoding="utf-8").strip())
        rep = json.loads((logs / "report.json").read_text(encoding="utf-8"))
        assert reward == 1 and rep["within_tol"] == 9 and rep["mean_err_px"] == 0.0, f"Oracle failed: {rep}"

    # 3. Verify blind center-guess baseline -> reward = 0 (0/9)
    with tempfile.TemporaryDirectory() as td:
        ws = pathlib.Path(td) / "ws"
        logs = pathlib.Path(td) / "logs"
        ws.mkdir()
        logs.mkdir()
        center_sub = {
            "landmarks": {
                sid: {pid: [700.0, 700.0] for pid in ("P1", "P2", "P3")}
                for sid in ("scene_01", "scene_02", "scene_03")
            }
        }
        (ws / "answer.json").write_text(json.dumps(center_sub), encoding="utf-8")
        env = os.environ.copy()
        env["VLE_WORKSPACE_DIR"] = str(ws)
        env["VLE_LOG_DIR"] = str(logs)
        subprocess.run(["bash", str(TEST_SH)], env=env, check=True)
        reward = int((logs / "reward.txt").read_text(encoding="utf-8").strip())
        rep = json.loads((logs / "report.json").read_text(encoding="utf-8"))
        assert reward == 0 and rep["within_tol"] == 0, f"Blind center guess unexpectedly hit: {rep}"

    print("ALL AUTHORING CHECKS PASSED (assets=6, zero EXIF, oracle=1.0, blind_center=0/9).")


if __name__ == "__main__":
    main()
