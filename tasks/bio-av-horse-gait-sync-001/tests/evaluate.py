#!/usr/bin/env python3
import argparse, json
from pathlib import Path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    gt_map = gt["mapping"]
    valid_vals = set(gt_map.values())

    report = {"task_id": gt["task_id"], "total": len(gt_map), "correct": 0, "continuous_score": 0.0, "reward": 0}
    pred_p = Path(args.pred)
    if not pred_p.exists():
        report["error"] = "answer.json not found"
        Path(args.reward).write_text("0\n", encoding="utf-8")
        Path(args.report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        return

    try:
        pred = json.loads(pred_p.read_text(encoding="utf-8"))
    except Exception as e:
        report["error"] = f"invalid json: {e}"
        Path(args.reward).write_text("0\n", encoding="utf-8")
        Path(args.report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        return

    pmap = pred.get("mapping") if isinstance(pred, dict) else None
    if not isinstance(pmap, dict):
        report["error"] = "missing mapping dict"
        Path(args.reward).write_text("0\n", encoding="utf-8")
        Path(args.report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        return

    vals = [pmap.get(k) for k in gt_map]
    is_bijection = (
        all(isinstance(v, str) for v in vals)
        and len(set(vals)) == len(gt_map)
        and set(vals) == valid_vals
    )
    correct = sum(1 for k, v in gt_map.items() if pmap.get(k) == v)
    passed = (correct >= gt.get("pass_min_correct", len(gt_map))) and is_bijection
    report["correct"] = correct
    report["is_bijection"] = is_bijection
    report["continuous_score"] = round(correct / len(gt_map), 4)
    report["reward"] = 1 if passed else 0

    Path(args.reward).write_text(f"{report['reward']}\n", encoding="utf-8")
    Path(args.report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
