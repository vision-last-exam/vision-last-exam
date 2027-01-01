"""Rebuild the rotary replay from Fickett's original recording, not from predictions."""

import hashlib
import sys
import json
import subprocess
import tempfile
from pathlib import Path
import numpy as np
import av
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.signal import resample_poly

src, out = map(Path, sys.argv[1:3])
assert (
    hashlib.sha256(src.read_bytes()).hexdigest()
    == "33d9cb62d9c184f5a4068e43144e5f49c5208c308d0b7520cf906b0eae323411"
)
assets = out / "environment/assets"
assets.mkdir(parents=True, exist_ok=True)
(out / "tests").mkdir(exist_ok=True)
begin, end = 60, 420
N = end - begin
with av.open(str(src)) as f:
    wave = np.concatenate([fr.to_ndarray().ravel() for fr in f.decode(audio=0)])
# Replay at 30 instead of 30000/1001 fps. Scale with headroom, no dynamics processing.
wave = resample_poly(wave.astype(float), 12000 * 1000 // 300, 44100 * 1001 // 300)
x = wave[400 * begin : 400 * end]
pcm = np.rint(x * 29000 / abs(x).max()).astype("<i2")
vid = []
led = []
with av.open(str(src)) as f:
    for i, fr in enumerate(f.decode(video=0)):
        if not begin <= i < end:
            continue
        rgb = fr.to_ndarray(format="rgb24")[340:540, 500:1140].astype("i2")
        led.append(
            [
                int(((p[:, :, j] > 205) & (p[:, :, j] - p[:, :, 2] > 60)).sum())
                for p, j in ((rgb[:, :320], 1), (rgb[:, 320:], 0))
            ]
        )
        y = np.frombuffer(fr.planes[0], np.uint8).reshape(1080, -1)
        vid.append(y[540:1020, 490:1030].copy())
assert len(vid) == N
green, red = np.array(led).T


def edges(z):
    return np.flatnonzero(z[1:] != z[:-1]) + 1


strokes = edges(red > 350).reshape(-1, 2)
events = edges(green < 160)
assert all(len(edges(green < t)) == 54 for t in range(120, 250, 5))
assert all(np.array_equal(edges(green < t), events) for t in range(148, 175))
assert all(np.array_equal(edges(red > t), strokes.ravel()) for t in range(276, 432))
assert not (green[[0, -1]] < 160).any()
rng = np.random.default_rng(8593032)
initial = rng.choice([-1, 1], 30)
flips = rng.integers(0, 10, (len(events), 3))
if sys.argv[3:] == ["--swap"]:
    # Reverse only the B commands of the first pulse. They commute, so
    # the next edge restores the same complete state as the base replay.
    assert flips[0, 1] != flips[1, 1] and events[1] == events[0] + 1
    flips[[0, 1], 1] = flips[[1, 0], 1]
elif sys.argv[3:]:
    raise ValueError("unexpected argument")
words = ["".join(map(str, flips[(events > a) & (events < b)].ravel())) for a, b in strokes]
assert len(words) == 4 and sum(map(len, words)) == len(events) * 3 == 162
(out / "tests/gt.json").write_text(json.dumps(dict(strokes=words), indent=2) + "\n")
print(strokes.tolist(), events.tolist(), words)
# Resonant monitor with a reflected component. Finite impulse response, trailing quiet.
t = np.arange(24)


def mode(w):
    return np.sin(w * (t + 0.35)) * np.exp(-t / 7)


h = mode(2.12) + 0.78 * mode(1.46) - 0.58 * mode(2.63)
h[7:] -= 0.65 * h[:-7].copy()
h = h / np.linalg.norm(h) * 0.00155
u = np.convolve(pcm.astype(float), h)[: len(x)]
branches = np.lib.stride_tricks.sliding_window_view(np.pad(u, (44, 0)), 30)[:, ::-1]
state = initial * rng.uniform(0.8, 1.2, 30)
lags = np.random.default_rng(1692731).integers(0, 16, (N, 16))
wiring = np.random.default_rng(14913).permutation(25)
bias = np.random.default_rng(558130).uniform(-np.pi, np.pi, (N, 16))
sy, sx = np.mgrid[:400, :420] * 1.2
sy += 0.1
sx += 18.1
noise = np.random.default_rng(462170)
with tempfile.TemporaryDirectory() as d:
    path = Path(d)
    pcm.tofile(path / "direct")
    with (path / "scan").open("wb") as output:
        for i, scene in enumerate(vid):
            if i in events:
                state[np.arange(3) * 10 + flips[np.searchsorted(events, i)]] *= -1
            scan = (
                400 * i
                + np.repeat(np.arange(16) * 25, 25)
                + np.tile(wiring, 16)
                + 15
                - np.repeat(lags[i], 25)
            )
            shift = 0.18 * (1 - np.cos(branches[scan] @ state + np.repeat(bias[i], 25)))
            assert abs(shift).max() <= 0.36
            field = gaussian_filter(scene.astype(float), (1.72, 1.18))
            row = map_coordinates(field, (sy, sx - shift[:, None] * 1.2), order=3, mode="reflect")
            row += noise.normal(0, 0.32, row.shape)
            np.rint(row).clip(0, 255).astype("u1").tofile(output)
    cmd = "ffmpeg -nostdin -loglevel error -f rawvideo -pix_fmt gray -s 420x400 -r 30 -i scan -f s16le -ar 12000 -ac 1 -i direct -map_metadata -1 -fflags +bitexact -flags:v +bitexact -flags:a +bitexact -c:v libx264 -qp 0 -preset medium -x264-params threads=1 -bsf:v filter_units=remove_types=6 -c:a pcm_s16le -y".split()
    subprocess.run(cmd + [str((assets / "dial.mkv").resolve())], cwd=path, check=True)
