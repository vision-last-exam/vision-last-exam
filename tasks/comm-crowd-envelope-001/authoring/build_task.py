#!/usr/bin/env python3
"""Build the VLE crowd-envelope deinterleaving task from LibriSpeech dev-clean.

Source audio: 12 speaker-disjoint LibriSpeech dev-clean utterances (CC BY 4.0),
with their official normalized transcripts.  Each utterance's low-frequency
(0-8 Hz) energy contour is extracted deterministically and resampled to a whole
number of 0.5 s time slices.  The task video is a controlled synthetic
visualization: a diagonal ripple field whose spatial mean luminance carries the
mixed scalar envelope of an 8-speaker time-multiplexed sparse-activation plan.

The puzzle: 8 speaker channels S1..S8 each read a distinct one of 12 candidate
utterances (4 decoys); at most one speaker is active in each of 32 slices, and
each speaker's utterance advances only during its own active slices.  The video
only preserves the mixed scalar slice-mean envelope y_t = gain[speaker] *
slice_energy[candidate][j].  With compact energy-duration fingerprints,
per-slice local matching is ambiguous; the global order/injection constraints
select a unique active matrix and utterance assignment (verified by exhaustive
DFS at build time).
"""
import argparse
import json
import math
import subprocess
from collections import defaultdict
from pathlib import Path

import numpy as np

TASK_ID = "comm-crowd-envelope-001"
FPS = 24
SLICE_FRAMES = 12
SLICE_SEC = 0.5
TOTAL_SLICES = 32
WIDTH, HEIGHT = 192, 96
BASE, SCALE, CARRIER = 60.0, 100.0, 50.0
ENV_FLOOR, ENV_SPAN = 0.08, 0.64
ORACLE_TOL = 9e-4
STRONG_TOL = 1.5e-3

GAINS = {
    "S1": 0.57,
    "S2": 1.12,
    "S3": 0.69,
    "S4": 1.24,
    "S5": 0.83,
    "S6": 0.61,
    "S7": 1.18,
    "S8": 0.95,
}
K_BUCKETS = (3, 4, 5, 6)
PER_K = 3


def flac_duration(path: Path) -> float:
    """Read sample rate and total samples from a FLAC STREAMINFO header."""
    head = path.read_bytes()[:42]
    if head[:4] != b"fLaC":
        raise RuntimeError(f"not a FLAC file: {path}")
    payload = head[8:42]
    v = int.from_bytes(payload[10:18], "big")
    sr = v >> 44
    total = v & ((1 << 36) - 1)
    if sr <= 0 or total <= 0:
        raise RuntimeError(f"bad STREAMINFO in {path}")
    return total / sr


def decode_audio(path: Path, sr: int = 16000) -> np.ndarray:
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le",
         "-ac", "1", "-ar", str(sr), "-"],
        capture_output=True, check=True,
    )
    return np.frombuffer(proc.stdout, dtype=np.float32).astype(np.float64)


def lowpass_envelope(e: np.ndarray, fs: float = 100.0, cutoff: float = 8.0) -> np.ndarray:
    spec = np.fft.rfft(e)
    freqs = np.fft.rfftfreq(len(e), d=1.0 / fs)
    spec[freqs > cutoff] = 0.0
    return np.maximum(np.fft.irfft(spec, n=len(e)), 0.0)


def utterance_envelope(flac: Path, k: int, sr: int = 16000) -> np.ndarray:
    audio = decode_audio(flac, sr)
    win, hop = int(0.04 * sr), int(0.01 * sr)
    if len(audio) < win:
        raise RuntimeError(f"audio too short: {flac}")
    n = 1 + (len(audio) - win) // hop
    idx = np.arange(n)[:, None] * hop + np.arange(win)[None, :]
    e = np.sqrt(np.mean(audio[idx] ** 2, axis=1) + 1e-12)
    keep = np.where(e > 0.02 * e.max())[0]
    if len(keep) < 2:
        raise RuntimeError(f"no voiced region: {flac}")
    e = lowpass_envelope(e[keep[0]:keep[-1] + 1])
    x_old = np.linspace(0.0, 1.0, len(e))
    x_new = np.linspace(0.0, 1.0, k * SLICE_FRAMES)
    r = np.interp(x_new, x_old, e)
    if r.max() <= 0:
        raise RuntimeError(f"degenerate envelope: {flac}")
    return (ENV_FLOOR + ENV_SPAN * (r / r.max())).astype(np.float64)


def read_transcripts(root: Path):
    trans = {}
    for tp in sorted(root.rglob("*.trans.txt")):
        for line in tp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            uid, text = line.split(" ", 1)
            trans[uid] = text.strip()
    return trans


def select_candidates(root: Path, seed: int):
    trans = read_transcripts(root)
    by_k = defaultdict(list)
    for flac in sorted(root.rglob("*.flac")):
        uid = flac.stem
        if uid not in trans:
            continue
        dur = flac_duration(flac)
        k = int(np.floor(dur / SLICE_SEC + 0.5))
        words = len(trans[uid].split())
        if k in K_BUCKETS and 3 <= words <= 20:
            by_k[k].append({
                "utterance": uid,
                "speaker": uid.split("-")[0],
                "chapter": uid.split("-")[1],
                "flac": flac,
                "text": trans[uid],
                "raw_duration_s": round(dur, 4),
                "k": k,
                "word_count": words,
            })
    for k in K_BUCKETS:
        if len({x["speaker"] for x in by_k[k]}) < PER_K:
            raise RuntimeError(f"not enough speakers for k={k}")

    rng = np.random.default_rng(seed)
    used_speakers = set()
    selected = []
    for k in K_BUCKETS:
        by_speaker = defaultdict(list)
        for item in sorted(by_k[k], key=lambda x: x["utterance"]):
            by_speaker[item["speaker"]].append(item)
        speakers = sorted(by_speaker)
        rng.shuffle(speakers)
        picked = 0
        for spk in speakers:
            if spk in used_speakers:
                continue
            items = by_speaker[spk]
            item = dict(items[int(rng.integers(len(items)))])
            item["k"] = k
            selected.append(item)
            used_speakers.add(spk)
            picked += 1
            if picked == PER_K:
                break
        if picked != PER_K:
            raise RuntimeError(f"failed to select {PER_K} candidates for k={k}")
    if len(selected) != 12 or len(used_speakers) != 12:
        raise RuntimeError("candidate selection is not 12 speaker-disjoint utterances")
    rng.shuffle(selected)
    for i, item in enumerate(selected, 1):
        item["utterance_id"] = f"U{i:02d}"
        item["envelope"] = utterance_envelope(item["flac"], item["k"])
        item["slice_energy"] = [
            round(float(item["envelope"][j * SLICE_FRAMES:(j + 1) * SLICE_FRAMES].mean()), 6)
            for j in range(item["k"])
        ]
    return selected


def render_segment_envelopes(frame_env):
    """Render scalar frame envelopes a_f to uint8 diagonal ripple frames."""
    n = len(frame_env)
    frames = np.empty((n, HEIGHT, WIDTH), dtype=np.uint8)
    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
    spatial = xx / 16.0 + yy / 24.0
    for f, a in enumerate(frame_env):
        pat = np.cos(2.0 * np.pi * (spatial - f / 12.0))
        val = BASE + SCALE * float(a) + CARRIER * pat
        frames[f] = np.clip(np.floor(val + 0.5), 0, 255).astype(np.uint8)
    return frames


def extract_frame_envelopes(frames: np.ndarray) -> np.ndarray:
    means = frames.reshape(len(frames), -1).astype(np.float64).mean(axis=1)
    return (means - BASE) / SCALE


def encode_lossless_mkv(frames: np.ndarray, out_path: Path) -> None:
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-threads", "1", "-fflags", "+bitexact",
        "-f", "rawvideo", "-pix_fmt", "gray",
        "-s", f"{frames.shape[2]}x{frames.shape[1]}",
        "-r", f"{FPS:.4f}", "-i", "-",
        "-an", "-map_metadata", "-1", "-c:v", "ffv1", "-level", "3",
        "-pix_fmt", "gray", str(out_path),
    ]
    proc = subprocess.run(cmd, input=frames.tobytes(), capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg encode failed: {proc.stderr.decode('utf-8', 'ignore')}")


def decode_lossless_mkv(path: Path) -> np.ndarray:
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo",
         "-pix_fmt", "gray", "-"],
        capture_output=True, check=True,
    )
    return np.frombuffer(proc.stdout, dtype=np.uint8).reshape(-1, HEIGHT, WIDTH)


def solve_unique(y, candidates, gains, tol, max_solutions=2, node_limit=5_000_000):
    """Exhaustive DFS over all speaker/candidate segment plans within tolerance."""
    n_speakers = len(gains)
    n_cands = len(candidates)
    ks = [c["k"] for c in candidates]
    t_total = len(y)
    matches = []
    for t in range(t_total):
        mt = []
        for n in range(n_speakers):
            for m in range(n_cands):
                for j in range(ks[m]):
                    if abs(y[t] - gains[n] * candidates[m]["s"][j]) <= tol:
                        mt.append((n, m, j))
        matches.append(mt)

    solutions = []
    assigned = [-1] * n_speakers
    progress = [0] * n_speakers
    used = [False] * n_cands
    seq = [0] * t_total
    nodes = [0]

    def dfs(t):
        if len(solutions) >= max_solutions:
            return
        nodes[0] += 1
        if nodes[0] > node_limit:
            raise RuntimeError(f"uniqueness search exceeded node limit at t={t}")
        if t == t_total:
            if all(assigned[n] >= 0 and progress[n] == ks[assigned[n]]
                   for n in range(n_speakers)):
                solutions.append((list(seq), list(assigned)))
            return
        for n, m, j in matches[t]:
            if len(solutions) >= max_solutions:
                return
            if assigned[n] >= 0:
                if assigned[n] != m or progress[n] != j:
                    continue
                progress[n] += 1
                seq[t] = n
                dfs(t + 1)
                progress[n] -= 1
            else:
                if used[m] or j != 0:
                    continue
                assigned[n] = m
                used[m] = True
                progress[n] = 1
                seq[t] = n
                dfs(t + 1)
                progress[n] = 0
                used[m] = False
                assigned[n] = -1

    dfs(0)
    return solutions, nodes[0]


def greedy_baseline(y, candidates, gains):
    """Naive per-slice nearest product, ignoring global constraints."""
    seq = []
    assign_counts = defaultdict(lambda: defaultdict(int))
    margins = []
    for t, yv in enumerate(y):
        best = None
        second = None
        for n in range(len(gains)):
            for m, c in enumerate(candidates):
                for j, e in enumerate(c["s"]):
                    d = abs(yv - gains[n] * e)
                    if best is None or d < best[0]:
                        second = best
                        best = (d, n, m, j)
                    elif second is None or d < second[0]:
                        second = (d, n, m, j)
        seq.append(best[1])
        assign_counts[best[1]][best[2]] += 1
        margins.append(best[0])
    assignment = {}
    for n in range(len(gains)):
        if assign_counts[n]:
            assignment[n] = max(assign_counts[n], key=assign_counts[n].get)
        else:
            assignment[n] = None
    return seq, assignment, margins


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--librispeech-dir", required=True,
                    help="path to extracted LibriSpeech/dev-clean")
    ap.add_argument("--seed", type=int, default=20270102)
    ap.add_argument("--out-root", required=True)
    args = ap.parse_args()

    root = Path(args.librispeech_dir).resolve()
    out_root = Path(args.out_root).resolve()
    authoring = out_root / "authoring"
    assets = out_root / "environment" / "assets"
    for d in (authoring, assets, out_root / "solution", out_root / "tests"):
        d.mkdir(parents=True, exist_ok=True)

    candidates = select_candidates(root, args.seed)
    if sum(1 for c in candidates if c["k"] == 3) != 3 or \
       sum(1 for c in candidates if c["k"] == 4) != 3 or \
       sum(1 for c in candidates if c["k"] == 5) != 3 or \
       sum(1 for c in candidates if c["k"] == 6) != 3:
        raise RuntimeError("duration quota mismatch")

    speaker_ids = [f"S{n}" for n in range(1, 9)]
    gains = [GAINS[s] for s in speaker_ids]
    by_k = defaultdict(list)
    for idx, c in enumerate(candidates):
        by_k[c["k"]].append(idx)

    # Assignment: all six k=3/k=4 candidates + one k=5 + one k=6 = 32 slices.
    rng_assign = np.random.default_rng(args.seed + 0x5A17)
    chosen_pool = list(by_k[3]) + list(by_k[4]) + [
        int(by_k[5][int(rng_assign.integers(len(by_k[5])))]),
        int(by_k[6][int(rng_assign.integers(len(by_k[6])))]),
    ]
    if len(chosen_pool) != 8 or sum(candidates[i]["k"] for i in chosen_pool) != TOTAL_SLICES:
        raise RuntimeError("assigned candidate duration sum mismatch")
    rng_assign.shuffle(chosen_pool)
    assign_idx = {speaker_ids[n]: int(chosen_pool[n]) for n in range(8)}
    assigned_ks = [candidates[assign_idx[s]]["k"] for s in speaker_ids]
    if sum(assigned_ks) != TOTAL_SLICES:
        raise RuntimeError("speaker duration sum mismatch")

    cand_s = [c["slice_energy"] for c in candidates]

    # Search deterministic interleaving seeds until the global plan is unique.
    chosen = None
    for attempt in range(500):
        rng_seq = np.random.default_rng(args.seed * 10000 + attempt)
        seq = []
        for n in range(8):
            seq.extend([n] * assigned_ks[n])
        seq = list(map(int, seq))
        rng_seq.shuffle(seq)
        seen = [0] * 8
        slice_info = []
        frame_env = []
        for t, n in enumerate(seq):
            sk = speaker_ids[n]
            m = assign_idx[sk]
            j = seen[n]
            seen[n] += 1
            seg = candidates[m]["envelope"][j * SLICE_FRAMES:(j + 1) * SLICE_FRAMES]
            frame_env.extend((gains[n] * seg).tolist())
            slice_info.append((n, m, j))
        if seen != assigned_ks:
            raise RuntimeError("active sequence does not consume all candidate slices")
        frames = render_segment_envelopes(frame_env)
        y = extract_frame_envelopes(frames).reshape(TOTAL_SLICES, SLICE_FRAMES).mean(axis=1)
        sols, nodes = solve_unique(y, [{"k": c["k"], "s": c["slice_energy"]} for c in candidates],
                                   gains, tol=STRONG_TOL, max_solutions=2)
        if len(sols) == 1:
            chosen = {
                "attempt": attempt, "seq": seq, "slice_info": slice_info,
                "frame_env": frame_env, "frames": frames, "y": y,
                "strong_nodes": nodes,
            }
            break
    if chosen is None:
        raise RuntimeError("no unique plan found within 500 interleaving seeds")

    seq = chosen["seq"]
    slice_info = chosen["slice_info"]
    frames = chosen["frames"]
    y = chosen["y"]

    active_matrix = {
        speaker_ids[n]: [int(x == n) for x in seq] for n in range(8)
    }
    utterance_assignment = {
        speaker_ids[n]: candidates[assign_idx[speaker_ids[n]]]["utterance_id"]
        for n in range(8)
    }
    gt = {
        "task": TASK_ID,
        "speaker_ids": speaker_ids,
        "utterance_ids": [c["utterance_id"] for c in candidates],
        "total_slices": TOTAL_SLICES,
        "active_matrix": active_matrix,
        "utterance_assignment": utterance_assignment,
    }

    # Public assets.
    (assets / "speakers.json").write_text(
        json.dumps({
            "speakers": [
                {"speaker_id": s, "gain": GAINS[s]} for s in speaker_ids
            ]
        }, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    (assets / "candidates.json").write_text(
        json.dumps({
            "utterances": [
                {
                    "utterance_id": c["utterance_id"],
                    "text": c["text"],
                    "duration_slices": c["k"],
                    "slice_energy": c["slice_energy"],
                }
                for c in candidates
            ]
        }, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n",
    )
    encode_lossless_mkv(frames, assets / "ripple.mkv")
    decoded = decode_lossless_mkv(assets / "ripple.mkv")
    if decoded.shape != frames.shape:
        raise RuntimeError("decoded frame shape mismatch")
    max_diff = int(np.abs(decoded.astype(np.int16) - frames.astype(np.int16)).max())
    if max_diff != 0:
        raise RuntimeError(f"lossless fidelity failed: max pixel diff {max_diff}")

    (out_root / "tests" / "gt.json").write_text(
        json.dumps(gt, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (out_root / "solution" / "oracle_params.json").write_text(
        json.dumps({
            "width": WIDTH,
            "height": HEIGHT,
            "frame_rate_fps": FPS,
            "slice_frames": SLICE_FRAMES,
            "slice_seconds": SLICE_SEC,
            "total_slices": TOTAL_SLICES,
            "base_luminance": BASE,
            "luminance_scale": SCALE,
            "carrier_amplitude": CARRIER,
            "tolerance": ORACLE_TOL,
        }, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )

    # Source mapping (authoring only).
    mapping = {
        "task": TASK_ID,
        "source": "LibriSpeech dev-clean (OpenSLR resource 12), CC BY 4.0",
        "seed": args.seed,
        "selection": {
            "pool": "all dev-clean utterances with 3<=round(raw_duration/0.5)<=6 and 3<=word_count<=20",
            "rule": "12 distinct speakers; 3 utterances per k in {3,4,5,6}; deterministic RNG seed %d; candidate IDs shuffled" % args.seed,
        },
        "envelope_processing": {
            "decode": "ffmpeg mono 16 kHz float32",
            "rms": "40 ms window, 10 ms hop (100 Hz envelope)",
            "trim": "first/last envelope sample above 2% of peak",
            "lowpass": "ideal FFT low-pass at 8 Hz",
            "resample": "linear resample to duration_slices*12 frame values",
            "normalization": "per-utterance max to 1, affine map to [0.08, 0.72]",
            "slice_energy": "arithmetic mean over each 12-frame slice, rounded to 6 decimals",
        },
        "candidates": [
            {
                "utterance_id": c["utterance_id"],
                "librispeech_utterance_id": c["utterance"],
                "source_speaker_id": c["speaker"],
                "chapter_id": c["chapter"],
                "raw_duration_s": c["raw_duration_s"],
                "duration_slices": c["k"],
                "word_count": c["word_count"],
                "text": c["text"],
                "slice_energy": c["slice_energy"],
                "assigned_speaker": next(
                    (s for s in speaker_ids if assign_idx[s] == i), None
                ),
            }
            for i, c in enumerate(candidates)
        ],
        "speaker_gains": GAINS,
        "active_sequence": [speaker_ids[n] for n in seq],
    }
    (authoring / "candidate_mapping.json").write_text(
        json.dumps(mapping, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n",
    )

    # Oracle check on the actual decoded video.
    y_dec = extract_frame_envelopes(decoded).reshape(TOTAL_SLICES, SLICE_FRAMES).mean(axis=1)
    cand_ref = [{"k": c["k"], "s": c["slice_energy"]} for c in candidates]
    sols_dec, nodes_dec = solve_unique(y_dec, cand_ref, gains, tol=ORACLE_TOL, max_solutions=2)
    if len(sols_dec) != 1:
        raise RuntimeError(f"oracle solve on decoded video found {len(sols_dec)} solutions")
    sol_seq, sol_assign = sols_dec[0]
    pred_matrix = {speaker_ids[n]: [int(x == n) for x in sol_seq] for n in range(8)}
    pred_assign = {
        speaker_ids[n]: candidates[sol_assign[n]]["utterance_id"] for n in range(8)
    }
    oracle_ok = (pred_matrix == active_matrix and pred_assign == utterance_assignment)
    if not oracle_ok:
        raise RuntimeError("oracle answer does not match ground truth")

    y_ref = np.array([gains[n] * candidates[m]["slice_energy"][j]
                      for n, m, j in slice_info])
    extract_err_max = float(np.max(np.abs(y_dec - y_ref)))
    extract_err_mean = float(np.mean(np.abs(y_dec - y_ref)))

    # Uniqueness / ambiguity audit on decoded observations.
    unique_audit = {}
    for tol in (3e-4, 6e-4, ORACLE_TOL, 1.2e-3, STRONG_TOL, 2e-3, 3e-3):
        sols, nodes = solve_unique(y_dec, cand_ref, gains, tol=tol, max_solutions=5)
        unique_audit[f"tol_{tol:.4g}"] = {
            "solution_count_capped_at_5": len(sols),
            "unique": len(sols) == 1,
            "nodes": nodes,
        }
    local_counts = []
    for t in range(TOTAL_SLICES):
        cnt = 0
        for n in range(8):
            for m, c in enumerate(candidates):
                for j in range(c["k"]):
                    if abs(y_dec[t] - gains[n] * c["slice_energy"][j]) <= ORACLE_TOL:
                        cnt += 1
        local_counts.append(cnt)

    # Naive greedy baseline (ignores global constraints).
    g_seq, g_assign, g_margins = greedy_baseline(y_dec, cand_ref, gains)
    greedy_cells = int(sum(
        int(g_seq[t] == n) == active_matrix[speaker_ids[n]][t]
        for t in range(TOTAL_SLICES) for n in range(8)
    ))
    gt_assign_idx = [int(utterance_assignment[s][1:]) - 1 for s in speaker_ids]
    greedy_assign_ok = sum(
        1 for n in range(8)
        if g_assign[n] is not None and g_assign[n] == gt_assign_idx[n]
    )
    greedy_reward = int(greedy_cells == TOTAL_SLICES * 8 and greedy_assign_ok == 8)

    # Duration-only (zero-media) ambiguity: count 8-subsets summing to 32.
    subset_count = 0
    for mask in range(1 << 12):
        if bin(mask).count("1") != 8:
            continue
        if sum(candidates[i]["k"] for i in range(12) if mask & (1 << i)) == TOTAL_SLICES:
            subset_count += 1
    log10_guess = (
        math.log10(math.factorial(12) / math.factorial(12 - 8))
        + math.log10(math.factorial(TOTAL_SLICES) / np.prod([math.factorial(k) for k in assigned_ks]))
    )

    assets_mb = sum(p.stat().st_size for p in assets.iterdir() if p.is_file()) / (1024 * 1024)
    report = {
        "task": TASK_ID,
        "source": {
            "corpus": "LibriSpeech dev-clean (OpenSLR resource 12), CC BY 4.0",
            "utterances": 12,
            "distinct_source_speakers": 12,
            "official_transcripts": True,
        },
        "video": {
            "resolution": f"{WIDTH}x{HEIGHT}",
            "fps": FPS,
            "frames": int(frames.shape[0]),
            "duration_sec": round(frames.shape[0] / FPS, 3),
            "total_slices": TOTAL_SLICES,
            "slice_frames": SLICE_FRAMES,
            "slice_seconds": SLICE_SEC,
            "codec": "FFV1 lossless grayscale MKV, 0 audio streams, metadata stripped",
            "max_codec_pixel_diff": max_diff,
            "assets_mib": round(assets_mb, 3),
        },
        "envelope_band": {
            "lowpass_cutoff_hz": 8.0,
            "fps": FPS,
            "nyquist_hz": FPS / 2.0,
            "speech_intelligible_band_preserved": False,
        },
        "plan": {
            "speaker_ids": speaker_ids,
            "gains": GAINS,
            "candidate_durations": {c["utterance_id"]: c["k"] for c in candidates},
            "assigned_durations": {s: candidates[assign_idx[s]]["k"] for s in speaker_ids},
            "interleaving_attempt": chosen["attempt"],
            "active_sequence": [speaker_ids[n] for n in seq],
            "utterance_assignment": utterance_assignment,
            "assignment_seed": args.seed,
        },
        "oracle": {
            "algorithm": "decode ripple video -> per-frame mean luminance -> slice-mean envelope -> exhaustive DFS matching gain*slice_energy in candidate order with injective speaker-candidate assignment",
            "reward": 1,
            "cells_correct": TOTAL_SLICES * 8,
            "cells_total": TOTAL_SLICES * 8,
            "assignments_correct": 8,
            "assignments_total": 8,
            "nodes_on_decoded_video": nodes_dec,
            "max_slice_extraction_error": extract_err_max,
            "mean_slice_extraction_error": extract_err_mean,
            "tolerance": ORACLE_TOL,
        },
        "uniqueness_audit": unique_audit,
        "local_ambiguity": {
            "local_matches_per_slice_min": int(min(local_counts)),
            "local_matches_per_slice_mean": round(float(np.mean(local_counts)), 3),
            "local_matches_per_slice_max": int(max(local_counts)),
            "note": "compact per-slice fingerprints match several (speaker,candidate,segment) products locally; only global order/injection constraints resolve them",
        },
        "anti_template_audit": {
            "greedy_per_slice_nearest": {
                "cells_correct": greedy_cells,
                "cells_total": TOTAL_SLICES * 8,
                "assignments_correct": greedy_assign_ok,
                "assignments_total": 8,
                "reward_if_submitted": greedy_reward,
                "max_nearest_distance": float(max(g_margins)),
            },
            "duration_only_subset_count_sum_32": int(subset_count),
            "zero_media_baseline_reward": 0,
            "random_guess_log10_probability_bound": round(float(-log10_guess), 2),
        },
    }
    (authoring / "保真与标定报告.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8", newline="\n",
    )

    print(json.dumps({
        "ok": True,
        "candidates": [
            {"id": c["utterance_id"], "k": c["k"], "text": c["text"],
             "slice_energy": c["slice_energy"]} for c in candidates
        ],
        "assignment": utterance_assignment,
        "active_sequence": [speaker_ids[n] for n in seq],
        "assets_mib": round(assets_mb, 3),
        "max_extract_err": extract_err_max,
        "uniqueness": unique_audit,
        "greedy_reward": greedy_reward,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
