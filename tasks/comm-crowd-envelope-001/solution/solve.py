#!/usr/bin/env python3
"""Reference solver for comm-crowd-envelope-001.

Steps:
1. Decode the lossless grayscale ripple video with ffmpeg.
2. Recover per-frame low-frequency envelope a_f from frame mean luminance:
   mean(frame_f) = base + scale * a_f (up to 8-bit rounding).
3. Average each 12-frame slice -> scalar observation y_t.
4. Exhaustively match y_t against gain[s] * slice_energy[u][j] under:
   - exactly one active speaker per slice,
   - each speaker uses one distinct candidate utterance,
   - each speaker's assigned candidate slices are consumed in chronological order.
   The verified task instance has a unique plan; emit it as /workspace/answer.json.
"""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np


def decode_video(path: Path, width: int, height: int) -> np.ndarray:
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo",
         "-pix_fmt", "gray", "-"],
        capture_output=True, check=True,
    )
    return np.frombuffer(proc.stdout, dtype=np.uint8).reshape(-1, height, width)


def solve_unique(y, candidates, gains, tol, max_solutions=2, node_limit=5_000_000):
    n_speakers = len(gains)
    n_cands = len(candidates)
    ks = [c["duration_slices"] for c in candidates]
    energies = [c["slice_energy"] for c in candidates]
    t_total = len(y)

    matches = []
    for t in range(t_total):
        mt = []
        for n in range(n_speakers):
            for m in range(n_cands):
                for j in range(ks[m]):
                    if abs(y[t] - gains[n] * energies[m][j]) <= tol:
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
            raise RuntimeError("constraint search exceeded node limit")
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


def solve(workspace: Path, params_path: Path):
    params = json.loads(params_path.read_text(encoding="utf-8"))
    width, height = int(params["width"]), int(params["height"])
    slice_frames = int(params["slice_frames"])
    total_slices = int(params["total_slices"])
    base = float(params["base_luminance"])
    scale = float(params["luminance_scale"])
    tol = float(params["tolerance"])

    speakers = json.loads((workspace / "speakers.json").read_text(encoding="utf-8"))["speakers"]
    candidates = json.loads((workspace / "candidates.json").read_text(encoding="utf-8"))["utterances"]
    speaker_ids = [s["speaker_id"] for s in speakers]
    gains = [float(s["gain"]) for s in speakers]

    frames = decode_video(workspace / "ripple.mkv", width, height)
    if frames.shape[0] != total_slices * slice_frames:
        raise RuntimeError(f"unexpected frame count: {frames.shape[0]}")
    frame_env = (frames.reshape(len(frames), -1).astype(np.float64).mean(axis=1) - base) / scale
    y = frame_env.reshape(total_slices, slice_frames).mean(axis=1)

    solutions, nodes = solve_unique(y, candidates, gains, tol=tol, max_solutions=2)
    if len(solutions) != 1:
        raise RuntimeError(f"expected unique plan, found {len(solutions)}")
    seq, assignment = solutions[0]

    answer = {
        "active_matrix": {
            speaker_ids[n]: [int(t == n) for t in seq] for n in range(len(speaker_ids))
        },
        "utterance_assignment": {
            speaker_ids[n]: candidates[assignment[n]]["utterance_id"]
            for n in range(len(speaker_ids))
        },
    }
    (workspace / "answer.json").write_text(
        json.dumps(answer, indent=2) + "\n", encoding="utf-8"
    )
    return answer, nodes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", default="/workspace")
    parser.add_argument("--params", default=str(Path(__file__).with_name("oracle_params.json")))
    args = parser.parse_args()
    answer, nodes = solve(Path(args.workspace), Path(args.params))
    print(f"solved unique plan in {nodes} search nodes; wrote {len(answer['active_matrix'])} rows")


if __name__ == "__main__":
    main()
