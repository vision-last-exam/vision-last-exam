#!/usr/bin/env bash
set -euo pipefail

python3 - --assets /workspace/assets --out /workspace/answer.json <<'PY'
#!/usr/bin/env python3
"""Blind reference solver for game-lowphoton-cards-001 (reads ONLY /workspace/assets)."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

RANK_VALUE = {str(r): r for r in range(2, 11)}
RANK_VALUE["A"] = 14

VALID_CATEGORIES = [
    "high_card",
    "one_pair",
    "two_pair",
    "three_of_a_kind",
    "straight",
    "flush",
    "full_house",
    "four_of_a_kind",
    "straight_flush",
]


def load_u16(path: Path) -> np.ndarray:
    return np.array(Image.open(path), dtype=np.uint16)


def extract_phantom_stats(ph: np.ndarray, layout: dict) -> tuple[np.ndarray, float, float]:
    means = []
    hf_stds = []
    for step in layout["phantom_steps_top_to_bottom"]:
        y0, y1 = step["y_range_inclusive_exclusive"]
        x0, x1 = step["x_range_inclusive_exclusive"]
        patch = ph[y0:y1, x0:x1].astype(np.float64)
        means.append(float(np.mean(patch)))
        diff = (patch[:, 1:] - patch[:, :-1]) / np.sqrt(2.0)
        hf_stds.append(float(np.std(diff)))
    # Step 1 (brightest) corresponds to card-stock reflectance domain
    return np.array(means, dtype=np.float64), float(means[0]), float(hf_stds[0])


def apply_cal(val: np.ndarray | float, xv: np.ndarray, yv: np.ndarray) -> np.ndarray | float:
    arr = np.asarray(val, dtype=np.float64)
    scalar = arr.ndim == 0
    arr1 = np.atleast_1d(arr).copy()
    out = np.interp(arr1, xv, yv)
    lo = arr1 < xv[0]
    if np.any(lo):
        sl = (yv[1] - yv[0]) / (xv[1] - xv[0])
        out[lo] = np.maximum(0.0, yv[0] + sl * (arr1[lo] - xv[0]))
    hi = arr1 > xv[-1]
    if np.any(hi):
        sh = (yv[-1] - yv[-2]) / (xv[-1] - xv[-2])
        out[hi] = yv[-1] + sh * (arr1[hi] - xv[-1])
    return float(out[0]) if scalar else out.reshape(arr.shape)


def evaluate_poker_hand(card_codes: list[str]) -> tuple[str, tuple]:
    ranks = sorted([RANK_VALUE[c[:-1]] for c in card_codes], reverse=True)
    suits = [c[-1] for c in card_codes]
    is_flush = len(set(suits)) == 1

    uniq = sorted(set(ranks), reverse=True)
    is_straight = False
    straight_high = 0
    if len(uniq) == 5:
        if uniq[0] - uniq[4] == 4:
            is_straight = True
            straight_high = uniq[0]
        elif uniq == [14, 5, 4, 3, 2]:
            is_straight = True
            straight_high = 5

    cnt = Counter(ranks)
    groups = sorted(cnt.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)
    counts = [g[1] for g in groups]
    ordered_ranks = tuple(g[0] for g in groups)

    if is_straight and is_flush:
        cat = "straight_flush"
        score = (8, (straight_high,))
    elif counts == [4, 1]:
        cat = "four_of_a_kind"
        score = (7, ordered_ranks)
    elif counts == [3, 2]:
        cat = "full_house"
        score = (6, ordered_ranks)
    elif is_flush:
        cat = "flush"
        score = (5, tuple(ranks))
    elif is_straight:
        cat = "straight"
        score = (4, (straight_high,))
    elif counts == [3, 1, 1]:
        cat = "three_of_a_kind"
        score = (3, ordered_ranks)
    elif counts == [2, 2, 1]:
        cat = "two_pair"
        score = (2, ordered_ranks)
    elif counts == [2, 1, 1, 1]:
        cat = "one_pair"
        score = (1, ordered_ranks)
    else:
        cat = "high_card"
        score = (0, tuple(ranks))
    return cat, score


def solve(assets_dir: Path, out_path: Path) -> None:
    layout = json.loads((assets_dir / "calibration_layout.json").read_text(encoding="utf-8"))
    ph_ref = load_u16(assets_dir / "phantoms" / "phantom_reference.png")
    ref_means, _, _ = extract_phantom_stats(ph_ref, layout)

    regimes = {}
    for rname in ["regime_A", "regime_B", "regime_C"]:
        ph = load_u16(assets_dir / "phantoms" / f"phantom_{rname}.png")
        means, step1_mean, step1_hf = extract_phantom_stats(ph, layout)
        order = np.argsort(means)
        regimes[rname] = {
            "xv": means[order],
            "yv": ref_means[order],
            "step1_mean": step1_mean,
            "step1_hf": step1_hf,
        }

    cards_out = {}
    hands_cards = {"hand_1": [], "hand_2": [], "hand_3": []}

    for hid in ["hand_1", "hand_2", "hand_3"]:
        for j in range(1, 6):
            cid = f"card_{j}"
            img = load_u16(assets_dir / "hands" / hid / f"{cid}.png")
            # Canonical portrait orientation (400 x 630) for uniform morphological scales
            if img.shape[1] > img.shape[0]:
                img_p = np.rot90(img, k=1)
            else:
                img_p = img

            arr = img_p.astype(np.float64)
            # Select spatial card-stock mask on smoothed image (avoids truncating raw noise tails!)
            arr_smooth = cv2.GaussianBlur(arr.astype(np.float32), (15, 15), 3.0)
            s_thresh = float(np.percentile(arr_smooth, 65))
            stock_spatial = cv2.erode((arr_smooth >= s_thresh).astype(np.uint8), np.ones((7, 7), np.uint8), iterations=1) > 0
            stock_level = float(np.mean(arr[stock_spatial]))
            diff_h = (arr[:, 1:] - arr[:, :-1]) / np.sqrt(2.0)
            pair_mask = stock_spatial[:, 1:] & stock_spatial[:, :-1]
            hf_noise = float(np.std(diff_h[pair_mask]))

            # Match regime in normalized (log_intensity, log_hf_noise) space
            best_reg = min(
                regimes.keys(),
                key=lambda r: (
                    (np.log(max(stock_level, 1.0)) - np.log(regimes[r]["step1_mean"])) ** 2
                    + (np.log(max(hf_noise, 1.0)) - np.log(regimes[r]["step1_hf"])) ** 2
                ),
            )
            xv = regimes[best_reg]["xv"]
            yv = regimes[best_reg]["yv"]

            # Map entire card to reference radiometric scale and segment main pips
            cal_img = apply_cal(arr, xv, yv)
            cal_blur = cv2.GaussianBlur(cal_img.astype(np.float32), (13, 13), 2.8)
            stock_est = float(np.percentile(cal_blur, 80))
            ink_mask = (cal_blur < 0.78 * stock_est).astype(np.uint8)
            n_cc, lab, stats, _ = cv2.connectedComponentsWithStats(ink_mask)
            main_pips = [i for i in range(1, n_cc) if 3200 < stats[i, cv2.CC_STAT_AREA] < 9800]

            pip_count = len(main_pips)
            rank_str = "A" if pip_count == 1 else str(pip_count)

            pip_core = cv2.erode(np.isin(lab, main_pips).astype(np.uint8), np.ones((7, 7), np.uint8), iterations=1)
            stock_core = cv2.erode((cal_blur > 0.88 * stock_est).astype(np.uint8), np.ones((11, 11), np.uint8), iterations=1)
            i_pip_raw = float(np.mean(arr[pip_core > 0]))
            i_stock_raw = float(np.mean(arr[stock_core > 0]))
            cal_ratio = float(apply_cal(i_pip_raw, xv, yv) / apply_cal(i_stock_raw, xv, yv))

            # Geometric pip contour solidity on fine-scale denoised image (sigma=1.5 at 2x resolution)
            cal_fine = cv2.GaussianBlur(cal_img.astype(np.float32), (7, 7), 1.5)
            ink_f = (cal_fine < 0.78 * stock_est).astype(np.uint8)
            nf, labf, stf, _ = cv2.connectedComponentsWithStats(ink_f)
            bigf = [i for i in range(1, nf) if 3200 < stf[i, cv2.CC_STAT_AREA] < 9800]
            solidities = []
            for bi in bigf:
                cnts, _ = cv2.findContours((labf == bi).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                cnt = max(cnts, key=cv2.contourArea)
                hull_a = max(cv2.contourArea(cv2.convexHull(cnt)), 1.0)
                solidities.append(float(cv2.contourArea(cnt) / hull_a))
            med_sol = float(np.median(solidities))

            # Calibrated monochrome reflectance cleanly separates Red azo ink (~0.46-0.53) vs Black carbon ink (~0.11-0.15)
            # Pip contour solidity cleanly separates Heart (~0.94) vs Diamond (~0.88) and Spade (~0.83) vs Club (~0.80)
            if cal_ratio > 0.30:
                suit = "H" if med_sol > 0.908 else "D"
            else:
                suit = "S" if med_sol > 0.816 else "C"

            card_code = f"{rank_str}{suit}"
            key = f"{hid}/{cid}"
            cards_out[key] = {
                "regime": best_reg,
                "card_code": card_code,
                "calibrated_ink_ratio": round(cal_ratio, 5),
            }
            hands_cards[hid].append(card_code)

    hands_out = {}
    hand_scores = {}
    for hid, c_list in hands_cards.items():
        cat, sc = evaluate_poker_hand(c_list)
        hands_out[hid] = cat
        hand_scores[hid] = sc

    ranking = sorted(hands_cards.keys(), key=lambda h: hand_scores[h], reverse=True)
    answer = {
        "cards": cards_out,
        "hands": hands_out,
        "ranking_strongest_to_weakest": ranking,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(answer, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", type=Path, default=Path("/workspace/assets"))
    ap.add_argument("--out", type=Path, default=Path("/workspace/answer.json"))
    args = ap.parse_args()
    solve(args.assets, args.out)

PY
