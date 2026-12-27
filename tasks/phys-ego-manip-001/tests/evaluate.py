#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, math
from pathlib import Path

TOP_KEYS = {"clips", "tortuosity_ranking"}
CLIP_KEYS = {"moved_objects", "path_tortuosity_ratio", "net_rotation_deg"}
EPS = 1e-9

def reject_bad_keys(pairs):
    out = {}
    seen = set()
    for k, v in pairs:
        if k != k.strip():
            raise ValueError(f"Whitespace-padded key: {k!r}")
        if k in out or k.strip() in seen:
            raise ValueError(f"Duplicate key: {k!r}")
        seen.add(k.strip())
        out[k] = v
    return out

def reject_const(tok):
    raise ValueError(f"Non-finite constant: {tok!r}")

def req_num(val, label):
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{label} must be a finite JSON number")
    fv = float(val)
    if not math.isfinite(fv):
        raise ValueError(f"{label} must be finite")
    return fv

def write_out(rp, rep, reward, report):
    rp.parent.mkdir(parents=True, exist_ok=True)
    rep.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(f"{reward}\n", encoding="utf-8")
    rep.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_clips = gt["clips"]
    tol_t_rel = float(gt["tolerances"]["tortuosity_rel"])
    tol_t_abs = float(gt["tolerances"]["tortuosity_abs_floor"])
    tol_r = float(gt["tolerances"]["net_rotation_deg"])
    gt_trank = gt["tortuosity_ranking"]
    expected_cids = set(gt_clips.keys())

    err = None
    per_clip = {}
    passed = 0
    total = 3 * len(expected_cids) + 1
    trank_ok = False
    max_t_rel = 0.0
    max_r_err = 0.0

    try:
        if not args.pred.is_file():
            raise FileNotFoundError(f"Prediction file not found: {args.pred}")
        raw = args.pred.read_text(encoding="utf-8")
        if not raw.strip():
            raise ValueError("Empty prediction file")
        pred = json.loads(raw, object_pairs_hook=reject_bad_keys, parse_constant=reject_const)
        if type(pred) is not dict or set(pred.keys()) != TOP_KEYS:
            raise ValueError(f"Top-level keys must equal {sorted(TOP_KEYS)}")
        pclips = pred["clips"]
        if type(pclips) is not dict or set(pclips.keys()) != expected_cids:
            raise ValueError(f"clips keys must equal {sorted(expected_cids)}")
        ptr = pred["tortuosity_ranking"]
        if not isinstance(ptr, list) or not all(isinstance(x, str) for x in ptr):
            raise ValueError("tortuosity_ranking must be a list of clip ID strings")
        if len(ptr) != len(expected_cids) or set(ptr) != expected_cids:
            raise ValueError(f"tortuosity_ranking must be an exact permutation of {sorted(expected_cids)}")

        for cid in sorted(expected_cids):
            entry = pclips[cid]
            if type(entry) is not dict or set(entry.keys()) != CLIP_KEYS:
                raise ValueError(f"clips.{cid} must have exact keys {sorted(CLIP_KEYS)}")
            mo = entry["moved_objects"]
            if not isinstance(mo, list) or not all(isinstance(x, str) for x in mo) or len(mo) != len(set(mo)):
                raise ValueError(f"clips.{cid}.moved_objects must be a list of unique strings")
            t_val = req_num(entry["path_tortuosity_ratio"], f"clips.{cid}.path_tortuosity_ratio")
            r_val = req_num(entry["net_rotation_deg"], f"clips.{cid}.net_rotation_deg")
            if t_val < 1.0 - EPS:
                raise ValueError(f"clips.{cid}.path_tortuosity_ratio must be >= 1.0")
            if not (0.0 <= r_val <= 180.0):
                raise ValueError(f"clips.{cid}.net_rotation_deg must be in [0, 180]")

            g = gt_clips[cid]
            gt_t = float(g["path_tortuosity_ratio"])
            gt_r = float(g["net_rotation_deg"])
            mo_ok = (set(mo) == set(g["moved_objects"]))
            t_err = abs(t_val - gt_t)
            t_lim = max(tol_t_abs, tol_t_rel * gt_t)
            t_ok = (t_err <= t_lim + EPS)
            r_err = abs(r_val - gt_r)
            r_ok = (r_err <= tol_r + EPS)
            max_t_rel = max(max_t_rel, t_err / max(gt_t, 1e-9))
            max_r_err = max(max_r_err, r_err)
            passed += int(mo_ok) + int(t_ok) + int(r_ok)
            per_clip[cid] = {
                "moved_objects_pass": mo_ok,
                "tortuosity_err": round(t_err, 4),
                "tortuosity_limit": round(t_lim, 4),
                "tortuosity_pass": t_ok,
                "net_rotation_err_deg": round(r_err, 4),
                "net_rotation_pass": r_ok,
            }

        trank_ok = (ptr == gt_trank)
        passed += int(trank_ok)
    except Exception as exc:
        err = str(exc)

    all_pass = (err is None) and (passed == total)
    reward = 1 if all_pass else 0
    report = {
        "reward": reward,
        "error": err,
        "summary": {
            "passed": passed,
            "total": total,
            "all_passed": all_pass,
            "tortuosity_ranking_pass": trank_ok,
            "max_tortuosity_rel_err": round(max_t_rel, 4) if err is None else None,
            "max_net_rotation_err_deg": round(max_r_err, 4) if err is None else None,
        },
        "clips": per_clip,
    }
    write_out(args.reward, args.report, reward, report)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
