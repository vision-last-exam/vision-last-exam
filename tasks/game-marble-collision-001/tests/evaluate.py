#!/usr/bin/env python3
"""Deterministic verifier for game-marble-collision-001."""
import argparse
import json
import sys
from pathlib import Path


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def winner_label(left: int, right: int) -> str:
    if left > right:
        return "left"
    if right > left:
        return "right"
    return "draw"


def parse_count(val):
    if isinstance(val, bool) or not isinstance(val, int):
        return None
    if 0 <= val <= 5:
        return val
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt_data = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_rounds = [{"left": int(r["left"]), "right": int(r["right"])} for r in gt_data["rounds"]]

    report = {
        "task": "vle/game-marble-collision-001",
        "gt_rounds": gt_rounds,
        "pred_rounds": None,
        "valid_format": False,
        "exact_round_matches": 0,
        "winner_accuracy": None,
        "count_mae": None,
        "total_rounds": len(gt_rounds),
        "per_round": [],
        "reward": 0.0,
        "error": None,
    }

    if not args.pred.exists():
        report["error"] = f"prediction file not found: {args.pred}"
    else:
        try:
            pred_data = json.loads(
                args.pred.read_text(encoding="utf-8"), object_pairs_hook=unique_keys
            )
        except Exception as e:
            pred_data = None
            report["error"] = f"invalid JSON: {e}"

        if isinstance(pred_data, dict) and isinstance(pred_data.get("rounds"), list):
            raw_rounds = pred_data["rounds"]
            if len(raw_rounds) != len(gt_rounds):
                report["error"] = f"expected {len(gt_rounds)} rounds, got {len(raw_rounds)}"
            else:
                parsed = []
                bad = []
                for idx, item in enumerate(raw_rounds, start=1):
                    if not isinstance(item, dict):
                        bad.append(f"round {idx} is not an object")
                        continue
                    lv = parse_count(item.get("left"))
                    rv = parse_count(item.get("right"))
                    if lv is None or rv is None:
                        bad.append(f"round {idx} invalid counts: {item!r}")
                    else:
                        parsed.append({"left": lv, "right": rv})

                report["pred_rounds"] = parsed
                if not bad:
                    report["valid_format"] = True
                    exact_matches = 0
                    winner_ok = 0
                    total_abs_err = 0
                    scores = []
                    for idx, (p, g) in enumerate(zip(parsed, gt_rounds), start=1):
                        dl = abs(p["left"] - g["left"])
                        dr = abs(p["right"] - g["right"])
                        err = dl + dr
                        total_abs_err += err
                        pw = winner_label(p["left"], p["right"])
                        gw = winner_label(g["left"], g["right"])
                        w_match = (pw == gw)
                        if w_match:
                            winner_ok += 1
                        if err == 0:
                            exact_matches += 1
                            sc = 1.0
                        elif err == 1 and w_match:
                            sc = 0.5
                        else:
                            sc = 0.0
                        scores.append(sc)
                        report["per_round"].append({
                            "round": idx,
                            "gt": g,
                            "pred": p,
                            "l1_error": err,
                            "winner_match": w_match,
                            "score": sc,
                        })
                    report["exact_round_matches"] = exact_matches
                    report["winner_accuracy"] = round(winner_ok / len(gt_rounds), 6)
                    report["count_mae"] = round(total_abs_err / (2 * len(gt_rounds)), 4)
                    report["reward"] = round(sum(scores) / len(scores), 6)
                else:
                    report["error"] = "; ".join(bad)
        elif report["error"] is None:
            report["error"] = "JSON must be an object containing a 'rounds' list"

    # VLE_BINARY_PASS_GATE
    report["continuous_score"] = report["reward"]
    report["exact_match"] = bool(report.get("valid_format") and report.get("exact_round_matches") == len(gt_rounds))
    report["passed"] = report["exact_match"]
    report["reward"] = 1 if report["passed"] else 0

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
