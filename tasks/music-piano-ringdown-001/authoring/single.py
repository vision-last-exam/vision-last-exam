"""Single-modality predictions and lossless container inspection."""

import json
import sys
import struct
from pathlib import Path
import av
from scipy.io import wavfile
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tests"))
from evaluate import grade  # noqa: E402


def audio(path):
    wav = path.read_bytes()
    assert (
        len(wav) == 44 + 32 * 3200 and wav[12:16] == b"fmt " and wav[36:40] == b"data"
    )
    rate, pc = wavfile.read(path)
    assert rate == 8000 and pc.dtype == np.int16
    bank = pc.reshape(32, 1600).astype(float) / 32768
    sizes = [3200] * len(bank)
    spectrum = abs(np.fft.rfft(bank, axis=1))
    for name, key in {
        "rms": np.sqrt((bank**2).mean(1)),
        "zero_crossings": (bank[:, 1:] * bank[:, :-1] < 0).mean(1),
        "spectral_peak": spectrum.argmax(1),
        "peak_level": abs(bank).max(1),
        "pcm_bytes": sizes,
    }.items():
        rank = np.argsort(key, kind="stable")
        yield (
            name,
            [
                [
                    [
                        [int(rank[(2 * j + k + i) % 32]) + 1, (j + i + k) % 16]
                        for k in range(2)
                    ]
                    for j in range(12)
                ]
                for i in range(12)
            ],
        )


def packets(path):
    with av.open(str(path)) as f:
        assert len(f.streams) == 1 and not f.metadata and not f.streams[0].metadata
        packets = [(x.pts, x.size) for x in f.demux(video=0) if x.size]
    assert len(packets) == 576
    times, sizes = np.array(packets).T
    assert np.array_equal(times, np.arange(576))
    return [
        [
            [[int(j) + 1, int(row[j]) % 16] for j in pair]
            for pair in np.argsort(row[:32])[:24].reshape(12, 2)
        ]
        for row in sizes.reshape(12, 48)
    ]


def chunks(path):
    data = path.read_bytes()
    pos = 8
    tags = []
    while pos < len(data):
        size, tag = struct.unpack_from(">I4s", data, pos)
        tags.append(tag.decode("ascii"))
        pos += 12 + size
    assert pos == len(data) and set(tags) == {"IHDR", "IDAT", "IEND"}
    return sorted(set(tags))


def test():
    assets = root / "environment/assets"
    predictions = dict(audio(assets / "bank.wav"))
    predictions["ffv1_packets"] = packets(assets / "decay.avi")
    results = {}
    ref = json.loads((root / "tests/gt.json").read_text())["runs"]
    for key, pred in predictions.items():
        r = grade(pred, ref)
        results[key] = [r["correct_points"], r["correct_ids"], r["reward"]]
    return dict(
        png_chunks=chunks(assets / "power.png"),
        columns=["correct_points", "correct_ids", "reward"],
        baselines=results,
    )


if __name__ == "__main__":
    print(json.dumps(test(), indent=2))
