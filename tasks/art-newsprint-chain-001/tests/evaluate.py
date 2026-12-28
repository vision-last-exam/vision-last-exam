#!/usr/bin/env python3
"""Strict deterministic verifier for art-newsprint-chain-001.

Reward is 1 iff the prediction is a JSON object with exactly the key "chains",
whose value is a list of exactly the ground-truth ordered two-element
article-continuation pairs, with all IDs valid and every ID used at most once.
Malformed input exits 0 with reward 0.
"""
import argparse
import json
import sys
from pathlib import Path

TASK = "vle/art-newsprint-chain-001"


def unique_object_fields(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        out[key] = value
    return out


def reject_constant(token):
    raise ValueError(f"non-finite JSON constant not allowed: {token}")


def write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.write_text(f"{int(reward)}\n", encoding="utf-8")
    report["reward"] = float(reward)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    valid_ids = list(gt["valid_region_ids"])
    valid_set = set(valid_ids)
    expected = [list(pair) for pair in gt["expected_chains"]]
    expected_set = {tuple(pair) for pair in expected}
    if len(expected_set) != len(expected):
        raise RuntimeError("duplicate ground-truth chains")
    for pair in expected:
        if len(pair) != 2 or any(x not in valid_set for x in pair):
            raise RuntimeError("invalid ground-truth chain")

    report = {
        "task": TASK,
        "valid_format": False,
        "valid_ids": False,
        "unique_ids": False,
        "predicted_chains": None,
        "matched_chain_count": 0,
        "expected_chain_count": len(expected),
        "exact_match": False,
        "reward": 0.0,
        "error": None,
    }
    reward = 0

    if not args.pred.exists() or not args.pred.is_file():
        report["error"] = f"prediction file not found or not a file: {args.pred}"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    try:
        text = args.pred.read_text(encoding="utf-8")
    except Exception as exc:
        report["error"] = f"cannot read UTF-8 prediction: {exc}"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    if not text.strip():
        report["error"] = "empty prediction file"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    try:
        pred = json.loads(
            text,
            object_pairs_hook=unique_object_fields,
            parse_constant=reject_constant,
        )
    except Exception as exc:
        report["error"] = f"invalid JSON: {exc}"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    if not isinstance(pred, dict):
        report["error"] = "top-level JSON value must be an object"
        write_outputs(args.reward, args.report, 0, report)
        return 0
    if set(pred.keys()) != {"chains"}:
        report["error"] = f"top-level keys must be exactly ['chains']; got {sorted(pred.keys())}"
        write_outputs(args.reward, args.report, 0, report)
        return 0
    raw_chains = pred["chains"]
    if not isinstance(raw_chains, list):
        report["error"] = "'chains' must be a JSON array"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    parsed = []
    seen = set()
    for idx, item in enumerate(raw_chains):
        if not isinstance(item, list) or len(item) != 2:
            report["error"] = f"chains[{idx}] must be a two-element array"
            write_outputs(args.reward, args.report, 0, report)
            return 0
        pair = []
        for j, raw in enumerate(item):
            if not isinstance(raw, str):
                report["error"] = f"chains[{idx}][{j}] must be a string region ID"
                write_outputs(args.reward, args.report, 0, report)
                return 0
            rid = raw.strip()
            if rid not in valid_set:
                report["error"] = f"chains[{idx}][{j}] is not a valid region ID: {raw!r}"
                write_outputs(args.reward, args.report, 0, report)
                return 0
            if rid in seen:
                report["error"] = f"region ID used more than once: {rid}"
                write_outputs(args.reward, args.report, 0, report)
                return 0
            seen.add(rid)
            pair.append(rid)
        if pair[0] == pair[1]:
            report["error"] = f"chains[{idx}] repeats the same region ID"
            write_outputs(args.reward, args.report, 0, report)
            return 0
        parsed.append(pair)

    report["valid_format"] = True
    report["valid_ids"] = True
    report["unique_ids"] = True
    report["predicted_chains"] = parsed

    pred_set = {tuple(pair) for pair in parsed}
    report["matched_chain_count"] = len(pred_set & expected_set)
    report["exact_match"] = (len(parsed) == len(expected) and pred_set == expected_set)
    if report["exact_match"]:
        reward = 1
    else:
        report["error"] = "chain set does not exactly match ground truth"
    write_outputs(args.reward, args.report, reward, report)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # pragma: no cover - handled as verifier error by test.sh
        print(f"evaluate.py internal error: {exc}", file=sys.stderr)
        sys.exit(2)