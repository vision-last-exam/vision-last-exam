#!/usr/bin/env python3
"""Verify that nop, malformed, duplicate-key, bool-spoofed, 180-deg-flipped, and heuristic baselines score reward = 0."""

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
    gt = json.loads((TASK_DIR / "tests" / "gt.json").read_text())
    qids = sorted(gt["queries"].keys())
    specs = [f"specimen_{c}" for c in ("A", "B", "C", "D", "E", "F", "G")]

    # 1. Missing output (nop) -> 0
    r_nop, _ = run_eval(None)
    assert r_nop == 0

    # 2. Malformed JSON -> 0 without crash
    r_bad, _ = run_eval(b"{broken json")
    assert r_bad == 0
    r_wrong, _ = run_eval(b'{"queries": []}')
    assert r_wrong == 0

    # 3. Duplicate keys -> 0
    r_dup, rep_dup = run_eval(b'{"queries": {}, "queries": {}}')
    assert r_dup == 0 and "duplicate" in (rep_dup.get("error") or "")

    # 4. Boolean masquerading as number -> 0
    bool_q = {
        qid: {"matched_specimen": specs[i], "rotation_cw_deg": False}
        for i, qid in enumerate(qids)
    }
    r_bool, rep_bool = run_eval(json.dumps({"queries": bool_q}).encode())
    assert r_bool == 0 and "finite number" in (rep_bool.get("error") or "")

    # 5. Non-bijective duplicate specimen -> 0
    dup_s = {
        qid: {"matched_specimen": "specimen_A", "rotation_cw_deg": 45.0}
        for qid in qids
    }
    r_dups, rep_dups = run_eval(json.dumps({"queries": dup_s}).encode())
    assert r_dups == 0 and "bijection" in (rep_dups.get("error") or "")

    # 6. Identity order + constant angle -> 0
    const_q = {
        qid: {"matched_specimen": specs[i], "rotation_cw_deg": 0.0}
        for i, qid in enumerate(qids)
    }
    r_const, rep_const = run_eval(json.dumps({"queries": const_q}).encode())
    assert r_const == 0 and rep_const["continuous_score"] == 0.0

    # 7. Exact bijection but 180-deg seam-symmetry ambiguity flip -> 0
    flip180_q = {
        qid: {
            "matched_specimen": gt["queries"][qid]["matched_specimen"],
            "rotation_cw_deg": (gt["queries"][qid]["rotation_cw_deg"] + 180.0) % 360.0,
        }
        for qid in qids
    }
    r_flip, rep_flip = run_eval(json.dumps({"queries": flip180_q}).encode())
    assert r_flip == 0 and rep_flip["match_passes"] == 7 and rep_flip["rotation_passes"] == 0

    print(
        "All Task 3 negative/ablation baselines verified: reward = 0 "
        f"(identity continuous_score={rep_const['continuous_score']}, "
        f"180-deg-flip rotation_passes={rep_flip['rotation_passes']}/7)"
    )


if __name__ == "__main__":
    main()
