"""Deterministic, binary scoring for a single UTF-8 JSON object."""
import json
import math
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


PI = Decimal("3.141592653589793238462643383279502884197169399375105820974944592307816406286208998628034825342117")


def quaternion(v):
    # sin(x)/x and cos(x) avoid cancellation at zero. x is the half angle.
    norm = sum(t*t for t in v).sqrt()
    if not norm:
        return (Decimal(1), Decimal(0), Decimal(0), Decimal(0))
    x = norm * PI / 360
    cc = c = Decimal(1)
    ss = s = x
    for k in range(2, 174, 2):
        cc *= -x*x / (k*(k-1))
        ss *= -x*x / (k*(k+1))
        c += cc
        s += ss
        if abs(cc) + abs(ss) < Decimal("1e-105"):
            break
    return (c, *(t*s/norm for t in v))


def squared_error(a, b):
    # Parallel vectors admit exact comparisons, including zero and wraparound.
    if all(a[i]*b[j] == a[j]*b[i] for i, j in ((0, 1), (0, 2), (1, 2))):
        d2 = sum((u-v)**2 for u, v in zip(a, b))
        if d2 <= 180**2:
            return d2
        d = d2.sqrt() % 360
        return min(d, 360-d)**2

    # The shorter chord on the unit quaternion sphere has length 2 sin(error/4).
    u, v = quaternion(a), quaternion(b)
    chord2 = min(sum((x-sign*y)**2 for x, y in zip(u, v)) for sign in (1, -1))
    s = (chord2 / 4).sqrt()
    # Reduce the argument of asin by four half-angle steps, then use its
    # convergent Taylor series. Float conversion is only for the report.
    for _ in range(4):
        s /= (2 + 2*(1-s*s).sqrt()).sqrt()
    term = angle = s
    for k in range(1, 101):
        term *= s*s * (2*k-1)**2 / ((2*k)*(2*k+1))
        angle += term
        if abs(term) < Decimal("1e-103"):
            break
    return (4 * 16 * 180 * angle / PI)**2


def compare(pred, gold):
    errors = []
    for key, target in gold.items():
        v = pred[key]
        if type(v) is not list or len(v) != 3 or any(
            type(x) is not Decimal or abs(x) > 180 for x in v
        ):
            return 0, {"status": "invalid rotation"}
        errors.append(squared_error(v, target))
    passed = max(errors) <= 8**2 and sum(errors) <= len(errors)*3**2
    return int(passed), {"total": len(errors), "within_max": sum(v <= 8**2 for v in errors),
                         "max": math.sqrt(max(errors)), "rms": math.sqrt(sum(errors)/len(errors))}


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
