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
    x = pred["seconds"]
    if type(x) is not list or len(x) != 2:
        return 0, {"status": "schema"}
    if not all(type(t) is Decimal and t.is_finite() for t in x) or not 0 <= x[0] < x[1] <= 512:
        return 0, {"status": "invalid time"}
    correct = [t - 8 <= v <= t + 8 for v, t in zip(x, gold["seconds"])]
    return int(all(correct)), {"within_limit": correct}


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
