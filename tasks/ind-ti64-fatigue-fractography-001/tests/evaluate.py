#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} verifier for vle/ind-ti64-fatigue-fractography-001."""
import argparse
import json
import os
import sys

MAX_ANSWER_BYTES = 65536
VALID_CLASSES = frozenset({
    "HT4_LCF",
    "HT4_HCF",
    "HT10_LCF",
    "HT10_HCF",
    "HT14_LCF",
    "HT14_HCF",
})


def _reject_constant(token: str):
    raise ValueError(f"Non-standard JSON constant not allowed: {token!r}")


def _no_dup_pairs(pairs):
    obj = {}
    seen_stripped = set()
    for k, v in pairs:
        if not isinstance(k, str):
            raise ValueError("Non-string JSON object key")
        ks = k.strip()
        if k in obj or ks in seen_stripped:
            raise ValueError(f"Duplicate or whitespace-colliding JSON key: {k!r}")
        obj[k] = v
        seen_stripped.add(ks)
    return obj


def _safe_str(err: Exception) -> str:
    return str(err).encode("utf-8", errors="replace").decode("utf-8")


def _has_surrogate(s: str) -> bool:
    return any(0xD800 <= ord(ch) <= 0xDFFF for ch in s)


def evaluate(gt_path: str, pred_path: str) -> tuple[int, dict]:
    with open(gt_path, "r", encoding="utf-8") as f:
        gt_doc = json.load(f)

    gt_map: dict[str, str] = gt_doc["ground_truth"]
    expected_ids = sorted(gt_map.keys())
    total = len(expected_ids)

    report = {
        "task_id": "ind-ti64-fatigue-fractography-001",
        "valid_schema": False,
        "error": None,
        "reward": 0,
        "exact_correct": 0,
        "total_queries": total,
        "exact_acc_pct": 0.0,
        "hip_regime_correct": 0,
        "hip_regime_acc_pct": 0.0,
        "fatigue_life_correct": 0,
        "fatigue_life_acc_pct": 0.0,
    }

    try:
        if os.path.islink(pred_path):
            report["error"] = "answer.json must be a regular file, not a symlink"
            return 0, report
        if not os.path.isfile(pred_path):
            report["error"] = "answer.json not found"
            return 0, report

        st = os.stat(pred_path)
        if st.st_size == 0:
            report["error"] = "answer.json is empty"
            return 0, report
        if st.st_size > MAX_ANSWER_BYTES:
            report["error"] = f"answer.json exceeds {MAX_ANSWER_BYTES} bytes"
            return 0, report

        with open(pred_path, "rb") as f:
            raw = f.read(MAX_ANSWER_BYTES + 1)
        if len(raw) == 0:
            report["error"] = "answer.json is empty"
            return 0, report
        if len(raw) > MAX_ANSWER_BYTES:
            report["error"] = f"answer.json exceeds {MAX_ANSWER_BYTES} bytes"
            return 0, report
        if raw.startswith(b"\xef\xbb\xbf"):
            report["error"] = "UTF-8 BOM is not allowed"
            return 0, report

        text = raw.decode("utf-8", errors="strict")
        data = json.loads(
            text,
            object_pairs_hook=_no_dup_pairs,
            parse_constant=_reject_constant,
        )

        if not isinstance(data, dict) or set(data.keys()) != {"predictions"}:
            report["error"] = "top-level JSON object must have exactly one key: 'predictions'"
            return 0, report

        preds = data["predictions"]
        if not isinstance(preds, dict):
            report["error"] = "'predictions' must be a JSON object"
            return 0, report

        if set(preds.keys()) != set(expected_ids):
            missing = sorted(set(expected_ids) - set(preds.keys()))
            extra = sorted(set(preds.keys()) - set(expected_ids))
            report["error"] = f"predictions keys mismatch (missing={missing[:5]}, extra={extra[:5]})"
            return 0, report

        for sid in expected_ids:
            val = preds[sid]
            if type(val) is not str:
                report["error"] = f"prediction for {sid} must be a string, got {type(val).__name__}"
                return 0, report
            if _has_surrogate(val):
                report["error"] = f"prediction for {sid} contains unpaired UTF-16 surrogate"
                return 0, report
            if val not in VALID_CLASSES:
                report["error"] = f"invalid class label for {sid}: {val!r}"
                return 0, report

        report["valid_schema"] = True

        exact_ok = 0
        ht_ok = 0
        life_ok = 0
        for sid in expected_ids:
            g = gt_map[sid]
            p = preds[sid]
            if p == g:
                exact_ok += 1
            if p.split("_")[0] == g.split("_")[0]:
                ht_ok += 1
            if p.split("_")[1] == g.split("_")[1]:
                life_ok += 1

        report["exact_correct"] = exact_ok
        report["exact_acc_pct"] = round(100.0 * exact_ok / total, 2)
        report["hip_regime_correct"] = ht_ok
        report["hip_regime_acc_pct"] = round(100.0 * ht_ok / total, 2)
        report["fatigue_life_correct"] = life_ok
        report["fatigue_life_acc_pct"] = round(100.0 * life_ok / total, 2)

        reward = 1 if exact_ok == total else 0
        report["reward"] = reward
        return reward, report
    except Exception as exc:
        report["error"] = _safe_str(exc)
        return 0, report


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate ind-ti64-fatigue-fractography-001 predictions.")
    parser.add_argument("--gt", required=True, help="Path to ground-truth gt.json")
    parser.add_argument("--pred", required=True, help="Path to predicted answer.json")
    parser.add_argument("--reward", required=True, help="Path to write binary scalar reward.txt")
    parser.add_argument("--report", required=True, help="Path to write diagnostic report.json")
    args = parser.parse_args()

    reward, report = evaluate(args.gt, args.pred)

    os.makedirs(os.path.dirname(os.path.abspath(args.reward)), exist_ok=True)
    with open(args.reward, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{reward}\n")

    os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
    with open(args.report, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2, ensure_ascii=True)
        f.write("\n")

    print(
        f"valid_schema={report['valid_schema']} reward={reward} "
        f"exact={report['exact_correct']}/{report['total_queries']} "
        f"hip={report['hip_regime_correct']}/{report['total_queries']} "
        f"life={report['fatigue_life_correct']}/{report['total_queries']}"
        + (f" error={report['error']}" if report["error"] else "")
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
