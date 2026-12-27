"""Reconstruct the answer from the verified release, not from the challenge MP4s.

From outside the extracted tree, with NumPy and OpenCV:
python3 -I /path/to/authoring/replay.py /path/to/extracted-release > replay.json
The argument must contain videos/. Native indices start at zero.
"""
import itertools
import json
import math
from pathlib import Path
import sys

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
cv2.setNumThreads(1)


def stack(video, grid, required):
    cap = cv2.VideoCapture(str(video))
    frames, background = {}, []
    x, y = grid['origin']
    n = grid['size']
    for i, shift in enumerate(grid['shifts']):
        ok, frame = cap.read()
        if not ok:
            raise ValueError(f'Missing source frame {i}')
        if i % 4 and i not in required:
            continue
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if not i % 4:
            crop = gray[y:y+n, x:x+n]
            background.append(cv2.warpAffine(crop, np.c_[np.eye(2), -np.array(shift)],
                                             (n, n), flags=cv2.INTER_CUBIC))
        if i in required:
            frames[i] = gray[y-10:y+n+10, x-10:x+n+10].copy()
    cap.release()
    return frames, np.median(background, axis=0).astype(np.uint8)


def photocenter(im, bg, grid, t, aperture):
    hint = np.asarray(aperture) - grid['origin']
    i, j = np.rint(hint).astype(int) - 9
    # Extract a padded native aperture, then correct the measured source jitter.
    shift = np.array(grid['shifts'][t])
    patch = cv2.warpAffine(im[j+7:j+32, i+7:i+32], np.c_[np.eye(2), -shift-3],
                           (19, 19), flags=cv2.INTER_CUBIC)
    diff = patch.astype(float) - bg[j:j+19, i:i+19]
    x, y = np.array([i, j]) + grid['origin']
    yy, xx = np.mgrid[y:y+19, x:x+19]
    u, v = aperture
    for _ in range(3):
        roi = (xx-u)**2 + (yy-v)**2 < 4.5**2
        peak = diff[roi].max()
        assert peak > 0
        weights = np.maximum(0, diff - .4*peak) * roi
        u = np.sum(weights*xx)/weights.sum()
        v = np.sum(weights*yy)/weights.sum()
    return np.array([u, v])


def replay(source):
    controls = json.loads((HERE/'controls.json').read_text())
    clips, ranking = {}, {}
    for src, grid in controls['maps'].items():
        region = grid['region_id']
        cases = {k: b for k, b in controls['clips'].items() if str(b['source']) == src}
        times = {k: [b['start'] + t*b['stride'] for t in [0]+b['queries']] for k, b in cases.items()}
        frames, bg = stack(source/'videos'/grid['source'], grid, set(itertools.chain(*times.values())))
        rotation = np.linalg.matrix_power(np.array([[0, 1], [-1, 0]]), grid['rotation'])
        speeds = {}
        for name, case in cases.items():
            tracks, positions = {}, {}
            matrices = np.array(case['sensor'])
            for label, hints in case['apertures'].items():
                centers = np.array([photocenter(frames[t], bg, grid, t, h)
                                    for t, h in zip(times[name], hints)])
                rays = np.array([m @ np.r_[p, 1] for m, p in zip(matrices, centers)])
                assert (rays[:, 2] > 0).all()
                xy = rays[:, :2] / rays[:, 2:]
                ground = centers @ rotation.T * grid['gsd_m_per_px']
                positions[label] = ground[1:]
                lengths = np.linalg.norm(np.diff(ground, axis=0), axis=1)
                dx, dy = ground[-1]-ground[1]
                tracks[label] = dict(xy=xy[1:].tolist(), path_m=float(lengths.sum()),
                                     net_m=float(np.linalg.norm(ground[-1]-ground[0])),
                                     heading_deg=math.degrees(math.atan2(dx, -dy)) % 360)
                speeds[label] = lengths.sum() / (100*case['stride']/25)
            _, closest = min((np.linalg.norm(positions[a]-positions[b], axis=1).min(), [a, b])
                             for a, b in itertools.combinations(sorted(positions), 2))
            parity = np.linalg.det(matrices) < 0
            assert np.all(parity == parity[0])
            clips[name] = dict(region_id=region, mirrored=bool(parity[0]), closest=closest, tracks=tracks)
        ranking[region] = sorted(speeds, key=speeds.get, reverse=True)
    return dict(clips=clips, fastest_first_by_region=ranking)


if __name__ == '__main__':
    print(json.dumps(replay(Path(sys.argv[1])), indent=2))
