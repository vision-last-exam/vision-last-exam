#!/usr/bin/env python3
"""Deterministic verifier for med-fundus-dr-001."""
import argparse, json
from pathlib import Path

def reject_dup_keys(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key: {k}")
        out[k] = v
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()
    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    ans_p = Path(args.pred)
    if not ans_p.exists():
        Path(args.reward).write_text("0\n", encoding="utf-8")
        Path(args.report).write_text(json.dumps({"reward": 0, "error": "missing answer.json"}, indent=2) + "\n", encoding="utf-8")
        return
    try:
        pred = json.loads(ans_p.read_text(encoding="utf-8"), object_pairs_hook=reject_dup_keys)
        if not isinstance(pred, dict): raise ValueError("root must be object")
        pg = pred["grades"]
        if not isinstance(pg, dict) or set(pg.keys()) != set(gt["grades"].keys()):
            raise ValueError("grades must map exact case IDs")
    except Exception as e:
        Path(args.reward).write_text("0\n", encoding="utf-8")
        Path(args.report).write_text(json.dumps({"reward": 0, "error": f"parse error: {e}"}, indent=2) + "\n", encoding="utf-8")
        return

    exact = 0; max_err = 0; mae_sum = 0; details = {}
    for cid, g in gt["grades"].items():
        if cid not in pg:
            details[cid] = "missing"; max_err = 99; continue
        pv = pg[cid]
        if type(pv) is not int or not (0 <= pv <= 4):
            details[cid] = "bad_int"; max_err = 99; continue
        err = abs(pv - g)
        mae_sum += err
        max_err = max(max_err, err)
        if err == 0: exact += 1
        details[cid] = f"pred={pv} gt={g} err={err}"

    # Strict exact pass: all 10/10 exact ICDR grades
    reward = 1 if (exact >= int(gt.get("min_exact", len(gt["grades"]))) and max_err == 0) else 0
    rep = {"exact": exact, "total": len(gt["grades"]), "max_err": max_err, "mae": round(mae_sum/len(gt["grades"]), 3), "reward": reward, "details": details}
    Path(args.reward).write_text(f"{reward}\n", encoding="utf-8")
    Path(args.report).write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=2))

if __name__ == "__main__":
    main()
