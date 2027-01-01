import re


def factors(x):
    if type(x) is not str or not 2 <= len(x) <= 64:
        return None
    s = x.replace(" ", "").replace("*", "").replace("−", "-")
    for glyph, word in zip("ψωμµ", ["psi", "omega", "mu", "mu"]):
        s = s.replace(glyph, word)
    if not re.fullmatch(r"[+-](?:psi|omega|mu|[abcerstvw])+", s):
        return None
    return s[0], sorted(re.findall(r"psi|omega|mu|[abcerstvw]", s[1:]))


def grade(answer, gold):
    if type(answer) is not dict or set(answer) != set(gold):
        return {}
    if any(type(answer[k]) is not int for k in ("power", "row")):
        return {}
    if not all(factors(answer[k]) for k in ("written", "corrected")):
        return {}

    def key(row):
        if (
            type(row) is not list
            or len(row) != 4
            or any(type(v) is not int for v in row[:3])
        ):
            return None
        term = factors(row[-1])
        if not term or any(s not in ("a", "b", "c", "e") for s in term[1]):
            return None
        return (*row[:3], term[0], "".join(term[1]))

    links = answer["links"]
    if type(links) is not list or len(links) > 48 or any(key(r) is None for r in links):
        return {}
    actual = sorted(map(key, links))
    expected = sorted(map(key, gold["links"]))
    return dict(
        tallies=actual == expected,
        location=(answer["power"], answer["row"]) == (gold["power"], gold["row"]),
        written=factors(answer["written"]) == factors(gold["written"]),
        corrected=factors(answer["corrected"]) == factors(gold["corrected"]),
    )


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
