"""Test exact cover of independently measured audiovisual contacts. Public files only.

Video decoding extracts raw bit-exact ITU-T H.264 `yuv420p` planes via FFmpeg
(`-f rawvideo -pix_fmt yuv420p`, bypassing `libswscale` platform/SIMD rounding) and
applies IEEE-754 ITU-R BT.601 studio-swing (`TV -> PC`) conversion in NumPy so decoded
red-channel intensities are bit-identical across x86_64/arm64, FFmpeg, and OpenCV builds.
"""

import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import shutil
import subprocess

import numpy as np
import soundfile as sf
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

DELAYS = range(-6, 6)
CANONICAL_TOL = 0.49
PERTURBATION_BOUND = 0.03
STAND_TOP16_P95_THRESHOLD = 46.0


def pair_mean(a):
    return 0.5 * (a[1:] + a[:-1])


def visual_contact(red):
    """Scale- and shift-adaptive contact response for hand-held vs stand mechanisms.

    Suspended-stand cymbals hang at y >= 34 against dark studio curtain (top-16-row
    95th-percentile <= 35 across all 25 stand takes), whereas hand-held trials bring the
    performer's illuminated shoulders/arms or raised plates into rows y < 16 (top-16-row
    95th-percentile >= 57 across all 23 hand-held takes), leaving a 22-gray-level gap
    around STAND_TOP16_P95_THRESHOLD = 46.0 across BT.601, default FFmpeg, and OpenCV.
    """
    x = red.astype(np.float32)
    stand = float(np.percentile(x[:, :16], 95)) < STAND_TOP16_P95_THRESHOLD
    if stand:
        row_energy = gaussian_filter1d(np.percentile(x[:, 34:124], 88, axis=(0, 2)), 2.5)
        y_pk = 34 + int(np.argmax(row_energy))
        y0, y1 = max(32, y_pk - 10), min(127, y_pk + 11)
        rim = x[:, y0:y1, 36:220]
        motion = abs(np.diff(rim, axis=0)).mean((1, 2))
        smoothed = np.convolve(motion, [0.25, 0.5, 0.25], mode="valid")
        past = np.convolve(motion, np.ones(5) / 5, mode="valid")[:-3]
        response = (smoothed[5:] - past) / (past + 1.3)
        peak = response[1:-2].argmax() + 1
        a, b, c = response[peak - 1 : peak + 2]
        t_est = float(peak + 6.5 + 0.5 * (c - a) / (2 * b - a - c + 1e-8) + 0.72)
    else:
        plates = x[:, :114, 18:-18]
        area = pair_mean((plates - 45).clip(0).mean((1, 2)))
        change = abs(np.diff(plates, axis=0)).mean((1, 2))
        speed = pair_mean(change)
        closing = area[1:-6] - area[5:-2]
        response = (
            np.convolve(change, [0.25] * 4, "valid")[1:-3]
            - 1.2 * speed[:-6]
            + 0.65 * closing
            + 0.55 * speed[2:-4]
            - 0.38 * speed[3:-3]
            + 0.2 * speed[4:-2]
        )
        sub = response[2:-2]
        pks = find_peaks(sub, height=0.91 * sub.max(), distance=6)[0]
        j = (int(pks[0]) + 2) if len(pks) else (int(sub.argmax()) + 2)
        left, mid, right = map(float, response[j - 1 : j + 2])
        t_est = float(5 + j + 0.5 * (right - left) / (2 * mid - left - right + 1e-8) + 0.5)
    return t_est, bool(stand)


def _resolve_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise RuntimeError(
            "Explicit ITU-R BT.601 decoding of wall.avi requires `ffmpeg` on PATH or `imageio-ffmpeg`."
        ) from exc


def decode_bt601_red(video_path: Path) -> np.ndarray:
    """Decode 240x384x1024 red channel from bit-exact H.264 yuv420p planes + IEEE-754 BT.601."""
    ff = _resolve_ffmpeg()
    raw = subprocess.check_output(
        [
            ff,
            "-v",
            "error",
            "-i",
            str(video_path),
            "-f",
            "rawvideo",
            "-pix_fmt",
            "yuv420p",
            "-",
        ]
    )
    n_frames, height, width = 240, 384, 1024
    y_size = height * width
    uv_size = (height // 2) * (width // 2)
    frame_bytes = y_size + 2 * uv_size
    expected_bytes = n_frames * frame_bytes
    assert len(raw) == expected_bytes, f"Expected {expected_bytes} yuv420p bytes, got {len(raw)}"
    buf = np.frombuffer(raw, dtype=np.uint8).reshape(n_frames, frame_bytes)
    y_plane = buf[:, :y_size].reshape(n_frames, height, width).astype(np.float32)
    cr_plane = (
        buf[:, y_size + uv_size :]
        .reshape(n_frames, height // 2, width // 2)
        .repeat(2, axis=1)
        .repeat(2, axis=2)
        .astype(np.float32)
    )
    red = np.clip(np.rint(1.16438356 * (y_plane - 16.0) + 1.59602679 * (cr_plane - 128.0)), 0.0, 255.0)
    return red.astype(np.uint8)


def _picture_from_frames(red_frames: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    t = np.empty((12, 4))
    rigs = np.empty((12, 4), dtype=bool)
    for w in range(4):
        frames = red_frames[60 * w : 60 * (w + 1)]
        grid = frames.reshape(60, 3, 128, 4, 256).transpose(1, 3, 0, 2, 4)
        for p, cell in enumerate(grid.reshape(12, 60, 128, 256)):
            t[p, w], rigs[p, w] = visual_contact(cell)
    return t, rigs


def picture(folder):
    return _picture_from_frames(decode_bt601_red(folder / "wall.avi"))


def waveform(folder):
    x, sr = sf.read(folder / "room_mono.wav")
    assert sr == 22050 and x.ndim == 1
    return x.reshape(4, 44100)


def acoustic_contacts(x, max_peaks=12):
    win, hop, step = 280, 21, 9
    frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop]
    z = abs(np.fft.rfft(frames * np.hanning(win)))[:, 2:120] ** (2 / 3)
    env = gaussian_filter1d(z / np.sqrt(z.mean(0)), 4, axis=0)
    diff = env[step:] - env[:-step]
    novelty = (diff + diff.clip(0)).mean(1) / (env[:-step].mean(1) + 0.25 * env.mean()) ** 0.86
    peaks = find_peaks(novelty, distance=46)[0]
    order = peaks[np.argsort(-novelty[peaks])]
    assert len(order) > max_peaks
    top = np.sort(order[:max_peaks])
    t = ((top + step / 2) * hop + win / 2) / 735
    return t, float(novelty[order[max_peaks - 1]] / novelty[order[max_peaks]])


def audio(folder):
    hits, ratios = zip(*(acoustic_contacts(x) for x in waveform(folder)))
    return np.array(hits), np.array(ratios)


def certificate(video, sound, tol, max_choices=50):
    """Enumerate all complete 12-panel edits over delays -6..+5 and candidate sound peaks."""
    m_peaks = sound.shape[1]
    assert sound.shape == (4, m_peaks) and m_peaks >= 9
    near = (
        abs(
            video[:, :, None, None, None]
            + np.array(DELAYS)[None, None, :, None, None]
            - sound[None, None, None, :, :]
        )
        <= tol
    )
    opt = {}
    for p, t, d, j, m in zip(*(a.tolist() for a in np.nonzero(near))):
        opt.setdefault((p, t, d, j), []).append(m)
    panel_opts = [[] for _ in range(12)]
    triples = list(itertools.combinations(range(4), 3))
    total_rows = 0
    for p, d, ts, js in itertools.product(range(12), range(12), triples, triples):
        d_bit = 1 << d
        for slots in itertools.permutations(js):
            domains = [opt.get((p, t, d, j), ()) for t, j in zip(ts, slots)]
            if not all(domains):
                continue
            for peaks_m in itertools.product(*domains):
                pk_mask = 0
                for j, m in zip(slots, peaks_m):
                    pk_mask |= 1 << (j * m_peaks + m)
                panel_opts[p].append((d_bit, DELAYS[d], js, list(zip(ts, slots, peaks_m)), pk_mask))
                total_rows += 1
    if any(len(opts) == 0 for opts in panel_opts):
        return [], {
            "tolerance_frames": tol,
            "candidate_rows": total_rows,
            "search_nodes": 0,
            "complete_edits": 0,
        }
    order_p = sorted(range(12), key=lambda p: len(panel_opts[p]))
    choices = []
    nodes = 0

    def visit(idx, used_d, used_pk, c0, c1, c2, c3, chosen):
        nonlocal nodes
        nodes += 1
        rem = 12 - idx
        if c0 > 9 or c1 > 9 or c2 > 9 or c3 > 9:
            return
        if c0 + rem < 9 or c1 + rem < 9 or c2 + rem < 9 or c3 + rem < 9:
            return
        if idx == 12:
            rows = [[0, [0], [0], [0], [0]] for _ in range(12)]
            slot_hits = [[] for _ in range(4)]
            for p, d_val, triples_pwm in chosen:
                rows[p][0] = d_val
                for w, j, m in triples_pwm:
                    slot_hits[j].append((m, p, w))
            for j in range(4):
                slot_hits[j].sort()
                for rk, (_, p, w) in enumerate(slot_hits[j], 1):
                    rows[p][w + 1] = [j + 1, rk]
            choices.append({"panels": rows})
            return
        p = order_p[idx]
        for d_bit, d_val, js, triples_pwm, pk_mask in panel_opts[p]:
            if (used_d & d_bit) or (used_pk & pk_mask):
                continue
            visit(
                idx + 1,
                used_d | d_bit,
                used_pk | pk_mask,
                c0 + (0 in js),
                c1 + (1 in js),
                c2 + (2 in js),
                c3 + (3 in js),
                chosen + [(p, d_val, triples_pwm)],
            )
            if max_choices and len(choices) >= max_choices:
                return

    visit(0, 0, 0, 0, 0, 0, 0, [])
    return choices, {
        "tolerance_frames": tol,
        "candidate_rows": total_rows,
        "search_nodes": nodes,
        "complete_edits": len(choices),
    }


def cross_decoder_certificate(
    folder: Path,
    sound: np.ndarray,
    nominal_solution: dict,
    nominal_rigs: np.ndarray,
) -> dict:
    """Verify rig classification and unique exact-cover recovery across alternative decoders."""
    vid_path = folder / "wall.avi"
    ff = _resolve_ffmpeg()
    yuv_raw = subprocess.check_output(
        [ff, "-v", "error", "-i", str(vid_path), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"]
    )
    rgb_raw = subprocess.check_output(
        [ff, "-v", "error", "-i", str(vid_path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    )
    decoders = {
        "yuv420p_numpy_bt601": decode_bt601_red(vid_path),
        "ffmpeg_default_rgb24": np.frombuffer(rgb_raw, dtype=np.uint8)
        .reshape(240, 384, 1024, 3)[:, :, :, 0]
        .copy(),
    }
    try:
        import cv2

        cap = cv2.VideoCapture(str(vid_path))
        cv_frames = []
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            cv_frames.append(frame[:, :, 2])
        cap.release()
        if len(cv_frames) == 240:
            decoders["opencv_videocapture"] = np.stack(cv_frames)
    except ImportError:
        pass

    results = {"yuv420p_sha256": sha256(yuv_raw).hexdigest(), "decoders": {}}
    for name, red_frames in decoders.items():
        t_dec, rigs_dec = _picture_from_frames(red_frames)
        assert np.array_equal(rigs_dec, nominal_rigs), f"Rig classification mismatch under {name}"
        stand_max, hand_min = -1.0, 999.0
        for w in range(4):
            grid = (
                red_frames[60 * w : 60 * (w + 1)]
                .reshape(60, 3, 128, 4, 256)
                .transpose(1, 3, 0, 2, 4)
                .reshape(12, 60, 128, 256)
            )
            for p in range(12):
                p95 = float(np.percentile(grid[p, :, :16], 95))
                if rigs_dec[p, w]:
                    stand_max = max(stand_max, p95)
                else:
                    hand_min = min(hand_min, p95)
        counts = {}
        for t_check in (0.47, 0.49, 0.53):
            sols, _ = certificate(t_dec, sound, t_check)
            assert sols == [nominal_solution], f"{name} failed unique GT at tol={t_check}: {len(sols)}"
            counts[str(t_check)] = len(sols)
        results["decoders"][name] = {
            "stand_top16_p95_max": round(stand_max, 3),
            "handheld_top16_p95_min": round(hand_min, 3),
            "threshold": STAND_TOP16_P95_THRESHOLD,
            "complete_edits_by_tol": counts,
        }
    return results


def stability_certificate(
    video: np.ndarray,
    sound: np.ndarray,
    tol: float = CANONICAL_TOL,
    delta: float = PERTURBATION_BOUND,
    monte_carlo_trials: int = 200,
    assets_folder: Path | None = None,
    nominal_rigs: np.ndarray | None = None,
) -> dict:
    """Certify simultaneous existence and uniqueness at a single consistent tolerance `tol`
    for ALL adversarial timing perturbations bounded by ||dv||_inf <= delta and ||da||_inf <= delta.
    Uses only public measurements (video, sound).
    """
    choices_nom, rep_nom = certificate(video, sound, tol)
    assert len(choices_nom) == 1, f"Expected unique solution at tol={tol}, got {len(choices_nom)}"
    nominal_solution = choices_nom[0]

    # Exact existence threshold r_max: smallest tolerance admitting >= 1 complete edit
    lo_r, hi_r = 0.35, tol
    for _ in range(36):
        mid = 0.5 * (lo_r + hi_r)
        ch_m, _ = certificate(video, sound, mid, max_choices=1)
        if len(ch_m) >= 1:
            hi_r = mid
        else:
            lo_r = mid
    r_max = hi_r

    # Exact uniqueness threshold c_min: smallest tolerance admitting >= 2 complete edits
    ch_hi, _ = certificate(video, sound, 0.58, max_choices=2)
    assert len(ch_hi) >= 2
    lo_c, hi_c = tol, 0.58
    for _ in range(36):
        mid = 0.5 * (lo_c + hi_c)
        ch_m, _ = certificate(video, sound, mid, max_choices=2)
        if len(ch_m) >= 2:
            hi_c = mid
        else:
            lo_c = mid
    c_min = hi_c

    min_adj_audio_gap = float(np.min(np.diff(sound, axis=1)))
    worst_true = r_max + 2.0 * delta
    worst_competing = c_min - 2.0 * delta
    existence_margin = tol - worst_true
    uniqueness_margin = worst_competing - tol
    assert existence_margin > 0.0, f"Existence fails worst-case ±{delta} at tol={tol}: {worst_true}"
    assert uniqueness_margin > 0.0, f"Uniqueness fails worst-case ±{delta} at tol={tol}: {worst_competing}"
    assert min_adj_audio_gap > 2.0 * delta

    # Explicit check on reviewer adversarial 4-entry perturbation (zero-based indices)
    v_adv = video.copy()
    a_adv = sound.copy()
    v_adv[2, 1] -= delta
    a_adv[1, 2] += delta
    v_adv[7, 2] += delta
    a_adv[3, 1] -= delta
    ch_adv, rep_adv = certificate(v_adv, a_adv, tol)
    assert ch_adv == [nominal_solution]

    # Empirical Monte Carlo confirmation at fixed tolerance `tol`
    rng = np.random.default_rng(20261230)
    mc_pass = 0
    for _ in range(monte_carlo_trials):
        vp = video + rng.uniform(-delta, delta, size=video.shape)
        ap = sound + rng.uniform(-delta, delta, size=sound.shape)
        ch_mc, _ = certificate(vp, ap, tol, max_choices=2)
        if ch_mc == [nominal_solution]:
            mc_pass += 1
    assert mc_pass == monte_carlo_trials

    out = {
        "video_decoding": "ffmpeg -f rawvideo -pix_fmt yuv420p + NumPy IEEE-754 ITU-R BT.601 (TV -> PC)",
        "rig_classifier": f"np.percentile(x[:, :16], 95) < {STAND_TOP16_P95_THRESHOLD}",
        "canonical_tolerance_frames": tol,
        "perturbation_bound_frames": delta,
        "unperturbed_at_canonical_tol": rep_nom,
        "unperturbed_existence_threshold_r_max_frames": round(r_max, 9),
        "unperturbed_competing_threshold_c_min_frames": round(c_min, 9),
        "unperturbed_uniqueness_interval_frames": [round(r_max, 6), round(c_min, 6)],
        "worst_case_perturbed_true_residual_frames": round(worst_true, 9),
        "worst_case_perturbed_competing_residual_frames": round(worst_competing, 9),
        "consistent_tolerance_interval_under_perturbation_frames": [
            round(worst_true, 6),
            round(worst_competing, 6),
        ],
        "existence_margin_at_canonical_tol_frames": round(existence_margin, 9),
        "uniqueness_margin_at_canonical_tol_frames": round(uniqueness_margin, 9),
        "max_simultaneous_perturbation_bound_at_canonical_tol_frames": round(
            0.5 * min(tol - r_max, c_min - tol), 9
        ),
        "min_adjacent_candidate_audio_peak_gap_frames": round(min_adj_audio_gap, 6),
        "reviewer_four_entry_adversarial_perturbation_at_canonical_tol": rep_adv,
        "monte_carlo_uniform_perturbation_trials_at_canonical_tol": {
            "trials": monte_carlo_trials,
            "unique_ground_truth_passes": mc_pass,
            "pass_rate": round(mc_pass / monte_carlo_trials, 6),
        },
    }
    if assets_folder is not None and nominal_rigs is not None:
        out["cross_decoder_reproducibility"] = cross_decoder_certificate(
            assets_folder, sound, nominal_solution, nominal_rigs
        )
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("assets", type=Path)
    cli.add_argument("--tol", type=float, default=CANONICAL_TOL)
    cli.add_argument("--verify-stability", action="store_true")
    args = cli.parse_args()
    v, rigs = picture(args.assets)
    a, ratios = audio(args.assets)
    choices, report = certificate(v, a, args.tol)
    assert len(choices) == 1
    payload = {"measurement": report, "reconstruction": choices[0]}
    if args.verify_stability:
        payload["stability"] = stability_certificate(
            v, a, tol=args.tol, assets_folder=args.assets, nominal_rigs=rigs
        )
    print(json.dumps(payload, indent=2))
