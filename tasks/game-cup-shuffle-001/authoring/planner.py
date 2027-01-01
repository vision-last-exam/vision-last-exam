"""Original v4 motion planner with optional logging of accepted exchanges."""
import math
from typing import List, Tuple

import numpy as np


def _plan_10cup_3d_hopping(
    n_cups: int,
    slot_xs: List[float],
    start_frame: int,
    end_frame: int,
    cup_rb: float,
    cup_h: float,
    z_front_max: float,
    valid_starts: List[int],
    seed: int,
    events=None,
) -> Tuple[np.ndarray, int, int, int]:
    rng = np.random.default_rng(seed + 8282)
    pos_xyz = np.zeros((end_frame + 1, n_cups, 3), dtype=np.float64)
    for c in range(n_cups):
        pos_xyz[:, c, 0] = slot_xs[c]

    cup_free_at = [start_frame for _ in range(n_cups)]
    cup_slot = list(range(n_cups))
    start_slot = int(rng.choice(valid_starts))
    ball_cup = start_slot

    min_xz = cup_rb * 2.15
    total_swaps = 0

    for f in range(start_frame, end_frame - 18):
        free_cups = [c for c in range(n_cups) if cup_free_at[c] <= f]
        if len(free_cups) < 2:
            continue
        pairs = []
        for i in range(len(free_cups)):
            for j in range(i + 1, len(free_cups)):
                ca, cb = free_cups[i], free_cups[j]
                if abs(cup_slot[ca] - cup_slot[cb]) > 4:
                    continue
                prio = rng.random() + (0.75 if (ca == ball_cup or cb == ball_cup) else 0.0)
                pairs.append((prio, ca, cb))
        pairs.sort(key=lambda x: -x[0])

        for _, ca, cb in pairs:
            if cup_free_at[ca] > f or cup_free_at[cb] > f:
                continue
            sa, sb = cup_slot[ca], cup_slot[cb]
            xa, xb = slot_xs[sa], slot_xs[sb]
            span = abs(xb - xa)
            max_dur = min(24, end_frame - f)
            if max_dur < 14:
                continue
            dur = int(rng.integers(14, max_dur + 1))

            cands = [
                (z_front_max, -(0.55 + 0.14 * span), float(rng.uniform(0.38, 0.88)), 0.0),
                (-(0.55 + 0.14 * span), z_front_max, 0.0, float(rng.uniform(0.38, 0.88))),
                (z_front_max * 0.55, -(0.92 + 0.10 * span), 0.0, float(rng.uniform(0.45, 0.92))),
                (-(0.92 + 0.10 * span), z_front_max * 0.55, float(rng.uniform(0.45, 0.92)), 0.0),
                (-0.42, -1.18, float(rng.uniform(0.35, 0.78)), 0.0),
                (z_front_max, -(0.65 + 0.12 * span), 0.0, 0.0),
            ]
            rng.shuffle(cands)
            for za, zb, ya, yb in cands:
                fs = np.arange(0, dur + 1, dtype=np.float64)
                u = fs / float(dur)
                s = u * u * (3.0 - 2.0 * u)
                sin_a = np.sin(math.pi * s)
                pax, pay, paz = xa + (xb - xa) * s, ya * sin_a, za * sin_a
                pbx, pby, pbz = xb + (xa - xb) * s, yb * sin_a, zb * sin_a

                def collides(x1, y1, z1, x2, y2, z2) -> bool:
                    return bool(np.any((np.hypot(x1 - x2, z1 - z2) < min_xz) & (np.abs(y1 - y2) < cup_h * 1.05)))

                if collides(pax, pay, paz, pbx, pby, pbz):
                    continue
                ok = True
                for other in range(n_cups):
                    if other == ca or other == cb:
                        continue
                    ox, oy, oz = pos_xyz[f : f + dur + 1, other, 0], pos_xyz[f : f + dur + 1, other, 1], pos_xyz[f : f + dur + 1, other, 2]
                    if collides(pax, pay, paz, ox, oy, oz) or collides(pbx, pby, pbz, ox, oy, oz):
                        ok = False
                        break
                if ok:
                    pos_xyz[f : f + dur + 1, ca, :] = np.stack([pax, pay, paz], axis=-1)
                    pos_xyz[f + dur :, ca, :] = [xb, 0.0, 0.0]
                    pos_xyz[f : f + dur + 1, cb, :] = np.stack([pbx, pby, pbz], axis=-1)
                    pos_xyz[f + dur :, cb, :] = [xa, 0.0, 0.0]
                    cup_free_at[ca] = f + dur + int(rng.integers(0, 2))
                    cup_free_at[cb] = f + dur + int(rng.integers(0, 2))
                    cup_slot[ca], cup_slot[cb] = sb, sa
                    if events is not None:
                        events.append((f, f + dur, ca, cb, sa, sb))
                    total_swaps += 1
                    break

    return pos_xyz, start_slot, cup_slot[ball_cup] + 1, total_swaps
