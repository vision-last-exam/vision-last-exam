#!/usr/bin/env python3
"""Oracle reference solver for geo-hyperspectral-curve-count-001.

Algorithm: decode the lossless 2D spectral-curve video -> recover each frame's
200-band spectrum from the white curve pixels -> piecewise-linear continuum
removal at fixed physical anchor wavelengths -> unsupervised CR z-scoring ->
nearest neighbor among continuum-removed pure-core exemplars -> count the
distinct present classes and exact per-class pixel counts.

The exemplar bank lives in solution/oracle_params.json and is calibrated solely
from non-selected pure-core pixels of the public cube and ground truth; it is
never derived from the answer and involves no classifier-error screening.
"""
import argparse
import csv
import json
import subprocess
from pathlib import Path

import numpy as np


def decode_frames(video_path, h, w):
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video_path),
         "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True, check=True,
    )
    return np.frombuffer(proc.stdout, dtype=np.uint8).reshape(-1, h, w)


def recover_spectrum(frame, plot_h):
    ys = []
    for x in range(frame.shape[1]):
        col = np.where(frame[:, x] >= 128)[0]
        ys.append(float(np.median(col)) if len(col) else 0.0)
    return np.array(ys, dtype=np.float64) / (plot_h - 1) * 255.0


def continuum_removed(spec, ai):
    vals = np.array([spec[max(0, i - 2):i + 3].max() for i in ai], dtype=np.float64)
    out = np.ones_like(spec, dtype=np.float64)
    for j in range(len(ai) - 1):
        lo, hi = ai[j], ai[j + 1]
        xs = np.arange(lo, hi + 1)
        cont = vals[j] + (vals[j + 1] - vals[j]) * (xs - lo) / (hi - lo)
        out[lo:hi + 1] = spec[lo:hi + 1] / np.maximum(cont, 1e-6)
    return out


def solve(workspace, params_path):
    params = json.loads(params_path.read_text(encoding="utf-8"))
    plot_h = int(params["plot_height"])
    with (workspace / "wavelengths.csv").open(newline="", encoding="utf-8") as fh:
        rows = sorted(csv.DictReader(fh), key=lambda r: int(r["band_index"]))
    wavelengths = np.array([float(r["wavelength_nm"]) for r in rows], dtype=float)
    frames = decode_frames(workspace / "scan.mkv", plot_h, len(wavelengths))
    if frames.shape[0] == 0:
        raise RuntimeError("video contains no frames")
    ai = [int(np.argmin(np.abs(wavelengths - nm))) for nm in params["continuum_anchor_nm"]]
    cr_mu = np.asarray(params["cr_mean"], dtype=np.float64)
    cr_sd = np.asarray(params["cr_std"], dtype=np.float64)
    banks = {cid: np.asarray(bank, dtype=np.float64) for cid, bank in params["exemplars"].items()}

    counts = {}
    for t in range(frames.shape[0]):
        spec = recover_spectrum(frames[t], plot_h)
        crz = (continuum_removed(spec, ai) - cr_mu) / cr_sd
        d = {cid: float(np.min(np.sum((bank - crz[None, :]) ** 2, axis=1)))
             for cid, bank in banks.items()}
        cid = min(d, key=d.get)
        counts[cid] = counts.get(cid, 0) + 1
    answer = {"num_classes": len(counts), "counts": dict(sorted(counts.items()))}
    (workspace / "answer.json").write_text(
        json.dumps(answer, indent=2) + "\n", encoding="utf-8"
    )
    return answer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", default="/workspace")
    parser.add_argument("--params", default=str(Path(__file__).with_name("oracle_params.json")))
    args = parser.parse_args()
    solve(Path(args.workspace), Path(args.params))


if __name__ == "__main__":
    main()
