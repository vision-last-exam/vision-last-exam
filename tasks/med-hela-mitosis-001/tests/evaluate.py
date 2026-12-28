"""Offline deterministic verifier for `med-hela-mitosis-001`."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from scipy.optimize import linear_sum_assignment
import numpy as np

MAX_BYTES = 1_048_576
IMG_SIZE = 512.0
MAX_FRAME = 83
MAX_EVENTS = 100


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
    try:
        return math.isfinite(v)
    except OverflowError:
        return False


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
    ref_seqs: dict = gt["sequences"]
    tol_f = int(gt["frame_tol"])
    tol_px = float(gt["pos_tol_px"])

    try:
        sub = load_strict_json(answer_path)
    except Exception as exc:
        return 0, {"reward": 0, "valid": False, "error": str(exc)}

    if not isinstance(sub, dict) or set(sub.keys()) != {"sequences"}:
        return 0, {"reward": 0, "valid": False, "error": "Top-level JSON must have only the \"sequences\" key"}

    sub_seqs = sub["sequences"]
    if not isinstance(sub_seqs, dict) or set(sub_seqs.keys()) != set(ref_seqs.keys()):
        return 0, {"reward": 0, "valid": False, "error": "Sequence key mismatch"}

    tot_ref = 0
    tot_sub = 0
    tot_tp = 0
    all_ok = True
    per_seq = {}

    for sid in sorted(ref_seqs.keys()):
        revs = ref_seqs[sid]
        sevs = sub_seqs[sid]
        if not isinstance(sevs, list) or len(sevs) > MAX_EVENTS:
            return 0, {"reward": 0, "valid": False, "error": f"{sid}: must be a list of <= {MAX_EVENTS} events"}
        parsed = []
        for idx, ev in enumerate(sevs):
            if not isinstance(ev, dict) or set(ev.keys()) != {"frame", "center"}:
                return 0, {"reward": 0, "valid": False, "error": f"{sid}[{idx}]: must have exact keys frame and center"}
            fr = ev["frame"]
            ctr = ev["center"]
            if not is_strict_int(fr) or not (1 <= fr <= MAX_FRAME):
                return 0, {"reward": 0, "valid": False, "error": f"{sid}[{idx}].frame must be int in [1, {MAX_FRAME}]"}
            if not isinstance(ctr, list) or len(ctr) != 2 or not all(is_strict_finite_num(v) for v in ctr):
                return 0, {"reward": 0, "valid": False, "error": f"{sid}[{idx}].center must be [x, y] finite numbers"}
            px, py = float(ctr[0]), float(ctr[1])
            if not (24.0 <= px <= 488.0 and 24.0 <= py <= 488.0):
                return 0, {"reward": 0, "valid": False, "error": f"{sid}[{idx}].center outside interior ROI [24, 488]"}
            parsed.append((fr, px, py))

        nr, ns = len(revs), len(parsed)
        tot_ref += nr
        tot_sub += ns
        BIG = 1e6
        C = np.full((nr, ns), BIG, dtype=np.float64)
        for i, r in enumerate(revs):
            rf, rx, ry = int(r["frame"]), float(r["center"][0]), float(r["center"][1])
            for j, (sf, sx, sy) in enumerate(parsed):
                df = abs(sf - rf)
                dp = math.hypot(sx - rx, sy - ry)
                if df <= tol_f and dp <= tol_px:
                    C[i, j] = dp + 2.0 * df
        tp = 0
        max_df = 0
        max_dp = 0.0
        if nr > 0 and ns > 0:
            ri, cj = linear_sum_assignment(C)
            for i, j in zip(ri, cj):
                if C[i, j] < BIG:
                    tp += 1
                    df = abs(parsed[j][0] - int(revs[i]["frame"]))
                    dp = math.hypot(parsed[j][1] - float(revs[i]["center"][0]), parsed[j][2] - float(revs[i]["center"][1]))
                    max_df = max(max_df, df)
                    max_dp = max(max_dp, dp)
        fp = ns - tp
        fn = nr - tp
        s_ok = (tp == nr and fp == 0 and fn == 0)
        if not s_ok:
            all_ok = False
        tot_tp += tp
        per_seq[sid] = {
            "pass": s_ok,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "expected": nr,
            "submitted": ns,
            "max_frame_err": max_df,
            "max_pos_err_px": round(max_dp, 3),
        }

    f1 = (2.0 * tot_tp / (tot_ref + tot_sub)) if (tot_ref + tot_sub) > 0 else 0.0
    reward = 1 if all_ok else 0
    return reward, {
        "reward": reward,
        "valid": True,
        "tp": tot_tp,
        "fp": tot_sub - tot_tp,
        "fn": tot_ref - tot_tp,
        "reference": tot_ref,
        "submitted": tot_sub,
        "event_f1": round(f1, 4),
        "per_sequence": per_seq,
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
