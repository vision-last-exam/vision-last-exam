#!/usr/bin/env python3
"""Offline ablations for bio-bacteria-lineage-tracking-001.

Every baseline sees only the delivered assets (the five mp4 clips plus
founders.json) and is scored with the real tests/evaluate.py verifier.
All baselines must score reward = 0.  Run with:
    /ssd2/wangyuji/.venv/bin/python3 authoring/ablate.py
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

TASK = Path(__file__).resolve().parents[1]
ASSETS = TASK / "environment" / "assets"
GT = TASK / "tests" / "gt.json"
EVAL = TASK / "tests" / "evaluate.py"


def decode(path: Path):
    cap = cv2.VideoCapture(str(path))
    frames = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32)
        frames.append(gray)
    cap.release()
    return frames


def load_assets():
    founders = json.loads((ASSETS / "founders.json").read_text())
    data = {}
    for clip, meta in founders["clips"].items():
        data[clip] = dict(meta=meta, frames=decode(ASSETS / f"{clip}.mp4"))
    return data


def score(answer: dict) -> int:
    with tempfile.TemporaryDirectory() as td:
        pred = Path(td) / "answer.json"
        reward = Path(td) / "reward.txt"
        report = Path(td) / "report.json"
        pred.write_text(json.dumps(answer), encoding="utf-8")
        subprocess.run([sys.executable, str(EVAL), "--gt", str(GT), "--pred", str(pred),
                        "--reward", str(reward), "--report", str(report)],
                       check=True, capture_output=True)
        return int(reward.read_text().strip())


def empty_answer(data):
    clips = {}
    for clip, item in data.items():
        clips[clip] = {"founders": {
            f["id"]: {"division_count": 0, "first_division_frame": 0,
                      "final_descendants": 1,
                      "final_centroids": [[round(f["x"], 2), round(f["y"], 2)]]}
            for f in item["meta"]["founders"]}}
    return {"clips": clips}


def constant_answer(data):
    clips = {}
    for clip, item in data.items():
        clips[clip] = {"founders": {
            f["id"]: {"division_count": 1, "first_division_frame": 2,
                      "final_descendants": 2,
                      "final_centroids": [[240.0, 240.0], [200.0, 200.0]]}
            for f in item["meta"]["founders"]}}
    return {"clips": clips}


def segment(frame, method, param):
    g = frame.astype(np.float32)
    lo, hi = np.percentile(g, 1), np.percentile(g, 99.5)
    g = np.clip((g - lo) / max(1.0, hi - lo), 0, 1)
    if method == "otsu":
        k = int(param.get("blur", 0))
        if k:
            g = cv2.GaussianBlur(g, (k, k), 0)
        thr, mask = cv2.threshold((g * 255).astype(np.uint8), 0, 255,
                                  cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
        return (mask > 0).astype(np.uint8)
    if method == "adaptive":
        block = int(param.get("block", 31))
        c = float(param.get("c", 5))
        blur = int(param.get("blur", 3))
        if blur > 1:
            blur |= 1
            g = cv2.GaussianBlur(g, (blur, blur), 0)
        out = cv2.adaptiveThreshold((g * 255).astype(np.uint8), 255,
                                    cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                    cv2.THRESH_BINARY_INV, block, c)
        return (out > 0).astype(np.uint8)
    if method == "dog":
        s1 = float(param.get("s1", 1.0))
        s2 = float(param.get("s2", 3.0))
        t = float(param.get("t", 0.04))
        g = cv2.GaussianBlur(g, (0, 0), s1) - cv2.GaussianBlur(g, (0, 0), s2)
        return (g > t).astype(np.uint8)
    raise ValueError(method)


def objects(mask, min_area=25, max_area=4000, watershed=False):
    n, lab, stats, cents = cv2.connectedComponentsWithStats(mask, 8)
    comps = []
    for i in range(1, n):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if area < min_area or area > max_area:
            continue
        comps.append(i)
    if watershed and len(comps) >= 1:
        dist = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
        peaks = (dist == cv2.dilate(dist, np.ones((7, 7), np.uint8))) & (dist > 2.0)
        n2, markers = cv2.connectedComponents(peaks.astype(np.uint8))
        markers = markers.astype(np.int32)
        markers[mask == 0] = 0
        if n2 > 1:
            bgr = cv2.cvtColor((mask * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
            cv2.watershed(bgr, markers)
            out = []
            for i in range(1, n2):
                ys, xs = np.where(markers == i)
                area = len(xs)
                if min_area <= area <= max_area:
                    out.append((float(xs.mean()), float(ys.mean()), area))
            return out
    out = []
    for i in comps:
        ys, xs = np.where(lab == i)
        out.append((float(xs.mean()), float(ys.mean()), float(len(xs))))
    return out


def tracker_lineage(data, method, param, watershed=False, max_dist=60.0,
                    min_area=25, max_area=4000):
    clips = {}
    for clip, item in data.items():
        frames = item["frames"]
        founders = item["meta"]["founders"]
        # detect each frame
        dets = [objects(segment(fr, method, param), min_area, max_area, watershed)
                for fr in frames]
        # map founder positions to nearest frame-0 detection
        tracks = {}  # track id -> dict(founder, pos, area, frame, parent, born_frame)
        for f in founders:
            p = (f["x"], f["y"])
            best = min(range(len(dets[0])), key=lambda j: math.dist(p, dets[0][j][:2]),
                       default=None) if dets[0] else None
            if best is not None and math.dist(p, dets[0][best][:2]) < max_dist:
                tracks[f["id"]] = dict(founder=f["id"], pos=dets[0][best][:2],
                                       area=dets[0][best][2], frame=0, parent=None)
            else:
                tracks[f["id"]] = dict(founder=f["id"], pos=p, area=400.0, frame=0, parent=None)
        active = {tid: t for tid, t in tracks.items()}
        divisions = {f["id"]: [] for f in founders}
        children = {tid: [] for tid in tracks}
        for t in range(1, len(frames)):
            det = dets[t]
            if not det:
                continue
            ids = list(active)
            cost = np.full((len(ids), len(det)), 1e6, dtype=np.float64)
            for i, tid in enumerate(ids):
                px, py = active[tid]["pos"]
                for j, (x, y, a) in enumerate(det):
                    d = math.hypot(x - px, y - py)
                    if d <= max_dist:
                        cost[i, j] = d
            r, c = linear_sum_assignment(cost)
            used = set()
            for i, j in zip(r, c):
                if cost[i, j] < 1e6:
                    tid = ids[i]
                    active[tid].update(pos=det[j][:2], area=det[j][2], frame=t)
                    used.add(j)
            # unmatched detections near an existing track -> a division daughter
            for j, (x, y, a) in enumerate(det):
                if j in used:
                    continue
                best_tid, best_d = None, 1e9
                for tid, tr in active.items():
                    d = math.hypot(x - tr["pos"][0], y - tr["pos"][1])
                    if d < best_d:
                        best_tid, best_d = tid, d
                if best_tid is None or best_d > max_dist:
                    continue
                if len(children[best_tid]) == 0:
                    # first division: mother continues as one daughter, second daughter is new
                    new_id = f"{best_tid.split('#')[0]}#d{t}_{j}"
                    while new_id in active:
                        new_id += "_"
                    children[best_tid].append(new_id)
                    active[new_id] = dict(founder=active[best_tid]["founder"], pos=(x, y),
                                          area=a, frame=t, parent=best_tid)
                    children[new_id] = []
                    divisions[active[best_tid]["founder"]].append(t)
        # final descendants per founder
        clips[clip] = {"founders": {}}
        for f in founders:
            fid = f["id"]
            members = [tr for tr in active.values() if tr["founder"] == fid]
            # every active track descends from its founder
            clips[clip]["founders"][fid] = {
                "division_count": len(members) - 1,
                "first_division_frame": min(divisions[fid]) if divisions[fid] else 0,
                "final_descendants": len(members),
                "final_centroids": [[round(tr["pos"][0], 2), round(tr["pos"][1], 2)]
                                    for tr in members],
            }
    return {"clips": clips}


def single_frame_baseline(data, method="otsu"):
    """Only first/last frame area ratio and a single-frame segmentation."""
    clips = {}
    for clip, item in data.items():
        frames = item["frames"]
        m0 = segment(frames[0], method, {})
        m1 = segment(frames[-1], method, {})
        a0 = float(m0.sum()) + 1.0
        a1 = float(m1.sum()) + 1.0
        ratio = a1 / a0
        dets = objects(m1, 25, 4000, False)
        clips[clip] = {"founders": {}}
        for f in item["meta"]["founders"]:
            n = max(1, int(round(ratio)))
            pts = [[round(d[0], 2), round(d[1], 2)] for d in dets[:n]] or [[240.0, 240.0]]
            while len(pts) < n:
                pts.append([round(f["x"], 2), round(f["y"], 2)])
            clips[clip]["founders"][f["id"]] = {
                "division_count": n - 1,
                "first_division_frame": 1,
                "final_descendants": n,
                "final_centroids": pts,
            }
    return {"clips": clips}


def template_flow_baseline(data):
    """Local optical-flow / template tracking of the founder patch only."""
    clips = {}
    for clip, item in data.items():
        frames = [cv2.createCLAHE(2.0, (8, 8)).apply(fr.astype(np.uint8)).astype(np.float32)
                  for fr in item["frames"]]
        clips[clip] = {"founders": {}}
        for f in item["meta"]["founders"]:
            x, y = int(round(f["x"])), int(round(f["y"]))
            half = 14
            x0, x1 = max(0, x - half), min(480, x + half)
            y0, y1 = max(0, y - half), min(480, y + half)
            tpl = frames[0][y0:y1, x0:x1]
            res = cv2.matchTemplate(frames[-1].astype(np.uint8), tpl.astype(np.uint8),
                                    cv2.TM_CCOEFF_NORMED)
            _, _, _, max_loc = cv2.minMaxLoc(res)
            px = max_loc[0] + (x - x0)
            py = max_loc[1] + (y - y0)
            clips[clip]["founders"][f["id"]] = {
                "division_count": 0, "first_division_frame": 0, "final_descendants": 1,
                "final_centroids": [[float(px), float(py)]],
            }
    return {"clips": clips}


def main():
    data = load_assets()
    rows = []

    rows.append(("zero_pixel_initial_coords_static", score(empty_answer(data))))
    rows.append(("constant_baseline", score(constant_answer(data))))
    rows.append(("single_frame_area_ratio_otsu", score(single_frame_baseline(data, "otsu"))))
    rows.append(("template_matching_local", score(template_flow_baseline(data))))

    classic = [
        ("otsu_cc", "otsu", {}, False),
        ("otsu_blur3_cc", "otsu", {"blur": 3}, False),
        ("otsu_watershed", "otsu", {}, True),
        ("adaptive_31_5_cc", "adaptive", {"block": 31, "c": 5}, False),
        ("adaptive_21_3_cc", "adaptive", {"block": 21, "c": 3}, False),
        ("adaptive_31_5_watershed", "adaptive", {"block": 31, "c": 5}, True),
        ("dog_1_3_cc", "dog", {"s1": 1.0, "s2": 3.0, "t": 0.04}, False),
        ("dog_1_3_watershed", "dog", {"s1": 1.0, "s2": 3.0, "t": 0.04}, True),
    ]
    for name, method, param, ws in classic:
        ans = tracker_lineage(data, method, param, watershed=ws)
        rows.append((f"classic_{name}", score(ans)))

    print(f"{'baseline':40s} reward")
    for name, reward in rows:
        print(f"{name:40s} {reward}")
    assert all(r == 0 for _, r in rows), "a baseline unexpectedly scored 1"
    (TASK / "authoring" / "ablate_results.json").write_text(
        json.dumps({n: r for n, r in rows}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
