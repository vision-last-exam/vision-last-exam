#!/usr/bin/env python3
"""Pure-stdlib strict verifier for forensics-paleography-scribes-001 (TASK_DESIGN.md §4.3)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

MAX_SUBMISSION_BYTES = 1_048_576


def fail(msg: str) -> tuple[int, dict]:
    return 0, {"reward": 0, "valid": False, "error": msg}


def strict_json_loads(raw: str) -> object:
    def reject_const(tok: str) -> None:
        raise ValueError(f"Non-standard JSON constant: {tok!r}")

    def check_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
        out: dict[str, object] = {}
        seen_norm: set[str] = set()
        for k, v in pairs:
            if k in out:
                raise ValueError(f"Duplicate JSON key: {k!r}")
            kn = k.strip()
            if kn in seen_norm:
                raise ValueError(f"Whitespace-colliding JSON key: {k!r}")
            seen_norm.add(kn)
            out[k] = v
        return out

    return json.loads(raw, parse_constant=reject_const, object_pairs_hook=check_pairs)


def grade(sub_path: Path, gt_path: Path) -> tuple[int, dict]:
    if sub_path.is_symlink():
        return fail("Submission file must not be a symlink")
    if not sub_path.is_file():
        return fail(f"Submission file not found: {sub_path}")
    if sub_path.stat().st_size > MAX_SUBMISSION_BYTES:
        return fail("Submission file exceeds 1 MiB limit")

    try:
        raw = sub_path.read_text(encoding="utf-8")
    except Exception as exc:
        return fail(f"UTF-8 read error: {exc}")

    try:
        sub = strict_json_loads(raw)
    except Exception as exc:
        return fail(f"Invalid JSON: {exc}")

    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    gt_map: dict[str, str] = gt["assignments"]
    expected_docs = set(gt_map.keys())
    expected_scribes = set(gt_map.values())

    if not isinstance(sub, dict) or set(sub.keys()) != {"assignments"}:
        return fail("Top-level JSON must be an object with sole key 'assignments'")

    sub_map = sub["assignments"]
    if not isinstance(sub_map, dict) or set(sub_map.keys()) != expected_docs:
        return fail("Key 'assignments' must map exact keys doc_01..doc_36")

    seen_scribes: set[str] = set()
    for doc_id in sorted(expected_docs):
        val = sub_map[doc_id]
        if not isinstance(val, str) or val not in expected_scribes:
            return fail(f"{doc_id}: invalid scribe_id {val!r}")
        if val in seen_scribes:
            return fail(f"Duplicate scribe_id {val!r}: bijection violated")
        seen_scribes.add(val)

    if seen_scribes != expected_scribes:
        return fail("Bijection incomplete: scribe_id set mismatch")

    correct = sum(1 for d in expected_docs if sub_map[d] == gt_map[d])
    reward = 1 if correct == len(expected_docs) else 0
    return reward, {
        "reward": reward,
        "valid": True,
        "correct": correct,
        "total": len(expected_docs),
        "per_doc": {d: (sub_map[d] == gt_map[d]) for d in sorted(expected_docs)},
    }


def main() -> None:
    if len(sys.argv) != 4:
        print("Usage: evaluate.py <answer.json> <reward.txt> <report.json>", file=sys.stderr)
        sys.exit(2)
    ans_p, rew_p, rep_p = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    gt_p = Path(__file__).resolve().parent / "ground_truth.json"
    rew_p.parent.mkdir(parents=True, exist_ok=True)
    rep_p.parent.mkdir(parents=True, exist_ok=True)
    try:
        reward, report = grade(ans_p, gt_p)
    except Exception as exc:
        reward, report = 0, {"reward": 0, "valid": False, "error": f"Unexpected verifier error: {exc}"}
    rew_p.write_text(f"{reward}\n", encoding="utf-8")
    rep_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    sys.exit(0)


if __name__ == "__main__":
    main()
