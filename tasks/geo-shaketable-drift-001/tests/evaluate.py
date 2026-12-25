#!/usr/bin/env python3
"""Strict evaluator for geo-shaketable-drift-001."""
import argparse
import json
from fractions import Fraction
from pathlib import Path


def write_outputs(reward_path: Path, report_path: Path, reward: float, report: dict):
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{int(round(reward))}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))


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
        ans = json.loads(pred_path.read_text(encoding="utf-8"))
    except Exception as exc:
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": f"invalid json: {exc}"})
        return
    if not isinstance(ans, dict):
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": "answer must be JSON object"})
        return

    ref_order = [int(x) for x in gt["ascending_frequency_order"]]
    pred_order = ans.get("ascending_frequency_order")
    order_ok = (isinstance(pred_order, list)
                and all(type(x) is int for x in pred_order)
                and pred_order == ref_order)

    tol = float(gt.get("freq_tol_hz", 0.20))
    freqs_pred = ans.get("run_frequencies_hz")
    freq_checks = {}
    all_freqs_ok = isinstance(freqs_pred, dict)
    if isinstance(freqs_pred, dict):
        for rid, ref_hz in gt["run_frequencies_hz"].items():
            try:
                val = float(freqs_pred[rid])
                err = abs(val - float(ref_hz))
                ok = abs(Fraction(str(val)) - Fraction(str(ref_hz))) <= Fraction(str(tol))
                freq_checks[rid] = {"pred": val, "ref": ref_hz, "err_hz": round(err, 3), "ok": ok}
                if not ok:
                    all_freqs_ok = False
            except Exception:
                freq_checks[rid] = {"pred": None, "ref": ref_hz, "ok": False}
                all_freqs_ok = False

    res_pred = ans.get("resonance_runs")
    res_ok = isinstance(res_pred, dict) and all(
        type(res_pred.get(k)) is int and res_pred[k] == v
        for k, v in gt["resonance_runs"].items()
    )

    reward = 1.0 if (order_ok and all_freqs_ok and res_ok) else 0.0
    write_outputs(
        Path(args.reward), Path(args.report), reward,
        {
            "reward": int(reward),
            "order_ok": order_ok,
            "all_freqs_ok": all_freqs_ok,
            "res_ok": res_ok,
            "freq_checks": freq_checks,
        },
    )


if __name__ == "__main__":
    main()
