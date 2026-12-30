"""Run controls from the task tree. Never invoked by the oracle."""
from collections import Counter
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

import audit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"solution"))
import replay as rp

ASSETS = HERE.parent/"environment/assets"
SOL = audit.historical_index()
IDS = np.array([[i]+[j-1 for j in f["packets"]] for i, f in enumerate(SOL["boards"])])
CARDS = np.array([[[[rp.DECK.index(c) for c in trick] for trick in g]
                   for _, _, g in tables] for tables, _ in audit.source()])
TRUMPS = rp.turn_suits(ASSETS)


def summary(label, matrix):
    print(label, "errors per board", np.count_nonzero(matrix != IDS, axis=1).tolist())
    n = np.count_nonzero(matrix == IDS, axis=0)
    print(label, "B-H", list(map(int, n[1:])), int(n[1:].sum()), "/245",
          np.all(matrix == IDS, axis=1).sum(), "complete boards")


def features(s, i):
    file = ASSETS/f"{rp.name(s, i)}.png"
    rows = rp.tiles(ASSETS, rp.name(s, i))
    centre = []
    for row in rows:
        # Exclude card interiors. Use compass-letter images, blank paper,
        # corner noise, antialiasing distribution and border strips.
        interior = row[335:537, 265:439]
        centre.append(cv.resize(interior, (18, 20), interpolation=cv.INTER_AREA).ravel())
    rim = np.concatenate([rows[:, :26, :].ravel(), rows[:, -26:, :].ravel(),
                          rows[:, :, :27].ravel(), rows[:, :, -27:].ravel()])
    edge = np.histogram(rim, bins=16, range=(0, 256))[0]
    ink = np.histogram(rows, bins=32, range=(0, 256))[0]
    return np.r_[file.stat().st_size, np.mean(centre, axis=0), edge, ink]


def compare_paper():
    dat = np.array([[features(s, i) for i in range(35)] for s in range(8)])
    for label, x in [("file sizes", dat[:, :, :1]), ("typography", dat)]:
        z = (x-x.mean(axis=1, keepdims=True))/np.maximum(1e-5, x.std(axis=1, keepdims=True))
        def align(a, b):
            return linear_sum_assignment(cdist(z[a], z[b]))[1]
        summary(label, np.column_stack([align(0, t) for t in range(8)]))
        print(label, "parallel pairs /35",
              [int((align(t, t+4)[IDS[:, t]] == IDS[:, t+4]).sum()) for t in range(4)])


def competition():
    raw, counts, arrows = rp.observe(ASSETS)
    weights = rp.adjust(raw, counts)
    assigned = {}
    # True full-deck reading with archival labels is privileged, giving a
    # favorable test of partial matching and non-uniqueness.
    for d in range(35):
        for s in range(8):
            j = s % 4
            a, b = (0, 2, 6, 10, 13)[j:j+2]
            assigned[rp.name(s, IDS[d, s])] = CARDS[d, s//4, a:b]
    for s in (0, 4):
        _, gaps = rp.quartets(assigned, s)
        print("quartets, missing 0..4", np.bincount(gaps.ravel())[:5].tolist())
    for s in range(4):
        a, b = (0, 2, 6, 10, 13)[s:s+2]
        sim = (CARDS[:, 0, None, a:b, None, :] == CARDS[None, :, 1, None, a:b, :]).sum((2, 3, 4))
        print("parallel with true symbols", s, int((linear_sum_assignment(-sim)[1] == np.arange(35)).sum()))
    same = (CARDS[:, 0, None, :, None, :] == CARDS[None, :, 1, None, :, :]).sum((2, 3, 4))
    print("matched agreements", int(np.diag(same).min()), "largest wrong", int((same*(1-np.eye(35))).max()))
    for name, likelihood in [("raw", raw), ("adjusted", weights)]:
        sym = {k: a.argmax(-1) for k, a in likelihood.items()}
        summary(name, rp.match(likelihood))
        bad = Counter()
        for t in (0, 4):
            err = np.argwhere(rp.assemble(sym, t, IDS[:, t:t+4]) != CARDS[:, t//4]) + 1
            print(name, "table", 1+t//4, "raw misses as (board,trick,seat)", err.tolist())
        for k, obs in assigned.items():
            for i, j in np.argwhere(obs != sym[k]):
                bad[(rp.DECK[obs[i,j]], rp.DECK[sym[k][i,j]])] += 1
        print(name, "symbol misses", sum(bad.values()), dict(bad))
        guess = rp.identify(likelihood, IDS)
        print("after deck assignment, incorrect [board,table,trick,seat] one-based",
              (np.argwhere(guess != CARDS)+1).tolist())
        if name == "adjusted":
            print("minimum total NCC gap", second_best(likelihood))
            assert rp.index(IDS, guess, TRUMPS) == SOL
    # Ignore winner recurrence, believing every arrow.
    changed = []
    for t in [0, 1]:
        leads = rp.assemble(arrows, t*4, IDS[:, t*4:t*4+4])
        for d, g in enumerate(CARDS[:, t]):
            for j, row in enumerate(g):
                lead = leads[d, j]
                best = max(row, key=lambda x: (x//13 == TRUMPS[d], x//13 == row[lead]//13, (x%13-1)%13))
                if rp.DECK[best] != SOL["boards"][d]["captures"][t][j]:
                    changed.append((d+1, t+1, j+1))
    print("wins changed by trusting arrows", changed)
    print("identity links", sum(v == j+1 for b in SOL["boards"] for seq in b["links"]
                                for j, v in enumerate(seq)), "/1820")


def second_best(likelihood):
    # Any distinct matching omits at least one optimum edge.
    margin = np.inf
    for t in (0, 4):
        for block in rp.assemble(likelihood, t, IDS[:, t:t+4]):
            a = block.reshape(52, 52)
            row, col = linear_sum_assignment(-a)
            for i, j in zip(row, col):
                b = a.copy()
                b[i, j] = -np.inf
                try:
                    alt = linear_sum_assignment(-b)[1]
                except ValueError:
                    continue
                margin = min(margin, float(a[row,col].sum() - b[row,alt].sum()))
    return margin


def independent_print():
    # Separate impressions on Table 2 in the opening deal.
    labels = """
    CA C4 C2 CJ   DQ DA D8 D4   C7 C5 CT H4   S2 S4 SA SQ
    HA H3 H6 H7   H5 HJ HQ HK   S5 SK S9 SJ   C9 C3 C8 H2
    S7 C6 H8 ST   DK D2 DT D6   D5 DJ D9 S3   D3 CQ CK S6
    D7 HT H9 S8
    """.split()
    cards = [b for j in range(4) for a in rp.tiles(ASSETS, f"k1{j}") for b in rp.patches(a)]
    table = dict(zip(labels, cards))
    samples = [rp.small(table[k])[2:-2, 2:-2] for k in rp.DECK]
    raw, n, _ = rp.observe(ASSETS, samples=samples)
    for label, s in [("raw-2", raw), ("adjusted-2", rp.adjust(raw, n))]:
        sym = {k: q.argmax(-1) for k, q in s.items()}
        total = sum((rp.assemble(sym, t, IDS[:, t:t+4]) != CARDS[:, t//4]).sum() for t in (0, 4))
        summary(label, rp.match(s))
        print("symbol misses", int(total), "after deck", (np.argwhere(rp.identify(s, IDS) != CARDS)+1).tolist())


def perturb():
    for tag, fn in [
        ("blur", lambda a: cv.GaussianBlur(a, (9, 9), 2)),
        ("binary", lambda a: np.where(a < 155, 0, 255).astype(np.uint8)),
        ("offset", lambda a: cv.warpAffine(a, np.float32([[1,0,3],[0,1,-3]]), (704,872), borderValue=255)),
    ]:
        raw, n, _ = rp.observe(ASSETS, fn)
        w = rp.adjust(raw, n)
        summary(tag, rp.match(w))
        print("wrong cards conditional on correct packets", (np.argwhere(rp.identify(w, IDS) != CARDS)+1).tolist())


if __name__ == "__main__":
    summary("identity", np.repeat(np.arange(35)[:, None], 8, axis=1))
    compare_paper()
    competition()
    independent_print()
    perturb()
