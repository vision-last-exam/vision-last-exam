#!/usr/bin/env python3
"""Offline stdlib-only deterministic binary {0,1} verifier for geo-coral-labyrinth-001."""
import argparse, json, os
from collections import Counter
from pathlib import Path

TID = "geo-coral-labyrinth-001"
DEF_GT = Path(__file__).resolve().parent / "gt.json"
DEF_LOG = Path("/logs/verifier")


class BadJSON(ValueError):
    pass


def _pairs(ps):
    out = {}
    for k, v in ps:
        if not isinstance(k, str) or k != k.strip() or k in out:
            raise BadJSON(f"Bad/dup key: {k!r}")
        out[k] = v
    return out


def _no_sur(x):
    if isinstance(x, str):
        if any(0xD800 <= ord(c) <= 0xDFFF for c in x):
            raise BadJSON("Unpaired surrogate")
    elif isinstance(x, dict):
        for k, v in x.items():
            _no_sur(k); _no_sur(v)
    elif isinstance(x, list):
        for v in x:
            _no_sur(v)


def _load(p):
    raw = p.read_bytes().decode("utf-8", errors="strict")
    if not raw.strip():
        raise BadJSON("Empty")
    obj = json.loads(raw, object_pairs_hook=_pairs, parse_constant=lambda t: (_ for _ in ()).throw(BadJSON(t)))
    _no_sur(obj)
    return obj


def _ok(x):
    return isinstance(x, str) and bool(x) and x == x.strip()


def _err(msg, n=0):
    return 0, {"task_id": TID, "reward": 0, "exact_match": False, "is_injective": False,
               "correct": 0, "total": n, "accuracy": 0.0, "error": msg, "per_clip": {}}


def grade(pred_p, gt_p):
    try:
        gt = _load(gt_p)
        exp = gt.get("matches") if isinstance(gt, dict) else None
        pool = gt.get("valid_sections") if isinstance(gt, dict) else None
        if not (isinstance(exp, dict) and exp and isinstance(pool, list) and pool
                and all(_ok(k) and _ok(v) for k, v in exp.items()) and all(_ok(v) for v in pool)):
            return _err("Malformed gt.json")
        keys, okv = set(exp), set(pool)
        if len(okv) != len(pool) or len(set(exp.values())) != len(keys) or not set(exp.values()).issubset(okv):
            return _err("Invalid GT")
    except Exception as e:
        return _err(f"GT error: {e}")

    n = len(keys)
    if not pred_p.is_file():
        return _err(f"Missing: {pred_p}", n)
    try:
        sub = _load(pred_p)
    except Exception as e:
        return _err(f"Invalid JSON: {e}", n)
    if not isinstance(sub, dict) or set(sub) != {"matches"} or not isinstance(sub["matches"], dict):
        return _err("Root must contain only 'matches' dict", n)
    m = sub["matches"]
    if set(m) != keys:
        return _err(f"Keys mismatch: {sorted(keys ^ set(m))}", n)
    preds = []
    for k in sorted(keys):
        v = m[k]
        if not _ok(v) or v not in okv:
            return _err(f"Bad value for {k!r}: {v!r}", n)
        preds.append(v)
    dups = sorted(v for v, c in Counter(preds).items() if c > 1)
    if dups:
        return _err(f"Duplicate sections: {dups}", n)
    per = {k: {"predicted": m[k], "match": m[k] == exp[k]} for k in sorted(keys)}
    ok = sum(int(d["match"]) for d in per.values())
    rew = int(ok == n)
    return rew, {"task_id": TID, "reward": rew, "exact_match": bool(rew), "is_injective": True,
                 "correct": ok, "total": n, "accuracy": ok / n, "error": None, "per_clip": per}


def main(argv=None):
    ws = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    ld = Path(os.environ.get("VLE_LOG_DIR", str(DEF_LOG)))
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", type=Path, default=DEF_GT)
    ap.add_argument("--pred", "--answer", dest="pred", type=Path, default=ws / "answer.json")
    ap.add_argument("--reward", "--reward-path", dest="reward", type=Path)
    ap.add_argument("--report", "--report-path", dest="report", type=Path)
    a = ap.parse_args(argv)
    try:
        rew, rep = grade(a.pred, a.gt)
    except Exception as e:
        rew, rep = _err(f"Unhandled: {e}")
    rew = int(rew == 1); rep["reward"] = rew
    for p, txt in [(a.reward or (ld / "reward.txt" if ld.exists() else None), f"{rew}\n"),
                   (a.report, json.dumps(rep, ensure_ascii=False, indent=2) + "\n")]:
        if p:
            try: p.parent.mkdir(parents=True, exist_ok=True); p.write_text(txt, "utf-8")
            except Exception: pass
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
