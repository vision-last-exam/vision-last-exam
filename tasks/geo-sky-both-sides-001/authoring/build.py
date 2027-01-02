#!/usr/bin/env python3
"""Rebuild the assets and key of geo-sky-both-sides-001.  usage: build.py <work dir for downloads> <task dir>

Needs numpy, pillow, rasterio, pyproj and network access. Selection rule in README.md; nothing is chosen by hand.
"""
import io, json, sys, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, rasterio
from PIL import Image, ImageDraw
from pyproj import Transformer
from rasterio.windows import Window

LON, LAT = -105.1786, 39.7424                      # SRRL camera site
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/"
SKY = "https://midcdmz.nlr.gov/tsi/SRRLASI/{y}/{d}.zip"
MONTHS, YEARS = {"05", "06", "07", "08", "09"}, range(2018, 2027)
SEED, CROP_KM, RULE_KM = 20270102, 24, 16

def get(url, data=None, headers=None, tries=4):
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, data, headers or {}), timeout=90).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: raise
            time.sleep(5 * (k + 1))
        except OSError:
            time.sleep(5 * (k + 1))
    raise OSError(url)

class Remote(io.RawIOBase):
    def __init__(s, url):
        s.u, s.p = url, 0
        s.n = int(urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60).headers["Content-Length"])
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = [0, s.p, s.n][w] + o; return s.p
    def readinto(s, b):
        if s.p >= s.n: return 0
        d = get(s.u, headers={"Range": f"bytes={s.p}-{min(s.n, s.p + len(b)) - 1}"}); b[:len(d)] = d; s.p += len(d); return len(d)

def passes():
    out = {}
    for y in YEARS:
        q = {"collections": ["landsat-c2-l2"], "intersects": {"type": "Point", "coordinates": [LON, LAT]}, "datetime": f"{y}-05-01T00:00:00Z/{y}-09-30T23:59:59Z", "limit": 250}
        for f in json.loads(get(STAC + "search", json.dumps(q).encode(), {"Content-Type": "application/json"}))["features"]:
            p = f["properties"]
            if p["platform"] in ("landsat-8", "landsat-9"):
                d = p["datetime"][:10].replace("-", "")
                out.setdefault(d, []).append((f["id"], p["datetime"]))
    return {d: sorted(v) for d, v in out.items()}

def window(href, km, tok, fill):
    for k in range(3):
        try:
            return read(href, km, tok, fill)
        except rasterio.errors.RasterioError:
            time.sleep(4 * (k + 1))
    raise OSError(href)

def read(href, km, tok, fill):
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_NON_CACHED="/vsicurl/"), rasterio.open(href + "?" + tok) as r:
        x, y = Transformer.from_crs(4326, r.crs, always_xy=True).transform(LON, LAT); row, col = r.index(x, y); n = int(km * 1000 / 30)
        return r.read(1, window=Window(col - n // 2, row - n // 2, n, n), boundless=True, fill_value=fill)

def rule_any(scenes, tok):
    """First overlapping scene of that pass (by id) whose files can be read."""
    for s in scenes:
        try:
            return s, rule(s[0], tok)
        except OSError:
            pass
    return scenes[0], (0., 0., 0.)

def rule(item, tok):
    """Local cover from the Landsat product: (valid, cloud flag share, share of pixels brighter than 0.4 in the red band)."""
    it = json.loads(get(STAC + "collections/landsat-c2-l2/items/" + item))["assets"]
    q = window(it["qa_pixel"]["href"], RULE_KM, tok, 1); v = (q & 1) == 0; c = ((q >> 3) & 1) | ((q >> 1) & 1)
    full = float((window(it["qa_pixel"]["href"], CROP_KM + 1, tok, 1) & 1 == 0).mean())      # no swath edge in the picture
    red = window(it["red"]["href"], RULE_KM, tok, 0) * 2.75e-5 - .2
    return full, float(c[v].mean()) if v.any() else 0., float((red > .4).mean())

def main():
    work, task = Path(sys.argv[1]), Path(sys.argv[2]); work.mkdir(parents=True, exist_ok=True); assets = task / "environment/assets"
    tok = lambda: json.loads(get("https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2"))["token"]
    P = passes(); t = tok(); meta = {}
    with ThreadPoolExecutor(6) as ex:
        for d, r in zip(list(P), ex.map(lambda d: rule_any(P[d], t), P)): P[d], meta[d] = r
    days = [d for d in sorted(P) if meta[d][0] == 1.0 and .25 < meta[d][1] < .8 and .1 < meta[d][2] < .8]; kept = []
    for d in days:
        f = work / f"{d}_1040.jpg"
        if not f.exists():
            try:
                z = zipfile.ZipFile(io.BufferedReader(Remote(SKY.format(y=d[:4], d=d)), 1 << 18)); n = [n for n in z.namelist() if f"{d}1040" in n and n.endswith("_11.jpg")]
            except urllib.error.HTTPError:
                n = []
            if not n: continue
            f.write_bytes(z.read(n[0])); time.sleep(.7)
        kept.append(d)
    print(len(P), "passes,", len(days), "meet the cloud rule,", len(kept), "have a sky photo")
    rng = np.random.default_rng(SEED); sky = rng.permutation(len(kept)); sat = rng.permutation(len(kept)); key = {}; src = []; t = tok()
    for i, d in enumerate(kept):
        a, b = f"sky_{sky[i] + 1:02d}", f"sat_{sat[i] + 1:02d}"; key[a] = b; src.append({"date": d, "sky": a, "sat": b, "landsat": P[d][0], "landsat_time": P[d][1], "rule": [round(x, 3) for x in meta[d]]})
        im = Image.open(work / f"{d}_1040.jpg").convert("RGB"); m = Image.new("L", im.size, 0); ImageDraw.Draw(m).ellipse((22, 22, im.width - 22, im.height - 22), fill=255)
        o = Image.new("RGB", im.size); o.paste(im, (0, 0), m); o.resize((1200, 1200), Image.LANCZOS).save(assets / f"{a}.jpg", quality=88)
        it = json.loads(get(STAC + "collections/landsat-c2-l2/items/" + P[d][0]))["assets"]
        x = np.stack([window(it[k]["href"], CROP_KM, t, 0) for k in ("red", "green", "blue")], -1) * 2.75e-5 - .2
        Image.fromarray((np.clip(x / .85, 0, 1) ** .6 * 255).astype(np.uint8)).save(assets / f"{b}.jpg", quality=88)
    json.dump({"matches": dict(sorted(key.items()))}, open(task / "tests/gt.json", "w"), indent=1); json.dump(src, open(task / "authoring/sources.json", "w"), indent=1)

main()
