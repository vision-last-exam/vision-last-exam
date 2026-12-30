#!/usr/bin/env python3
"""Adversarial fuzz & boundary test suite for med-liver-4dct-001 verifier (55 probes)."""

from __future__ import annotations

import copy
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

TASK_DIR = Path(__file__).resolve().parents[1]
GT_PATH = TASK_DIR / "tests" / "gt.json"
sys.path.insert(0, str(TASK_DIR / "tests"))

from evaluate import evaluate


def _make_oracle(gt: dict[str, Any]) -> dict[str, Any]:
    return {
        "cases": {
            cid: {
                "phase_order": dict(c["phase_order"]),
                "lesion_lobe": c["lesion_lobe"],
            }
            for cid, c in gt["cases"].items()
        }
    }


def _run_raw(raw_bytes: bytes | None) -> dict[str, Any]:
    if raw_bytes is None:
        return evaluate(Path("/nonexistent/answer_missing.json"), GT_PATH)
    with tempfile.NamedTemporaryFile("wb", suffix=".json", delete=False) as tf:
        tf.write(raw_bytes)
        p = Path(tf.name)
    try:
        return evaluate(p, GT_PATH)
    finally:
        p.unlink(missing_ok=True)


def _run_obj(obj: Any) -> dict[str, Any]:
    return _run_raw(json.dumps(obj).encode("utf-8"))


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    oracle = _make_oracle(gt)
    cids = sorted(gt["cases"].keys())

    checks: list[tuple[str, dict[str, Any], int, bool | None]] = []

    # 1. Exact oracle
    checks.append(("oracle_exact", _run_obj(oracle), 1, True))

    # 2. Missing / malformed / invalid encodings / strict JSON / surrogate probes
    checks.append(("missing_file", _run_raw(None), 0, False))
    checks.append(("empty_file", _run_raw(b""), 0, False))
    checks.append(("whitespace_only", _run_raw(b"   \n\t  "), 0, False))
    checks.append(("malformed_json", _run_raw(b"{cases: broken"), 0, False))
    checks.append(("truncated_json", _run_raw(json.dumps(oracle).encode()[:-10]), 0, False))
    checks.append(("invalid_utf8", _run_raw(b"\xff\xfe\x00\x01"), 0, False))
    checks.append(("unpaired_surrogate_val", _run_raw(b'{"cases": "\\ud800"}'), 0, False))
    checks.append(("unpaired_surrogate_key", _run_raw(b'{"\\ud800": {}}'), 0, False))
    checks.append(("utf8_bom", _run_raw(b"\xef\xbb\xbf" + json.dumps(oracle).encode()), 0, False))
    checks.append(("trailing_garbage", _run_raw(json.dumps(oracle).encode() + b" trailing"), 0, False))
    checks.append(("root_null", _run_raw(b"null"), 0, False))
    checks.append(("root_list", _run_raw(b"[]"), 0, False))
    checks.append(("root_int", _run_raw(b"42"), 0, False))
    checks.append(("root_bool", _run_raw(b"true"), 0, False))
    checks.append(("root_str", _run_raw(b'"cases"'), 0, False))
    checks.append(("nan_constant", _run_raw(b'{"cases": NaN}'), 0, False))
    checks.append(("inf_constant", _run_raw(b'{"cases": Infinity}'), 0, False))
    checks.append(("neg_inf_constant", _run_raw(b'{"cases": -Infinity}'), 0, False))
    checks.append(("dup_root_key", _run_raw(b'{"cases": {}, "cases": {}}'), 0, False))
    checks.append(("ws_key_root", _run_raw(b'{" cases": {}}'), 0, False))
    checks.append(("ws_key_trailing", _run_raw(b'{"cases ": {}}'), 0, False))
    checks.append(
        ("dup_nested_phase", _run_raw(json.dumps(oracle).replace('"delayed":', '"arterial": "A", "delayed":', 1).encode()), 0, False)
    )
    checks.append(
        ("ws_nested_key", _run_raw(json.dumps(oracle).replace('"delayed":', '"delayed ":', 1).encode()), 0, False)
    )

    # 3. Structural root & case-set errors
    extra_root = copy.deepcopy(oracle)
    extra_root["extra"] = 1
    checks.append(("extra_root_key", _run_obj(extra_root), 0, False))
    checks.append(("cases_null", _run_obj({"cases": None}), 0, False))
    checks.append(("cases_list", _run_obj({"cases": []}), 0, False))

    missing_case = copy.deepcopy(oracle)
    del missing_case["cases"][cids[-1]]
    checks.append(("missing_one_case", _run_obj(missing_case), 0, False))

    extra_case = copy.deepcopy(oracle)
    extra_case["cases"]["case_05"] = copy.deepcopy(oracle["cases"][cids[0]])
    checks.append(("extra_case_key", _run_obj(extra_case), 0, False))

    case_not_dict = copy.deepcopy(oracle)
    case_not_dict["cases"][cids[0]] = "bad"
    checks.append(("case_not_dict", _run_obj(case_not_dict), 0, False))

    extra_field = copy.deepcopy(oracle)
    extra_field["cases"][cids[0]]["confidence"] = 0.99
    checks.append(("extra_case_field", _run_obj(extra_field), 0, False))

    miss_lobe = copy.deepcopy(oracle)
    del miss_lobe["cases"][cids[0]]["lesion_lobe"]
    checks.append(("missing_lobe_field", _run_obj(miss_lobe), 0, False))

    miss_po = copy.deepcopy(oracle)
    del miss_po["cases"][cids[0]]["phase_order"]
    checks.append(("missing_phase_order_field", _run_obj(miss_po), 0, False))

    # 4. phase_order validation & grading errors
    po_list = copy.deepcopy(oracle)
    po_list["cases"][cids[0]]["phase_order"] = ["A", "B", "C", "D"]
    checks.append(("phase_order_list", _run_obj(po_list), 0, False))

    po_dup = copy.deepcopy(oracle)
    po_dup["cases"][cids[0]]["phase_order"]["delayed"] = po_dup["cases"][cids[0]]["phase_order"]["arterial"]
    checks.append(("phase_order_non_bijection", _run_obj(po_dup), 0, False))

    po_lower = copy.deepcopy(oracle)
    po_lower["cases"][cids[0]]["phase_order"]["arterial"] = po_lower["cases"][cids[0]]["phase_order"]["arterial"].lower()
    checks.append(("phase_order_lowercase_view", _run_obj(po_lower), 0, False))

    po_invalid = copy.deepcopy(oracle)
    po_invalid["cases"][cids[0]]["phase_order"]["arterial"] = "E"
    checks.append(("phase_order_invalid_letter", _run_obj(po_invalid), 0, False))

    po_int = copy.deepcopy(oracle)
    po_int["cases"][cids[0]]["phase_order"]["arterial"] = 1
    checks.append(("phase_order_int_value", _run_obj(po_int), 0, False))

    po_bool = copy.deepcopy(oracle)
    po_bool["cases"][cids[0]]["phase_order"]["arterial"] = True
    checks.append(("phase_order_bool_value", _run_obj(po_bool), 0, False))

    po_huge = copy.deepcopy(oracle)
    po_huge["cases"][cids[0]]["phase_order"]["arterial"] = 10**400
    checks.append(("phase_order_huge_int", _run_obj(po_huge), 0, False))

    for cid in cids:
        sw = copy.deepcopy(oracle)
        po = sw["cases"][cid]["phase_order"]
        po["portal_venous"], po["delayed"] = po["delayed"], po["portal_venous"]
        checks.append((f"phase_swap_{cid}", _run_obj(sw), 0, True))

    # 5. lesion_lobe schema & wrong-lobe probes
    for bad_name, bad_lobe in [
        ("lobe_uppercase", "LEFT"),
        ("lobe_invalid", "middle"),
        ("lobe_null", None),
        ("lobe_int", 0),
        ("lobe_bool", False),
        ("lobe_ws", " left"),
        ("lobe_huge_int", 10**400),
    ]:
        bad = copy.deepcopy(oracle)
        bad["cases"][cids[0]]["lesion_lobe"] = bad_lobe
        checks.append((bad_name, _run_obj(bad), 0, False))

    for cid in cids:
        wl = copy.deepcopy(oracle)
        wl["cases"][cid]["lesion_lobe"] = "right" if wl["cases"][cid]["lesion_lobe"] == "left" else "left"
        checks.append((f"wrong_lobe_{cid}", _run_obj(wl), 0, True))

    failed = 0
    for name, rep, exp_rew, exp_valid in checks:
        ok_rew = rep["reward"] == exp_rew
        ok_val = exp_valid is None or rep["valid_submission"] == exp_valid
        if not (ok_rew and ok_val):
            failed += 1
            print(f"FAIL {name}: got reward={rep['reward']} valid={rep['valid_submission']} err={rep['error']}")

    print(f"ALL {len(checks) - failed}/{len(checks)} VERIFIER FUZZ & BOUNDARY TESTS PASSED!")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
