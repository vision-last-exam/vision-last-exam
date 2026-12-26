#!/usr/bin/env python3
"""Deterministic verifier for phys-chladni-video-001."""
import argparse, json
from pathlib import Path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()
    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))["ascending_order"]
    ans_p = Path(args.pred)
    if not ans_p.exists():
        Path(args.reward).write_text("0\n", encoding="utf-8")
        Path(args.report).write_text(json.dumps({"reward": 0, "error": "missing answer.json"}, indent=2) + "\n", encoding="utf-8")
        return
    try:
        data = json.loads(ans_p.read_text(encoding="utf-8"))
        pred = data["ascending_order"]
        if not isinstance(pred, list) or not all(type(x) is int for x in pred):
            raise ValueError("ascending_order must be a list of integer clip IDs")
    except Exception as e:
        Path(args.reward).write_text("0\n", encoding="utf-8")
        Path(args.report).write_text(json.dumps({"reward": 0, "error": f"parse error: {e}"}, indent=2) + "\n", encoding="utf-8")
        return
    rew = 1 if (pred == gt) else 0
    if sorted(pred) == [1, 2, 3, 4, 5, 6, 7, 8]:
        pos = {v: i for i, v in enumerate(pred)}
        cont = sum(1 for i in range(8) for j in range(i + 1, 8) if pos[gt[i]] < pos[gt[j]]) / 28.0
    else:
        cont = 0.0
    Path(args.reward).write_text(f"{rew}\n", encoding="utf-8")
    Path(args.report).write_text(json.dumps({
        "reward": rew, "continuous_score": round(cont, 4), "pred": pred, "gt": gt
    }, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
