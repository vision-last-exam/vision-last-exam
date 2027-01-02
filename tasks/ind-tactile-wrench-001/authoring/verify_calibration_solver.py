#!/usr/bin/env python3
"""
Reproducible, zero-leakage calibration-only elastography reference solver for
vle/ind-tactile-wrench-001.

Uses ONLY `/workspace/input.mp4` and the three calibration anchor forces given in
`instruction.md` (`CAL_00 = 0.00 N`, `CAL_01 = 5.12 N`, `CAL_02 = 26.65 N`).
Does NOT read `tests/gt.json` during inference.

Fits a pure 2-parameter Hertzian power-law compliance curve
`F_n = K * eps_comp^alpha` (naturally satisfying `F_n(0) = 0`) uniquely from
`CAL_01` and `CAL_02` with zero ad-hoc feature blend weights.

Also includes:
  - Bit-exact cross-architecture (`x86_64` / `aarch64`) FFmpeg RGB decoding
    (`-sws_flags bitexact+accurate_rnd`) and O(HW) adaptive 7x9 marker grid extraction.
  - Quantitative audit of:
      (a) The reviewer's exact 100-setting Lucas-Kanade optical-flow average-rank
          interpolation baseline (`STEPS=(20,32,40,48,60)`, `WINDOWS=(25,31,35,41,51)`,
          `PERCENTILES=(80,85,90,95)`) across `np.interp` and 6 interpolation
          variants (`lin_ext`, `sqrt`, `ols_lin`, `ols_quad`, `pow_r`, `pchip`);
      (b) Integer joint-rank interpolation shortcuts (even given perfect oracle
          8-clip joint ranking) including 200-exponent `joint_pw_pow(p)` sweep;
      (c) Standalone rank-only curve families + 200-exponent `[CAL_01, CAL_02]` sweep;
    confirming every rank-based shortcut fails `tests/evaluate.py` (`reward = 0`).
"""
import json
import subprocess
import tempfile
from itertools import product
from pathlib import Path
import cv2
import numpy as np
from scipy import ndimage
from scipy.interpolate import PchipInterpolator
from scipy.stats import rankdata

TASK_DIR = Path(__file__).resolve().parent.parent
MP4_PATH = TASK_DIR / "environment" / "assets" / "input.mp4"
GT_PATH = TASK_DIR / "tests" / "gt.json"
EVAL_PATH = TASK_DIR / "tests" / "evaluate.py"

CLIPS = [
    ("CAL_00", 0, 29, 0.00),
    ("CAL_01", 30, 89, 5.12),
    ("CAL_02", 90, 149, 26.65),
    ("CLIP_01", 150, 209, None),
    ("CLIP_02", 210, 269, None),
    ("CLIP_03", 270, 329, None),
    ("CLIP_04", 330, 389, None),
    ("CLIP_05", 390, 449, None),
]


def load_video_rgb(path: Path) -> np.ndarray:
    raw = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-i", str(path),
        "-sws_flags", "bitexact+accurate_rnd",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ])
    w, h = 640, 520
    t = len(raw) // (w * h * 3)
    return np.frombuffer(raw, dtype=np.uint8).reshape(t, h, w, 3)[:, :480, :, :].astype(np.float32)


def extract_7x9_grid(frame_rgb: np.ndarray) -> np.ndarray | None:
    """Fast O(HW) architecture-robust 7x9 marker grid extractor (immune to +/-2 RGB decode diffs)."""
    g = frame_rgb.mean(axis=2)
    bg = cv2.GaussianBlur(g, (0, 0), 18.0)
    diff = bg - g
    for thr in (22.0, 20.0, 24.0, 18.0, 26.0):
        mb = (diff > thr).astype(np.uint8)
        _, labels, stats, _ = cv2.connectedComponentsWithStats(mb, connectivity=4)
        areas = stats[1:, cv2.CC_STAT_AREA]
        valid_ids = np.where((areas >= 60) & (areas <= 4000))[0] + 1
        if 63 <= len(valid_ids) <= 68:
            pts = []
            for idx_i in valid_ids:
                x0 = int(stats[idx_i, cv2.CC_STAT_LEFT])
                y0 = int(stats[idx_i, cv2.CC_STAT_TOP])
                bw = int(stats[idx_i, cv2.CC_STAT_WIDTH])
                bh = int(stats[idx_i, cv2.CC_STAT_HEIGHT])
                sub = labels[y0 : y0 + bh, x0 : x0 + bw] == idx_i
                ys_l, xs_l = np.where(sub)
                ys = ys_l + y0
                xs = xs_l + x0
                w = np.maximum(diff[ys, xs], 0.0)
                strength = float(w.sum())
                pts.append((float((xs * w).sum() / strength), float((ys * w).sum() / strength), strength))
            if len(pts) > 63:
                pts.sort(key=lambda t: -t[2])
                pts = pts[:63]
            arr = np.array([(x, y) for x, y, _ in pts], dtype=np.float64)
            idx_y = np.argsort(arr[:, 1])
            rows = []
            for r in range(7):
                rp = arr[idx_y[r * 9 : (r + 1) * 9]]
                rp = rp[np.argsort(rp[:, 0])]
                rows.append(rp)
            return np.array(rows)
    return None


def nn4_ratio(grid: np.ndarray) -> float:
    pts = grid.reshape(-1, 2)
    dist = np.linalg.norm(pts[:, None, :] - pts[None, :, :], axis=2)
    np.fill_diagonal(dist, 1e9)
    nn4 = np.sort(dist, axis=1)[:, :4].mean(axis=1)
    return float(np.percentile(nn4, 95) / np.percentile(nn4, 20))


def grade_prediction(pred_obj: dict) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        pred_file = td_p / "answer.json"
        rew_file = td_p / "reward.txt"
        rep_file = td_p / "report.json"
        pred_file.write_text(json.dumps(pred_obj, indent=2), encoding="utf-8")
        subprocess.run(
            ["python3", str(EVAL_PATH), "--gt", str(GT_PATH), "--pred", str(pred_file), "--reward", str(rew_file), "--report", str(rep_file)],
            check=True,
        )
        return int(rew_file.read_text(encoding="utf-8").strip()), json.loads(rep_file.read_text(encoding="utf-8"))


def solve_from_video(vid: np.ndarray) -> tuple[dict, dict, dict]:
    grids0 = [extract_7x9_grid(vid[t]) for t in range(30)]
    g0 = np.mean([g for g in grids0 if g is not None], axis=0)
    ratio0 = nn4_ratio(g0)

    feats = {}
    for cid, s, e, cal_f in CLIPS:
        seq = []
        valid_frames = 0
        for t in range(s, e + 1):
            g = extract_7x9_grid(vid[t])
            if g is None:
                seq.append(np.nan)
                continue
            valid_frames += 1
            seq.append(ratio0 - nn4_ratio(g))
        arr_seq = np.array(seq, dtype=np.float64)
        finite_mask = np.isfinite(arr_seq)
        filled = np.where(finite_mask, arr_seq, np.nanmedian(arr_seq))
        med_seq = ndimage.median_filter(filled, size=3, mode="nearest")
        pk_eps = int(np.argmax(med_seq))
        feats[cid] = {
            "eps_comp": round(float(med_seq[pk_eps]), 5),
            "pk_eps_frame": int(pk_eps),
            "valid_grid_frames": int(valid_frames),
            "cal_force_n": cal_f,
        }

    cal_pos = ["CAL_01", "CAL_02"]
    x_pos = np.array([feats[c]["eps_comp"] for c in cal_pos], dtype=float)
    y_pos = np.array([feats[c]["cal_force_n"] for c in cal_pos], dtype=float)
    alpha, log_k = np.polyfit(np.log(x_pos), np.log(y_pos), 1)
    k_coeff = float(np.exp(log_k))
    fit_params = {"alpha": round(float(alpha), 5), "K": round(k_coeff, 4)}

    test_ids = [f"CLIP_{i:02d}" for i in range(1, 6)]
    pred_forces = {cid: round(float(k_coeff * (feats[cid]["eps_comp"] ** float(alpha))), 3) for cid in test_ids}
    pred_order = sorted(test_ids, key=lambda c: pred_forces[c])
    pred_obj = {
        "ascending_normal_force_order": pred_order,
        "peak_normal_forces_n": pred_forces,
    }
    return feats, pred_obj, fit_params


def audit_multisetting_lk_avgrank(mp4_path: Path, c1: float, c2: float) -> dict:
    """Exact reproduction of the 100-setting LK optical-flow average-rank baseline."""
    cv2.setNumThreads(1)
    cap = cv2.VideoCapture(str(mp4_path))
    frames = []
    try:
        for _ in range(450):
            ok, image = cap.read()
            if not ok or image.shape[:2] != (520, 640):
                raise ValueError("Unexpected frame count or resolution")
            frames.append(cv2.cvtColor(image[:480], cv2.COLOR_BGR2GRAY))
    finally:
        cap.release()
    reference = np.mean(frames[:30], axis=0).astype(np.uint8)
    loaded = frames[30:]

    steps = (20, 32, 40, 48, 60)
    windows = (25, 31, 35, 41, 51)
    percentiles = (80, 85, 90, 95)
    blocks = []
    h, w = reference.shape
    for step, window in product(steps, windows):
        grid = np.mgrid[step // 2 : w : step, step // 2 : h : step]
        points = np.ascontiguousarray(grid.reshape(2, -1).T, dtype=np.float32)
        stats = []
        for fr in loaded:
            tracked, valid, _ = cv2.calcOpticalFlowPyrLK(
                reference, fr, points, None, winSize=(window, window), maxLevel=2
            )
            motion = (tracked.reshape(-1, 2) - points)[valid.ravel() == 1]
            motion -= np.median(motion, axis=0)
            stats.append(np.percentile(np.linalg.norm(motion, axis=1), percentiles))
        blocks.append(np.asarray(stats).reshape(7, 60, -1).max(axis=1).T)
    scores = np.vstack(blocks)
    ranks = rankdata(scores, axis=1, method="average").mean(axis=0)
    c_r = np.array([0.0, ranks[0], ranks[1]], dtype=float)
    c_f = np.array([0.0, c1, c2], dtype=float)
    t_r = ranks[2:]
    ids = [f"CLIP_{i:02d}" for i in range(1, 6)]
    pred_ord = [ids[i] for i in np.argsort(t_r)]

    def pw_pwr(r_arr: np.ndarray, pwr: float) -> np.ndarray:
        out = []
        for r in r_arr:
            if r <= c_r[-1]:
                j = max(0, min(int(np.searchsorted(c_r, r, side="right")) - 1, len(c_r) - 2))
                u = max((r - c_r[j]) / max(c_r[j + 1] - c_r[j], 1e-9), 0.0)
                out.append(c_f[j] + (c_f[j + 1] - c_f[j]) * (u ** pwr))
            else:
                out.append(c_f[-1] + (c_f[-1] - c_f[-2]) / max(c_r[-1] - c_r[-2], 1e-9) * (r - c_r[-1]))
        return np.array(out, dtype=float)

    variants = {
        "lk_avgrank_np_interp": np.interp(t_r, c_r, c_f),
        "lk_avgrank_lin_extrap": pw_pwr(t_r, 1.0),
        "lk_avgrank_sqrt": pw_pwr(t_r, 0.5),
        "lk_avgrank_ols_lin": np.poly1d(np.polyfit(c_r, c_f, 1))(t_r),
        "lk_avgrank_ols_quad": np.poly1d(np.polyfit(c_r, c_f, 2))(t_r),
        "lk_avgrank_pow_rank": np.exp(np.poly1d(np.polyfit(np.log(c_r[1:]), np.log(c_f[1:]), 1))(np.log(t_r))),
        "lk_avgrank_pchip": PchipInterpolator(c_r, c_f, extrapolate=True)(t_r),
    }
    results = {}
    for vname, vals in variants.items():
        pred = {
            "ascending_normal_force_order": pred_ord,
            "peak_normal_forces_n": {cid: round(max(float(v), 0.0), 3) for cid, v in zip(ids, vals)},
        }
        r, rep = grade_prediction(pred)
        failed = [c for c, d in rep["per_clip"].items() if not d["ok"]]
        results[vname] = {
            "reward": r,
            "order_exact_match": rep["order_exact_match"],
            "mre_pct": round(float(rep["mre"]) * 100.0, 2),
            "failed_clips": failed,
        }
        assert r == 0, f"Multi-setting LK average-rank shortcut {vname} passed! {results[vname]}"
    return {
        "cal_avg_ranks": [round(float(x), 3) for x in c_r],
        "test_avg_ranks": {cid: round(float(x), 3) for cid, x in zip(ids, t_r)},
        "variants": results,
    }


def main() -> int:
    vid = load_video_rgb(MP4_PATH)
    feats, pred_obj, fit_params = solve_from_video(vid)
    reward, report = grade_prediction(pred_obj)

    print(
        f"CALIBRATION-ONLY SOLVER REWARD: {reward} | order_exact={report['order_exact_match']} "
        f"| MRE={report['mre']*100:.2f}% | all_clips_ok={report['all_clips_within_tol']} "
        f"| Hertzian alpha={fit_params['alpha']} K={fit_params['K']}",
        flush=True,
    )
    for cid in report["expected_order"]:
        d = report["per_clip"][cid]
        f = feats[cid]
        print(
            f"  {cid}: eps={f['eps_comp']:.5f} valid={f['valid_grid_frames']}/60 "
            f"| pred={d['pred_n']:6.2f} N vs gt={d['gt_n']:6.2f} N "
            f"(abs={d['abs_err_n']:4.2f} N, rel={d['rel_err']*100:5.2f}%, ok={d['ok']})",
            flush=True,
        )

    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    gt_order = gt["ascending_normal_force_order"]
    gt_forces = gt["peak_normal_forces_n"]
    gt_vals_sorted = np.array([gt_forces[c] for c in gt_order], dtype=float)
    c1, c2 = 5.12, 26.65

    # 1. Exact 100-setting LK optical-flow average-rank baseline (7 variants)
    lk_avgrank = audit_multisetting_lk_avgrank(MP4_PATH, c1, c2)

    # 2. Integer joint-rank shortcuts (assuming perfect oracle 8-clip joint ranking)
    joint = [("CAL", "CAL_00", 0.0), ("CAL", "CAL_01", c1), ("CAL", "CAL_02", c2)] + [
        ("TEST", cid, float(gt_forces[cid])) for cid in gt_order
    ]
    joint.sort(key=lambda x: x[2])
    cal_r = np.array([i for i, (kind, _, _) in enumerate(joint) if kind == "CAL"], dtype=float)
    cal_f = np.array([v for kind, _, v in joint if kind == "CAL"], dtype=float)
    test_r = np.array([i for i, (kind, _, _) in enumerate(joint) if kind == "TEST"], dtype=float)

    def joint_pw(r_arr: np.ndarray, power: float = 1.0) -> np.ndarray:
        out = []
        for r in r_arr:
            j = max(0, min(int(np.searchsorted(cal_r, r, side="right")) - 1, len(cal_r) - 2))
            u_r = (r - cal_r[j]) / (cal_r[j + 1] - cal_r[j])
            out.append(cal_f[j] + (cal_f[j + 1] - cal_f[j]) * (u_r ** power))
        return np.array(out, dtype=float)

    p_rank = np.poly1d(np.polyfit(np.log(cal_r[1:]), np.log(cal_f[1:]), 1))
    joint_shortcuts = {
        "joint_pw_linear": joint_pw(test_r, 1.0),
        "joint_pw_clamp": np.interp(test_r, cal_r, cal_f),
        "joint_pw_sqrt": joint_pw(test_r, 0.5),
        "joint_pw_quad": joint_pw(test_r, 2.0),
        "joint_global_lin": (cal_f[-1] / cal_r[-1]) * test_r,
        "joint_pow_rank": np.exp(p_rank(np.log(test_r))),
        "joint_ols_lin": np.poly1d(np.polyfit(cal_r, cal_f, 1))(test_r),
        "joint_ols_sqrt": np.poly1d(np.polyfit(np.sqrt(cal_r), cal_f, 1))(np.sqrt(test_r)),
    }
    best_p_joint = min(
        (float(np.mean(np.abs(joint_pw(test_r, p) - gt_vals_sorted) / gt_vals_sorted)), p)
        for p in np.linspace(0.05, 8.0, 200)
    )[1]
    joint_shortcuts[f"joint_pw_pow_best_p={best_p_joint:.2f}"] = joint_pw(test_r, best_p_joint)
    for p in np.linspace(0.05, 8.0, 200):
        vals = joint_pw(test_r, p)
        rels = np.abs(vals - gt_vals_sorted) / gt_vals_sorted
        abss = np.abs(vals - gt_vals_sorted)
        assert not (
            rels.mean() <= 0.10 + 1e-9 and all(r <= 0.20 + 1e-9 or a <= 2.00 + 1e-9 for r, a in zip(rels, abss))
        ), f"joint_pw_pow(p={p:.3f}) unexpectedly passed!"

    # 3. Standalone rank-only curves across CLIP_01..CLIP_05
    n_test = len(gt_order)
    ks = np.arange(n_test, dtype=float)
    u = ks / (n_test - 1)
    standalone_shortcuts = {
        "evenly_spaced_k_over_5_times_CAL02": c2 * (ks + 1.0) / n_test,
        "linspace_CAL01_to_CAL02": c1 + (c2 - c1) * u,
        "sqrt_CAL01_to_CAL02": c1 + (c2 - c1) * np.sqrt(u),
        "sqrt_0_to_CAL02": c2 * np.sqrt((ks + 1.0) / n_test),
        "cbrt_CAL01_to_CAL02": c1 + (c2 - c1) * (u ** (1.0 / 3.0)),
        "log_CAL01_to_CAL02": c1 + (c2 - c1) * np.log1p(ks) / np.log(n_test),
        "quad_CAL01_to_CAL02": c1 + (c2 - c1) * (u ** 2),
        "geomspace_CAL01_to_CAL02": np.geomspace(c1, c2, n_test),
        "smoothstep_CAL01_to_CAL02": c1 + (c2 - c1) * (3.0 * u ** 2 - 2.0 * u ** 3),
        "cosine_CAL01_to_CAL02": c1 + (c2 - c1) * 0.5 * (1.0 - np.cos(np.pi * u)),
        "linspace_true_min_to_true_max": np.linspace(gt_vals_sorted[0], gt_vals_sorted[-1], n_test),
        "oracle_best_linear_in_rank": np.poly1d(np.polyfit(ks, gt_vals_sorted, 1))(ks),
    }
    for p in np.linspace(0.05, 8.0, 200):
        vals = c1 + (c2 - c1) * (u ** p)
        rels = np.abs(vals - gt_vals_sorted) / gt_vals_sorted
        abss = np.abs(vals - gt_vals_sorted)
        assert not (
            rels.mean() <= 0.10 + 1e-9 and all(r <= 0.20 + 1e-9 or a <= 2.00 + 1e-9 for r, a in zip(rels, abss))
        ), f"std_pow_CAL(p={p:.3f}) unexpectedly passed!"

    shortcut_audit = {}
    for sname, vals in {**joint_shortcuts, **standalone_shortcuts}.items():
        spred = {
            "ascending_normal_force_order": list(gt_order),
            "peak_normal_forces_n": {cid: round(float(v), 3) for cid, v in zip(gt_order, vals)},
        }
        sr, srep = grade_prediction(spred)
        failed_clips = [c for c, d in srep["per_clip"].items() if not d["ok"]]
        shortcut_audit[sname] = {
            "reward": sr,
            "mre_pct": round(float(srep["mre"]) * 100.0, 2),
            "all_clips_within_tol": srep["all_clips_within_tol"],
            "failed_clips": failed_clips,
        }
        assert sr == 0, f"Shortcut {sname} unexpectedly passed! {shortcut_audit[sname]}"

    out = {
        "method": "Zero-leakage pure 2-parameter Hertzian power-law elastography (F_n = K * eps_comp^alpha on 3-frame median-filtered 63-marker perimeter-to-interior compression ratio eps_comp, uniquely solved from endpoint anchors CAL_01=5.12 N and CAL_02=26.65 N with CAL_00=(0,0) and zero blend weights; decoded with ffmpeg -sws_flags bitexact+accurate_rnd for x86_64/aarch64 parity)",
        "hertzian_fit": fit_params,
        "features": feats,
        "prediction": pred_obj,
        "verifier_reward": reward,
        "verifier_report": report,
        "multisetting_lk_avgrank_audit": lk_avgrank,
        "joint_and_standalone_rank_shortcut_audit": shortcut_audit,
    }
    out_path = TASK_DIR / "authoring" / "calibration_solver_report.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    print("\n100-SETTING LK AVERAGE-RANK AUDIT (ALL 7 VARIANTS MUST BE REWARD=0):", flush=True)
    for k, v in lk_avgrank["variants"].items():
        print(f"  {k:26s}: reward={v['reward']} ord={v['order_exact_match']} MRE={v['mre_pct']:6.2f}% failed_clips={v['failed_clips']}", flush=True)
    print("\nINTEGER JOINT-RANK & STANDALONE SHORTCUT AUDIT (ALL 21 MUST BE REWARD=0):", flush=True)
    for k, v in shortcut_audit.items():
        print(f"  {k:36s}: reward={v['reward']} MRE={v['mre_pct']:6.2f}% failed_clips={v['failed_clips']}", flush=True)
    assert reward == 1, f"Calibration-only solver failed: {report}"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
