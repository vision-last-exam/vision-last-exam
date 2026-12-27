"""Bidirectional tracking from the sightings and the silent movie only."""
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d


ZONE = np.array([440, 360, 1340, 900])
GRACE = 30


def load(path):
    # Decode once in display order. Half-size BGR takes about 3 GiB for this clip.
    cap = cv2.VideoCapture(str(path), cv2.CAP_FFMPEG)
    if not cap.isOpened():
        raise ValueError('Cannot open the movie')
    count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frames = np.empty((count, 540, 960, 3), dtype=np.uint8)
    for i in range(count):
        ok, frame = cap.read()
        if not ok:
            raise ValueError(f'Cannot decode frame {i}')
        frames[i] = cv2.resize(frame, (960, 540), interpolation=cv2.INTER_AREA)
    cap.release()
    background = np.median(frames[::37], axis=0).astype(np.uint8)
    return frames, background


def residual(frame, background, roi):
    """Signed color contrast against the stationary scene, minus local lighting drift."""
    diff = cv2.subtract(frame[roi], background[roi], dtype=cv2.CV_16S)
    diff -= np.median(diff[::6, ::6], axis=(0, 1)).astype(np.int16)
    return cv2.blur(diff.astype(np.float32), (3, 3))


def displacement(before, after, origin, center, size, velocity):
    """Short-range appearance motion, penalizing acceleration and clipping glints."""
    w, h = np.rint(size).astype(int)
    top_left = np.rint(center - size / 2).astype(int) - origin
    x, y = np.clip(top_left, 0, [before.shape[1] - w, before.shape[0] - h])
    patch = before[y:y+h, x:x+w].clip(-40, 40)
    score = cv2.matchTemplate(after.clip(-40, 40), patch, cv2.TM_CCORR_NORMED)
    v, u = np.ogrid[:score.shape[0], :score.shape[1]]
    deviation = (u - x - velocity[0])**2 + (v - y - velocity[1])**2
    score -= 2.8 * deviation / max(45, np.linalg.norm(size))**2
    _, peak, _, location = cv2.minMaxLoc(score)
    return np.array(location) - [x, y] if peak >= .28 else velocity


def silhouette(image, origin, predicted, size, threshold):
    """Find a plausible whole fish, not just the head that moved the patch."""
    b, g, r = cv2.split(np.abs(image))
    contrast = cv2.max(cv2.max(b, g), r)
    scale = np.linalg.norm(size)
    best = None
    for level in (threshold, threshold * 1.5, threshold * 2.5, threshold * 4.5):
        mask = (contrast > level).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        _, _, stats, _ = cv2.connectedComponentsWithStats(mask)
        for x, y, w, h, area in stats[1:]:
            if area < 25 or max(w, h) < .25 * scale:
                continue
            extent = np.array([w, h])
            center = origin + [x, y] + extent / 2
            offset = np.linalg.norm(center - predicted) / scale
            growth = np.log(np.linalg.norm(extent) / scale)
            deformation = np.linalg.norm(extent - size) / scale
            if offset > .68 or not -.8 < growth < .45 or deformation > .78:
                continue
            cost = (3.1 * offset + .9 * abs(growth) + .46 * deformation
                    + .22 * np.log(level / threshold))
            if best is None or cost < best[0]:
                best = cost, center, extent, level
    return best


def trace(frames, background, cue, step):
    """Work outward from the cue. Track in half pixels, return full-frame positions."""
    start, *box = cue
    corners = np.array(box, dtype=float).reshape(2, 2) / 2
    pos, size = corners.mean(axis=0), corners[1] - corners[0]
    velocity = np.zeros(2)
    centers, reliable = [pos], [0]
    missing = away = 0
    limits = np.array(frames.shape[1:3][::-1])
    for i in range(start + step, len(frames) if step > 0 else -1, step):
        scale = np.linalg.norm(size)
        radius = round(max(55, 1.1 * scale))
        origin = np.maximum(0, np.rint(pos + velocity - radius).astype(int))
        x, y = origin
        right, bottom = np.minimum(limits, np.rint(pos + velocity + radius).astype(int))
        roi = np.s_[y:bottom, x:right]
        prev = residual(frames[i - step], background, roi)
        curr = residual(frames[i], background, roi)
        shift = displacement(prev, curr, origin, pos, size, velocity)

        # A fast, foreshortened fish can pass behind a nearly stationary one.
        # Preserve its incoming velocity and allow its silhouette to lengthen again.
        fast = np.linalg.norm(velocity) > .16 * scale
        if fast and missing:
            predicted = pos + .08 * shift + .92 * velocity
        else:
            predicted = pos + .8 * shift + .2 * velocity
        search_size = size * min(2.6, 1 + .16 * missing) if fast else size
        # Faint tails in the darker water need a lower noise floor. Estimate
        # the illumination from the background, not the fish or its reflection.
        green = float(background[round(pos[1]), round(pos[0]), 1])
        threshold = np.clip(green / 18, 6, 7.5)
        fit = silhouette(curr, origin, predicted, search_size, threshold)
        # Don't lock onto a much larger foreground body during a merge.
        large = scale > 115
        merged = (fit is not None and large and missing > 2 and
                  (fit[3] > 2.5 * threshold or np.linalg.norm(fit[2]) > 1.36 * scale))
        if fit is not None and not merged and fit[0] < 1.8 + min(1.6, .14 * missing):
            cost, observed, extent, _ = fit
            gain = .68 * np.exp(-.74 * cost)
            if fast:
                gain = max(gain, min(.75, .1 * missing))
            weight = max(gain, min(.63, .045 * missing))
            new = predicted + weight * (observed - predicted)
            size = size + gain * (extent - size)
            reliable.append(len(centers))
            missing = 0
        else:
            missing += 1
            new = pos + .82 * velocity + .02 * shift if large else predicted
        velocity = .53 * velocity + .47 * (new - pos)
        pos = new
        centers.append(pos)
        inside = np.all(2 * pos >= ZONE[:2]) and np.all(2 * pos <= ZONE[2:])
        away = 0 if inside else away + 1
        if away >= (GRACE + 1 if step > 0 else 8) or np.min(np.minimum(pos, limits - pos)) < 25:
            break

    # Bridge missing silhouettes between good measurements before finding crossings.
    path = np.array(centers) * 2
    for axis in (0, 1):
        path[:reliable[-1], axis] = np.interp(np.arange(reliable[-1]), reliable,
                                             path[reliable, axis])
    return path


def events(tag, cue, backward, forward):
    path = np.vstack((backward[:0:-1], forward))
    xy = gaussian_filter1d(path, 1.25, axis=0)
    clearance = np.hstack([xy - ZONE[:2], ZONE[2:] - xy])
    inside = clearance.min(axis=1) >= 0
    anchor = len(backward) - 1
    start = int(np.flatnonzero(~inside[:anchor])[-1]) + 1
    away = 0
    for i in range(start, len(path)):
        if inside[i] != inside[i - 1]:
            side = int(np.argmin(clearance[i - int(inside[i])]))
            yield [tag, 'IN' if inside[i] else 'OUT', 'LTRB'[side], cue[0] + i - anchor]
        away = 0 if inside[i] else away + 1
        if away == GRACE:
            break


def main(work):
    cv2.setNumThreads(1)
    census = json.loads((work / 'census.json').read_text(encoding='utf-8'))
    frames, background = load(work / 'dive.mp4')
    rows = []
    for tag, cue in census.items():
        backward = trace(frames, background, cue, -1)
        forward = trace(frames, background, cue, 1)
        rows.extend(events(tag, cue, backward, forward))
    rows.sort(key=lambda row: row[3])
    (work / 'answer.json').write_text(json.dumps({'events': rows}) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
