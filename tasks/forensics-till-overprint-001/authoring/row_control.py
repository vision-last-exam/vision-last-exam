"""Predict from row readings and journal, then grade by journal ambiguity."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

if __package__:
    from .controls import dist, splits, ocrrows
else:
    from controls import dist, splits, ocrrows

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "environment" / "assets"
VARIANTS = ("gray", "otsu", "t160")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def choices(record):
    options = list(splits(record))
    for u, r in options:
        assert len(r) == record["R"]["length"] and sum(r) == record["R"]["subtotal"]
        assert sorted(u + r) == record["amounts_both"]
    return options


def assign(cost, values, candidates):
    # Repeated amounts occupy separate columns, so multiplicities are preserved.
    matrix = cost[:, [candidates.index(v) for v in values]]
    rows, cols = linear_sum_assignment(matrix)
    return matrix[rows, cols].sum(), [int(values[i]) for i in cols]


def predict(prices, options, costs):
    best = None
    for u, r in options:
        left, up = assign(costs["U"], u, prices)
        right, rev = assign(costs["R"], r, prices)
        pair = (left + right, up, rev)
        if best is None or pair < best:
            best = pair
    return {"U": best[1], "R": best[2]}


def edit_matrix(readings, prices):
    return np.array([[min(dist(d, str(v)), dist(d, str(v) + "00")) for v in prices]
                     for d in readings], dtype=int)


def row_costs(d, record, prices, words):
    matrices = {m: {} for m in (*VARIANTS, "sum")}
    for side in "UR":
        n = record[side]["length"]
        for variant in VARIANTS:
            v = [words[f"{d}{side}_{i:02d}_{variant}"] for i in range(n)]
            matrices[variant][side] = edit_matrix(v, prices)
        matrices["sum"][side] = sum(matrices[m][side] for m in VARIANTS)
    return matrices


def solve(journal, options, readings):
    pages = read(HERE / "ocr.json")
    predictions = {}
    for group in ["combined", "separated"]:
        bundle = read(readings / f"rows_{group}.json")
        for d, rec in journal.items():
            prices = sorted(set(rec["amounts_both"]))
            methods = row_costs(d, rec, prices, bundle["rows"])
            matrices = {group + "_" + name: cost for name, cost in methods.items()}
            if group == "combined":
                for i in range(4):
                    matrices["page_" + str(i)] = {
                        side: edit_matrix(ocrrows(pages[d+side+str(i)], rec[side]["length"]), prices)
                        for side in "UR"}
                u, r = options[d][0]
                predictions.setdefault("journal", {}).update({d+"U": u, d+"R": r})
            for name, costs in matrices.items():
                pair = predict(prices, options[d], costs)
                predictions.setdefault(name, {}).update({d+s: pair[s] for s in "UR"})
    return predictions


def scores(gold, pred, ids):
    keys = [d+s for d in ids for s in "UR"]
    hits = {k: sum(a == b for a, b in zip(pred[k], gold[k], strict=True)) for k in keys}
    return {"rows": sum(hits.values()), "n": sum(len(gold[k]) for k in keys),
            "bills": sum(pred[k] == gold[k] for k in keys), "bills_n": len(keys),
            "splits": sum(sorted(pred[d+"U"]) == sorted(gold[d+"U"]) for d in ids),
            "strips": len(ids), "by_direction": {s: [sum(hits[d+s] for d in ids),
                sum(len(gold[d+s]) for d in ids)] for s in "UR"}}


def paired_rows(gold, combined, separated):
    report = {k: {"n": 0, "combined": 0, "separated": 0, "recovered": 0, "lost": 0}
              for k in ("opposed", "unopposed")}
    for key, truth in gold.items():
        other = key[:-1] + ("R" if key[-1] == "U" else "U")
        free = max(0, len(truth) - len(gold[other]))
        for i, value in enumerate(truth):
            bucket = report["unopposed" if i < free else "opposed"]
            a, b = combined[key][i] == value, separated[key][i] == value
            bucket["n"] += 1
            bucket["combined"] += int(a)
            bucket["separated"] += int(b)
            bucket["recovered"] += int(b and not a)
            bucket["lost"] += int(a and not b)
    return report


def score_all(options, predictions):
    # Neither the choice of a split nor the order of the rows sees the key.
    gold = read(HERE.parent / "tests" / "gt.json")
    groups = {"ambiguous": [d for d, op in options.items() if len(op) > 1],
              "unique": [d for d, op in options.items() if len(op) == 1],
              "all": list(options)}
    result = {"splits": {d: len(op) for d, op in options.items()}, "methods": {}}
    for name, pred in predictions.items():
        assert set(pred) == set(gold)
        summary = {group: scores(gold, pred, ids) for group, ids in groups.items()}
        summary["reward"] = int(pred == gold)
        result["methods"][name] = summary
    result["paired"] = paired_rows(gold, predictions["combined_sum"], predictions["separated_sum"])
    return result


def run(readings=HERE):
    journal = read(ASSETS / "journal.json")
    options = {d: choices(rec) for d, rec in journal.items()}
    prediction = solve(journal, options, readings)
    return score_all(options, prediction), prediction


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--readings", type=Path, default=HERE)
    args = parser.parse_args()
    report, _ = run(args.readings)
    if args.readings == HERE:
        assert report == read(HERE / "row_results.json")
    print(json.dumps(report, indent=2))
