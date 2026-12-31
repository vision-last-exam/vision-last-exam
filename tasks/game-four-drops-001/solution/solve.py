"""Assisted reconstruction. Checkpoints are read by stepping through rail.mp4."""
from itertools import product
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from lines import first_line

cv.setNumThreads(1)

# One frame per turn, at the aperture flash or during the obscuring reach.
# These are visual checkpoints, not an automatic action segmenter.
TURNS = [18, 82, 130, 194, 199, 280, 333, 384, 435, 473, 608, 696, 841,
         908, 981, 1042, 1182, 1288, 1355, 1455, 1614, 1686, 1895,
         1966, 2165, 2205]
HIDDEN = [18, 20, 22, 24, 26]


def frames(path):
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    wanted = set(TURNS) | {0, 1498, 1612, 1814}
    images = {}
    for i in range(max(wanted) + 1):
        assert cap.grab()
        if i in wanted:
            ok, images[i] = cap.retrieve()
            assert ok
    cap.release()
    return images


def rightmost(image):
    # Top aperture, occasionally its neighbour directly below. Estimate
    # positions anew on each frame as the whole board moves in the image.
    gray = cv.cvtColor(image[200:], cv.COLOR_BGR2GRAY)
    blobs, _ = cv.findContours((gray > 112).astype('uint8'), cv.RETR_LIST,
                               cv.CHAIN_APPROX_SIMPLE)
    centers = []
    for blob in blobs:
        x, y, w, h = cv.boundingRect(blob)
        if 22 < w < 41 and 22 < h < 53 and cv.contourArea(blob) > 360 and x < 580:
            centers.append(x + w / 2)
    return max(centers)


def flash(image, red):
    h, s, v = cv.split(cv.cvtColor(image[200:], cv.COLOR_BGR2HSV))
    if red:
        mask = ((h <= 9) | (h >= 161)) & (s > 130) & (v > 65)
    else:
        mask = (h >= 15) & (h < 40) & (s > 125) & (v > 80)
    _, _, stats, centers = cv.connectedComponentsWithStats(mask.astype('uint8'))
    return centers[1 + np.argmax(stats[1:, 4]), 0]


def locate(images, pitch=51.0):
    positions = {}
    for move, t in enumerate(TURNS, 1):
        if move in HIDDEN:
            continue
        # At 1614 the target occludes the rightmost reference aperture.
        reference = rightmost(images[1612 if t == 1614 else t])
        x = flash(images[t], move % 2 == 1)
        positions[move] = 7 - (reference - x) / pitch
    return positions


def row_five(images):
    # The white upper arcs of the second row down are just visible at 1498.
    # At 1814 more of that row is exposed, even while red is still hovering.
    result = []
    for frame, xs, y in [(1498, [204, 256, 309, 360, 410, 460, 509], 337),
                         (1814, [247, 300, 352, 403, 454, 504, 553], 327)]:
        samples = np.array([np.median(images[frame][y-2:y+3, x-3:x+4], (0, 1))
                            for x in xs])
        print(frame, "BGR", samples.astype(int).tolist())
        row = ''
        for blue, green, red in samples:
            if red - blue > 60 and green - blue > 40:
                row += 'Y'
            else:
                assert min(blue, green, red) > 100
                row += '.'
        result.append(row)
    return result


def histories(observed, rows):
    # The first two fully hidden yellow releases both have the fist over
    # the right section. Admit even the central slot. For the other three
    # require no hand-position estimate at all.
    for slots in product(range(4, 8), range(4, 8), range(1, 8), range(1, 8), range(1, 8)):
        picks = {**observed, **dict(zip(HIDDEN, slots))}
        drops = [('R' if i % 2 else 'Y', picks[i]) for i in range(1, len(TURNS) + 1)]
        stacks = [''] * 7
        for turn, (colour, col) in enumerate(drops, 1):
            stacks[col - 1] += colour
            if len(stacks[col - 1]) > 6:
                break
            if turn in (20, 22):
                visible = ''.join(s[4] if len(s) >= 5 else '.' for s in stacks)
                if rows is not None and visible != rows[int(turn == 22)]:
                    break
        else:
            winner = first_line(drops)
            if winner and max(winner) == len(TURNS):
                yield slots, tuple(winner)


if __name__ == "__main__":
    ws = Path(sys.argv[1])
    images = frames(ws / 'rail.mp4')
    measured = locate(images)
    print('fractional columns', {k: round(float(v), 2) for k, v in measured.items()})
    fixed = {k: round(v) for k, v in measured.items()}
    fits = list(histories(fixed, row_five(images)))
    print('compatible histories', len(fits))
    (moves,) = set(answer for _, answer in fits)
    (ws / 'answer.json').write_text(json.dumps({'moves': moves}) + '\n')
