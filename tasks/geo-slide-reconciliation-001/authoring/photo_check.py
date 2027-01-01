import cv2
import json
from PIL import Image
import numpy as np


def photo(image):
    a = np.asarray(image.convert("RGB"), dtype=np.float32)
    brightness = a.mean(2)
    # The deposits have high albedo against a dark gridded mat.
    return brightness


def reference(images):
    names = []
    atlas = []
    for tag, m in images:
        _, _, _, x0, y0, _ = m.tag_v2[33922]
        dx, dy, _ = m.tag_v2[33550]
        box = (-x0 / dx, (y0 - 0.288) / dy, (-x0 + 1.05) / dx, (y0 + 0.288) / dy)
        piece = m.convert("RGB").crop(tuple(round(v) for v in box))
        names.append(tag)
        atlas.append(photo(piece.resize((350, 192), Image.Resampling.BOX)))
    return names, atlas


def photo_verify(frames, atlas):
    # Direct photometric registration of local contrast, without using the DSM.
    cv2.setNumThreads(1)

    def channel(a):
        im = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1.0)
        return im - cv2.GaussianBlur(im, (0, 0), 7.0)

    refs = [channel(b)[26:166, :225] for b in atlas]
    scores = []
    for scale in (0.48, 0.50, 0.52, 0.54):
        batch = []
        for a in frames:
            zone = channel(
                cv2.resize(a, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            )
            window = zone[int(30 * scale) : int(450 * scale), int(75 * scale) :]
            batch.append(
                [cv2.matchTemplate(window, t, cv2.TM_CCOEFF_NORMED).max() for t in refs]
            )
        scores.append(batch)
    return np.max(scores, axis=0)


from pathlib import Path
import sys


def check(task, images):
    assets = task / "environment/assets"
    book = json.loads((task / "authoring/crosswalk.json").read_text())
    names, maps = reference(images)
    assert len(set(names)) == len(names) == 34
    frames = [
        np.asarray(Image.open(assets / f"run_{j:02}_late.webp").convert("L"))
        for j in range(1, 13)
    ]
    result = photo_verify(frames, maps)
    for i, m in enumerate(result):
        a, b = np.argsort(-m)[:2]
        key = book[str(i + 1)]
        assert names[a] == key[4]
        print(
            "movie",
            key[0],
            "best",
            names[a],
            round(float(m[a]), 4),
            "second",
            names[b],
            round(float(m[b]), 4),
            "same suffix",
            round(float(m[names.index(key[0])]), 4),
        )


if __name__ == "__main__":
    paths = sorted(Path(sys.argv[1]).rglob("D*-ORTHO.tif"))
    check(
        Path(__file__).resolve().parents[1],
        ((p.name.split("-ORTHO")[0], Image.open(p)) for p in paths),
    )
