#!/usr/bin/env python3
"""Offline deterministic strict binary verifier for med-gastric-pocus-001."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

MAX_PRED_BYTES = 2 * 1024 * 1024  # 2 MiB hard guard against pathological payloads
_ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\ufeff\u00a0]")


def _reject_constant(token: str) -> Any:
    raise ValueError(f"non-standard JSON constant not allowed: {token}")


def _strict_object_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    norm_seen: dict[str, str] = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key: {k!r}")
        nk = _ZERO_WIDTH_RE.sub("", k).strip()
        if nk in norm_seen:
            raise ValueError(f"whitespace/invisible-char colliding JSON keys: {norm_seen[nk]!r} vs {k!r}")
        norm_seen[nk] = k
        out[k] = v
    return out


def _load_strict_json(path: Path) -> tuple[Any | None, str | None]:
    try:
        if not path.exists():
            return None, f"prediction file not found: {path}"
        if path.is_dir():
            return None, f"prediction path is a directory: {path}"
        st = path.stat()
        if st.st_size == 0:
            return None, "prediction file is empty"
        if st.st_size > MAX_PRED_BYTES:
            return None, f"prediction file too large: {st.st_size} bytes (limit {MAX_PRED_BYTES})"
        raw_bytes = path.read_bytes()
        if raw_bytes.startswith(b"\xef\xbb\xbf"):
            return None, "UTF-8 BOM is not allowed in strict JSON prediction"
        text = raw_bytes.decode("utf-8")
    except Exception as exc:
        return None, f"failed to read prediction file: {exc}"

    try:
        data = json.loads(
            text,
            object_pairs_hook=_strict_object_pairs_hook,
            parse_constant=_reject_constant,
        )
    except RecursionError:
        return None, "JSON nesting depth exceeded"
    except Exception as exc:
        return None, f"invalid strict JSON: {exc}"
    return data, None


def evaluate(gt_path: Path, pred_path: Path) -> tuple[int, dict[str, Any]]:
    gt_raw = json.loads(gt_path.read_text(encoding="utf-8"))
    allowed_states = set(gt_raw["allowed_states"])
    gt_cases: dict[str, str] = gt_raw["cases"]
    expected_keys = set(gt_cases.keys())

    report: dict[str, Any] = {
        "task_id": gt_raw.get("task_id", "med-gastric-pocus-001"),
        "valid": False,
        "reward": 0,
        "correct_cases": 0,
        "total_cases": len(gt_cases),
        "accuracy": 0.0,
        "per_class": {},
        "mismatches": [],
        "error": None,
    }

    data, err = _load_strict_json(pred_path)
    if err is not None:
        report["error"] = err
        return 0, report

    if not isinstance(data, dict):
        report["error"] = f"top-level JSON must be an object, got {type(data).__name__}"
        return 0, report

    top_keys = set(data.keys())
    if top_keys != {"cases"}:
        report["error"] = f"top-level keys must be exactly {{'cases'}}, got {sorted(top_keys)}"
        return 0, report

    pred_cases = data["cases"]
    if not isinstance(pred_cases, dict):
        report["error"] = f"'cases' must be a JSON object, got {type(pred_cases).__name__}"
        return 0, report

    pred_keys = set(pred_cases.keys())
    if pred_keys != expected_keys:
        missing = sorted(expected_keys - pred_keys)
        extra = sorted(pred_keys - expected_keys)
        report["error"] = f"'cases' key mismatch (missing={missing}, extra={extra})"
        return 0, report

    for cid in sorted(expected_keys):
        val = pred_cases[cid]
        if type(val) is not str:
            report["error"] = f"case {cid!r} value must be a string, got {type(val).__name__}"
            return 0, report
        if val not in allowed_states:
            report["error"] = f"case {cid!r} has invalid state {val!r} (allowed: {sorted(allowed_states)})"
            return 0, report

    report["valid"] = True
    per_class: dict[str, dict[str, int]] = {
        st: {"correct": 0, "total": 0} for st in sorted(allowed_states)
    }
    correct = 0
    mismatches = []
    for cid in sorted(expected_keys):
        gt_val = gt_cases[cid]
        pr_val = pred_cases[cid]
        per_class[gt_val]["total"] += 1
        if pr_val == gt_val:
            correct += 1
            per_class[gt_val]["correct"] += 1
        else:
            mismatches.append({"case_id": cid, "gt": gt_val, "pred": pr_val})

    reward = 1 if correct == len(gt_cases) else 0
    report["reward"] = reward
    report["correct_cases"] = correct
    report["accuracy"] = correct / len(gt_cases) if gt_cases else 0.0
    report["per_class"] = per_class
    report["mismatches"] = mismatches
    return reward, report


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify med-gastric-pocus-001 answer.json")
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    reward, report = evaluate(args.gt, args.pred)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{reward}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(
        f"valid={report['valid']} reward={reward} "
        f"correct={report['correct_cases']}/{report['total_cases']} "
        f"error={report['error']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
