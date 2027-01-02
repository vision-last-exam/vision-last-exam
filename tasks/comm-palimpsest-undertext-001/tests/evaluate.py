#!/usr/bin/env python3
"""Exact transcription of two normalized Greek spans."""
import argparse
import json
import unicodedata
from pathlib import Path


def no_duplicate_keys(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate key {k!r}")
        out[k] = v
    return out


def reject_constant(name):
    raise ValueError(f"non-finite number {name}")


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn"
                and not c.isspace() and not unicodedata.category(c).startswith("P"))
    return s.lower().replace("ς", "σ")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()

    gt_data = json.loads(args.gt.read_text(encoding="utf-8"))
    gt = {k: v["normalized"] for k, v in gt_data["lines"].items()}
    report = {"task": "vle/comm-palimpsest-undertext-001", "valid_format": False, "per_line": {},
              "num_correct": 0, "num_lines": len(gt), "error": None}

    pred = None
    if not args.pred.exists():
        report["error"] = f"prediction file not found: {args.pred}"
    else:
        try:
            pred = json.loads(args.pred.read_text(encoding="utf-8"),
                              object_pairs_hook=no_duplicate_keys, parse_constant=reject_constant)
        except Exception as e:  # noqa: BLE001
            report["error"] = f"invalid JSON: {e}"

    if pred is not None:
        if not isinstance(pred, dict):
            report["error"] = "answer must be a JSON object"
        elif set(pred) != set(gt):
            report["error"] = f"keys must be exactly {sorted(gt)} (got {sorted(map(str, pred))})"
        elif any(not isinstance(v, str) for v in pred.values()):
            report["error"] = "every value must be a string"
        else:
            report["valid_format"] = True
            for k, ref in gt.items():
                got = normalize(pred[k])
                ok = got == ref
                report["per_line"][k] = {"correct": ok, "len_pred": len(got)}
                report["num_correct"] += int(ok)

    report["continuous_score"] = report["num_correct"] / max(1, len(gt))
    report["passed"] = bool(report["valid_format"] and report["num_correct"] == len(gt))
    report["reward"] = 1 if report["passed"] else 0
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"reward": report["reward"], "num_correct": report["num_correct"],
                      "error": report["error"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
