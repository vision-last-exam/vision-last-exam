"""Grade one drift trace with exact comparisons. No nonstandard libraries."""
import argparse
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path

LIMIT = 128 * 1024
SCALE = 1_000_000


def reject(_):
    raise ValueError("invalid numeric constant")


def unique(entries):
    fields = dict(entries)
    if len(entries) != len(fields):
        raise ValueError("duplicate key")
    return fields


def unit(x):
    if type(x) is not Decimal or not -1 <= x <= 1:
        raise ValueError("not a normalized number")
    n = int(x * SCALE)
    if Decimal(n) / SCALE != x:
        raise ValueError("precision")
    return n


def parse(raw):
    if len(raw) > LIMIT:
        raise ValueError("size")
    obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique, parse_float=Decimal,
                     parse_int=Decimal, parse_constant=reject)
    if type(obj) is not dict or set(obj) != {"curve"}:
        raise ValueError("fields")
    rows = obj["curve"]
    if type(rows) is not list or len(rows) != 92:
        raise ValueError("length")
    if not all(type(row) is list and len(row) == 2 for row in rows):
        raise ValueError("row")
    return tuple(tuple(unit(row[j]) for row in rows) for j in range(2))


def read(path):
    with path.open("rb") as src:
        return parse(src.read(LIMIT + 1))


def agreement(p, g):
    total = sum(a * a + b * b for a, b in zip(p, g))
    return Fraction(2 * sum(a * b for a, b in zip(p, g)), total) if total else Fraction(1)


def measure(p, g):
    pairs = [
        (i, j) for i, a in enumerate(g) for j in range(i + 2, len(g))
        if a * g[j] > 0 and min(abs(a), abs(g[j])) >= 100_000 and abs(a - g[j]) >= 400_000
    ]
    if not pairs:
        raise RuntimeError("invalid calibration")

    def change(z):
        return [b - a for a, b in zip(z, z[2:])]

    def difference(z):
        return [z[i] - z[j] for i, j in pairs]

    a = agreement(p, g)
    b = agreement(change(p), change(g))
    c = agreement(difference(p), difference(g))
    quality = (8 * max(0, a) + 7 * max(0, b) + 5 * max(0, c)) * Fraction(1, 20)
    passed = a >= Fraction(65, 100) and min(b, c) >= Fraction(45, 100)
    return quality, dict(level=float(a), change=float(b), intensity=float(c), passed=passed)


def evaluate(pred, gt):
    first, steering = measure(pred[0], gt[0])
    second, triggers = measure(pred[1], gt[1])
    quality = (first + second) / 2
    passed = steering["passed"] and triggers["passed"] and quality >= Fraction(4, 5)
    return dict(reward=int(passed), quality=float(quality), steering=steering, triggers=triggers)


def main():
    ap = argparse.ArgumentParser()
    for name in ("pred", "gt", "report", "reward"):
        ap.add_argument("--" + name, type=Path, required=True)
    args = ap.parse_args()
    truth = read(args.gt)
    try:
        answer = read(args.pred)
    except (OSError, ValueError, ArithmeticError, RecursionError, TypeError):
        report = dict(reward=0, invalid=True)
    else:
        report = evaluate(answer, truth)
    for file in (args.report, args.reward):
        file.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(str(report["reward"]) + "\n", encoding="ascii")
    args.report.write_text(json.dumps(report, allow_nan=False) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
