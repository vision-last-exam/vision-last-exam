#!/usr/bin/env python3
"""Strict joint verifier for sport-carom-cushions-001 (v3).

Per clip, requires BOTH:
  1. Exact ordered 3-cushion sequence `cushions` over {"T", "B", "L", "R"}.
  2. Normalized 3rd-cushion impact coordinate `c3_pos` in [0.0, 1.0] within +/- 0.05.
Strict all-or-nothing reward: 1 only if all 10/10 clips pass both checks, else 0.
"""
import argparse
import json
import math
from pathlib import Path

EXPECTED_KEYS = [f"clip_{i:02d}" for i in range(1, 11)]
VALID_RAILS = {"T", "B", "L", "R"}
C3_TOL = 0.05


def _no_dups(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate JSON key: {k}")
        obj[k] = v
    return obj


def _no_bad_const(val):
    raise ValueError(f"Disallowed JSON constant: {val}")


def _write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--reward-dir", required=False)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt_path = Path(args.gt)
    pred_path = Path(args.pred)
    reward_path = Path(args.reward)
    report_path = Path(args.report)

    gt = json.loads(gt_path.read_text(encoding="utf-8"))["predictions"]

    try:
        raw = pred_path.read_text(encoding="utf-8")
        raw.encode("utf-8")
        data = json.loads(raw, object_pairs_hook=_no_dups, parse_constant=_no_bad_const)
    except Exception as exc:
        _write_outputs(reward_path, report_path, 0, {
            "ok": False, "error": str(exc), "seq_correct": 0, "joint_correct": 0, "total": 10, "reward": 0
        })
        return

    if not isinstance(data, dict) or list(data.keys()) != ["predictions"]:
        _write_outputs(reward_path, report_path, 0, {
            "ok": False, "error": "Root must be {'predictions': {...}}",
            "seq_correct": 0, "joint_correct": 0, "total": 10, "reward": 0
        })
        return

    preds = data["predictions"]
    if not isinstance(preds, dict) or set(preds.keys()) != set(EXPECTED_KEYS):
        _write_outputs(reward_path, report_path, 0, {
            "ok": False, "error": "Must contain exactly clip_01..clip_10",
            "seq_correct": 0, "joint_correct": 0, "total": 10, "reward": 0
        })
        return

    seq_correct = 0
    joint_correct = 0
    c3_errs = []
    per_clip = {}
    for k in EXPECTED_KEYS:
        val = preds[k]
        if not isinstance(val, dict) or set(val.keys()) != {"cushions", "c3_pos"}:
            _write_outputs(reward_path, report_path, 0, {
                "ok": False, "error": f"{k} must have exactly keys 'cushions' and 'c3_pos'",
                "seq_correct": 0, "joint_correct": 0, "total": 10, "reward": 0
            })
            return
        cush = val["cushions"]
        c3 = val["c3_pos"]
        if not isinstance(cush, list) or len(cush) != 3 or not all(isinstance(x, str) and x in VALID_RAILS for x in cush):
            _write_outputs(reward_path, report_path, 0, {
                "ok": False, "error": f"Invalid cushions sequence for {k}",
                "seq_correct": 0, "joint_correct": 0, "total": 10, "reward": 0
            })
            return
        if isinstance(c3, bool) or not isinstance(c3, (int, float)):
            _write_outputs(reward_path, report_path, 0, {
                "ok": False, "error": f"Invalid c3_pos for {k} (must be finite float in [0, 1])",
                "seq_correct": 0, "joint_correct": 0, "total": 10, "reward": 0
            })
            return
        if isinstance(c3, int) and not (0 <= c3 <= 1):
            _write_outputs(reward_path, report_path, 0, {
                "ok": False, "error": f"Invalid c3_pos for {k} (must be finite float in [0, 1])",
                "seq_correct": 0, "joint_correct": 0, "total": 10, "reward": 0
            })
            return
        c3_f = float(c3)
        if not math.isfinite(c3_f) or not (0.0 <= c3_f <= 1.0):
            _write_outputs(reward_path, report_path, 0, {
                "ok": False, "error": f"Invalid c3_pos for {k} (must be finite float in [0, 1])",
                "seq_correct": 0, "joint_correct": 0, "total": 10, "reward": 0
            })
            return
        g = gt[k]
        s_ok = (cush == g["cushions"])
        err = abs(c3_f - float(g["c3_pos"]))
        j_ok = s_ok and (err <= C3_TOL)
        if s_ok:
            seq_correct += 1
            c3_errs.append(round(err, 4))
        if j_ok:
            joint_correct += 1
        per_clip[k] = {"seq_ok": s_ok, "c3_err": round(err, 4), "joint_ok": j_ok}

    reward = 1 if joint_correct == len(EXPECTED_KEYS) else 0
    report = {
        "ok": True,
        "seq_correct": seq_correct,
        "joint_correct": joint_correct,
        "total": len(EXPECTED_KEYS),
        "c3_tol": C3_TOL,
        "mean_c3_err_on_seq_hits": round(sum(c3_errs) / len(c3_errs), 4) if c3_errs else None,
        "max_c3_err_on_seq_hits": round(max(c3_errs), 4) if c3_errs else None,
        "reward": reward,
        "per_clip": per_clip,
    }
    _write_outputs(reward_path, report_path, reward, report)


if __name__ == "__main__":
    main()
