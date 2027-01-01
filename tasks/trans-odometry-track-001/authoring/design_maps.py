#!/usr/bin/env python3
"""
Distractor design + uniqueness checks for vle/trans-odometry-track-001.

Distractors per true track:
  * mirror  : left/right reflection (every turn direction flipped)
  * warp    : SAME turn sequence (every turn keeps its sign and order), but segment lengths and
              turn angles rescaled by smooth random factors -> "near-isomorphic" to the eye.

Uniqueness is checked on the ground-truth tracks with a Sim(2) no-mirror Chamfer metric
(chamfer_no_mirror_alignment below) against maps rasterised to PNG and read back.
"""

import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_task_assets as b  # noqa: E402


# ---------------------------------------------------------------- matching metric
# Sim(2) no-mirror Chamfer distance between a trajectory and a map read back from its PNG.
# Used only to check that the generated map set has a unique answer.
try:
    from scipy.optimize import linear_sum_assignment
except Exception:  # e.g. SciPy/NumPy version mismatch: exact brute force is cheap for 4 x 12
    from itertools import permutations

    def linear_sum_assignment(cost):
        cost = np.asarray(cost)
        rows = range(cost.shape[0])
        best = min(permutations(range(cost.shape[1]), cost.shape[0]),
                   key=lambda cols: sum(cost[r, c] for r, c in zip(rows, cols)))
        return np.arange(cost.shape[0]), np.array(best)


def _resample_polyline(pts: np.ndarray, n: int = 160) -> np.ndarray:
    d = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(d)])
    if s[-1] < 1e-8:
        return np.zeros((n, 2), dtype=np.float64)
    u = np.linspace(0.0, s[-1], n)
    return np.stack([np.interp(u, s, pts[:, 0]), np.interp(u, s, pts[:, 1])], axis=1)


def _normalize_unit_rms(pts: np.ndarray) -> np.ndarray:
    p = pts - pts.mean(axis=0)
    rms = np.sqrt(np.mean(np.sum(p * p, axis=1)))
    return p / max(rms, 1e-8)


def extract_map_points(map_path: Path) -> np.ndarray:
    """Extract normalized (x, -y) point cloud from black polyline on white map PNG."""
    img = b.imread_u(map_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError(map_path)
    h, w = img.shape
    ys, xs = np.where(img < 128)
    # Image coordinates: x right, y down -> convert to world-like (x, 1-y) for right-handed chirality!
    pts = np.stack([xs / float(w), 1.0 - ys / float(h)], axis=1)
    # Subsample evenly via spatial grid
    if len(pts) > 800:
        idx = np.linspace(0, len(pts) - 1, 800).astype(int)
        pts = pts[idx]
    return pts


def chamfer_no_mirror_alignment(vo_pts: np.ndarray, map_pts_world: np.ndarray):
    """
    Search optimal 2D rotation angle (det(R)=+1, NO mirror!) aligning normalized vo_pts
    to normalized map_pts_world using bidirectional Chamfer distance.
    Returns (best_chamfer, predicted_start_xy_image).
    """
    vo_rs = _resample_polyline(vo_pts, 140)
    vo_n = _normalize_unit_rms(vo_rs)

    map_c = map_pts_world.mean(axis=0)
    map_p = map_pts_world - map_c
    map_rms = np.sqrt(np.mean(np.sum(map_p * map_p, axis=1)))
    map_n = map_p / max(map_rms, 1e-8)

    best_score = 1e9
    best_theta = 0.0
    for deg in range(0, 360, 4):
        rad = np.deg2rad(deg)
        c, s = np.cos(rad), np.sin(rad)
        R = np.array([[c, -s], [s, c]])
        rot = vo_n @ R.T
        # Pairwise squared distances
        d2 = np.sum((rot[:, None, :] - map_n[None, :, :]) ** 2, axis=2)
        score = 0.5 * (np.sqrt(d2.min(axis=1)).mean() + np.sqrt(d2.min(axis=0)).mean())
        if score < best_score:
            best_score = float(score)
            best_theta = deg

    # Fine refine around best_theta
    for deg in np.linspace(best_theta - 4, best_theta + 4, 17):
        rad = np.deg2rad(deg)
        c, s = np.cos(rad), np.sin(rad)
        R = np.array([[c, -s], [s, c]])
        rot = vo_n @ R.T
        d2 = np.sum((rot[:, None, :] - map_n[None, :, :]) ** 2, axis=2)
        score = 0.5 * (np.sqrt(d2.min(axis=1)).mean() + np.sqrt(d2.min(axis=0)).mean())
        if score < best_score:
            best_score = float(score)
            best_theta = float(deg)

    rad = np.deg2rad(best_theta)
    R = np.array([[np.cos(rad), -np.sin(rad)], [np.sin(rad), np.cos(rad)]])
    start_world = (vo_n[0] @ R.T) * map_rms + map_c
    # Snap start_world to nearest pixel on the map polyline
    dists = np.linalg.norm(map_pts_world - start_world[None, :], axis=1)
    snapped = map_pts_world[int(np.argmin(dists))]
    start_xy_img = [round(float(snapped[0]), 4), round(float(1.0 - snapped[1]), 4)]
    return best_score, start_xy_img



# ---------------------------------------------------------------- distractor generators
def mirror(pts: np.ndarray) -> np.ndarray:
    return b.normalize_unit_rms(np.stack([-pts[:, 0], pts[:, 1]], axis=1))


def _smooth_field(rng: np.random.Generator, n: int, n_waves: int = 3) -> np.ndarray:
    """Low-frequency random field on [0,1], scaled to max |value| = 1."""
    u = np.linspace(0.0, 1.0, n)
    f = np.zeros(n)
    for k in range(1, n_waves + 1):
        f += rng.normal() / k * np.sin(2 * np.pi * (k * 0.5 * u + rng.uniform()))
    return f / max(np.abs(f).max(), 1e-9)


def warp_topology(pts: np.ndarray, rng: np.random.Generator, len_amp: float, ang_amp: float,
                  n: int = 400) -> np.ndarray:
    """Rescale segment lengths by (1 +- len_amp) and turn angles by (1 +- ang_amp), smoothly
    along the route. Factors stay > 0, so the order and direction of every turn is preserved."""
    p = b.resample_polyline(pts, n)
    v = np.diff(p, axis=0)
    ds = np.hypot(v[:, 0], v[:, 1])
    th = np.unwrap(np.arctan2(v[:, 1], v[:, 0]))
    dth = np.diff(th)
    len_f = 1.0 + len_amp * _smooth_field(rng, len(ds))
    ang_f = 1.0 + ang_amp * _smooth_field(rng, len(dth))
    th_new = th[0] + np.concatenate([[0.0], np.cumsum(dth * ang_f)])
    step = ds * len_f
    xy = np.concatenate([[[0.0, 0.0]], np.cumsum(np.stack([step * np.cos(th_new), step * np.sin(th_new)], 1), 0)])
    return b.normalize_unit_rms(b.resample_polyline(xy, 250))


def turn_signature(pts: np.ndarray, step_frac: float = 0.02, min_turn_deg: float = 15.0) -> str:
    """Coarse L/R sequence of significant turns (for checking that warps keep topology)."""
    n = int(1 / step_frac) + 1
    p = b.resample_polyline(pts, n)
    v = np.diff(p, axis=0)
    th = np.unwrap(np.arctan2(v[:, 1], v[:, 0]))
    k = np.rad2deg(np.diff(th))
    sig, acc = [], 0.0
    for x in k:
        if acc and np.sign(x) != np.sign(acc) and abs(x) > 0.5:
            if abs(acc) >= min_turn_deg:
                sig.append("L" if acc > 0 else "R")
            acc = 0.0
        acc += x
    if abs(acc) >= min_turn_deg:
        sig.append("L" if acc > 0 else "R")
    out = []
    for s in sig:  # merge repeats (one long bend counted once)
        if not out or out[-1] != s:
            out.append(s)
    return "".join(out)


# ---------------------------------------------------------------- rendering + metric
def rasterise(pts: np.ndarray, angle_deg: float, tmp_dir: Path, name: str):
    """Render exactly like the task maps, write PNG, re-extract like the solver does."""
    img, start_xy = b.render_map(pts, angle_deg)
    path = tmp_dir / f"{name}.png"
    b.imwrite_u(path, img)
    return extract_map_points(path), start_xy, path


def cost_row(track: np.ndarray, map_clouds: list[np.ndarray]):
    """Solver's cost of one trajectory against every map, plus predicted start_xy per map."""
    costs, starts = [], []
    for cloud in map_clouds:
        c, sxy = chamfer_no_mirror_alignment(track, cloud)
        costs.append(c)
        starts.append(sxy)
    return np.array(costs), starts


# ---------------------------------------------------------------- map-set design + uniqueness
MIN_WARP, MAX_WARP = 0.06, 0.16   # solver-metric distance true <-> its warp distractor
MIN_MARGIN = 0.04                 # own map must beat every other map by this much (ideal track)


def make_warp(pts: np.ndarray, rng: np.random.Generator, tmp_dir: Path, amp: float = 0.25, tries: int = 60):
    sig = turn_signature(pts)
    for _ in range(tries):
        w = warp_topology(pts, rng, amp, amp)
        if turn_signature(w) != sig:
            continue
        cloud = rasterise(w, rng.uniform(0, 360), tmp_dir, "_probe")[0]
        dist = chamfer_no_mirror_alignment(pts, cloud)[0]
        if MIN_WARP <= dist <= MAX_WARP:
            return w
    raise RuntimeError(f"no topology-preserving warp within [{MIN_WARP}, {MAX_WARP}] after {tries} tries")


def check_uniqueness(tracks: dict, maps: list[dict]):
    drives = list(tracks)
    clouds = [m["cloud"] for m in maps]
    cost = np.zeros((len(drives), len(maps)))
    report, problems = {}, []
    for i, dname in enumerate(drives):
        cost[i], _ = cost_row(tracks[dname], clouds)
        j_true = next(j for j, m in enumerate(maps) if m["source"] == dname and m["kind"] == "true")
        rivals = [j for j in range(len(maps)) if j != j_true]
        j_riv = min(rivals, key=lambda j: cost[i, j])
        margin = float(cost[i, j_riv] - cost[i, j_true])
        report[dname] = {
            "true_map": maps[j_true]["map_id"], "own_cost": round(float(cost[i, j_true]), 4),
            "nearest_rival": f"{maps[j_riv]['map_id']} ({maps[j_riv]['kind']} of {maps[j_riv]['source']})",
            "rival_cost": round(float(cost[i, j_riv]), 4), "margin": round(margin, 4),
        }
        if margin < MIN_MARGIN:
            problems.append(f"{dname} margin {margin:.3f}")
    rows, cols = linear_sum_assignment(cost)
    for r_, c_ in zip(rows, cols):
        if maps[c_]["source"] != drives[r_] or maps[c_]["kind"] != "true":
            problems.append(f"assignment {drives[r_]} -> {maps[c_]['map_id']}")
    return not problems, {"per_drive": report, "problems": problems}


def design_map_set(tracks: dict, seed: int, tmp_dir: Path, max_attempts: int = 30, mirror_drives=None):
    """tracks: drive_id -> normalized true polyline. Every drive gets a warp distractor; drives in
    mirror_drives (default: all) also get a mirror. Returns (map dicts, uniqueness report)."""
    mirror_drives = set(tracks) if mirror_drives is None else set(mirror_drives)
    rng = np.random.default_rng(seed)
    for attempt in range(1, max_attempts + 1):
        items = []
        for dname, t in tracks.items():
            items += [{"source": dname, "kind": "true", "pts": t}]
            if dname in mirror_drives:
                items.append({"source": dname, "kind": "mirror", "pts": mirror(t)})
            items.append({"source": dname, "kind": "warp", "pts": make_warp(t, rng, tmp_dir)})
        maps = []
        for idx, oi in enumerate(rng.permutation(len(items))):
            m = dict(items[oi])
            m["map_id"] = f"map_{idx + 1:02d}"
            m["angle"] = float(rng.uniform(0.0, 360.0))
            m["img"], m["start_xy"] = b.render_map(m["pts"], m["angle"])
            path = tmp_dir / f"{m['map_id']}.png"
            b.imwrite_u(path, m["img"])
            m["cloud"] = extract_map_points(path)
            maps.append(m)
        ok, report = check_uniqueness(tracks, maps)
        report["attempt"] = attempt
        if ok:
            return maps, report
        print(f"[DESIGN] attempt {attempt} rejected: {report['problems']}", flush=True)
    raise RuntimeError(f"no unique map set after {max_attempts} attempts")
