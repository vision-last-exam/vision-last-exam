#!/usr/bin/env python3
"""Schema and scoring regression tests for sport-basketball-shot-001/tests/evaluate.py."""

import json
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TASK_DIR / "tests"))
import evaluate as ev  # noqa: E402


def run_case(gt_path: Path, raw: str | None, expected_reward: int, name: str, bom: bool = False) -> None:
    with tempfile.TemporaryDirectory() as td:
        pred = Path(td) / "answer.json"
        if raw is not None:
            enc = "utf-8-sig" if bom else "utf-8"
            pred.write_text(raw, encoding=enc, newline="\n")
        reward, report = ev.evaluate(gt_path, pred)
        assert reward == expected_reward, f"[FAIL] {name}: got reward={reward}, expected={expected_reward}, report={report}"
        print(f"[PASS] {name}")


def main() -> None:
    gt_path = TASK_DIR / "tests" / "gt.json"
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    ans = dict(gt["answers"])
    keys = list(ans.keys())

    # 1. Exact oracle -> 1
    run_case(gt_path, json.dumps({"shots": ans}), 1, "oracle exact match")
    # 2. Oracle with UTF-8 BOM -> 1
    run_case(gt_path, json.dumps({"shots": ans}), 1, "oracle with UTF-8 BOM", bom=True)
    # 3. Missing file -> 0
    run_case(gt_path, None, 0, "missing file")
    # 4. Empty file -> 0
    run_case(gt_path, "", 0, "empty file")
    # 5. Whitespace-only file -> 0
    run_case(gt_path, "   \n\t ", 0, "whitespace only")
    # 6. Malformed JSON -> 0
    run_case(gt_path, '{"shots": {', 0, "malformed JSON")
    # 7. Top-level array -> 0
    run_case(gt_path, json.dumps([ans]), 0, "top-level array")
    # 8. Top-level string -> 0
    run_case(gt_path, json.dumps("make"), 0, "top-level string")
    # 9. Top-level missing 'shots' -> 0
    run_case(gt_path, json.dumps({"answers": ans}), 0, "wrong top-level key 'answers'")
    # 10. Top-level extra key -> 0
    run_case(gt_path, json.dumps({"shots": ans, "extra": 1}), 0, "extra top-level key")
    # 11. 'shots' is list -> 0
    run_case(gt_path, json.dumps({"shots": list(ans.values())}), 0, "shots is list")
    # 12. 'shots' is null -> 0
    run_case(gt_path, json.dumps({"shots": None}), 0, "shots is null")
    # 13. All 'make' -> 0
    run_case(gt_path, json.dumps({"shots": {k: "make" for k in keys}}), 0, "all make")
    # 14. All 'miss' -> 0
    run_case(gt_path, json.dumps({"shots": {k: "miss" for k in keys}}), 0, "all miss")
    # 15. One wrong (first key flipped) -> 0
    bad1 = dict(ans)
    bad1[keys[0]] = "miss" if bad1[keys[0]] == "make" else "make"
    run_case(gt_path, json.dumps({"shots": bad1}), 0, "one wrong (first)")
    # 16. One wrong (last key flipped) -> 0
    bad2 = dict(ans)
    bad2[keys[-1]] = "miss" if bad2[keys[-1]] == "make" else "make"
    run_case(gt_path, json.dumps({"shots": bad2}), 0, "one wrong (last)")
    # 17. Missing one shot key -> 0
    miss_k = dict(ans)
    del miss_k[keys[-1]]
    run_case(gt_path, json.dumps({"shots": miss_k}), 0, "missing one shot key")
    # 18. Extra shot key -> 0
    extra_k = dict(ans)
    extra_k["shot_99"] = "make"
    run_case(gt_path, json.dumps({"shots": extra_k}), 0, "extra shot key")
    # 19. Case error: 'Make' / 'Miss' -> 0
    bad_case = dict(ans)
    bad_case[keys[0]] = bad_case[keys[0]].capitalize()
    run_case(gt_path, json.dumps({"shots": bad_case}), 0, "capitalized value")
    # 20. Uppercase 'MAKE' / 'MISS' -> 0
    bad_upper = dict(ans)
    bad_upper[keys[0]] = bad_upper[keys[0]].upper()
    run_case(gt_path, json.dumps({"shots": bad_upper}), 0, "uppercase value")
    # 21. Leading space -> 0
    bad_sp1 = dict(ans)
    bad_sp1[keys[0]] = " " + bad_sp1[keys[0]]
    run_case(gt_path, json.dumps({"shots": bad_sp1}), 0, "leading space")
    # 22. Trailing space -> 0
    bad_sp2 = dict(ans)
    bad_sp2[keys[0]] = bad_sp2[keys[0]] + " "
    run_case(gt_path, json.dumps({"shots": bad_sp2}), 0, "trailing space")
    # 23. Synonym 'made' -> 0
    bad_syn1 = dict(ans)
    bad_syn1[keys[0]] = "made"
    run_case(gt_path, json.dumps({"shots": bad_syn1}), 0, "synonym 'made'")
    # 24. Synonym 'missed' -> 0
    bad_syn2 = dict(ans)
    bad_syn2[keys[0]] = "missed"
    run_case(gt_path, json.dumps({"shots": bad_syn2}), 0, "synonym 'missed'")
    # 25. Boolean value -> 0
    bad_bool = dict(ans)
    bad_bool[keys[0]] = True
    run_case(gt_path, json.dumps({"shots": bad_bool}), 0, "boolean value")
    # 26. Integer value -> 0
    bad_int = dict(ans)
    bad_int[keys[0]] = 1
    run_case(gt_path, json.dumps({"shots": bad_int}), 0, "integer value")
    # 27. List value -> 0
    bad_list = dict(ans)
    bad_list[keys[0]] = [ans[keys[0]]]
    run_case(gt_path, json.dumps({"shots": bad_list}), 0, "list value")
    # 28. Duplicate key inside shots -> 0
    dup_items = [f'"{k}": "{v}"' for k, v in ans.items()]
    dup_items.append(f'"{keys[0]}": "{ans[keys[0]]}"')
    dup_raw = '{"shots": {' + ", ".join(dup_items) + "}}"
    run_case(gt_path, dup_raw, 0, "duplicate key in shots")
    # 29. Duplicate top-level key -> 0
    s_json = json.dumps(ans)
    run_case(gt_path, f'{{"shots": {s_json}, "shots": {s_json}}}', 0, "duplicate top-level key")

    print("ALL 29 REGRESSION CASES PASSED.")


if __name__ == "__main__":
    main()
