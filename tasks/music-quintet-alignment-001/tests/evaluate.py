"""Offline deterministic verifier for `music-quintet-alignment-001`."""
from __future__ import annotations

import json
import sys
from pathlib import Path

MAX_BYTES = 1_048_576


def reject_constants(token: str):
    raise ValueError(f"Non-standard JSON constant not allowed: {token}")


def strict_object_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    seen_stripped: set[str] = set()
    for k, v in pairs:
        if not isinstance(k, str):
            raise ValueError("Non-string object key")
        ks = k.strip()
        if k in out or ks in seen_stripped:
            raise ValueError(f"Duplicate or whitespace-colliding key: {k!r}")
        out[k] = v
        seen_stripped.add(ks)
    return out


def load_strict_json(path: Path) -> object:
    if path.is_symlink():
        raise ValueError("Submission file must not be a symlink")
    if not path.is_file():
        raise FileNotFoundError(f"Submission file not found: {path}")
    size = path.stat().st_size
    if size > MAX_BYTES:
        raise ValueError(f"Submission exceeds maximum size ({size} > {MAX_BYTES} bytes)")
    raw = path.read_bytes().decode("utf-8")
    return json.loads(raw, parse_constant=reject_constants, object_pairs_hook=strict_object_pairs)


def grade(answer_path: Path, gt_path: Path) -> tuple[int, dict]:
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    ref_m: dict[str, str] = gt["matches"]
    expected_scores = set(ref_m.keys())
    expected_clips = set(ref_m.values())

    try:
        sub = load_strict_json(answer_path)
    except Exception as exc:
        return 0, {"reward": 0, "valid": False, "error": str(exc)}

    if not isinstance(sub, dict) or set(sub.keys()) != {"matches"}:
        return 0, {"reward": 0, "valid": False, "error": "Top-level JSON must have only the \"matches\" key"}

    sub_m = sub["matches"]
    if not isinstance(sub_m, dict) or set(sub_m.keys()) != expected_scores:
        return 0, {"reward": 0, "valid": False, "error": "Score key set mismatch"}

    seen_clips: set[str] = set()
    for sid in sorted(expected_scores):
        val = sub_m[sid]
        if not isinstance(val, str) or val not in expected_clips:
            return 0, {"reward": 0, "valid": False, "error": f"{sid}: invalid clip id {val!r}"}
        if val in seen_clips:
            return 0, {"reward": 0, "valid": False, "error": f"Duplicate clip assignment (not a bijection): {val!r}"}
        seen_clips.add(val)

    correct = 0
    per_score = {}
    for sid in sorted(expected_scores):
        ok = (sub_m[sid] == ref_m[sid])
        if ok:
            correct += 1
        per_score[sid] = {"pass": ok, "pred": sub_m[sid], "gt": ref_m[sid]}

    total = len(expected_scores)
    reward = 1 if correct == total else 0
    return reward, {
        "reward": reward,
        "valid": True,
        "correct": correct,
        "total": total,
        "accuracy": round(correct / total, 4) if total else 0.0,
        "per_score": per_score,
    }


def main():
    if len(sys.argv) != 4:
        print("Usage: evaluate.py <answer.json> <reward.txt> <report.json>", file=sys.stderr)
        sys.exit(2)
    ans_p, rew_p, rep_p = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    gt_p = Path(__file__).resolve().parent / "gt.json"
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
