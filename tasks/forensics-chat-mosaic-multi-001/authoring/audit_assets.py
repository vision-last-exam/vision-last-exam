#!/usr/bin/env python3
"""Audit supplied originals against degraded inputs; this is NOT a blind solver.

Dependencies: numpy, Pillow. Reads author-only clean originals and parameters.
No image or benchmark input is modified. JSON contains no answer strings.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image, JpegImagePlugin, __version__ as pillow_version

TASK = Path(__file__).resolve().parents[1]


def block_average(pixels, block, offset):
    """Crop-local grid starts at -offset; clip edge blocks to the crop."""
    h, w = pixels.shape[:2]
    ox, oy = offset
    ys = np.unique(np.r_[0, np.arange(-oy, h, block).clip(0, h), h])
    xs = np.unique(np.r_[0, np.arange(-ox, w, block).clip(0, w), w])
    summed = np.pad(pixels.astype(np.int64), ((1, 0), (1, 0), (0, 0))).cumsum(0).cumsum(1)
    totals = (summed[ys[1:, None], xs[None, 1:]]
              - summed[ys[:-1, None], xs[None, 1:]]
              - summed[ys[1:, None], xs[None, :-1]]
              + summed[ys[:-1, None], xs[None, :-1]])
    areas = np.diff(ys)[:, None] * np.diff(xs)[None, :]
    means = np.rint(totals / areas[:, :, None]).astype(np.uint8)
    return means.repeat(np.diff(ys), 0).repeat(np.diff(xs), 1)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    params = json.loads((TASK / 'authoring/generation_params.json').read_text())['expected']
    records = []
    for name, config in params.items():
        asset_path = TASK / 'environment/assets' / name
        clean_path = TASK / 'authoring/clean_originals' / name.replace('.jpg', '_clean.png')
        with Image.open(asset_path) as asset, Image.open(clean_path) as original:
            assert asset.size == original.size == (862, 1864), name
            assert not asset.getexif(), f'EXIF found: {name}'
            assert not any(k in asset.info for k in ('comment', 'xmp', 'XML:com.adobe.xmp')), name
            observed = np.asarray(asset.convert('RGB')).astype(float)
            reconstructed = np.asarray(original.convert('RGB')).copy()
            x0, y0, x1, y1 = config['target_bbox']
            assert 0 <= x0 < x1 <= asset.width and 0 <= y0 < y1 <= asset.height
            roi = np.s_[y0:y1, x0:x1]
            reconstructed[roi] = block_average(reconstructed[roi], config['block_size'], config['offset'])
            raw_roi_mae = float(np.abs(reconstructed[roi].astype(float) - observed[roi]).mean())
            encoded = io.BytesIO()
            Image.fromarray(reconstructed).save(encoded, format='JPEG', qtables=asset.quantization,
                                                subsampling=JpegImagePlugin.get_sampling(asset))
            with Image.open(io.BytesIO(encoded.getvalue())) as reencoded:
                error = np.abs(np.asarray(reencoded).astype(float) - observed)
                roi_mae = float(error[roi].mean())
                whole_mae = float(error.mean())
            # Empirical forward-consistency bound on these six supplied files.
            # This does not identify text or measure uniqueness of an inverse.
            assert raw_roi_mae < 3.0, f'forward consistency failed: {name}: {raw_roi_mae}'
            records.append(dict(file=name, sha256=digest(asset_path), clean_sha256=digest(clean_path),
                                size_bytes=asset_path.stat().st_size, resolution=list(asset.size),
                                target_bbox=config['target_bbox'], block_size=config['block_size'],
                                offset=config['offset'], exif_entries=len(asset.getexif()),
                                raw_roi_mae=raw_roi_mae, reencoded_roi_mae=roi_mae,
                                reencoded_whole_image_mae=whole_mae,
                                exact_jpeg_reproduction=encoded.getvalue() == asset_path.read_bytes()))
    result = dict(scope='author-only forward consistency, not inverse solvability',
                  pillow_version=pillow_version, numpy_version=np.__version__,
                  coordinate_convention='[left, top, right, bottom), origin at top left',
                  grid_convention='crop-local grid boundaries at -offset + k * block_size',
                  rounding='nearest, ties to even; inferred audit reconstruction, original encoder unknown',
                  asset_count=len(records), asset_total_bytes=sum(r['size_bytes'] for r in records),
                  files=records)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2) + '\n')
    print(f'Forward consistency: {len(records)}/{len(params)}; metadata checks passed')
    print('This audit reads clean originals and cannot establish blind recoverability.')


if __name__ == '__main__':
    main()
