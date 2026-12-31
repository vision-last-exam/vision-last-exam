"""Recreate the geometry check with the withheld strip. Usage in README.md."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import av
from recover import envelope, media


def project(x, lower):
    y = np.arange(6, 96, 12) + (352 if lower else 160)
    line = np.polyfit(y, x, 1)
    return np.polyval(line, 304)


def make(src, dst):
    truth = json.loads((ROOT / "tests/gt.json").read_text())["chain"]
    index = next(i for i, row in enumerate(truth[:-1]) if row[1] == 11)
    row = truth[index]
    start = row[2][2]
    p = ROOT / "environment/assets"
    top = media(p, "A", "video")[row[0] - 1]
    bottom = media(p, "B", "video")[10, 4:6]
    # Never use the hidden band for fitting.
    x = envelope(*bottom, True)[1]
    dest = Image.new("RGB", (1236, 642), "#f6f6f3")
    draw = ImageDraw.Draw(dest)

    def title(x, y, text, n=20, bold=False, color="#202934"):
        style = "-Bold" if bold else ""
        draw.text(
            (x, y),
            text,
            fill=color,
            font=ImageFont.truetype("DejaVuSans" + style + ".ttf", n),
        )

    title(30, 17, "When the camera pauses", 29, True)
    title(
        30,
        62,
        "B11, third picture block. The moving outline across the gap distinguishes two nearly static views.",
        19,
    )
    with av.open(str(src)) as c:
        c.streams.video[0].thread_count = 1
        f = next(
            f for i, f in enumerate(c.decode(video=0)) if i == 26 * index + 2 + start
        )
        ref = f.to_ndarray(format="gray")[720:1328]
    cols = ["#107565", "#a34227", "#27394e"]
    for k, ix in enumerate((start, 3, None)):
        left = 30 + 400 * k
        if ix is not None:
            patch = np.vstack((top[ix], np.full((96, 1080), 54, dtype="u1"), bottom[0]))
        else:
            patch = ref
        # Display rows 88..519 and columns 366..741 at native resolution.
        dest.paste(Image.fromarray(patch[88:520, 366:742]), (left, 144))
        title(
            left,
            105,
            (
                "Source with missing band restored"
                if k == 2
                else f"A{row[0]} slot {ix}  /  "
                + ("recorded" if k == 0 else "alternative")
            ),
            18,
            True,
            cols[k],
        )
        if ix is None:
            title(left, 589, "Reviewer view only", 17, True, cols[k])
            continue
        u = envelope(top[ix], top[ix + 1], False)[1]
        for tracks, lower, ink in [(u, False, "#ffbc55"), (x, True, "#59e5e0")]:
            target = project(tracks, lower)
            for j, q in enumerate(tracks):
                cx = left + q - 366
                if not left + 2 <= cx <= left + 373:
                    continue
                cy = 144 + (352 if lower else 160) + 6 + 12 * j - 88
                draw.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=ink)
            draw.line(
                (
                    left + tracks[0 if lower else -1] - 366,
                    144 + (358 if lower else 250) - 88,
                    left + target - 366,
                    144 + 304 - 88,
                ),
                fill=ink,
                width=3,
            )
        gap = abs(project(x, True) - project(u, False))
        title(left, 589, f"Projected edge separation   {gap:.1f} px", 17, True, cols[k])
    dest.save(dst, optimize=True)


if __name__ == "__main__":
    import hashlib

    from build import SOURCE

    source = Path(sys.argv[1])
    assert hashlib.sha256(source.read_bytes()).hexdigest() == SOURCE
    make(source, sys.argv[2])
