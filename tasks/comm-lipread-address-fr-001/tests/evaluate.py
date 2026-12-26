#!/usr/bin/env python3
"""Deterministic verifier for comm-lipread-address-fr-001."""
import argparse
import json
import sys
import unicodedata
from pathlib import Path


def normalize_fr(text: str) -> str:
    """Lowercase, replace dashes/hyphens with space, strip punctuation/symbols, collapse single spaces."""
    text = unicodedata.normalize("NFC", text).lower()
    out = []
    for ch in text:
        if ch in ("-", "\u2010", "\u2011", "\u2013", "\u2014", "/"):
            out.append(" ")
            continue
        if ch.isspace():
            out.append(" ")
            continue
        cat = unicodedata.category(ch)
        if cat[0] in ("P", "S", "C", "Z"):
            continue
        out.append(ch)
    return " ".join("".join(out).split())


def levenshtein(a, b) -> int:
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
    gt_norm = normalize_fr(gt_raw)
    gt_words = gt_norm.split()

    report = {
        "task": "vle/comm-lipread-address-fr-001",
        "gt_transcript": gt_raw,
        "gt_normalized": gt_norm,
        "gt_word_count": len(gt_words),
        "pred_transcript": None,
        "pred_normalized": None,
        "pred_word_count": 0,
        "valid_format": False,
        "word_edit_distance": len(gt_words),
        "wer": 1.0,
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
            pred_norm = normalize_fr(pred_raw)
            pred_words = pred_norm.split()
            report["pred_transcript"] = pred_raw
            report["pred_normalized"] = pred_norm
            report["pred_word_count"] = len(pred_words)
            report["valid_format"] = True

            word_dist = levenshtein(pred_words, gt_words)
            wer = word_dist / len(gt_words) if len(gt_words) > 0 else (0.0 if len(pred_words) == 0 else 1.0)
            char_dist = levenshtein(pred_norm, gt_norm)
            cer = char_dist / len(gt_norm) if len(gt_norm) > 0 else (0.0 if len(pred_norm) == 0 else 1.0)
            reward = round(max(0.0, 1.0 - wer), 6)

            report["word_edit_distance"] = word_dist
            report["wer"] = round(wer, 6)
            report["cer"] = round(cer, 6)
            report["exact_match"] = (pred_words == gt_words)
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
