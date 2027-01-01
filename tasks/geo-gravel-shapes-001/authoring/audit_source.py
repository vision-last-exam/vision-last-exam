"""Review the source masks against the released task. Requires ImageGrains v2."""

import hashlib
import json
import math
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image


def contour(mask):
    parts = cv2.findContours(mask.astype("uint8"), cv2.RETR_EXTERNAL,
                             cv2.CHAIN_APPROX_NONE)[0]
    return max(parts, key=cv2.contourArea).reshape(-1, 2)


def resample(z, n):
    z = np.r_[z, z[0]]
    arc = np.r_[0, np.cumsum(abs(np.diff(z)))]
    return np.interp(np.arange(n) * arc[-1] / n, arc, z)


def smooth(z, n):
    phase = np.arange(n) / n
    basis = np.exp(2j * np.pi * phase[:, None] * np.arange(-11, 12))
    return basis @ (basis.conj().T @ resample(z, n) / n)


def signature(z):
    v = resample(z, 192)
    v -= v.mean()
    return v / np.linalg.norm(v)


def render(z, mirror, angle):
    v = smooth(z, 256)
    if mirror:
        v = -v.conj()
    v *= np.exp(1j * math.radians(angle)) * 440 / max(abs(v))
    points = np.rint(np.array([v.real, v.imag]).T + 511.5).astype("int32")
    canvas = cv2.fillPoly(np.zeros((1024, 1024), np.uint8), [points], 255)
    return np.rint(canvas.reshape(256, 4, 256, 4).mean((1, 3))).astype("uint8")


def audit(source, files, provenance, gt, photos, casts):
    # No target IDs, poses or centers are used to build the search index.
    candidates = []
    curves = []
    for key, (name, photo_hash, mask_hash) in files.items():
        photo = source / name
        mask = photo.with_name(photo.stem + "_mask.tif")
        for path, digest in [(photo, photo_hash), (mask, mask_hash)]:
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Source checksum mismatch for {path}")
        pixels = Image.open(photo).convert("RGB").tobytes()
        if hashlib.sha256(pixels).hexdigest() != photos[key]:
            raise ValueError(f"Photo mismatch for {key}")
        labels = np.asarray(Image.open(mask))
        for uid, area in zip(*np.unique(labels, return_counts=True)):
            if uid == 0 or not 625 <= area < 18000:
                continue
            y, x = np.where(labels == uid)
            if min(x.min(), y.min(), 511 - x.max(), 511 - y.max()) < 1:
                continue
            p = contour(labels == uid)
            if len(p) < 6:
                continue
            candidates.append((key, round(x.mean()), round(y.mean()), int(uid), int(area)))
            curves.append(p[:, 0] + 1j * p[:, 1])

    sig = np.array([signature(smooth(z, 384)) for z in curves])
    variants = np.stack((sig, -sig[:, ::-1].conj()), axis=1)
    spectra = np.fft.fft(variants)
    print(f"{len(candidates)} candidates, including disconnected labels")
    for i, cast in enumerate(casts):
        p = contour(cast >= 128)
        query = signature(p[:, 0] + 1j * p[:, 1])
        corr = np.fft.ifft(np.fft.fft(query) * np.conj(spectra))
        quality = abs(corr).max(axis=(1, 2))
        first, second = np.argsort(-quality)[:2]
        m, offset = np.unravel_index(abs(corr[first]).argmax(), corr[first].shape)
        angle = np.angle(corr[first, m, offset], deg=True) % 360
        dist = np.sqrt(np.maximum(0, 2 - 2 * quality))
        key, x, y, uid, area = candidates[first]
        print(i + 1, key, uid, round(angle, 3), dist[first], dist[second])
        # Only the comparisons below depend on the reference answers.
        ref = gt[i]
        if (list((key, x, y, int(m))) != ref[:4] or
                [uid, area, ref[4], int(m)] != provenance[i][:4] or
                abs((angle - ref[4] + 180) % 360 - 180) >= 1 or
                dist[first] >= dist[second]):
            raise ValueError(f"Mismatch or tie at cast {i + 1}")
        rebuilt = render(curves[first] - complex(x, y), m, ref[4])
        if not np.array_equal(rebuilt, cast):
            raise ValueError(f"Raster mismatch at cast {i + 1}")
    print(f"Verified {len(casts)} matches and exact rasters")


def main():
    root = Path(__file__).resolve().parents[1]
    assets = root / "environment/assets"
    notes = (root / "solution/derivation.md").read_text(encoding="utf-8")
    files, provenance = json.loads(notes.strip().split("\n\n")[-1])
    gt = json.loads((root / "tests/gt.json").read_text())
    photos = {k: hashlib.sha256(Image.open(assets / f"{k}.png").convert("RGB").tobytes()).hexdigest()
              for k in "ABCDE"}
    casts = [np.asarray(Image.open(assets / f"cast_{i:02d}.png")) for i in range(1, 19)]
    audit(Path(sys.argv[1]) / "field/pebble/APF_2", files, provenance, gt, photos, casts)


if __name__ == "__main__":
    main()
