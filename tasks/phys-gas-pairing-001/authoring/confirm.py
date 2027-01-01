"""Re-identify each asset separately against the archive, before consulting the shuffle."""

import sys, json, io
from pathlib import Path
from PIL import Image
import numpy as np
import fitz


def recover(d, task):
    marks = json.loads((task / "authoring/plates.json").read_text())
    assets = task / "environment/assets"

    def thumb(im):
        return np.asarray(
            im.convert("RGB").resize((160, 88), Image.Resampling.BOX), float
        )

    def views(prefix):
        return np.stack(
            [thumb(Image.open(f)) for f in sorted(assets.glob(prefix + "*"))]
        )

    C = views("C")
    traces = []
    pvs = []
    for f in sorted(assets.glob("P*.png")):
        im = Image.open(f)
        assert im.size == (454, 406)
        traces.append(thumb(im.crop((0, 0, 454, 198))))
        pvs.append(thumb(im.crop((3, 208, 451, 406))))
    matrices = [[], [], []]
    known = []
    with fitz.open(d / "atlas_ALMA_data_products_260603.pdf") as doc:
        for p in doc:
            lines = p.get_text("words")
            labels = [
                x[4][6:]
                for x in lines
                if x[4].startswith("CAVITY") and x[4][6:].isdecimal()
            ]
            if len(labels) != 1 or marks[labels[0]]["status"] != "Detection":
                continue
            k = labels[0]
            known.append(k)
            pix = fitz.Pixmap(doc, p.get_images()[0][0])
            assert pix.n == 3
            a = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            x0, x1, left, top, right, bottom = marks[k]["boxes"]
            # Compare broader source crops to the emitted views, using a different sampler.
            u = (x0 + x1) // 2
            v = a.crop((u - 223, 1142, u + 2899, 2000))
            if x1 + 2677 < u + 2899:
                v.paste("white", (x1 + 2677 - u + 223, 0, v.width, v.height))
            patches = [
                v,
                a.crop((left - 1092, top + 2, left - 182, bottom - 2)),
                a.crop((left + 2, top + 2, right - 2, bottom - 2)),
            ]
            for target, patch, M in zip((C, traces, pvs), patches, matrices):
                delta = np.abs(np.asarray(target) - thumb(patch))
                if target is C:
                    # Omit the strips where the original velocity keys had been printed.
                    delta = delta[:, np.r_[11:27, 40:55, 68:83]]
                M.append(np.mean(delta, axis=(1, 2, 3)))
    assert len(known) == len(set(known)) == 33
    associations = []
    for kind, M in zip(("channels", "spectra", "slits"), matrices):
        scores = np.array(M).T
        idx = scores.argmin(1)
        best, second = np.sort(scores)[:, :2].T
        print(
            kind, "n", len(idx), "worst", best.max(), "min_margin", min(second - best)
        )
        assert sorted(idx) == list(range(33)) and min(second - best) > 0
        associations.append([known[i] for i in idx])
    c, s, b = associations
    assert s == b
    inferred = [s.index(k) + 1 for k in c]
    assert inferred == json.loads((task / "tests/gt.json").read_text())["partners"]
    assert {"C": c, "P": s} == json.loads((task / "authoring/sources.json").read_text())
    print("Archive pairs", inferred)


if __name__ == "__main__":
    recover(Path(sys.argv[1]), Path(__file__).resolve().parents[1])
