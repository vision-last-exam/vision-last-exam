#!/usr/bin/env python3
"""Strict offline binary verifier for geo-seismic-fence-001.

Always exits 0 and writes reward.txt (0 or 1) plus report.json only.
Rejects missing/empty/malformed JSON, NaN/Infinity/-Infinity, duplicate keys,
whitespace-colliding keys or padded strings, missing/extra keys, non-string values,
invalid candidate IDs, and non-injective mappings.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _reject_constant(token: str) -> None:
    raise ValueError(f"Non-standard JSON constant rejected: {token}")


def _strict_object_pairs_hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    seen_stripped: set[str] = set()
    for k, v in pairs:
        if not isinstance(k, str):
            raise ValueError("JSON object key must be a string")
        if k in out:
            raise ValueError(f"Duplicate JSON key: {k!r}")
        if k != k.strip():
            raise ValueError(f"Whitespace-padded JSON key rejected: {k!r}")
        ks = k.strip()
        if ks in seen_stripped:
            raise ValueError(f"Whitespace-colliding JSON key rejected: {k!r}")
        seen_stripped.add(ks)
        out[k] = v
    return out


def load_strict_json(path: Path) -> object:
    raw = path.read_bytes()
    if not raw or not raw.strip():
        raise ValueError("Empty answer file")
    text = raw.decode("utf-8")
    # Reject BOM so strict UTF-8 contract stays exact
    if text.startswith("\ufeff"):
        raise ValueError("UTF-8 BOM rejected")
    return json.loads(
        text,
        parse_constant=_reject_constant,
        object_pairs_hook=_strict_object_pairs_hook,
    )


def evaluate(answer_path: Path, gt_path: Path) -> dict[str, object]:
    gt_data = json.loads(gt_path.read_text(encoding="utf-8"))
    gt_map: dict[str, str] = gt_data["mapping"]
    expected_fences = set(gt_data["fences"])
    valid_candidates = set(gt_data["candidates"])

    if not answer_path.is_file():
        return {"reward": 0, "valid_submission": False, "error": "missing_answer_file", "correct": 0, "total": len(gt_map)}

    try:
        parsed = load_strict_json(answer_path)
    except Exception as exc:
        return {"reward": 0, "valid_submission": False, "error": f"invalid_json: {exc}", "correct": 0, "total": len(gt_map)}

    if not isinstance(parsed, dict):
        return {"reward": 0, "valid_submission": False, "error": "root_not_object", "correct": 0, "total": len(gt_map)}

    got_keys = set(parsed.keys())
    if got_keys != expected_fences:
        missing = sorted(expected_fences - got_keys)
        extra = sorted(got_keys - expected_fences)
        return {
            "reward": 0,
            "valid_submission": False,
            "error": "key_mismatch",
            "missing_keys": missing,
            "extra_keys": extra,
            "correct": 0,
            "total": len(gt_map),
        }

    used_values: dict[str, str] = {}
    for fid in sorted(expected_fences):
        val = parsed[fid]
        if not isinstance(val, str):
            return {
                "reward": 0,
                "valid_submission": False,
                "error": f"non_string_value_for_{fid}",
                "correct": 0,
                "total": len(gt_map),
            }
        if val != val.strip():
            return {
                "reward": 0,
                "valid_submission": False,
                "error": f"whitespace_padded_value_for_{fid}",
                "correct": 0,
                "total": len(gt_map),
            }
        if val not in valid_candidates:
            return {
                "reward": 0,
                "valid_submission": False,
                "error": f"invalid_candidate_for_{fid}: {val!r}",
                "correct": 0,
                "total": len(gt_map),
            }
        if val in used_values:
            return {
                "reward": 0,
                "valid_submission": False,
                "error": f"duplicate_candidate_{val}_for_{used_values[val]}_and_{fid}",
                "correct": 0,
                "total": len(gt_map),
            }
        used_values[val] = fid

    correct = sum(1 for fid, target in gt_map.items() if parsed[fid] == target)
    total = len(gt_map)
    reward = 1 if correct == total else 0
    return {
        "reward": reward,
        "valid_submission": True,
        "correct": correct,
        "total": total,
        "accuracy": round(correct / total, 4) if total else 0.0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--answer", required=True, type=Path)
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args(argv)

    try:
        report = evaluate(args.answer, args.gt)
    except Exception as exc:
        report = {"reward": 0, "valid_submission": False, "error": f"internal_error: {exc}"}

    reward_val = 1 if report.get("reward") == 1 else 0
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{reward_val}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
