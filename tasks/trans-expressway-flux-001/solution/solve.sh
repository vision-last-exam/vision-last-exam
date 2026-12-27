#!/usr/bin/env bash
set -euo pipefail
exec "${VLE_PYTHON:-python3}" - <<'PY'
import json, os, shutil, subprocess
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

WS = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
FFMPEG = os.environ.get("VLE_FFMPEG") or shutil.which("ffmpeg")
if not FFMPEG:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

W_OUT, H_OUT = 960, 540


def decode_h264_bitexact(mp4_path: Path) -> list[np.ndarray]:
    raw = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(mp4_path), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
        capture_output=True, check=True,
    ).stdout
    fsz = H_OUT * W_OUT * 3 // 2
    n = len(raw) // fsz
    yuvs = np.frombuffer(raw[:n * fsz], dtype=np.uint8).reshape(n, H_OUT * 3 // 2, W_OUT)
    return [cv2.cvtColor(y, cv2.COLOR_YUV2BGR_I420) for y in yuvs]


def extract_crossings(tracks_dict: dict, axis: str, g1: float, g2: float) -> list[dict]:
    evs = []
    inc = g2 > g1
    for tid, pts in tracks_dict.items():
        pts.sort()
        if len(pts) < 5:
            continue
        vals = [p[1] if axis == "x" else p[2] for p in pts]
        f1 = f2 = None
        p2_xy = None
        for i in range(len(pts) - 1):
            v0, v1 = vals[i], vals[i + 1]
            if f1 is None and ((inc and v0 <= g1 <= v1) or (not inc and v0 >= g1 >= v1)):
                frac = (g1 - v0) / (v1 - v0 + 1e-9)
                f1 = int(round(pts[i][0] + frac * (pts[i + 1][0] - pts[i][0])))
            if f1 is not None and f2 is None and ((inc and v0 <= g2 <= v1) or (not inc and v0 >= g2 >= v1)):
                frac = (g2 - v0) / (v1 - v0 + 1e-9)
                f2 = int(round(pts[i][0] + frac * (pts[i + 1][0] - pts[i][0])))
                p2_xy = (
                    pts[i][1] + frac * (pts[i + 1][1] - pts[i][1]),
                    pts[i][2] + frac * (pts[i + 1][2] - pts[i][2]),
                )
                break
        if f1 is not None and f2 is not None and f2 > f1 + 3:
            evs.append({
                "entry_frame": int(f1),
                "exit_frame": int(f2),
                "exit_center": [round(float(np.clip(p2_xy[0], 0.0, W_OUT - 1.0)), 1),
                                round(float(np.clip(p2_xy[1], 0.0, H_OUT - 1.0)), 1)],
            })
    evs.sort(key=lambda e: (e["entry_frame"], e["exit_frame"], e["exit_center"][0]))
    return evs


gates = json.loads((WS / "gates.json").read_text(encoding="utf-8"))["clips"]
out_clips = {}

for hid in sorted(gates.keys()):
    cfg = gates[hid]
    imgs = decode_h264_bitexact(WS / "clips" / f"{hid}.mp4")
    N = len(imgs)
    roi_mask = np.zeros((H_OUT, W_OUT), dtype=np.uint8)
    cv2.fillPoly(roi_mask, [np.array(cfg["roi_polygon"], dtype=np.int32)], 1)
    bg = np.median(np.stack(imgs[::10], axis=0).astype(np.float32), axis=0)

    active = []
    next_id = 1
    finished = {}
    for t in range(N):
        diff = np.linalg.norm(imgs[t].astype(np.float32) - bg, axis=2) * roi_mask
        m = (diff > 24.0).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        num, _, stats, ctrs = cv2.connectedComponentsWithStats(m)
        dets = [(float(ctrs[k][0]), float(ctrs[k][1]), int(stats[k, 4])) for k in range(1, num) if 500 <= stats[k, 4] <= 70000]
        if active and dets:
            darr = np.array([[d[0], d[1]] for d in dets])
            C = np.full((len(active), len(dets)), 1e6)
            for ai, tr in enumerate(active):
                px, py = tr[1] + tr[3], tr[2] + tr[4]
                gate = 65.0 + min(55.0, tr[5] * 14.0)
                ds = np.linalg.norm(darr - [px, py], axis=1)
                ok = np.where(ds < gate)[0]
                C[ai, ok] = ds[ok]
            ri, cj = linear_sum_assignment(C)
            ma, md = set(), set()
            for ai, j in zip(ri, cj):
                if C[ai, j] < 500.0:
                    tr = active[ai]
                    tr[3] = 0.45 * tr[3] + 0.55 * (darr[j, 0] - tr[1]) / (tr[5] + 1.0)
                    tr[4] = 0.45 * tr[4] + 0.55 * (darr[j, 1] - tr[2]) / (tr[5] + 1.0)
                    tr[1], tr[2] = float(darr[j, 0]), float(darr[j, 1])
                    tr[5] = 0
                    tr[6].append((t, tr[1], tr[2]))
                    ma.add(ai)
                    md.add(j)
            nxt = []
            for ai, tr in enumerate(active):
                if ai not in ma:
                    tr[5] += 1
                    tr[1] += tr[3]
                    tr[2] += tr[4]
                    if tr[5] <= 8:
                        nxt.append(tr)
                    else:
                        finished[tr[0]] = tr[6]
                else:
                    nxt.append(tr)
            for j in range(len(dets)):
                if j not in md:
                    nxt.append([next_id, dets[j][0], dets[j][1], 0.0, 0.0, 0, [(t, dets[j][0], dets[j][1])]])
                    next_id += 1
            active = nxt
        else:
            for d in dets:
                active.append([next_id, d[0], d[1], 0.0, 0.0, 0, [(t, d[0], d[1])]])
                next_id += 1
    for tr in active:
        finished[tr[0]] = tr[6]

    out_clips[hid] = extract_crossings(finished, cfg["gate_axis"], cfg["gate_1"], cfg["gate_2"])

(WS / "answer.json").write_text(json.dumps({"clips": out_clips}, indent=2) + "\n", encoding="utf-8")
PY
