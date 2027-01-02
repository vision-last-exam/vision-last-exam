"""Reconstruct the mouth-to-base order using visual checkpoints in the supplied movie."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

cv2.setNumThreads(1)

# In the four middle ranks, these frames expose the bases that stayed on
# the belt after the first lift. Endpoints follow the projected foot line
# of each rank (the head moves). The points are just inside a standing base.
READS = [(95, (513, 426), (769, 441)),
         (136, (518, 387), (751, 415)),
         (188, (503, 364), (726, 384)),
         (239, (486, 348), (700, 372))]


def solve(work):
    slots = json.loads((work / "rims.json").read_text())
    # Far tip then ranks of 3, 4, 4, 4, 4, 3, then near tip.
    ranks = sorted(slots, key=lambda k: slots[k][1])

    def row(i, j):
        return sorted(ranks[i:j], key=lambda k: slots[k][0])

    # At frames 25-48 the left hand takes the leftmost of the near
    # three, the right the projecting tip. Two openings remain between.
    near = row(20, 23)
    pairs = [(near[0], ranks[-1]), (near[1], near[2])]
    cap = cv2.VideoCapture(str(work / "packing.mp4"), cv2.CAP_FFMPEG,
                           [cv2.CAP_PROP_N_THREADS, 1])
    idx = -1
    for start, (n, a, b) in zip([16, 12, 8, 4], READS):
        while idx < n:
            ok, image = cap.read()
            if not ok:
                raise ValueError("incomplete recording")
            idx += 1
        blue = []
        for x, y in np.rint(np.linspace(a, b, 4)).astype(int):
            blue.append(int(np.median(image[y-6:y+7, x-9:x+10, 0])))
        # The white translucent feet are blue-brighter than green belt.
        # The first dip takes the two gaps, the return takes the survivors.
        seen = set(np.argsort(blue)[-2:])
        letters = row(start, start+4)
        for still in [False, True]:
            pairs.append(tuple(k for i, k in enumerate(letters) if (i in seen) == still))
        print(n, letters, blue, pairs[-2:])
    cap.release()

    # The last dip uses the left two of the far three (frames 268-306).
    # The right tower enters the left one at 320-327. The first units
    # gathered in each hand are its innermost ones.
    pairs.append(tuple(row(1, 4)[:2]))
    return "".join(pair[hand] for hand in (1, 0) for pair in pairs)


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    (directory / "answer.json").write_text(json.dumps({"order": solve(directory)}) + "\n")
