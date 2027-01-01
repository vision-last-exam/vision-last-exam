"""A visual fieldbook solution and inventory check."""

from collections import Counter
import csv
import json
from pathlib import Path
import sys

from PIL import Image

# Worked attributions from the object plates. This list is not a classifier.
evidence = [
    [
        "D",
        "Vertical teeth crossed by an irregular fracture at a projecting face margin.",
    ],
    ["D", "Rounded broken lip with a rough recessed interior."],
    ["I", "Round opening between a ridged bar and parallel punched strips."],
    ["F", "Paired lugs, one containing a red-brown deposit."],
    ["C", "Worn dark strip with fine crossing cuts beside a projecting gilded border."],
    ["B", "Pinched silver reverse loop with a smooth lower lip."],
    [
        "I",
        "Punched oblique strips touching a line of large ring stamps. Continue the edge of field 03.",
    ],
    [
        "D",
        "Percussion fracture viewed along the cut edge, with a curved rim receding into blur.",
    ],
    ["I", "Compact side eye beside a raised strip."],
    ["E", "Broken lug at center of a broad reverse, crossed by parallel scratches."],
    ["D", "Round aperture with a brightly rounded upper edge on a heavy projection."],
    [
        "B",
        "Small lateral opening below a hem that rises at its left end and bears vertical grooves.",
    ],
    ["G", "Lug in profile narrowed against the curve of the back of the head."],
    ["A", "Two feet enclosing a broad opening under diagonal hem incisions."],
    ["D", "Rounded chin with a convex tip below a projecting ridge."],
    ["F", "Ribbed neck above large circles, bordered by coppery corrosion."],
    ["H", "Continuous arched outer ring with crescent cuts on the band."],
    ["C", "Strongly corroded reverse edge, a narrow rib at a perforation."],
    [
        "G",
        "Two separated feet, with a sharp point and a fine wavy band below the skirt.",
    ],
    [
        "G",
        "Angled flutes containing partly overlapping marks. The hem continues into 19.",
    ],
    [
        "H",
        "Rounded central boss flanked by rays and a separately curved decorated arch.",
    ],
    ["H", "Double mounting, an eye with the second lug visible in depth."],
    [
        "E",
        "Tight field of open C stamps between diverging borders and a row of small notches.",
    ],
]


def audit(d):
    limits = {
        r["object"]: int(r["fields"])
        for r in csv.DictReader((d / "inventory.csv").open())
    }
    for i, (plate, reading) in enumerate(evidence, 1):
        views = sorted(d.glob(plate + "*"))
        assert views
        with Image.open(d / f"field{i:02}.webp") as field:
            print(i, plate, reading, field.size)
        for v in views:
            with Image.open(v) as im:
                im.verify()
    labels = "".join(a for a, b in evidence)
    assert Counter(labels) == limits
    return {"objects": labels}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    result = json.dumps(audit(root))
    print(result)
    if "--write" in sys.argv:
        (root / "answer.json").write_text(result + "\n")
