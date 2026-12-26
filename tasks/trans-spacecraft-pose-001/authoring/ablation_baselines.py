#!/usr/bin/env python3
"""Verify that nop, malformed, duplicate-key, bool-spoofed, and heuristic baselines score reward = 0."""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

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
    # 1. Missing output (nop) -> 0
    r_nop, _ = run_eval(None)
    assert r_nop == 0, f"nop must score 0, got {r_nop}"

    # 2. Malformed JSON -> 0 without crash
    r_bad, _ = run_eval(b"{not valid json")
    assert r_bad == 0
    r_wrong, _ = run_eval(b'{"maneuvers": []}')
    assert r_wrong == 0

    # 3. Duplicate keys -> 0
    r_dup, rep_dup = run_eval(b'{"maneuvers": {}, "maneuvers": {}}')
    assert r_dup == 0 and "duplicate" in (rep_dup.get("error") or "")

    # 4. Boolean masquerading as number -> 0
    prior = json.loads((TASK_DIR / "environment" / "assets" / "navigation_prior.json").read_text())
    tgts = ["target_A", "target_B", "target_C", "target_D", "target_E", "target_F"]
    bool_man = {}
    for i, rid in enumerate(sorted(prior["references"].keys())):
        bool_man[rid] = {
            "matched_target": tgts[i],
            "relative_rotation_deg": True,
            "target_range_m": 3.5,
            "radial_motion": "approaching",
        }
    r_bool, rep_bool = run_eval(json.dumps({"maneuvers": bool_man}).encode())
    assert r_bool == 0 and "finite numbers" in (rep_bool.get("error") or "")

    # 5. Non-bijective duplicate target -> 0
    dup_tgt = {}
    for rid in sorted(prior["references"].keys()):
        dup_tgt[rid] = {
            "matched_target": "target_A",
            "relative_rotation_deg": 10.0,
            "target_range_m": 3.5,
            "radial_motion": "approaching",
        }
    r_dupt, rep_dupt = run_eval(json.dumps({"maneuvers": dup_tgt}).encode())
    assert r_dupt == 0 and "bijection" in (rep_dupt.get("error") or "")

    # 6. Constant / identity-order heuristic baseline -> 0
    const_man = {}
    for i, rid in enumerate(sorted(prior["references"].keys())):
        d_ref = float(prior["references"][rid]["ref_range_m"])
        const_man[rid] = {
            "matched_target": tgts[i],
            "relative_rotation_deg": 10.0,
            "target_range_m": d_ref,
            "radial_motion": "approaching",
        }
    r_const, rep_const = run_eval(json.dumps({"maneuvers": const_man}).encode())
    assert r_const == 0, f"constant heuristic must score 0, got {r_const}"

    print(
        "All Task 2 negative/ablation baselines verified: reward = 0 "
        f"(identity+constant continuous_score = {rep_const['continuous_score']})"
    )


if __name__ == "__main__":
    main()
