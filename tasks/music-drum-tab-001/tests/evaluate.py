"""Offline deterministic binary verifier for 24-slot 12/8 drum tablature transcription."""

import argparse
from decimal import Decimal, InvalidOperation
import json
import math
from pathlib import Path

VOICES = ("C", "HH", "T1", "T2", "S", "FT", "BD")
ALLOWED = {
    "C": set("-X"),
    "HH": set("-xo"),
    "T1": set("-o"),
    "T2": set("-o"),
    "S": set("-o"),
    "FT": set("-o"),
    "BD": set("-o"),
}
EXPECTED_BAR_KEYS = {"bar", *VOICES}
SLOTS_PER_BAR = 24


def unique_object(pairs):
    obj = {}
    seen_stripped = set()
    for key, value in pairs:
        if not isinstance(key, str) or not key or key != key.strip():
            raise ValueError("invalid key")
        stripped = key.strip()
        if key in obj or stripped in seen_stripped:
            raise ValueError("duplicate key")
        seen_stripped.add(stripped)
        obj[key] = value
    return obj


def finite_float(token):
    if not math.isfinite(float(token)):
        raise ValueError("non-finite value")
    return Decimal(token)


def read_object(path):
    raw = path.read_text(encoding="utf-8")
    obj = json.loads(
        raw,
        object_pairs_hook=unique_object,
        parse_float=finite_float,
        parse_constant=finite_float,
    )
    if not isinstance(obj, dict) or not obj:
        raise ValueError("expected a nonempty JSON object")
    return obj


def validate_bars(bars, expected_len):
    if not isinstance(bars, list) or len(bars) != expected_len:
        return False
    for idx, bar in enumerate(bars, start=1):
        if not isinstance(bar, dict) or set(bar.keys()) != EXPECTED_BAR_KEYS:
            return False
        if type(bar["bar"]) is not int or bar["bar"] != idx:
            return False
        for voice in VOICES:
            track = bar[voice]
            if type(track) is not str or len(track) != SLOTS_PER_BAR or not set(track) <= ALLOWED[voice]:
                return False
    return True


def grade(gt_path, pred_path):
    truth = read_object(gt_path)
    gt_bars = truth.get("bars")
    if set(truth.keys()) != {"bars"} or not validate_bars(gt_bars, len(gt_bars) if isinstance(gt_bars, list) else -1):
        raise ValueError("invalid ground truth file")

    diagnostics = {
        "valid_format": False,
        "exact_bars": 0,
        "total_bars": len(gt_bars),
        "per_bar_exact": [],
        "per_voice_exact": {},
        "per_voice_f1": {},
        "hit_tp": 0,
        "hit_fp": 0,
        "hit_fn": 0,
        "hit_f1": 0.0,
    }
    exact = False
    error = None

    try:
        if not pred_path.is_file() or pred_path.is_symlink():
            raise ValueError("missing answer")
        answer = read_object(pred_path)
        if answer.keys() != truth.keys():
            raise ValueError("unexpected or missing keys")
        pred_bars = answer["bars"]
        if not validate_bars(pred_bars, len(gt_bars)):
            raise ValueError("invalid bars schema")
    except (OSError, UnicodeDecodeError, ValueError, InvalidOperation, RecursionError):
        error = "missing or invalid answer"
    else:
        diagnostics["valid_format"] = True
        tp = fp = fn = 0
        v_stats = {v: [0, 0, 0] for v in VOICES}
        voice_ok = {v: True for v in VOICES}
        for gb, pb in zip(gt_bars, pred_bars):
            bar_ok = True
            for v in VOICES:
                gs, ps = gb[v], pb[v]
                if gs != ps:
                    bar_ok = False
                    voice_ok[v] = False
                for gc, pc in zip(gs, ps):
                    if gc != "-" and pc == gc:
                        tp += 1
                        v_stats[v][0] += 1
                    elif gc != "-" and pc != gc:
                        fn += 1
                        v_stats[v][2] += 1
                        if pc != "-":
                            fp += 1
                            v_stats[v][1] += 1
                    elif gc == "-" and pc != "-":
                        fp += 1
                        v_stats[v][1] += 1
            diagnostics["per_bar_exact"].append(bar_ok)
        diagnostics["exact_bars"] = sum(diagnostics["per_bar_exact"])
        diagnostics["per_voice_exact"] = voice_ok
        for v, (vtp, vfp, vfn) in v_stats.items():
            d = 2 * vtp + vfp + vfn
            diagnostics["per_voice_f1"][v] = round(2 * vtp / d, 4) if d else 1.0
        diagnostics["hit_tp"] = tp
        diagnostics["hit_fp"] = fp
        diagnostics["hit_fn"] = fn
        denom = 2 * tp + fp + fn
        diagnostics["hit_f1"] = round(2 * tp / denom, 4) if denom else 1.0
        exact = diagnostics["exact_bars"] == len(gt_bars)

    return {
        "reward": int(exact),
        "cases": {"bars": exact},
        "error": error,
        "diagnostics": diagnostics,
    }


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    report = grade(args.gt, args.pred)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
