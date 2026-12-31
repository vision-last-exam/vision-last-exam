"""Render the proposed registration using only the released JPEG and placement.json."""

import hashlib
import json
from pathlib import Path

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
PHOTO = HERE.parent / "environment/assets/observation.jpg"
SHA = "09ce96cfdec3f7803a33eba288fc1e694908d98b1a52d0c0521478a08ba84bc9"
BG = (48, 34, 21)
GOLD = (93, 206, 255)
CYAN = (200, 220, 88)
WHITE = (243, 247, 249)
OFFSET = np.array([1030, 198])
SIZE = (1700, 500)


def save(name, array):
    if not cv.imwrite(str(HERE / name), array):
        raise OSError(name)


def label(image, text, pos, color=WHITE):
    cv.putText(image, text, tuple(map(int, pos)), cv.FONT_HERSHEY_SIMPLEX,
               0.76, color, 2, cv.LINE_AA)


def tag(image, i, pos):
    pos = np.asarray(pos, int)
    cv.circle(image, tuple(pos), 21, BG, -1)
    label(image, f"{i:02}", pos - [15, -8], GOLD)


def transform(piece):
    angle = np.deg2rad(piece["rotation"])
    co, si = np.cos(angle), np.sin(angle)
    r = np.array([[co, -si], [si, co]])
    t = OFFSET + piece["position"] - r @ piece["anchor"]
    return np.column_stack((r, t))


def project(matrix, points):
    return np.asarray(points) @ matrix[:, :2].T + matrix[:, 2]


def marks(photo, chart, poses):
    """Show the same point in the source frame and in the assembled frame."""
    rows = []
    for i, x, y in [(21, 567, 1254), (8, 803, 637), (16, 632, 992),
                    (13, 507, 825), (3, 251, 277)]:
        u, v = np.rint(project(poses[i], [x, y])).astype(int)
        row = np.full((320, 1200, 3), BG, np.uint8)
        label(row, f"{i:02}  /  ({x}, {y})", (12, 32), GOLD)
        label(row, f"Assembly  /  ({u}, {v})", (360, 32))
        for left, width, image, cx, cy in [
            (10, 80, photo, x, y), (355, 208, chart, u, v)
        ]:
            crop = image[cy-32:cy+33, cx-width//2:cx+width//2+1]
            enlarged = cv.resize(crop, None, fx=4, fy=4, interpolation=cv.INTER_NEAREST)
            row[50:310, left:left+enlarged.shape[1]] = enlarged
            cv.circle(row, (left+width*2+2, 180), 25, GOLD, 2)
        rows.append(row)
    save("marks.png", np.vstack(rows))


def draw(photo, pieces):
    w, h = SIZE
    chart = np.full((h, w, 3), BG, np.uint8)
    owner = np.full((h, w), -1, np.int16)
    index = photo.copy()
    poses = {}
    for p in pieces:
        i = p["id"]
        poly = np.array(p["outline"], np.int32)
        cv.polylines(index, [poly], True, BG, 2)
        tag(index, i, poly.min(axis=0) + [-26, 5])
        mat = poses[i] = transform(p)
        target = project(mat, poly)
        if (target < 1).any() or (target >= [w-1, h-1]).any():
            raise ValueError(f"Clipped polygon {i}")
        mask = cv.fillPoly(np.zeros(photo.shape[:2], np.uint8), [poly], 1)
        active = cv.warpAffine(mask, mat, SIZE, flags=cv.INTER_NEAREST).astype(bool)
        if not active.any() or (owner[active] >= 0).any():
            raise ValueError(f"Empty or overlapping mask at {i}")
        owner[active] = i
        pixels = cv.warpAffine(photo, mat, SIZE, flags=cv.INTER_NEAREST)
        chart[active] = pixels[active]
    marks(photo, chart, poses)
    save("index.png", index)
    marked = chart.copy()
    for p in pieces:
        i = p["id"]
        edge = np.rint(project(poses[i], p["outline"])).astype(np.int32)
        cv.polylines(marked, [edge], True, GOLD if i == 0 else CYAN, 2)
        tag(marked, i, OFFSET + p["label"])
    label(marked, "00   No visible ink / tentative", (45, 48), GOLD)
    save("assembly.png", np.vstack([chart, marked]))
    # Repeated, overlapping windows on the unlabelled image. No retouching.
    strips = []
    for j, x in enumerate((265, 705, 1125), start=1):
        strip = cv.resize(chart[103:303, x:x+540], None, fx=3, fy=3,
                          interpolation=cv.INTER_NEAREST)
        header = np.full((53, strip.shape[1], 3), BG, np.uint8)
        label(header, f"{j}    /    x = {x} to {x+539}    /    3x", (20, 34), GOLD)
        strips.extend((header, strip))
    save("detail.png", np.vstack(strips))
    return poses


def audit(poses, landmarks):
    lines = ["id_a,x_a,y_a,id_b,x_b,y_b,gap_px"]
    for i, x, y, j, u, v in landmarks:
        a = project(poses[i], [x, y])
        b = project(poses[j], [u, v])
        lines.append(f"{i},{x},{y},{j},{u},{v},{np.linalg.norm(a-b):.2f}")
    (HERE / "seams.csv").write_text("\n".join(lines) + "\n", encoding="ascii")


if __name__ == "__main__":
    if hashlib.sha256(PHOTO.read_bytes()).hexdigest() != SHA:
        raise ValueError("Unexpected task image")
    spec = json.loads((HERE / "placement.json").read_text(encoding="utf-8"))
    if sorted(p["id"] for p in spec["pieces"]) != list(range(25)):
        raise ValueError("Expected each source piece exactly once")
    image = cv.imread(str(PHOTO))
    audit(draw(image, spec["pieces"]), spec["landmarks"])
