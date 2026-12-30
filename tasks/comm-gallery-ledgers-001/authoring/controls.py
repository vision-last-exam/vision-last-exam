"""Run with Python 3.11, NumPy, Pillow and OpenCV. No network."""
from collections import Counter, defaultdict
from pathlib import Path
import bisect
import copy
import json
import sys
import cv2
import numpy as np
from PIL import Image

cv2.setNumThreads(1)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from collate import candidates, journal, register, restore
ASSETS = ROOT / "environment" / "assets"
index = json.loads((ASSETS / "index.json").read_text())
truth = json.loads((ROOT / "tests" / "gt.json").read_text())
stock = register()
paper = list(journal())
expected = {(p, b, i): tuple(g) for p, b, rows in truth["postings"]
            for i, g in enumerate(rows)}


def measure(name, output):
    found = {(p, b, i): tuple(g) for p, b, rows in output["postings"]
             for i, g in enumerate(rows)}
    exact = sum(v == found.get(k) for k, v in expected.items())
    values = set(found.values())
    placed = {(p, b, n) for (p, b, i), group in found.items() for n in group[1:]}
    incidences = sum((p, b, n) in placed for (p, b, i), group in expected.items()
                     for n in group[1:])
    print(name, "reward", int(output == truth), "lots", exact, "/", len(expected),
          "submitted", len(found), "lots ignoring position",
          sum(v in values for v in expected.values()), "panel placement", incidences)


def pack(source):
    return {"postings": [[p, b, rows] for (p, b), rows in sorted(source.items())]}


def panel(entry):
    p, y = entry[:2]
    return p, bisect.bisect(index[str(p)], y)


def in_order():
    # Use the single most spacious panel on each indicated sales folio.
    result = defaultdict(list)
    for ids, _, p, amount, _ in stock:
        marks = index[str(p)] + [875]
        b = int(np.argmax(np.diff(marks))) + 1
        result[p, b].append([amount, *ids])
    return pack(result)


def marginal_numbers():
    # Give the baseline accurate sales-side readings but no access to stock.
    result = defaultdict(list)
    for entry in paper:
        _, _, ref, amount, count, first, _ = entry
        if first and ref <= 20:
            result[panel(entry)].append([amount, *range(first, first + count)])
    return pack(result)


def ablate(name, **options):
    result = defaultdict(list)
    used = set()
    multiplicity = Counter()
    for entry in paper:
        groups = list(candidates(stock, entry, **options))
        multiplicity[len(groups)] += 1
        for group in groups:
            if used.isdisjoint(group):
                ids = sorted(n for i in group for n in stock[i][0])
                result[panel(entry)].append([sum(stock[i][3] for i in group), *ids])
                used.update(group)
                break
    measure(name, pack(result))
    print("  Raw compatible subset counts", sorted(multiplicity.items()))


def image_signals():
    # Equal-size thumbnails. Hamming neighbours for local shape retrieval.
    def grey(p):
        with Image.open(p) as img:
            return np.asarray(img.convert("L").resize((728, 528)))

    extractor = cv2.ORB_create(nfeatures=450, fastThreshold=9, edgeThreshold=10)
    corpus = [extractor.detectAndCompute(grey(p), None)[1]
              for p in sorted(ASSETS.glob("stock_*.webp"))]
    keys = np.repeat(np.arange(1, len(corpus)+1), list(map(len, corpus)))
    matcher = cv2.BFMatcher(cv2.NORM_HAMMING)
    features = np.concatenate(corpus)
    top = {}
    best = defaultdict(list)
    for f, cuts in index.items():
        path = ASSETS / ("sales_" + f + ".jpg")
        with Image.open(path) as im:
            gray = np.asarray(im.convert("L").resize((580, 875)))
        for b, (lo, hi) in enumerate(zip(cuts, cuts[1:] + [875]), 1):
            patch = gray[lo:hi, 32:-38]
            kp, des = extractor.detectAndCompute(patch, None)
            if des is None:
                top[int(f), b] = 1
                continue
            nn = matcher.match(des, features)
            count = Counter(int(keys[x.trainIdx]) for x in nn)
            top[int(f), b] = count.most_common(1)[0][0]
            for sheet, votes in count.items():
                best[int(f), sheet].append((votes / len(nn), b))
    sheets = {n: sheet for ids, sheet, *_ in stock for n in ids}
    correct = sum(sheets[n] == top[p, b] for (p, b, _), group in expected.items()
                  for n in group[1:])
    print("ORB candidate stock sheet by panel", correct)
    # Stronger hybrid gives ORB a complete stock read and sales-page number.
    result = defaultdict(list)
    for ids, sheet, f, amount, _ in stock:
        b = max(best[f, sheet] or [(0, 1)])[1]
        result[f, b].append([amount, *ids])
    return pack(result)


def size_only():
    # Every sidecar position plus image format, dimensions and byte length.
    # Allocate consecutive labels to panels by descending apparent area.
    scores = []
    for p in ASSETS.iterdir():
        if p.suffix not in (".jpg", ".webp"):
            continue
        with Image.open(p) as im:
            assert not im.getexif() and "xmp" not in im.info and "comment" not in im.info
            assert getattr(im, "n_frames", 1) == 1
            if im.format != "JPEG":
                continue
            f = int(p.stem.split("_")[1])
            starts = index[str(f)]
            for b, (lo, hi) in enumerate(zip(starts, starts[1:] + [875]), 1):
                scores.append(((hi - lo) * p.stat().st_size / (im.width * im.height), f, b))
    return pack({(f, b): [[10000, i]] for i, (_, f, b) in enumerate(sorted(scores, reverse=True), 1)})


if __name__ == "__main__":
    assert restore(index) == truth
    measure("prompt only", {"postings": []})
    measure("metadata", size_only())
    measure("stock only + longest panel", in_order())
    measure("sales marginal IDs only", marginal_numbers())
    measure("stock only + ORB", image_signals())
    ablate("no unit values", use_amount=False)
    ablate("no margin references", use_id=False, use_ref=False)
    ablate("no stock numbers", use_id=False)
    ablate("full")
    distances = [min(abs(y - x) for x in index[str(f)])
                 for f, y, *rest in paper if list(candidates(stock, (f, y, *rest)))]
    print("Minimum locator margin", min(distances))
    for shift in (-10, 10):
        moved = {key: [v + shift for v in values] for key, values in index.items()}
        measure(f"locator shift {shift}", restore(moved))
    for f in (154, 173):
        changed = copy.deepcopy(truth)
        group = next(g for p, b, g in changed["postings"] if p == f and b == 2)
        if f == 154:
            group[3][0] -= 225
            group[9][0] += 225
        else:
            group[9], group[10] = group[10], group[9]
        measure(f"balanced counterexample {f}", changed)
