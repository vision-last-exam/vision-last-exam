#!/usr/bin/env python3
"""Offline stdlib-only verifier for med-liver-4dct-001.

Grades /workspace/answer.json against /tests/gt.json on two coupled clinical
targets per case (case_01..case_04):
  1. Exact 4-phase hemodynamic chronology bijection (phase_order)
  2. True anatomical hepatic lobe after SO(2) rotation inversion (lesion_lobe)

Hardened against malformed JSON, NaN/Infinity constants, duplicate or
whitespace-colliding object keys, wrong root/value types, extra/missing keys,
huge integers, and invalid UTF-8 / unpaired UTF-16 surrogates in both keys and
string values. Always exits 0 after writing reward.txt.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

REQUIRED_PHASES = ("non_contrast", "arterial", "portal_venous", "delayed")
VALID_VIEWS = frozenset({"A", "B", "C", "D"})
VALID_LOBES = frozenset({"left", "right"})


class StrictJSONError(ValueError):
    """Raised on duplicate/whitespace-colliding keys, surrogates, or non-finite constants."""


def _reject_constant(val: str) -> Any:
    raise StrictJSONError(f"Invalid JSON constant: {val}")


def _assert_no_surrogates(s: str) -> None:
    for ch in s:
        if 0xD800 <= ord(ch) <= 0xDFFF:
            raise StrictJSONError("Unpaired UTF-16 surrogate in JSON string")


def _check_tree_surrogates(obj: Any) -> None:
    if isinstance(obj, str):
        _assert_no_surrogates(obj)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str):
                _assert_no_surrogates(k)
            _check_tree_surrogates(v)
    elif isinstance(obj, list):
        for item in obj:
            _check_tree_surrogates(item)


def _strict_object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    seen_stripped: set[str] = set()
    for raw_k, v in pairs:
        _assert_no_surrogates(raw_k)
        if raw_k in out:
            raise StrictJSONError(f"Duplicate JSON key: {raw_k!r}")
        sk = raw_k.strip()
        if sk != raw_k:
            raise StrictJSONError(f"Key with leading/trailing whitespace: {raw_k!r}")
        if sk in seen_stripped:
            raise StrictJSONError(f"Whitespace-colliding JSON key: {raw_k!r}")
        seen_stripped.add(sk)
        out[raw_k] = v
    return out


def load_strict_json(path: Path) -> Any:
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="strict")
    parsed = json.loads(
        text,
        object_pairs_hook=_strict_object_pairs,
        parse_constant=_reject_constant,
    )
    _check_tree_surrogates(parsed)
    return parsed


def _validate_and_grade_case(
    pred_case: Any,
    gt_case: dict[str, Any],
) -> tuple[bool, str | None, dict[str, Any]]:
    if not isinstance(pred_case, dict):
        return False, "case entry must be a JSON object", {}
    expected_keys = {"phase_order", "lesion_lobe"}
    if set(pred_case.keys()) != expected_keys:
        return (
            False,
            f"case keys must be exactly {sorted(expected_keys)}, got {sorted(pred_case.keys())}",
            {},
        )

    po = pred_case["phase_order"]
    if not isinstance(po, dict) or set(po.keys()) != set(REQUIRED_PHASES):
        return False, "phase_order must have exact keys non_contrast, arterial, portal_venous, delayed", {}
    vals: list[str] = []
    for ph in REQUIRED_PHASES:
        v = po[ph]
        if not isinstance(v, str) or v not in VALID_VIEWS:
            return False, f"phase_order[{ph!r}] must be one of A/B/C/D", {}
        vals.append(v)
    if len(set(vals)) != 4:
        return False, "phase_order must be a one-to-one bijection onto {A, B, C, D}", {}

    lobe = pred_case["lesion_lobe"]
    if not isinstance(lobe, str) or lobe not in VALID_LOBES:
        return False, "lesion_lobe must be 'left' or 'right'", {}

    gt_po: dict[str, str] = gt_case["phase_order"]
    slots_ok = sum(1 for ph in REQUIRED_PHASES if po[ph] == gt_po[ph])
    phase_exact = slots_ok == 4
    lobe_ok = lobe == gt_case["lesion_lobe"]
    case_passed = phase_exact and lobe_ok

    detail = {
        "passed": case_passed,
        "phase_exact": phase_exact,
        "phase_slots_correct": slots_ok,
        "lobe_correct": lobe_ok,
        "pred_phase_order": po,
        "pred_lesion_lobe": lobe,
    }
    return True, None, detail


def evaluate(pred_path: Path, gt_path: Path) -> dict[str, Any]:
    gt_data = json.loads(gt_path.read_text(encoding="utf-8"))
    gt_cases: dict[str, dict[str, Any]] = gt_data["cases"]
    n_cases = len(gt_cases)
    base_report: dict[str, Any] = {
        "task_id": gt_data.get("task_id", "med-liver-4dct-001"),
        "reward": 0,
        "valid_submission": False,
        "error": None,
        "cases_total": n_cases,
        "cases_passed": 0,
        "phase_exact_cases": 0,
        "phase_slots_correct": 0,
        "phase_slots_total": n_cases * 4,
        "lobe_correct": 0,
        "per_case": {},
    }

    if not pred_path.is_file():
        base_report["error"] = "missing prediction file"
        return base_report

    try:
        pred = load_strict_json(pred_path)
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        base_report["error"] = f"invalid JSON: {exc}"
        return base_report

    if not isinstance(pred, dict) or set(pred.keys()) != {"cases"}:
        base_report["error"] = "root JSON must be an object with exact key 'cases'"
        return base_report

    pred_cases = pred["cases"]
    if not isinstance(pred_cases, dict) or set(pred_cases.keys()) != set(gt_cases.keys()):
        base_report["error"] = (
            f"'cases' must be an object with exact keys {sorted(gt_cases.keys())}"
        )
        return base_report

    per_case: dict[str, Any] = {}
    cases_passed = 0
    phase_exact_cases = 0
    phase_slots_correct = 0
    lobe_correct = 0

    for cid in sorted(gt_cases.keys()):
        ok, err, detail = _validate_and_grade_case(pred_cases[cid], gt_cases[cid])
        if not ok:
            base_report["error"] = f"{cid}: {err}"
            return base_report
        per_case[cid] = detail
        cases_passed += int(detail["passed"])
        phase_exact_cases += int(detail["phase_exact"])
        phase_slots_correct += int(detail["phase_slots_correct"])
        lobe_correct += int(detail["lobe_correct"])

    reward = 1 if cases_passed == n_cases else 0
    base_report.update(
        {
            "reward": reward,
            "valid_submission": True,
            "cases_passed": cases_passed,
            "phase_exact_cases": phase_exact_cases,
            "phase_slots_correct": phase_slots_correct,
            "lobe_correct": lobe_correct,
            "per_case": per_case,
        }
    )
    return base_report


def main() -> int:
    parser = argparse.ArgumentParser(description="Offline verifier for med-liver-4dct-001.")
    parser.add_argument(
        "--gt",
        type=Path,
        default=Path(__file__).resolve().parent / "gt.json",
        help="Path to ground-truth JSON.",
    )
    parser.add_argument(
        "--pred",
        type=Path,
        default=Path("/workspace/answer.json"),
        help="Path to model prediction JSON.",
    )
    parser.add_argument(
        "--reward",
        type=Path,
        default=Path("/logs/verifier/reward.txt"),
        help="Output path for binary reward.txt.",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=Path("/logs/verifier/report.json"),
        help="Output path for diagnostic report.json.",
    )
    args = parser.parse_args()

    report = evaluate(args.pred, args.gt)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"[med-liver-4dct-001] reward={report['reward']} valid={report['valid_submission']} "
        f"cases={report['cases_passed']}/{report['cases_total']} "
        f"phase={report['phase_exact_cases']}/{report['cases_total']} "
        f"({report['phase_slots_correct']}/{report['phase_slots_total']} slots) "
        f"lobe={report['lobe_correct']}/{report['cases_total']} "
        f"error={report['error']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
