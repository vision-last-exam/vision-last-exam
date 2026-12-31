#!/usr/bin/env python3
"""Offline deterministic verifier for geo-kiriezu-align-001.

Enforces strict JSON parsing (rejecting duplicate keys, NaN/Infinity/-Infinity,
whitespace-padded/colliding keys, missing/extra keys, wrong types, and duplicate
values). Always exits 0 and writes binary reward.txt (0 or 1) + report.json.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

EXPECTED_KEYS = [f"kiriezu_{i:02d}" for i in range(1, 11)]
VALID_VALUES = [f"modern_{c}" for c in "ABCDEFGHIJ"]


class StrictJSONError(ValueError):
    pass


def _reject_constant(token: str):
    raise StrictJSONError(f"forbidden JSON constant: {token}")


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj: dict[str, object] = {}
    for k, v in pairs:
        if k in obj:
            raise StrictJSONError(f"duplicate JSON key: {k!r}")
        obj[k] = v
    return obj


def _write_outputs(log_dir: Path, reward: int, report: dict[str, object]) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "reward.txt").write_text(f"{1 if reward == 1 else 0}\n", encoding="utf-8", newline="\n")
    try:
        payload = json.dumps(report, indent=2, ensure_ascii=True, allow_nan=False) + "\n"
    except Exception:
        payload = json.dumps(
            {"reward": 1 if reward == 1 else 0, "error": "report serialization fallback"},
            indent=2,
            ensure_ascii=True,
        ) + "\n"
    (log_dir / "report.json").write_text(payload, encoding="utf-8", newline="\n")


def evaluate(answer_path: Path, gt_path: Path) -> tuple[int, dict[str, object]]:
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    if not answer_path.is_file():
        return 0, {"reward": 0, "matched": 0, "total": len(EXPECTED_KEYS), "error": "missing answer.json"}

    try:
        raw = answer_path.read_text(encoding="utf-8")
    except Exception as exc:
        return 0, {"reward": 0, "matched": 0, "total": len(EXPECTED_KEYS), "error": f"unreadable answer.json: {exc}"}

    if not raw.strip():
        return 0, {"reward": 0, "matched": 0, "total": len(EXPECTED_KEYS), "error": "empty answer.json"}

    try:
        pred = json.loads(
            raw,
            parse_constant=_reject_constant,
            object_pairs_hook=_reject_duplicate_keys,
        )
    except StrictJSONError as exc:
        return 0, {"reward": 0, "matched": 0, "total": len(EXPECTED_KEYS), "error": str(exc)}
    except Exception as exc:
        return 0, {"reward": 0, "matched": 0, "total": len(EXPECTED_KEYS), "error": f"invalid JSON: {exc}"}

    if not isinstance(pred, dict):
        return 0, {
            "reward": 0,
            "matched": 0,
            "total": len(EXPECTED_KEYS),
            "error": f"root must be a JSON object, got {type(pred).__name__}",
        }

    # Reject whitespace-padded or colliding keys strictly
    for k in pred.keys():
        if not isinstance(k, str) or k != k.strip():
            return 0, {
                "reward": 0,
                "matched": 0,
                "total": len(EXPECTED_KEYS),
                "error": "key contains leading/trailing whitespace or invalid type",
            }

    expected_set = set(EXPECTED_KEYS)
    pred_set = set(pred.keys())
    if pred_set != expected_set:
        missing = sorted(expected_set - pred_set)
        extra = sorted(pred_set - expected_set)
        return 0, {
            "reward": 0,
            "matched": 0,
            "total": len(EXPECTED_KEYS),
            "error": "key set mismatch",
            "missing_keys_count": len(missing),
            "extra_keys_count": len(extra),
        }

    # Validate values: exact strings from modern_A..modern_J, strict bijection (no duplicates)
    valid_set = set(VALID_VALUES)
    seen_vals: set[str] = set()
    for k in EXPECTED_KEYS:
        v = pred[k]
        if not isinstance(v, str) or v != v.strip():
            return 0, {
                "reward": 0,
                "matched": 0,
                "total": len(EXPECTED_KEYS),
                "error": f"invalid value type or whitespace for {k}",
            }
        # Reject lone surrogates cleanly
        try:
            v.encode("utf-8", errors="strict")
        except UnicodeEncodeError:
            return 0, {
                "reward": 0,
                "matched": 0,
                "total": len(EXPECTED_KEYS),
                "error": f"invalid unicode surrogate in value for {k}",
            }
        if v not in valid_set:
            return 0, {
                "reward": 0,
                "matched": 0,
                "total": len(EXPECTED_KEYS),
                "error": f"value for {k} not in valid candidate set",
            }
        if v in seen_vals:
            return 0, {
                "reward": 0,
                "matched": 0,
                "total": len(EXPECTED_KEYS),
                "error": "duplicate value violates 1-to-1 bijection",
            }
        seen_vals.add(v)

    matched = sum(1 for k in EXPECTED_KEYS if pred[k] == gt[k])
    reward = 1 if matched == len(EXPECTED_KEYS) else 0
    return reward, {
        "reward": reward,
        "matched": matched,
        "total": len(EXPECTED_KEYS),
        "exact_match": reward == 1,
        "accuracy": round(matched / len(EXPECTED_KEYS), 4),
    }


def main() -> int:
    ws_dir = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    log_dir = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    script_dir = Path(__file__).resolve().parent
    gt_path = script_dir / "gt.json"
    answer_path = ws_dir / "answer.json"
    try:
        reward, report = evaluate(answer_path, gt_path)
    except Exception as exc:
        reward = 0
        report = {"reward": 0, "matched": 0, "total": len(EXPECTED_KEYS), "error": f"unexpected error: {exc}"}
    _write_outputs(log_dir, reward, report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
