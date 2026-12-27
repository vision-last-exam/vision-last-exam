#!/usr/bin/env bash
set -euo pipefail
exec "${VLE_PYTHON:-python3}" - <<'PY'
import json
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

WS = Path("${VLE_WORKSPACE_DIR:-/workspace}") if "${VLE_WORKSPACE_DIR:-}" else Path("/workspace")
import os
WS = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
seeds = json.loads((WS / "seeds.json").read_text(encoding="utf-8"))

def track_clip(mp4_path: Path, fids: list[str], seeds0: np.ndarray) -> dict[str, list[float]]:
    cap = cv2.VideoCapture(str(mp4_path))
    frames = []
    while True:
        ok, im = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))
    cap.release()
    F = np.array(frames, dtype=np.float32)
    T, n_fish = len(F), len(seeds0)
    bg = np.percentile(F[::max(1, T // 25)], 92, axis=0).astype(np.float32)
    all_dets = []
    for t in range(T):
        fg = np.maximum(0.0, bg - F[t])
        fg[:20, :] = 0.0; fg[-20:, :] = 0.0; fg[:, :20] = 0.0; fg[:, -20:] = 0.0
        bw = cv2.morphologyEx((fg > 45.0).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        nc, _, st, cs = cv2.connectedComponentsWithStats(bw, 8)
        dets = []
        for k in range(1, nc):
            area = int(st[k, cv2.CC_STAT_AREA])
            if area < 75:
                continue
            dets.append((np.array([cs[k][0], cs[k][1]], dtype=np.float32), area, area > 820))
        all_dets.append(dets)
    solo0 = [d[0] for d in all_dets[0] if not d[2]]
    if len(solo0) < n_fish:
        solo0 = [d[0] for d in all_dets[0]]
    D0 = np.linalg.norm(seeds0[:, None, :] - np.array(solo0)[None, :, :], axis=2)
    ri, cj = linear_sum_assignment(D0)
    active = [{"seed": int(i), "frames": [0], "pts": [solo0[j].copy()]} for i, j in zip(ri, cj)]
    finished = []
    for t in range(1, T):
        solo = [d[0] for d in all_dets[t] if not d[2]]
        if active and solo:
            preds = []
            for tr in active:
                if len(tr["pts"]) >= 2:
                    v = tr["pts"][-1] - tr["pts"][-2]
                    sp = float(np.linalg.norm(v))
                    if sp > 32.0:
                        v = v * (32.0 / sp)
                    preds.append(tr["pts"][-1] + v)
                else:
                    preds.append(tr["pts"][-1])
            P = np.array(preds, dtype=np.float32)
            S = np.array(solo, dtype=np.float32)
            D = np.linalg.norm(P[:, None, :] - S[None, :, :], axis=2)
            BIG = 1e4
            C = np.where(D < 30.0, D, BIG)
            ri, cj = linear_sum_assignment(C)
            ma, ms = set(), set()
            for a_i, s_j in zip(ri, cj):
                if C[a_i, s_j] < BIG:
                    od = [D[o, s_j] for o in range(len(active)) if o != a_i]
                    if od and min(od) < 18.0:
                        continue
                    active[a_i]["frames"].append(t)
                    active[a_i]["pts"].append(S[s_j].copy())
                    ma.add(a_i); ms.add(s_j)
            na = []
            for a_i, tr in enumerate(active):
                if a_i in ma: na.append(tr)
                else: finished.append(tr)
            for s_j, pt in enumerate(solo):
                if s_j not in ms:
                    na.append({"seed": None, "frames": [t], "pts": [pt.copy()]})
            active = na
        else:
            finished.extend(active)
            active = [{"seed": None, "frames": [t], "pts": [pt.copy()]} for pt in solo]
    finished.extend(active)
    trs = [tr for tr in finished if len(tr["pts"]) >= 2 or tr["seed"] is not None or tr["frames"][-1] == T - 1]
    trs.sort(key=lambda tr: tr["frames"][0])
    for tr in trs:
        pts = np.array(tr["pts"], dtype=np.float32); fs = np.array(tr["frames"])
        if len(pts) >= 2:
            k = min(3, len(pts) - 1)
            tr["v0"] = (pts[k] - pts[0]) / max(1, fs[k] - fs[0])
            tr["v1"] = (pts[-1] - pts[-1 - k]) / max(1, fs[-1] - fs[-1 - k])
        else:
            tr["v0"] = np.zeros(2, dtype=np.float32); tr["v1"] = np.zeros(2, dtype=np.float32)
    N = len(trs); BIG = 1e6
    C = np.full((N, N), BIG, dtype=np.float64)
    for i, a in enumerate(trs):
        t_a, p_a, v_a = a["frames"][-1], a["pts"][-1], a["v1"]
        for j, b in enumerate(trs):
            t_b = b["frames"][0]; dt = t_b - t_a
            if dt < 1 or dt > 35: continue
            p_b, v_b = b["pts"][0], b["v0"]
            if float(np.linalg.norm(p_b - p_a)) > 32.0 * dt + 18.0: continue
            e_fwd = float(np.linalg.norm((p_a + v_a * dt) - p_b))
            e_bwd = float(np.linalg.norm((p_b - v_b * dt) - p_a))
            v_avg = (p_b - p_a) / dt
            e_vel = float(np.linalg.norm(v_avg - v_a) + np.linalg.norm(v_avg - v_b))
            na, nb, nm = float(np.linalg.norm(v_a)), float(np.linalg.norm(v_b)), float(np.linalg.norm(v_avg))
            ang = 0.0
            if na > 2.0 and nb > 2.0: ang += 14.0 * (1.0 - float(np.dot(v_a, v_b) / (na * nb)))
            if na > 2.0 and nm > 2.0: ang += 8.0 * (1.0 - float(np.dot(v_a, v_avg) / (na * nm)))
            cost = 0.5 * (e_fwd + e_bwd) + 1.8 * e_vel + ang + 0.3 * dt
            if cost < 180.0: C[i, j] = cost
    C_aug = np.full((N, 2 * N), BIG, dtype=np.float64)
    C_aug[:, :N] = C
    for i in range(N): C_aug[i, N + i] = 180.0
    ri, cj = linear_sum_assignment(C_aug)
    nxt = {int(i): int(j) for i, j in zip(ri, cj) if j < N and C[i, j] < 180.0}
    out = {}
    for i, tr in enumerate(trs):
        if tr["seed"] is not None:
            cur = i
            while cur in nxt: cur = nxt[cur]
            pt = trs[cur]["pts"][-1]
            out[fids[tr["seed"]]] = [round(float(pt[0]), 2), round(float(pt[1]), 2)]
    return out

ans = {"clips": {}}
for cid in sorted(seeds.keys()):
    fids = sorted(seeds[cid].keys())
    s0 = np.array([seeds[cid][fid] for fid in fids], dtype=np.float32)
    ans["clips"][cid] = track_clip(WS / "clips" / f"{cid}.mp4", fids, s0)
(WS / "answer.json").write_text(json.dumps(ans, indent=2) + "\n", encoding="utf-8")
PY
