"""Offline deterministic verifier for `ind-laser-meltpool-001`."""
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
    ref_clips: dict[str, str] = gt["clips"]
    allowed: set[str] = set(gt["allowed_labels"])

    try:
        sub = load_strict_json(answer_path)
    except Exception as exc:
        return 0, {"reward": 0, "valid": False, "error": str(exc)}

    if not isinstance(sub, dict) or set(sub.keys()) != {"clips"}:
        return 0, {"reward": 0, "valid": False, "error": "Top-level JSON must have only the \"clips\" key"}

    sub_clips = sub["clips"]
    if not isinstance(sub_clips, dict) or set(sub_clips.keys()) != set(ref_clips.keys()):
        return 0, {"reward": 0, "valid": False, "error": "Clip key set mismatch"}

    correct = 0
    per_clip = {}
    confusion: dict[str, int] = {}
    for cid in sorted(ref_clips.keys()):
        val = sub_clips[cid]
        if not isinstance(val, str) or val not in allowed:
            return 0, {"reward": 0, "valid": False, "error": f"{cid}: invalid label {val!r}"}
        gt_lbl = ref_clips[cid]
        ok = (val == gt_lbl)
        if ok:
            correct += 1
        else:
            pair = f"{gt_lbl}->{val}"
            confusion[pair] = confusion.get(pair, 0) + 1
        per_clip[cid] = {"pass": ok, "pred": val, "gt": gt_lbl}

    total = len(ref_clips)
    reward = 1 if correct == total else 0
    return reward, {
        "reward": reward,
        "valid": True,
        "correct": correct,
        "total": total,
        "accuracy": round(correct / total, 4) if total else 0.0,
        "confusions": confusion,
        "per_clip": per_clip,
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
