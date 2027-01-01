def grade(answer, gold):
    def normal(d):
        if (
            type(d) != dict
            or set(d) != {"changes"}
            or type(d["changes"]) != list
            or len(d["changes"]) > 253
        ):
            return
        seen = {}
        for q in d["changes"]:
            if type(q) != list or len(q) != 4:
                return
            a, b, n, rows = q
            if not all(
                type(c) == str and len(c) == 1 and "A" <= c <= "W" for c in (a, b)
            ):
                return
            key = tuple(sorted([a, b]))
            if a == b or key in seen or type(n) != int or not 1 <= n <= 42:
                return
            if type(rows) != list or not 0 < len(rows) < n or n + len(rows) > 42:
                return
            if any(type(x) != int or not 1 <= x <= 42 for x in rows) or len(
                rows
            ) != len(set(rows)):
                return
            seen[key] = (a, b, n, tuple(sorted(rows)))
        return seen

    x = normal(answer)
    return {} if x is None else {"precedence": x == normal(gold)}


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
