"""Make independent, level-balanced strike records from the CC0 KW instrument."""

import hashlib
from pathlib import Path
import sys
import json
import av
import numpy as np
from scipy.signal import resample_poly
from scipy.io import wavfile


def record(path):
    with av.open(str(path)) as f:
        x = np.concatenate([b.to_ndarray().reshape(-1, 2) for b in f.decode(audio=0)])
        assert f.streams.audio[0].rate == 44100
    signal = resample_poly(x[:11025].astype(float).mean(1), 80, 441)[:1600]
    signal -= signal.mean()
    return signal / np.sqrt(np.mean(signal**2))


def bank(src):
    names = []
    for k in range(2, 7):
        for pitch in ("C", "D#", "F#", "A"):
            if k == 6 and pitch not in ("C", "D#"):
                continue
            name = pitch + str(k)
            if all((src / (name + "v" + v + ".flac")).exists() for v in "LH"):
                names.extend(name + "v" + v + ".flac" for v in "LH")
    assert len(names) == 32
    names = np.random.default_rng(821370).permutation(names).tolist()
    x = np.stack([record(src / n) for n in names])
    pcm = np.rint(x * 29000 / np.max(np.abs(x))).astype("<i2")
    manifest = [
        dict(file=n, sha256=hashlib.sha256((src / n).read_bytes()).hexdigest())
        for n in names
    ]
    return pcm, manifest


if __name__ == "__main__":
    root, out = map(Path, sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    pcm, manifest = bank(root)
    wavfile.write(out / "bank.wav", 8000, pcm.ravel())
    (out / "sources.json").write_text(json.dumps(manifest, indent=2) + "\n")
