#!/usr/bin/env python3
"""Locate each surveyor from objects seen in both images (pixels only, no survey data).

sights.json names per photo the aerial image that shows its objects, and lists
[object, column in the photograph, x and y in the aerial image].
The focal length turns a column into an angle from the viewing direction. The station and heading
that reproduce all angles are found by least squares from a grid of starts. Needs numpy and scipy.

  python3 reference_solver.py [--check ../tests/gt.json] [--stress] [--out answer.json]
"""
import argparse
import json
import os
import sys

import numpy as np
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
FOCAL, CENTRE, SIZE, METRE = 1300.0, 800.0, 2000, 4.0  # pixels
SHIFT = 16, 8, 8  # test shifts of a landmark: column, x, y


def wrap(angle):
    return (angle + 180) % 360 - 180


def resect(sights, starts=None):
    """Returns x, y, heading for rows of (column, x, y)."""
    side = np.degrees(np.arctan((sights[:, 0] - CENTRE) / FOCAL))

    def bearing(x, y):
        return np.degrees(np.arctan2(sights[:, 1] - x, y - sights[:, 2]))

    def residual(p):
        away = np.maximum(np.hypot(sights[:, 1] - p[0], sights[:, 2] - p[1]), 20)
        sigma = np.hypot(0.5, np.degrees(1.2 * METRE / away))  # reading error and 1.2 m on the ground
        return wrap(bearing(p[0], p[1]) - p[2] - side) / sigma

    best = None
    grid = np.arange(400, SIZE - 399, 120)
    for x, y in starts if starts is not None else [(x, y) for x in grid for y in grid]:
        turn = np.radians(bearing(x, y) - side)
        heading = np.degrees(np.arctan2(np.sin(turn).mean(), np.cos(turn).mean()))
        fit = least_squares(residual, [x, y, heading], loss="soft_l1", x_scale=[10, 10, 1], max_nfev=60)
        if best is None or fit.cost < best.cost:
            best = fit
    x, y, heading = best.x
    return x, y, heading % 360


def grid_errors(sights, x, y, heading, limit=2.0, step=0.5):
    """Largest position and heading errors among grid fits within `limit` degrees."""
    side = np.arange(400, SIZE - 400 + step, step)
    gx, gy = np.meshgrid(side, side)
    turns = (np.degrees(np.arctan2(sx - gx, gy - sy) - np.arctan((c - CENTRE) / FOCAL)) for c, sx, sy in sights)
    first = next(turns)
    low = high = np.zeros_like(first)
    for turn in turns:
        diff = wrap(turn - first)
        low, high = np.minimum(low, diff), np.maximum(high, diff)
    fits = high - low <= 2 * limit
    if not fits.any():
        raise ValueError("No grid point fits all bearings")
    # Feasible headings run from first + high - limit to first + low + limit.
    middle = first[fits] + (high[fits] + low[fits]) / 2
    half = limit - (high[fits] - low[fits]) / 2
    turn = np.minimum(180, np.abs(wrap(middle - heading)) + half)
    return np.hypot(gx[fits] - x, gy[fits] - y).max(), turn.max()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check")
    ap.add_argument("--stress", action="store_true", help="omit or shift each landmark in turn and check all grid fits")
    ap.add_argument("--out")
    args = ap.parse_args()
    with open(os.path.join(HERE, "sights.json")) as fh:
        photos = json.load(fh)
    if args.stress and not args.check:
        ap.error("--stress requires --check")
    truth = None
    if args.check:
        with open(args.check) as fh:
            key = json.load(fh)
        truth = key["photos"]
        if truth.keys() != photos.keys():
            sys.exit("Photo names differ between sights.json and the answer key")
    failed = []
    answer = {}
    for photo, item in photos.items():
        rows = item["objects"]
        sights = np.array([row[1:] for row in rows], float)
        x, y, heading = resect(sights)
        answer[photo] = {"aerial": item["aerial"], "x": round(x), "y": round(y), "heading": round(heading, 1) % 360}
        line = f"{photo}: {item['aerial']} ({x:.0f}, {y:.0f}), heading {heading:.1f}, {len(rows)} objects"
        if truth:
            t = truth[photo]

            def off(p):
                return np.hypot(p[0] - t["x"], p[1] - t["y"]), abs(wrap(p[2] - t["heading"]))

            line += ", off by %.2f px and %.2f deg" % off((x, y, heading))
            a = answer[photo]
            checks = [off((a["x"], a["y"], a["heading"]))]
            if args.stress:
                worst = np.max([off(resect(np.delete(sights, i, 0), [(x, y)])) for i in range(len(rows))], 0)
                line += ", leave-one-out maxima %.2f px and %.2f deg" % tuple(worst)
                shifted = []
                for i, j in np.ndindex(sights.shape):
                    for step in (-SHIFT[j], SHIFT[j]):
                        moved = sights.copy()
                        moved[i, j] += step
                        shifted.append(off(resect(moved, [(x, y)])))
                shifted = np.max(shifted, 0)
                line += ", shift maxima %.2f px and %.2f deg" % tuple(shifted)
                grid = grid_errors(sights, t["x"], t["y"], t["heading"])
                line += ", grid maxima within 2 deg: %.2f px and %.2f deg" % grid
                checks.extend([worst, shifted, grid])
            if a["aerial"] != t["aerial"] or any(d > key["radius_px"] or h > key["heading_deg"] for d, h in checks):
                failed.append(photo)
        print(line, flush=True)
    if args.out:
        with open(args.out, "w") as fh:
            json.dump(answer, fh, indent=2)
            fh.write("\n")
    if failed:
        sys.exit("Outside scoring limits: " + ", ".join(failed))


if __name__ == "__main__":
    main()
