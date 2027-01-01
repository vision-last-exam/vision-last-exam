def grade(answer, gold):
    if type(answer) is not dict or set(answer) != {"association", "sites"}:
        return {}
    for key, allowed in (("association", "ABCDEF"), ("sites", "12345")):
        v = answer[key]
        if type(v) is not str or len(v) != 17 or any(c not in allowed for c in v):
            return {}
    return {
        f"S{i + 1:02d}_{key}": c == g
        for key in ("association", "sites")
        for i, (c, g) in enumerate(zip(answer[key], gold[key]))
    }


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
