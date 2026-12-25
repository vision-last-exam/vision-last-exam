"""Recover the crop motion from the court, using only the supplied pixels."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np


def vertical_shift(before, after):
    # Ignore the tracked shuttle in the centre. The median suppresses moving
    # shoes, shadows and occasional ambiguous matches along the painted lines.
    shifts = []
    for y in (14, 54, 94):
        for x in (14, 54, 94):
            if x == y == 54:
                continue
            patch = before[y:y + 28, x:x + 28]
            search = after[y - 14:y + 42, x - 14:x + 42]
            scores = cv2.matchTemplate(search, patch, cv2.TM_CCOEFF_NORMED)
            shifts.append(cv2.minMaxLoc(scores)[3][1] - 14)
    return np.median(shifts)


def contacts(sheet):
    frames = sheet.reshape(9, 136, 12, 136).transpose(0, 2, 1, 3).reshape(108, 136, 136)
    dy = np.array([vertical_shift(a, b) for a, b in zip(frames, frames[1:])])
    hits = []
    for t in range(3, len(dy) - 2):
        if not dy[t - 1] < 0 <= dy[t]:
            continue
        # Ground rebounds lose speed; a powered return can gain speed.
        incoming = -dy[t - 3:t].mean()
        outgoing = dy[t:t + 3].mean()
        if incoming >= 1.5 and 0 <= outgoing <= 1.1 * incoming:
            if not hits or t - hits[-1] > 12:
                hits.append(t)
    return hits


if __name__ == "__main__":
    cv2.setNumThreads(1)
    root = Path(sys.argv[1])
    result = {p.stem: contacts(cv2.imread(str(p), cv2.IMREAD_GRAYSCALE))
              for p in sorted(root.glob("*.png"))}
    (root / "answer.json").write_text(json.dumps(result) + "\n")
