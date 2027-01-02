def grade(answer, gold):
    if type(answer) is not dict or set(answer) != {'keys'}:
        return {}
    v=answer['keys']
    if type(v) is not list or not v or any(type(s) is not str or not s or not set(s)<=set('IVXLC') for s in v) or len(set(v))!=len(v):
        return {}
    return {'reconstruction':sorted(v)==gold['keys']}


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
