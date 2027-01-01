#!/usr/bin/env python3
"""Ablation & adversarial negative baselines for sport-dance-uniform-mot-001 (16 clone-uniform clips, 134 athletes)."""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
import cv2
import numpy as np

TASK_DIR = Path(__file__).resolve().parent.parent
EVAL_SCRIPT = TASK_DIR / "tests" / "evaluate.py"
GT_PATH = TASK_DIR / "tests" / "gt.json"
ASSETS_DIR = TASK_DIR / "environment" / "assets"
MANIFEST_PATH = ASSETS_DIR / "formations.json"


def resolve_assets_dir(user_path: str | None) -> Path:
    candidates: list[Path] = []
    if user_path:
        p = Path(user_path).resolve()
        candidates.extend([p, p / "assets"])
    candidates.extend([ASSETS_DIR, Path("/workspace"), Path("/workspace/assets")])
    for c in candidates:
        if (c / "formations.json").is_file() and (c / "clips" / "formation_01.mp4").is_file():
            return c
    raise FileNotFoundError(f"Could not locate formations.json and clips/ (checked {[str(x) for x in candidates]})")


def hungarian_min(cost: np.ndarray) -> tuple[int, ...]:
    n = cost.shape[0]
    u = np.zeros(n + 1, dtype=np.float64)
    v = np.zeros(n + 1, dtype=np.float64)
    p = np.zeros(n + 1, dtype=np.int64)
    way = np.zeros(n + 1, dtype=np.int64)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = np.full(n + 1, 1e18, dtype=np.float64)
        used = np.zeros(n + 1, dtype=bool)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = 1e18
            j1 = 0
            for j in range(1, n + 1):
                if not used[j]:
                    cur = cost[i0 - 1, j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    ans = [0] * n
    for j in range(1, n + 1):
        ans[p[j] - 1] = j - 1
    return tuple(ans)


def run_eval(payload: str | None) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        pred_path = tdp / "answer.json"
        log_dir = tdp / "logs"
        if payload is not None:
            pred_path.write_text(payload, encoding="utf-8")
        env = {
            "PATH": "/usr/bin:/bin",
            "VLE_GT_PATH": str(GT_PATH),
            "VLE_PRED_PATH": str(pred_path),
            "VLE_LOG_DIR": str(log_dir),
        }
        res = subprocess.run([sys.executable, str(EVAL_SCRIPT)], env=env, capture_output=True, text=True)
        assert res.returncode == 0, f"Evaluator crashed: {res.stderr}"
        rew = int((log_dir / "reward.txt").read_text(encoding="utf-8").strip())
        rep = json.loads((log_dir / "report.json").read_text(encoding="utf-8"))
        assert not (log_dir / "reward.json").exists(), "Must not emit reward.json"
        return rew, rep


def strip_color_desc(bgr: np.ndarray, box: list[float]) -> np.ndarray:
    H, W = bgr.shape[:2]
    x, y, w, h = box
    x0, y0 = max(0, int(round(x + 0.15 * w))), max(0, int(round(y + 0.08 * h)))
    x1, y1 = min(W, int(round(x + 0.85 * w))), min(H, int(round(y + 0.92 * h)))
    crop = bgr[y0:y1, x0:x1]
    if crop.size == 0 or crop.shape[0] < 6 or crop.shape[1] < 4:
        return np.zeros(180, dtype=np.float32)
    crop = cv2.resize(crop, (24, 60))
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB)
    parts = []
    for s in range(6):
        sh = hsv[s * 10 : (s + 1) * 10]
        sl = lab[s * 10 : (s + 1) * 10]
        hh = cv2.calcHist([sh], [0, 1], None, [6, 3], [0, 180, 0, 256]).ravel()
        hl = cv2.calcHist([sl], [0, 1, 2], None, [3, 2, 2], [0, 256, 0, 256, 0, 256]).ravel()
        v = np.concatenate([hh, hl]).astype(np.float32)
        v /= np.linalg.norm(v) + 1e-6
        parts.append(v)
    vec = np.concatenate(parts)
    return vec / (np.linalg.norm(vec) + 1e-6)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--assets-dir", default=None, help="Path to environment/assets or /workspace")
    ap.add_argument("--workspace", default=None, help="Alias for --assets-dir")
    args = ap.parse_args()
    assets_dir = resolve_assets_dir(args.assets_dir or args.workspace)

    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    manifest = json.loads((assets_dir / "formations.json").read_text(encoding="utf-8"))

    # 1. Missing / malformed / duplicate JSON / non-bijective
    assert run_eval(None)[0] == 0
    assert run_eval("{invalid json")[0] == 0
    gt_clean = gt["clips"]
    dup = '{"clips": ' + json.dumps(gt_clean) + ', "clips": ' + json.dumps(gt_clean) + "}"
    assert run_eval(dup)[0] == 0

    non_bij = json.loads(json.dumps({"clips": gt_clean}))
    non_bij["clips"]["formation_01"]["identity_mapping"]["A2"] = non_bij["clips"]["formation_01"]["identity_mapping"]["A1"]
    assert run_eval(json.dumps(non_bij))[0] == 0

    # 2. Naive no-crossover left-to-right baseline -> reward = 0 (0/8 exact clips)
    no_cross = {"clips": {}}
    for c in manifest["clips"]:
        a_keys = sorted(c["start_athletes"].keys(), key=lambda s: int(s[1:]))
        b_lr = sorted(c["end_boxes"].keys(), key=lambda b: c["end_boxes"][b][0] + 0.5 * c["end_boxes"][b][2])
        ck_ords = {str(ck["frame_index"]): a_keys for ck in c["intermediate_checkpoints"]}
        no_cross["clips"][c["clip_id"]] = {
            "identity_mapping": {a_keys[i]: b_lr[i] for i in range(len(a_keys))},
            "checkpoint_left_to_right_orders": ck_ords,
            "end_left_to_right_order": a_keys,
        }
    r_nc, rep_nc = run_eval(json.dumps(no_cross))
    assert r_nc == 0 and rep_nc["exact_clips"] == 0, f"No-crossover baseline should get 0/8 clips, got {rep_nc}"

    # 3. JSON-only checkpoint-to-checkpoint nearest-Euclidean Hungarian chaining -> reward = 0
    ckpt_near = {"clips": {}}
    for c in manifest["clips"]:
        a_keys = sorted(c["start_athletes"].keys(), key=lambda s: int(s[1:]))
        b_keys = sorted(c["end_boxes"].keys(), key=lambda s: int(s[1:]))
        k = len(a_keys)
        stages = [([c["start_athletes"][ak] for ak in a_keys], None)]
        for ck in c["intermediate_checkpoints"]:
            stages.append((ck["unlabeled_boxes"], str(ck["frame_index"])))
        stages.append(([c["end_boxes"][bk] for bk in b_keys], "END"))
        cur = list(range(k))
        ck_ords = {}
        for si in range(len(stages) - 1):
            b0, _ = stages[si]
            b1, tag = stages[si + 1]
            cost = np.array(
                [
                    [
                        math.hypot(
                            (b0[u][0] + 0.5 * b0[u][2]) - (b1[v][0] + 0.5 * b1[v][2]),
                            (b0[u][1] + 0.5 * b0[u][3]) - (b1[v][1] + 0.5 * b1[v][3]),
                        )
                        for v in range(k)
                    ]
                    for u in range(k)
                ],
                dtype=np.float64,
            )
            perm = hungarian_min(cost)
            cur = [perm[cur[i]] for i in range(k)]
            if tag != "END":
                lr = sorted(range(k), key=lambda i: (b1[cur[i]][0] + 0.5 * b1[cur[i]][2], i))
                ck_ords[tag] = [a_keys[i] for i in lr]
        eb = stages[-1][0]
        imap = {a_keys[i]: b_keys[cur[i]] for i in range(k)}
        eord = [a_keys[i] for i in sorted(range(k), key=lambda i: (eb[cur[i]][0] + 0.5 * eb[cur[i]][2], i))]
        ckpt_near["clips"][c["clip_id"]] = {
            "identity_mapping": imap,
            "checkpoint_left_to_right_orders": ck_ords,
            "end_left_to_right_order": eord,
        }
    r_cn, rep_cn = run_eval(json.dumps(ckpt_near))
    assert r_cn == 0, f"Checkpoint nearest-box chaining must fail, got {rep_cn}"

    # 4. 6-Strip HSV+LAB Appearance Color-ReID baseline across all checkpoints -> 2/8 exact clips, reward = 0 (clone-uniform proof!)
    reid_pred = {"clips": {}}
    for c in manifest["clips"]:
        cap = cv2.VideoCapture(str(assets_dir / c["clip_path"]))
        frames = [fr for ok, fr in iter(lambda: cap.read(), (False, None))]
        cap.release()
        a_keys = sorted(c["start_athletes"].keys(), key=lambda s: int(s[1:]))
        b_keys = sorted(c["end_boxes"].keys(), key=lambda s: int(s[1:]))
        k = len(a_keys)
        stages = [(0, [c["start_athletes"][ak] for ak in a_keys], None)]
        for ck in c["intermediate_checkpoints"]:
            stages.append((int(ck["frame_index"]), ck["unlabeled_boxes"], str(ck["frame_index"])))
        stages.append((len(frames) - 1, [c["end_boxes"][bk] for bk in b_keys], "END"))
        cur = list(range(k))
        ck_ords = {}
        for si in range(len(stages) - 1):
            t0, b0, _ = stages[si]
            t1, b1, tag = stages[si + 1]
            d0 = np.stack([strip_color_desc(frames[t0], bx) for bx in b0])
            d1 = np.stack([strip_color_desc(frames[t1], bx) for bx in b1])
            cost = 1.0 - (d0 @ d1.T)
            perm = hungarian_min(cost.astype(np.float64))
            cur = [perm[cur[i]] for i in range(k)]
            if tag != "END":
                lr = sorted(range(k), key=lambda i: (b1[cur[i]][0] + 0.5 * b1[cur[i]][2], i))
                ck_ords[tag] = [a_keys[i] for i in lr]
        eb = stages[-1][1]
        imap = {a_keys[i]: b_keys[cur[i]] for i in range(k)}
        eord = [a_keys[i] for i in sorted(range(k), key=lambda i: (eb[cur[i]][0] + 0.5 * eb[cur[i]][2], i))]
        reid_pred["clips"][c["clip_id"]] = {
            "identity_mapping": imap,
            "checkpoint_left_to_right_orders": ck_ords,
            "end_left_to_right_order": eord,
        }
    r_reid, rep_reid = run_eval(json.dumps(reid_pred))
    assert r_reid == 0 and rep_reid["exact_clips"] <= 3 and rep_reid["matched_athletes"] < 65, (
        f"6-Strip HSV+LAB Color ReID must fail (<=3/16 exact clips, <65/134 athletes) on clone-uniform dancers, got {rep_reid}"
    )

    # 5. Replay recorded airgapped frontier model self-evaluation prediction if present -> reward = 0
    fe_path = TASK_DIR / "authoring" / "frontier_self_eval.json"
    if fe_path.is_file():
        feval = json.loads(fe_path.read_text(encoding="utf-8"))
        if set(feval["prediction"].get("clips", {}).keys()) == set(gt_clean.keys()):
            r_fe, rep_fe = run_eval(json.dumps(feval["prediction"]))
            assert r_fe == 0, f"Frontier self-eval replay must score 0, got {rep_fe}"
            print(
                f"Frontier self-eval replay verified: reward = {r_fe}, "
                f"exact_clips = {rep_fe['exact_clips']}/{rep_fe['total_clips']}, "
                f"matched_athletes = {rep_fe['matched_athletes']}/{rep_fe['total_athletes']}"
            )

    # 6. Exact GT sanity check
    assert run_eval(json.dumps({"clips": gt_clean}))[0] == 1
    n_clips = len(gt_clean)
    n_ath = sum(len(v["identity_mapping"]) for v in gt_clean.values())
    n_ck = sum(len(v["checkpoint_left_to_right_orders"]) for v in gt_clean.values())
    print(
        f"All ablations PASSED: No-crossover={rep_nc['exact_clips']}/{n_clips} ({rep_nc['matched_athletes']}/{n_ath} ath, {rep_nc['matched_checkpoints']}/{n_ck} ck), "
        f"Checkpoint-Nearest={rep_cn['exact_clips']}/{n_clips} ({rep_cn['matched_athletes']}/{n_ath} ath, {rep_cn['matched_checkpoints']}/{n_ck} ck), "
        f"6-Strip-Color-ReID={rep_reid['exact_clips']}/{n_clips} ({rep_reid['matched_athletes']}/{n_ath} ath, {rep_reid['matched_checkpoints']}/{n_ck} ck), "
        f"GT={n_clips}/{n_clips} ({n_ath}/{n_ath})."
    )


if __name__ == "__main__":
    main()
