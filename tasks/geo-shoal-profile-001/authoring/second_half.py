"""Apply the unchanged profile solver to contiguous parts of the deposited video."""
import json
from pathlib import Path
import sys

import numpy as np

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "solution"))
from compute import frames, solve
from rebuild import verify


def report(source):
    clip = verify(source, "Video_Duck.mat", "c3a1ca8f653cfb25dbde68e0354b9fae")
    stack = np.rint(clip["TimeStack"].transpose(2, 0, 1).astype("f"))
    assert np.array_equal(stack[:1024], frames(TASK / "environment/assets"))
    key = json.loads((TASK / "tests/gt.json").read_text())
    output = {}
    for start, end in [(0, 1024), (1024, 2048), (0, 2048)]:
        error = solve(stack[start:end]) - np.array(key["depth_m"])
        output[f"{start}:{end}"] = dict(
            rms_m=float(np.sqrt(np.mean(error ** 2))),
            bias_m=float(np.mean(error)),
            within_30cm=int((np.abs(error) <= 0.30).sum()))
    return output


if __name__ == "__main__":
    print(json.dumps(report(Path(sys.argv[1])), indent=2))
