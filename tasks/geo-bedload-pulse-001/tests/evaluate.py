def grade(answer, gold):
    from decimal import Decimal
    from fractions import Fraction

    if type(answer) is not dict or set(answer) != {"positions"}:
        return {}
    a = answer["positions"]
    if type(a) is not list or len(a) != 24:
        return {}
    total = Fraction(0)
    count = 0
    for x, y in zip(a, gold["positions"]):
        if type(x) is not list or len(x) != len(y):
            return {}
        for v in x:
            if type(v) not in (int, float, Decimal) or not 1 <= v <= 1019:
                return {}
        for left, right in zip(sorted(x), sorted(y)):
            total += abs(Fraction(str(left)) - Fraction(str(right)))
            count += 1
    return {"cohort_displacement": total <= 5 * count}


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def invalid(_):
    raise ValueError("invalid number")


if __name__ == "__main__":
    from decimal import Decimal
    from pathlib import Path
    import json
    import sys

    src, log = map(Path, sys.argv[1:])
    log.mkdir(parents=True, exist_ok=True)
    gold = json.loads(Path(__file__).with_name("gt.json").read_text())
    report = {"reward": 0, "state": "invalid"}
    try:
        if src.is_symlink() or not src.is_file() or src.stat().st_size > 65536:
            raise ValueError("missing or oversized")
        answer = json.loads(src.read_text("utf-8"), object_pairs_hook=unique,
                            parse_float=Decimal, parse_constant=invalid)
        scores = grade(answer, gold)
        if scores:
            report = {"reward": int(all(scores.values())), "state": "scored", "scores": scores}
    except (OSError, ValueError, ArithmeticError, IndexError, KeyError, TypeError, RecursionError):
        pass
    (log / "reward.txt").write_text(str(report["reward"]) + "\n")
    (log / "report.json").write_text(json.dumps(report) + "\n")
