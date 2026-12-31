#!/usr/bin/env python3
"""Comprehensive regression and adversarial security tests for `ind-ebsd-graintrack-001` verifier."""
from __future__ import annotations

import copy
import json
import os
import pathlib
import subprocess
import sys
import tempfile

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
GT_PATH = TASK_DIR / "tests" / "ground_truth.json"


def run_eval(tmp: pathlib.Path, answer_path: pathlib.Path) -> tuple[int, int, dict]:
    rew = tmp / "reward.txt"
    rep = tmp / "report.json"
    p = subprocess.run(
        [sys.executable, "-I", str(EVAL_PY), str(answer_path), str(rew), str(rep)],
        capture_output=True,
        text=True,
    )
    return p.returncode, int(rew.read_text().strip()), json.loads(rep.read_text())


def make_oracle(gt: dict) -> dict:
    return {
        "grains": {
            bid: {"ebsd_id": v["ebsd_id"], "grain_id": v["grain_id"]}
            for bid, v in sorted(gt["grains"].items())
        }
    }


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    oracle = make_oracle(gt)
    passed = 0
    total = 0

    def check(name: str, fn):
        nonlocal passed, total
        total += 1
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            fn(tmp)
        passed += 1
        print(f"  [PASS] {name}")

    # 1. Exact oracle -> reward=1, valid=True, 16/16
    def t_oracle(tmp):
        p = tmp / "answer.json"
        p.write_text(json.dumps(oracle), encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 1 and rep["valid"] is True and rep["joint_correct"] == 16

    # 2. One wrong grain_id -> reward=0, valid=True, 15/16
    def t_one_wrong_grain(tmp):
        sub = copy.deepcopy(oracle)
        cur = sub["grains"]["bse_01"]["grain_id"]
        sub["grains"]["bse_01"]["grain_id"] = "G02" if cur != "G02" else "G01"
        p = tmp / "answer.json"
        p.write_text(json.dumps(sub), encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is True and rep["ebsd_correct"] == 16 and rep["joint_correct"] == 15

    # 3. Swapped pair of ebsd_ids -> reward=0, valid=True, ebsd_correct=14, joint_correct=14
    def t_swap_ebsd(tmp):
        sub = copy.deepcopy(oracle)
        e1 = sub["grains"]["bse_01"]["ebsd_id"]
        e2 = sub["grains"]["bse_02"]["ebsd_id"]
        sub["grains"]["bse_01"]["ebsd_id"] = e2
        sub["grains"]["bse_02"]["ebsd_id"] = e1
        p = tmp / "answer.json"
        p.write_text(json.dumps(sub), encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is True and rep["ebsd_correct"] == 14 and rep["joint_correct"] == 14

    # 4. Duplicate ebsd_id (violates bijection) -> invalid, reward=0
    def t_dup_ebsd(tmp):
        sub = copy.deepcopy(oracle)
        sub["grains"]["bse_02"]["ebsd_id"] = sub["grains"]["bse_01"]["ebsd_id"]
        p = tmp / "answer.json"
        p.write_text(json.dumps(sub), encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 5. Missing file -> invalid, reward=0
    def t_missing(tmp):
        rc, r, rep = run_eval(tmp, tmp / "nonexistent.json")
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 6. Empty file -> invalid, reward=0
    def t_empty(tmp):
        p = tmp / "answer.json"
        p.write_bytes(b"")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 7. Symlink attack -> invalid, reward=0
    def t_symlink(tmp):
        real = tmp / "real.json"
        real.write_text(json.dumps(oracle), encoding="utf-8")
        link = tmp / "answer.json"
        os.symlink(real, link)
        rc, r, rep = run_eval(tmp, link)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 8. Oversize (> 1 MiB) -> invalid, reward=0
    def t_oversize(tmp):
        p = tmp / "answer.json"
        p.write_text(json.dumps(oracle) + " " * (1024 * 1024 + 16), encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 9. Invalid UTF-8 bytes -> invalid, reward=0
    def t_bad_utf8(tmp):
        p = tmp / "answer.json"
        p.write_bytes(b"\xff\xfe{}")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 10. Unpaired surrogate escape -> invalid, reward=0
    def t_surrogate(tmp):
        p = tmp / "answer.json"
        p.write_text('{"grains": {"bse_01": {"ebsd_id": "\\ud800", "grain_id": "G01"}}}', encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 11. Duplicate JSON key -> invalid, reward=0
    def t_dup_key(tmp):
        raw = json.dumps(oracle)
        raw = raw[:-2] + ', "bse_01": {"ebsd_id": "ebsd_01", "grain_id": "G01"}}}'
        p = tmp / "answer.json"
        p.write_text(raw, encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 12. Whitespace-colliding JSON key -> invalid, reward=0
    def t_ws_key(tmp):
        p = tmp / "answer.json"
        p.write_text('{"grains": {}, " grains ": {}}', encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 13. Non-standard NaN constant -> invalid, reward=0
    def t_nan(tmp):
        p = tmp / "answer.json"
        p.write_text('{"grains": NaN}', encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 14. Extra top-level key -> invalid, reward=0
    def t_extra_top(tmp):
        sub = copy.deepcopy(oracle)
        sub["extra"] = 1
        p = tmp / "answer.json"
        p.write_text(json.dumps(sub), encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 15. Missing bse_16 -> invalid, reward=0
    def t_missing_bse(tmp):
        sub = copy.deepcopy(oracle)
        del sub["grains"]["bse_16"]
        p = tmp / "answer.json"
        p.write_text(json.dumps(sub), encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 16. Extra field inside entry -> invalid, reward=0
    def t_extra_field(tmp):
        sub = copy.deepcopy(oracle)
        sub["grains"]["bse_01"]["flip"] = False
        p = tmp / "answer.json"
        p.write_text(json.dumps(sub), encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 17. Lowercase grain_id ("g01") -> invalid, reward=0
    def t_lowercase_grain(tmp):
        sub = copy.deepcopy(oracle)
        sub["grains"]["bse_01"]["grain_id"] = sub["grains"]["bse_01"]["grain_id"].lower()
        p = tmp / "answer.json"
        p.write_text(json.dumps(sub), encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 18. Out-of-range grain_id ("G25") -> invalid, reward=0
    def t_bad_grain_id(tmp):
        sub = copy.deepcopy(oracle)
        sub["grains"]["bse_01"]["grain_id"] = "G25"
        p = tmp / "answer.json"
        p.write_text(json.dumps(sub), encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 19. Non-string grain_id (integer 1) -> invalid, reward=0
    def t_int_grain_id(tmp):
        sub = copy.deepcopy(oracle)
        sub["grains"]["bse_01"]["grain_id"] = 1
        p = tmp / "answer.json"
        p.write_text(json.dumps(sub), encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    # 20. Root is list instead of dict -> invalid, reward=0
    def t_list_root(tmp):
        p = tmp / "answer.json"
        p.write_text("[]", encoding="utf-8")
        rc, r, rep = run_eval(tmp, p)
        assert rc == 0 and r == 0 and rep["valid"] is False

    for name, fn in [
        ("oracle_exact", t_oracle),
        ("one_wrong_grain", t_one_wrong_grain),
        ("swap_ebsd_bijection", t_swap_ebsd),
        ("duplicate_ebsd_id", t_dup_ebsd),
        ("missing_file", t_missing),
        ("empty_file", t_empty),
        ("symlink_rejected", t_symlink),
        ("oversize_rejected", t_oversize),
        ("invalid_utf8_rejected", t_bad_utf8),
        ("unpaired_surrogate_rejected", t_surrogate),
        ("duplicate_key_rejected", t_dup_key),
        ("whitespace_key_rejected", t_ws_key),
        ("nan_constant_rejected", t_nan),
        ("extra_top_key_rejected", t_extra_top),
        ("missing_bse_key_rejected", t_missing_bse),
        ("extra_entry_field_rejected", t_extra_field),
        ("lowercase_grain_id_rejected", t_lowercase_grain),
        ("out_of_range_grain_id_rejected", t_bad_grain_id),
        ("non_string_grain_id_rejected", t_int_grain_id),
        ("list_root_rejected", t_list_root),
    ]:
        check(name, fn)

    print(f"\nAll {passed}/{total} verifier regression tests PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
