"""Deterministic, binary scoring for a single UTF-8 JSON object."""
import json
import os
from decimal import Decimal, localcontext
from pathlib import Path

HERE = Path(__file__).resolve().parent


def unique(items):
    result = {}
    for key, value in items:
        if not key or key != key.strip() or key in result:
            raise ValueError("Invalid object key")
        result[key] = value
    return result


def number(token):
    value = Decimal(token)
    if not value.is_finite():
        raise ValueError("Non-finite number")
    return value


def load(path):
    if path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError("Excessive input")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_int=number, parse_float=number, parse_constant=number)



def compare(pred, gold):
    def same(x, y):
        if type(x) is not type(y):
            return False
        if isinstance(y, list):
            return len(x) == len(y) and all(same(a, b) for a, b in zip(x, y))
        return x == y

    hits = sum(same(pred[k], gold[k]) for k in gold)
    return int(hits == len(gold)), {"correct": hits, "total": len(gold)}


def grade(path):
    pred = load(path)
    gold = load(HERE / "gt.json")
    if type(pred) is not dict or pred.keys() != gold.keys():
        return 0, {"status": "schema"}
    with localcontext() as ctx:
        ctx.prec = 180
        return compare(pred, gold)


def main():
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    directory = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    directory.mkdir(exist_ok=True, parents=True)
    try:
        reward, detail = grade(workspace / "answer.json")
    except Exception:
        reward, detail = 0, {"status": "missing or invalid answer"}
    (directory / "report.json").write_text(json.dumps(dict(reward=reward, **detail)) + "\n", encoding="utf-8")
    (directory / "reward.txt").write_text(str(reward) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
