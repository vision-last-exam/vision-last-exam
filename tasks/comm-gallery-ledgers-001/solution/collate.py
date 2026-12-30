"""Collate two sets of palaeographic readings. No automated handwriting claim."""
import bisect
import hashlib
import json
import sys
from collections import defaultdict
from decimal import Decimal
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent


def notes(name):
    for line in (HERE / name).read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            yield line.split()


def cents(value):
    n = Decimal(value) * 100
    assert n == int(n)
    return int(n)


def register():
    records = []
    for folio, first, *cells in notes("stock.txt"):
        for n, raw in enumerate(cells, int(first)):
            if raw == "-":
                continue
            if raw == "*":
                records[-1][0].append(n)
                continue
            sale, value, *tag = raw.split(":")
            records.append(([n], int(folio), int(sale), cents(value), tag))
    return records


def journal():
    for page, y, *lines in notes("sales.txt"):
        for cell in lines:
            fields, _, outside = cell.partition("-")
            ref, value, *details = fields.split(":")
            count = int(details[0]) if details else 1
            tag = details[1:]
            start = int(tag.pop()) if tag and tag[0].isdigit() else None
            total = cents(value)
            if outside:
                other_count, other_amount = outside.split(":")
                count -= int(other_count)
                total -= cents(other_amount)
            yield (int(page), int(y), int(ref), total, count, start, tag)


def candidates(records, entry, use_ref=True, use_id=True, use_amount=True):
    page, _, ref, value, count, start, tag = entry
    pool = []
    for k, (numbers, sheet, sale, _, name) in enumerate(records):
        if use_ref and ref and sheet != ref:
            continue
        if sale != page and not (tag and tag == name):
            continue
        if use_id and start and any(not start <= n < start + count for n in numbers):
            continue
        pool.append(k)
    for length in range(1, min(count, len(pool)) + 1):
        for group in combinations(pool, length):
            if sum(len(records[k][0]) for k in group) != count:
                continue
            if not use_amount or sum(records[k][3] for k in group) == value:
                yield group


def restore(index):
    records = register()
    used = set()
    panels = defaultdict(list)
    for entry in journal():
        page, y = entry[:2]
        options = list(candidates(records, entry))
        if not options:
            continue
        # A stronger check than a successful assignment. Every candidate
        # charge has a unique feasible source set before eliminating used rows.
        assert len(options) == 1, (entry, options)
        group = options[0]
        assert used.isdisjoint(group)
        used.update(group)
        numbers = sorted(num for k in group for num in records[k][0])
        amount = sum(records[k][3] for k in group)
        panel = bisect.bisect(index[str(page)], y)
        assert panel
        panels[page, panel].append([amount, *numbers])
    assert used == set(range(len(records)))
    return {"postings": [[p, b, lines] for (p, b), lines in sorted(panels.items())]}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    # Reading notes are specific to the cited facsimiles. Validate identity.
    for hexdigest, filename in notes("media.sha256"):
        assert hashlib.sha256((root / filename).read_bytes()).hexdigest() == hexdigest
    answer = restore(json.loads((root / "index.json").read_text()))
    (root / "answer.json").write_text(json.dumps(answer) + "\n")
