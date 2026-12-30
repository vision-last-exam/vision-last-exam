"""Quantify native-resolution tail-end contrast, crowd overlap, and unseeded crossing ambiguity.

Accepts either the original DIGI4ECO Zenodo archive (`.zip`, parsing SmartBay2/annotations.xml)
or a pre-extracted SmartBay2 track array (`.npy` with columns [tid, frame, cx, cy, w, h, occ, kf]).
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import cv2
import numpy as np

TASK = Path(__file__).resolve().parents[1]
ASSETS = TASK / "environment" / "assets"
XML_MEMBER = "DIGI4ECO_tracking_dataset/SmartBay2/annotations.xml"
XML_SHA256 = "2eb56a163f3a7c69145a8c0c1db081787ae60a5753f831e2611e031f9efa8f0f"


def load_tracks(source: Path) -> np.ndarray:
    """Return array of [tid, frame, cx, cy, w, h, occluded, keyframe] for all active boxes."""
    if source.suffix == ".npy":
        return np.load(source)
    with tempfile.TemporaryDirectory(prefix="reef-contrast.") as tmp:
        with zipfile.ZipFile(source) as zf:
            xml_path = Path(tmp) / "labels.xml"
            xml_path.write_bytes(zf.read(XML_MEMBER))
        digest = hashlib.sha256(xml_path.read_bytes()).hexdigest()
        if digest != XML_SHA256:
            raise ValueError(f"Unexpected SmartBay2 annotations.xml sha256: {digest}")
        rows = []
        for track in ET.parse(xml_path).iter("track"):
            tid = int(track.get("id"))
            for box in track.iter("box"):
                if box.get("outside") != "0":
                    continue
                xtl, ytl = float(box.get("xtl")), float(box.get("ytl"))
                xbr, ybr = float(box.get("xbr")), float(box.get("ybr"))
                rows.append([
                    tid,
                    float(box.get("frame")),
                    0.5 * (xtl + xbr),
                    0.5 * (ytl + ybr),
                    xbr - xtl,
                    ybr - ytl,
                    float(box.get("occluded")),
                    float(box.get("keyframe")),
                ])
        return np.asarray(rows, dtype=np.float64)


def match_census(tracks: np.ndarray, census: dict[str, list[int]]) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for tag, (f0, x0, y0, x1, y1) in census.items():
        sub = tracks[tracks[:, 1] == f0]
        best_iou, best_tid = -1.0, -1
        for row in sub:
            tid, _, cx, cy, bw, bh = row[:6]
            bx0, by0, bx1, by1 = cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2
            inter = max(0.0, min(x1, bx1) - max(x0, bx0)) * max(0.0, min(y1, by1) - max(y0, by0))
            union = (x1 - x0) * (y1 - y0) + bw * bh - inter
            iou = inter / union if union > 0 else 0.0
            if iou > best_iou:
                best_iou, best_tid = iou, int(tid)
        assert best_iou > 0.98, f"Low IoU match for {tag}: {best_iou:.4f}"
        mapping[tag] = best_tid
    return mapping


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: contrast_audit.py <DIGI4ECO_tracking_dataset.zip | SmartBay2.npy>", file=sys.stderr)
        sys.exit(2)

    tracks = load_tracks(Path(sys.argv[1]))
    census = json.loads((ASSETS / "census.json").read_text(encoding="utf-8"))
    gt = json.loads((TASK / "tests" / "gt.json").read_text(encoding="utf-8"))["events"]
    fish_tid = match_census(tracks, census)

    # 1. Crowd density & unseeded window-crossing ambiguity
    tids = np.unique(tracks[:, 0]).astype(int)
    in_zone = (tracks[:, 2] >= 440) & (tracks[:, 2] <= 1340) & (tracks[:, 3] >= 360) & (tracks[:, 3] <= 900)
    per_frame = np.bincount(tracks[:, 1].astype(int), minlength=2101)
    per_frame_zone = np.bincount(tracks[in_zone, 1].astype(int), minlength=2101)

    tracks_entering = total_crossings = small_crossings = interp_crossings = occ_crossings = 0
    for tid in tids:
        sub = tracks[tracks[:, 0] == tid]
        sub = sub[np.argsort(sub[:, 1])]
        iz = (sub[:, 2] >= 440) & (sub[:, 2] <= 1340) & (sub[:, 3] >= 360) & (sub[:, 3] <= 900)
        if np.any(iz):
            tracks_entering += 1
        for i in range(1, len(sub)):
            if sub[i, 1] != sub[i - 1, 1] + 1:
                continue
            if iz[i] != iz[i - 1]:
                total_crossings += 1
                if max(sub[i, 4], sub[i, 5]) < 80.0:
                    small_crossings += 1
                if sub[i, 7] == 0 or sub[i - 1, 7] == 0:
                    interp_crossings += 1
                if sub[i, 6] > 0 or sub[i - 1, 6] > 0:
                    occ_crossings += 1

    visits_by_fish: dict[str, list[tuple[str, str, int]]] = {}
    for tag, d, g, fr in gt:
        visits_by_fish.setdefault(tag, []).append((d, g, fr))

    overlap_any = overlap_strong = 0
    max_iou_all = 0.0
    total_visit_frames = total_span_frames = 0
    for tag, evs in sorted(visits_by_fish.items()):
        tid = fish_tid[tag]
        f_in, f_out = evs[0][2], evs[-1][2]
        total_span_frames += f_out - f_in + 1
        for k in range(0, len(evs), 2):
            total_visit_frames += evs[k + 1][2] - evs[k][2]
        sub_t = tracks[(tracks[:, 0] == tid) & (tracks[:, 1] >= f_in) & (tracks[:, 1] <= f_out)]
        f_max_iou = 0.0
        for row in sub_t:
            fr, cx, cy, bw, bh = row[1:6]
            bx0, by0, bx1, by1 = cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2
            for o in tracks[(tracks[:, 1] == fr) & (tracks[:, 0] != tid)]:
                ox0, oy0, ox1, oy1 = o[2] - o[4] / 2, o[3] - o[5] / 2, o[2] + o[4] / 2, o[3] + o[5] / 2
                inter = max(0.0, min(bx1, ox1) - max(bx0, ox0)) * max(0.0, min(by1, oy1) - max(by0, oy0))
                if inter > 0:
                    f_max_iou = max(f_max_iou, inter / (bw * bh + o[4] * o[5] - inter))
        overlap_any += int(f_max_iou > 0.0)
        overlap_strong += int(f_max_iou >= 0.075)
        max_iou_all = max(max_iou_all, f_max_iou)

    # 2. Native 1920x1080 background-residual contrast & tail-third SNR on all 28 crossings
    cap = cv2.VideoCapture(str(ASSETS / "dive.mp4"))
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    bg_samples = []
    for f in range(0, n_frames, 70):
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, im = cap.read()
        if ok:
            bg_samples.append(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))
    bg = np.median(bg_samples, axis=0).astype(np.float32)

    rows_out = []
    for tag, direction, gate, fr in gt:
        tid = fish_tid[tag]
        row = tracks[(tracks[:, 0] == tid) & (tracks[:, 1] == fr)][0]
        _, _, cx, cy, bw, bh, _, _ = row[:8]
        x0i, y0i = int(round(cx - bw / 2)), int(round(cy - bh / 2))
        x1i, y1i = int(round(cx + bw / 2)), int(round(cy + bh / 2))
        cap.set(cv2.CAP_PROP_POS_FRAMES, fr)
        ok, im = cap.read()
        assert ok
        gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
        diff = np.abs(gray - bg)
        box = diff[max(0, y0i):min(1080, y1i), max(0, x0i):min(1920, x1i)]
        w, h = max(1, x1i - x0i), max(1, y1i - y0i)
        if w >= h and w >= 6:
            t1, t3 = box[:, :w // 3], box[:, 2 * w // 3:]
        elif h >= 6:
            t1, t3 = box[:h // 3, :], box[2 * h // 3:, :]
        else:
            t1 = t3 = box
        dim_mean = float(min(t1.mean(), t3.mean()))
        dim_p90 = float(min(np.percentile(t1, 90), np.percentile(t3, 90)))
        r_prev = tracks[(tracks[:, 0] == tid) & (tracks[:, 1] == fr - 3)][0]
        r_next = tracks[(tracks[:, 0] == tid) & (tracks[:, 1] == fr + 3)][0]
        ext = bw if gate in ("L", "R") else bh
        v_norm = abs(r_next[2] - r_prev[2]) / 6.0 if gate in ("L", "R") else abs(r_next[3] - r_prev[3]) / 6.0
        dt_tail25 = 0.125 * ext / v_norm
        rows_out.append((tag, direction, gate, fr, float(box.mean()), float(np.median(box)), dim_mean, dim_p90, dt_tail25))
    cap.release()

    print(f"Tracks: {len(tids)} ({len(tracks)} boxes) | fish/frame={per_frame.min()}..{per_frame.max()} (med {np.median(per_frame):.0f}, p90 {np.percentile(per_frame,90):.0f})")
    print(f"Window fish/frame={per_frame_zone.min()}..{per_frame_zone.max()} (med {np.median(per_frame_zone):.0f}) | Fish E return crowd={per_frame[1459:1482].min()}..{per_frame[1459:1482].max()}")
    print(f"Tracked visit frames={total_visit_frames}, span={total_span_frames} | overlap targets={overlap_any}/13 (IoU>=0.075: {overlap_strong}/13, max IoU={max_iou_all:.3f})")
    print(f"Unseeded window: {tracks_entering} tracks, {total_crossings} crossings (<80px: {small_crossings}, non-keyframe: {interp_crossings}, occluded: {occ_crossings})")
    print(f"Native 1080p crossing contrast: full-box mean<6/255: {sum(r[4] < 6.0 for r in rows_out)}/28, median<=2/255: {sum(r[5] <= 2.0 for r in rows_out)}/28")
    print(f"Tail-third contrast: mean<3/255: {sum(r[6] < 3.0 for r in rows_out)}/28 (min={min(r[6] for r in rows_out):.2f}, med={np.median([r[6] for r in rows_out]):.2f}), p90<6/255: {sum(r[7] < 6.0 for r in rows_out)}/28")
    print(f"25% tail truncation shift >=2.5f: {sum(r[8] >= 2.5 for r in rows_out)}/28, >=3.0f: {sum(r[8] >= 3.0 for r in rows_out)}/28 (max={max(r[8] for r in rows_out):.2f}f)")


if __name__ == "__main__":
    main()
