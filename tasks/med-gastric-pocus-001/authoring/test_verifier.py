#!/usr/bin/env python3
"""Comprehensive 36-case adversarial edge-case test suite for med-gastric-pocus-001 verifier."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

TASK_DIR = Path(__file__).resolve().parents[1]
TEST_SH = TASK_DIR / "tests" / "test.sh"
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
GT_PATH = TASK_DIR / "tests" / "gt.json"
GT = json.loads(GT_PATH.read_text(encoding="utf-8"))
VALID_PAYLOAD = {"cases": dict(GT["cases"])}


def run_verifier(pred_writer, *, use_shell: bool = False):
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp) / "workspace"
        logs = Path(tmp) / "logs"
        ws.mkdir()
        logs.mkdir()
        pred_path = ws / "answer.json"
        pred_writer(pred_path)

        env = os.environ.copy()
        env["VLE_WORKSPACE_DIR"] = str(ws)
        env["VLE_LOG_DIR"] = str(logs)
        env["VLE_PYTHON"] = sys.executable

        if use_shell:
            proc = subprocess.run(
                ["bash", str(TEST_SH)],
                env=env,
                capture_output=True,
                text=True,
            )
        else:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(EVAL_PY),
                    "--gt", str(GT_PATH),
                    "--pred", str(pred_path),
                    "--reward", str(logs / "reward.txt"),
                    "--report", str(logs / "report.json"),
                ],
                env=env,
                capture_output=True,
                text=True,
            )

        assert proc.returncode == 0, f"non-zero exit {proc.returncode}: {proc.stdout}\n{proc.stderr}"
        reward_txt = (logs / "reward.txt").read_text(encoding="utf-8").strip()
        assert reward_txt in {"0", "1"}, f"invalid reward.txt: {reward_txt!r}"
        assert not (logs / "reward.json").exists(), "verifier must never write reward.json"
        report = json.loads((logs / "report.json").read_text(encoding="utf-8"))
        return int(reward_txt), report


def main() -> int:
    tests: list[tuple[str, object, int, bool]] = []

    def add(name: str, writer, exp_reward: int, exp_valid: bool):
        tests.append((name, writer, exp_reward, exp_valid))

    # 1-3: Exact pass, reversed key order, pretty-printed indentation
    add("01_exact_gt_pass", lambda p: p.write_text(json.dumps(VALID_PAYLOAD), encoding="utf-8"), 1, True)
    rev = {"cases": {k: VALID_PAYLOAD["cases"][k] for k in reversed(list(VALID_PAYLOAD["cases"].keys()))}}
    add("02_reversed_key_order_pass", lambda p: p.write_text(json.dumps(rev), encoding="utf-8"), 1, True)
    add("03_pretty_json_pass", lambda p: p.write_text(json.dumps(VALID_PAYLOAD, indent=4) + "\n", encoding="utf-8"), 1, True)

    # 4-7: Single mismatch, all-fasted, all-clear_fluid, all-solid_meal (valid=True, reward=0)
    one_wrong = {"cases": dict(VALID_PAYLOAD["cases"])}
    one_wrong["cases"]["case_01"] = "clear_fluid"
    add("04_single_case_wrong", lambda p: p.write_text(json.dumps(one_wrong), encoding="utf-8"), 0, True)
    add("05_all_fasted", lambda p: p.write_text(json.dumps({"cases": {k: "fasted" for k in GT["cases"]}}), encoding="utf-8"), 0, True)
    add("06_all_clear_fluid", lambda p: p.write_text(json.dumps({"cases": {k: "clear_fluid" for k in GT["cases"]}}), encoding="utf-8"), 0, True)
    add("07_all_solid_meal", lambda p: p.write_text(json.dumps({"cases": {k: "solid_meal" for k in GT["cases"]}}), encoding="utf-8"), 0, True)

    # 8-13: Missing/filesystem edge cases
    add("08_missing_file", lambda p: None, 0, False)
    add("09_empty_file", lambda p: p.write_text("", encoding="utf-8"), 0, False)
    add("10_whitespace_only", lambda p: p.write_text("   \n\t  ", encoding="utf-8"), 0, False)
    add("11_directory_as_answer", lambda p: p.mkdir(), 0, False)
    add("12_broken_symlink", lambda p: os.symlink("/nonexistent/path/answer.json", p), 0, False)
    add("13_oversized_payload", lambda p: p.write_bytes(b"{" + b" " * (3 * 1024 * 1024) + b"}"), 0, False)

    # 14-20: Encoding, syntax, nesting, non-standard JSON constants
    add("14_invalid_utf8_bytes", lambda p: p.write_bytes(b"\xff\xfe\x00\x01"), 0, False)
    add("15_utf8_bom_rejected", lambda p: p.write_bytes(b"\xef\xbb\xbf" + json.dumps(VALID_PAYLOAD).encode("utf-8")), 0, False)
    add("16_truncated_json", lambda p: p.write_text('{"cases": {"case_01": "fasted"', encoding="utf-8"), 0, False)
    add("17_trailing_garbage", lambda p: p.write_text(json.dumps(VALID_PAYLOAD) + " extra", encoding="utf-8"), 0, False)
    add("18_deep_nesting_4000", lambda p: p.write_text("[" * 4000 + "]" * 4000, encoding="utf-8"), 0, False)
    add("19_nan_constant", lambda p: p.write_text('{"cases": NaN}', encoding="utf-8"), 0, False)
    add("20_infinity_constant", lambda p: p.write_text('{"cases": {"case_01": Infinity}}', encoding="utf-8"), 0, False)
    add("21_neg_infinity_constant", lambda p: p.write_text('{"cases": {"case_01": -Infinity}}', encoding="utf-8"), 0, False)

    # 22-26: Duplicate keys & whitespace/zero-width colliding keys
    dup_top = '{"cases": ' + json.dumps(VALID_PAYLOAD["cases"]) + ', "cases": ' + json.dumps(VALID_PAYLOAD["cases"]) + '}'
    add("22_duplicate_top_key", lambda p: p.write_text(dup_top, encoding="utf-8"), 0, False)
    inner_items = [f'"{k}": "{v}"' for k, v in VALID_PAYLOAD["cases"].items()]
    dup_case = '{"cases": {' + ", ".join(inner_items + ['"case_01": "fasted"']) + '}}'
    add("23_duplicate_case_key", lambda p: p.write_text(dup_case, encoding="utf-8"), 0, False)
    ws_collide = '{"cases": {' + ", ".join(inner_items + ['"case_01 ": "fasted"']) + '}}'
    add("24_trailing_space_key_collision", lambda p: p.write_text(ws_collide, encoding="utf-8"), 0, False)
    zw_collide = '{"cases": {' + ", ".join(inner_items + ['"case_01\\u200b": "fasted"']) + '}}'
    add("25_zwsp_key_collision", lambda p: p.write_text(zw_collide, encoding="utf-8"), 0, False)
    nbsp_collide = '{"cases": {' + ", ".join(inner_items + ['"case_01\\u00a0": "fasted"']) + '}}'
    add("26_nbsp_key_collision", lambda p: p.write_text(nbsp_collide, encoding="utf-8"), 0, False)

    # 27-36: Schema/type/value violations
    add("27_root_list", lambda p: p.write_text('["fasted"]', encoding="utf-8"), 0, False)
    add("28_root_null", lambda p: p.write_text("null", encoding="utf-8"), 0, False)
    add("29_extra_top_key", lambda p: p.write_text(json.dumps({**VALID_PAYLOAD, "notes": "ok"}), encoding="utf-8"), 0, False)
    add("30_cases_is_list", lambda p: p.write_text(json.dumps({"cases": list(GT["cases"].values())}), encoding="utf-8"), 0, False)
    miss_one = {"cases": {k: v for k, v in GT["cases"].items() if k != "case_15"}}
    add("31_missing_case_15", lambda p: p.write_text(json.dumps(miss_one), encoding="utf-8"), 0, False)
    extra_one = {"cases": {**GT["cases"], "case_16": "fasted"}}
    add("32_extra_case_16", lambda p: p.write_text(json.dumps(extra_one), encoding="utf-8"), 0, False)
    upper_val = {"cases": {**GT["cases"], "case_01": "FASTED"}}
    add("33_uppercase_value", lambda p: p.write_text(json.dumps(upper_val), encoding="utf-8"), 0, False)
    pad_val = {"cases": {**GT["cases"], "case_01": " fasted "}}
    add("34_whitespace_padded_value", lambda p: p.write_text(json.dumps(pad_val), encoding="utf-8"), 0, False)
    bool_val = {"cases": {**GT["cases"], "case_01": True}}
    add("35_bool_value", lambda p: p.write_text(json.dumps(bool_val), encoding="utf-8"), 0, False)
    null_val = {"cases": {**GT["cases"], "case_01": None}}
    add("36_null_value", lambda p: p.write_text(json.dumps(null_val), encoding="utf-8"), 0, False)

    passed = 0
    for idx, (name, writer, exp_reward, exp_valid) in enumerate(tests):
        use_sh = idx in (0, 3, 7, 21)  # Exercise full tests/test.sh entrypoint on representative cases
        r, rep = run_verifier(writer, use_shell=use_sh)
        assert r == exp_reward, f"{name}: expected reward={exp_reward}, got {r} (report={rep})"
        assert rep["valid"] == exp_valid, f"{name}: expected valid={exp_valid}, got {rep['valid']} (report={rep})"
        passed += 1
        print(f"PASS [{passed:02d}/{len(tests)}] {name} -> reward={r}, valid={rep['valid']}")

    print(f"\nALL {passed}/{len(tests)} VERIFIER EDGE-CASE TESTS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
