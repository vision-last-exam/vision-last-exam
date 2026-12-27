"""Offline deterministic verifier for `sport-tennis-bounces-001`."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment

MAX_BYTES = 1_048_576
MAX_EVENTS_PER_RALLY = 40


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


def is_strict_int(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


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
    ref_rallies: dict = gt["rallies"]
    ftol = int(gt["frame_tol"])
    ptol = float(gt["pos_tol_px"])
    W, H = float(gt["width"]), float(gt["height"])

    try:
        sub = load_strict_json(answer_path)
    except Exception as exc:
        return 0, {"reward": 0, "valid": False, "error": str(exc)}

    if not isinstance(sub, dict) or set(sub.keys()) != {"rallies"}:
        return 0, {"reward": 0, "valid": False, "error": "Top-level JSON must have only the \"rallies\" key"}

    sub_rallies = sub["rallies"]
    if not isinstance(sub_rallies, dict) or set(sub_rallies.keys()) != set(ref_rallies.keys()):
        return 0, {"reward": 0, "valid": False, "error": "Rally key set mismatch"}

    tot_ref = tot_sub = tot_tp = 0
    rallies_pass = 0
    max_dt = 0
    max_dp = 0.0
    per_rally = {}

    for rid in sorted(ref_rallies.keys()):
        revs = ref_rallies[rid]
        sevs = sub_rallies[rid]
        if not isinstance(sevs, list) or len(sevs) > MAX_EVENTS_PER_RALLY:
            return 0, {"reward": 0, "valid": False, "error": f"{rid}: must be a list of <= {MAX_EVENTS_PER_RALLY} bounces"}
        parsed = []
        for idx, ev in enumerate(sevs):
            if not isinstance(ev, dict) or set(ev.keys()) != {"frame", "center"}:
                return 0, {"reward": 0, "valid": False, "error": f"{rid}[{idx}]: must have exact keys frame and center"}
            fr, ctr = ev["frame"], ev["center"]
            if not is_strict_int(fr) or fr < 0 or fr > 10000:
                return 0, {"reward": 0, "valid": False, "error": f"{rid}[{idx}].frame invalid: {fr!r}"}
            if not isinstance(ctr, list) or len(ctr) != 2 or not all(is_strict_finite_num(v) for v in ctr):
                return 0, {"reward": 0, "valid": False, "error": f"{rid}[{idx}].center must be [x, y] finite numbers"}
            px, py = float(ctr[0]), float(ctr[1])
            if not (0.0 <= px < W and 0.0 <= py < H):
                return 0, {"reward": 0, "valid": False, "error": f"{rid}[{idx}].center out of bounds"}
            parsed.append((fr, px, py))

        nr, ns = len(revs), len(parsed)
        tot_ref += nr
        tot_sub += ns
        BIG = 1e6
        C = np.full((nr, ns), BIG, dtype=np.float64)
        for i, r in enumerate(revs):
            rf, rx, ry = int(r["frame"]), float(r["center"][0]), float(r["center"][1])
            for j, (sf, sx, sy) in enumerate(parsed):
                dt = abs(sf - rf)
                dp = math.hypot(sx - rx, sy - ry)
                if dt <= ftol and dp <= ptol:
                    C[i, j] = dp + 5.0 * dt

        tp = 0
        r_mdt = 0
        r_mdp = 0.0
        if nr > 0 and ns > 0:
            ri, cj = linear_sum_assignment(C)
            for i, j in zip(ri, cj):
                if C[i, j] < BIG:
                    tp += 1
                    dt = abs(parsed[j][0] - int(revs[i]["frame"]))
                    dp = math.hypot(parsed[j][1] - float(revs[i]["center"][0]), parsed[j][2] - float(revs[i]["center"][1]))
                    r_mdt = max(r_mdt, dt); r_mdp = max(r_mdp, dp)
                    max_dt = max(max_dt, dt); max_dp = max(max_dp, dp)

        r_ok = (tp == nr and ns == nr)
        rallies_pass += int(r_ok)
        tot_tp += tp
        per_rally[rid] = {"pass": r_ok, "tp": tp, "expected": nr, "submitted": ns, "max_dt": r_mdt, "max_d_px": round(r_mdp, 2)}

    f1 = (2.0 * tot_tp / (tot_ref + tot_sub)) if (tot_ref + tot_sub) > 0 else 0.0
    reward = 1 if rallies_pass == len(ref_rallies) else 0
    return reward, {
        "reward": reward,
        "valid": True,
        "rallies_passed": rallies_pass,
        "rallies_total": len(ref_rallies),
        "tp": tot_tp,
        "fp": tot_sub - tot_tp,
        "fn": tot_ref - tot_tp,
        "reference": tot_ref,
        "submitted": tot_sub,
        "event_f1": round(f1, 4),
        "max_dt": max_dt,
        "max_d_px": round(max_dp, 2),
        "per_rally": per_rally,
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
