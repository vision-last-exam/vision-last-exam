#!/usr/bin/env python3
"""Oracle reference solver for geo-hyperspectral-landcover-001.

Algorithm: decode the lossless per-band grayscale video -> average the
200-band spectrum over each blind unit's 3x3 window -> piecewise-linear
continuum removal at fixed physical anchor wavelengths -> unsupervised CR
z-scoring -> nearest neighbor among continuum-removed pure-core exemplars
-> one class label per blind unit.

The exemplar bank lives in solution/oracle_params.json and is calibrated solely
from non-blind pure-core windows of the public cube and ground truth; it is
never derived from the blind-unit answers and involves no classifier-error
screening.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

import numpy as np


def video_size(video_path):
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path)],
        capture_output=True, text=True, errors="replace",
    )
    match = re.search(r"Video:.*?\b(\d{2,5})x(\d{2,5})\b", proc.stderr)
    if not match:
        raise RuntimeError("could not determine video size")
    return int(match.group(1)), int(match.group(2))


def decode_frames(video_path, h, w):
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video_path),
         "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True, check=True,
    )
    return np.frombuffer(proc.stdout, dtype=np.uint8).reshape(-1, h, w)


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
    import csv
    with (workspace / "wavelengths.csv").open(newline="", encoding="utf-8") as fh:
        rows = sorted(csv.DictReader(fh), key=lambda r: int(r["frame_index"]))
    wavelengths = np.array([float(r["wavelength_nm"]) for r in rows], dtype=float)
    w, h = video_size(workspace / "scan.mkv")
    frames = decode_frames(workspace / "scan.mkv", h, w)
    if frames.shape[0] != len(wavelengths):
        raise RuntimeError(
            f"frame count {frames.shape[0]} != wavelength rows {len(wavelengths)}"
        )
    ai = [int(np.argmin(np.abs(wavelengths - nm))) for nm in params["continuum_anchor_nm"]]
    cr_mu = np.asarray(params["cr_mean"], dtype=np.float64)
    cr_sd = np.asarray(params["cr_std"], dtype=np.float64)
    banks = {cid: np.asarray(bank, dtype=np.float64) for cid, bank in params["exemplars"].items()}

    units = json.loads((workspace / "blind_units.json").read_text(encoding="utf-8"))
    labels = {}
    for unit in sorted(units, key=lambda u: u["unit_id"]):
        x, y, bw, bh = unit["bbox"]
        spec = frames[:, y:y + bh, x:x + bw].mean(axis=(1, 2)).astype(np.float64)
        crz = (continuum_removed(spec, ai) - cr_mu) / cr_sd
        d = {cid: float(np.min(np.sum((bank - crz[None, :]) ** 2, axis=1)))
             for cid, bank in banks.items()}
        labels[unit["unit_id"]] = min(d, key=d.get)
    answer = {"units": dict(sorted(labels.items()))}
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
