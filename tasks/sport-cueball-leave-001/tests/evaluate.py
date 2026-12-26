#!/usr/bin/env python3
"""Deterministic verifier for sport-cueball-leave-001."""
import argparse
import json
import math
import sys
from decimal import Decimal
from pathlib import Path

SHOT_KEYS = [str(i) for i in range(1, 9)]


def parse_point(raw) -> tuple[float, float] | None:
    if not isinstance(raw, (list, tuple)) or len(raw) != 2:
        return None
    try:
        x = float(raw[0])
        y = float(raw[1])
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(x) and math.isfinite(y)):
        return None
    if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
        return None
    return (x, y)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt_data = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_shots = {k: tuple(float(v) for v in gt_data["shots"][k]) for k in SHOT_KEYS}
    scoring = gt_data.get("scoring", {})
    mean_thresh = float(scoring.get("mean_dist_threshold", 0.08))
    max_thresh = float(scoring.get("max_dist_threshold", 0.15))
    d_tol = float(scoring.get("d_tol", 0.20))

    report = {
        "task": "vle/sport-cueball-leave-001",
        "gt_shots": {k: list(gt_shots[k]) for k in SHOT_KEYS},
        "pred_shots": None,
        "valid_format": False,
        "per_shot_dist": None,
        "per_shot_score": None,
        "mean_dist": None,
        "max_dist": None,
        "continuous_score": 0.0,
        "pass_thresholds": {
            "mean_dist_lte": mean_thresh,
            "max_dist_lte": max_thresh,
        },
        "reward": 0,
        "error": None,
    }

    if not args.pred.exists():
        report["error"] = f"prediction file not found: {args.pred}"
    else:
        try:
            pred_data = json.loads(args.pred.read_text(encoding="utf-8"))
        except Exception as e:
            pred_data = None
            report["error"] = f"invalid JSON: {e}"

        if isinstance(pred_data, dict) and isinstance(pred_data.get("shots"), dict):
            raw_shots = pred_data["shots"]
            if set(raw_shots.keys()) == set(SHOT_KEYS):
                parsed = {k: parse_point(raw_shots[k]) for k in SHOT_KEYS}
                if all(parsed[k] is not None for k in SHOT_KEYS):
                    report["valid_format"] = True
                    report["pred_shots"] = {k: [parsed[k][0], parsed[k][1]] for k in SHOT_KEYS}

                    distances = {}
                    per_score = {}
                    for k in SHOT_KEYS:
                        px, py = parsed[k]
                        gx, gy = gt_shots[k]
                        # Use decimal differences so exact threshold offsets stay inclusive.
                        dx = Decimal(str(px)) - Decimal(str(gx))
                        dy = Decimal(str(py)) - Decimal(str(gy))
                        distances[k] = (dx * dx + dy * dy).sqrt()
                        s = max(0.0, 1.0 - float(distances[k]) / d_tol)
                        per_score[k] = round(s, 6)

                    # Round individual distances for display only, after deciding the reward.
                    dists = distances.values()
                    scores = list(per_score.values())
                    mean_dist = sum(dists) / len(dists)
                    max_dist = max(dists)
                    cont_score = sum(scores) / len(scores)
                    passed = (mean_dist <= Decimal(str(mean_thresh))
                              and max_dist <= Decimal(str(max_thresh)))

                    report["per_shot_dist"] = {k: round(float(d), 6) for k, d in distances.items()}
                    report["per_shot_score"] = per_score
                    report["mean_dist"] = float(mean_dist)
                    report["max_dist"] = float(max_dist)
                    report["continuous_score"] = round(cont_score, 6)
                    report["reward"] = 1 if passed else 0
                else:
                    bad = [k for k in SHOT_KEYS if parsed[k] is None]
                    report["error"] = f"invalid [x, y] coordinates for shots: {bad}; each must be finite floats in [0.0, 1.0]"
            else:
                report["error"] = f"expected exact shot keys '1'..'8', got {sorted(raw_shots.keys())}"
        elif report["error"] is None:
            report["error"] = "JSON must be an object containing a 'shots' mapping with keys '1'..'8'"

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
