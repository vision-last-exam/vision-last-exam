#!/usr/bin/env python3
"""Strict evaluator for ind-pulley-phase-001."""
import argparse
import json
import math
from decimal import Decimal
from pathlib import Path


def write_outputs(reward_path: Path, report_path: Path, reward: float, report: dict):
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{int(round(reward))}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))


def circ_diff(a: float, b: float, mod: float) -> float:
    d = abs((a % mod) - (b % mod))
    return min(d, mod - d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    pred_path = Path(args.pred)

    if not pred_path.exists():
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": "answer.json missing"})
        return
    try:
        ans = json.loads(pred_path.read_text(encoding="utf-8"), parse_float=Decimal)
    except Exception as exc:
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": f"invalid json: {exc}"})
        return
    if not isinstance(ans, dict):
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": "answer must be JSON object"})
        return

    dir_ok = str(ans.get("rotation_direction", "")).strip().lower() == gt["rotation_direction"]
    order = ans.get("clicks_per_revolution")
    order_ok = type(order) is int and order == gt["clicks_per_revolution"]
    try:
        phase_err = circ_diff(float(ans.get("lug_trigger_phase_deg")), float(gt["lug_trigger_phase_deg"]), float(gt["phase_mod_deg"]))
        phase_ok = phase_err <= float(gt["phase_tol_deg"])
    except Exception:
        phase_err = None
        phase_ok = False

    rpms_pred = ans.get("stroke_rpms")
    rpm_checks = {}
    all_rpms_ok = isinstance(rpms_pred, dict)
    if isinstance(rpms_pred, dict):
        for wid, ref_rpm in gt["stroke_rpms"].items():
            try:
                # Parse decimal values exactly and compare against the inclusive
                # bounds before converting to floats for the diagnostic report.
                val = Decimal(str(rpms_pred[wid]))
                if not val.is_finite() or not math.isfinite(float(val)):
                    raise ValueError("RPM must be finite")
                ref = Decimal(str(ref_rpm))
                tol = Decimal(str(gt["rpm_rel_tol"]))
                ok = ref * (1 - tol) <= val <= ref * (1 + tol)
                rel = abs(val - ref) / ref
                rpm_checks[wid] = {"pred": float(val), "ref": ref_rpm, "rel_err": round(float(rel), 4), "ok": ok}
                if not ok:
                    all_rpms_ok = False
            except Exception:
                rpm_checks[wid] = {"pred": None, "ref": ref_rpm, "ok": False}
                all_rpms_ok = False

    reward = 1.0 if (dir_ok and order_ok and phase_ok and all_rpms_ok) else 0.0
    write_outputs(
        Path(args.reward), Path(args.report), reward,
        {
            "reward": int(reward),
            "dir_ok": dir_ok,
            "order_ok": order_ok,
            "phase_ok": phase_ok,
            "phase_err_deg": round(phase_err, 2) if phase_err is not None else None,
            "all_rpms_ok": all_rpms_ok,
            "rpm_checks": rpm_checks,
        },
    )


if __name__ == "__main__":
    main()
