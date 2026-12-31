"""Retain the fitted calibration and remove one source of information at a time."""

import json
import sys
from pathlib import Path

import av
import numpy as np
from scipy.io.wavfile import read
from scipy.ndimage import gaussian_filter1d

from baselines import beamform, peak, ML_PER_ROW

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment/assets"
sys.path.insert(0, str(ROOT / "solution"))
from ridge import ridge  # noqa: E402
import unmix  # noqa: E402
from unmix import recover, register  # noqa: E402
from vision import estimate  # noqa: E402


def predictions():
    with av.open(str(ASSETS / "optics.avi")) as src:
        v = np.stack(
            [f.to_ndarray(format="gray") for f in src.decode(video=0)]
        ).reshape(32, 43, 160, 64)
    heights = np.array([estimate(clip) for clip in v])
    x = read(ASSETS / "reference.wav")[1].reshape(20, -1)
    y = read(ASSETS / "array.wav")[1]
    z = recover(y)
    f0 = np.array([ridge(t) for t in x])
    f1 = np.array([ridge(t) for t in z])

    def volume(rows=heights, ref=f0, query=f1):
        line = np.polyfit((500 / ref) ** 2, rows[:20], 1)
        h = np.polyval(line, (500 / query) ** 2)
        return np.clip(ML_PER_ROW * (rows[20:] - h), 0, 1000)

    results = {"complete": volume()}
    # Give the shortcut the complete acoustic decoder and calibration labels.
    # Infer each initial row from encoding statistics or unordered pixels.
    with av.open(str(ASSETS / "optics.avi")) as src:
        sizes = np.array([p.size for p in src.demux(video=0) if p.size]).reshape(32, 43)
    hist = np.array([np.bincount(a.ravel(), minlength=256) for a in v])
    for name, features in dict(
        packet_sizes=np.c_[sizes[:, 0], sizes[:, -1], sizes.mean(1), sizes.std(1)],
        luminance=np.c_[v.mean((1, 2, 3)), v.std((1, 2, 3))],
        histogram=hist.reshape(32, 32, 8).sum(2),
        center_histogram=np.array(
            [np.bincount(a[21].ravel() // 8, minlength=32) for a in v]
        ),
    ).items():
        zf = (features - features[:20].mean(0)) / np.maximum(features[:20].std(0), 1e-6)
        train = zf[:20]
        h0 = heights[:20].mean()
        coef = np.linalg.solve(
            train.T @ train + 2 * np.eye(train.shape[1]), train.T @ (heights[:20] - h0)
        )
        results[name + "_ridge"] = volume(rows=np.r_[heights[:20], h0 + zf[20:] @ coef])
        nearest = ((zf[20:, None] - train[None]) ** 2).sum(2).argmin(1)
        results[name + "_nearest"] = volume(rows=np.r_[heights[:20], heights[nearest]])
    # Keep all reference windows intact. Use a fixed seed to repeat the
    # ablation with eight independent permutations of each query.
    rng = np.random.default_rng(840912638)
    for k in range(8):
        order = np.array([estimate(clip[rng.permutation(43)]) for clip in v[20:]])
        rows = np.array([estimate(clip[:, rng.permutation(160), :]) for clip in v[20:]])
        results[f"shuffle_frames_{k}"] = volume(rows=np.r_[heights[:20], order])
        results[f"shuffle_rows_{k}"] = volume(rows=np.r_[heights[:20], rows])
        results[f"shuffle_sources_{k}"] = volume(query=f1[rng.permutation(12)])
    # Keep only center frames and estimate height by matching normalized
    # single images to their nearest calibration images under RMS distance.
    center = v[:, 21].astype(float).reshape(32, -1)
    center = (center - center.mean(axis=1, keepdims=True)) / center.std(
        axis=1, keepdims=True
    )
    neighbors = (
        ((center[20:, None] - center[None, :20]) ** 2).mean(axis=2).argmin(axis=1)
    )
    results["center_nearest_calibration"] = volume(
        rows=np.r_[heights[:20], heights[neighbors]]
    )
    beams, _ = beamform(y.T.astype(float))
    results["assume_ordered_endpoints"] = volume(
        query=np.array([ridge(a) for a in beams])
    )
    # Control: full registration but no inversion of the mixing matrix.
    slopes, marks, offsets, _, corrected = register(y.astype(float))
    tau = (marks[None, :] - 21) * slopes[:, None] + offsets[None, :]
    beams = np.stack(
        [
            np.mean([np.roll(ch, -t) for ch, t in zip(corrected.T, row)], axis=0)
            for row in tau
        ]
    )
    results["registered_delay_sum"] = volume(
        query=np.array([ridge(a[2500:-2500]) for a in beams])
    )
    # Use identical searches with no clock-rate correction.
    rates = unmix.RATES
    try:
        unmix.RATES = np.zeros_like(rates)
        unc = recover(y)
        results["ignore_clock_skew"] = volume(query=np.array([ridge(a) for a in unc]))
    finally:
        unmix.RATES = rates
    results["one_welch_peak"] = volume(ref=peak(x.astype(float)), query=peak(z))
    # Retain full calibration. Substitute a single static edge or an
    # untracked temporal variation profile for each initial waterline.
    first = v[20:, 0, :, 8:56].astype(float)
    edges = abs(np.diff(first, axis=1)).mean(axis=2)
    fixed = gaussian_filter1d(edges, 1.3, axis=1)[:, 42:150].argmax(axis=1) + 42
    motion = v[20:, :, :, 8:56].std(axis=1).mean(axis=2)
    profile = gaussian_filter1d(motion, 1, axis=1)[:, 43:150]
    onset = (profile > 0.48 * profile.max(axis=1, keepdims=True)).argmax(axis=1) + 43
    results["first_frame_edge"] = volume(rows=np.r_[heights[:20], fixed])
    results["untracked_optical_onset"] = volume(rows=np.r_[heights[:20], onset])
    results["replace_initial_with_calibration_mean"] = volume(
        rows=np.r_[heights[:20], np.full(12, heights[:20].mean())]
    )
    results["replace_final_with_calibration_mean"] = np.clip(
        ML_PER_ROW * (heights[20:] - heights[:20].mean()), 0, 1000
    )
    return results


def main():
    predictions_ml = predictions()
    gt = json.loads((ROOT / "tests/gt.json").read_text())
    target = np.array([gt[f"q{i:02d}"] for i in range(12)])
    report = {}
    for name, value in predictions_ml.items():
        error = np.abs(np.rint(target * 1000) - np.rint(value * 1000)) / 1000
        hits = error <= 18
        report[name] = dict(
            points=int(hits.sum()),
            reward=int(hits.all()),
            mae_ml=float(error.mean()),
            max_error_ml=float(error.max()),
        )
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
