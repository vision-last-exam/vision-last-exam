"""Render a cymbal listening test from the original MP4.zip and the frozen edit."""

import argparse
import hashlib
import json
import subprocess
import tempfile
import wave
import zipfile
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[1]
EDL = json.loads(Path(__file__).with_name("edits.json").read_text())
FF = imageio_ffmpeg.get_ffmpeg_exe()
N = 60
SP = 735


def extract(source, folder):
    for key, (member, digest) in EDL["sources"].items():
        if source.is_dir():
            raw = (source / member).read_bytes()
        else:
            with zipfile.ZipFile(source) as z:
                raw = z.read(member)
        assert hashlib.sha256(raw).hexdigest() == digest, member
        out = folder / (key + ".mp4")
        out.write_bytes(raw)
        yield int(key), out


def decode(path):
    cap = cv2.VideoCapture(str(path))
    frames = []
    for _ in range(120):
        ok, im = cap.read()
        if not ok:
            break
        assert im.shape == (480, 720, 3)
        frames.append(im[148:276, 176:464].copy())
    cap.release()
    pcm = subprocess.check_output(
        [FF, "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "44100", "-f", "s16le", "-"]
    )
    y = np.frombuffer(pcm, "<i2").astype(float)
    # Set a common input level over the initial 47 ms, prior to applying faders.
    rms = np.mean(y[: len(y) // 147 * 147].reshape(-1, 147) ** 2, axis=1) ** 0.5
    t = np.argmax(rms > 0.1 * rms.max()) * 0.1
    y = signal.sosfiltfilt(signal.butter(12, 9700, fs=44100, output="sos"), y)
    scale = np.mean(y[round(1470 * t) : round(1470 * (t + 1.4))] ** 2) ** 0.5
    return np.stack(frames), y / scale, t


def picture_indices(event, shift):
    _, start, rate, *_ = event
    return (start + (np.arange(N) + shift) * rate) * 0.001


def picture(video, event, shift):
    _, _, _, col, flip, _, _ = event
    p = picture_indices(event, shift)
    assert p.min() >= 0 and p.max() < len(video) - 1 and 8 <= col <= 32
    v = video[:, :, col : col + 256]
    frames = np.stack([cv2.addWeighted(v[int(t)], 1 - t % 1, v[int(t) + 1], t % 1, 0) for t in p])
    return frames[:, :, ::-1] if flip else frames


def room(seed):
    # Independent four-tap direct colour, scattered reflections and a diffuse tail.
    rng = np.random.default_rng(seed)
    h = np.zeros(7056)
    for _ in range(14):
        k = rng.integers(90, 1140)
        h[k] = rng.uniform(0.05, 0.16) * rng.choice([-1, 1])
    h[370:] += rng.normal(size=len(h) - 370) * np.exp(-np.arange(370, len(h)) / 1710) * 0.021
    h = signal.lfilter([0.3, 0.45, 0.25], [1], h)
    h[:4] = [
        rng.uniform(0.76, 0.92),
        rng.uniform(0.06, 0.19),
        rng.uniform(-0.08, 0.08),
        rng.uniform(-0.03, 0.04),
    ]
    return h


def sound(y, event):
    _, start, rate, _, _, gain, seed = event
    p = (1470 * start + np.arange(SP * N) * 2 * rate) * 0.001
    assert p.min() >= 0 and p.max() < len(y) - 1
    sample = np.interp(p, np.arange(len(y)), y)
    out = signal.fftconvolve(sample, room(seed))[: len(sample)] * gain / 1000
    fade = np.linspace(0, 1, 300)
    out[: len(fade)] *= fade
    out[-len(fade) :] *= fade[::-1]
    return out


def targets(media):
    # The first 10%-RMS crossing is measured on each unfiltered source microphone.
    # All other labels come from the routing instructions, independent of rendered media.
    rows, feeds = [], [[] for _ in range(4)]
    sources = EDL["sources"]
    assert len(sources) == len({v[0] for v in sources.values()}) == 48
    assert len({v[1] for v in sources.values()}) == 48
    seen, seeds = set(), set()
    for p, panel in enumerate(EDL["panels"]):
        assert len(panel["takes"]) == 4
        d = panel["d"]
        rows.append([d, [0], [0], [0], [0]])
        used = []
        for w, take in enumerate(panel["takes"]):
            j = take["slot"]
            i, start, rate, _, _, gain, seed = take["event"]
            assert i not in seen and str(i) in sources
            seen.add(i)
            assert 0 <= j <= 4 and (gain > 0) == bool(j)
            if j:
                assert seed not in seeds
                seeds.add(seed)
                used.append(j)
                direct = (1000 * media[i][2] - start) / rate
                assert 0 < direct < N and 0 < direct - d < N
                feeds[j - 1].append((direct, p, w))
        assert len(set(used)) == len(used) == 3
        assert sum(a > b for a, b in zip(used, used[1:] + used[:1])) == 1
    assert sorted(row[0] for row in rows) == list(range(-11, 12, 2))
    for j, attacks in enumerate(feeds, 1):
        assert len(attacks) == 9
        attacks.sort()
        assert np.min(np.diff([a[0] for a in attacks])) > 2
        for rank, (_, p, w) in enumerate(attacks, 1):
            rows[p][w + 1] = [j, rank]
    return {"panels": rows}


def render(media, assets):
    assets.mkdir(parents=True, exist_ok=True)
    out = assets / "wall.avi"
    cmd = [
        FF,
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        "1024x384",
        "-r",
        "30",
        "-i",
        "-",
        "-an",
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-fflags",
        "+bitexact",
        "-flags:v",
        "+bitexact",
        "-metadata:s:v:0",
        "encoder=",
        "-c:v",
        "libx264",
        "-crf",
        "12",
        "-preset",
        "medium",
        "-threads",
        "1",
        "-bf",
        "0",
        "-pix_fmt",
        "yuv420p",
        "-bsf:v",
        "filter_units=remove_types=6",
        str(out),
    ]
    mix = np.zeros((4, N * SP))
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as pipe:
        for j in range(4):
            frames = np.empty((N, 3, 128, 4, 256, 3), np.uint8)
            for p, panel in enumerate(EDL["panels"]):
                take = panel["takes"][j]
                e, slot = take["event"], take["slot"]
                v, y, _ = media[e[0]]
                frames[:, p // 4, :, p % 4] = picture(v, e, panel["d"] if slot else 0)
                if slot:
                    mix[slot - 1] += sound(y, e)
            pipe.stdin.write(frames.tobytes())
        pipe.stdin.close()
        assert pipe.wait() == 0
    with wave.open(str(assets / "room_mono.wav"), "wb") as f:
        f.setparams((1, 2, 22050, 0, "NONE", "not compressed"))
        f.writeframes(np.rint(30000 * mix / np.max(abs(mix))).astype("<i2").tobytes())


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("source", type=Path, help="MP4.zip or parent of MP4/")
    cli.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        data = {i: decode(path) for i, path in extract(args.source, Path(tmp))}
        truth = targets(data)
        render(data, args.out / "environment/assets")
    (args.out / "tests").mkdir(parents=True, exist_ok=True)
    rows = ",\n".join("    " + json.dumps(r) for r in truth["panels"])
    (args.out / "tests/gt.json").write_text('{\n  "panels": [\n' + rows + "\n  ]\n}\n")
