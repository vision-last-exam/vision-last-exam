#!/usr/bin/env python3
"""Strict evaluator for phys-photoelastic-stress-001."""
import argparse
import json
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
    ref = [int(x) for x in gt["ascending_load_order"]]
    pred_path = Path(args.pred)

    if not pred_path.exists():
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": "answer.json missing"})
        return
    try:
        ans = json.loads(pred_path.read_text(encoding="utf-8"))
    except Exception as exc:
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": f"invalid json: {exc}"})
        return

    pred = ans.get("ascending_load_order") if isinstance(ans, dict) else None
    if not isinstance(pred, list):
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": "missing ascending_load_order list"})
        return
    if not all(type(x) is int for x in pred):
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": "non-integer entries"})
        return

    if sorted(pred) != sorted(ref):
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": "not a valid permutation of 1..8"})
        return

    exact = (pred == ref)
    # Kendall tau concordance for diagnostics
    pos_ref = {v: i for i, v in enumerate(ref)}
    conc = sum(1 for i in range(len(pred)) for j in range(i + 1, len(pred)) if pos_ref[pred[i]] < pos_ref[pred[j]])
    total_pairs = len(pred) * (len(pred) - 1) // 2
    tau = 2.0 * conc / total_pairs - 1.0
    write_outputs(
        Path(args.reward), Path(args.report), 1.0 if exact else 0.0,
        {"reward": 1 if exact else 0, "exact": exact, "kendall_tau": round(tau, 4), "pred": pred},
    )


if __name__ == "__main__":
    main()
