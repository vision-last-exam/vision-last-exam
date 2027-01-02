"""Offline deterministic binary verifier for five-track domino race order prediction."""

import argparse
from decimal import Decimal, InvalidOperation
import json
import math
from pathlib import Path

VALID_COLORS = ("pink", "blue", "yellow", "orange", "green")
VALID_COLOR_SET = set(VALID_COLORS)


def unique_object(pairs):
    obj = {}
    seen_stripped = set()
    for key, value in pairs:
        if not isinstance(key, str) or not key or key != key.strip():
            raise ValueError("invalid key")
        stripped = key.strip()
        if key in obj or stripped in seen_stripped:
            raise ValueError("duplicate key")
        seen_stripped.add(stripped)
        obj[key] = value
    return obj


def finite_float(token):
    if not math.isfinite(float(token)):
        raise ValueError("non-finite value")
    return Decimal(token)


def read_object(path):
    raw = path.read_text(encoding="utf-8")
    obj = json.loads(
        raw,
        object_pairs_hook=unique_object,
        parse_float=finite_float,
        parse_constant=finite_float,
    )
    if not isinstance(obj, dict) or not obj:
        raise ValueError("expected a nonempty JSON object")
    return obj


def validate_ranking(value):
    if not isinstance(value, list) or len(value) != len(VALID_COLORS):
        return False
    if not all(type(item) is str for item in value):
        return False
    return set(value) == VALID_COLOR_SET


def pairwise_concordance(pred, truth):
    gt_pos = {color: idx for idx, color in enumerate(truth)}
    pred_pos = {color: idx for idx, color in enumerate(pred)}
    concordant = 0
    total = 0
    for i in range(len(truth)):
        for j in range(i + 1, len(truth)):
            c1, c2 = truth[i], truth[j]
            total += 1
            if (gt_pos[c1] < gt_pos[c2]) == (pred_pos[c1] < pred_pos[c2]):
                concordant += 1
    return concordant, total


def grade(gt_path, pred_path):
    truth = read_object(gt_path)
    if set(truth.keys()) != {"ranking"} or not validate_ranking(truth["ranking"]):
        raise ValueError("invalid ground truth file")

    expected = truth["ranking"]
    results = {"ranking": False}
    diagnostics = {
        "valid_format": False,
        "exact_position_matches": 0,
        "top1_match": False,
        "pairwise_concordant": 0,
        "pairwise_total": 10,
    }
    try:
        if not pred_path.is_file() or pred_path.is_symlink():
            raise ValueError("missing answer")
        answer = read_object(pred_path)
        if answer.keys() != truth.keys():
            raise ValueError("unexpected or missing keys")
        pred = answer["ranking"]
        if not validate_ranking(pred):
            raise ValueError("invalid ranking permutation")
    except (OSError, UnicodeDecodeError, ValueError, InvalidOperation, RecursionError):
        error = "missing or invalid answer"
    else:
        error = None
        diagnostics["valid_format"] = True
        diagnostics["exact_position_matches"] = sum(a == b for a, b in zip(pred, expected))
        diagnostics["top1_match"] = pred[0] == expected[0]
        concordant, total = pairwise_concordance(pred, expected)
        diagnostics["pairwise_concordant"] = concordant
        diagnostics["pairwise_total"] = total
        results["ranking"] = pred == expected

    return {
        "reward": int(all(results.values())),
        "cases": results,
        "error": error,
        "diagnostics": diagnostics,
    }


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    report = grade(args.gt, args.pred)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
