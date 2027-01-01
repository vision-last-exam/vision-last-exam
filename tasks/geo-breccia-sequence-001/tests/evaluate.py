def grade(answer, gold):
    if type(answer) is not dict or set(answer) != {"trays"}:
        return {}
    rows = answer["trays"]
    if type(rows) is not list or len(rows) != 6:
        return {}
    for row in rows:
        if (
            type(row) is not list
            or len(row) not in (5, 7, 9)
            or any(type(x) is not int for x in row)
        ):
            return {}
        if not 1 <= row[0] <= 64 or not set(row[2::2]) <= {0, 1}:
            return {}
    if len({r[0] for r in rows}) != 6 or sorted(
        x for r in rows for x in r[1::2]
    ) != list(range(1, 19)):
        return {}
    return {f"tray_{i + 1}": g in rows for i, g in enumerate(gold["trays"])}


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
