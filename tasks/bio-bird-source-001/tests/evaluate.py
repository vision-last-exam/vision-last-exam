#!/usr/bin/env python3
"""Strict evaluator for bio-bird-source-001."""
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
    ref = {int(c["call_id"]): c["caller"] for c in gt["calls"]}
    pred_path = Path(args.pred)

    if not pred_path.exists():
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": "answer.json missing"})
        return
    try:
        ans = json.loads(pred_path.read_text(encoding="utf-8"))
    except Exception as exc:
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": f"invalid json: {exc}"})
        return

    items = ans.get("calls") if isinstance(ans, dict) else None
    if not isinstance(items, list):
        write_outputs(Path(args.reward), Path(args.report), 0.0, {"reward": 0, "reason": "missing 'calls' list"})
        return

    pred_map = {}
    for item in items:
        if not isinstance(item, dict) or "call_id" not in item or "caller" not in item:
            write_outputs(Path(args.reward), Path(args.report), 0.0,
                          {"reward": 0, "reason": "malformed call entry"})
            return
        cid = item["call_id"]
        # The submitted schema uses integer IDs. bool is a subclass of int,
        # so an isinstance check would incorrectly accept true as call 1.
        if type(cid) is not int:
            write_outputs(Path(args.reward), Path(args.report), 0.0,
                          {"reward": 0, "reason": "call_id must be a JSON integer"})
            return
        if cid in pred_map:
            write_outputs(Path(args.reward), Path(args.report), 0.0,
                          {"reward": 0, "reason": f"duplicate call_id: {cid}"})
            return
        if not isinstance(item["caller"], str):
            write_outputs(Path(args.reward), Path(args.report), 0.0,
                          {"reward": 0, "reason": "caller must be a string"})
            return
        val = item["caller"].strip().lower()
        pred_map[cid] = val

    if set(pred_map.keys()) != set(ref.keys()):
        write_outputs(
            Path(args.reward), Path(args.report), 0.0,
            {"reward": 0, "reason": f"call_id mismatch: got {sorted(pred_map.keys())}"},
        )
        return

    correct = sum(1 for k, v in ref.items() if pred_map.get(k) == v)
    reward = 1.0 if correct == len(ref) else 0.0
    write_outputs(
        Path(args.reward), Path(args.report), reward,
        {
            "reward": int(reward),
            "correct": correct,
            "total": len(ref),
            "accuracy": round(correct / len(ref), 4),
        },
    )


if __name__ == "__main__":
    main()
