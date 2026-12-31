"""Offline shortcut checks. With --predict, no test files are opened."""

import argparse
import json
from pathlib import Path

import av
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import linear_sum_assignment
from scipy.signal import welch

MARKS = np.array(
    [
        0,
        1,
        3,
        4,
        6,
        8,
        9,
        10,
        13,
        15,
        16,
        18,
        19,
        20,
        22,
        23,
        24,
        26,
        27,
        30,
        32,
        33,
        35,
        36,
        37,
        39,
        41,
        42,
    ]
)
ML_PER_ROW = np.pi * (6.5 / 2) ** 2 / 10


def beamform(channels):
    # Naive endpoint assumption. Deliberately omit permutation recovery
    # for the end pair, channel polarity and clock-rate estimation.
    fft = np.fft.rfft(channels)
    phase = fft / np.maximum(abs(fft), 1e-10)
    corr = np.fft.irfft(phase * phase[0].conj())
    allowed = np.arange(-48, 49)
    slopes = np.sort(allowed[np.argsort(-corr[-1, 42 * allowed])[:12]])
    lags = (
        MARKS[:, None, None] * slopes[None, None, :]
        + np.arange(-1200, 1201)[None, :, None]
    )
    scores = np.stack([row[lags].sum(axis=2) for row in corr])
    i, j = linear_sum_assignment(-scores.max(axis=2))
    clock = scores[i, j].argmax(axis=1) - 1200
    delay = (MARKS[j] - 21) * slopes[:, None] + clock
    beams = np.stack(
        [
            np.mean([np.roll(row, -lag) for row, lag in zip(channels, offset)], axis=0)
            for offset in delay
        ]
    )
    # Exclude the margins where a circular shift can wrap.
    return beams[:, 2500:-2500], slopes


def peak(audio):
    hz, power = welch(audio, 48000, nperseg=8192)
    power = gaussian_filter1d(power, 1.7)
    return hz[(power * (hz > 340) * (hz < 1000)).argmax(axis=1)]


def predict(assets):
    with av.open(str(assets / "optics.avi")) as source:
        video = np.stack(
            [frame.to_ndarray(format="gray") for frame in source.decode(video=0)]
        )
    video = video.reshape(32, 43, 160, 64).astype(np.float32)
    first = video[:, 0, :, 8:56]
    reference = wavfile.read(assets / "reference.wav")[1].reshape(20, -1).astype(float)
    channels = wavfile.read(assets / "array.wav")[1].T.astype(float)
    beams, slopes = beamform(channels)
    f0 = peak(reference)
    f1 = peak(beams)

    # Fit a crude inverse-square resonance relationship on calibration only.
    def level(rows):
        return np.polyval(np.polyfit(1e6 / f0**2, rows[:20], 1), 1e6 / f1**2)

    edges = abs(np.diff(first, axis=1)).mean(axis=2)
    row = gaussian_filter1d(edges, 1.3, axis=1)[:, 42:150].argmax(axis=1) + 42
    motion = video[:, :, :, 8:56].std(axis=1).mean(axis=2)
    profile = gaussian_filter1d(motion, 1, axis=1)[:, 43:150]
    onset = (profile > 0.48 * profile.max(axis=1, keepdims=True)).argmax(axis=1) + 43
    gradient = (
        np.diff(gaussian_filter1d(motion, 2, axis=1), axis=1)[:, 45:145].argmax(axis=1)
        + 45
    )
    final = level(onset)

    # Assume two ordered uniform heights on an approximate 100-row range
    # when one or both query observations are withheld.
    delta = dict(
        no_inputs=np.full(12, 100 / 3),
        # In lieu of a visual calibration, assign the lowest reference
        # frequency to the bottom of the nominal working range.
        audio_only=50 * (1 - (f0.min() / f1) ** 2),
        calibration_and_audio=(145 - final) / 2,
        optical_only=(onset[20:] - 45) / 2,
        first_frame_and_audio=row[20:] - level(row),
        motion_gradient_and_audio=gradient[20:] - level(gradient),
        motion_onset_and_audio=onset[20:] - final,
    )
    with av.open(str(assets / "optics.avi")) as source:
        sizes = np.asarray([p.size for p in source.demux(video=0) if p.size]).reshape(
            32, 43
        )
    for name, stat in dict(
        first_packet_bytes=sizes[:, 0],
        total_packet_bytes=sizes.sum(axis=1),
        first_brightness=first.mean((1, 2)),
        first_contrast=first.std((1, 2)),
        mean_brightness=video.mean((1, 2, 3)),
        global_contrast=video.std((1, 2, 3)),
    ).items():
        fit = np.polyfit(stat[:20], onset[:20], 1)
        delta[name + "_and_audio"] = np.polyval(fit, stat[20:]) - final
    predictions = {
        key: np.clip(ML_PER_ROW * value, 0, 1000).tolist()
        for key, value in delta.items()
    }
    return dict(predictions=predictions, slopes=slopes.tolist(), peak_hz=f1.tolist())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "task", type=Path, nargs="?", default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--predict", action="store_true")
    args = parser.parse_args()
    result = predict(args.task / "environment/assets")
    if not args.predict:
        gt = json.loads((args.task / "tests/gt.json").read_text())
        target = np.array([gt[f"q{i:02d}"] for i in range(12)])
        scores = {}
        for name, values in result["predictions"].items():
            error = abs(target - values)
            hit = error <= 18
            scores[name] = dict(
                points=int(hit.sum()),
                reward=int(hit.all()),
                mae_ml=float(error.mean()),
                max_error_ml=float(error.max()),
            )
        result["scores"] = scores
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
