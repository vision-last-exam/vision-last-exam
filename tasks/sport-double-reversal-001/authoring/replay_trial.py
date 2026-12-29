"""Check archived answers against Harbor reports, then vary only opening IDs in memory."""
from copy import deepcopy
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent / "tests"
sys.path.insert(0, str(TESTS))
from evaluate import evaluate, grade

GT = json.loads((TESTS / "gt.json").read_text(encoding="utf-8"))
OPENING = {end: pair[field] for pair in GT["pairs"]
           for field, end in zip(("white", "blue"), pair["end"])}
assert len(OPENING) == 8


def archived_counts(result):
    rows = result["pairs"]
    return (result["reward"], result["passed_pairs"],
            sum(sum(row["linked"]) for row in rows), result["within_tolerance"],
            sum(mark["frame"] for row in rows for mark in row["crossings"]),
            sum(mark["x"] for row in rows for mark in row["crossings"]))


def max_errors(answer, result):
    rows = list(zip(answer["pairs"], result["pairs"]))
    gaps = [abs(x-y) for a,r in rows for x,y in zip(a["gaps"], r["reference"])]
    marks = [(a, r["reference"]) for row, ref in rows
             for a, r in zip(row["crossings"], ref["crossings"])]
    return (round(max(gaps), 2), max(abs(a[0]-r[0]) for a,r in marks),
            round(max(abs(a[1]-r[1]) for a,r in marks), 2))


def replay(run):
    name = run["answer"]
    path = HERE / name
    raw = path.read_bytes()
    # Allow the CRLF conversion performed by some Git checkouts.
    assert run["answer_sha256"] in {sha256(data).hexdigest()
                                    for data in (raw, raw.replace(b"\r\n", b"\n"))}, name
    result = evaluate(path, GT)
    archived = run["verifier_report"]
    for key in ("reward", "valid", "shots", "passed_pairs"):
        assert result[key] == archived[key], (name, key)
    for row, old in zip(result["pairs"], archived["pairs"], strict=True):
        for key in ("white", "blue", "passed"):
            assert row[key] == old[key], (name, key)
        if row["matched"]:
            assert row["reference"] == old["reference"][:2]
            for key in ("within", "linked", "crossings"):
                assert row[key] == old[key], (name, key)
    assert result["reward"] == run["verifier_result"]["rewards"]["reward"], name
    print(name, "archived counts", archived_counts(archived), "replayed reward and row decisions match")
    submitted = json.loads(path.read_text(encoding="utf-8"))
    # Hold the claimed closing IDs fixed. Inspect every subset of mismatches.
    changes = []
    for i, row in enumerate(submitted["pairs"]):
        for field, closing in zip(("white", "blue"), row["end"]):
            opening = OPENING[closing]
            if row[field] != opening:
                changes.append((i, field, row[field], opening))
    if not changes:
        print("  Original maximum errors", max_errors(submitted, result))
        return
    for size in range(1, len(changes)+1):
        for subset in combinations(changes, size):
            candidate = deepcopy(submitted)
            for i, field, _, opening in subset:
                candidate["pairs"][i][field] = opening
            diagnostic = grade(candidate, GT)
            print("  Diagnostic", [(old, new) for _, _, old, new in subset],
                  "passing pairs", diagnostic["passed_pairs"], "reward", diagnostic["reward"])
            assert diagnostic["reward"] == int(size == len(changes))
            if diagnostic["reward"]:
                print("  Diagnostic maximum errors", max_errors(candidate, diagnostic))


if __name__ == "__main__":
    print("Counts in order: reward, pairs, links, gaps, frames, midpoints")
    print("Maximum errors in order: gap (px), timing (frames), midpoint (px)")
    runs = json.loads((HERE / "harbor_runs.json").read_text(encoding="utf-8"))["runs"]
    assert sorted(run["answer"] for run in runs) == [
        "astra-high.json", "astra-xhigh.json", "sol-high.json"
    ]
    for run in runs:
        replay(run)
