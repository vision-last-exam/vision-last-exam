import json
import os
import stat
from decimal import Decimal
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

tests = Path(__file__).resolve().parent
wd = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
logs = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))


def fields(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate field")
        result[k] = v
    return result


def invalid(_):
    raise ValueError("nonfinite")


def read_prediction():
    # Read only a regular submission in the shared workspace.
    path = wd / "answer.json"
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("regular file expected")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError("regular file expected")
        src = f.read(8388609)
    if len(src) > 8388608:
        raise ValueError("too large")
    return json.loads(
        src.decode("utf8"),
        object_pairs_hook=fields,
        parse_constant=invalid,
        parse_float=Decimal,
    )


def score(pred, gt):
    if type(pred) is not dict or pred.keys() != {"labels"}:
        raise ValueError("expected labels only")
    text = pred["labels"]
    if type(text) is not str or len(text) != gt["cells"] * 2:
        raise ValueError("wrong type or length")
    # Reject embedded whitespace even though fromhex skips it.
    labels = np.frombuffer(bytes.fromhex(text), dtype=np.uint8)
    if (
        len(labels) != gt["cells"]
        or labels.min() != 1
        or labels.max() != gt["trees"]
        or len(np.unique(labels)) != gt["trees"]
    ):
        raise ValueError("expected all and only the allowed labels")
    return measure(labels, gt)


def read_mask(key, length):
    img = cv2.imread(str(tests / "gt_masks" / (key + ".png")), cv2.IMREAD_UNCHANGED)
    return img.ravel()[:length]


def measure(labels, gt):
    n = gt["trees"]
    counts = read_mask("counts", gt["cells"])
    truth = read_mask("trees", gt["returns"])
    # Restore raw return multiplicity, including all owners of mixed voxels.
    index = (truth.astype(np.int32) - 1) * n + np.repeat(labels, counts) - 1
    overlap = np.bincount(index, minlength=n * n).reshape(n, n)
    union = overlap.sum(axis=0) + overlap.sum(axis=1, keepdims=True) - overlap
    admissible = 2 * overlap >= union
    row, col = linear_sum_assignment(admissible.astype(int), maximize=True)
    matched = int(admissible[row, col].sum())
    best = (overlap / union).max(axis=1)
    return 100 * matched >= 95 * n, {
        "matched_trees": matched,
        "reference_trees": n,
        "required_trees": (95 * n + 99) // 100,
        "median_best_iou": round(float(np.median(best)), 6),
        "lowest_best_iou": round(float(best.min()), 6),
        "trees_below_0.25_iou": int((best < 0.25).sum()),
    }


def main():
    logs.mkdir(parents=True, exist_ok=True)
    truth = json.loads((tests / "gt.json").read_text(), parse_float=Decimal)
    try:
        obj = read_prediction()
        ok, metrics = score(obj, truth)
    except (
        ArithmeticError,
        ValueError,
        TypeError,
        OSError,
        RecursionError,
        MemoryError,
    ) as exc:
        ok, metrics = False, {"error": type(exc).__name__}
    result = {"reward": int(ok), "metrics": metrics}
    (logs / "report.json").write_text(
        json.dumps(result, allow_nan=False, indent=2) + "\n"
    )
    (logs / "reward.txt").write_text(str(int(ok)) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
