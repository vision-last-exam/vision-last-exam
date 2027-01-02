"""Binary offline verifier. Malformed submissions receive zero."""
import json
from decimal import Decimal
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent


def unique(pairs):
    result = {}
    for key, value in pairs:
        if not key or key != key.strip() or key in result:
            raise ValueError("invalid or repeated key")
        result[key] = value
    return result


def reject(token):
    raise ValueError("non-standard numeric constant")


def load(path):
    if path.stat().st_size > 2**20:
        raise ValueError("file too large")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique, parse_float=Decimal,
                      parse_constant=reject)


def grade(path):
    pred = load(path)
    gold = load(HERE / "gt.json")
    if type(pred) is not dict or pred.keys() != gold.keys():
        return 0, {"status": "incorrect keys"}
    from decimal import localcontext
    centre = pred["centre_mm"]
    if (type(centre) is not list or len(centre) != 2 or
            any(type(x) not in (int, Decimal) or not 0 <= x <= 500 for x in centre)):
        return 0, {"status": "expected two in-range numbers"}
    x, y = gold["centre_mm"]
    a, b = map(Decimal, centre)
    with localcontext() as ctx:
        ctx.prec = max(80, 2*(max(0, -a.as_tuple().exponent, -b.as_tuple().exponent)+6))
        if ctx.prec > 100000:
            raise ValueError("precision limit")
        square = (a-x)**2 + (b-y)**2
    return int(square <= 625), {"radial_error_mm": float(square.sqrt())}


def main():
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    logs = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    logs.mkdir(exist_ok=True, parents=True)
    try:
        reward, detail = grade(workspace / "answer.json")
    except Exception:
        reward, detail = 0, {"status": "missing or invalid answer"}
    (logs / "reward.txt").write_text(str(reward) + "\n", encoding="utf-8")
    report = dict(reward=reward, **detail)
    (logs / "report.json").write_text(json.dumps(report) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
