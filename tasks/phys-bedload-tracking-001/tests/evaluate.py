#!/usr/bin/env python3
"""Deterministic binary verifier for vle/phys-bedload-tracking-001."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

VALID_CLIPS = ("clip_a", "clip_b")
VALID_STARTS = {f"S{i:02d}" for i in range(1, 11)}
VALID_ENDS = {f"E{i:02d}" for i in range(1, 11)}


def strict_object_pairs_hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject literal duplicate keys and whitespace-colliding keys."""
    out: dict[str, object] = {}
    seen_stripped: set[str] = set()
    for key, value in pairs:
        if not isinstance(key, str):
            raise ValueError(f"non-string JSON key: {key!r}")
        if key in out:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        sk = key.strip()
        if sk in seen_stripped:
            raise ValueError(f"whitespace-colliding JSON object key: {key!r}")
        seen_stripped.add(sk)
        out[key] = value
    return out


def reject_non_finite(token: str) -> None:
    raise ValueError(f"non-standard JSON numeric constant: {token!r}")


def parse_prediction_file(pred_path: Path) -> tuple[dict[str, dict[str, str]] | None, str | None]:
    if not pred_path.is_file():
        return None, f"prediction file not found: {pred_path}"
    try:
        raw_bytes = pred_path.read_bytes()
        if len(raw_bytes) == 0:
            return None, "prediction file is empty"
        if len(raw_bytes) > 1_000_000:
            return None, "prediction file exceeds 1 MB limit"
        text = raw_bytes.decode("utf-8")
    except Exception as exc:
        return None, f"unable to read UTF-8 prediction file: {exc}"

    try:
        data = json.loads(
            text,
            object_pairs_hook=strict_object_pairs_hook,
            parse_constant=reject_non_finite,
        )
    except Exception as exc:
        return None, f"invalid JSON: {exc}"

    if not isinstance(data, dict):
        return None, "root JSON value must be an object"
    if set(data.keys()) != {"matches"}:
        return None, f"root JSON object must contain only key 'matches', got {sorted(data.keys())}"

    matches = data["matches"]
    if not isinstance(matches, dict):
        return None, "'matches' must be a JSON object"
    if any(k != k.strip() for k in matches.keys()):
        return None, "clip keys in 'matches' must not contain leading/trailing whitespace"
    if set(matches.keys()) != set(VALID_CLIPS):
        return None, f"'matches' must have exact keys {list(VALID_CLIPS)}, got {sorted(matches.keys())}"

    cleaned: dict[str, dict[str, str]] = {}
    for clip in VALID_CLIPS:
        sub = matches[clip]
        if not isinstance(sub, dict):
            return None, f"matches[{clip!r}] must be a JSON object"
        if any(k != k.strip() for k in sub.keys()):
            return None, f"start keys in {clip} must not contain leading/trailing whitespace"
        if set(sub.keys()) != VALID_STARTS:
            missing = sorted(VALID_STARTS - set(sub.keys()))
            extra = sorted(set(sub.keys()) - VALID_STARTS)
            return None, f"{clip}: invalid start key set: missing={missing[:5]}, extra={extra[:5]}"

        used_ends: set[str] = set()
        clip_clean: dict[str, str] = {}
        for sid in sorted(VALID_STARTS):
            val = sub[sid]
            if not isinstance(val, str):
                return None, f"{clip}[{sid}] must be a string, got {type(val).__name__}"
            if val != val.strip():
                return None, f"{clip}[{sid}] must not contain leading/trailing whitespace: {val!r}"
            if val not in VALID_ENDS:
                return None, f"{clip}[{sid}] out of range E01-E10: {val!r}"
            if val in used_ends:
                return None, f"{clip}: duplicate end ID assigned (mapping must be a bijection): {val!r}"
            used_ends.add(val)
            clip_clean[sid] = val
        cleaned[clip] = clip_clean

    return cleaned, None


def evaluate(gt_path: Path, pred_path: Path) -> dict[str, object]:
    gt_data = json.loads(gt_path.read_text(encoding="utf-8"))
    gt_matches: dict[str, dict[str, str]] = gt_data["matches"]
    for clip in VALID_CLIPS:
        assert set(gt_matches[clip].keys()) == VALID_STARTS
        assert set(gt_matches[clip].values()) == VALID_ENDS

    pred_matches, err = parse_prediction_file(pred_path)
    total = len(VALID_CLIPS) * len(VALID_STARTS)
    report: dict[str, object] = {
        "task": "vle/phys-bedload-tracking-001",
        "valid_format": False,
        "error": err,
        "correct_count": 0,
        "total": total,
        "by_clip": {c: 0 for c in VALID_CLIPS},
        "continuous_score": 0.0,
        "exact_match": False,
        "passed": False,
        "reward": 0,
    }

    if pred_matches is not None and err is None:
        by_clip = {}
        tot_ok = 0
        for clip in VALID_CLIPS:
            ok = sum(1 for sid in VALID_STARTS if pred_matches[clip][sid] == gt_matches[clip][sid])
            by_clip[clip] = ok
            tot_ok += ok
        exact = tot_ok == total
        report["valid_format"] = True
        report["correct_count"] = tot_ok
        report["by_clip"] = by_clip
        report["continuous_score"] = round(tot_ok / total, 6)
        report["exact_match"] = exact
        report["passed"] = exact
        report["reward"] = 1 if exact else 0
        report["pred_matches"] = pred_matches
        report["gt_matches"] = gt_matches
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Verifier for vle/phys-bedload-tracking-001")
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    report = evaluate(args.gt, args.pred)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
