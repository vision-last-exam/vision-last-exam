"""Leave-one-return-out shortcut attacks. Give them even the actual edge times."""

from pathlib import Path
import json
import av
import numpy as np
from scipy.spatial.distance import cdist

root = Path(__file__).resolve().parents[1]
path = root / "environment/assets/dial.mkv"
truth = json.loads((root / "tests/gt.json").read_bytes())["strokes"]
labels = np.array(list(map(int, "".join(truth)))).reshape(54, 3)
group = np.repeat(np.arange(4), [len(s) // 3 for s in truth])
# Independent source-only times, never in the solver or runtime image.
times = np.array(
    [
        52,
        53,
        55,
        57,
        59,
        61,
        63,
        65,
        67,
        68,
        126,
        128,
        130,
        132,
        134,
        135,
        196,
        198,
        200,
        202,
        203,
        205,
        207,
        209,
        211,
        213,
        215,
        217,
        218,
        221,
        222,
        224,
        226,
        228,
        230,
        232,
        302,
        304,
        306,
        308,
        310,
        312,
        314,
        316,
        317,
        319,
        321,
        323,
        325,
        327,
        329,
        331,
        333,
        335,
    ]
)
with av.open(str(path)) as f:
    audio = (
        np.concatenate([fr.to_ndarray().ravel() for fr in f.decode(audio=0)])
        .astype(float)
        .reshape(-1, 400)
    )
with av.open(str(path)) as f:
    img = np.stack(
        [
            np.frombuffer(fr.planes[0], np.uint8).reshape(400, -1)[:, :420].copy()
            for fr in f.decode(video=0)
        ]
    )
with av.open(str(path)) as f:
    packets = [p for p in f.demux(video=0) if p.size]
    packets.sort(key=lambda p: p.pts)
    meta = np.stack(
        [
            [p.size, *np.histogram(np.frombuffer(bytes(p), np.uint8), 16, (0, 256))[0]]
            for p in packets
        ]
    )
with av.open(str(path)) as f:
    soundpack = [(p.pts, p.size) for p in f.demux(audio=0) if p.size]
assert len(img) == len(audio) == len(packets) == 360
print("PCM packet sizes", np.unique([s for t, s in soundpack], return_counts=True))
zcr = np.mean(np.diff(np.signbit(audio), axis=1), 1)
psd = np.log1p(abs(np.fft.rfft(audio, axis=1)[:, 1:]).reshape(360, 20, 10).mean(2))
sound = np.column_stack((np.mean(audio**2, 1) ** 0.5, zcr, np.max(abs(audio), 1), psd))
light = np.stack(
    [[frame.mean(), frame.std(), *np.histogram(frame, 16, (0, 256))[0]] for frame in img]
)
thumb = img.reshape(360, 8, 50, 7, 60).mean((2, 4)).reshape(360, -1)


def report(method, p):
    hits = p == labels
    print(
        method,
        int(hits.sum()),
        int(hits.all(1).sum()),
        int(hits.reshape(27, 6).all(1).sum()),
        int(hits.all()),
    )
    assert not hits.all()


report("prompt/fixed", np.zeros_like(labels))
for name, x in [
    ("packet", meta),
    ("audio", sound),
    ("luma", light),
    ("thumbnail", thumb),
    ("joint", np.column_stack((sound, light, thumb, meta))),
]:
    features = x[times[:, None] + np.arange(-1, 2)].reshape(len(times), -1)
    estimates = np.zeros_like(labels)
    ridge = np.zeros_like(labels)
    for i in range(4):
        train, test = group != i, group == i
        X = (features - features[train].mean(0)) / np.maximum(features[train].std(0), 1e-8)
        a, b = X[train], X[test]
        estimates[test] = labels[train][cdist(b, a).argmin(1)]
        scores = np.eye(10)[labels[train]].reshape(len(a), 30)
        kernel = a @ a.T
        ridge[test] = (
            (b @ a.T @ np.linalg.solve(kernel + len(a) * np.eye(len(a)), scores))
            .reshape(len(b), 3, 10)
            .argmax(2)
        )
    report(name + "/1nn", estimates)
    report(name + "/ridge", ridge)
