"""Recompute the released grouping and frequency table from individual image rows."""

import csv, json, sys
from pathlib import Path
from collections import Counter, defaultdict


def check(source):
    base = Path(__file__).resolve().parents[1]
    table = json.loads((base / "authoring/captures.json").read_text())
    byid = {v[0]: j for j, v in enumerate(table, 1)}
    assert len(table) == len(byid) == 207
    with (source / "metadata.csv").open() as f:
        lines = list(csv.DictReader(f))
    assert len(lines) == 1232
    grouped = defaultdict(set)
    names = defaultdict(set)
    for row in lines:
        original = int(row["identity"])
        j = byid[original]
        _, s, c, files = table[j - 1]
        assert s == int(row["survey"]) and c == int(row["recapture_id"])
        if row["segmentation_mask_rle"]:
            names[j].add("Raw_Data/" + str(original) + "/" + row["file_name"])
        grouped[c].add((s, j))
    assert len(names) == 207 and len(grouped) == 197
    with (base / "environment/assets/surveys.csv").open() as f:
        ids = {int(r["encounter"]): int(r["survey"]) for r in csv.DictReader(f)}
    with (base / "environment/assets/surveys.csv").open() as f:
        frame_counts = {
            int(r["encounter"]): int(r["photo_count"]) for r in csv.DictReader(f)
        }
    raw_counts = Counter(byid[int(v["identity"])] for v in lines)
    assert raw_counts == frame_counts
    reg = Counter()
    for c, v in grouped.items():
        if len(v) > 1:
            reg[c] = sum(1 for r in lines if int(r["recapture_id"]) == c)
    assert sum(reg.values()) == 116
    print("aggregate frames for repeat visitors", sum(reg.values()))
    assert len(ids) == 207
    for j, row in enumerate(table, 1):
        assert row[-1] == [min(names[j]), max(names[j])] and ids[j] == row[1]
    census = []
    repeat = []
    for c, items in grouped.items():
        hist = sorted({s for s, j in items})
        assert len(items) == len(hist)
        census.append(hist)
        if len(hist) > 1:
            repeat.append(sorted(j for s, j in items))
    assert sorted(repeat) == json.loads((base / "tests/gt.json").read_text())["groups"]
    freq = Counter(tuple(h) for h in census if len(h) > 1)
    correct = json.loads((base / "authoring/register.json").read_text())["histories"]
    assert [sum(i in h for h in correct) for i in range(1, 9)] == [
        0,
        6,
        3,
        7,
        0,
        1,
        1,
        1,
    ]
    assert freq == Counter(map(tuple, correct))
    print(
        "photographs",
        len(lines),
        "encounters",
        len(names),
        "registry IDs",
        len(census),
        "multiplicities",
        Counter(map(len, census)),
    )
    print(
        "surveys", sorted(Counter(ids.values()).items()), "table", sorted(freq.items())
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]))
