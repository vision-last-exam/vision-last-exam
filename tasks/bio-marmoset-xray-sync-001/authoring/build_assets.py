#!/usr/bin/env python3
"""Build the task media and ground truth from the public CC0 dataset (Zenodo record 6545022).

usage: build_assets.py DATA_DIR LABELS_NPZ LAG_NPZ FFMPEG TASK_DIR
Selection of the stills uses only the measured bead motion and a fixed seed; no solver output is read.
"""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2, numpy as np
DATA, LAB, LAGF, FF, OUT = sys.argv[1:6]
A = Path(OUT) / "environment/assets"; C = A / "calibration"; C.mkdir(parents=True, exist_ok=True)
TEST = ["03", "08", "13"]; CAL = ["02", "07", "15", "18"]; SEED, N = 20270101, 12
RGB = DATA + "/anipose_files/starter_files/2019_04_15/videos-raw/2019_04_15_session1_event0%s_cam%d.avi"
XR = DATA + "/xromm_files/raw_video_data/2019_04_15/videos/2019-04-15_11-47_Evt%s-Camera1.avi"
L = np.load(LAB); G = np.load(LAGF); off = float(G["off"])
rng = np.random.default_rng(SEED)
clip = {e: "clip_" + "ABC"[i] for i, e in enumerate(rng.permutation(TEST))}
cal = {e: f"cal_{i+1}" for i, e in enumerate(rng.permutation(CAL))}
enc = ["-map_metadata", "-1", "-r", "50", "-c:v", "libx264", "-preset", "slow", "-g", "250", "-pix_fmt", "yuv420p", "-fflags", "+bitexact", "-flags:v", "+bitexact"]
jobs = []
for e in TEST + CAL:
    for c in (1,):  # view 1 only
        dst = A / f"{clip[e]}.mp4" if e in clip else C / f"{cal[e]}_video.mp4"
        jobs.append([FF, "-v", "error", "-y", "-threads", "8", "-i", RGB % (e, c), "-vf", "scale=960:720:flags=area,setpts=N/50/TB", *enc, "-crf", "29", str(dst)])
for e in CAL:
    jobs.append([FF, "-v", "error", "-y", "-threads", "8", "-i", XR % e, "-vf", "setpts=N/50/TB", *enc, "-crf", "25", str(C / f"{cal[e]}_xray.mp4")])
with ThreadPoolExecutor(18) as p: list(p.map(lambda j: subprocess.run(j, check=True), jobs))
count = lambda f: int(cv2.VideoCapture(str(f)).get(7))
# --- stills: >=7 of 9 arm beads tracked, median bead speed > 1 px/frame, >=25 frames apart
pool = []
for e in TEST:
    y = L[e]; n = count(A / f"{clip[e]}.mp4"); ok = []
    for f in range(20, len(y) - 15):
        d = np.linalg.norm(y[f + 5] - y[f - 5], axis=1) / 10
        if (~np.isnan(y[f, :, 0])).sum() >= 7 and (~np.isnan(d)).sum() >= 5 and np.nanmedian(d) > 1 and 15 < f < n - 15: ok.append(f)
    take = []
    for f in rng.permutation(ok):
        if all(abs(f - j) >= 25 for j in take): take.append(int(f))
    pool += [(e, f) for f in take]
pick = [pool[i] for i in rng.permutation(len(pool))[:N]]
gt, prov = {}, {}
for i, (e, f) in enumerate(pick):
    v = cv2.VideoCapture(XR % e); v.set(1, f); ok, im = v.read(); assert ok and int(v.get(1)) == f + 1
    k = f"still_{i+1:02d}"; cv2.imwrite(str(A / f"{k}.jpg"), im[..., 0], [1, 93])
    gt[k] = {"clip": clip[e], "frame": round((f - off) / (1 + float(G["s" + e])), 2)}; prov[k] = {"event": e, "xray_frame": f}
# --- calibration: clock relation
json.dump({cal[e]: {"offset": round(off, 3), "rate": round(1 + float(G["s" + e]), 5)} for e in sorted(CAL, key=cal.get)}, open(C / "sync.json", "w"), indent=1)
T = Path(OUT) / "tests"; T.mkdir(exist_ok=True)
json.dump({"task_id": "bio-marmoset-xray-sync-001", "tolerance_frames": 8, "answers": gt}, open(T / "gt.json", "w"), indent=1)
json.dump({"seed": SEED, "pool_size": len(pool), "pool_per_event": {e: sum(x[0] == e for x in pool) for e in TEST}, "clips": clip, "calibration": cal, "stills": prov}, open(Path(OUT) / "authoring/provenance.json", "w"), indent=1)
print("pool", len(pool), "picked", {e: sum(x[0] == e for x in pick) for e in TEST}); print(gt)
