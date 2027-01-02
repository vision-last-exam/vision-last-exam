"""Recover stance timing and geometry from the two continuous camera streams."""
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.distance import cdist
from scipy.spatial.transform import Rotation

CAL = 12
SIDES = "LR"
FPS = 30
HZ = 100


def field(prev, curr):
    """Robust affine background motion, including expansion, shear and roll."""
    points = cv2.goodFeaturesToTrack(prev, 320, 0.003, 7, blockSize=5)
    if points is None or len(points) < 8:
        return np.full(8, np.nan)
    params = dict(winSize=(25, 25), maxLevel=4,
                  criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 20, 0.01))
    end, valid, err = cv2.calcOpticalFlowPyrLK(prev, curr, points, None, **params)
    back, rev, _ = cv2.calcOpticalFlowPyrLK(curr, prev, end, None, **params)
    ok = ((valid[:, 0] > 0) & (rev[:, 0] > 0) & (err[:, 0] < 35)
          & (np.linalg.norm(back[:, 0] - points[:, 0], axis=1) < 1.5))
    if ok.sum() < 8:
        return np.full(8, np.nan)
    locations = ((end + points)[ok, 0] * 0.5 - [256, 144]) / 200
    flow = (end - points)[ok, 0]
    med = np.median(flow, axis=0)
    design = np.column_stack([np.ones(len(locations)), locations])
    fit = np.zeros((3, 2))
    fit[0] = med
    for _ in range(4):
        residual = np.linalg.norm(flow - design @ fit, axis=1)
        weight = 1 / np.sqrt(1 + (residual / (1 + np.median(residual)))**2)
        fit = np.linalg.lstsq(design * weight[:, None], flow * weight[:, None], rcond=None)[0]
    return np.r_[med, fit.ravel()]


def read_video(path):
    cv2.setNumThreads(2)
    cap = cv2.VideoCapture(str(path))
    motion, prev = [], None
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if prev is not None:
            motion.append([field(prev[:, j:j+512], gray[:, j:j+512]) for j in (0, 512)])
        prev = gray
    cap.release()
    a = np.array(motion)
    for col in a.reshape(len(a), -1).T:
        ok = np.isfinite(col)
        col[~ok] = np.interp(np.where(~ok)[0], np.where(ok)[0], col[ok])
    return a


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def planted(record):
    return record["stance"]


def shank_rate(points, side):
    # The knee-ankle direction alone loses axial rotation. Complete the
    # triad with the ankle baseline, accounting for left/right reflection.
    up = unit(points[:, 1])
    across = points[:, 0] * (1 if side == "L" else -1)
    z = unit(np.cross(across, up))
    axes = np.stack([np.cross(-up, z), -up, z], axis=-1)
    # Relative orientation cancels the unknown frame of the packet.
    delta = axes[:-1].swapaxes(-1, -2) @ axes[1:]
    omega = Rotation.from_matrix(delta).as_rotvec() * HZ
    return gaussian_filter1d(omega, 2, axis=0)


def sample(motion, length, centers):
    # Motion values refer to inter-frame midpoints. Place the measured stance
    # at each hypothesized video time and interpolate onto its native grid.
    offset = (np.arange(length) - (length - 1) / 2) * FPS / HZ
    time = np.clip(centers[:, None] + offset - 0.5, 0, len(motion) - 1.001)
    index = time.astype(int)
    blend = (time - index)[..., None]
    return motion[index] * (1 - blend) + motion[index + 1] * blend


def calibration_times(data):
    gaps = np.array([p["frame_gap"] for p in data["calibration"]])
    return data["first_center_frame"] + gaps.cumsum()


def costs(data, flow):
    records = data["calibration"] + data["packets"]
    cal = np.rint(calibration_times(data)).astype(int)
    centers = np.arange(len(flow) + 1)
    cost = np.empty((2, len(centers), len(records) - CAL))
    for j, side in enumerate(SIDES):
        rates = [shank_rate(np.array(rec[side]), side) for rec in records]
        # Use only calibration frames to estimate feature scales and the
        # linearized map from image rotation, shear and drift to the shank.
        f = flow[:, j]
        scale = np.percentile(abs(f[:cal[-1]]), 90, axis=0)
        proxy = gaussian_filter1d(np.clip(f / scale, -2, 2), 0.7, axis=0)
        a = np.concatenate([sample(proxy, len(w), np.array([t]))[0]
                            for w, t in zip(rates[:CAL], cal)])
        b = np.concatenate(rates[:CAL])
        mapping = np.linalg.solve(a.T @ a + np.eye(a.shape[1]), a.T @ b)
        for i, rate in enumerate(rates[CAL:]):
            signal = sample(proxy, len(rate), centers) @ mapping
            cost[j, :, i] = cdist(signal.reshape(len(centers), -1),
                                  rate.reshape(1, -1), "cosine")[:, 0]
    return cost


def search(data, cost, width=2048, alternatives=False):
    # A candidate prefix fixes the next time as well as the unused records.
    # Prefixes with identical used sets have identical futures. Merge those
    # exactly, then keep a finite beam of the lowest residual prefixes.
    packets = data["packets"]
    gap = np.array([p["frame_gap"] for p in packets])
    legs = np.array([planted(p) for p in packets])
    start = calibration_times(data)[-1]
    beam = [(0.0, 0, 0, [])]
    for i in range(len(packets)):
        choices = np.flatnonzero(legs == "RL"[i % 2]).tolist()
        candidates = []
        for score, used, elapsed, order in beam:
            for j in choices:
                if used & (1 << j):
                    continue
                dt = elapsed + gap[j]
                frame = start + dt
                candidates.append((score + cost[frame, j], used | (1 << j), dt, order + [j]))
        candidates.sort(key=lambda item: item[0])
        if alternatives and i == len(packets) - 1:
            return candidates
        seen = set()
        beam = []
        for candidate in candidates:
            if candidate[1] not in seen:
                seen.add(candidate[1])
                beam.append(candidate)
                if len(beam) == width:
                    break
    return np.array(beam[0][3])


def local_steps(packets):
    # The second coordinate is vertical in the separate foot frame.
    # Express the displacement and heading change in the preceding shoe basis.
    steps, turns = [], []
    for packet in packets:
        foot = planted(packet)
        before = np.array(packet["soles"]["R" if foot == "L" else "L"])
        after = np.array(packet["soles"][foot])
        up = np.array([0.0, 1.0, 0.0])
        x = unit(before[1] - before[0])
        y = unit(np.cross(x, up))

        def project(vector):
            return vector @ x + 1j * (vector @ y)

        steps.append(project(after[0] - before[0]))
        turns.append(np.angle(project(after[1] - after[0])))
    return np.array(steps), np.array(turns)


def integrate(geometry, order):
    steps, turns = geometry
    heading = np.r_[0, turns[order][:-1].cumsum()]
    pos = (steps[order] * np.exp(1j * heading)).cumsum()
    return np.column_stack([pos.real, pos.imag])


def main(workspace):
    data = json.loads((workspace / "records.json").read_text())
    motion = read_video(workspace / "walk.mp4")
    order = search(data, costs(data, motion).sum(axis=0))
    heels = integrate(local_steps(data["packets"]), order)
    answer = {"heels_mm": heels.round(3).tolist()}
    (workspace / "answer.json").write_text(json.dumps(answer, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
