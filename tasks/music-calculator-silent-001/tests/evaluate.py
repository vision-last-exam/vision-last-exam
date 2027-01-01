#!/usr/bin/env python3
"""Offline exact-title verifier (v0.2-hardened against NaN/Inf, duplicate keys, surrogates, and huge ints)."""
import argparse
import json
import math
import unicodedata
from pathlib import Path


def unique_pairs(pairs):
    d = {}
    for k, v in pairs:
        if not isinstance(k, str) or k in d:
            raise ValueError("duplicate_json_key")
        d[k] = v
    return d


def reject_const(_):
    raise ValueError("non_finite_constant")


def check_clean(obj):
    if isinstance(obj, bool):
        return
    if isinstance(obj, int):
        if abs(obj) > 10**18:
            raise ValueError("huge_integer")
        return
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise ValueError("non_finite_float")
        return
    if isinstance(obj, str):
        obj.encode("utf-8", errors="strict")
        return
    if isinstance(obj, list):
        for item in obj:
            check_clean(item)
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            check_clean(k)
            check_clean(v)
        return
    raise ValueError("unsupported_type")


def read_prediction(path: Path) -> str:
    if path.is_symlink() or not path.is_file():
        raise ValueError("missing or invalid answer file")
    buf = path.read_bytes()
    if len(buf) == 0 or len(buf) > 65536:
        raise ValueError("empty or oversized answer file")
    raw = buf.decode("utf-8")
    if not raw.strip():
        raise ValueError("whitespace-only answer file")
    obj = json.loads(raw, object_pairs_hook=unique_pairs, parse_constant=reject_const)
    check_clean(obj)
    if not isinstance(obj, dict) or set(obj.keys()) != {"title"}:
        raise ValueError("expected JSON object with single key 'title'")
    title = obj["title"]
    if not isinstance(title, str) or not title.strip() or len(title) > 256:
        raise ValueError("expected non-empty string title <= 256 chars")
    return title


def normalize(title: str, ignored: set) -> str:
    text = unicodedata.normalize("NFKC", title).casefold()
    return "".join(ch for ch in text if not ch.isspace() and ch not in ignored)


def judge(title: str, gt: dict) -> dict:
    ignored = set(gt["ignored_punctuation"])
    key = normalize(title, ignored)
    names = [gt["reference"], *gt["aliases"]]
    if key:
        for i, name in enumerate(names):
            if key == normalize(name, ignored):
                return {
                    "reward": 1,
                    "status": "accepted",
                    "reason": "alias" if i else "reference",
                    "matched_title": name,
                }
    return {"reward": 0, "status": "rejected", "reason": "unrecognized_title"}


def main():
    parser = argparse.ArgumentParser()
    for arg in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + arg, type=Path, required=True)
    args = parser.parse_args()
    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    try:
        title = read_prediction(args.pred)
    except Exception as exc:
        result = {"reward": 0, "status": "invalid", "reason": "invalid_answer", "error": str(exc)[:160]}
    else:
        result = judge(title, gt)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    args.reward.write_text(str(result["reward"]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
