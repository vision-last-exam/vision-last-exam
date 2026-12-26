#!/usr/bin/env python3
"""Deterministic verifier for med-ecg-auscultation-001."""
import argparse
import json
from pathlib import Path


def norm(s):
    if not isinstance(s, str):
        return ""
    return s.strip().lower().replace("-", "_").replace(" ", "_")


def unique_object_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_clips = gt["clips"]
    report = {
        "task": f"vle/{gt['task_id']}",
        "valid_format": False,
        "rhythm_correct": 0,
        "sync_correct": 0,
        "total_clips": len(gt_clips),
        "continuous_score": 0.0,
        "reward": 0,
        "details": {},
        "error": None,
    }

    if not args.pred.exists():
        report["error"] = f"missing prediction file: {args.pred}"
    else:
        try:
            pred = json.loads(args.pred.read_text(encoding="utf-8"), object_pairs_hook=unique_object_fields)
            if not isinstance(pred, dict) or not isinstance(pred.get("clips"), dict):
                raise ValueError("root must be an object with dict field 'clips'")
            pclips = pred["clips"]
            report["valid_format"] = True
            r_ok = s_ok = 0
            for cid, g in gt_clips.items():
                entry = pclips.get(cid)
                if not isinstance(entry, dict):
                    report["details"][cid] = {"ok": False, "error": "missing clip object"}
                    continue
                pr = norm(entry.get("rhythm", ""))
                ps = norm(entry.get("audio_sync", ""))
                rok = pr == g["rhythm"]
                sok = ps == g["audio_sync"]
                r_ok += int(rok)
                s_ok += int(sok)
                report["details"][cid] = {
                    "pred_rhythm": pr, "gt_rhythm": g["rhythm"], "rhythm_ok": rok,
                    "pred_sync": ps, "gt_sync": g["audio_sync"], "sync_ok": sok,
                }
            report["rhythm_correct"] = r_ok
            report["sync_correct"] = s_ok
            report["continuous_score"] = round((r_ok + s_ok) / (2.0 * len(gt_clips)), 4)
            report["reward"] = 1 if (r_ok == len(gt_clips) and s_ok == len(gt_clips)) else 0
        except Exception as exc:
            report["error"] = f"parse error: {exc}"

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
