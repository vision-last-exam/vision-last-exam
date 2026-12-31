"""Check the stepped tube on the distributed signals and calibration folds."""

from pathlib import Path
import sys
import json

import av
import numpy as np
from scipy.io.wavfile import read

A = Path(__file__).resolve().parent
ROOT = A.parent
sys.path.insert(0, str(ROOT / "solution"))
from unmix import recover  # noqa: E402
from vision import estimate  # noqa: E402
from tube import _spectra, _geometry, _levels, ML_PER_ROW  # noqa: E402


def run():
    assets = ROOT / "environment/assets"
    with av.open(str(assets / "optics.avi")) as src:
        clips = np.stack(
            [f.to_ndarray(format="gray") for f in src.decode(video=0)]
        ).reshape(32, 43, 160, 64)
    y = np.array([estimate(v) for v in clips])
    cal = read(assets / "reference.wav")[1].reshape(20, -1)
    array = read(assets / "array.wav")[1]
    s = _spectra(cal)
    geom = _geometry(y[:20], s)
    loo = []
    for i in range(20):
        keep = np.arange(20) != i
        g = _geometry(y[:20][keep], tuple(z[keep] for z in s))
        h = _levels(tuple(z[~keep] for z in s), g)[0]
        loo.append((h - y[i]) * ML_PER_ROW)

    def late(recording):
        return _levels(_spectra(recover(recording)), geom)

    end = late(array)
    rng = np.random.default_rng(840912638)
    estimates = {"original": y[20:] - end}
    estimates["dither"] = y[20:] - late(
        array + rng.normal(0, array.astype(float).std() * 0.01, array.shape)
    )
    estimates["requantized"] = y[20:] - late(np.rint(array / 16.0) * 16)
    estimates["trim_query"] = np.array([estimate(v[2:-2]) for v in clips[20:]]) - end
    estimates["replace_initial"] = y[:20].mean() - end
    estimates["replace_final"] = y[20:] - y[:20].mean()
    for i in range(8):
        estimates[f"shuffle_sources_{i}"] = y[20:] - rng.permutation(end)
    with av.open(str(assets / "optics.avi")) as src:
        sizes = np.array([p.size for p in src.demux(video=0) if p.size]).reshape(32, 43)
    center = clips[:, 21].astype(float).reshape(32, -1)
    for name, features in {
        "packets": np.c_[sizes[:, 0], sizes[:, -1], sizes.mean(1), sizes.std(1)],
        "luminance": np.c_[clips.mean((1, 2, 3)), clips.std((1, 2, 3))],
        "histogram": np.array(
            [np.bincount(a.ravel() // 8, minlength=32) for a in clips]
        ),
        "center": (center - center.mean(1, keepdims=True))
        / center.std(1, keepdims=True),
    }.items():
        if name != "center":
            features = (features - features[:20].mean(0)) / (
                features[:20].std(0) + 1e-6
            )
        nearest = ((features[20:, None] - features[None, :20]) ** 2).mean(2).argmin(1)
        estimates[name + "_nearest"] = y[nearest] - end
    truth = json.loads((ROOT / "tests/gt.json").read_text())
    target = np.array([truth[k] for k in sorted(truth)])
    report = {}
    for key, delta in estimates.items():
        errors = abs(np.clip(ML_PER_ROW * delta, 0, 1000) - target)
        report[key] = dict(
            hits=int((errors <= 18).sum()), max_error_ml=round(float(errors.max()), 4)
        )
    return dict(
        effective_geometry=geom.round(5).tolist(),
        leave_pair_out_signed_ml=np.round(loo, 4).tolist(),
        tests=report,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
