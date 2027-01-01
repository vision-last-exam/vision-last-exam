"""Make a small review sheet from the supplied photographs, in recorded order."""
import json
from pathlib import Path
import sys
import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "solution"))
import solver as s


def compare():
    assets = ROOT / "environment" / "assets"
    gold = json.loads((ROOT / "tests" / "gt.json").read_text(encoding="utf8"))
    d1, d2 = s.channels(s.read_images(assets))
    face = (d1 + d2)/2

    def route(labels):
        sequence = [s.LABELS.index(gold.get(k, [k, 0])[0]) for k in labels]
        turns = [gold.get(k, [k, 0])[1] for k in labels]
        return float(sum(face[i, j, (r-t) % 4] for i, j, r, t in
                         zip(sequence, sequence[1:], turns, turns[1:])))

    rows = []
    for fruit, begin, a, b in [("C", 2, 3, 5), ("A", 7, 8, 9), ("F", 7, 8, 9)]:
        ids = [f"{fruit}{k:02}" for k in range(begin, min(begin+5, 11))]
        row = []
        for key in ids:
            file, rot = gold.get(key, [key, 0])
            raw = cv.imread(str(assets / (file + ".png")))
            raw = np.rot90(raw, -rot)
            tile = np.full((258, 224, 3), 255, np.uint8)
            tile[:224] = cv.resize(raw, (224, 224), interpolation=cv.INTER_AREA)
            label = key if file == key else f"{key}    {file}    {rot} CW"
            cv.putText(tile, label, (8, 246), 0, .54, (25, 25, 25), 1, cv.LINE_AA)
            row.append(tile)
        corrected = route(ids)
        alt = ids.copy()
        alt[a-begin], alt[b-begin] = alt[b-begin], alt[a-begin]
        print(f"{fruit}  recorded {corrected:.6f}  exchanged {route(alt):.6f}")
        while len(row) < 5:
            row.append(np.full_like(tile, 255))
        rows.append(np.hstack(row))
    cv.imwrite(str(HERE / "comparisons.jpg"), np.vstack(rows), [cv.IMWRITE_JPEG_QUALITY, 91])


if __name__ == "__main__":
    compare()
