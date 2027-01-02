"""Depth order from the curvature of a measured flexural wavefield."""
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))


def scans(base=ROOT):
    def frames(file):
        with Image.open(file) as sheet:
            pixels = np.array(sheet, dtype=np.float32)
        return pixels.reshape(32, 47, 32, 47).transpose(0, 2, 1, 3).reshape(1024, 47, 47) - 32768

    return np.stack([frames(base / (label + ".png")) for label in "ABCD"])


def wavenumber_ratio(v, low=15, high=100, radius=5, ref=(9, 14), dt=0.78125):
    """Compare the apparent squared wavenumbers inside and around the disk."""
    khz = np.fft.rfftfreq(v.shape[1], dt * 1e-3)
    y = np.fft.rfft(v, axis=1)[:, (khz >= low) & (khz < high)]
    center = y[:, :, 1:-1, 1:-1]
    lap = 4 * center - y[:, :, 2:, 1:-1] - y[:, :, :-2, 1:-1]
    lap -= y[:, :, 1:-1, 2:] + y[:, :, 1:-1, :-2]
    row, col = np.indices(center.shape[-2:])
    r = np.hypot(row - 22, col - 22.5)

    def fit(mask):
        field = center[:, :, mask]
        return (field.conj() * lap[:, :, mask]).real.sum((1, 2)) / (abs(field) ** 2).sum((1, 2))

    return fit(r < radius) / fit((r > ref[0]) & (r < ref[1]))


def ranked(values):
    return ["ABCD"[j] for j in np.argsort(-values)]


if __name__ == "__main__":
    answer = {"order": ranked(wavenumber_ratio(scans()))}
    (ROOT / "answer.json").write_text(json.dumps(answer) + "\n", encoding="utf-8")
