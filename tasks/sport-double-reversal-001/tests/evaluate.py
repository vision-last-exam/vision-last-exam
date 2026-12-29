"""Check the exhaustive set of valid edits. Compare pixels in integer hundredths."""
import argparse
import json
from pathlib import Path

OPENING_IDS = {side: {f"{side}{i:02}" for i in range(1, 11)} for side in "WB"}


def reject(_):
    raise ValueError("Invalid number")


def unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("Duplicate key")
    return obj


def integers(x, n):
    return type(x) is list and len(x) == n and all(type(v) is int for v in x)


def within_pixels(value, reference, tolerance):
    # Source gaps and midpoints have at most two decimal places.
    return abs(100 * value - round(100 * reference)) <= 100 * tolerance


def grade(data, gt):
    fail = {"reward": 0, "valid": False}
    if type(data) is not dict or set(data) != {"shots", "pairs"}:
        return fail
    shots, rows = data["shots"], data["pairs"]
    if not integers(shots, 3) or not 0 <= shots[0] < shots[1] < shots[2] <= 50:
        return fail
    if type(rows) is not list or len(rows) != 4:
        return fail
    a, second, c = shots
    choices = gt["shots"]
    legal = a in choices["a"] and second == choices["b"] and c in choices["c"]
    refs = {(p["white"], p["blue"]): p for p in gt["pairs"]}
    seen, details = set(), []
    for row in rows:
        if type(row) is not dict or set(row) != {"white", "blue", "end", "gaps", "crossings"}:
            return fail
        w, b, gaps = row["white"], row["blue"], row["gaps"]
        if not integers(gaps, 2):
            return fail
        for name, side in [(w, "W"), (b, "B")]:
            if type(name) is not str or name not in OPENING_IDS[side] or name in seen:
                return fail
            seen.add(name)
        closing = row["end"]
        if type(closing) is not list or len(closing) != 2 or not all(type(s) is str for s in closing):
            return fail
        markers = row["crossings"]
        if type(markers) is not list or len(markers) != 2 or not all(integers(m, 2) for m in markers):
            return fail
        ref = refs.get((w, b))
        if not legal or ref is None:
            details.append(dict(white=w, blue=b, matched=ref is not None, passed=False))
            continue
        d = [ref["gaps"][str(s)] for s in shots[:2]]
        hits = [within_pixels(g, r, 14) for g, r in zip(gaps, d)]
        links = [name == expected for name, expected in zip(closing, ref["end"])]
        events = []
        for (f, x), mark in zip(markers, ref["crossings"]):
            events.append(dict(reference=mark, frame=abs(f-mark[0]) <= 12,
                               x=within_pixels(x, mark[1], 20)))
        located = all(e["frame"] and e["x"] for e in events)
        details.append(dict(white=w, blue=b, matched=True, reference=d, within=hits,
                            linked=links, crossings=events, passed=all(hits) and all(links) and located))
    correct = sum(r["passed"] for r in details)
    return dict(reward=int(correct == 4), valid=True, shots=shots, legal_shots=legal,
                pairs=details, passed_pairs=correct)


def evaluate(path, gt):
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                          parse_float=reject, parse_constant=reject)
        return grade(data, gt)
    except (OSError, ValueError, OverflowError, RecursionError, TypeError):
        return {"reward": 0, "valid": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for key in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    result = evaluate(args.pred, json.loads(args.gt.read_text(encoding="utf-8")))
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(result["reward"]) + "\n", encoding="utf-8")
