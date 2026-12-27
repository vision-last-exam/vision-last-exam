"""Offline deterministic verifier for `phys-granular-shear-001`."""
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
    ref_cycles: dict = gt["cycles"]
    tol = float(gt["pos_tol_px"])
    W, H = float(gt["width"]), float(gt["height"])

    try:
        sub = load_strict_json(answer_path)
    except Exception as exc:
        return 0, {"reward": 0, "valid": False, "error": str(exc)}

    if not isinstance(sub, dict) or set(sub.keys()) != {"cycles"}:
        return 0, {"reward": 0, "valid": False, "error": "Top-level JSON must have only the \"cycles\" key"}

    sub_cycles = sub["cycles"]
    if not isinstance(sub_cycles, dict) or set(sub_cycles.keys()) != set(ref_cycles.keys()):
        return 0, {"reward": 0, "valid": False, "error": "Cycle key set mismatch"}

    tot = passed = cyc_pass = 0
    max_err = 0.0
    failures = []
    per_cycle = {}

    for cid in sorted(ref_cycles.keys()):
        rdisks = ref_cycles[cid]
        sdisks = sub_cycles[cid]
        if not isinstance(sdisks, dict) or set(sdisks.keys()) != set(rdisks.keys()):
            return 0, {"reward": 0, "valid": False, "error": f"{cid}: disk key set mismatch"}
        c_ok = 0
        c_max = 0.0
        for did in sorted(rdisks.keys()):
            val = sdisks[did]
            if not isinstance(val, list) or len(val) != 2 or not all(is_strict_finite_num(v) for v in val):
                return 0, {"reward": 0, "valid": False, "error": f"{cid}.{did}: must be [x, y] finite numbers"}
            px, py = float(val[0]), float(val[1])
            if not (0.0 <= px < W and 0.0 <= py < H):
                return 0, {"reward": 0, "valid": False, "error": f"{cid}.{did}: out of bounds"}
            gx, gy = float(rdisks[did][0]), float(rdisks[did][1])
            err = math.hypot(px - gx, py - gy)
            tot += 1
            c_max = max(c_max, err)
            max_err = max(max_err, err)
            if err <= tol:
                c_ok += 1
                passed += 1
            else:
                failures.append({"cycle": cid, "disk": did, "err_px": round(err, 2), "pred": [round(px, 1), round(py, 1)], "gt": [gx, gy]})
        ok = (c_ok == len(rdisks))
        cyc_pass += int(ok)
        per_cycle[cid] = {"pass": ok, "passed": c_ok, "total": len(rdisks), "max_err_px": round(c_max, 2)}

    reward = 1 if passed == tot else 0
    return reward, {
        "reward": reward,
        "valid": True,
        "cycles_passed": cyc_pass,
        "cycles_total": len(ref_cycles),
        "disks_passed": passed,
        "disks_total": tot,
        "max_err_px": round(max_err, 3),
        "failures": failures[:15],
        "per_cycle": per_cycle,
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
