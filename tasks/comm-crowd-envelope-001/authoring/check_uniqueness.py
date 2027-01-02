#!/usr/bin/env python3
"""Uniqueness and synthetic counterexample audit for comm-crowd-envelope-001.

This script is authoring-only; it is not copied into the solver environment.
It verifies, on the actual decoded video:
  1. the sparse-activation + ordered-fingerprint + injective-assignment plan is
     unique (and equals tests/gt.json);
  2. local per-slice nearest matching is ambiguous (toy + real instance);
  3. relaxing the matching tolerance eventually produces a second plan
     (first tolerance threshold and the alternate plan are recorded);
  4. a synthetic counterexample with colliding fingerprints and equal gains has
     two valid global plans, while distinct fingerprints give one plan.

Run (inside a container with ffmpeg and numpy):
  python3 authoring/check_uniqueness.py --task-root . --out authoring/唯一性反例审计.json
"""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np


def decode_video(path, width, height):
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
            raise RuntimeError("uniqueness search exceeded node limit")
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task-root", default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    root = Path(args.task_root).resolve()
    out = Path(args.out) if args.out else root / "authoring" / "唯一性反例审计.json"

    params = json.loads((root / "solution" / "oracle_params.json").read_text(encoding="utf-8"))
    speakers = json.loads((root / "environment" / "assets" / "speakers.json").read_text(encoding="utf-8"))["speakers"]
    candidates = json.loads((root / "environment" / "assets" / "candidates.json").read_text(encoding="utf-8"))["utterances"]
    gt = json.loads((root / "tests" / "gt.json").read_text(encoding="utf-8"))

    width, height = int(params["width"]), int(params["height"])
    slice_frames = int(params["slice_frames"])
    total_slices = int(params["total_slices"])
    base, scale = float(params["base_luminance"]), float(params["luminance_scale"])
    tol = float(params["tolerance"])
    speaker_ids = [s["speaker_id"] for s in speakers]
    gains = [float(s["gain"]) for s in speakers]

    frames = decode_video(root / "environment" / "assets" / "ripple.mkv", width, height)
    frame_env = (frames.reshape(len(frames), -1).astype(np.float64).mean(axis=1) - base) / scale
    y = frame_env.reshape(total_slices, slice_frames).mean(axis=1)

    # 1. Unique solution on actual observations.
    sols, nodes = solve_unique(y, candidates, gains, tol=tol, max_solutions=3)
    pred = {
        "active_matrix": {speaker_ids[n]: [int(x == n) for x in sols[0][0]]
                          for n in range(len(speaker_ids))} if sols else None,
        "utterance_assignment": {speaker_ids[n]: candidates[sols[0][1][n]]["utterance_id"]
                                 for n in range(len(speaker_ids))} if sols else None,
    }
    actual_unique = len(sols) == 1 and pred["active_matrix"] == gt["active_matrix"] \
        and pred["utterance_assignment"] == gt["utterance_assignment"]

    # 2. Local per-slice ambiguity on the actual decoded observations.
    local_counts = []
    nearest_margins = []
    greedy_seq = []
    for t in range(total_slices):
        matches = []
        for n in range(len(gains)):
            for m, c in enumerate(candidates):
                for j, e in enumerate(c["slice_energy"]):
                    d = abs(y[t] - gains[n] * e)
                    matches.append((d, n, m, j))
        local_counts.append(sum(1 for d, *_ in matches if d <= tol))
        matches.sort()
        nearest_margins.append(matches[0][0])
        greedy_seq.append(matches[0][1])
    gt_seq = []
    for t in range(total_slices):
        for spk in speaker_ids:
            if gt["active_matrix"][spk][t] == 1:
                gt_seq.append(int(spk[1:]) - 1)
                break
    greedy_cells = sum(
        1 for t in range(total_slices)
        for n in range(len(gains))
        if int(greedy_seq[t] == n) == gt["active_matrix"][speaker_ids[n]][t]
    )

    # 3. Find the smallest tolerance at which a second global plan appears.
    threshold = None
    alternate = None
    tol_grid = [round(0.001 + 0.00005 * i, 6) for i in range(1, 81)]
    for tol_i in tol_grid:
        s_i, nodes_i = solve_unique(y, candidates, gains, tol=tol_i, max_solutions=3)
        if len(s_i) >= 2:
            threshold = tol_i
            alt = s_i[1]
            alternate = {
                "active_sequence": [speaker_ids[n] for n in alt[0]],
                "utterance_assignment": {
                    speaker_ids[n]: candidates[alt[1][n]]["utterance_id"]
                    for n in range(len(speaker_ids))
                },
                "nodes": nodes_i,
                "differs_from_gt": not (
                    [speaker_ids[n] for n in alt[0]] == [speaker_ids[n] for n in gt_seq]
                    and {speaker_ids[n]: candidates[alt[1][n]]["utterance_id"]
                         for n in range(len(speaker_ids))} == gt["utterance_assignment"]
                ),
            }
            break

    # 4a. Synthetic counterexample: colliding fingerprints + equal gains.
    toy_collide_cands = [
        {"duration_slices": 1, "slice_energy": [0.30]},
        {"duration_slices": 1, "slice_energy": [0.30]},
    ]
    toy_collide_sols, toy_collide_nodes = solve_unique(
        [0.30, 0.30], toy_collide_cands, [1.0, 1.0], tol=1e-9, max_solutions=5
    )
    # 4b. Positive control: distinct fingerprints give a unique plan.
    toy_distinct_cands = [
        {"duration_slices": 1, "slice_energy": [0.30]},
        {"duration_slices": 1, "slice_energy": [0.70]},
    ]
    toy_distinct_sols, toy_distinct_nodes = solve_unique(
        [0.30, 1.40], toy_distinct_cands, [1.0, 2.0], tol=1e-9, max_solutions=5
    )

    report = {
        "task": "comm-crowd-envelope-001",
        "actual_instance": {
            "tolerance": tol,
            "solution_count": len(sols),
            "unique": len(sols) == 1,
            "matches_gt": actual_unique,
            "nodes": nodes,
            "max_slice_extraction_error": float(max(
                abs(y[t] - gains[gt_seq[t]] * next(
                    c["slice_energy"][j] for c in candidates
                    if c["utterance_id"] == gt["utterance_assignment"][speaker_ids[gt_seq[t]]]
                    for j in [sum(1 for u in range(t) if gt_seq[u] == gt_seq[t])]
                )) for t in range(total_slices)
            )),
        },
        "local_ambiguity_counterexample": {
            "matches_per_slice_min": int(min(local_counts)),
            "matches_per_slice_mean": round(float(np.mean(local_counts)), 3),
            "matches_per_slice_max": int(max(local_counts)),
            "slices_with_multiple_local_matches": int(sum(c > 1 for c in local_counts)),
            "greedy_nearest_cells_correct": greedy_cells,
            "greedy_nearest_cells_total": total_slices * len(gains),
            "greedy_reward": int(greedy_cells == total_slices * len(gains) and
                                 len(set(greedy_seq)) <= len(gains)),
            "note": "per-slice nearest product ignores chronological order and injective assignment; it fails despite zero extraction noise",
        },
        "relaxed_tolerance_counterexample": {
            "first_non_unique_tolerance": threshold,
            "alternate_plan": alternate,
            "note": "beyond this tolerance a second global plan fits the decoded slice means; the shipped oracle tolerance 0.0009 is safely below it",
        },
        "synthetic_counterexamples": {
            "colliding_fingerprints_equal_gains": {
                "num_solutions": len(toy_collide_sols),
                "solutions": [
                    {"active_sequence": s[0], "assignment": s[1]} for s in toy_collide_sols
                ],
                "nodes": toy_collide_nodes,
                "conclusion": "without distinct products, constraints still allow assignment swaps; this is why fingerprints/gains must be non-colliding",
            },
            "distinct_fingerprints_positive_control": {
                "num_solutions": len(toy_distinct_sols),
                "solutions": [
                    {"active_sequence": s[0], "assignment": s[1]} for s in toy_distinct_sols
                ],
                "nodes": toy_distinct_nodes,
                "conclusion": "distinct products yield exactly one global plan",
            },
        },
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if not actual_unique:
        raise SystemExit("actual instance is not unique or does not match GT")
    if len(toy_collide_sols) < 2:
        raise SystemExit("colliding-fingerprint counterexample did not produce 2 plans")
    if len(toy_distinct_sols) != 1:
        raise SystemExit("positive control did not produce 1 plan")
    if threshold is None or alternate is None or not alternate["differs_from_gt"]:
        raise SystemExit("failed to find a relaxed-tolerance alternate plan")
    if greedy_cells >= total_slices * len(gains):
        raise SystemExit("greedy baseline unexpectedly perfect")


if __name__ == "__main__":
    main()
