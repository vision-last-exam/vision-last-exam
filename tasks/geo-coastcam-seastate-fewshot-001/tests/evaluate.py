#!/usr/bin/env python3
"""Deterministic offline verifier for geo-coastcam-seastate-fewshot-001.

Final formulation F (updated VLE rules): discrete multi-item classification is
strict all-items exact. Reward 1 iff the submission is a valid JSON object with
exactly the top-level key "answers"; "answers" has exactly Q01..Q24 as keys; and
every value is the exact uppercase ground-truth label. No partial credit. The
verifier is standard-library only and never accesses the network.
"""
import argparse
import json
from pathlib import Path

LABELS = ("SMOOTH", "SLIGHT", "MODERATE")


class DuplicateKey(ValueError):
    pass


def _pairs_no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise DuplicateKey(f"duplicate JSON key: {key!r}")
        out[key] = value
    return out


def _reject_constant(token):
    raise ValueError(f"non-JSON constant {token!r}")


def _write(reward_path, report_path, reward, report):
    Path(reward_path).parent.mkdir(parents=True, exist_ok=True)
    Path(report_path).parent.mkdir(parents=True, exist_ok=True)
    Path(reward_path).write_text(f"{int(reward)}\n", encoding="utf-8")
    Path(report_path).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    gt_answers = gt["answers"]
    if not isinstance(gt_answers, dict) or not gt_answers:
        raise SystemExit("invalid ground-truth file")

    try:
        raw = Path(args.pred).read_text(encoding="utf-8")
        pred = json.loads(raw, object_pairs_hook=_pairs_no_duplicates, parse_constant=_reject_constant)
    except Exception as exc:
        _write(args.reward, args.report, 0, {
            "passed": False, "reward": 0, "error": f"invalid JSON: {type(exc).__name__}: {exc}",
        })
        return 0

    if not isinstance(pred, dict):
        _write(args.reward, args.report, 0, {"passed": False, "reward": 0, "error": "top-level JSON value must be an object"})
        return 0
    top_keys = set(pred.keys())
    if top_keys != {"answers"}:
        _write(args.reward, args.report, 0, {
            "passed": False, "reward": 0,
            "error": "top-level object must contain exactly one key: 'answers'",
            "top_level_keys": sorted(str(k) for k in top_keys),
        })
        return 0
    raw_answers = pred["answers"]
    if not isinstance(raw_answers, dict):
        _write(args.reward, args.report, 0, {"passed": False, "reward": 0, "error": "'answers' must be a JSON object"})
        return 0

    expected_keys = set(gt_answers.keys())
    submitted_keys = set(raw_answers.keys())
    missing = sorted(expected_keys - submitted_keys)
    extra = sorted(submitted_keys - expected_keys)

    per_class = {}
    correct_total = 0
    wrong_items = []
    invalid_items = []
    for label in LABELS:
        ids = [k for k, v in gt_answers.items() if v == label]
        correct = 0
        for qid in ids:
            value = raw_answers.get(qid)
            if isinstance(value, str) and value == label:
                correct += 1
            elif qid in raw_answers:
                if not isinstance(value, str) or value not in LABELS:
                    invalid_items.append({"query": qid, "value_type": type(value).__name__, "value": value if isinstance(value, (str, int, float, bool)) or value is None else "non-scalar"})
                else:
                    wrong_items.append({"query": qid, "truth": label, "prediction": value})
        n = len(ids)
        per_class[label] = {"correct": correct, "support": n, "recall": (correct / n if n else 0.0)}
        correct_total += correct

    total = len(gt_answers)
    passed = bool(len(missing) == 0 and len(extra) == 0 and not invalid_items and not wrong_items and correct_total == total)
    report = {
        "passed": passed,
        "reward": int(passed),
        "scoring": "exact_all_items",
        "n_queries": total,
        "n_correct": correct_total,
        "accuracy": (correct_total / total if total else 0.0),
        "macro_recall": sum(v["recall"] for v in per_class.values()) / len(LABELS),
        "per_class": per_class,
        "missing_keys": missing,
        "extra_keys": extra,
        "invalid_items": invalid_items,
        "wrong_items": wrong_items,
        "n_invalid": len(invalid_items),
        "n_wrong": len(wrong_items),
    }
    _write(args.reward, args.report, int(passed), report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
