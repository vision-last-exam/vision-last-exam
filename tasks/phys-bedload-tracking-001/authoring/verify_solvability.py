#!/usr/bin/env python3
"""Adversarial controls, classical-tracker baselines, and 24 verifier edge-case tests for vle/phys-bedload-tracking-001."""
from __future__ import annotations

import copy
import json
import random
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

TASK_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK_DIR / "tests"))
from evaluate import evaluate  # noqa: E402


def eval_pred(gt_path: Path, matches: dict[str, dict[str, str]]) -> dict:
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        json.dump({"matches": matches}, tf)
        p = Path(tf.name)
    try:
        return evaluate(gt_path, p)
    finally:
        p.unlink(missing_ok=True)


def run_raw_case(gt_path: Path, raw_content: bytes | str | None) -> dict:
    if raw_content is None:
        return evaluate(gt_path, Path("/tmp/nonexistent_vle_bedload_pred_999999.json"))
    with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as tf:
        tf.write(raw_content.encode("utf-8") if isinstance(raw_content, str) else raw_content)
        p = Path(tf.name)
    try:
        return evaluate(gt_path, p)
    finally:
        p.unlink(missing_ok=True)


def load_frames(mp4_path: Path) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(mp4_path))
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
    cap.release()
    return frames


def detect_beads(gray: np.ndarray, tmpl: np.ndarray) -> np.ndarray:
    res = cv2.matchTemplate(gray.astype(np.float32), tmpl, cv2.TM_CCOEFF_NORMED)
    mx = cv2.dilate(res, np.ones((11, 11), np.uint8))
    ys, xs = np.where((res == mx) & (res > 0.42))
    if len(xs) == 0:
        return np.zeros((0, 2), dtype=np.float64)
    return np.column_stack([xs + 11.0, ys + 11.0]).astype(np.float64)


def build_template_from_start(gray0: np.ndarray, start_pts: np.ndarray) -> np.ndarray:
    patches = []
    h, w = gray0.shape
    for x, y in start_pts:
        xi, yi = int(round(x)), int(round(y))
        if 11 <= xi < w - 11 and 11 <= yi < h - 11:
            patches.append(gray0[yi - 11 : yi + 12, xi - 11 : xi + 12].astype(np.float32))
    return np.mean(patches, axis=0).astype(np.float32)


def run_tracker(frames: list[np.ndarray], start_pts: np.ndarray, end_pts: np.ndarray, use_vel: bool) -> list[int]:
    tmpl = build_template_from_start(frames[0], start_pts)
    pos = start_pts.copy()
    vel = np.zeros_like(pos)
    for fr in frames[1:]:
        det = detect_beads(fr, tmpl)
        pred = pos + vel if use_vel else pos
        if len(det) == 0:
            pos = pred
            continue
        cost = np.linalg.norm(pred[:, None, :] - det[None, :, :], axis=-1)
        r, c = linear_sum_assignment(cost)
        for ri, ci in zip(r, c):
            if cost[ri, ci] < 24.0:
                new_p = det[ci]
                if use_vel:
                    vel[ri] = 0.6 * (new_p - pos[ri]) + 0.4 * vel[ri]
                pos[ri] = new_p
            else:
                pos[ri] = pred[ri]
    cost_f = np.linalg.norm(pos[:, None, :] - end_pts[None, :, :], axis=-1)
    _, c = linear_sum_assignment(cost_f)
    return [int(ci) for ci in c]


def run_verifier_edge_cases(gt_path: Path) -> None:
    gt_matches = json.loads(gt_path.read_text(encoding="utf-8"))["matches"]
    assert run_raw_case(gt_path, json.dumps({"matches": gt_matches}))["reward"] == 1
    sw = copy.deepcopy(gt_matches)
    sw["clip_a"]["S01"], sw["clip_a"]["S02"] = sw["clip_a"]["S02"], sw["clip_a"]["S01"]
    r = run_raw_case(gt_path, json.dumps({"matches": sw}))
    assert r["valid_format"] is True and r["reward"] == 0 and r["correct_count"] == 18
    sw2 = copy.deepcopy(gt_matches)
    sw2["clip_b"]["S09"], sw2["clip_b"]["S10"] = sw2["clip_b"]["S10"], sw2["clip_b"]["S09"]
    r = run_raw_case(gt_path, json.dumps({"matches": sw2}))
    assert r["valid_format"] is True and r["reward"] == 0 and r["correct_count"] == 18
    for bad in [None, "", "{bad", b"\xff\xfe\x00\x02", json.dumps([gt_matches]), json.dumps({"matches": gt_matches, "extra": 1}), json.dumps({"matches": {"clip_a": gt_matches["clip_a"]}})]:
        assert run_raw_case(gt_path, bad)["valid_format"] is False
    ec = copy.deepcopy(gt_matches); ec["clip_c"] = copy.deepcopy(gt_matches["clip_a"])
    assert run_raw_case(gt_path, json.dumps({"matches": ec}))["valid_format"] is False
    bl = copy.deepcopy(gt_matches); bl["clip_a"] = list(gt_matches["clip_a"].items())
    assert run_raw_case(gt_path, json.dumps({"matches": bl}))["valid_format"] is False
    ms = copy.deepcopy(gt_matches); del ms["clip_a"]["S10"]
    assert run_raw_case(gt_path, json.dumps({"matches": ms}))["valid_format"] is False
    es = copy.deepcopy(gt_matches); es["clip_a"]["S11"] = "E01"
    assert run_raw_case(gt_path, json.dumps({"matches": es}))["valid_format"] is False
    dv = copy.deepcopy(gt_matches); dv["clip_a"]["S02"] = dv["clip_a"]["S01"]
    assert run_raw_case(gt_path, json.dumps({"matches": dv}))["valid_format"] is False
    for bad_e in ["E11", "E00", gt_matches["clip_a"]["S01"].lower(), f" {gt_matches['clip_a']['S01']} "]:
        oe = copy.deepcopy(gt_matches); oe["clip_b"]["S01"] = bad_e
        assert run_raw_case(gt_path, json.dumps({"matches": oe}))["valid_format"] is False
    inner_a = ", ".join(f'"{k}": "{v}"' for k, v in gt_matches["clip_a"].items())
    for raw_dup in [
        '{"matches": {"clip_a": {"S01": "E01", ' + inner_a + '}, "clip_b": ' + json.dumps(gt_matches["clip_b"]) + "}}",
        '{"matches": {"clip_a": {" S01 ": "E01", ' + inner_a + '}, "clip_b": ' + json.dumps(gt_matches["clip_b"]) + "}}",
    ]:
        assert run_raw_case(gt_path, raw_dup)["valid_format"] is False
    for bad_val in [1, True, None, ["E04"]]:
        nv = copy.deepcopy(gt_matches); nv["clip_a"]["S01"] = bad_val
        assert run_raw_case(gt_path, json.dumps({"matches": nv}))["valid_format"] is False
    for tok in ["NaN", "Infinity", "-Infinity", "9" * 500]:
        assert run_raw_case(gt_path, '{"matches": {"clip_a": {"S01": ' + tok + '}, "clip_b": {}}}')["valid_format"] is False
    assert run_raw_case(gt_path, " " * 1_100_000)["valid_format"] is False
    print("ALL 24 VERIFIER EDGE-CASE TESTS PASSED!")


def main() -> None:
    assets = TASK_DIR / "environment/assets"
    gt_path = TASK_DIR / "tests/gt.json"
    beads = json.loads((assets / "beads.json").read_text(encoding="utf-8"))

    clip_frames = {}
    for cname in ("clip_a", "clip_b"):
        frs = load_frames(assets / beads[cname]["video"])
        assert len(frs) == beads[cname]["num_frames"] == 121
        assert frs[0].shape == (100, 1020)
        clip_frames[cname] = frs

    sids = [f"S{i:02d}" for i in range(1, 11)]
    eids = [f"E{i:02d}" for i in range(1, 11)]

    m_ord, m_nn, m_t_nn, m_t_kf, m_rand = {}, {}, {}, {}, {}
    rng = random.Random(42)
    for cname in ("clip_a", "clip_b"):
        s_sorted = sorted(sids, key=lambda s: beads[cname]["start_beads"][s][0])
        e_sorted = sorted(eids, key=lambda e: beads[cname]["end_beads"][e][0])
        m_ord[cname] = dict(zip(s_sorted, e_sorted))

        sp = np.array([beads[cname]["start_beads"][s] for s in sids], dtype=np.float64)
        ep = np.array([beads[cname]["end_beads"][e] for e in eids], dtype=np.float64)
        _, c = linear_sum_assignment(np.linalg.norm(sp[:, None, :] - ep[None, :, :], axis=-1))
        m_nn[cname] = {sids[i]: eids[int(c[i])] for i in range(10)}

        m_t_nn[cname] = {sids[i]: eids[j] for i, j in enumerate(run_tracker(clip_frames[cname], sp, ep, use_vel=False))}
        m_t_kf[cname] = {sids[i]: eids[j] for i, j in enumerate(run_tracker(clip_frames[cname], sp, ep, use_vel=True))}

        perm = list(eids)
        rng.shuffle(perm)
        m_rand[cname] = dict(zip(sids, perm))

    for name, pred in [
        ("order_preserving_x", m_ord),
        ("start_end_nearest_neighbor", m_nn),
        ("template_nn_tracker", m_t_nn),
        ("template_kalman_hungarian", m_t_kf),
        ("blind_random_bijection", m_rand),
    ]:
        rep = eval_pred(gt_path, pred)
        summary = {"baseline": name, "correct": rep["correct_count"], "total": rep["total"], "by_clip": rep["by_clip"], "valid_format": rep["valid_format"], "reward": rep["reward"]}
        print(json.dumps(summary))
        assert rep["reward"] == 0, f"Baseline unexpectedly passed: {summary}"
    print("ALL 5 ADVERSARIAL / CLASSICAL TRACKER CONTROLS PASSED (reward = 0)")
    run_verifier_edge_cases(gt_path)


if __name__ == "__main__":
    main()
