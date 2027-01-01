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
    limits = {"work_mJ": Decimal("0.10"), "end_N": Decimal("0.10")}
    errors = {}
    passed = True
    for key, bound in limits.items():
        if type(pred[key]) not in (int, Decimal):
            return 0, {"status": "expected positive numbers"}
        value = Decimal(pred[key])
        expected = Decimal(gold[key])
        if not value.is_finite() or value <= 0:
            return 0, {"status": "expected positive numbers"}
        if value < expected * (1 - bound) or value > expected * (1 + bound):
            passed = False
        if value <= 100 * expected:
            errors[key] = float(abs(value / expected - 1))
    return int(passed), {"relative_errors": errors}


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
