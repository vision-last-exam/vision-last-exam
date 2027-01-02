import os, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ft = np.load("/dl/taf/obj1_ft.npy")
fn = -ft[:, 2]
fx, fy = ft[:, 0], ft[:, 1]
tx, ty = ft[:, 3], ft[:, 4]
shear = np.hypot(fx, fy)
lever_mm = np.hypot(tx, ty) / np.maximum(fn, 1e-6) * 1000.0

# 100% solver-independent deterministic contact selection purely from the
# 6-axis ATI F/T transducer ground truth (obj1_ft.npy) — ZERO video frames
# decoded and ZERO visual/calibration solver outputs consulted:
#   1) Strict local normal-force maximum in [k-45, k+15), Fn >= 3.0 N, sep >= 120 frames.
#   2) Center-of-pressure inside the 18.6x14.3 mm GelSight Mini active pad:
#      r = hypot(Tx, Ty) / Fn <= 8.0 mm (excludes housing/bezel edge contacts).
#   3) Dynamic loading ramp: (Fn[pf] - min(Fn[pf-45:pf])) / Fn[pf] >= 0.25
#      (excludes flat static holds/creep).
#   4) Viscoelastic pre-history isolation: max(Fn[pf-120:pf-15]) <= 0.85 * Fn[pf]
#      (excludes contacts immediately following a larger grasp within 4 s).
peaks = []
for ep in range(9):
    base = ep * 3000
    seg = fn[base:base+3000]
    for k in range(120, 2940):
        w = seg[k-45:k+15]
        if seg[k] == np.max(w) and seg[k] >= 3.0:
            pf = base + k
            pre_min = float(np.min(seg[k-45:k]))
            pre120_max = float(np.max(seg[k-120:k-15]))
            if (
                lever_mm[pf] <= 8.0
                and (float(seg[k]) - pre_min) / float(seg[k]) >= 0.25
                and pre120_max <= 0.85 * float(seg[k])
            ):
                peaks.append((pf, ep, float(fn[pf]), float(fx[pf]), float(fy[pf]), float(shear[pf]), float(np.min(w))))

peaks.sort(key=lambda x: -x[2])
dedup = []
for p in peaks:
    if all(abs(p[0] - q[0]) >= 120 for q in dedup):
        dedup.append(p)
dedup.sort(key=lambda x: x[2])

used = [20]
def pick_peak(target_fn, min_sep=180):
    best = None
    for p in dedup:
        if any(abs(p[0] - u) < min_sep for u in used):
            continue
        loss = abs(p[2] - target_fn)
        if best is None or loss < best[0]:
            best = (loss, p)
    assert best is not None, f"No clean isolated ATI peak found near {target_fn} N"
    used.append(best[1][0])
    return best[1]

# Pre-specified round endpoint calibration targets (spanning the full force range
# with CAL_02 strictly above every unseen test contact so joint-rank clamping cannot
# score freebies and physical solvers interpolate without extrapolation) and bimodal
# unseen test targets (chosen a priori from force values alone, zero solver involvement):
CAL_TARGETS_N = [5.0, 26.5]
TEST_TARGETS_N = [8.5, 16.5, 20.0, 21.5, 24.5]

cal_peaks = [pick_peak(t) for t in CAL_TARGETS_N]
test_peaks_sorted = sorted([pick_peak(t) for t in TEST_TARGETS_N], key=lambda x: x[2])

for i in range(len(test_peaks_sorted)-1):
    gap = test_peaks_sorted[i+1][2] - test_peaks_sorted[i][2]
    assert gap >= 1.1, f"Gap too small: {gap:.2f}N"

rng = np.random.default_rng(42)
perm = [int(i) for i in rng.permutation(len(test_peaks_sorted))]
test_clips = [test_peaks_sorted[r] for r in perm]

TASK_DIR = "/work/tasks/ind-tactile-wrench-001"
ASSET_DIR = os.path.join(TASK_DIR, "environment", "assets")
TEST_DIR = os.path.join(TASK_DIR, "tests")
AUTH_DIR = os.path.join(TASK_DIR, "authoring")
for d in [ASSET_DIR, TEST_DIR, AUTH_DIR, os.path.join(TASK_DIR, "solution")]:
    os.makedirs(d, exist_ok=True)

segments = [("CAL_00", 5, 30, 20, float(fn[20]), float(fx[20]), float(fy[20]))]
for i, p in enumerate(cal_peaks, 1):
    segments.append((f"CAL_{i:02d}", p[0]-45, 60, p[0], p[2], p[3], p[4]))
for i, p in enumerate(test_clips, 1):
    segments.append((f"CLIP_{i:02d}", p[0]-45, 60, p[0], p[2], p[3], p[4]))

# Build single-pass select expression in strictly ascending source frame order!
needed_frames = {}
for label, start_f, n_f, peak_f, vfn, vfx, vfy in segments:
    for local_i in range(n_f):
        sf = start_f + local_i
        assert sf not in needed_frames, f"Overlap at source frame {sf}"
        needed_frames[sf] = (label, local_i)

sorted_ranges = sorted([(s, s + n - 1) for _, s, n, *_ in segments])
sel_expr = "+".join(f"between(n\\,{a}\\,{b})" for a, b in sorted_ranges)
raw_dump = "/tmp/t2_raw_dump"
os.makedirs(raw_dump, exist_ok=True)
print(f"Running single-pass frame-exact AV1 decode for {len(needed_frames)} frames across {len(sorted_ranges)} segments...")
subprocess.run([
    "ffmpeg", "-y", "-v", "error",
    "-i", "/dl/taf/obj1_video.mp4",
    "-vf", f"select='{sel_expr}',scale=640:480:flags=lanczos",
    "-vsync", "0",
    os.path.join(raw_dump, "raw_%04d.png")
], check=True)

# Map extracted images back to exact source frame index
sorted_sfs = sorted(needed_frames.keys())
sf_to_path = {sf: os.path.join(raw_dump, f"raw_{k+1:04d}.png") for k, sf in enumerate(sorted_sfs)}
assert os.path.isfile(sf_to_path[sorted_sfs[-1]]), "Missing last extracted frame!"

tmp_dir = "/tmp/t2_frames"
os.makedirs(tmp_dir, exist_ok=True)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 20)
except Exception:
    font = ImageFont.load_default()

W_out, H_out, STRIP_H = 640, 480, 40
H_tot = H_out + STRIP_H
global_frame = 0
seg_meta = []

for label, start_f, n_f, peak_f, vfn, vfx, vfy in segments:
    start_gf = global_frame
    for local_i in range(n_f):
        im = Image.open(sf_to_path[start_f + local_i]).convert("RGB")
        canvas = Image.new("RGB", (W_out, H_tot), (18, 18, 18))
        canvas.paste(im, (0, 0))
        draw = ImageDraw.Draw(canvas)
        draw.line([(0, H_out), (W_out, H_out)], fill=(80, 80, 80), width=1)
        draw.text((16, H_out + 9), f"{label}   LOCAL {local_i:02d}/{n_f-1:02d}   GLOBAL {global_frame:03d}", fill=(235, 235, 235), font=font)
        canvas.save(os.path.join(tmp_dir, f"f_{global_frame:04d}.png"))
        if (label == "CAL_00" and local_i == 15) or (label == "CLIP_03" and local_i == 45):
            canvas.save(os.path.join(AUTH_DIR, f"audit_{label}_f{local_i:02d}.png"))
        global_frame += 1
    seg_meta.append({
        "label": label,
        "global_frame_range": [start_gf, global_frame - 1],
        "time_range_sec": [round(start_gf/30.0, 3), round(global_frame/30.0, 3)],
        "source_frame_start": int(start_f),
        "source_peak_frame": int(peak_f),
        "peak_local_frame": int(peak_f - start_f),
        "peak_fn_n": round(vfn, 3),
        "peak_fx_n": round(vfx, 3),
        "peak_fy_n": round(vfy, 3),
    })

out_mp4 = os.path.join(ASSET_DIR, "input.mp4")
subprocess.run([
    "ffmpeg", "-y", "-v", "error",
    "-framerate", "30",
    "-i", os.path.join(tmp_dir, "f_%04d.png"),
    "-an",
    "-c:v", "libx264", "-preset", "slow", "-crf", "16",
    "-pix_fmt", "yuv420p",
    "-movflags", "+faststart",
    "-map_metadata", "-1",
    out_mp4
], check=True)

test_meta = [m for m in seg_meta if m["label"].startswith("CLIP_")]
asc_order = [m["label"] for m in sorted(test_meta, key=lambda m: m["peak_fn_n"])]
peak_map = {m["label"]: m["peak_fn_n"] for m in test_meta}
cal_meta = [m for m in seg_meta if m["label"].startswith("CAL_")]

gt_obj = {
    "source_dataset": "jiamig/taf-dataset (gs_mini/gs_mini_obj1, MIT License)",
    "video_fps": 30,
    "total_frames": global_frame,
    "calibration_clips": cal_meta,
    "test_clips_meta": test_meta,
    "ascending_normal_force_order": asc_order,
    "peak_normal_forces_n": peak_map,
    "tolerances": {
        "mre_max": 0.10,
        "per_clip_rel_max": 0.20,
        "per_clip_abs_max_n": 2.00
    }
}
with open(os.path.join(TEST_DIR, "gt.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(gt_obj, f, indent=2)
    f.write("\n")

print("Built Task 2 successfully! Size:", round(os.path.getsize(out_mp4)/(1024*1024), 2), "MiB")
for m in cal_meta:
    print(f"  {m['label']}: frames {m['global_frame_range']}, peak_Fn={m['peak_fn_n']:.2f} N")
for m in test_meta:
    print(f"  {m['label']}: frames {m['global_frame_range']}, peak_Fn={m['peak_fn_n']:.2f} N")
print("Ascending order:", asc_order)
