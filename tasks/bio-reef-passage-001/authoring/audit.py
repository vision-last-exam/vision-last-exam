"""Independent cue-to-CVAT replay, lag test and two visual controls. No solver imports."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import cv2
import numpy as np


TASK = Path(__file__).resolve().parents[1]
ASSETS = TASK / 'environment' / 'assets'


def annotations(archive):
    member = 'DIGI4ECO_tracking_dataset/SmartBay2/annotations.xml'
    with tempfile.TemporaryDirectory(dir='/tmp', prefix='reef-audit.') as tmp:
        with zipfile.ZipFile(archive) as z:
            if z.getinfo(member).file_size != 7596722:
                raise ValueError('Unexpected annotation file')
            xml = Path(tmp) / 'labels.xml'
            xml.write_bytes(z.read(member))
        with xml.open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != '2eb56a163f3a7c69145a8c0c1db081787ae60a5753f831e2611e031f9efa8f0f':
                raise ValueError('Wrong annotation version')
        cols = 'frame xtl ytl xbr ybr keyframe occluded'.split()
        return np.array([[int(track.get('id')), *(float(b.get(c)) for c in cols)]
                         for track in ET.parse(xml).iter('track') for b in track.iter('box')
                         if b.get('outside') == '0'])


def identify(data, cue):
    t, *box = cue
    candidates = data[data[:, 1] == t]
    lo, hi = candidates[:, 2:4], candidates[:, 4:6]
    inter = np.maximum(0, np.minimum(hi, box[2:]) - np.maximum(lo, box[:2])).prod(axis=1)
    area = (box[2] - box[0]) * (box[3] - box[1])
    iou = inter / (area + (hi - lo).prod(axis=1) - inter)
    best, second = np.argsort(iou)[-2:][::-1]
    assert iou[best] > .98 and iou[second] < .01
    return data[data[:, 0] == candidates[best, 0]], iou[best], iou[second]


def runs(xy, start, cue):
    # Find maximal inside runs, rather than scanning for crossings as in build.py.
    x, y = xy.T
    gaps = np.stack([x - 440, 1340 - x, y - 360, 900 - y], axis=1)
    inside = gaps.min(axis=1) >= 0
    edges = np.flatnonzero(np.diff(np.r_[False, inside, False])).reshape(-1, 2)
    last_exit = None
    for first, stop in edges:
        if stop + start <= cue:
            continue
        if last_exit is not None and first - last_exit >= 30:
            break
        if first > 0:
            yield ['IN', 'LRTB'[gaps[first - 1].argmin()], start + int(first)]
        if stop < len(xy):
            yield ['OUT', 'LRTB'[gaps[stop].argmin()], start + int(stop)]
        last_exit = stop


def replay(data, cues, reference):
    matches, sample, crossings, events = [], [], [], []
    for tag, cue in cues.items():
        track, best, second = identify(data, cue)
        matches.append((best, second))
        assert np.all(np.diff(track[:, 1]) == 1)
        centers = (track[:, 2:4] + track[:, 4:6]) / 2
        hits = list(runs(centers, int(track[0, 1]), cue[0]))
        events.extend([[tag, *row] for row in hits])
        idx = [r[-1] for r in hits]
        crossings.extend(track[np.isin(track[:, 1], idx)])
        sample.extend(track[(track[:, 1] >= idx[0] - 4) & (track[:, 1] <= idx[-1] + 3)])
    assert sorted(events, key=lambda row: row[-1]) == reference
    print('Replay:', len(events), 'events. Min cue IoU / max runner-up:',
          np.min(matches, axis=0)[0], np.max(matches, axis=0)[1])
    return np.array(sample), np.array(crossings)


def decode():
    cap = cv2.VideoCapture(str(ASSETS / 'dive.mp4'), cv2.CAP_FFMPEG)
    frames = np.empty((2101, 540, 960, 3), dtype=np.uint8)
    seen = set()
    for i in range(len(frames)):
        ok, frame = cap.read()
        assert ok and frame.shape == (1080, 1920, 3)
        assert abs(cap.get(cv2.CAP_PROP_POS_MSEC) - i * 1001 / 30) < .01
        frames[i] = cv2.resize(frame, (960, 540), interpolation=cv2.INTER_AREA)
        seen.add(hashlib.sha256(frames[i]).digest())
    assert len(seen) == len(frames) and not cap.read()[0]
    cap.release()
    return frames


def alignment(movie, sample, crossings):
    bg = np.median(movie[::37], axis=0).astype(np.uint8)

    def contrast(box, shift):
        _, t, x0, y0, x1, y1, _, _ = box
        l, u = int(x0 // 2), int(y0 // 2)
        r, b = int(np.ceil(x1 / 2)), int(np.ceil(y1 / 2))
        dx, dy = (r - l) // 3, (b - u) // 3
        left, top = max(0, l - dx), max(0, u - dy)
        roi = np.s_[top:b+dy, left:r+dx]
        diff = cv2.absdiff(movie[int(t) + shift][roi], bg[roi])
        outer = np.minimum(diff.max(axis=2), 60)
        inner = outer[u-top:b-top, l-left:r-left]
        return inner.mean() - (outer.sum() - inner.sum()) / (outer.size - inner.size)

    manual = sample[(sample[:, 6] == 1) & (sample[:, 7] == 0)]
    scores = [np.mean([contrast(b, lag) for b in manual]) for lag in range(-6, 7)]
    minimum = min(contrast(b, 0) for b in crossings)
    print('Unique frames:', len(movie), 'manual clear samples:', len(manual),
          'occlusion flags:', int(sample[:, 7].sum()))
    print('Lags -6..6:', np.round(scores, 3), 'min event contrast:', minimum)
    assert scores.index(max(scores)) == 6 and minimum > 0


def flow(gray, cue, step):
    # A local flow control with a fresh 3x3 stencil at each translated position.
    t, *box = cue
    bounds = np.array(box, np.float32).reshape(2, 2) / 2
    pos = bounds.mean(axis=0)
    grid = np.mgrid[-1:2, -1:2].reshape(2, -1).T.astype(np.float32)
    grid *= (bounds[1] - bounds[0]) * .2
    path, away = [pos * 2], 0
    for i in range(t + step, len(gray) if step > 0 else -1, step):
        pts = grid + pos
        moved, ok, _ = cv2.calcOpticalFlowPyrLK(gray[i-step], gray[i], pts, None,
                                               winSize=(25, 25), maxLevel=3)
        if not ok.any():
            break
        pos = pos + np.median((moved - pts)[ok.ravel() != 0], axis=0)
        path.append(pos * 2)
        x, y = path[-1]
        away = 0 if 440 <= x <= 1340 and 360 <= y <= 900 else away + 1
        if away >= (30 if step == 1 else 1) or not (0 <= x < 1920 and 0 <= y < 1080):
            break
    return np.array(path)


def controls(movie, cues, reference):
    gray = np.array([cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in movie])
    results = defaultdict(dict)
    for tag, cue in cues.items():
        before, after = [flow(gray, cue, d) for d in (-1, 1)]
        path = np.vstack((before[:0:-1], after))
        results['flow'][tag] = list(runs(path, cue[0] - len(before) + 1, cue[0]))
        n = min(5, len(after) - 1, len(before) - 1)
        velocity = (after[n] - before[n]) / (2 * max(1, n))
        line = after[0] + (np.arange(len(movie))[:, None] - cue[0]) * velocity
        results['local linear'][tag] = list(runs(line, 0, cue[0]))
    for name, traces in results.items():
        gates = timed = fish = 0
        for tag, predicted in traces.items():
            gold = [r[1:] for r in reference if r[0] == tag]
            pairs = list(zip(gold, predicted))
            gates += sum(a[:2] == b[:2] for a, b in pairs)
            hits = sum(a[:2] == b[:2] and abs(a[2] - b[2]) <= 3 for a, b in pairs)
            timed += hits
            fish += hits == len(predicted) == len(gold)
        print(name, 'events emitted:', sum(map(len, traces.values())), 'direction+gate:', gates,
              'also in time:', timed, 'complete fish (before duration/order tests):', fish)


if __name__ == '__main__':
    cv2.setNumThreads(1)
    census = json.loads((ASSETS / 'census.json').read_text())
    gold = json.loads((TASK / 'tests' / 'gt.json').read_text())['events']
    sample, crossings = replay(annotations(Path(sys.argv[1])), census, gold)
    movie = decode()
    alignment(movie, sample, crossings)
    controls(movie, census, gold)
