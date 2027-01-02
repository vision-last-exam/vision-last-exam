#!/usr/bin/env python3
"""Comprehensive 30-case unit test suite for geo-glacier-mosaic-001 tests/evaluate.py."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile

TASK_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL_PY = os.path.join(TASK_DIR, "tests", "evaluate.py")
GT_JSON = os.path.join(TASK_DIR, "tests", "gt.json")


def run_eval(pred_bytes: bytes | None, tmp: str, name: str) -> tuple[int, int, dict]:
    pred_path = os.path.join(tmp, f"{name}.json")
    rew_path = os.path.join(tmp, f"{name}.reward.txt")
    rep_path = os.path.join(tmp, f"{name}.report.json")
    if pred_bytes is not None:
        with open(pred_path, "wb") as f:
            f.write(pred_bytes)
    res = subprocess.run(
        [sys.executable, EVAL_PY, "--gt", GT_JSON, "--pred", pred_path, "--reward", rew_path, "--report", rep_path],
        capture_output=True,
        text=True,
        check=False,
    )
    reward = int(open(rew_path).read().strip())
    report = json.load(open(rep_path))
    return res.returncode, reward, report


def main() -> int:
    gt = json.load(open(GT_JSON))
    tests: list[tuple[str, bytes | None, int]] = []

    # 1. Exact GT -> reward 1
    tests.append(("exact_gt", json.dumps(gt).encode("utf-8"), 1))

    # 2. Missing file -> 0
    tests.append(("missing_file", None, 0))

    # 3. Empty file -> 0
    tests.append(("empty_file", b"", 0))

    # 4. Whitespace only -> 0
    tests.append(("whitespace_only", b"   \n\t ", 0))

    # 5. Truncated JSON -> 0
    tests.append(("truncated_json", b'{"placements": {"tile_01.png":', 0))

    # 6. Non-UTF8 bytes -> 0
    tests.append(("non_utf8", b"\xff\xfe\x00\x01", 0))

    # 7. NUL byte inside JSON -> 0
    tests.append(("nul_byte", json.dumps(gt).encode("utf-8") + b"\x00", 0))

    # 8. Oversized file (>5 MiB) -> 0
    tests.append(("oversized", b" " * (5 * 1024 * 1024 + 64), 0))

    # 9. Top-level list -> 0
    tests.append(("top_list", b"[]", 0))

    # 10. Top-level null -> 0
    tests.append(("top_null", b"null", 0))

    # 11. Extra top-level key -> 0
    d = copy.deepcopy(gt); d["extra"] = 1
    tests.append(("extra_top_key", json.dumps(d).encode(), 0))

    # 12. Duplicate top-level key -> 0
    raw = json.dumps(gt)
    dup_top = raw[:-1] + ', "placements": ' + json.dumps(gt["placements"]) + "}"
    tests.append(("dup_top_key", dup_top.encode(), 0))

    # 13. Whitespace-colliding top key -> 0
    tests.append(("ws_top_key", json.dumps({" placements ": gt["placements"]}).encode(), 0))

    # 14. Duplicate tile key -> 0
    p_raw = json.dumps(gt["placements"])
    dup_tile = '{"placements": ' + p_raw[:-1] + ', "tile_01.png": {"row": 0, "col": 0, "rotate_ccw_deg": 0}}}'
    tests.append(("dup_tile_key", dup_tile.encode(), 0))

    # 15. Whitespace-colliding tile key -> 0
    d = copy.deepcopy(gt); v = d["placements"].pop("tile_02.png"); d["placements"]["tile_02.png "] = v
    tests.append(("ws_tile_key", json.dumps(d).encode(), 0))

    # 16. Duplicate nested field key -> 0
    s_gt = json.dumps(gt)
    s_dup_nested = s_gt.replace('"row": 0', '"row": 0, "row": 0', 1)
    assert s_dup_nested != s_gt
    tests.append(("dup_nested_key", s_dup_nested.encode(), 0))

    # 17. Missing one tile -> 0
    d = copy.deepcopy(gt); del d["placements"]["tile_25.png"]
    tests.append(("missing_tile", json.dumps(d).encode(), 0))

    # 18. Extra unknown tile -> 0
    d = copy.deepcopy(gt); d["placements"]["tile_26.png"] = {"row": 0, "col": 0, "rotate_ccw_deg": 0}
    tests.append(("extra_tile", json.dumps(d).encode(), 0))

    # 19. Extra nested field -> 0
    d = copy.deepcopy(gt); d["placements"]["tile_02.png"]["score"] = 1.0
    tests.append(("extra_nested_field", json.dumps(d).encode(), 0))

    # 20. Float instead of int (0.0) -> 0
    d = copy.deepcopy(gt); d["placements"]["tile_02.png"]["row"] = float(d["placements"]["tile_02.png"]["row"])
    tests.append(("float_row", json.dumps(d).encode(), 0))

    # 21. Boolean instead of int (False == 0 in Python!) -> 0
    d = copy.deepcopy(gt); d["placements"]["tile_01.png"]["row"] = False
    tests.append(("bool_row", json.dumps(d).encode(), 0))

    # 22. String instead of int -> 0
    d = copy.deepcopy(gt); d["placements"]["tile_02.png"]["rotate_ccw_deg"] = str(d["placements"]["tile_02.png"]["rotate_ccw_deg"])
    tests.append(("str_rot", json.dumps(d).encode(), 0))

    # 23. NaN constant -> 0
    s_nan = json.dumps(gt).replace('"rotate_ccw_deg": 0', '"rotate_ccw_deg": NaN', 1)
    tests.append(("nan_const", s_nan.encode(), 0))

    # 24. Giant integer literal (10^400) -> 0
    s_big = json.dumps(gt).replace('"row": 0', '"row": ' + ("9" * 400), 1)
    tests.append(("huge_int", s_big.encode(), 0))

    # 25. Out-of-bounds row=5 -> 0
    d = copy.deepcopy(gt); d["placements"]["tile_02.png"]["row"] = 5
    tests.append(("oob_row", json.dumps(d).encode(), 0))

    # 26. Invalid rotation 45 -> 0
    d = copy.deepcopy(gt); d["placements"]["tile_02.png"]["rotate_ccw_deg"] = 45
    tests.append(("bad_rot", json.dumps(d).encode(), 0))

    # 27. Duplicate grid cell collision -> 0
    d = copy.deepcopy(gt); d["placements"]["tile_02.png"]["row"] = d["placements"]["tile_03.png"]["row"]
    d["placements"]["tile_02.png"]["col"] = d["placements"]["tile_03.png"]["col"]
    tests.append(("cell_collision", json.dumps(d).encode(), 0))

    # 28. Anchor moved / rotated -> 0
    d = copy.deepcopy(gt); d["placements"]["tile_01.png"]["rotate_ccw_deg"] = 90
    tests.append(("anchor_rotated", json.dumps(d).encode(), 0))

    # 29. 24/25 exact (one tile rotated by 90 deg) -> 0 (strict all-or-nothing)
    d = copy.deepcopy(gt); d["placements"]["tile_02.png"]["rotate_ccw_deg"] = (d["placements"]["tile_02.png"]["rotate_ccw_deg"] + 90) % 360
    tests.append(("one_tile_wrong_rot", json.dumps(d).encode(), 0))

    # 30. Two tiles swapped (23/25 exact) -> 0
    d = copy.deepcopy(gt)
    d["placements"]["tile_02.png"], d["placements"]["tile_03.png"] = d["placements"]["tile_03.png"], d["placements"]["tile_02.png"]
    tests.append(("two_tiles_swapped", json.dumps(d).encode(), 0))

    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for name, payload, expected in tests:
            rc, rew, rep = run_eval(payload, tmp, name)
            ok = (rc == 0) and (rew == expected)
            if not ok:
                failed += 1
                print(f"FAIL {name}: rc={rc}, reward={rew}, expected={expected}, err={rep.get('error')}")
            else:
                print(f"PASS {name}: reward={rew} valid_format={rep.get('valid_format')} err={rep.get('error')}")

    print(f"\nSUMMARY: {len(tests) - failed}/{len(tests)} unit tests passed.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
