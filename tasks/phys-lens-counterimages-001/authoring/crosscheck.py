"""Optional cross-band review only. Never imported by the solver or the verifier."""

from pathlib import Path
import sys
import argparse
import json
from hashlib import sha256
from urllib.parse import urlsplit

from astropy.io import fits
import numpy as np

t = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(t / "solution"))
from invert import read_image, predict, layer, blur


def raw_cut(path, meta):
    f = path / Path(urlsplit(meta["url"]).path).name
    with fits.open(f, memmap=True) as hdus:
        section = hdus[0].section[4612:5636, 4275:5299].copy()
    assert sha256(section.astype(">f4").tobytes()).hexdigest() == meta["data_sha256"]
    return section.T.astype(float)


def inspect(image, points):
    p = np.rint(points).astype(int)
    x, y = p.T
    return np.column_stack(
        [1000 * blur(image, 1.3)[y, x], 1000 * layer(image, 1.25)[y, x]]
    )


def main():
    args = argparse.ArgumentParser()
    args.add_argument(
        "fits_dir",
        type=Path,
        help="F435W and F814W mosaics named as in provenance.json",
    )
    z = args.parse_args()
    fields = json.loads((t / "authoring/provenance.json").read_text())["fields"]
    g = read_image(t / "environment/assets")
    log = {}
    predict(g, log)
    ids = log["E"]["top_rows"] + 1
    candidates = log["E"]["candidates"]
    other = [raw_cut(z.fits_dir, fields[key]) for key in ("435", "814")]
    # Inspect coordinates proposed solely from F606W before opening extra bands.
    print("Columns per band: smoothed counts x1000, contrast response x1000.")
    print("Columns are ordered F435W, F606W, F814W.")
    for i in range(len(ids)):
        trial = candidates[:, i]
        if np.all(trial == trial[0]):
            continue
        print("ID", ids[i], "best, runner-up, third")
        print(
            np.column_stack(
                [trial] + [inspect(data, trial) for data in [other[0], g, other[1]]]
            ).round(3)
        )


if __name__ == "__main__":
    main()
