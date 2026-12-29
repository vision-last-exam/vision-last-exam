# How track selection affected the 22 queries

[Review question](https://github.com/vision-last-exam/vision-last-exam/pull/385#pullrequestreview-6541134848) · [Submitted task](../instruction.md) · [Source and reconstruction methods](README.md)

**The reconstruction methods missed unique solutions.** Screening affected the assignment, including records used for grading. Of the 272 submitted pairs, 79 join two scored cells, 145 join a scored cell to a background cell, and 48 join two background cells. Every anonymous point must be used exactly once, so even a background-only record can affect the global solution.

## What changed during development

The 22 focal cells and their windows were fixed before the paired-distance task. Earlier window selection considered both the topology in the corrected maps and how reliably image-based methods recovered it. Matching cells by their source labels across versions confirms that all 303 participants and all 66 contact rings stayed the same. Pairings and the start frames required in the answer did change. Since both methods helped select the data, their scores describe this instance only.

1. **550 to 546 tracks.** An earlier prototype recorded 15 squared displacements per cell. The archived script lists four background tracks excluded for unstable reconstruction. It gives no common numerical cutoff. In a replay with all 550 tracks, each of the four records matched exactly one track and start among the 2,014 persistent source tracks. Each image method missed three of the four records. Together their errors covered all four.
2. **546 to 544 tracks.** The paired prototype used a seeded maximum-cardinality matching of nearby cells. It favored pairs for which both methods estimated relative position and motion accurately. We exchanged partners between two Q10 records to avoid overlapping tracking errors and removed one background pair. We also tried alternative three-frame starts. For a start to pass, both methods had to rank the correct pair and time in their first 23 candidates, with a cost gap of at least 1.65 to any other shortlisted time for that same pair.
3. **The removed pair.** None of its 30 possible starts passed that joint screen. At the reconstructed initial start, frame 21, the squared distances `[2594, 2665, 2592]` matched four ordered pairs and times in isolation. Enforcing one use per point forced a single assignment across all 273 records. Both methods missed the correct candidate for this pair.

## Comparison on the same 22 queries

The original 550-track pool predates the paired task. We used two retrospective comparisons because the original pool had no three-frame pair records.

- **Initial pairing, 546 tracks.** We replayed the first pairing and start choices before the partner swap, deletion and start retries. This stage already used visual estimates. Of the 270 pairs shared with the submission, 81 have different starts, including 65 involving a scored cell. These counts include changes from rerunning the seeded start selection after deletion.
- **Restored background, 550 tracks.** We kept all 224 records involving a scored cell exactly as submitted, including both partners and the start. We restored the six marks and replaced two background-only pairs with five. This retrospective control tests sensitivity to background changes while retaining the submitted choice of scored records.

A **hit** means the correct ordered pair of anonymous points and the correct start occurred together in the method's candidate list before global optimization. The last column counts queries for which every required record had a hit. **Full candidate coverage does not guarantee a correct answer.** Assignment or membrane tracing can still fail.

| Configuration | Method | Hits, all records | Hits, records used for grading | Queries with full candidate coverage |
|---|---|---:|---:|---:|
| Initial 546 | Geodesic, top 45 | 271/273 | 223/224 | 21/22 |
| Initial 546 | Watershed, top 48 | 270/273 | 222/224 | 21/22 |
| Restored 550 | Geodesic, top 45 | 269/275 | 223/224 | 21/22 |
| Restored 550 | Watershed, top 48 | 270/275 | 224/224 | 22/22 |
| Submitted 544 | Geodesic, top 45 | 272/272 | 224/224 | 22/22 |
| Submitted 544 | Watershed, top 48 | 272/272 | 224/224 | 22/22 |

**Q10** accounts for every missed scored record in the table. In the restored control the geodesic method missed `C0177–C0069` at frame 17. Both methods missed all five new background records. Neither produced a complete correct assignment for that control, so we have no end-to-end query score for it. Both methods solved all 22 submitted queries end to end.

**Q19** kept both far-end records from the initial pairing through submission. The correct candidates for `C0247–C0277` at frame 10 and `C0041–C0263` at frame 27 ranked first for both methods in all three configurations. Three other Q19 starts changed between the initial pairing and submission. Those two first-place matches alone do not guarantee recovery of the full query.

<details>
<summary>Selection rules and individual changes</summary>

- The initial pool included 303 participants and 247 background cells sampled with seed 218356939 from persistent cells within 33 pixels of a participant at frame 0. The four exclusions in the single-cell prototype had source labels 5371411, 10819891, 10843047 and 14768650. Their replayed 15-step records began at frames 15, 15, 16 and 3, respectively.
- Pair candidates were within 90 pixels at frame 15, with absolute horizontal separation of at least 10 pixels and total separation at most 94 pixels throughout. For each candidate pair and each five-frame window, we took the higher of the two methods' costs for relative position and motion. The lowest of these window costs became the edge cost. For each endpoint we found the second-lowest incident cost. We retained an edge if its cost was at most the larger of 1.08 and the higher endpoint value plus 0.05. The matching used seed 15.
- Three-frame start selection used the worse of the two visual costs plus seeded jitter (seed 7445), with penalties for near-repeats and poor separation. Two rows had explicit first choices. Zero-based row 109 kept frame 22 and row 260 moved from frame 0 to frame 2. Failing the rank or timing test triggered a retry on the 546-track estimates.
- Using submitted IDs, the two Q10 pairs changed from `C0106–C0353` and `C0208–C0425` to `C0106–C0425` and `C0208–C0353`. The other Q19 start changes were `C0004–C0391` (1 to 10), `C0193–C0528` (8 to 9) and `C0123–C0525` (13 to 12).
- For the retrospective control, the six restored cells alone could not form three legal pairs. We matched the 102 cells available for background-only pairs, first maximizing the number of original pairs retained (46 of 48), then minimizing the sum of squared distances at the earliest legal starts. We kept the old starts for retained pairs and used the earliest legal starts for new pairs. No visual scores entered this rematching. The pair removed from the 546-track prototype (source labels 1763659 and 5646312) therefore starts at frame 0 in this control.

</details>

<details>
<summary>Reproduce the three source checks and the candidate coverage table</summary>

Use the [source label maps and Python setup](README.md#reproduction). Save the Python block outside the task as `replay.py`. From the task directory, run `python -B /path/to/replay.py SOURCE` for the source checks. Add `--visual` to recompute the candidate lists from the images. The script writes no task files.

The extra IDs below are temporary aliases. The 546-track start list records the initial choices in pair order. The script also checks uniqueness for the four early exclusions. It reproduces the three sets of pair records without repeating the development search. The corrected maps supply the positions and distance measurements. Only the images, anonymous marks and distance triples enter the two visual methods. The answer key identifies which records each query needs for scoring.

| Tracks | Allowed pair and time combinations | Exact local matches | Records forced per elimination pass |
|---:|---:|---:|---|
| 546 | 580,017 | 475 | 157, 87, 27, 2 |
| 550 | 590,163 | 453 | 169, 82, 22, 2 |
| 544 | 575,144 | 450 | 166, 81, 22, 2, 1 |

Each row has a unique global assignment on the corrected source tracks. This check assumes the corrected positions are known. The visual methods must estimate them from the images.

```python
import json
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(p).resolve()) for p in ("authoring", "solution")]
import catalog
import extract
import independent
import solve

# Each extra mark has (index in the 550-point list, source label, frame).
extra = {
    "C0545": (419, 1763659, 22), "C0546": (319, 5371411, 7),
    "C0547": (488, 5646312, 26), "C0548": (168, 10819891, 17),
    "C0549": (17, 10843047, 5), "C0550": (282, 14768650, 7),
}

def check_early_records(maps):
    labels = sorted(set.intersection(*(set(m) for m in maps)))
    pos = np.array([[m[k] for m in maps] for k in labels])
    steps = (np.diff(pos, axis=1) ** 2).sum(axis=2)
    windows = np.lib.stride_tricks.sliding_window_view(steps, 15, axis=1)
    for raw, t in [(5371411, 15), (10819891, 15), (10843047, 16), (14768650, 3)]:
        record = windows[labels.index(raw), t]
        hits = np.all(windows == record, axis=2).sum()
        print("Single-cell record", raw, "matches", hits)
        assert hits == 1

def check(count, maps, frames, visual):
    meta = json.loads(Path("authoring/records.json").read_bytes())
    pairs = json.loads(Path("authoring/pair_ids.json").read_bytes())
    gt = json.loads(Path("tests/gt.json").read_bytes())
    scored = {name for row in gt.values() for name in row["starts"]}
    order = sorted(meta, key=lambda name: meta[name][3])
    for name, (i, raw, frame) in sorted(extra.items(), key=lambda item: item[1][0]):
        order.insert(i, name)
        meta[name] = [raw, None, frame, i]
    rows = [(u, v, meta[u][1]) for u, v in pairs]
    if count == 546:
        unused = set(extra) - {"C0545", "C0547"}
        order = [name for name in order if name not in unused]
        pairs[68] = ["C0106", "C0353"]
        pairs[214] = ["C0208", "C0425"]
        pairs.insert(158, ["C0545", "C0547"])
        starts = list(map(int, """
14 1 11 23 22 16 5 15 7 22 8 26 5 11 6 14 22 25 11 0 11 19 7 24 18 19 25 25 25 2
1 13 8 11 25 10 14 9 8 10 8 4 6 10 5 4 14 5 15 26 13 8 16 22 23 1 26 0 14 15
26 8 18 12 29 0 12 19 22 16 17 0 21 29 10 14 23 1 10 12 22 29 22 27 23 14 26 26 7 26
4 0 4 15 0 0 6 1 9 25 26 1 5 15 19 27 17 12 12 23 0 9 28 21 23 3 26 17 17 6
7 22 17 19 24 28 28 24 0 12 25 21 17 24 15 9 22 12 16 25 23 11 2 9 21 18 4 10 1 9
16 5 7 10 6 15 29 25 21 24 16 13 25 2 2 1 28 13 1 16 8 4 4 8 20 20 8 6 4 17
15 21 0 12 6 13 6 20 9 8 14 10 27 1 26 3 23 10 22 21 22 15 17 8 19 15 18 17 26 22
11 14 27 28 10 27 5 29 17 0 11 23 0 27 27 22 24 18 26 10 8 14 21 8 4 0 29 10 8 9
4 14 3 16 20 24 4 1 0 0 20 3 4 28 27 8 24 26 24 24 13 2 6 16 16 3 25 25 20 19 26 9 22
""".split()))
        rows = [(u, v, s) for (u, v), s in zip(pairs, starts, strict=True)]
    elif count == 550:
        rows = [r for i, r in enumerate(rows) if i not in (109, 257)]
        rows += [("C0529", "C0012", 0), ("C0239", "C0546", 4),
                 ("C0338", "C0549", 29), ("C0545", "C0547", 0),
                 ("C0548", "C0550", 0)]
    else:
        order = [name for name in order if name not in extra]

    print("Tracks", count, flush=True)
    index = {name: i for i, name in enumerate(order)}
    pos = np.array([[m[meta[k][0]] for k in order] for m in maps])
    points = np.array([[meta[k][2], *pos[meta[k][2], index[k]]] for k in order])
    a, b, t = np.array([(index[u], index[v], s) for u, v, s in rows]).T
    assert sorted(np.r_[a, b]) == list(range(count))
    f = t[:, None] + np.arange(3)
    diff = pos[f, b[:, None]] - pos[f, a[:, None]]
    distances = (diff ** 2).sum(axis=2)
    assert (diff[:, 0, 0] >= 8).all() and (distances[:, 0] <= 96**2).all()
    records = [dict(squared_distances=x) for x in distances.tolist()]
    chosen, pool = catalog.exact_cover(pos, records)
    assert all(chosen[i] == x for i, x in enumerate(zip(a, b, t)))
    print("Local matches", sum(map(len, pool)), flush=True)
    if count == 544:
        submitted = json.loads(Path("environment/assets/probes.json").read_bytes())
        assert points.tolist() == submitted["points"]
        assert pairs == [x["ids"] for x in submitted["pairs"]]
        assert distances.tolist() == [x["squared_distances"] for x in submitted["pairs"]]
    if not visual:
        return
    def report(method, candidates):
        _, left, right, start = candidates
        hit = (left == a[:, None]) & (right == b[:, None]) & (start == t[:, None])
        covered = hit.any(axis=1)
        def relevant(ids):
            return [i for i, (u, v, _) in enumerate(rows) if u in ids or v in ids]
        needed = relevant(scored)
        missing = [k for k, r in gt.items() if not covered[relevant(r["starts"])].all()]
        ranks = [np.flatnonzero(hit[i]) + 1 for i in relevant({"C0277", "C0263"})]
        print(method, covered.sum(), len(rows), covered[needed].sum(), len(needed),
              "queries missing candidates", missing, "Q19 ranks", ranks, flush=True)

    paths, centers, flow = solve.observations(frames, points)
    report("Geodesic", solve.hypotheses(distances, centers, flow, paths))
    tracks, centers, flow = independent.extract(frames, points.astype(float), None)
    report("Watershed", independent.candidates(distances, centers, flow, tracks))

if __name__ == "__main__":
    maps = [extract.process(Path(sys.argv[1]) / f"E{i}.tif")[1] for i in range(32)]
    check_early_records(maps)
    frames = solve.inputs(Path("environment/assets"))[0]
    for count in (546, 550, 544):
        check(count, maps, frames, "--visual" in sys.argv)
```

</details>
