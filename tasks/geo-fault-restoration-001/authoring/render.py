"""Run with the original USGS GeoTIFF as argument. Requires rasterio, scipy, numpy, Pillow."""
import hashlib
from pathlib import Path
import sys

import numpy as np
from PIL import Image
import rasterio
from scipy.ndimage import map_coordinates

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'environment' / 'assets'
RAW = '3cf8faa3c2951595b64a310874d6f19d2ab14b6e2ab9f8098e846e3b8068dfc0'


def render(path):
    with path.open('rb') as stream:
        assert hashlib.file_digest(stream, 'sha256').hexdigest() == RAW
    with rasterio.open(path) as src:
        dem = src.read(1, window=rasterio.windows.Window(5200, 2600, 3400, 3400))
        assert src.crs.to_epsg() == 26910 and np.all(np.isfinite(dem)) and dem.min() > 0
    y, x = np.indices((2048, 2048), dtype=float)
    x -= 1143
    y -= 1169
    a = np.deg2rad(186.6)
    sx = 1625.4 + x*np.cos(a) + y*np.sin(a)
    sy = 1639.1 - x*np.sin(a) + y*np.cos(a)
    assert min(sx.min(), sy.min()) >= 0 and max(sx.max(), sy.max()) < 3399
    z = map_coordinates(dem, [sy, sx], order=1)
    dn = np.rint((z - z.min()) / 0.004)
    assert dn.max() <= 65535
    Image.fromarray(dn.astype('uint16')).save(OUT / 'dem.png')
    dy, dx = np.gradient(dn.astype(float) * 0.004)
    alt = np.deg2rad(35)
    for name, az in [('a', -125), ('b', -35)]:
        az = np.deg2rad(az)
        dot = np.sin(alt) - np.cos(alt)*(dx*np.cos(az) + dy*np.sin(az))
        light = dot / np.sqrt(1 + dx**2 + dy**2)
        Image.fromarray(np.rint(255*light.clip(0, 1)).astype('uint8')).save(
            OUT / f'hillshade_{name}.png')
    for file in sorted(OUT.glob('*.png')):
        print(file.name, file.stat().st_size, hashlib.sha256(file.read_bytes()).hexdigest())


if __name__ == '__main__':
    render(Path(sys.argv[1]))
