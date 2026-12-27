"""Offline deterministic verifier for `med-sperm-tracking-001`."""
from __future__ import annotations

import json
import math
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


def is_strict_finite_num(v: object) -> bool:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    return math.isfinite(float(v))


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
    ref_samples: dict = gt["samples"]
    tol = float(gt["pos_tol_px"])
    W, H = float(gt["width"]), float(gt["height"])

    try:
        sub = load_strict_json(answer_path)
    except Exception as exc:
        return 0, {"reward": 0, "valid": False, "error": str(exc)}

    if not isinstance(sub, dict) or set(sub.keys()) != {"samples"}:
        return 0, {"reward": 0, "valid": False, "error": "Top-level JSON must have only the \"samples\" key"}

    sub_samples = sub["samples"]
    if not isinstance(sub_samples, dict) or set(sub_samples.keys()) != set(ref_samples.keys()):
        return 0, {"reward": 0, "valid": False, "error": "Sample key set mismatch"}

    tot_cells = passed_cells = samples_passed = 0
    max_err = 0.0
    failures = []
    per_sample = {}

    for sid in sorted(ref_samples.keys()):
        rcells = ref_samples[sid]
        scells = sub_samples[sid]
        if not isinstance(scells, dict) or set(scells.keys()) != set(rcells.keys()):
            return 0, {"reward": 0, "valid": False, "error": f"{sid}: cell key set mismatch"}
        s_pass = 0
        s_max = 0.0
        for cid in sorted(rcells.keys()):
            val = scells[cid]
            if not isinstance(val, list) or len(val) != 2 or not all(is_strict_finite_num(v) for v in val):
                return 0, {"reward": 0, "valid": False, "error": f"{sid}.{cid}: must be [x, y] finite numbers"}
            px, py = float(val[0]), float(val[1])
            if not (0.0 <= px < W and 0.0 <= py < H):
                return 0, {"reward": 0, "valid": False, "error": f"{sid}.{cid}: out of bounds"}
            gx, gy = float(rcells[cid][0]), float(rcells[cid][1])
            err = math.hypot(px - gx, py - gy)
            tot_cells += 1
            s_max = max(s_max, err)
            max_err = max(max_err, err)
            if err <= tol:
                s_pass += 1
                passed_cells += 1
            else:
                failures.append({"sample": sid, "cell": cid, "err_px": round(err, 2), "pred": [round(px, 1), round(py, 1)], "gt": [gx, gy]})
        ok = (s_pass == len(rcells))
        samples_passed += int(ok)
        per_sample[sid] = {"pass": ok, "passed": s_pass, "total": len(rcells), "max_err_px": round(s_max, 2)}

    reward = 1 if passed_cells == tot_cells else 0
    return reward, {
        "reward": reward,
        "valid": True,
        "samples_passed": samples_passed,
        "samples_total": len(ref_samples),
        "cells_passed": passed_cells,
        "cells_total": tot_cells,
        "max_err_px": round(max_err, 3),
        "failures": failures[:15],
        "per_sample": per_sample,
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
