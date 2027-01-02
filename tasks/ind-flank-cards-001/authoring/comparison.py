"""Render side-by-side evidence for the two cycles in the visual submissions."""
from pathlib import Path
import json
import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
specimens = HERE.parent / "environment" / "assets" / "specimens"


def make():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("file", nargs="?", type=Path, default=HERE / "overlap.png")
    args = parser.parse_args()
    strokes = json.loads((HERE / "ruler.json").read_text())["recovered_hundredths"]
    records = json.loads((HERE / "source.json").read_text())["records"]
    panels = []
    for name in ["X04", "X05", "X13", "X15", "X14", "X21"]:
        a = cv.imread(str(specimens / (name + ".jpg")))
        b = cv.imread(str(HERE / "strokes" / (name + "_both.png")), 0)
        r, c = np.where(b)
        x = max(0, min(a.shape[1] - 300, int((max(c) + min(c)) // 2) - 150))
        y = max(0, int(min(r)) - 18)
        raw = a[y:y+254, x:x+300]
        marked = raw.copy()
        marked[b[y:y+254, x:x+300] > 0] = (21, 247, 26)
        title = np.full((48, 600, 3), 245, "uint8")
        w, area = strokes[name]
        text = f"{name}    {records[name]['scale']} px/mm     {w/100:.3f} mm     {area/100:.3f} mm^2"
        cv.putText(title, text, (14, 30), 0, .57, (31, 31, 31), 1, cv.LINE_AA)
        panels.append(np.vstack([title, np.hstack([raw, marked])]))
    chart = np.vstack([np.hstack(panels[i:i+2]) for i in range(0, 6, 2)])
    assert cv.imwrite(str(args.file), chart)


if __name__ == "__main__":
    make()
