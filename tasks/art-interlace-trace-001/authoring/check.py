"""Rebuild the code from the manual walk. Check it against image-only solutions."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import cv2 as cv
import networkx as nx
import numpy as np
from scipy.spatial.distance import cdist

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import solve


def audit(gray, threshold, reference, xy):
    paths = solve.ridges(gray, threshold)
    assert len(paths) == 36
    candidates = list(solve.bridges(paths))
    (cover,) = solve.covers(candidates, len(paths))
    partners, pts = solve.trace(paths, cover)
    assert partners == reference
    _, reverse_pts = solve.trace(paths, cover, right=False)
    assert np.array_equal(reverse_pts, pts[::-1])
    errors = np.linalg.norm(pts - xy, axis=1)
    assert max(errors) < 7
    nearest_landmark = cdist(pts, xy[::2]).argmin(axis=1)
    assert np.array_equal(xy[::2][nearest_landmark], xy)

    # Give each gap heuristic the same cleaned centerlines as the oracle.
    ends = solve.endpoints(paths)
    dist = cdist(ends, ends)
    same = np.arange(len(ends)) // 2
    dist[same[:, None] == same] = 1e5
    nearest = dist.argmin(axis=1)
    expected = {(i, j) for i, j, *_ in cover}
    mutual = sum(nearest[i] == j and nearest[j] == i for i, j in expected)
    graph = nx.from_numpy_array(dist)
    graph.remove_edges_from(nx.selfloop_edges(graph))
    minimum = {tuple(sorted(pair)) for pair in nx.min_weight_matching(graph)}
    # A stronger ablation uses the oracle's local angle and crossing filters.
    chosen, used = set(), set()
    for i, j, k, idx, alignment in sorted(candidates, key=lambda r: -r[-1]):
        if i not in used and j not in used:
            chosen.add((i, j))
            used.update((i, j))
    print(
        threshold,
        len(candidates),
        mutual,
        len(expected & minimum),
        len(expected & chosen),
        round(max(errors), 2),
    )


def main():
    data = json.loads(Path(__file__).with_name("tracing.json").read_text())
    walk = data["walk"]
    assert Counter(walk) == Counter({k: 2 for k in range(1, 37)})
    assert set(walk[::2]) == set(walk[1::2]) == set(range(1, 37))
    partners = [2 + 2 * walk[1::2].index(k) for k in walk[::2]]
    assert {"partners": partners} == json.loads((ROOT / "tests/gt.json").read_text())
    points = np.array(data["crossings"])[np.array(walk) - 1]
    path = ROOT / "environment/assets/detail.png"
    if len(sys.argv) > 1:
        from PIL import Image

        original = Path(sys.argv[1])
        digest = hashlib.sha256(original.read_bytes()).hexdigest()
        assert (
            digest == "3eeb99d14a90fb7865c0e0da430aafeeabe05445f272795680a1101491ffb419"
        )
        cropped = Image.open(original).crop((2150, 2800, 2590, 3240))
        assert np.array_equal(np.array(cropped), np.array(Image.open(path)))
    gray = cv.imread(str(path), cv.IMREAD_GRAYSCALE)
    print("threshold candidates mutual min_cost filtered_greedy max_px")
    for threshold in (110, 115, 120):
        audit(gray, threshold, partners, points)


if __name__ == "__main__":
    main()
