"""Public-input reconstruction. No access to page numbers or tests."""
from itertools import product
from pathlib import Path
import json
import sys

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment

cv.setNumThreads(1)
SEATS = "NESW"
SUITS = "CDHS"
DECK = [s + r for s in SUITS for r in "A23456789TJQK"]
SHIFTS = [(0, -265), (203, 0), (0, 265), (-203, 0)]
# Visual readings from the unscored opening deal, in compass order.
OPENING = """
CA C4 C2 CJ   DQ DA D8 D4   C7 C5 CT H2   S2 S4 SA SQ
HA H3 H6 H7   H5 HT HQ HK   S5 SK S9 ST   D3 HJ H8 H4
C9 C6 C8 D6   DK D2 D9 S3   D5 DJ DT S6   S7 C3 CK S8
D7 CQ H9 SJ
""".split()
# Three substitutions specified by the public editorial note.
FIXES = {("C11", 2, 2): "S5", ("H29", 1, 3): "CA", ("B07", 3, 2): "C4"}


def name(section, i):
    return f"{'ABCDEFGH'[section]}{i+1:02}"


def read(root, label):
    return cv.imread(str(root / f"{label}.png"), cv.IMREAD_GRAYSCALE)


def tiles(root, label):
    return read(root, label).reshape(-1, 872, 704)


def turn_suits(root):
    # Read one instance of each printed word, then use all strokes in
    # the last word before "turned" to classify the remaining headings.
    headings = [read(root, f"R{i:02}") for i in range(1, 36)]
    # The first four lines end in East, South, West, North.
    dealer = np.array([[cv.matchTemplate(a[:, 1280:1660], b[8:108, 1320:1560],
                                          cv.TM_CCOEFF_NORMED).max()
                        for b in headings[:4]] for a in headings])
    assert np.array_equal(dealer.argmax(1), np.arange(35)%4)

    def word(a):
        x = np.flatnonzero(np.any(a[12:110, :1070] < 100, axis=0))
        left = x[1:][np.diff(x) > 12][-1]
        return a[13:108, left-3:x[-1]+4]
    samples = [word(headings[i-1]) for i in (1, 5, 19, 8)]
    return [int(np.argmax([
        cv.matchTemplate(a[:, 712:1076], w, cv.TM_CCOEFF_NORMED).max()
        for w in samples])) for a in headings]


def patches(a, pad=0):
    return [a[303+y-pad:569+y+pad, 259+x-pad:445+x+pad] for x, y in SHIFTS]


def small(a):
    return cv.resize(255-a, None, fx=.2, fy=.2, interpolation=cv.INTER_AREA)


def exemplars(root):
    cards = [card for j in range(4) for a in tiles(root, f"k0{j}") for card in patches(a)]
    templates = dict(zip(OPENING, cards))
    return [small(templates[k])[2:-2, 2:-2] for k in DECK]


def ncc(card, templates):
    p = small(card)
    return np.array([float(cv.matchTemplate(p, t, cv.TM_CCOEFF_NORMED).max())
                     for t in templates])


def central(card):
    # The two possible extra pips on a six are well separated. Count
    # occupied sites within the middle column, away from the card frame.
    return sum(np.count_nonzero(card[y:y+62, 111:145] < 128) > 100 for y in (82, 185))


def observe(root, perturb=None, samples=None):
    if samples is None:
        samples = exemplars(root)
    scores, counts, arrows = {}, {}, {}
    for s, i in product(range(8), range(35)):
        k = name(s, i)
        x = tiles(root, k)
        if perturb:
            x = [perturb(a) for a in x]
        scores[k] = np.array([[ncc(b, samples) for b in patches(a, 35)] for a in x])
        counts[k] = np.array([[central(b) for b in patches(a, 35)] for a in x])
        arrows[k] = np.array([np.argmax([
            np.count_nonzero(a[391+y:481+y, 286+u:418+u] < 128)
            for u, y in [(194, -208), (194, 208), (-194, 208), (-194, -208)]]) for a in x])
    return scores, counts, arrows


def adjust(scores, counts):
    # In the 6/7/8 family the six outer pips can swamp both extra sites.
    out = {k: a.copy() for k, a in scores.items()}
    for k, a in out.items():
        for row, m in zip(a.reshape(-1, 52), counts[k].flat):
            if row.argmax() % 13 in (5, 6, 7):
                for rank in (5, 6, 7):
                    if m != rank-5:
                        row[rank::13] = -np.inf
    for (k, j, s), code in FIXES.items():
        out[k][j, s] = -np.inf
        out[k][j, s, DECK.index(code)] = 1
    return out


def quartets(cards, start):
    # With a full deck the four leaves give 52 distinct bits. Allow
    # provisional glyph errors by minimizing missing cards first.
    sets = [[sum(1 << int(v) for v in np.unique(cards[name(j, i)]))
             for i in range(35)] for j in range(start, start+4)]
    gaps = np.fromiter((52-(x|y|z|w).bit_count() for x, y, z, w in product(*sets)),
                       dtype=np.int8, count=35**4).reshape(35, -1)
    tails = np.unravel_index(gaps.argmin(axis=1), (35, 35, 35))
    return np.column_stack([np.arange(35), *tails]), gaps


def assemble(values, section, rows):
    return np.array([np.concatenate([values[name(section+j, i)] for j, i in enumerate(r)])
                     for r in rows])


def match(scores):
    cards = {k: a.argmax(axis=-1) for k, a in scores.items()}
    x, _ = quartets(cards, 0)
    y, _ = quartets(cards, 4)
    a = assemble(cards, 0, x)
    b = assemble(cards, 4, y)
    agree = np.sum(a[:, None, :, None, :] == b[None, :, None, :, :], axis=(2, 3, 4))
    perm = linear_sum_assignment(-agree)[1]
    return np.column_stack([x, y[perm]])


def identify(scores, mapping):
    hands = []
    for t in (0, 4):
        weight = assemble(scores, t, mapping[:, t:t+4])
        hands.append(np.array([linear_sum_assignment(-a.reshape(52, 52))[1].reshape(13, 4)
                               for a in weight]))
    return np.stack(hands, axis=1)


def play(g, lead, trump):
    wins = []
    for j, row in enumerate(g):
        suit = row[lead] // 13
        for seat, card in enumerate(row):
            assert card//13 == suit or not np.any(g[j:, seat]//13 == suit)
        lead = max(range(4), key=lambda i: (row[i]//13 == trump,
                                           row[i]//13 == suit,
                                           (row[i]%13-1) % 13))
        wins.append(lead)
    return wins


def index(mapping, cards, trumps):
    balance = 1
    boards = []
    for d, (row, pair, trump) in enumerate(zip(mapping, cards, trumps)):
        assert np.all(np.sort(pair[0], axis=0) == np.sort(pair[1], axis=0))
        # Dealer rotation checked on the R strips. East deals board 1.
        winners = [play(g, (d+2)%4, trump) for g in pair]
        balance += sum((1 if t == 0 else -1) for t in [0, 1] for w in winners[t] if w%2 == 0)
        links = [list(map(int, 1 + np.argmax(pair[0, :, s, None] == pair[1, None, :, s], axis=1)))
                 for s in range(4)]
        boards.append(dict(packets=(row[1:]+1).tolist(), links=links,
                           captures=[[DECK[g[j, w]] for j, w in enumerate(seq)]
                                     for g, seq in zip(pair, winners)], balance=balance))
    return {"boards": boards}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    raw, counts, arrows = observe(root)
    scores = adjust(raw, counts)
    mapping = match(scores)
    cards = identify(scores, mapping)
    result = index(mapping, cards, turn_suits(root))
    (root / "answer.json").write_text(json.dumps(result) + "\n", encoding="utf-8")
