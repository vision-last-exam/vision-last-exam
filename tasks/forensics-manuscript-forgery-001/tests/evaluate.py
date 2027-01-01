#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} grader for forensics-manuscript-forgery-001."""
import json
import sys
from pathlib import Path

VALID_LABELS = {"authentic", "forgery"}


def strict_pairs_hook(pairs):
    out = {}
    seen_stripped = set()
    for k, v in pairs:
        if not isinstance(k, str):
            raise ValueError("Non-string JSON key")
        ks = k.strip()
        if k in out or ks in seen_stripped or ks != k:
            raise ValueError(f"Duplicate or whitespace-padded key: {k!r}")
        seen_stripped.add(ks)
        out[k] = v
    return out


def write_out(reward: int, report: dict, reward_path: Path, report_path: Path):
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


def main():
    ans_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/workspace/answer.json")
    gt_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).parent / "gt.json"
    reward_path = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("/logs/verifier/reward.txt")
    report_path = Path(sys.argv[4]) if len(sys.argv) > 4 else Path("/logs/verifier/report.json")

    gt = json.loads(gt_path.read_text(encoding="utf-8"))["attributions"]
    expected_keys = set(gt.keys())

    if not ans_path.exists():
        write_out(0, {"reward": 0, "error": f"Missing answer file: {ans_path}"}, reward_path, report_path)
        return
    try:
        raw = ans_path.read_text(encoding="utf-8")
        if not raw.strip():
            raise ValueError("Empty answer file")
        data = json.loads(raw, object_pairs_hook=strict_pairs_hook)
    except Exception as e:
        write_out(0, {"reward": 0, "error": f"Invalid JSON: {e}"}, reward_path, report_path)
        return

    if not isinstance(data, dict) or set(data.keys()) != {"attributions"}:
        write_out(0, {"reward": 0, "error": "Top-level JSON must have exact key {'attributions'}"}, reward_path, report_path)
        return
    preds = data["attributions"]
    if not isinstance(preds, dict) or set(preds.keys()) != expected_keys:
        write_out(0, {"reward": 0, "error": "Key set mismatch in 'attributions'"}, reward_path, report_path)
        return

    per_item = {}
    correct = 0
    for k in sorted(expected_keys):
        v = preds[k]
        if not isinstance(v, str) or v not in VALID_LABELS:
            write_out(0, {"reward": 0, "error": f"Invalid label for {k}: {v!r}"}, reward_path, report_path)
            return
        ok = (v == gt[k])
        if ok:
            correct += 1
        per_item[k] = {"predicted": v, "gt": gt[k], "correct": ok}

    reward = 1 if correct == len(expected_keys) else 0
    write_out(
        reward,
        {"reward": reward, "correct": correct, "total": len(expected_keys), "accuracy": correct / len(expected_keys), "per_item": per_item},
        reward_path,
        report_path,
    )


if __name__ == "__main__":
    main()
