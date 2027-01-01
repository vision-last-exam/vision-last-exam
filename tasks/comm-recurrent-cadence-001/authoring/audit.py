"""Test line-end matching with extra help: both verse line boxes and the size of the target index."""

import cv2, numpy as np, itertools, json, sys
from pathlib import Path
from PIL import Image


def run(folder):
    root = folder.parent
    data = root if (root / "units.json").exists() else root / "authoring"
    sol = root if (root / "readings.json").exists() else root / "solution"
    ref = root if (root / "gt.json").exists() else root / "tests"
    items = json.loads((data / "units.json").read_text())
    read = json.loads((sol / "readings.json").read_text())
    gold = {
        tuple(sorted(x)) for x in json.loads((ref / "gt.json").read_text())["links"]
    }
    allids = sorted(read)
    ids = [k for k in allids if all(read[k])]
    omitted = {k: read[k] for k in allids if k not in ids}
    print("unread", omitted)
    assert omitted == {"AL15": [None, "nature"], "AL19": ["augustiin", None]}
    assert not any(read[t][0] == "nature" or read[t][1] == "augustiin" for t in ids)
    pairs = list(itertools.combinations(range(len(ids)), 2))
    print("eligible", len(ids), "comparisons", len(pairs))
    same = 0
    rev = 0
    for a, b in pairs:
        x, y = read[ids[a]], read[ids[b]]
        same += x == y
        rev += x == y[::-1] and x[0] != x[1]
    print("same-order repetitions", same, "reversals", rev)

    def repeat_ends(rows):
        out = set()
        for a, b in itertools.combinations(ids, 2):
            if rows[a] != rows[b][::-1] or rows[a][0] == rows[a][1]:
                continue
            if any(rows[k] in (rows[a], rows[b]) for k in ids if k not in (a, b)):
                out.add((a, b))
        return out

    assert repeat_ends(read) == gold
    alternate = {**read, "BL01": ["l", "wel"]}
    assert repeat_ends(alternate) == gold
    print("BL01 alternate spelling is immaterial:", sorted(gold))
    # Character confusion survey. Can one changed token introduce a new backed reversal?
    from collections import Counter

    count = Counter(tuple(item) for item in read.values() if all(item))
    approaches = []
    for key, freq in count.items():
        if freq < 2:
            continue
        for k in ids:
            if read[k] in (list(key), list(reversed(key))):
                continue
            if sum(a != b for a, b in zip(read[k], reversed(key))) == 1:
                approaches.append((key, k, read[k]))
    print("one identical token versus recurring pair reversed", approaches)
    pics = {x: np.array(Image.open(folder / (x + ".webp")).convert("L")) for x in "ABC"}
    cv2.setNumThreads(1)
    I, J = np.array(pairs).T
    top = []
    for w in [104, 160, 220, 290, 370, 450]:
        features = []
        for k in ids:
            src = pics[k[0]]
            for x, y, ww, hh in items[k][1]:
                tail = src[max(0, y - 2) : y + hh + 2, x + ww - w : x + ww + 6]
                q = cv2.resize(tail, (100, 33), interpolation=cv2.INTER_AREA).astype(
                    "f"
                )
                shade = cv2.GaussianBlur(q, (0, 0), 4) - q
                edge = cv2.Sobel(q, -1, 1, 0)
                features.append(
                    [q.ravel(), shade.ravel(), edge.ravel(), (shade > 19).ravel()]
                )
        for kind, m in zip(
            ["gray", "local", "edges", "ink"],
            np.transpose(np.array(features, dtype="f"), (1, 0, 2)),
        ):
            a = m - m.mean(1, keepdims=True)
            a /= np.linalg.norm(a, axis=1, keepdims=True).clip(0.001)
            sims = a[::2] @ a[1::2].T
            for metric, c in [
                ("mean", sims + sims.T),
                ("weakest", np.minimum(sims, sims.T)),
            ]:
                z = np.argsort(-c[I, J])
                ranks = [
                    i + 1 for i, j in enumerate(z) if (ids[I[j]], ids[J[j]]) in gold
                ]
                n = sum(i <= len(gold) for i in ranks)
                top.append(n)
                print(w, kind, metric, "hits", n, "ranks", ranks)
    print("total variants", len(top), "best", max(top), "of", len(gold))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
