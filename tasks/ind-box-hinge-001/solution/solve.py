"""Read the sanding tags, reconstruct the joins and replay the turns.

The sanding labels are read from pixels. Turn directions and tool positions
are transcribed from the supplied view. See authoring/README.md for the corresponding frames.
"""

import json
import sys
from pathlib import Path


def rotate(pose, cycle):
    """Each face in cycle goes to the next position. Other faces stay fixed."""
    result = pose.copy()
    for a, b in zip(cycle, cycle[1:] + cycle[:1]):
        result[b] = pose[a]
    return result


# N and S are far from and near the camera. U and D are above and below.
AWAY = "UNDS"  # tilt top away from camera
TOWARD = "USDN"  # tilt top toward camera
CLOCKWISE = "NESW"  # as seen from overhead
COUNTER = "NWSE"


def reconstruct(labels, lid_turn=COUNTER, mallet_turn=CLOCKWISE):
    # Stack bottom to top in order of deposits after sanding. Set aside the
    # square base. Two arms attach to opposite ends of the first crosspiece.
    stack = list(labels)
    base = stack.pop()
    first_arm = stack.pop()
    crosspiece = stack.pop()
    second_arm = stack.pop()
    closing = stack.pop()

    # After the tap and turn the first arm faces the viewer, the second
    # faces the worker. The last loose wall closes the gap from above.
    closed = dict(U=closing, D=crosspiece, N=second_arm, S=first_arm, W=base, E="lid")
    # At the next turn, the near face comes up and the top moves left.
    start = rotate(rotate(closed, "SUW"), "DEN")
    assert start["S"] == base and start["N"] == "lid"
    fit = rotate(start, AWAY)
    # The base turns away through the vertical position, left/right preserved.
    upright = rotate(rotate(fit, AWAY), AWAY)
    taped = rotate(upright, lid_turn)
    # Watch the black strips as the lid tips toward us.
    assembly = rotate(taped, TOWARD)
    wiped = rotate(assembly, AWAY)
    teardown = rotate(wiped, TOWARD)
    assert assembly["S"] == teardown["S"] == "lid"

    # The base comes up. A second yaw happens between bouts of hammering.
    first = rotate(teardown, TOWARD)
    second = rotate(first, mallet_turn)
    assert first["U"] == second["U"] == base
    # The near wall becomes the left jamb. The right wall rises to the top.
    standing = rotate(rotate(second, "SWD"), "EUN")

    def read(pose, positions):
        return "".join(pose[slot] for slot in positions)

    return {
        "walls": read(standing, "UEDW"),
        "hinge": read(assembly, "UE"),
    }


def sanding_labels(path):
    import cv2 as cv
    import numpy as np

    cap = cv.VideoCapture(str(path))
    alphabet = cv.imread(
        str(Path(__file__).with_name("glyphs.png")), cv.IMREAD_GRAYSCALE
    )
    letters = []
    for n in [100, 256, 402, 608, 824]:
        cap.set(cv.CAP_PROP_POS_FRAMES, n)
        ok, image = cap.read()
        assert ok
        patch = cv.cvtColor(image[:38, 410:462], cv.COLOR_BGR2GRAY)
        scores = [
            cv.matchTemplate(patch, g, cv.TM_CCOEFF_NORMED).max()
            for g in np.hsplit(alphabet, 5)
        ]
        assert max(scores) > 0.85
        letters.append("ABCDE"[int(np.argmax(scores))])
    cap.release()
    assert len(set(letters)) == 5
    return letters


if __name__ == "__main__":
    workspace = Path(sys.argv[1])
    answer = reconstruct(sanding_labels(workspace / "input.mp4"))
    (workspace / "answer.json").write_text(json.dumps(answer) + "\n", encoding="utf-8")
