from __future__ import annotations

import math
from typing import Dict, List, Tuple

import numpy as np

def _find_self_crossings(pts: np.ndarray) -> List[Tuple[float, float, np.ndarray, float, int]]:
    """Find all transverse self-intersections of closed 2D polyline `pts` (M, 2).
    Returns list of (s_i, s_j, pt, sin_ang, orient_ij) with s_i < s_j in [0, M).
    orient_ij = +1 if cross(d_i, d_j) > 0 else -1.
    """
    m = len(pts)
    p1 = pts
    p2 = np.roll(pts, -1, axis=0)
    d = p2 - p1
    dn = np.linalg.norm(d, axis=-1)
    denom = d[:, None, 0] * d[None, :, 1] - d[:, None, 1] * d[None, :, 0]
    diff = p1[None, :, :] - p1[:, None, :]
    safe_d = np.where(np.abs(denom) > 1e-9, denom, 1.0)
    t = (diff[:, :, 0] * d[None, :, 1] - diff[:, :, 1] * d[None, :, 0]) / safe_d
    u = (diff[:, :, 0] * d[:, None, 1] - diff[:, :, 1] * d[:, None, 0]) / safe_d
    idx = np.arange(m)
    dist_idx = np.minimum(np.abs(idx[:, None] - idx[None, :]), m - np.abs(idx[:, None] - idx[None, :]))
    mask = (idx[:, None] < idx[None, :]) & (dist_idx >= 3) & (np.abs(denom) > 1e-9) & (t > 0.0) & (t < 1.0) & (u > 0.0) & (u < 1.0)
    si_arr, sj_arr = np.nonzero(mask)
    out = []
    for si, sj in zip(si_arr.tolist(), sj_arr.tolist()):
        tv, uv = float(t[si, sj]), float(u[si, sj])
        pt = p1[si] + tv * d[si]
        sin_a = float(abs(denom[si, sj]) / (dn[si] * dn[sj] + 1e-12))
        orient = 1 if denom[si, sj] > 0.0 else -1
        out.append((si + tv, sj + uv, pt, sin_a, orient))
    return out


def _build_pd_code(
    crossings: List[Tuple[float, float, np.ndarray, float, int]],
    over_is_first: List[bool],
) -> Tuple[List[Tuple[int, int, int, int]], int]:
    """List cyclic incident arcs starting at the incoming underpass."""
    n = len(crossings)
    if n == 0:
        return [], 0

    # Collect all 2n events along the curve parameterized by s in [0, M)
    events = []  # (s_val, cr_idx, is_over)
    for k, (si, sj, _, _, _) in enumerate(crossings):
        events.append((si, k, over_is_first[k]))
        events.append((sj, k, not over_is_first[k]))
    events.sort(key=lambda x: x[0])

    # Event e connects incoming arc e to outgoing arc (e + 1) % (2n)
    m_arcs = 2 * n
    under_in = [0] * n
    under_out = [0] * n
    over_in = [0] * n
    over_out = [0] * n
    for e_idx, (_, k, is_ov) in enumerate(events):
        arc_in = e_idx
        arc_out = (e_idx + 1) % m_arcs
        if is_ov:
            over_in[k] = arc_in
            over_out[k] = arc_out
        else:
            under_in[k] = arc_in
            under_out[k] = arc_out

    pd = []
    writhe = 0
    for k, (_, _, _, _, orient_ij) in enumerate(crossings):
        # orient_ij = sign(cross(d_i, d_j))
        # We want sign(cross(u, o)) where u = under tangent, o = over tangent:
        # If first (i) is over, then o = d_i, u = d_j => cross(u, o) = -cross(d_i, d_j) = -orient_ij
        # If first (i) is under, then u = d_i, o = d_j => cross(u, o) = +orient_ij
        cross_u_o = -orient_ij if over_is_first[k] else orient_ij
        if cross_u_o > 0:
            # CCW: (under_in, over_in, under_out, over_out), writhe = -1
            pd.append((under_in[k], over_in[k], under_out[k], over_out[k]))
            writhe -= 1
        else:
            # CCW: (under_in, over_out, under_out, over_in), writhe = +1
            pd.append((under_in[k], over_out[k], under_out[k], over_in[k]))
            writhe += 1
    return pd, writhe


def _poly_mul(p: Dict[int, int], q: Dict[int, int]) -> Dict[int, int]:
    res: Dict[int, int] = {}
    for e1, c1 in p.items():
        for e2, c2 in q.items():
            e = e1 + e2
            v = res.get(e, 0) + c1 * c2
            if v == 0:
                res.pop(e, None)
            else:
                res[e] = v
    return res


def _kauffman_f_poly(pd: List[Tuple[int, int, int, int]], writhe: int) -> Dict[int, int]:
    """Return the normalized bracket as integer exponent/coefficient pairs."""
    n = len(pd)
    if n == 0:
        return {0: 1}
    m_arcs = 2 * n
    # Precompute loop powers d^k where d = -A^2 - A^{-2}
    d_poly = {2: -1, -2: -1}
    d_pows: List[Dict[int, int]] = [{0: 1}]
    for _ in range(n + 2):
        d_pows.append(_poly_mul(d_pows[-1], d_poly))

    # Fast state-sum over 2^n states using flat adjacency arrays
    # For each state bit k: 0 -> A-smoothing (e0-e3, e1-e2), 1 -> B-smoothing (e0-e1, e2-e3)
    # Half-edge IDs: crossing k has 4 half-edges 4k+0, 4k+1, 4k+2, 4k+3.
    # Each arc connects the two half-edges that carry that arc label.
    arc_to_he: List[List[int]] = [[] for _ in range(m_arcs)]
    for k, (e0, e1, e2, e3) in enumerate(pd):
        arc_to_he[e0].append(4 * k + 0)
        arc_to_he[e1].append(4 * k + 1)
        arc_to_he[e2].append(4 * k + 2)
        arc_to_he[e3].append(4 * k + 3)

    n_he = 4 * n
    arc_mate = [0] * n_he
    for hes in arc_to_he:
        assert len(hes) == 2
        a, b = hes[0], hes[1]
        arc_mate[a] = b
        arc_mate[b] = a

    # Count cycles for each state mask in 0..(1<<n)-1
    bracket: Dict[int, int] = {}
    sm_mate = [0] * n_he
    visited = [0] * n_he
    stamp = 0

    for mask in range(1 << n):
        a_cnt = 0
        for k in range(n):
            base = 4 * k
            if (mask >> k) & 1:
                # B-smoothing: (0,1) and (2,3)
                sm_mate[base + 0] = base + 1
                sm_mate[base + 1] = base + 0
                sm_mate[base + 2] = base + 3
                sm_mate[base + 3] = base + 2
                a_cnt -= 1
            else:
                # A-smoothing: (0,3) and (1,2)
                sm_mate[base + 0] = base + 3
                sm_mate[base + 3] = base + 0
                sm_mate[base + 1] = base + 2
                sm_mate[base + 2] = base + 1
                a_cnt += 1

        stamp += 1
        loops = 0
        for start in range(n_he):
            if visited[start] == stamp:
                continue
            loops += 1
            cur = start
            while visited[cur] != stamp:
                visited[cur] = stamp
                cur = sm_mate[cur]
                visited[cur] = stamp
                cur = arc_mate[cur]

        # Add A^{a_cnt} * d^{loops - 1}
        dp = d_pows[loops - 1]
        for exp, coeff in dp.items():
            e = exp + a_cnt
            v = bracket.get(e, 0) + coeff
            if v == 0:
                bracket.pop(e, None)
            else:
                bracket[e] = v

    sign = -1 if (abs(writhe) % 2 == 1) else 1
    shift = 3 * writhe  # A-smoothing joins half-edges 0 and 3.
    f_poly: Dict[int, int] = {}
    for exp, coeff in bracket.items():
        f_poly[exp + shift] = coeff * sign
    return f_poly


def _self_test_kauffman() -> None:
    """Verify exact Kauffman/Jones invariants on canonical knots before generating anything."""
    t = np.linspace(0.0, 2.0 * math.pi, 180, endpoint=False)
    # Trefoil projection: (sin t + 2 sin 2t, cos t - 2 cos 2t) -> 3 crossings
    tref = np.stack([np.sin(t) + 2.0 * np.sin(2.0 * t), np.cos(t) - 2.0 * np.cos(2.0 * t)], axis=-1)
    cr = _find_self_crossings(tref)
    assert len(cr) == 3, f"Expected 3 trefoil crossings, got {len(cr)}"
    # Alternating -> true trefoil (must have 3 nonzero terms in f_K(A): -A^-16 + A^-12 + A^-4 or mirror!)
    # Check both alternating and non-alternating (unknot!)
    # Find alternating assignment along curve:
    events = []
    for k, (si, sj, _, _, _) in enumerate(cr):
        events.append((si, k, True))
        events.append((sj, k, False))
    events.sort()
    ov = [False] * 3
    seen = set()
    for idx, (_, k, is_first) in enumerate(events):
        if k not in seen:
            seen.add(k)
            want_over = (idx % 2 == 0)
            ov[k] = want_over if is_first else (not want_over)
    pd_tref, w_tref = _build_pd_code(cr, ov)
    f_tref = _kauffman_f_poly(pd_tref, w_tref)
    assert f_tref != {0: 1} and len(f_tref) == 3, f"Trefoil f_poly wrong: {f_tref}"
    # Flip ONE crossing -> must become UNKNOT = {0: 1}!
    ov_unk = list(ov)
    ov_unk[0] = not ov_unk[0]
    pd_unk, w_unk = _build_pd_code(cr, ov_unk)
    f_unk = _kauffman_f_poly(pd_unk, w_unk)
    assert f_unk == {0: 1}, f"Unknotted trefoil f_poly not 1: {f_unk}"

    # 4_1 alternating PD: (3,1,4,0), (7,5,0,4), (5,2,6,3), (1,6,2,7) with writhe=0 -> f(A) = A^8 - A^4 + 1 - A^-4 + A^-8
    f_41 = _kauffman_f_poly([(3, 1, 4, 0), (7, 5, 0, 4), (5, 2, 6, 3), (1, 6, 2, 7)], 0)
    assert f_41 == {8: 1, 4: -1, 0: 1, -4: -1, -8: 1}, f"Figure-8 f_poly wrong: {f_41}"


def _has_r1_curl(pd: List[Tuple[int, int, int, int]]) -> bool:
    """Return True if any crossing has an immediate trivial R1 loop (two identical adjacent arcs)."""
    for e0, e1, e2, e3 in pd:
        if len({e0, e1, e2, e3}) < 4:
            return True
    return False


def _apply_3d_arches_single(pts_2d: np.ndarray, crossings, over_is_first: List[bool], radius: float) -> np.ndarray:
    m = len(pts_2d)
    y_base = radius + 0.005
    arch_h = radius * 2.55
    c3 = np.zeros((m, 3), dtype=np.float32)
    c3[:, 0] = pts_2d[:, 0]
    c3[:, 2] = pts_2d[:, 1]
    c3[:, 1] = y_base

    seg_l = float(np.mean(np.linalg.norm(np.roll(pts_2d, -1, axis=0) - pts_2d, axis=-1)))
    sig = max(2.2, 0.28 / max(seg_l, 1e-4))
    idx = np.arange(m, dtype=np.float64)
    for (si, sj, _, _, _), ov1 in zip(crossings, over_is_first):
        cf = si if ov1 else sj
        d = np.minimum(np.abs(idx - cf), m - np.abs(idx - cf))
        c3[:, 1] = np.maximum(c3[:, 1], y_base + (arch_h * np.exp(-0.5 * (d / sig) ** 2)).astype(np.float32))

    # Enforce strict 3D clearance between non-adjacent parts of the curve
    min_sep = radius * 2.16
    for _ in range(18):
        dist = np.linalg.norm(c3[:, None, :] - c3[None, :, :], axis=-1)
        ii = np.arange(m)
        cdist = np.minimum(np.abs(ii[:, None] - ii[None, :]), m - np.abs(ii[:, None] - ii[None, :]))
        dist = np.where(cdist >= 6, dist, 99.0)
        flat = int(np.argmin(dist))
        a, b = divmod(flat, m)
        dm = float(dist[a, b])
        if dm >= min_sep:
            break
        lift = a if c3[a, 1] >= c3[b, 1] else b
        d = np.minimum(np.abs(idx - lift), m - np.abs(idx - lift))
        c3[:, 1] += (((min_sep - dm) + 0.012) * np.exp(-0.5 * (d / 2.6) ** 2)).astype(np.float32)

    return c3


def _synthesize_single_rope(want_knotted: bool, seed: int) -> Tuple[np.ndarray, int, Dict[int, int]]:
    rng = np.random.default_rng(seed)
    M = 240
    ts = np.linspace(0.0, 2.0 * math.pi, M, endpoint=False)
    radius = 0.088

    best = None
    best_score = -1.0

    for _try in range(1200):
        # Smooth multi-harmonic closed 2D projection yielding 10..13 crisp crossings
        k1 = int(rng.choice([2, 3]))
        k2 = int(rng.choice([3, 4, 5]))
        if k1 == k2:
            k2 += 1
        k3 = k2 + 1
        a1, a2, a3 = float(rng.uniform(1.6, 2.2)), float(rng.uniform(0.9, 1.45)), float(rng.uniform(0.35, 0.75))
        b1, b2, b3 = float(rng.uniform(1.4, 2.0)), float(rng.uniform(0.85, 1.35)), float(rng.uniform(0.35, 0.75))
        p1, p2, p3 = float(rng.uniform(0, 6.28)), float(rng.uniform(0, 6.28)), float(rng.uniform(0, 6.28))
        q1, q2, q3 = float(rng.uniform(0, 6.28)), float(rng.uniform(0, 6.28)), float(rng.uniform(0, 6.28))

        x = a1 * np.cos(k1 * ts + p1) + a2 * np.cos(k2 * ts + p2) + a3 * np.cos(k3 * ts + p3)
        z = b1 * np.sin(k1 * ts + q1) + b2 * np.sin(k2 * ts + q2) + b3 * np.sin(k3 * ts + q3)
        # Normalize cleanly to radius ~ 3.2
        scale = 3.15 / max(float(np.max(np.abs(x))), float(np.max(np.abs(z))), 1e-4)
        pts = np.stack([x * scale, z * scale], axis=-1)

        cr = _find_self_crossings(pts)
        n_cr = len(cr)
        if not (10 <= n_cr <= 13):
            continue
        min_sin = min(c[3] for c in cr)
        if min_sin < 0.26:
            continue
        cr_pts = np.array([c[2] for c in cr])
        min_sep = float((np.linalg.norm(cr_pts[:, None, :] - cr_pts[None, :, :], axis=-1) + np.eye(n_cr) * 99.0).min())
        if min_sep < 0.28:
            continue

        sc = min_sep * 2.2 + min_sin
        if sc <= best_score:
            continue

        # Sample over/under assignments until we find a non-trivial-looking diagram matching `want_knotted`
        found_ov = None
        found_f = None
        for _ov_try in range(40):
            ov = [bool(rng.integers(0, 2)) for _ in range(n_cr)]
            # Avoid degenerate all-over/all-under trivial ascending loops
            if sum(ov) <= 2 or sum(ov) >= n_cr - 2:
                continue
            pd, wr = _build_pd_code(cr, ov)
            if _has_r1_curl(pd):
                continue
            f_poly = _kauffman_f_poly(pd, wr)
            is_knotted = (f_poly != {0: 1})
            if is_knotted != want_knotted:
                continue

            events = []
            for k, (si, sj, _, _, _) in enumerate(cr):
                events.append((si, ov[k]))
                events.append((sj, not ov[k]))
            events.sort()
            alt_transitions = sum(1 for idx in range(len(events)) if events[idx][1] != events[(idx + 1) % len(events)][1])
            if alt_transitions < max(8, n_cr - 2):
                continue

            found_ov = ov
            found_f = f_poly
            break

        if found_ov is not None:
            c3 = _apply_3d_arches_single(pts, cr, found_ov, radius)
            best_score = sc
            best = (c3, n_cr, found_f)
            if best_score > 1.65:
                break

    if best is None:
        raise RuntimeError(f"Failed synthesizing rope (want_knotted={want_knotted}, seed={seed})")
    return best


def diagram(points, heights):
    """Interpolate height or inverse depth along each projected segment."""
    def height(s):
        i = int(s)
        return heights[i] + (s - i) * (heights[(i + 1) % len(points)] - heights[i])

    crossings = _find_self_crossings(points)
    over = [height(i) > height(j) for i, j, *_ in crossings]
    pd, writhe = _build_pd_code(crossings, over)
    return pd, _kauffman_f_poly(pd, writhe)
