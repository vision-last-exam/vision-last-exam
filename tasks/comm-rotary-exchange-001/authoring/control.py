"""Check a two-command counterfactual with identical sound and one changed frame."""

from pathlib import Path
import subprocess
import sys
import json
import tempfile
import av
import numpy as np

root = Path(__file__).resolve().parents[1]


def streams(p):
    with av.open(str(p)) as f:
        audio = np.concatenate([x.to_ndarray().ravel() for x in f.decode(audio=0)])
    with av.open(str(p)) as f:
        video = np.stack(
            [
                np.frombuffer(x.planes[0], np.uint8).reshape(400, -1)[:, :420].copy()
                for x in f.decode(video=0)
            ]
        )
    return audio, video


with tempfile.TemporaryDirectory() as tmp:
    other = Path(tmp)
    subprocess.run(
        [sys.executable, str(root / "authoring/build.py"), sys.argv[1], tmp, "--swap"],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    media = Path("environment/assets")
    a, v = streams(root / media / "dial.mkv")
    b, w = streams(other / media / "dial.mkv")
    assert np.array_equal(a, b)
    frames = np.flatnonzero((v != w).any((1, 2)))
    assert frames.tolist() == [52]
    subprocess.run(
        [sys.executable, str(root / "solution/recover.py"), str(other / media)], check=True
    )
    pred = json.loads((other / media / "answer.json").read_bytes())
    assert pred == json.loads((other / "tests/gt.json").read_bytes())
    key = json.loads((root / "tests/gt.json").read_bytes())
    changed = [
        i
        for i, (x, y) in enumerate(
            zip("".join(key["strokes"]), "".join(pred["strokes"]), strict=True)
        )
        if x != y
    ]
    assert changed == [1, 4]
    print(
        "PASS: identical PCM, changed frames",
        frames,
        "changed decisions",
        changed,
        "pixels",
        int((v != w).sum()),
    )
