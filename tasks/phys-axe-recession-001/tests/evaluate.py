def grade(answer, gold):
    from decimal import Decimal, localcontext

    if type(answer) is not dict or set(answer) != {"order", "loss"}:
        return {}
    q = answer["order"]
    if (
        type(q) is not str
        or len(q) != 4
        or len(set(q)) != 4
        or not set(q) <= set("ABCDEFGHI")
    ):
        return {}
    rows = answer["loss"]
    if (
        type(rows) is not list
        or len(rows) != 5
        or any(type(x) is not list or len(x) != 2 for x in rows)
    ):
        return {}
    with localcontext() as context:
        context.prec = 70000
        err = Decimal(0)
        for pair, ref in zip(rows, gold["loss"]):
            for n, m in zip(pair, ref):
                if type(n) not in (int, float, Decimal):
                    return {}
                x = Decimal(str(n))
                if not x.is_finite():
                    return {}
                if abs(x) > 10000:
                    return {"order": q == gold["order"], "volume": False}
                err += abs(x - Decimal(str(m)))
        return {"order": q == gold["order"], "volume": err <= 120}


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
