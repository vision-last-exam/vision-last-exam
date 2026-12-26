#!/usr/bin/env python3
"""Strict evaluator for forensics-coin-ping-001."""
import argparse
import json
from pathlib import Path


def reject_dup_keys(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key: {k}")
        out[k] = v
    return out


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
    ref = {int(c["coin_id"]): c["verdict"] for c in gt["coins"]}
    pred_path = Path(args.pred)

    if not pred_path.exists():
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": "answer.json missing"})
        return
    try:
        ans = json.loads(pred_path.read_text(encoding="utf-8"), object_pairs_hook=reject_dup_keys)
    except Exception as exc:
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": f"invalid json: {exc}"})
        return

    items = ans.get("coins") if isinstance(ans, dict) else None
    if not isinstance(items, list) or len(items) != len(ref):
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": "expected coins list with one entry per ID"})
        return

    pred_map = {}
    for item in items:
        if not isinstance(item, dict) or "coin_id" not in item or "verdict" not in item:
            continue
        cid = item["coin_id"]
        raw_val = item["verdict"]
        if type(cid) is not int or not isinstance(raw_val, str) or cid in pred_map:
            continue
        pred_map[cid] = raw_val.strip().lower()

    if set(pred_map.keys()) != set(ref.keys()):
        write_outputs(
            Path(args.reward), Path(args.report), 0.0,
            {"reward": 0, "reason": f"coin_id mismatch: got {sorted(pred_map.keys())}"},
        )
        return

    correct = sum(1 for k, v in ref.items() if pred_map.get(k) == v)
    reward = 1.0 if correct == len(ref) else 0.0
    write_outputs(
        Path(args.reward), Path(args.report), reward,
        {"reward": int(reward), "correct": correct, "total": len(ref), "accuracy": round(correct / len(ref), 4)},
    )


if __name__ == "__main__":
    main()
