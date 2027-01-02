"""Check the film digest, cyclic order and sensitivity to different turns."""

from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
ref = runpy.run_path(str(ROOT / "solution/solve.py"))


def replay(tags):
    # Independently keep the cycle of four walls. Follow the three joints,
    # then read positions as seen in the second recording.
    closing, far_arm, bridge, near_arm, base = tags
    assert base not in {closing, far_arm, bridge, near_arm}
    top, right, bottom, left = near_arm, bridge, far_arm, closing
    # With the base underneath the east and west walls have stayed put.
    far, east, near, west = bottom, right, top, left
    # The near tab went to the right as the lid was fitted.
    far, east, near, west = east, near, west, far
    hinge = far + east
    # The hinge wall faces the camera, then the right wall sweeps forward.
    far, near = near, far
    far, east, near, west = west, far, east, near
    # Lift the right end. The near wall becomes the left jamb.
    return dict(walls=east + far + west + near, hinge=hinge)


def check():
    media = ROOT / "environment/assets/input.mp4"
    assert (
        sha256(media.read_bytes()).hexdigest()
        == "75306158d0df06090a2e217f5481b18eb03f353aa9fb42c4ca5fd6c00a17c713"
    )
    expected = json.loads((ROOT / "tests/gt.json").read_text())
    tags = "".join(ref["sanding_labels"](media))
    assert tags == "ABCED"
    assert replay(tags) == expected
    results = set()
    for p in permutations(tags):
        v = replay(p)
        assert v == ref["reconstruct"](p)
        results.add(tuple(sorted(v.items())))
    assert len(results) == 120
    print("Unique responses across relabelings", len(results))
    for label, order, kw in [
        ("Exchange the two arms", tags[0] + tags[3] + tags[2] + tags[1] + tags[4], {}),
        (
            "Exchange the two crosspieces",
            tags[2] + tags[1] + tags[0] + tags[3] + tags[4],
            {},
        ),
        ("Leave the frame still during lid fitting", tags, dict(lid_turn="")),
        ("Omit turn between hammering bouts", tags, dict(mallet_turn="")),
    ]:
        trial = ref["reconstruct"](order, **kw)
        assert trial != expected
        print(label, trial)


if __name__ == "__main__":
    check()
