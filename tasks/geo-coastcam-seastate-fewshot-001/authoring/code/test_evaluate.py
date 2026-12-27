#!/usr/bin/env python3
"""Offline edge-case tests for the final exact-all-24 verifier (variant F)."""
import json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent.parent
EVAL = TASK / "tests" / "evaluate.py"
GT = TASK / "tests" / "gt.json"
answers = json.loads(GT.read_text())["answers"]


def run_case(name, raw, expect):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        pred = d / "answer.json"
        reward = d / "reward.txt"
        report = d / "report.json"
        if raw is not None:
            if isinstance(raw, bytes):
                pred.write_bytes(raw)
            else:
                pred.write_text(raw, encoding="utf-8")
        p = subprocess.run([sys.executable, str(EVAL), "--gt", str(GT), "--pred", str(pred), "--reward", str(reward), "--report", str(report)], capture_output=True, text=True)
        got = reward.read_text().strip() if reward.exists() else None
        rep = json.loads(report.read_text()) if report.exists() else None
        ok = p.returncode == 0 and got == str(expect)
        print(f"{'OK' if ok else 'FAIL'} {name}: exit={p.returncode} reward={got} expected={expect} passed={None if rep is None else rep.get('passed')}")
        if not ok:
            print(p.stdout, p.stderr, rep)
            raise SystemExit(1)


oracle = {"answers": answers}
run_case("oracle_all_24_exact", json.dumps(oracle), 1)
run_case("nop_missing_file", None, 0)
run_case("empty_file", "", 0)
run_case("invalid_json", "{not json", 0)
run_case("nan_constant", '{"answers": NaN}', 0)
run_case("top_level_list", "[]", 0)
run_case("top_level_null", "null", 0)
run_case("missing_answers", "{}", 0)
run_case("top_extra_key", json.dumps({**oracle, "note": "x"}), 0)
run_case("answers_not_object", json.dumps({"answers": list(answers)}), 0)
run_case("missing_one_query", json.dumps({"answers": {k: v for k, v in answers.items() if k != "Q24"}}), 0)
run_case("extra_query_key", json.dumps({"answers": {**answers, "Q25": "SMOOTH"}}), 0)
run_case("whitespace_collision_key", json.dumps({"answers": {**answers, " Q24": answers["Q24"]}}), 0)
run_case("invalid_label", json.dumps({"answers": {**answers, "Q24": "CALM"}}), 0)
run_case("lowercase_label_not_accepted", json.dumps({"answers": {**answers, "Q24": "smooth"}}), 0)
run_case("whitespace_in_value_not_accepted", json.dumps({"answers": {**answers, "Q24": " SMOOTH "}}), 0)
run_case("one_adjacent_grade_error_fails", json.dumps({"answers": {**answers, "Q02": "SLIGHT"}}), 0)
run_case("one_two_step_error_fails", json.dumps({"answers": {**answers, "Q02": "MODERATE"}}), 0)
run_case("wrong_value_type_int", json.dumps({"answers": {**answers, "Q24": 1}}), 0)
dupq = json.dumps(oracle).replace('"Q01": "MODERATE"', '"Q01": "MODERATE", "Q01": "MODERATE"')
run_case("duplicate_query_key", dupq, 0)
dupq2 = json.dumps(oracle).replace('"Q01": "MODERATE"', '"Q01": "SLIGHT", "Q01": "MODERATE"')
run_case("duplicate_query_key_conflicting", dupq2, 0)
duptop = json.dumps(oracle).replace('{"answers"', '{"answers": {}, "answers"', 1)
run_case("duplicate_top_level_answers", duptop, 0)
# exactly all 24 correct but in different key insertion order must pass
reordered = {"answers": {k: answers[k] for k in reversed(list(answers))}}
run_case("same_exact_mapping_reordered_keys", json.dumps(reordered), 1)
print("ALL_FINAL_EXACT_VERIFIER_TESTS_PASSED")
