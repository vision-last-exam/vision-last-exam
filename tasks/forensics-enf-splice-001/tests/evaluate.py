#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} verifier for forensics-enf-splice-001."""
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

    gt_data = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    frame_tol = int(gt_data["splice_frame_tolerance"])
    freq_tol = float(gt_data["alias_freq_tolerance_hz"])
    gt_clips: dict[str, dict] = gt_data["clips"]
    expected_keys = set(gt_clips.keys())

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

    if not isinstance(pred, dict) or not isinstance(pred.get("clips"), dict):
        write_verdict(reward_p, report_p, 0, {"error": "top-level JSON object must contain 'clips' dict"})
        return

    p_clips: dict = pred["clips"]
    if set(p_clips.keys()) != expected_keys:
        write_verdict(
            reward_p,
            report_p,
            0,
            {"error": f"'clips' must contain exact keys {sorted(expected_keys)}"},
        )
        return

    splice_ok_count = 0
    freq_ok_count = 0
    both_ok_count = 0
    details: dict[str, dict] = {}

    for cid, exp in sorted(gt_clips.items()):
        got_entry = p_clips.get(cid)
        if not isinstance(got_entry, dict) or set(got_entry.keys()) != {"splice_frame", "alias_freq_hz"}:
            details[cid] = {"ok": False, "error": "clip entry must be an object with exact keys {'splice_frame', 'alias_freq_hz'}"}
            continue

        exp_sf = exp["splice_frame"]
        got_sf = got_entry["splice_frame"]
        sf_ok = False
        sf_err_str = None
        if exp_sf is None:
            sf_ok = (got_sf is None)
        else:
            if isinstance(got_sf, int) and not isinstance(got_sf, bool) and (1 <= got_sf <= 239):
                sf_ok = (abs(got_sf - int(exp_sf)) <= frame_tol)
            else:
                sf_err_str = "splice_frame for tampered clip must be an integer in [1, 239]"

        exp_hz = float(exp["alias_freq_hz"])
        got_hz_raw = got_entry["alias_freq_hz"]
        hz_ok = False
        abs_hz_err = None
        if not isinstance(got_hz_raw, bool) and isinstance(got_hz_raw, (int, float)) and math.isfinite(float(got_hz_raw)):
            got_hz = float(got_hz_raw)
            abs_hz_err = round(abs(got_hz - exp_hz), 6)
            hz_ok = (abs(got_hz - exp_hz) <= freq_tol)
        else:
            got_hz = None

        if sf_ok:
            splice_ok_count += 1
        if hz_ok:
            freq_ok_count += 1
        if sf_ok and hz_ok:
            both_ok_count += 1

        details[cid] = {
            "expected_splice_frame": exp_sf,
            "got_splice_frame": got_sf,
            "splice_ok": sf_ok,
            "splice_note": sf_err_str,
            "expected_alias_freq_hz": exp_hz,
            "got_alias_freq_hz": round(got_hz, 6) if got_hz is not None else str(got_hz_raw),
            "abs_freq_error_hz": abs_hz_err,
            "freq_ok": hz_ok,
            "ok": (sf_ok and hz_ok),
        }

    reward = 1 if both_ok_count == len(gt_clips) else 0
    write_verdict(
        reward_p,
        report_p,
        reward,
        {
            "splice_frame_tolerance": frame_tol,
            "alias_freq_tolerance_hz": freq_tol,
            "splice_correct": splice_ok_count,
            "freq_correct": freq_ok_count,
            "clips_fully_correct": both_ok_count,
            "clips_total": len(gt_clips),
            "details": details,
        },
    )


if __name__ == "__main__":
    main()
