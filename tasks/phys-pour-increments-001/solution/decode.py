"""Infer each nominal increment from the distributed assets only."""

import json
from pathlib import Path
import sys
import av
import numpy as np
from scipy.io.wavfile import read

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tube import predict  # noqa: E402
from unmix import recover  # noqa: E402
from vision import estimate  # noqa: E402


def decode(root):
    with av.open(str(root / "optics.avi")) as src:
        frames = np.stack([a.to_ndarray(format="gray") for a in src.decode(video=0)])
    heights = np.array([estimate(v) for v in frames.reshape(32, 43, 160, 64)])
    sr, refs = read(root / "reference.wav")
    assert sr == 48000
    sr, array = read(root / "array.wav")
    assert sr == 48000
    volume = predict(heights, refs.reshape(20, -1), recover(array))
    return {f"q{i:02d}": float(v) for i, v in enumerate(volume)}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    (root / "answer.json").write_text(json.dumps(decode(root), allow_nan=False) + "\n")
