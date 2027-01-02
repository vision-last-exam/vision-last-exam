"""Offline, binary verifier."""
import json
import os
from decimal import Decimal, localcontext
from pathlib import Path

HERE = Path(__file__).resolve().parent


def unique(pairs):
    x = {}
    for key, value in pairs:
        if key in x or key.strip() != key:
            raise ValueError("invalid key")
        x[key] = value
    return x


def number(text):
    val = Decimal(text)
    if not val.is_finite():
        raise ValueError("nonfinite number")
    return val


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_int=number, parse_float=number, parse_constant=number)


def compare(pred, gold):
    p, q = pred["flow_ml_s"], gold["flow_ml_s"]
    if type(p) is not list or len(p) != 20 or any(type(x) is not Decimal or
            not x.is_finite() or abs(x) > 1000000 for x in p):
        return 0, {"status": "invalid flow curve"}
    mu = sum(q) / 20
    variation = sum((x - mu)**2 for x in q)
    err = min(sum((x - q[(i+k) % 20])**2 for i, x in enumerate(p)) for k in range(20))
    return int(4*err <= variation), {"rmse_ml_s": float((err/20).sqrt()),
                                     "relative_rmse": float((err/variation).sqrt())}


def grade(path):
    pred = load(path)
    gold = load(HERE / "gt.json")
    if type(pred) is not dict or pred.keys() != gold.keys():
        return 0, {"status": "schema"}
    with localcontext() as ctx:
        ctx.prec = 190
        return compare(pred, gold)


def main():
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    out = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    out.mkdir(parents=True, exist_ok=True)
    try:
        reward, detail = grade(workspace / "answer.json")
        body = json.dumps(dict(reward=reward, **detail), allow_nan=False)
    except Exception:
        reward = 0
        body = json.dumps({"reward": 0, "status": "missing or invalid answer"})
    (out / "report.json").write_text(body + "\n", encoding="utf-8")
    (out / "reward.txt").write_text(str(reward) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
