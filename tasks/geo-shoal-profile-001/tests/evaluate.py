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
    a, b = pred["depth_m"], gold["depth_m"]
    if type(a) is not list or len(a) != 18 or any(type(x) is not Decimal or x <= 0 for x in a):
        return 0, {"status": "invalid profile"}
    mse = sum((x-y)**2 for x,y in zip(a,b)) / 18
    return int(mse <= Decimal("0.30")**2), {"rms_m": float(mse.sqrt())}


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
