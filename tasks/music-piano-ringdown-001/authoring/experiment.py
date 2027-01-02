"""A sampled point-force experiment. Integrate the driven oscillator forwards."""

from pathlib import Path
import json
import numpy as np
from streams import stream
import detector
from scipy.io import wavfile
import av
from plan import plan
from PIL import Image
from loading import loads
from scipy.linalg import eigh

HERE = Path(__file__).resolve().parent
N = 192
GAIN = 770.0
FS = 8000
SIDE = 83


def gates(gen):
    mask = gen.integers(0, 2, (SIDE, SIDE))
    rows = gen.choice(SIDE**2, 16, replace=False)
    return np.stack([np.roll(mask, divmod(int(i), SIDE), (0, 1)) for i in rows])


def schedule():
    offsets = stream(3).integers(-45, 46, (12, 48))
    offsets[:, -1] = 0
    return offsets


def polarities():
    return stream(4).choice([-1.0, 1.0], (16, 12))


def evolve(pcm, run, load, clocks, excitation):
    m, n = np.mgrid[1:13, 1:13].reshape(2, -1)
    omega = np.pi * run["speed"] * np.hypot(m / 0.5, n / 0.37)
    pts = (np.arange(12) + 1) / 13
    xx, yy = np.meshgrid(pts, pts)
    taps = np.sin(np.pi * np.outer(xx.ravel(), m)) * np.sin(
        np.pi * np.outer(yy.ravel(), n)
    )
    mass = np.eye(144) + taps.T @ (
        taps * (np.asarray(load["mass"]) * 0.012 / 42.25)[:, None]
    )
    stiffness = np.diag(omega**2) + taps.T @ (
        taps * (np.asarray(load["spring"]) * (2 * np.pi * 60) ** 2 / 42.25)[:, None]
    )
    lam, W = eigh(stiffness, mass)
    wd = np.sqrt(lam - 144)
    z = np.exp((-12 + 1j * wd) / FS)
    current = np.zeros((1664, 12))
    locations = []
    for site, events in enumerate(run["sites"]):
        x = (17 + 21 * (site % 4)) / 100
        y = (19 + 29 * (site // 4)) / 100
        shape = np.sin(np.pi * x * m) * np.sin(np.pi * y * n)
        locations.append(shape)
        for key, tick in events:
            trace = pcm[key - 1].astype(float) / 32768
            j = 4 * tick
            current[j : j + 1601, site] += np.diff(trace, prepend=0.0, append=0.0)
    # Integrate each drive independently. Superposition permits all
    # signed repeats to use the same set of single-site responses.
    paths = np.zeros((12, 144), complex)
    input_shapes = np.stack(locations) @ W
    for step in current:
        paths = (paths + step[:, None] * input_shapes) * z
    end = GAIN * (polarities() @ paths) / wd
    amplitude2 = np.abs(end) ** 2 * lam
    small = np.sin(np.pi * np.outer((np.arange(SIDE) + 0.5) / SIDE, np.arange(1, 13)))
    spatial = small @ W.T.reshape(144, 12, 12).transpose(0, 2, 1) @ small.T
    energy = (amplitude2 @ ((spatial**2).reshape(144, -1))).reshape(16, SIDE, SIDE)
    # Calibration starts from an unrelated free state. Its distribution
    # is independent of all commands and recorded waveforms.
    state = excitation.standard_normal(144) + 1j * excitation.standard_normal(144)
    state *= wd * (lam.min() / lam) ** 0.88
    state *= 6.0 / np.linalg.norm(state / wd) * np.sqrt(2)
    frames = []
    for dt in clocks:
        for offset in np.arange(4) * 0.000875:
            sample = state * np.exp((-12 + 1j * wd) * (dt * 1.0e-5 + offset))
            frames.append((W @ (sample.imag / wd)).reshape(12, 12))
        state *= np.exp((-12 + 1j * wd) / 240)
    basis = np.sin(np.pi * np.outer((np.arange(N) + 0.5) / N, np.arange(1, 13)))
    return basis @ np.array(frames).transpose(0, 2, 1) @ basis.T, energy


def observe(u, gen, shot):
    phi = gen.uniform(-np.pi, np.pi, (N, N))
    visibility = gen.uniform(78, 116, (N, N))
    which = gen.integers(4, size=(N, N))
    iy, ix = np.indices((N, N))
    x, y = (ix + 0.5) / N - 0.5, (iy + 0.5) / N - 0.5
    for stack in u.reshape(-1, 4, N, N):
        k, ky = gen.uniform(-21, 21, (2, 4))
        focus = gen.uniform(-3, 3, 4)
        a = gen.uniform(-np.pi, np.pi, 4)
        ref = a[which] + 2 * np.pi * (
            k[which] * x + ky[which] * y + focus[which] * (x * x + y * y)
        )
        offset = stack[which, iy, ix] + ref
        mean = 128 + visibility * np.cos(phi + offset)
        yield np.rint(shot.poisson(512 * mean) / 512).clip(0, 255).astype("u1")


def generate(pcm, out):
    out.mkdir(parents=True, exist_ok=True)
    runs = plan()
    assert runs == json.loads((HERE / "drives.json").read_text())
    wavfile.write(out / "bank.wav", FS, pcm.ravel())
    (out / "gt.json").write_text(
        json.dumps(dict(runs=[r["sites"] for r in runs]), indent=1) + "\n"
    )
    gen = stream(5)
    shot = stream(8)
    excitation = stream(6)
    shutters = gates(stream(7))
    transmissions = detector.transmit(shutters, detector.offsets(stream(9)))
    counter = stream(10)
    scans = [detector.flat(transmissions)]
    video = out / "decay.avi"
    with av.open(str(video), "w", format="avi") as f:
        st = f.add_stream("ffv1", rate=240)
        st.width, st.height, st.pix_fmt = N, N, "gray"
        st.codec_context.thread_count = 1
        loading = loads()
        assert loading == json.loads((HERE / "loads.json").read_text())
        for run, load, times in zip(runs, loading, schedule()):
            u, counts = evolve(pcm, run, load, times, excitation)
            p = detector.sensor(counts, transmissions, counter)
            scans.extend([p & 65535, p >> 16])
            for a in observe(u, gen, shot):
                for packet in st.encode(av.VideoFrame.from_ndarray(a, format="gray")):
                    f.mux(packet)
        for packet in st.encode():
            f.mux(packet)
    tiles = np.vstack(scans)
    Image.fromarray(tiles.astype("<u2")).save(out / "power.png")
    raw = bytearray(video.read_bytes())
    pos = raw.index(b"INFOISFT") - 8
    size = int.from_bytes(raw[pos + 4 : pos + 8], "little")
    assert raw[pos : pos + 4] == b"LIST" and size < 128
    raw[pos : pos + 4] = b"JUNK"
    raw[pos + 8 : pos + 8 + size] = bytes(size)
    video.write_bytes(raw)


if __name__ == "__main__":
    import sys

    rate, pcm = wavfile.read(sys.argv[1])
    assert rate == FS and pcm.dtype == np.int16
    generate(pcm.reshape(32, 1600), Path(sys.argv[2]))
