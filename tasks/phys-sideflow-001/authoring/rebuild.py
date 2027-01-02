"""Audit assets, axial reference and transfer against the original M4 scanner files."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.optimize import least_squares
from scipy.special import expit

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
sys.path.insert(0, str(TASK / "solution"))
from compute import fit

DX, DZ = 0.34375, 0.375
Z, X = np.ogrid[36:78, 120:184]
ROWS = slice(230, 310)


class Scanner:
    def __init__(self, path):
        self.root = path
        self.zip = None if path.is_dir() else ZipFile(path)
        self.items = (self.zip.namelist() if self.zip else
                      [p.relative_to(path).as_posix() for p in path.rglob("*")])
        self.checks = {}

    def load(self, venc, component):
        # M4 only. The scanner XML records the actual range. A magnitude filename
        # carries a different proposed range and is not a velocity calibration.
        prefix = f"4D_flow_MRI/M4_printed_16/4dflow_{venc}venc"
        key = "0.75iso" if component == "mag" else "_" + component.lower() + "_"
        names = [n for n in self.items if n.lower().startswith(prefix.lower())
                 and key in n.lower() and n.endswith(".REC")]
        name, = names
        def source(n):
            return self.zip.open(n) if self.zip else (self.root / n).open("rb")
        xml_name = name[:-3] + "xml"
        with source(xml_name) as f:
            data = f.read()
        xml = data.decode("utf-8-sig")
        records = re.findall(r"<Image_Info>(.*?)</Image_Info>", xml, flags=re.S)
        def fields(i):
            return dict(re.findall(r'Name="([^"]+)"[^>]*>([^<]+)', records[i]))
        mag = component == "mag"
        count = 214 if mag else 2140
        assert len(records) == (4280 if mag else 2140)
        for i in range(count):
            r = fields(i)
            j = i//2 if mag else i
            assert int(r["Index"]) == i and int(r["Phase"]) == j//107 + 1
            assert int(r["Slice"]) == (j+53)%107 + 1
            assert float(r["Trigger Time"]) == 40 * (j//107)
            assert np.allclose(list(map(float, r["Pixel Spacing"].split())), [DX, DX])
            assert float(r["Slice Thickness"]) + float(r["Slice Gap"]) == DZ
            if mag:
                assert r["Sequence"] == ("FFE" if i%2 else "PCA")
            else:
                assert float(r["Rescale Intercept"]) == -venc
                assert abs(4095*float(r["Rescale Slope"]) - 2*venc) < 0.0001
        with source(name) as f:
            block = f.read(count * 320 * 320 * 2)
        fingerprint = dict(bytes_read=len(block), sha256=hashlib.sha256(block).hexdigest(),
                           xml_sha256=hashlib.sha256(data).hexdigest())
        self.checks[name] = fingerprint
        raw = np.frombuffer(block, dtype="<u2").reshape(count, 320, 320)
        if mag:
            raw = raw[1::2]
        # Reorder by the XML slice number, then form transverse sections.
        order = (np.arange(36, 78)-53) % 107
        slabs = raw.reshape(-1, 107, 320, 320)[:, order, :, 120:184]
        return slabs.transpose(0, 2, 1, 3)


def wall(volume):
    """Fit the high-VENC magnitude alone to find the tube in each axial section."""
    filtered = gaussian_filter(volume.astype("f"), (1, 1, 1))
    fits = []
    for k in filtered[228:316]:
        weighted = k*np.exp(-((Z-56)/15)**2 - ((X-149)/19)**2)
        z, x = np.unravel_index(weighted.argmax(), weighted.shape)
        z, x = z+36, x+120
        for _ in range(4):
            near = np.hypot((Z-z)*DZ, (X-x)*DX) < 3.6
            w = np.clip(k-115, 0, 200)*near
            z, x = (w*Z).sum()/w.sum(), (w*X).sum()/w.sum()

        def residual(params):
            cz, cx, radius, scale, base = params
            r = np.hypot((Z-cz)*DZ, (X-cx)*DX)
            predicted = scale*expit((radius-r)/0.22) + base
            return ((predicted-k)*(r < 4)).ravel()

        params = least_squares(residual, [z, x, 2.5, 250, 45],
                               loss="soft_l1", f_scale=20, max_nfev=35).x
        fits.append(params[:3])
    return np.asarray(fits).T


def axial(m, raw):
    z, x, radius = wall(m)
    dist = np.hypot((Z-z[:, None, None])*DZ, (X-x[:, None, None])*DX)
    y = np.arange(228, 316)
    u = ((raw.astype("f")/2047.5-1)*50)[:, y]
    results = []
    for extra in [0.0, 0.1875, 0.375, 0.5625]:
        mask = dist < (radius + extra)[:, None, None]
        rates = (u*mask).sum((2, 3))*0.01*DZ*DX
        for lo, hi in [(240, 300), (228, 239), (301, 315)]:
            median = np.median(rates[:, (y >= lo) & (y <= hi)], axis=1)
            trace = median*4.2/median.mean()
            if extra == 0.375 and lo == 240:
                locked = trace.copy()
                rate = float(median.mean())
            results.append((extra, lo, hi, trace))
    checks = [dict(pad_mm=e, y_first=lo, y_last=hi,
                   rms_ml_s=float(np.sqrt(np.mean((t-locked)**2))),
                   max_abs_ml_s=float(abs(t-locked).max())) for e,lo,hi,t in results]
    return locked.astype(float), rate, checks


def mosaic(v):
    return v.reshape(8, 10, 42, 64).transpose(0, 2, 1, 3).reshape(336, 640)


def rebuild(scanner, assets, include_transfer=True):
    m = scanner.load(5, "mag")[0, ROWS]
    side = scanner.load(5, "AP")[:, ROWS]
    raw_images = {"anatomy.png": m, **{f"side{i:02}.png": g for i,g in enumerate(side)}}
    for n, t in raw_images.items():
        assert np.array_equal(mosaic(t), np.asarray(Image.open(assets/n))), n
    m_ref = scanner.load(50, "mag")[0]
    q, rate, checks = axial(m_ref, scanner.load(50, "FH"))
    result = dict(source_sha256=scanner.checks, input_images=len(raw_images),
                  unscaled_mean_ml_s=rate, axial_checks=checks)
    if include_transfer:
        side_ref = scanner.load(50, "AP")[:, ROWS]
        proxy = fit(m_ref[ROWS], side_ref, venc=50)
        result["transfer"] = dict(same_trigger_rmse=float(np.mean((proxy-q)**2)**.5),
                                  estimate_ml_s=proxy.tolist())
    return q, result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="4D_flow_MRI.zip or its extraction directory")
    args = parser.parse_args()
    ref, report = rebuild(Scanner(args.original), TASK/"environment"/"assets")
    target = json.loads((TASK/"tests"/"gt.json").read_text())["flow_ml_s"]
    np.testing.assert_allclose(ref, target, atol=1e-5, rtol=0)
    previous = json.loads((HERE/"calibration.json").read_text())
    assert report["source_sha256"] == previous["source_sha256"]
    print(json.dumps(report, indent=2))
