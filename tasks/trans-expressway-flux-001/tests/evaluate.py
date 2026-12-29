"""Offline deterministic verifier for `trans-expressway-flux-001`."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment

MAX_BYTES = 1_048_576
MAX_EVENTS_PER_CLIP = 80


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
    ref_clips: dict = gt["clips"]
    ftol = int(gt["frame_tol"])
    ptol = float(gt["pos_tol_px"])
    W, H = float(gt["width"]), float(gt["height"])

    try:
        sub = load_strict_json(answer_path)
    except Exception as exc:
        return 0, {"reward": 0, "valid": False, "error": str(exc)}

    if not isinstance(sub, dict) or set(sub.keys()) != {"clips"}:
        return 0, {"reward": 0, "valid": False, "error": "Top-level JSON must have only the \"clips\" key"}

    sub_clips = sub["clips"]
    if not isinstance(sub_clips, dict) or set(sub_clips.keys()) != set(ref_clips.keys()):
        return 0, {"reward": 0, "valid": False, "error": "Clip key set mismatch"}

    tot_ref = tot_sub = tot_tp = clips_pass = 0
    max_dt1 = max_dt2 = 0
    max_dp = 0.0
    per_clip = {}

    for cid in sorted(ref_clips.keys()):
        revs = ref_clips[cid]
        sevs = sub_clips[cid]
        if not isinstance(sevs, list) or len(sevs) > MAX_EVENTS_PER_CLIP:
            return 0, {"reward": 0, "valid": False, "error": f"{cid}: must be a list of <= {MAX_EVENTS_PER_CLIP} passages"}
        parsed = []
        for idx, ev in enumerate(sevs):
            if not isinstance(ev, dict) or set(ev.keys()) != {"entry_frame", "exit_frame", "exit_center"}:
                return 0, {"reward": 0, "valid": False, "error": f"{cid}[{idx}]: must have exact keys entry_frame, exit_frame, exit_center"}
            ef1, ef2, ctr = ev["entry_frame"], ev["exit_frame"], ev["exit_center"]
            if not (is_strict_int(ef1) and is_strict_int(ef2) and 0 <= ef1 and ef1 + 3 < ef2 < 220):
                return 0, {"reward": 0, "valid": False, "error": f"{cid}[{idx}]: invalid entry/exit frames ({ef1!r}, {ef2!r})"}
            if not isinstance(ctr, list) or len(ctr) != 2 or not all(is_strict_finite_num(v) for v in ctr):
                return 0, {"reward": 0, "valid": False, "error": f"{cid}[{idx}].exit_center must be [x, y] finite numbers"}
            px, py = float(ctr[0]), float(ctr[1])
            if not (0.0 <= px < W and 0.0 <= py < H):
                return 0, {"reward": 0, "valid": False, "error": f"{cid}[{idx}].exit_center out of bounds"}
            parsed.append((ef1, ef2, px, py))

        nr, ns = len(revs), len(parsed)
        tot_ref += nr
        tot_sub += ns
        BIG = 1e6
        C = np.full((nr, ns), BIG, dtype=np.float64)
        for i, r in enumerate(revs):
            rf1, rf2, rx, ry = int(r["entry_frame"]), int(r["exit_frame"]), float(r["exit_center"][0]), float(r["exit_center"][1])
            for j, (sf1, sf2, sx, sy) in enumerate(parsed):
                dt1, dt2 = abs(sf1 - rf1), abs(sf2 - rf2)
                dp = math.hypot(sx - rx, sy - ry)
                if dt1 <= ftol and dt2 <= ftol and dp <= ptol:
                    C[i, j] = dp + 4.0 * (dt1 + dt2)

        tp = 0
        c_dt1 = c_dt2 = 0
        c_dp = 0.0
        if nr > 0 and ns > 0:
            ri, cj = linear_sum_assignment(C)
            for i, j in zip(ri, cj):
                if C[i, j] < BIG:
                    tp += 1
                    dt1 = abs(parsed[j][0] - int(revs[i]["entry_frame"]))
                    dt2 = abs(parsed[j][1] - int(revs[i]["exit_frame"]))
                    dp = math.hypot(parsed[j][2] - float(revs[i]["exit_center"][0]), parsed[j][3] - float(revs[i]["exit_center"][1]))
                    c_dt1 = max(c_dt1, dt1); c_dt2 = max(c_dt2, dt2); c_dp = max(c_dp, dp)
                    max_dt1 = max(max_dt1, dt1); max_dt2 = max(max_dt2, dt2); max_dp = max(max_dp, dp)

        ok = (tp == nr and ns == nr)
        clips_pass += int(ok)
        tot_tp += tp
        per_clip[cid] = {"pass": ok, "tp": tp, "expected": nr, "submitted": ns, "max_dt": [c_dt1, c_dt2], "max_d_px": round(c_dp, 1)}

    f1 = (2.0 * tot_tp / (tot_ref + tot_sub)) if (tot_ref + tot_sub) > 0 else 0.0
    reward = 1 if clips_pass == len(ref_clips) else 0
    return reward, {
        "reward": reward,
        "valid": True,
        "clips_passed": clips_pass,
        "clips_total": len(ref_clips),
        "tp": tot_tp,
        "fp": tot_sub - tot_tp,
        "fn": tot_ref - tot_tp,
        "reference": tot_ref,
        "submitted": tot_sub,
        "event_f1": round(f1, 4),
        "max_dt": [max_dt1, max_dt2],
        "max_d_px": round(max_dp, 2),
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
