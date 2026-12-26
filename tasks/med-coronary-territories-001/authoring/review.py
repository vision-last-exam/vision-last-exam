"""Build review sheets from the public images, with an optional reference overlay."""

import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment/assets"


def tile(key, points, gt, enhance, panel):
    im = cv.imread(str(ASSETS / "images" / f"{key}.png"), 0)
    im = im[:, 512 * panel : 512 * (panel + 1)]
    if enhance:
        im = cv.createCLAHE(clipLimit=2, tileGridSize=(8, 8)).apply(im)
    rgb = cv.cvtColor(im, cv.COLOR_GRAY2BGR)
    if key in points:
        for j, xy in enumerate(points[key]):
            cv.circle(rgb, tuple(xy), 9, (70, 255, 255), 1, cv.LINE_AA)
            text = gt[key][j] if gt else str(j + 1)
            # Place text on the free side when two branches are close.
            neighbor = any(
                xy[0] < u < xy[0] + 46 and abs(v - xy[1]) < 24 for u, v in points[key]
            )
            tx = (
                xy[0] - cv.getTextSize(text, 0, 0.56, 1)[0][0] - 11
                if neighbor
                else xy[0] + 10
            )
            cv.putText(
                rgb,
                text,
                (tx, max(16, xy[1] - 6)),
                0,
                0.56,
                (70, 255, 255),
                1,
                cv.LINE_AA,
            )
    elif gt and gt[key] is not None:
        x, y, w, h = gt[key]
        cv.rectangle(rgb, (x, y), (x + w, y + h), (70, 255, 255), 1)
    for i in range(0, 512, 25):
        for j in range(0, 512, 25):
            if i % 100 == 0 or j % 100 == 0:
                rgb[j, i] = (250, 220, 40)
    rgb = cv.copyMakeBorder(rgb, 32, 0, 32, 0, cv.BORDER_CONSTANT)
    for i in range(0, 512, 50):
        for xy in ((i + 22, 22), (1, i + 37)):
            cv.putText(rgb, str(i), xy, 0, 0.45, (230, 230, 230), 1, cv.LINE_AA)
    cv.putText(rgb, key, (2, 13), 0, 0.46, (80, 255, 255), 1, cv.LINE_AA)
    return rgb


def focus(out):
    """Show target and support windows side by side, cropped using the reference boxes."""
    evidence = json.loads((ROOT / "authoring/uniqueness_audit.json").read_text())
    tiles = []
    for key, record in evidence["localizations"].items():
        if record["frames"][0]["box_xywh"] is None:
            continue
        im = cv.imread(str(ASSETS / "images" / f"{key}.png"), 0)
        items = []
        for j, row in enumerate(record["frames"]):
            x, y, w, h = row["box_xywh"]
            cx, cy = x + w // 2, y + h // 2
            frame = im[:, 512 * j : 512 * (j + 1)]
            enhanced = cv.createCLAHE(clipLimit=3, tileGridSize=(8, 8)).apply(frame)
            crop = np.pad(enhanced, 72)[cy : cy + 144, cx : cx + 144]
            patch = cv.cvtColor(cv.resize(crop, (216, 216)), cv.COLOR_GRAY2BGR)
            left, top = 108 - 3 * (w // 2) // 2, 108 - 3 * (h // 2) // 2
            cv.rectangle(
                patch,
                (left, top),
                (left + 3 * w // 2, top + 3 * h // 2),
                (120, 210, 240),
                1,
            )
            cv.putText(patch, key, (3, 15), 0, 0.46, (20, 230, 210), 1, cv.LINE_AA)
            items.append(patch)
        tiles.append(np.hstack(items))
    for j in range(0, len(tiles), 8):
        section = tiles[j : j + 8]
        section.extend([np.zeros_like(tiles[0])] * (8 - len(section)))
        if not cv.imwrite(
            str(out / f"focus{j // 8}.png"),
            np.hstack([np.vstack(section[:4]), np.vstack(section[4:])]),
        ):
            raise OSError(out)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("--show-answers", action="store_true")
    p.add_argument(
        "--focus", action="store_true", help="Show reference-centered detail sheets"
    )
    p.add_argument("--enhance", action="store_true")
    p.add_argument("--panel", type=int, choices=[0, 1, 2], default=0)
    args = p.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    if args.focus:
        return focus(args.out)
    queries = json.loads((ASSETS / "queries.json").read_text())
    gt = json.loads((ROOT / "tests/gt.json").read_text()) if args.show_answers else None
    keys = sorted(p.stem for p in (ASSETS / "images").glob("*.png"))
    if args.panel:
        keys = [k for k in keys if k.startswith("L")]
        if gt:
            audit = json.loads((ROOT / "authoring/uniqueness_audit.json").read_text())
            gt = {
                k: audit["localizations"][k]["frames"][args.panel]["box_xywh"]
                for k in keys
            }
    for idx in range(0, len(keys), 4):
        tiles = [
            tile(k, queries, gt, args.enhance, args.panel) for k in keys[idx : idx + 4]
        ]
        panel = np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])])
        if not cv.imwrite(str(args.out / (keys[idx] + ".png")), panel):
            raise OSError(args.out)


if __name__ == "__main__":
    main()
