#!/usr/bin/env python3
import argparse, json
from pathlib import Path


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON field")
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    gmap = gt["mapping"]
    min_ok = int(gt.get("pass_min_correct", len(gmap)))

    pred_p = Path(args.pred)
    if not pred_p.exists():
        Path(args.reward).write_text("0\n")
        Path(args.report).write_text(json.dumps({"error": "missing answer.json", "reward": 0}, indent=2))
        return
    try:
        pred = json.loads(pred_p.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    except Exception as e:
        Path(args.reward).write_text("0\n")
        Path(args.report).write_text(json.dumps({"error": f"invalid json: {e}", "reward": 0}, indent=2))
        return

    pmap = pred.get("mapping") if isinstance(pred, dict) else None
    if not isinstance(pmap, dict):
        Path(args.reward).write_text("0\n")
        Path(args.report).write_text(json.dumps({"error": "missing 'mapping' dict", "reward": 0}, indent=2))
        return

    ok_n = 0
    details = {}
    used = set()
    for vid, exp in gmap.items():
        raw = pmap.get(vid)
        got = raw.strip() if isinstance(raw, str) else ""
        if got.endswith(".wav"): got = got[:-4]
        used.add(got)
        ok = (got == exp)
        if ok: ok_n += 1
        details[vid] = {"expected": exp, "got": got, "ok": ok}

    is_bijection = pmap.keys() == gmap.keys() and used == set(gmap.values())
    reward = 1 if (ok_n >= min_ok and is_bijection) else 0
    Path(args.reward).write_text(f"{reward}\n")
    Path(args.report).write_text(json.dumps({"correct": ok_n, "total": len(gmap), "is_bijection": is_bijection, "reward": reward, "details": details}, indent=2))

if __name__ == "__main__":
    main()
