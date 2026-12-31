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
from scipy.special import i0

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
    """Decode full camera stream, remove 25->30 fps 6th-frame pulldown duplicates, and level 44.1 kHz audio."""
    cap = cv2.VideoCapture(str(path))
    frames = []
    while True:
        ok, im = cap.read()
        if not ok:
            break
        assert im.shape == (480, 720, 3)
        frames.append(im[148:324, 152:504].copy())
    cap.release()
    v30 = np.stack(frames)
    diffs = np.mean(np.abs(v30[1:].astype(np.float32) - v30[:-1].astype(np.float32)), axis=(1, 2, 3))
    ph_dup = int(np.argmin([np.median(diffs[ph::6]) for ph in range(6)]))
    dup_set = set(range(ph_dup + 1, len(v30), 6))
    keep = [idx for idx in range(len(v30)) if idx not in dup_set]
    vp = np.pad(v30[keep].astype(np.float32), ((0, 0), (1, 1), (0, 0), (0, 0)), mode="edge")
    v25 = np.rint(0.25 * vp[:, :-2] + 0.5 * vp[:, 1:-1] + 0.25 * vp[:, 2:]).astype(np.uint8)

    pcm = subprocess.check_output(
        [FF, "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "44100", "-f", "s16le", "-"]
    )
    y = np.frombuffer(pcm, "<i2").astype(float)
    rms = np.mean(y[: len(y) // 147 * 147].reshape(-1, 147) ** 2, axis=1) ** 0.5
    thr = 0.1 * rms.max()
    i0 = int(np.argmax(rms > thr))
    frac = float((thr - rms[i0 - 1]) / (rms[i0] - rms[i0 - 1])) if i0 > 0 else 0.0
    t = (i0 - 1 + frac) * 0.1
    y = signal.sosfiltfilt(signal.butter(12, 9700, fs=44100, output="sos"), y)
    scale = np.mean(y[round(1470 * t) : round(1470 * (t + 1.4))] ** 2) ** 0.5
    return (v25, ph_dup, len(v30)), y / scale, t


def picture_indices(event, shift):
    _, start, rate, *_ = event
    return (start + (np.arange(N) + shift) * rate) * 0.001


def picture_25_indices(video_meta, event, shift):
    v25, ph_dup, len30 = video_meta
    p30 = picture_indices(event, shift)
    assert p30.min() >= 0 and p30.max() < len30 - 1
    p25 = (p30 - (ph_dup + 0.5)) / 1.2 + ph_dup
    assert p25.min() >= 0 and p25.max() < len(v25) - 1
    return p25


def picture(video_meta, event, shift):
    """Bandlimited 20-tap Kaiser-windowed sinc resampling with per-take crop & zoom."""
    v25, _, _ = video_meta
    _, _, _, col, flip, _, _, h_crop, row_off, *_ = event
    w_crop = 2 * h_crop
    assert 88 <= h_crop <= 144 and 0 <= row_off <= 176 - h_crop and 8 <= col <= 352 - w_crop - 8
    p25 = picture_25_indices(video_meta, event, shift)
    v = v25[:, row_off : row_off + h_crop, col : col + w_crop].astype(np.float32)
    half_len = 10
    beta = 8.6
    bw = 0.44
    idx0 = np.floor(p25).astype(np.int64)
    k_grid = np.arange(-half_len + 1, half_len + 1)[None, :]
    tau = p25[:, None] - (idx0[:, None] + k_grid)
    u = np.clip(tau / half_len, -1.0, 1.0)
    w_tau = i0(beta * np.sqrt(np.maximum(0.0, 1.0 - u * u))) / i0(beta)
    h = 2.0 * bw * np.sinc(2.0 * bw * tau) * w_tau
    h /= h.sum(axis=1, keepdims=True)
    gather = np.clip(idx0[:, None] + k_grid, 0, len(v) - 1)
    temp = np.einsum("nk,nkhwc->nhwc", h, v[gather])
    resized = np.stack([cv2.resize(np.clip(fr, 0, 255), (256, 128), interpolation=cv2.INTER_LANCZOS4) for fr in temp])
    frames = np.clip(np.rint(resized), 0, 255).astype(np.uint8)
    return frames[:, :, ::-1] if flip else frames


def room(seed, echo_lag=0, echo_gain=0):
    rng = np.random.default_rng(seed)
    h = np.zeros(14700)
    for _ in range(14):
        k = rng.integers(90, 1140)
        h[k] = rng.uniform(0.05, 0.16) * rng.choice([-1, 1])
    h[370:] += rng.normal(size=len(h) - 370) * np.exp(-np.arange(370, len(h)) / 1710) * 0.021
    h = signal.lfilter([0.3, 0.45, 0.25], [1], h)
    d0 = rng.uniform(0.78, 0.92)
    h[:4] = [
        d0,
        rng.uniform(0.06, 0.19),
        rng.uniform(-0.08, 0.08),
        rng.uniform(-0.03, 0.04),
    ]
    if echo_lag and echo_gain:
        assert 1900 <= echo_lag <= 13800 and 0 < echo_gain <= 760
        ae = d0 * (echo_gain / 1000.0)
        h[echo_lag : echo_lag + 3] += [ae, 0.24 * ae, -0.09 * ae]
    # Resonant 4-mode room coloration across [260..6400 Hz], preserving direct-path level
    pre_dir = float(np.sqrt(np.sum(h[:64] ** 2)))
    for f_center in (rng.uniform(260, 520), rng.uniform(680, 1350), rng.uniform(1700, 3200), rng.uniform(3800, 6400)):
        db_gain = rng.uniform(-5.5, 5.5)
        A = 10.0 ** (db_gain / 40.0)
        w0 = 2.0 * np.pi * f_center / 22050.0
        alpha = np.sin(w0) / (2.0 * rng.uniform(1.4, 2.8))
        cw = np.cos(w0)
        b_eq = np.array([1 + alpha * A, -2 * cw, 1 - alpha * A]) / (1 + alpha / A)
        a_eq = np.array([1.0, -2 * cw / (1 + alpha / A), (1 - alpha / A) / (1 + alpha / A)])
        h = signal.lfilter(b_eq, a_eq, h)
    post_dir = float(np.sqrt(np.sum(h[:64] ** 2)) + 1e-9)
    return h * (pre_dir / post_dir)


def sound(y, event):
    """Bandlimited 64-tap Kaiser-windowed sinc resampling with specular room reflections."""
    _, start, rate, _, _, gain, seed, *_ = event
    echo_lag = event[9] if len(event) > 9 else 0
    echo_gain = event[10] if len(event) > 10 else 0
    p = (1470 * start + np.arange(SP * N) * 2 * rate) * 0.001
    assert p.min() >= 0 and p.max() < len(y) - 1
    half_len = 32
    beta = 9.6
    bw = 0.48
    idx0 = np.floor(p).astype(np.int64)
    k_grid = np.arange(-half_len + 1, half_len + 1)[None, :]
    tau = p[:, None] - (idx0[:, None] + k_grid)
    u = np.clip(tau / half_len, -1.0, 1.0)
    w_tau = i0(beta * np.sqrt(np.maximum(0.0, 1.0 - u * u))) / i0(beta)
    h = 2.0 * bw * np.sinc(2.0 * bw * tau) * w_tau
    h /= h.sum(axis=1, keepdims=True)
    gather = np.clip(idx0[:, None] + k_grid, 0, len(y) - 1)
    sample = np.sum(y[gather] * h, axis=1)
    out = signal.fftconvolve(sample, room(seed, echo_lag, echo_gain))[: len(sample)] * gain / 1000
    fade = np.linspace(0, 1, 300)
    out[: len(fade)] *= fade
    out[-len(fade) :] *= fade[::-1]
    return out


def targets(media):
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
            i, start, rate, _, _, gain, seed, *_ = take["event"]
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
    assert sorted(row[0] for row in rows) == list(range(-6, 6))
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
        FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
        "-s", "1024x384", "-r", "30", "-i", "-", "-an",
        "-map_metadata", "-1", "-map_chapters", "-1",
        "-fflags", "+bitexact", "-flags:v", "+bitexact",
        "-metadata:s:v:0", "encoder=", "-c:v", "libx264", "-crf", "12",
        "-preset", "medium", "-threads", "1", "-bf", "0", "-pix_fmt", "yuv420p",
        "-bsf:v", "filter_units=remove_types=6", str(out),
    ]
    mix = np.zeros((4, N * SP))
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as pipe:
        for j in range(4):
            frames = np.empty((N, 3, 128, 4, 256, 3), np.uint8)
            for p, panel in enumerate(EDL["panels"]):
                take = panel["takes"][j]
                e, slot = take["event"], take["slot"]
                v_meta, y, _ = media[e[0]]
                frames[:, p // 4, :, p % 4] = picture(v_meta, e, panel["d"] if slot else 0)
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
