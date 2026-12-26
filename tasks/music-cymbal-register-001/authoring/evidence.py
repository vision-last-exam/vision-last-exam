"""Test exact cover of independently measured audiovisual contacts. Public files only."""

import argparse
import itertools
import json
from pathlib import Path

import cv2
import numpy as np
import soundfile as sf
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

DELAYS = range(-11, 12, 2)


def pair_mean(a):
    return 0.5 * (a[1:] + a[:-1])


def visual_contact(red):
    """A separate response curve for the two mechanisms, evaluated before matching."""
    x = red.astype(np.float32)
    # The large bright hand-held plates occupy the upper part of this crop.
    stand = x[:, :54].mean() < 14
    if stand:
        # Look for the abrupt startup of rim vibration against recent movement.
        rim = x[:, 87:105, 54:202]
        motion = abs(np.diff(rim, axis=0)).mean((1, 2))
        smoothed = np.convolve(motion, [0.25, 0.5, 0.25], mode="valid")
        past = np.convolve(motion, np.ones(5) / 5, mode="valid")[:-3]
        response = (smoothed[5:] - past) / (past + 1.3)
        peak = response[1:-2].argmax() + 1
        a, b, c = response[peak - 1 : peak + 2]
        # 6.5 centres the three difference windows. The final fraction
        # accounts for the phase of the rim-motion response.
        return peak + 6.5 + 0.5 * (c - a) / (2 * b - a - c + 1e-8) + 0.72, True
    else:
        plates = x[:, :100, 22:-22]
        area = pair_mean((plates - 45).clip(0).mean((1, 2)))
        change = abs(np.diff(plates, axis=0)).mean((1, 2))
        speed = pair_mean(change)
        closing = area[1:-6] - area[5:-2]
        # Reward a burst of closing motion above the earlier approach speed.
        response = (
            np.convolve(change, [0.25] * 4, "valid")[1:-3]
            - 1.2 * speed[:-6]
            + 0.65 * closing
            + 0.55 * speed[2:-4]
            - 0.38 * speed[3:-3]
            + 0.2 * speed[4:-2]
        )
        phase = 0.5
    j = response[2:-2].argmax() + 2
    left, mid, right = map(float, response[j - 1 : j + 2])
    return 5 + j + 0.5 * (right - left) / (2 * mid - left - right + 1e-8) + phase, bool(stand)


def picture(folder):
    cap = cv2.VideoCapture(str(folder / "wall.avi"))
    t = np.empty((12, 4))
    rigs = np.empty_like(t, dtype=bool)
    for w in range(4):
        frames = np.stack([cap.read()[1][:, :, 2] for _ in range(60)])
        grid = frames.reshape(60, 3, 128, 4, 256).transpose(1, 3, 0, 2, 4)
        for p, cell in enumerate(grid.reshape(12, 60, 128, 256)):
            t[p, w], rigs[p, w] = visual_contact(cell)
    assert not cap.read()[0]
    cap.release()
    return t, rigs


def waveform(folder):
    x, sr = sf.read(folder / "room_mono.wav")
    assert sr == 22050 and x.ndim == 1
    return x.reshape(4, 44100)


def acoustic_contacts(x):
    # Local growth in compressed, frequency-balanced magnitudes above a moving bed.
    win, hop, step = 280, 21, 9
    frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop]
    z = abs(np.fft.rfft(frames * np.hanning(win)))[:, 2:120] ** (2 / 3)
    env = gaussian_filter1d(z / np.sqrt(z.mean(0)), 4, axis=0)
    diff = env[step:] - env[:-step]
    novelty = (diff + diff.clip(0)).mean(1) / (env[:-step].mean(1) + 0.25 * env.mean()) ** 0.86
    peaks = find_peaks(novelty, distance=52)[0]
    top = peaks[np.argsort(-novelty[peaks])[:10]]
    t = ((np.sort(top[:9]) + step / 2) * hop + win / 2) / 735
    return t, novelty[top[8]] / novelty[top[9]]


def audio(folder):
    hits, ratios = zip(*(acoustic_contacts(x) for x in waveform(folder)))
    return np.array(hits), np.array(ratios)


def certificate(video, sound, tol):
    """Enumerate exact covers using a bit per candidate and a bit per constraint."""
    near = (
        abs(
            video[:, :, None, None, None]
            + np.array(DELAYS)[None, None, :, None, None]
            - sound[None, None, None, :, :]
        )
        <= tol
    )
    opt = {}
    for p, t, d, j, k in zip(*(a.tolist() for a in np.nonzero(near))):
        opt.setdefault((p, t, d, j), []).append(k)
    # The 60 obligations are the 36 acoustic entries in slot/rank order,
    # followed by 12 panels and 12 distinct delay settings.
    masks, routes, columns = [], [], [0] * 60
    triples = list(itertools.combinations(range(4), 3))
    for p, d, ts, js in itertools.product(range(12), range(12), triples, triples):
        for r in range(3):
            slots = js[r:] + js[:r]
            domains = (opt.get((p, t, d, j), ()) for t, j in zip(ts, slots))
            for ranks in itertools.product(*domains):
                cols = [36 + p, 48 + d] + [9 * j + k for j, k in zip(slots, ranks)]
                for c in cols:
                    columns[c] |= 1 << len(masks)
                masks.append(sum(1 << c for c in cols))
                route = [[0] for _ in range(4)]
                for t, j, k in zip(ts, slots, ranks):
                    route[t] = [j + 1, k + 1]
                routes.append((p, [DELAYS[d], *route]))
    # A route conflicts with every route sharing any one obligation.
    blocked = []
    for mask in masks:
        forbid = 0
        while mask:
            lsb = mask & -mask
            forbid |= columns[lsb.bit_length() - 1]
            mask ^= lsb
        blocked.append(forbid)
    choices = []
    nodes = 0

    def visit(left, available, chosen):
        nonlocal nodes
        nodes += 1
        if not left:
            choices.append({"panels": [row for p, row in sorted(chosen)]})
            return
        # Every solution uses exactly one row of the sparsest uncovered
        # column. Branch on all such rows, without early termination.
        check, smallest = left, len(masks) + 1
        while check:
            lsb = check & -check
            options = columns[lsb.bit_length() - 1] & available
            check ^= lsb
            if not options:
                return
            if options.bit_count() < smallest:
                smallest, best = options.bit_count(), options
        while best:
            lsb = best & -best
            row = lsb.bit_length() - 1
            best ^= lsb
            visit(left ^ masks[row], available & ~blocked[row], chosen + [routes[row]])

    visit((1 << 60) - 1, (1 << len(masks)) - 1, [])
    return choices, {
        "tolerance_frames": tol,
        "candidate_rows": len(masks),
        "search_nodes": nodes,
        "complete_edits": len(choices),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("assets", type=Path)
    args = cli.parse_args()
    v, _ = picture(args.assets)
    a, ratios = audio(args.assets)
    choices, report = certificate(v, a, 1.0)
    assert len(choices) == 1
    print(json.dumps({"measurement": report, "reconstruction": choices[0]}, indent=2))
