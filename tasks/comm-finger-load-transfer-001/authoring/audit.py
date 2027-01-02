"""Assess the two registrations and reduced temporal cues against the real permutations."""

import argparse
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import recover


def order(seed, n=10):
    p = list(range(n))
    random.Random(seed).shuffle(p)
    return np.array(p)


def gap(cost, indices):
    rows = np.arange(len(indices))
    best = cost[rows, indices].sum()
    alternatives = []
    for i, j in enumerate(indices):
        other = cost.copy()
        other[i, j] = np.inf
        alternatives.append(other[linear_sum_assignment(other)].sum())
    return min(alternatives) - best


def display_and_baseline(path, preview):
    """Render only RGB-derived marks. Also measure global change without fingertip localization."""
    cap = cv2.VideoCapture(str(path))
    tiles, signal = [], []
    for i in range(10):
        clip = []
        for t in range(30):
            ok, frame = cap.read()
            assert ok
            clip.append(cv2.resize(frame[:, :660], (165, 170), interpolation=cv2.INTER_AREA))
            if t == 15 and preview:
                for k, marks in enumerate([recover.A[i], recover.B[i]]):
                    panel = frame[:, 660*k:660*(k+1)]
                    for letter, (x, y) in zip("TIM" if len(marks) == 3 else "IMRL", marks):
                        cv2.circle(panel, (x, y), 6, (50, 210, 255), 2)
                        cv2.putText(panel, letter, (x-6, y+27), cv2.FONT_HERSHEY_SIMPLEX,
                                    0.6, (170, 60, 10), 2)
                cv2.putText(frame, str(i+1), (25, 70), cv2.FONT_HERSHEY_SIMPLEX,
                            1, (255, 255, 255), 2)
                tiles.append(cv2.resize(frame, (792, 408)))
        features = []
        for centre in (np.median(clip[12:19], axis=0), clip[15].astype(float)):
            diff = np.asarray(clip) - centre
            features.append(-np.abs(diff).mean(axis=(1, 2, 3)))
            features.append(-np.sqrt((diff**2).mean(axis=(1, 2, 3))))
        signal.append(features)
    cap.release()
    if preview:
        sheet = np.vstack([np.hstack(tiles[i:i+2]) for i in range(0, 10, 2)])
        assert cv2.imwrite(str(preview), sheet)
    return np.array(signal).transpose(1, 0, 2)[:, :, None]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path)
    args = parser.parse_args()
    assets = ROOT / "environment/assets"
    movie = assets / "touch.mp4"
    pad = json.loads((assets / "pad.json").read_text())
    contacts = pad["contacts"]
    a, b = recover.observations(assets, pad)
    pairing, points, pair_cost = recover.pair_views(a, b)
    # The next permutations are used only to score our predictions.
    source = order(870863431)
    reference = np.argsort(order(226033037, 50)).reshape(10, 5)[source].ravel()
    expected_b = np.argsort(order(633497967))[source]
    target = json.loads((ROOT / "tests/gt.json").read_text())["reversal"]
    print("B blocks in camera A order", (pairing + 1).tolist())
    print("Correct pairs", int(sum(pairing == expected_b)), "gap", gap(pair_cost, pairing))
    assert np.array_equal(pairing, expected_b)

    def measure(name, ids, filtered=False, print_result=True):
        impulses, intervals = recover.loads(contacts, ids, filtered_gate=filtered)
        ranked = recover.reverse_load(impulses)
        reward = int(ranked[0][1] == target)
        if print_result:
            print(f"{name:35} {sum(ids == reference):2d}/50  {ranked[0][1]}  {reward}")
        return ranked, intervals, reward

    global_change = display_and_baseline(movie, args.preview)
    measure("File order", np.arange(50))
    for radius in (12, 24):
        width = 2 * radius + 1
        visual = recover.appearance(recover.patches(movie, radius), pairing)
        for name, opts in [
            ("column only", dict(weight=0, refine=False)),
            ("column only, corrected", dict(weight=0)),
            ("time only", dict(geometry=False)),
            ("joint, first pass", dict(refine=False)),
            ("joint, continuous force", dict(continuous=True)),
            ("joint, contact state", {}),
        ]:
            ids, cost = recover.align(points, visual, contacts, **opts)
            ranked, intervals, reward = measure(f"{width}px {name}", ids)
            if not opts:
                print("Second-assignment gap given the correction", gap(cost, ids))
                print("Top two reversals", ranked[:2])
                assert np.array_equal(ids, reference) and reward == 1
                print("Active windows", intervals.tolist())
                measure(f"{width}px wrong timing signal", ids, filtered=True)
        # Compare against a single image change curve for the entire A panel.
        for j, trace in enumerate(global_change):
            shared = np.repeat(trace, 5, axis=1)
            for include_column in (False, True):
                ids, cost = recover.align(points, shared, contacts, geometry=include_column)
                measure(f"Global {j}, column={include_column}", ids)
        # Sensitivity of the assignment once the visual locations are measured.
        for weight in (45, 90, 180):
            ids, _ = recover.align(points, visual, contacts, weight=weight)
            measure(f"{width}px weight {weight}", ids)


if __name__ == "__main__":
    main()
