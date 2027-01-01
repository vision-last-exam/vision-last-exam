import re


def normalize(record):
    if type(record) != list or len(record) != 3:
        return None
    page, word, gap = record
    if type(page) != int or not 1 <= page <= 22 or type(gap) != int or gap < 1:
        return None
    if type(word) != str or len(word) > 64:
        return None
    s = word.strip().replace("ſ", "s")
    if not re.fullmatch(r"[a-zA-Z]{2,}", s):
        return None
    return (page, s.lower().replace("j", "i").replace("v", "u"), gap)


def grade(answer, gold):
    if type(answer) != dict or set(answer) != {"returns"}:
        return {}
    records = answer["returns"]
    if type(records) != list or len(records) > 845:
        return {}
    norm = [normalize(r) for r in records]
    if None in norm or len(norm) != len(set(norm)):
        return {}
    expected = set(map(normalize, gold["returns"]))
    return {"register": set(norm) == expected}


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
