#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

VALID_LABELS = {"attack_snap", "no_attack"}


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt_data = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    gt_map = gt_data["predictions"]
    keys = sorted(gt_map.keys())

    pred_path = Path(args.pred)
    if not pred_path.exists():
        Path(args.reward).write_text("0\n", encoding="utf-8")
        Path(args.report).write_text(json.dumps({"status": "missing_answer", "reward": 0.0}, indent=2), encoding="utf-8")
        return

    try:
        raw = json.loads(
            pred_path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys
        )
        if isinstance(raw, dict):
            pred_map = raw.get("predictions", raw)
            if not isinstance(pred_map, dict):
                pred_map = {}
        else:
            pred_map = {}
    except Exception as exc:
        Path(args.reward).write_text("0\n", encoding="utf-8")
        Path(args.report).write_text(json.dumps({"status": "invalid_json", "error": str(exc), "reward": 0.0}, indent=2), encoding="utf-8")
        return

    correct = 0
    tp = fp = tn = fn = 0
    per_clip = {}
    invalid = []
    for k in keys:
        gt_lbl = gt_map[k]
        p_lbl = pred_map.get(k)
        if isinstance(p_lbl, str):
            p_lbl = p_lbl.strip()
        if not isinstance(p_lbl, str) or p_lbl not in VALID_LABELS:
            invalid.append({k: p_lbl})
        ok = (p_lbl == gt_lbl)
        if ok:
            correct += 1
        if gt_lbl == "attack_snap" and p_lbl == "attack_snap":
            tp += 1
        elif gt_lbl == "no_attack" and p_lbl == "attack_snap":
            fp += 1
        elif gt_lbl == "no_attack" and p_lbl == "no_attack":
            tn += 1
        elif gt_lbl == "attack_snap" and p_lbl == "no_attack":
            fn += 1
        per_clip[k] = {"gt": gt_lbl, "pred": p_lbl, "correct": ok}

    acc = correct / len(keys) if keys else 0.0
    # Strict binary pass: exact 8/8 match
    passed = (correct == len(keys)) and (len(invalid) == 0)
    reward = 1 if passed else 0

    report = {
        "status": "ok",
        "reward": float(reward),
        "passed": passed,
        "correct": correct,
        "total": len(keys),
        "accuracy": round(acc, 4),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "invalid_labels": invalid,
        "per_clip": per_clip,
    }
    Path(args.reward).write_text(f"{reward}\n", encoding="utf-8")
    Path(args.report).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
