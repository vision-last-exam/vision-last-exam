#!/usr/bin/env python3
"""Offline deterministic grader for game-lowphoton-cards-001."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

VALID_REGIMES = {"regime_A", "regime_B", "regime_C"}
VALID_HANDS = {
    "high_card",
    "one_pair",
    "two_pair",
    "three_of_a_kind",
    "straight",
    "flush",
    "full_house",
    "four_of_a_kind",
    "straight_flush",
}


def load_json_reject_duplicates(path: Path) -> object:
    def hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
        out: dict[str, object] = {}
        for k, v in pairs:
            if k in out:
                raise ValueError(f"Duplicate JSON key: {k!r}")
            out[k] = v
        return out

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=hook)


def write_result(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{int(reward)}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", type=Path, required=True)
    ap.add_argument("--pred", type=Path, required=True)
    ap.add_argument("--reward", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    tol = float(gt["ratio_abs_tolerance"])

    if not args.pred.is_file():
        write_result(args.reward, args.report, 0, {"reward": 0, "error": "Missing /workspace/answer.json"})
        return 0

    try:
        pred = load_json_reject_duplicates(args.pred)
    except Exception as exc:
        write_result(args.reward, args.report, 0, {"reward": 0, "error": f"Invalid JSON: {exc}"})
        return 0

    if not isinstance(pred, dict):
        write_result(args.reward, args.report, 0, {"reward": 0, "error": "Top-level JSON must be an object"})
        return 0

    expected_top = {"cards", "hands", "ranking_strongest_to_weakest"}
    if set(pred.keys()) != expected_top:
        write_result(
            args.reward,
            args.report,
            0,
            {"reward": 0, "error": f"Top-level keys must be {sorted(expected_top)}, got {sorted(pred.keys())}"},
        )
        return 0

    p_cards = pred["cards"]
    p_hands = pred["hands"]
    p_rank = pred["ranking_strongest_to_weakest"]

    if not isinstance(p_cards, dict) or set(p_cards.keys()) != set(gt["cards"].keys()):
        write_result(args.reward, args.report, 0, {"reward": 0, "error": "cards keys mismatch expected 15 hand_i/card_j keys"})
        return 0
    if not isinstance(p_hands, dict) or set(p_hands.keys()) != set(gt["hands"].keys()):
        write_result(args.reward, args.report, 0, {"reward": 0, "error": "hands keys mismatch expected hand_1..hand_3"})
        return 0
    if not isinstance(p_rank, list) or len(p_rank) != 3 or set(p_rank) != {"hand_1", "hand_2", "hand_3"}:
        write_result(args.reward, args.report, 0, {"reward": 0, "error": "ranking_strongest_to_weakest must be a permutation of hand_1..hand_3"})
        return 0

    regime_ok = 0
    code_ok = 0
    ratio_ok = 0
    per_card = {}

    for k, g_item in gt["cards"].items():
        item = p_cards[k]
        if not isinstance(item, dict) or set(item.keys()) != {"regime", "card_code", "calibrated_ink_ratio"}:
            write_result(args.reward, args.report, 0, {"reward": 0, "error": f"Malformed card entry for {k}"})
            return 0
        reg = item["regime"]
        code = item["card_code"]
        rat = item["calibrated_ink_ratio"]
        if not isinstance(reg, str) or reg not in VALID_REGIMES:
            write_result(args.reward, args.report, 0, {"reward": 0, "error": f"Invalid regime for {k}: {reg!r}"})
            return 0
        if not isinstance(code, str) or not code:
            write_result(args.reward, args.report, 0, {"reward": 0, "error": f"Invalid card_code for {k}: {code!r}"})
            return 0
        if isinstance(rat, bool) or not isinstance(rat, (int, float)) or not math.isfinite(float(rat)):
            write_result(args.reward, args.report, 0, {"reward": 0, "error": f"Non-finite calibrated_ink_ratio for {k}"})
            return 0

        rat_f = float(rat)
        err = abs(rat_f - float(g_item["calibrated_ink_ratio"]))
        r_match = reg == g_item["regime"]
        c_match = code.strip().upper() == g_item["card_code"]
        v_match = err <= tol

        regime_ok += int(r_match)
        code_ok += int(c_match)
        ratio_ok += int(v_match)
        per_card[k] = {
            "regime_ok": r_match,
            "pred_regime": reg,
            "gt_regime": g_item["regime"],
            "code_ok": c_match,
            "pred_code": code,
            "gt_code": g_item["card_code"],
            "ratio_ok": v_match,
            "pred_ratio": round(rat_f, 5),
            "gt_ratio": g_item["calibrated_ink_ratio"],
            "abs_err": round(err, 5),
        }

    hands_ok = 0
    per_hand = {}
    for hid, g_cat in gt["hands"].items():
        p_cat = p_hands[hid]
        if not isinstance(p_cat, str) or p_cat not in VALID_HANDS:
            write_result(args.reward, args.report, 0, {"reward": 0, "error": f"Invalid poker hand category for {hid}: {p_cat!r}"})
            return 0
        hm = p_cat == g_cat
        hands_ok += int(hm)
        per_hand[hid] = {"ok": hm, "pred": p_cat, "gt": g_cat}

    ranking_ok = p_rank == gt["ranking_strongest_to_weakest"]
    all_pass = (regime_ok == 15) and (code_ok == 15) and (ratio_ok == 15) and (hands_ok == 3) and ranking_ok
    reward = 1 if all_pass else 0

    report = {
        "reward": reward,
        "summary": {
            "regime_exact_count": f"{regime_ok}/15",
            "card_code_exact_count": f"{code_ok}/15",
            "calibrated_ratio_within_tol_count": f"{ratio_ok}/15",
            "poker_hand_category_exact_count": f"{hands_ok}/3",
            "ranking_exact": ranking_ok,
            "ratio_abs_tolerance": tol,
        },
        "per_card": per_card,
        "per_hand": per_hand,
        "pred_ranking": p_rank,
        "gt_ranking": gt["ranking_strongest_to_weakest"],
    }
    write_result(args.reward, args.report, reward, report)
    print(json.dumps(report["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
