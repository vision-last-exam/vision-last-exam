"""Re-extract three ALMA CO-CAVITY products per secure detection."""

import hashlib, json, sys, io
from pathlib import Path
import fitz
from PIL import Image
import numpy as np

"""Erase velocity numerals inside existing caption boxes. No replacement of underlying sky data."""
import numpy as np
from PIL import Image
from scipy.ndimage import label, find_objects


def erase(im, rect):
    x0, x1 = rect[:2]
    im = im.copy()
    ytop = 1100
    f = np.min(np.asarray(im)[ytop:2020], axis=2) > 235
    cc, count = label(f, structure=np.ones((3, 3)))
    sizes = np.bincount(cc.ravel())
    results = []
    for k, box in enumerate(find_objects(cc), 1):
        yr, xr = box
        y, x = yr.start, xr.start
        h, w = yr.stop - y, xr.stop - x
        if not (85 <= w <= 315 and 20 <= h <= 95 and sizes[k] > 0.45 * w * h):
            continue
        c = round((x + w - x1) / 445.88)
        i = round((y - 50) / 270)
        if (
            0 <= c <= 6
            and 0 <= i <= 2
            and abs(x + w - x1 - c * 445.88) < 56
            and abs(y - i * 270 - 62) < 98
        ):
            im.paste("white", (x, ytop + y, x + w, ytop + y + h))
            results.append(i * 7 + c)
    assert sorted(results) == list(range(21))
    return im


def extract(im, rect):
    im = erase(im, rect)
    x0, x1, left, top, right, bottom = rect
    xmid = (x0 + x1) // 2
    canvas = Image.new("RGB", (3122, 858), "white")
    # Native panels are on a 445.9 px pitch. Preserve their relative-velocity captions.
    lo = max(0, xmid - 223)
    hi = min(x1 + 2677, im.width)
    canvas.paste(im.crop((lo, 1142, hi, 2000)), (lo - xmid + 223, 0))
    a = canvas.resize((1043, 288), Image.Resampling.LANCZOS)
    cut = im.crop((left + 3, top + 3, right - 3, bottom - 3)).resize(
        (448, 198), Image.Resampling.LANCZOS
    )
    trace = im.crop((left - 1091, top + 3, left - 183, bottom - 3)).resize(
        (454, 198), Image.Resampling.LANCZOS
    )
    b = Image.new("RGB", (454, 406), "white")
    b.paste(trace, (0, 0))
    b.paste(cut, (3, 208))
    return a, b


def main(root, out, cache=False):
    config = json.loads(Path(__file__).with_name("plates.json").read_text())
    keys = [k for k, v in config.items() if v["status"] == "Detection"]
    assert len(keys) == 33 and len(config) == 41

    def keyed(s):
        return sorted(
            keys, key=lambda k: hashlib.sha256((s + ":" + k).encode()).digest()
        )

    first, second = keyed("channel-anonymous"), keyed("slit-anonymous")
    assets = out / "assets"
    assets.mkdir(parents=True)

    def emit(k, img):
        a, b = extract(img, config[k]["boxes"])
        a.save(assets / f"C{first.index(k) + 1:02}.webp", quality=93, method=5)
        b.save(assets / f"P{second.index(k) + 1:02}.png")

    if cache:
        for i, k in enumerate(config, 1):
            if k in first:
                emit(k, Image.open(root / f"{i:02d}.png").convert("RGB"))
    else:
        with fitz.open(root / "atlas_ALMA_data_products_260603.pdf") as doc:
            pages = {
                page.get_text().strip(): page.number
                for page in doc
                if page.get_text().strip().startswith("CAVITY")
            }
            assert set("CAVITY" + k for k in config) <= set(pages)
            for k in first:
                p = doc[pages["CAVITY" + k]]
                (obj,) = p.get_images()
                im = Image.open(io.BytesIO(doc.extract_image(obj[0])["image"])).convert(
                    "RGB"
                )
                emit(k, im)
    gt = [second.index(k) + 1 for k in first]
    (out / "gt.json").write_text(json.dumps({"partners": gt}, indent=1) + "\n")
    (out / "sources.json").write_text(
        json.dumps({"C": first, "P": second}, indent=1) + "\n"
    )
    print(gt, sum(f.stat().st_size for f in assets.iterdir()))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
