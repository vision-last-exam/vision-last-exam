"""Audit graph candidates independently using local junctions and membrane paths.

The audit does not change the graph candidates or use their underlying graph.
"""
from collections import Counter, defaultdict
from itertools import combinations

import numpy as np
from PIL import Image
from skimage.measure import label

WALL = 0xffffff


def read_mask(tif):
    with Image.open(tif) as im:
        assert im.mode == "RGB"
        rgb = np.asarray(im, dtype=np.int32)
    r,g,b = np.moveaxis(rgb, 2, 0)
    labels = (r << 16) + (g << 8) + b
    ids, counts = np.unique(labels, return_counts=True)
    background = int(ids[counts.argmax()])
    assert background != WALL
    return labels, background


def split_ids(labels):
    # A tracked cell should have one four-connected interior component.
    components = label(labels, background=WALL, connectivity=1)
    _, starts = np.unique(components, return_index=True)
    count = Counter(labels.ravel()[starts].tolist())
    return {i for i,n in count.items() if n != 1}


class Geometry:
    def __init__(self, path):
        labels, bg = read_mask(path)
        self.split = split_ids(labels)
        self.width = w = labels.shape[1]
        self.offsets = (-w-1,-w,-w+1,-1,1,w-1,w,w+1)
        # Work directly on the RGB masks. A white pixel receives the unordered
        # set of all nonwhite interiors in its eight-neighborhood.
        mask = np.pad(labels, 1, constant_values=bg)
        windows = np.lib.stride_tricks.sliding_window_view(mask, (3,3))
        inside = (labels == WALL)
        pixels = np.flatnonzero(inside)
        rows = np.sort(windows[inside].reshape(-1,9), axis=1)
        use = (np.diff(rows, axis=1) != 0).sum(axis=1) >= 2
        self.incident = defaultdict(set)
        self.paths = defaultdict(set)
        self.ends = defaultdict(dict)
        self.junctions = defaultdict(list)
        self.lengths = {}
        for i,row in zip(pixels[use].tolist(),rows[use].tolist()):
            cells = tuple(sorted(set(row)-{WALL}))
            if len(cells) >= 3:
                self.junctions[cells].append(i)
                for a in cells:
                    self.incident[a].add(cells)
            for pair in combinations(cells,2):
                self.paths[pair].add(i)
                if len(cells) >= 3:
                    self.ends[pair][i] = cells

    def length(self, pair):
        if pair in self.lengths:
            return self.lengths[pair]
        chain, ends = self.paths[pair], self.ends[pair]
        if len(ends) != 2 or any(len(t) != 3 for t in ends.values()):
            return None
        start, goal = ends
        visited = set()
        last, current = None, start
        while current not in visited:
            visited.add(current)
            options = [current+d for d in self.offsets
                       if current+d != last and current+d in chain]
            if current == goal:
                if not options and visited == chain:
                    self.lengths[pair] = len(chain)
                    return len(chain)
                break
            if len(options) != 1:
                break
            last, current = current, options[0]
        return None

    def audit(self, a, rows):
        if a in self.split or any(self.split.intersection(r) for r in rows):
            return "split", None
        spokes = set()
        rays = set()
        expected = set()
        for c,d,b in rows:
            near = tuple(sorted((a,c,d)))
            far = tuple(sorted((b,c,d)))
            expected.add(near)
            if len(self.junctions[near]) != 1 or len(self.junctions[far]) != 1:
                return "vertex_count", None
            if set(self.ends[c,d].values()) != {near,far}:
                return "wrong_ends", None
            rays.add((c,d))
            spokes.update((tuple(sorted((a,c))),tuple(sorted((a,d)))))
        if expected != self.incident[a] or len(expected) != len(rows):
            return "incomplete", None
        sizes = [self.length(edge) for edge in spokes | rays]
        if None in sizes:
            return "broken", None
        return "accepted", min(sizes)
