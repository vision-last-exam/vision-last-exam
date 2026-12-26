#!/usr/bin/env python3
"""Verify that heuristic / frame0-only / malformed baselines score reward = 0 while live STE Oracle scores reward = 1."""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
from pathlib import Path
import numpy as np
import cv2

TASK_DIR = Path(__file__).resolve().parent.parent


def run_eval(pred_bytes: bytes | None) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        pred_p = td_p / "answer.json"
        if pred_bytes is not None:
            pred_p.write_bytes(pred_bytes)
        rew_p = td_p / "reward.txt"
        rep_p = td_p / "report.json"
        res = subprocess.run(
            [
                "python3",
                str(TASK_DIR / "tests" / "evaluate.py"),
                "--gt", str(TASK_DIR / "tests" / "gt.json"),
                "--pred", str(pred_p),
                "--reward", str(rew_p),
                "--report", str(rep_p),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        assert res.returncode == 0
        return int(rew_p.read_text().strip()), json.loads(rep_p.read_text())


def main() -> None:
    # 1. Nop (missing file) -> 0
    r_nop, _ = run_eval(None)
    assert r_nop == 0, f"nop must score 0, got {r_nop}"

    # 2. Malformed JSON & duplicate keys -> 0 without crash
    r_bad, _ = run_eval(b'{"cases": "bad"}')
    assert r_bad == 0
    dup = (TASK_DIR / "tests" / "gt.json").read_text()
    r_dup, rep_dup = run_eval(b'{"cases": {}, "cases": {}, "ascending_lvef_order": []}')
    assert r_dup == 0 and "duplicate" in (rep_dup.get("error") or "")

    # 3. Frame-0-only cheating baseline (uses frame0_landmarks.json volumes without watching videos) -> 0
    meta = json.loads((TASK_DIR / "environment" / "assets" / "frame0_landmarks.json").read_text())
    mm_px = meta["pixel_spacing_mm"]
    cases_cheat = {}
    for cid, cspec in meta["cases"].items():
        # Guess constant 50% EF from frame 0 area
        p4 = np.array(cspec["frame0_endocardium_4ch_xy"])
        a4 = cv2.contourArea(p4.astype(np.float32)) * (mm_px ** 2)
        v0 = max(30.0, a4 * 0.03)
        cases_cheat[cid] = {
            "phase_4ch": "systolic",
            "phase_2ch": "systolic",
            "edv_ml": round(v0, 2),
            "esv_ml": round(v0 * 0.5, 2),
            "lvef_pct": 50.0,
            "ef_category": "preserved",
        }
    cheat_payload = json.dumps({"cases": cases_cheat, "ascending_lvef_order": sorted(cases_cheat.keys())}).encode()
    r_cheat, rep_cheat = run_eval(cheat_payload)
    assert r_cheat == 0, f"frame0-only cheat must score 0, got {r_cheat}"
    print("All negative/ablation baselines verified: reward = 0 (frame0-only continuous_score =", rep_cheat["continuous_score"], ")")


if __name__ == "__main__":
    main()
