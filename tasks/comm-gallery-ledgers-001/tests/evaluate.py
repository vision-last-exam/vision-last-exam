"""Strict comparison plus ungraded, non-answer diagnostics."""
import json
import sys
from pathlib import Path


def reject(_):
    raise ValueError


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def inventory(rows):
    if type(rows) is not list:
        raise ValueError
    out = {}
    groups = set()
    for row in rows:
        if type(row) is not list or len(row) != 3:
            raise ValueError
        page, panel, lots = row
        if any(type(x) is not int or x <= 0 for x in (page, panel)):
            raise ValueError
        if (page, panel) in groups or type(lots) is not list or not lots:
            raise ValueError
        groups.add((page, panel))
        for rank, lot in enumerate(lots):
            if type(lot) is not list or len(lot) < 2:
                raise ValueError
            if any(type(x) is not int or x <= 0 for x in lot):
                raise ValueError
            item = (page, panel, rank, tuple(lot))
            for n in lot[1:]:
                if n in out:
                    raise ValueError
                out[n] = item
    return out


def grade(answer, truth):
    with answer.open("rb") as f:
        raw = f.read(1048577)
    if len(raw) > 1048576:
        raise ValueError
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_float=reject, parse_constant=reject)
    if type(data) is not dict or set(data) != {"postings"}:
        raise ValueError
    found = inventory(data["postings"])
    target = inventory(truth["postings"])
    exact = sum(found.get(n) == v for n, v in target.items())
    present = found.keys() & target.keys()
    same_panel = sum(found[n][:2] == target[n][:2] for n in present)
    same_lot = sum(found[n][3] == target[n][3] for n in present)
    return {"reward": int(data == truth), "target_stocks": len(target),
            "submitted_stocks": len(found), "omissions": len(target) - len(present),
            "extraneous_stocks": len(found) - len(present), "correct_panel": same_panel,
            "correct_lot_and_amount": same_lot, "correct_complete_placement": exact}


if __name__ == "__main__":
    ws, log = map(Path, sys.argv[1:])
    log.mkdir(exist_ok=True, parents=True)
    truth = json.loads(Path(__file__).with_name("gt.json").read_text())
    try:
        report = grade(ws / "answer.json", truth)
    except Exception:
        report = {"reward": 0, "invalid_or_missing": True}
    (log / "report.json").write_text(json.dumps(report) + "\n")
    (log / "reward.txt").write_text(str(report["reward"]) + "\n")
