"""Quantify what word recurrence alone and naive dark-horizontals recover."""

from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import minimum_filter1d
import json, sys

base = Path(__file__).resolve().parent


def audit(root):
    ref = base if (base / "source_index.json").is_file() else root.parent
    sol = ref.parent / "solution" if ref == base else ref
    index = json.loads((ref / "source_index.json").read_text())
    strokes = json.loads((sol / "readings.json").read_text())
    print(
        "page: lines, containing strike, repeated long tokens (ignoring strokes), returns"
    )
    for i in index:
        print(
            i["page"],
            *(i[k] for k in ("lines", "marked", "plain_repetitions", "returns")),
        )
    print(
        "TOTAL",
        *(
            sum(i[k] for i in index)
            for k in ("lines", "marked", "plain_repetitions", "returns")
        ),
    )
    hit = {(5, 37), (15, 1), (16, 13), (16, 23), (19, 13), (19, 10)}
    # Favor this baseline heavily by supplying the exact band of every marked line.
    for thresh in [108, 128, 148, 168]:
        counts = np.zeros((2, 4), int)
        for p in range(1, 23):
            rows = [r for r in strokes if r["page"] == p]
            if not rows:
                continue
            if thresh == 108:
                image = Image.open(root / f"page{p:02}.webp").convert("L")
                for row in rows:
                    row["crop"] = np.asarray(image.crop(tuple(row["box"])))
            for row in rows:
                ink = (row["crop"] < thresh).astype("i")
                for k, n in enumerate([24, 36, 48, 60]):
                    flag = minimum_filter1d(ink, n, axis=1, mode="constant").any()
                    if flag:
                        counts[int((p, row["line"]) in hit), k] += 1
        print(
            "Ink lighter bound",
            thresh,
            "length 24/36/48/60, true and false lines",
            counts[1],
            counts[0],
        )


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
