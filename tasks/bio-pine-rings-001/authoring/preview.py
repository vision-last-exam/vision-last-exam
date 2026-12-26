"""Optional visual inspection: draw one expert's bands on an unmodified copy of the scan."""

import argparse
import json
from pathlib import Path
from math import dist

from PIL import Image, ImageDraw

from rebuild import ASSETS, LABELS, EXPERTS, radii


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path, help="directory outside the task")
    parser.add_argument("--annotator", choices=EXPERTS, default="M")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    bands = json.loads(Path(__file__).with_name("contours.json").read_text())[args.annotator]
    probes = json.loads((ASSETS / "probes.json").read_text())
    origin = probes["center"]
    with Image.open(ASSETS / "scan.png") as scan:
        for key in LABELS:
            image = scan.convert("RGB")
            draw = ImageDraw.Draw(image)
            point = probes["points"][key]
            inner, outer = bands[key]
            for ring, color in [(inner, "yellow"), (outer, "cyan")]:
                draw.line([tuple(p) for p in ring + ring[:1]], fill=color, width=3)
            radius = sum(radii(poly, origin, point)[0] for poly in (inner, outer)) / 2
            far = tuple(o + (o - p) * radius / dist(origin, point) for o, p in zip(origin, point))
            draw.line([tuple(point), far], fill="white", width=2)
            for (x, y), color in [(point, "red"), (origin, "white"), (far, "lime")]:
                draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=color, outline="black")
            image.save(args.output / f"{args.annotator}-{key}.png")


if __name__ == "__main__":
    main()
