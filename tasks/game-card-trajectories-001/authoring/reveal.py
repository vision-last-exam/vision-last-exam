"""Render the withheld evidence from the original archive for independent inspection."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import av
from PIL import Image, ImageDraw
from export import HERE, order, rearrange


def main(sources, out):
    out.mkdir(exist_ok=True, parents=True)
    obs = json.loads((HERE / "observations.json").read_text())
    expected = {
        row["id"]: row["sha256"]
        for row in json.loads((HERE / "source_ranges.json").read_text())
    }
    truth = {}
    for name, (code, (_, end, *_)) in order().items():
        face, opening, reveal, final = obs[code]
        assert max(face) <= end < min(reveal)
        assert sorted(opening.split()) == sorted(final.split())
        truth[name] = dict(cards=final.split(), order=rearrange(name)[1])
        path = sources / f"video_{code}.mp4"
        assert sha256(path.read_bytes()).hexdigest() == expected[code]
        # Keep the whole view and several frames around every display.
        klist = [t + d for t in face + reveal for d in (-3, 0, 3)]
        sheet = Image.new("RGB", (3 * 640, 8 * 384))
        draw = ImageDraw.Draw(sheet)
        found = set()
        with av.open(str(path)) as video:
            video.streams.video[0].thread_count = 1
            for j, f in enumerate(video.decode(video=0)):
                if j > max(klist):
                    break
                if j not in klist:
                    continue
                row, col = divmod(klist.index(j), 3)
                x, y = 640 * col, 384 * row
                label = "Opening" if row < 4 else "Withheld"
                draw.text(
                    (x + 4, y + 3),
                    f"{name} {label} slot {1 + row % 4}  source frame {j}",
                )
                sheet.paste(
                    f.to_image().resize((640, 360), Image.Resampling.LANCZOS),
                    (x, y + 24),
                )
                found.add(j)
        assert found == set(klist)
        sheet.save(out / f"{name}.png")
    assert truth == json.loads((HERE.parent / "tests/gt.json").read_text())


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
