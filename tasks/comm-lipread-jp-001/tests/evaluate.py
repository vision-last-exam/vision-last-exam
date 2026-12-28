#!/usr/bin/env python3
"""Deterministic verifier for comm-lipread-jp-001."""
import argparse
import json
import sys
import unicodedata
from pathlib import Path

# Deterministic kanji-to-hiragana reading map for exact lexical stems in GT
# (including standard orthographic variants such as 無駄使い/創り/物/呉れ).
KANJI_TO_KANA_MAP = [
    ("無駄遣い", "むだづかい"),
    ("無駄使い", "むだづかい"),
    ("無駄", "むだ"),
    ("遣い", "づかい"),
    ("使い", "づかい"),
    ("作り", "つくり"),
    ("創り", "つくり"),
    ("造り", "つくり"),
    ("作", "つく"),
    ("創", "つく"),
    ("造", "つく"),
    ("俺", "おれ"),
    ("物", "もの"),
    ("呉れ", "くれ"),
]


def normalize_ja(text: str) -> str:
    """NFKC-normalize and strip all whitespace, punctuation, symbols, and control chars."""
    text = unicodedata.normalize("NFKC", text)
    out = []
    for ch in text:
        if ch.isspace():
            continue
        cat = unicodedata.category(ch)
        if cat[0] in ("P", "S", "C", "Z"):
            continue
        out.append(ch.lower())
    return "".join(out)


def katakana_to_hiragana(text: str) -> str:
    out = []
    for ch in text:
        code = ord(ch)
        if 0x30A1 <= code <= 0x30F6:
            out.append(chr(code - 0x60))
        else:
            out.append(ch)
    return "".join(out)


def to_kana_reading(text: str) -> str:
    norm = normalize_ja(text)
    for src, dst in KANJI_TO_KANA_MAP:
        norm = norm.replace(src, dst)
    return katakana_to_hiragana(norm)


def levenshtein(a: str, b: str) -> int:
    n, m = len(a), len(b)
    if n == 0:
        return m
    if m == 0:
        return n
    prev = list(range(m + 1))
    curr = [0] * (m + 1)
    for i in range(1, n + 1):
        curr[0] = i
        ai = a[i - 1]
        for j in range(1, m + 1):
            cost = 0 if ai == b[j - 1] else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev, curr = curr, prev
    return prev[m]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt_data = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_raw = gt_data["transcript"]
    gt_std = normalize_ja(gt_raw)
    gt_kana = normalize_ja(gt_data.get("transcript_kana") or to_kana_reading(gt_raw))

    report = {
        "task": "vle/comm-lipread-jp-001",
        "gt_transcript": gt_raw,
        "gt_normalized": gt_std,
        "gt_kana": gt_kana,
        "gt_char_count": len(gt_std),
        "gt_kana_char_count": len(gt_kana),
        "pred_transcript": None,
        "pred_normalized": None,
        "pred_kana": None,
        "pred_char_count": 0,
        "valid_format": False,
        "edit_distance_std": len(gt_std),
        "edit_distance_kana": len(gt_kana),
        "cer_std": 1.0,
        "cer_kana": 1.0,
        "cer": 1.0,
        "exact_match": False,
        "reward": 0.0,
        "error": None,
    }

    if not args.pred.exists():
        report["error"] = f"prediction file not found: {args.pred}"
    else:
        try:
            pred_data = json.loads(args.pred.read_text(encoding="utf-8"))
        except Exception as e:
            pred_data = None
            report["error"] = f"invalid JSON: {e}"

        if isinstance(pred_data, dict) and isinstance(pred_data.get("transcript"), str):
            pred_raw = pred_data["transcript"]
            pred_std = normalize_ja(pred_raw)
            pred_kana = to_kana_reading(pred_raw)
            # Accept the reviewed existential spelling only for this full reading (#197).
            if gt_kana.count("がある") == 1 and pred_kana == gt_kana.replace("がある", "が在る", 1):
                pred_kana = gt_kana
            report["pred_transcript"] = pred_raw
            report["pred_normalized"] = pred_std
            report["pred_kana"] = pred_kana
            report["pred_char_count"] = len(pred_std)
            report["valid_format"] = True

            dist_std = levenshtein(pred_std, gt_std)
            cer_std = dist_std / len(gt_std) if len(gt_std) > 0 else (0.0 if len(pred_std) == 0 else 1.0)

            dist_kana = levenshtein(pred_kana, gt_kana)
            cer_kana = dist_kana / len(gt_kana) if len(gt_kana) > 0 else (0.0 if len(pred_kana) == 0 else 1.0)

            best_cer = min(cer_std, cer_kana)
            reward = round(max(0.0, 1.0 - best_cer), 6)

            report["edit_distance_std"] = dist_std
            report["edit_distance_kana"] = dist_kana
            report["cer_std"] = round(cer_std, 6)
            report["cer_kana"] = round(cer_kana, 6)
            report["cer"] = round(best_cer, 6)
            report["exact_match"] = (pred_std == gt_std or pred_kana == gt_kana)
            report["reward"] = reward
        elif report["error"] is None:
            report["error"] = "JSON must be an object containing a string 'transcript' field"

    # VLE_BINARY_PASS_GATE
    report["continuous_score"] = report["reward"]
    report["passed"] = bool(report.get("valid_format") and report.get("exact_match"))
    report["reward"] = 1 if report["passed"] else 0

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
