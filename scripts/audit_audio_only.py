#!/usr/bin/env python3
"""Optional VLE reviewer probes for audiovisual tasks, using only mono PCM.

Run from a trusted checkout with ffmpeg and NumPy installed. Example:
    python3 scripts/audit_audio_only.py forensics-foley-mismatch-001 --output /tmp/check
    VLE_WORKSPACE_DIR=/tmp/check VLE_LOG_DIR=/tmp/check \
        bash tasks/forensics-foley-mismatch-001/tests/test.sh

Tile sensitivity control (use a separate output directory for each arm):
    python3 scripts/audit_audio_only.py geo-tile-hollow-001 --output /tmp/tile-raw
    python3 scripts/audit_audio_only.py geo-tile-hollow-001 --normalize-peak --output /tmp/tile-peak

For tiles only, --normalize-peak divides the entire decoded mono stream by
its absolute peak before windowing. This cancels common positive gain in
exact arithmetic. It does not undo local gain, clipping or resampling.

Each run takes one hypothesis and writes a candidate answer and measurements
to a new directory. No grading or access to solutions, task metadata or labels.
These are exploratory diagnostics for fixed assets. Never fail CI based on a
probe alone. A valid acoustic solution can also indicate a modality mismatch.
"""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

RATE = 48000


def read_audio(source, align):
    args = ["ffmpeg", "-nostdin", "-v", "error", "-threads", "1", "-i",
            str(source.resolve()), "-map", "0:a:0", "-vn"]
    if align:
        args.extend(["-af", "aresample=async=1:min_hard_comp=0.001:first_pts=0"])
    args.extend(["-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"])
    samples = np.frombuffer(subprocess.check_output(args), "<f4").astype(float)
    if not len(samples) or not np.isfinite(samples).all():
        raise ValueError("Expected a finite, nonempty audio stream")
    return samples


def normalize_peak(samples):
    """Return new samples and the divisor, including peaks outside the windows."""
    if not samples.size or not np.isfinite(samples).all():
        raise ValueError("Expected a finite, nonempty audio stream")
    peak = float(np.max(np.abs(samples)))
    if peak == 0:
        raise ValueError("Cannot normalize a silent stream")
    return samples / peak, peak


def spectrum(x):
    """Power fractions with 0.5 Hz bin spacing."""
    if not 0 < len(x) <= 2 * RATE:
        raise ValueError("Missing excerpt or unexpected length")
    power = abs(np.fft.rfft(x, 2 * RATE)) ** 2
    if not power.sum():
        raise ValueError("Silent excerpt")
    return power / power.sum()


def loop_peak(x):
    # Local normalization reduces the contribution of individual loud hits.
    block = RATE // 50
    z = np.diff(x, n=2)
    z = z[:len(z) // block * block].reshape(-1, block)
    z /= np.maximum(np.linalg.norm(z, axis=1, keepdims=True), 1e-12)
    v = z.ravel()
    energy = np.square(v).sum()
    if not energy:
        return {"peak": 0.0, "lag_ms": None}
    # Enough zero padding for linear, not circular, autocorrelation.
    n = 1 << (2 * len(v) - 1).bit_length()
    corr = np.fft.irfft(abs(np.fft.rfft(v, n)) ** 2, n) / energy
    lo, hi = RATE // 5, 4 * RATE // 5
    lag = lo + int(np.argmax(corr[lo:hi+1]))
    return {"peak": float(corr[lag]), "lag_ms": lag * 1000 / RATE}


def foley(clips):
    rows = [loop_peak(x) for x in clips]
    labels = {str(i): "foley_swapped" if r["peak"] > .25 else "authentic"
              for i, r in enumerate(rows, 1)}
    return {"clips": labels}, rows


def badminton(clips):
    hz = np.arange(900, 2800) * .5
    centers = []
    for x in clips:
        p = spectrum(x)[900:2800]
        centers.append(float(np.average(hz, weights=p)))
    order = (np.argsort(centers, kind="stable") + 1).tolist()
    return {"ascending_order": order}, centers


def coins(clips):
    energy = []
    for x in clips:
        j = int(np.argmax(abs(x)))
        ring = x[j + RATE // 20:j + 2 * RATE // 5]
        energy.append(float(spectrum(ring)[:10000].sum() * np.mean(ring**2)))
    # The public tasks README reports 4 of 8 genuine. The prompt omits this.
    high = set(np.argsort(-np.array(energy), kind="stable")[:len(clips)//2])
    labels = [{"coin_id": i + 1, "verdict": "authentic" if i in high else "counterfeit"}
              for i in range(len(clips))]
    return {"coins": labels}, energy


def tiles(clips):
    rows = []
    for x in clips:
        p = spectrum(x)
        freq = float(np.sum(np.arange(len(p)) * .5 * p))
        blocks = x[:len(x)//240 * 240].reshape(-1, 240)
        duty = float(np.mean(np.mean(blocks**2, axis=1) > .001))
        group = 0 if duty < .1 else (1 if freq < 1500 else 2)
        rows.append({"group": group, "bass": float(p[:2000].sum()),
                     "centroid_hz": freq, "duty": duty})
    # This fixed-instance heuristic is sensitive to sample rate and gain.
    # Absolute block power changes with gain. At 28/280 active blocks
    # the strict duty cut switches branches. Odd groups round down below.
    # Direct 16 kHz mono s16 export missed one clip. On FFmpeg 7.1.6
    # this also changes stereo downmix gain vs float output. Resampling
    # the already-decoded mono signal to 16 kHz and back retained 10/10.
    hollow = set()
    for group in range(3):
        ids = [i for i, row in enumerate(rows) if row["group"] == group]
        ids.sort(key=lambda i: -rows[i]["bass"])
        hollow.update(ids[:len(ids)//2])  # exploratory within-group balance prior
    labels = [{"clip_id": i + 1, "condition": "hollow" if i in hollow else "solid"}
              for i in range(len(clips))]
    return {"clips": labels}, rows


# Count, spacing, start and end offsets (seconds), diagnostic function.
PROBES = {
    "forensics-foley-mismatch-001": (10, 3.8, 1.0, 3.6, foley),
    "sport-badminton-tension-001": (7, 46 / 30, .6, 46 / 30, badminton),
    "forensics-coin-ping-001": (8, 2.45, .85, 2.45, coins),
    "geo-tile-hollow-001": (10, 2.3, .9, 2.3, tiles),
}


def run(task, samples, rotate=0):
    count, step, start, end, probe = PROBES[task]
    clips = []
    for i in range(count):
        a, b = (round((step * i + s) * RATE) for s in (start, end))
        # Some distributed streams end slightly before the last nominal window.
        if len(samples) < b - RATE // 5:
            raise ValueError(f"Audio ends before clip {i+1} is complete")
        clips.append(samples[a:b])
    shift = rotate % count
    return probe(clips[shift:] + clips[:shift])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=PROBES)
    parser.add_argument("--source", type=Path, help="Alternative input such as audio-only WAV")
    parser.add_argument("--output", type=Path, required=True, help="New output directory")
    parser.add_argument("--rotate", type=int, default=0, help="Rotate clips left to check clip indexing only")
    parser.add_argument("--align-pts", action="store_true", help="Honor audio timestamp gaps")
    parser.add_argument("--normalize-peak", action="store_true",
                        help="Tile control only: use unit peak over the whole decoded stream")
    args = parser.parse_args()
    if args.normalize_peak and args.task != "geo-tile-hollow-001":
        parser.error("--normalize-peak is only available for geo-tile-hollow-001")
    source = args.source or Path("tasks") / args.task / "environment/assets/input.mp4"
    samples = read_audio(source, args.align_pts)
    if args.normalize_peak:
        samples, peak = normalize_peak(samples)
    answer, rows = run(args.task, samples, args.rotate)
    args.output.mkdir(parents=True, exist_ok=False)
    info = {"task": args.task, "rotate": args.rotate, "align_pts": args.align_pts,
            "measurements": rows}
    if args.normalize_peak:
        info.update(normalization="stream_peak", input_peak=peak)
    for name, data in (("answer", answer), ("audio_probe", info)):
        (args.output / f"{name}.json").write_text(
            json.dumps(data, allow_nan=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
