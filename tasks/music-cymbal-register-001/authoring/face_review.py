"""Scan all released cells. Write review sheets outside the task, never into assets."""

import argparse
import json
import tempfile
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from build_assets import EDL, ROOT, extract, picture_indices


def sheet(out, name, tiles, n):
    if not tiles:
        return
    tiles += [np.zeros_like(tiles[0]) for _ in range(-len(tiles) % n)]
    grid = np.vstack([np.hstack(tiles[j : j + n]) for j in range(0, len(tiles), n)])
    cv2.imwrite(str(out / (name + ".jpg")), grid)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--haar", type=Path, default=Path(cv2.data.haarcascades))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cv2.setNumThreads(3)
    detectors = [
        cv2.CascadeClassifier(str(args.haar / ("haarcascade_" + k + ".xml")))
        for k in ("frontalface_default", "profileface")
    ]
    assert all(not d.empty() for d in detectors)
    cap = cv2.VideoCapture(str(ROOT / "environment/assets/wall.avi"))
    hits, tiles = [], []
    for f in range(240):
        ok, frame = cap.read()
        assert ok and frame.shape == (384, 1024, 3)
        for p in range(12):
            x, y = 256 * (p % 4), 128 * (p // 4)
            im = frame[y : y + 128, x : x + 256]
            g = cv2.equalizeHist(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))
            for i, detector in enumerate(detectors):
                for rect in detector.detectMultiScale(g, 1.12, 6, minSize=(24, 24)):
                    u, v, w, h = map(int, rect)
                    hits.append([f, p + 1, i, u, v, w, h])
                    tiles.append(cv2.rectangle(im.copy(), (u, v), (u + w, v + h), (0, 220, 0)))
    assert not cap.read()[0]
    cap.release()
    for j in range(0, len(tiles), 60):
        sheet(args.out, f"flags_{j}", tiles[j : j + 60], 6)
    print("flagged", len(hits), flush=True)
    used = defaultdict(set)
    for p in EDL["panels"]:
        for w in p["takes"]:
            e = w["event"]
            idx = picture_indices(e, p["d"] if w["slot"] else 0).astype(int)
            used[e[0]].update(idx)
            used[e[0]].update(idx + 1)
    heads = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, path in extract(args.source, Path(tmp)):
            if i not in used:
                continue
            cap = cv2.VideoCapture(str(path))
            head = np.zeros((186, 336, 3), np.uint8)
            for k in range(max(used[i]) + 1):
                ok, im = cap.read()
                assert ok
                if k in used[i]:
                    np.maximum(head, im[:186, 156:492], out=head)
            cap.release()
            cv2.line(head, (28, 148), (307, 148), (0, 255, 0))
            cv2.putText(head, str(i), (8, 30), 0, 0.8, (240, 220, 200))
            heads.append(head)
    sheet(args.out, "boundary", heads, 4)
    report = {
        "frames": 240,
        "panel_frames": 240 * 12,
        "source_frames": sum(map(len, used.values())),
        "source_takes": len(used),
        "flags": hits,
    }
    (args.out / "scan.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
