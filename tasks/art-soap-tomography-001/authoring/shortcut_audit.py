#!/usr/bin/env python3
"""Exhaustive anti-shortcut audit for art-soap-tomography-001 (10 clips -> 18 bars).

Covers:
1. Metadata shortcuts (file size rank, duration vs bar bytes, global mean/std, corner patch)
2. Appearance / frequency / texture / NCC / ORB baselines on last frame, mean frame, kymograph
3. 1D vertical profile kymograph matching (normal + flipped) and layer transition count
4. Corner-strip f[:8,:64], border-strip mean/dev, Laplacian variance, Sobel gradient magnitude,
   PNG byte-size, HSV color-mask ratios on video frames, container start_time & duration parity
5. Constant-answer cheat check against tests/evaluate.py
6. TRUE vs DECOY Mann-Whitney AUC separability check across all bar-level statistics
"""
import json
import re
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from scipy.stats import mannwhitneyu

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS = TASK_DIR / "environment" / "assets"
GT = json.loads((TASK_DIR / "tests" / "gt.json").read_text(encoding="utf-8"))["matches"]
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
GT_JSON = TASK_DIR / "tests" / "gt.json"

CLIPS = [f"clip_{i:02d}" for i in range(1, 11)]
BARS = [f"bar_{chr(ord('A') + i)}" for i in range(18)]
TRUE_SET = set(GT.values())


def find_ffmpeg() -> str | None:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def probe_container(ffmpeg: str | None, mp4_path: Path) -> tuple[float | None, float | None, int]:
    if not ffmpeg:
        return None, None, -1
    res = subprocess.run([ffmpeg, "-hide_banner", "-i", str(mp4_path)], capture_output=True, text=True)
    txt = res.stderr
    m_st = re.search(r"start:\s*([0-9.]+)", txt)
    m_du = re.search(r"Duration:\s*(\d+):(\d+):([0-9.]+)", txt)
    start_t = float(m_st.group(1)) if m_st else None
    dur_s = (int(m_du.group(1)) * 3600 + int(m_du.group(2)) * 60 + float(m_du.group(3))) if m_du else None
    n_audio = len(re.findall(r"Stream #\d+:\d+.*Audio:", txt))
    return start_t, dur_s, n_audio


def hungarian_score(sim: np.ndarray) -> tuple[int, int]:
    row_ind, col_ind = linear_sum_assignment(-sim)
    correct = sum(1 for r, c in zip(row_ind, col_ind) if BARS[c] == GT[CLIPS[r]])
    return correct, 1 if correct == len(CLIPS) else 0


def sim_1d_zscore(cf: np.ndarray, bf: np.ndarray) -> np.ndarray:
    c = (cf - cf.mean(axis=0, keepdims=True)) / (cf.std(axis=0, keepdims=True) + 1e-8)
    b = (bf - bf.mean(axis=0, keepdims=True)) / (bf.std(axis=0, keepdims=True) + 1e-8)
    c = c / (np.linalg.norm(c, axis=1, keepdims=True) + 1e-8)
    b = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-8)
    return c @ b.T


def sim_l1(cf: np.ndarray, bf: np.ndarray) -> np.ndarray:
    return -np.abs(cf[:, None] - bf[None, :])


def hist16(img: np.ndarray) -> np.ndarray:
    h, _ = np.histogram(img, bins=16, range=(0, 256))
    h = h.astype(np.float64)
    return h / (h.sum() + 1e-8)


def fft_rad(img: np.ndarray) -> np.ndarray:
    g = cv2.resize(img, (128, 128)).astype(np.float64)
    g -= g.mean()
    mag = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(g))))
    yy, xx = np.indices(mag.shape)
    rr = np.hypot(yy - 64, xx - 64).astype(int)
    out = np.array([mag[rr == k].mean() for k in range(2, 62)])
    return out / (np.linalg.norm(out) + 1e-8)


def sobel_ori(img: np.ndarray) -> np.ndarray:
    g = cv2.resize(img, (128, 128)).astype(np.float32)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.hypot(gx, gy)
    ang = (np.degrees(np.arctan2(gy, gx)) + 180.0) % 180.0
    h, _ = np.histogram(ang, bins=12, range=(0, 180), weights=mag)
    return h / (h.sum() + 1e-8)


def hv_proj(img: np.ndarray) -> np.ndarray:
    g = cv2.resize(img, (64, 64)).astype(np.float64)
    g = (g - g.mean()) / (g.std() + 1e-8)
    return np.concatenate([g.mean(axis=1), g.mean(axis=0)])


def hu_vec(img: np.ndarray) -> np.ndarray:
    g = cv2.resize(img, (128, 128))
    _, bw = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    hu = cv2.HuMoments(cv2.moments(bw)).flatten()
    return -np.sign(hu) * np.log10(np.abs(hu) + 1e-12)


def vertical_profile(img: np.ndarray, n: int = 32) -> np.ndarray:
    g = cv2.resize(img, (64, n)).astype(np.float64)
    p = g.mean(axis=1)
    p = (p - p.mean()) / (p.std() + 1e-8)
    return p


def transition_count(img: np.ndarray) -> float:
    p = vertical_profile(img, 64)
    dp = np.abs(np.diff(p))
    return float(np.sum(dp > 0.35))


def grad_mean(img: np.ndarray) -> float:
    a = img.astype(np.float32)
    gx = cv2.Sobel(a, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(a, cv2.CV_32F, 0, 1, ksize=3)
    return float(np.hypot(gx, gy).mean())


def lap_var(img: np.ndarray) -> float:
    return float(cv2.Laplacian(img.astype(np.float32), cv2.CV_32F).var())


def main() -> None:
    bar_imgs, bar_bytes, bar_meta_empty = [], [], True
    for b in BARS:
        p = ASSETS / f"{b}.png"
        bar_bytes.append(p.stat().st_size)
        im = Image.open(p)
        if dict(im.info):
            bar_meta_empty = False
        bar_imgs.append(np.asarray(im.convert("L"), dtype=np.uint8))

    ffmpeg = find_ffmpeg()
    clip_last, clip_mid, clip_mean, clip_kymo = [], [], [], []
    clip_bytes, clip_durs, clip_corner, clip_corner64 = [], [], [], []
    clip_hsv_green, clip_hsv_yellow, clip_hsv_neon_lcd = [], [], []
    clip_starts, clip_audio_streams = [], []
    clip_cont_durs = []

    for c in CLIPS:
        p = ASSETS / f"{c}.mp4"
        clip_bytes.append(p.stat().st_size)
        st, cd, na = probe_container(ffmpeg, p)
        clip_starts.append(st)
        clip_cont_durs.append(cd)
        clip_audio_streams.append(na)

        cap = cv2.VideoCapture(str(p))
        fps = cap.get(cv2.CAP_PROP_FPS) or 10.0
        frames_g, frames_bgr = [], []
        while True:
            ok, fr = cap.read()
            if not ok:
                break
            frames_bgr.append(fr)
            frames_g.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
        cap.release()

        clip_durs.append(len(frames_g) / fps)
        clip_last.append(frames_g[-1])
        clip_mid.append(frames_g[len(frames_g) // 2])
        clip_mean.append(np.mean(np.stack(frames_g[::3], axis=0), axis=0).astype(np.uint8))
        clip_corner.append(float(frames_g[0][:8, :32].mean()))
        clip_corner64.append(float(frames_g[0][:8, :64].mean()))

        # HSV color-mask attack across sampled frames (reports green/yellow soap batter + neon-LCD screen check)
        g_ratios, y_ratios, lcd_ratios = [], [], []
        for fr in frames_bgr[::10]:
            hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
            gmask = cv2.inRange(hsv, np.array([40, 120, 120]), np.array([85, 255, 255]))
            ymask = cv2.inRange(hsv, np.array([25, 100, 150]), np.array([40, 255, 255]))
            lmask = cv2.inRange(hsv, np.array([45, 210, 220]), np.array([80, 255, 255]))
            g_ratios.append(float(np.mean(gmask > 0)))
            y_ratios.append(float(np.mean(ymask > 0)))
            lcd_ratios.append(float(np.mean(lmask > 0)))
        clip_hsv_green.append(float(max(g_ratios)))
        clip_hsv_yellow.append(float(max(y_ratios)))
        clip_hsv_neon_lcd.append(float(max(lcd_ratios)))

        # Synthetic kymograph: time t -> vertical axis (reversed), mean across central mold band x
        rows = [f[:, 120:360].mean(axis=1) for f in frames_g]
        kymo = np.stack(rows[::-1], axis=0)
        kymo = cv2.resize(kymo, (320, 320)).astype(np.float32)
        kymo = (kymo - kymo.mean()) / (kymo.std() + 1e-6) * 44.0 + 128.0
        clip_kymo.append(np.clip(kymo, 0, 255).astype(np.uint8))

    results = []

    def add(name: str, sim: np.ndarray) -> None:
        hits, rew = hungarian_score(sim)
        results.append((name, hits, rew))
        print(f"{name:38s}: {hits:2d}/10  reward={rew}")

    # 1. Metadata & corner/border shortcuts
    add("file_size_rank", sim_l1(np.argsort(np.argsort(clip_bytes)).astype(float), np.argsort(np.argsort(bar_bytes)).astype(float)))
    add("duration_vs_bar_size", sim_l1(np.array(clip_durs), np.array(bar_bytes, dtype=float)))
    add("clip_mean_lum_vs_bar_mean", sim_l1(np.array([x.mean() for x in clip_mean]), np.array([x.mean() for x in bar_imgs])))
    add("clip_std_vs_bar_std", sim_l1(np.array([x.std() for x in clip_mean]), np.array([x.std() for x in bar_imgs])))
    add("corner_patch_8x32_vs_bar", sim_l1(np.array(clip_corner), np.array([float(b[:8, :32].mean()) for b in bar_imgs])))
    add("corner_strip_8x64_vs_bar", sim_l1(np.array(clip_corner64), np.array([float(b[:8, :64].mean()) for b in bar_imgs])))
    add("border_mean_clip_vs_bar", sim_l1(
        np.array([float(x[:8, :].mean()) for x in clip_last]),
        np.array([float(b[:8, :].mean()) for b in bar_imgs]),
    ))
    add("lap_var_kymo_vs_bar", sim_l1(np.array([lap_var(x) for x in clip_kymo]), np.array([lap_var(b) for b in bar_imgs])))
    add("grad_mean_kymo_vs_bar", sim_l1(np.array([grad_mean(x) for x in clip_kymo]), np.array([grad_mean(b) for b in bar_imgs])))
    add("hsv_green_max_vs_bar_bytes", sim_l1(np.array(clip_hsv_green), np.array(bar_bytes, dtype=float)))
    add("hsv_yellow_max_vs_bar_bytes", sim_l1(np.array(clip_hsv_yellow), np.array(bar_bytes, dtype=float)))
    add("container_dur_vs_bar_grad", sim_l1(np.array([d or 0.0 for d in clip_cont_durs]), np.array([grad_mean(b) for b in bar_imgs])))
    add("start_time_vs_bar_bytes", sim_l1(np.array([s or 0.0 for s in clip_starts]), np.array(bar_bytes, dtype=float)))

    # 2. Appearance / frequency / texture / NCC baselines
    for tag, src in [("last_frame", clip_last), ("mean_frame", clip_mean), ("kymograph", clip_kymo)]:
        add(f"{tag}_hist16", sim_1d_zscore(np.stack([hist16(x) for x in src]), np.stack([hist16(x) for x in bar_imgs])))
        add(f"{tag}_fft_radial", sim_1d_zscore(np.stack([fft_rad(x) for x in src]), np.stack([fft_rad(x) for x in bar_imgs])))
        add(f"{tag}_sobel_ori", sim_1d_zscore(np.stack([sobel_ori(x) for x in src]), np.stack([sobel_ori(x) for x in bar_imgs])))
        add(f"{tag}_hv_proj", sim_1d_zscore(np.stack([hv_proj(x) for x in src]), np.stack([hv_proj(x) for x in bar_imgs])))
        add(f"{tag}_hu_moments", sim_1d_zscore(np.stack([hu_vec(x) for x in src]), np.stack([hu_vec(x) for x in bar_imgs])))

        sim_ncc = np.zeros((len(CLIPS), len(BARS)))
        sim_ncc_f = np.zeros((len(CLIPS), len(BARS)))
        for i, ci in enumerate(src):
            c64 = cv2.resize(ci, (64, 64)).astype(np.float32)
            c64 = (c64 - c64.mean()) / (c64.std() + 1e-6)
            for j, bj in enumerate(bar_imgs):
                b64 = cv2.resize(bj, (64, 64)).astype(np.float32)
                b64 = (b64 - b64.mean()) / (b64.std() + 1e-6)
                sim_ncc[i, j] = float(np.mean(c64 * b64))
                sim_ncc_f[i, j] = max(
                    float(np.mean(c64 * b64)),
                    float(np.mean(c64 * b64[::-1])),
                    float(np.mean(c64 * b64[:, ::-1])),
                )
        add(f"{tag}_ncc_64", sim_ncc)
        add(f"{tag}_ncc_64_flip", sim_ncc_f)

    # 3. ORB keypoint matching
    orb = cv2.ORB_create(nfeatures=500)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    bar_des = [orb.detectAndCompute(b, None)[1] for b in bar_imgs]
    for tag, src in [("last_frame", clip_last), ("kymograph", clip_kymo)]:
        sim_orb = np.zeros((len(CLIPS), len(BARS)))
        for i, ci in enumerate(src):
            _, des_c = orb.detectAndCompute(ci, None)
            if des_c is None:
                continue
            for j, des_b in enumerate(bar_des):
                if des_b is None:
                    continue
                ms = bf.match(des_c, des_b)
                sim_orb[i, j] = sum(1 for m in ms if m.distance < 48)
        add(f"{tag}_orb_matches", sim_orb)

    # 4. 1D vertical profile kymograph & layer transition count attacks
    cp = np.stack([vertical_profile(k, 32) for k in clip_kymo])
    bp = np.stack([vertical_profile(b, 32) for b in bar_imgs])
    add("kymo_1D_vertical_profile", cp @ bp.T / 32.0)
    add("kymo_1D_vertical_profile_flip", cp @ bp[:, ::-1].T / 32.0)
    ct = np.array([transition_count(k) for k in clip_kymo])
    bt = np.array([transition_count(b) for b in bar_imgs])
    add("layer_transition_count", sim_l1(ct, bt))

    # 5. Bar-level TRUE vs DECOY separability (bytes, grad, lap, border, corner)
    print("\n=== TRUE vs DECOY BAR SEPARABILITY (Mann-Whitney AUC) ===")
    metrics = {
        "bytes": bar_bytes,
        "mean": [float(b.mean()) for b in bar_imgs],
        "std": [float(b.std()) for b in bar_imgs],
        "grad_mean": [grad_mean(b) for b in bar_imgs],
        "lap_var": [lap_var(b) for b in bar_imgs],
        "corner_8x64": [float(b[:8, :64].mean()) for b in bar_imgs],
        "border_max_dev": [max(abs(float(b[:8, :].mean()) - 128), abs(float(b[-8:, :].mean()) - 128),
                               abs(float(b[:, :8].mean()) - 128), abs(float(b[:, -8:].mean()) - 128)) for b in bar_imgs],
    }
    for mname, vals in metrics.items():
        tv = [v for b, v in zip(BARS, vals) if b in TRUE_SET]
        dv = [v for b, v in zip(BARS, vals) if b not in TRUE_SET]
        u = mannwhitneyu(tv, dv, alternative="two-sided")
        auc = u.statistic / (len(tv) * len(dv))
        print(f"  {mname:16s}: true=[{min(tv):.1f}, {max(tv):.1f}] decoy=[{min(dv):.1f}, {max(dv):.1f}] AUC={auc:.2f} p={u.pvalue:.3f}")
        assert 0.15 <= auc <= 0.85 or u.pvalue >= 0.05, f"Statistically significant leak on {mname}: AUC={auc:.2f} p={u.pvalue:.4f}"

    # 6. Container parity & audio/metadata hygiene
    print("\n=== CONTAINER / METADATA HYGIENE ===")
    print(f"  bar_png_metadata_empty : {bar_meta_empty}")
    print(f"  clip_start_times       : {clip_starts}")
    print(f"  clip_container_durs    : {clip_cont_durs}")
    print(f"  clip_audio_streams     : {clip_audio_streams}")
    print(f"  clip_hsv_green_max     : {[round(x, 4) for x in clip_hsv_green]}")
    print(f"  clip_hsv_yellow_max    : {[round(x, 4) for x in clip_hsv_yellow]}")
    print(f"  clip_hsv_neon_lcd_max  : {[round(x, 4) for x in clip_hsv_neon_lcd]}")
    assert bar_meta_empty, "PNG metadata chunk leaked!"
    if ffmpeg:
        assert all(s == 0.0 for s in clip_starts), f"Non-zero start_time: {clip_starts}"
        assert all(a == 0 for a in clip_audio_streams), f"Audio stream present: {clip_audio_streams}"
    assert max(clip_hsv_neon_lcd) < 0.005, f"Unexpected neon-green LCD overlay detected: {clip_hsv_neon_lcd}"

    # 7. Constant-answer cheat check against tests/evaluate.py
    print("\n=== CONSTANT-ANSWER CHECK ===")
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        const_rewards = []
        for b in BARS:
            pred_p = td_p / "ans.json"
            rew_p = td_p / "rew.txt"
            rep_p = td_p / "rep.json"
            pred_p.write_text(json.dumps({"matches": {c: b for c in CLIPS}}), encoding="utf-8")
            subprocess.run(
                ["python", str(EVAL_PY), "--gt", str(GT_JSON), "--pred", str(pred_p), "--reward", str(rew_p), "--report", str(rep_p)],
                check=True,
            )
            const_rewards.append(int(rew_p.read_text(encoding="utf-8").strip()))
        # Also test canonical fixed distinct guess (bar_A..bar_J)
        pred_p = td_p / "ans.json"
        pred_p.write_text(json.dumps({"matches": {c: BARS[i] for i, c in enumerate(CLIPS)}}), encoding="utf-8")
        subprocess.run(
            ["python", str(EVAL_PY), "--gt", str(GT_JSON), "--pred", str(pred_p), "--reward", str(rew_p), "--report", str(rep_p)],
            check=True,
        )
        const_rewards.append(int(rew_p.read_text(encoding="utf-8").strip()))
        print(f"  19 constant/fixed answers tested: max_reward={max(const_rewards)}")
        assert max(const_rewards) == 0, "A constant answer scored reward=1!"

    max_hits = max(h for _, h, _ in results)
    max_rew = max(r for _, _, r in results)
    print(f"\nSUMMARY: {len(results)} Hungarian baselines + 7 bar-AUC checks + 19 constant checks, max={max_hits}/10, max_reward={max_rew}")
    assert max_rew == 0, "A shortcut baseline achieved reward=1!"


if __name__ == "__main__":
    main()
