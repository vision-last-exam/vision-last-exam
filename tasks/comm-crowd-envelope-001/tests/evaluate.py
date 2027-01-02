#!/usr/bin/env python3
"""Verifier for comm-crowd-envelope-001 (Harbor 1.4 strict binary reward)."""
import argparse
import json
from pathlib import Path

TASK = "comm-crowd-envelope-001"


def _reject_constant(c):
    raise ValueError(f"non-finite constant: {c}")


def _reject_dup_keys(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError(f"duplicate key: {k}")
        d[k] = v
    return d


def load_strict(path):
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError("empty JSON file")
    return json.loads(
        text,
        parse_constant=_reject_constant,
        object_pairs_hook=_reject_dup_keys,
    )


def check_key_collisions(obj):
    if isinstance(obj, dict):
        seen = set()
        for k, v in obj.items():
            if not isinstance(k, str):
                raise ValueError("non-string key")
            nk = "".join(k.split())
            if nk in seen:
                raise ValueError(f"whitespace-collapsed key conflict: {k!r}")
            seen.add(nk)
            check_key_collisions(v)
    elif isinstance(obj, list):
        for v in obj:
            check_key_collisions(v)


def write_outputs(reward, report, reward_path, report_path):
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{int(bool(reward))}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def fail(reason, reward_path, report_path):
    write_outputs(
        0,
        {"task": TASK, "reward": 0, "continuous_score": 0.0, "error": reason},
        reward_path, report_path,
    )
    print(f"FAIL: {reason}")


def compare(gt, pred):
    if not isinstance(pred, dict) or set(pred.keys()) != {"active_matrix", "utterance_assignment"}:
        raise ValueError("top-level JSON must have exactly 'active_matrix' and 'utterance_assignment'")

    speakers = list(gt["speaker_ids"])
    utterances = list(gt["utterance_ids"])
    total_slices = int(gt["total_slices"])
    ref_matrix = gt["active_matrix"]
    ref_assign = gt["utterance_assignment"]

    matrix = pred["active_matrix"]
    if not isinstance(matrix, dict):
        raise ValueError("'active_matrix' must be an object")
    if set(matrix.keys()) != set(speakers):
        raise ValueError("'active_matrix' speaker key set mismatch")
    check_key_collisions(matrix)

    cells_correct = 0
    cells_total = len(speakers) * total_slices
    per_speaker = {}
    for spk in speakers:
        row = matrix[spk]
        if not isinstance(row, list):
            raise ValueError(f"'active_matrix.{spk}' must be an array")
        if len(row) != total_slices:
            raise ValueError(f"'active_matrix.{spk}' must have {total_slices} entries")
        ok = 0
        for v in row:
            if isinstance(v, bool) or not isinstance(v, int) or v not in (0, 1):
                raise ValueError(f"'active_matrix.{spk}' entries must be integers 0 or 1")
        for v, rv in zip(row, ref_matrix[spk]):
            if v == rv:
                ok += 1
        cells_correct += ok
        per_speaker[spk] = {
            "cells_correct": ok,
            "cells_total": total_slices,
            "row_exact": ok == total_slices,
        }

    assignment = pred["utterance_assignment"]
    if not isinstance(assignment, dict):
        raise ValueError("'utterance_assignment' must be an object")
    if set(assignment.keys()) != set(speakers):
        raise ValueError("'utterance_assignment' speaker key set mismatch")
    check_key_collisions(assignment)

    seen_vals = set()
    assign_correct = 0
    assign_detail = {}
    for spk in speakers:
        val = assignment[spk]
        if not isinstance(val, str):
            raise ValueError(f"'utterance_assignment.{spk}' must be a string")
        if val not in utterances:
            raise ValueError(f"'utterance_assignment.{spk}' is not a listed utterance id")
        if val in seen_vals:
            raise ValueError("'utterance_assignment' values must be distinct")
        seen_vals.add(val)
        ok = val == ref_assign[spk]
        if ok:
            assign_correct += 1
        assign_detail[spk] = {
            "prediction": val,
            "pass": ok,
        }

    matrix_exact = cells_correct == cells_total
    assign_exact = assign_correct == len(speakers)
    reward = 1 if (matrix_exact and assign_exact) else 0
    cell_acc = round(cells_correct / cells_total, 4) if cells_total else 0.0
    assign_acc = round(assign_correct / len(speakers), 4) if speakers else 0.0
    report = {
        "task": TASK,
        "reward": reward,
        "continuous_score": round(
            0.5 * (cells_correct / cells_total if cells_total else 0.0)
            + 0.5 * (assign_correct / len(speakers) if speakers else 0.0), 4
        ),
        "cell_accuracy": cell_acc,
        "cells_correct": cells_correct,
        "cells_total": cells_total,
        "assignment_accuracy": assign_acc,
        "assignments_correct": assign_correct,
        "assignments_total": len(speakers),
        "active_matrix_exact": matrix_exact,
        "utterance_assignment_exact": assign_exact,
        "per_speaker_matrix": per_speaker,
        "per_speaker_assignment": assign_detail,
    }
    return reward, report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True)
    parser.add_argument("--pred", required=True)
    parser.add_argument("--reward", required=True)
    parser.add_argument("--report", required=True)
    args = parser.parse_args()

    reward_path, report_path = Path(args.reward), Path(args.report)
    try:
        if not Path(args.pred).is_file():
            raise ValueError(f"prediction file not found: {args.pred}")
        gt = load_strict(Path(args.gt))
        pred = load_strict(Path(args.pred))
        check_key_collisions(gt)
        reward, report = compare(gt, pred)
        write_outputs(reward, report, reward_path, report_path)
        print(
            f"cells={report['cells_correct']}/{report['cells_total']} "
            f"assignments={report['assignments_correct']}/{report['assignments_total']} "
            f"-> reward={reward}"
        )
    except Exception as exc:
        fail(f"Malformed prediction: {exc}", reward_path, report_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
