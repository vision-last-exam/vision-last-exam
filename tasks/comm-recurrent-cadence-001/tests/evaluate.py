def grade(answer, gold):
    if type(answer) is not dict or set(answer) != {"links"}:
        return {}
    seq = answer["links"]
    if type(seq) is not list:
        return {}
    allowed = {
        s + t + str(n).zfill(2) for s in "ABC" for t in "LR" for n in range(1, 21)
    }
    seen = set()
    for e in seq:
        if (
            type(e) is not list
            or len(e) != 2
            or any(type(x) is not str or x not in allowed for x in e)
            or e[0] == e[1]
        ):
            return {}
        edge = tuple(sorted(e))
        if edge in seen:
            return {}
        seen.add(edge)
    return {"index": seen == {tuple(sorted(t)) for t in gold["links"]}}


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
