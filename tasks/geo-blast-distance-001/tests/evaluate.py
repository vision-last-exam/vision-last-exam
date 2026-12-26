#!/usr/bin/env python3
"""Deterministic verifier for geo-blast-distance-001."""
import argparse
import json
import math
from fractions import Fraction
from pathlib import Path


def reject_dup_keys(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key: {k}")
        out[k] = v
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()

    gt_d = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_c = gt_d["clips"]
    rel_tol = float(gt_d["rel_tol"])
    abs_floor = float(gt_d["abs_tol_floor_m"])
    report = {"task": f"vle/{gt_d['task_id']}", "valid_format": False, "passed_clips": 0, "total": len(gt_c), "continuous_score": 0.0, "reward": 0, "details": {}, "error": None}

    if not args.pred.exists():
        report["error"] = f"missing prediction file: {args.pred}"
    else:
        try:
            data = json.loads(args.pred.read_text(encoding="utf-8"), object_pairs_hook=reject_dup_keys)
            if not isinstance(data, dict) or not isinstance(data.get("distances_m"), dict):
                raise ValueError("root must be object with dict 'distances_m'")
            pd = data["distances_m"]
            if set(pd.keys()) != set(gt_c.keys()):
                raise ValueError("distances_m must contain exact clip_1..clip_6 keys")
            report["valid_format"] = True
            ok = 0
            for cid, g in gt_c.items():
                raw_v = pd.get(cid)
                if isinstance(raw_v, bool) or not isinstance(raw_v, (int, float)) or not math.isfinite(float(raw_v)):
                    report["details"][cid] = {"ok": False, "error": "invalid number"}
                    continue
                pv = float(raw_v)
                gv = float(g["distance_m"])
                tol = max(abs_floor, rel_tol * gv)
                err = abs(pv - gv)
                pf = Fraction(raw_v) if type(raw_v) is int else Fraction(str(pv))
                gf = Fraction(str(g["distance_m"]))
                limit = max(Fraction(str(gt_d["abs_tol_floor_m"])), Fraction(str(gt_d["rel_tol"])) * gf)
                hit = abs(pf - gf) <= limit
                ok += int(hit)
                report["details"][cid] = {"pred_m": round(pv, 1), "gt_m": gv, "abs_err_m": round(err, 1), "tol_m": round(tol, 1), "ok": hit}
            report["passed_clips"] = ok
            report["continuous_score"] = round(ok / len(gt_c), 4)
            report["reward"] = 1 if ok == len(gt_c) else 0
        except Exception as exc:
            report["error"] = f"parse error: {exc}"

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
