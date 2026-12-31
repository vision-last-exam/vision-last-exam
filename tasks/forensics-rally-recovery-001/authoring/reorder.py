"""Change record IDs, packet order and buffer heads after decoding. No refit."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import recover


def trial(seed):
    rng = np.random.default_rng(seed)
    a, b = rng.permutation(22), rng.permutation(21)
    pic, snd = [np.array([rng.permutation(7) for _ in b]) for _ in range(2)]
    heads = rng.integers(3840, size=(21, 7))
    original = recover.media

    def read(path, rail, kind):
        raw = original(path, rail, kind)
        if rail == "A":
            return raw[a]
        groups = raw[b].reshape(21, 7, 2, *raw.shape[2:])
        if kind == "video":
            return groups[np.arange(21)[:, None], pic].reshape(raw.shape)
        audio = groups[np.arange(21)[:, None], snd].reshape(21, 7, 3840)
        indices = (np.arange(3840) + heads[..., None]) % 3840
        return np.take_along_axis(audio, indices, axis=2).reshape(raw.shape)

    assets = ROOT / "environment/assets"
    with patch.object(recover, "media", read):
        rows = recover.decode(recover.features(assets), recover.sounds(assets))

    # Undo relabeling on predictions before opening the key.
    restored = []
    for i, j, x, y in rows[:-1]:
        u = np.asarray(x)[np.argsort(pic[j - 1])].tolist()
        v = np.asarray(y)[np.argsort(snd[j - 1])].tolist()
        restored.append([int(a[i - 1]) + 1, int(b[j - 1]) + 1, u, v])
    restored.append([int(a[rows[-1][0] - 1]) + 1])
    truth = json.loads((ROOT / "tests/gt.json").read_text())["chain"]
    print("seed", seed, "exact", restored == truth)
    return restored == truth


if __name__ == "__main__":
    results = [trial(seed) for seed in range(5)]
    print("exact chains", sum(results), "of", len(results))
