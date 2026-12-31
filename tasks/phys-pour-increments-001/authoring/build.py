"""Rebuild a clean bundle from the pinned upstream videos. Never read stored answers."""

from pathlib import Path
import hashlib
import json
import sys
import urllib.request

import av
import numpy as np
from scipy import ndimage as nd
from scipy.io.wavfile import write
from optical import direct
from provenance import verify
from make_scene import encode

BASE = Path(__file__).resolve().parent
CONFIG = json.loads((BASE / "captures.json").read_text())
SCALE = np.pi * 3.25**2 / 10


def source(root, meta):
    name = meta["filename"]
    p = root / name
    if not p.is_file():
        url = (
            "https://huggingface.co/datasets/bpiyush/sound-of-water/resolve/"
            + CONFIG["revision"]
            + "/videos/"
            + name
        )
        urllib.request.urlretrieve(url, p)
    assert hashlib.sha256(p.read_bytes()).hexdigest() == meta["sha256"]
    with av.open(str(p)) as c:
        c.streams.video[0].thread_count = 1
        pts = []
        pixels = []
        step = (meta["base_y"] - meta["lip_y"]) / 160
        rows = meta["lip_y"] + step * np.arange(160)
        columns = meta["center_x"] + step * np.arange(-32, 32)
        grid = np.meshgrid(rows, columns, indexing="ij")
        assert rows.min() > 200 and rows.max() < 479
        for f in c.decode(video=0):
            pts.append(f.time)
            pixels.append(
                nd.map_coordinates(f.to_ndarray(format="rgb24")[:, :, 1], grid, order=1)
            )
    with av.open(str(p)) as c:
        frames = list(c.decode(audio=0))
        assert frames[0].sample_rate == 48000
        audio = np.hstack([f.to_ndarray().mean(0) for f in frames])
        samples = np.rint((np.array(pts) - frames[0].time) * 48000).astype(int)
    if len(pixels) != meta["frames"]:
        raise ValueError("source frame count changed")
    return np.stack(pixels), audio, samples


def visual(v, a):
    clip = v[a - 21 : a + 22]
    assert clip.shape == (43, 160, 64)
    return clip


def levels(v):
    windows = [(7, 57), (7, 28), (36, 57), (16, 48), (22, 42)]
    return np.stack([direct(v[:, :, lo:hi]) for lo, hi in windows])


def movie(path, seq):
    with av.open(str(path), "w", format="avi", options={"fflags": "+bitexact"}) as out:
        stream = out.add_stream("ffv1", rate=30)
        stream.width, stream.height = 64, 160
        stream.pix_fmt = "gray"
        stream.codec_context.thread_count = 1
        stream.options = {"flags": "+bitexact", "g": "1"}
        for clip in seq:
            for img in clip:
                for packet in stream.encode(
                    av.VideoFrame.from_ndarray(img, format="gray")
                ):
                    out.mux(packet)
        for packet in stream.encode():
            out.mux(packet)
    with av.open(str(path)) as src:
        f = np.stack([a.to_ndarray(format="gray") for a in src.decode(video=0)])
        assert np.array_equal(f, np.concatenate(seq))


def build(root, out):
    root.mkdir(parents=True, exist_ok=True)
    metadata = root / "localisation.csv"
    if not metadata.is_file():
        urllib.request.urlretrieve(
            "https://huggingface.co/datasets/bpiyush/sound-of-water/resolve/"
            + CONFIG["revision"]
            + "/annotations/localisation.csv",
            metadata,
        )
    verify(CONFIG, metadata)
    out.mkdir(parents=True, exist_ok=True)
    assets = out / "assets"
    assets.mkdir(exist_ok=True)
    clips = []
    refs = []
    probes = []
    readouts = {}
    target = {}
    for key, meta in CONFIG["camera"].items():
        j = int(key)
        v, s, t = source(root, meta)
        for i, (k, a) in enumerate(CONFIG["reference"]):
            if k == j:
                x = s[t[a] - 34560 : t[a] + 34560].astype(float)
                x *= 0.01 / np.sqrt(np.mean(x * x))
                assert abs(x).max() < 1
                refs.append((i, x))
                clips.append((i, visual(v, a)))
        for i, (k, a, b, ya, yb) in enumerate(CONFIG["questions"]):
            if j != k:
                continue
            assert t[b] - 36864 > t[a + 21]
            clips.append((i + len(CONFIG["reference"]), visual(v, a)))
            probes.append((i, s[t[b] - 36864 : t[b] + 36864].astype(float)))
            q = f"q{i:02d}"
            z = levels(v)[:, [a, b]]
            pos = np.median(z, axis=0)
            target[q] = round(float((pos[0] - pos[1]) * SCALE), 2)
            trace = (ya - yb) * 160 / (meta["base_y"] - meta["lip_y"]) * SCALE
            readouts[q] = dict(
                rows=z.tolist(), median=pos.tolist(), independent_ml=trace
            )
    movie(assets / "optics.avi", [x for _, x in sorted(clips)])
    write(
        assets / "reference.wav",
        48000,
        np.rint(np.concatenate([x for _, x in sorted(refs)]) * 32767).astype("<i2"),
    )
    raw = np.stack([x for _, x in sorted(probes)])
    scene, ctrl = encode(raw)
    write(assets / "array.wav", 48000, np.rint(scene * 32767).astype("<i2"))
    for k, obj in [("gt", target), ("readouts", readouts), ("controller", ctrl)]:
        (out / f"{k}.json").write_text(
            json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n"
        )
    return raw


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
