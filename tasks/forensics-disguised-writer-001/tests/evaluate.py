#!/usr/bin/env python3
"""Strict, robustness-hardened verifier for forensics-disguised-writer-001."""

from __future__ import annotations

import json
import sys
from pathlib import Path

TOP_KEYS = ("disguised_to_writer",)
WRITERS = tuple(f"writer_{i}" for i in range(1, 9))
DISGUISED_KEYS = tuple(f"disguised_{i}" for i in range(1, 9))


def _reject_constant(val: str):
    raise ValueError(f"Non-standard JSON constant not allowed: {val}")


def _strict_object_pairs_hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj: dict[str, object] = {}
    norm_seen: set[str] = set()
    for k, v in pairs:
        if not isinstance(k, str):
            raise ValueError("Object key must be string")
        if k in obj:
            raise ValueError(f"Duplicate JSON key: {k!r}")
        nk = k.strip()
        if nk in norm_seen:
            raise ValueError(f"Whitespace-colliding JSON key: {k!r}")
        norm_seen.add(nk)
        obj[k] = v
    return obj


def _write_outputs(log_dir: Path, reward: int, report: dict) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")
    (log_dir / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8"
    )


def _score_bijection(
    pred_map: object,
    gt_map: dict[str, str],
    expected_keys: tuple[str, ...],
    section_name: str,
    errors: list[str],
) -> tuple[int, dict[str, bool]]:
    details: dict[str, bool] = {}
    if type(pred_map) is not dict or set(pred_map.keys()) != set(expected_keys):
        errors.append(f"{section_name} must be an object with exact keys {list(expected_keys)}")
        return 0, details
    vals = list(pred_map.values())
    if not all(type(v) is str for v in vals):
        errors.append(f"{section_name} values must all be strings")
        return 0, details
    if set(vals) != set(WRITERS) or len(vals) != len(WRITERS):
        errors.append(f"{section_name} must be a 1-to-1 bijection onto writer_1..writer_8")
        return 0, details
    hits = 0
    for k in expected_keys:
        ok = pred_map[k] == gt_map[k]
        details[k] = ok
        if ok:
            hits += 1
    return hits, details


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("Usage: evaluate.py <answer_path> <log_dir>")

    ans_path = Path(sys.argv[1])
    log_dir = Path(sys.argv[2])
    gt = json.loads((Path(__file__).resolve().parent / "gt.json").read_text(encoding="utf-8"))

    if not ans_path.exists() or ans_path.is_dir():
        _write_outputs(log_dir, 0, {"reward": 0, "error": "answer.json missing"})
        return

    try:
        raw = ans_path.read_text(encoding="utf-8")
    except Exception as exc:
        _write_outputs(log_dir, 0, {"reward": 0, "error": f"unreadable file: {type(exc).__name__}"})
        return

    if not raw.strip():
        _write_outputs(log_dir, 0, {"reward": 0, "error": "answer.json empty"})
        return

    try:
        data = json.loads(
            raw,
            parse_constant=_reject_constant,
            object_pairs_hook=_strict_object_pairs_hook,
        )
    except Exception as exc:
        _write_outputs(log_dir, 0, {"reward": 0, "error": f"invalid JSON: {exc}"})
        return

    if type(data) is not dict:
        _write_outputs(log_dir, 0, {"reward": 0, "error": "root must be a JSON object"})
        return

    if set(data.keys()) != set(TOP_KEYS):
        _write_outputs(
            log_dir,
            0,
            {
                "reward": 0,
                "error": f"expected top-level keys {list(TOP_KEYS)}, got {sorted(data.keys())}",
            },
        )
        return

    errors: list[str] = []
    d_hits, d_details = _score_bijection(
        data["disguised_to_writer"], gt["disguised_to_writer"], DISGUISED_KEYS, "disguised_to_writer", errors
    )

    reward = 1 if (not errors and d_hits == 8) else 0
    report = {
        "reward": reward,
        "schema_valid": len(errors) == 0,
        "errors": errors,
        "disguised_correct": d_hits,
        "disguised_total": 8,
        "disguised_details": d_details,
    }
    _write_outputs(log_dir, reward, report)


if __name__ == "__main__":
    main()
