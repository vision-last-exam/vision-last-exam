"""Measure separation, calibration, sensitivity and optical replication."""

import json
from pathlib import Path
import sys

import av
import numpy as np
from scipy.io.wavfile import read

from build import CONFIG, SCALE, source
from make_scene import balanced

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment/assets"
A = ROOT / "authoring"
sys.path.insert(0, str(ROOT / "solution"))
from ridge import fit  # noqa: E402
from unmix import recover  # noqa: E402
from vision import estimate  # noqa: E402


def certify(marks, delays, lower=300, upper=840):
    travel = np.outer(np.asarray(marks) - 21, delays)
    step = 1.0
    freq = np.arange(lower, upper + step, step)
    V = np.exp(-2j * np.pi / 48000 * freq[:, None, None] * travel)
    s = np.linalg.svd(V, compute_uv=False)
    bound = 2 * np.pi / 48000 * np.linalg.norm(travel) * step / 2
    minimum = s[:, -1].min() - bound
    maximum = s[:, 0].max() + bound
    assert minimum > 0
    return dict(
        low=float(lower),
        high=float(upper),
        worst_f=float(freq[s[:, -1].argmin()]),
        min_grid=float(s[:, -1].min()),
        max_grid=float(s[:, 0].max()),
        perturbation=float(bound),
        min_singular=float(minimum),
        max_condition=float(maximum / minimum),
    )


def summary(z):
    return dict(
        median=round(float(np.median(abs(z))), 5),
        maximum=round(float(np.max(abs(z))), 5),
    )


def main(raw_dir=None):
    with av.open(str(ASSETS / "optics.avi")) as c:
        v = np.stack([f.to_ndarray(format="gray") for f in c.decode(video=0)]).reshape(
            32, 43, 160, 64
        )
    y = np.array([estimate(x) for x in v])
    _, cal = read(ASSETS / "reference.wav")
    _, array = read(ASSETS / "array.wav")
    cal = cal.reshape(20, -1)
    diag = {}
    z = recover(array, diag)
    all_signals = np.vstack((cal, z))

    def frequencies(block=1200, step=80):
        return np.array([fit(x, block=block, step=step)[0] for x in all_signals])

    f = frequencies()

    def solve(freq=f, h=y, mask=np.ones(20, bool)):
        model = np.polyfit((500 / freq[:20][mask]) ** 2, h[:20][mask], 1)
        return (h[20:] - np.polyval(model, (500 / freq[20:]) ** 2)) * SCALE

    preds = dict(
        original=solve(),
        short_hann=solve(frequencies(960, 68)),
        long_hann=solve(frequencies(1440, 101)),
        trim_video=solve(h=np.array([estimate(x[2:-2]) for x in v])),
    )
    groups = np.array(CONFIG["reference"])[:, 0]
    for g in np.unique(groups):
        preds[f"omit_calibration_{g}"] = solve(mask=groups != g)
    rng = np.random.default_rng(9534567865909576846274181006406014)
    for k, changed in [
        (
            "dither",
            array + rng.normal(0, array.astype(float).std() * 0.01, array.shape),
        ),
        ("requantized", np.rint(array / 16.0) * 16),
    ]:
        d = {}
        other = recover(changed, d)
        for col in ["marks", "offsets", "delays", "polarity", "drift"]:
            assert d[col] == diag[col]
        preds[k] = solve(np.r_[f[:20], [fit(r)[0] for r in other]])

    # Start the comparison with withheld logs only after reconstructing all twelve.
    ctrl = json.loads((A / "controller.json").read_text())
    for col in ["marks", "offsets", "delays", "polarity", "drift"]:
        assert diag[col] == ctrl[col]
    gain = np.array(ctrl["gains"]) * np.array(diag["gain"])
    obj = dict(
        response=certify(diag["marks"], diag["delays"]),
        marks_correct=28,
        clocks_correct=28,
        polarities_correct=28,
        rates_correct=28,
        directions_correct=12,
        max_gain_relative_error=float(np.max(abs(gain / gain.mean() - 1))),
        endpoint_ratio=diag["endpoint_ratio"],
        min_mark_ratio=diag["mark_ratio"],
        last_direction_ratio=diag["direction_ratio"],
        terminal_peak_overlap=len(
            set(diag["direction_ranking"][:12]) & set(ctrl["delays"])
        ),
        reference_pitch_hz=f[:20].round(3).tolist(),
        test_pitch_hz=f[20:].round(3).tolist(),
        calibration_line=np.polyfit((500 / f[:20]) ** 2, y[:20], 1).tolist(),
        start_rows=y[20:].tolist(),
        prediction_ml=preds["original"].round(3).tolist(),
    )
    if raw_dir is not None:
        clips = []
        for j, _, end, *_ in CONFIG["questions"]:
            _, audio, t = source(raw_dir, CONFIG["camera"][str(j)])
            clips.append(audio[t[end] - 36864 : t[end] + 36864].astype(float))
        clips = np.array(clips)
        signals = balanced(clips)[:, 2304:-2304]
        corr = np.corrcoef(z[:, 8000:-8000], signals[:, 8000:-8000])[:12, 12:]
        obj["min_waveform_correlation"] = float(np.diag(corr).min())
        obj["max_off_diagonal_correlation"] = float(
            np.max(abs(corr - np.diag(np.diag(corr))))
        )
        raw_pitch = np.array([fit(a)[0] for a in clips[:, 2304:-2304]])
        obj["pitch_error_hz"] = summary(f[20:] - raw_pitch)
    truth = json.loads((ROOT / "tests/gt.json").read_text())
    keys = sorted(truth)
    target = np.array([truth[k] for k in keys])
    ref = json.loads((A / "readouts.json").read_text())
    blind = np.array([ref[k]["independent_ml"] for k in keys])
    rows = np.array([ref[k]["rows"] for k in keys])
    deltas = (rows[:, :, 0] - rows[:, :, 1]) * SCALE
    obj["optical_repeat_error_ml"] = summary(blind - target)
    obj["strip_mad_ml"] = summary(np.median(abs(deltas - target[:, None]), axis=1))
    obj["all_strip_error_ml"] = summary(deltas - target[:, None])
    obj["max_constant_hits"] = int(
        np.max(
            ((target[:, None] >= target) & (target[:, None] <= target + 36)).sum(axis=0)
        )
    )
    obj["stress"] = {
        k: dict(hits=int((abs(a - target) <= 18).sum()), **summary(a - target))
        for k, a in preds.items()
    }
    print(json.dumps(obj, indent=2, allow_nan=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
