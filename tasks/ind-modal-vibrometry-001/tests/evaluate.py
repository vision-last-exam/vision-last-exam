#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} verifier for ind-modal-vibrometry-001."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


class DuplicateKeyError(ValueError):
    pass


def load_json_reject_duplicates(text: str) -> object:
    def hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
        out: dict[str, object] = {}
        seen_trimmed: set[str] = set()
        for k, v in pairs:
            if not isinstance(k, str):
                raise DuplicateKeyError("non-string JSON key")
            tk = k.strip()
            if k in out or tk in seen_trimmed:
                raise DuplicateKeyError(f"duplicate or whitespace-colliding JSON key: {k!r}")
            out[k] = v
            seen_trimmed.add(tk)
        return out

    return json.loads(text, object_pairs_hook=hook)


def write_verdict(reward_path: Path, report_path: Path, reward: int, payload: dict) -> None:
    reward_path.write_text(f"{int(reward)}\n", encoding="utf-8")
    report_path.write_text(json.dumps({"reward": int(reward), **payload}, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    tol = float(gt["frequency_tolerance_hz"])
    gt_freqs: dict[str, float] = gt["modal_frequencies_hz"]
    gt_tiers: dict[str, list[str]] = gt["frequency_tiers"]
    expected_clips = set(gt_freqs.keys())

    reward_p = Path(args.reward)
    report_p = Path(args.report)
    pred_p = Path(args.pred)

    if not pred_p.is_file():
        write_verdict(reward_p, report_p, 0, {"error": "missing /workspace/answer.json"})
        return

    try:
        pred = load_json_reject_duplicates(pred_p.read_text(encoding="utf-8"))
    except Exception as exc:
        write_verdict(reward_p, report_p, 0, {"error": f"invalid JSON: {exc}"})
        return

    if not isinstance(pred, dict):
        write_verdict(reward_p, report_p, 0, {"error": "top-level JSON value must be an object"})
        return

    p_freqs = pred.get("modal_frequencies_hz")
    p_tiers = pred.get("frequency_tiers")
    if not isinstance(p_freqs, dict) or set(p_freqs.keys()) != expected_clips:
        write_verdict(
            reward_p,
            report_p,
            0,
            {"error": f"'modal_frequencies_hz' must contain exact keys {sorted(expected_clips)}"},
        )
        return

    freq_details: dict[str, dict] = {}
    freqs_ok = 0
    for cid, exp_hz in sorted(gt_freqs.items()):
        raw_v = p_freqs[cid]
        if isinstance(raw_v, bool) or not isinstance(raw_v, (int, float)) or not math.isfinite(float(raw_v)):
            freq_details[cid] = {"expected_hz": exp_hz, "got": str(raw_v), "ok": False, "error": "non-finite or non-numeric"}
            continue
        got_hz = float(raw_v)
        err_hz = abs(got_hz - float(exp_hz))
        ok = (err_hz <= tol)
        if ok:
            freqs_ok += 1
        freq_details[cid] = {
            "expected_hz": exp_hz,
            "got_hz": round(got_hz, 6),
            "abs_error_hz": round(err_hz, 6),
            "ok": ok,
        }

    tiers_ok = False
    tier_err = None
    if not isinstance(p_tiers, dict) or set(p_tiers.keys()) != set(gt_tiers.keys()):
        tier_err = f"'frequency_tiers' must contain exact keys {sorted(gt_tiers.keys())}"
    else:
        seen_in_tiers: list[str] = []
        valid_lists = True
        for tname in gt_tiers:
            lst = p_tiers[tname]
            if not isinstance(lst, list) or not all(isinstance(x, str) and x == x.strip() for x in lst):
                valid_lists = False
                tier_err = f"tier '{tname}' must be a list of exact clip ID strings"
                break
            if lst != sorted(lst):
                valid_lists = False
                tier_err = f"tier '{tname}' clip IDs must be sorted in ascending lexicographical order"
                break
            seen_in_tiers.extend(lst)
        if valid_lists:
            if len(seen_in_tiers) != len(expected_clips) or set(seen_in_tiers) != expected_clips:
                tier_err = "'frequency_tiers' must form an exact partition of clip_01 .. clip_05"
            else:
                tiers_ok = all(p_tiers[k] == gt_tiers[k] for k in gt_tiers)

    reward = 1 if (freqs_ok == len(gt_freqs) and tiers_ok) else 0
    write_verdict(
        reward_p,
        report_p,
        reward,
        {
            "frequency_tolerance_hz": tol,
            "frequencies_correct": freqs_ok,
            "frequencies_total": len(gt_freqs),
            "tiers_exact": tiers_ok,
            "tier_error": tier_err,
            "frequency_details": freq_details,
        },
    )


if __name__ == "__main__":
    main()
