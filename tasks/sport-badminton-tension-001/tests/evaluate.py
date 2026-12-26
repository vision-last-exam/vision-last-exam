#!/usr/bin/env python3
"""Deterministic verifier for sport-badminton-tension-001."""
import argparse
import json
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()

    gt_d = json.loads(args.gt.read_text(encoding="utf-8"))
    gt = [int(x) for x in gt_d["ascending_order"]]
    n = len(gt)
    report = {"task": f"vle/{gt_d['task_id']}", "valid_format": False, "continuous_score": 0.0, "reward": 0, "gt": gt, "pred": None, "error": None}

    if not args.pred.exists():
        report["error"] = f"missing prediction file: {args.pred}"
    else:
        try:
            data = json.loads(args.pred.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("ascending_order"), list):
                raise ValueError("expected JSON object with list 'ascending_order'")
            pred = data["ascending_order"]
            if not all(type(x) is int for x in pred):
                raise ValueError("ascending_order must contain only integer clip IDs")
            report["pred"] = pred
            if sorted(pred) == list(range(1, n + 1)):
                report["valid_format"] = True
                pos = {v: i for i, v in enumerate(pred)}
                pairs = n * (n - 1) // 2
                concordant = sum(1 for i in range(n) for j in range(i + 1, n) if pos[gt[i]] < pos[gt[j]])
                report["continuous_score"] = round(concordant / pairs, 4)
                report["reward"] = 1 if pred == gt else 0
            else:
                report["error"] = f"ascending_order must be a permutation of 1..{n}"
        except Exception as exc:
            report["error"] = f"parse error: {exc}"

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
